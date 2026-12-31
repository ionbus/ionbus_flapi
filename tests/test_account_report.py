"""The three account views must agree for every selection."""

from types import SimpleNamespace

import pytest

from ionbus_flapi import ColumnsContainer, FormComponent, PlotlyComponent
from ionbus_flapi.examples.Forms import account_report as report


def _page(monkeypatch, **args):
    monkeypatch.setattr(
        report, "get_request_context", lambda: SimpleNamespace(args=args)
    )
    return report.account_report()


@pytest.mark.parametrize(
    "args, symbols, amounts",
    [
        ({"end": "2026-01-07"}, {"AAPL": 140, "MSFT": 30}, [90, -40, 120]),
        (
            {"account": "Income", "end": "2026-01-07"},
            {"AAPL": -15, "IBM": 35},
            [40, -20],
        ),
        (
            {"account": "Income", "start": "2026-01-07", "end": "2026-01-07"},
            {"AAPL": -30, "IBM": 10},
            [-20],
        ),
        ({"end": "2026-01-05"}, {"AAPL": 120, "MSFT": -30}, [90]),
    ],
)
def test_report_views(monkeypatch, args, symbols, amounts):
    page = _page(monkeypatch, **args)
    grids = next(c for c in page.objects if isinstance(c, ColumnsContainer))
    rows, summary = [
        col.component_objs[1].frame for col in grids.component_objs
    ]
    chart = next(c for c in page.objects if isinstance(c, PlotlyComponent))
    bars = chart.plotly_obj.data[0]
    assert summary.set_index("Symbol")["PnL"].to_dict() == symbols
    assert rows.groupby("Symbol")["PnL"].sum().to_dict() == symbols
    assert list(bars.y) == amounts
    assert (
        dict(zip(bars.x, bars.y))
        == rows.groupby("Date")["PnL"].sum().to_dict()
    )
    assert sum(amounts) == sum(symbols.values())


@pytest.mark.parametrize(
    "args, message",
    [
        ({"account": "Income", "end": "2026-01-05"}, "No positions"),
        ({"start": "2026-01-07", "end": "2026-01-05"}, "Start date"),
        ({"account": "unknown"}, "Choose a listed account"),
        ({"start": "bad date"}, "Choose a listed account"),
    ],
)
def test_report_keeps_form_without_stale_views(monkeypatch, args, message):
    page = _page(monkeypatch, **args)
    assert any(isinstance(obj, FormComponent) for obj in page.objects)
    assert "Apply filters" in page.intro_markdown
    assert message in page.objects[-1].html
    assert not any(
        isinstance(c, (ColumnsContainer, PlotlyComponent))
        for c in page.objects
    )


@pytest.mark.parametrize("account, days", [("Growth", 62), ("Income", 61)])
def test_default_report_spans_three_months(monkeypatch, account, days):
    page = _page(monkeypatch, account=account)
    chart = next(c for c in page.objects if isinstance(c, PlotlyComponent))
    bars = chart.plotly_obj.data[0]
    assert len(bars.x) == days
    assert bars.x[0].startswith("2026-01")
    assert bars.x[-1] == "2026-03-31"
    grids = next(c for c in page.objects if isinstance(c, ColumnsContainer))
    detail, summary = [c.component_objs[1] for c in grids.component_objs]
    assert detail.grid_height
    assert len(detail.frame) == days * 2
    assert detail.frame.PnL.sum() == summary.frame.PnL.sum() == sum(bars.y)
