"""Exercise the example installer without network access or executing downloads."""

import io
import json
import sys

import pytest
import yaml

from ionbus_flapi import example_project as example
from ionbus_flapi.setup_project import main


def test_public_example(tmp_path, monkeypatch):
    project = tmp_path / "demo"
    sha = "a" * 40
    root = f"https://raw.githubusercontent.com/{example.REPOSITORY}/{sha}/"
    versions = dict.fromkeys(example.PACKAGES, "1.2.3")
    paths = []

    def fetch(url, timeout):
        if (
            url
            == f"https://api.github.com/repos/{example.REPOSITORY}/commits/main"
        ):
            return io.BytesIO(json.dumps({"sha": sha}).encode())
        assert url.startswith(root)
        path = url.removeprefix(root)
        paths.append(path)
        if path == "static/flapi-assets/active":
            return io.BytesIO(b"1.2.3")
        if path == "static/flapi-assets/1.2.3/versions.json":
            return io.BytesIO(json.dumps(versions).encode())
        if path == "config/macos_fastapi.yaml":
            return io.BytesIO(b"host: 0.0.0.0\nshutdown_code: '5050'\n")
        return io.BytesIO(path.encode())

    def install(folder, *, announce, **selected):
        assert not project.exists()
        assert selected == versions
        (folder / "static/installed").touch()

    monkeypatch.setattr(example, "urlopen", fetch)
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
    assert (
        project / "sampleData/l2Frames.pkl.gz"
    ).read_bytes() == b"sampleData/l2Frames.pkl.gz"
    assert (project / "app.py").is_file()
    assert {p.parent.name for p in project.glob("*/endpoints.py")} == {
        "Forms",
        "Grids",
        "Layout",
        "Plots",
        "LiveData",
        "APIs",
        "Dash",
    }
    assert not any(
        p.startswith("ionbus_flapi/") or p.endswith(".js") for p in paths
    )
    config = yaml.safe_load((project / "config/local.yaml").read_text())
    assert config == {
        "app_type": "fastapi",
        "port": 8123,
        "proxy_prefix": "Demo",
        "host": "127.0.0.1",
        "use_proxy": False,
    }


def test_existing_destination_is_untouched(tmp_path, monkeypatch):
    monkeypatch.setattr(example, "urlopen", lambda *a, **kw: pytest.fail())
    original = tmp_path / "app.py"
    original.write_text("original")
    with pytest.raises(FileExistsError):
        example.create_example(tmp_path)
    assert original.read_text() == "original"


def test_partial_download_is_cleaned_up(tmp_path, monkeypatch):
    def fetch(url, timeout):
        if url.endswith("/app.py"):
            return io.BytesIO(b"partial")
        raise OSError("download failed")

    monkeypatch.setattr(example, "urlopen", fetch)
    with pytest.raises(OSError, match="APIs/endpoints.py"):
        example.create_example(tmp_path / "demo", ref="b" * 40)
    assert not list(tmp_path.iterdir())


def test_checkout_before_asset_manifest(tmp_path, monkeypatch):
    source = tmp_path / "checkout"
    for path in (*example.EXAMPLE_FILES, "config/macos_fastapi.yaml"):
        file = source / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text("{}")
    project = tmp_path / "example"

    def install(folder, *, announce, **versions):
        assert set(versions) == set(example.PACKAGES)
        assert all(example.VERSION.fullmatch(v) for v in versions.values())

    monkeypatch.setattr(example, "setup_assets", install)
    monkeypatch.setattr(example, "urlopen", lambda *a, **kw: pytest.fail())
    example.create_example(project, source=source)
    assert (project / "config/local.yaml").exists()
