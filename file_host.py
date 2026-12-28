"""Serve trusted Markdown and optional indexes under the static root."""

# Load optional backend dependencies only on the selected server.
# ruff: noqa: PLC0415

from __future__ import annotations

from functools import partial
from html import escape
from pathlib import Path
from urllib.parse import quote, unquote

from ionbus_flapi.components import HtmlComponent, MarkdownComponent
from ionbus_flapi.config import get_config
from ionbus_flapi.page import FlapiPage
from ionbus_flapi.request import RequestProvider, get_request_context
from ionbus_flapi.response import (
    BaseEndpointResponse,
    RedirectResponse,
    _BytesResponse,
    wrap_fastapi_func,
    wrap_flask_func,
    wrap_robyn_func,
)
from ionbus_flapi.routing import prepare_url


class _NotFound(_BytesResponse):
    status = 404
    headers = {"Content-Type": "text/plain"}
    content = b"Not found"


class _Asset(BaseEndpointResponse):
    """Serve a validated supporting file using the backend's file response."""

    def __init__(self, path: Path):
        self.path = path

    def get_fastapi(self):
        from fastapi.responses import FileResponse

        return FileResponse(self.path)

    def get_flask(self):
        from flask import send_file

        return send_file(self.path)

    def get_robyn(self):
        from ionbus_flapi.app import _robyn_file

        return _robyn_file(self.path)


def _resolve(root: Path, name: str) -> Path | None:
    """Resolve only regular files and directories inside the static root."""
    if (
        name.startswith("/")
        or ".." in name.split("/")
        or "\\" in name
        or ":" in name
        or "\x00" in name
    ):
        return None
    path = (root / name).resolve(strict=True)
    if not path.is_relative_to(root):
        return None
    if path.is_dir() or (not name.endswith("/") and path.is_file()):
        return path
    return None


def _listing(root: Path, path: Path, name: str) -> FlapiPage:
    prefix = prepare_url("/static") + "/"
    folder = name.rstrip("/")
    base = prefix + (quote(folder) + "/" if folder else "")
    items = []
    if folder:
        parent = folder.rpartition("/")[0]
        url = prefix + (quote(parent) + "/" if parent else "")
        items.append(f'<li><a href="{escape(url)}">Parent directory</a></li>')
    for child in sorted(path.iterdir(), key=lambda p: p.name.casefold()):
        if child.name.startswith("."):
            continue
        try:
            target = _resolve(root, child.relative_to(root).as_posix())
        except (OSError, RuntimeError, ValueError):
            continue
        if target is None:
            continue
        label = child.name + ("/" if target.is_dir() else "")
        url = escape(base + quote(label))
        items.append(f'<li><a href="{url}">{escape(label)}</a></li>')
    return FlapiPage(
        escape("Index of /static/" + (folder + "/" if folder else "")),
        [HtmlComponent("<ul>" + "".join(items) + "</ul>")],
        include_jquery=False,
        include_plotly=False,
        theme_toggle=True,
    )


def _root() -> Path:
    if get_request_context().request_provider == RequestProvider.Flask:
        from flask import current_app

        return Path(current_app.static_folder).resolve(strict=True)
    return Path("static").resolve(strict=True)


def has_static_file(name: str) -> bool:
    """Check homepage links against the same static root as the route."""
    try:
        path = _resolve(_root(), name)
        return path is not None and path.is_file()
    except (OSError, RuntimeError, ValueError):
        return False


def _serve(route: str):
    request = get_request_context()
    prefix = prepare_url("/" + route)
    name = request.base_path[len(prefix) :].removeprefix("/")
    if request.request_provider == RequestProvider.Robyn:
        name = unquote(name)
    markdown = route == "markdown"
    legacy = markdown and not name and "filename" in request.query_params
    if legacy:
        name = request.query_params["filename"]
    try:
        root = _root()
        path = _resolve(root, name)
        if path is None:
            return _NotFound()
        if markdown:
            return _document(root, path, prefix, name, legacy)
        if path.is_file():
            return _Asset(path)
        if get_config("static_directory_listing", False):
            return _listing(root, path, name)
        return _NotFound()
    except (OSError, RuntimeError, ValueError):
        return _NotFound()


def _document(root: Path, path: Path, prefix: str, name: str, legacy: bool):
    request = get_request_context()
    directory = path.is_dir()
    if directory:
        path = _resolve(
            root, (path / "README.md").relative_to(root).as_posix()
        )
        if path is None or not path.is_file():
            return _NotFound()
    # Robyn strips trailing slashes before dispatch. Redirect to the file,
    # so the browser resolves relative links without a slash redirect loop.
    if legacy or (directory and not request.base_path.endswith("/")):
        target = prefix + "/" + quote(name)
        if directory:
            target = target.rstrip("/") + "/README.md"
        if "with_title" in request.query_params:
            target += "?with_title=1"
        return RedirectResponse(target)
    if path.suffix.lower() != ".md":
        return _Asset(path)
    text = path.read_text(encoding="utf-8-sig")
    title = escape(path.stem) if "with_title" in request.query_params else ""
    return FlapiPage(
        title,
        [MarkdownComponent(text=text or "\n")],
        theme_toggle=True,
        include_jquery=False,
        include_plotly=False,
    )


def markdown_endpoint():
    return _serve("markdown")


def register_markdown(server) -> None:
    if get_config("serve_markdown", True):
        _register(server, "markdown")


def register_static(server) -> None:
    _register(server, "static")


def _register(server, name: str) -> None:
    """Keep file requests inside the same proxy checks as other pages."""
    if name in server.file_routes:
        return
    prefix = prepare_url("/" + name)
    app = server.get_app()
    serve = partial(_serve, name)
    if server.server_type() == "Flask":
        handler = wrap_flask_func(name, serve)

        def view(filename=""):
            return handler()

        endpoint = "flapi_" + name
        app.add_url_rule(prefix, endpoint, view, strict_slashes=False)
        if name == "static":
            app.view_functions["static"] = view
        else:
            app.add_url_rule(prefix + "/<path:filename>", endpoint, view)
    elif server.server_type() == "FastAPI":
        handler = wrap_fastapi_func(name, serve)
        for route in (prefix, prefix + "/{filename:path}"):
            app.add_api_route(
                route,
                handler,
                methods=["GET", "HEAD"],
                include_in_schema=False,
            )
    else:
        from robyn import HttpMethod

        handler = wrap_robyn_func(name, serve, server.executor)
        for route in (prefix, prefix + "/*path"):
            for method in (HttpMethod.GET, HttpMethod.HEAD):
                app.add_route(method, route, handler)
    server.file_routes.add(name)
