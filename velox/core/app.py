"""Velox Core Application (WSGI + ASGI 3.0 async-native engine)."""
from __future__ import annotations

import asyncio
import inspect
import secrets
from pathlib import Path
from typing import Any, Callable
from wsgiref.simple_server import make_server

from ..http.request import Request
from ..http.response import Response, jsonify
from ..templates.engine import TemplateEngine
from .blueprint import Blueprint
from .context import pop_context, push_context
from .exceptions import HTTPException
from .router import Router
from .signals import got_request_exception, request_finished, request_started


class Velox:
    """Unified WSGI & ASGI Python web application."""

    def __init__(
        self,
        import_name: str = "__main__",
        *,
        secret_key: str | None = None,
        template_folder: str | Path | None = None,
        static_folder: str | Path | None = None,
        debug: bool = False,
    ):
        self.import_name = import_name
        self.debug = debug
        self.config: dict[str, Any] = {
            "SECRET_KEY": secret_key or secrets.token_hex(32),
            "DEBUG": debug,
            "TESTING": False,
        }
        self.router = Router()
        self.templates = TemplateEngine(template_folder)
        self.static_folder = Path(static_folder) if static_folder else None
        self.extensions: dict[str, Any] = {}
        self._before_request: list[Callable[..., Any]] = []
        self._after_request: list[Callable[..., Any]] = []
        self._error_handlers: dict[int, Callable[..., Any]] = {}
        self._register_builtin_font_route()

    def _register_builtin_font_route(self) -> None:
        fonts_dir = Path(__file__).resolve().parent.parent / "static" / "fonts"

        def _serve_font(filename: str) -> Response:
            safe = Path(filename).name
            target = fonts_dir / safe
            if not target.is_file():
                return Response(b"Font not found", status=404, content_type="text/plain")
            ctype = "font/woff2" if safe.endswith(".woff2") else "font/ttf"
            return Response(
                target.read_bytes(),
                status=200,
                headers={"Cache-Control": "public, max-age=31536000, immutable"},
                content_type=ctype,
            )

        self.router.add("/_velox/fonts/<string:filename>", _serve_font, methods=["GET"], endpoint="velox_builtin_fonts")
        static_root = Path(__file__).resolve().parent.parent / "static"

        def _serve_css(filename: str) -> Response:
            target = static_root / "css" / Path(filename).name
            if not target.is_file():
                return Response(b"Not found", status=404, content_type="text/plain")
            return Response(target.read_bytes(), status=200, headers={"Cache-Control": "public, max-age=86400"}, content_type="text/css; charset=utf-8")

        def _serve_js(filename: str) -> Response:
            target = static_root / "js" / Path(filename).name
            if not target.is_file():
                return Response(b"Not found", status=404, content_type="text/plain")
            return Response(target.read_bytes(), status=200, headers={"Cache-Control": "public, max-age=86400"}, content_type="application/javascript; charset=utf-8")

        self.router.add("/_velox/css/<string:filename>", _serve_css, methods=["GET"], endpoint="velox_builtin_css")
        self.router.add("/_velox/js/<string:filename>", _serve_js, methods=["GET"], endpoint="velox_builtin_js")

        _fav_svg = (
            b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">'
            b'<rect width="64" height="64" rx="16" fill="#05070B"/>'
            b'<path d="M14 14l16 36 8-20h12L30 50" fill="none" stroke="#38BDF8" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>'
            b'</svg>'
        )

        def _serve_favicon() -> Response:
            return Response(_fav_svg, status=200, headers={"Cache-Control": "public, max-age=86400"}, content_type="image/svg+xml")

        self.router.add("/favicon.ico", _serve_favicon, methods=["GET"], endpoint="velox_builtin_favicon")

    @property
    def secret_key(self) -> str:
        return str(self.config["SECRET_KEY"])

    @secret_key.setter
    def secret_key(self, value: str) -> None:
        self.config["SECRET_KEY"] = value

    def route(self, rule: str, methods: list[str] | None = None, endpoint: str | None = None):
        def decorator(fn: Callable[..., Any]) -> Callable[..., Any]:
            self.router.add(rule, fn, methods=methods or ["GET"], endpoint=endpoint)
            return fn
        return decorator

    def get(self, rule: str, **kw: Any):
        return self.route(rule, methods=["GET"], **kw)

    def post(self, rule: str, **kw: Any):
        return self.route(rule, methods=["POST"], **kw)

    def put(self, rule: str, **kw: Any):
        return self.route(rule, methods=["PUT"], **kw)

    def patch(self, rule: str, **kw: Any):
        return self.route(rule, methods=["PATCH"], **kw)

    def delete(self, rule: str, **kw: Any):
        return self.route(rule, methods=["DELETE"], **kw)

    def before_request(self, fn: Callable[..., Any]) -> Callable[..., Any]:
        self._before_request.append(fn)
        return fn

    def after_request(self, fn: Callable[..., Any]) -> Callable[..., Any]:
        self._after_request.append(fn)
        return fn

    def errorhandler(self, code: int):
        def decorator(fn: Callable[..., Any]) -> Callable[..., Any]:
            self._error_handlers[int(code)] = fn
            return fn
        return decorator

    def register_blueprint(self, bp: Blueprint, url_prefix: str | None = None) -> None:
        bp.register(self, url_prefix=url_prefix)

    def url_for(self, endpoint: str, **values: Any) -> str:
        return self.router.url_for(endpoint, **values)

    def render_template(self, template_name: str, **context: Any) -> Response:
        return Response(self.templates.render(template_name, **context), status=200)

    def make_response(self, rv: Any) -> Response:
        if isinstance(rv, Response):
            return rv
        if isinstance(rv, tuple):
            body = rv[0]
            status = rv[1] if len(rv) > 1 else 200
            headers = rv[2] if len(rv) > 2 else None
            resp = self.make_response(body)
            resp.status_code = int(status)
            if isinstance(headers, dict):
                resp.headers.update(headers)
            return resp
        if isinstance(rv, (dict, list)):
            return jsonify(rv)
        if isinstance(rv, bytes):
            return Response(rv, status=200, content_type="application/octet-stream")
        return Response(str(rv), status=200)

    def _invoke(self, fn: Callable[..., Any], *args: Any, **kwargs: Any) -> Any:
        res = fn(*args, **kwargs)
        if inspect.isawaitable(res):
            return asyncio.run(res)
        return res

    async def _invoke_async(self, fn: Callable[..., Any], *args: Any, **kwargs: Any) -> Any:
        res = fn(*args, **kwargs)
        if inspect.isawaitable(res):
            return await res
        return res

    def _handle_http_error(self, exc: HTTPException) -> Response:
        handler = self._error_handlers.get(exc.code)
        if handler:
            resp = self.make_response(self._invoke(handler, exc))
            if resp.status_code == 200:
                resp.status_code = exc.code
            return resp
        return jsonify({"error": exc.name, "message": exc.description, "status": exc.code}, status=exc.code)

    def _apply_after_hooks(self, req: Request, resp: Response) -> Response:
        for hook in self._after_request:
            sig = inspect.signature(hook)
            resp = self._invoke(hook, req, resp) if len(sig.parameters) >= 2 else self._invoke(hook, resp)
        return resp

    async def _apply_after_hooks_async(self, req: Request, resp: Response) -> Response:
        for hook in self._after_request:
            sig = inspect.signature(hook)
            resp = await self._invoke_async(hook, req, resp) if len(sig.parameters) >= 2 else await self._invoke_async(hook, resp)
        return resp

    def dispatch_request(self, req: Request) -> Response:
        tokens = push_context(self, req)
        try:
            request_started.send(self, request=req)
            resp: Response | None = None
            for hook in self._before_request:
                sig = inspect.signature(hook)
                rv = self._invoke(hook, req) if len(sig.parameters) >= 1 else self._invoke(hook)
                if rv is not None:
                    resp = self.make_response(rv)
                    break

            if resp is None:
                route, params, allowed = self.router.match(req.path, req.method)
                if route is None:
                    if allowed:
                        raise HTTPException(405, f"Method {req.method} not allowed.", headers={"Allow": ", ".join(sorted(allowed))})
                    raise HTTPException(404, f"Route not found: {req.path}")
                req.endpoint = route.endpoint
                req.view_args = params
                rv = self._invoke(route.handler, **params)
                resp = self.make_response(rv)

            resp = self._apply_after_hooks(req, resp)
            request_finished.send(self, request=req, response=resp)
            return resp
        except HTTPException as exc:
            resp = self._handle_http_error(exc)
            for k, v in exc.headers.items():
                resp.headers.setdefault(k, v)
            try:
                resp = self._apply_after_hooks(req, resp)
            except Exception:
                pass
            return resp
        except Exception as exc:
            got_request_exception.send(self, request=req, exception=exc)
            if self.config.get("TESTING") or self.debug:
                return jsonify({"error": "Internal Server Error", "detail": str(exc)}, status=500)
            return jsonify({"error": "Internal Server Error"}, status=500)
        finally:
            pop_context(tokens)

    async def dispatch_request_async(self, req: Request) -> Response:
        tokens = push_context(self, req)
        try:
            await request_started.send_async(self, request=req)
            resp: Response | None = None
            for hook in self._before_request:
                sig = inspect.signature(hook)
                rv = await self._invoke_async(hook, req) if len(sig.parameters) >= 1 else await self._invoke_async(hook)
                if rv is not None:
                    resp = self.make_response(rv)
                    break

            if resp is None:
                route, params, allowed = self.router.match(req.path, req.method)
                if route is None:
                    if allowed:
                        raise HTTPException(405, f"Method {req.method} not allowed.", headers={"Allow": ", ".join(sorted(allowed))})
                    raise HTTPException(404, f"Route not found: {req.path}")
                req.endpoint = route.endpoint
                req.view_args = params
                rv = await self._invoke_async(route.handler, **params)
                resp = self.make_response(rv)

            resp = await self._apply_after_hooks_async(req, resp)
            await request_finished.send_async(self, request=req, response=resp)
            return resp
        except HTTPException as exc:
            resp = self._handle_http_error(exc)
            for k, v in exc.headers.items():
                resp.headers.setdefault(k, v)
            try:
                resp = await self._apply_after_hooks_async(req, resp)
            except Exception:
                pass
            return resp
        except Exception as exc:
            await got_request_exception.send_async(self, request=req, exception=exc)
            if self.config.get("TESTING") or self.debug:
                return jsonify({"error": "Internal Server Error", "detail": str(exc)}, status=500)
            return jsonify({"error": "Internal Server Error"}, status=500)
        finally:
            pop_context(tokens)

    # --- WSGI 1.0 Interface ---
    def __call__(self, environ: dict[str, Any], start_response: Callable[..., Any]):
        req = Request.from_wsgi(environ)
        resp = self.dispatch_request(req)
        start_response(resp.status, resp.raw_headers())
        return [b"" if req.method == "HEAD" else resp.body]

    # --- ASGI 3.0 Interface ---
    async def asgi(self, scope: dict[str, Any], receive: Callable[..., Any], send: Callable[..., Any]) -> None:
        if scope.get("type") != "http":
            return
        body_chunks: list[bytes] = []
        while True:
            msg = await receive()
            body_chunks.append(msg.get("body", b""))
            if not msg.get("more_body", False):
                break
        headers = {k.decode("latin1").lower(): v.decode("latin1") for k, v in scope.get("headers", [])}
        client = scope.get("client")
        remote_addr = str(client[0]) if isinstance(client, (tuple, list)) and client else "127.0.0.1"
        req = Request(
            method=scope.get("method", "GET"),
            path=scope.get("path", "/"),
            query_string=scope.get("query_string", b"").decode("latin1"),
            headers=headers,
            body=b"".join(body_chunks),
            remote_addr=remote_addr,
            scheme=scope.get("scheme", "http"),
        )
        resp = await self.dispatch_request_async(req)
        await send({
            "type": "http.response.start",
            "status": resp.status_code,
            "headers": [(k.lower().encode("latin1"), v.encode("latin1")) for k, v in resp.raw_headers()],
        })
        await send({"type": "http.response.body", "body": b"" if req.method == "HEAD" else resp.body})

    def app_context(self):
        from contextlib import contextmanager
        @contextmanager
        def _ctx():
            tokens = push_context(self, Request())
            try:
                yield self
            finally:
                pop_context(tokens)
        return _ctx()

    def test_client(self):
        from .test_client import VeloxTestClient
        return VeloxTestClient(self)

    def run(self, host: str = "127.0.0.1", port: int = 8000) -> None:
        import time as _time
        from wsgiref.simple_server import WSGIRequestHandler
        from .. import __version__

        _RESET = "\033[0m"
        _DIM = "\033[2m"
        _BOLD = "\033[1m"
        _CYAN = "\033[96m"
        _BLUE = "\033[94m"
        _GREEN = "\033[92m"
        _YELLOW = "\033[93m"
        _RED = "\033[91m"

        def _fmt_size(n: int) -> str:
            if n >= 1024 * 1024:
                return f"{n / (1024 * 1024):.1f} MB"
            if n >= 1024:
                return f"{n / 1024:.1f} KB"
            return f"{n} B"

        method_colors = {
            "GET": _CYAN,
            "POST": _GREEN,
            "PUT": _YELLOW,
            "PATCH": _YELLOW,
            "DELETE": _RED,
            "OPTIONS": _DIM,
        }

        class _VeloxHandler(WSGIRequestHandler):
            def handle(self) -> None:
                self._vx_t0 = _time.perf_counter()
                super().handle()

            def log_message(self, format: str, *args: Any) -> None:
                pass

            def log_request(self, code: int | str = "-", size: int | str = "-") -> None:
                t0 = getattr(self, "_vx_t0", _time.perf_counter())
                ms = (_time.perf_counter() - t0) * 1000.0
                ts = _time.strftime("%H:%M:%S")
                method = getattr(self, "command", "GET") or "GET"
                path = getattr(self, "path", "/") or "/"
                try:
                    status_int = int(code)
                except Exception:
                    status_int = 200
                try:
                    size_str = _fmt_size(int(size))
                except Exception:
                    size_str = str(size)

                m_col = method_colors.get(method.upper(), _BLUE)
                s_col = _GREEN if status_int < 300 else (_CYAN if status_int < 400 else (_YELLOW if status_int < 500 else _RED))
                ms_col = _GREEN if ms < 25 else (_YELLOW if ms < 150 else _RED)
                print(
                    f"{_DIM}{ts}{_RESET} {_DIM}│{_RESET} "
                    f"{m_col}{_BOLD}{method:<6}{_RESET} {_DIM}│{_RESET} "
                    f"{s_col}{_BOLD}{status_int:<3}{_RESET} {_DIM}│{_RESET} "
                    f"{ms_col}{ms:6.2f} ms{_RESET} {_DIM}│{_RESET} "
                    f"{_DIM}{size_str:>8}{_RESET} {_DIM}│{_RESET} {path}",
                    flush=True,
                )

        mode = "Development (Debug)" if self.debug else "Production"
        route_count = len(self.router.routes)
        print(
            f"\n  {_BLUE}{_BOLD}VELOX{_RESET} {_CYAN}v{__version__}{_RESET}  {_DIM}·  Unified WSGI + ASGI Engine{_RESET}\n"
            f"  {_DIM}──────────────────────────────────────────────────{_RESET}\n"
            f"  {_DIM}Local  :{_RESET} {_CYAN}http://{host}:{port}{_RESET}\n"
            f"  {_DIM}Mode   :{_RESET} {mode}\n"
            f"  {_DIM}Routes :{_RESET} {route_count} registered  {_DIM}·  Press CTRL+C to stop{_RESET}\n",
            flush=True,
        )
        with make_server(host, port, self, handler_class=_VeloxHandler) as httpd:
            httpd.serve_forever()
