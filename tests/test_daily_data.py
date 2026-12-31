"""Use simulated wall times and real, private gzip caches."""

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pandas as pd
import pytest

from ionbus_flapi.examples.DailyData import daily

DAY = datetime(2026, 1, 15)
HOUR = timedelta(hours=1)


def test_three_stages_and_restart(tmp_path, monkeypatch):
    now = DAY + 3 * HOUR
    report = daily.DailyData(tmp_path, lambda: now)
    for hour in (3, 4, 5):
        now = DAY + hour * HOUR
        expected = DAY + (hour + 1 if hour < 5 else 27) * HOUR
        assert report.initialize_data() == expected
        assert report.snapshot.frame.attrs["hour"] == hour
        assert len(list(tmp_path.glob("*.pkl.gz"))) == hour - 2
    result = report.snapshot.frame
    assert (result.Value == (result.Shares * result.Close).round(2)).all()
    monkeypatch.setattr(
        daily, "build", lambda *_: pytest.fail("unexpected load")
    )
    now = DAY + 7 * HOUR
    restarted = daily.DailyData(tmp_path, lambda: now)
    assert restarted.initialize_data() == DAY + 27 * HOUR
    assert restarted.snapshot.note == "Warm cache"
    assert restarted.snapshot.frame.attrs == result.attrs
    pd.testing.assert_frame_equal(restarted.snapshot.frame, result)


@pytest.mark.parametrize("hour", [3, 4, 5])
@pytest.mark.parametrize("damage", ["missing", "corrupt", "wrong_day"])
def test_rebuild_suffix(tmp_path, hour, damage, monkeypatch):
    now = DAY + 7 * HOUR
    daily.DailyData(tmp_path, lambda: now).initialize_data()
    path = next(tmp_path.glob(daily.STAGES[hour] + "_*.pkl.gz"))
    if damage == "missing":
        path.unlink()
    elif damage == "corrupt":
        path.write_bytes(b"bad gzip")
    else:
        bad = pd.read_pickle(path)
        bad.attrs["day"] = DAY.date() - daily.DAY
        bad.to_pickle(path)
    build = daily.build
    calls = []

    def track(day, step, previous):
        calls.append(step)
        return build(day, step, previous)

    monkeypatch.setattr(daily, "build", track)
    report = daily.DailyData(tmp_path, lambda: now)
    due = report.initialize_data()
    if hour > 3:
        assert not calls and due == now
        assert report.snapshot.frame.attrs["hour"] == hour - 1
        due = report.initialize_data()
    assert due == DAY + 27 * HOUR
    assert calls == list(range(hour, 6))
    assert daily.restore(tmp_path, DAY.date(), 5).attrs["hour"] == 5


def test_yesterday_and_rollover(tmp_path):
    now = DAY + 2 * HOUR
    old = daily.DailyData(tmp_path, lambda: now)
    assert old.initialize_data() == DAY + 3 * HOUR
    now = DAY + 5 * HOUR
    report = daily.DailyData(tmp_path, lambda: now)
    assert report.initialize_data() == now
    assert report.snapshot.frame.attrs["day"] == (DAY - daily.DAY).date()
    assert report.initialize_data() == DAY + 27 * HOUR
    assert report.snapshot.frame.attrs["day"] == DAY.date()
    now = DAY + 27 * HOUR
    assert report.initialize_data() == DAY + 28 * HOUR
    assert list(report.snapshot.frame) == ["Symbol", "Shares"]


@pytest.mark.parametrize("month,day,hours", [(3, 7, 21), (10, 31, 23)])
def test_calendar_time_across_dst(month, day, hours):
    now = datetime(2026, month, day, 5, tzinfo=ZoneInfo("America/New_York"))
    _, _, due = daily.schedule(now)
    assert due.hour == 3 and due.date() == now.date() + daily.DAY
    assert due.timestamp() - now.timestamp() == hours * 3600


def test_failed_load(tmp_path, monkeypatch):
    now = DAY + 3 * HOUR

    def fail(*_):
        raise OSError("source down")

    with monkeypatch.context() as patch:
        patch.setattr(daily, "build", fail)
        with pytest.raises(OSError):
            daily.DailyData(tmp_path, lambda: now).initialize_data()
    report = daily.DailyData(tmp_path, lambda: now)
    report.initialize_data()
    before = report.snapshot.frame
    now += HOUR
    with monkeypatch.context() as patch:
        patch.setattr(daily, "build", fail)
        for minutes in (5, 10, 20, 25, 60, 60):
            due = report.initialize_data()
            assert due == now + timedelta(minutes=minutes)
            assert report.snapshot.frame is before
            now = due
    report.initialize_data()
    assert report.snapshot.frame.attrs["hour"] == 5
    assert report.failures == 0


def test_retry_reuses_completed_stage(tmp_path, monkeypatch):
    now = DAY + 5 * HOUR
    report = daily.DailyData(tmp_path, lambda: now)
    report.initialize_data()
    now += daily.DAY
    calls = []
    build = daily.build

    def source(day, hour, previous):
        calls.append(hour)
        if calls == [3, 4]:
            raise OSError("prices delayed")
        return build(day, hour, previous)

    monkeypatch.setattr(daily, "build", source)
    now = report.initialize_data()
    assert report.snapshot.frame.attrs["day"] == DAY.date()
    report.initialize_data()
    assert calls == [3, 4, 4, 5]
    assert report.snapshot.frame.attrs["day"] == now.date()


def test_read_only_cache_serves_data(tmp_path, monkeypatch):
    def fail(*args, **kwargs):
        raise PermissionError("Read-only disk")

    monkeypatch.setattr(daily, "save_cache", fail)
    report = daily.DailyData(tmp_path, lambda: DAY + 7 * HOUR)
    assert report.initialize_data() == DAY + 27 * HOUR
    assert "cache write failed" in report.snapshot.note
    assert "Value" in report.snapshot.frame


def test_shutdown_between_stages_and_resume(tmp_path, monkeypatch):
    now = DAY + 5 * HOUR
    report = daily.DailyData(tmp_path, lambda: now)
    report.initialize_data()
    now += daily.DAY
    calls = []
    build = daily.build

    def track(day, hour, previous):
        calls.append(hour)
        return build(day, hour, previous)

    monkeypatch.setattr(daily, "build", track)
    monkeypatch.setattr(daily, "is_shutting_down", lambda: bool(calls))
    assert report.initialize_data() is None
    assert calls == [3]
    monkeypatch.setattr(daily, "is_shutting_down", lambda: False)
    restarted = daily.DailyData(tmp_path, lambda: now)
    assert restarted.initialize_data() == now
    assert restarted.snapshot.frame.attrs["hour"] == 3
    restarted.initialize_data()
    assert calls == [3, 4, 5]


def test_retry_capped_at_valuation(tmp_path, monkeypatch):
    now = DAY + 3 * HOUR
    report = daily.DailyData(tmp_path, lambda: now)
    now = report.initialize_data()
    with monkeypatch.context() as patch:

        def unavailable(*_):
            raise OSError("prices delayed")

        patch.setattr(daily, "build", unavailable)
        for minute in (5, 15, 35, 60):
            now = report.initialize_data()
            assert now == DAY + 4 * HOUR + timedelta(minutes=minute)
    report.initialize_data()
    assert report.snapshot.frame.attrs["hour"] == 5
