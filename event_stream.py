"""flapi/event_stream.py

Server-Sent Events (SSE) manager for real-time data streaming.
Supports Flask, FastAPI and Robyn.
"""

from __future__ import annotations

import json
import math
import queue
import re
import threading
import time
from collections.abc import Generator, Iterable
from enum import IntEnum
from pathlib import Path
from typing import TYPE_CHECKING, Any, Callable
from urllib.parse import parse_qs, urlencode, urlsplit
from uuid import uuid4

from ionbus_flapi.shutdown import get_shutdown_event, is_shutting_down
from ionbus_flapi.workers import _current_workers
from ionbus_utils.logging_utils import logger

if TYPE_CHECKING:
    from ionbus_flapi.app import FlapiApp


class EventStreamTypes(IntEnum):
    """Types of EventStreams for different update targets."""

    GRID = 1
    DIV = 2
    LINE_PLOT = 4
    OHLC_PLOT = 8
    TREE_GRID = 16

    def str(self) -> str:
        """Return lowercase name for JavaScript."""
        return self.name.lower()

    @classmethod
    def message_type_lines(cls, value: int) -> str:
        """Generate JavaScript if-else blocks for message types."""
        ret_str = ""
        for est in EventStreamTypes:
            if est.value & value:
                branch = "else if" if ret_str else "if"
                ret_str += (
                    f'            {branch} (msg.MessageType == "{est.str()}") {{\n'
                    f"                return update_{est.str()}(msg, warn);\n"
                    f"            }}\n"
                )
        return ret_str

    @classmethod
    def update_functions(cls, value: int) -> str:
        """Generate JavaScript update functions for enabled types."""
        ret_str = ""
        for est in EventStreamTypes:
            if est.value & value:
                ret_str += _UPDATE_FUNCTIONS[est] + "\n"
        return ret_str


_UPDATE_FUNCTIONS = {
    EventStreamTypes.GRID: """
        function replaceGridRows(grid, data, rows, key) {
            if (!Array.isArray(rows)) throw Error("Invalid grid snapshot");
            const jqx = (...args) => grid.jqxGrid(...args);
            const paging = jqx("pageable") && jqx("getpaginginformation");
            const scroll = jqx("scrollposition");
            const cells = jqx("selectionmode").includes("cell");
            const selected = cells ? jqx("getselectedcells") :
                jqx("getselectedrowindexes").map(rowindex => ({rowindex}));
            const saved = selected.map(({rowindex, datafield}) =>
                ({id: data[rowindex]?.[key], field: datafield}));

            // Preserve the adapter's array identity. A plain rebind clears
            // filters and sorting. "filter" alone loses the actual sort order.
            if (saved.length) jqx("clearselection", false, false);
            data.length = 0;
            for (const row of rows) data.push(row);
            jqx("updatebounddata", "sort");

            if (saved.length) {
                const indices = new Map();
                rows.forEach((row, i) => {
                    const id = row[key];
                    if (id != null) indices.set(id, indices.has(id) ? null : i);
                });
                const keep = saved.filter(({id}) => indices.get(id) != null);
                if (cells) {
                    for (const {id, field} of keep) jqx("selectcell", indices.get(id), field);
                } else {
                    // selectrow asynchronously scrolls to the bound index.
                    jqx({selectedrowindexes: keep.map(({id}) => indices.get(id))});
                }
            }
            if (paging) {
                const current = jqx("getpaginginformation");
                const page = Math.min(paging.pagenum, current.pagescount - 1);
                if (page >= 0 && page !== current.pagenum) jqx("gotopage", page);
            }
            const now = jqx("scrollposition");
            if (now.top !== scroll.top || now.left !== scroll.left) {
                jqx("scrolloffset", scroll.top, scroll.left);
            }
        }

        function update_grid(msg) {
            let { GridName, UpdateId, Rows } = msg;
            let dataArr = window["data" + GridName];
            if (document.getElementById("grid" + GridName)?.flapiPaged) {
                throw Error("Cannot stream to server-paged grid " + GridName);
            }
            if (streamOptions.snapshotFeed) {
                return replaceGridRows($("#grid"+GridName), dataArr, Rows, UpdateId);
            }
            for (let i = 0; i < Rows.length; i++) {
                let row = Rows[i];
                let doDelete = row.IsEmpty === 'DELETE';
                let found = dataArr.findIndex(d => msg.Revision === undefined
                    ? d[UpdateId] == row[UpdateId]
                    : d[UpdateId] === row[UpdateId]);
                if (doDelete) {
                    if (found >= 0) {
                        dataArr.splice(found, 1);
                    }
                }
                else {
                    if (found == -1) {
                        dataArr.push(row);
                    }
                    else {
                        dataArr[found] = row;
                    }
                }
            }
            if (window.flapiEditors?.has(GridName)) return;
            $("#grid"+GridName).jqxGrid('updatebounddata', 'cells');
        }
""",
    EventStreamTypes.TREE_GRID: """        function update_tree_grid(msg) {
            const tree = $("#grid" + msg.GridName);
            if (streamOptions.snapshotFeed || msg.Snapshot === true) {
                const apply = tree.data("flapiSnapshot");
                if (typeof apply !== "function") {
                    throw Error("Unknown tree grid: " + msg.GridName);
                }
                apply(msg.Rows, msg.UpdateId);
                return;
            }
            for (const row of msg.Rows) {
                const key = row[msg.UpdateId];
                if (key == null || !tree.jqxTreeGrid("getRow", key)) continue;
                for (const [field, value] of Object.entries(row)) {
                    if (field !== msg.UpdateId) {
                        tree.jqxTreeGrid("setCellValue", key, field, value);
                    }
                }
            }
        }
""",
    EventStreamTypes.DIV: """        function update_div(msg) {
            document.getElementById(msg.DivId).innerHTML = msg.Html;
        }
""",
    EventStreamTypes.LINE_PLOT: """        function update_line_plot(msg, warn) {
            let graphDiv = document.getElementById(msg.PlotName);
            let graph = graphDiv.data;
            let points = msg.Points;
            let xVals = [];
            let yVals = [];
            let traceList = [];
            for (let l = 0; l < points.length; l++) {
                let point = points[l];
                let trace = graph.findIndex(e => e.name == point.name);
                if (trace < 0) {
                    const error = new Error("Unknown plot trace: " + point.name);
                    if (!warn) throw error;
                    warn(error);
                    continue;
                }
                let valIndex = traceList.findIndex(e => e == trace);
                if (valIndex == -1) {
                    traceList.push(trace);
                    xVals.push([point.x]);
                    yVals.push([point.y]);
                }
                else {
                    xVals[valIndex].push(point.x);
                    yVals[valIndex].push(point.y);
                }
            }
            if (!traceList.length) return;
            const updated = Plotly.extendTraces(graphDiv, {x:xVals, y:yVals}, traceList,
                                msg.MaxPoints);
            let maxWidth = msg.MaxWidth || 500;
            let currleft = -1;
            let currright = -1;
            for (let t = 0; t < graph.length; t++) {
                if (graph[t].x.length >= maxWidth) {
                    currleft = Math.max(currleft, new Date(graph[t].x[graph[t].x.length-maxWidth]));
                }
                currright = Math.max(currright, new Date(graph[t].x[graph[t].x.length-1]));
            }
            if (currleft != -1) {
                return Promise.resolve(updated).then(() =>
                    Plotly.relayout(graphDiv, {xaxis: {range: [currleft, currright]}})
                );
            }
            return updated;
        }
""",
    EventStreamTypes.OHLC_PLOT: """        function update_ohlc_plot(msg, warn) {
            let graphDiv = document.getElementById(msg.PlotName);
            let graph = graphDiv.data;
            let points = msg.Points;
            let xVals = [], openVals = [], highVals = [], lowVals = [], closeVals = [];
            let traceList = [];
            for (let l = 0; l < points.length; l++) {
                let point = points[l];
                let trace = graph.findIndex(e => e.name == point.name);
                if (trace < 0) {
                    const error = new Error("Unknown plot trace: " + point.name);
                    if (!warn) throw error;
                    warn(error);
                    continue;
                }
                let valIndex = traceList.findIndex(e => e == trace);
                if (valIndex == -1) {
                    traceList.push(trace);
                    xVals.push([point.x]);
                    openVals.push([point.open]);
                    highVals.push([point.high]);
                    lowVals.push([point.low]);
                    closeVals.push([point.close]);
                }
                else {
                    xVals[valIndex].push(point.x);
                    openVals[valIndex].push(point.open);
                    highVals[valIndex].push(point.high);
                    lowVals[valIndex].push(point.low);
                    closeVals[valIndex].push(point.close);
                }
            }
            if (!traceList.length) return;
            const updated = Plotly.extendTraces(graphDiv,{
                x:xVals, open:openVals, high:highVals, low:lowVals, close:closeVals
            }, traceList, msg.MaxPoints);
            let maxWidth = msg.MaxWidth || 500;
            let currleft = -1;
            let currright = -1;
            for (let t = 0; t < graph.length; t++) {
                if (graph[t].x.length >= maxWidth) {
                    currleft = Math.max(currleft, new Date(graph[t].x[graph[t].x.length-maxWidth]));
                }
                currright = Math.max(currright, new Date(graph[t].x[graph[t].x.length-1]));
            }
            if (currleft != -1) {
                return Promise.resolve(updated).then(() =>
                    Plotly.relayout(graphDiv, {xaxis: {range: [currleft, currright]}})
                );
            }
            return updated;
        }
""",
}


_STREAM_CLIENT = (
    Path(__file__).with_name("stream_client.js").read_text(encoding="utf-8")
)


class EventStream:
    """Manages a queue of events for a single client connection."""

    unique_id: str
    max_size: int
    event_queue: queue.Queue
    subscriptions: list[str]
    is_dead: bool = False
    _lock: threading.Lock
    _esm: EventStreamManager

    def __init__(
        self,
        esm: EventStreamManager,
        unique_id: str,
        subscriptions: list[str] | str | None = None,
        max_size: int = 50,
    ):
        if isinstance(subscriptions, str):
            subscriptions = [subscriptions]
        self._esm = esm
        self.subscriptions = subscriptions if subscriptions else []
        self.unique_id = unique_id
        self.max_size = max_size
        self.last_poll = time.monotonic()
        self.event_queue: queue.Queue = queue.Queue()
        self._waiting = 0
        self._sequence = 0
        self._sent = 0
        self._lock = threading.Lock()

    def add_event(
        self,
        event: dict[str, Any] | str,
        idx: int,
        always_alive: bool = False,
    ) -> bool:
        """Queue a pre-encoded broadcast or a directly supplied event."""
        if not isinstance(event, str):
            event = json.dumps(event, allow_nan=False)
        with self._lock:
            if self.is_dead:
                return False
            if not idx:
                self._waiting += 1
            if self._waiting >= self.max_size and not always_alive:
                self.is_dead = True
                return False
            self._sequence += 1
            self.event_queue.put((self._sequence, idx == 0, event))
            return True

    def stream(self) -> Generator[str, None, None]:
        """Emit SSE IDs per subscription, keeping publisher payloads intact."""
        # Servers wait for open responses to finish before returning.
        while not self.is_dead and not is_shutting_down():
            self.last_poll = time.monotonic()
            try:
                sequence, first, event = self.event_queue.get(timeout=1.0)
            except queue.Empty:
                message = (
                    f"id: {self.unique_id}:{self._sent}\n"
                    "event: heartbeat\ndata: {}\n\n"
                )
            else:
                with self._lock:
                    if first:
                        self._waiting -= 1
                    self._sent = sequence
                self.event_queue.task_done()
                message = (
                    f"id: {self.unique_id}:{sequence}\ndata: {event}\n\n"
                )
            try:
                yield message
            except GeneratorExit:
                # Robyn closes the generator on a native worker. Letting
                # GeneratorExit escape can stop debugpy on a normal disconnect.
                return

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, EventStream):
            return False
        return self.unique_id == other.unique_id

    def __hash__(self) -> int:
        return hash(self.unique_id)


class EventStreamManager:
    """Manages multiple EventStreams and subscriptions for SSE.

    Example usage:
        esm = EventStreamManager(
            "MyStream",
            EventStreamTypes.GRID | EventStreamTypes.DIV,
            subscribe_func=on_subscribe,
            unsubscribe_func=on_unsubscribe,
            include_pause=True,
        )

        # In your endpoint:
        stream_address = esm.get_stream_address("ticker1")
        js = esm.javascript(stream_address)
        html = esm.html()

        # From a data thread:
        esm.broadcast_event("ticker1", {"MessageType": "div", ...})
    """

    name: str
    subscribe_func: Callable[[Iterable[str]], None] | None
    unsubscribe_func: Callable[[Iterable[str]], None] | None
    stream_types: int
    streams: dict[str, EventStream]
    subscriptions: dict[str, set[EventStream]]
    modes: int
    include_pause: bool
    _lock: threading.Lock
    _sub_lock: threading.Lock
    _registered: bool = False

    def __init__(
        self,
        name: str,
        modes: int = EventStreamTypes.DIV,
        subscribe_func: Callable[[Iterable[str]], None] | None = None,
        unsubscribe_func: Callable[[Iterable[str]], None] | None = None,
        include_pause: bool = True,
        *,
        on_disconnect: str = "continue",
        stale_after: float = 10,
        reconnect_grace: float | None = None,
        max_pending: int = 10000,
        snapshot_feed: bool = False,
    ):
        """Create an EventStreamManager.

        Args:
            name: Unique name for this stream manager.
            modes: Bitmask of EventStreamTypes to support.
            subscribe_func: Called when new tickers are subscribed.
            unsubscribe_func: Called when tickers are unsubscribed.
            include_pause: Include pause/resume button in HTML.
            on_disconnect: "continue", "freeze" or "reload".
            stale_after: Seconds of silence before reporting a stale feed.
            reconnect_grace: Seconds to wait for proven continuity after a
                disconnect. Defaults to stale_after for verified pages and
                zero otherwise. Set zero for immediate policy enforcement.
            max_pending: Limit on queued browser updates during pause/replay.
            snapshot_feed: Each event replaces the complete display.
                Subscribe on connection and recover on the next snapshot
                after gaps. Leave false for deltas and append-only plots.
        """
        if on_disconnect not in ("continue", "freeze", "reload"):
            raise ValueError(
                "on_disconnect must be continue, freeze or reload"
            )
        if not math.isfinite(stale_after) or stale_after <= 1:
            raise ValueError("stale_after must exceed the 1 second heartbeat")
        if type(max_pending) is not int or max_pending < 1:
            raise ValueError("max_pending must be a positive integer")
        if reconnect_grace is not None and (
            not math.isfinite(reconnect_grace) or reconnect_grace < 0
        ):
            raise ValueError("reconnect_grace must be finite and nonnegative")
        self.reconnect_grace = reconnect_grace
        self.on_disconnect = on_disconnect
        self.stale_after = stale_after
        self.max_pending = max_pending
        if snapshot_feed and modes & (
            EventStreamTypes.LINE_PLOT | EventStreamTypes.OHLC_PLOT
        ):
            raise ValueError("Append-only plots cannot use snapshot_feed")
        self.snapshot_feed = snapshot_feed
        self.name = name
        self.subscribe_func = subscribe_func
        self.unsubscribe_func = unsubscribe_func
        self.modes = modes
        self.include_pause = include_pause
        self.streams = {}
        self.subscriptions = {}
        self._lock = threading.Lock()
        self._sub_lock = threading.Lock()
        self._registered = False

    def register(self, flapi_app: FlapiApp) -> None:
        """Register the streaming endpoint with the FlapiApp.

        Must be called after ionbus_flapi.initialize() and before serve().
        """
        from ionbus_flapi.routing import prepare_url

        if self._registered:
            return

        endpoint_path = prepare_url(f"/_{self.name}_streaming")

        if flapi_app.server_type() == "Robyn":
            from ionbus_flapi.response import wrap_robyn_func

            handler = wrap_robyn_func(
                self.name, self._robyn_stream_func, flapi_app.executor
            )
            flapi_app.app.add_route("GET", endpoint_path, handler)
        elif hasattr(flapi_app.app, "add_url_rule"):
            # Flask
            flapi_app.app.add_url_rule(
                endpoint_path,
                f"{self.name}_stream",
                self._flask_stream_func,
            )
        else:
            from fastapi import Header  # noqa: PLC0415 - optional backend

            # FastAPI - use explicit query parameters
            esm_ref = self  # Capture reference for closure

            @flapi_app.app.get(endpoint_path)
            def stream_endpoint(
                id: str | None = None,
                tickers: str | None = None,
                last_event_id: str | None = Header(default=None),
            ):
                return esm_ref._get_streaming_response(
                    id, tickers, use_fastapi=True, last_event_id=last_event_id
                )

        workers = _current_workers()
        if workers is None:
            # Standalone streams have no registered group to own a worker.
            threading.Thread(
                target=self._expire_idle_streams, daemon=True
            ).start()
        else:
            workers.periodic(
                f"expire_{self.name}",
                self._expire_once,
                self._poll_interval,
                run_immediately=False,
            )
        self._registered = True
        logger.info(
            f"Registered EventStreamManager '{self.name}' at {endpoint_path}"
        )

    def _find_stream(
        self,
        unique_id: str | None,
        tickers: str | None,
        last_event_id: str | None = None,
    ) -> EventStream | None:
        # EventSource reconnects to the original ticker-only URL. Resume
        # only a live subscription for the same ordered list of tickers.
        if self.snapshot_feed:
            match = re.fullmatch(
                r"([0-9a-f]{32}):[0-9]+", last_event_id or ""
            )
            if not unique_id and match:
                unique_id = match[1]
        with self._lock:
            stream = self.streams.get(unique_id) if unique_id else None
            if (
                stream
                and self.snapshot_feed
                and (
                    stream.is_dead
                    or stream.subscriptions != (tickers or "").split(",")
                )
            ):
                stream = None
        if stream is None and tickers:
            new_id = self.create_stream(tickers.split(","))
            with self._lock:
                stream = self.streams.get(new_id)
        return stream

    def _robyn_stream_func(self):
        from robyn import Response

        from ionbus_flapi.request import get_request_context
        from ionbus_flapi.response import EventStreamResponse

        request = get_request_context()
        stream = self._find_stream(
            request.args.get("id"),
            request.args.get("tickers"),
            request.headers.get("last-event-id"),
        )
        if stream is None:
            return Response(404, {}, body="Stream not found")
        return EventStreamResponse(stream.stream())

    _poll_interval = 5
    _idle_timeout = 30

    def _expire_idle_streams(self) -> None:
        """Expire abandoned streams on all backends, including idle feeds."""
        stop = get_shutdown_event()
        while not stop.wait(self._poll_interval):
            self._expire_once()

    def _expire_once(self) -> None:
        cutoff = time.monotonic() - self._idle_timeout
        with self._lock:
            stale = {s for s in self.streams.values() if s.last_poll < cutoff}
            for stream in stale:
                stream.is_dead = True
        if stale:
            self._cleanup_dead_streams(stale)

    def _flask_stream_func(self):
        """Flask view function to stream events."""
        from flask import request

        unique_id = request.args.get("id")
        tickers_param = request.args.get("tickers")
        return self._get_streaming_response(
            unique_id,
            tickers_param,
            last_event_id=request.headers.get("Last-Event-ID"),
        )

    def _get_streaming_response(
        self,
        unique_id: str | None,
        tickers_param: str | None,
        use_fastapi: bool = False,
        last_event_id: str | None = None,
    ):
        """Get streaming response for Flask or FastAPI."""
        event_stream = self._find_stream(
            unique_id, tickers_param, last_event_id
        )
        if event_stream is None:
            if use_fastapi:
                from fastapi.responses import PlainTextResponse

                return PlainTextResponse("Stream not found", status_code=404)
            else:
                from flask import Response

                return Response("Stream not found", status=404)

        if use_fastapi:
            from fastapi.responses import StreamingResponse

            headers = {
                "Cache-Control": "no-cache",
                "X-Accel-Buffering": "no",
                "Connection": "keep-alive",
                "Access-Control-Allow-Origin": "*",
            }
            return StreamingResponse(
                event_stream.stream(),
                media_type="text/event-stream",
                headers=headers,
            )
        else:
            from flask import Response

            # Note: Connection header is hop-by-hop, forbidden by WSGI/PEP 3333
            headers = {
                "Cache-Control": "no-cache",
                "X-Accel-Buffering": "no",
                "Access-Control-Allow-Origin": "*",
            }
            return Response(
                event_stream.stream(),
                mimetype="text/event-stream",
                headers=headers,
            )

    def get_stream_address(self, tickers: str | list[str]) -> str:
        """Reserve a stream at render time unless sending fresh snapshots."""
        from ionbus_flapi.routing import prepare_url

        if isinstance(tickers, str):
            tickers = [tickers]
        if self.snapshot_feed:
            if not tickers or not all(tickers):
                raise ValueError("snapshot_feed requires a ticker")
            if any("," in ticker for ticker in tickers):
                raise ValueError("Ticker names cannot contain commas")
            # All three backends create a subscription for a ticker-only
            # URL. The client learns its generation from the first SSE ID.
            query = urlencode({"tickers": ",".join(tickers)})
            return prepare_url(f"/_{self.name}_streaming?{query}")
        unique_id = self.create_stream(tickers)
        ticker_param = ",".join(tickers)
        return prepare_url(
            f"/_{self.name}_streaming?id={unique_id}&tickers={ticker_param}"
        )

    def create_stream(self, tickers: str | list[str]) -> str:
        """Create a new EventStream and return its unique ID."""
        unique_id = uuid4().hex
        if isinstance(tickers, str):
            tickers = [tickers]
        with self._lock:
            event_stream = EventStream(self, unique_id, tickers)
            self.streams[unique_id] = event_stream
            for ticker in tickers:
                self.subscriptions.setdefault(ticker, set()).add(event_stream)
        self._call_subscribe_func_if_needed(tickers)
        return unique_id

    def broadcast_event(
        self,
        ticker: str | None,
        events: dict[str, Any] | list[dict[str, Any]],
    ) -> None:
        """Broadcast events to all streams subscribed to the ticker.

        Args:
            ticker: The ticker/channel to broadcast to, or None for all.
            events: Single event dict or list of event dicts.
        """
        if not isinstance(events, list):
            events = [events]
        # Validate the entire batch before consuming any sequence numbers.
        encoded = [json.dumps(event, allow_nan=False) for event in events]
        dead_streams: set[EventStream] = set()
        with self._lock:
            if ticker:
                stream_collection = self.subscriptions.get(ticker)
                if stream_collection is None:
                    return
            else:
                stream_collection = set(self.streams.values())
            for es in stream_collection:
                for idx, event in enumerate(encoded):
                    if not es.add_event(event, idx):
                        dead_streams.add(es)

        if dead_streams:
            self._cleanup_dead_streams(dead_streams)

    def _cleanup_dead_streams(self, dead_streams: set[EventStream]) -> None:
        """Clean up dead streams and their subscriptions."""
        no_longer_wanted: set[str] = set()
        with self._sub_lock:
            with self._lock:
                for ds in dead_streams:
                    if ds.unique_id in self.streams:
                        del self.streams[ds.unique_id]
                    for ticker in ds.subscriptions:
                        ticker_set = self.subscriptions.get(ticker)
                        if not ticker_set or ds not in ticker_set:
                            continue
                        ticker_set.remove(ds)
                        if not ticker_set:
                            no_longer_wanted.add(ticker)
                            del self.subscriptions[ticker]

            if self.unsubscribe_func and no_longer_wanted:
                self.unsubscribe_func(no_longer_wanted)

    def has_subscriptions(self) -> bool:
        """Check if there are any active subscriptions."""
        with self._lock:
            return bool(self.subscriptions)

    def get_subscribed_tickers(self) -> list[str]:
        """Get list of currently subscribed tickers."""
        with self._lock:
            return list(self.subscriptions.keys())

    def javascript(self, stream_address: str) -> str:
        """Get JavaScript code for receiving and processing events.

        Args:
            stream_address: The stream URL from get_stream_address().

        Returns:
            JavaScript code to include in your page.
        """
        query = parse_qs(urlsplit(stream_address).query)
        options = {
            "snapshotFeed": self.snapshot_feed,
            "generation": query.get("id", [None])[0],
            "policy": self.on_disconnect,
            "timeout": self.stale_after * 1000,
            "grace": (
                None
                if self.reconnect_grace is None
                else self.reconnect_grace * 1000
            ),
            "limit": self.max_pending,
        }
        address = json.dumps(stream_address).replace("<", r"\u003c")
        settings = json.dumps(options).replace("<", r"\u003c")
        return f"""
            const streamOptions = {settings};
            const eventSource = new EventSource({address});
            function applyMessage(msg, warn) {{
                {EventStreamTypes.message_type_lines(self.modes)}
                throw new Error("Unknown MessageType: " + msg.MessageType);
            }}
            {EventStreamTypes.update_functions(self.modes)}
            {_STREAM_CLIENT}
            watchStream(eventSource, applyMessage, streamOptions);
        """

    def html(self) -> str:
        """Always display stream health, even on pages without pause."""
        pause = (
            '<button type="button" id="pauseStream">Pause</button> '
            if self.include_pause
            else ""
        )
        return (
            f'<div class="stream-controls">{pause}'
            '<span id="streamStatus" role="status">Starting live page…</span> '
            "<noscript>Enable JavaScript to see live updates.</noscript>"
            '<button type="button" id="reloadStream" hidden>Reload</button>'
            "</div>"
        )

    def _call_subscribe_func_if_needed(self, tickers: Iterable[str]) -> None:
        """Call subscribe_func for new tickers."""
        if isinstance(tickers, str):
            tickers = [tickers]
        with self._sub_lock:
            with self._lock:
                current = set(self.subscriptions.keys())
                new_tickers = [t for t in tickers if t and t not in current]
            if new_tickers and self.subscribe_func:
                for ticker in new_tickers:
                    self.subscribe_func(ticker)
