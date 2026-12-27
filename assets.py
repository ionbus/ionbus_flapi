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


def latest_versions(
    vendor: Path, pins: dict | None = None, *, allow_incomplete: bool = False
) -> dict[str, str]:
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
            if allow_incomplete and not pins:
                return {}
            available = ", ".join(sorted(installed)) or "none"
            raise InitializationError(
                f"Cannot select {name} {version}. "
                f"Installed versions: {available}. "
                "Run python -m ionbus_flapi.download_javascript "
                "or update asset_versions."
            )
        selected[name] = version
    return selected


LEGACY_ASSET_KEYS = (
    "local_assets",
    "jqx_local",
    "plotly_local",
    "plotly_version",
)


def configure_assets(config: dict, vendor: Path) -> str:
    """Resolve assets before publishing the config. Return a startup summary."""
    pins = config.get("asset_versions")
    legacy = "asset_source" not in config and (
        any(key in config for key in LEGACY_ASSET_KEYS)
        or any(
            (vendor.parent / name).is_dir()
            for name in ("jqwidgets", "plotly")
        )
    )
    if legacy:
        # Preserve existing per-library paths and opt-outs for older YAML.
        versions = {}
        if config.get("local_assets", True):
            versions = latest_versions(
                vendor, pins, allow_incomplete=not vendor.exists()
            )
    else:
        source = config.setdefault("asset_source", "auto")
        if source not in ("auto", "local", "cdn"):
            raise InitializationError(
                "asset_source must be auto, local or cdn"
            )
        versions = {}
        if source != "cdn":
            versions = latest_versions(
                vendor, pins, allow_incomplete=source == "auto"
            )

    config["_asset_versions"] = versions
    if versions:
        labels = {
            "jquery": "jQuery",
            "jquery-ui": "jQuery UI",
            "jqwidgets": "jqWidgets",
            "plotly": "Plotly",
        }
        details = ", ".join(
            f"{labels[name]} {version}" for name, version in versions.items()
        )
        return f"Browser assets: local ({details})"
    if legacy:
        local = [
            name
            for name, flag in (
                ("jqWidgets", "jqx_local"),
                ("Plotly", "plotly_local"),
            )
            if config.get(flag, True)
        ]
        if local:
            return (
                "Browser assets: CDN with legacy local files for "
                + ", ".join(local)
            )
    reason = ""
    if not legacy and source == "auto" and vendor.is_dir():
        reason = "local set incomplete, "
    return f"Browser assets: CDN ({reason}browser internet access required)"
