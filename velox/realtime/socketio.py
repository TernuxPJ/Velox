"""Real-time Event & Room Broker (Flask-SocketIO parity)."""
from __future__ import annotations

from collections import defaultdict
from typing import Any, Callable


class Realtime:
    def __init__(self, app: Any = None):
        self._handlers: dict[str, list[Callable[..., Any]]] = defaultdict(list)
        self._rooms: dict[str, set[str]] = defaultdict(set)
        self.emitted: list[dict[str, Any]] = []
        if app is not None:
            app.extensions["realtime"] = self

    def on(self, event: str):
        def decorator(fn: Callable[..., Any]) -> Callable[..., Any]:
            self._handlers[event].append(fn)
            return fn
        return decorator

    def join_room(self, room: str, sid: str) -> None:
        self._rooms[room].add(sid)

    def leave_room(self, room: str, sid: str) -> None:
        self._rooms[room].discard(sid)

    def room_members(self, room: str) -> set[str]:
        return set(self._rooms.get(room, set()))

    def emit(self, event: str, data: Any = None, *, room: str | None = None) -> list[Any]:
        record = {"event": event, "data": data, "room": room, "targets": sorted(self._rooms.get(room, set())) if room else ["*"]}
        self.emitted.append(record)
        return [fn(data) for fn in self._handlers.get(event, [])]
