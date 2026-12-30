"""LiveData endpoint pages

LiveData/live_prices
    A page showing live-updating stock prices using Server-Sent Events.
    Demonstrates EventStreamManager for real-time data streaming.

LiveData/live_plots
    Append simulated prices and completed candles to two Plotly charts.

LiveData/live_tree
    Update holdings and their account totals without rebuilding a tree.

LiveData/verified_pnl
    Detect an incorrect position even when the total is unchanged.

LiveData/l2_book
    A page showing live L2 order book data for BTCUSD.
"""

from __future__ import annotations

import datetime as dt
import gzip
import pickle
import random
import threading
import time
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go

from ionbus_flapi import (
    EventStreamManager,
    EventStreamTypes,
    FlapiPage,
    FrameComponent,
    HtmlComponent,
    PlotlyComponent,
    get_flapi,
    is_shutting_down,
    register_endpoint,
    register_shutdown_callback,
)
from ionbus_utils.logging_utils import logger

from . import reports, startup
from .dashboard import Dashboard
from .verified_pnl import VerifiedPnL

MODULE_NAME = "LiveData"
HTML_DESCRIPTION = """<li>Live data streaming with Server-Sent Events.</li>
"""

# Module-level state for live_prices
_esm: EventStreamManager | None = None
_data_thread: threading.Thread | None = None

# Module-level state for L2 book
_l2_esm: EventStreamManager | None = None
_l2_data_thread: threading.Thread | None = None
_l2_data: dict | None = None

# Simulated stock prices
_stock_prices = {
    "AAPL": 175.50,
    "MSFT": 378.25,
    "GOOGL": 141.80,
    "AMZN": 178.90,
    "TSLA": 248.50,
}


_transfer_lock = threading.Lock()
_last_transfer = None


def _on_subscribe(tickers) -> None:
    """Called when new tickers are subscribed."""
    logger.info(f"LiveData: Subscribed to {list(tickers)}")


def _on_unsubscribe(tickers) -> None:
    """Called when tickers are unsubscribed."""
    logger.info(f"LiveData: Unsubscribed from {list(tickers)}")


def _cleanup() -> None:
    """Cleanup function called on server shutdown."""
    logger.info("LiveData: Shutting down data threads...")
    # Note: is_shutting_down() is already True when this callback runs
    if _data_thread and _data_thread.is_alive():
        _data_thread.join(timeout=2.0)
    if _l2_data_thread and _l2_data_thread.is_alive():
        _l2_data_thread.join(timeout=2.0)
    logger.info("LiveData: Cleanup complete.")


def _data_generation_thread(pnl: VerifiedPnL, dashboard: Dashboard) -> None:
    """Background thread that generates live price updates."""
    global _last_transfer  # noqa: PLW0603
    bar: list[float] = []
    tree_tick = 1
    while not is_shutting_down():
        channels = _esm.get_subscribed_tickers() if _esm else []
        if _esm is None or not channels:
            bar.clear()
            time.sleep(0.5)
            continue

        now = dt.datetime.now()

        # Update prices with random walk
        rows = []
        for ticker, price in _stock_prices.items():
            change = random.gauss(0, 0.5)
            new_price = max(1.0, price + change)
            _stock_prices[ticker] = new_price
            pct_change = (change / price) * 100
            rows.append(
                {
                    "ticker": ticker,
                    "price": round(new_price, 2),
                    "change": round(change, 2),
                    "pct": round(pct_change, 2),
                }
            )

        # Create grid update message (GridName must match FrameComponent name)
        grid_msg = {
            "MessageType": "grid",
            "GridName": "LivePrices",
            "UpdateId": "ticker",
            "Rows": rows,
        }

        # Create timestamp update message
        ts_msg = {
            "MessageType": "div",
            "DivId": "lastUpdate",
            "Html": f"Last Updated: {now.strftime('%H:%M:%S.%f')[:-4]}",
        }

        # Each page subscribes to one channel.
        _esm.broadcast_event("prices", [grid_msg, ts_msg])

        if "dashboard" in channels:
            dashboard.publish(_stock_prices)
        if "verified_pnl" in channels:
            pnl.publish(_stock_prices["AAPL"])
        if "plots" in channels:
            price = round(_stock_prices["AAPL"], 2)
            bar.append(price)
            _esm.broadcast_event("plots", _plot_updates(now, bar))
            if len(bar) == TICKS_PER_CANDLE:
                bar.clear()
        else:
            bar.clear()
        if "transfers" in channels:
            if tree_tick % 8 == 0:
                with _transfer_lock:
                    _last_transfer = transfer_rows(
                        _stock_prices, tree_tick // 8
                    )
                    _esm.broadcast_event(
                        "transfers",
                        {
                            "MessageType": "tree_grid",
                            "GridName": "Transfers",
                            "UpdateId": "id",
                            "Snapshot": True,
                            "Rows": _last_transfer,
                        },
                    )
            tree_tick += 1
        if "positions" in channels:
            _esm.broadcast_event("positions", _tree_update(_stock_prices))

        time.sleep(0.5)  # Update every 500ms


def initialize() -> None:
    """Initialize LiveData Endpoints."""
    global _esm, _data_thread, _l2_esm, _l2_data_thread, _l2_data  # noqa: PLW0603

    flapi_app = get_flapi()
    startup.register()
    reports.register()

    # ===================
    # Live Prices Setup
    # ===================
    _esm = EventStreamManager(
        "LiveData",
        modes=(
            EventStreamTypes.GRID
            | EventStreamTypes.DIV
            | EventStreamTypes.LINE_PLOT
            | EventStreamTypes.OHLC_PLOT
            | EventStreamTypes.TREE_GRID
        ),
        subscribe_func=_on_subscribe,
        unsubscribe_func=_on_unsubscribe,
        include_pause=True,
    )
    _esm.register(flapi_app)

    pnl = VerifiedPnL(_esm)
    dashboard = Dashboard(_esm, _stock_prices)
    _data_thread = threading.Thread(
        target=_data_generation_thread, args=(pnl, dashboard), daemon=True
    )
    _data_thread.start()
    logger.info("LiveData: Started price data thread")

    register_endpoint(
        MODULE_NAME,
        "live_prices",
        live_prices_endpoint,
        ep_description="Live updating stock prices using SSE.",
    )

    register_endpoint(
        MODULE_NAME,
        "live_plots",
        live_plots_endpoint,
        ep_description="Stream prices into a line chart and candlesticks.",
    )
    register_endpoint(
        MODULE_NAME,
        "dynamic_tree",
        dynamic_tree,
        ep_description="Insert, move and remove a holding between accounts.",
    )
    register_endpoint(
        MODULE_NAME,
        "live_tree",
        live_tree_endpoint,
        ep_description="Update holdings and account totals in a live tree.",
    )

    register_endpoint(
        MODULE_NAME,
        "dashboard",
        dashboard.page,
        ep_description="Pause and replay a positions tree, totals and P&L chart.",
    )
    register_endpoint(
        MODULE_NAME,
        "verified_pnl",
        pnl.page,
        ep_description="Detect a bad position with a full-table checksum.",
    )

    # ===================
    # L2 Order Book Setup
    # ===================
    # Load L2 data
    l2_path = Path("sampleData/l2Frames.pkl.gz")
    if not l2_path.exists():
        raise FileNotFoundError(f"L2 data file not found at {l2_path}")

    with gzip.open(l2_path, "rb") as f:
        loaded_data = pickle.load(f)
    _l2_data = loaded_data
    logger.info(f"LiveData: Loaded L2 data with {len(loaded_data)} frames")

    _l2_esm = EventStreamManager(
        "L2Book",
        modes=EventStreamTypes.GRID | EventStreamTypes.DIV,
        # Each tick replaces the book. A hidden grid needs no backlog.
        snapshot_feed=True,
        subscribe_func=_on_subscribe,
        unsubscribe_func=_on_unsubscribe,
        include_pause=True,
    )
    _l2_esm.register(flapi_app)

    _l2_data_thread = threading.Thread(
        target=_l2_data_generation_thread, daemon=True
    )
    _l2_data_thread.start()
    logger.info("LiveData: Started L2 data thread")

    register_endpoint(
        MODULE_NAME,
        "l2_book",
        l2_book_endpoint,
        ep_description="Live L2 order book for BTCUSD.",
    )

    # Register cleanup
    register_shutdown_callback(_cleanup)


def live_prices_endpoint() -> FlapiPage:
    """Display live updating stock prices."""
    if _esm is None:
        return FlapiPage(
            title="Live Prices",
            objects=[
                HtmlComponent(html="<h2>Error: ESM not initialized</h2>")
            ],
        )

    # Create empty DataFrame with correct columns for initial grid
    # Grid name must match GridName in broadcast_event ("LivePrices")
    initial_df = pd.DataFrame(columns=["ticker", "price", "change", "pct"])
    grid = FrameComponent(
        frame=initial_df,
        name="LivePrices",
        sortable=True,
        format_dict={
            "ticker": {"width": 70},
            "price": {"width": 80, "cellsformat": "D2"},
            "change": {"width": 80, "cellsformat": "D2"},
            "pct": {"name": "% Change", "width": 80, "cellsformat": "D2"},
        },
        format_number_tuples=[
            ('column === "change" || column === "pct"', "greencell"),
        ],
    )

    return FlapiPage(
        title="Live Prices",
        stream=(_esm, "prices"),
        include_plotly=False,
        objects=[
            HtmlComponent(html="<h2>Live Stock Prices</h2>"),
            HtmlComponent(
                html="<p>Real-time data streaming using Server-Sent Events.</p>"
            ),
            HtmlComponent(html='<div id="lastUpdate">Last Updated: --</div>'),
            grid,
        ],
    )


# =============================================================================
# L2 Order Book Endpoint
# =============================================================================


def _l2_data_generation_thread() -> None:
    """Background thread that streams L2 order book data."""
    if _l2_data is None:
        raise RuntimeError("L2 data thread started but _l2_data is None")

    while not is_shutting_down():
        if _l2_esm is None or not _l2_esm.has_subscriptions():
            time.sleep(0.1)
            continue

        now = dt.datetime.now()
        key = (now.second, now.microsecond // 100_000)

        if (df := _l2_data.get(key)) is None:
            time.sleep(0.1)
            continue

        # Create grid update message (GridName must match FrameComponent name)
        grid_msg = {
            "MessageType": "grid",
            "GridName": "L2Book",
            "UpdateId": "level",
            "Rows": df.to_dict(orient="records"),
        }

        # Create timestamp update message
        ts_msg = {
            "MessageType": "div",
            "DivId": "l2LastUpdate",
            "Html": f"Last Updated: {now.strftime('%H:%M:%S.%f')[:-5]}",
        }

        _l2_esm.broadcast_event(
            "btcusd", {"MessageType": "batch", "Messages": [grid_msg, ts_msg]}
        )
        time.sleep(0.1)  # 100ms updates


def l2_book_endpoint() -> FlapiPage:
    """Display live L2 order book for BTCUSD."""
    if _l2_esm is None:
        err_html = "<h2>Error: L2 ESM not initialized</h2>"
        return FlapiPage(
            title="L2 Order Book",
            objects=[HtmlComponent(html=err_html)],
        )

    # Create empty DataFrame for initial grid (name must match GridName)
    cols = [
        "level",
        "bid_cum",
        "bid_size",
        "bid_price",
        "ask_price",
        "ask_size",
        "ask_cum",
    ]
    initial_df = pd.DataFrame(columns=cols)
    grid = FrameComponent(
        frame=initial_df,
        name="L2Book",
        sortable=False,
        format_dict={
            "level": {"name": "L", "width": 30},
            "bid_cum": {"name": "Bid Sum", "width": 80, "cellsformat": "D0"},
            "bid_size": {
                "name": "Bid Size",
                "width": 80,
                "cellsformat": "D0",
            },
            "bid_price": {"name": "Bid", "width": 90, "cellsformat": "D2"},
            "ask_price": {"name": "Ask", "width": 90, "cellsformat": "D2"},
            "ask_size": {
                "name": "Ask Size",
                "width": 80,
                "cellsformat": "D0",
            },
            "ask_cum": {"name": "Ask Sum", "width": 80, "cellsformat": "D0"},
        },
        format_tuples=[
            ('column === "level"', "levelcell"),
            ('column.startsWith("bid")', "bidcell"),
            ('column.startsWith("ask")', "askcell"),
        ],
    )

    # Custom CSS for L2 colors (could also use FlapiPage css parameter)
    l2_css = {
        ".bidcell": {"background-color": "#add8e6 !important"},
        ".askcell": {"background-color": "#ffc0cb !important"},
        ".levelcell": {
            "background-color": "#e0e0e0 !important",
            "font-weight": "bold",
        },
    }

    return FlapiPage(
        title="L2 Order Book",
        stream=(_l2_esm, "btcusd"),
        include_plotly=False,
        css=l2_css,
        objects=[
            HtmlComponent(html="<h2>BTCUSD Level 2 Order Book</h2>"),
            HtmlComponent(
                html="<p>Live order book data replayed from Binance.</p>"
            ),
            HtmlComponent(
                html='<div id="l2LastUpdate">Last Updated: --</div>'
            ),
            grid,
        ],
    )


# Each tick updates the line. Only a complete group produces a new candle.
TICKS_PER_CANDLE = 4


def _plot_updates(now: dt.datetime, bar: list[float]) -> list[dict]:
    timestamp = now.isoformat(timespec="milliseconds")
    events = [
        {
            "MessageType": "line_plot",
            "PlotName": "PriceLine",
            "Points": [{"name": "AAPL", "x": timestamp, "y": bar[-1]}],
            "MaxPoints": 120,
        }
    ]
    if len(bar) == TICKS_PER_CANDLE:
        events.append(
            {
                "MessageType": "ohlc_plot",
                "PlotName": "PriceBars",
                "Points": [
                    {
                        "name": "AAPL",
                        "x": timestamp,
                        "open": bar[0],
                        "high": max(bar),
                        "low": min(bar),
                        "close": bar[-1],
                    }
                ],
                "MaxPoints": 30,
            }
        )
    return events


def live_plots_endpoint() -> FlapiPage:
    """Match each PlotName to its component and each point to a trace."""
    line = go.Figure(go.Scatter(x=[], y=[], name="AAPL", mode="lines"))
    candles = go.Figure(
        go.Candlestick(x=[], open=[], high=[], low=[], close=[], name="AAPL")
    )
    for chart in (line, candles):
        chart.update_layout(
            height=285,
            margin={"l": 70, "r": 25, "t": 10, "b": 40},
            yaxis_tickprefix="$",
            xaxis_type="date",
            xaxis_rangeslider_visible=False,
        )
    return FlapiPage(
        title="Live plots — simulated AAPL",
        stream=(_esm, "plots"),
        objects=[
            HtmlComponent(
                html=(
                    "<h3>Last 120 prices</h3>"
                    "<p>Each half-second tick adds one AAPL price. "
                    "Pause for ten seconds, then resume to watch the "
                    "queued prices replay at their original timestamps.</p>"
                )
            ),
            PlotlyComponent(line, name="PriceLine"),
            HtmlComponent(
                html=(
                    "<h3>Last 30 candles</h3>"
                    f"<p>Each candle groups {TICKS_PER_CANDLE} prices. "
                    "Pause and hover over the latest candle. Its close "
                    "matches the line price at the same time.</p>"
                )
            ),
            PlotlyComponent(candles, name="PriceBars"),
            HtmlComponent(
                html=(
                    "<details><summary>How does one feed update both "
                    "charts?</summary>"
                    "<p>Each tick sends a <code>line_plot</code> event. "
                    "The last tick in a group also sends an "
                    "<code>ohlc_plot</code> event with the first, highest, "
                    "lowest and last prices. <code>PlotName</code> selects "
                    "the chart and <code>name</code> selects the trace.</p>"
                    "<p>In <code>LiveData/endpoints.py</code>, "
                    "change <code>TICKS_PER_CANDLE</code> and restart. "
                    "The line keeps its pace. Try the four fixed prices in "
                    "the live plots tutorial in <code>README.md</code>.</p>"
                    "</details>"
                )
            ),
        ],
    )


# A symbol may appear in several accounts. Its row key must be unique.
_HOLDINGS = {
    "Growth": {"AAPL": 40, "MSFT": 25, "GOOGL": 60},
    "Income": {"AAPL": 15, "AMZN": 50, "TSLA": 20},
}


def _positions(prices: dict[str, float]) -> list[dict]:
    """Build one consistent snapshot, including totals for collapsed rows."""
    rows = []
    for account, holdings in _HOLDINGS.items():
        parent = {"id": account, "parent": "", "Holding": account}
        rows.append(parent)
        total = 0
        for ticker, shares in holdings.items():
            value = round(prices[ticker] * shares, 2)
            total += value
            rows.append(
                {
                    "id": f"{account}-{ticker}",
                    "parent": account,
                    "Holding": f"{ticker} ({shares} shares)",
                    "Value": value,
                }
            )
        parent["Value"] = round(total, 2)
    return rows


def _tree_update(prices: dict[str, float]) -> dict:
    return {
        "MessageType": "tree_grid",
        "GridName": "Holdings",
        "UpdateId": "id",
        "Rows": [
            {"id": row["id"], "Value": row["Value"]}
            for row in _positions(prices)
        ],
    }


def live_tree_endpoint() -> FlapiPage:
    """Send values by key so a refresh leaves the user's branches alone."""
    tree = FrameComponent(
        frame=pd.DataFrame(_positions(_stock_prices.copy())),
        name="Holdings",
        treegrid_key="id",
        treegrid_parent="parent",
        format_dict={
            "Holding": {"width": 260},
            "Value": {"width": 160, "cellsformat": "C2"},
        },
    )
    return FlapiPage(
        title="Live positions — simulated accounts",
        stream=(_esm, "positions"),
        objects=[
            HtmlComponent(
                html=(
                    "<p>Expand <b>Growth</b> and select AAPL. Leave "
                    "<b>Income</b> collapsed and watch both totals change. "
                    "Pause for a few seconds, then resume. Your selection "
                    "should stay in place as the queued prices replay.</p>"
                )
            ),
            tree,
            HtmlComponent(
                html=(
                    "<details><summary>How do both AAPL holdings "
                    "update independently?</summary>"
                    "<p>Each <code>tree_grid</code> event distinguishes "
                    "<code>Growth-AAPL</code> from <code>Income-AAPL</code>. "
                    "The server sends both account totals in the same batch. "
                    "The tree updates existing rows in place.</p>"
                    "<p>In your demo’s <code>LiveData/endpoints.py</code>, "
                    "change Growth's AAPL quantity in <code>_HOLDINGS</code>. "
                    "Restart the server and reload. Only Growth's share count "
                    "should change. See the live tree walkthrough in "
                    "<code>README.md</code> for a fixed-price test.</p>"
                    "</details>"
                )
            ),
        ],
    )


def transfer_rows(prices, step):
    """Use a stable lot ID even when its account changes."""
    destination = ("Growth", "Income", None)[step % 3]
    rows = _positions(prices)
    if destination:
        value = round(prices["AAPL"] * 10, 2)
        account = next(row for row in rows if row["id"] == destination)
        account["Value"] = round(account["Value"] + value, 2)
        rows.append(
            {
                "id": "Lot42",
                "parent": destination,
                "Holding": "Lot 42 • AAPL (10 shares)",
                "Value": value,
            }
        )
    return rows


def dynamic_tree() -> str:
    with _transfer_lock:
        rows = _last_transfer or transfer_rows(_stock_prices.copy(), 0)
        return str(_transfer_page(rows))


def _transfer_page(rows: list[dict]) -> FlapiPage:
    return FlapiPage(
        title="Live account transfers",
        stream=(_esm, "transfers"),
        objects=[
            HtmlComponent(
                "<p>Expand both accounts. Every four seconds Lot 42 "
                "moves from Growth to Income, leaves, then returns. "
                "Select it to follow the move. Removal clears selection. "
                "Resume applies queued changes too fast to see each move.</p>"
            ),
            FrameComponent(
                pd.DataFrame(rows),
                name="Transfers",
                treegrid_key="id",
                treegrid_parent="parent",
                format_dict={
                    "Holding": {"width": 300},
                    "Value": {"width": 160, "cellsformat": "C2"},
                },
            ),
        ],
    )
