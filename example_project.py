"""Set up the bundled example server without network access."""

from __future__ import annotations

import hashlib
import json
import stat
import tempfile
from collections.abc import Sequence
from pathlib import Path

import yaml

from ionbus_flapi.example_sources import (
    MANIFEST,
    get_flapi_tag,
    read_manifest,
    tagged_examples,
)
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
            for name, data in files.items():
                if name in ("app.py", "README.md") or name.startswith(
                    "static/"
                ):
                    target = project / name
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(data)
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
        "static/images/ionbus_flapi.png": (
            EXAMPLES / "ionbus_flapi.png"
        ).read_bytes(),
    }
    # Quote the generated URL as a Python literal inside the notebook JSON.
    notebook = "APIs/client.ipynb"
    client = json.loads((EXAMPLES / notebook).read_bytes())
    for cell in client["cells"]:
        if cell["id"] == "settings":
            cell["source"] = [
                (
                    f"local_url = {base_url!r}\n"
                    if line.startswith("local_url = ")
                    else line
                )
                for line in cell["source"]
            ]
    files[notebook] = (
        json.dumps(client, indent=1, ensure_ascii=False) + "\n"
    ).encode()
    for doc in sorted((EXAMPLES / "docs").rglob("*.md")):
        files["static/" + doc.relative_to(EXAMPLES).as_posix()] = (
            doc.read_bytes()
        )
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
    if name.endswith((".py", ".md", ".csv", ".txt", ".ipynb")):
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


def _selection(files: dict[str, bytes], paths: Sequence[str]) -> set[str]:
    """Only allow selections from the package, never arbitrary disk paths."""
    if not paths:
        return set(files)
    selected = set()
    for path in paths:
        name = Path(path.replace("\\", "/")).as_posix()
        matches = {
            file
            for file in files
            if file == name or file.startswith(name + "/")
        }
        if not matches:
            raise ValueError(f"Unknown example file or group: {path!r}")
        selected.update(matches)
    return selected


def update_examples(
    project: Path,
    *,
    dry_run: bool = False,
    force: bool = False,
    paths: Sequence[str] = (),
) -> None:
    """Refresh a copied example server, preserving local edits by default."""
    _check_path(project, MANIFEST)
    record = read_manifest(project)
    config_path = project / "config/local.yaml"
    config = (
        yaml.safe_load(config_path.read_bytes())
        if config_path.exists()
        else {}
    )
    if not isinstance(config, dict):
        raise ValueError("Invalid config/local.yaml")
    port = config.get("port", record.get("port"))
    prefix = config.get("proxy_prefix", record.get("prefix"))
    if prefix is None:
        prefix = ""
    if (
        not isinstance(prefix, str)
        or type(port) is not int
        or not 1 <= port <= 65535
    ):
        raise ValueError("Invalid example prefix or port")
    base_url = f"http://127.0.0.1:{port}/" + (f"{prefix}/" if prefix else "")
    files = _bundle(base_url, prefix)
    for name in files:
        _check_path(project, name)
    _apply(
        project,
        files,
        record["files"],
        port,
        prefix,
        dry_run=dry_run,
        force=force,
        paths=paths,
    )


def _action(
    old: dict | None, current: str | None, digest: str, force: bool
) -> str:
    if current is None:
        if old is None:
            return "NEW"
        return "RESTORE" if force else "DELETED"
    if current == digest:
        return "UNCHANGED"
    if force:
        return "OVERWRITE"
    if old is None or current != old["sha256"]:
        return "MODIFIED"
    return "UPDATE"


def _report(actions: dict[str, str]) -> None:
    kept = {}
    updated = set()
    unchanged = 0
    for name, action in actions.items():
        if action == "UNCHANGED":
            unchanged += 1
            continue
        group, _, filename = name.partition("/")
        preserved = action in ("MODIFIED", "DELETED", "RETIRED", "SKIPPED")
        if filename.endswith(".py"):
            if preserved:
                kept.setdefault(group, []).append(filename)
            else:
                updated.add(group)
        if action != "SKIPPED":
            note = " (preserved)" if preserved else ""
            print(f"{action:10} {name}{note}")
    print(f"{unchanged} unchanged files.")
    for group in sorted(updated.intersection(kept)):
        names = ", ".join(kept[group])
        print(
            f"WARNING: {group} mixes updated files with preserved {names}. "
            "Check imports before restarting."
        )


def _publish(project: Path, changes: dict[str, bytes]) -> None:
    """Stage all bytes before replacing files. Publish the manifest last."""
    with tempfile.TemporaryDirectory(dir=project) as temp:
        for name, data in changes.items():
            staged = Path(temp) / name
            staged.parent.mkdir(parents=True, exist_ok=True)
            staged.write_bytes(data)
        for name in changes:
            target = project / name
            target.parent.mkdir(parents=True, exist_ok=True)
            try:
                (Path(temp) / name).replace(target)
            except PermissionError as exc:
                raise PermissionError(
                    f"Cannot replace {target}. Check permissions and open files."
                ) from exc


def _check_writable(target: Path) -> None:
    if not target.exists():
        return
    info = target.stat()
    if (
        not info.st_mode & 0o222
        or getattr(info, "st_file_attributes", 0)
        & stat.FILE_ATTRIBUTE_READONLY
    ):
        raise PermissionError(f"Cannot replace read-only file: {target}")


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
    paths: Sequence[str] = (),
) -> None:
    selected = _selection(files, paths)
    tag = get_flapi_tag()
    tagged = tagged_examples(tag)
    entries = previous.copy()
    changes = {}
    actions = {}
    for name, data in files.items():
        target = project / name
        digest = _digest(name, data)
        current = (
            _digest(name, target.read_bytes()) if target.exists() else None
        )
        if name not in selected:
            if current != digest:
                actions[name] = "SKIPPED"
            continue
        action = _action(previous.get(name), current, digest, force)
        actions[name] = action
        if action in ("MODIFIED", "DELETED"):
            continue
        if action != "UNCHANGED":
            changes[name] = data
        version = tag if tagged is None or name in tagged else None
        entries[name] = {"sha256": digest, "version": version}
    if not paths:
        actions.update(
            dict.fromkeys(sorted(previous.keys() - files.keys()), "RETIRED")
        )
    if not creating:
        _report(actions)
    count = len(changes)
    record = {
        "version": tag,
        "port": port,
        "prefix": prefix,
        "files": entries,
    }
    payload = (json.dumps(record, indent=2, sort_keys=True) + "\n").encode()
    if creating or (project / MANIFEST).read_bytes() != payload:
        changes[MANIFEST] = payload
    for name in changes:
        _check_writable(project / name)
    if dry_run:
        print(f"{count} files to copy. No files changed.")
        return
    if changes:
        _publish(project, changes)
    if not creating:
        print(f"Copied {count} files.")
