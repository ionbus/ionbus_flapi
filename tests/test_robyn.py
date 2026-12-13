"""Exercise the optional Robyn backend without opening a socket."""

from importlib.util import find_spec

import pytest

pytestmark = pytest.mark.skipif(
    find_spec("robyn") is None, reason="Robyn extra"
)


def test_robyn_without_prefix(monkeypatch):
    from robyn.testing import TestClient

    import ionbus_flapi as flapi
    from ionbus_flapi.routing import URLreg

    # The server registries are shared by apps in this interpreter.
    monkeypatch.setattr(URLreg, "address_set", set())
    monkeypatch.setattr(URLreg, "endpoints", {})
    monkeypatch.setattr(URLreg, "api_docs", {})
    flapi.initialize({"app_type": "robyn"})
    server = flapi.get_flapi()
    assert server.server_type() == "Robyn"
    assert not server.supports_dash
    with pytest.raises(flapi.InitializationError, match="Robyn"):
        flapi.register_dash_endpoint("demo", "plot")

    flapi.register_endpoint(None, "hello", lambda: "Hello", show_in_dir=False)
    flapi.register_api_endpoint(
        None, "echo", lambda: flapi.get_request_context().json, methods="POST"
    )
    flapi.register_api_endpoint(
        None,
        "bad",
        lambda: {
            "status": "error",
            "error_code": 422,
            "message": "bad input",
        },
    )
    flapi.register_endpoint(
        None,
        "custom",
        lambda: flapi.get_request_context().method,
        methods=["get", "HEAD", "OPTIONS"],
        show_in_dir=False,
    )
    client = TestClient(server.get_app())
    assert client.head("/hello").status_code == 200
    assert client.head("/bad").status_code == 422
    assert client.options("/hello").status_code == 204
    assert client.options("/custom").text == "OPTIONS"
    assert client.get("/hello").text == "Hello"
    assert client.post("/echo", json_data={"x": 1}).json() == {"x": 1}
    error = client.get("/bad")
    assert error.status_code == 422
    assert error.json() == {"message": "bad input"}
