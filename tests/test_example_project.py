"""Exercise the example installer without network access."""

import sys

import pytest
import yaml

from ionbus_flapi import example_project as example
from ionbus_flapi import setup_assets as assets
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
    assert "http://127.0.0.1:8123/Demo/Grids/EditPositions" in guide
    assert "http://127.0.0.1:8123/Demo/Grids/SavedSettings" in guide
    assert "http://127.0.0.1:8123/Demo/Grids/Downloads" in guide
    assert "http://127.0.0.1:8123/Demo/Forms/AccountReport" in guide
    assert "http://127.0.0.1:8123/Demo/LiveData/dashboard" in guide
    assert "http://127.0.0.1:8123/Demo/LiveData/verified_pnl" in guide
    assert "http://127.0.0.1:8123/Demo/LiveData/live_tree" in guide
    assert "http://127.0.0.1:8123/Demo/LiveData/live_plots" in guide
    assert (project / "static/base.css").exists()
    assert not (project / "static/flapi-assets").exists()
    for name in (
        "app.py",
        "Forms/endpoints.py",
        "Forms/account_report.py",
        "Grids/edit_positions.py",
        "Grids/downloads.py",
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
    assert config["jqx_local"] is False
    assert config["plotly_local"] is False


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
