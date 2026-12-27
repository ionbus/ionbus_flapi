"""Exercise the collaborative protocol without starting a browser or proxy."""

import shutil
import sqlite3
import subprocess
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from ionbus_flapi import FrameComponent, frame_checksum
from ionbus_flapi.examples.Grids import collaborative as demo


def edit(value, old=100, revision=0, field="Quantity"):
    return {
        "id": "AAPL",
        "field": field,
        "old": old,
        "new": value,
        "revision": revision,
        "actor": "untrusted",
    }


def test_two_users(monkeypatch):
    manager = Mock()
    grid = demo.SharedGrid(manager)
    request = SimpleNamespace(args={}, authenticated_user="bob")
    monkeypatch.setattr(demo, "get_request_context", lambda: request)
    request.json = edit(150.2)
    first = grid.save()["change"]
    assert first["new"] == 150 and first["actor"] == "bob"
    request.authenticated_user = "george"
    request.json = edit(200)
    assert grid.save()["conflict"] == first
    request.json = edit(190, old=180, field="Target")
    assert grid.save()["ok"]
    request.json = edit(200, 150, 1)
    last = grid.save()["change"]
    assert last["actor"] == "george" and last["revision"] == 3
    assert manager.broadcast_event.call_count == 3
    name, event = manager.broadcast_event.call_args.args
    assert name == "memory" and event["Change"] == last
    frame, history = grid.stores[name].snapshot()
    assert history[-1] == last
    assert (
        event["Checksum"] == frame_checksum(frame, key="Symbol")["Checksum"]
    )
    assert event["Rows"] == [
        {"Symbol": "AAPL", "Quantity": 200, "Target": 190}
    ]
    request.json = {**edit(25, 15), "id": "IBM"}
    assert not grid.save()["ok"]
    request.authenticated_user = None
    request.json = edit(300, 200, 3)
    assert not grid.save()["ok"]
    assert manager.broadcast_event.call_count == 3
    grid.close()


def test_disk_transaction(tmp_path):
    path = tmp_path / "state.db"
    first = demo.Positions(path)
    first.commit("bob", edit(150))
    first.db.close()
    second = demo.Positions(path)
    assert second.commit("george", edit(200))["conflict"]["actor"] == "bob"
    second.db.execute("""
        CREATE TRIGGER fail BEFORE INSERT ON history
        BEGIN SELECT RAISE(ABORT,'reject'); END;
    """)
    with pytest.raises(sqlite3.IntegrityError):
        second.commit("george", edit(200, 150, 1))
    rows, history = second.snapshot()
    assert rows.iloc[0].Quantity == 150 and len(history) == 1
    second.db.close()


def test_requires_explicit_verified_stream():
    store = demo.Positions()
    frame, _ = store.snapshot()
    store.db.close()
    options = {
        "name": "Shared",
        "editable": True,
        "save_endpoint": "/save",
        "update_id": "Symbol",
        "collaborative": True,
    }
    with pytest.raises(ValueError, match="verify_key"):
        FrameComponent(frame, **options)
    grid = FrameComponent(frame, **options, verify_key="Symbol")
    with pytest.raises(ValueError, match="include_pause"):
        grid.get_document_ready_js()


@pytest.mark.skipif(not shutil.which("node"), reason="Requires Node.js")
def test_browser_drafts():
    root = Path(__file__).resolve().parents[1]
    subprocess.run(
        ["node", str(root / "tests/shared_editor.js")], check=True, cwd=root
    )


def test_activity_after_reload_and_transaction_ids(tmp_path):
    path = tmp_path / "history.db"
    store = demo.Positions(path)
    assert not store.commit("bob", {**edit(200), "transaction_id": []})["ok"]
    store.commit("bob", edit(190, old=180, field="Target"))
    base = 0
    for i in range(52):
        tx = f"{i:032x}"
        result = store.commit(
            "george", {**edit(101 + i, 100 + i, base), "transaction_id": tx}
        )
        assert result["change"]["transaction_id"] == tx
        base = result["change"]["revision"]
    store.db.close()
    store = demo.Positions(path)
    _, latest = store.snapshot()
    history = store.page_history(latest)
    assert history[0]["field"] == "Target"
    assert [c["revision"] for c in history[-50:]] == list(range(4, 54))
    store.db.close()
