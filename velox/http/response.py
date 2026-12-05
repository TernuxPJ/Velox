"""HTTP Response, StreamingResponse, jsonify, redirect, and send_file helpers."""
from __future__ import annotations

import json
import mimetypes
from http.cookies import SimpleCookie
from pathlib import Path
from typing import Any, Iterable

from http import HTTPStatus


class Response:
    """Standard HTTP response with cookie & header helpers."""

    def __init__(
        self,
        body: str | bytes = b"",
        status: int = 200,
        headers: dict[str, str] | None = None,
        content_type: str = "text/html; charset=utf-8",
    ):
        self.body = body.encode("utf-8") if isinstance(body, str) else bytes(body)
        self.status_code = int(status)
        self.headers: dict[str, str] = dict(headers or {})
        if not any(k.lower() == "content-type" for k in self.headers):
            self.headers["Content-Type"] = content_type
        self._cookies: list[str] = []

    @property
    def text(self) -> str:
        return self.body.decode("utf-8", errors="replace")

    @property
    def json(self) -> Any:
        return json.loads(self.text)

    @property
    def status(self) -> str:
        try:
            phrase = HTTPStatus(self.status_code).phrase
        except ValueError:
            phrase = "OK"
        return f"{self.status_code} {phrase}"

    def set_cookie(
        self,
        key: str,
        value: str,
        *,
        max_age: int | None = None,
        path: str = "/",
        httponly: bool = True,
        secure: bool = False,
        samesite: str = "Lax",
    ) -> None:
        c = SimpleCookie()
        c[key] = value
        c[key]["path"] = path
        if max_age is not None:
            c[key]["max-age"] = str(max_age)
        if httponly:
            c[key]["httponly"] = True
        if secure:
            c[key]["secure"] = True
        if samesite:
            c[key]["samesite"] = samesite
        self._cookies.append(c[key].OutputString())

    def delete_cookie(self, key: str, path: str = "/") -> None:
        self.set_cookie(key, "", max_age=0, path=path)

    def raw_headers(self) -> list[tuple[str, str]]:
        out = list(self.headers.items())
        if not any(k.lower() == "content-length" for k, _ in out):
            out.append(("Content-Length", str(len(self.body))))
        for c in self._cookies:
            out.append(("Set-Cookie", c))
        return out


class StreamingResponse(Response):
    """Chunked streaming response for SSE / large downloads."""

    def __init__(self, chunks: Iterable[bytes | str], status: int = 200, content_type: str = "text/plain; charset=utf-8"):
        collected = b"".join(c.encode("utf-8") if isinstance(c, str) else c for c in chunks)
        super().__init__(collected, status=status, content_type=content_type)


def jsonify(data: Any = None, status: int = 200, **kwargs: Any) -> Response:
    payload = kwargs if data is None and kwargs else data
    return Response(
        json.dumps(payload, ensure_ascii=False),
        status=status,
        content_type="application/json; charset=utf-8",
    )


def redirect(location: str, code: int = 302) -> Response:
    return Response(f"Redirecting to {location}", status=code, headers={"Location": location})


def send_file(path: str | Path, as_attachment: bool = False, download_name: str | None = None) -> Response:
    fp = Path(path)
    if not fp.is_file():
        from ..core.exceptions import abort
        abort(404, f"File not found: {fp.name}")
    ctype = mimetypes.guess_type(fp.name)[0] or "application/octet-stream"
    headers: dict[str, str] = {}
    if as_attachment:
        fname = download_name or fp.name
        headers["Content-Disposition"] = f'attachment; filename="{fname}"'
    return Response(fp.read_bytes(), status=200, headers=headers, content_type=ctype)


def send_from_directory(directory: str | Path, filename: str, *, as_attachment: bool = False) -> Response:
    """Safely serves a file from directory with path-traversal protection and HTTP Range (206) support."""
    from ..core.context import request as _req
    from ..core.exceptions import abort as _abort

    base = Path(directory).resolve()
    target = (base / filename.lstrip("/")).resolve()
    if not str(target).startswith(str(base)) or not target.is_file():
        _abort(404, f"File not found: {filename}")
    raw = target.read_bytes()
    total = len(raw)
    ctype = mimetypes.guess_type(target.name)[0] or "application/octet-stream"
    headers: dict[str, str] = {"Accept-Ranges": "bytes"}
    if as_attachment:
        headers["Content-Disposition"] = f'attachment; filename="{target.name}"'

    try:
        rng = _req.get_header("range")
    except RuntimeError:
        rng = ""

    if rng.startswith("bytes="):
        spec = rng[6:].split(",", 1)[0].strip()
        start_s, end_s = (spec.split("-", 1) + [""])[:2]
        start = int(start_s) if start_s else 0
        end = int(end_s) if end_s else total - 1
        end = min(end, total - 1)
        if 0 <= start <= end < total:
            chunk = raw[start : end + 1]
            headers["Content-Range"] = f"bytes {start}-{end}/{total}"
            return Response(chunk, status=206, headers=headers, content_type=ctype)
    return Response(raw, status=200, headers=headers, content_type=ctype)
