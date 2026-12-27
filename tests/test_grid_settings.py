"""Preferences are opt-in, named and independent of the grid's data."""

import shutil
import subprocess
from pathlib import Path

import pandas as pd
import pytest

from ionbus_flapi import FrameComponent


def grid(**options):
    return FrameComponent(pd.DataFrame({"Symbol": ["ABC"]}), **options)


def test_unnamed_grid_still_works_without_settings():
    assert "gridSettings(" not in grid().get_document_ready_js()


@pytest.mark.parametrize("name", ["", " ", None, 1])
def test_saved_settings_require_explicit_name(name):
    with pytest.raises(ValueError, match="grid name"):
        grid(name=name, save_settings=True, settings_key="custom")


def test_selective_settings_and_key():
    script = grid(
        name="Positions",
        save_settings=["sorting", "column_widths"],
        settings_key="portfolio",
    ).get_document_ready_js()
    assert '"enabled": ["sorting", "column_widths"]' in script
    assert '"key": "portfolio"' in script
    for options in [
        {"save_settings": ["invalid"]},
        {"save_settings": []},
        {"save_settings": True, "settings_key": " "},
        {"save_settings": True, "is_treegrid": True},
    ]:
        with pytest.raises(ValueError):
            grid(name="Positions", **options)


@pytest.mark.skipif(not shutil.which("node"), reason="Requires Node.js")
def test_restore_changed_schema_selective_reset_and_storage_failure():
    source = Path(__file__).resolve().parents[1] / "grid_settings.js"
    checks = """
const assert = require("node:assert/strict");
const window = {addEventListener() {}};
const location = {pathname:"/Demo/Report"};
const store = new Map();
const localStorage = {
    getItem:key => store.get(key), setItem:(key,value) => store.set(key,value),
    removeItem:key => store.delete(key)
};
const document = {createElement:tag => ({
    tag,style:{},children:[],append(...els){this.children.push(...els)}
})};
const key = "ionbus_flapi:/Demo/Report:Positions";
const columns = ["Price","New","Symbol"];
const enabled = ["column_order","column_widths","sorting"];
const options = {name:"Positions",columns,enabled};
let bar, save, sorting;
const fields = {};
const order = [...columns];
for (const field of columns) fields[field] = {width:80};
const $ = () => ({
    0:{before(el){bar=el}}, on(events,fn){save=fn},trigger(){},
    jqxGrid(method,field,prop,value){
        switch(method) {
            case "columnsreorder": case "sortable": return true;
            case "getcolumn": return fields[field];
            case "getcolumnindex": return order.indexOf(field);
            case "getsortinformation": return sorting || {};
            case "removesort": sorting=null; return;
            case "sortby":
                sorting={sortcolumn:field,sortdirection:{ascending:prop==="asc"}};
                return;
            case "setcolumnproperty": fields[field][prop]=value;return;
            case "setcolumnindex":
                order.splice(order.indexOf(field),1);order.splice(prop,0,field);return;
            default: throw Error(method);
        }
    }
});
store.set(key,JSON.stringify({
    column_widths:[["Old",100],["Symbol",155]],
    column_order:["Symbol","Old","Price"],sorting:["Old","asc"],
    filters:[{field:"Symbol",rules:[]}],column_visibility:[["New",false]]
}));
gridSettings(options);
assert.deepEqual(order,["Symbol","New","Price"]);
assert.equal(fields.Symbol.width,155);
assert.equal(fields.New.width,80);
assert.ok(!sorting);
fields.Price.width=105;
save();
assert.deepEqual(Object.keys(JSON.parse(store.get(key))).sort(),[...enabled,"version"].sort());
bar.children[0].onclick();
assert.deepEqual(order,columns);
assert.equal(fields.Price.width,80);
assert.equal(store.has(key),false);
gridSettings({...options,key:"portfolio"});
fields.New.width=150;
save();
assert.ok(store.has("ionbus_flapi:custom:portfolio"));
assert.ok(!store.has(key));
store.set(key,"not JSON");
gridSettings(options);
assert.match(bar.children[1].textContent,/could not be restored/);
assert.ok(!store.has(key));
store.set(key,JSON.stringify({version:999,column_order:["Symbol","New","Price"]}));
gridSettings(options);
assert.ok(!store.has(key));
assert.ok(store.has("ionbus_flapi:custom:portfolio"));
for (const bad of [{sorting:"broken"}, {page_size:-1},
                   {column_visibility:[["Price","no"]]}, {filters:[null]}]) {
    store.set(key,JSON.stringify(bad));
    gridSettings(options);
    assert.ok(!store.has(key));
}
assert.deepEqual(order,columns);
for (const custom of [null,"watchlist"]) {
    fields.Price.width=80;
    gridSettings({...options,owner:"bob",key:custom});
    fields.Price.width=232;
    save();
    fields.Price.width=80;
    gridSettings({...options,owner:"george",key:custom});
    assert.equal(fields.Price.width,80);
    fields.Price.width=192;
    save();
    fields.Price.width=80;
    gridSettings({...options,owner:"bob",key:custom});
    assert.equal(fields.Price.width,232);
    bar.children[0].onclick();
    gridSettings({...options,owner:"george",key:custom});
    assert.equal(fields.Price.width,192);
}
gridSettings(options);
localStorage.getItem=localStorage.setItem=()=>{throw Error("blocked")};
gridSettings(options);
fields.New.width=201;
save();
assert.match(bar.children[1].textContent,/storage unavailable/);
"""
    subprocess.run(
        ["node", "-"],
        input=source.read_text(encoding="utf-8") + checks,
        text=True,
        check=True,
    )
