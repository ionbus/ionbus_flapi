"""Check how the live examples turn simulated ticks into SSE messages."""

import datetime as dt
from unittest.mock import Mock

import pandas as pd

from ionbus_flapi import frame_checksum
from ionbus_flapi.event_stream import EventStreamManager, EventStreamTypes
from ionbus_flapi.examples.LiveData import endpoints as live


def test_candle_is_sent_only_after_four_prices():
    now = dt.datetime(2026, 1, 1, 10, 30)
    events = live._plot_updates(now, [10, 12, 8])
    assert [event["MessageType"] for event in events] == ["line_plot"]
    assert events[0]["Points"][0]["y"] == 8
    line, candle = live._plot_updates(now, [10, 12, 8, 11])
    assert line["Points"][0]["y"] == 11
    assert candle["Points"] == [
        {
            "x": line["Points"][0]["x"],
            "name": "AAPL",
            "open": 10,
            "high": 12,
            "low": 8,
            "close": 11,
        }
    ]


def test_tree_totals_and_unique_keys():
    prices = dict.fromkeys(live._stock_prices, 10.0)
    rows = live._tree_update(prices)["Rows"]
    values = {row["id"]: row["Value"] for row in rows}
    assert len(values) == len(rows)
    assert values["Growth-AAPL"] == 400
    assert values["Income-AAPL"] == 150
    for account in live._HOLDINGS:
        assert values[account] == sum(
            value
            for key, value in values.items()
            if key.startswith(account + "-")
        )


def test_tree_stream_without_pause():
    manager = EventStreamManager(
        "holdings", modes=EventStreamTypes.TREE_GRID, include_pause=False
    )
    js = manager.javascript("/stream")
    assert 'else if (msg.MessageType == "tree_grid")' not in js
    assert 'if (msg.MessageType == "tree_grid")' in js
    assert 'jqxTreeGrid("setCellValue"' in js


def test_live_plot_tutorial_with_two_ticks(monkeypatch):
    monkeypatch.setattr(live, "TICKS_PER_CANDLE", 2)
    page = live.live_plots_endpoint()
    assert page.stream == (live._esm, "plots")
    assert any(
        "Each candle groups 2 prices" in obj.html
        for obj in page.objects
        if isinstance(obj, live.HtmlComponent)
    )
    now = dt.datetime(2026, 1, 1, 10, 30)
    assert len(live._plot_updates(now, [10])) == 1
    fields = ("open", "high", "low", "close")
    for prices, expected in [
        ([10, 12], (10, 12, 10, 12)),
        ([8, 11], (8, 11, 8, 11)),
    ]:
        line, candle = live._plot_updates(now, prices)
        point = candle["Points"][0]
        assert line["Points"][0]["y"] == point["close"]
        assert tuple(point[k] for k in fields) == expected


def test_dashboard_uses_one_snapshot_per_tick():
    manager = Mock()
    prices = dict.fromkeys(live._stock_prices, 10.0)
    dashboard = live.Dashboard(manager, prices)
    prices.update(AAPL=10.014, TSLA=9.97)
    dashboard.publish(prices)
    prices["MSFT"] = 11.0
    dashboard.publish(prices)

    assert manager.broadcast_event.call_count == 2
    for tick, call in enumerate(manager.broadcast_event.call_args_list, 1):
        channel, batch = call.args
        assert channel == "dashboard"
        assert batch["MessageType"] == "batch"
        grid, tree, plot = batch["Messages"]
        (total,) = grid["Rows"]
        assert total["Tick"] == grid["Revision"] == tick
        assert total["PnL"] == (-0.20 if tick == 1 else 24.80)
        assert total["Value"] == 1350 + total["PnL"]
        checksum = frame_checksum(pd.DataFrame([total]), key="Position")
        assert grid["Checksum"] == checksum["Checksum"]
        assert plot["Points"] == [
            {"name": "PnL", "x": tick, "y": total["PnL"]}
        ]
        rows = {row["id"]: row for row in tree["Rows"]}
        assert {row["Tick"] for row in rows.values()} == {tick}
        for field in ("Value", "PnL"):
            for sector, symbols in {
                "Technology": ("AAPL", "MSFT"),
                "Consumer": ("TSLA", "AMZN"),
            }.items():
                assert rows[sector][field] == round(
                    sum(rows[name][field] for name in symbols), 2
                )
            assert total[field] == round(
                rows["Technology"][field] + rows["Consumer"][field], 2
            )


def test_transfers_keep_lot_identity_and_update_both_totals():
    prices = dict.fromkeys(live._stock_prices, 10.0)
    cycle = [
        "Growth",
        "Growth",
        "Income",
        None,
        "Income",
        "Income",
        "Growth",
        None,
    ]
    for step, account in enumerate(cycle):
        rows = live.transfer_rows(prices, step)
        by_id = {row["id"]: row for row in rows}
        assert len(rows) == len(by_id)
        if account:
            assert by_id["Lot42"]["parent"] == account
            shares = 10 if step % 4 == 0 else 20
            assert by_id["Lot42"]["Value"] == shares * prices["AAPL"]
            assert f"{shares} shares" in by_id["Lot42"]["Holding"]
        else:
            assert "Lot42" not in by_id
        for name in live._HOLDINGS:
            assert by_id[name]["Value"] == sum(
                row["Value"] for row in rows if row["parent"] == name
            )
