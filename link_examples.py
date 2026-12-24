"""Link examples from a Flapi Git submodule into a development server."""

from __future__ import annotations

import argparse
import os
import subprocess
from pathlib import Path

EXAMPLES = Path(__file__).resolve().with_name("examples")
WINDOWS = os.name == "nt"


def _is_submodule(package: Path) -> bool:
    """Verify the imported package itself is the root of a Git submodule."""
    if not (package / ".git").exists():
        return False
    try:
        result = subprocess.run(
            [
                "git",
                "rev-parse",
                "--show-prefix",
                "--show-superproject-working-tree",
            ],
            cwd=package,
            capture_output=True,
            check=True,
        )
    except FileNotFoundError as exc:
        raise FileNotFoundError(
            "Git was not found on PATH. Install Git to link examples."
        ) from exc
    except subprocess.CalledProcessError as exc:
        lines = (
            (exc.stderr or b"").decode(errors="replace").strip().splitlines()
        )
        detail = (
            lines[0] if lines else f"Git exited with code {exc.returncode}"
        )
        raise OSError(
            f"Cannot verify submodule at {package}: {detail}"
        ) from exc

    # Git reports an empty prefix at the worktree root. Only a submodule
    # has a superproject. Neither check depends on Git's path syntax.
    lines = result.stdout.splitlines()
    return len(lines) == 2 and not lines[0] and bool(lines[1])


def _link(target: Path, link: Path) -> None:
    # Checkout links can move with the repository. External links must
    # survive the installer renaming its temporary project directory.
    source = (
        target.relative_to(link.parent)
        if target.is_relative_to(link.parent)
        else target
    )
    try:
        link.symlink_to(source, target_is_directory=True)
    except OSError as exc:
        if not WINDOWS:
            raise
        # Pass paths as quoted environment variables so spaces and shell
        # metacharacters in installation paths are treated as data.
        result = subprocess.run(
            'cmd.exe /d /v:off /c mklink /J "%FLAPI_LINK%" "%FLAPI_TARGET%"',
            env={
                **os.environ,
                "FLAPI_LINK": str(link),
                "FLAPI_TARGET": str(target),
            },
            check=False,
        )
        if result.returncode:
            raise OSError(
                f"Could not create junction {link} to {target}"
            ) from exc


def ensure_links(root: Path) -> None:
    """Check every destination before creating any missing links."""
    if not _is_submodule(EXAMPLES.parent):
        raise PermissionError(
            "Linking requires ionbus_flapi to be a Git submodule "
            "and Git to be available. Use --example without --link "
            "to create an independent copy."
        )
    root = root.resolve(strict=True)
    endpoints = sorted(EXAMPLES.glob("*/endpoints.py"))
    if not endpoints:
        raise FileNotFoundError(f"No example endpoints under {EXAMPLES}")
    targets = [endpoint.parent for endpoint in endpoints]
    targets.append(EXAMPLES / "sampleData")
    missing = []
    for target in targets:
        link = root / target.name
        if not target.is_dir():
            raise FileNotFoundError(f"Missing {target}")
        if link.exists() and link.samefile(target):
            continue
        if os.path.lexists(link):
            raise FileExistsError(
                f"Move {link} aside before linking it to {target}"
            )
        missing.append((target, link))
    for target, link in missing:
        _link(target, link)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", nargs="?", type=Path, default=Path.cwd())
    args = parser.parse_args()
    try:
        ensure_links(args.directory)
    except OSError as exc:
        parser.exit(1, f"Could not link examples: {exc}\n")
    print(f"Linked example groups and sampleData to {EXAMPLES}")


if __name__ == "__main__":
    main()
