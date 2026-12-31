"""Bind background work to the endpoint group that registers it."""

from __future__ import annotations

import logging
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

from ionbus_utils.threading_utils import (
    BackgroundThread,
    ManagedTask,
    ManagedThread,
    SchedulerClosed,
    ThreadManager,
    TimerScheduler,
)

_initializing_group: ContextVar[str | None] = ContextVar(
    "flapi_initializing_group", default=None
)


@dataclass(frozen=True)
class ModuleWorkers:
    """Keep this handle for later lookups from endpoints or callbacks."""

    module: str

    def _name(self, name: str) -> str:
        if not name.strip() or "." in name:
            raise ValueError(
                "Supply a nonempty local worker name without dots"
            )
        return f"{self.module}.{name}"

    def register(
        self,
        name: str,
        func: Callable[..., Any] | ManagedTask,
        /,
        *args: Any,
        **kwargs: Any,
    ) -> ManagedThread:
        """Start one function or ManagedTask."""
        return ThreadManager.register(self._name(name), func, *args, **kwargs)

    def periodic(
        self,
        name: str,
        func: Callable[..., Any] | ManagedTask,
        interval: float | timedelta,
        **options: Any,
    ) -> BackgroundThread:
        """Start a periodic worker with BackgroundThread scheduling options."""
        return BackgroundThread(self._name(name), func, interval, **options)

    def scheduler(
        self, name: str, *, use_timezones: bool | None = None
    ) -> TimerScheduler:
        """Create a dedicated timer queue for this module."""
        return TimerScheduler(self._name(name), use_timezones=use_timezones)

    def get(
        self, name: str
    ) -> ManagedThread | BackgroundThread | TimerScheduler:
        """Look up one worker by its local name."""
        return ThreadManager.get(self._name(name))

    def stop(self, name: str) -> None:
        """Request cooperative cancellation of one worker."""
        ThreadManager.stop(self._name(name))


def _current_workers() -> ModuleWorkers | None:
    module = _initializing_group.get()
    return ModuleWorkers(module) if module else None


def module_workers() -> ModuleWorkers:
    """Capture the registered group name during endpoint initialization."""
    workers = _current_workers()
    if workers is None:
        raise RuntimeError(
            "Call module_workers() during endpoint group initialization"
        )
    return workers


@contextmanager
def _module_context(group: str) -> Iterator[None]:
    token = _initializing_group.set(group)
    try:
        yield
    finally:
        _initializing_group.reset(token)


def _start_data(
    group: str, initialize_data: Callable[[], datetime | None]
) -> None:
    """Run startup inline. Only a requested successor needs a worker."""
    def run() -> datetime | None:
        when = initialize_data()
        if when is not None and not isinstance(when, datetime):
            raise TypeError(
                f"{group}.initialize_data must return a datetime or None"
            )
        return when

    first = run()
    if first is None:
        return

    timer = module_workers().scheduler("initialize_data")

    def refresh() -> None:
        with _module_context(group):
            try:
                following = run()
                if following is None:
                    timer.stop_after_current()
                else:
                    schedule(following)
            except (Exception, SystemExit):
                # The timer records and logs the failure. No successor exists.
                logging.getLogger(__name__).error(
                    "%s.initialize_data failed. No further calls will run.",
                    group,
                )
                timer.stop()
                raise

    def schedule(when: datetime) -> None:
        try:
            timer.call_at(when, refresh)
        except SchedulerClosed:
            # A shutdown or module stop can race a returning callback.
            return

    try:
        schedule(first)
    except Exception:
        timer.stop()
        timer.join()
        ThreadManager.unregister(timer.name)
        raise
