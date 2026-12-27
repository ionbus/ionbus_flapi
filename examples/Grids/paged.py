"""Use one read-only SQLite query for paging, counting and exports."""

from __future__ import annotations

import csv
import sqlite3
from contextlib import closing
from importlib.util import find_spec
from io import StringIO
from tempfile import TemporaryFile

import pandas as pd

from ionbus_flapi import (
    FlapiPage,
    HtmlComponent,
    PagedFrameComponent,
    StreamDownloadResponse,
    get_request_context,
    prepare_route,
)

from .downloads import XLSX

COLUMNS = {"OrderId": "int64", "Desk": "str", "Shares": "int64"}
# Generate a repeatable dataset without shipping or maintaining a database.
SOURCE = """
WITH RECURSIVE numbers(n) AS (
    SELECT 1 UNION ALL SELECT n + 1 FROM numbers WHERE n < 100000
), orders AS (
    SELECT n AS OrderId, CASE WHEN n % 4 = 0 THEN 'West' ELSE 'East' END AS Desk,
           10 + n * 17 % 999 AS Shares FROM numbers
)
"""


def query(args):
    # Both desks are public. Add application ownership predicates here,
    # using trusted request context before returning the query to a worker.
    desk = args.get("Desk", "")
    field = args.get("sort", "OrderId")
    direction = args.get("direction", "asc")
    if field not in COLUMNS or direction not in ("asc", "desc"):
        raise ValueError("Invalid sort")
    if desk not in ("", "West", "East"):
        raise ValueError("Invalid desk")
    where = " FROM orders WHERE (? = '' OR Desk = ?)"
    order = f" ORDER BY {field} {direction}, OrderId ASC"
    return where, order, (desk, desk)


def records(selection, limit=-1, offset=0):
    where, order, params = selection
    sql = SOURCE + "SELECT OrderId, Desk, Shares" + where + order
    # Starlette can advance successive chunks on different pool threads.
    with closing(sqlite3.connect(":memory:", check_same_thread=False)) as db:
        db.execute("PRAGMA temp_store = FILE")
        yield from db.execute(
            sql + " LIMIT ? OFFSET ?", (*params, limit, offset)
        )


def page(args):
    selection = query(args)
    where, _, params = selection
    offset = int(args.get("offset", 0))
    limit = int(args.get("limit", 25))
    if not 1 <= limit <= 200 or not 0 <= offset < 2**63:
        raise ValueError("Invalid page")
    with closing(sqlite3.connect(":memory:")) as db:
        (total,) = db.execute(
            SOURCE + "SELECT count(*)" + where, params
        ).fetchone()
    return {
        "total": total,
        "rows": [
            dict(zip(COLUMNS, row))
            for row in records(selection, limit, offset)
        ],
    }


def csv_chunks(rows):
    buffer = StringIO()
    writer = csv.writer(buffer)
    writer.writerow(COLUMNS)
    for row in rows:
        writer.writerow(row)
        if buffer.tell() >= 65536:
            yield buffer.getvalue().encode()
            buffer.seek(0)
            buffer.truncate()
    if buffer.tell():
        yield buffer.getvalue().encode()


def workbook_chunks(rows, sheet_limit=1048576):
    from openpyxl import Workbook  # noqa: PLC0415

    workbook = Workbook(write_only=True)

    def new_sheet():
        sheet = workbook.create_sheet()
        sheet.append(list(COLUMNS))
        return sheet

    sheet = new_sheet()
    for i, row in enumerate(rows):
        if i and i % (sheet_limit - 1) == 0:
            sheet = new_sheet()
        sheet.append(row)
    with TemporaryFile() as output:
        workbook.save(output)
        output.seek(0)
        yield from iter(lambda: output.read(65536), b"")


def data():
    try:
        return page(get_request_context().args)
    except ValueError:
        return {"error": "Invalid page or sort"}


def export(excel=False):
    try:
        selection = query(get_request_context().args)
    except ValueError:
        return "Invalid export query"
    rows = records(selection)
    if excel:
        return StreamDownloadResponse(
            workbook_chunks(rows), "orders.xlsx", XLSX
        )
    return StreamDownloadResponse(csv_chunks(rows), "orders.csv", "text/csv")


def paged_orders():
    links = {"Download matching CSV": prepare_route("Grids", "OrdersCSV")}
    if find_spec("openpyxl"):
        links["Download matching Excel"] = prepare_route(
            "Grids", "OrdersExcel"
        )
    return FlapiPage(
        title="Server-paged orders",
        objects=[
            HtmlComponent(
                "<p>Choose West to see 25,000 of 100,000 orders. "
                "Sort by Shares, then go to the next page. Only 25 rows "
                "travel to the grid. Downloads include every matching page.</p>"
            ),
            PagedFrameComponent(
                pd.DataFrame(
                    {k: pd.Series(dtype=v) for k, v in COLUMNS.items()}
                ),
                name="PagedOrders",
                filters={"Desk": ["East", "West"]},
                endpoint=prepare_route("Grids", "OrderPage"),
                exports=links,
                format_dict={col: {"width": 150} for col in COLUMNS},
            ),
        ],
    )
