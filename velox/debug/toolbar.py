"""Interactive HTML Debug Toolbar & Request Profiler (Flask-DebugToolbar parity)."""
from __future__ import annotations

import gzip
import html as _html
import time
from typing import Any


class DebugToolbar:
    def __init__(self, app: Any = None):
        if app is not None:
            self.init_app(app)

    def init_app(self, app: Any) -> None:
        app.extensions["debug_toolbar"] = self

        @app.before_request
        def _start_timer(req):
            req._velox_t0 = time.perf_counter()
            return None

        @app.after_request
        def _inject_toolbar(req, resp):
            if not app.debug:
                return resp
            ctype = next((v for k, v in resp.headers.items() if k.lower() == "content-type"), "")
            if "text/html" not in ctype.lower():
                return resp

            enc_key = next((k for k in resp.headers if k.lower() == "content-encoding"), None)
            enc_val = resp.headers[enc_key].lower() if enc_key else ""
            is_gzip = enc_val == "gzip"
            if enc_val and not is_gzip:
                return resp

            raw_bytes = gzip.decompress(resp.body) if is_gzip else resp.body
            html = raw_bytes.decode("utf-8", errors="replace")

            ms = (time.perf_counter() - getattr(req, "_velox_t0", time.perf_counter())) * 1000.0
            db = app.extensions.get("db")
            queries = getattr(db, "query_count", 0)
            safe_method = _html.escape(str(req.method))
            safe_path = _html.escape(str(req.path))
            bar = (
                f'<div id="velox-debug-toolbar" style="position:fixed;bottom:12px;right:12px;'
                f'background:#0A0F1A;color:#F8FAFC;border:1px solid #263550;border-radius:10px;'
                f'padding:8px 14px;font:12px monospace;z-index:99999">'
                f'<strong style="color:#38BDF8">VELOX</strong> · {safe_method} {safe_path} · '
                f'{resp.status_code} · {ms:.2f}ms · SQL:{queries}</div>'
            )
            injected = (html.replace("</body>", f"{bar}</body>") if "</body>" in html else html + bar).encode("utf-8")
            resp.body = gzip.compress(injected) if is_gzip else injected
            for k in list(resp.headers):
                if k.lower() == "content-length":
                    resp.headers[k] = str(len(resp.body))
            return resp
