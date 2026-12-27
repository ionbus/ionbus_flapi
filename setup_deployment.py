"""Create a private local Compose example from Caddy test accounts."""

from __future__ import annotations

import argparse
import re
import secrets
import shutil
from pathlib import Path

import yaml

from ionbus_flapi.setup_proxy import PROXY, TEMPLATE


def prepare(destination: Path, users: Path) -> None:
    """Use only validated password hashes. Never copy the development CA."""
    accounts = users.read_text(encoding="utf-8").splitlines()
    if not accounts or not all(
        re.fullmatch(
            r"[A-Za-z0-9][A-Za-z0-9_.@-]* \$2[aby]\$\d{2}\$[./A-Za-z0-9]{53}",
            line,
        )
        for line in accounts
    ):
        raise ValueError("Expected Caddy account names and bcrypt hashes")
    destination.mkdir(mode=0o700, parents=True)
    private = destination / "private"
    private.mkdir(mode=0o700)
    (destination / ".gitignore").write_text("/private/\n.env\n")
    key = secrets.token_hex(32)
    for name, body in {
        "secret": key,
        "proxy-key.conf": f'proxy_set_header X-Flapi-Proxy "{key}";\n',
        "caddy-key": f"header_up X-Flapi-Proxy {key}\n",
        "users": "\n".join(accounts) + "\n",
        "htpasswd": "".join(
            line.replace(" ", ":") + "\n" for line in accounts
        ),
    }.items():
        path = private / name
        path.write_text(body, encoding="utf-8")
        path.chmod(0o600)
    # Each container gets only the read-only file it needs. Arbitrary
    # container UIDs can read the mount without host DAC capabilities.
    # On the host, both enclosing directories are owner-only (0700).
    (private / "secret").chmod(0o444)
    (private / "htpasswd").chmod(0o644)
    config = {
        "app_type": "fastapi",
        "host": "0.0.0.0",
        "port": 5051,
        "proxy_prefix": "Example_Flapi",
        "asset_source": "auto",
        "use_proxy": True,
        "identity_header": "X-Webauth-User",
        "require_identity": True,
        "public_url": "https://localhost:8443",
        "proxy_secret_file": "/run/flapi-secret",
    }
    (destination / "proxy.yaml").write_text(
        yaml.safe_dump(config, sort_keys=False), encoding="utf-8"
    )
    (destination / "proxy.yaml").chmod(0o644)
    caddy = (
        TEMPLATE.read_text(encoding="utf-8")
        .replace("\tbind 127.0.0.1\n", "")
        .replace("127.0.0.1:5051", "app:5051")
        .replace("import users", "import private/users")
        .replace(
            "header_up X-Flapi-Proxy {env.FLAPI_PROXY_KEY}",
            "import private/caddy-key",
        )
    )
    (destination / "Caddyfile").write_text(caddy, encoding="utf-8")
    for name in ("compose.yaml", "nginx.conf", "flapi.service", "README.md"):
        shutil.copyfile(TEMPLATE.parent / name, destination / name)
    (destination / "image").mkdir()
    shutil.copyfile(
        TEMPLATE.parent / "Dockerfile", destination / "image/Dockerfile"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--users", type=Path, default=PROXY / "users")
    args = parser.parse_args()
    try:
        prepare(args.directory, args.users)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    print(f"See {args.directory / 'README.md'} for the two proxy profiles.")


if __name__ == "__main__":
    main()
