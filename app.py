"""flapi/app.py

Core Flapi classes including FlapiApp and initialization functions.
"""

from __future__ import annotations

import asyncio
import inspect
import os
from functools import partial
from html import escape
from importlib import import_module
from mimetypes import guess_type
from pathlib import Path
from typing import TYPE_CHECKING, Any

import yaml

from ionbus_flapi.assets import configure_assets
from ionbus_flapi.config import (
    _initializing_config,
    get_app_name,
    get_config,
    set_app_name,
)
from ionbus_flapi.errors import (
    InitializationError,
    NoContextError,
    NotInitializedError,
)
from ionbus_flapi.request import get_request_context
from ionbus_flapi.response import (
    wrap_fastapi_func,
    wrap_flask_func,
    wrap_robyn_func,
)
from ionbus_flapi.routing import (
    HTML_DOCS,
    URLreg,
    get_example_sources,
    initialize_routing,
    prepare_url,
    register_endpoint_page,
)
from ionbus_flapi.shutdown import (
    request_shutdown,
    shutdown_complete,
    shutdown_endpoint,
    shutdown_lifecycle,
)
from ionbus_utils.logging_utils import logger

if TYPE_CHECKING:
    from fastapi import FastAPI, Request
    from fastapi.responses import HTMLResponse
    from flask import Flask, Response
    from robyn import Robyn

# Avoid relying on the Windows registry for browser-critical asset types.
_STATIC_TYPES = {
    ".js": "text/javascript",
    ".mjs": "text/javascript",
    ".css": "text/css",
    ".json": "application/json",
    ".svg": "image/svg+xml",
    ".woff2": "font/woff2",
    ".wasm": "application/wasm",
}

# Module-level state
_flapi_app: FlapiApp | None = None
_server_initialized: bool = False


class FlapiApp:
    """Abstract base class for a Flapi App instance.

    Provides method stubs that should be implemented by each subclass.
    """

    app: Flask | FastAPI | Robyn

    host: str
    port: int | str
    max_threads: int
    use_proxy: bool
    show_shutdown: bool
    proxy_prefix: str | None

    def __init__(self):
        self.host = get_config("host")
        self.port = get_config("port")
        self.max_threads = get_config("max_threads")
        self.file_routes: set[str] = set()
        self.use_proxy = get_config("use_proxy")
        self.proxy_prefix = get_config("proxy_prefix")

    @property
    def supports_dash(self) -> bool:
        """Whether this backend has the dependencies to mount Dash."""
        return False

    def serve(self) -> None:
        """Begin serving this FlapiApp.

        Instead of configuring the server here, supply config arguments
        to initialize().
        """
        logger.info(
            f"starting up {get_app_name()} server on "
            f"http://{self.host}:{self.port}"
        )

    @staticmethod
    def server_type() -> str:
        """Return the server type name."""
        return "NONE"

    def get_app(self) -> Flask | FastAPI | Robyn:
        """Return the underlying application."""
        return self.app


class FlaskFlapiApp(FlapiApp):
    """A FlapiApp running on the Flask library."""

    app: Flask

    def __init__(self, import_name: str, root_path: str):
        from flask import Flask

        super().__init__()
        self.app = Flask(
            import_name,
            root_path=root_path,
            static_url_path=prepare_url("/static"),
        )
        if self.use_proxy:
            from ionbus_flapi.proxy import check_flask_proxy

            self.app.before_request(check_flask_proxy)
        self.app.register_error_handler(404, self.custom_404_handler)
        set_app_name("Flask")

    @property
    def supports_dash(self) -> bool:
        try:
            from dash import Dash  # noqa: F401
        except ImportError:
            return False
        return True

    def serve(self) -> None:
        """Begin serving this application."""
        from waitress import create_server, wasyncore  # noqa: PLC0415

        super().serve()

        proxy_args = {}
        if self.use_proxy:
            proxy_args = {
                "trusted_proxy": "localhost",
                "clear_untrusted_proxy_headers": False,
            }

        sockets = {}
        server = create_server(
            self.app,
            map=sockets,
            host=self.host,
            port=self.port,
            threads=self.max_threads,
            **proxy_args,
        )
        # Use Waitress's own dispatcher, but let it return between polls.
        # Keep pumping outgoing buffers until the shutdown response is sent.
        try:
            while sockets:
                wasyncore.loop(timeout=0.05, map=sockets, count=1)
                if shutdown_complete() and not any(
                    getattr(channel, "requests", None)
                    or getattr(channel, "total_outbufs_len", 0)
                    for channel in list(sockets.values())
                ):
                    break
        finally:
            server.task_dispatcher.shutdown()
            wasyncore.close_all(sockets)

    @staticmethod
    def server_type() -> str:
        return "Flask"

    @staticmethod
    def custom_404_handler(excp: Exception) -> tuple[Response | str, int]:
        """Handle 404 errors with custom page."""
        response = wrap_flask_func(
            "404 Not Found",
            partial(_not_found_handler, excp),
        )()
        return response, 403 if response.status_code == 403 else 404

    def get_app(self) -> Flask:
        return self.app


class FastAPIFlapiApp(FlapiApp):
    """A FlapiApp running on the FastAPI library."""

    app: FastAPI

    def __init__(self):
        from fastapi import FastAPI

        super().__init__()
        self.app = FastAPI(exception_handlers={404: self.custom_404_handler})
        if self.use_proxy:
            from ionbus_flapi.proxy import FastAPIProxy

            self.app.add_middleware(FastAPIProxy)
        set_app_name("FastAPI")

    @property
    def supports_dash(self) -> bool:
        try:
            from a2wsgi import WSGIMiddleware  # noqa: F401
            from dash import Dash  # noqa: F401
        except ImportError:
            return False
        return True

    def serve(self) -> None:
        """Begin serving this application."""
        import uvicorn
        from fastapi.staticfiles import StaticFiles

        super().serve()
        if "static" not in self.file_routes:
            self.app.mount(
                prepare_url("/static"),
                StaticFiles(directory="static"),
                name="static",
            )

        class Server(uvicorn.Server):
            def handle_exit(self, sig, frame):
                # Signal SSE producers before Uvicorn waits for open streams.
                request_shutdown()

            async def on_tick(self, counter):
                return shutdown_complete() or await super().on_tick(counter)

        Server(
            uvicorn.Config(self.app, host=self.host, port=int(self.port))
        ).run()

    @staticmethod
    def server_type() -> str:
        return "FastAPI"

    @staticmethod
    async def custom_404_handler(request: Request, excp: Any) -> HTMLResponse:
        """Handle 404 errors with custom page."""
        response = await wrap_fastapi_func(
            "404 Not Found",
            partial(_not_found_handler, excp),
        )(request)
        if response.status_code != 403:
            response.status_code = 404
        return response

    def get_app(self) -> FastAPI:
        return self.app


class RobynFlapiApp(FlapiApp):
    """Single-process Robyn server with a bounded pool for Flapi handlers."""

    app: Robyn

    def __init__(self):
        from concurrent.futures import ThreadPoolExecutor

        from robyn import Robyn
        from robyn.argument_parser import Config

        super().__init__()
        config = Config()
        config.processes = config.workers = 1
        config.disable_openapi = True
        self.app = Robyn(__file__, config=config)
        self.executor = ThreadPoolExecutor(max_workers=self.max_threads)
        self.dash_pool = None
        self.app.shutdown_handler(request_shutdown)
        set_app_name("Robyn")

    @property
    def supports_dash(self) -> bool:
        try:
            from dash import Dash  # noqa: F401
            from flask import Flask  # noqa: F401
        except ImportError:
            return False
        return True

    @staticmethod
    def server_type() -> str:
        return "Robyn"

    def get_app(self) -> Robyn:
        return self.app

    def _register_static(self) -> None:
        from ionbus_flapi.file_host import register_static

        if "static" in self.file_routes:
            return
        if get_config("_proxy_key") or get_config("static_directory_listing"):
            register_static(self)
        else:
            self.app.serve_directory(
                prepare_url("/static"),
                str(Path("static").resolve()),
                show_files_listing=False,
            )

    def serve(self) -> None:
        from robyn import HttpMethod
        from robyn.events import Events  # noqa: PLC0415 - optional backend

        super().serve()
        self._register_static()
        missing = wrap_robyn_func(
            "not_found", _not_found_handler, self.executor, status=404
        )
        for method in (
            HttpMethod.GET,
            HttpMethod.HEAD,
            HttpMethod.POST,
            HttpMethod.PUT,
            HttpMethod.PATCH,
            HttpMethod.DELETE,
            HttpMethod.OPTIONS,
            HttpMethod.TRACE,
            HttpMethod.CONNECT,
        ):
            self.app.add_route(method, "/*path", missing)

        startup = self.app.event_handlers.get(Events.STARTUP)

        async def watch_shutdown():
            # Single-process Robyn 0.88 runs this loop until explicitly stopped.
            loop = asyncio.get_running_loop()

            def check():
                if shutdown_complete():
                    # The native start() drives the loop first, then
                    # spawn_process() enters run_forever() once more.
                    loop.call_soon(loop.stop)
                    loop.stop()
                else:
                    loop.call_later(0.05, check)

            loop.call_soon(check)
            if startup is not None:
                result = startup.handler()
                if inspect.isawaitable(result):
                    await result

        self.app.startup_handler(watch_shutdown)

        # Robyn 0.88 reads these ahead of the arguments to start().
        overrides = {"ROBYN_HOST": self.host, "ROBYN_PORT": str(self.port)}
        previous = {key: os.environ.get(key) for key in overrides}
        try:
            os.environ.update(overrides)
            self.app.start(
                host=self.host, port=int(self.port), _check_port=False
            )
        finally:
            for key, value in previous.items():
                if value is None:
                    os.environ.pop(key, None)
                else:
                    os.environ[key] = value
            if self.dash_pool is not None:
                self.dash_pool.close()
            self.executor.shutdown(wait=False)


_FILE_CHUNK_SIZE = 64 * 1024


def _file_chunks(source, first: bytes):
    with source:
        try:
            yield first
            while chunk := source.read(_FILE_CHUNK_SIZE):
                yield chunk
        except GeneratorExit:
            # A disconnected Robyn client can close us on a native worker.
            return


def _robyn_file(path: Path):
    """Send a validated file from either static or Markdown routes."""
    from robyn import Headers, Response, StreamingResponse

    kind = (
        _STATIC_TYPES.get(path.suffix.lower())
        or guess_type(path.name)[0]
        or "application/octet-stream"
    )
    headers = {"Content-Type": kind, "X-Content-Type-Options": "nosniff"}
    if get_request_context().method == "HEAD":
        return Response(200, headers, body=b"")
    source = path.open("rb")
    try:
        first = source.read(_FILE_CHUNK_SIZE)
        if len(first) < _FILE_CHUNK_SIZE:
            source.close()
            return Response(200, headers, body=first)
        return StreamingResponse(
            _file_chunks(source, first),
            headers=Headers(headers),
            media_type=kind,
        )
    except BaseException:
        source.close()
        raise


def _not_found_handler(excp: Exception | None = None) -> str:
    """Simple 404 handler that returns HTML."""
    home_url = prepare_url("/")
    return f"""
    <html>
    <head><title>404 Not Found</title></head>
    <body>
        <h1>Page Not Found</h1>
        <p>The requested page could not be found.</p>
        <p><a href="{home_url}">Go home</a></p>
    </body>
    </html>
    """


def _index_heading(title: str, is_example: bool) -> str:
    heading = f"<h1>{title}</h1>"
    if is_example:
        from ionbus_flapi.file_host import has_static_file

        if has_static_file("images/ionbus_flapi.png"):
            logo = escape(prepare_url("/static/images/ionbus_flapi.png"))
            heading = (
                f'<header class="example-header">{heading}'
                '<a href="https://ionbus.info/ionbus_flapi.html" '
                'target="_blank" rel="noopener noreferrer">'
                f'<img src="{logo}" alt="Ionbus Flapi" width="720" '
                'height="480"></a>'
                "</header>"
            )
    return heading


def _guide_url(filename: str) -> str:
    from ionbus_flapi.file_host import has_static_file

    path = f"docs/{filename}"
    if get_config("serve_markdown", True) and has_static_file(path):
        return escape(prepare_url(f"/markdown/{path}"))
    return ""


def _api_guide() -> str:
    url = _guide_url("api.md")
    return f'<p><a href="{url}">Call the APIs from Python</a></p>' if url else ""


def _index_intro(backend: str, username: str | None, sources) -> str:
    html = ""
    index_body = get_config("index_body")
    if index_body:
        # Substitute only these tokens. Leave CSS and JS braces untouched.
        body = index_body.replace("{backend}", backend)
        if not username:
            body = body.replace(" {username}", "")
        body = body.replace("{username}", escape(username or ""))
        html += f"<div>{body}</div><hr>\n"

    if sources:
        if guide := _guide_url("README.md"):
            html += (
                f'<p><a href="{guide}">Explore the example server</a> · '
                "This guide is a Markdown file. Flapi renders it directly "
                "from <code>static/docs/README.md</code>.</p>"
            )
        html += _api_guide()
        html += sources.introduction()
    return html


def _index_page() -> str:
    """Generate the index/home page listing all endpoints."""
    backend = get_app_name()
    title = get_config("title", "Flapi Server").replace("{backend}", backend)
    try:
        request = get_request_context()
    except NoContextError:
        request = None
    theme = request.theme if request else "system"
    username = request.authenticated_user if request else None

    sources = get_example_sources()
    heading = _index_heading(title, sources is not None)

    # Theme toggle JavaScript
    theme_js = """
    <script>
    function cycleTheme() {
        const themes = ['system', 'light', 'dark'];
        const currentTheme = document.cookie
            .split('; ')
            .find(row => row.startsWith('flapi_theme='))
            ?.split('=')[1] || 'system';
        const currentIndex = themes.indexOf(currentTheme);
        const nextTheme = themes[(currentIndex + 1) % themes.length];

        // Set cookie with 10 year expiry
        const expires = new Date();
        expires.setFullYear(expires.getFullYear() + 10);
        document.cookie = `flapi_theme=${nextTheme};expires=` +
            `${expires.toUTCString()};path=/`;

        // Reload to apply theme
        location.reload();
    }
    </script>
    """

    html = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>{title}</title>
    <link rel="stylesheet" type="text/css"
        href="{prepare_url("/static/base.css")}">
    <link id="flapiTheme" rel="stylesheet" type="text/css"
        href="{prepare_url(f"/static/themes/{theme}.css")}">
    {theme_js}
    <style>
        .icon {{ height: 30px; width: 30px; cursor: pointer; }}
        #themeDiv {{ display: flex; gap: 5px; position: absolute;
            right: 10px; top: 10px; }}
        #themeDiv > div, #themeDiv > span {{ align-self: center; }}
        .example-header h1 {{
            margin: .25em 0 .5em;
            font-size: min(7.5vw, 2.625rem);
        }}
        .example-header a {{
            display: block;
            width: min(100%, 720px);
        }}
        .example-header img {{
            display: block;
            width: 100%;
            height: auto;
            border-radius: 8px;
        }}
        @media (max-width: 600px) {{
            body:has(.example-header) #themeDiv span {{ display: none; }}
        }}
    </style>
</head>
<body>
    <div id="themeDiv">
        <span>Theme: </span>
        <img src="{prepare_url(f"/static/assets/{theme}-mode.svg")}"
            class="icon" id="themeButton" onclick="cycleTheme()"
            title="Click to cycle: system -> light -> dark" />
    </div>
    {heading}
"""

    html += _index_intro(backend, username, sources)

    # List endpoint groups
    html += "<h2>Available Endpoints</h2>\n"

    api_links = ""
    for group, endpoints in URLreg.endpoints.items():
        # Ungrouped routes are stored directly in the registry.
        if isinstance(endpoints, URLreg):
            if endpoints.show_in_dir:
                desc = endpoints.description or endpoints.name
                html += f'<p><a href="{endpoints.address}">{desc}</a></p>\n'
            continue
        visible = [page for page in endpoints.values() if page.show_in_dir]
        if not visible:
            # API routes are documented separately below.
            if sources and group == "APIs":
                api_links = sources.section_links(group)
            continue
        links = sources.section_links(group) if sources else ""
        suffix = f" &nbsp; {links}" if links else ""
        html += f"<h3>{group}{suffix}</h3>\n"

        # Add group description if available
        if group in HTML_DOCS:
            html += HTML_DOCS[group]

        html += "<ul>\n"
        for page in visible:
            desc = page.description or page.name
            html += f'<li><a href="{page.address}">{desc}</a></li>\n'
        html += "</ul>\n"

    # List API endpoints if any
    if URLreg.api_docs:
        suffix = f" &nbsp; {api_links}" if api_links else ""
        html += f"<h2>API Endpoints{suffix}</h2>\n"
        if sources:
            html += _api_guide()
        html += "<table border='1' cellpadding='8'>\n"
        html += "<tr><th>Endpoint</th><th>Description</th></tr>\n"
        for endpoint, doc in URLreg.api_docs.items():
            address = prepare_url(f"/{endpoint}")
            first_line = doc.split("\n")[0] if doc else ""
            html += f"<tr><td><code>{address}</code></td>"
            html += f"<td>{first_line}</td></tr>\n"
        html += "</table>\n"

    html += """
</body>
</html>
"""
    return html


def _register_core_routes() -> None:
    """Register the index and other core routes."""
    if _flapi_app is None:
        return

    from ionbus_flapi.file_host import register_markdown, register_static

    register_markdown(_flapi_app)
    if get_config("static_directory_listing"):
        register_static(_flapi_app)
    index_address = prepare_url("/")
    register_endpoint_page(index_address, "index", _index_page)

    # Register shutdown endpoint if configured
    if get_config("shutdown_code"):
        shutdown_address = prepare_url("/shutdown")
        register_endpoint_page(
            shutdown_address, "shutdown", shutdown_endpoint
        )


def get_flapi() -> FlapiApp:
    """Get the FlapiApp instance set up via initialize()."""
    if not _server_initialized or not _flapi_app:
        raise NotInitializedError(
            "A FlapiApp must be initialized via initialize() before using."
        )
    return _flapi_app


def _check_multipart() -> None:
    """Require python-multipart, including its legacy import path."""
    try:
        from python_multipart.multipart import (
            parse_options_header,  # noqa: F401
        )
    except ImportError:
        # The unrelated multipart distribution lacks this submodule.
        try:
            from multipart.multipart import parse_options_header  # noqa: F401
        except ImportError as exc:
            raise ImportError("FastAPI requires python-multipart") from exc


def _prepare_config(config: str | dict) -> dict:
    """Load YAML or shallow-copy the supplied dictionary.

    Apply defaults and check shared settings before constructing a backend
    so invalid settings can be rejected before replacing the current server.
    """
    from ionbus_flapi.proxy import configure_proxy

    if isinstance(config, str):
        with open(config, encoding="utf-8") as f:
            config_obj: dict = yaml.safe_load(f)
    else:
        config_obj = config.copy()

    # Set defaults
    config_obj.setdefault("app_type", "flask")
    config_obj.setdefault("host", "127.0.0.1")
    config_obj.setdefault("port", 8000)
    config_obj.setdefault("max_threads", 10)
    config_obj.setdefault("use_proxy", False)
    configure_proxy(config_obj)
    config_obj.setdefault("proxy_prefix", None)
    config_obj.setdefault("show_shutdown", False)
    for key, default in (
        ("serve_markdown", True),
        ("static_directory_listing", False),
    ):
        if not isinstance(config_obj.setdefault(key, default), bool):
            raise InitializationError(f"{key} must be a YAML boolean")
    config_obj.setdefault("index_body", None)

    # Set title with app_name placeholder substitution
    app_name = config_obj.get("proxy_prefix") or config_obj.get("app_type")
    title = config_obj.get("title", "{app_name} Pages Being Served")
    if "{app_name}" in title:
        title = title.replace("{app_name}", app_name or "Flapi")
    config_obj["title"] = title
    return config_obj


def initialize(config: str | dict) -> None:
    """Initialize a FlapiApp based on configuration settings.

    Args:
        config: Either a filename of a YAML config file, or a Python
            dictionary with configuration settings.
    """
    global _flapi_app, _server_initialized  # noqa: PLW0603

    config_obj = _prepare_config(config)
    app_type = config_obj["app_type"]
    static = Path("static")
    if app_type == "flask":
        # Flask serves static files relative to the launcher's module.
        mod = inspect.getmodule(inspect.stack()[1].frame)
        if not mod:
            raise InitializationError(
                "Initialization must not occur from a headless file."
            )
        root_path = os.path.dirname(getattr(mod, "__file__", "") or "")
        static = Path(root_path) / "static"
        app_class = partial(FlaskFlapiApp, mod.__name__, root_path)
        dependencies = ("flask", "waitress")
    elif app_type == "robyn":
        app_class = RobynFlapiApp
        dependencies = ("robyn",)
    elif app_type == "fastapi":
        app_class = FastAPIFlapiApp
        dependencies = ("fastapi", "uvicorn")
    else:
        raise InitializationError(
            f"Failed to initialize server. Undefined server type: {app_type}"
        )

    # Check only the selected server before changing global configuration.
    try:
        for module in dependencies:
            import_module(module)
        if app_type == "fastapi":
            _check_multipart()
    except ImportError as exc:
        raise InitializationError.dependency(app_type, exc) from exc

    # Resolve all pins while the previous server is still intact.
    asset_summary = configure_assets(config_obj, static / "flapi-assets")
    with _initializing_config(config_obj):
        candidate = app_class()
        # Publish routing only after the backend has finished constructing.
        initialize_routing(candidate)
    _flapi_app = candidate
    _server_initialized = True
    logger.info(asset_summary)


def serve() -> None:
    """Serve the current initialized Flapi app."""
    if _flapi_app is None:
        raise NotInitializedError(
            "A FlapiApp must be initialized via initialize() before using."
        )
    with shutdown_lifecycle():
        _register_core_routes()
        _flapi_app.serve()
