// One instance per grid. Keep the saved rows separate from jqxGrid's
// mutable data and use stable IDs even for filtered-out rows.
function gridEditor(grid, rows, options) {
    const {key, mode, endpoint, columns} = options;
    const immediate = mode === "immediate";
    const controls = grid[0].previousElementSibling;
    const status = controls.querySelector("output");
    const save = controls.querySelector(".grid-save");
    const cancel = controls.querySelector(".grid-cancel");
    const saved = new Map(rows.map(row => [row[key], {...row}]));
    const changes = new Map();
    const errors = new Map();
    const cell = (id, field) => JSON.stringify([id, field]);
    let saving = false;
    let restoring = false;

    function syncButtons() {
        const dirty = changes.size > 0;
        if (grid[0].flapiDirty !== dirty) {
            grid[0].flapiDirty = dirty;
            grid.trigger("flapiDrafts");
        }
        if (save) save.disabled = cancel.disabled = saving || !changes.size;
    }

    function show(text, failed = false) {
        status.textContent = text;
        status.style.fontWeight = failed ? "bold" : "";
        syncButtons();
    }

    function cellClass(row, field) {
        if (!row) return;
        const token = cell(row[key], field);
        if (errors.has(token)) return "flapi-invalid";
        if (changes.has(token)) return "flapi-pending";
    }

    function restore() {
        restoring = true;
        try {
            let index = 0;
            for (const row of saved.values()) rows[index++] = {...row};
            changes.clear();
            errors.clear();
            grid.jqxGrid("updatebounddata", "cells");
        } finally {
            restoring = false;
        }
    }

    function payload() {
        const edits = Array.from(changes.values());
        const request = {mode, key, changes: edits};
        if (!immediate) {
            const selected = new Map();
            if (mode === "all_rows") {
                for (const [id, row] of saved) selected.set(id, {...row});
            }
            for (const {id, field, new: value} of edits) {
                if (!selected.has(id)) selected.set(id, {...saved.get(id)});
                selected.get(id)[field] = value;
            }
            request.rows = Array.from(selected.values());
        }
        return request;
    }

    async function submit() {
        if (saving || !changes.size) return;
        saving = true;
        errors.clear();
        show("Saving…");
        const controller = new AbortController();
        const timeout = setTimeout(() => controller.abort(), options.timeout);
        try {
            const request = payload();
            const response = await fetch(endpoint, {
                method: "POST",
                mode: "same-origin",
                signal: controller.signal,
                headers: {"Content-Type": "application/json"},
                body: JSON.stringify(request),
            });
            const result = await response.json();
            if (response.ok && result.ok === true) {
                for (const change of request.changes) {
                    saved.get(change.id)[change.field] = change.new;
                }
                changes.clear();
                show(result.message || "Saved");
            } else {
                for (const error of result.errors || []) {
                    errors.set(cell(error.id, error.field), error.message);
                }
                const messages = Array.from(errors.values()).join(" ");
                if (immediate) restore();
                show(messages || result.message || "Save rejected", true);
            }
        } catch (error) {
            if (immediate) restore();
            show("Save could not be confirmed. Reload to check the server.", true);
        } finally {
            clearTimeout(timeout);
            saving = false;
            syncButtons();
            grid.jqxGrid("refresh");
        }
    }

    function bind() {
        grid.on("cellvaluechanged", event => {
            if (restoring || saving) return;
            const {rowindex, datafield: field, newvalue: value} = event.args;
            if (!columns.includes(field)) return;
            const row = grid.jqxGrid("getrowdata", rowindex);
            const id = row[key];
            const token = cell(id, field);
            const old = saved.get(id)[field];
            errors.delete(token);
            if (value === old) changes.delete(token);
            else changes.set(token, {id, field, old, new: value});
            if (immediate) {
                submit();
            } else {
                const n = changes.size;
                show(n ? n + " unsaved " + (n === 1 ? "edit" : "edits") : "No changes");
                grid.jqxGrid("refresh");
            }
        });
        if (save) {
            save.onclick = submit;
            cancel.onclick = () => {
                restore();
                show("Changes discarded");
            };
        }
        window.addEventListener("beforeunload", event => {
            if (changes.size) {
                event.preventDefault();
                event.returnValue = "";
            }
        });
    }
    return {bind, cellClass, canEdit: () => !saving};
}
