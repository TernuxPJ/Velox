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

            for hook in self._after_request:
                sig = inspect.signature(hook)
                resp = self._invoke(hook, req, resp) if len(sig.parameters) >= 2 else self._invoke(hook, resp)
            request_finished.send(self, request=req, response=resp)
            return resp
        except HTTPException as exc:
            resp = self._handle_http_error(exc)
            for k, v in exc.headers.items():
                resp.headers.setdefault(k, v)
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

            for hook in self._after_request:
                sig = inspect.signature(hook)
                resp = await self._invoke_async(hook, req, resp) if len(sig.parameters) >= 2 else await self._invoke_async(hook, resp)
            await request_finished.send_async(self, request=req, response=resp)
            return resp
        except HTTPException as exc:
            resp = self._handle_http_error(exc)
            for k, v in exc.headers.items():
                resp.headers.setdefault(k, v)
            return resp
        finally:
            pop_context(tokens)

    # --- WSGI 1.0 Interface ---
    def __call__(self, environ: dict[str, Any], start_response: Callable[..., Any]):
        req = Request.from_wsgi(environ)
        resp = self.dispatch_request(req)
        start_response(resp.status, resp.raw_headers())
        return [resp.body]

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
        req = Request(
            method=scope.get("method", "GET"),
            path=scope.get("path", "/"),
            query_string=scope.get("query_string", b"").decode("latin1"),
            headers=headers,
            body=b"".join(body_chunks),
            scheme=scope.get("scheme", "http"),
        )
        resp = await self.dispatch_request_async(req)
        await send({
            "type": "http.response.start",
            "status": resp.status_code,
            "headers": [(k.lower().encode("latin1"), v.encode("latin1")) for k, v in resp.raw_headers()],
        })
        await send({"type": "http.response.body", "body": resp.body})

    def test_client(self):
        from .test_client import VeloxTestClient
        return VeloxTestClient(self)

    def run(self, host: str = "127.0.0.1", port: int = 8000) -> None:
        print(f" * Velox running on http://{host}:{port} (CTRL+C to quit)")
        with make_server(host, port, self) as httpd:
            httpd.serve_forever()
