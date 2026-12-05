"""Modular route grouping (Blueprint parity)."""
from __future__ import annotations

from typing import Any, Callable


class Blueprint:
    """Composable collection of routes and hooks mountable on a Velox app."""

    def __init__(self, name: str, url_prefix: str = ""):
        self.name = name
        self.url_prefix = url_prefix.rstrip("/")
        self._routes: list[tuple[str, Callable[..., Any], list[str], str | None]] = []
        self._before_hooks: list[Callable[..., Any]] = []
        self._after_hooks: list[Callable[..., Any]] = []

    def route(self, rule: str, methods: list[str] | None = None, endpoint: str | None = None):
        def decorator(fn: Callable[..., Any]) -> Callable[..., Any]:
            self._routes.append((rule, fn, methods or ["GET"], endpoint))
            return fn
        return decorator

    def get(self, rule: str, **kw: Any):
        return self.route(rule, methods=["GET"], **kw)

    def post(self, rule: str, **kw: Any):
        return self.route(rule, methods=["POST"], **kw)

    def put(self, rule: str, **kw: Any):
        return self.route(rule, methods=["PUT"], **kw)

    def delete(self, rule: str, **kw: Any):
        return self.route(rule, methods=["DELETE"], **kw)

    def before_request(self, fn: Callable[..., Any]) -> Callable[..., Any]:
        self._before_hooks.append(fn)
        return fn

    def after_request(self, fn: Callable[..., Any]) -> Callable[..., Any]:
        self._after_hooks.append(fn)
        return fn

    def register(self, app: Any, url_prefix: str | None = None) -> None:
        prefix = (url_prefix if url_prefix is not None else self.url_prefix).rstrip("/")
        for rule, fn, methods, endpoint in self._routes:
            full_rule = f"{prefix}/{rule.lstrip('/')}" if prefix else rule
            ep = f"{self.name}.{endpoint or fn.__name__}"
            app.router.add(full_rule, fn, methods=methods, endpoint=ep)
        app._before_request.extend(self._before_hooks)
        app._after_request.extend(self._after_hooks)
