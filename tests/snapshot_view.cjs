// node tests/snapshot_view.cjs http://127.0.0.1:5080/Example_Flapi/
// Exercise the generated snapshot client with deterministic local updates.
const assert = require("node:assert/strict");
const {chromium, webkit} = require("playwright");
const url = new URL("LiveData/l2_book", process.argv[2]).href;

async function check(browser, mode) {
    const page = await browser.newPage();
    try {
        await page.addInitScript(() => {
            window.EventSource = class extends EventTarget {
                constructor() { super(); window.feed = this; }
                close() {}
            };
        });
        await page.goto(url);
        await page.evaluate(mode => {
            document.body.insertAdjacentHTML("afterbegin", '<div id="gridTest"></div>');
            window.dataTest = [];
            const grid = window.grid = (...args) => $("#gridTest").jqxGrid(...args);
            grid({
                source: new $.jqx.dataAdapter({
                    localdata: dataTest, datatype: "json",
                    datafields: [{name:"id", type:"number"}, {name:"grp", type:"string"}]
                }),
                width: 500, height: 250, sortable: true, filterable: true,
                pageable: true, pagesize: 25, pagesizeoptions: [10,25,50],
                selectionmode: mode,
                columns: [{text:"ID",datafield:"id"}, {text:"Group",datafield:"grp"}]
            });
            let seq = 0;
            window.replace = (size, reverse, remove) => {
                const rows = Array.from({length:size}, (_,id) =>
                    ({id, grp:id%2 ? "odd" : "even"})).filter(row => row.id !== remove);
                if (reverse) rows.reverse();
                feed.onmessage({lastEventId:"view:" + ++seq, data:JSON.stringify({
                    MessageType:"grid", GridName:"Test", UpdateId:"id", Rows:rows
                })});
            };
            window.view = () => {
                const indexes = mode === "singlecell" ?
                    grid("getselectedcells").map(c => c.rowindex) : grid("getselectedrowindexes");
                return {
                    page:grid("getpaginginformation").pagenum,
                    top:grid("scrollposition").top,
                    filters:grid("getfilterinformation").length,
                    sort:grid("getsortinformation").sortcolumn,
                    first:grid("getdisplayrows")[0]?.id,
                    count:grid("getrows").length,
                    ids:indexes.map(i => grid("getrowdata", i).id)
                };
            };
            replace(200);
            const group = new $.jqx.filter();
            group.addfilter(1, group.createfilter("stringfilter","odd","equal"));
            grid("addfilter","grp",group);
            grid("applyfilters");
            grid("sortby","id","desc");
            if (mode === "singlecell") grid("selectcell",139,"grp");
            else grid("selectrow",139);
        }, mode);
        const settle = () => page.evaluate(() => new Promise(resolve =>
            requestAnimationFrame(() => requestAnimationFrame(() => resolve()))));
        await settle();
        await page.evaluate(() => grid("gotopage",1));
        await settle();
        await page.evaluate(() => grid("scrolloffset",100,0));
        await settle();
        const before = await page.evaluate(() => view());
        assert.deepEqual(before, {page:1,top:100,filters:1,sort:"id",first:199,count:100,ids:[139]});
        for (const [size,reverse,remove] of [[202,true],[204,false],[204,true,139]]) {
            await page.evaluate(args => replace(...args), [size,reverse,remove]);
            await settle();
            assert.deepEqual(await page.evaluate(() => view()), {
                ...before, first:size-1, count:size/2-(remove ? 1 : 0), ids:remove ? [] : [139]
            });
        }
        await page.evaluate(() => replace(8));
        await settle();
        assert.equal(await page.evaluate(() => view().page), 0);
        await page.evaluate(() => replace(0));
        await settle();
        assert.equal(await page.evaluate(() => view().count), 0);
        assert.doesNotMatch(await page.locator("#streamStatus").innerText(), /missing|Frozen/);
        console.log(browser.browserType().name(), mode, "OK");
    } finally { await page.close(); }
}

(async () => {
    for (const engine of [webkit, chromium]) {
        const browser = await engine.launch();
        try {
            for (const mode of ["singlerow", "singlecell"]) await check(browser, mode);
        } finally { await browser.close(); }
    }
})().catch(error => { console.error(error); process.exitCode = 1; });
