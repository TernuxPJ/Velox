"""Exact Rubixo Workbench-Styled Admin Panel (Zero Emoji, 100% Inline SVG)."""
from __future__ import annotations

import html as _html
import json as _json
import sqlite3
from typing import Any

from ..core.context import request
from ..db.orm import Database, Model
from ..http.response import Response, jsonify
from ..ui.theme import icon, render_page


def _safe_script_json(obj: Any) -> str:
    return _json.dumps(obj).replace("</", "<\\/")


class ModelView:
    def __init__(self, model: type[Model], db: Database, *, name: str | None = None):
        self.model = model
        self.db = db
        self.name = name or model.__name__
        self.slug = self.name.lower()


class AdminPanel:
    def __init__(self, app: Any = None, *, title: str = "Velox Admin", url_prefix: str = "/admin"):
        self.title = title
        self.url_prefix = url_prefix.rstrip("/")
        self.views: list[ModelView] = []
        self._app = app
        if app is not None:
            self.init_app(app)

    def init_app(self, app: Any) -> None:
        self._app = app
        app.extensions["admin"] = self

        @app.get(self.url_prefix, endpoint="velox_admin_index")
        def _index():
            models_meta = [
                {
                    "name": v.name,
                    "slug": v.slug,
                    "count": len(v.db.all(v.model)),
                    "columns": [k for k, c in v.model._columns().items() if not c.primary_key],
                }
                for v in self.views
            ]
            tree_btns = "".join(
                f'<button type="button" class="wb-file" data-slug="{_html.escape(m["slug"], quote=True)}" '
                f'onclick="selectModel(this.dataset.slug)">'
                f'{icon("db")}<span>{_html.escape(m["name"])} ({m["count"]})</span></button>'
                for m in models_meta
            )
            meta_json = _safe_script_json(models_meta)
            prefix_json = _safe_script_json(self.url_prefix)
            svg_plus = _safe_script_json(icon("plus"))
            svg_trash = _safe_script_json(icon("trash"))
            safe_title = _html.escape(self.title)
            body = f"""
  <section class="hero" style="padding:36px 0 60px">
    <div class="container">
      <div class="hero-badge"><span class="dot"></span><span>{safe_title} · Live SQLite ORM</span></div>
      <h1 style="font-size:clamp(28px,4vw,42px);margin-bottom:10px">Manage records <span class="accent">in real time.</span></h1>
      <p class="hero-sub" style="margin-bottom:26px">Create, filter, inspect, and delete records across all registered Velox models.</p>

      <div class="workbench reveal in" style="text-align:left">
        <div class="wb-topbar">
          <div class="wb-dots" aria-hidden="true"><span></span><span></span><span></span></div>
          <div id="wb-title" class="wb-title">admin / models</div>
          <button class="btn btn-ghost sm" type="button" onclick="refreshCurrent()">{icon("refresh")}<span>Refresh</span></button>
        </div>
        <div class="wb-body">
          <aside class="wb-tree">
            <div class="wb-tree-label">Models ({len(models_meta)})</div>
            {tree_btns}
          </aside>
          <div class="wb-editor" style="display:flex;flex-direction:column">
            <div style="padding:14px 16px;border-bottom:1px solid var(--border);display:flex;gap:8px;flex-wrap:wrap;align-items:center">
              <input id="search-box" class="vx-in" placeholder="Filter records..." oninput="renderTable()" />
              <div id="create-form" style="display:flex;gap:8px;flex-wrap:wrap;flex:1"></div>
            </div>
            <div style="overflow-x:auto;flex:1;min-height:240px">
              <table class="vx-tbl"><thead id="tbl-head"></thead><tbody id="tbl-body"></tbody></table>
            </div>
            <div class="wb-status">
              <div class="wb-status-left">
                <span><b>●</b> Connected · SQLite</span>
                <span id="wb-meta">0 rows</span>
              </div>
              <span class="lang-pill">Velox ORM</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  </section>
  <script>
    const PREFIX = {prefix_json};
    const MODELS = {meta_json};
    const SVG_PLUS = {svg_plus};
    const SVG_TRASH = {svg_trash};
    const escHtml = (v) => String(v ?? '').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;').replace(/'/g,'&#39;');
    let current = MODELS[0] ? MODELS[0].slug : null;
    let rows = [];
    async function selectModel(slug) {{
      current = slug;
      document.querySelectorAll('.wb-file[data-slug]').forEach(el => el.classList.toggle('active', el.dataset.slug === slug));
      const m = MODELS.find(x => x.slug === slug);
      document.getElementById('wb-title').textContent = m ? `admin / ${{m.name.toLowerCase()}}s` : 'admin';
      document.getElementById('create-form').innerHTML = m
        ? (m.columns.map(c => `<input class="vx-in" data-col="${{escHtml(c)}}" placeholder="${{escHtml(c)}}" />`).join('')
          + `<button class="btn btn-primary sm" type="button" onclick="createRow()">${{SVG_PLUS}}<span>Add</span></button>`)
        : '';
      await refreshCurrent();
    }}
    async function refreshCurrent() {{
      if (!current) return;
      const data = await fetch(`${{PREFIX}}/${{encodeURIComponent(current)}}`).then(r => r.json());
      rows = data.items || [];
      document.getElementById('wb-meta').textContent = `${{rows.length}} record(s)`;
      renderTable();
    }}
    function renderTable() {{
      const q = (document.getElementById('search-box').value || '').toLowerCase();
      const filtered = rows.filter(r => !q || JSON.stringify(r).toLowerCase().includes(q));
      if (!filtered.length) {{
        document.getElementById('tbl-head').innerHTML = '';
        document.getElementById('tbl-body').innerHTML = '<tr><td style="color:var(--text-3)">No records found.</td></tr>';
        return;
      }}
      const cols = Object.keys(filtered[0]);
      document.getElementById('tbl-head').innerHTML = '<tr>' + cols.map(c => `<th>${{escHtml(c)}}</th>`).join('') + '<th>Action</th></tr>';
      document.getElementById('tbl-body').innerHTML = filtered.map(r =>
        '<tr>' + cols.map(c => `<td>${{escHtml(r[c])}}</td>`).join('') +
        `<td><button class="btn btn-danger sm" type="button" onclick="deleteRow(${{Number(r.id)}})">${{SVG_TRASH}}<span>Delete</span></button></td></tr>`
      ).join('');
    }}
    async function createRow() {{
      const payload = {{}};
      document.querySelectorAll('#create-form input[data-col]').forEach(inp => {{ if (inp.value.trim() !== '') payload[inp.dataset.col] = inp.value.trim(); }});
      await fetch(`${{PREFIX}}/${{encodeURIComponent(current)}}`, {{ method: 'POST', headers: {{'Content-Type':'application/json'}}, body: JSON.stringify(payload) }});
      document.querySelectorAll('#create-form input[data-col]').forEach(inp => inp.value = '');
      await refreshCurrent();
    }}
    async function deleteRow(id) {{
      await fetch(`${{PREFIX}}/${{encodeURIComponent(current)}}/${{Number(id)}}`, {{ method: 'DELETE' }});
      await refreshCurrent();
    }}
    if (current) selectModel(current);
  </script>"""
            return Response(render_page(self.title, body, active_nav="admin"), status=200)

    def add_view(self, view: ModelView) -> None:
        self.views.append(view)
        if not self._app:
            return
        prefix = f"{self.url_prefix}/{view.slug}"

        def _list():
            return jsonify({"model": view.name, "items": [r.to_dict() for r in view.db.all(view.model)]})

        def _create():
            data = request.get_json()
            if not isinstance(data, dict):
                return jsonify({"error": "Expected JSON object payload."}, status=400)
            allowed_cols = {k for k, c in view.model._columns().items() if not c.primary_key}
            filtered = {k: v for k, v in data.items() if k in allowed_cols}
            try:
                inst = view.db.add(view.model(**filtered))
            except sqlite3.IntegrityError as exc:
                return jsonify({"error": f"Constraint violation: {exc}"}, status=400)
            return jsonify(inst.to_dict(), status=201)

        def _delete(item_id: int):
            inst = view.db.get(view.model, item_id)
            if not inst:
                return jsonify({"error": "Not found"}, status=404)
            view.db.delete(inst)
            return jsonify({"deleted": item_id})

        self._app.router.add(prefix, _list, methods=["GET"], endpoint=f"velox_admin_{view.slug}_list")
        self._app.router.add(prefix, _create, methods=["POST"], endpoint=f"velox_admin_{view.slug}_create")
        self._app.router.add(f"{prefix}/<int:item_id>", _delete, methods=["DELETE"], endpoint=f"velox_admin_{view.slug}_delete")
