"""Proxy policy and request consistency across Flapi backends."""

import socket

import pytest

import ionbus_flapi as flapi
from ionbus_flapi.routing import URLreg


@pytest.fixture
def backend(request, monkeypatch):
    backend = request.param
    pytest.importorskip(backend)
    monkeypatch.setattr(URLreg, "address_set", set())
    monkeypatch.setattr(URLreg, "endpoints", {})
    monkeypatch.setattr(URLreg, "api_docs", {})
    flapi.initialize({"app_type": backend, "use_proxy": True})
    server = flapi.get_flapi()
    yield server
    if backend == "robyn":
        if server.dash_pool is not None:
            server.dash_pool.close()
        server.executor.shutdown()


def client_for(server):
    if server.server_type() == "Flask":
        return server.app.test_client()
    if server.server_type() == "FastAPI":
        from fastapi.testclient import TestClient
    else:
        from robyn.testing import TestClient
    return TestClient(server.app)


HOST = {"X-Forwarded-Host": socket.gethostname()}
USER = {**HOST, "X-Webauth-User": "alice"}


@pytest.mark.parametrize("backend", ["flask", "fastapi"], indirect=True)
def test_proxy_pages(backend):
    flapi.register_endpoint(
        None,
        "page",
        lambda: flapi.get_request_context().args["z"],
        show_in_dir=False,
    )
    client = client_for(backend)
    for path in ("/page/", "/missing"):
        assert client.get(path).status_code == 403
        assert client.get(path, headers=HOST).status_code == 403
    assert client.get("/missing", headers=USER).status_code == 404
    assert client.get("/page/?z=1&z=2", headers=USER).text == "2"
    assert client.get("/page/?z=1&z=", headers=USER).text == ""


@pytest.mark.parametrize(
    "backend", ["flask", "fastapi", "robyn"], indirect=True
)
def test_dash_proxy(backend):
    pytest.importorskip("dash")
    if backend.server_type() == "FastAPI":
        pytest.importorskip("a2wsgi")
    from dash import html
    from flask import request

    dash = flapi.register_dash_endpoint("demo", "plot")
    dash.layout = html.Div("Protected")
    root = "/demo/plot/"
    route = "/" if backend.server_type() == "FastAPI" else root

    @dash.server.get(route + "identity")
    def identity():
        return "|".join(
            [
                request.headers.get("X-Webauth-User", ""),
                request.headers.get("Remote-User", ""),
            ]
        )

    client = client_for(backend)
    for path in ("", "_dash-layout", "_dash-dependencies", "assets/test.css"):
        url = root + path
        if not path and backend.server_type() == "Robyn":
            url = root.rstrip("/")  # TestClient skips live URL normalization.
        assert client.get(url).status_code == 403, path
    assert (
        client.post(root + "_dash-update-component", headers=HOST).status_code
        == 403
    )
    assert client.get(root + "_dash-layout", headers=USER).status_code == 200
    assert client.get(root + "identity", headers=USER).text == "alice|"
    if backend.server_type() == "Flask":
        # WSGI has already folded aliases, so ambiguous fields must fail.
        merged = {**HOST, "Remote-User": "alice, other"}
        assert (
            client.get(root + "identity", headers=merged).status_code == 403
        )
        return
    for fields, expected in (
        ({"X-Webauth-User": "alice", "X_Webauth_User": "other"}, "alice|"),
        ({"remote_user": "alice", "Remote-User": "other"}, "|alice"),
        ({"X-Webauth-User": "alice", "remote_user": "other"}, "alice|"),
    ):
        result = client.get(root + "identity", headers={**HOST, **fields})
        assert result.status_code == 200
        assert result.text == expected


@pytest.mark.parametrize(
    "backend", ["flask", "fastapi", "robyn"], indirect=True
)
def test_fixed_origin_and_identity(backend, tmp_path, monkeypatch):
    from ionbus_flapi import config
    from ionbus_flapi.proxy import configure_proxy

    secret = tmp_path / "secret"
    secret.write_text("x" * 64)
    options = dict(
        config._config,
        public_url="https://localhost:8443",
        identity_header="X-Login",
        proxy_secret_file=str(secret),
    )
    configure_proxy(options)
    monkeypatch.setattr(config, "_config", options)

    def identity():
        req = flapi.get_request_context()
        return f"{req.authenticated_user}|{req.base_url}|{req.headers.get('x-flapi-proxy')}"

    flapi.register_endpoint(None, "who", identity, show_in_dir=False)
    client = client_for(backend)
    headers = {
        "Host": "localhost:8443",
        "X-Flapi-Proxy": secret.read_text(),
        "X-Login": "bob",
    }

    def fetch(h):
        return client.get("/who", headers=h)

    for name in headers:
        assert (
            fetch({k: v for k, v in headers.items() if k != name}).status_code
            == 403
        )
    for name, bad in [
        ("X-Login", "bob,george"),
        ("Host", "localhost:8443.example"),
        ("X-Flapi-Proxy", "bad"),
    ]:
        assert fetch({**headers, name: bad}).status_code == 403
    reply = fetch(
        {**headers, "X-Webauth-User": "george", "Remote-User": "other"}
    )
    assert reply.status_code == 200
    user, url, supplied = reply.text.split("|")
    assert user == "bob"
    assert url.rstrip("/") == "https://localhost:8443/who"
    assert supplied == "None"
    options["require_identity"] = False
    assert fetch(
        {k: v for k, v in headers.items() if k != "X-Login"}
    ).text.startswith("None|")
