"""Small, process-local background jobs. Ownership comes from the app."""

from __future__ import annotations

import logging
import threading
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, replace

from ionbus_utils.general import timestamped_unique_id


class JobError(Exception):
    """An application error whose message is safe to show to the owner."""


class JobUnavailable(RuntimeError):
    """No work accepted. The message is safe to display."""


@dataclass(frozen=True)
class Job:
    id: str
    state: str = "queued"
    percent: int = 0
    message: str = "Queued"
    result: object = None
    expires: float | None = None


class JobStore:
    """Run work(progress) in a bounded pool and retain completed jobs briefly."""

    def __init__(
        self,
        workers: int = 2,
        capacity: int = 100,
        ttl: float = 600,
        *,
        per_owner: int | None = None,
    ) -> None:
        if (
            capacity < 1
            or ttl <= 0
            or (per_owner is not None and per_owner < 1)
        ):
            raise ValueError("Expected positive limits and lifetime")
        self._pool = ThreadPoolExecutor(max_workers=workers)
        self._lock = threading.Lock()
        self._jobs: dict[tuple[str, str], Job] = {}
        self._capacity = capacity
        self._per_owner = per_owner
        self._ttl = ttl
        self._stopping = False

    def _expire(self) -> None:
        now = time.monotonic()
        for key, job in list(self._jobs.items()):
            if job.expires is not None and job.expires <= now:
                del self._jobs[key]

    def get(self, owner: str, job_id: str) -> Job | None:
        """Unknown, expired and other users' jobs are indistinguishable."""
        with self._lock:
            self._expire()
            return self._jobs.get((owner, job_id))

    def submit(
        self, owner: str, work: Callable[[Callable[[int, str], None]], object]
    ) -> str:
        if not isinstance(owner, str) or not owner.strip():
            raise ValueError("An owner is required")
        job_id = timestamped_unique_id()
        key = owner, job_id
        with self._lock:
            if self._stopping:
                raise JobUnavailable("Server shutting down")
            self._expire()
            if len(self._jobs) >= self._capacity:
                raise JobUnavailable("Job capacity reached. Try again later.")
            if (
                self._per_owner is not None
                and sum(user == owner for user, _ in self._jobs)
                >= self._per_owner
            ):
                raise JobUnavailable(
                    "Your job limit was reached. Try again later."
                )
            self._jobs[key] = Job(job_id)
            try:
                self._pool.submit(self._run, key, work)
            except RuntimeError:
                del self._jobs[key]
                raise
        return job_id

    def _run(self, key, work):
        def progress(percent: int, message: str) -> None:
            with self._lock:
                current = self._jobs.get(key)
                if current is None or current.expires is not None:
                    return
                if self._stopping:
                    raise JobError("Server shutting down")
                if type(percent) is not int or not 0 <= percent <= 100:
                    raise ValueError("Invalid percentage")
                self._jobs[key] = Job(key[1], "running", percent, message)

        # A worker may have dequeued this task just before shutdown.
        with self._lock:
            if self._stopping:
                return
            self._jobs[key] = Job(key[1], "running", message="Starting")

        job = Job(key[1], "failed", message="Job failed")
        try:
            result = work(progress)
            job = Job(key[1], "complete", 100, "Ready", result)
        except JobError as error:
            job = replace(job, message=str(error) or job.message)
        except Exception:
            logging.getLogger(__name__).exception("Job %s failed", key[1])
        finally:
            with self._lock:
                self._jobs[key] = replace(
                    job, expires=time.monotonic() + self._ttl
                )

    def shutdown(self) -> None:
        """Cancel queued tasks. Running work stops at its next progress call."""
        with self._lock:
            self._stopping = True
            for key, job in self._jobs.items():
                if job.state == "queued":
                    self._jobs[key] = replace(
                        job,
                        state="failed",
                        message="Server shutting down",
                        expires=time.monotonic() + self._ttl,
                    )
        self._pool.shutdown(cancel_futures=True)
