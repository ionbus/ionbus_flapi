"""Source links for the bundled example server."""

from __future__ import annotations

import json
import logging
import re
import subprocess
from functools import lru_cache
from html import escape
from pathlib import Path
from urllib.parse import quote

from ionbus_flapi import __version__
from ionbus_flapi.link_examples import EXAMPLES

_REPO = "https://github.com/ionbus/ionbus_flapi/blob"
MANIFEST = ".flapi-examples.json"


@lru_cache(maxsize=1)
def get_flapi_tag() -> str | None:
    """Return the installed release tag or the nearest reachable release tag."""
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
                    "--abbrev=0",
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


def tagged_examples(tag: str | None) -> frozenset[str] | None:
    """List project paths present at a checkout's tag. Releases need no Git."""
    if not tag or __version__ != "0.0.0":
        return None
    try:
        tree = subprocess.check_output(
            ["git", "ls-tree", "-rz", "--name-only", f"{tag}:examples"],
            cwd=Path(__file__).resolve().parent,
            text=True,
            stderr=subprocess.DEVNULL,
            timeout=2,
        )
    except (OSError, subprocess.SubprocessError):
        return frozenset()
    paths = set(tree.split("\0"))
    paths.discard("")
    for path in list(paths):
        if path.startswith("docs/"):
            paths.add("static/" + path)
        elif path == "ionbus_flapi.png":
            paths.add("static/images/" + path)
    return frozenset(paths)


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
        self.pages: dict[str, tuple[str, str]] = {}
        self.versions = None
        self.tag = None
        self.tagged = None
        try:
            if (project / MANIFEST).exists():
                self.versions = read_manifest(project)["files"]
            elif (
                project.resolve() == EXAMPLES.resolve()
                or (project / "sampleData").resolve()
                == (EXAMPLES / "sampleData").resolve()
            ):
                self.tag = get_flapi_tag()
                self.tagged = tagged_examples(self.tag)
        except (OSError, ValueError) as exc:
            logging.getLogger(__name__).warning(
                "Skipping numbered example links. %s", exc
            )
        self.bundled = {
            module.relative_to(EXAMPLES).as_posix()
            for module in EXAMPLES.glob("*/*.py")
        }

    def section_links(self, group: str) -> str:
        """Link to the registration file once per homepage section."""
        return self.file_links(f"{group}/endpoints.py")

    def register_page(
        self, address: str, module: object, description: str
    ) -> None:
        """Record the handler file, including examples split across modules."""
        if not isinstance(module, str):
            return
        parts = module.split(".")
        if len(parts) < 2:
            return
        path = "/".join(parts[-2:]) + ".py"
        if path in self.bundled or path in (self.versions or {}):
            self.pages[address.rstrip("/")] = (path, description)

    def page_intro(self, address: str, *, summary: bool = True) -> str:
        page = self.pages.get(address.rstrip("/"))
        if not page:
            return ""
        path, description = page
        links = self.file_links(path)
        if not links:
            return ""
        lead = f"{escape(description)}<br>" if summary else ""
        return f'<p class="example-intro">{lead}Source · {escape(path)} · {links}</p>'

    def file_links(self, path: str) -> str:
        refs = self.file_refs(path)
        if not refs:
            return ""
        links = [
            f'<a href="{url}" target="GitHub" referrerpolicy="no-referrer">{ref}</a>'
            for ref, url in refs
        ]
        return "<small>GitHub · " + " · ".join(links) + "</small>"

    def file_refs(self, path: str) -> list[tuple[str, str]]:
        tag = self.tag
        if self.versions is not None:
            if path not in self.versions:
                return []
            tag = self.versions[path].get("version")
        elif self.tagged is not None and path not in self.tagged:
            tag = None
        refs = ["main"] if path in self.bundled else []
        if isinstance(tag, str) and re.fullmatch(r"[0-9]+(?:\.[0-9]+)+", tag):
            refs.insert(0, tag)
        return [
            (ref, f"{_REPO}/{ref}/examples/{quote(path)}") for ref in refs
        ]

    def introduction(self) -> str:
        version = __version__ if __version__ != "0.0.0" else "development"
        return (
            f"<p>Flapi {escape(version)} · "
            "Each section links to its endpoints.py on GitHub. "
            "The numbered link opens the tagged release. "
            "<code>main</code> shows the latest code.</p>"
        )
