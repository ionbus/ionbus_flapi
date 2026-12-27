"""Editable grid contract and example save handler."""

import shutil
import subprocess
from pathlib import Path
from types import SimpleNamespace

import pandas as pd
import pytest

from ionbus_flapi import FrameComponent
from ionbus_flapi.examples.Grids import edit_positions as demo


def editor(ids=("A", "B"), **options):
    settings = {
        "name": "Positions",
        "editable": True,
        "save_endpoint": "/Demo/save",
        "update_id": "Symbol",
    }
    settings.update(options)
    return FrameComponent(
        frame=pd.DataFrame({"Symbol": ids, "Quantity": [1, 2]}),
        **settings,
    )


@pytest.mark.parametrize(
    "options",
    [
        {"ids": ["A", "A"]},
        {"ids": [1, 2**53]},
        {"ids": ["A", None]},
        {"ids": [True, False]},
        {"update_id": "Missing"},
        {"save_endpoint": " "},
        {"editable": False},
        {"save_mode": "unknown"},
    ],
)
def test_invalid_editor(options):
    with pytest.raises(ValueError):
        editor(**options)


def test_controls_and_key():
    grid = editor()
    assert "grid-save" in grid.get_html()
    js = grid.get_document_ready_js()
    assert '"columns": ["Quantity"]' in js
    assert '"endpoint": "/Demo/save"' in js
    assert "editable: false" in js
    assert "grid-save" not in editor(save_mode="immediate").get_html()
    local = editor(save_endpoint=None)
    assert "gridEditor" not in local.get_document_ready_js()
    assert "grid-cancel" not in local.get_html()


@pytest.fixture
def submit(monkeypatch):
    monkeypatch.setattr(demo, "QUANTITIES", {"A": 1, "B": 2})

    def send(*changes, mode="changed_rows"):
        payload = {
            "key": "Symbol",
            "mode": mode,
            "changes": list(changes),
            "rows": [{"Symbol": "B", "Quantity": 999}],
        }
        monkeypatch.setattr(
            demo, "get_request_context", lambda: SimpleNamespace(json=payload)
        )
        return demo.save_positions()

    return send


EDIT = {"id": "A", "field": "Quantity", "old": 1, "new": 4}


@pytest.mark.parametrize("bad", [-1, 1.25, True, 1000001, "2", None])
def test_reject_whole_batch(submit, bad):
    result = submit(EDIT, dict(EDIT, id="B", old=2, new=bad))
    assert not result["ok"]
    assert result["errors"][0]["id"] == "B"
    assert demo.QUANTITIES == {"A": 1, "B": 2}


def test_apply_only_edits_and_reject_stale_values(submit):
    assert submit(EDIT, mode="all_rows")["ok"]
    assert not submit(dict(EDIT, new=5), mode="immediate")["ok"]
    assert demo.QUANTITIES == {"A": 4, "B": 2}
    assert submit(dict(EDIT, old=4, new=0), mode="immediate")["ok"]
    assert demo.QUANTITIES["A"] == 0


def test_invalid_edits(submit):
    assert not submit(EDIT, EDIT)["ok"]
    assert not submit(EDIT, dict(EDIT, id="B", old=2), mode="immediate")["ok"]
    assert not submit(dict(EDIT, field="Symbol"))["ok"]
    assert not submit(dict(EDIT, id="C"))["ok"]
    assert not submit(dict(EDIT, old=True))["ok"]
    assert demo.QUANTITIES == {"A": 1, "B": 2}


@pytest.mark.skipif(not shutil.which("node"), reason="Requires Node.js")
def test_browser_save_protocol():
    source = Path(__file__).resolve().parents[1] / "grid_edit.js"
    checks = """
const assert = require("node:assert/strict");
global.window = {addEventListener() {}};
async function exercise(mode) {
    const rows = [{id: 1, n: 10}, {id: 2, n: 20}];
    const status = {style: {}}, save = {}, cancel = {};
    const controls = {querySelector(selector) {
        if (selector === "output") return status;
        if (mode === "immediate") return null;
        return selector === ".grid-save" ? save : cancel;
    }};
    let changed, request, result;
    const grid = {
        0: {previousElementSibling: controls},
        on(name, callback) {changed = callback;},
        jqxGrid(action, index) {
            if (action === "getrowdata") return rows[index];
        },
    };
    const editor = gridEditor(grid, rows, {
        key: "id", mode, columns: ["n"], endpoint: "/save",
    });
    editor.bind();
    global.fetch = async (url, options) => {
        request = JSON.parse(options.body);
        if (!result) throw Error("offline");
        return {ok: true, json: async () => result};
    };
    function edit(value) {
        rows[1].n = value;
        changed({args: {rowindex: 1, datafield: "n", newvalue: value}});
    }
    edit(23);
    if (mode === "immediate") {
        assert.equal(editor.canEdit(), false);
        await new Promise(setImmediate);
        assert.equal(request.rows, undefined);
        assert.equal(rows[1].n, 20);
        assert.match(status.textContent, /could not be confirmed/);
        return;
    }
    edit(24);
    await save.onclick();
    assert.equal(editor.cellClass(rows[1], "n"), "flapi-pending");
    assert.deepEqual(request.changes, [{id: 2, field: "n", old: 20, new: 24}]);
    assert.deepEqual(request.rows, mode === "all_rows" ? rows : [rows[1]]);
    result = {ok: false, errors: [{id: 2, field: "n", message: "invalid"}]};
    await save.onclick();
    assert.equal(editor.cellClass(rows[1], "n"), "flapi-invalid");
    edit(25);
    result = {ok: true};
    await save.onclick();
    assert.equal(save.disabled, true);
    edit(26);
    cancel.onclick();
    assert.equal(rows[1].n, 25);
}
exercise("changed_rows").then(() => exercise("all_rows"))
    .then(() => exercise("immediate")).catch(e => {console.error(e); process.exit(1)});
"""
    subprocess.run(
        ["node", "-"],
        input=source.read_text(encoding="utf-8") + checks,
        text=True,
        check=True,
    )
