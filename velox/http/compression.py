"""Automatic Gzip response compression (Flask-Compress parity)."""
from __future__ import annotations

import gzip
from typing import Any


class Compress:
    """Compresses eligible responses with gzip when client sends Accept-Encoding: gzip."""

    def __init__(self, app: Any = None, *, min_size: int = 256, level: int = 6):
        self.min_size = min_size
        self.level = level
        if app is not None:
            self.init_app(app)

    def init_app(self, app: Any) -> None:
        @app.after_request
        def _compress_after(req, resp):
            if "gzip" not in req.get_header("accept-encoding", "").lower():
                return resp
            if len(resp.body) < self.min_size:
                return resp
            if any(k.lower() == "content-encoding" for k in resp.headers):
                return resp
            resp.body = gzip.compress(resp.body, compresslevel=self.level)
            resp.headers["Content-Encoding"] = "gzip"
            existing_vary = resp.headers.get("Vary", "")
            vary_items = [v.strip() for v in existing_vary.split(",") if v.strip()]
            if not any(v.lower() == "accept-encoding" for v in vary_items):
                vary_items.append("Accept-Encoding")
            resp.headers["Vary"] = ", ".join(vary_items)
            return resp
