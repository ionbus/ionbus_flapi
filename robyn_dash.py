"""Buffered, in-process WSGI bridge loaded only for Robyn Dash routes."""

from __future__ import annotations

import asyncio
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from contextvars import copy_context
from threading import BoundedSemaphore

from robyn import Headers, Response
from werkzeug.http import is_hop_by_hop_header
from werkzeug.test import EnvironBuilder, run_wsgi_app

from ionbus_flapi.config import get_config
from ionbus_flapi.request import HTTPRequest, set_request_context
from ionbus_flapi.response import (
    AuthenticationError,
    BadAccessError,
    Endpoint,
)


def _dispatch(server, address, request):
    req = HTTPRequest.from_robyn(request)
    try:
        req.user = Endpoint.verify_request(req)
    except (BadAccessError, AuthenticationError) as error:
        return Response(
            403, {"Content-Type": "text/html"}, body=error.error_page()
        )
    set_request_context(req)

    # Robyn discards multipart boundaries before Python sees the body.
    if req.headers.get("content-type", "").lower().startswith("multipart/"):
        return Response(
            415, {}, body="Multipart Dash requests are unsupported"
        )

    path, _, query = req.full_path.partition("?")
    if path.rstrip("/") == address.rstrip("/"):
        path = address
    host = req.url_root
    scheme = request.url.scheme
    if get_config("use_proxy"):
        host = req.headers.get("x-forwarded-host", host).split(",")[0].strip()
        proto = req.headers.get("x-forwarded-proto", "").split(",")[0].strip()
        if proto in ("http", "https"):
            scheme = proto
    # Werkzeug combines repeated fields with commas in the WSGI environ.
    # Use Flapi's semicolon-joined cookies and the verified proxy values.
    headers = []
    raw = request.headers
    for key, value in req.headers.items():
        if key in ("host", "content-length") or is_hop_by_hop_header(key):
            continue
        if key in (
            "cookie",
            "authorization",
            "content-type",
            "x-webauth-user",
            "remote_user",
        ) or key.startswith("x-forwarded-"):
            headers.append((key, value))
        else:
            headers.extend((key, item) for item in raw.get_all(key))
    with closing(
        EnvironBuilder(
            path=path,
            base_url=f"{scheme}://{host}/",
            query_string=query,
            method=req.method,
            headers=headers,
            data=req.body,
            environ_overrides={"REMOTE_ADDR": req.remote_addr or ""},
            multithread=True,
        )
    ) as builder:
        chunks, status, fields = run_wsgi_app(
            server, builder.get_environ(), buffered=True
        )
        response_headers = Headers({})
        for key, value in fields:
            if not is_hop_by_hop_header(key):
                response_headers.append(key, value)
        return Response(
            int(status.split()[0]), response_headers, body=b"".join(chunks)
        )


class DashPool:
    """Share workers across Dash apps. Queue at most one job per worker."""

    def __init__(self, workers: int):
        self._executor = ThreadPoolExecutor(
            max_workers=workers, thread_name_prefix="dash"
        )
        self._capacity = BoundedSemaphore(2 * workers)

    def close(self):
        self._executor.shutdown(wait=False, cancel_futures=True)

    def mount(self, app, address, server):
        async def handle(request):
            if not self._capacity.acquire(blocking=False):
                return Response(
                    503, {"Retry-After": "1"}, body="Dash is busy"
                )
            try:
                job = self._executor.submit(
                    copy_context().run, _dispatch, server, address, request
                )
            except BaseException:
                self._capacity.release()
                raise
            # Cancelled HTTP tasks can leave WSGI code running in its thread.
            job.add_done_callback(lambda _: self._capacity.release())
            return await asyncio.wrap_future(job)

        for method in (
            "GET",
            "HEAD",
            "POST",
            "OPTIONS",
            "PUT",
            "PATCH",
            "DELETE",
        ):
            app.add_route(method, address, handle)
            app.add_route(method, address + "*path", handle)
