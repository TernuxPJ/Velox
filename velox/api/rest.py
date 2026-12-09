"""OpenAPI 3.1 REST API Toolkit + Exact Rubixo-Styled Interactive /docs UI."""
from __future__ import annotations

import html as _html
import json
import re
from typing import Any

from ..http.response import Response, jsonify
from ..ui.theme import icon, render_page


def _safe_script_json(obj: Any) -> str:
    return json.dumps(obj).replace("</", "<\\/")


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
            spec_json = _safe_script_json(self.openapi_spec())
            svg_play = _safe_script_json(icon("play"))
            safe_title = _html.escape(self.title)
            safe_ver = _html.escape(self.version)
            body = f"""
  <section class="hero" style="padding:36px 0 60px">
    <div class="container">
      <div class="hero-badge"><span class="dot"></span><span>OpenAPI 3.1.0 · {safe_title} v{safe_ver}</span></div>
      <h1 style="font-size:clamp(28px,4vw,42px);margin-bottom:10px">Interactive <span class="accent">API Reference.</span></h1>
      <p class="hero-sub" style="margin-bottom:26px">Test live GET endpoints directly in the browser or inspect raw <a href="/openapi.json">/openapi.json</a>.</p>
      <div id="ep-grid" class="bento-grid" style="text-align:left"></div>
    </div>
  </section>
  <script>
    const SPEC = {spec_json};
    const SVG_PLAY = {svg_play};
    const escHtml = (v) => String(v ?? '').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;').replace(/'/g,'&#39;');
    const grid = document.getElementById('ep-grid');
    let idx = 0;
    for (const [path, ops] of Object.entries(SPEC.paths || {{}})) {{
      for (const [method, info] of Object.entries(ops)) {{
        const id = 'out-' + (++idx);
        const canTry = method.toLowerCase() === 'get' && !path.includes('{{');
        const safeMethod = escHtml(method);
        const safePath = escHtml(path);
        const safeSummary = escHtml(info.summary || '');
        grid.innerHTML += `<article class="bento-card span-6" style="width:100%">
          <div style="display:flex;align-items:center;gap:10px;width:100%;flex-wrap:wrap">
            <span class="m-badge m-${{safeMethod}}">${{safeMethod}}</span>
            <code style="font-size:13.5px">${{safePath}}</code>
            ${{canTry ? `<button class="btn btn-primary sm" style="margin-left:auto" data-path="${{safePath}}" data-out="${{id}}" onclick="tryEp(this.dataset.path,this.dataset.out)">${{SVG_PLAY}}<span>Try GET</span></button>` : ''}}
          </div>
          <p>${{safeSummary}}</p>
          <div class="code-box" id="box-${{id}}" style="display:none"><pre><code id="${{id}}"></code></pre></div>
        </article>`;
      }}
    }}
    async function tryEp(path, id) {{
      document.getElementById('box-' + id).style.display = 'block';
      const el = document.getElementById(id);
      const data = await (await fetch(path)).json();
      const pretty = JSON.stringify(data, null, 2);
      if (window.rubixoHighlight) window.rubixoHighlight(el, pretty, 'python');
      else el.textContent = pretty;
    }}
  </script>"""
            return Response(render_page(f"{self.title} — OpenAPI", body, active_nav="docs", include_highlight=True), status=200)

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
