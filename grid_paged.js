function pagedGrid(name, endpoint, limit) {
    const controls = document.getElementById("pager" + name);
    const [previous, next, retry] = controls.querySelectorAll("button");
    const status = controls.querySelector("output");
    const exports = controls.querySelectorAll("a[data-export]");
    const grid = $("#grid" + name);
    let current = 0;
    let generation = 0;

    async function load(offset) {
        const request = ++generation;
        previous.disabled = next.disabled = true;
        retry.hidden = true;
        status.textContent = "Loading…";
        for (const link of exports) link.removeAttribute("href");
        const query = new URLSearchParams();
        for (const field of controls.querySelectorAll("select")) {
            query.set(field.name, field.value);
        }
        const page = new URLSearchParams(query);
        page.set("limit", limit);
        page.set("offset", offset);
        try {
            const response = await fetch(endpoint + "?" + page, {
                cache: "no-store", signal: AbortSignal.timeout(15000)
            });
            if (!response.ok) throw Error("Page request returned HTTP " + response.status);
            const {rows, total} = await response.json();
            if (request !== generation) return;
            if (!Array.isArray(rows) || !Number.isSafeInteger(total) ||
                total < 0 || rows.length !== Math.min(limit, Math.max(0, total-offset))) {
                throw Error("Invalid page: offset=" + offset + ", limit=" + limit +
                    ", total=" + total + ", received=" + rows?.length);
            }
            if (offset && offset >= total) return load(0);
            current = offset;
            grid.jqxGrid("clearselection");
            window["data"+name].splice(0, limit, ...rows);
            grid.jqxGrid("updatebounddata", "data");
            previous.disabled = !offset;
            next.disabled = offset + rows.length >= total;
            status.textContent = total ?
                (offset + 1) + "–" + (offset + rows.length) + " of " + total :
                "0 matches";
            for (const link of exports) link.href = link.dataset.export + "?" + query;
        } catch (error) {
            if (request !== generation) return;
            console.error("Could not load " + name, error);
            status.textContent = "Could not load page. Display unchanged.";
            retry.hidden = false;
            retry.onclick = () => load(offset);
        }
    }
    controls.onchange = () => load(0);
    previous.onclick = () => load(current - limit);
    next.onclick = () => load(current + limit);
    load(0);
}
