"""Signed CSRF token generation & enforcement (Flask-WTF CSRFProtect parity)."""
from __future__ import annotations

import secrets
from typing import Any

from ..core.exceptions import abort
from ..core.signing import BadSignature, URLSafeTimedSerializer


class CSRFProtect:
    SAFE_METHODS = {"GET", "HEAD", "OPTIONS", "TRACE"}

    def __init__(self, app: Any = None, *, max_age: int = 3600):
        self.max_age = max_age
        self._app = app
        if app is not None:
            self.init_app(app)

    def init_app(self, app: Any) -> None:
        self._app = app
        app.extensions["csrf"] = self

        @app.before_request
        def _enforce_csrf(req):
            if req.method in self.SAFE_METHODS:
                return None
            token = req.get_header("x-csrf-token") or req.form.get("csrf_token", "")
            if not self.validate_token(token):
                abort(403, "Invalid or missing CSRF token.")
            return None

    def generate_token(self) -> str:
        s = URLSafeTimedSerializer(self._app.secret_key, salt="velox.csrf")
        return s.dumps(secrets.token_hex(16))

    def validate_token(self, token: str) -> bool:
        if not token or not self._app:
            return False
        s = URLSafeTimedSerializer(self._app.secret_key, salt="velox.csrf")
        try:
            s.loads(token, max_age=self.max_age)
            return True
        except BadSignature:
            return False
