"""Three dependent daily extracts. Only read pickles in a trusted directory."""

from __future__ import annotations

import logging
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from pathlib import Path
from threading import Lock
from uuid import uuid4

import pandas as pd

from ionbus_flapi import is_shutting_down
from ionbus_utils.cache_utils import cache_filename, save_cache

LOG = logging.getLogger(__name__)
STAGES = {3: "positions", 4: "prices", 5: "valuation"}
SYMBOLS = ["AAPL", "MSFT", "AMZN"]
DAY = timedelta(days=1)


def schedule(now: datetime) -> tuple[date, int, datetime]:
    """Before 03:00 yesterday is still the latest available business date."""
    day = now.date() if now.hour >= 3 else now.date() - DAY
    due = min(now.hour, 5) if day == now.date() else 5
    if due == 5:
        return day, due, datetime.combine(day + DAY, time(3), now.tzinfo)
    return day, due, datetime.combine(day, time(due + 1), now.tzinfo)


def build(
    day: date, hour: int, previous: pd.DataFrame | None
) -> pd.DataFrame:
    """Replace the synthetic sources here with the expensive queries."""
    if hour == 3:
        frame = pd.DataFrame(
            {"Symbol": SYMBOLS, "Shares": [100 + day.day, 75, 40]}
        )
    elif previous is None:
        raise ValueError("A later stage requires the previous stage")
    elif hour == 4:
        frame = previous.assign(Close=[185.0, 415.2, 178.3])
    else:
        frame = previous.assign(
            Value=(previous.Shares * previous.Close).round(2)
        )
    frame.attrs = {
        "day": day,
        "hour": hour,
        "revision": uuid4().hex,
        "parent": (
            previous.attrs["revision"] if previous is not None else None
        ),
    }
    return frame


def restore(directory: Path, day: date, due: int) -> pd.DataFrame | None:
    """Read only the contiguous chain for this day, never mix revisions."""
    previous = None
    for hour, name in STAGES.items():
        if hour > due:
            break
        path = cache_filename(name, day, directory=directory)
        try:
            frame = pd.read_pickle(path)
            columns = ["Symbol", "Shares", "Close", "Value"][: hour - 1]
            parent = (
                previous.attrs["revision"] if previous is not None else None
            )
            if not (
                isinstance(frame, pd.DataFrame)
                and frame.attrs.get("day") == day
                and frame.attrs.get("hour") == hour
                and isinstance(frame.attrs.get("revision"), str)
                and frame.attrs["revision"]
                and frame.attrs.get("parent") == parent
                and list(frame) == columns
                and frame.Symbol.tolist() == SYMBOLS
                and all(
                    pd.api.types.is_numeric_dtype(frame[c])
                    for c in columns[1:]
                )
                and not frame.isna().any().any()
                and (
                    previous is None or frame[list(previous)].equals(previous)
                )
            ):
                raise ValueError("Invalid stage or mismatched predecessor")
        except FileNotFoundError:
            break
        except Exception:
            LOG.warning("Ignoring invalid cache %s", path, exc_info=True)
            break
        previous = frame
    return previous


@dataclass(frozen=True)
class Snapshot:
    frame: pd.DataFrame
    note: str
    next_run: datetime


class DailyData:
    """One writer publishes complete snapshots without locking during I/O."""

    def __init__(self, directory: Path, clock: Callable[[], datetime]):
        self.directory = directory
        self.clock = clock
        self.lock = Lock()
        self.snapshot: Snapshot | None = None
        self.failures = 0

    def initialize_data(self) -> datetime | None:
        now = self.clock()
        try:
            result = self._advance(now)
            if result is None:
                return None
        except Exception:
            # Cold startup needs usable data. A running server can keep its
            # last good snapshot and try again without a tight retry loop.
            if self.snapshot is None:
                raise
            LOG.exception("Daily refresh failed")
            self.failures += 1
            delay = min(60, 5 * 2 ** min(self.failures - 1, 4))
            failed_at = self.clock()
            boundary = schedule(failed_at)[2]
            retry = datetime.fromtimestamp(
                min(failed_at.timestamp() + delay * 60, boundary.timestamp()),
                now.tzinfo,
            )
            result = Snapshot(
                self.snapshot.frame,
                "Refresh failed. Keeping prior data.",
                retry,
            )
        else:
            self.failures = 0
        with self.lock:
            self.snapshot = result
        return result.next_run

    def _advance(self, now: datetime) -> Snapshot | None:
        day, due, following = schedule(now)
        frame = self.snapshot.frame if self.snapshot else None
        if frame is None:
            frame = restore(self.directory, day, due)
            if frame is None:
                frame = restore(self.directory, day - DAY, 5)
            if frame is not None:
                if frame.attrs["day"] == day and frame.attrs["hour"] == due:
                    return Snapshot(frame, "Warm cache", following)
                # Only the first call may return overdue data without doing work.
                return Snapshot(frame, "Catching up in the background", now)

        if frame is not None and frame.attrs["day"] != day:
            frame = None
        if self.failures:
            # A prior attempt may have saved one expensive stage before
            # the next source failed. Resume from that checkpoint.
            checkpoint = restore(self.directory, day, due)
            if checkpoint is not None and (
                frame is None
                or checkpoint.attrs["hour"] > frame.attrs["hour"]
            ):
                frame = checkpoint
        completed = frame.attrs["hour"] if frame is not None else 2
        rebuilt = []
        saved = True
        for hour in range(completed + 1, due + 1):
            # Finish the current checkpoint before honoring shutdown.
            if self.snapshot is not None and is_shutting_down():
                return None
            name = STAGES[hour]
            frame = build(day, hour, frame)
            rebuilt.append(name)
            try:
                self.directory.mkdir(mode=0o700, parents=True, exist_ok=True)
                save_cache(frame, name, day, directory=self.directory)
            except OSError:
                LOG.exception("Could not persist %s", name)
                saved = False
        note = "Built " + ", ".join(rebuilt) if rebuilt else "Already current"
        if not saved:
            note += " (cache write failed)"
        return Snapshot(frame, note, following)
