"""flapi/setup_project.py

Create an empty server, a starter project or the full example server.

Usage:
    python -m ionbus_flapi.setup_project my_project_name
    python -m ionbus_flapi.setup_project my_project_name --prefix MyApp
"""

from __future__ import annotations

import argparse
import tarfile
from pathlib import Path

import yaml

from ionbus_flapi.example_project import create_example, update_examples
from ionbus_flapi.static_defaults import create_static_files


def create_directory(path: Path) -> None:
    """Create directory if it doesn't exist."""
    path.mkdir(parents=True, exist_ok=True)
    print(f"  Created: {path}/")


def create_file(path: Path, content: str) -> None:
    """Create file with content."""
    path.write_text(content, encoding="utf-8")
    print(f"  Created: {path}")


def setup_project(
    project_name: str,
    proxy_prefix: str | None = None,
    port: int = 5080,
    local_assets: bool = False,
    empty: bool = False,
) -> None:
    """Create a new Flapi project structure.

    Args:
        project_name: Name of the project directory to create.
        proxy_prefix: URL prefix for the app (defaults to project_name).
        port: Port number for the server.
        local_assets: Download all browser libraries for local hosting.
        empty: Create a local FastAPI server with one Hello page.
    """
    if proxy_prefix is None:
        proxy_prefix = (
            Path(project_name)
            .name.replace("_", " ")
            .title()
            .replace(" ", "_")
        )

    base = Path(project_name)

    if empty and not 1 <= port <= 65535:
        raise ValueError("Port must be between 1 and 65535")
    if base.exists() or base.is_symlink():
        print(f"Error: Directory '{project_name}' already exists.")
        return

    print(f"Creating Flapi project: {project_name}")
    print(f"  Proxy prefix: {proxy_prefix}")
    print(f"  Port: {port}")
    print()

    # Create directories
    create_directory(base)
    create_directory(base / "config")
    create_directory(base / "static")
    create_directory(base / "static" / "themes")
    create_directory(base / "static" / "assets")
    create_static_files(base)
    if empty:
        _create_empty(base, proxy_prefix, port)
    else:
        _create_starter(base, proxy_prefix, port)

    # Create .gitignore
    gitignore = """# Python
__pycache__/
*.py[cod]
*$py.class
*.so
.Python
*.egg-info/
dist/
build/

# Virtual environments
venv/
env/
.env

# IDE
.vscode/
.idea/
*.swp
*.swo

# OS
.DS_Store
Thumbs.db

# Project specific
*.pkl
*.pkl.gz
"""
    create_file(base / ".gitignore", gitignore)

    print()
    if local_assets:
        _install_assets(base)
    print("Project created successfully!")
    print()
    print("Next steps:")
    print(f"  1. cd {project_name}")
    config = "local" if empty else "windows"
    print(f"  2. Run: python app.py config/{config}.yaml")
    path = f"{proxy_prefix}/" if proxy_prefix else ""
    if empty:
        path += "Main/Hello"
    print(f"  3. Open: http://127.0.0.1:{port}/{path}")


def _create_empty(base: Path, prefix: str, port: int) -> None:
    config = {
        "app_type": "fastapi",
        "host": "127.0.0.1",
        "port": port,
        "proxy_prefix": prefix,
        "asset_source": "auto",
    }
    create_file(base / "config/local.yaml", yaml.safe_dump(config, sort_keys=False))
    create_directory(base / "Main")
    create_file(base / "Main/__init__.py", '"""Main endpoint group."""\n')
    create_file(
        base / "Main/endpoints.py",
        '''"""Pages for the Main endpoint group."""

from ionbus_flapi import FlapiPage, register_endpoint

MODULE_NAME = "Main"
HTML_DESCRIPTION = "<li>Main application pages.</li>"


def initialize() -> None:
    register_endpoint(MODULE_NAME, "Hello", hello, ep_description="Hello")


def hello() -> FlapiPage:
    return FlapiPage(title="Hello", objects=["<p>Hello from Flapi!</p>"])
''',
    )
    create_file(
        base / "app.py",
        '''"""Start the server with python app.py config/local.yaml."""

import sys

from ionbus_flapi import initialize, register_endpoint_group, serve


if __name__ == "__main__":
    initialize(sys.argv[1])

    import Main.endpoints

    register_endpoint_group(
        Main.endpoints.initialize,
        Main.endpoints.MODULE_NAME,
        Main.endpoints.HTML_DESCRIPTION,
    )
    serve()
''',
    )


def _create_starter(base: Path, proxy_prefix: str, port: int) -> None:
    create_directory(base / "sampleData")
    create_directory(base / "Sample")

    # Create config files
    config_content = f"""app_type: fastapi
host: 0.0.0.0
port: {port}
proxy_prefix: {proxy_prefix}
asset_source: auto
title: {proxy_prefix} Pages Being Served
"""
    create_file(base / "config" / "windows.yaml", config_content)
    create_file(base / "config" / "linux.yaml", config_content)

    # Create sample endpoint module
    sample_init = '"""Sample endpoint module."""\n'
    create_file(base / "Sample" / "__init__.py", sample_init)

    sample_endpoints = '''"""Sample endpoint pages.

Sample/HelloWorld
    A simple hello world endpoint.

Sample/DataTable
    An example showing a data table.
"""

from __future__ import annotations

import pandas as pd

from ionbus_flapi import (
    ColumnsContainer,
    FlapiPage,
    FrameComponent,
    HtmlComponent,
    MarkdownComponent,
    register_endpoint,
)

MODULE_NAME = "Sample"
HTML_DESCRIPTION = """<li>Sample endpoints demonstrating Flapi features.</li>
"""


def initialize() -> None:
    """Initialize Sample endpoints."""
    register_endpoint(
        MODULE_NAME,
        "HelloWorld",
        hello_world_endpoint,
        ep_description="A simple hello world example.",
    )

    register_endpoint(
        MODULE_NAME,
        "DataTable",
        data_table_endpoint,
        ep_description="Example data table.",
    )

    register_endpoint(
        MODULE_NAME,
        "LayoutExample",
        layout_example_endpoint,
        ep_description="Layout with columns.",
    )


def hello_world_endpoint() -> FlapiPage:
    """Display a hello world page."""
    markdown_text = """# Welcome to Flapi

This is a sample endpoint demonstrating the **Flapi** framework.

## Features

- Easy page building with `FlapiPage`
- Automatic type conversion for common objects
- Theme support (system, light, dark)
- Data grids, charts, forms, and more

Click the theme icon in the top-right to change themes!
"""

    return FlapiPage(
        title="Hello World",
        objects=[
            MarkdownComponent(text=markdown_text),
            "<hr>",
            "<p>This string is automatically converted to HtmlComponent.</p>",
        ],
        theme_toggle=True,
    )


def data_table_endpoint() -> FlapiPage:
    """Display a sample data table."""
    # Create sample data
    data = {
        "Name": ["Alice", "Bob", "Charlie", "Diana", "Eve"],
        "Department": ["Engineering", "Sales", "Engineering", "HR", "Sales"],
        "Salary": [85000, 72000, 92000, 68000, 78000],
        "Years": [5, 3, 8, 2, 4],
    }
    df = pd.DataFrame(data)

    # Create frame component with configuration
    frame = FrameComponent(frame=df, sortable=True, filterable=True)
    frame.format_dict = {
        "Name": {"width": 120},
        "Department": {"width": 120},
        "Salary": {"width": 100, "cellsformat": "c0"},
        "Years": {"width": 80},
    }
    frame.sum_columns = ["Salary", "Years"]

    return FlapiPage(
        title="Data Table Example",
        objects=[
            "<h2>Employee Data</h2>",
            "<p>This table is sortable and filterable. Click column headers.</p>",
            frame,
        ],
        theme_toggle=True,
    )


def layout_example_endpoint() -> FlapiPage:
    """Display a layout with columns."""
    # Sample data for charts
    data1 = pd.DataFrame({
        "Month": ["Jan", "Feb", "Mar", "Apr", "May"],
        "Sales": [100, 120, 115, 130, 145],
    }).set_index("Month")

    data2 = pd.DataFrame({
        "Month": ["Jan", "Feb", "Mar", "Apr", "May"],
        "Expenses": [80, 85, 90, 88, 95],
    }).set_index("Month")

    # Create plotly charts
    chart1 = data1.plot(
        backend="plotly",
        title="Monthly Sales",
        height=350,
    )
    chart2 = data2.plot(
        backend="plotly",
        title="Monthly Expenses",
        height=350,
    )

    return FlapiPage(
        title="Layout Example",
        objects=[
            "<h2>Side-by-Side Charts</h2>",
            "<p>Using ColumnsContainer to place charts next to each other.</p>",
            ColumnsContainer(chart1, chart2),
            "<h2>Stacked Layout</h2>",
            "<p>Charts can also be stacked vertically (default behavior).</p>",
            chart1,
            chart2,
        ],
        theme_toggle=True,
    )
'''
    create_file(base / "Sample" / "endpoints.py", sample_endpoints)

    # Create app.py
    app_py = f'''"""app.py

Main entry point for running the {proxy_prefix} server.
"""

from __future__ import annotations

import sys

from ionbus_flapi import initialize, register_endpoint_group, serve


if __name__ == "__main__":
    if len(sys.argv) < 2:  # noqa: PLR2004
        raise RuntimeError("Must provide .yaml config file")
    config_name = sys.argv[1]
    initialize(config_name)

    #################################
    # Import endpoint modules here ##
    #################################
    import Sample.endpoints

    ##########################################
    # Call initialization of endpoints here ##
    ##########################################
    register_endpoint_group(
        Sample.endpoints.initialize,
        Sample.endpoints.MODULE_NAME,
        Sample.endpoints.HTML_DESCRIPTION,
    )

    # Start up server
    serve()
'''
    create_file(base / "app.py", app_py)


def _install_assets(project: Path) -> None:
    """Download only after the project is usable, so a retry is safe."""
    from ionbus_flapi.setup_assets import setup_assets  # noqa: PLC0415

    try:
        setup_assets(project)
    except (OSError, ValueError, KeyError, tarfile.TarError) as exc:
        raise SystemExit(
            f"Project created, but asset setup failed: {exc}\n"
            "Retry with python -m ionbus_flapi.download_javascript "
            f'"{project}"'
        ) from exc


def main() -> None:
    """Main entry point for the setup script."""
    parser = argparse.ArgumentParser(
        description="Create a Flapi project or update copied examples.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python -m ionbus_flapi.setup_project my_project --empty
  python -m ionbus_flapi.setup_project my_project --prefix MyApp --port 8080
  python -m ionbus_flapi.setup_project my_demo --example
  python -m ionbus_flapi.setup_project my_demo --example --local-assets
  python -m ionbus_flapi.setup_project my_demo --update-examples --dry-run
  python -m ionbus_flapi.setup_project dev_demo --example --link
""",
    )
    parser.add_argument(
        "project_name",
        help="Name of the project directory to create or update",
    )
    parser.add_argument(
        "--prefix",
        dest="proxy_prefix",
        default=None,
        help="URL prefix (defaults to project name or Example_Flapi)",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=None,
        help="Port number for the server (default: 5080)",
    )

    parser.add_argument(
        "--local-assets",
        action="store_true",
        help="Download jQuery, jQuery UI, jqWidgets and Plotly locally",
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--empty",
        action="store_true",
        help="Create a local FastAPI server with one Hello page",
    )
    mode.add_argument(
        "--example",
        action="store_true",
        help="Create the example server (downloads are optional)",
    )
    parser.add_argument(
        "--link",
        action="store_true",
        help="Link example groups and sampleData from a Flapi Git submodule",
    )
    mode.add_argument(
        "--update-examples",
        action="store_true",
        help="Refresh copied examples from the installed Flapi package",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview example updates without writing files",
    )
    parser.add_argument(
        "--force",
        nargs="*",
        metavar="PATH",
        action="extend",
        help="Overwrite or restore selected files or groups (default: all)",
    )
    args = parser.parse_args()
    if (args.force is not None or args.dry_run) and not args.update_examples:
        parser.error("--force and --dry-run require --update-examples")
    if args.update_examples:
        if (
            args.link
            or args.local_assets
            or args.proxy_prefix is not None
            or args.port is not None
        ):
            parser.error(
                "Only --dry-run and --force apply to --update-examples"
            )
        try:
            update_examples(
                Path(args.project_name),
                force=args.force is not None,
                paths=args.force or (),
                dry_run=args.dry_run,
            )
        except (OSError, ValueError, yaml.YAMLError) as exc:
            parser.exit(1, f"Could not update examples: {exc}\n")
        return
    if args.link and not args.example:
        parser.error("--link requires --example")
    if args.example:
        try:
            create_example(
                Path(args.project_name),
                port=5080 if args.port is None else args.port,
                link=args.link,
                prefix=args.proxy_prefix
                if args.proxy_prefix is not None
                else "Example_Flapi",
            )
        except (
            OSError,
            ValueError,
            KeyError,
            tarfile.TarError,
            yaml.YAMLError,
        ) as exc:
            parser.exit(1, f"Could not create example server: {exc}\n")
        if args.local_assets:
            _install_assets(Path(args.project_name))
        return

    setup_project(
        project_name=args.project_name,
        proxy_prefix=args.proxy_prefix,
        port=5080 if args.port is None else args.port,
        local_assets=args.local_assets,
        empty=args.empty,
    )


if __name__ == "__main__":
    main()
