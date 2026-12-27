// Only ordered, verified stream events advance committed rows and activity.
// A matching transaction ID confirms a save even if its HTTP reply is lost.
// Older handlers can still confirm with the receipt and ordered revision.
function sharedEditor(grid, rows, options) {
    const {name, key, endpoint, columns} = options;
    const view = rows.map(row => ({...row}));
    const drafts = new Map(), versions = new Map();
    const token = (id, field) => JSON.stringify([id, field]);
    const controls = grid[0].previousElementSibling;
    const status = controls.querySelector("output");
    const save = controls.querySelector(".grid-save");
    const cancel = controls.querySelector(".grid-cancel");
    const feedback = document.createElement("div");
    const activity = document.createElement("ol");
    grid[0].after(feedback, activity);
    let revision = options.revision, active = null, busy = false, frozen = false;
    let painting = false, scheduled = false;
    let visibleVersions;
    let visibleRows = new Map(rows.map(r => [r[key], r]));

    function record(c) {
        versions.set(token(c.id, c.field), c);
        const item = document.createElement("li");
        item.textContent = [c.actor, "changed", c.id, c.field, "from", c.old,
                            "to", c.new, "·", c.timestamp].join(" ");
        activity.prepend(item);
        if (activity.children.length > 50) activity.lastChild.remove();
    }
    options.history.forEach(record);
    visibleVersions = new Map(versions);

    function button(parent, label, click, disabled) {
        const b = document.createElement("button");
        b.type = "button";
        b.textContent = label;
        b.disabled = disabled;
        b.onclick = click;
        parent.append(" ", b);
    }

    function render() {
        const pending = [...drafts.values()].some(d => d.receipt > revision);
        const locked = busy || frozen || pending;
        if (save) {
            save.disabled = locked || ![...drafts.values()].some(d => !d.conflict && !d.deleted);
            cancel.disabled = busy || pending || !drafts.size;
        }
        feedback.replaceChildren();
        for (const [t, d] of drafts) {
            const latest = versions.get(t);
            const line = document.createElement("p");
            line.textContent = d.id + " " + d.field + " · original " + d.old +
                " · draft " + d.new;
            if (d.deleted) line.append(" · Row deleted");
            else if (latest && latest.revision > d.revision)
                line.append(" · now " + latest.new + " by " + latest.actor);
            if (d.error) line.append(" · " + d.error);
            if (d.conflict) line.append(" · Conflict");
            button(line, d.deleted ? "Dismiss" : "Use latest", () => {
                drafts.delete(t);
                refresh();
            }, busy || pending);
            if (!d.deleted && (d.conflict || (d.error && !save))) {
                // Bind the exact version displayed, even if another edit arrives.
                button(line, "Retry", () => {
                    if (latest) Object.assign(d, {old: latest.new, revision: latest.revision});
                    d.conflict = false;
                    submit([[t, d]]);
                }, locked || (d.conflict && (!latest || latest.revision < d.conflict)));
            }
            feedback.append(line);
        }
    }

    function refresh() {
        if (!drafts.size && status.textContent === "Review pending edits")
            status.textContent = "Saved";
        render();
        if (scheduled || active) return;
        scheduled = true;
        // jqxGrid finishes dispatching cell events before we rebind its data.
        setTimeout(() => {
            scheduled = false;
            if (active) return;
            painting = true;
            try {
                visibleVersions = new Map(versions);
                visibleRows = new Map(rows.map(r => [r[key], r]));
                view.length = 0;
                for (const row of rows) {
                    const copy = {...row};
                    for (const field of columns) {
                        const d = drafts.get(token(row[key], field));
                        if (d && !d.deleted) copy[field] = d.new;
                    }
                    view.push(copy);
                }
                grid.jqxGrid("updatebounddata", "data");
            } finally { painting = false; }
        }, 0);
    }

    function receive(msg) {
        if (msg.Change && msg.Change.revision !== msg.Revision)
            throw new Error("Inconsistent change revision");
        revision = msg.Revision;
        if (msg.Change) {
            const c = msg.Change;
            record(c);
            const t = token(c.id, c.field);
            const draft = drafts.get(t);
            if (c.transaction_id && draft?.transaction === c.transaction_id) {
                drafts.delete(t);
            }
        }
        for (const row of msg.Rows) {
            if (row.IsEmpty !== "DELETE") continue;
            for (const field of columns) {
                const t = token(row[key], field);
                versions.delete(t);
                if (drafts.has(t)) drafts.get(t).deleted = true;
                if (active?.t === t) active.deleted = true;
            }
        }
        for (const [t, d] of drafts) if (d.receipt <= revision) drafts.delete(t);
        refresh();
    }

    async function submit(entries) {
        if (busy || frozen) return;
        busy = true;
        render();
        for (const [t, d] of entries) {
            if (frozen || d.deleted || d.conflict || d.receipt) continue;
            const {id, field, old, revision: base} = d;
            d.transaction = Array.from(crypto.getRandomValues(new Uint8Array(16)),
                byte => byte.toString(16).padStart(2, "0")).join("");
            const controller = new AbortController();
            const timer = setTimeout(() => controller.abort(), options.timeout);
            try {
                const response = await fetch(endpoint, {
                    method: "POST", signal: controller.signal,
                    headers: {"Content-Type": "application/json"},
                    body: JSON.stringify({id, field, old, revision: base, new: d.new,
                                          transaction_id: d.transaction})
                });
                const result = await response.json();
                if (!drafts.has(t)) continue; // Stream confirmed first.
                if (response.ok && result.ok === true) {
                    const c = result.change;
                    if ((c.transaction_id && c.transaction_id !== d.transaction)
                        || c.id !== id || c.field !== field || !Number.isSafeInteger(c.revision)
                        || c.revision <= base) throw new Error("Invalid receipt");
                    d.receipt = c.revision;
                    d.new = c.new;
                    d.error = "";
                    if (revision >= d.receipt) drafts.delete(t);
                } else {
                    delete d.transaction;
                    d.error = result.message || "Save rejected";
                    d.conflict = result.conflict?.revision;
                }
            } catch (_) {
                d.error = "Save unconfirmed. Check activity before retrying.";
            } finally { clearTimeout(timer); }
        }
        busy = false;
        status.textContent = drafts.size ? "Review pending edits" : "Saved";
        refresh();
    }

    function start(args) {
        const id = grid.jqxGrid("getrowdata", args.rowindex)[key];
        const field = args.datafield, t = token(id, field);
        const row = visibleRows.get(id);
        return {id, field, t, old: row?.[field], deleted: !rows.some(r => r[key] === id),
                revision: visibleVersions.get(t)?.revision || 0};
    }
    function bind() {
        grid.on("cellbeginedit", e => { if (!painting) active = start(e.args); });
        grid.on("cellendedit", () => {
            const editing = active;
            setTimeout(() => {
                if (active === editing) { active = null; refresh(); }
            }, 0);
        });
        grid.on("cellvaluechanged", e => {
            if (painting || busy || !columns.includes(e.args.datafield)) return;
            const base = active || start(e.args);
            const t = base.t, d = drafts.get(t) || base;
            // A delayed confirmation must never discard a newer draft.
            delete d.transaction;
            d.new = e.args.newvalue;
            d.error = "";
            if (d.new === d.old && !d.conflict && !d.deleted) drafts.delete(t);
            else drafts.set(t, d);
            status.textContent = d.conflict ? "Resolve the conflict to save" : "";
            refresh();
            if (!save && !d.conflict && drafts.has(t)) submit([[t, d]]);
        });
        if (save) {
            save.onclick = () => submit([...drafts]);
            cancel.onclick = () => {
                drafts.clear();
                status.textContent = "Changes discarded";
                refresh();
            };
        }
        window.addEventListener("beforeunload", e => {
            if (drafts.size || active) { e.preventDefault(); e.returnValue = ""; }
        });
        render();
    }
    function cellClass(row, field) {
        const d = drafts.get(token(row[key], field));
        return d?.error ? "flapi-invalid" : d ? "flapi-pending" : "";
    }
    const editor = {
        bind, view, cellClass, receive,
        canEdit: () => !busy && !frozen && ![...drafts.values()].some(d => d.receipt),
        freeze() { frozen = true; render(); }
    };
    window.flapiEditors ??= new Map();
    window.flapiEditors.set(name, editor);
    return editor;
}
