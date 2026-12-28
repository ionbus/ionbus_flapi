"""Prepare an isolated loopback Caddy instance for the example server."""

from __future__ import annotations

import argparse
import getpass
import hashlib
import os
import platform
import re
import secrets
import shutil
import subprocess
import tarfile
import tempfile
import zipfile
from pathlib import Path
from urllib.request import urlopen

import yaml

from ionbus_flapi.assets import LEGACY_ASSET_KEYS

VERSION = "2.11.9"
# GitHub release asset digests, pinned with the version.
DIGESTS = {
    "linux_amd64": "5b8cb7faf8726a2028ad96a66e54e6e81e8f361bc6175e5d22bbd997cc5177fb",
    "linux_arm64": "5e377cff994fc9362a6fcf695c53f226cfca3a3ef85bd3a3687cf252d6310165",
    "mac_amd64": "22af256a2cc45606f6bfa8786cd89130529331319665926f4e972234a658fb30",
    "mac_arm64": "d075afc620376679a77b453399bf7ada264cab3280b2833e4ed1372abc0c1c13",
    "windows_amd64": "ad93112d335ee687100c4c9f11bced16ca590377976b7fe7883882b9e797e472",
    "windows_arm64": "bdf5fa34e7f3646ee04f59634d66cbcbfa39516f08108d8661ff3ceb3913a0c7",
}
PROXY = Path(".flapi-proxy")
CONFIG = Path("config/local_proxy.yaml")
TEMPLATE = Path(__file__).with_name("deployment") / "Caddyfile"


def platform_key() -> str:
    system = platform.system().lower().replace("darwin", "mac")
    machine = platform.machine().lower()
    arch = {"x86_64": "amd64", "aarch64": "arm64"}.get(machine, machine)
    return f"{system}_{arch}"


def executable() -> Path:
    return (PROXY / ("caddy.exe" if os.name == "nt" else "caddy")).resolve()


def download(destination: Path) -> None:
    key = platform_key()
    if key not in DIGESTS:
        raise ValueError(
            f"Unsupported Caddy platform {key}. Use --caddy PATH."
        )
    ext = "zip" if key.startswith("windows") else "tar.gz"
    url = (
        f"https://github.com/caddyserver/caddy/releases/download/v{VERSION}/"
        f"caddy_{VERSION}_{key}.{ext}"
    )
    with tempfile.TemporaryDirectory(dir=destination.parent) as temp:
        archive = Path(temp) / "archive"
        digest = hashlib.sha256()
        with urlopen(url, timeout=60) as response:
            with archive.open("wb") as output:
                while block := response.read(1024 * 1024):
                    digest.update(block)
                    output.write(block)
        if digest.hexdigest() != DIGESTS[key]:
            raise ValueError("Caddy download failed SHA-256 verification")
        binary = Path(temp) / destination.name
        if ext == "zip":
            with zipfile.ZipFile(archive) as package:
                with package.open("caddy.exe") as src:
                    with binary.open("wb") as output:
                        shutil.copyfileobj(src, output)
        else:
            with tarfile.open(archive) as package:
                member = package.getmember("caddy")
                if not member.isfile():
                    raise ValueError("Invalid Caddy executable")
                with package.extractfile(member) as src:
                    with binary.open("wb") as output:
                        shutil.copyfileobj(src, output)
        binary.chmod(0o700)
        binary.replace(destination)


def set_user(name: str, password: str) -> None:
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.@-]*", name):
        raise ValueError("Choose a simple username without spaces")
    if (
        not password
        or len(password.encode()) > 72
        or "\n" in password
        or "\r" in password
    ):
        raise ValueError("Use a nonempty password of at most 72 UTF-8 bytes")
    hashed = (
        subprocess.run(
            [
                str(executable()),
                "hash-password",
                "--algorithm",
                "bcrypt",
                "--bcrypt-cost",
                "12",
            ],
            input=password.encode(),
            stdout=subprocess.PIPE,
            check=True,
        )
        .stdout.decode()
        .strip()
    )
    users = PROXY / "users"
    lines = users.read_text().splitlines() if users.exists() else []
    lines = [line for line in lines if not line.startswith(name + " ")]
    lines.append(f"{name} {hashed}")
    with tempfile.NamedTemporaryFile("w", dir=PROXY, delete=False) as out:
        out.write("\n".join(lines) + "\n")
    Path(out.name).replace(users)


def _local_config() -> dict:
    config = {
        "app_type": "fastapi",
        "host": "127.0.0.1",
        "port": 5051,
        "proxy_prefix": "Example_Flapi",
    }
    base = Path("config/local.yaml")
    if base.is_file():
        defaults = yaml.safe_load(base.read_bytes())
        for key in (
            "proxy_prefix",
            "title",
            "index_body",
            "asset_source",
            "asset_versions",
            *LEGACY_ASSET_KEYS,
        ):
            if key in defaults:
                config[key] = defaults[key]
    if not any(key in config for key in LEGACY_ASSET_KEYS):
        config.setdefault("asset_source", "auto")
    config.update(
        use_proxy=True,
        identity_header="X-Webauth-User",
        require_identity=True,
        public_url="https://localhost:8443",
        proxy_secret_file=str(PROXY / "secret"),
    )
    return config


def prepare(binary: Path | None = None) -> None:
    """Prepare the dev files without changing existing passwords or configs."""
    config = _local_config()
    if CONFIG.exists():
        existing = yaml.safe_load(CONFIG.read_bytes())
        if (
            not isinstance(existing, dict)
            or existing.get("proxy_secret_file")
            != config["proxy_secret_file"]
        ):
            raise ValueError(f"Refusing to replace existing {CONFIG}")
    PROXY.mkdir(mode=0o700, exist_ok=True)
    ignored = PROXY / ".gitignore"
    if not ignored.exists():
        ignored.write_text("*\n")
    elif "*" not in ignored.read_text().splitlines():
        raise ValueError(f"Ensure {ignored} ignores all generated files")
    if not executable().exists():
        if binary:
            shutil.copyfile(binary, executable())
            executable().chmod(0o700)
        else:
            download(executable())
    if not (PROXY / "Caddyfile").exists():
        shutil.copyfile(TEMPLATE, PROXY / "Caddyfile")
    if not (PROXY / "secret").exists():
        flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
        with os.fdopen(
            os.open(PROXY / "secret", flags, 0o600), "w"
        ) as stream:
            stream.write(secrets.token_hex(32))
    CONFIG.parent.mkdir(exist_ok=True)
    if not CONFIG.exists():
        CONFIG.write_text(
            yaml.safe_dump(config, sort_keys=False), encoding="utf8"
        )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument(
        "--dev", action="store_true", help="Prepare the two-user HTTPS demo"
    )
    mode.add_argument(
        "--add-user",
        metavar="NAME",
        help="Add a user or change their password",
    )
    parser.add_argument(
        "--caddy",
        type=Path,
        help="Copy an existing Caddy instead of downloading",
    )
    args = parser.parse_args()
    try:
        if args.dev:
            prepare(args.caddy)
            users = PROXY / "users"
            names = [
                n
                for n in ("bob", "george")
                if not users.exists()
                or not any(
                    line.startswith(n + " ")
                    for line in users.read_text().splitlines()
                )
            ]
        else:
            if not executable().is_file():
                parser.error("Run --dev first")
            names = [args.add_user]
        for name in names:
            set_user(
                name, getpass.getpass(f"Local test password for {name}: ")
            )
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        parser.error(str(exc))
    print(
        "Start or restart both commands from this directory in separate terminals:"
    )
    print(f"python app.py {CONFIG}")
    print("python -m ionbus_flapi.run_proxy")


if __name__ == "__main__":
    main()
