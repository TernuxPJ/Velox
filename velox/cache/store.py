"""Memory & File TTL Cache with @cache.cached decorator (CacheLib / Flask-Caching parity)."""
from __future__ import annotations

import functools
import hashlib
import json
import os
import tempfile
import threading
import time
from pathlib import Path
from typing import Any, Callable


class MemoryCache:
    def __init__(self, default_timeout: int = 300):
        self.default_timeout = default_timeout
        self._store: dict[str, tuple[float, Any]] = {}
        self._lock = threading.Lock()

    def set(self, key: str, value: Any, timeout: int | None = None) -> None:
        ttl = self.default_timeout if timeout is None else timeout
        exp = float("inf") if ttl <= 0 else time.monotonic() + ttl
        with self._lock:
            self._store[key] = (exp, value)

    def get(self, key: str, default: Any = None) -> Any:
        with self._lock:
            entry = self._store.get(key)
            if not entry:
                return default
            exp, val = entry
            if time.monotonic() > exp:
                self._store.pop(key, None)
                return default
            return val

    def delete(self, key: str) -> None:
        with self._lock:
            self._store.pop(key, None)

    def clear(self) -> None:
        with self._lock:
            self._store.clear()


class FileCache:
    def __init__(self, directory: str | Path, default_timeout: int = 300):
        self.dir = Path(directory)
        self.dir.mkdir(parents=True, exist_ok=True)
        self.default_timeout = default_timeout

    def _path(self, key: str) -> Path:
        h = hashlib.sha256(key.encode("utf-8")).hexdigest()
        return self.dir / f"{h}.json"

    def set(self, key: str, value: Any, timeout: int | None = None) -> None:
        ttl = self.default_timeout if timeout is None else timeout
        exp = 0 if ttl <= 0 else time.time() + ttl
        payload = json.dumps({"exp": exp, "val": value})
        target = self._path(key)
        fd, tmp_path = tempfile.mkstemp(dir=self.dir, suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                fh.write(payload)
            os.replace(tmp_path, target)
        except Exception:
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)
            raise

    def get(self, key: str, default: Any = None) -> Any:
        p = self._path(key)
        if not p.is_file():
            return default
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
            if not isinstance(data, dict) or "exp" not in data or "val" not in data:
                p.unlink(missing_ok=True)
                return default
        except Exception:
            p.unlink(missing_ok=True)
            return default
        if data["exp"] and time.time() > data["exp"]:
            p.unlink(missing_ok=True)
            return default
        return data["val"]

    def delete(self, key: str) -> None:
        self._path(key).unlink(missing_ok=True)


class Cache:
    def __init__(self, app: Any = None, *, backend: Any = None, default_timeout: int = 300):
        self.backend = backend or MemoryCache(default_timeout=default_timeout)
        self.default_timeout = default_timeout
        if app is not None:
            app.extensions["cache"] = self

    def get(self, key: str, default: Any = None) -> Any:
        return self.backend.get(key, default)

    def set(self, key: str, value: Any, timeout: int | None = None) -> None:
        self.backend.set(key, value, timeout=timeout)

    def delete(self, key: str) -> None:
        self.backend.delete(key)

    def cached(self, timeout: int | None = None, key_prefix: str = "view"):
        def decorator(fn: Callable[..., Any]) -> Callable[..., Any]:
            @functools.wraps(fn)
            def wrapper(*args: Any, **kwargs: Any) -> Any:
                key = f"{key_prefix}:{fn.__name__}:{args}:{sorted(kwargs.items())}"
                hit = self.get(key)
                if hit is not None:
                    return hit
                val = fn(*args, **kwargs)
                self.set(key, val, timeout=timeout)
                return val
            return wrapper
        return decorator


class RedisCache(MemoryCache):
    """Redis-backed TTL cache when `redis` is installed; seamless MemoryCache fallback otherwise."""

    def __init__(self, url: str = "redis://localhost:6379/0", default_timeout: int = 300):
        super().__init__(default_timeout=default_timeout)
        self.url = url
        self._client = None
        try:
            import redis  # type: ignore
            self._client = redis.from_url(url)
            self._client.ping()
        except Exception:
            self._client = None

    def set(self, key: str, value: Any, timeout: int | None = None) -> None:
        if self._client is not None:
            ttl = self.default_timeout if timeout is None else timeout
            self._client.set(key, json.dumps(value), ex=ttl if ttl > 0 else None)
            return
        super().set(key, value, timeout=timeout)

    def get(self, key: str, default: Any = None) -> Any:
        if self._client is not None:
            raw = self._client.get(key)
            return json.loads(raw) if raw is not None else default
        return super().get(key, default)

    def delete(self, key: str) -> None:
        if self._client is not None:
            self._client.delete(key)
            return
        super().delete(key)
