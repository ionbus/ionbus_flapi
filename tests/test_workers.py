"""Module ownership of managed jobs."""

import threading

import pytest

import ionbus_flapi as flapi
from ionbus_flapi import routing
from ionbus_utils.threading_utils import ThreadManager


def test_module_workers(monkeypatch):
    """Local names are independent and stay bound outside initialization."""
    monkeypatch.setattr(routing, "get_config", lambda name, default: {})
    monkeypatch.setattr(
        routing,
        "ROUTING_PROVIDER",
        type("Routes", (), {"url_dict": {}}),
        raising=False,
    )
    with pytest.raises(RuntimeError, match="initialization"):
        flapi.module_workers()

    modules = []

    def setup():
        modules.append(flapi.module_workers())

    for name in ("Equities", "Futures"):
        flapi.register_endpoint_group(setup, name)

    equities, futures = modules
    with pytest.raises(RuntimeError, match="initialization"):
        flapi.module_workers()

    ran = threading.Event()
    jobs = []
    try:
        for module in modules:
            jobs.append(
                module.periodic(
                    "daily_data", ran.set, 3600, run_immediately=False
                )
            )
        with pytest.raises(ValueError, match="already registered"):
            equities.scheduler("daily_data")
        with pytest.raises(ValueError, match="local"):
            futures.stop("Equities.daily_data")
        assert equities.get("daily_data") is ThreadManager.get(
            "Equities.daily_data"
        )
        equities.stop("daily_data")
        assert jobs[0].join(2)
        futures.get("daily_data").trigger()
        assert ran.wait(2)
        timer = equities.scheduler("updates", use_timezones=True)
        jobs.append(timer)
        assert timer.name == "Equities.updates"
        ran.clear()
        timer.call_later(0, ran.set)
        assert ran.wait(2)
        jobs.append(futures.register("updates", ran.clear))
        assert jobs[-1].join(2)
        assert not ran.is_set()
    finally:
        for job in jobs:
            job.stop()
            assert job.join(2)
            ThreadManager.unregister(job.name)
