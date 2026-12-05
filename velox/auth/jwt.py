"""Pure-Python HS256 JWT Authentication & Refresh Manager (Flask-JWT-Extended parity)."""
from __future__ import annotations

import base64
import functools
import hashlib
import hmac
import json
import time
from typing import Any, Callable

from ..core.context import g, request
from ..core.exceptions import abort


def _b64e(b: bytes) -> str:
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode("ascii")


def _b64d(s: str) -> bytes:
    return base64.urlsafe_b64decode((s + "=" * (-len(s) % 4)).encode("ascii"))


class JWTManager:
    def __init__(self, app: Any = None, *, secret_key: str | None = None, access_ttl: int = 3600, refresh_ttl: int = 86400 * 7):
        self._secret = secret_key
        self.access_ttl = access_ttl
        self.refresh_ttl = refresh_ttl
        self.revoked_jti: set[str] = set()
        if app is not None:
            self.init_app(app)

    def init_app(self, app: Any) -> None:
        if not self._secret:
            self._secret = app.secret_key
        app.extensions["jwt"] = self

    def encode(self, subject: str, *, claims: dict[str, Any] | None = None, ttl: int | None = None, token_type: str = "access") -> str:
        now = int(time.time())
        exp = now + (ttl if ttl is not None else (self.refresh_ttl if token_type == "refresh" else self.access_ttl))
        header = {"alg": "HS256", "typ": "JWT"}
        payload = {"sub": subject, "iat": now, "exp": exp, "type": token_type, **(claims or {})}
        h_seg = _b64e(json.dumps(header, separators=(",", ":")).encode())
        p_seg = _b64e(json.dumps(payload, separators=(",", ":")).encode())
        sig = hmac.new((self._secret or "velox").encode(), f"{h_seg}.{p_seg}".encode(), hashlib.sha256).digest()
        return f"{h_seg}.{p_seg}.{_b64e(sig)}"

    def decode(self, token: str) -> dict[str, Any]:
        parts = token.split(".")
        if len(parts) != 3:
            abort(401, "Malformed JWT.")
        h_seg, p_seg, sig_seg = parts
        expected = _b64e(hmac.new((self._secret or "velox").encode(), f"{h_seg}.{p_seg}".encode(), hashlib.sha256).digest())
        if not hmac.compare_digest(sig_seg, expected):
            abort(401, "Invalid JWT signature.")
        payload = json.loads(_b64d(p_seg).decode("utf-8"))
        if int(payload.get("exp", 0)) < int(time.time()):
            abort(401, "JWT has expired.")
        if payload.get("jti") and payload["jti"] in self.revoked_jti:
            abort(401, "JWT has been revoked.")
        return payload

    def required(self, fn: Callable[..., Any]) -> Callable[..., Any]:
        @functools.wraps(fn)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            auth = request.get_header("authorization")
            if not auth.lower().startswith("bearer "):
                abort(401, "Missing Bearer token.")
            g.jwt_claims = self.decode(auth[7:].strip())
            g.current_identity = g.jwt_claims.get("sub")
            return fn(*args, **kwargs)
        return wrapper
