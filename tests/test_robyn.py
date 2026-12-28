"""Exercise the optional Robyn backend without opening a socket."""

from importlib.util import find_spec
from io import BytesIO
from unittest.mock import Mock

import pytest

from ionbus_flapi import app

pytestmark = pytest.mark.skipif(
    find_spec("robyn") is None, reason="Robyn extra"
)


@pytest.mark.parametrize("disconnect", [False, True])
def test_static_file_stream(monkeypatch, disconnect):
    robyn = pytest.importorskip("robyn")

    size = app._FILE_CHUNK_SIZE
    data = bytes(range(256)) * (size // 256 * 3) + b"end"
    source = BytesIO(data)
    path = Mock(suffix=".js")
    path.open.return_value = source
    request = Mock(method="HEAD")
    monkeypatch.setattr(app, "get_request_context", lambda: request)
    app._robyn_file(path)
    path.open.assert_not_called()
    request.method = "GET"
    reply = app._robyn_file(path)
    assert isinstance(reply, robyn.StreamingResponse)
    assert reply.media_type == "text/javascript"
    assert reply.headers.get("X-Content-Type-Options") == "nosniff"
    assert source.tell() == size
    chunks = reply.content
    assert next(chunks) == data[:size]
    assert source.tell() == size
    if disconnect:
        with pytest.raises(StopIteration):
            chunks.throw(GeneratorExit)
    else:
        rest = list(chunks)
        assert max(map(len, rest)) <= size
        assert b"".join(rest) == data[size:]
    assert source.closed


def test_robyn_without_prefix(monkeypatch):
    from robyn.testing import TestClient

    import ionbus_flapi as flapi
    from ionbus_flapi.routing import URLreg

    # The server registries are shared by apps in this interpreter.
    monkeypatch.setattr(URLreg, "address_set", set())
    monkeypatch.setattr(URLreg, "endpoints", {})
    monkeypatch.setattr(URLreg, "api_docs", {})
    flapi.initialize({"app_type": "robyn"})
    server = flapi.get_flapi()
    assert server.server_type() == "Robyn"
    assert server.dash_pool is None

    flapi.register_endpoint(None, "hello", lambda: "Hello", show_in_dir=False)
    flapi.register_endpoint(
        None,
        "forward",
        lambda: flapi.FlapiForwardPage("/hello"),
        show_in_dir=False,
    )
    flapi.register_api_endpoint(
        None, "echo", lambda: flapi.get_request_context().json, methods="POST"
    )
    flapi.register_api_endpoint(
        None,
        "bad",
        lambda: {
            "status": "error",
            "error_code": 422,
            "message": "bad input",
        },
    )
    flapi.register_endpoint(
        None,
        "custom",
        lambda: flapi.get_request_context().method,
        methods=["get", "HEAD", "OPTIONS"],
        show_in_dir=False,
    )
    client = TestClient(server.get_app())
    assert client.head("/hello").status_code == 200
    assert client.head("/bad").status_code == 422
    assert client.options("/hello").status_code == 204
    assert client.options("/custom").text == "OPTIONS"
    assert client.get("/hello").text == "Hello"
    forward = client.get("/forward")
    assert forward.status_code == 200
    assert 'content="0; url=/hello"' in forward.text
    assert client.post("/echo", json_data={"x": 1}).json() == {"x": 1}
    error = client.get("/bad")
    assert error.status_code == 422
    assert error.json() == {"message": "bad input"}


def test_dash_transport(monkeypatch):
    pytest.importorskip("dash")
    from dash import html
    from flask import Response, request
    from robyn.testing import TestClient

    import ionbus_flapi as flapi
    from ionbus_flapi.routing import URLreg

    monkeypatch.setattr(URLreg, "address_set", set())
    monkeypatch.setattr(URLreg, "endpoints", {})
    flapi.initialize({"app_type": "robyn"})
    server = flapi.get_flapi()
    dash = flapi.register_dash_endpoint("demo", "plot")
    dash.layout = html.Div("Dashboard")
    root = "/demo/plot/"

    @dash.server.post(root + "echo")
    def echo():
        assert request.remote_addr == "127.0.0.1"
        assert request.cookies["session"] == "abc"
        assert request.cookies["theme"] == "dark"
        assert flapi.get_request_context().cookies["session"] == "abc"
        assert request.headers.getlist("X-Tag") == ["first, second"]
        assert request.args["q"] == "a +"
        response = Response(
            request.get_data(),
            status=201,
            mimetype="application/octet-stream",
        )
        response.set_cookie("one", "1")
        response.set_cookie("two", "2")
        return response

    @dash.server.get(root + "redirect")
    def redirect():
        return "", 307, {"Location": root + "?a=1"}

    try:
        client = TestClient(server.app)
        payload = bytes(range(256)) * 4096
        response = client.post(
            root + "echo",
            body=payload,
            headers={
                "cookie": ["session=abc", "theme=dark"],
                "x-tag": ["first", "second"],
                "content-type": "application/octet-stream",
            },
            query_params={"q": "a+%2B"},
        )
        assert response.status_code == 201
        assert response.content == payload
        assert response.headers.get_all("set-cookie") == [
            "one=1; Path=/",
            "two=2; Path=/",
        ]
        redirect_response = client.get(root + "redirect")
        assert redirect_response.status_code == 307
        assert redirect_response.headers.get("location") == root + "?a=1"
        assert (
            client.post(
                root + "echo", headers={"content-type": "multipart/form-data"}
            ).status_code
            == 415
        )
    finally:
        server.dash_pool.close()


def test_cancelled_dash_work_keeps_capacity(monkeypatch):
    import asyncio
    import threading
    from types import SimpleNamespace

    pytest.importorskip("dash")
    from ionbus_flapi import robyn_dash

    started = threading.Event()
    release = threading.Event()
    pool = robyn_dash.DashPool(1)
    routes = {}

    def register(method, path, handler):
        routes[method, path] = handler

    def slow(server, address, request):
        started.set()
        assert release.wait(timeout=5)
        return request

    monkeypatch.setattr(robyn_dash, "_dispatch", slow)
    pool.mount(SimpleNamespace(add_route=register), "/demo/", None)
    handle = routes["GET", "/demo/"]

    async def exercise():
        first = asyncio.create_task(handle("first"))
        assert await asyncio.to_thread(started.wait, 2)
        first.cancel()
        with pytest.raises(asyncio.CancelledError):
            await first
        second = asyncio.create_task(handle("second"))
        await asyncio.sleep(0)
        assert (await handle("overflow")).status_code == 503
        release.set()
        assert await second == "second"
        assert await handle("next") == "next"

    try:
        asyncio.run(exercise())
    finally:
        release.set()
        pool.close()
