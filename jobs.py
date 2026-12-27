"""Small, process-local background jobs. Ownership comes from the app."""

from __future__ import annotations

import logging
import secrets
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, replace
from typing import Callable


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

    def __init__(self, workers=2, capacity=100, ttl=600):
        if capacity < 1 or ttl <= 0:
            raise ValueError("Expected positive capacity and lifetime")
        self._pool = ThreadPoolExecutor(max_workers=workers)
        self._lock = threading.Lock()
        self._jobs: dict[tuple[str, str], Job] = {}
        self._capacity = capacity
        self._ttl = ttl

    def _expire(self):
        now = time.monotonic()
        for key, job in list(self._jobs.items()):
            if job.expires is not None and job.expires <= now:
                del self._jobs[key]

    def get(self, owner: str, job_id: str) -> Job | None:
        """Unknown, expired and other users' jobs are indistinguishable."""
        with self._lock:
            self._expire()
            return self._jobs.get((owner, job_id))

    def submit(self, owner: str, work: Callable) -> str:
        if not isinstance(owner, str) or not owner.strip():
            raise ValueError("An owner is required")
        job_id = secrets.token_urlsafe(18)
        key = owner, job_id
        with self._lock:
            self._expire()
            if len(self._jobs) >= self._capacity:
                raise RuntimeError("Job capacity reached")
            self._jobs[key] = Job(job_id)
            try:
                self._pool.submit(self._run, key, work)
            except RuntimeError:
                del self._jobs[key]
                raise
        return job_id

    def _run(self, key, work):
        def progress(percent: int, message: str):
            if not isinstance(percent, int) or not 0 <= percent <= 100:
                raise ValueError("Invalid percentage")
            with self._lock:
                self._jobs[key] = Job(key[1], "running", percent, message)

        progress(0, "Starting")
        try:
            result = work(progress)
            job = Job(key[1], "complete", 100, "Ready", result)
        except Exception:
            logging.getLogger(__name__).exception("Job %s failed", key[1])
            job = Job(key[1], "failed", message="Report failed")
        with self._lock:
            self._jobs[key] = replace(
                job, expires=time.monotonic() + self._ttl
            )

    def shutdown(self):
        self._pool.shutdown()
