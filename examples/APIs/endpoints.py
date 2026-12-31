"""API endpoint pages

APIs/mirror
    An endpoint that mirrors the parameters back as
    JSON string
"""

from __future__ import annotations

from ionbus_flapi import (
    get_request_context,
    register_api_endpoint,
)
from ionbus_utils.logging_utils import logger

MODULE_NAME = "APIs"
HTML_DESCRIPTION = """<li>API endpoints for programmatic access.
"""


def initialize() -> None:
    """Initialize API Endpoints."""
    register_api_endpoint(
        MODULE_NAME,
        "mirror",
        api_mirror_function,
        methods=["GET", "POST"],
    )

    register_api_endpoint(
        MODULE_NAME,
        "error",
        api_error_function,
        methods=["GET", "POST"],
    )


def api_mirror_function() -> dict:
    """Echo query parameters and the username seen by Flapi."""
    params = dict(get_request_context().args)
    logger.info(f"{params}")
    params["user"] = get_request_context().username
    return params


def api_error_function() -> dict:
    """Error function:
    Immediately throws an exception"""
    raise RuntimeError("Sorry, eh?")
