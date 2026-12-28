"""Set up the bundled example server without network access."""

from __future__ import annotations

import hashlib
import json
import stat
import tempfile
from pathlib import Path

import yaml

from ionbus_flapi.example_sources import MANIFEST, get_flapi_tag
from ionbus_flapi.link_examples import EXAMPLES, ensure_links
from ionbus_flapi.static_defaults import create_static_files


def create_example(
    destination: Path,
    *,
    port: int = 5080,
    prefix: str = "Example_Flapi",
    link: bool = False,
) -> None:
    """Assemble a new example project using the installed Flapi."""
    if destination.exists() or destination.is_symlink():
        raise FileExistsError(f"Destination already exists: {destination}")
    if not 1 <= port <= 65535:
        raise ValueError("Port must be between 1 and 65535")
    base_url = f"http://127.0.0.1:{port}/" + (f"{prefix}/" if prefix else "")
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destination.parent) as tmp:
        project = Path(tmp) / "project"
        project.mkdir()
        files = _bundle(base_url, prefix)
        if link:
            ensure_links(project)
            for name in ("app.py", "README.md"):
                (project / name).write_bytes(files[name])
        else:
            _apply(project, files, {}, port, prefix, creating=True)
        config = yaml.safe_load((EXAMPLES / "local.yaml").read_bytes())
        config.update(port=port, proxy_prefix=prefix)
        (project / "config").mkdir()
        (project / "config/local.yaml").write_text(
            yaml.safe_dump(config, sort_keys=False), encoding="utf-8"
        )

        create_static_files(project)
        project.rename(destination)

    if link:
        print(f"Edits to linked endpoints and sampleData change {EXAMPLES}")
    print(f'Example server created.\n  cd "{destination}"')
    print("  python app.py config/local.yaml")
    print(f"  {base_url}")


def _bundle(base_url: str, prefix: str) -> dict[str, bytes]:
    """Use the same files and customized guide for setup and refresh."""
    guide = (EXAMPLES / "README.md").read_text(encoding="utf-8")
    guide = guide.replace("http://127.0.0.1:5080/Example_Flapi/", base_url)
    guide = guide.replace(
        "https://localhost:8443/Example_Flapi/",
        "https://localhost:8443/" + (f"{prefix}/" if prefix else ""),
    )
    files = {
        "app.py": (EXAMPLES / "app.py").read_bytes(),
        "README.md": guide.encode(),
    }
    for endpoint in sorted(EXAMPLES.glob("*/endpoints.py")):
        for module in sorted(endpoint.parent.glob("*.py")):
            files[module.relative_to(EXAMPLES).as_posix()] = (
                module.read_bytes()
            )
    for data in sorted((EXAMPLES / "sampleData").rglob("*")):
        if data.is_file():
            files[data.relative_to(EXAMPLES).as_posix()] = data.read_bytes()
    return files


def _digest(name: str, data: bytes) -> str:
    if name.endswith((".py", ".md", ".csv", ".txt")):
        data = data.replace(b"\r\n", b"\n")
    return hashlib.sha256(data).hexdigest()


def _check_path(root: Path, name: str) -> None:
    """Reject symlinks and Windows junctions before replacing any files."""
    path = root
    for part in ("", *Path(name).parts):
        path = path / part
        try:
            info = path.lstat()
        except FileNotFoundError:
            return
        if stat.S_ISLNK(info.st_mode) or (
            getattr(info, "st_file_attributes", 0)
            & stat.FILE_ATTRIBUTE_REPARSE_POINT
        ):
            raise ValueError(f"Cannot update linked examples: {path}")
        if path == root / name and not stat.S_ISREG(info.st_mode):
            raise ValueError(f"Expected a regular file: {path}")


def update_examples(
    project: Path, *, dry_run: bool = False, force: bool = False
) -> None:
    """Refresh a copied example server, preserving local edits by default."""
    _check_path(project, MANIFEST)
    marker = project / MANIFEST
    if marker.exists():
        record = json.loads(marker.read_bytes())
        if not isinstance(record, dict) or not isinstance(
            record.get("files"), dict
        ):
            raise ValueError(f"Invalid {MANIFEST}")
        previous = record["files"]
        if not all(
            isinstance(item, dict) and "sha256" in item
            for item in previous.values()
        ):
            raise ValueError(f"Invalid file entries in {MANIFEST}")
        port = record.get("port", 5080)
        prefix = record.get("prefix", "Example_Flapi")
    else:
        # Pre-manifest copies have no reliable baseline for detecting edits.
        if not all(
            (project / name).is_file()
            for name in (
                "app.py",
                "config/local.yaml",
                "Layout/endpoints.py",
                "Grids/endpoints.py",
            )
        ):
            raise ValueError("Expected an existing copied example server")
        if not force:
            raise ValueError(
                f"No {MANIFEST}. Preview a full refresh with --force --dry-run "
                "or create a fresh copy with --example."
            )
        config = yaml.safe_load((project / "config/local.yaml").read_bytes())
        if not isinstance(config, dict):
            raise ValueError("Invalid config/local.yaml")
        port = config.get("port", 5080)
        prefix = config.get("proxy_prefix") or ""
        previous = {}
    if not isinstance(prefix, str) or not isinstance(port, int):
        raise ValueError("Invalid example prefix or port")
    base_url = f"http://127.0.0.1:{port}/" + (f"{prefix}/" if prefix else "")
    files = _bundle(base_url, prefix)
    for name in files:
        _check_path(project, name)
    _apply(
        project, files, previous, port, prefix, dry_run=dry_run, force=force
    )


def _action(
    old: dict | None, current: str | None, digest: str, force: bool
) -> str:
    if current is None:
        if old is None:
            return "NEW"
        return "RESTORE" if force else "DELETED"
    if force:
        return "OVERWRITE"
    if current == digest:
        return "UNCHANGED"
    if old is None or current != old["sha256"]:
        return "MODIFIED"
    return "UPDATE"


def _apply(
    project: Path,
    files: dict[str, bytes],
    previous: dict,
    port: int,
    prefix: str,
    *,
    creating: bool = False,
    dry_run: bool = False,
    force: bool = False,
) -> None:
    tag = get_flapi_tag()
    entries = previous.copy()
    changes = {}
    for name, data in files.items():
        target = project / name
        old = previous.get(name)
        digest = _digest(name, data)
        current = (
            _digest(name, target.read_bytes()) if target.exists() else None
        )
        action = _action(old, current, digest, force)
        preserve = action in ("MODIFIED", "DELETED")
        if not creating:
            note = " (preserved)" if preserve else ""
            print(f"{action:10} {name}{note}")
        if preserve:
            continue
        if action != "UNCHANGED":
            changes[name] = data
        entries[name] = {"sha256": digest, "version": tag}
    for name in sorted(previous.keys() - files.keys()):
        print(f"RETIRED    {name} (preserved)")
    if dry_run:
        print(f"{len(changes)} files to copy. No files changed.")
        return
    record = {
        "version": tag,
        "port": port,
        "prefix": prefix,
        "files": entries,
    }
    changes[MANIFEST] = (
        json.dumps(record, indent=2, sort_keys=True) + "\n"
    ).encode()
    # Stage all bytes before replacing files. Publish the manifest last.
    with tempfile.TemporaryDirectory(dir=project) as temp:
        for name, data in changes.items():
            staged = Path(temp) / name
            staged.parent.mkdir(parents=True, exist_ok=True)
            staged.write_bytes(data)
        for name in changes:
            target = project / name
            target.parent.mkdir(parents=True, exist_ok=True)
            (Path(temp) / name).replace(target)
    if not creating:
        print(f"Copied {len(changes) - 1} files.")
