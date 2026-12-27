// Match verification.py exactly. Only publisher columns participate.
// CRC32 is synchronous, including on plain HTTP and during pause replay.
function frameChecksum(data, columns, key) {
    const names = columns.slice().sort();
    const ids = new Set();
    for (const row of data) {
        const id = row[key];
        if ((typeof id !== "string" && !Number.isSafeInteger(id)) ||
            typeof id !== typeof data[0][key] || ids.has(id)) {
            throw new Error("Invalid or duplicate row key");
        }
        ids.add(id);
    }
    const bytes = new DataView(new ArrayBuffer(8));
    function canonical(value) {
        if (value === null || typeof value === "boolean" ||
            typeof value === "string") return value;
        if (!Number.isFinite(value) || Math.abs(value) > Number.MAX_SAFE_INTEGER) {
            throw new Error("Missing or invalid cell");
        }
        bytes.setFloat64(0, value || 0);
        return [bytes.getUint32(0).toString(16).padStart(8, "0") +
                bytes.getUint32(4).toString(16).padStart(8, "0")];
    }
    const rows = data.slice().sort((a, b) => a[key] < b[key] ? -1 : 1)
        .map(row => names.map(name => canonical(row[name])));
    const payload = new TextEncoder().encode(JSON.stringify([names, rows]));
    let crc = -1;
    for (const byte of payload) {
        crc ^= byte;
        for (let i = 0; i < 8; i++) {
            crc = (crc >>> 1) ^ ((crc & 1) ? 0xedb88320 : 0);
        }
    }
    return ((~crc) >>> 0).toString(16).padStart(8, "0");
}

// Included in the page's document-ready callback by EventStreamManager.
function watchStream(source, apply, options) {
    const pause = document.getElementById("pauseStream");
    const status = document.getElementById("streamStatus");
    const reload = document.getElementById("reloadStream");
    const pending = [];
    const tables = new Map();
    let head = 0;
    let received = 0;
    let generation = options.generation;
    let lastContact = Date.now();
    let connection = "Connecting";
    let uncertain = false;
    let paused = false;
    let stopped = false;
    let busy = false;
    let timer;
    let edited = false;

    function show() {
        const count = pending.length - head;
        const parts = [connection];
        if (!stopped) {
            if (uncertain) parts.push("Updates may be missing");
            if (paused) parts.push("Paused · " + count + " queued");
            else if (count) parts.push("Catching up · " + count + " left");
        }
        for (const [name, table] of tables) {
            if (table.verified) {
                const label = stopped ? " last verified " : " verified ";
                parts.push(name + label + table.verified);
            }
        }
        status.textContent = parts.join(" · ");
        status.style.fontWeight = stopped || uncertain ? "bold" : "";
        reload.hidden = !stopped && !uncertain;
    }

    // A fresh page may fail to connect too. Allow one automatic attempt
    // per tab and URL until the user explicitly requests another reload.
    const key = "flapi.reload:" + location.pathname + location.search;
    const markEdited = () => { edited = true; };
    document.addEventListener("input", markEdited, true);
    document.addEventListener("change", markEdited, true);
    $(document).on("cellbeginedit cellvaluechanged", markEdited);
    reload.onclick = () => {
        if (edited && !window.confirm("Discard edits and reload?")) return;
        try { sessionStorage.removeItem(key); } catch (_) {}
        location.reload();
    };

    function freeze(reason, allowReload = true) {
        if (stopped) return;
        stopped = true;
        clearInterval(watchdog);
        clearTimeout(timer);
        source.close();
        pending.length = head = 0;
        if (pause) pause.disabled = true;
        connection = reason + " · Frozen · Reload required";
        show();
        if (options.policy !== "reload" || edited || !allowReload) return;
        try {
            if (sessionStorage.getItem(key)) return;
            sessionStorage.setItem(key, "1");
        } catch (_) {
            return; // No reliable way to prevent a reload loop.
        }
        location.reload();
    }

    function interrupted(reason) {
        if (stopped) return;
        if (options.policy !== "continue" || tables.size) return freeze(reason);
        uncertain = true;
        connection = reason;
        show();
    }

    const watchdog = setInterval(() => {
        if (Date.now() - lastContact >= options.timeout &&
            connection !== "Disconnected") {
            interrupted("Feed stale");
        }
    }, 1000);

    source.onerror = () => interrupted("Disconnected");
    source.onopen = () => {
        if (stopped) return;
        lastContact = Date.now();
        connection = uncertain ? "Reconnected" : "Live";
        show();
    };

    // Check delivery before buffering. A heartbeat reports the last sent
    // sequence without advancing it or occupying a slot in the pause queue.
    function accept(event, heartbeat) {
        if (stopped) return false;
        const id = /^([^:]+):([0-9]+)$/.exec(event.lastEventId);
        if (!id || !Number.isSafeInteger(Number(id[2]))) {
            freeze("Invalid stream ID");
            return false;
        }
        if (!generation) generation = id[1];
        if (generation !== id[1]) {
            freeze("Stream restarted");
            return false;
        }
        const seq = Number(id[2]);
        if (!heartbeat && seq <= received) return false;
        if (seq !== received + (heartbeat ? 0 : 1)) {
            freeze("Missing stream update");
            return false;
        }
        received = seq;
        lastContact = Date.now();
        connection = uncertain ? "Reconnected" : "Live";
        return true;
    }

    function verify(table, msg) {
        const rows = window["data" + msg.GridName];
        if (rows.length !== msg.RowCount ||
            frameChecksum(rows, table.Columns, table.UpdateId) !== msg.Checksum) {
            throw new Error("Table checksum mismatch");
        }
        table.verified = "at revision " + table.Revision + " (" +
            new Date().toLocaleTimeString() + ")";
    }

    function processMessage(msg) {
        const table = tables.get(msg.GridName);
        const checkOnly = msg.MessageType === "verify";
        const checkpoint = "Checksum" in msg || "RowCount" in msg;
        if (!table) {
            if (checkOnly || "Checksum" in msg) throw new Error("Missing verified grid");
            return apply(msg);
        }
        if (!Number.isSafeInteger(msg.Revision) || msg.Revision < 0) {
            throw new Error("Invalid revision");
        }
        if (checkOnly) {
            if (msg.Revision !== table.Revision) throw new Error("Wrong revision");
        } else {
            if (msg.MessageType !== "grid" || msg.UpdateId !== table.UpdateId) {
                throw new Error("Wrong grid key or event type");
            }
            // A snapshot can already include changes queued during page load.
            if (msg.Revision <= table.Revision) return;
            if (msg.Revision !== table.Revision + 1) throw new Error("Revision gap");
            apply(msg);
            table.Revision = msg.Revision;
        }
        if (checkOnly || checkpoint) verify(table, msg);
    }

    try {
        for (const snapshot of window.flapiSnapshots || []) {
            if (tables.has(snapshot.GridName)) throw new Error("Duplicate grid");
            const table = {...snapshot};
            verify(table, snapshot);
            tables.set(table.GridName, table);
        }
    } catch (error) {
        console.error("Initial snapshot failed", error);
        freeze("Data out of sync · Initial verification failed", false);
        return;
    }

    // Serialize async plot updates too. A rejected update must stop the
    // queue before a subsequent event can overwrite the evidence.
    async function drain() {
        if (busy || paused || stopped) return;
        busy = true;
        const deadline = performance.now() + 8;
        try {
            while (!paused && !stopped && head < pending.length) {
                const data = pending[head];
                pending[head++] = null;
                const result = processMessage(JSON.parse(data));
                if (result && typeof result.then === "function") await result;
                if (performance.now() >= deadline) break;
            }
        } catch (error) {
            console.error("Stream update failed", error);
            freeze(tables.size ? "Data out of sync · Update failed" : "Update failed");
        }
        busy = false;
        if (head === pending.length || head >= 1024) {
            pending.splice(0, head);
            head = 0;
        }
        if (!stopped && !paused && head < pending.length) {
            timer = setTimeout(drain, 0);
        }
        show();
    }

    source.addEventListener("heartbeat", event => {
        if (accept(event, true)) show();
    });
    source.onmessage = event => {
        if (!accept(event, false)) return;
        if (pending.length - head >= options.limit) {
            freeze("Queue limit reached", false);
            return;
        }
        pending.push(event.data);
        if (paused || busy || pending.length - head > 1) show();
        else drain();
    };
    if (pause) {
        pause.onclick = () => {
            if (stopped) return;
            paused = !paused;
            pause.textContent = paused ? "Resume" : "Pause";
            if (paused) clearTimeout(timer);
            else drain();
            show();
        };
    }
    show();
}
