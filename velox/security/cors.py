"""CORS middleware (Flask-CORS parity)."""
from __future__ import annotations

from typing import Any

from ..http.response import Response


class CORS:
    def __init__(
        self,
        app: Any = None,
        *,
        origins: str | list[str] = "*",
        methods: list[str] | None = None,
        allow_headers: list[str] | None = None,
        supports_credentials: bool = False,
    ):
        if supports_credentials and (origins == "*" or (isinstance(origins, list) and "*" in origins)):
            raise ValueError("CORS: origins='*' cannot be combined with supports_credentials=True. Specify explicit origins.")
        self.origins = origins
        self.methods = methods or ["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"]
        self.allow_headers = allow_headers or ["Content-Type", "Authorization", "X-CSRF-Token"]
        self.supports_credentials = supports_credentials
        if app is not None:
            self.init_app(app)

    def _allowed_origin(self, origin: str) -> str | None:
        if self.origins == "*":
            return "*"
        allowed = [self.origins] if isinstance(self.origins, str) else self.origins
        return origin if origin in allowed else None

    def init_app(self, app: Any) -> None:
        @app.before_request
        def _preflight(req):
            if req.method == "OPTIONS" and req.get_header("origin"):
                return Response(b"", status=204)
            return None

        @app.after_request
        def _apply_cors(req, resp):
            origin = req.get_header("origin")
            allow = self._allowed_origin(origin) if origin else ("*" if self.origins == "*" else None)
            if allow:
                resp.headers["Access-Control-Allow-Origin"] = allow
                resp.headers["Access-Control-Allow-Methods"] = ", ".join(self.methods)
                resp.headers["Access-Control-Allow-Headers"] = ", ".join(self.allow_headers)
                if allow != "*":
                    existing_vary = resp.headers.get("Vary", "")
                    vary_items = [v.strip() for v in existing_vary.split(",") if v.strip()]
                    if not any(v.lower() == "origin" for v in vary_items):
                        vary_items.append("Origin")
                    resp.headers["Vary"] = ", ".join(vary_items)
                    if self.supports_credentials:
                        resp.headers["Access-Control-Allow-Credentials"] = "true"
            return resp
