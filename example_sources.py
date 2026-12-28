"""Source links for the bundled example server."""

from __future__ import annotations

import inspect
import json
import re
import subprocess
from functools import lru_cache
from html import escape
from pathlib import Path
from typing import Callable
from urllib.parse import quote, unquote

from ionbus_flapi import __version__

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


class ExampleSources:
    """Keep copied examples tied to their original release across upgrades."""

    def __init__(self, project: Path):
        marker = project / MANIFEST
        self.versions = None
        if marker.is_file():
            self.versions = json.loads(marker.read_bytes())["files"]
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
        if self.versions is not None and path not in self.versions:
            return ""
        refs = ["main"]
        tag = (
            get_flapi_tag()
            if self.versions is None
            else self.versions.get(path, {}).get("version")
        )
        if isinstance(tag, str) and re.fullmatch(r"[0-9]+(?:\.[0-9]+)+", tag):
            refs.insert(0, tag)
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
