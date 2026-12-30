// node tests/snapshot_reconnect.cjs http://127.0.0.1:5080/Example_Flapi/
// Cut off two real SSE responses and let the native EventSource reconnect.
// On the third request omit Last-Event-ID upstream to simulate expired state.
const assert = require("node:assert/strict");
const http = require("node:http");
const {webkit, chromium} = require("playwright");
const base = new URL(process.argv[2]);
assert.equal(base.hostname, "127.0.0.1");

async function check(engine) {
    const requests = [];
    const browser = await engine.launch();
    const proxy = http.createServer((req, res) => {
        const n = requests.push(req.headers["last-event-id"]);
        const headers = {};
        if (n === 2 && requests[1]) headers["Last-Event-ID"] = requests[1];
        const upstream = http.get(base.origin + req.url, {headers}, stream => {
            res.writeHead(200, {
                "Content-Type": "text/event-stream",
                "Access-Control-Allow-Origin": base.origin,
            });
            if (n >= 3) return stream.pipe(res);
            let data = "";
            stream.setEncoding("utf8");
            stream.on("data", chunk => {
                data += chunk;
                if (!data.includes("\n\n")) return;
                res.end("retry: 200\n" + data.split("\n\n")[0] + "\n\n");
                stream.destroy();
            });
        });
        upstream.on("error", () => res.destroy());
        res.on("close", () => upstream.destroy());
    });
    try {
        await new Promise(resolve => proxy.listen(0, "127.0.0.1", resolve));
        const page = await browser.newPage();
        await page.addInitScript(port => {
            window.ids = [];
            window.EventSource = class extends EventSource {
                constructor(url) {
                    const target = new URL(url, location.href);
                    target.port = port;
                    super(target.href);
                    this.addEventListener("message", event => ids.push(event.lastEventId));
                }
            };
        }, proxy.address().port);
        await page.goto(new URL("LiveData/l2_book", base).href);
        await page.waitForFunction(() => ids.length >= 4, null, {timeout: 15000});
        const ids = await page.evaluate(() => window.ids);
        assert.deepEqual(requests.slice(1, 3), ids.slice(0, 2));
        const generations = ids.map(id => id.split(":")[0]);
        assert.equal(generations[0], generations[1]);
        assert.notEqual(generations[1], generations[2]);
        assert.ok(await page.evaluate(() =>
            document.getElementById("streamStatus").textContent.startsWith("Live") &&
            $("#gridL2Book").jqxGrid("getrows").length > 0));
        console.log(engine.name(), "resume and restart OK");
    } finally {
        await browser.close();
        proxy.close();
        proxy.closeAllConnections();
    }
}
(async () => {
    for (const engine of [webkit, chromium]) await check(engine);
})().catch(error => {console.error(error); process.exitCode = 1;});
