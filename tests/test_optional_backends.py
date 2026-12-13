"""Run each backend in a fresh interpreter without the other stack."""

import os
import subprocess
import sys
from types import ModuleType

import pytest


@pytest.mark.parametrize("backend", ["flask", "fastapi"])
def test_backend_isolation(backend, tmp_path):
    config = tmp_path / "server.yaml"
    config.write_text(f"app_type: {backend}\n", encoding="utf-8")
    subprocess.run(
        [sys.executable, __file__, backend, str(config)],
        # Reuse pytest's import path, including editable installs.
        env={**os.environ, "PYTHONPATH": os.pathsep.join(sys.path)},
        check=True,
    )


def check_backend(backend, config):
    # Block even transitive imports before importing Flapi.
    stacks = {
        "flask": ("flask", "waitress"),
        "fastapi": (
            "fastapi",
            "uvicorn",
            "starlette",
            "multipart",
            "python_multipart",
        ),
    }
    other = "fastapi" if backend == "flask" else "flask"
    for module in (*stacks[other], "dash", "a2wsgi", "robyn"):
        sys.modules[module] = None

    import ionbus_flapi as flapi

    assert backend not in sys.modules
    with pytest.raises(
        flapi.InitializationError, match=r"ionbus-flapi\[robyn\]"
    ) as missing_robyn:
        flapi.initialize({"app_type": "robyn"})
    assert "ionbus-flapi-robyn" in str(missing_robyn.value)
    with pytest.raises(
        flapi.InitializationError, match=rf"ionbus-flapi\[{other}\]"
    ) as missing:
        flapi.initialize({"app_type": other})
    package = f"ionbus-flapi-{other}"
    assert f"conda install -c ionbus -c conda-forge {package}" in str(
        missing.value
    )
    assert f"pixi add ionbus::{package}" in str(missing.value)

    flapi.initialize(config)
    server = flapi.get_flapi()
    assert not server.supports_dash
    with pytest.raises(flapi.InitializationError) as missing_dash:
        flapi.register_dash_endpoint("demo", "plot")
    extra = "flask,dash" if backend == "flask" else "fastapi-dash"
    suffix = "flask-dash" if backend == "flask" else "all"
    assert f"ionbus-flapi[{extra}]" in str(missing_dash.value)
    assert f"pixi add ionbus::ionbus-flapi-{suffix}" in str(
        missing_dash.value
    )

    # A module that exists but cannot provide Dash is also unavailable.
    sys.modules["dash"] = ModuleType("dash")
    assert not server.supports_dash

    flapi.register_endpoint(None, "hello", lambda: "Hello", show_in_dir=False)
    flapi.register_api_endpoint(
        None, "echo", lambda: flapi.get_request_context().json, methods="POST"
    )
    if backend == "flask":
        client = server.app.test_client()
    else:
        from fastapi.testclient import TestClient

        client = TestClient(server.app)

    page = client.get("/hello")
    assert page.status_code == 200
    assert (page.data if backend == "flask" else page.content) == b"Hello"
    result = client.post("/echo", json={"value": 42})
    assert result.status_code == 200
    data = result.get_json() if backend == "flask" else result.json()
    assert data == {"value": 42}


def test_unrelated_multipart_is_rejected(monkeypatch):
    import ionbus_flapi as flapi

    monkeypatch.setitem(sys.modules, "python_multipart", None)
    monkeypatch.setitem(sys.modules, "python_multipart.multipart", None)
    monkeypatch.setitem(sys.modules, "multipart", ModuleType("multipart"))
    monkeypatch.delitem(sys.modules, "multipart.multipart", raising=False)
    with pytest.raises(flapi.InitializationError, match="python-multipart"):
        flapi.initialize({"app_type": "fastapi"})


if __name__ == "__main__":
    check_backend(*sys.argv[1:])
