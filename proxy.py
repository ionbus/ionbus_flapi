"""Check proxy identity before Dash or streaming routes consume a body."""

from __future__ import annotations

from collections.abc import Iterable, Iterator

from ionbus_flapi.request import HTTPRequest
from ionbus_flapi.response import (
    AuthenticationError,
    BadAccessError,
    Endpoint,
)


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
        if canonical in ("x-webauth-user", "remote-user"):
            continue
        if not canonical.startswith("x-forwarded-"):
            yield key, value
    if username:
        key = (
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
    req.headers = headers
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
    if headers.get("x-webauth-user"):
        request.environ.pop("HTTP_REMOTE_USER", None)
    return None


class FastAPIProxy:
    """Verify HTTP requests before the ASGI-to-WSGI conversion."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)

        from starlette.responses import HTMLResponse

        fields = [
            (key.decode("latin1").lower(), value.decode("latin1"))
            for key, value in scope["headers"]
        ]
        headers = dict(fields)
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
