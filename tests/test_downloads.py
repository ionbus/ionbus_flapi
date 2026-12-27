"""Download configuration, browser-generated files and full server report."""

import asyncio
import csv
import datetime as dt
import shutil
import subprocess
from io import BytesIO
from pathlib import Path

import pandas as pd
import pytest

from ionbus_flapi import (
    DownloadResponse,
    FrameComponent,
    StreamDownloadResponse,
)
from ionbus_flapi.examples.Grids import endpoints
from ionbus_flapi.examples.Grids.downloads import full_report

ROOT = Path(__file__).resolve().parents[1]


def test_opt_in_choices_and_dates():
    frame = pd.DataFrame(
        {
            "Day": [dt.date(2026, 1, 1)],
            "Time": [pd.Timestamp("2026-01-01 10:00")],
            "Internal": [1],
        }
    )
    assert (
        "gridDownloads" not in FrameComponent(frame).get_document_ready_js()
    )
    grid = FrameComponent(
        frame,
        downloads=True,
        download_formats="csv",
        download_scopes=["current"],
        format_dict={"Internal": {"exportable": False}},
    )
    js = grid.get_document_ready_js()
    assert '"columns": ["Day", "Time"]' in js
    assert '"dates": {"Day": "date", "Time": "datetime"}' in js
    assert "function gridWorkbook" not in js
    for kwargs in (
        {"download_formats": []},
        {"download_scopes": "missing"},
        {"is_treegrid": True},
    ):
        with pytest.raises(ValueError):
            FrameComponent(frame, downloads=True, **kwargs)


@pytest.mark.skipif(not shutil.which("node"), reason="Requires Node.js")
def test_local_files(tmp_path):
    # Mock jqxGrid's bound data and filtered rows, including a custom sort.
    script = r"""
const assert = require("node:assert/strict");
const fs = require("node:fs");
const rows = Array.from({length:10000}, (_,i) => ({
    id:i, text:' =1+1,"test"\nä', day:"2026-02-03",
    timestamp:"2026-02-03 06:05:06.123456789+02:00", hidden:-42, missing:null
}));
const sorted = rows.slice(0,150).reverse();
const columns = ["text","id","day","timestamp","missing","hidden"];
const bar = [];
const grid = {0:{before(){}}, on(){}, jqxGrid(action, key) {
    if (action === "getboundrows") return rows;
    if (action === "getrows") return sorted;
    if (action === "getcolumnindex") return columns.indexOf(key);
    if (action === "getcolumn") return {text:key,datafield:key,hidden:key==="hidden"};
    throw Error(action);
}};
const $ = () => grid;
const Option = function(label, value) {this.value=value;};
const files = {};
const URL = {createObjectURL:blob=>blob, revokeObjectURL(){}};
const setTimeout = () => {};
const document = {
    body:{append(){}},
    createElement:tag=>({tag,style:{},append(...items){bar.push(...items)},
        add(opt){this.value ??= opt.value},setAttribute(){},remove(){},
        click(){files[this.download]=this.href}})
};
const options = {name:"Grid",columns:[...columns].reverse(),
    dates:{day:"date",timestamp:"datetime"},
    scopes:["all","filtered","current"],formats:["csv","xlsx"]};
gridDownloads(options,gridWorkbook);
const [scope,format,button,status] = bar;
assert.equal(scope.value,"current");
assert.equal(status.textContent,"150 rows");
grid[0].flapiDirty = true;
scope.onchange();
assert.match(status.textContent,/Unsaved edits/);
grid[0].flapiDirty = false;
scope.onchange();
assert.equal(status.textContent,"150 rows");
for(const key of options.scopes) {
    scope.value=key;
    scope.onchange();
    assert.equal(status.textContent.includes("hidden"),key!=="current");
    for(const ext of options.formats) {
        format.value=ext;
        button.onclick();
    }
}
assert.equal(Object.keys(files).length,6);
bar.length=0;
gridDownloads({...options,formats:["csv"],scopes:["current"]}, null);
assert.equal(bar.filter(el=>el.tag==="select").length,0);
for (const [name,blob] of Object.entries(files)) {
    blob.arrayBuffer().then(data=>fs.writeFileSync(name,Buffer.from(data)));
}
"""
    source = "\n".join(
        (ROOT / path).read_text(encoding="utf-8")
        for path in ("grid_download.js", "grid_xlsx.js")
    )
    subprocess.run(
        ["node", "-"],
        cwd=tmp_path,
        input=source + script,
        text=True,
        check=True,
    )
    for scope in ["current", "filtered", "all"]:
        path = tmp_path / f"Grid-{scope}.csv"
        with path.open(encoding="utf-8-sig", newline="") as f:
            header, *rows = csv.reader(f)
        assert ("hidden" in header) == (scope != "current")
        assert header[:2] == ["text", "id"]
        ids = range(10000) if scope == "all" else reversed(range(150))
        assert [int(row[1]) for row in rows] == list(ids)
        assert rows[0][0] == '\' =1+1,"test"\nä'
        if scope != "current":
            assert rows[0][-1] == "-42"
        book = pytest.importorskip("openpyxl").load_workbook(
            path.with_suffix(".xlsx"), read_only=True
        )
        sheet = book.active
        titles, *data = sheet.values
        assert list(titles) == header
        assert [row[1] for row in data] == [int(row[1]) for row in rows]
        assert data[0][0] == rows[0][0][1:]
        assert data[0][2:5] == (
            dt.datetime(2026, 2, 3),
            dt.datetime(2026, 2, 3, 4, 5, 6, 123000),
            None,
        )
        book.close()


def test_full_report():
    excel = pytest.importorskip("openpyxl")
    report = full_report()
    assert report.headers["Content-Disposition"].endswith(
        "orders-and-fills.xlsx"
    )
    book = excel.load_workbook(BytesIO(report.content), read_only=True)
    assert book.sheetnames == ["Orders", "Fills"]
    orders = list(book["Orders"].values)[1:]
    fills = list(book["Fills"].values)[1:]
    assert len(orders) == 10_000
    assert len(fills) == 20_000
    for order, a, b in zip(orders, fills[::2], fills[1::2]):
        assert order[0] == a[0] == b[0]
        assert order[3] == a[2] + b[2]
    book.close()


def test_download_response():
    with pytest.raises(ValueError):
        DownloadResponse(b"", "bad\nname")
    response = DownloadResponse(b"\x00\xff", "café.xlsx")
    assert (
        response.get_flask().data
        == response.get_fastapi().body
        == b"\x00\xff"
    )
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert "caf%C3%A9.xlsx" in response.headers["Content-Disposition"]


def test_robyn_download_response():
    pytest.importorskip("robyn")
    content = b"PK\x00\xff"
    response = DownloadResponse(content, "test.xlsx").get_robyn()
    assert response.status_code == 200
    assert response.description == content
    assert response.headers.get("Content-Disposition").endswith("test.xlsx")
    assert response.headers.get("X-Content-Type-Options") == "nosniff"


@pytest.mark.parametrize("available", [False, True])
def test_full_report_registration(monkeypatch, available):
    monkeypatch.chdir(ROOT / "examples")
    monkeypatch.setattr(endpoints, "find_spec", lambda name: available)
    monkeypatch.setattr(
        endpoints.InMemoryCache, "put_many", lambda *args: None
    )
    registered = set()

    def register(group, name, *args, **kwargs):
        registered.add(name)

    monkeypatch.setattr(endpoints, "register_endpoint", register)
    monkeypatch.setattr(endpoints, "register_api_endpoint", register)
    endpoints.initialize()
    assert "Downloads" in registered
    assert {"PagedOrders", "OrderPage", "OrdersCSV"} <= registered
    assert ("OrdersExcel" in registered) is available
    assert ("FullReport" in registered) is available


@pytest.mark.parametrize("backend", ["fastapi", "flask", "robyn"])
@pytest.mark.parametrize("disconnect", [True, False])
def test_binary_stream_lifetime(backend, disconnect):

    pytest.importorskip(backend)
    closed = []

    def source():
        try:
            yield b"one"
            yield b"two"
        finally:
            closed.append(True)

    response = StreamDownloadResponse(source(), "data.bin")
    transport = getattr(response, "get_" + backend)()
    assert transport.headers.get("Content-Disposition").endswith("data.bin")
    assert transport.headers.get("Cache-Control") == "private, no-store"
    received = []
    if backend == "fastapi":

        async def send(event):
            if event.get("body"):
                received.append(event["body"])
                if disconnect:
                    raise OSError("peer closed")

        if disconnect:
            with pytest.raises(OSError):
                asyncio.run(transport.stream_response(send))
        else:
            asyncio.run(transport.stream_response(send))
    else:
        body = transport.content if backend == "robyn" else transport.response
        received.append(next(body))
        if disconnect:
            if backend == "flask":
                transport.close()
            else:
                body.close()
        else:
            received.extend(body)
    assert received == ([b"one"] if disconnect else [b"one", b"two"])
    assert closed == [True]
