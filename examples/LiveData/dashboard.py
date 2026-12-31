"""One replayable market tick shared by a tree, verified totals and plot."""

from __future__ import annotations

from threading import Lock

import pandas as pd
import plotly.graph_objects as go

from ionbus_flapi import (
    EventStreamManager,
    FlapiPage,
    FrameComponent,
    HtmlComponent,
    PlotlyComponent,
    frame_checksum,
    frame_records,
)

SECTORS = {
    "Technology": {"AAPL": 40, "MSFT": 25},
    "Consumer": {"AMZN": 50, "TSLA": 20},
}
WINDOW = 120


def snapshot(prices: dict, opening: dict, tick: int) -> tuple[list, dict]:
    """Round the quotes once and sum integer cents at both levels."""
    rows = []
    value = pnl = 0
    for sector, holdings in SECTORS.items():
        parent = {
            "id": sector,
            "parent": "",
            "Position": sector,
            "Tick": tick,
        }
        rows.append(parent)
        subtotal = profit = 0
        for symbol, shares in holdings.items():
            quote = round(prices[symbol] * 100)
            amount = shares * quote
            change = shares * (quote - opening[symbol])
            subtotal += amount
            profit += change
            rows.append(
                {
                    "id": symbol,
                    "parent": sector,
                    "Position": symbol,
                    "Shares": shares,
                    "Price": quote / 100,
                    "Value": amount / 100,
                    "PnL": change / 100,
                    "Tick": tick,
                }
            )
        parent.update(Value=subtotal / 100, PnL=profit / 100)
        value += subtotal
        pnl += profit
    return rows, {
        "Position": "Portfolio",
        "Value": value / 100,
        "PnL": pnl / 100,
        "Tick": tick,
    }


class Dashboard:
    def __init__(self, manager: EventStreamManager, prices: dict):
        self.manager = manager
        self.lock = Lock()
        self.opening = {k: round(v * 100) for k, v in prices.items()}
        self.rows, self.total = snapshot(prices, self.opening, 0)

    def publish(self, prices: dict) -> None:
        with self.lock:
            tick = self.total["Tick"] + 1
            self.rows, self.total = snapshot(prices, self.opening, tick)
            summary = pd.DataFrame([self.total])
            totals = {
                "MessageType": "grid",
                "GridName": "Totals",
                "UpdateId": "Position",
                "Revision": tick,
                "Rows": frame_records(summary),
                **frame_checksum(summary, key="Position"),
            }
            tree = {
                "MessageType": "tree_grid",
                "GridName": "Sectors",
                "UpdateId": "id",
                "Rows": [
                    {
                        k: row[k]
                        for k in ("id", "Price", "Value", "PnL", "Tick")
                        if k in row
                    }
                    for row in self.rows
                ],
            }
            plot = {
                "MessageType": "line_plot",
                "PlotName": "PortfolioPlot",
                "MaxPoints": WINDOW,
                "Points": [
                    {"name": "PnL", "x": tick, "y": self.total["PnL"]}
                ],
            }
            self.manager.broadcast_event(
                "dashboard",
                {
                    "MessageType": "batch",
                    "Messages": [totals, tree, plot],
                },
            )

    def page(self) -> str:
        # Subscribe while holding the snapshot lock so the first tick follows it.
        with self.lock:
            tick = self.total["Tick"]
            formats = {
                "Position": {"width": 185},
                "Shares": {"width": 90},
                "Price": {"width": 115, "cellsformat": "C2"},
                "Value": {"width": 150, "cellsformat": "C2"},
                "PnL": {"name": "P&L", "width": 135, "cellsformat": "C2"},
                "Tick": {"width": 90},
            }
            totals = FrameComponent(
                pd.DataFrame([self.total]),
                name="Totals",
                verify_key="Position",
                revision=tick,
                format_dict=formats,
            )
            tree = FrameComponent(
                pd.DataFrame(self.rows),
                name="Sectors",
                treegrid_key="id",
                treegrid_parent="parent",
                treegrid_expand=2,
                format_dict=formats,
            )
            chart = go.Figure(
                go.Scatter(
                    x=[tick],
                    y=[self.total["PnL"]],
                    name="PnL",
                    mode="lines+markers",
                    marker_size=5,
                    hovertemplate="Tick %{x}<br>P&L $%{y:,.2f}<extra></extra>",
                )
            )
            chart.update_layout(
                height=300,
                margin={"l": 85, "r": 25, "t": 20, "b": 55},
                xaxis_title="Market tick",
                xaxis_type="linear",
                yaxis_title="Portfolio P&L",
                yaxis_tickprefix="$",
            )
            return str(
                FlapiPage(
                    title="Live portfolio — simulated prices",
                    intro_markdown="""
                        One market event updates a tree, a totals grid and a
                        plot together. Pause the page, then resume to replay the
                        same sequence in every view.
                    """,
                    stream=(self.manager, "dashboard"),
                    objects=[
                        HtmlComponent(
                            "<p>Expand a sector, pause for ten seconds and resume. "
                            "Once caught up, pause again. Compare the verified "
                            "revision with both Tick columns and hover over the "
                            "last chart point to check the portfolio P&amp;L.</p>"
                        ),
                        totals,
                        tree,
                        PlotlyComponent(chart, name="PortfolioPlot"),
                        HtmlComponent(
                            f"<p>Last {WINDOW} ticks since opening this page. "
                            "P&amp;L uses prices at server startup. The checksum "
                            "covers the portfolio totals row.</p>"
                        ),
                    ],
                )
            )
