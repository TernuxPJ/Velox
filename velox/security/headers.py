"""HTTP Security Headers: CSP, HSTS, X-Frame-Options, Referrer-Policy (Flask-Talisman parity)."""
from __future__ import annotations

from typing import Any


class SecurityHeaders:
    def __init__(
        self,
        app: Any = None,
        *,
        csp: str = "default-src 'self'",
        hsts_max_age: int = 31536000,
        frame_options: str = "DENY",
        referrer_policy: str = "strict-origin-when-cross-origin",
    ):
        self.csp = csp
        self.hsts_max_age = hsts_max_age
        self.frame_options = frame_options
        self.referrer_policy = referrer_policy
        if app is not None:
            self.init_app(app)

    def init_app(self, app: Any) -> None:
        @app.after_request
        def _inject_headers(req, resp):
            resp.headers.setdefault("Content-Security-Policy", self.csp)
            resp.headers.setdefault("X-Content-Type-Options", "nosniff")
            resp.headers.setdefault("X-Frame-Options", self.frame_options)
            resp.headers.setdefault("Referrer-Policy", self.referrer_policy)
            if self.hsts_max_age > 0:
                resp.headers.setdefault("Strict-Transport-Security", f"max-age={self.hsts_max_age}; includeSubDomains")
            return resp
