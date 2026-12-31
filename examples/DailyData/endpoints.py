"""A daily report plus a separate five-minute quote feed."""

from __future__ import annotations

from datetime import datetime
from html import escape
from pathlib import Path
from zoneinfo import ZoneInfo

from ionbus_flapi import (
    FlapiPage,
    FrameComponent,
    HtmlComponent,
    get_config,
    get_group_config,
    module_workers,
    register_endpoint,
)

from .daily import STAGES, DailyData

MODULE_NAME = "DailyData"
HTML_DESCRIPTION = "<li>Daily positions, closing prices and valuations."


def initialize() -> None:
    global _report  # noqa: PLW0603
    zone = get_group_config(MODULE_NAME, "timezone", "America/New_York")
    tz = ZoneInfo(zone) if zone else None
    directory = (
        Path(get_config("example_cache_dir", ".flapi-cache")) / "daily"
    )
    _report = DailyData(directory, lambda: datetime.now(tz))
    register_endpoint(
        MODULE_NAME,
        "positions",
        positions,
        ep_description="Resume a daily calculation and refresh quotes every five minutes.",
    )


def initialize_data() -> datetime | None:
    """Compute what is due before starting the independent quotes worker."""
    first = _report.snapshot is None
    following = _report.initialize_data()
    if first:
        refresh_quotes()
        module_workers().periodic(
            "quotes", refresh_quotes, 300, run_immediately=False
        )
    return following


def refresh_quotes() -> None:
    """Simulate an independent market-data query."""
    global _quotes  # noqa: PLW0603
    now = _report.clock()
    move = (now.minute // 5) * 0.05
    base = {"AAPL": 185.25, "MSFT": 415.5, "AMZN": 178.75}
    prices = {
        symbol: round(price + move, 2) for symbol, price in base.items()
    }
    with _report.lock:
        _quotes = now, prices


def positions() -> FlapiPage:
    with _report.lock:
        snapshot = _report.snapshot
        tick, prices = _quotes
    frame = snapshot.frame.assign(Quote=snapshot.frame.Symbol.map(prices))
    frame["LiveValue"] = (frame.Shares * frame.Quote).round(2)
    hour = frame.attrs["hour"]
    details = f"""
    <p>The 03:00 positions feed the 04:00 prices and the 05:00 valuation.
    Restart after 05:00 to reuse all three files. A separate worker keeps
    quotes moving while the daily calculation runs.</p>
    <p>{escape(snapshot.note)}. Data for {frame.attrs['day']}.
    Next daily callback: {snapshot.next_run:%Y-%m-%d %H:%M:%S %Z}.</p>
    <ol>"""
    for start, name in STAGES.items():
        state = "ready" if start <= hour else "pending"
        details += f"<li>{start:02}:00 {name} — {state}</li>"
    details += f"""</ol>
    <p>Simulated quotes updated {tick:%Y-%m-%d %H:%M:%S %Z}.
    Reload to see the latest five-minute update. Value uses the daily close.
    LiveValue uses the latest quote.</p>"""
    return FlapiPage(
        title="Daily positions",
        intro_markdown="""
            The server resumes a chain of daily calculations from saved
            checkpoints. Compare the daily close with quotes refreshed
            independently every five minutes.
        """,
        objects=[
            HtmlComponent(details),
            FrameComponent(frame, name="DailyPositions"),
        ],
    )
