"""Exercise offline refreshes and source links in generated projects."""

from __future__ import annotations

import json
import runpy
import sys

import pytest
from fastapi.testclient import TestClient

import ionbus_flapi as flapi
from ionbus_flapi import example_project as example
from ionbus_flapi import routing
from ionbus_flapi.app import _register_core_routes
from ionbus_flapi.example_sources import MANIFEST, ExampleSources
from ionbus_flapi.setup_project import main


def snapshot(root):
    return {
        p.relative_to(root): p.read_bytes()
        for p in root.rglob("*")
        if p.is_file()
    }


def test_update(tmp_path, monkeypatch, capsys):
    project = tmp_path / "demo"
    monkeypatch.setattr(example, "get_flapi_tag", lambda: "1.2.0.0")
    example.create_example(project, prefix="Custom", port=7000)
    edited = project / "Forms/endpoints.py"
    edited.write_bytes(b"my code")
    deleted = project / "Layout/endpoints.py"
    deleted.unlink()
    collision = project / "Forms/new.py"
    collision.write_bytes(b"user")
    for path in ["config/local.yaml", "static/base.css", "user.py"]:
        (project / path).write_bytes(b"keep")
    grid = project / "Grids/endpoints.py"
    grid.write_bytes(grid.read_bytes().replace(b"\n", b"\r\n"))
    files = example._bundle("http://127.0.0.1:7000/Custom/", "Custom")
    files["Grids/endpoints.py"] = b"new grid"
    files["Forms/new.py"] = b"new form"
    files["Forms/added.py"] = b"added"
    del files["Grids/paged.py"]
    monkeypatch.setattr(example, "_bundle", lambda *_: files)
    monkeypatch.setattr(example, "get_flapi_tag", lambda: "1.3.0.0")
    args = ["setup_project", str(project), "--update-examples"]
    before = snapshot(project)
    monkeypatch.setattr(sys, "argv", args + ["--dry-run"])
    main()
    output = capsys.readouterr().out
    for action in ["MODIFIED", "DELETED", "RETIRED", "NEW", "UPDATE"]:
        assert action in output
    assert snapshot(project) == before
    monkeypatch.setattr(sys, "argv", args)
    main()
    assert grid.read_bytes() == b"new grid"
    assert edited.read_bytes() == b"my code"
    assert collision.read_bytes() == b"user"
    assert (project / "Forms/added.py").read_bytes() == b"added"
    assert not deleted.exists()
    sources = ExampleSources(project)
    for group, version in [("Forms", "1.2.0.0"), ("Grids", "1.3.0.0")]:
        sources.register("/demo", group, None)
        assert f"/{version}/examples/{group}/endpoints.py" in sources.links(
            "/demo"
        )
    before = snapshot(project)
    monkeypatch.setattr(sys, "argv", args + ["--force", "--dry-run"])
    main()
    assert snapshot(project) == before
    assert "RESTORE" in capsys.readouterr().out
    monkeypatch.setattr(sys, "argv", args + ["--force"])
    main()
    assert deleted.exists()
    assert edited.read_bytes() == files["Forms/endpoints.py"]
    assert collision.read_bytes() == b"new form"
    assert (project / "Grids/paged.py").exists()
    for path in ["config/local.yaml", "static/base.css", "user.py"]:
        assert (project / path).read_bytes() == b"keep"


def test_force_without_manifest(tmp_path):
    project = tmp_path / "demo"
    example.create_example(project)
    (project / MANIFEST).unlink()
    with pytest.raises(ValueError, match="--force"):
        example.update_examples(project)
    example.update_examples(project, force=True)
    assert "app.py" in json.loads((project / MANIFEST).read_bytes())["files"]


def test_links_never_overwritten(tmp_path):
    project = tmp_path / "demo"
    example.create_example(project)
    path = project / "Layout"
    path.rename(tmp_path / "outside")
    try:
        path.symlink_to(tmp_path / "outside", target_is_directory=True)
    except OSError:
        pytest.skip("Directory symlinks unavailable")
    (project / "app.py").write_bytes(b"preserve")
    with pytest.raises(ValueError, match="linked"):
        example.update_examples(project, force=True)
    assert (project / "app.py").read_bytes() == b"preserve"


def test_markdown_and_sources(tmp_path, monkeypatch):
    project = tmp_path / "demo"
    monkeypatch.setattr(example, "get_flapi_tag", lambda: "1.2.0.0")
    example.create_example(project, prefix="Demo")
    monkeypatch.chdir(project)
    monkeypatch.syspath_prepend(str(project))
    for name in ["Layout", "Layout.endpoints"]:
        monkeypatch.delitem(sys.modules, name, raising=False)
    for name, value in [
        ("address_set", set()),
        ("endpoints", {}),
        ("api_docs", {}),
    ]:
        monkeypatch.setattr(routing.URLreg, name, value)
    monkeypatch.setattr(routing, "HTML_DOCS", {})
    flapi.initialize({"app_type": "fastapi", "proxy_prefix": "Demo"})
    routing.ROUTING_PROVIDER.example_sources = ExampleSources(project)
    handler = runpy.run_path("Layout/endpoints.py")["markdown_endpoint"]
    flapi.register_endpoint(
        "Layout", "Markdown Endpoint", handler, ep_description="Demo"
    )
    _register_core_routes()
    client = TestClient(flapi.get_flapi().get_app())
    index = client.get("/Demo/").text
    for theme in ["light", "dark", "system"]:
        client.cookies.set("flapi_theme", theme)
        response = client.get("/Demo/Layout/Markdown_Endpoint")
        assert response.status_code == 200
        body = response.text
        assert body.count('id="flapi-markdown-style"') == 1
        assert "<table>" in body and "<blockquote>" in body
        assert ("--md-text: #e6edf3" in body) == (theme != "light")
        assert ("@media (prefers-color-scheme: dark)" in body) == (
            theme == "system"
        )
        for ref in ["main", "1.2.0.0"]:
            path = f"/blob/{ref}/examples/Layout/endpoints.py"
            assert path in body and path in index
