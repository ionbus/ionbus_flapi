"""One publisher per process. Both stores use the same transaction rules."""

from __future__ import annotations

import re
import sqlite3
from datetime import datetime, timezone
from html import escape
from pathlib import Path
from threading import Lock

import pandas as pd

from ionbus_flapi import (
    EventStreamManager,
    EventStreamTypes,
    FlapiPage,
    FrameComponent,
    HtmlComponent,
    frame_checksum,
    frame_records,
    get_config,
    get_flapi,
    get_request_context,
    prepare_route,
    register_api_endpoint,
    register_endpoint,
    register_shutdown_callback,
    require_json_post,
)

SEED = {"AAPL": (100, 180), "MSFT": (25, 410), "IBM": (15, 210)}
FIELDS = ("Quantity", "Target")


class Positions:
    def __init__(self, path=":memory:"):
        if path != ":memory:":
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        with self.db:
            self.db.executescript("""
                CREATE TABLE IF NOT EXISTS cells (
                    id TEXT, field TEXT, value INTEGER, revision INTEGER,
                    PRIMARY KEY(id, field));
                CREATE TABLE IF NOT EXISTS history (
                    revision INTEGER PRIMARY KEY, actor TEXT, timestamp TEXT,
                    id TEXT, field TEXT, old INTEGER, new INTEGER);
            """)
            self.db.executemany(
                "INSERT OR IGNORE INTO cells VALUES (?, ?, ?, 0)",
                [
                    (s, f, v)
                    for s, values in SEED.items()
                    for f, v in zip(FIELDS, values)
                ],
            )

    def snapshot(self):
        rows = {}
        history = []
        for row in self.db.execute("""
            SELECT id, field, value, revision, actor, timestamp, old, new
            FROM cells LEFT JOIN history USING(id, field, revision)
            ORDER BY revision, id
        """):
            cell = dict(row)
            value = cell.pop("value")
            rows.setdefault(cell["id"], {})[cell["field"]] = value
            if cell["revision"]:
                history.append(cell)
        frame = pd.DataFrame.from_dict(rows, orient="index").sort_index()
        return frame.rename_axis("Symbol").reset_index(), history

    def page_history(self, latest):
        """Keep every cell's baseline even if it predates the activity list."""
        recent = self.db.execute(
            "SELECT * FROM history ORDER BY revision DESC LIMIT 50"
        )
        changes = {c["revision"]: c for c in latest}
        changes.update((c["revision"], dict(c)) for c in recent)
        return [changes[r] for r in sorted(changes)]

    def commit(self, actor, data):
        # Replace this demo grant with your application's per-cell policy.
        if actor not in ("bob", "george") or not isinstance(data, dict):
            return {"ok": False, "message": "Permission denied."}
        transaction = data.get("transaction_id")
        if transaction is not None and (
            not isinstance(transaction, str)
            or not re.fullmatch(r"[0-9a-f]{32}", transaction)
        ):
            return {"ok": False, "message": "Invalid transaction ID."}
        symbol, field = data.get("id"), data.get("field")
        if symbol not in ("AAPL", "MSFT") or field not in FIELDS:
            return {"ok": False, "message": "Position is read-only."}
        old, rev, new = data.get("old"), data.get("revision"), data.get("new")
        if (
            type(old) is not int
            or not 0 <= old <= 1_000_000
            or type(rev) is not int
            or not 0 <= rev < 2**53
            or type(new) not in (int, float)
            or not 0 <= new <= 1_000_000
        ):
            return {
                "ok": False,
                "message": "Use a number from 0 to 1,000,000.",
            }
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            revision = self.db.execute(
                "SELECT COALESCE(MAX(revision), 0) + 1 FROM history"
            ).fetchone()[0]
            changed = self.db.execute(
                "UPDATE cells SET value=?, revision=? WHERE id=? AND field=? "
                "AND revision=? AND value=?",
                (round(new), revision, symbol, field, rev, old),
            )
            if not changed.rowcount:
                latest = self.db.execute(
                    "SELECT * FROM history WHERE id=? AND field=? "
                    "ORDER BY revision DESC LIMIT 1",
                    (symbol, field),
                ).fetchone()
                return {
                    "ok": False,
                    "message": "Value has changed.",
                    "conflict": dict(latest) if latest else None,
                }
            change = {
                "revision": revision,
                "actor": actor,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "id": symbol,
                "field": field,
                "old": old,
                "new": round(new),
            }
            self.db.execute(
                "INSERT INTO history VALUES "
                "(:revision,:actor,:timestamp,:id,:field,:old,:new)",
                change,
            )
        # Correlate this live notification with the originating tab. The
        # revision remains the persistent identifier in the audit log.
        if transaction is not None:
            change["transaction_id"] = transaction
        return {"ok": True, "change": change}


class SharedGrid:
    def __init__(self, manager):
        self.lock = Lock()
        self.manager = manager
        self.stores = {"memory": Positions()}

    def close(self):
        with self.lock:
            for store in self.stores.values():
                store.db.close()

    def page(self):
        request = get_request_context()
        actor = escape(request.authenticated_user or "Anonymous")
        store = "disk" if request.args.get("store") == "disk" else "memory"
        mode = (
            "immediate"
            if request.args.get("mode") == "immediate"
            else "changed_rows"
        )
        links = " · ".join(
            f'<a href="?store={key}&amp;mode={value}">{key} / {label}</a>'
            for key in ("memory", "disk")
            for value, label in (
                ("changed_rows", "Save"),
                ("immediate", "auto"),
            )
        )
        if mode == "immediate":
            instructions = (
                "Press Enter to save a cell. Watch the other window "
                "for a single activity entry."
            )
        else:
            instructions = (
                "George, draft 200 for AAPL Quantity and press Enter. "
                "Bob, save 150 in another session. "
                "George, save and resolve the conflict."
            )
        intro = HtmlComponent(
            f"<p>Signed in as <b>{actor}</b> · {store} · {mode}</p>"
            f"<nav>{links}</nav><p>{instructions} "
            "Try editing IBM to see a denial. "
            "Values round to whole numbers.</p>"
        )
        # Render under the publisher lock so subscription follows the snapshot
        # without a gap. Open the persistent example only on first use.
        with self.lock:
            if store not in self.stores:
                root = Path(get_config("example_cache_dir", ".flapi-cache"))
                self.stores[store] = Positions(root / "positions.sqlite3")
            frame, history = self.stores[store].snapshot()
            grid = FrameComponent(
                frame,
                name="Shared",
                editable=True,
                collaborative=True,
                save_endpoint=prepare_route("Grids", "save_shared")
                + "?store="
                + store,
                save_mode=mode,
                update_id="Symbol",
                verify_key="Symbol",
                revision=history[-1]["revision"] if history else 0,
                cell_history=self.stores[store].page_history(history),
                sortable=True,
                format_dict={c: {"width": 155} for c in frame.columns},
            )
            return str(
                FlapiPage(
                    title="Shared positions",
                    intro_markdown="""
                        Edit the same quantity from two sessions. The second
                        editor can see who changed the value and resolve the
                        conflict.
                    """,
                    stream=(self.manager, store),
                    objects=[intro, grid],
                )
            )

    def save(self):
        request = get_request_context()
        with self.lock:
            name = request.args.get("store", "memory")
            if name not in self.stores:
                return {"ok": False, "message": "Unknown store."}
            store = self.stores[name]
            result = store.commit(request.authenticated_user, request.json)
            if result["ok"]:
                change = result["change"]
                frame, _ = store.snapshot()
                self.manager.broadcast_event(
                    name,
                    {
                        "MessageType": "grid",
                        "GridName": "Shared",
                        "UpdateId": "Symbol",
                        "Revision": change["revision"],
                        "Change": change,
                        "Rows": frame_records(
                            frame[frame.Symbol == change["id"]]
                        ),
                        **frame_checksum(frame, key="Symbol"),
                    },
                )
            return result


def register():
    manager = EventStreamManager(
        "SharedPositions",
        modes=EventStreamTypes.GRID,
        include_pause=False,
        on_disconnect="freeze",
    )
    manager.register(get_flapi())
    demo = SharedGrid(manager)
    register_endpoint(
        "Grids",
        "SharedPositions",
        demo.page,
        ep_description="Resolve competing edits in two sessions.",
    )
    register_api_endpoint(
        "Grids",
        "save_shared",
        require_json_post(demo.save),
        methods=["POST"],
        register_api_docs=False,
    )
    register_shutdown_callback(demo.close)
