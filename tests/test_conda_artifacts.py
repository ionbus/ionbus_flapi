"""Exercise release validation without invoking the upload client."""

import re
import sys
from pathlib import Path
from unittest.mock import patch

import pytest

from ionbus_flapi.scripts import conda_artifacts


def test_release_packages_match_recipe():
    recipe = Path(__file__).resolve().parents[1] / "conda-recipe/meta.yaml"
    names = re.findall(
        r"^  - name: (\S+)$", recipe.read_text(encoding="utf-8"), re.M
    )
    assert tuple(names) == conda_artifacts.PACKAGES


def test_verify_and_upload(tmp_path, monkeypatch):
    root = tmp_path / "build !test! ^ files"
    directory = root / "noarch"
    directory.mkdir(parents=True)
    monkeypatch.setenv("CONDA_BLD_DIR", str(root))
    monkeypatch.setenv("GIT_DESCRIBE_TAG", "1.2.3")
    monkeypatch.setattr(sys, "argv", ["conda_artifacts.py"])

    paths = []
    for name in conda_artifacts.PACKAGES:
        path = directory / f"{name}-1.2.3-0.conda"
        path.touch()
        paths.append(path)
    (directory / "ionbus-flapi-1.2.30-0.conda").touch()

    with patch.object(conda_artifacts.subprocess, "run") as run:
        conda_artifacts.main()
        run.assert_not_called()
        sys.argv.append("--upload")
        conda_artifacts.main()
        run.assert_called_once_with(
            [
                "anaconda",
                "-s",
                "anaconda.org",
                "upload",
                "-u",
                "ionbus",
                *paths,
            ],
            check=True,
        )
        run.reset_mock()
        alternate = directory / "ionbus-flapi-flask-dash-1.2.3-1.tar.bz2"
        alternate.touch()
        with pytest.raises(SystemExit):
            conda_artifacts.main()
        alternate.unlink()
        paths[-1].unlink()
        with pytest.raises(SystemExit):
            conda_artifacts.main()
        run.assert_not_called()
