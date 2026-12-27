"""Run the local development proxy in the foreground."""

from __future__ import annotations

import os
import subprocess

import yaml

from ionbus_flapi.setup_proxy import CONFIG, PROXY, executable


def main() -> None:
    if not all(
        path.is_file()
        for path in (
            CONFIG,
            executable(),
            PROXY / "users",
            PROXY / "Caddyfile",
            PROXY / "secret",
        )
    ):
        raise SystemExit("Run python -m ionbus_flapi.setup_proxy --dev first")
    env = dict(
        os.environ, FLAPI_PROXY_KEY=(PROXY / "secret").read_text().strip()
    )
    config = yaml.safe_load(CONFIG.read_bytes())
    prefix = (config.get("proxy_prefix") or "").strip("/")
    print("Open https://localhost:8443/" + (prefix + "/" if prefix else ""))
    print(
        "Local CA certificate:", PROXY / "data/pki/authorities/local/root.crt"
    )
    try:
        result = subprocess.run(
            [str(executable()), "run", "--config", "Caddyfile"],
            cwd=PROXY,
            env=env,
            check=False,
        )
    except KeyboardInterrupt:
        return
    raise SystemExit(result.returncode)


if __name__ == "__main__":
    main()
