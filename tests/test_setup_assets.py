"""Exercise local setup without network access."""

import base64
import hashlib
import io
import json
import runpy
import sys
import tarfile

import pytest

from ionbus_flapi import get_flapi, prepare_asset_url, routing
from ionbus_flapi import setup_assets as assets
from ionbus_flapi.app import initialize
from ionbus_flapi.config import get_app_name, get_config
from ionbus_flapi.errors import InitializationError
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
    jquery = target / "jquery/1.2.3/jquery.min.js"
    jquery.unlink()
    assert assets.setup_assets(tmp_path) == target
    assert jquery.read_bytes() == b"test"
    assert css.read_text() == "custom"
    assert (static / "themes/system.css").is_file()

    marker = target / "versions.json"
    before = marker.read_bytes()
    jquery.unlink()
    registry[f"{assets.REGISTRY}/jquery/-/jquery-1.2.3.tgz"] = b"broken"
    with pytest.raises(ValueError, match="Integrity"):
        assets.setup_assets(tmp_path)
    assert marker.read_bytes() == before
    assert not jquery.exists()


def test_default_setup_without_downloads(tmp_path, monkeypatch):
    monkeypatch.setattr(assets, "urlopen", lambda *a, **kw: pytest.fail())
    setup_project(str(tmp_path / "plain"))
    static = tmp_path / "plain/static"
    assert (static / "base.css").is_file()
    assert not (static / "flapi-assets").exists()


def test_independent_versions_and_yaml_pins(tmp_path, monkeypatch, registry):
    vendor = assets.setup_assets(tmp_path)
    monkeypatch.chdir(tmp_path)
    # Install a newer jQuery and an older Plotly in the same update.
    for package, version in [
        ("jquery", "1.10.0"),
        ("plotly.js-dist-min", "1.1.0"),
    ]:
        base = f"{assets.REGISTRY}/{package}"
        registry[f"{base}/{version}"] = registry[f"{base}/latest"].replace(
            b"1.2.3", version.encode()
        )
        registry[f"{base}/-/{package}-{version}.tgz"] = registry[
            f"{base}/-/{package}-1.2.3.tgz"
        ]
    assets.setup_assets(tmp_path, jquery="1.10.0", plotly="1.1.0")
    assert (vendor / "jquery/1.2.3/jquery.min.js").is_file()
    assert (vendor / "plotly/1.1.0/plotly.min.js").is_file()
    manifest = vendor / "versions.json"
    assert json.loads(manifest.read_text()) == {
        "jquery": "1.10.0",
        "jquery-ui": "1.2.3",
        "jqwidgets": "1.2.3",
        "plotly": "1.2.3",
    }

    # Startup discovers versions without npm or a manifest.
    manifest.unlink()
    registry.clear()
    (vendor / "jquery/10.0.0").mkdir()
    initialize({"app_type": "fastapi", "proxy_prefix": "Demo"})
    page = FlapiPage("Test")
    page.jqx_headers = True
    headers = page._get_headers()
    assert "/Demo/static/flapi-assets/jquery/1.10.0/jquery.min.js" in headers
    assert "/plotly/1.2.3/plotly.min.js" in headers
    assert "/jqwidgets/1.2.3/jqx-all.js" in headers
    assert "/jqwidgets/1.2.3/styles/jqx.base.css" in headers
    assert prepare_asset_url("jquery-ui", "jquery-ui.min.js") == (
        "/Demo/static/flapi-assets/jquery-ui/1.2.3/jquery-ui.min.js"
    )

    config = tmp_path / "app.yaml"
    config.write_text(
        "app_type: fastapi\nasset_versions:\n"
        "  jquery: '1.2.3'\n  jqwidgets: latest\n  plotly: '1.1.0'\n"
    )
    initialize(str(config))
    headers = page._get_headers()
    assert "/jquery/1.2.3/jquery.min.js" in headers
    assert "/plotly/1.1.0/plotly.min.js" in headers
    assert "/jqwidgets/1.2.3/styles/jqx.metrodark.css" in headers


@pytest.mark.parametrize(
    "pins",
    [
        {"jquery": "9.9.9"},
        {"jquery": "../invalid"},
        {"typo": "latest"},
        "invalid",
    ],
)
def test_invalid_pins(tmp_path, monkeypatch, registry, pins):
    assets.setup_assets(tmp_path)
    monkeypatch.chdir(tmp_path)
    with pytest.raises(InitializationError, match="asset_versions"):
        initialize({"app_type": "fastapi", "asset_versions": pins})


def test_download_javascript(tmp_path, monkeypatch, registry):
    monkeypatch.setattr(sys, "argv", ["download_javascript", str(tmp_path)])
    runpy.run_module("ionbus_flapi.download_javascript", run_name="__main__")
    manifest = tmp_path / "static/flapi-assets/versions.json"
    assert json.loads(manifest.read_text()) == dict.fromkeys(
        assets.PACKAGES, "1.2.3"
    )


def test_download_javascript_selects_individual_versions(
    tmp_path, monkeypatch, registry
):
    base = f"{assets.REGISTRY}/jquery"
    registry[f"{base}/3.6.0"] = registry[f"{base}/latest"].replace(
        b"1.2.3", b"3.6.0"
    )
    registry[f"{base}/-/jquery-3.6.0.tgz"] = registry[
        f"{base}/-/jquery-1.2.3.tgz"
    ]
    monkeypatch.setattr(
        sys,
        "argv",
        ["download_javascript", str(tmp_path), "--jquery", "3.6.0"],
    )
    assets.main()
    manifest = tmp_path / "static/flapi-assets/versions.json"
    expected = dict.fromkeys(assets.PACKAGES, "1.2.3")
    expected["jquery"] = "3.6.0"
    assert json.loads(manifest.read_text()) == expected


@pytest.mark.parametrize("backend", ["flask", "fastapi", "robyn"])
def test_failed_pin_preserves_running_app(backend, monkeypatch, tmp_path):
    pytest.importorskip(backend)

    monkeypatch.chdir(tmp_path)
    initialize({"app_type": "fastapi", "port": 8111})
    previous = get_flapi()
    provider = routing.ROUTING_PROVIDER
    with pytest.raises(InitializationError, match="jquery"):
        initialize(
            {
                "app_type": backend,
                "port": 8222,
                "asset_versions": {"jquery": "999.0.0"},
            }
        )
    assert get_flapi() is previous
    assert routing.FLAPI_APP is previous
    assert routing.ROUTING_PROVIDER is provider
    assert get_app_name() == "FastAPI"
    assert get_config("port") == 8111
    assert get_config("_asset_versions") == {}


@pytest.mark.parametrize("backend", ["flask", "fastapi", "robyn"])
def test_flask_static_root_survives_failed_pin(
    tmp_path, monkeypatch, registry, backend
):
    pytest.importorskip(backend)
    launcher = tmp_path / "launcher"
    assets.setup_assets(launcher)
    script = launcher / "app.py"
    script.write_text(
        "from ionbus_flapi import initialize\n"
        "initialize({'app_type': 'flask'})\n"
    )
    monkeypatch.chdir(tmp_path)
    runpy.run_path(str(script), run_name="__main__")
    previous = get_flapi()
    provider = routing.ROUTING_PROVIDER
    with pytest.raises(InitializationError, match="jquery"):
        initialize(
            {
                "app_type": backend,
                "asset_versions": {"jquery": "999.0.0"},
            }
        )
    assert get_flapi() is previous
    assert get_app_name() == "Flask"
    assert routing.FLAPI_APP is previous
    assert routing.ROUTING_PROVIDER is provider
    url = prepare_asset_url("jquery", "jquery.min.js")
    assert "/jquery/1.2.3/" in url
    assert previous.get_app().test_client().get(url).data == b"test"


@pytest.mark.parametrize("missing", [True, False])
def test_optional_jquery_ui(tmp_path, monkeypatch, registry, missing):
    vendor = assets.setup_assets(tmp_path)
    monkeypatch.chdir(tmp_path)
    ui = vendor / "jquery-ui"
    if missing:
        ui.rename(tmp_path / "disabled")
    else:
        (ui / "1.2.3/jquery-ui.min.css").unlink()
    initialize({"app_type": "fastapi"})
    assert "/jquery/1.2.3/" in prepare_asset_url("jquery", "jquery.min.js")
    with pytest.raises(ValueError, match="jquery-ui"):
        prepare_asset_url("jquery-ui", "jquery-ui.min.js")
    for pin in ("latest", "1.2.3"):
        with pytest.raises(InitializationError, match="jquery-ui"):
            initialize(
                {
                    "app_type": "fastapi",
                    "asset_versions": {"jquery-ui": pin},
                }
            )


def test_missing_integrity(tmp_path, registry):
    registry[f"{assets.REGISTRY}/jquery/1.2.3"] = (
        b'{"version":"1.2.3","dist":{}}'
    )
    with pytest.raises(ValueError, match="SHA-512.*jquery 1.2.3"):
        assets.setup_assets(tmp_path, jquery="1.2.3")
    assert not (tmp_path / "static/flapi-assets").exists()


def browser_headers():
    page = FlapiPage("Assets")
    page.jqx_headers = True
    return page._get_headers()


def test_auto_switches_only_after_restart(tmp_path, monkeypatch, registry):
    monkeypatch.chdir(tmp_path)
    messages = []
    monkeypatch.setattr("ionbus_flapi.app.logger.info", messages.append)
    config = {"app_type": "fastapi"}
    initialize(config)
    assert get_config("asset_source") == "auto"
    headers = browser_headers()
    assert "ajax.googleapis.com" in headers
    assert "cdn.plot.ly" in headers
    assert "jqwidgets.com" in headers
    assert "Browser assets: CDN" in messages[-1]
    vendor = assets.setup_assets(tmp_path)
    registry.clear()
    assert browser_headers() == headers
    initialize(config)
    assert "https://" not in browser_headers()
    assert "Browser assets: local" in messages[-1]
    for name in ("jQuery", "jqWidgets", "Plotly"):
        assert f"{name} 1.2.3" in messages[-1]
    (vendor / "plotly/1.2.3/plotly.min.js").unlink()
    initialize({**config, "asset_source": "auto"})
    assert browser_headers() == headers
    assert "local set incomplete" in messages[-1]
    with pytest.raises(
        InitializationError, match="plotly.*download_javascript"
    ):
        initialize({**config, "asset_source": "local"})
    with pytest.raises(InitializationError, match="plotly"):
        initialize({**config, "asset_versions": {"jquery": "1.2.3"}})


def test_explicit_asset_sources(tmp_path, monkeypatch, registry):
    monkeypatch.chdir(tmp_path)
    config = {"app_type": "fastapi", "asset_source": "local"}
    with pytest.raises(InitializationError, match="download_javascript"):
        initialize(config)
    assets.setup_assets(tmp_path)
    registry.clear()
    initialize(config)
    assert "https://" not in browser_headers()
    initialize(
        {
            **config,
            "asset_source": "cdn",
            "asset_versions": {"jquery": "9.9.9"},
            "jqx_local": True,
            "plotly_local": True,
        }
    )
    assert get_config("_asset_versions") == {}
    assert "jqwidgets.com" in browser_headers()
    assert "cdn.plot.ly" in browser_headers()
    assert "ajax.googleapis.com" in browser_headers()
    with pytest.raises(InitializationError, match="asset_source"):
        initialize({**config, "asset_source": "web"})
    assert get_config("asset_source") == "cdn"


def test_legacy_asset_paths(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    initialize(
        {
            "app_type": "fastapi",
            "jqx_local": True,
            "plotly_local": False,
            "plotly_version": "2.0.0",
        }
    )
    headers = browser_headers()
    assert "/static/jqwidgets/jqx-all.js" in headers
    assert "cdn.plot.ly/plotly-2.0.0.min.js" in headers


@pytest.mark.parametrize("folder", ["jqwidgets", "plotly"])
def test_implicit_legacy_assets(tmp_path, monkeypatch, folder):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "static" / folder).mkdir(parents=True)
    initialize({"app_type": "fastapi"})
    assert "/static/jqwidgets/" in browser_headers()
    assert "/static/plotly/plotly-3.3.1.min.js" in browser_headers()
    initialize({"app_type": "fastapi", "asset_source": "auto"})
    assert "cdn.plot.ly" in browser_headers()
