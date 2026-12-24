"""Exercise the example installer without network access or executing downloads."""

import json
import sys

import pytest
import yaml

from ionbus_flapi import example_project as example
from ionbus_flapi.setup_project import main


def test_bundled_example(tmp_path, monkeypatch):
    project = tmp_path / "demo"
    versions = json.loads(
        (example.EXAMPLES / "asset_versions.json").read_bytes()
    )

    def install(folder, *, announce, **selected):
        assert not project.exists()
        assert selected == versions
        (folder / "static").mkdir()
        (folder / "static/installed").touch()

    monkeypatch.setattr(example, "setup_assets", install)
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
    assert (project / "static/installed").exists()
    for name in (
        "app.py",
        "Forms/endpoints.py",
        "sampleData/l2Frames.pkl.gz",
        "sampleData/equity.pkl.gz",
        "sampleData/to_color_data.pkl.gz",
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


def test_existing_destination_is_untouched(tmp_path):
    original = tmp_path / "app.py"
    original.write_text("original")
    with pytest.raises(FileExistsError):
        example.create_example(tmp_path)
    assert original.read_text() == "original"


def test_partial_download_is_cleaned_up(tmp_path, monkeypatch):
    def fail(*args, **kwargs):
        raise OSError("download failed")

    monkeypatch.setattr(example, "setup_assets", fail)
    with pytest.raises(OSError, match="download failed"):
        example.create_example(tmp_path / "demo")
    assert not list(tmp_path.iterdir())
