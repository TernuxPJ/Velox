"""OpenAPI 3.1 REST API Toolkit + VexoStream-Styled Interactive /docs UI."""
from __future__ import annotations

import json
import re
from typing import Any

from ..http.response import Response, jsonify
from ..ui.theme import render_page


class Resource:
    """Class-based HTTP resource supporting get/post/put/patch/delete methods."""


class Namespace:
    def __init__(self, name: str, *, description: str = "", path: str = ""):
        self.name = name
        self.description = description
        self.path = path.rstrip("/")
        self.resources: list[tuple[str, type[Resource]]] = []

    def route(self, rule: str):
        def decorator(cls: type[Resource]) -> type[Resource]:
            self.resources.append((rule, cls))
            return cls
        return decorator


class API:
    def __init__(self, app: Any = None, *, title: str = "Velox API", version: str = "1.0.0", prefix: str = "/api", docs_url: str = "/docs"):
        self.title = title
        self.version = version
        self.prefix = prefix.rstrip("/")
        self.docs_url = docs_url
        self.namespaces: list[Namespace] = []
        self._app = app
        if app is not None:
            self.init_app(app)

    def init_app(self, app: Any) -> None:
        self._app = app
        app.extensions["api"] = self

        @app.get("/openapi.json", endpoint="velox_openapi_spec")
        def _openapi():
            return jsonify(self.openapi_spec())

        @app.get(self.docs_url, endpoint="velox_api_docs")
        def _docs():
            spec_json = json.dumps(self.openapi_spec())
            extra_css = """
.ep-head{display:flex;align-items:center;gap:12px;flex-wrap:wrap;}
.m{font-family:var(--vx-mono);font-size:11.5px;font-weight:700;padding:4px 10px;border-radius:8px;text-transform:uppercase;}
.m-get{background:rgba(37,99,235,0.22);color:#60A5FA;} .m-post{background:rgba(34,197,94,0.2);color:#4ADE80;}
.m-put,.m-patch{background:rgba(245,158,11,0.2);color:#FBBF24;} .m-delete{background:rgba(239,68,68,0.2);color:#F87171;}
pre.ep-out{margin-top:12px;background:#060A13;border:1px solid var(--vx-line);border-radius:12px;padding:14px;font-size:12.5px;color:#51c672;overflow-x:auto;display:none;}
"""
            body = f"""
  <header class="vx-topbar"><div class="vx-topbar-in">
    <a class="vx-brand" href="{self.docs_url}"><span class="vx-brand-mark">V</span><span>{self.title}</span><span class="vx-pill mono">v{self.version}</span></a>
    <div style="display:flex;gap:8px;flex-wrap:wrap">
      <a class="vx-pill" href="/openapi.json">/openapi.json</a>
      <a class="vx-pill" href="/admin">Admin Panel</a>
      <a class="vx-pill" href="/">← Dashboard</a>
    </div>
  </div></header>
  <main class="vx-wrap"><div id="list"></div></main>
  <script>
    const SPEC = {spec_json};
    const list = document.getElementById('list');
    let idx = 0;
    for (const [path, ops] of Object.entries(SPEC.paths || {{}})) {{
      for (const [method, info] of Object.entries(ops)) {{
        const id = 'out-' + (++idx);
        const canTry = method.toLowerCase() === 'get' && !path.includes('{{');
        list.innerHTML += `<div class="vx-card"><div class="ep-head"><span class="m m-${{method}}">${{method}}</span><span class="mono" style="font-weight:600">${{path}}</span><span style="color:var(--vx-muted);font-size:13px;margin-left:auto">${{info.summary || ''}}</span>${{canTry ? `<button class="vx-btn" onclick="tryEp('${{path}}','${{id}}')">Try GET</button>` : ''}}</div><pre class="ep-out" id="${{id}}"></pre></div>`;
      }}
    }}
    async function tryEp(path, id) {{
      const el = document.getElementById(id);
      el.style.display = 'block';
      el.textContent = 'Loading...';
      el.textContent = JSON.stringify(await (await fetch(path)).json(), null, 2);
    }}
  </script>"""
            return Response(render_page(f"{self.title} — OpenAPI Docs", body, extra_css=extra_css), status=200)

    def add_namespace(self, ns: Namespace) -> None:
        self.namespaces.append(ns)
        if not self._app:
            return
        for rule, res_cls in ns.resources:
            full = f"{self.prefix}{ns.path}/{rule.lstrip('/')}".replace("//", "/")
            inst = res_cls()
            for method in ("get", "post", "put", "patch", "delete"):
                handler = getattr(inst, method, None)
                if callable(handler):
                    self._app.router.add(full, handler, methods=[method.upper()], endpoint=f"api.{ns.name}.{res_cls.__name__}.{method}")

    def openapi_spec(self) -> dict[str, Any]:
        paths: dict[str, Any] = {}
        for ns in self.namespaces:
            for rule, res_cls in ns.resources:
                raw_path = f"{self.prefix}{ns.path}/{rule.lstrip('/')}".replace("//", "/")
                oa_path = re.sub(r"<(?:[a-z]+:)?([A-Za-z_][A-Za-z0-9_]*)>", r"{\1}", raw_path)
                ops: dict[str, Any] = {}
                for method in ("get", "post", "put", "patch", "delete"):
                    fn = getattr(res_cls, method, None)
                    if callable(fn):
                        ops[method] = {"tags": [ns.name], "summary": (fn.__doc__ or f"{method.upper()} {oa_path}").strip(), "responses": {"200": {"description": "Success"}}}
                paths[oa_path] = ops
        return {"openapi": "3.1.0", "info": {"title": self.title, "version": self.version}, "paths": paths}
