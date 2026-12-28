"""Source links for the bundled example server."""

from __future__ import annotations

import inspect
import json
import logging
import re
import subprocess
from functools import lru_cache
from html import escape
from pathlib import Path
from typing import Callable
from urllib.parse import quote, unquote

from ionbus_flapi import __version__
from ionbus_flapi.link_examples import EXAMPLES

_REPO = "https://github.com/ionbus/ionbus_flapi/blob"
MANIFEST = ".flapi-examples.json"


@lru_cache(maxsize=1)
def get_flapi_tag() -> str | None:
    """Return the installed release tag or the exact local checkout tag."""
    if __version__ != "0.0.0":
        return __version__
    root = Path(__file__).resolve().parent
    if not (root / ".git").exists():
        return None
    try:
        return (
            subprocess.check_output(
                [
                    "git",
                    "describe",
                    "--tags",
                    "--exact-match",
                    "--match",
                    "[0-9]*",
                ],
                cwd=root,
                text=True,
                stderr=subprocess.DEVNULL,
                timeout=2,
            ).strip()
            or None
        )
    except (OSError, subprocess.SubprocessError):
        return None


def read_manifest(project: Path) -> dict:
    """Validate shared update and source metadata before using it."""
    try:
        record = json.loads((project / MANIFEST).read_bytes())
    except FileNotFoundError as exc:
        raise ValueError(
            f"Missing {MANIFEST}. Create a copy with --example."
        ) from exc
    except ValueError as exc:
        raise ValueError(f"Invalid JSON in {MANIFEST}") from exc
    files = record.get("files") if isinstance(record, dict) else None
    if not isinstance(files, dict) or "app.py" not in files:
        raise ValueError(f"Invalid file list in {MANIFEST}")
    for name, item in files.items():
        if (
            not isinstance(item, dict)
            or not isinstance(item.get("sha256"), str)
            or not re.fullmatch(r"[0-9a-f]{64}", item["sha256"])
            or (
                item.get("version") is not None
                and not isinstance(item["version"], str)
            )
        ):
            raise ValueError(f"Invalid entry for {name} in {MANIFEST}")
    return record


class ExampleSources:
    """Keep copied examples tied to their original release across upgrades."""

    def __init__(self, project: Path):
        self.versions = None
        self.tag = None
        try:
            if (project / MANIFEST).exists():
                self.versions = read_manifest(project)["files"]
            elif (
                project.resolve() == EXAMPLES.resolve()
                or (project / "sampleData").resolve()
                == (EXAMPLES / "sampleData").resolve()
            ):
                self.tag = get_flapi_tag()
        except (OSError, ValueError) as exc:
            logging.getLogger(__name__).warning(
                "Skipping numbered example links. %s", exc
            )
        self.bundled = {
            module.relative_to(EXAMPLES).as_posix()
            for module in EXAMPLES.glob("*/*.py")
        }
        self.files: dict[str, str] = {}

    def register(
        self, address: str, group: str, func: Callable | None
    ) -> None:
        """Prefer the handler module, falling back to the registration file."""
        filename = "endpoints.py"
        if func is not None:
            try:
                path = Path(inspect.getsourcefile(inspect.unwrap(func)) or "")
            except (TypeError, ValueError):
                path = Path()
            if path.parent.name == group and path.suffix == ".py":
                filename = path.name
        self.files[address.rstrip("/")] = f"{group}/{filename}"

    def links(self, address: str) -> str:
        path = self.files.get(unquote(address).rstrip("/"))
        if not path:
            return ""
        tag = self.tag
        if self.versions is not None:
            if path not in self.versions:
                return ""
            tag = self.versions[path].get("version")
        refs = ["main"] if path in self.bundled else []
        if isinstance(tag, str) and re.fullmatch(r"[0-9]+(?:\.[0-9]+)+", tag):
            refs.insert(0, tag)
        if not refs:
            return ""
        links = [
            f'<a href="{_REPO}/{ref}/examples/{quote(path)}" '
            f'target="_blank" rel="noopener noreferrer">{ref}</a>'
            for ref in refs
        ]
        return "<small>GitHub · " + " · ".join(links) + "</small>"

    def introduction(self) -> str:
        version = __version__ if __version__ != "0.0.0" else "development"
        return (
            f"<p>Flapi {escape(version)} · "
            "Open an example’s source on GitHub in a new tab. "
            "The numbered link shows the original release. "
            "<code>main</code> shows the latest code.</p>"
        )
