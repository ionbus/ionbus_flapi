"""One GET form filters a positions grid, a summary and a chart."""

from __future__ import annotations

from random import Random

import pandas as pd
import plotly.graph_objects as go

from ionbus_flapi import (
    ColumnsContainer,
    FlapiPage,
    FormComponent,
    FormElement,
    FrameComponent,
    HtmlComponent,
    PlotlyComponent,
    get_request_context,
)


def _sample_positions() -> pd.DataFrame:
    """Keep the tutorial dates fixed and simulate the remaining weekdays."""
    rows = [
        ("Growth", "2026-01-05", "AAPL", 120),
        ("Growth", "2026-01-05", "MSFT", -30),
        ("Growth", "2026-01-06", "AAPL", -60),
        ("Growth", "2026-01-06", "MSFT", 20),
        ("Growth", "2026-01-07", "AAPL", 80),
        ("Growth", "2026-01-07", "MSFT", 40),
        ("Income", "2026-01-06", "AAPL", 15),
        ("Income", "2026-01-06", "IBM", 25),
        ("Income", "2026-01-07", "AAPL", -30),
        ("Income", "2026-01-07", "IBM", 10),
    ]
    rng = Random(2026)
    for day in pd.bdate_range("2026-01-08", "2026-03-31"):
        date = day.date().isoformat()
        aapl = rng.randint(-30, 30)
        rows.extend(
            [
                ("Growth", date, "AAPL", 4 * aapl),
                ("Growth", date, "MSFT", rng.randint(-90, 100)),
                ("Income", date, "AAPL", aapl),
                ("Income", date, "IBM", rng.randint(-40, 45)),
            ]
        )
    return pd.DataFrame(rows, columns=["Account", "Date", "Symbol", "PnL"])


POSITIONS = _sample_positions()


def account_report() -> FlapiPage:
    """Rebuild all three views from the same selection on each request."""
    args = get_request_context().args
    accounts = POSITIONS["Account"].unique().tolist()
    dates = sorted(POSITIONS["Date"].unique())
    account = args.get("account", accounts[0])
    start = args.get("start", dates[0])
    end = args.get("end", dates[-1])
    form = FormComponent(
        elements=[
            FormElement(
                "account", label="Account", values=accounts, default=account
            ),
            FormElement("start", label="From", values=dates, default=start),
            FormElement("end", label="Through", values=dates, default=end),
        ],
        submit="Apply filters",
    )
    page = FlapiPage(
        title="One form, three linked views",
        intro_markdown="""
            One GET form filters a DataFrame once for two grids and a chart.
            Select **Growth** from January 5 through 7, 2026 and click **Apply filters**.
            The six detail rows, totals by symbol and daily bars each add up to $170.
            Switch to **Income** and watch all three views change together.
            Bookmark the URL to reopen that selection.
        """,
        objects=[form],
    )
    if account not in accounts or start not in dates or end not in dates:
        page.add(HtmlComponent("<p>Choose a listed account and dates.</p>"))
        return page
    if start > end:
        page.add(
            HtmlComponent(
                "<p>Start date must be on or before the end date.</p>"
            )
        )
        return page

    rows = POSITIONS.loc[
        (POSITIONS["Account"] == account)
        & POSITIONS["Date"].between(start, end),
        ["Date", "Symbol", "PnL"],
    ]
    if rows.empty:
        page.add(
            HtmlComponent(
                "<p>No positions in this range. Try a later end date.</p>"
            )
        )
        return page

    summary = rows.groupby("Symbol", as_index=False)["PnL"].sum()
    daily = rows.groupby("Date")["PnL"].sum()
    chart = go.Figure(
        go.Bar(
            x=daily.index.tolist(),
            y=daily.tolist(),
            marker_color=["#b54438" if n < 0 else "#147966" for n in daily],
            hovertemplate="%{x}<br>$%{y:,.0f}<extra></extra>",
        )
    )
    chart.update_layout(
        title=f"Daily P&L · {len(daily)} weekdays"
        if len(daily) > 1
        else "Daily P&L",
        xaxis_type="category",
        xaxis_nticks=8,
        yaxis_tickprefix="$",
        height=300,
        margin={"t": 50, "b": 45, "l": 65, "r": 20},
    )
    net = daily.sum()
    amount = f"-${-net:,}" if net < 0 else f"${net:,}"
    widths = {
        "Date": {"width": 130},
        "Symbol": {"width": 110},
        "PnL": {"width": 110},
    }
    page.add_many(
        [
            HtmlComponent(
                f"<h2>{account} &middot; Net P&amp;L &nbsp;{amount}</h2>"
            ),
            ColumnsContainer(
                [
                    HtmlComponent("<h3>Positions by day</h3>"),
                    FrameComponent(
                        frame=rows,
                        name="Positions",
                        format_dict=widths,
                        grid_height=260 if len(rows) > 8 else None,
                    ),
                ],
                [
                    HtmlComponent("<h3>Totals by symbol</h3>"),
                    FrameComponent(
                        frame=summary, name="BySymbol", format_dict=widths
                    ),
                ],
                column_desc="repeat(auto-fit, minmax(min(100%, 360px), 1fr))",
            ),
            PlotlyComponent(chart, name="DailyPnL"),
            HtmlComponent(
                "<details><summary>How do the views stay in sync?</summary>"
                "<p>Apply filters saves your choices in the URL. "
                "In <code>Forms/account_report.py</code>, the first grid shows "
                "<code>rows</code>. Grouping those rows by symbol produces the "
                "second grid. Grouping by date produces the bars. Bookmark this "
                "page to reopen the same report.</p></details>"
            ),
        ]
    )
    return page
