"""Download browser libraries for local hosting without Node.js or npm."""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import re
import shutil
import tarfile
import tempfile
from pathlib import Path
from urllib.request import urlopen

from ionbus_flapi.static_defaults import create_static_files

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
REGISTRY = "https://registry.npmjs.org"
VERSION = re.compile(r"[0-9]+\.[0-9]+\.[0-9]+")


def _download(folder: Path, requested: str) -> str:
    package, prefix, required = PACKAGES[folder.name]
    if requested != "latest" and not VERSION.fullmatch(requested):
        raise ValueError(f"Expected latest or an exact version for {package}")
    with urlopen(f"{REGISTRY}/{package}/{requested}", timeout=30) as response:
        metadata = json.load(response)
    version = metadata["version"]
    if not VERSION.fullmatch(version) or requested not in ("latest", version):
        raise ValueError(f"Unexpected {package} version: {version}")
    print(f"Downloading {package} {version}")
    url = f"{REGISTRY}/{package}/-/{package}-{version}.tgz"
    with tempfile.TemporaryFile() as archive:
        digest = hashlib.sha512()
        with urlopen(url, timeout=60) as response:
            while chunk := response.read(1024 * 1024):
                digest.update(chunk)
                archive.write(chunk)
        integrity = "sha512-" + base64.b64encode(digest.digest()).decode()
        if integrity != metadata["dist"]["integrity"]:
            raise ValueError(f"Integrity check failed for {package}")
        archive.seek(0)
        with tarfile.open(fileobj=archive, mode="r:gz") as tar:
            for member in tar:
                if not member.isfile() or not member.name.startswith(
                    "package/"
                ):
                    continue
                name = member.name.removeprefix("package/")
                if name.startswith(prefix):
                    name = name.removeprefix(prefix)
                elif not name.lower().startswith("license"):
                    continue
                if (
                    "\\" in name
                    or ":" in name
                    or any(
                        part in ("", ".", "..") for part in name.split("/")
                    )
                ):
                    raise ValueError(f"Unsafe package path: {name}")
                target = folder / name
                target.parent.mkdir(parents=True, exist_ok=True)
                with (
                    tar.extractfile(member) as source,
                    target.open("xb") as out,
                ):
                    shutil.copyfileobj(source, out)
    for name in required:
        if not (folder / name).is_file():
            raise ValueError(f"Missing {name} in {package} {version}")
    return version


def setup_assets(
    project: Path, *, announce: bool = True, **versions: str
) -> Path:
    """Keep previous releases available until a complete new set is ready."""
    vendor = project / "static" / "flapi-assets"
    vendor.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=vendor) as tmp:
        stage = Path(tmp) / "bundle"
        installed = {
            name: _download(stage / name, versions.get(name, "latest"))
            for name in PACKAGES
        }
        manifest = json.dumps(installed, indent=2) + "\n"
        (stage / "versions.json").write_text(manifest, encoding="utf-8")
        create_static_files(project)
        release = "-".join(installed.values())
        target = vendor / release
        if target.exists():
            # Restore missing files on a repeat run, without replacing custom files.
            for item in stage.rglob("*"):
                dest = target / item.relative_to(stage)
                if item.is_file() and not dest.exists():
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    item.rename(dest)
        else:
            stage.rename(target)
        marker = Path(tmp) / "active"
        marker.write_text(release, encoding="utf-8")
        marker.replace(vendor / "active")
    if announce:
        print(f"Local browser assets ready in {target.resolve()}")
    return target


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", nargs="?", type=Path, default=Path.cwd())
    for name in PACKAGES:
        parser.add_argument(
            f"--{name}",
            dest=name,
            default="latest",
            help="Exact version or latest (default)",
        )
    options = vars(parser.parse_args())
    project = options.pop("project")
    try:
        setup_assets(project, **options)
    except (OSError, ValueError, KeyError, tarfile.TarError) as exc:
        parser.exit(1, f"Could not install local assets: {exc}\n")


if __name__ == "__main__":
    main()
