"""Sliding-window per-IP / per-key Rate Limiter (Flask-Limiter parity)."""
from __future__ import annotations

import functools
import threading
import time
from collections import defaultdict
from typing import Any, Callable

from ..core.context import request
from ..core.exceptions import abort


class RateLimiter:
    def __init__(self, app: Any = None, *, default_limit: int = 120, window_seconds: int = 60, max_keys: int = 50_000):
        self.default_limit = default_limit
        self.window_seconds = window_seconds
        self.max_keys = max_keys
        self._hits: dict[str, list[float]] = defaultdict(list)
        self._lock = threading.Lock()
        if app is not None:
            self.init_app(app)

    def init_app(self, app: Any) -> None:
        app.extensions["limiter"] = self

    def _prune_stale(self, now: float) -> None:
        if len(self._hits) <= self.max_keys:
            return
        cutoff = now - self.window_seconds
        stale = [k for k, ts in self._hits.items() if not ts or ts[-1] <= cutoff]
        for k in stale:
            self._hits.pop(k, None)

    def check(self, key: str, max_hits: int, window_seconds: int) -> tuple[bool, int]:
        now = time.monotonic()
        cutoff = now - window_seconds
        with self._lock:
            self._prune_stale(now)
            recent = [t for t in self._hits[key] if t > cutoff]
            if len(recent) >= max_hits:
                retry_after = max(1, int(recent[0] + window_seconds - now) + 1)
                self._hits[key] = recent
                return False, retry_after
            recent.append(now)
            self._hits[key] = recent
            return True, 0

    def limit(self, max_hits: int, per_seconds: int = 60, *, key_func: Callable[[], str] | None = None):
        def decorator(fn: Callable[..., Any]) -> Callable[..., Any]:
            @functools.wraps(fn)
            def wrapper(*args: Any, **kwargs: Any) -> Any:
                key = key_func() if key_func else f"{fn.__name__}:{request.remote_addr}"
                ok, retry_after = self.check(key, max_hits, per_seconds)
                if not ok:
                    abort(429, "Rate limit exceeded.", headers={"Retry-After": str(retry_after)})
                return fn(*args, **kwargs)
            return wrapper
        return decorator
