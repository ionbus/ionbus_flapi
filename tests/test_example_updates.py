"""Exercise offline refreshes and source links in generated projects."""

from __future__ import annotations

import json
import runpy
import sys
from pathlib import Path
from urllib.parse import urljoin

import pytest
from fastapi.testclient import TestClient

import ionbus_flapi as flapi
from ionbus_flapi import example_project as example
from ionbus_flapi import example_sources, routing
from ionbus_flapi.app import _register_core_routes
from ionbus_flapi.example_sources import MANIFEST, ExampleSources
from ionbus_flapi.setup_project import main


def snapshot(root):
    return {
        p.relative_to(root): p.read_bytes()
        for p in root.rglob("*")
        if p.is_file()
    }


def mock_release(monkeypatch, version):
    monkeypatch.setattr(example_sources, "__version__", version)
    monkeypatch.setattr(example, "get_flapi_tag", lambda: version)


def test_update(tmp_path, monkeypatch, capsys):
    project = tmp_path / "demo"
    mock_release(monkeypatch, "1.2.0.0")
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
    mock_release(monkeypatch, "1.3.0.0")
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
        links = sources.section_links(group)
        assert f"/{version}/examples/{group}/endpoints.py" in links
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


def test_update_adds_and_protects_static_examples(tmp_path):
    project = tmp_path / "demo"
    example.create_example(project)
    manifest = project / MANIFEST
    record = json.loads(manifest.read_bytes())
    docs = "static/docs/README.md"
    logo = "static/images/ionbus_flapi.png"
    custom = "static/docs/themes.md"
    for name in (docs, logo, custom):
        del record["files"][name]
        (project / name).unlink()
    manifest.write_text(json.dumps(record))
    (project / custom).write_bytes(b"my guide")
    example.update_examples(project, dry_run=True)
    assert not (project / logo).exists()
    example.update_examples(project)
    entries = json.loads(manifest.read_bytes())["files"]
    for name in (docs, logo):
        assert name in entries and (project / name).is_file()
    assert (project / custom).read_bytes() == b"my guide"
    (project / docs).write_bytes(b"edited")
    (project / logo).unlink()
    example.update_examples(project)
    assert (project / docs).read_bytes() == b"edited"
    assert not (project / logo).exists()
    example.update_examples(project, force=True, paths=[logo])
    assert (project / logo).is_file()
    assert (project / docs).read_bytes() == b"edited"


def test_checkout_only_links_files_present_at_tag(tmp_path, monkeypatch):
    tag = "1.0.0.123"
    monkeypatch.setattr(example_sources, "__version__", "0.0.0")
    for module in (example, example_sources):
        monkeypatch.setattr(module, "get_flapi_tag", lambda: tag)
    monkeypatch.setattr(
        example_sources.subprocess,
        "check_output",
        lambda *a, **kw: "app.py\0Forms/endpoints.py\0docs/README.md\0",
    )
    project = tmp_path / "demo"
    example.create_example(project)
    files = json.loads((project / MANIFEST).read_bytes())["files"]
    assert files["Grids/endpoints.py"]["version"] is None
    assert files["static/docs/README.md"]["version"] == tag
    for root in (project, example.EXAMPLES):
        sources = ExampleSources(root)
        assert tag in sources.section_links("Forms")
        assert tag not in sources.section_links("Grids")
        assert "/main/" in sources.section_links("Grids")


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
    mock_release(monkeypatch, "1.2.0.0")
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
    handler.__module__ = "Layout.endpoints"
    flapi.register_endpoint(
        "Layout", "Markdown Endpoint", handler, ep_description="Demo"
    )

    def no_module():
        return flapi.FlapiPage(title="Still available")

    no_module.__module__ = None
    flapi.register_endpoint(
        "Layout", "Second", no_module, ep_description="Second example"
    )
    flapi.register_api_endpoint("APIs", "mirror", lambda: {})
    _register_core_routes()
    client = TestClient(flapi.get_flapi().get_app())
    guide_url = "/Demo/markdown/docs/README.md"
    guide = client.get(guide_url)
    link = "../../Layout/Markdown_Endpoint"
    assert f'href="{link}"' in guide.text
    report_url = urljoin(guide_url, link)
    assert report_url == "/Demo/Layout/Markdown_Endpoint"
    index = client.get("/Demo/").text
    api_guide = "/Demo/markdown/docs/api.md"
    assert index.count(f'href="{api_guide}"') == 1
    assert 'href="api.md"' in guide.text
    assert "APIs/client.ipynb" in client.get(api_guide).text
    assert api_guide in index.split("<h2>API Endpoints")[1]
    assert "<h3>APIs" not in index
    assert index.count("<h2>API Endpoints") == 1
    assert index.count("/Demo/APIs/mirror") == 1
    assert index.count("/blob/main/examples/APIs/endpoints.py") == 1
    heading = index.split("<h3>Layout", 1)[1].split("</h3>", 1)[0]
    assert "Second example" in index
    second = client.get("/Demo/Layout/Second")
    assert second.status_code == 200
    assert (
        "Still available" in second.text
        and "example-intro" not in second.text
    )
    assert index.count('target="GitHub"') == 4
    assert 'rel="noopener' not in heading
    assert 'rel="noreferrer' not in heading
    check_page_themes(client, report_url, heading, index)


def test_split_handler_links(tmp_path, monkeypatch):
    project = tmp_path / "demo"
    mock_release(monkeypatch, "1.2.0.0")
    example.create_example(project)
    sources = ExampleSources(project)
    sources.register_page(
        "/Demo/Forms/AccountReport", "Forms.account_report", "Filter A & B"
    )
    intro = sources.page_intro("/Demo/Forms/AccountReport/")
    assert "Filter A &amp; B" in intro
    assert "/blob/1.2.0.0/examples/Forms/account_report.py" in intro
    assert 'target="GitHub"' in intro
    for missing in (None, 42):
        sources.register_page("/Demo/Forms/Unknown", missing, "Unknown")
        assert not sources.page_intro("/Demo/Forms/Unknown")


def check_page_themes(client, report_url, heading, index):
    for theme in ["light", "dark", "system"]:
        client.cookies.set("flapi_theme", theme)
        response = client.get(report_url)
        assert response.status_code == 200
        body = response.text
        assert body.count('id="flapi-markdown-style"') == 1
        assert "<table>" in body and "<blockquote>" in body
        assert "/blob/1.2.0.0/examples/Layout/endpoints.py" in body
        assert body.index("example-intro") < body.index("<table>")
        assert ("--md-text: #e6edf3" in body) == (theme != "light")
        assert ("@media (prefers-color-scheme: dark)" in body) == (
            theme == "system"
        )
        for ref in ["main", "1.2.0.0"]:
            path = f"/blob/{ref}/examples/Layout/endpoints.py"
            assert body.count(path) == 1 and path in heading
            assert index.count(path) == 1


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
    links = sources.section_links("Grids")
    assert "/main/examples/Grids/endpoints.py" in links
    assert links.count("href=") == 1


def test_no_user_links(tmp_path):
    sources = ExampleSources(tmp_path)
    assert not sources.section_links("Custom")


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
    mock_release(monkeypatch, "1.2.0.0")
    example.create_example(project)
    manifest = project / MANIFEST
    before = manifest.read_bytes()
    files = {"app.py": b"new launcher", "README.md": b"new guide"}
    monkeypatch.setattr(example, "_bundle", lambda *_: files)
    mock_release(monkeypatch, "1.3.0.0")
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
