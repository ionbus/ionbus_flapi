"""Check a local Conda build. Only --upload sends verified files."""

import argparse
import os
import subprocess
from pathlib import Path

PACKAGES = (
    "ionbus-flapi",
    "ionbus-flapi-flask",
    "ionbus-flapi-flask-dash",
    "ionbus-flapi-fastapi",
    "ionbus-flapi-robyn",
    "ionbus-flapi-all",
)


def artifacts(root: Path, version: str) -> list[Path]:
    """Require exactly one archive per package at the requested version."""
    directory = root / "noarch"
    files = [
        path
        for path in directory.iterdir()
        if path.is_file() and path.name.endswith((".conda", ".tar.bz2"))
    ]
    result = []
    for package in PACKAGES:
        prefix = f"{package}-{version}-"
        matches = [path for path in files if path.name.startswith(prefix)]
        if len(matches) != 1:
            raise ValueError(
                f"Expected one {package} artifact for {version} in "
                f"{directory}, found {len(matches)}"
            )
        result.append(matches[0])
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--upload", action="store_true")
    args = parser.parse_args()
    try:
        paths = artifacts(
            Path(os.environ["CONDA_BLD_DIR"]), os.environ["GIT_DESCRIBE_TAG"]
        )
    except (KeyError, OSError, ValueError) as exc:
        parser.error(str(exc))

    for path in paths:
        print(f"Verified Conda artifact: {path}")
    if args.upload:
        # Keep paths out of shell expansion, especially in Windows batch.
        subprocess.run(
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


if __name__ == "__main__":
    main()
