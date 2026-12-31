"""Check the public bundle definitions without installing any packages."""

import sys
from pathlib import Path

import pytest
import yaml
from jinja2 import Template
from packaging.requirements import Requirement
from packaging.specifiers import SpecifierSet

if sys.version_info >= (3, 11):
    import tomllib
    from ionbus_build.release.config import load_config
    from ionbus_build.release.files import selected
    from ionbus_build.release.recipes import generate
else:
    import tomli as tomllib

ROOT = Path(__file__).resolve().parents[1]
BUNDLE = {
    "flask",
    "waitress",
    "fastapi",
    "uvicorn",
    "python-multipart",
    "dash",
    "a2wsgi",
    "matplotlib",
    "openpyxl",
}


def test_pip_all_keeps_robyn_optional():
    with (ROOT / "pyproject.toml").open("rb") as config:
        project = tomllib.load(config)["project"]
    extras = project["optional-dependencies"]

    def dependencies(extra):
        for entry in extras[extra]:
            req = Requirement(entry)
            if req.name == project["name"]:
                for child in req.extras:
                    yield from dependencies(child)
            else:
                yield req.name

    assert set(dependencies("all")) == BUNDLE
    assert set(dependencies("example")) == BUNDLE - {"flask", "waitress"}
    assert set(dependencies("fastapi-dash")) == BUNDLE - {
        "flask",
        "waitress",
        "matplotlib",
        "openpyxl",
    }
    assert set(dependencies("robyn")) == {"robyn"}


@pytest.mark.parametrize(
    "platform", ["linux-64", "osx-64", "win-64", "osx-arm64"]
)
def test_conda_all_keeps_robyn_optional(platform):
    if sys.version_info < (3, 11):
        pytest.skip("Generating Conda recipes requires Python 3.11+")

    recipe = generate(load_config(ROOT), "0.0.0.0")
    rendered = Template(recipe.text).render(
        environ={},
        target_platform=platform,
        pin_subpackage=lambda name, exact: name if exact else None,
    )
    document = yaml.safe_load(rendered)
    outputs = {item["name"]: item for item in document["outputs"]}

    assert "ionbus-utils >=1.6.0.0" in document["requirements"]["run"]
    assert set(outputs) == {
        "ionbus-flapi",
        "ionbus-flapi-flask",
        "ionbus-flapi-flask-dash",
        "ionbus-flapi-fastapi",
        "ionbus-flapi-robyn",
        "ionbus-flapi-all",
    }

    def dependencies(name):
        if name == "ionbus-flapi":
            return
        for entry in outputs[name]["requirements"]["run"]:
            package = entry.split()[0]
            if package in outputs:
                yield from dependencies(package)
            else:
                yield package

    assert set(dependencies("ionbus-flapi-all")) == BUNDLE
    package = outputs["ionbus-flapi-robyn"]
    assert set(dependencies(package["name"])) == {"robyn"}
    core, robyn = package["requirements"]["run"]
    assert core == "ionbus-flapi"
    with (ROOT / "pyproject.toml").open("rb") as config:
        extra = tomllib.load(config)["project"]["optional-dependencies"][
            "robyn"
        ][0]
    assert SpecifierSet(robyn.split()[1]) == Requirement(extra).specifier
    commands = package.get("test", {}).get("commands", [])
    assert ("python check_backend.py robyn robyn" in commands) == (
        platform != "osx-arm64"
    )


def test_build_includes_examples():
    if sys.version_info < (3, 11):
        pytest.skip("Building packages requires Python 3.11+")

    with (ROOT / "pyproject.toml").open("rb") as config:
        settings = tomllib.load(config)["tool"]["ionbus-build"]
    included = selected(ROOT, settings)
    assert {
        path for path in included if path.startswith("graphify-out/")
    } == {
        "graphify-out/graph.json",
        "graphify-out/GRAPH_REPORT.md",
        "graphify-out/graph.html",
    }
    assert "dev/refresh_graph.py" not in included
    expected = {
        "BACKLOG.md",
        "INSTALL.md",
        "REFERENCE.md",
        "stream_client.js",
        "grid_edit.js",
        "markdown.css",
        "examples/ionbus_flapi.png",
        "examples/docs/README.md",
        "examples/docs/api.md",
        "examples/APIs/client.ipynb",
        "examples/docs/themes.md",
        "grid_shared.js",
        "examples/Grids/collaborative.py",
        "setup_deployment.py",
        "deployment/compose.yaml",
        "deployment/README.md",
        "deployment/nginx.conf",
        "deployment/Dockerfile",
        "deployment/flapi.service",
        "grid_download.js",
        "grid_xlsx.js",
        "grid_settings.js",
        "grid_paged.js",
        "components/paged.py",
        "jobs.py",
        "workers.py",
        "spreadsheet.py",
        "deployment/oci/Dockerfile",
        "deployment/oci/pixi.toml",
        "deployment/oci/pixi.lock",
        "deployment/Caddyfile",
        "setup_proxy.py",
        "run_proxy.py",
        "examples/app.py",
        "examples/README.md",
        "examples/local.yaml",
        "examples/sampleData/equity.parquet",
        "examples/sampleData/to_color_data.parquet",
        "examples/sampleData/example_positions.parquet",
        "examples/sampleData/treegrid_data.csv",
        "examples/sampleData/l2Frames.pkl.gz",
    }
    expected.update(
        p.relative_to(ROOT).as_posix()
        for p in (ROOT / "examples").rglob("*.py")
    )
    expected.update(
        p.relative_to(ROOT).as_posix()
        for p in (ROOT / "examples/docs").rglob("*.md")
    )
    assert expected <= included.keys()
