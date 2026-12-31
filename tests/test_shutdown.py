"""Exercise the public server lifecycle with real sockets and processes."""

import os
import signal
import socket
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path
from threading import Event

import pytest
import requests

import ionbus_flapi as flapi
from ionbus_utils.threading_utils import ThreadManager


def run_server():
    Path("static").mkdir()
    flapi.initialize(
        {
            "app_type": os.environ["BACKEND"],
            "port": int(os.environ["PORT"]),
            "proxy_prefix": "Test",
            "shutdown_code": "test-only",
        }
    )

    def record(message):
        with Path("events").open("a") as stream:
            print(message, file=stream)

    def setup():
        if os.environ["TRIGGER"] == "SIGTERM":
            stream = flapi.EventStreamManager(
                "Demo", modes=flapi.EventStreamTypes.DIV
            )
            stream.register(flapi.get_flapi())
            assert ThreadManager.get("TestModule.expire_Demo")
        workers = flapi.module_workers()
        workers.register(
            "job",
            lambda: (flapi.get_shutdown_event().wait(), record("worker")),
        )
        workers.scheduler("scheduler").call_later(3600, record, "unexpected")

    started = Event()
    first = True

    def initialize_data():
        nonlocal first
        if started.is_set():
            raise AssertionError("Refresh rearmed during shutdown")
        if not first:
            started.set()
            assert flapi.get_shutdown_event().wait(15)
            record("refresh")
        first = False
        return datetime(2001, 1, 1)

    def cleanup():
        assert ThreadManager.is_shutting_down()
        record("cleanup")
        if os.environ["TRIGGER"] == "overlap":
            while not Path("release").exists():
                time.sleep(0.01)
        raise ValueError("deliberate cleanup failure")

    if os.environ["BACKEND"] == "robyn":
        flapi.get_flapi().app.startup_handler(lambda: Path("startup").touch())
    flapi.register_endpoint_group(
        setup, "TestModule", initialize_data=initialize_data
    )
    assert started.wait(3)
    flapi.register_shutdown_callback(cleanup)
    flapi.register_shutdown_callback(lambda: record("last"))
    flapi.serve()
    assert ThreadManager.get("TestModule.scheduler").join(0)
    timer = ThreadManager.get("TestModule.initialize_data")
    assert timer.join(0) and not timer.pending() and not timer.status.failures
    record("returned")


def wait_for_server(proc, url, events):
    deadline = time.monotonic() + 15
    while proc.poll() is None and time.monotonic() < deadline:
        try:
            response = requests.get(url + "?code=wrong", timeout=2)
            assert "Invalid Code" in response.text
            break
        except requests.ConnectionError:
            time.sleep(0.05)
    else:
        pytest.fail("Server did not start")
    requests.head(url + "?code=test-only", timeout=2)
    assert not events.exists()


def trigger_shutdown(proc, url, trigger, events):
    if trigger in ("http", "overlap"):
        response = requests.get(url + "?code=test-only", timeout=3)
        assert "Shutting Down" in response.text
    if trigger == "overlap":
        deadline = time.monotonic() + 3
        while not events.exists() or "cleanup" not in events.read_text():
            assert time.monotonic() < deadline
            time.sleep(0.01)
        proc.send_signal(signal.SIGTERM)
        proc.send_signal(signal.SIGINT)
        (events.parent / "release").touch()
    elif trigger != "http":
        proc.send_signal(getattr(signal, trigger))


@pytest.mark.parametrize("backend", ["flask", "fastapi", "robyn"])
@pytest.mark.parametrize("trigger", ["http", "SIGINT", "SIGTERM", "overlap"])
def test_shutdown(tmp_path, backend, trigger):
    pytest.importorskip(backend)
    if sys.platform == "win32" and trigger != "http":
        pytest.skip("POSIX process signals")
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    env = dict(
        os.environ,
        PYTHONPATH=os.pathsep.join(sys.path),
        PORT=str(port),
        BACKEND=backend,
        TRIGGER=trigger,
    )
    url = f"http://127.0.0.1:{port}/Test/shutdown"
    events = tmp_path / "events"
    with (tmp_path / "server.log").open("w+") as log:
        proc = subprocess.Popen(
            [sys.executable, __file__],
            env=env,
            cwd=tmp_path,
            stdout=log,
            stderr=log,
        )
        stream = None
        try:
            wait_for_server(proc, url, events)
            if backend == "robyn":
                assert (tmp_path / "startup").exists()
            if trigger == "SIGTERM":
                stream = requests.get(
                    url.replace("shutdown", "_Demo_streaming?tickers=test"),
                    stream=True,
                    timeout=4,
                )
                assert stream.status_code == 200
                assert next(stream.iter_lines(chunk_size=1)).startswith(
                    b"id:"
                )
            trigger_shutdown(proc, url, trigger, events)
            assert proc.wait(timeout=6) == 0
            lines = events.read_text().splitlines()
            assert sorted(lines) == [
                "cleanup",
                "last",
                "refresh",
                "returned",
                "worker",
            ]
            assert lines[-1] == "returned"
            assert lines.index("cleanup") < lines.index("last")
        finally:
            if stream is not None:
                stream.close()
            if proc.poll() is None:
                proc.kill()
                proc.wait()
            log.seek(0)
            print(log.read()[-1500:])


if __name__ == "__main__":
    run_server()
