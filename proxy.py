"""Check proxy identity before Dash or streaming routes consume a body."""

from __future__ import annotations

import re
from collections.abc import Iterable, Iterator
from pathlib import Path
from urllib.parse import urlsplit

from ionbus_flapi.config import get_config
from ionbus_flapi.errors import InitializationError
from ionbus_flapi.request import HTTPRequest
from ionbus_flapi.response import (
    AuthenticationError,
    BadAccessError,
    Endpoint,
)


def configure_proxy(config: dict) -> None:
    """Opt into a fixed external origin and authenticated proxy connection."""
    config.pop("_proxy_key", None)
    if not any(
        k in config
        for k in (
            "public_url",
            "proxy_secret_file",
            "identity_header",
            "require_identity",
        )
    ):
        return  # Existing proxy installations keep the legacy header contract.
    if config["use_proxy"] is not True:
        raise InitializationError(
            "Proxy identity options require use_proxy: true"
        )
    origin = config.get("public_url") or ""
    parts = urlsplit(origin)
    if (
        parts.scheme != "https"
        or not parts.hostname
        or parts.username is not None
        or parts.path not in ("", "/")
        or parts.query
        or parts.fragment
        or any(c.isspace() for c in origin)
    ):
        raise InitializationError(
            "public_url must be an HTTPS origin without a path"
        )
    config["public_url"] = "https://" + parts.netloc.lower()
    key = config.setdefault("identity_header", "X-Webauth-User")
    if not isinstance(key, str):
        raise InitializationError("Expected a string identity_header")
    key = key.lower()
    if not re.fullmatch(
        r"(?:x-[a-z0-9-]+|remote-user)", key
    ) or key.startswith(("x-forwarded-", "x-flapi-proxy")):
        raise InitializationError(
            "Use a dedicated X- identity header or Remote-User"
        )
    config["identity_header"] = key
    if type(config.setdefault("require_identity", True)) is not bool:
        raise InitializationError("require_identity must be a boolean")
    try:
        secret = (
            Path(config["proxy_secret_file"])
            .read_text(encoding="ascii")
            .strip()
        )
    except (KeyError, OSError, UnicodeError, TypeError) as exc:
        raise InitializationError(
            "Missing or unreadable proxy_secret_file"
        ) from exc
    if not re.fullmatch(r"[a-zA-Z0-9_-]{32,}", secret):
        raise InitializationError(
            "Use a random proxy key of at least 32 characters"
        )
    config["_proxy_key"] = secret


def checked_headers(
    fields: Iterable[tuple[str, str]],
    headers: dict[str, str],
    username: str | None,
) -> Iterator[tuple[str, str]]:
    """Strip aliases before WSGI maps hyphens and underscores to the same key.

    Keep repeated ordinary fields. Rebuild proxy fields from the values used
    for verification and forward the selected identity exactly once.
    """
    for key, value in fields:
        canonical = key.lower().replace("_", "-")
        if canonical in (
            "x-webauth-user",
            "remote-user",
            "x-flapi-proxy",
            get_config("identity_header"),
        ):
            continue
        if not canonical.startswith("x-forwarded-"):
            yield key, value
    if username:
        key = get_config("identity_header") or (
            "x-webauth-user"
            if headers.get("x-webauth-user")
            else "remote_user"
        )
        yield key, username
    for key, value in headers.items():
        if key.startswith("x-forwarded-") and "_" not in key:
            yield key, value


def _verify(headers: dict[str, str]) -> str:
    req = HTTPRequest()
    req.headers = headers.copy()
    req.username = HTTPRequest.get_username(req)
    return Endpoint.verify_request(req)


def check_flask_proxy():
    """Run before Flask dispatches a view, including Dash's own views."""
    from flask import Response, request

    headers = {key.lower(): value for key, value in request.headers.items()}
    # WSGI has already combined aliases. Reject ambiguous identities rather
    # than forwarding a list of users to Dash.
    if "remote-user" in headers:
        headers["remote_user"] = headers["remote-user"]
    try:
        _verify(headers)
    except (AuthenticationError, BadAccessError) as error:
        return Response(error.error_page(), status=403, mimetype="text/html")
    if get_config("_proxy_key"):
        request.environ.pop("HTTP_X_FLAPI_PROXY", None)
        request.environ["flapi.proxy_verified"] = True
        request.environ["wsgi.url_scheme"] = "https"
        if get_config("identity_header") != "x-webauth-user":
            request.environ.pop("HTTP_X_WEBAUTH_USER", None)
        if get_config("identity_header") != "remote-user":
            request.environ.pop("HTTP_REMOTE_USER", None)
    elif headers.get("x-webauth-user"):
        request.environ.pop("HTTP_REMOTE_USER", None)
    return None


class FastAPIProxy:
    """Verify HTTP requests before the ASGI-to-WSGI conversion."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] == "websocket" and get_config("_proxy_key"):
            # Flapi has no authenticated WebSocket adapter.
            await send({"type": "websocket.close", "code": 1008})
            return
        if scope["type"] != "http":
            return await self.app(scope, receive, send)

        from starlette.responses import HTMLResponse

        fields = [
            (key.decode("latin1").lower(), value.decode("latin1"))
            for key, value in scope["headers"]
        ]
        headers = dict(fields)
        if get_config("_proxy_key"):
            for field in (
                get_config("identity_header"),
                "x-flapi-proxy",
                "host",
            ):
                if sum(k == field for k, _ in fields) > 1:
                    headers[field] = ","
            scope = dict(scope, scheme="https", flapi_proxy_verified=True)
        try:
            username = _verify(headers)
        except (AuthenticationError, BadAccessError) as error:
            response = HTMLResponse(error.error_page(), status_code=403)
            return await response(scope, receive, send)

        filtered = [
            (key.encode("latin1"), value.encode("latin1"))
            for key, value in checked_headers(fields, headers, username)
        ]
        await self.app(dict(scope, headers=filtered), receive, send)
