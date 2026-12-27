"""Optional integrity checks for complete, keyed, live DataFrames."""

from __future__ import annotations

import datetime as dt
import json
import math
import struct
import time
import zlib

import numpy as np
import pandas as pd

MAX_SAFE_INTEGER = 2**53 - 1


def _wire_value(value):
    if pd.isna(value):
        return None
    if isinstance(value, (dt.datetime, pd.Timestamp, np.datetime64)):
        stamp = pd.Timestamp(value)
        if stamp.tzinfo is None:
            stamp = stamp.tz_localize("UTC")
        return stamp.tz_convert("UTC").isoformat().replace("+00:00", "Z")
    if isinstance(value, dt.date):
        return value.isoformat()
    if isinstance(value, np.generic):
        value = value.item()
    if isinstance(value, (int, float)):
        if not math.isfinite(value) or abs(value) > MAX_SAFE_INTEGER:
            raise ValueError("Number outside verified grid range")
    elif not isinstance(value, str):
        raise TypeError("Use strings or integer minor units for other types")
    return value


def frame_records(frame: pd.DataFrame) -> list[dict]:
    """Serialize both initial and changed rows with consistent nulls and UTC."""
    if not frame.columns.is_unique or not all(
        isinstance(col, str) for col in frame.columns
    ):
        raise ValueError("Verified grids require unique string column names")
    return [
        dict(zip(frame.columns, map(_wire_value, row)))
        for row in frame.itertuples(index=False, name=None)
    ]


def _canonical(value):
    # JSON distinguishes strings, nulls and booleans. Encode numbers as
    # binary64 so 1 and 1.0 agree without decimal formatting differences.
    if type(value) in (int, float):
        return [struct.pack(">d", value or 0).hex()]
    return value


def frame_checksum(frame: pd.DataFrame, *, key: str) -> dict:
    """Return RowCount and CRC32 over the transmitted columns, ignoring order.

    Keys must be unique strings or safe integers. CRC32 detects accidental
    divergence and is not an authentication mechanism.
    """
    if key not in frame.columns:
        raise ValueError("Missing verification key")
    records = frame_records(frame)
    columns = sorted(frame.columns, key=lambda col: col.encode("utf-16-be"))
    keys = [row[key] for row in records]
    if any(type(k) not in (str, int) for k in keys):
        raise ValueError("Verification keys must be strings or integers")
    if len(set(keys)) != len(keys) or len({type(k) for k in keys}) > 1:
        raise ValueError("Verification keys must be unique and of one type")

    def order(row):
        value = row[key]
        return value.encode("utf-16-be") if isinstance(value, str) else value

    records.sort(key=order)
    rows = [[_canonical(row[col]) for col in columns] for row in records]
    payload = json.dumps(
        [columns, rows], ensure_ascii=False, separators=(",", ":")
    )
    return {
        "RowCount": len(rows),
        "Checksum": f"{zlib.crc32(payload.encode()):08x}",
    }


class FrameVerification:
    """Count batches and elapsed seconds for one publisher table."""

    def __init__(
        self,
        *,
        every_seconds: float | None = None,
        every_updates: int | None = None,
    ):
        if every_seconds is None and every_updates is None:
            raise ValueError("Specify every_seconds or every_updates")
        if every_seconds is not None and (
            not math.isfinite(every_seconds) or every_seconds <= 0
        ):
            raise ValueError("every_seconds must be finite and positive")
        if every_updates is not None and (
            type(every_updates) is not int or every_updates < 1
        ):
            raise ValueError("every_updates must be a positive integer")
        self.every_seconds = every_seconds
        self.every_updates = every_updates
        self._last = time.monotonic()
        self._count = 0

    def due(self, *, idle: bool = False) -> bool:
        """Call once per batch, or with idle=True to check time alone."""
        now = time.monotonic()
        if not idle:
            self._count += 1
        if (
            self.every_updates is not None
            and self._count >= self.every_updates
        ) or (
            self.every_seconds is not None
            and now - self._last >= self.every_seconds
        ):
            self._last = now
            self._count = 0
            return True
        return False
