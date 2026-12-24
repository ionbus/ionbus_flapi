"""Check example links without requiring Windows symlink privileges."""

import subprocess
import sys
from pathlib import Path

import pytest

from ionbus_flapi import example_project
from ionbus_flapi import link_examples as links
from ionbus_flapi.setup_project import main


def test_repeat_setup(tmp_path):
    links.ensure_links(tmp_path)
    links.ensure_links(tmp_path)
    for endpoint in links.EXAMPLES.glob("*/endpoints.py"):
        assert (tmp_path / endpoint.parent.name / endpoint.name).samefile(
            endpoint
        )
    assert (tmp_path / "sampleData").samefile(links.EXAMPLES / "sampleData")


def test_linked_server(tmp_path, monkeypatch):
    project = tmp_path / "linked server"
    monkeypatch.setattr(
        example_project, "setup_assets", lambda *args, **kwargs: None
    )
    monkeypatch.setattr(
        sys, "argv", ["setup_project", str(project), "--example", "--link"]
    )
    main()
    assert (project / "config/local.yaml").is_file()
    assert not (project / "app.py").samefile(links.EXAMPLES / "app.py")
    for name in ("Forms", "Grids", "sampleData"):
        assert (project / name).samefile(links.EXAMPLES / name)


def test_link_requires_example(tmp_path, monkeypatch):
    project = tmp_path / "starter"
    monkeypatch.setattr(
        sys, "argv", ["setup_project", str(project), "--link"]
    )
    with pytest.raises(SystemExit) as exc:
        main()
    assert exc.value.code == 2
    assert not project.exists()


def test_conflict_preserves_local_files(tmp_path):
    conflict = tmp_path / "Plots"
    conflict.mkdir()
    (conflict / "mine.py").touch()
    with pytest.raises(FileExistsError, match="Plots"):
        links.ensure_links(tmp_path)
    assert (conflict / "mine.py").exists()
    assert not (tmp_path / "APIs").exists()


def test_windows_junction(tmp_path, monkeypatch):
    target = tmp_path / "package & data" / "Forms"
    link = tmp_path / "Forms"

    def denied(*args, **kwargs):
        raise PermissionError

    def junction(command, *, env, check):
        assert "mklink /J" in command
        assert env["FLAPI_TARGET"] == str(target)
        assert env["FLAPI_LINK"] == str(link)
        return subprocess.CompletedProcess(command, 0)

    monkeypatch.setattr(links, "WINDOWS", True)
    monkeypatch.setattr(Path, "symlink_to", denied)
    monkeypatch.setattr(subprocess, "run", junction)
    links._link(target, link)
