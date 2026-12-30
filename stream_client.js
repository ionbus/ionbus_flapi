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
    const snapshots = window.flapiSnapshots || [];
    const strict = options.policy !== "continue" || snapshots.length > 0;
    const grace = options.grace ?? (snapshots.length ? options.timeout : 0);
    let head = 0;
    let received = 0;
    let generation = options.generation;
    let awaitingSnapshot = options.snapshotFeed;
    let lastContact = Date.now();
    let connection = "Connecting";
    let disconnectedAt = null;
    let healthySince = null;
    let missedUpdate = false;
    let uncertain = false;
    let reloadGuardCleared = false;
    let paused = false;
    let stopped = false;
    let busy = false;
    let timer;
    // In background tabs WebKit can delay every timer by a second.
    // Yield between replay slices without waiting for a timer or a paint.
    const channel = window.MessageChannel ? new MessageChannel() : null;
    if (channel) channel.port1.onmessage = () => drain();
    let edited = false;

    function show() {
        const count = pending.length - head;
        const parts = [connection];
        if (!stopped && awaitingSnapshot) parts.push("Waiting for snapshot");
        const warning = uncertain || missedUpdate;
        if (!stopped) {
            if (warning) parts.push("Updates may be missing");
            if (paused) parts.push("Paused · " + count + " queued");
            else if (count) parts.push("Catching up · " + count + " left");
        }
        for (const [name, table] of tables) {
            if (table.verified) {
                const label = stopped ? " last verified " : " verified ";
                parts.push(name + label + table.verified);
            }
        }
        if (status) {
            status.textContent = parts.join(" · ");
            status.style.fontWeight = stopped || warning ? "bold" : "";
        }
        if (reload) reload.hidden = !stopped && !warning;
    }

    // Suppress repeat attempts until 60 seconds of continuous delivery.
    const key = "flapi.reload:" + location.pathname + location.search;
    const markEdited = () => { edited = true; };
    document.addEventListener("input", markEdited, true);
    document.addEventListener("change", markEdited, true);
    if (typeof $ === "function") {
        $(document).on("cellbeginedit cellvaluechanged", markEdited);
    }
    if (reload) reload.onclick = () => {
        if (edited && !window.confirm("Discard edits and reload?")) return;
        try { sessionStorage.removeItem(key); } catch (_) {}
        location.reload();
    };

    function freeze(reason, allowReload = true) {
        if (stopped) return;
        stopped = true;
        window.flapiEditors?.forEach(editor => editor.freeze());
        clearInterval(watchdog);
        clearTimeout(timer);
        if (channel) {
            channel.port1.close();
            channel.port2.close();
        }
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

    function expired(now) {
        return disconnectedAt !== null && now - disconnectedAt >= grace;
    }

    function interrupted(reason, timedOut) {
        if (stopped) return;
        healthySince = null;
        uncertain = true;
        connection = reason;
        if (strict && timedOut) {
            return freeze(reason);
        }
        show();
    }

    const watchdog = setInterval(() => {
        const now = Date.now();
        if (disconnectedAt !== null) {
            if (expired(now)) interrupted("Disconnected", true);
        } else if (now - lastContact >= options.timeout) {
            interrupted("Feed stale", true);
        }
    }, 1000);

    source.onerror = () => {
        if (disconnectedAt === null) disconnectedAt = Date.now();
        interrupted("Disconnected", expired(Date.now()));
    };
    source.onopen = () => {
        if (stopped) return;
        // HTTP headers alone cannot establish continuity or extend grace.
        connection = uncertain ? "Reconnecting" : "Live";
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
        const seq = Number(id[2]);
        const restarted = generation && generation !== id[1];
        if (!restarted && !heartbeat && seq <= received) return false;
        if (restarted || seq !== received + (heartbeat ? 0 : 1)) {
            if (!options.snapshotFeed) {
                freeze(restarted ? "Stream restarted" : "Missing stream update");
                return false;
            }
            // A heartbeat cannot repair the display. Keep already buffered
            // snapshots in order and wait for a complete replacement.
            awaitingSnapshot = true;
        }
        generation = id[1];
        const now = Date.now();
        if (strict && expired(now)) {
            freeze("Reconnect timed out");
            return false;
        }
        received = seq;
        if (now - lastContact >= options.timeout) healthySince = null;
        lastContact = now;
        disconnectedAt = null;
        connection = uncertain ? "Reconnected" : "Live";
        uncertain = false;
        if (healthySince === null) healthySince = now;
        if (options.policy === "reload" && !reloadGuardCleared &&
            now - healthySince >= 60000 && !paused && !busy &&
            pending.length === head) {
            try { sessionStorage.removeItem(key); } catch (_) {}
            reloadGuardCleared = true;
        }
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

    function warn(error) {
        console.warn("Skipped stream update", error);
        missedUpdate = true;
    }

    function processMessage(msg) {
        const table = tables.get(msg.GridName);
        const checkOnly = msg.MessageType === "verify";
        const checkpoint = "Checksum" in msg || "RowCount" in msg;
        if (!table) {
            if (checkOnly || "Checksum" in msg) throw new Error("Missing verified grid");
            return apply(msg, strict ? null : warn);
        }
        if (!Number.isSafeInteger(msg.Revision) || msg.Revision < 0) {
            throw new Error("Invalid revision");
        }
        if (checkOnly) {
            if (msg.Revision < table.Revision) return;
            if (msg.Revision > table.Revision) throw new Error("Wrong revision");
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
        if (!checkOnly) window.flapiEditors?.get(msg.GridName)?.receive(msg);
    }

    try {
        for (const snapshot of snapshots) {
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

    // Pause between ticks, even when a plot inside the tick is asynchronous.
    async function processBatch(messages) {
        if (!Array.isArray(messages) || !messages.length) {
            throw new Error("Expected a nonempty stream batch");
        }
        for (const msg of messages) {
            if (stopped) return;
            const result = processMessage(msg);
            if (result && typeof result.then === "function") await result;
        }
    }

    // Await plot updates so live and replay errors use the same policy.
    async function drain() {
        if (busy || paused || stopped) return;
        busy = true;
        const deadline = performance.now() + 8;
        while (!paused && !stopped && head < pending.length) {
            const data = pending[head];
            pending[head++] = null;
            try {
                const msg = JSON.parse(data);
                const result = msg.MessageType === "batch"
                    ? processBatch(msg.Messages) : processMessage(msg);
                if (result && typeof result.then === "function") await result;
            } catch (error) {
                if (!strict) {
                    warn(error);
                } else {
                    console.error("Stream update failed", error);
                    freeze(tables.size ? "Data out of sync · Update failed" : "Update failed");
                }
            }
            if (performance.now() >= deadline) break;
        }
        busy = false;
        if (head === pending.length || head >= 1024) {
            pending.splice(0, head);
            head = 0;
        }
        if (!stopped && !paused && head < pending.length) {
            if (channel) channel.port2.postMessage(null);
            else timer = setTimeout(drain, 0);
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
        awaitingSnapshot = false;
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
