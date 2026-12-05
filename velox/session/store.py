"""Server-Side & Signed Cookie Session Manager (Flask-Session parity)."""
from __future__ import annotations

import secrets
from typing import Any

from ..cache.store import MemoryCache
from ..core.signing import BadSignature, URLSafeTimedSerializer


class SessionManager:
    def __init__(self, app: Any = None, *, cookie_name: str = "velox_session", server_side: bool = True, max_age: int = 86400):
        self.cookie_name = cookie_name
        self.server_side = server_side
        self.max_age = max_age
        self.store = MemoryCache(default_timeout=max_age)
        if app is not None:
            self.init_app(app)

    def init_app(self, app: Any) -> None:
        app.extensions["session"] = self
        serializer = URLSafeTimedSerializer(app.secret_key, salt="velox.session")

        @app.before_request
        def _load_session(req):
            raw = req.cookies.get(self.cookie_name, "")
            if not raw:
                req.session = {}
                return None
            if self.server_side:
                req.session = dict(self.store.get(raw) or {})
                req._velox_sid = raw
            else:
                try:
                    req.session = dict(serializer.loads(raw, max_age=self.max_age) or {})
                except BadSignature:
                    req.session = {}
            return None

        @app.after_request
        def _save_session(req, resp):
            if self.server_side:
                sid = getattr(req, "_velox_sid", "") or secrets.token_urlsafe(24)
                self.store.set(sid, dict(req.session), timeout=self.max_age)
                resp.set_cookie(self.cookie_name, sid, max_age=self.max_age, httponly=True)
            else:
                token = serializer.dumps(dict(req.session))
                resp.set_cookie(self.cookie_name, token, max_age=self.max_age, httponly=True)
            return resp
