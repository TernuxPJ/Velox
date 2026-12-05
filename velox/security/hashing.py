"""Constant-time salted password hashing via PBKDF2-HMAC-SHA256 (Flask-Bcrypt parity)."""
from __future__ import annotations

import base64
import hashlib
import hmac
import secrets


class PasswordHasher:
    def __init__(self, iterations: int = 260_000):
        self.iterations = iterations

    def hash(self, password: str) -> str:
        salt = secrets.token_bytes(16)
        dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, self.iterations)
        return f"pbkdf2:sha256:{self.iterations}${base64.b64encode(salt).decode()}${base64.b64encode(dk).decode()}"

    def verify(self, password: str, encoded_hash: str) -> bool:
        try:
            header, b_salt, b_dk = encoded_hash.split("$", 2)
            _, algo, iters = header.split(":", 2)
            salt = base64.b64decode(b_salt)
            expected = base64.b64decode(b_dk)
            actual = hashlib.pbkdf2_hmac(algo, password.encode("utf-8"), salt, int(iters))
            return hmac.compare_digest(actual, expected)
        except Exception:
            return False
