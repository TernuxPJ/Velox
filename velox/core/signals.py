"""Lightweight synchronous & async signal dispatcher (Blinker parity)."""
from __future__ import annotations

import inspect
from collections import defaultdict
from typing import Any, Callable


class Signal:
    """Named pub/sub event channel supporting per-sender subscriptions."""

    def __init__(self, name: str, doc: str = ""):
        self.name = name
        self.doc = doc
        self._receivers: dict[Any, list[Callable[..., Any]]] = defaultdict(list)

    def connect(self, receiver: Callable[..., Any] | None = None, *, sender: Any = None):
        def _register(fn: Callable[..., Any]) -> Callable[..., Any]:
            if fn not in self._receivers[sender]:
                self._receivers[sender].append(fn)
            return fn

        return _register(receiver) if receiver is not None else _register

    def disconnect(self, receiver: Callable[..., Any], *, sender: Any = None) -> None:
        if receiver in self._receivers.get(sender, []):
            self._receivers[sender].remove(receiver)

    def send(self, sender: Any = None, **kwargs: Any) -> list[tuple[Callable[..., Any], Any]]:
        results: list[tuple[Callable[..., Any], Any]] = []
        targets = list(self._receivers.get(None, []))
        if sender is not None:
            targets.extend(self._receivers.get(sender, []))
        for fn in targets:
            results.append((fn, fn(sender, **kwargs)))
        return results

    async def send_async(self, sender: Any = None, **kwargs: Any) -> list[tuple[Callable[..., Any], Any]]:
        results: list[tuple[Callable[..., Any], Any]] = []
        targets = list(self._receivers.get(None, []))
        if sender is not None:
            targets.extend(self._receivers.get(sender, []))
        for fn in targets:
            res = fn(sender, **kwargs)
            if inspect.isawaitable(res):
                res = await res
            results.append((fn, res))
        return results


class SignalNamespace:
    """Registry of named Signal instances."""

    def __init__(self) -> None:
        self._signals: dict[str, Signal] = {}

    def signal(self, name: str, doc: str = "") -> Signal:
        if name not in self._signals:
            self._signals[name] = Signal(name, doc)
        return self._signals[name]


signals = SignalNamespace()
request_started = signals.signal("request-started")
request_finished = signals.signal("request-finished")
got_request_exception = signals.signal("got-request-exception")
