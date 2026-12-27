// Run with node tests/shared_editor.js from the package root.
const assert = require("node:assert/strict");
const editor = require("node:vm").runInThisContext(
    require("node:fs").readFileSync("grid_shared.js", "utf8") + "\nsharedEditor"
);
global.crypto ??= require("node:crypto").webcrypto;
global.window = {addEventListener(){}};
global.document = {createElement() {
    return {children: [], append(...args){ this.children.push(...args); },
        prepend(x){ this.children.unshift(x); }, replaceChildren(){ this.children = []; }};
}};
const controls = {output: {}, ".grid-save": {}, ".grid-cancel": {}};
const events = {};
let activity, feedback, instance;
const grid = {
    0: {previousElementSibling: {querySelector: k => controls[k]},
        after(a,b){ feedback = a; activity = b; }},
    on(k,fn){ events[k] = args => fn({args}); },
    jqxGrid(method,i){ if(method === "getrowdata") return instance.view[i]; }
};
const rows = [{id:"A", qty:100}];
const tick = () => new Promise(resolve => setTimeout(resolve,5));
const cell = {rowindex:0, datafield:"qty"};
const change = (revision,old,value,actor) => ({
    id:"A", field:"qty", old, new:value, revision, actor
});
function receive(c) {
    rows[0].qty = c.new;
    instance.receive({Rows:[rows[0]], Revision:c.revision, Change:c});
}
async function run() {
    instance = editor(grid, rows, {name:"test", history:[], revision:0,
        key:"id", columns:["qty"], timeout:1000});
    instance.bind();
    events.cellbeginedit(cell);
    const bob = change(1,100,150,"bob");
    receive(bob);
    events.cellendedit(cell);
    events.cellvaluechanged({...cell,newvalue:200.1});
    await tick();
    assert.equal(rows[0].qty,150);
    assert.equal(instance.view[0].qty,200.1);
    global.fetch = async (_,options) => {
        const req = JSON.parse(options.body);
        assert.equal(req.revision,0);
        assert.equal(req.old,100);
        return {ok:true,json:()=>({ok:false,conflict:bob})};
    };
    await controls[".grid-save"].onclick();
    const retry = feedback.children[0].children.find(b=>b.textContent==="Retry");
    const george = change(2,150,200,"george");
    global.fetch = async (_,options) => {
        assert.equal(JSON.parse(options.body).revision,1);
        return {ok:true,json:()=>({ok:true,change:george})};
    };
    retry.onclick();
    await tick();
    assert.equal(instance.canEdit(),false);
    receive(george);
    await tick();
    assert.equal(instance.view[0].qty,200);
    assert.equal(activity.children.length,2);
    events.cellvaluechanged({...cell,newvalue:250});
    global.fetch = async () => {
        const next = change(3,200,250,"george");
        receive(next);
        return {ok:true,json:()=>({ok:true,change:next})};
    };
    await controls[".grid-save"].onclick();
    await tick();
    assert.equal(activity.children.length,3);
    assert.equal(feedback.children.length,0);
    events.cellvaluechanged({...cell,newvalue:300});
    rows.unshift({id:"B",qty:20});
    instance.receive({Revision:4, Rows:[rows[0]]});
    await tick();
    assert.deepEqual(instance.view.map(r=>r.qty),[20,300]);
    rows.pop();
    instance.receive({Revision:5,Rows:[{id:"A",IsEmpty:"DELETE"}]});
    await tick();
    assert.equal(controls[".grid-save"].disabled,true);
    controls[".grid-cancel"].onclick();
    await tick();
    assert.deepEqual(instance.view,rows);
    const otherCell = {...cell, datafield:"qty"};
    events.cellvaluechanged({...otherCell,newvalue:35.2});
    let tx;
    global.fetch = async (_,options) => {
        tx = JSON.parse(options.body).transaction_id;
        throw new Error("timeout");
    };
    await controls[".grid-save"].onclick();
    assert.match(tx, /^[a-f0-9]{32}$/);
    const notify = (revision, transaction_id) => receive({
        ...change(revision,20,35,"george"),id:"B",transaction_id
    });
    notify(6,"another-tab");
    assert.equal(feedback.children.length,1);
    notify(7,tx);
    await tick();
    assert.equal(feedback.children.length,0);
    assert.equal(instance.view[0].qty,35);
    events.cellvaluechanged({...cell,newvalue:99});
    await controls[".grid-save"].onclick();
    events.cellvaluechanged({...cell,newvalue:101});
    notify(8,tx);
    await tick();
    assert.equal(instance.view[0].qty,101);
    controls[".grid-cancel"].onclick();
    events.cellvaluechanged({...cell,newvalue:120});
    global.fetch = async (_,options) => {
        const id = JSON.parse(options.body).transaction_id;
        assert.notEqual(id,tx);
        notify(9,id);
        throw new Error("late timeout");
    };
    await controls[".grid-save"].onclick();
    assert.equal(feedback.children.length,0);
    instance.freeze();
    assert.equal(instance.canEdit(),false);
}
run().catch(e=>{ console.error(e);process.exitCode=1; });
