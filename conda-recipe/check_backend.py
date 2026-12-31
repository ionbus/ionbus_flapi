"""Smoke-test installed Conda packages in conda-build's test environments."""

import sys
from importlib.resources import files
from importlib.util import find_spec

from ionbus_flapi import get_flapi, initialize

root = files("ionbus_flapi")
for asset in (
    "graphify-out/graph.json",
    "graphify-out/GRAPH_REPORT.md",
    "graphify-out/graph.html",
    "BACKLOG.md",
    "markdown.css",
    "examples/ionbus_flapi.png",
    "examples/docs/README.md",
    "examples/docs/api.md",
    "examples/APIs/client.ipynb",
    "examples/docs/themes.md",
    "grid_shared.js",
    "deployment/oci/Dockerfile",
    "deployment/oci/pixi.toml",
    "deployment/oci/pixi.lock",
    "deployment/Caddyfile",
    "deployment/nginx.conf",
):
    assert (root / asset).is_file(), f"Missing {asset}"

backend, package = sys.argv[1:]
initialize({"app_type": backend})
assert get_flapi().server_type().lower() == backend
expected = {"flask", "fastapi"} if package == "all" else {backend}
for other in {"flask", "fastapi", "robyn"} - expected:
    assert find_spec(other) is None, f"Unexpected {other} in {package}"
if package == "all":
    for module in ("matplotlib", "openpyxl"):
        assert find_spec(module) is not None, f"Missing {module} in {package}"
if package in {"all", "flask-dash"}:
    assert get_flapi().supports_dash
else:
    assert find_spec("dash") is None
    assert not get_flapi().supports_dash
