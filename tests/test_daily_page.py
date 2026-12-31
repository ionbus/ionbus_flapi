"""Verify the actual example route and both schedulers without waiting."""

from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

from fastapi.testclient import TestClient

import ionbus_flapi as flapi
from ionbus_flapi import routing
from ionbus_flapi.examples.DailyData import endpoints
from ionbus_utils.threading_utils import ThreadManager


def test_daily_page(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    for name, value in [("address_set", set()), ("endpoints", {})]:
        monkeypatch.setattr(routing.URLreg, name, value)
    now = datetime.now(timezone.utc).replace(
        hour=7, minute=0, second=0, microsecond=0
    ) + timedelta(days=2)

    def read_clock(tz):
        return now.astimezone(tz)

    monkeypatch.setattr(endpoints, "datetime", SimpleNamespace(now=read_clock))
    flapi.initialize(
        {
            "app_type": "fastapi",
            "proxy_prefix": "Demo",
            "DailyData": {"timezone": "UTC"},
        }
    )
    try:
        flapi.register_endpoint_group(
            endpoints.initialize,
            "DailyData",
            initialize_data=endpoints.initialize_data,
        )
        client = TestClient(flapi.get_flapi().app)

        def read():
            response = client.get("/Demo/DailyData/positions")
            assert response.status_code == 200
            return response.text

        page = read()
        assert "07:00:00 UTC" in page
        assert "valuation — ready" in page
        assert "LiveValue" in page
        assert (
            len(ThreadManager.get("DailyData.initialize_data").pending()) == 1
        )
        quotes = ThreadManager.get("DailyData.quotes")
        assert quotes.status.executions == 0
        now += timedelta(minutes=5)
        endpoints.refresh_quotes()
        assert "07:05:00 UTC" in read()
    finally:
        for name in ("DailyData.quotes", "DailyData.initialize_data"):
            if name in ThreadManager.get_all_statuses():
                ThreadManager.stop(name)
                assert ThreadManager.join(name, 2)
                ThreadManager.unregister(name)
