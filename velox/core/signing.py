"""Cryptographic URL-safe signing & timed serialization (ItsDangerous parity)."""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import time
from typing import Any

from .exceptions import VeloxError


class BadSignature(VeloxError):
    """Raised when a cryptographic signature is invalid."""


class SignatureExpired(BadSignature):
    """Raised when a timed signature has exceeded max_age."""


def _b64_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64_decode(text: str) -> bytes:
    pad = "=" * (-len(text) % 4)
    return base64.urlsafe_b64decode((text + pad).encode("ascii"))


class Signer:
    """HMAC-SHA256 value signer with domain-separated salt."""

    def __init__(self, secret_key: str | bytes, salt: str = "velox.signer", sep: str = "."):
        self.secret_key = secret_key.encode("utf-8") if isinstance(secret_key, str) else secret_key
        self.salt = salt.encode("utf-8")
        self.sep = sep

    def _derive_key(self) -> bytes:
        return hmac.new(self.secret_key, self.salt, hashlib.sha256).digest()

    def signature(self, value: bytes) -> str:
        digest = hmac.new(self._derive_key(), value, hashlib.sha256).digest()
        return _b64_encode(digest)

    def sign(self, value: str | bytes) -> str:
        raw = value.encode("utf-8") if isinstance(value, str) else value
        return f"{raw.decode('utf-8')}{self.sep}{self.signature(raw)}"

    def unsign(self, signed_value: str) -> str:
        if self.sep not in signed_value:
            raise BadSignature("Missing signature separator.")
        val, sig = signed_value.rsplit(self.sep, 1)
        expected = self.signature(val.encode("utf-8"))
        if not hmac.compare_digest(sig, expected):
            raise BadSignature("Signature does not match.")
        return val


class URLSafeTimedSerializer:
    """JSON serializer with URL-safe HMAC-SHA256 signatures and optional TTL."""

    def __init__(self, secret_key: str | bytes, salt: str = "velox.timed"):
        self.signer = Signer(secret_key, salt=salt)

    def dumps(self, obj: Any) -> str:
        envelope = {"v": obj, "t": int(time.time())}
        payload = _b64_encode(json.dumps(envelope, separators=(",", ":"), sort_keys=True).encode("utf-8"))
        return self.signer.sign(payload)

    def loads(self, token: str, max_age: int | None = None) -> Any:
        payload = self.signer.unsign(token)
        try:
            envelope = json.loads(_b64_decode(payload).decode("utf-8"))
        except Exception as exc:
            raise BadSignature("Malformed signed payload.") from exc
        if max_age is not None:
            age = int(time.time()) - int(envelope.get("t", 0))
            if age > max_age:
                raise SignatureExpired(f"Signature expired ({age}s > {max_age}s).")
        return envelope.get("v")
