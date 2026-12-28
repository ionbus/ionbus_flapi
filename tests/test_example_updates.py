"""Exercise offline refreshes and source links in generated projects."""

from __future__ import annotations

import json
import runpy
import sys
from pathlib import Path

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
    for path in ["static/base.css", "user.py"]:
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
    assert "WARNING: Forms" in output
    assert "UNCHANGED " not in output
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
    for path in ["static/base.css", "user.py"]:
        assert (project / path).read_bytes() == b"keep"


def test_force_without_manifest(tmp_path):
    project = tmp_path / "demo"
    example.create_example(project)
    (project / MANIFEST).unlink()
    for force in (False, True):
        with pytest.raises(ValueError, match="Missing"):
            example.update_examples(project, force=force)
    assert not (project / MANIFEST).exists()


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


@pytest.mark.parametrize(
    "bad", ["{", "[]", "{}", '{"files":{"app.py":{"sha256":"bad"}}}']
)
def test_corrupt_manifest(tmp_path, bad, caplog):
    project = tmp_path / "demo"
    example.create_example(project)
    (project / MANIFEST).write_text(bad)
    with pytest.raises(ValueError, match="Invalid"):
        example.update_examples(project, force=True)
    sources = ExampleSources(project)
    assert "Skipping numbered" in caplog.text
    sources.register("/grid", "Grids", None)
    links = sources.links("/grid")
    assert "/main/examples/Grids/endpoints.py" in links
    assert links.count("href=") == 1


def test_no_user_links(tmp_path):
    sources = ExampleSources(tmp_path)
    sources.register("/custom", "Custom", None)
    assert not sources.links("/custom")


def test_selective_force(tmp_path, monkeypatch, capsys):
    project = tmp_path / "demo"
    example.create_example(project)
    grid = project / "Grids/endpoints.py"
    helper = project / "Grids/paged.py"
    form = project / "Forms/endpoints.py"
    helper.unlink()
    grid.write_bytes(b"edited")
    form.write_bytes(b"edited")
    args = ["setup_project", str(project), "--update-examples", "--force"]
    before = snapshot(project)
    monkeypatch.setattr(sys, "argv", args + ["Grids", "../invalid"])
    with pytest.raises(SystemExit):
        main()
    monkeypatch.setattr(sys, "argv", args + ["Grids", "--dry-run"])
    main()
    assert snapshot(project) == before
    monkeypatch.setattr(sys, "argv", args + [r"Grids\paged.py"])
    main()
    assert "WARNING: Grids" in capsys.readouterr().out
    assert helper.is_file()
    assert grid.read_bytes() == form.read_bytes() == b"edited"
    monkeypatch.setattr(sys, "argv", args + ["Grids"])
    main()
    assert (
        grid.read_bytes()
        == (example.EXAMPLES / "Grids/endpoints.py").read_bytes()
    )
    assert form.read_bytes() == b"edited"


def test_current_url(tmp_path):
    project = tmp_path / "demo"
    example.create_example(project)
    (project / "config/local.yaml").write_text(
        "port: 9999\nproxy_prefix: Foo\n"
    )
    example.update_examples(project)
    assert (
        project / "config/local.yaml"
    ).read_text() == "port: 9999\nproxy_prefix: Foo\n"
    guide = (project / "README.md").read_text(encoding="utf-8")
    assert "http://127.0.0.1:9999/Foo/" in guide
    assert "https://localhost:8443/Foo/" in guide


def test_read_only_preflight(tmp_path, monkeypatch):
    project = tmp_path / "demo"
    example.create_example(project)
    launcher = project / "app.py"
    guide = project / "README.md"
    launcher.write_bytes(b"edited")
    guide.write_bytes(b"edited")
    guide.chmod(0o444)
    try:
        with pytest.raises(PermissionError, match="read-only.*README.md"):
            example.update_examples(project, force=True)
        assert launcher.read_bytes() == b"edited"
    finally:
        guide.chmod(0o644)
    example.update_examples(project, force=True)
    monkeypatch.setattr(
        example, "_publish", lambda *_: pytest.fail("no-op update")
    )
    example.update_examples(project, force=True)


def test_interrupted_update(tmp_path, monkeypatch):
    project = tmp_path / "demo"
    monkeypatch.setattr(example, "get_flapi_tag", lambda: "1.2.0.0")
    example.create_example(project)
    manifest = project / MANIFEST
    before = manifest.read_bytes()
    files = {"app.py": b"new launcher", "README.md": b"new guide"}
    monkeypatch.setattr(example, "_bundle", lambda *_: files)
    monkeypatch.setattr(example, "get_flapi_tag", lambda: "1.3.0.0")
    replace = Path.replace

    def interrupted(self, target):
        if target.name == "README.md":
            raise PermissionError("locked")
        return replace(self, target)

    with monkeypatch.context() as patch:
        patch.setattr(Path, "replace", interrupted)
        with pytest.raises(PermissionError, match="README.md"):
            example.update_examples(project)
    assert manifest.read_bytes() == before
    assert (project / "app.py").read_bytes() == b"new launcher"
    example.update_examples(project)
    assert (project / "README.md").read_bytes() == b"new guide"
    entries = json.loads(manifest.read_bytes())["files"]
    for name in files:
        assert entries[name]["version"] == "1.3.0.0"
