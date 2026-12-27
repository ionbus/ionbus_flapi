"""Delivery metadata belongs to one subscription, never to the publisher."""

import queue
from unittest.mock import patch

import pytest

from ionbus_flapi.event_stream import EventStreamManager


def test_independent_sequences_and_idle_heartbeat():
    manager = EventStreamManager("updates")
    left = manager.create_stream("left")
    right = manager.create_stream("right")
    stream = manager.streams[left]
    events = stream.stream()
    payload = {"MessageType": "div"}
    manager.broadcast_event("right", payload)
    manager.broadcast_event(None, [payload, payload])
    assert next(events) == f'id: {left}:1\ndata: {{"MessageType": "div"}}\n\n'
    assert next(events).startswith(f"id: {left}:2\n")
    with patch.object(stream.event_queue, "get", side_effect=queue.Empty):
        assert (
            next(events) == f"id: {left}:2\nevent: heartbeat\ndata: {{}}\n\n"
        )
    manager.broadcast_event("left", payload)
    assert next(events).startswith(f"id: {left}:3\n")
    assert next(manager.streams[right].stream()).startswith(
        f"id: {right}:1\n"
    )
    assert payload == {"MessageType": "div"}


def test_slow_client_reconnect_gets_new_generation():
    manager = EventStreamManager("updates")
    original = manager.create_stream("ticker")
    stream = manager.streams[original]
    stream.max_size = 3
    manager.broadcast_event("ticker", [{}, {}])
    manager.broadcast_event("ticker", {})
    events = stream.stream()
    next(events)
    next(events)
    manager.broadcast_event("ticker", {})
    assert not stream.is_dead
    manager.broadcast_event("ticker", {})
    assert stream.is_dead
    assert original not in manager.streams
    with pytest.raises(StopIteration):
        next(events)
    replacement = manager._find_stream(original, "ticker")
    assert replacement.unique_id != original
    manager.broadcast_event("ticker", {})
    assert next(replacement.stream()).startswith(
        f"id: {replacement.unique_id}:1\n"
    )


@pytest.mark.parametrize(
    "options",
    [
        {"on_disconnect": "unknown"},
        {"max_pending": 0},
        {"max_pending": 2.5},
        {"stale_after": 1},
        {"stale_after": float("nan")},
    ],
)
def test_invalid_options(options):
    with pytest.raises(ValueError):
        EventStreamManager("updates", **options)
