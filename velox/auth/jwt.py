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

    def _require_secret(self) -> bytes:
        if not self._secret:
            raise RuntimeError("JWTManager requires a non-empty secret_key (pass secret_key=... or call init_app(app)).")
        return self._secret.encode("utf-8")

    def encode(self, subject: str, *, claims: dict[str, Any] | None = None, ttl: int | None = None, token_type: str = "access") -> str:
        secret = self._require_secret()
        now = int(time.time())
        exp = now + (ttl if ttl is not None else (self.refresh_ttl if token_type == "refresh" else self.access_ttl))
        header = {"alg": "HS256", "typ": "JWT"}
        payload = {"sub": subject, "iat": now, "exp": exp, "type": token_type, **(claims or {})}
        h_seg = _b64e(json.dumps(header, separators=(",", ":")).encode("utf-8"))
        p_seg = _b64e(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
        sig = hmac.new(secret, f"{h_seg}.{p_seg}".encode("ascii"), hashlib.sha256).digest()
        return f"{h_seg}.{p_seg}.{_b64e(sig)}"

    def decode(self, token: str, *, expected_type: str | None = None) -> dict[str, Any]:
        secret = self._require_secret()
        if not isinstance(token, str):
            abort(401, "Malformed JWT.")
        parts = token.split(".")
        if len(parts) != 3:
            abort(401, "Malformed JWT.")
        h_seg, p_seg, sig_seg = parts
        try:
            header = json.loads(_b64d(h_seg).decode("utf-8"))
        except Exception:
            abort(401, "Malformed JWT header.")
        if not isinstance(header, dict) or header.get("alg") != "HS256":
            abort(401, "Unsupported JWT algorithm.")
        expected = _b64e(hmac.new(secret, f"{h_seg}.{p_seg}".encode("ascii"), hashlib.sha256).digest())
        if not hmac.compare_digest(sig_seg, expected):
            abort(401, "Invalid JWT signature.")
        try:
            payload = json.loads(_b64d(p_seg).decode("utf-8"))
        except Exception:
            abort(401, "Malformed JWT payload.")
        if not isinstance(payload, dict):
            abort(401, "Malformed JWT payload.")
        now = int(time.time())
        try:
            exp = int(payload["exp"])
        except (KeyError, ValueError, TypeError):
            abort(401, "JWT missing valid exp claim.")
        if exp < now:
            abort(401, "JWT has expired.")
        if "nbf" in payload:
            try:
                if int(payload["nbf"]) > now:
                    abort(401, "JWT is not yet valid.")
            except (ValueError, TypeError):
                abort(401, "Malformed JWT nbf claim.")
        if expected_type is not None and payload.get("type") != expected_type:
            abort(401, f"Invalid JWT token type; expected '{expected_type}'.")
        if payload.get("jti") and payload["jti"] in self.revoked_jti:
            abort(401, "JWT has been revoked.")
        return payload

    def required(self, fn: Callable[..., Any]) -> Callable[..., Any]:
        @functools.wraps(fn)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            auth = request.get_header("authorization")
            if not auth.lower().startswith("bearer "):
                abort(401, "Missing Bearer token.")
            g.jwt_claims = self.decode(auth[7:].strip(), expected_type="access")
            g.current_identity = g.jwt_claims.get("sub")
            return fn(*args, **kwargs)
        return wrapper
