"""Context-local request and app state (async-safe via contextvars)."""
from __future__ import annotations

from contextvars import ContextVar
from typing import Any

_current_request: ContextVar[Any] = ContextVar("velox_current_request", default=None)
_current_app: ContextVar[Any] = ContextVar("velox_current_app", default=None)
_current_g: ContextVar[dict[str, Any] | None] = ContextVar("velox_current_g", default=None)


class _LocalProxy:
    def __init__(self, getter):
        object.__setattr__(self, "_getter", getter)

    def _get_current(self) -> Any:
        obj = object.__getattribute__(self, "_getter")()
        if obj is None:
            raise RuntimeError("Working outside of Velox request/application context.")
        return obj

    def __getattr__(self, name: str) -> Any:
        return getattr(self._get_current(), name)

    def __setattr__(self, name: str, value: Any) -> None:
        setattr(self._get_current(), name, value)

    def __getitem__(self, key: Any) -> Any:
        return self._get_current()[key]

    def __setitem__(self, key: Any, value: Any) -> None:
        self._get_current()[key] = value

    def __repr__(self) -> str:
        try:
            return repr(self._get_current())
        except RuntimeError:
            return "<VeloxLocalProxy unbound>"


class _GStore(dict):
    def __getattr__(self, name: str) -> Any:
        try:
            return self[name]
        except KeyError as exc:
            raise AttributeError(name) from exc

    def __setattr__(self, name: str, value: Any) -> None:
        self[name] = value


request: Any = _LocalProxy(_current_request.get)
current_app: Any = _LocalProxy(_current_app.get)
g: Any = _LocalProxy(_current_g.get)


def push_context(app: Any, req: Any):
    t_app = _current_app.set(app)
    t_req = _current_request.set(req)
    t_g = _current_g.set(_GStore())
    return (t_app, t_req, t_g)


def pop_context(tokens) -> None:
    t_app, t_req, t_g = tokens
    _current_app.reset(t_app)
    _current_request.reset(t_req)
    _current_g.reset(t_g)
