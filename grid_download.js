// Only the data already bound to this local grid is available here.
function gridDownloads(options, workbook) {
    const grid = $("#grid" + options.name);
    const jqx = (...args) => grid.jqxGrid(...args);
    const bar = document.createElement("div");
    bar.className = "grid-downloads";
    bar.style.cssText = "display:flex;flex-wrap:wrap;align-items:center;gap:.6em;margin:.7em 0";
    const editor = grid[0].previousElementSibling;
    (editor?.classList.contains("flapi-edits") ? editor : grid[0]).before(bar);

    function choice(title, keys, labels, preferred) {
        if (keys.length === 1) {
            const label = document.createElement("span");
            label.textContent = labels[keys[0]];
            bar.append(label);
            return () => keys[0];
        }
        const select = document.createElement("select");
        select.setAttribute("aria-label", title);
        for (const key of keys) select.add(new Option(labels[key], key));
        if (keys.includes(preferred)) select.value = preferred;
        select.onchange = refresh;
        bar.append(select);
        return () => select.value;
    }
    const scope = choice("Download scope", options.scopes, {
        current: "Current view", filtered: "Filtered data", all: "All data"
    }, "current");
    const format = choice("Download format", options.formats, {
        csv: "CSV", xlsx: "Excel (.xlsx)"
    });
    const button = document.createElement("button");
    button.type = "button";
    button.textContent = "Download";
    const status = document.createElement("output");
    bar.append(button, status);

    function selection() {
        const mode = scope();
        const rows = jqx(mode === "all" ? "getboundrows" : "getrows");
        const columns = options.columns.map(name => jqx("getcolumn", name))
            .filter(col => col && (mode !== "current" || !col.hidden))
            .sort((a, b) => jqx("getcolumnindex", a.datafield) - jqx("getcolumnindex", b.datafield));
        return {rows, columns};
    }

    function refresh() {
        const {rows, columns} = selection();
        const hidden = columns.some(col => col.hidden);
        button.disabled = !columns.length;
        status.textContent = columns.length ?
            rows.length.toLocaleString() + (rows.length === 1 ? " row" : " rows") +
            (hidden ? " · Includes hidden columns" : "") +
            (grid[0].flapiDirty ? " · Unsaved edits may be included" : "") :
            "No exportable columns";
    }

    function csvCell(value) {
        if (value == null) return "";
        if (typeof value === "number") return String(value);
        let text = String(value);
        // Quote delimiters separately from guarding spreadsheet formulas.
        if (/^[\s\u0000-\u001f]*[=+@\-＝＋－＠]|^[\t\r\n]/u.test(text)) text = "'" + text;
        return '"' + text.replaceAll('"', '""') + '"';
    }

    button.onclick = () => {
        try {
            const {rows, columns} = selection();
            const fields = columns.map(c => c.datafield);
            const values = [columns.map(c => c.text)];
            for (const row of rows) {
                values.push(fields.map(key => {
                    const value = row[key];
                    return value instanceof Date ? value.toISOString() : value;
                }));
            }
            const ext = format();
            const file = ext === "xlsx"
                ? workbook(values, fields.map(key => options.dates[key]))
                : new Blob(["\uFEFF", values.map(row => row.map(csvCell).join(",")).join("\r\n")],
                           {type: "text/csv;charset=utf-8"});
            const link = document.createElement("a");
            link.download = options.name + "-" + scope() + "." + ext;
            link.href = URL.createObjectURL(file);
            document.body.append(link);
            link.click();
            link.remove();
            setTimeout(() => URL.revokeObjectURL(link.href), 30000);
            refresh();
        } catch (error) {
            status.textContent = error instanceof RangeError
                ? "Export too large for this browser. Filter the rows and try again."
                : "Download failed. " + error.message;
        }
    };
    grid.on("filter sort columnreordered columnhidden columnshown flapiVisibility flapiDrafts bindingcomplete", refresh);
    refresh();
}
