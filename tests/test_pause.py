"""Execute the generated stream client with deterministic timers."""

import json
import shutil
import subprocess

import pandas as pd
import pytest

from ionbus_flapi import FrameComponent, frame_checksum, frame_records
from ionbus_flapi.event_stream import EventStreamManager, EventStreamTypes
from ionbus_flapi.page import _stream_startup

pytestmark = pytest.mark.skipif(
    not shutil.which("node"), reason="Requires Node.js"
)


def run_client(checks, *, setup="", **options):
    manager = EventStreamManager(
        "test", modes=options.pop("modes", sum(EventStreamTypes)), **options
    )
    harness = """
const assert = require("assert").strict;
const window = globalThis;
// Default to the deterministic timer fallback unless a test supplies ports.
window.MessageChannel = undefined;
const seen = [];
const timers = new Set();
const setTimeout = fn => { timers.add(fn); return fn; };
const clearTimeout = fn => timers.delete(fn);
function flush() {
    for (const fn of timers) { timers.delete(fn); fn(); }
}
// Force each replay batch to yield after one message.
let now = 0;
const performance = {now: () => now += 10};
let clock = 0;
Date.now = () => clock;
let watchdog;
const setInterval = fn => { watchdog = fn; };
const clearInterval = () => {};
let reloads = 0;
const location = {pathname:"/test", search:"", reload(){ reloads++; }};
const storage = new Map();
const sessionStorage = {
    getItem:k=>storage.get(k), setItem:(k,v)=>storage.set(k,v),
    removeItem:k=>storage.delete(k)
};
class EventSource {
    close(){ this.closed = true; }
    addEventListener(name, fn){ this[name] = fn; }
}
const elements = {
    pauseStream: {}, streamStatus: {style:{}}, reloadStream: {},
    value: {set innerHTML(v) {seen.push(v);}},
    plot: {data: [{name: "test", x: []}]},
};
const document = {
    getElementById: id => elements[id],
    addEventListener(k, fn){ this[k] = fn; }
};
const Plotly = {
    extendTraces(el, data) { seen.push((data.y || data.close)[0][0]); }
};
window.dataTable = [];
let $ = () => ({
    on() {},
    jqxGrid(method) {
        if (method === "selectionmode") return "singlerow";
        if (method === "getselectedrowindexes") return [];
        if (method === "scrollposition") return {top:0, left:0};
        if (method === "updatebounddata") seen.push(dataTable[0]?.id || "deleted");
    },
    jqxTreeGrid(method, key, field, value) {
        if (method === "getRow") return {};
        seen.push(value);
    }
});
let sequence = 0;
function send(msg, id) {
    const lastEventId = id || "abc:" + (++sequence);
    eventSource.onmessage({data: JSON.stringify(msg), lastEventId});
}
const number = n => send({MessageType:"div", DivId:"value", Html:n});
const toggleStream = () => elements.pauseStream.onclick();
const status = () => elements.streamStatus.textContent;
"""
    if not manager.include_pause:
        harness += "delete elements.pauseStream;\n"
    subprocess.run(
        ["node", "-"],
        input=harness + setup + manager.javascript("/stream?id=abc") + checks,
        text=True,
        check=True,
    )


def test_pause_replays_mixed_updates_in_order():
    run_client("""
const grid = row => send({MessageType:"grid", GridName:"Table",
                          UpdateId:"id", Rows:[row]});
number(1);
toggleStream();
number(2);
number(3);
grid({id:4});
grid({id:4, IsEmpty:"DELETE"});
send({MessageType:"tree_grid", GridName:"Tree", UpdateId:"id",
      Rows:[{id:"abc", price:5}]});
send({MessageType:"line_plot", PlotName:"plot",
      Points:[{name:"test", x:1, y:6}]});
send({MessageType:"ohlc_plot", PlotName:"plot",
      Points:[{name:"test", x:2, open:4, high:8, low:3, close:7}]});
assert.deepEqual(seen, [1]);
assert.match(elements.streamStatus.textContent, /7 queued/);
toggleStream();
number(8);
assert.deepEqual(seen, [1,2]);
toggleStream();
flush();
number(9);
assert.deepEqual(seen, [1,2]);
toggleStream();
flush();
number(10);
assert.deepEqual(seen, [1,2,3,4,"deleted",5,6,7,8,9,10]);
assert.equal(elements.streamStatus.textContent, "Live");
assert.equal(elements.pauseStream.textContent, "Pause");
toggleStream();
for (let i = 0; i < 3000; i++) number(i);
toggleStream();
flush();
assert.deepEqual(seen.slice(11), Array.from({length:3000}, (_, i) => i));
""")


def test_heartbeat_and_connection_during_pause():
    run_client("""
toggleStream();
number(1);
clock = 9000;
eventSource.heartbeat({lastEventId:"abc:1"});
clock += 2000;
watchdog();
assert.match(status(), /Live.*Paused.*1 queued/);
clock += 9000;
watchdog();
assert.match(status(), /stale.*Paused/);
eventSource.onerror();
assert.match(status(), /Disconnected.*1 queued/);
eventSource.onopen();
number(2);
assert.match(status(), /Reconnected.*2 queued/);
toggleStream();
flush();
assert.deepEqual(seen, [1,2]);
assert.doesNotMatch(status(), /missing/);
eventSource.heartbeat({lastEventId:"new:0"});
assert.match(status(), /restarted.*Frozen/);
assert.ok(eventSource.closed);
""")


def test_duplicate_plot_and_gap_without_pause():
    run_client(
        """
const point = {MessageType:"line_plot", PlotName:"plot",
               Points:[{name:"test", x:1, y:6}]};
send(point, "abc:1");
send(point, "abc:1");
send(point, "abc:3");
send(point, "abc:2");
assert.deepEqual(seen, [6]);
assert.match(status(), /Missing.*Frozen/);
assert.equal(elements.reloadStream.hidden, false);
""",
        include_pause=False,
    )


@pytest.mark.parametrize("pause", [False, True])
def test_failed_update_stops_processing(pause):
    run_client(
        ("toggleStream();" if pause else "")
        + """
number(1);
send({MessageType:"div", DivId:"unknown"});
number(2);
if (elements.pauseStream.textContent === "Resume") toggleStream();
flush();
assert.deepEqual(seen, [1]);
assert.match(status(), /failed.*Frozen/);
""",
        on_disconnect="freeze",
    )


def test_async_plot_failure_stops_later_updates():
    run_client(
        """
Plotly.extendTraces = () => Promise.reject(Error("cannot plot"));
send({MessageType:"line_plot", PlotName:"plot",
      Points:[{name:"test", x:1, y:6}]});
number(2);
setImmediate(() => {
    assert.deepEqual(seen, []);
    assert.match(status(), /failed.*Frozen/);
});
""",
        on_disconnect="freeze",
    )


def test_bounded_pause_queue():
    run_client(
        """
toggleStream();
number(1); number(2);
assert.match(status(), /2 queued/);
number(3);
toggleStream();
flush();
assert.match(status(), /limit.*Reload required/);
assert.deepEqual(seen, []);
""",
        max_pending=2,
    )


@pytest.mark.parametrize(
    "policy, before, expected",
    [
        ("freeze", "", 0),
        ("reload", "", 1),
        ("reload", "document.input();", 0),
        ("reload", 'storage.set("flapi.reload:/test", "1");', 0),
    ],
)
def test_interruption_guards(policy, before, expected):
    run_client(
        before
        + """
eventSource.onerror();
eventSource.onopen();
number(1);
assert.ok(eventSource.closed);
assert.match(status(), /Frozen/);
assert.deepEqual(seen, []);
"""
        + f"assert.equal(reloads, {expected});",
        on_disconnect=policy,
    )


def setup_grid(frame, revision=100):
    snapshot = {
        "GridName": "Table",
        "UpdateId": "id",
        "Revision": revision,
        "Columns": list(frame.columns),
        **frame_checksum(frame, key="id"),
    }
    return (
        f"window.dataTable = {json.dumps(frame_records(frame))};\n"
        f"window.flapiSnapshots = [{json.dumps(snapshot)}];\n"
    )


def test_initial_and_idle_checkpoints():
    frame = pd.DataFrame(
        {
            "id": ["😀", "é", "a", "\uffff"],
            "value": [None, -0.0, 0.1, -1.2e-7],
            "flag": [False, True, True, False],
            "when": [pd.Timestamp("2026-01-01"), pd.NaT, pd.NaT, pd.NaT],
        }
    )
    run_client(
        """
assert.match(status(), /verified at revision 100/);
const check = {...flapiSnapshots[0], MessageType:"verify"};
dataTable.reverse();
dataTable[0].uid = "widget metadata";
send(check);
assert.ok(!eventSource.closed);
dataTable.pop();
send(check);
assert.match(status(), /Data out of sync/);
""",
        setup=setup_grid(frame),
    )


@pytest.mark.parametrize("missing", [False, True])
def test_replay_at_exact_revision(missing):
    frame = pd.DataFrame({"id": [1, 2], "v": [100, 5]})
    checks = ["toggleStream();"]
    for i in range(101, 121):
        if missing and i == 107:
            continue
        frame.at[0, "v"] = i
        event = {
            "MessageType": "grid",
            "GridName": "Table",
            "UpdateId": "id",
            "Rows": [{"id": 1, "v": i}],
            "Revision": i,
        }
        if i == 110:
            event.update(frame_checksum(frame, key="id"))
        checks.append(f"send({json.dumps(event)});")
    checks.append("assert.equal(dataTable[0].v, 100);toggleStream();flush();")
    if missing:
        checks.append(
            "assert.equal(dataTable[0].v,106);assert.ok(eventSource.closed);"
        )
    else:
        checks.append(
            "assert.equal(dataTable[0].v,120);assert.match(status(),/verified at revision 110/);"
        )
    frame.at[0, "v"] = 100
    run_client("\n".join(checks), setup=setup_grid(frame))


def test_offsetting_errors_and_bad_initial_snapshot():
    frame = pd.DataFrame({"id": [1, 2], "v": [2, 3]})
    setup = setup_grid(frame)
    corrupt = "dataTable[0].v++; dataTable[1].v--;"
    error = "assert.match(status(), /Data out of sync/); assert.ok(eventSource.closed);"
    run_client(error, setup=setup + corrupt)
    run_client(
        corrupt
        + 'send({...flapiSnapshots[0], MessageType:"verify"});'
        + error,
        setup=setup,
    )


def test_verified_page_freezes_on_disconnect_and_discards_older_deltas():
    setup = setup_grid(pd.DataFrame({"id": [1], "v": [10]}))
    run_client(
        """
send({MessageType:"grid", GridName:"Table", UpdateId:"id",
      Rows:[{id:1, v:0}], Revision:99});
assert.equal(dataTable[0].v, 10);
eventSource.onerror();
assert.match(status(), /Disconnected/);
clock += 10000;
watchdog();
assert.ok(eventSource.closed);
assert.match(status(), /Frozen.*last verified at revision 100/);
""",
        setup=setup,
    )


def test_checkpoint_after_insert_and_delete():
    setup = setup_grid(pd.DataFrame({"id": [1], "v": [10]}))
    expected = frame_checksum(pd.DataFrame({"id": [2], "v": [20]}), key="id")
    run_client(
        """
send({MessageType:"grid", GridName:"Table", UpdateId:"id",
      Rows:[{id:1, IsEmpty:"DELETE"}, {id:2, v:20}], Revision:101,
      ..."""
        + json.dumps(expected)
        + """});
assert.match(status(), /verified at revision 101/);
assert.deepEqual(dataTable,[{id:2,v:20}]);
""",
        setup=setup,
    )


def test_custom_page_without_controls_or_jquery():
    run_client(
        """
number(1);
eventSource.onerror();
eventSource.onopen();
number(2);
assert.deepEqual(seen, [1,2]);
""",
        setup="""$ = undefined; delete elements.pauseStream; delete elements.streamStatus;
delete elements.reloadStream;
""",
    )


@pytest.mark.parametrize("paused", [False, True])
def test_continue_warns_and_processes_remaining_updates(paused):
    run_client(
        ("toggleStream();" if paused else "")
        + """
number(1);
send({MessageType:"not_for_this_page"});
send({MessageType:"div", DivId:"unknown"});
send({MessageType:"line_plot",PlotName:"plot",Points:[
    {name:"missing",x:1,y:8},{name:"test",x:1,y:9}]});
number(2);
if (elements.pauseStream.textContent === "Resume") toggleStream();
flush();
assert.deepEqual(seen,[1,9,2]);
assert.match(status(),/Updates may be missing/);
eventSource.onerror(); eventSource.onopen(); number(3);
assert.match(status(),/Updates may be missing/);
assert.ok(!eventSource.closed);
"""
    )


def test_verified_reconnect_requires_continuity_and_ignores_old_checks():
    run_client(
        """
eventSource.onerror();
clock = 5000;
eventSource.onopen();
assert.match(status(), /Reconnecting/);
eventSource.heartbeat({lastEventId:"abc:0"});
assert.doesNotMatch(status(), /missing/);
send({...flapiSnapshots[0], MessageType:"verify", Revision:99, Checksum:"stale"});
send({...flapiSnapshots[0], MessageType:"verify"});
assert.ok(!eventSource.closed);
eventSource.onerror();
eventSource.onopen();
eventSource.heartbeat({lastEventId:"abc:3"});
assert.match(status(), /Missing.*Frozen/);
""",
        setup=setup_grid(pd.DataFrame({"id": [1]})),
    )


def test_repeated_reconnects_do_not_extend_grace():
    run_client(
        """
eventSource.onerror();
clock=2000;
eventSource.onopen();
eventSource.onerror();
clock=3000;
watchdog();
assert.ok(eventSource.closed);
""",
        on_disconnect="freeze",
        reconnect_grace=3,
    )


def test_reload_rearms_only_after_continuous_delivery():
    run_client(
        """
storage.set("flapi.reload:/test", "1");
const beat = () => eventSource.heartbeat({lastEventId:"abc:0"});
for (clock=0; clock<60000; clock+=1000) beat();
assert.equal(storage.size,1);
beat();
assert.equal(storage.size,0);
eventSource.onerror();
assert.equal(reloads,1);
""",
        on_disconnect="reload",
    )


def test_verified_update_error_is_strict_without_grace():
    run_client(
        """
send({MessageType:"div", DivId:"missing"});
assert.ok(eventSource.closed);
assert.match(status(),/Data out of sync/);
""",
        setup=setup_grid(pd.DataFrame({"id": [1]})),
    )


def test_throttled_plot_replay_stays_ordered():
    # Simulate eleven minutes with timers deferred while a tab is hidden.
    run_client("""
const tick = n => send({MessageType:"line_plot",PlotName:"plot",
                        Points:[{name:"test",x:clock,y:n}]});
toggleStream();
tick(1); tick(2);
toggleStream();
for (let i=3; i<=1322; i++) {
    clock+=500;
    tick(i);
    if (clock % 60000 === 0) watchdog();
}
assert.ok(!eventSource.closed);
flush();
tick(1323);
assert.deepEqual(seen,Array.from({length:1323},(_,i)=>i+1));
assert.equal(status(),"Live");
""")


def test_verified_zero_grace_and_future_checkpoint():
    setup = setup_grid(pd.DataFrame({"id": [1]}))
    run_client(
        "eventSource.onerror();assert.ok(eventSource.closed);",
        setup=setup,
        reconnect_grace=0,
    )
    run_client(
        """
send({...flapiSnapshots[0], MessageType:"verify", Revision:101});
assert.match(status(), /Data out of sync/);
""",
        setup=setup,
    )


def test_pause_finishes_current_batch_and_replays_new_ticks_in_order():
    run_client("""
let finish;
Plotly.extendTraces = (el, data) => new Promise(resolve => {
    finish = () => { seen.push(data.y[0][0]); resolve(); };
});
const tick = n => send({MessageType:"batch", Messages:[
    {MessageType:"tree_grid", GridName:"Tree", UpdateId:"id",
     Rows:[{id:"A", price:n}]},
    {MessageType:"line_plot", PlotName:"plot",
     Points:[{name:"test", x:n, y:n+10}]},
    {MessageType:"div", DivId:"value", Html:n+20}
]});
const settle = () => new Promise(resolve => setImmediate(() => {
    flush();
    resolve();
}));
(async () => {
    tick(1);
    toggleStream();
    tick(2);
    assert.match(status(), /Paused · 1 queued/);
    assert.deepEqual(seen, [1]);
    finish();
    await settle();
    assert.deepEqual(seen, [1,11,21]);
    toggleStream();
    tick(3);
    assert.deepEqual(seen, [1,11,21,2]);
    finish();
    await settle();
    assert.deepEqual(seen, [1,11,21,2,12,22,3]);
    finish();
    await settle();
    assert.deepEqual(seen, [1,11,21,2,12,22,3,13,23]);
    assert.equal(status(), "Live");
})().catch(error => { console.error(error); process.exit(1); });
""")


def test_batch_failure_freezes_verified_view_before_following_messages():
    run_client(
        """
send({MessageType:"batch", Messages:[
    {...flapiSnapshots[0], MessageType:"verify", Checksum:"wrong"},
    {MessageType:"div", DivId:"value", Html:42}
]});
number(43);
setImmediate(() => {
    flush();
    assert.deepEqual(seen, []);
    assert.match(status(), /Data out of sync/);
    assert.ok(eventSource.closed);
});
""",
        setup=setup_grid(pd.DataFrame({"id": [1]})),
    )


def test_five_minutes_of_dashboard_ticks_replay_without_gaps():
    """Simulate two ticks per second and live arrivals during catch-up."""
    run_client(
        """
const tick = n => {
    clock += 500;
    const rows = [{id:1, value:n}];
    send({MessageType:"batch",Messages:[
        {MessageType:"grid",GridName:"Table",UpdateId:"id",Rows:rows,
         Revision:n,RowCount:1,Checksum:frameChecksum(rows,["id","value"],"id")},
        {MessageType:"tree_grid",GridName:"Tree",UpdateId:"id",
         Rows:[{id:"leaf",value:n}]},
        {MessageType:"line_plot",PlotName:"plot",
         Points:[{name:"test",x:n,y:n}]}
    ]});
    watchdog();
};
toggleStream();
for (let n=1; n<=600; n++) tick(n);
assert.match(status(), /600 queued/);
assert.deepEqual(seen, []);
assert.equal(dataTable[0].value, 0);
toggleStream();
for (let n=601; n<=610; n++) tick(n);
(async () => {
    for (let i=0; i<=610; i++) {
        await new Promise(setImmediate);
    }
    assert.equal(timers.size, 0);
    assert.equal(seen.length, 3 * 610);
    for (let i=0; i<610; i++) {
        assert.deepEqual(seen.slice(3*i, 3*i+3), [1, i+1, i+1]);
    }
    assert.equal(dataTable[0].value, 610);
    assert.match(status(), /Live · Table verified at revision 610 /);
    assert.ok(!eventSource.closed);
})().catch(error => { console.error(error); process.exit(1); });
""",
        setup=setup_grid(pd.DataFrame({"id": [1], "value": [0]}), revision=0)
        + """
// Simulate a hidden tab where timer callbacks never run.
window.MessageChannel = class {
    constructor() {
        this.port1 = {close(){}};
        this.port2 = {postMessage:()=>setImmediate(()=>this.port1.onmessage()),close(){}};
    }
};
""",
    )


def test_tree_snapshot_replay_and_selection():
    grid = FrameComponent(
        pd.DataFrame([{"id": "A", "parent": "", "value": 1}]),
        name="Lots",
        treegrid_key="id",
        treegrid_parent="parent",
    )
    setup = """
let rows = [], selected = [], moved = [];
const handlers = {};
const tree = {
    on() {},
    data(key, fn) { if (fn) handlers[key] = fn; return handlers[key]; },
    jqxTreeGrid(op, id) {
        if (op.source) {
            rows = op.source.localdata.map(row=>({...row}));
            moved.push(rows.find(r=>r.id==="lot")?.parent);
        }
        if (op==="getRow") return rows.find(r=>r.id===id);
        if (op==="getSelection") return selected;
        if (op==="clearSelection") selected=[];
        if (op==="expandRow") this.jqxTreeGrid("getRow",id).expanded=true;
        if (op==="selectRow") selected.push(this.jqxTreeGrid("getRow",id));
    }
};
$ = () => tree;
$.jqx = {dataAdapter:function(source){return source;}};
"""
    run_client(
        """
const snapshot = parent => send({MessageType:"tree_grid",Snapshot:true,
    GridName:"Lots",UpdateId:"id",Rows:[
        {id:"A",parent:""},{id:"B",parent:""},
        ...(parent ? [{id:"lot",parent}] : [])
    ]});
snapshot("A");
tree.jqxTreeGrid("expandRow","A");
tree.jqxTreeGrid("selectRow","lot");
toggleStream();
snapshot("B");
assert.equal(selected[0].parent,"A");
toggleStream();flush();
assert.equal(selected[0].parent,"B");
snapshot(null);
snapshot("A");
assert.deepEqual(selected,[]);
assert.deepEqual(moved,[undefined,"A","B",undefined,"A"]);
assert.equal(rows[0].expanded,true);
assert.throws(()=>handlers.flapiSnapshot([{id:"a",parent:"x"}],"id"));
assert.throws(()=>handlers.flapiSnapshot([{id:"a"},{id:"a"}],"id"));
assert.equal(rows.length,3);
assert.throws(()=>handlers.flapiSnapshot([{id:1},{id:2,parent:"1"}],"id"));
handlers.flapiSnapshot([{id:1},{id:2,parent:1}],"id");
assert.equal(rows[1].parent,1);
handlers.flapiSnapshot([],"id");
assert.deepEqual(rows,[]);
delete handlers.flapiSnapshot;
assert.throws(()=>applyMessage({MessageType:"tree_grid",Snapshot:true,
  GridName:"Missing"}),/Unknown tree grid/);
""",
        setup=setup + grid.get_document_ready_js(),
    )


@pytest.mark.parametrize(
    ("libraries", "expected"),
    [
        ("", "jQuery did not load"),
        ("window.jQuery = {};", "jqWidgets did not load"),
        ("window.jQuery = {jqx:{dataAdapter:{}}};", "grid setup failed"),
    ],
)
def test_stream_startup_error(libraries, expected):
    script = _stream_startup('throw Error("grid setup failed");', True)
    js = script.partition("<script>")[2].partition("</script>")[0]
    harness = """
const assert = require("assert").strict;
const window = globalThis;
const elements = {streamStatus:{}, reloadStream:{hidden:true}, pauseStream:{}};
const document = {
    getElementById: id => elements[id],
    addEventListener: (name, fn) => fn()
};
let reloaded = false;
const location = {reload: () => {reloaded = true;}};
"""
    checks = """
assert.equal(elements.streamStatus.textContent, "Could not start live updates: " + expected);
assert.equal(elements.pauseStream.disabled, true);
assert.equal(elements.reloadStream.hidden, false);
elements.reloadStream.onclick();
assert.ok(reloaded);
"""
    subprocess.run(
        [
            "node",
            "-e",
            harness
            + libraries
            + js
            + "const expected = "
            + json.dumps(expected)
            + ";"
            + checks,
        ],
        check=True,
    )


def test_snapshot_recovery_and_pause():
    run_client(
        """
const book = (id, ...rows) => send({MessageType:"grid", GridName:"Table",
    UpdateId:"id", Rows:rows.map(id => ({id}))}, id);
const original = dataTable;
book("abc:1", 1, 2);
toggleStream();
book("abc:4", 2);
eventSource.onerror();
eventSource.heartbeat({lastEventId:"new:0"});
assert.match(status(), /Waiting for snapshot/);
book("new:1", 3);
book("new:1", 3);
assert.deepEqual(seen, [1]);
toggleStream();
flush();
assert.equal(original, dataTable);
assert.deepEqual(dataTable, [{id:3}]);
assert.deepEqual(seen, [1,2,3]);
book("new:2");
assert.deepEqual(dataTable, []);
assert.ok(!eventSource.closed);
""",
        snapshot_feed=True,
        modes=EventStreamTypes.GRID,
    )


@pytest.mark.parametrize("snapshot", [False, True])
def test_server_paged_grid_rejects_stream_updates(snapshot):
    run_client(
        """
elements.gridTable = {flapiPaged:true};
dataTable.push({id:1});
send({MessageType:"grid", GridName:"Table", UpdateId:"id", Rows:[{id:2}]});
assert.deepEqual(dataTable, [{id:1}]);
assert.match(status(), /Updates may be missing/);
number(3);
assert.deepEqual(seen, [3]);
""",
        snapshot_feed=snapshot,
        modes=EventStreamTypes.GRID | EventStreamTypes.DIV,
    )


@pytest.mark.parametrize("depth", [0, 1, 2, 99])
def test_tree_expansion_depth(depth):
    grid = FrameComponent(
        pd.DataFrame([{"id": "A", "parent": ""}]),
        name="Branches",
        treegrid_key="id",
        treegrid_parent="parent",
        treegrid_expand=depth,
    )
    setup = """
const expanded = [];
const tree = {
    on() {}, data() {},
    jqxTreeGrid(op, id) {
        if (op === "getRows") return [
            {id:"A", records:[{id:"B", records:[{id:"C"}]}]},
            {id:"D", records:[{id:"E"}]}
        ];
        if (op === "expandRow") expanded.push(id);
    }
};
$ = () => tree;
$.jqx = {dataAdapter:function(source){return source;}};
"""
    expected = ["A", "D", "B"][: min(depth * 2, 3)]
    run_client(
        f"assert.deepEqual(expanded, {json.dumps(expected)});",
        setup=setup + grid.get_document_ready_js(),
    )
