"""Development setup is opt-in, isolated and repeatable."""

from __future__ import annotations

import io
import os
import stat

import pytest
import yaml

from ionbus_flapi import InitializationError, run_proxy, setup_proxy
from ionbus_flapi.proxy import configure_proxy
from ionbus_flapi.setup_deployment import prepare


def test_prepare(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    binary = tmp_path / "caddy-test"
    binary.write_bytes(b"example")
    config = tmp_path / "config"
    config.mkdir()
    (config / "local.yaml").write_text(
        "proxy_prefix: Demo\nport: 5280\ntitle: Demo on {backend}\n"
        "index_body: Hello {username}!\n"
    )
    setup_proxy.prepare(binary)
    setup = yaml.safe_load(setup_proxy.CONFIG.read_bytes())
    assert setup["proxy_prefix"] == "Demo"
    assert setup["title"] == "Demo on {backend}"
    assert setup["index_body"] == "Hello {username}!"
    assert setup["host"] == "127.0.0.1"
    assert setup["port"] == 5051
    configure_proxy(setup)
    assert setup["require_identity"]
    assert len(setup["_proxy_key"]) == 64
    if os.name == "posix":
        secret = setup_proxy.PROXY / "secret"
        assert stat.S_IMODE(secret.stat().st_mode) == 0o600
    path = setup_proxy.PROXY / "Caddyfile"
    assert "skip_install_trust" in path.read_text()
    path.write_text("custom")
    setup_proxy.prepare()
    assert path.read_text() == "custom"
    assert (setup_proxy.PROXY / "secret").read_text() == setup["_proxy_key"]
    for params in [
        {"use_proxy": False},
        {"public_url": "http://host"},
        {"identity_header": "X-Forwarded-For"},
        {"require_identity": "false"},
        {"proxy_secret_file": "missing"},
    ]:
        with pytest.raises(InitializationError):
            configure_proxy({**setup, **params})


def test_verify_before_unpack(tmp_path, monkeypatch):
    monkeypatch.setattr(setup_proxy, "platform_key", lambda: "mac_arm64")
    monkeypatch.setattr(
        setup_proxy, "urlopen", lambda *args, **kw: io.BytesIO(b"bad")
    )
    with pytest.raises(ValueError, match="SHA-256"):
        setup_proxy.download(tmp_path / "caddy")
    assert not list(tmp_path.iterdir())


def test_deployment(tmp_path):

    users = tmp_path / "users"
    users.write_text("bob bad\nimport /tmp/injection")
    target = tmp_path / "deployment"
    with pytest.raises(ValueError):
        prepare(target, users)
    users.write_text("bob $2a$12$" + "A" * 53 + "\n")
    prepare(target, users)
    with pytest.raises(FileExistsError):
        prepare(target, users)
    private = target / "private"
    key = (private / "secret").read_text()
    if os.name == "posix":
        assert stat.S_IMODE(private.stat().st_mode) == 0o700
        assert stat.S_IMODE(target.stat().st_mode) == 0o700
        assert stat.S_IMODE((private / "secret").stat().st_mode) == 0o444
    assert len(key) == 64 and key in (private / "proxy-key.conf").read_text()
    assert key in (private / "caddy-key").read_text()
    assert (private / "htpasswd").read_text().startswith("bob:$2a$")
    assert "app:5051" in (target / "Caddyfile").read_text()
    assert "bind 127" not in (target / "Caddyfile").read_text()
    assert "proxy_buffering off" in (target / "nginx.conf").read_text()
    assert (target / "image/Dockerfile").is_file()
    for path in target.iterdir():
        if path.is_file():
            assert key not in path.read_text()
    compose = yaml.safe_load((target / "compose.yaml").read_text())
    assert compose["networks"]["backend"]["internal"]
    services = compose["services"]
    assert "ports" not in services["app"]
    assert services["app"]["cap_drop"] == ["ALL"]
    assert services["app"]["healthcheck"]
    assert "USER flapi" in (target / "image/Dockerfile").read_text()
    assert "http2 on;" in (target / "nginx.conf").read_text()
    for proxy in ("caddy", "nginx"):
        assert services[proxy]["ports"] == ["127.0.0.1:8443:8443"]


def test_proxy_keeps_asset_selection(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    assert setup_proxy._local_config()["asset_source"] == "auto"
    config = tmp_path / "config"
    config.mkdir()
    path = config / "local.yaml"
    path.write_text("asset_source: local\nasset_versions:\n  jquery: 3.6.0\n")
    proxy = setup_proxy._local_config()
    assert proxy["asset_source"] == "local"
    assert proxy["asset_versions"] == {"jquery": "3.6.0"}
    path.write_text("jqx_local: true\nplotly_local: false\n")
    proxy = setup_proxy._local_config()
    assert "asset_source" not in proxy
    assert proxy["jqx_local"] and not proxy["plotly_local"]


def test_run_proxy_requires_config(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    setup_proxy.PROXY.mkdir()
    for file in ("Caddyfile", "users", "secret"):
        (setup_proxy.PROXY / file).touch()
    setup_proxy.executable().touch()
    with pytest.raises(SystemExit, match="setup_proxy --dev"):
        run_proxy.main()
