"""Execute the generated stream client with deterministic timers."""

import shutil
import subprocess

import pytest

from ionbus_flapi.event_stream import EventStreamManager, EventStreamTypes


@pytest.mark.skipif(not shutil.which("node"), reason="Requires Node.js")
def test_pause_replays_mixed_updates_in_order():
    manager = EventStreamManager("test", modes=sum(EventStreamTypes))
    harness = """
const assert = require("assert").strict;
const window = globalThis;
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
class EventSource {}
const elements = {
    pauseStream: {}, streamStatus: {},
    value: {set innerHTML(v) {seen.push(v);}},
    plot: {data: [{name: "test", x: []}]},
};
const document = {getElementById: id => elements[id]};
const Plotly = {
    extendTraces(el, data) { seen.push((data.y || data.close)[0][0]); }
};
window.dataTable = [];
const $ = () => ({
    jqxGrid() { seen.push(dataTable[0]?.id || "deleted"); },
    jqxTreeGrid(method, key, field, value) {
        if (method === "getRow") return {};
        seen.push(value);
    }
});
"""
    checks = """
function send(msg) { eventSource.onmessage({data: JSON.stringify(msg)}); }
const number = n => send({MessageType:"div", DivId:"value", Html:n});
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
assert.equal(elements.streamStatus.textContent, "");
assert.equal(elements.pauseStream.textContent, "Pause");
toggleStream();
for (let i = 0; i < 3000; i++) number(i);
toggleStream();
flush();
assert.deepEqual(seen.slice(11), Array.from({length:3000}, (_, i) => i));
"""
    subprocess.run(
        ["node", "-"],
        input=harness + manager.javascript("/stream") + checks,
        text=True,
        check=True,
    )
