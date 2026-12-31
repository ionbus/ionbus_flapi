// With Playwright + its browsers installed, run against a local example server:
// node tests/grid_startup.cjs http://127.0.0.1:5080/Example_Flapi/
const assert = require("node:assert/strict");
const {chromium, webkit} = require("playwright");
const base = process.argv[2];
const cases = [
    ["LiveData/l2_book", "L2Book", "visible"],
    ["LiveData/l2_book", "L2Book", "zero-height"],
    ["LiveData/l2_book", "L2Book", "hidden"],
    ["LiveData/l2_book", "L2Book", "zero-width"],
    ["LiveData/live_tree", "Holdings", "hidden"],
    ["LiveData/dynamic_tree", "Transfers", "visible"],
    ["Grids/SavedSettings", "OrderPreferences", "hidden"],
    ["Grids/EditPositions", "Positions", "hidden"],
    ["Grids/PagedOrders", "PagedOrders", "hidden"],
];

// Exercise the real widget synchronously so the live feed cannot race the test.
async function checkSnapshots(page) {
    const result = await page.evaluate(() => {
        const grid = $("#gridTransfers");
        const tree = (...args) => grid.jqxTreeGrid(...args);
        const snapshot = parent => grid.data("flapiSnapshot")([
            {id:"Growth", parent:"", Holding:"Growth"},
            {id:"Income", parent:"", Holding:"Income"},
            {id:"IBM", parent:"Growth", Holding:"IBM"},
            {id:"MSFT", parent:"Income", Holding:"MSFT"},
            ...(parent ? [{id:"Lot42", parent, Holding:"Lot 42"}] : [])
        ], "id");
        snapshot("Growth");
        tree("collapseRow", "Income");
        snapshot("Growth");
        const expanded = ["Growth", "Income"].map(id => !!tree("getRow", id).expanded);
        tree("expandRow", "Income");
        tree("selectRow", "Lot42");
        snapshot("Income");
        const moved = tree("getSelection").map(row => [row.id, row.parent]);
        snapshot(null);
        return [expanded, moved, tree("getSelection").length];
    });
    assert.deepEqual(result, [[true, false], [["Lot42", "Income"]], 0]);
}

async function check(browser, [path, name, layout]) {
    const page = await browser.newPage();
    const errors = [];
    page.on("pageerror", error => errors.push(error.message));
    page.setDefaultTimeout(8000);
    try {
        await page.addInitScript(({name, layout}) => {
            window.events = [];
            const NativeSource = window.EventSource;
            window.EventSource = class extends NativeSource {
                constructor(...args) {
                    events.push("connect");
                    super(...args);
                }
            };
            document.addEventListener("DOMContentLoaded", () => {
                const host = document.getElementById("grid" + name);
                const parent = document.createElement("div");
                const editor = host.previousElementSibling;
                host.before(parent);
                if (name === "Positions") parent.append(editor);
                if (name === "OrderPreferences") {
                    localStorage.setItem("ionbus_flapi:" + location.pathname + ":" + name,
                        JSON.stringify({page_size: 25}));
                }
                parent.append(host);
                if (layout === "hidden") parent.hidden = true;
                if (layout === "zero-width") parent.style.width = "0";
                if (layout === "zero-height") {
                    host.style.cssText += ";height:0!important;border:0!important;padding:0!important";
                }
                window.hideGrid = () => {parent.hidden = true;};
                window.reveal = () => {
                    parent.hidden = false;
                    parent.style.width = "800px";
                };
                const widget = ["Holdings", "Transfers"].includes(name) ? "jqxTreeGrid" : "jqxGrid";
                const original = $.fn[widget];
                $.fn[widget] = function(options, ...args) {
                    if (this[0] !== host || !options?.columns) {
                        return original.call(this, options, ...args);
                    }
                    events.push("construct");
                    window.initial = [host.offsetWidth, host.offsetHeight,
                        options.autowidth, window["data" + name].length];
                    const result = original.call(this, options, ...args);
                    events.push("initialized");
                    return result;
                };
            }, {once: true});
        }, {name, layout});
        await page.goto(new URL(path, base).href);
        const live = path.startsWith("LiveData/");
        if (layout === "hidden" || layout === "zero-width") {
            // Allow both DOMContentLoaded and jQuery's delayed ready to run.
            await page.evaluate(() => new Promise(resolve => $(() => resolve())));
            if (name === "L2Book" && layout === "hidden") {
                // Exceed the time it takes to fill a pre-opened L2 queue.
                await page.waitForTimeout(6500);
            }
            assert.deepEqual(await page.evaluate(() => events), []);
            await page.evaluate(() => reveal());
        }
        await page.waitForFunction(() => events.includes("initialized"));
        const [width, height, auto, rows] = await page.evaluate(() => initial);
        assert.ok(width > 0 && height > 0);
        if (name === "L2Book") {
            assert.equal(auto, true);
            assert.equal(rows, 0);
            await page.waitForFunction(() =>
                dataL2Book.length && $("#gridL2Book").jqxGrid("getrows").length);
        } else if (live) {
            assert.ok(await page.evaluate(name => ["Growth", "Income"].every(
                id => $("#grid" + name).jqxTreeGrid("getRow", id).expanded
            ), name));
            if (name === "Transfers") await checkSnapshots(page);
        } else if (name === "Positions") {
            await page.evaluate(() =>
                $("#gridPositions").jqxGrid("setcellvalue", 0, "Quantity", 4321));
            await page.waitForFunction(() => !document.querySelector(".grid-save").disabled);
        } else if (name === "OrderPreferences") {
            await page.waitForFunction(() =>
                $("#gridOrderPreferences").jqxGrid("pagesize") === 25);
        } else {
            await page.waitForFunction(() => dataPagedOrders.length > 0);
        }
        if (live) await page.waitForFunction(() =>
            document.getElementById("streamStatus").textContent.startsWith("Live"));
        await page.evaluate(async () => {
            const frame = () => new Promise(resolve => requestAnimationFrame(resolve));
            hideGrid();
            await frame();
            await frame();
            reveal();
            await frame();
            await frame();
        });
        assert.deepEqual(await page.evaluate(() => events),
            live ? ["construct", "initialized", "connect"] : ["construct", "initialized"]);
        assert.deepEqual(errors, []);
        console.log(browser.browserType().name(), path, layout, "OK");
    } catch (error) {
        console.error(path, layout, errors, await page.evaluate(() =>
            [window.events, document.getElementById("streamStatus")?.textContent]));
        throw error;
    } finally {
        await page.close();
    }
}

(async () => {
    for (const engine of [webkit, chromium]) {
        const browser = await engine.launch();
        try {
            for (const test of cases) await check(browser, test);
        } finally {
            await browser.close();
        }
    }
})().catch(error => { console.error(error); process.exitCode = 1; });
