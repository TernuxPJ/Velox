"""Zero-server in-process sync & async test client for Velox apps."""
from __future__ import annotations

import json
from typing import Any
from urllib.parse import urlencode

from ..http.request import Request
from ..http.response import Response


class VeloxTestClient:
    """Dispatches simulated HTTP requests directly into a Velox app with cookie persistence."""

    def __init__(self, app: Any):
        self.app = app
        self.cookies: dict[str, str] = {}

    def _build_request(
        self,
        method: str,
        path: str,
        *,
        query: dict[str, Any] | None = None,
        json_body: Any = None,
        data: dict[str, Any] | bytes | str | None = None,
        headers: dict[str, str] | None = None,
        remote_addr: str = "127.0.0.1",
    ) -> Request:
        hdrs = {k.lower(): v for k, v in (headers or {}).items()}
        qs = ""
        if "?" in path:
            path, qs = path.split("?", 1)
        if query:
            extra = urlencode(query)
            qs = f"{qs}&{extra}" if qs else extra
        body = b""
        if json_body is not None:
            body = json.dumps(json_body).encode("utf-8")
            hdrs.setdefault("content-type", "application/json")
        elif isinstance(data, dict):
            body = urlencode(data).encode("utf-8")
            hdrs.setdefault("content-type", "application/x-www-form-urlencoded")
        elif isinstance(data, str):
            body = data.encode("utf-8")
        elif isinstance(data, bytes):
            body = data
        if self.cookies and "cookie" not in hdrs:
            hdrs["cookie"] = "; ".join(f"{k}={v}" for k, v in self.cookies.items())
        return Request(method=method, path=path, query_string=qs, headers=hdrs, body=body, remote_addr=remote_addr)

    def _capture_cookies(self, resp: Response) -> None:
        for hdr in resp._cookies:
            pair = hdr.split(";", 1)[0]
            if "=" in pair:
                k, v = pair.split("=", 1)
                if "max-age=0" in hdr.lower():
                    self.cookies.pop(k.strip(), None)
                else:
                    self.cookies[k.strip()] = v.strip()

    def open(self, method: str, path: str, **kw: Any) -> Response:
        req = self._build_request(method, path, **kw)
        resp = self.app.dispatch_request(req)
        self._capture_cookies(resp)
        return resp

    async def open_async(self, method: str, path: str, **kw: Any) -> Response:
        req = self._build_request(method, path, **kw)
        resp = await self.app.dispatch_request_async(req)
        self._capture_cookies(resp)
        return resp

    def get(self, path: str, **kw: Any) -> Response:
        return self.open("GET", path, **kw)

    def post(self, path: str, **kw: Any) -> Response:
        return self.open("POST", path, **kw)

    def put(self, path: str, **kw: Any) -> Response:
        return self.open("PUT", path, **kw)

    def patch(self, path: str, **kw: Any) -> Response:
        return self.open("PATCH", path, **kw)

    def delete(self, path: str, **kw: Any) -> Response:
        return self.open("DELETE", path, **kw)
