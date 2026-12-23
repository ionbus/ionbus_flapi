"""Build the full demo from the official example repository and npm."""

from __future__ import annotations

import json
import re
import tempfile
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import quote
from urllib.request import urlopen

import yaml

from ionbus_flapi.setup_assets import PACKAGES, VERSION, setup_assets

REPOSITORY = "ionbus/example_flapi_server"
# Copy runtime files only. In particular, never shadow the installed package
# with the framework submodule or download the repository's vendored JS.
EXAMPLE_FILES = (
    "app.py",
    "APIs/endpoints.py",
    "Dash/__init__.py",
    "Dash/endpoints.py",
    "Forms/endpoints.py",
    "Grids/endpoints.py",
    "Layout/endpoints.py",
    "LiveData/__init__.py",
    "LiveData/endpoints.py",
    "Plots/endpoints.py",
    "sampleData/equity.pkl.gz",
    "sampleData/example_positions.parquet",
    "sampleData/l2Frames.pkl.gz",
    "sampleData/to_color_data.pkl.gz",
    "sampleData/treegrid_data.csv",
    "static/base.css",
    "static/tabs.css",
    "static/themes/light.css",
    "static/themes/dark.css",
    "static/themes/system.css",
    "static/assets/light-mode.svg",
    "static/assets/dark-mode.svg",
    "static/assets/system-mode.svg",
)


def _resolve_ref(ref: str) -> str:
    """Use a single commit even if the branch changes during setup."""
    if re.fullmatch("[0-9a-f]{40}", ref):
        return ref
    url = f"https://api.github.com/repos/{REPOSITORY}/commits/{quote(ref, safe='')}"
    try:
        with urlopen(url, timeout=30) as response:
            commit = json.load(response)["sha"]
    except HTTPError as exc:
        if exc.code != 404:
            raise
        raise ValueError(
            f"GitHub returned 404 for {REPOSITORY} at {ref}. "
            "Check the public repository and ref, or pass --source PATH "
            "to use a local checkout."
        ) from exc
    if not re.fullmatch("[0-9a-f]{40}", commit):
        raise ValueError("Invalid GitHub commit")
    return commit


def create_example(
    destination: Path,
    *,
    port: int = 5080,
    prefix: str = "Example_Flapi",
    ref: str = "main",
    source: Path | None = None,
) -> None:
    """Assemble a new, self-contained project using the installed Flapi."""
    if destination.exists() or destination.is_symlink():
        raise FileExistsError(f"Destination already exists: {destination}")
    if not 1 <= port <= 65535:
        raise ValueError("Port must be between 1 and 65535")
    if source is None:
        commit = _resolve_ref(ref)
        print(f"Downloading {REPOSITORY} at {commit}")
        base_url = f"https://raw.githubusercontent.com/{REPOSITORY}/{commit}"

    def read(path: str) -> bytes:
        if source is not None:
            return (source / path).read_bytes()
        try:
            with urlopen(f"{base_url}/{path}", timeout=60) as response:
                return response.read()
        except HTTPError as exc:
            if exc.code == 404:
                raise FileNotFoundError(f"Missing {path} at {commit}") from exc
            raise
        except OSError as exc:
            raise OSError(f"Could not download {path}: {exc}") from exc

    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destination.parent) as tmp:
        project = Path(tmp) / "project"
        for name in EXAMPLE_FILES:
            path = project / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(read(name))

        config = yaml.safe_load(read("config/macos_fastapi.yaml"))
        config.update(
            host="127.0.0.1",
            port=port,
            proxy_prefix=prefix,
            use_proxy=False,
            app_type="fastapi",
        )
        config.pop("shutdown_code", None)
        (project / "config").mkdir()
        (project / "config/local.yaml").write_text(
            yaml.safe_dump(config, sort_keys=False), encoding="utf-8"
        )

        # Match the versions tested with these endpoints, including jQuery
        # and jqWidgets, which must be upgraded as a compatible pair.
        try:
            release = read("static/flapi-assets/active").decode().strip()
        except FileNotFoundError:
            # Earlier revisions predate setup_assets and have no manifest.
            versions = {
                "jquery": "4.1.0",
                "jquery-ui": "1.13.3",
                "jqwidgets": "27.2.1",
                "plotly": "4.4.0",
            }
        else:
            if not re.fullmatch(r"[0-9]+(?:[.-][0-9]+)*", release):
                raise ValueError("Invalid example asset directory")
            versions = json.loads(
                read(f"static/flapi-assets/{release}/versions.json")
            )
        if (
            not isinstance(versions, dict)
            or set(versions) != set(PACKAGES)
            or not all(
                isinstance(v, str) and VERSION.fullmatch(v)
                for v in versions.values()
            )
        ):
            raise ValueError("Invalid example asset versions")
        setup_assets(project, announce=False, **versions)
        project.rename(destination)

    print(f'Example server created.\n  cd "{destination}"')
    print("  python app.py config/local.yaml")
    print(f"  http://127.0.0.1:{port}/" + (f"{prefix}/" if prefix else ""))
