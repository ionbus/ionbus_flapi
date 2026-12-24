"""Tests for flapi/app.py."""

from __future__ import annotations

import pytest

import ionbus_flapi.app as app_module
from ionbus_flapi import FlapiForwardPage, routing
from ionbus_flapi.app import (
    FlapiApp,
    _not_found_handler,
    _register_core_routes,
    get_flapi,
    initialize,
)
from ionbus_flapi.config import get_app_name, get_config, set_config
from ionbus_flapi.errors import NotInitializedError
from ionbus_flapi.routing import URLreg, register_endpoint


def _client(backend):
    app = get_flapi().get_app()
    if backend == "flask":
        return app.test_client()
    from fastapi.testclient import TestClient  # noqa: PLC0415

    return TestClient(app)


class TestNotFoundHandler:
    """Tests for _not_found_handler."""

    def setup_method(self):
        """Set up test config."""
        set_config({"proxy_prefix": "Example_Flapi"})

    def test_returns_html(self):
        """Test that handler returns HTML."""
        result = _not_found_handler()
        assert "<html>" in result
        assert "404" in result
        assert "Not Found" in result

    @pytest.mark.parametrize("backend", ["flask", "fastapi"])
    def test_unknown_url_returns_404(self, backend):
        initialize({"app_type": backend, "proxy_prefix": "Example_Flapi"})
        client = _client(backend)

        response = client.get("/nope")
        assert response.status_code == 404
        assert "Page Not Found" in response.text
        assert 'href="/Example_Flapi"' in response.text

    def test_includes_home_link(self):
        """Test that handler includes home link."""
        result = _not_found_handler()
        assert "Go home" in result
        assert 'href="/Example_Flapi"' in result


@pytest.mark.parametrize("backend", ["flask", "fastapi"])
def test_index_with_ungrouped_routes(backend, monkeypatch):
    monkeypatch.setattr(URLreg, "address_set", set())
    monkeypatch.setattr(URLreg, "endpoints", {})
    initialize({"app_type": backend, "proxy_prefix": "demo"})
    register_endpoint(
        None, "hello", lambda: "Hello", ep_description="Hello page"
    )
    register_endpoint(None, "hidden", lambda: "Hidden", show_in_dir=False)
    _register_core_routes()
    client = _client(backend)

    response = client.get("/demo")
    assert response.status_code == 200
    assert '<a href="/demo/hello">Hello page</a>' in response.text
    assert "/demo/hidden" not in response.text


class TestInitialize:
    """Tests for initialize function."""

    def test_initialize_with_dict(self):
        """Test initialization with dictionary config."""
        config = {
            "app_type": "fastapi",
            "host": "localhost",
            "port": 8080,
        }
        initialize(config)

        assert get_config("app_type") == "fastapi"
        assert get_config("host") == "localhost"
        assert get_config("port") == 8080

    def test_initialize_sets_defaults(self):
        """Test that defaults are set."""
        # Use fastapi since Flask requires module context from inspect
        initialize({"app_type": "fastapi"})

        # app_type was explicitly set, but other defaults should apply
        assert get_config("host") == "127.0.0.1"
        assert get_config("port") == 8000
        assert get_config("max_threads") == 10
        assert get_config("use_proxy") is False

    def test_get_flapi_after_initialize(self):
        """Test getting FlapiApp after initialization."""
        initialize({"app_type": "fastapi"})
        app = get_flapi()
        assert isinstance(app, FlapiApp)


class TestGetFlapi:
    """Tests for get_flapi function."""

    def test_raises_before_initialize(self):
        """Test that NotInitializedError is raised before init."""
        # Reset state
        app_module._flapi_app = None
        app_module._server_initialized = False

        with pytest.raises(NotInitializedError):
            get_flapi()


class TestFlapiApp:
    """Tests for FlapiApp class."""

    def test_server_type(self):
        """Test server_type returns NONE for base class."""
        assert FlapiApp.server_type() == "NONE"


@pytest.mark.parametrize("backend", ["flask", "fastapi"])
def test_forward_page_endpoint(backend, monkeypatch):
    monkeypatch.setattr(URLreg, "address_set", set())
    monkeypatch.setattr(URLreg, "endpoints", {})
    initialize({"app_type": backend})
    register_endpoint(
        None, "forward", lambda: FlapiForwardPage("/hello"), show_in_dir=False
    )
    client = _client(backend)
    response = client.get("/forward")
    assert response.status_code == 200
    assert 'content="0; url=/hello"' in response.text


@pytest.mark.parametrize("stage", ["constructor", "routing"])
def test_failed_startup_keeps_previous_server(monkeypatch, stage):
    initialize({"app_type": "flask", "port": 8111, "proxy_prefix": "old"})
    previous = get_flapi()
    provider = routing.ROUTING_PROVIDER

    def fail(*args, **kwargs):
        raise RuntimeError("startup failed")

    if stage == "constructor":
        monkeypatch.setattr("fastapi.FastAPI", fail)
    else:
        monkeypatch.setattr(routing.RoutingProvider, "create", fail)
    with pytest.raises(RuntimeError, match="startup failed"):
        initialize({"app_type": "fastapi", "port": 8222})

    assert get_flapi() is previous
    assert routing.FLAPI_APP is previous
    assert routing.ROUTING_PROVIDER is provider
    assert get_app_name() == "Flask"
    assert get_config("port") == 8111
    assert get_config("proxy_prefix") == "old"
    response = previous.get_app().test_client().get("/missing")
    assert 'href="/old"' in response.text
