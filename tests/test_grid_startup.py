"""Run the page's actual startup script with controlled layout changes."""

import json
import shutil
import subprocess

import pandas as pd
import pytest

from ionbus_flapi import EventStreamManager, EventStreamTypes, FlapiPage
from ionbus_flapi.components.dataframe import FrameComponent
from ionbus_flapi.components.form import FormComponent
from ionbus_flapi.components.layout import ColumnsContainer


@pytest.mark.skipif(not shutil.which("node"), reason="Requires Node.js")
@pytest.mark.parametrize("scenario", ["reveal", "error", "fallback", "div"])
def test_nested_grid_startup(scenario, monkeypatch):
    stream = EventStreamManager(
        "Test",
        modes=(
            EventStreamTypes.DIV
            if scenario == "div"
            else EventStreamTypes.GRID | EventStreamTypes.TREE_GRID
        ),
    )
    monkeypatch.setattr(stream, "get_stream_address", lambda _: "/events")
    monkeypatch.setattr(
        stream, "javascript", lambda _: "calls.push('connect');"
    )
    empty = pd.DataFrame(columns=["id"])
    visible = FrameComponent(empty, name="Visible")
    fixed = FrameComponent(empty, name="Fixed", grid_width=530)
    tree = FrameComponent(
        pd.DataFrame({"id": ["A"], "parent": [""]}),
        name="Tree",
        treegrid_key="id",
        treegrid_parent="parent",
    )
    page = FlapiPage(
        objects=[ColumnsContainer([fixed, tree], visible)],
        stream=(stream, "demo"),
    )
    page._prepare_components()
    script = (
        page._get_document_ready_js()
        .split("<script>")[1]
        .split("</script>")[0]
    )
    assert "min-height:1px" in visible.get_html()
    harness = """
const assert = require("node:assert/strict");
const window = globalThis;
const calls = [];
const timers = [];
const setTimeout = fn => timers.push(fn);
const elements = {
    gridVisible: {offsetWidth: 600, offsetHeight: 1},
    gridFixed: {offsetWidth: 0, offsetHeight: 1},
    gridTree: {offsetWidth: 600, offsetHeight: 0},
    streamStatus: {}, pauseStream: {}, reloadStream: {hidden: true}
};
const document = {
    getElementById: id => elements[id],
    addEventListener(name, fn) {this.start = fn;}
};
if (scenario !== "fallback") {
    window.ResizeObserver = class {
        constructor(fn) {this.notify = fn;}
        observe(host) {host.observer = this;}
        disconnect() {this.disconnected = true;}
    };
}
const $ = window.jQuery = selector => ({
    jqxGrid(opts) {
        assert.equal(opts.autowidth, selector === "#gridVisible");
        calls.push(selector);
    },
    jqxTreeGrid() {
        calls.push(selector);
        if (scenario === "error") throw Error("broken tree");
    },
    data() {calls.push("tree hook");}
});
$.jqx = {dataAdapter: function() {}};
function notify(host) {
    if (host.observer) host.observer.notify();
    else for (const fn of timers.splice(0)) fn();
}
"""
    checks = """
(async () => {
    const ready = document.start();
    const {gridFixed, gridTree, streamStatus, pauseStream, reloadStream} = elements;
    assert.deepEqual(calls, scenario === "div" ?
        ["#gridVisible", "connect"] : ["#gridVisible"]);
    notify(gridFixed);
    gridFixed.offsetWidth = 600;
    notify(gridFixed);
    notify(gridFixed); // Already queued notification after disconnect.
    await Promise.resolve();
    if (scenario !== "div") assert.ok(!calls.includes("connect"));
    gridTree.offsetHeight = 1;
    notify(gridTree);
    notify(gridTree);
    await ready;
    if (scenario !== "fallback") {
        assert.ok(gridFixed.observer.disconnected);
        assert.ok(gridTree.observer.disconnected);
    }
    assert.equal(timers.length, 0);
    if (scenario === "error") {
        assert.deepEqual(calls, ["#gridVisible", "#gridFixed", "#gridTree"]);
        assert.match(streamStatus.textContent, /broken tree/);
        assert.equal(pauseStream.disabled, true);
        assert.equal(reloadStream.hidden, false);
    } else if (scenario === "div") {
        assert.deepEqual(calls, ["#gridVisible", "connect", "#gridFixed", "#gridTree", "tree hook"]);
    } else {
        assert.deepEqual(calls, ["#gridVisible", "#gridFixed", "#gridTree", "tree hook", "connect"]);
    }
})().catch(e => {console.error(e); process.exitCode = 1;});
"""
    subprocess.run(
        ["node", "-"],
        input=f"const scenario = {json.dumps(scenario)};\n"
        + harness
        + script
        + checks,
        text=True,
        check=True,
        timeout=5,
    )


def test_snapshot_incompatible_components():
    with pytest.raises(ValueError, match="Append-only"):
        EventStreamManager(
            "Ticks", modes=EventStreamTypes.LINE_PLOT, snapshot_feed=True
        )
    stream = EventStreamManager(
        "Book", modes=EventStreamTypes.GRID, snapshot_feed=True
    )
    grid = FrameComponent(
        pd.DataFrame({"id": [1]}), name="Book", verify_key="id"
    )
    page = FlapiPage(objects=[grid], stream=(stream, "BTC"))
    page._prepare_components()
    with pytest.raises(ValueError, match="require incremental"):
        page._get_document_ready_js()


@pytest.mark.skipif(not shutil.which("node"), reason="Requires Node.js")
@pytest.mark.parametrize("failed", [True, False])
def test_hidden_grid_form_and_independent_failure(failed):
    form = FormComponent(
        [], name="Order", js_save_function="/save", js_results=True
    )
    form.jqx_grid_names = ["gridBook", "gridBroken"]
    assert "zz_message_zz" in form.end_form()
    empty = pd.DataFrame(columns=["id"])
    page = FlapiPage(
        objects=[
            FrameComponent(empty, name="Book"),
            FrameComponent(empty, name="Broken"),
            FrameComponent(empty, name="Never"),
            form,
        ]
    )
    page._prepare_components()
    script = (
        page._get_document_ready_js().split(">", 1)[1].split("</script>")[0]
    )
    harness = """
const window = globalThis;
const assert = require("node:assert/strict");
const host = () => ({offsetWidth:0, offsetHeight:1});
const gridBook = host(), gridBroken = host(), gridNever = host();
const document = {getElementById: id => ({gridBook, gridBroken, gridNever})[id]};
const ResizeObserver = window.ResizeObserver = class {
    constructor(fn) {this.fn = fn;}
    observe(el) {el.reveal = () => {el.offsetWidth=500; this.fn();};}
    disconnect() {}
};
let submit, warning, posted, error;
console.error = (msg, id) => {error = id;};
const setTimeout = () => {};
const $ = id => ({
    ready(fn){fn();}, submit(fn){submit=fn;},
    text(msg){warning=msg;}, show(){}, removeClass(){return this;}, addClass(){},
    jqxGrid(opts){
        if(failed && id === "#gridBroken") throw Error("broken");
        if(opts === "getrows") return [{id:42}];
    }
});
$.jqx = {dataAdapter:function(){}};
$.ajax = opts => {posted=JSON.parse(opts.data);};
"""
    checks = """
const event = {preventDefault(){}};
submit(event);
assert.match(warning, /Open grid gridBook/);
assert.equal(posted, undefined);
gridBook.reveal();
gridBroken.reveal();
submit(event);
if (failed) {
    assert.match(warning, /gridBroken failed to load/);
    assert.equal(posted, undefined);
} else {
    assert.deepEqual(posted, {gridBook:[{id:42}], gridBroken:[{id:42}]});
}
setImmediate(() => {
    assert.equal(error, failed ? "gridBroken" : undefined);
    assert.equal(gridNever.flapiReady, false);
});
"""
    subprocess.run(
        ["node", "--unhandled-rejections=strict", "-"],
        input=f"const failed = {json.dumps(failed)};\n"
        + harness
        + script
        + checks,
        text=True,
        check=True,
        timeout=5,
    )
