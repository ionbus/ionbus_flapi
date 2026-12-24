"""Set up the bundled example server and install its browser libraries."""

from __future__ import annotations

import json
import shutil
import tempfile
from pathlib import Path

import yaml

from ionbus_flapi.assets import PACKAGES, VERSION
from ionbus_flapi.link_examples import EXAMPLES, ensure_links
from ionbus_flapi.setup_assets import setup_assets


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
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destination.parent) as tmp:
        project = Path(tmp) / "project"
        project.mkdir()
        shutil.copyfile(EXAMPLES / "app.py", project / "app.py")
        if link:
            ensure_links(project)
        else:
            for endpoint in EXAMPLES.glob("*/endpoints.py"):
                group = project / endpoint.parent.name
                group.mkdir()
                for module in endpoint.parent.glob("*.py"):
                    shutil.copyfile(module, group / module.name)
            shutil.copytree(
                EXAMPLES / "sampleData",
                project / "sampleData",
                copy_function=shutil.copyfile,
            )
        config = yaml.safe_load((EXAMPLES / "local.yaml").read_bytes())
        config.update(port=port, proxy_prefix=prefix)
        (project / "config").mkdir()
        (project / "config/local.yaml").write_text(
            yaml.safe_dump(config, sort_keys=False), encoding="utf-8"
        )

        # Match the versions tested with these endpoints, including jQuery
        # and jqWidgets, which must be upgraded as a compatible pair.
        versions = json.loads((EXAMPLES / "asset_versions.json").read_bytes())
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

    if link:
        print(f"Edits to linked endpoints and sampleData change {EXAMPLES}")
    print(f'Example server created.\n  cd "{destination}"')
    print("  python app.py config/local.yaml")
    print(f"  http://127.0.0.1:{port}/" + (f"{prefix}/" if prefix else ""))
