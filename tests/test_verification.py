"""Check the publisher API independently of the browser implementation."""

from __future__ import annotations

import datetime as dt

import pandas as pd
import pytest

from ionbus_flapi import (
    FrameComponent,
    FrameVerification,
    frame_checksum,
    frame_records,
    verification,
)


def test_checksum_covers_transmitted_cells_independent_of_order():
    frame = pd.DataFrame({"id": [2, 1], "Cents": [25, 75], "Private": [4, 5]})
    sent = ["id", "Cents"]
    expected = frame_checksum(frame[sent], key="id")
    frame["Private"] = 0
    assert frame_checksum(frame[sent[::-1]].iloc[::-1], key="id") == expected
    frame["Cents"] = [35, 65]
    assert frame_checksum(frame[sent], key="id") != expected
    assert frame_checksum(frame.iloc[:0], key="id")["RowCount"] == 0


def test_timestamp_and_missing_values():
    when = pd.Timestamp("2026-01-02 03:04:05-05:00")
    frame = pd.DataFrame(
        {"id": [0, 1], "time": [when, pd.NaT], "value": [1, None]}
    )
    rows = frame_records(frame)
    assert rows[0]["time"] == "2026-01-02T08:04:05Z"
    assert rows[1] == {"id": 1, "time": None, "value": None}
    assert (
        frame_records(pd.DataFrame({"time": [dt.datetime(2026, 1, 1)]}))[0][
            "time"
        ]
        == "2026-01-01T00:00:00Z"
    )


@pytest.mark.parametrize("ids", [[1, 1], [None], [1, "1"], [True], [2**53]])
def test_reject_invalid_keys(ids):
    with pytest.raises(ValueError):
        frame_checksum(pd.DataFrame({"id": ids}), key="id")


@pytest.mark.parametrize(
    "opts", [{"editable": True}, {"is_treegrid": True}, {"revision": -1}]
)
def test_verify_complete_read_only_grids(opts):
    with pytest.raises(ValueError):
        FrameComponent(
            pd.DataFrame({"id": [1]}), name="Grid", verify_key="id", **opts
        )


@pytest.mark.parametrize(
    "options",
    [{}, {"every_seconds": 0}, {"every_updates": -1}, {"every_updates": 0.5}],
)
def test_invalid_schedule(options):
    with pytest.raises(ValueError):
        FrameVerification(**options)


def test_schedule_resets_both_counters(monkeypatch):
    now = 0
    monkeypatch.setattr(verification.time, "monotonic", lambda: now)
    both = FrameVerification(every_seconds=10, every_updates=3)
    count = FrameVerification(every_updates=2)
    elapsed = FrameVerification(every_seconds=10)
    now = 8
    assert not count.due()
    assert not count.due(idle=True)
    assert count.due()
    assert not elapsed.due()
    assert [both.due() for _ in range(3)] == [False, False, True]
    now = 10
    assert elapsed.due(idle=True)
    assert not both.due()
    now = 18
    assert both.due()
    assert [both.due() for _ in range(3)] == [False, False, True]


@pytest.mark.parametrize("name", [0, 123, ""])
def test_verified_grid_requires_explicit_name(name):
    with pytest.raises(ValueError, match="string name"):
        FrameComponent(pd.DataFrame({"id": [1]}), name=name, verify_key="id")
