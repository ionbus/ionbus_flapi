"""Server page and download agree on all matching rows."""

from __future__ import annotations

import csv
import io
import shutil
import subprocess
from pathlib import Path

import pandas as pd
import pytest

from ionbus_flapi import PagedFrameComponent, csv_chunks, xlsx_chunks
from ionbus_flapi.examples.Grids import paged


def test_query_and_export_order():
    args = {"Desk": "West", "sort": "Shares", "direction": "desc"}
    rows = list(paged.records(paged.query(args)))
    assert len(rows) == len({r[0] for r in rows}) == 25_000
    assert rows == sorted(rows, key=lambda r: (-r[2], r[0]))
    assert all(row[1] == "West" for row in rows)
    for offset in (0, 25, 24988, 25000):
        page = paged.page(dict(args, offset=str(offset)))
        assert page["total"] == len(rows)
        assert [tuple(row.values()) for row in page["rows"]] == rows[
            offset : offset + 25
        ]
    data = b"".join(paged.csv_chunks(paged.COLUMNS, iter(rows)))
    assert list(csv.reader(io.StringIO(data.decode("utf-8-sig")))) == [
        list(paged.COLUMNS),
        *[list(map(str, row)) for row in rows],
    ]


@pytest.mark.parametrize(
    "args",
    [
        {"sort": "password"},
        {"direction": "asc, secret"},
        {"Desk": "*"},
        {"offset": -1},
        {"limit": 201},
        {"limit": 0},
    ],
)
def test_page_rejects_invalid_queries(args):
    with pytest.raises(ValueError):
        paged.page(args)


def test_sheet_rollover_includes_headers():
    openpyxl = pytest.importorskip("openpyxl")
    rows = [(n, "East", 10) for n in range(5)]
    content = b"".join(
        paged.xlsx_chunks(paged.COLUMNS, iter(rows), sheet_limit=3)
    )
    book = openpyxl.load_workbook(io.BytesIO(content), read_only=True)
    sheets = [list(sheet.values) for sheet in book]
    assert [len(sheet) for sheet in sheets] == [3, 3, 2]
    assert all(sheet[0] == tuple(paged.COLUMNS) for sheet in sheets)
    assert [r for sheet in sheets for r in sheet[1:]] == rows


def test_schema_only():
    grid = PagedFrameComponent(
        pd.DataFrame({"Order": ["not shipped"]}),
        name="Orders",
        endpoint="/page",
    )
    assert "not shipped" not in grid.get_document_ready_js()
    with pytest.raises(ValueError):
        PagedFrameComponent(
            grid.frame, name="Orders", endpoint="/page", filters={"sort": []}
        )


@pytest.mark.skipif(not shutil.which("node"), reason="Requires Node.js")
def test_ignore_late_page_and_retry():
    source = Path(__file__).resolve().parents[1] / "grid_paged.js"
    script = """
const assert = require("node:assert/strict");
const window = {dataOrders:[]};
const pending = [];
const fetch = url => new Promise(resolve => pending.push({url,resolve}));
const $ = () => ({jqxGrid() {}});
const buttons = [{},{},{}], output = {}, field={name:"Desk",value:"East"};
const link = {dataset:{export:"/csv"},removeAttribute(){this.href = null}};
const controls = {querySelector:()=>output,querySelectorAll:s=>
    s==="button" ? buttons : s==="select" ? [field] : [link]};
const document = {getElementById:()=>controls};
const reply = async (i,rows,total) => {
    pending[i].resolve({ok:true,json:async()=>({rows,total})});
    await new Promise(resolve=>setImmediate(resolve));
};
(async()=>{
    pagedGrid("Orders","/page",2);
    field.value="West";controls.onchange();
    await reply(1,[3,4],3);
    await reply(0,[1,2],10);
    assert.deepEqual(window.dataOrders,[3,4]);
    assert.equal(link.href,"/csv?Desk=West");
    buttons[1].onclick();
    assert.match(pending[2].url,/offset=2/);
    await reply(2,[],3);
    assert.equal(buttons[2].hidden,false);
    assert.equal(link.href,null);
    buttons[2].onclick();
    await reply(3,[5],3);
    assert.deepEqual(window.dataOrders,[5]);
    assert.equal(buttons[1].disabled,true);
    controls.onchange();
    await reply(4,[1,2],4);
    buttons[1].onclick();
    await reply(5,[],1);
    assert.match(pending[6].url,/offset=0/);
    await reply(6,[7],1);
    assert.deepEqual(window.dataOrders,[7]);
})();
"""
    subprocess.run(["node", "-e", source.read_text() + script], check=True)


def test_export_text_is_literal_including_headers():

    values = [
        '=HYPERLINK("http://example.com","x")',
        "+1",
        "-2",
        "@abc",
        "\tfoo",
        "  ＝1",
        "\ufeff+1",
    ]
    rows = [values + [-5, "café"]]
    header = ["=header"] + ["text"] * (len(values) + 1)
    content = b"".join(csv_chunks(header, rows))
    assert content.startswith(b"\xef\xbb\xbf")
    titles, data = csv.reader(io.StringIO(content.decode("utf-8-sig")))
    assert titles[0] == "'=header"
    assert data == ["'" + v for v in values] + ["-5", "café"]
    openpyxl = pytest.importorskip("openpyxl")
    book = openpyxl.load_workbook(
        io.BytesIO(b"".join(xlsx_chunks(header, rows)))
    )
    assert list(book.active.values) == [tuple(header), tuple(rows[0])]
    assert not any(
        cell.data_type == "f" for row in book.active for cell in row
    )


def test_excel_failure_cleans_up_unsaved_files():
    pytest.importorskip("openpyxl")
    ALL_TEMP_FILES = pytest.importorskip(
        "openpyxl.worksheet._writer"
    ).ALL_TEMP_FILES
    before = list(ALL_TEMP_FILES)

    def fail():
        yield [1]
        raise RuntimeError("query failed")

    with pytest.raises(RuntimeError, match="query failed"):
        list(paged.xlsx_chunks(["id"], fail()))
    assert ALL_TEMP_FILES == before


def test_page_layout_and_filter_label():
    grid = PagedFrameComponent(
        pd.DataFrame({"n": [1]}),
        name="MyGrid",
        endpoint="/page",
        grid_height=400,
        filters={"Desk": ["East"]},
    )
    assert 'height: "400"' in grid.get_document_ready_js()
    assert 'value="">All</option>' in grid.get_html()
    with pytest.raises(ValueError):
        PagedFrameComponent(
            grid.frame, name="MyGrid", endpoint="/page", sortable=True
        )


def test_export_missing_and_timezone_values():
    openpyxl = pytest.importorskip("openpyxl")
    time = pd.Timestamp("2026-12-27 10:00", tz="America/New_York")
    rows = [["\x01=literal", float("nan"), time]]
    titles = ["text", "missing", "timestamp"]
    csv_data = b"".join(csv_chunks(titles, rows)).decode("utf-8-sig")
    assert list(csv.reader(io.StringIO(csv_data)))[1][1] == ""
    book = openpyxl.load_workbook(
        io.BytesIO(b"".join(xlsx_chunks(titles, rows)))
    )
    assert list(book.active.values)[1] == (
        "=literal",
        None,
        pd.Timestamp("2026-12-27 15:00"),
    )
    assert book.active["A2"].data_type == "s"
    book.close()
