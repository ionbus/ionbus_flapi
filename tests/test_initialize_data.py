"""One startup call, then at most one pending successor per group."""

from datetime import datetime, timedelta, timezone
from threading import Event, current_thread
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

import ionbus_flapi as flapi
from ionbus_flapi import routing
from ionbus_utils.threading_utils import ThreadManager

PAST = datetime(2001, 1, 1)
NAME = "Equities.initialize_data"


@pytest.fixture(autouse=True)
def registry(monkeypatch):
    monkeypatch.setattr(routing, "get_config", lambda name, default: {})
    monkeypatch.setattr(
        routing,
        "ROUTING_PROVIDER",
        SimpleNamespace(url_dict={}),
        raising=False,
    )
    before = set(ThreadManager.get_all_statuses())
    yield
    for name in set(ThreadManager.get_all_statuses()) - before:
        ThreadManager.stop(name)
        assert ThreadManager.join(name, 3)
        ThreadManager.unregister(name)


def test_startup_only():
    order = []

    def routes():
        order.append("routes")

    def data():
        order.append(flapi.module_workers().module)

    flapi.register_endpoint_group(routes, "Equities", initialize_data=data)
    assert order == ["routes", "Equities"]
    assert NAME not in ThreadManager.get_all_statuses()


def test_disabled(monkeypatch):
    monkeypatch.setattr(
        routing, "get_config", lambda *_: {"RunModule": False}
    )
    call = Mock()
    flapi.register_endpoint_group(call, "Equities", initialize_data=call)
    call.assert_not_called()


def test_startup_errors():
    call = Mock(side_effect=ValueError("cold start"))
    with pytest.raises(ValueError, match="cold start"):
        flapi.register_endpoint_group(None, "Equities", initialize_data=call)
    with pytest.raises(TypeError, match="datetime"):
        flapi.register_endpoint_group(
            None, "Equities", initialize_data=lambda: 5
        )
    with pytest.raises(RuntimeError, match="initialization"):
        flapi.module_workers()
    assert NAME not in ThreadManager.get_all_statuses()


@pytest.mark.parametrize("zone", [None, timezone.utc])
def test_rearm_until_none(zone):
    calls = []
    routes = Mock()
    done = Event()

    def load():
        calls.append((flapi.module_workers().module, current_thread()))
        if len(calls) < 3:
            return PAST.replace(tzinfo=zone)
        done.set()
        return None

    flapi.register_endpoint_group(routes, "Equities", initialize_data=load)
    assert done.wait(3)
    timer = ThreadManager.get(NAME)
    assert timer.join(3)
    assert not timer.pending()
    assert timer.status.executions == 2
    assert not timer.status.failures
    assert routes.call_count == 1
    assert len(calls) == 3
    assert calls[0] == ("Equities", current_thread())
    assert calls[1] == calls[2]
    assert calls[1][0] == "Equities" and calls[1][1] is not current_thread()


def test_mode_mismatch_stops():
    times = iter([PAST, PAST.replace(tzinfo=timezone.utc)])
    flapi.register_endpoint_group(
        None, "Equities", initialize_data=lambda: next(times)
    )
    timer = ThreadManager.get(NAME)
    assert timer.join(3)
    assert timer.status.failures == 1
    assert not timer.pending()


def test_independent_groups_and_stop_during_load():
    entered, release, other = Event(), Event(), Event()

    def slow():
        if current_thread() is caller:
            return PAST
        entered.set()
        assert release.wait(5)
        return datetime.now() + timedelta(hours=1)

    caller = current_thread()
    fast = Mock(side_effect=[PAST, None])

    def load():
        when = fast()
        if when is None:
            other.set()
        return when

    try:
        flapi.register_endpoint_group(None, "Equities", initialize_data=slow)
        assert entered.wait(3)
        flapi.register_endpoint_group(None, "Futures", initialize_data=load)
        assert other.wait(3)
        timer = ThreadManager.get(NAME)
        timer.stop()
    finally:
        release.set()
    assert timer.join(3)
    assert not timer.pending()
    assert not timer.status.failures
    assert fast.call_count == 2


def test_pending_successor_and_failure():
    start = Event()

    def fail():
        if start.is_set():
            raise OSError("source unavailable")
        start.set()
        return PAST

    flapi.register_endpoint_group(None, "Equities", initialize_data=fail)
    timer = ThreadManager.get(NAME)
    assert timer.join(3)
    assert timer.status.failures == 1
    assert not timer.pending()


def test_single_future_successor():
    then = datetime.now(timezone.utc) + timedelta(days=1)
    call = Mock(return_value=then)
    flapi.register_endpoint_group(None, "Equities", initialize_data=call)
    timer = ThreadManager.get(NAME)
    assert len(timer.pending()) == 1
    assert timer.use_timezones is True
    call.assert_called_once_with()


def test_invalid_successor_stops_and_names_group(caplog):
    callback = Mock(side_effect=[PAST, "tomorrow"])
    flapi.register_endpoint_group(None, "Equities", initialize_data=callback)
    timer = ThreadManager.get(NAME)
    assert timer.join(3)
    assert not timer.pending()
    assert timer.status.failures == 1
    assert "Equities.initialize_data failed. No further calls" in caplog.text
    assert "must return a datetime or None" in caplog.text
