"""Download browser libraries for local hosting without Node.js or npm."""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import shutil
import tarfile
import tempfile
from pathlib import Path
from urllib.request import urlopen

from ionbus_flapi.assets import PACKAGES, VERSION, complete, latest_versions
from ionbus_flapi.static_defaults import create_static_files

REGISTRY = "https://registry.npmjs.org"


def _download(folder: Path, requested: str, vendor: Path) -> str:
    package = PACKAGES[folder.name][0]
    if requested != "latest" and not VERSION.fullmatch(requested):
        raise ValueError(f"Expected latest or an exact version for {package}")
    if requested != "latest" and complete(
        vendor / folder.name / requested, folder.name
    ):
        print(f"Already installed: {package} {requested}")
        return requested
    with urlopen(f"{REGISTRY}/{package}/{requested}", timeout=30) as response:
        metadata = json.load(response)
    version = metadata["version"]
    if not VERSION.fullmatch(version) or requested not in ("latest", version):
        raise ValueError(f"Unexpected {package} version: {version}")
    if complete(vendor / folder.name / version, folder.name):
        print(f"Already installed: {package} {version}")
        return version
    integrity = metadata.get("dist", {}).get("integrity")
    if not isinstance(integrity, str) or not integrity.startswith("sha512-"):
        raise ValueError(
            f"npm supplies no SHA-512 integrity checksum for {package} "
            f"{version}. Choose a different version."
        )
    _extract_package(folder, version, integrity)
    return version


def _extract_package(folder: Path, version: str, expected: str) -> None:
    package, prefix, required = PACKAGES[folder.name]
    print(f"Downloading {package} {version}")
    url = f"{REGISTRY}/{package}/-/{package}-{version}.tgz"
    with tempfile.TemporaryFile() as archive:
        digest = hashlib.sha512()
        with urlopen(url, timeout=60) as response:
            while chunk := response.read(1024 * 1024):
                digest.update(chunk)
                archive.write(chunk)
        integrity = "sha512-" + base64.b64encode(digest.digest()).decode()
        if integrity != expected:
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


def setup_assets(
    project: Path, *, announce: bool = True, **versions: str
) -> Path:
    """Install side-by-side releases. No files change until downloads pass."""
    vendor = project / "static" / "flapi-assets"
    vendor.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=vendor.parent) as tmp:
        stage = Path(tmp)
        installed = {
            name: _download(
                stage / name, versions.get(name, "latest"), vendor
            )
            for name in PACKAGES
        }
        create_static_files(project)
        for name, version in installed.items():
            src = stage / name
            if not src.exists():
                continue
            target = vendor / name / version
            target.parent.mkdir(parents=True, exist_ok=True)
            if not target.exists():
                src.rename(target)
            else:
                # Repair an incomplete copy without replacing user edits.
                for item in src.rglob("*"):
                    dest = target / item.relative_to(src)
                    if item.is_file() and not dest.exists():
                        dest.parent.mkdir(parents=True, exist_ok=True)
                        item.rename(dest)

        # Record installed versions for reference. Startup scans disk.
        manifest = stage / "versions.json"
        manifest.write_text(
            json.dumps(latest_versions(vendor), indent=2) + "\n",
            encoding="utf-8",
        )
        manifest.replace(vendor / "versions.json")
    if announce:
        print(f"Local browser assets ready in {vendor.resolve()}")
    return vendor


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", nargs="?", type=Path, default=Path.cwd())
    for name in PACKAGES:
        parser.add_argument(
            f"--{name}",
            dest=name,
            default=argparse.SUPPRESS,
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
