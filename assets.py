"""Discover locally installed browser libraries without network access."""

from __future__ import annotations

import re
from pathlib import Path

from ionbus_flapi.errors import InitializationError

# npm package, archive subtree, files required before activation
PACKAGES = {
    "jquery": ("jquery", "dist/", ["jquery.min.js"]),
    "jquery-ui": (
        "jquery-ui-dist",
        "",
        ["jquery-ui.min.js", "jquery-ui.min.css"],
    ),
    "jqwidgets": (
        "jqwidgets-scripts",
        "jqwidgets/",
        [
            "jqx-all.js",
            "styles/jqx.base.css",
            "styles/jqx.metrodark.css",
        ],
    ),
    "plotly": ("plotly.js-dist-min", "", ["plotly.min.js"]),
}
VERSION = re.compile(r"[0-9]+\.[0-9]+\.[0-9]+")


def complete(folder: Path, name: str) -> bool:
    """Require the files that Flapi serves, including both grid styles."""
    return all((folder / file).is_file() for file in PACKAGES[name][2])


def latest_versions(vendor: Path, pins: dict | None = None) -> dict[str, str]:
    """Resolve each version independently and compare numeric components."""
    if pins is None:
        pins = {}
    if not isinstance(pins, dict):
        raise InitializationError("asset_versions must be a mapping")
    for name in pins:
        if name not in PACKAGES:
            raise InitializationError(
                f"Unknown library in asset_versions: {name}"
            )
    if not vendor.exists() and not pins:
        return {}

    selected = {}
    for name in PACKAGES:
        folder = vendor / name
        installed = []
        if folder.is_dir():
            installed = [
                path.name
                for path in folder.iterdir()
                if VERSION.fullmatch(path.name) and complete(path, name)
            ]
        if name == "jquery-ui" and not installed and name not in pins:
            # Only custom pages use this library.
            continue
        version = pins.get(name, "latest")
        if version == "latest" and installed:
            version = max(
                installed, key=lambda v: tuple(map(int, v.split(".")))
            )
        if version not in installed:
            available = ", ".join(sorted(installed)) or "none"
            raise InitializationError(
                f"Cannot select {name} {version}. "
                f"Installed versions: {available}. "
                "Run python -m ionbus_flapi.download_javascript "
                "or update asset_versions."
            )
        selected[name] = version
    return selected
