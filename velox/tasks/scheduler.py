"""Interval Background Job Scheduler (Flask-APScheduler parity)."""
from __future__ import annotations

import threading
import time
from dataclasses import dataclass
from typing import Any, Callable


@dataclass
class ScheduledJob:
    id: str
    func: Callable[..., Any]
    interval_seconds: float
    last_run: float = 0.0
    runs: int = 0
    last_error: str | None = None


class Scheduler:
    def __init__(self, app: Any = None):
        self.jobs: dict[str, ScheduledJob] = {}
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        if app is not None:
            app.extensions["scheduler"] = self

    def add_job(self, job_id: str, func: Callable[..., Any], *, seconds: float) -> ScheduledJob:
        job = ScheduledJob(id=job_id, func=func, interval_seconds=max(0.0, float(seconds)))
        with self._lock:
            self.jobs[job_id] = job
        return job

    def add_cron(self, expr: str, func: Callable[..., Any], *, job_id: str | None = None) -> ScheduledJob:
        parts = expr.strip().split()
        mins = int(parts[0][2:]) if parts and parts[0].startswith("*/") and parts[0][2:].isdigit() else 1
        return self.add_job(job_id or f"cron:{func.__name__}", func, seconds=max(1, mins) * 60)

    def run_pending(self) -> list[str]:
        now = time.monotonic()
        ran: list[str] = []
        with self._lock:
            snapshot = list(self.jobs.values())
        for job in snapshot:
            if job.last_run == 0.0 or (now - job.last_run) >= job.interval_seconds:
                try:
                    job.func()
                    job.last_error = None
                except Exception as exc:
                    job.last_error = str(exc)
                finally:
                    job.last_run = now
                    job.runs += 1
                    ran.append(job.id)
        return ran

    def start(self, poll_seconds: float = 0.25) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._stop.clear()

        def _loop():
            while not self._stop.is_set():
                self.run_pending()
                self._stop.wait(poll_seconds)

        self._thread = threading.Thread(target=_loop, daemon=True, name="velox-scheduler")
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
