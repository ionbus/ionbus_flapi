"""Check example links without requiring Windows symlink privileges."""

import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from ionbus_flapi import example_project
from ionbus_flapi import link_examples as links
from ionbus_flapi.setup_project import main


@pytest.fixture
def submodule(tmp_path, monkeypatch):
    """Register a local Git submodule without fetching or committing."""
    if not shutil.which("git"):
        pytest.skip("Linking requires Git")
    parent = tmp_path / "source checkout"
    package = parent / "ionbus_flapi"
    for folder in (parent, package):
        subprocess.run(["git", "init", "-q", str(folder)], check=True)
    assert not links._is_submodule(package)
    # The parent's gitlink is what distinguishes a submodule from a clone.
    subprocess.run(
        [
            "git",
            "update-index",
            "--add",
            "--cacheinfo",
            "160000," + "1" * 40 + ",ionbus_flapi",
        ],
        cwd=parent,
        check=True,
    )
    examples = package / "examples"
    shutil.copytree(links.EXAMPLES, examples)
    monkeypatch.setattr(links, "EXAMPLES", examples)
    monkeypatch.setattr(example_project, "EXAMPLES", examples)


@pytest.mark.parametrize("command", ["setup_project", "link_examples"])
def test_installed_package_cannot_link(
    tmp_path, monkeypatch, capsys, command
):
    installed = tmp_path / "site-packages" / "ionbus_flapi" / "examples"
    shutil.copytree(links.EXAMPLES, installed)
    monkeypatch.setattr(links, "EXAMPLES", installed)
    monkeypatch.setattr(example_project, "EXAMPLES", installed)
    project = tmp_path / "demo"
    args = [command, str(project)]
    if command == "setup_project":
        args.extend(["--example", "--link"])
    else:
        project.mkdir()
    monkeypatch.setattr(sys, "argv", args)
    with pytest.raises(SystemExit) as exc:
        if command == "setup_project":
            main()
        else:
            links.main()
    assert exc.value.code == 1
    assert "Git submodule" in capsys.readouterr().err
    if command == "setup_project":
        assert not project.exists()
    else:
        assert not list(project.iterdir())


def test_repeat_setup(tmp_path, submodule):
    links.ensure_links(tmp_path)
    links.ensure_links(tmp_path)
    for endpoint in links.EXAMPLES.glob("*/endpoints.py"):
        assert (tmp_path / endpoint.parent.name / endpoint.name).samefile(
            endpoint
        )
    assert (tmp_path / "sampleData").samefile(links.EXAMPLES / "sampleData")


def test_linked_server(tmp_path, monkeypatch, submodule):
    project = tmp_path / "linked server"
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


def test_conflict_preserves_local_files(tmp_path, submodule):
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


@pytest.mark.parametrize(
    "output, expected",
    [
        (b"\r\nC:/repo\r\n", True),
        (b"\n/cygdrive/c/repo\n", True),
        (b"\n/c/repo\n", True),
        (b"nested/\n/c/repo\n", False),
        (b"\n", False),
    ],
)
def test_git_path_styles(tmp_path, monkeypatch, output, expected):
    (tmp_path / ".git").touch()

    def git(command, **kwargs):
        assert command[2:] == [
            "--show-prefix",
            "--show-superproject-working-tree",
        ]
        return subprocess.CompletedProcess(command, 0, stdout=output)

    monkeypatch.setattr(subprocess, "run", git)
    assert links._is_submodule(tmp_path) is expected


@pytest.mark.parametrize(
    "failure, message",
    [
        (FileNotFoundError(), "Git was not found on PATH"),
        (
            subprocess.CalledProcessError(
                128, "git", stderr=b"fatal: dubious ownership\nmore details"
            ),
            "fatal: dubious ownership",
        ),
    ],
)
def test_git_diagnostics(tmp_path, monkeypatch, capsys, failure, message):
    (tmp_path / ".git").touch()
    monkeypatch.setattr(links, "EXAMPLES", tmp_path / "examples")

    def fail(*args, **kwargs):
        raise failure

    monkeypatch.setattr(subprocess, "run", fail)
    monkeypatch.setattr(sys, "argv", ["link_examples", str(tmp_path)])
    with pytest.raises(SystemExit) as exc:
        links.main()
    assert exc.value.code == 1
    error = capsys.readouterr().err
    assert message in error
    assert "more details" not in error
