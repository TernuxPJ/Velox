"""Background Task Queue with status & result tracking (Flask-RQ parity)."""
from __future__ import annotations

import concurrent.futures
import secrets
import threading
from dataclasses import dataclass
from typing import Any, Callable


@dataclass
class Job:
    id: str
    status: str = "queued"
    result: Any = None
    error: str | None = None


class TaskQueue:
    def __init__(self, app: Any = None, *, workers: int = 4):
        self.pool = concurrent.futures.ThreadPoolExecutor(max_workers=workers)
        self.jobs: dict[str, Job] = {}
        self._lock = threading.Lock()
        if app is not None:
            app.extensions["tasks"] = self

    def enqueue(self, fn: Callable[..., Any], *args: Any, **kwargs: Any) -> Job:
        job = Job(id=secrets.token_hex(8), status="running")
        with self._lock:
            self.jobs[job.id] = job

        def _runner():
            try:
                job.result = fn(*args, **kwargs)
                job.status = "finished"
            except Exception as exc:
                job.error = str(exc)
                job.status = "failed"
            return job.result

        job._future = self.pool.submit(_runner)  # type: ignore[attr-defined]
        return job

    def wait(self, job: Job, timeout: float = 10.0) -> Any:
        fut = getattr(job, "_future", None)
        if fut is not None:
            return fut.result(timeout=timeout)
        return job.result

    def shutdown(self, wait: bool = True) -> None:
        self.pool.shutdown(wait=wait)
