"""Auto-generated Obsidian Admin Dashboard & Full CRUD UI (Flask-Admin parity)."""
from __future__ import annotations

import json as _json
from typing import Any

from ..core.context import request
from ..db.orm import Database, Model
from ..http.response import Response, jsonify


class ModelView:
    def __init__(self, model: type[Model], db: Database, *, name: str | None = None):
        self.model = model
        self.db = db
        self.name = name or model.__name__
        self.slug = self.name.lower()


_ADMIN_CSS = """
:root { --bg:#030508; --surf:#0A0F1A; --surf2:#111A2B; --line:#1E2C47; --blue:#2563EB; --cyan:#38BDF8; --text:#F8FAFC; --muted:#9BB0CE; }
* { box-sizing:border-box; margin:0; padding:0; }
body { background:var(--bg); color:var(--text); font-family:Inter,system-ui,-apple-system,sans-serif; min-height:100vh; display:flex; }
.sidebar { width:240px; background:var(--surf); border-right:1px solid var(--line); padding:22px 16px; display:flex; flex-direction:column; gap:8px; flex-shrink:0; }
.brand { font-weight:800; font-size:18px; letter-spacing:-0.02em; padding:4px 10px 14px; border-bottom:1px solid var(--line); margin-bottom:8px; color:#fff; }
.brand span { color:var(--cyan); }
.nav-item { display:flex; align-items:center; justify-content:space-between; padding:10px 12px; border-radius:10px; color:var(--muted); text-decoration:none; font-size:14px; font-weight:500; cursor:pointer; border:1px solid transparent; }
.nav-item:hover, .nav-item.active { background:var(--surf2); color:#fff; border-color:var(--line); }
.badge { font-family:ui-monospace,monospace; font-size:11px; background:rgba(37,99,235,0.2); color:var(--cyan); padding:2px 8px; border-radius:99px; }
.main { flex:1; padding:28px 32px; max-width:1160px; width:100%; }
.top { display:flex; align-items:center; justify-content:space-between; gap:12px; flex-wrap:wrap; margin-bottom:22px; }
h1 { font-size:24px; letter-spacing:-0.02em; }
.kpis { display:grid; grid-template-columns:repeat(auto-fit,minmax(180px,1fr)); gap:12px; margin-bottom:22px; }
.kpi { background:var(--surf); border:1px solid var(--line); border-radius:14px; padding:16px; }
.kpi .lbl { font-size:11px; text-transform:uppercase; letter-spacing:0.06em; color:var(--muted); }
.kpi .val { font-size:24px; font-weight:700; margin-top:4px; color:var(--cyan); }
.card { background:var(--surf); border:1px solid var(--line); border-radius:16px; padding:20px; margin-bottom:18px; overflow-x:auto; }
.toolbar { display:flex; gap:10px; flex-wrap:wrap; margin-bottom:14px; }
input { background:#060911; border:1px solid var(--line); color:#fff; padding:9px 12px; border-radius:10px; font-size:13.5px; outline:none; }
input:focus { border-color:var(--blue); }
.btn { background:var(--blue); color:#fff; border:none; padding:9px 15px; border-radius:10px; font-size:13px; font-weight:600; cursor:pointer; text-decoration:none; display:inline-flex; align-items:center; }
.btn-del { background:rgba(239,68,68,0.16); color:#FCA5A5; border:1px solid rgba(239,68,68,0.35); padding:5px 10px; font-size:12px; }
table { width:100%; border-collapse:collapse; font-size:13.5px; }
th, td { text-align:left; padding:10px 12px; border-bottom:1px solid var(--line); }
th { color:var(--muted); font-size:12px; text-transform:uppercase; letter-spacing:0.04em; }
@media (max-width:760px) { body { flex-direction:column; } .sidebar { width:100%; border-right:none; border-bottom:1px solid var(--line); } .main { padding:18px 14px; } }
"""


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
            nav_html = "".join(
                f'<a class="nav-item" data-slug="{m["slug"]}" onclick="selectModel(\'{m["slug"]}\')">'
                f'<span>{m["name"]}</span><span class="badge">{m["count"]}</span></a>'
                for m in models_meta
            )
            meta_json = _json.dumps(models_meta)
            html = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{self.title}</title><style>{_ADMIN_CSS}</style></head>
<body>
  <aside class="sidebar">
    <div class="brand">⚡ <span>{self.title}</span></div>
    {nav_html}
    <a class="nav-item" href="/docs" target="_blank"><span>OpenAPI Docs</span><span class="badge">/docs</span></a>
    <a class="nav-item" href="/"><span>← Back to Site</span></a>
  </aside>
  <main class="main">
    <div class="top">
      <h1 id="page-title">{self.title}</h1>
      <button class="btn" onclick="refreshCurrent()">Refresh</button>
    </div>
    <div class="kpis">
      <div class="kpi"><div class="lbl">Registered Models</div><div class="val">{len(models_meta)}</div></div>
      <div class="kpi"><div class="lbl">Total Records</div><div class="val" id="total-rows">{total_rows}</div></div>
      <div class="kpi"><div class="lbl">Engine</div><div class="val">Velox v1.0</div></div>
    </div>
    <div class="card">
      <div class="toolbar">
        <input id="search-box" placeholder="Filter records..." oninput="renderTable()" />
        <div id="create-form" style="display:flex;gap:8px;flex-wrap:wrap;flex:1"></div>
      </div>
      <table><thead id="tbl-head"></thead><tbody id="tbl-body"></tbody></table>
    </div>
  </main>
  <script>
    const PREFIX = "{self.url_prefix}";
    const MODELS = {meta_json};
    let current = MODELS[0] ? MODELS[0].slug : null;
    let rows = [];
    async function selectModel(slug) {{
      current = slug;
      document.querySelectorAll('.nav-item[data-slug]').forEach(el => el.classList.toggle('active', el.dataset.slug === slug));
      const m = MODELS.find(x => x.slug === slug);
      document.getElementById('page-title').textContent = m ? (m.name + ' Manager') : '{self.title}';
      document.getElementById('create-form').innerHTML = m ? (m.columns.map(c => `<input data-col="${{c}}" placeholder="${{c}}" />`).join('') + `<button class="btn" onclick="createRow()">+ Add ${{m.name}}</button>`) : '';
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
        document.getElementById('tbl-body').innerHTML = '<tr><td style="color:#9BB0CE">No records found.</td></tr>';
        return;
      }}
      const cols = Object.keys(filtered[0]);
      document.getElementById('tbl-head').innerHTML = '<tr>' + cols.map(c => `<th>${{c}}</th>`).join('') + '<th>Actions</th></tr>';
      document.getElementById('tbl-body').innerHTML = filtered.map(r =>
        '<tr>' + cols.map(c => `<td>${{r[c] ?? ''}}</td>`).join('') +
        `<td><button class="btn btn-del" onclick="deleteRow(${{r.id}})">Delete</button></td></tr>`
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
  </script>
</body></html>"""
            return Response(html, status=200)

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
