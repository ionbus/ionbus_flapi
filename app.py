"""flapi/app.py

Core Flapi classes including FlapiApp and initialization functions.
"""

from __future__ import annotations

import inspect
import os
import re
from functools import partial
from importlib import import_module
from pathlib import Path
from typing import TYPE_CHECKING, Any

import yaml

from ionbus_utils.logging_utils import logger

from ionbus_flapi.config import (
    get_app_name,
    get_config,
    set_app_name,
    set_config,
)
from ionbus_flapi.errors import InitializationError, NotInitializedError
from ionbus_flapi.response import wrap_fastapi_func, wrap_flask_func
from ionbus_flapi.routing import (
    HTML_DOCS,
    URLreg,
    initialize_routing,
    prepare_url,
    register_endpoint_page,
)
from ionbus_flapi.shutdown import shutdown_endpoint

if TYPE_CHECKING:
    from fastapi import FastAPI, Request
    from fastapi.responses import HTMLResponse
    from flask import Flask, Response
    from robyn import Robyn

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
        self.use_proxy = get_config("use_proxy")
        self.proxy_prefix = get_config("proxy_prefix")

        initialize_routing(self)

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

    def __init__(self):
        from flask import Flask

        super().__init__()

        # Get the calling module's directory for static files
        frm = inspect.stack()[2]
        mod = inspect.getmodule(frm[0])
        if not mod:
            raise InitializationError(
                "Initialization must not occur from a headless file."
            )
        try:
            root_path = os.path.dirname(mod.__file__)  # type: ignore
        except AttributeError:
            root_path = ""

        self.app = Flask(
            mod.__name__,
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
        import waitress

        super().serve()

        proxy_args = {}
        if self.use_proxy:
            proxy_args = {
                "trusted_proxy": "localhost",
                "clear_untrusted_proxy_headers": False,
            }

        waitress.serve(
            self.app,
            host=self.host,
            port=self.port,
            threads=self.max_threads,
            **proxy_args,
        )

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
        self.app.mount(
            prepare_url("/static"),
            StaticFiles(directory="static"),
            name="static",
        )
        uvicorn.run(self.app, host=self.host, port=int(self.port))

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
        from ionbus_flapi.shutdown import begin_shutdown

        super().__init__()
        config = Config()
        config.processes = config.workers = 1
        config.disable_openapi = True
        self.app = Robyn(__file__, config=config)
        self.executor = ThreadPoolExecutor(max_workers=self.max_threads)
        self.dash_pool = None
        self.app.shutdown_handler(begin_shutdown)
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

    def serve(self) -> None:
        import signal
        import threading

        from robyn import HttpMethod

        from ionbus_flapi.response import wrap_robyn_func
        from ionbus_flapi.shutdown import begin_shutdown

        super().serve()
        self.app.serve_directory(
            prepare_url("/static"), os.path.abspath("static")
        )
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

        def terminate(signum, frame):
            # Unwind the single-process event loop before running callbacks.
            raise SystemExit(0)

        # Robyn 0.88 reads these ahead of the arguments to start().
        overrides = {"ROBYN_HOST": self.host, "ROBYN_PORT": str(self.port)}
        previous = {key: os.environ.get(key) for key in overrides}
        previous_handler = None
        try:
            os.environ.update(overrides)
            # Robyn handles SIGTERM only in multiprocess mode.
            if threading.current_thread() is threading.main_thread():
                previous_handler = signal.signal(signal.SIGTERM, terminate)
            self.app.start(
                host=self.host, port=int(self.port), _check_port=False
            )
        finally:
            if previous_handler is not None:
                signal.signal(signal.SIGTERM, previous_handler)
            for key, value in previous.items():
                if value is None:
                    os.environ.pop(key, None)
                else:
                    os.environ[key] = value
            begin_shutdown()
            if self.dash_pool is not None:
                self.dash_pool.close()
            self.executor.shutdown(wait=False)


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


def _index_page() -> str:
    """Generate the index/home page listing all endpoints."""
    from ionbus_flapi.request import get_request_context

    title = get_config("title", "Flapi Server")

    # Get current theme from cookie
    try:
        theme = get_request_context().theme
    except Exception:
        theme = "system"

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
        href="{prepare_url('/static/base.css')}">
    <link id="flapiTheme" rel="stylesheet" type="text/css"
        href="{prepare_url(f'/static/themes/{theme}.css')}">
    {theme_js}
    <style>
        .icon {{ height: 30px; width: 30px; cursor: pointer; }}
        #themeDiv {{ display: flex; gap: 5px; position: absolute;
            right: 10px; top: 10px; }}
        #themeDiv > div, #themeDiv > span {{ align-self: center; }}
    </style>
</head>
<body>
    <div id="themeDiv">
        <span>Theme: </span>
        <img src="{prepare_url(f'/static/assets/{theme}-mode.svg')}"
            class="icon" id="themeButton" onclick="cycleTheme()"
            title="Click to cycle: system -> light -> dark" />
    </div>
    <h1>{title}</h1>
"""

    # Add custom index body if configured
    index_body = get_config("index_body")
    if index_body:
        html += f"<div>{index_body}</div><hr>\n"

    # List endpoint groups
    html += "<h2>Available Endpoints</h2>\n"

    for group, endpoints in URLreg.endpoints.items():
        # Ungrouped routes are stored directly in the registry.
        if isinstance(endpoints, URLreg):
            if endpoints.show_in_dir:
                desc = endpoints.description or endpoints.name
                html += f'<p><a href="{endpoints.address}">{desc}</a></p>\n'
            continue
        html += f"<h3>{group}</h3>\n"

        # Add group description if available
        if group in HTML_DOCS:
            html += HTML_DOCS[group]

        html += "<ul>\n"
        for name, urlreg in endpoints.items():
            if urlreg.show_in_dir:
                desc = urlreg.description or name
                html += f'<li><a href="{urlreg.address}">{desc}</a></li>\n'
        html += "</ul>\n"

    # List API endpoints if any
    if URLreg.api_docs:
        html += "<h2>API Endpoints</h2>\n"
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


def initialize(config: str | dict) -> None:
    """Initialize a FlapiApp based on configuration settings.

    Args:
        config: Either a filename of a YAML config file, or a Python
            dictionary with configuration settings.
    """
    global _flapi_app, _server_initialized  # noqa: PLW0603

    if isinstance(config, str):
        with open(config, encoding="utf-8") as f:
            config_obj: dict = yaml.safe_load(f)
    else:
        config_obj = config

    # Set defaults
    config_obj.setdefault("app_type", "flask")
    config_obj.setdefault("host", "127.0.0.1")
    config_obj.setdefault("port", 8000)
    config_obj.setdefault("max_threads", 10)
    config_obj.setdefault("use_proxy", False)
    config_obj.setdefault("proxy_prefix", None)
    config_obj.setdefault("show_shutdown", False)
    config_obj.setdefault("index_body", None)

    # Set title with app_name placeholder substitution
    app_name = config_obj.get("proxy_prefix") or config_obj.get("app_type")
    default_title = "{app_name} Pages Being Served"
    title = config_obj.get("title", default_title)
    if "{app_name}" in title:
        title = title.replace("{app_name}", app_name or "Flapi")
    config_obj["title"] = title

    app_type = config_obj["app_type"]
    if app_type == "flask":
        app_class = FlaskFlapiApp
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

    set_config(config_obj)
    _flapi_app = app_class()
    static = _flapi_app.app.static_folder if app_type == "flask" else "static"
    marker = Path(static) / "flapi-assets" / "active"
    config_obj.pop("_asset_root", None)
    if marker.is_file() and config_obj.get("local_assets", True):
        release = marker.read_text(encoding="utf-8").strip()
        if not re.fullmatch(r"[0-9]+(?:[.-][0-9]+)*", release) or not (
            marker.parent / release / "versions.json"
        ).is_file():
            raise InitializationError(
                "Invalid local assets. Run python -m ionbus_flapi.setup_assets"
            )
        config_obj["_asset_root"] = f"/static/flapi-assets/{release}"
    _server_initialized = True


def serve() -> None:
    """Serve the current initialized Flapi app."""
    if _flapi_app is None:
        raise NotInitializedError(
            "A FlapiApp must be initialized via initialize() before using."
        )
    _register_core_routes()
    _flapi_app.serve()
