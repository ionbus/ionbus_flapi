"""Exercise local setup without network access."""

import base64
import hashlib
import io
import json
import tarfile

import pytest

from ionbus_flapi import setup_assets as assets
from ionbus_flapi.app import initialize
from ionbus_flapi.page import FlapiPage
from ionbus_flapi.setup_project import setup_project


@pytest.fixture
def registry(monkeypatch):
    responses = {}
    for package, prefix, files in assets.PACKAGES.values():
        data = io.BytesIO()
        with tarfile.open(fileobj=data, mode="w:gz") as archive:
            for name in files:
                item = tarfile.TarInfo("package/" + prefix + name)
                item.size = 4
                archive.addfile(item, io.BytesIO(b"test"))
        raw = data.getvalue()
        digest = base64.b64encode(hashlib.sha512(raw).digest()).decode()
        base = f"{assets.REGISTRY}/{package}"
        responses[f"{base}/latest"] = json.dumps(
            {
                "version": "1.2.3",
                "dist": {"integrity": "sha512-" + digest},
            }
        ).encode()
        responses[f"{base}/-/{package}-1.2.3.tgz"] = raw
    monkeypatch.setattr(
        assets, "urlopen", lambda url, timeout: io.BytesIO(responses[url])
    )
    return responses


def test_local_project(tmp_path, monkeypatch, registry):
    project = tmp_path / "demo"
    setup_project(str(project), local_assets=True)
    monkeypatch.chdir(project)
    initialize("config/linux.yaml")
    page = FlapiPage("Local")
    page.jqx_headers = True
    headers = page._get_headers()
    assert "https://" not in headers
    for name in (
        "jquery.min.js",
        "plotly.min.js",
        "jqx-all.js",
        "jqx.base.css",
    ):
        assert name in headers
    assert headers.count("/Demo/static/flapi-assets/") == 5

    initialize({"app_type": "fastapi", "local_assets": False})
    assert "ajax.googleapis.com" in page._get_headers()


def test_preserve_existing_project(tmp_path, registry):
    static = tmp_path / "static"
    static.mkdir()
    css = static / "base.css"
    css.write_text("custom")
    target = assets.setup_assets(tmp_path)
    jquery = target / "jquery/jquery.min.js"
    jquery.unlink()
    assert assets.setup_assets(tmp_path) == target
    assert jquery.read_bytes() == b"test"
    assert css.read_text() == "custom"
    assert (static / "themes/system.css").is_file()

    marker = target.parent / "active"
    registry[f"{assets.REGISTRY}/jquery/-/jquery-1.2.3.tgz"] = b"broken"
    with pytest.raises(ValueError, match="Integrity"):
        assets.setup_assets(tmp_path)
    assert marker.read_text() == target.name
    assert jquery.read_bytes() == b"test"


def test_default_setup_without_downloads(tmp_path, monkeypatch):
    monkeypatch.setattr(assets, "urlopen", lambda *a, **kw: pytest.fail())
    setup_project(str(tmp_path / "plain"))
    static = tmp_path / "plain/static"
    assert (static / "base.css").is_file()
    assert not (static / "flapi-assets").exists()
