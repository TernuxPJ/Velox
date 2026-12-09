"""Unified WSGI & ASGI Request object."""
from __future__ import annotations

import json
from http.cookies import CookieError, SimpleCookie
from typing import Any
from urllib.parse import parse_qs

from .multipart import FileStorage, parse_multipart


class Request:
    """Incoming HTTP request with lazy JSON, form, query, and cookie parsing."""

    def __init__(
        self,
        method: str = "GET",
        path: str = "/",
        query_string: str = "",
        headers: dict[str, str] | None = None,
        body: bytes = b"",
        remote_addr: str = "127.0.0.1",
        scheme: str = "http",
    ):
        self.method = method.upper()
        self.path = path or "/"
        self.query_string = query_string
        self.headers = {k.lower(): v for k, v in (headers or {}).items()}
        self.data = body
        self.remote_addr = self.headers.get("x-forwarded-for", remote_addr).split(",")[0].strip() or remote_addr
        self.scheme = scheme
        self.view_args: dict[str, Any] = {}
        self.endpoint: str | None = None
        self.session: dict[str, Any] = {}
        self._json_cache: Any = None
        self._json_loaded = False
        self._mp_parsed = False
        self._mp_form: dict[str, str] = {}
        self._mp_files: dict[str, FileStorage] = {}

    @property
    def args(self) -> dict[str, str]:
        parsed = parse_qs(self.query_string, keep_blank_values=True)
        return {k: v[0] if v else "" for k, v in parsed.items()}

    @property
    def cookies(self) -> dict[str, str]:
        raw = self.headers.get("cookie", "")
        if not raw:
            return {}
        jar = SimpleCookie()
        try:
            jar.load(raw)
            return {k: m.value for k, m in jar.items()}
        except CookieError:
            parsed: dict[str, str] = {}
            for chunk in raw.split(";"):
                if "=" in chunk:
                    k, v = chunk.split("=", 1)
                    k = k.strip()
                    if k:
                        parsed[k] = v.strip()
            return parsed

    @property
    def content_type(self) -> str:
        return self.headers.get("content-type", "")

    def _ensure_multipart(self) -> None:
        if not self._mp_parsed:
            self._mp_parsed = True
            if "multipart/form-data" in self.content_type:
                self._mp_form, self._mp_files = parse_multipart(self.content_type, self.data)

    @property
    def form(self) -> dict[str, str]:
        if "multipart/form-data" in self.content_type:
            self._ensure_multipart()
            return self._mp_form
        if "application/x-www-form-urlencoded" in self.content_type:
            parsed = parse_qs(self.data.decode("utf-8", errors="replace"), keep_blank_values=True)
            return {k: v[0] if v else "" for k, v in parsed.items()}
        return {}

    @property
    def files(self) -> dict[str, FileStorage]:
        self._ensure_multipart()
        return self._mp_files

    def get_json(self, silent: bool = True) -> Any:
        if not self._json_loaded:
            self._json_loaded = True
            if self.data:
                try:
                    self._json_cache = json.loads(self.data.decode("utf-8"))
                except Exception:
                    if not silent:
                        raise
                    self._json_cache = None
        return self._json_cache

    @property
    def json(self) -> Any:
        return self.get_json(silent=True)

    def get_header(self, name: str, default: str = "") -> str:
        return self.headers.get(name.lower(), default)

    @classmethod
    def from_wsgi(cls, environ: dict[str, Any]) -> "Request":
        headers: dict[str, str] = {}
        for k, v in environ.items():
            if k.startswith("HTTP_"):
                headers[k[5:].replace("_", "-").lower()] = str(v)
        if "CONTENT_TYPE" in environ and environ["CONTENT_TYPE"]:
            headers["content-type"] = str(environ["CONTENT_TYPE"])
        if "CONTENT_LENGTH" in environ and environ["CONTENT_LENGTH"]:
            headers["content-length"] = str(environ["CONTENT_LENGTH"])
        try:
            length = max(0, int(environ.get("CONTENT_LENGTH") or 0))
        except (ValueError, TypeError):
            length = 0
        body = environ["wsgi.input"].read(length) if length > 0 and "wsgi.input" in environ else b""
        return cls(
            method=environ.get("REQUEST_METHOD", "GET"),
            path=environ.get("PATH_INFO", "/"),
            query_string=environ.get("QUERY_STRING", ""),
            headers=headers,
            body=body,
            remote_addr=environ.get("REMOTE_ADDR", "127.0.0.1"),
            scheme=environ.get("wsgi.url_scheme", "http"),
        )
