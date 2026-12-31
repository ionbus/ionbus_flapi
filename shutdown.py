"""flapi/shutdown.py

Server shutdown functionality with callback registration.
"""

from __future__ import annotations

import signal
import threading
from collections.abc import Iterator
from contextlib import contextmanager
from queue import SimpleQueue
from typing import Callable

from ionbus_flapi.config import get_config
from ionbus_flapi.request import get_request_context
from ionbus_flapi.routing import prepare_url
from ionbus_utils.logging_utils import logger
from ionbus_utils.threading_utils import ThreadManager


def _get_client_addr() -> str:
    """Get client address, handling both Flask and FastAPI."""
    ctx = get_request_context()
    try:
        return ctx.remote_addr
    except AttributeError:
        # FastAPI doesn't have remote_addr in our implementation
        return "unknown"


# Module-level state
_shutdown_callbacks: list[Callable[[], None]] = []
_shutdown_flag = threading.Event()


def is_shutting_down() -> bool:
    """Check if the server is shutting down.

    Returns:
        True if shutdown has been initiated, False otherwise.

    Example:
        while not is_shutting_down():
            # Do work
            time.sleep(0.5)
    """
    return _shutdown_flag.is_set()


def get_shutdown_event() -> threading.Event:
    """Get the shutdown event for use in wait() calls.

    Returns:
        The threading.Event that gets set when shutdown is initiated.

    Example:
        # Wait up to 1 second, or until shutdown
        shutdown_event = get_shutdown_event()
        shutdown_event.wait(timeout=1.0)
    """
    return _shutdown_flag


def register_shutdown_callback(callback: Callable[[], None]) -> None:
    """Register a function to be called when the server shuts down.

    Args:
        callback: A callable that takes no arguments. Will be called
            during shutdown before the server exits.

    Example:
        def cleanup():
            print("Cleaning up resources...")

        register_shutdown_callback(cleanup)
    """
    with _shutdown_lock:
        if is_shutting_down():
            raise RuntimeError("Shutdown already started")
        _shutdown_callbacks.append(callback)


def _run_shutdown_callbacks() -> None:
    """Execute all registered shutdown callbacks."""
    for callback in _shutdown_callbacks:
        try:
            callback()
        except (Exception, SystemExit):
            logger.exception("Error in shutdown callback")


_shutdown_lock = threading.Lock()
_requests: SimpleQueue[None] = SimpleQueue()
_shutdown_complete = threading.Event()


def request_shutdown(*_signal_args: object) -> None:
    """Hand off signals and HTTP requests without joining on a server thread."""
    _requests.put(None)


def shutdown_complete() -> bool:
    return _shutdown_complete.is_set()


@contextmanager
def shutdown_lifecycle() -> Iterator[None]:
    """Keep cleanup off event loops and out of signal handlers."""

    def coordinate() -> None:
        _requests.get()
        begin_shutdown()

    coordinator = threading.Thread(target=coordinate, name="Flapi.shutdown")
    coordinator.start()
    previous = {}
    try:
        if threading.current_thread() is threading.main_thread():
            for sig in (signal.SIGINT, signal.SIGTERM):
                previous[sig] = signal.signal(sig, request_shutdown)
        yield
    finally:
        request_shutdown()
        coordinator.join()
        for sig, handler in previous.items():
            signal.signal(sig, handler)


def begin_shutdown() -> None:
    """Notify background tasks once, whether stopped by HTTP or the server."""
    with _shutdown_lock:
        if _shutdown_flag.is_set():
            return
        _shutdown_flag.set()
    try:
        # Signal every worker before callbacks release resources or unblock I/O.
        ThreadManager.stop_all(timeout=0)
        _run_shutdown_callbacks()
        ThreadManager.stop_all(timeout=None)
    finally:
        _shutdown_complete.set()


def shutdown_endpoint() -> str:
    """Handle shutdown requests.

    Checks the shutdown code from query params against config.
    If valid, runs callbacks and initiates server shutdown.

    Returns:
        HTML response indicating success or failure.
    """
    ctx = get_request_context()
    # A health check must never trigger shutdown.
    if ctx.method == "HEAD":
        return ""
    provided_code = ctx.args.get("code", "")
    expected_code = get_config("shutdown_code")

    if not expected_code:
        return _shutdown_response(
            "Shutdown Disabled",
            "Shutdown endpoint is not configured. "
            "Set 'shutdown_code' in your config file.",
            success=False,
        )

    if provided_code != expected_code:
        logger.warning(
            f"Invalid shutdown code attempt from {_get_client_addr()}"
        )
        return _shutdown_response(
            "Invalid Code",
            "The provided shutdown code is incorrect.",
            success=False,
        )

    logger.info(f"Shutdown initiated from {_get_client_addr()}")

    request_shutdown()

    return _shutdown_response(
        "Shutting Down",
        "Server is shutting down. Goodbye!",
        success=True,
    )


def _shutdown_response(title: str, message: str, success: bool) -> str:
    """Generate HTML response for shutdown endpoint."""
    color = "green" if success else "red"
    home_url = prepare_url("/")

    return f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>{title}</title>
    <link rel="stylesheet" type="text/css"
        href="{prepare_url('/static/base.css')}">
</head>
<body>
    <h1 style="color: {color};">{title}</h1>
    <p>{message}</p>
    <p><a href="{home_url}">Go home</a></p>
</body>
</html>
"""
