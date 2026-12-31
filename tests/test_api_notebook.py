"""Exercise the distributed notebook without requiring a Jupyter server."""

import json
from unittest.mock import Mock

import pytest
import requests
from fastapi.testclient import TestClient

import ionbus_flapi as flapi
from ionbus_flapi import example_project, routing
from ionbus_flapi.examples.APIs import endpoints
from ionbus_flapi.examples.Grids import paged


def cells(path):
    for cell in json.loads(path.read_bytes())["cells"]:
        if cell["cell_type"] == "code":
            assert not cell["outputs"] and cell["execution_count"] is None
            yield cell["id"], "".join(cell["source"])


def test_api_notebook(tmp_path, monkeypatch):
    project = tmp_path / "demo"
    example_project.create_example(project, port=8123, prefix="Desk")
    notebook = project / "APIs/client.ipynb"
    monkeypatch.chdir(project)
    for key, value in (
        ("address_set", set()),
        ("endpoints", {}),
        ("api_docs", {}),
    ):
        monkeypatch.setattr(routing.URLreg, key, value)
    flapi.initialize({"app_type": "fastapi", "proxy_prefix": "Desk"})
    endpoints.initialize()
    flapi.register_api_endpoint("Grids", "OrderPage", paged.data)
    client = TestClient(flapi.get_flapi().app)

    def send(_session, request, **options):
        assert request.url.startswith("http://127.0.0.1:8123/Desk/")
        assert not options["allow_redirects"]
        return client.get(request.path_url)

    monkeypatch.setattr(requests.Session, "send", send)
    scope = {}
    for _, source in cells(notebook):
        exec(source, scope)
    assert scope["identity"]["symbol"] == "AAPL"
    assert scope["page"]["total"] == 25000
    orders = scope["orders"]
    assert len(orders) == 5
    assert set(orders.Desk) == {"West"}
    assert orders.Shares.is_monotonic_decreasing
    notebook.write_text("user edits")
    example_project.update_examples(project)
    assert notebook.read_text() == "user edits"


@pytest.fixture
def setup():
    scope = {}
    for name, code in cells(example_project.EXAMPLES / "APIs/client.ipynb"):
        if name == "request":
            break
        exec(code, scope)
    return scope


@pytest.mark.parametrize("mode", ["interactive", "cached", "service"])
def test_cloudflare_modes(setup, monkeypatch, mode):
    answers = iter(["https://api.example.test/Demo/", "reports"])
    monkeypatch.setattr("builtins.input", lambda _: next(answers))
    auth = Mock()
    monkeypatch.setattr("ionbus_utils.cloudflare_auth.CloudflareAuth", auth)
    base, session = setup["connect"](mode)
    if mode == "service":
        auth.assert_called_once_with("reports")
        login = auth
    else:
        login = (
            auth.interactive if mode == "interactive" else auth.cached_only
        )
        login.assert_called_once_with(
            origin="https://api.example.test", app_url=base
        )
        login.return_value.ensure_authenticated.assert_called_once()
    assert session is login.return_value.requests_session.return_value


@pytest.mark.parametrize("mode", ["basic", "bearer", "caddy"])
def test_gateway_modes(setup, monkeypatch, tmp_path, mode):
    cert = tmp_path / "root.crt"
    cert.touch()
    setup["ca_file"] = cert
    setup["getpass"] = lambda _: "dummy"
    answers = iter(
        ["bob"]
        if mode == "caddy"
        else ["https://api.example.test/Demo", "bob"]
    )
    monkeypatch.setattr("builtins.input", lambda _: next(answers))
    base, session = setup["connect"](mode)
    if mode == "bearer":
        assert session.headers["Authorization"] == "Bearer dummy"
    else:
        assert session.auth == ("bob", "dummy")
    if mode == "caddy":
        assert session.verify == str(cert)
        assert base == "https://localhost:8443/Example_Flapi/"
    else:
        assert base == "https://api.example.test/Demo/"


def test_reject_plaintext_and_sign_in_page(setup, monkeypatch):
    monkeypatch.setattr(
        "builtins.input", lambda _: "http://api.example.test/"
    )
    with pytest.raises(ValueError, match="HTTPS"):
        setup["connect"]("basic")
    session = Mock()
    session.get.return_value.is_redirect = True
    with pytest.raises(RuntimeError, match="redirect"):
        setup["get_json"](session, "https://api.example.test/")
