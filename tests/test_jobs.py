"""Background report ownership, lifecycle and cache recovery."""

from __future__ import annotations

import time
from datetime import date
from threading import Event
from types import SimpleNamespace

import pytest

from ionbus_flapi import JobStore, jobs
from ionbus_flapi.examples.LiveData import reports, startup


def test_job_progress_bounds_and_expiry(monkeypatch):
    started, finish = Event(), Event()

    def work(update):
        update(20, "First pass")
        started.set()
        assert finish.wait(5)
        return b"done"

    now = 0
    monkeypatch.setattr(jobs, "time", SimpleNamespace(monotonic=lambda: now))
    store = JobStore(capacity=1, ttl=2)
    with pytest.raises(ValueError):
        store.submit("", work)
    monkeypatch.setattr(
        jobs, "timestamped_unique_id", lambda: "timestamp_unique"
    )
    key = store.submit("Bob", work)
    assert key == "timestamp_unique"
    try:
        assert started.wait(3)
        now = 5
        assert store.get("George", key) is None
        assert store.get("Bob", key).percent == 20
        with pytest.raises(RuntimeError):
            store.submit("Bob", work)
    finally:
        finish.set()
        store.shutdown()
    assert store.get("Bob", key).result == b"done"
    now += 2
    assert store.get("Bob", key) is None


def test_report_access_and_failure(monkeypatch):
    handlers = {}
    store = JobStore()
    request = SimpleNamespace(
        args={}, cookies={reports.COOKIE: "Bob"}, json={}, method="POST"
    )

    def register(group, name, func, **kwargs):
        handlers[name] = func

    monkeypatch.setattr(reports, "JobStore", lambda **kwargs: store)
    monkeypatch.setattr(reports, "get_request_context", lambda: request)
    monkeypatch.setattr(reports, "register_api_endpoint", register)
    monkeypatch.setattr(reports, "register_endpoint", register)
    monkeypatch.setattr(
        reports, "register_shutdown_callback", lambda cb: None
    )
    monkeypatch.setattr(
        reports, "time", SimpleNamespace(sleep=lambda _: None)
    )
    monkeypatch.setattr(reports, "url", lambda n: "/demo/" + n)
    reports.register()
    submit = handlers["submit_report"].__wrapped__
    request.cookies = {}
    assert "Enable cookies" in submit()["message"]
    request.cookies = {reports.COOKIE: "Bob"}
    key = submit()["id"]
    request.json = {"fail": True}
    failed = submit()["id"]
    for _ in range(200):
        if all(store.get("session:Bob", k).expires for k in (failed, key)):
            break
        time.sleep(0.01)
    store.shutdown()
    request.args = {"id": failed}
    assert handlers["report_status"]()["state"] == "failed"
    assert "unavailable" in handlers["report_csv"]()
    request.args = {"id": key}
    for route in ("progress", "details", "result"):
        assert key in handlers[route]().objects[0].html
    assert handlers["report_csv"]().content.endswith(b"10,1000\r\n")
    for cookies in [{}, {reports.COOKIE: "George"}]:
        request.cookies = cookies
        assert handlers["report_status"]()["state"] == "unavailable"
        for route in ("progress", "details", "result", "report_csv"):
            assert "unavailable" in handlers[route]()


def test_dated_cache(tmp_path, monkeypatch):
    waits = []
    monkeypatch.setattr(startup, "time", SimpleNamespace(sleep=waits.append))
    fri = date(2026, 1, 9)
    mon = date(2026, 1, 12)
    frame, source = startup.load(tmp_path, fri)
    assert source == "Fresh load"
    for day in (fri, date(2026, 1, 11)):
        warm, source = startup.load(tmp_path, day)
        assert warm.equals(frame) and source == "Warm cache"
    assert len(waits) == 1
    assert startup.load(tmp_path, mon)[0].attrs["date"] == mon
    path = tmp_path / "opening.pkl.gz"
    path.write_bytes(b"partial")
    assert startup.load(tmp_path, mon)[1] == "Fresh load"
    previous = path.read_bytes()

    def fail(*args, **kwargs):
        raise OSError("Full disk")

    monkeypatch.setattr(startup.pd.DataFrame, "to_pickle", fail)
    fresh, source = startup.load(tmp_path, date(2026, 1, 13))
    assert fresh.attrs["date"] == date(2026, 1, 13)
    assert "cache not saved" in source
    assert path.read_bytes() == previous
    assert list(tmp_path.iterdir()) == [path]


def test_shutdown_stops_queue_and_running_work():
    started = Event()
    unexpected = Event()
    store = JobStore(workers=1, per_owner=2)

    def work(progress):
        started.set()
        for i in range(100):
            time.sleep(0.01)
            progress(i, "working")
        unexpected.set()

    first = store.submit("Bob", work)
    assert started.wait(2)
    second = store.submit("Bob", lambda _: unexpected.set())
    with pytest.raises(jobs.JobUnavailable, match="limit"):
        store.submit("Bob", work)
    third = store.submit("Jane", lambda _: unexpected.set())
    store.shutdown()
    assert not unexpected.is_set()
    for user, key in [("Bob", first), ("Bob", second), ("Jane", third)]:
        job = store.get(user, key)
        assert job.state == "failed" and job.expires
        assert "shutting down" in job.message
    with pytest.raises(jobs.JobUnavailable, match="shutting down"):
        store.submit("Bob", work)


def test_late_progress_and_exception_paths():
    store = JobStore(workers=1)
    callbacks = []

    def stop(_):
        raise SystemExit(1)

    keys = [
        store.submit("Bob", callbacks.append),
        store.submit("Bob", stop),
        store.submit("Bob", lambda p: p(True, "invalid")),
    ]
    try:
        for _ in range(200):
            if all(store.get("Bob", key).expires for key in keys):
                break
            time.sleep(0.01)
        callbacks[0](99, "late")
        assert [store.get("Bob", key).state for key in keys] == [
            "complete",
            "failed",
            "failed",
        ]
        assert all(store.get("Bob", key).expires for key in keys)
    finally:
        store.shutdown()


def test_cache_locked_at_replace(tmp_path, monkeypatch):
    monkeypatch.setattr(
        startup, "time", SimpleNamespace(sleep=lambda _: None, time=time.time)
    )
    original = tmp_path / "opening.pkl.gz"
    startup.load(tmp_path, date(2026, 1, 9))
    before = original.read_bytes()

    def locked(*_):
        raise PermissionError("locked")

    monkeypatch.setattr(startup.Path, "replace", locked)
    frame, source = startup.load(tmp_path, date(2026, 1, 12))
    assert "cache not saved" in source
    assert frame.attrs["date"] == date(2026, 1, 12)
    assert list(tmp_path.iterdir()) == [original]
    assert original.read_bytes() == before
