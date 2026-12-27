"""Browser exports and a separate, server-generated Excel report."""

from __future__ import annotations

from importlib.util import find_spec
from io import BytesIO

import pandas as pd

from ionbus_flapi import (
    DownloadResponse,
    FlapiPage,
    FrameComponent,
    HtmlComponent,
    append_xlsx_row,
    prepare_route,
)
from ionbus_flapi.spreadsheet import write_only_workbook

XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


def orders() -> pd.DataFrame:
    numbers = pd.RangeIndex(1, 10_001)
    return pd.DataFrame(
        {
            "Order": numbers,
            "Date": (
                pd.Timestamp("2026-01-01")
                + pd.to_timedelta(numbers % 365, unit="D")
            ).date,
            "Desk": ["West" if n % 200 < 3 else "East" for n in numbers],
            "Shares": 10 + numbers * 17 % 999,
            "Reference": [f"REF-{n:05d}" for n in numbers],
        }
    )


def downloads() -> FlapiPage:
    grid = FrameComponent(
        orders(),
        name="Orders",
        downloads=True,
        page_size=25,
        filterable=True,
        sortable=True,
        format_dict={
            "Order": {"width": 110},
            "Date": {"width": 155},
            "Desk": {"width": 130},
            "Shares": {"width": 120},
            "Reference": {"hidden": True},
        },
    )
    report = (
        f'<a href="{prepare_route("Grids", "FullReport")}" download>'
        "Download full Excel report</a>"
        if find_spec("openpyxl")
        else "Install openpyxl on the server to enable the full report."
    )
    return FlapiPage(
        title="Download orders",
        objects=[
            HtmlComponent(
                "<p>Filter Desk to West for 150 orders. Sort by Shares "
                "and drag Date to the first column. Current view exports "
                "all matching pages. Filtered data adds the hidden Reference. "
                "All data includes both desks.</p>"
            ),
            grid,
            HtmlComponent(
                "<h3>Server report</h3>"
                f"<p>{report}</p>"
                "<p>The workbook includes all 10,000 orders and their "
                "20,000 individual fills. Fills stay on the server until "
                "you request this report. Grid filters do not apply.</p>"
            ),
        ],
    )


def full_report() -> DownloadResponse:
    """Rebuild the authorized dataset independently of browser parameters."""
    with write_only_workbook() as workbook:
        return _build_report(workbook)


def _build_report(workbook) -> DownloadResponse:
    summary = workbook.create_sheet("Orders")
    detail = workbook.create_sheet("Fills")
    for sheet in (summary, detail):
        sheet.freeze_panes = "A2"
        sheet.column_dimensions["B"].width = 18
        sheet.column_dimensions["E"].width = 18
    frame = orders()
    append_xlsx_row(summary, list(frame.columns))
    append_xlsx_row(detail, ["Order", "Fill", "Shares"])
    for row in frame.itertuples(index=False):
        append_xlsx_row(summary, list(row))
        first = row.Shares // 2
        append_xlsx_row(detail, [row.Order, f"{row.Order}-A", first])
        append_xlsx_row(
            detail, [row.Order, f"{row.Order}-B", row.Shares - first]
        )
    output = BytesIO()
    workbook.save(output)
    return DownloadResponse(output.getvalue(), "orders-and-fills.xlsx", XLSX)
