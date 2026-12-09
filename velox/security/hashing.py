"""Constant-time salted password hashing via PBKDF2-HMAC-SHA256 (Flask-Bcrypt parity)."""
from __future__ import annotations

import base64
import hashlib
import hmac
import secrets

_ALLOWED_ALGOS = frozenset({"sha256", "sha512"})
_MAX_ITERATIONS = 5_000_000


class PasswordHasher:
    def __init__(self, iterations: int = 260_000):
        if iterations < 1 or iterations > _MAX_ITERATIONS:
            raise ValueError(f"iterations must be between 1 and {_MAX_ITERATIONS}")
        self.iterations = iterations

    def hash(self, password: str) -> str:
        salt = secrets.token_bytes(16)
        dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, self.iterations)
        return f"pbkdf2:sha256:{self.iterations}${base64.b64encode(salt).decode()}${base64.b64encode(dk).decode()}"

    def verify(self, password: str, encoded_hash: str) -> bool:
        try:
            header, b_salt, b_dk = encoded_hash.split("$", 2)
            scheme, algo, iters_s = header.split(":", 2)
            if scheme != "pbkdf2" or algo not in _ALLOWED_ALGOS:
                return False
            iters = int(iters_s)
            if iters < 1 or iters > _MAX_ITERATIONS:
                return False
            salt = base64.b64decode(b_salt, validate=True)
            expected = base64.b64decode(b_dk, validate=True)
            actual = hashlib.pbkdf2_hmac(algo, password.encode("utf-8"), salt, iters)
            return hmac.compare_digest(actual, expected)
        except Exception:
            return False
