"""Check the same file URLs across all supported backends."""

from __future__ import annotations

import pytest

import ionbus_flapi as flapi
from ionbus_flapi import routing
from ionbus_flapi.app import _register_core_routes
from ionbus_flapi.example_sources import ExampleSources
from ionbus_flapi.routing import URLreg


@pytest.fixture(params=["fastapi", "flask", "robyn"])
def server(request, tmp_path, monkeypatch):
    backend = request.param
    pytest.importorskip(backend)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(URLreg, "address_set", set())
    monkeypatch.setattr(URLreg, "endpoints", {})
    root = tmp_path / "static"
    docs = root / "docs"
    docs.mkdir(parents=True)
    (docs / "README.md").write_text("# Report\n\n![Graph](chart.png)")
    (docs / "chart.png").write_bytes(b"image")
    (root / "empty").mkdir()
    (root / "file & one.txt").write_text("hello")
    (root / ".private").write_text("hidden")
    (root / "README.md").write_text("# Welcome")
    (tmp_path / "outside.md").write_text("outside")
    servers = []

    def start(**options):
        flapi.initialize(
            dict(app_type=backend, proxy_prefix="Demo", **options)
        )
        instance = flapi.get_flapi()
        servers.append(instance)
        if backend == "flask":
            instance.app.static_folder = str(root)
        _register_core_routes()
        flapi.register_markdown_endpoint()
        if backend == "flask":
            return instance.app.test_client()
        if backend == "fastapi":
            from fastapi.testclient import TestClient  # noqa: PLC0415

            monkeypatch.setattr(
                "uvicorn.Server.run", lambda *args, **kwargs: None
            )
            instance.serve()
        else:
            from robyn.testing import TestClient  # noqa: PLC0415

            instance._register_static()
        return TestClient(instance.app)

    start.robyn = backend == "robyn"
    yield start
    for instance in servers:
        if backend == "robyn":
            instance.executor.shutdown()


def test_default(server, tmp_path):
    client = server()
    for route in ["markdown/", "markdown/docs/", "markdown/docs/README.md"]:
        url = "/Demo/" + route
        if server.robyn and route.endswith("/"):
            # Native Robyn normalizes trailing slashes before routing.
            reply = client.get(url.rstrip("/"))
            assert reply.status_code == 307
            assert reply.headers["Location"] == url + "README.md"
            url += "README.md"
        reply = client.get(url)
        assert reply.status_code == 200, (route, reply.status_code)
        assert 'id="flapi-markdown-style"' in reply.text
    assert 'src="chart.png"' in reply.text
    assert client.get("/Demo/markdown/docs/chart.png").text == "image"
    for route in [
        "markdown/empty/",
        "markdown/missing.md",
        "static/docs/",
        "static/",
    ]:
        assert client.get("/Demo/" + route).status_code == 404, route
    (tmp_path / "static/docs/README.md").write_text("**changed**")
    assert (
        "<strong>changed</strong>" in client.get("/Demo/markdown/docs/").text
    )
    if server.robyn:
        result = client.get(
            "/Demo/markdown", query_params={"filename": "docs/README.md"}
        )
    else:
        result = client.get("/Demo/markdown?filename=docs/README.md")
    assert result.status_code in (200, 302, 307)


def test_listing(server):
    client = server(static_directory_listing=True)
    result = client.get("/Demo/static" if server.robyn else "/Demo/static/")
    assert result.status_code == 200
    assert 'href="/Demo/static/docs/"' in result.text
    assert "file &amp; one.txt" in result.text
    assert "file%20%26%20one.txt" in result.text
    assert ".private" not in result.text
    sub = client.get("/Demo/static/docs/")
    assert "Parent directory" in sub.text
    assert "chart.png" in sub.text
    assert client.get("/Demo/static/docs/README.md").text.startswith(
        "# Report"
    )
    assert client.get("/Demo/markdown/empty/").status_code == 404


def test_independent_flags(server):
    client = server(static_directory_listing=True, serve_markdown=False)
    assert client.get("/Demo/static/docs/").status_code == 200
    assert client.get("/Demo/markdown/docs/").status_code == 404
    assert client.get("/Demo/markdown/docs/README.md").status_code == 404


def test_outside_root(server, tmp_path):
    root = tmp_path / "static"
    try:
        (root / "empty/README.md").symlink_to(tmp_path / "outside.md")
    except OSError:
        pytest.skip("symlinks unavailable")
    client = server(static_directory_listing=True)
    for route in [
        "markdown/empty/",
        "markdown/empty/README.md",
        "static/empty/README.md",
        "markdown?filename=../outside.md",
    ]:
        assert client.get("/Demo/" + route).status_code == 404
    assert "README.md" not in client.get("/Demo/static/empty/").text


@pytest.mark.parametrize(
    "key", ["serve_markdown", "static_directory_listing"]
)
def test_flags_require_boolean(key):
    with pytest.raises(flapi.InitializationError, match=key):
        flapi.initialize({"app_type": "fastapi", key: "false"})


@pytest.mark.parametrize("enabled", [True, False])
def test_homepage_guide(server, tmp_path, enabled):
    images = tmp_path / "static/images"
    images.mkdir()
    (images / "ionbus_flapi.png").write_bytes(b"image")
    client = server(serve_markdown=enabled, index_body="<p>Welcome</p>")
    link = 'href="/Demo/markdown/docs/README.md"'
    logo = 'src="/Demo/static/images/ionbus_flapi.png"'
    ordinary = client.get("/Demo").text
    assert link not in ordinary and logo not in ordinary
    routing.ROUTING_PROVIDER.example_sources = ExampleSources(tmp_path)
    home = client.get("/Demo")
    assert home.status_code == 200
    assert "<p>Welcome</p>" in home.text
    assert (
        home.text.index("<h1>")
        < home.text.index(logo)
        < home.text.index("<p>Welcome</p>")
    )
    if not server.robyn:  # Native static files bypass Robyn’s test client.
        assert (
            client.get("/Demo/static/images/ionbus_flapi.png").text == "image"
        )
    assert (link in home.text) == enabled
    assert ("This guide is a Markdown file" in home.text) == enabled
    (tmp_path / "static/docs/README.md").unlink()
    assert link not in client.get("/Demo").text


def test_local_greeting(server):
    client = server(index_body="Hello {username}!")
    response = client.get("/Demo", headers={"X-Webauth-User": "fake"})
    assert "Hello!" in response.text


def test_verified_greeting(server, tmp_path):
    secret = tmp_path / "secret"
    secret.write_text("x" * 64)
    client = server(
        use_proxy=True,
        public_url="https://localhost",
        proxy_secret_file=str(secret),
        identity_header="X-Login",
        require_identity=False,
        title="{app_name} on {backend}",
        index_body="<h2>Hello {username}!</h2><p>{backend} {other}</p>",
    )
    headers = {"Host": "localhost", "X-Flapi-Proxy": secret.read_text()}
    for user, greeting in [
        ("cplager", "Hello cplager!"),
        ("A&B<test>", "Hello A&amp;B&lt;test&gt;!"),
        (None, "Hello!"),
    ]:
        request_headers = dict(headers)
        if user:
            request_headers["X-Login"] = user
        response = client.get("/Demo", headers=request_headers)
        assert response.status_code == 200
        backend = flapi.get_flapi().server_type()
        assert f"<title>Demo on {backend}</title>" in response.text
        assert f"<h2>{greeting}</h2>" in response.text
        assert f"<p>{backend} {{other}}</p>" in response.text
