"""One shared, dated cache. Only load files in a trusted private directory."""

from __future__ import annotations

import logging
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta
from pathlib import Path
from tempfile import NamedTemporaryFile

import pandas as pd

from ionbus_flapi import (
    FlapiPage,
    FrameComponent,
    HtmlComponent,
    get_config,
    register_endpoint,
    register_shutdown_callback,
)


def load(directory: Path, today: date) -> tuple[pd.DataFrame, str]:
    day = today - timedelta(days=max(0, today.weekday() - 4))
    path = directory / "opening.pkl.gz"
    try:
        frame = pd.read_pickle(path, compression="gzip")
        if (
            isinstance(frame, pd.DataFrame)
            and frame.attrs.get("date") == day
            and frame.attrs.get("loaded")
            and list(frame.columns) == ["Symbol", "Opening"]
            and frame.Symbol.tolist() == ["AAPL", "MSFT", "AMZN"]
            and frame.Opening.notna().all()
        ):
            return frame, "Warm cache"
    except FileNotFoundError:
        pass
    except Exception:
        # A truncated old cache is a miss. Keep it until replacement succeeds.
        logging.getLogger(__name__).warning("Unreadable cache", exc_info=True)

    time.sleep(5)
    frame = pd.DataFrame(
        {
            "Symbol": ["AAPL", "MSFT", "AMZN"],
            "Opening": [185.0, 415.20, 178.30],
        }
    )
    frame.attrs.update(
        date=day, loaded=datetime.now().isoformat(timespec="seconds")
    )
    try:
        save(directory, path, frame)
    except OSError:
        logging.getLogger(__name__).warning("Cache not saved", exc_info=True)
        return frame, "Fresh load · cache not saved"
    return frame, "Fresh load"


def save(directory: Path, path: Path, frame: pd.DataFrame) -> None:
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    for stale in directory.glob("opening-*.tmp"):
        try:
            if stale.stat().st_mtime < time.time() - 86400:
                stale.unlink(missing_ok=True)
        except OSError:
            logging.getLogger(__name__).warning("Could not remove %s", stale)
    with NamedTemporaryFile(
        dir=directory, prefix="opening-", suffix=".tmp", delete=False
    ) as temp:
        staging = Path(temp.name)
    try:
        frame.to_pickle(staging, compression="gzip")
        staging.replace(path)
    finally:
        staging.unlink(missing_ok=True)


def register() -> None:
    directory = Path(
        get_config(
            "example_cache_dir",
            ".flapi-cache",
        )
    )
    pool = ThreadPoolExecutor(max_workers=1)

    def initialize_prices():
        try:
            return load(directory, date.today())
        except Exception:
            logging.getLogger(__name__).exception("Opening load failed")
            raise

    future = pool.submit(initialize_prices)
    register_shutdown_callback(pool.shutdown)

    def opening():
        if not future.done():
            objects = [
                HtmlComponent(
                    "<p>Loading opening prices…</p>"
                    "<script>setTimeout(()=>location.reload(),1000)</script>"
                )
            ]
        elif future.exception():
            objects = [
                HtmlComponent(
                    "<p>Opening load failed. Check the server cache directory "
                    "and restart.</p>"
                )
            ]
        else:
            frame, source = future.result()
            objects = [
                HtmlComponent(
                    f"<p>{source} for {frame.attrs['date']}. "
                    f"Loaded {frame.attrs['loaded']}.</p>"
                ),
                FrameComponent(
                    frame,
                    name="Opening",
                    format_dict={
                        "Symbol": {"width": 140},
                        "Opening": {"width": 160, "cellsformat": "C2"},
                    },
                ),
            ]
        return FlapiPage(
            title="Reuse a startup cache across restarts",
            intro_markdown="""
                A background worker looks for opening prices for the latest weekday.
                **Fresh load** simulates a five-second query while other pages stay
                available. Restart with the same cache to see **Warm cache** and
                the original load time. Reloading this page only reads the result.
            """,
            objects=objects,
        )

    register_endpoint(
        "LiveData",
        "opening",
        opening,
        ep_description="Load prices in the background and reuse a dated cache.",
    )
