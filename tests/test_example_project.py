"""Exercise the example installer without network access."""

import runpy
import sys

import pytest
import yaml
from fastapi.testclient import TestClient

import ionbus_flapi as flapi
from ionbus_flapi import example_project as example
from ionbus_flapi import setup_assets as assets
from ionbus_flapi.app import _register_core_routes
from ionbus_flapi.routing import URLreg
from ionbus_flapi.setup_project import main


def test_bundled_example(tmp_path, monkeypatch):
    project = tmp_path / "demo"
    monkeypatch.setattr(assets, "urlopen", lambda *a, **kw: pytest.fail())
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "setup_project",
            str(project),
            "--example",
            "--prefix",
            "Demo",
            "--port",
            "8123",
        ],
    )
    main()
    guide = (project / "README.md").read_text(encoding="utf-8")
    assert "https://localhost:8443/Demo/Grids/WhoAmI" in guide
    assert "http://127.0.0.1:8123/Demo/Grids/EditPositions" in guide
    assert "http://127.0.0.1:8123/Demo/Grids/SavedSettings" in guide
    assert "http://127.0.0.1:8123/Demo/Grids/Downloads" in guide
    assert "http://127.0.0.1:8123/Demo/Forms/AccountReport" in guide
    assert "http://127.0.0.1:8123/Demo/LiveData/dashboard" in guide
    assert "http://127.0.0.1:8123/Demo/LiveData/verified_pnl" in guide
    assert "http://127.0.0.1:8123/Demo/LiveData/live_tree" in guide
    assert "http://127.0.0.1:8123/Demo/LiveData/live_plots" in guide
    for route in ("LiveData/opening", "LiveData/reports",
                  "LiveData/dynamic_tree", "Grids/PagedOrders"):
        assert f"http://127.0.0.1:8123/Demo/{route}" in guide
    assert "http://127.0.0.1:8123/Demo/DailyData/positions" in guide
    logo = project / "static/images/ionbus_flapi.png"
    assert logo.read_bytes() == (example.EXAMPLES / "ionbus_flapi.png").read_bytes()
    for name in ("README.md", "themes.md"):
        source = example.EXAMPLES / "docs" / name
        copy = project / "static/docs" / name
        assert copy.read_bytes() == source.read_bytes()
        assert not copy.samefile(source)
    assert (project / "static/base.css").exists()
    assert not (project / "static/flapi-assets").exists()
    for name in (
        "app.py",
        "Forms/endpoints.py",
        "Forms/account_report.py",
        "Grids/edit_positions.py",
        "Grids/downloads.py",
        "Grids/paged.py",
        "LiveData/startup.py",
        "DailyData/endpoints.py",
        "DailyData/daily.py",
        "LiveData/reports.py",
        "LiveData/dashboard.py",
        "LiveData/verified_pnl.py",
        "sampleData/l2Frames.pkl.gz",
        "sampleData/equity.parquet",
        "sampleData/to_color_data.parquet",
        "sampleData/example_positions.parquet",
        "sampleData/treegrid_data.csv",
    ):
        original = example.EXAMPLES / name
        assert (project / name).read_bytes() == original.read_bytes()
        assert not (project / name).samefile(original)
    assert not list(project.rglob("__pycache__"))
    assert {p.parent.name for p in project.glob("*/endpoints.py")} == {
        "Forms",
        "Grids",
        "Layout",
        "Plots",
        "LiveData",
        "APIs",
        "Dash",
        "DailyData",
    }
    config = yaml.safe_load((project / "config/local.yaml").read_text())
    assert {
        k: config[k]
        for k in ("app_type", "port", "proxy_prefix", "host", "use_proxy")
    } == {
        "app_type": "fastapi",
        "port": 8123,
        "proxy_prefix": "Demo",
        "host": "127.0.0.1",
        "use_proxy": False,
    }

    assert "shutdown_code" not in config
    assert config["asset_source"] == "auto"
    assert "jqx_local" not in config and "plotly_local" not in config


def test_existing_destination_is_untouched(tmp_path):
    original = tmp_path / "app.py"
    original.write_text("original")
    with pytest.raises(FileExistsError):
        example.create_example(tmp_path)
    assert original.read_text() == "original"


def test_optional_assets_and_retry(tmp_path, monkeypatch):
    project = tmp_path / "demo"
    calls = []

    def install(folder, **selected):
        assert (folder / "app.py").is_file()
        calls.append((folder, selected))
        if len(calls) == 1:
            raise OSError("download failed")

    monkeypatch.setattr(assets, "setup_assets", install)
    monkeypatch.setattr(
        sys,
        "argv",
        ["setup_project", str(project), "--example", "--local-assets"],
    )
    with pytest.raises(SystemExit, match="ionbus_flapi.download_javascript"):
        main()
    assert (project / "static/base.css").exists()
    assert (project / "config/local.yaml").exists()
    monkeypatch.setattr(sys, "argv", ["download_javascript", str(project)])
    assets.main()
    assert calls == [(project, {}), (project, {})]


def test_empty_project_serves_hello(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, "argv", ["setup_project", "my_app", "--empty"])
    main()
    assert "http://127.0.0.1:5080/My_App/Main/Hello" in capsys.readouterr().out
    monkeypatch.chdir(tmp_path / "my_app")
    project = tmp_path / "my_app"
    assert (project / "Main/__init__.py").is_file()
    assert "def hello(" in (project / "Main/endpoints.py").read_text()
    assert "def hello(" not in (project / "app.py").read_text()
    monkeypatch.syspath_prepend(str(project))
    monkeypatch.delitem(sys.modules, "Main", raising=False)
    monkeypatch.delitem(sys.modules, "Main.endpoints", raising=False)
    config = yaml.safe_load((project / "config/local.yaml").read_text())
    assert config["app_type"] == "fastapi"
    assert config["host"] == "127.0.0.1"
    assert config["asset_source"] == "auto"
    assert config["port"] == 5080
    assert (project / "static/base.css").is_file()
    assert not (project / "Sample").exists()
    assert not (project / "sampleData").exists()

    monkeypatch.setattr(URLreg, "address_set", set())
    monkeypatch.setattr(URLreg, "endpoints", {})
    monkeypatch.setattr(URLreg, "api_docs", {})
    monkeypatch.setattr(sys, "argv", ["app.py", "config/local.yaml"])
    monkeypatch.setattr(flapi, "serve", _register_core_routes)
    runpy.run_path("app.py", run_name="__main__")
    client = TestClient(flapi.get_flapi().get_app())
    assert 'href="/My_App/Main/Hello"' in client.get("/My_App/").text
    assert "Hello from Flapi!" in client.get("/My_App/Main/Hello").text


def test_empty_and_example_are_exclusive(tmp_path, monkeypatch):
    project = tmp_path / "demo"
    monkeypatch.setattr(
        sys, "argv", ["setup_project", str(project), "--empty", "--example"]
    )
    with pytest.raises(SystemExit) as exc:
        main()
    assert exc.value.code == 2
    assert not project.exists()
