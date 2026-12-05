"""VexoStream-styled Obsidian Admin Dashboard & Full CRUD UI (Flask-Admin parity)."""
from __future__ import annotations

import json as _json
from typing import Any

from ..core.context import request
from ..db.orm import Database, Model
from ..http.response import Response, jsonify
from ..ui.theme import render_page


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
            total_rows = sum(m["count"] for m in models_meta)
            tabs_html = "".join(
                f'<button class="vx-pill" data-slug="{m["slug"]}" onclick="selectModel(\'{m["slug"]}\')">'
                f'{m["name"]} <span class="mono" style="color:var(--vx-cyan)">({m["count"]})</span></button>'
                for m in models_meta
            )
            meta_json = _json.dumps(models_meta)
            body = f"""
  <header class="vx-topbar"><div class="vx-topbar-in">
    <a class="vx-brand" href="{self.url_prefix}"><span class="vx-brand-mark">V</span><span>{self.title}</span></a>
    <div style="display:flex;gap:8px;flex-wrap:wrap">
      <span class="vx-pill"><span class="vx-dot"></span> Live ORM</span>
      <a class="vx-pill" href="/docs">OpenAPI /docs</a>
      <a class="vx-pill" href="/">← Dashboard</a>
    </div>
  </div></header>
  <main class="vx-wrap">
    <div class="vx-kpis">
      <div class="vx-kpi"><div class="lbl">Models</div><div class="val">{len(models_meta)}</div></div>
      <div class="vx-kpi"><div class="lbl">Total Records</div><div class="val" id="total-rows">{total_rows}</div></div>
      <div class="vx-kpi"><div class="lbl">Typography</div><div class="val">Geist + Vazir</div></div>
      <div class="vx-kpi"><div class="lbl">Framework</div><div class="val">Velox v1.0</div></div>
    </div>
    <div style="display:flex;gap:8px;flex-wrap:wrap;margin-bottom:14px">{tabs_html}</div>
    <div class="vx-card" style="overflow-x:auto">
      <div style="display:flex;gap:10px;flex-wrap:wrap;margin-bottom:14px">
        <input id="search-box" class="vx-input" placeholder="Search records..." oninput="renderTable()" />
        <div id="create-form" style="display:flex;gap:8px;flex-wrap:wrap;flex:1"></div>
      </div>
      <table class="vx-table"><thead id="tbl-head"></thead><tbody id="tbl-body"></tbody></table>
    </div>
  </main>
  <script>
    const PREFIX = "{self.url_prefix}";
    const MODELS = {meta_json};
    let current = MODELS[0] ? MODELS[0].slug : null;
    let rows = [];
    async function selectModel(slug) {{
      current = slug;
      document.querySelectorAll('[data-slug]').forEach(el => el.classList.toggle('active', el.dataset.slug === slug));
      const m = MODELS.find(x => x.slug === slug);
      document.getElementById('create-form').innerHTML = m ? (m.columns.map(c => `<input class="vx-input" data-col="${{c}}" placeholder="${{c}}" />`).join('') + `<button class="vx-btn" onclick="createRow()">+ Add ${{m.name}}</button>`) : '';
      await refreshCurrent();
    }}
    async function refreshCurrent() {{
      if (!current) return;
      const data = await fetch(`${{PREFIX}}/${{current}}`).then(r => r.json());
      rows = data.items || [];
      renderTable();
    }}
    function renderTable() {{
      const q = (document.getElementById('search-box').value || '').toLowerCase();
      const filtered = rows.filter(r => !q || JSON.stringify(r).toLowerCase().includes(q));
      if (!filtered.length) {{
        document.getElementById('tbl-head').innerHTML = '';
        document.getElementById('tbl-body').innerHTML = '<tr><td style="color:var(--vx-muted)">No records found.</td></tr>';
        return;
      }}
      const cols = Object.keys(filtered[0]);
      document.getElementById('tbl-head').innerHTML = '<tr>' + cols.map(c => `<th>${{c}}</th>`).join('') + '<th>Actions</th></tr>';
      document.getElementById('tbl-body').innerHTML = filtered.map(r =>
        '<tr>' + cols.map(c => `<td>${{r[c] ?? ''}}</td>`).join('') +
        `<td><button class="vx-btn vx-btn-del" onclick="deleteRow(${{r.id}})">Delete</button></td></tr>`
      ).join('');
    }}
    async function createRow() {{
      const payload = {{}};
      document.querySelectorAll('#create-form input[data-col]').forEach(inp => {{ if (inp.value.trim() !== '') payload[inp.dataset.col] = inp.value.trim(); }});
      await fetch(`${{PREFIX}}/${{current}}`, {{ method: 'POST', headers: {{'Content-Type':'application/json'}}, body: JSON.stringify(payload) }});
      document.querySelectorAll('#create-form input[data-col]').forEach(inp => inp.value = '');
      await refreshCurrent();
    }}
    async function deleteRow(id) {{
      await fetch(`${{PREFIX}}/${{current}}/${{id}}`, {{ method: 'DELETE' }});
      await refreshCurrent();
    }}
    if (current) selectModel(current);
  </script>"""
            return Response(render_page(self.title, body), status=200)

    def add_view(self, view: ModelView) -> None:
        self.views.append(view)
        if not self._app:
            return
        prefix = f"{self.url_prefix}/{view.slug}"

        def _list():
            return jsonify({"model": view.name, "items": [r.to_dict() for r in view.db.all(view.model)]})

        def _create():
            data = request.get_json() or {}
            inst = view.db.add(view.model(**data))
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
