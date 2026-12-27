"""Proxy policy and request consistency across Flapi backends."""

import asyncio
import socket

import pytest

import ionbus_flapi as flapi
from ionbus_flapi import config
from ionbus_flapi.proxy import FastAPIProxy, configure_proxy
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
    for name in ("X-Login", "X-Flapi-Proxy"):
        if backend.server_type() == "Robyn":
            # Robyn's test client accepts a dictionary. Add the second
            # header to its multidict before the adapter reads the request.
            original = flapi.request.HTTPRequest.from_robyn

            def repeated(request, name=name, original=original):
                request.headers.append(name, headers[name])
                return original(request)

            with monkeypatch.context() as patch:
                patch.setattr(
                    flapi.request.HTTPRequest,
                    "from_robyn",
                    staticmethod(repeated),
                )
                assert fetch(headers).status_code == 403
        else:
            assert (
                fetch([*headers.items(), (name, headers[name])]).status_code
                == 403
            )
    options["require_identity"] = False
    assert fetch(
        {k: v for k, v in headers.items() if k != "X-Login"}
    ).text.startswith("None|")


@pytest.mark.parametrize(
    "backend", ["flask", "fastapi", "robyn"], indirect=True
)
def test_legacy_user_is_not_authenticated(backend):
    def identity():
        request = flapi.get_request_context()
        return f"{request.user}|{request.authenticated_user}"

    flapi.register_endpoint(None, "legacy", identity, show_in_dir=False)
    reply = client_for(backend).get("/legacy", headers=USER)
    assert reply.text == "alice|None"


@pytest.mark.parametrize("backend", ["robyn"], indirect=True)
def test_verified_static(backend, tmp_path, monkeypatch):

    monkeypatch.chdir(tmp_path)
    root = tmp_path / "static"
    (root / "js").mkdir(parents=True)
    (root / "js/test.js").write_text("ok")
    (tmp_path / "private.txt").write_text("private")
    monkeypatch.setattr(
        config,
        "_config",
        {
            **config._config,
            "public_url": "https://localhost",
            "_proxy_key": "a" * 64,
            "identity_header": "x-login",
            "require_identity": True,
        },
    )
    # Simulate a host registry returning text/plain for scripts.
    monkeypatch.setattr(
        "ionbus_flapi.app.guess_type", lambda _: ("text/plain", None)
    )
    backend._register_static()
    client = client_for(backend)
    headers = {"Host": "localhost", "X-Login": "bob"}
    assert (
        client.get("/static/js/test.js", headers=headers).status_code == 403
    )
    headers["X-Flapi-Proxy"] = "a" * 64
    reply = client.get("/static/js/test.js", headers=headers)
    assert reply.status_code == 200 and reply.text == "ok"
    assert reply.headers.get("Content-Type") == "text/javascript"
    assert reply.headers.get("X-Content-Type-Options") == "nosniff"
    for path in ("missing", "js", "%2e%2e/private.txt"):
        assert (
            client.get("/static/" + path, headers=headers).status_code == 404
        )


def test_verified_proxy_rejects_unhandled_websocket(monkeypatch):

    monkeypatch.setattr(config, "_config", {"_proxy_key": "secret"})
    events = []

    async def send(event):
        events.append(event)

    asyncio.run(FastAPIProxy(None)({"type": "websocket"}, None, send))
    assert events == [{"type": "websocket.close", "code": 1008}]
