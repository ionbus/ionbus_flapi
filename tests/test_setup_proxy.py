"""Development setup is opt-in, isolated and repeatable."""

from __future__ import annotations

import io

import pytest
import yaml

from ionbus_flapi import InitializationError, setup_proxy
from ionbus_flapi.proxy import configure_proxy


def test_prepare(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    binary = tmp_path / "caddy-test"
    binary.write_bytes(b"example")
    config = tmp_path / "config"
    config.mkdir()
    (config / "local.yaml").write_text("proxy_prefix: Demo\nport: 5280\n")
    setup_proxy.prepare(binary)
    setup = yaml.safe_load(setup_proxy.CONFIG.read_bytes())
    assert setup["proxy_prefix"] == "Demo"
    assert setup["host"] == "127.0.0.1"
    assert setup["port"] == 5051
    configure_proxy(setup)
    assert setup["require_identity"]
    assert len(setup["_proxy_key"]) == 64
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
