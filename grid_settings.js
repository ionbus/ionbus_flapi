// Persist only selected display preferences. Never store jqxGrid's full state.
function gridSettings({name, key, enabled, columns, owner}) {
    const grid = $("#grid" + name);
    const jqx = (...args) => grid.jqxGrid(...args);
    const has = field => enabled.includes(field);
    const bar = document.createElement("div");
    bar.className = "grid-settings";
    bar.style.cssText = "display:flex;align-items:start;gap:.7em;margin:.7em 0";
    const editor = grid[0].previousElementSibling;
    (editor?.classList.contains("flapi-edits") ? editor : grid[0]).before(bar);
    const prefix = owner ? "ionbus_flapi_user:" + encodeURIComponent(owner) + ":" : "ionbus_flapi:";
    const storageKey = prefix + (key ? "custom:" + key : location.pathname + ":" + name);
    const reset = document.createElement("button");
    reset.type = "button";
    reset.textContent = "Reset Settings";
    const notice = document.createElement("output");
    bar.append(reset, notice);

    const column = field => jqx("getcolumn", field);
    const order = () => [...columns].sort((a,b) =>
        jqx("getcolumnindex", a) - jqx("getcolumnindex", b));
    const visible = field => !column(field).hidden;
    const boxes = new Map();

    function capture() {
        const state = {};
        if (has("column_order") && jqx("columnsreorder")) state.column_order = order();
        if (has("column_widths")) {
            state.column_widths = columns.map(field => [field, column(field).width]);
        }
        if (has("column_visibility")) {
            state.column_visibility = columns.map(field => [field, visible(field)]);
        }
        if (has("page_size") && jqx("pageable")) state.page_size = jqx("pagesize");
        if (has("sorting") && jqx("sortable")) {
            const {sortcolumn, sortdirection} = jqx("getsortinformation");
            state.sorting = sortcolumn ? [sortcolumn, sortdirection.ascending ? "asc" : "desc"] : null;
        }
        if (has("filters") && jqx("filterable")) {
            state.filters = jqx("getfilterinformation").map(({datafield, filter}) => ({
                field: datafield, operator: filter.operator,
                rules: filter.getfilters().map(({type, value, condition, operator}) =>
                    ({type, value, condition, operator}))
            }));
        }
        return state;
    }

    const defaults = capture();
    function restoreFilters(filters) {
        jqx("clearfilters", false);
        for (const {field, rules, operator} of filters) {
            if (!columns.includes(field) || !column(field).filterable) continue;
            const group = new $.jqx.filter();
            for (const rule of rules) {
                const value = rule.type === "datefilter" ? new Date(rule.value) : rule.value;
                group.addfilter(rule.operator, group.createfilter(rule.type, value, rule.condition));
            }
            group.operator = operator;
            jqx("addfilter", field, group);
        }
        jqx("applyfilters");
    }

    function apply(state) {
        if (defaults.page_size && state.page_size &&
            (state.page_size === defaults.page_size ||
             jqx("pagesizeoptions").map(Number).includes(state.page_size))) {
            grid.jqxGrid({pagesize: state.page_size});
        }
        if (defaults.column_widths && state.column_widths) {
            for (const [field, width] of state.column_widths) {
                if (columns.includes(field) && Number.isFinite(width) && width > 0) {
                    jqx("setcolumnproperty", field, "width", width);
                }
            }
        }
        if (defaults.column_order && Array.isArray(state.column_order)) {
            // Move only known unpinned fields. New fields retain their slots.
            const saved = [...new Set(state.column_order)].filter(field =>
                columns.includes(field) && !column(field).pinned);
            const slots = order().map((field, i) => saved.includes(field) ? i : -1)
                .filter(i => i >= 0);
            saved.forEach((field, i) => {
                if (jqx("getcolumnindex", field) === slots[i]) return;
                // jqxGrid cannot move a hidden column.
                const hidden = !visible(field);
                if (hidden) jqx("showcolumn", field);
                jqx("setcolumnindex", field, slots[i]);
                if (hidden) jqx("hidecolumn", field);
            });
        }
        if (defaults.column_visibility && state.column_visibility) {
            const choices = new Map(state.column_visibility);
            const show = field => choices.get(field) ?? visible(field);
            if (columns.some(show)) {
                for (const field of columns) {
                    if (show(field) && !visible(field)) jqx("showcolumn", field);
                }
                for (const field of columns) {
                    if (!show(field) && visible(field)) jqx("hidecolumn", field);
                }
            }
        }
        if (defaults.filters && state.filters) restoreFilters(state.filters);
        if ("sorting" in defaults && "sorting" in state) {
            if (state.sorting === null) jqx("removesort");
            else {
                const [field, direction] = state.sorting;
                if (columns.includes(field) && ["asc","desc"].includes(direction)) {
                    jqx("sortby", field, direction);
                }
            }
        }
    }

    function unavailable() {
        notice.textContent = "Browser storage unavailable. Changes may not persist.";
    }
    const version = 1;
    function validState(state) {
        if (!state || typeof state !== "object" || Array.isArray(state)) return false;
        if ("version" in state && state.version !== version) return false;
        const pairs = (values, valid) => Array.isArray(values) && values.every(pair =>
            Array.isArray(pair) && pair.length === 2 &&
            typeof pair[0] === "string" && valid(pair[1]));
        const positive = n => Number.isFinite(n) && n > 0;
        const checks = {
            column_widths: values => pairs(values, positive),
            column_visibility: values => pairs(values, flag => typeof flag === "boolean"),
            column_order: fields => Array.isArray(fields) &&
                fields.every(field => typeof field === "string"),
            page_size: n => Number.isInteger(n) && n > 0,
            sorting: sort => sort === null || pairs([sort], dir => ["asc","desc"].includes(dir)),
            filters: groups => Array.isArray(groups) && groups.every(group =>
                group && typeof group.field === "string" && Array.isArray(group.rules) &&
                group.rules.every(rule => rule && typeof rule.type === "string" &&
                    typeof rule.condition === "string"))
        };
        return Object.entries(checks).every(([field, check]) =>
            !(field in state) || check(state[field]));
    }

    let saved;
    try {
        saved = localStorage.getItem(storageKey);
    } catch (_) { unavailable(); }
    if (saved !== null && saved !== undefined) {
        try {
            const state = JSON.parse(saved);
            // Accept the original unversioned preferences on first upgrade.
            if (!validState(state)) throw Error("Invalid grid settings");
            apply(state);
            if (defaults.filters && jqx("getfilterinformation").length) {
                notice.textContent = "Saved filters applied.";
            }
        } catch (_) {
            apply(defaults);
            notice.textContent = "Saved settings could not be restored.";
            try { localStorage.removeItem(storageKey); } catch (_) { unavailable(); }
        }
    }

    let last = JSON.stringify(capture());
    function save() {
        const state = capture();
        const json = JSON.stringify(state);
        if (json === last) return;
        try {
            if (json === JSON.stringify(defaults)) localStorage.removeItem(storageKey);
            else localStorage.setItem(storageKey, JSON.stringify({version, ...state}));
            last = json;
            notice.textContent = "";
        } catch (_) { unavailable(); }
    }

    function syncBoxes() {
        const count = columns.filter(visible).length;
        for (const [field, box] of boxes) {
            box.checked = visible(field);
            box.disabled = box.checked && count === 1;
        }
    }
    if (has("column_visibility")) {
        const menu = document.createElement("details");
        menu.innerHTML = "<summary>Columns</summary>";
        for (const field of columns) {
            const label = document.createElement("label");
            label.style.display = "block";
            const box = document.createElement("input");
            box.type = "checkbox";
            box.onchange = () => {
                jqx(box.checked ? "showcolumn" : "hidecolumn", field);
                syncBoxes();
                grid.trigger("flapiVisibility");
                save();
            };
            boxes.set(field, box);
            label.append(box, " " + column(field).text);
            menu.append(label);
        }
        bar.insertBefore(menu, reset);
        syncBoxes();
    }
    let resetting = false;
    reset.onclick = () => {
        resetting = true;
        try {
            apply(defaults);
            syncBoxes();
            grid.trigger("flapiVisibility");
            last = JSON.stringify(capture());
            notice.textContent = "Settings reset.";
            try { localStorage.removeItem(storageKey); } catch (_) { unavailable(); }
        } finally { resetting = false; }
    };
    grid.on("columnresized columnreordered sort filter pagesizechanged", () => {
        if (!resetting) save();
    });
    // Also capture changes made programmatically without a jqxGrid event.
    window.addEventListener("pagehide", save);
}
