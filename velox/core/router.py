"""Fast typed URL router supporting <int:id>, <float:x>, <slug:s>, <path:p>."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Callable

CONVERTERS: dict[str, tuple[str, Callable[[str], Any]]] = {
    "string": (r"[^/]+", str),
    "int": (r"-?\d+", int),
    "float": (r"-?\d+(?:\.\d+)?", float),
    "slug": (r"[A-Za-z0-9_-]+", str),
    "uuid": (r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}", str),
    "path": (r".+", str),
}

_PARAM_RE = re.compile(r"<(?:(?P<conv>[a-z]+):)?(?P<name>[A-Za-z_][A-Za-z0-9_]*)>")


@dataclass
class Route:
    rule: str
    endpoint: str
    handler: Callable[..., Any]
    methods: set[str]
    regex: re.Pattern[str]
    converters: dict[str, Callable[[str], Any]] = field(default_factory=dict)


class Router:
    """Compiles route patterns into regex matchers and resolves endpoints."""

    def __init__(self) -> None:
        self.routes: list[Route] = []

    def add(self, rule: str, handler: Callable[..., Any], *, methods: list[str] | set[str] | None = None, endpoint: str | None = None) -> Route:
        norm = "/" + rule.lstrip("/") if rule else "/"
        if len(norm) > 1 and norm.endswith("/"):
            norm = norm.rstrip("/")
        convs: dict[str, Callable[[str], Any]] = {}
        pos = 0
        parts: list[str] = ["^"]
        for m in _PARAM_RE.finditer(norm):
            parts.append(re.escape(norm[pos : m.start()]))
            conv_name = m.group("conv") or "string"
            name = m.group("name")
            pattern, caster = CONVERTERS.get(conv_name, CONVERTERS["string"])
            parts.append(f"(?P<{name}>{pattern})")
            convs[name] = caster
            pos = m.end()
        parts.append(re.escape(norm[pos:]))
        parts.append("/?$")
        method_set = {m.upper() for m in (methods or ["GET"])}
        if "GET" in method_set:
            method_set.add("HEAD")
        route = Route(
            rule=norm,
            endpoint=endpoint or handler.__name__,
            handler=handler,
            methods=method_set,
            regex=re.compile("".join(parts)),
            converters=convs,
        )
        self.routes.append(route)
        return route

    def match(self, path: str, method: str) -> tuple[Route | None, dict[str, Any], set[str]]:
        norm = "/" + path.lstrip("/") if path else "/"
        if len(norm) > 1 and norm.endswith("/"):
            norm = norm.rstrip("/")
        allowed: set[str] = set()
        for route in self.routes:
            m = route.regex.match(norm)
            if not m:
                continue
            if method.upper() in route.methods:
                params = {k: route.converters[k](v) for k, v in m.groupdict().items()}
                return route, params, route.methods
            allowed.update(route.methods)
        return None, {}, allowed

    def url_for(self, endpoint: str, **values: Any) -> str:
        for route in self.routes:
            if route.endpoint == endpoint:
                url = route.rule
                for k, v in values.items():
                    val_str = str(v)
                    url = re.sub(rf"<(?:[a-z]+:)?{re.escape(k)}>", lambda _, s=val_str: s, url)
                return url
        raise KeyError(f"Unknown Velox endpoint: {endpoint}")
