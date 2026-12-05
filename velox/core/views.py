"""Flash messaging & Class-based MethodView (Flask parity)."""
from __future__ import annotations

from typing import Any

from .context import request
from .exceptions import abort


def flash(message: str, category: str = "message") -> None:
    """Stores a one-time flash message in the active request session."""
    flashes = list(request.session.get("_flashes") or [])
    flashes.append([category, str(message)])
    request.session["_flashes"] = flashes


def get_flashed_messages(*, with_categories: bool = False) -> list[Any]:
    """Pops and returns all pending flash messages for the current session."""
    flashes = list(request.session.pop("_flashes", []) or [])
    if with_categories:
        return [(cat, msg) for cat, msg in flashes]
    return [msg for _, msg in flashes]


class MethodView:
    """Class-based HTTP view dispatching by request.method (get/post/put/patch/delete)."""

    @classmethod
    def as_view(cls, name: str):
        def view(*args: Any, **kwargs: Any) -> Any:
            inst = cls()
            handler = getattr(inst, request.method.lower(), None)
            if handler is None:
                abort(405, f"Method {request.method} not allowed.")
            return handler(*args, **kwargs)

        view.__name__ = name
        return view
