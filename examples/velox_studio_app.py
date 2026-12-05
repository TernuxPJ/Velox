"""Velox Studio — Full-Stack SaaS Workspace Demo using ALL 18 Velox Subsystems."""
from __future__ import annotations

import time
from velox.ui.theme import VELOX_THEME_CSS
from velox import (
    API, AdminPanel, CORS, Cache, Column, Compress, DataRequired, Database, DebugToolbar,
    Form, I18n, JWTManager, Length, Mail, Message, Model, ModelView, Namespace,
    PasswordHasher, RateLimiter, Realtime, Resource, Response, Scheduler, SecurityHeaders,
    SessionManager, StringField, TaskQueue, Velox, g, jsonify, request,
)


def create_app() -> Velox:
    app = Velox(__name__, secret_key="velox-studio-prod-key", debug=True)
    Compress(app, min_size=256)
    CORS(app, origins="*")
    SecurityHeaders(app, csp="default-src 'self' 'unsafe-inline'")
    SessionManager(app, server_side=True)
    DebugToolbar(app)

    limiter = RateLimiter(app)
    jwt = JWTManager(app)
    hasher = PasswordHasher(iterations=50_000)
    Cache(app)
    mail = Mail(app, suppress_send=True)
    rt = Realtime(app)
    queue = TaskQueue(app, workers=4)
    Scheduler(app)
    i18n = I18n(app, default_locale="en")
    i18n.add_translations("en", {"hero": "Velox Studio Workspace", "sub": "Full-stack SaaS running all 18 Velox subsystems live."})
    i18n.add_translations("fa", {"hero": "میزکار Velox Studio", "sub": "پروژه کامل با هر ۱۸ زیرسیستم Velox به‌صورت زنده."})

    db = Database(":memory:", app=app)

    @db.register
    class Project(Model):
        __tablename__ = "projects"
        id = Column("INTEGER", primary_key=True)
        name = Column("TEXT", nullable=False)
        stack = Column("TEXT", default="Velox + SQLite")
        status = Column("TEXT", default="Active")

    @db.register
    class Task(Model):
        __tablename__ = "tasks"
        id = Column("INTEGER", primary_key=True)
        title = Column("TEXT", nullable=False)
        priority = Column("TEXT", default="High")
        status = Column("TEXT", default="Open")

    @db.register
    class Activity(Model):
        __tablename__ = "activities"
        id = Column("INTEGER", primary_key=True)
        event = Column("TEXT", nullable=False)
        detail = Column("TEXT", default="")

    db.create_all()
    db.add(Project(name="Velox Core Engine", stack="WSGI + ASGI", status="Production"))
    db.add(Project(name="Realtime Analytics", stack="Velox Realtime", status="Active"))
    db.add(Task(title="Ship Velox v1.0.0 with Pro Admin", priority="High", status="Done"))
    db.add(Task(title="Benchmark ASGI async routes", priority="Medium", status="Open"))
    db.add(Activity(event="system.boot", detail="Velox Studio initialized with 18 subsystems"))

    admin = AdminPanel(app, title="Velox Studio Admin")
    admin.add_view(ModelView(Project, db))
    admin.add_view(ModelView(Task, db))
    admin.add_view(ModelView(Activity, db))

    api = API(app, title="Velox Studio API", version="1.0.0")
    ns_proj = Namespace("projects", path="/projects")
    ns_task = Namespace("tasks", path="/tasks")

    class ProjectForm(Form):
        name = StringField("Name", [DataRequired(), Length(min=2, max=80)])

    @ns_proj.route("/")
    class ProjectsRes(Resource):
        def get(self):
            """List all studio projects."""
            return jsonify([p.to_dict() for p in db.all(Project)])

        def post(self):
            """Create a new project with Form validation + Realtime event."""
            data = request.get_json() or {}
            form = ProjectForm(data)
            if not form.validate():
                return jsonify({"errors": form.errors}, status=422)
            p = db.add(Project(name=form.data["name"], stack=data.get("stack", "Velox"), status=data.get("status", "Active")))
            db.add(Activity(event="project.created", detail=p.name))
            rt.emit("project.created", p.to_dict(), room="studio")
            mail.send(Message(subject=f"New Project: {p.name}", recipients=["team@velox.dev"], body=f"Created {p.name}"))
            return jsonify(p.to_dict(), status=201)

    @ns_task.route("/")
    class TasksRes(Resource):
        def get(self):
            """List all studio tasks."""
            return jsonify([t.to_dict() for t in db.all(Task)])

        def post(self):
            """Create a new task."""
            data = request.get_json() or {}
            title = str(data.get("title", "")).strip()
            if not title:
                return jsonify({"error": "title is required"}, status=400)
            t = db.add(Task(title=title, priority=data.get("priority", "Medium"), status="Open"))
            db.add(Activity(event="task.created", detail=t.title))
            return jsonify(t.to_dict(), status=201)

    api.add_namespace(ns_proj)
    api.add_namespace(ns_task)

    @app.post("/api/auth/demo-token")
    @limiter.limit(20, per_seconds=60)
    def demo_token():
        pw = hasher.hash("velox-demo")
        tok = jwt.encode("studio-admin", claims={"roles": ["admin"], "verified": hasher.verify("velox-demo", pw)})
        return jsonify({"access_token": tok})

    @app.get("/api/auth/me")
    @jwt.required
    def auth_me():
        return jsonify({"identity": g.current_identity, "claims": g.jwt_claims})

    @app.get("/api/overview")
    def overview():
        return jsonify({
            "projects": len(db.all(Project)),
            "tasks": len(db.all(Task)),
            "activities": [a.to_dict() for a in db.all(Activity)][-6:],
            "emails_sent": len(mail.outbox),
            "realtime_events": len(rt.emitted),
            "sql_queries": db.query_count,
        })

    @app.post("/api/jobs/benchmark")
    def run_bench():
        def _work():
            t0 = time.perf_counter()
            s = sum(i * i for i in range(50_000))
            return {"sum": s, "ms": round((time.perf_counter() - t0) * 1000, 2)}
        job = queue.enqueue(_work)
        return jsonify({"job_id": job.id, "result": queue.wait(job)})

    @app.get("/")
    def dashboard():
        lang = request.args.get("lang", "en").lower()
        i18n.set_locale(lang if lang in ("en", "fa") else "en")
        direction = "rtl" if i18n.is_rtl() else "ltr"
        title = i18n._("hero")
        sub = i18n._("sub")
        html = f"""<!doctype html>
<html lang="{lang}" dir="{direction}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title>
<style>
{VELOX_THEME_CSS}
  :root {{ --bg:#030508; --surf:#0A0F1A; --surf2:#111A2B; --line:#1E2C47; --blue:#2563EB; --cyan:#38BDF8; --text:#F8FAFC; --muted:#9BB0CE; }}
  * {{ box-sizing:border-box; margin:0; padding:0; }}
  body {{ background:var(--bg); color:var(--text); font-family:var(--vx-sans); padding:28px 18px 80px; }}
  .wrap {{ max-width:1080px; margin:0 auto; }}
  .nav {{ display:flex; align-items:center; justify-content:space-between; gap:12px; flex-wrap:wrap; background:var(--surf); border:1px solid var(--line); border-radius:16px; padding:14px 20px; margin-bottom:22px; }}
  .brand {{ font-weight:800; font-size:18px; }} .brand span {{ color:var(--cyan); }}
  .pills {{ display:flex; gap:8px; flex-wrap:wrap; }}
  .pill {{ background:var(--surf2); border:1px solid var(--line); color:var(--cyan); padding:7px 13px; border-radius:99px; font-size:13px; text-decoration:none; font-weight:600; }}
  .kpis {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(180px,1fr)); gap:12px; margin-bottom:20px; }}
  .kpi {{ background:var(--surf); border:1px solid var(--line); border-radius:14px; padding:16px; }}
  .kpi .l {{ font-size:11px; text-transform:uppercase; color:var(--muted); }} .kpi .v {{ font-size:24px; font-weight:700; color:var(--cyan); margin-top:4px; }}
  .grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(320px,1fr)); gap:16px; }}
  .card {{ background:var(--surf); border:1px solid var(--line); border-radius:16px; padding:20px; }}
  .card h2 {{ font-size:17px; margin-bottom:12px; }}
  form {{ display:flex; gap:8px; margin-bottom:12px; }}
  input {{ flex:1; background:#060911; border:1px solid var(--line); color:#fff; padding:9px 12px; border-radius:10px; font-size:13.5px; outline:none; }}
  button {{ background:var(--blue); color:#fff; border:none; padding:9px 15px; border-radius:10px; font-weight:600; cursor:pointer; }}
  ul {{ list-style:none; display:flex; flex-direction:column; gap:8px; }}
  li {{ background:#060911; border:1px solid var(--line); padding:10px 12px; border-radius:10px; display:flex; justify-content:space-between; font-size:13.5px; }}
  .tag {{ font-family:ui-monospace,monospace; font-size:11px; color:var(--cyan); }}
</style></head>
<body>
  <div class="wrap">
    <nav class="nav">
      <div class="brand">⚡ <span>{title}</span></div>
      <div class="pills">
        <a class="pill" href="/admin">Pro Admin Panel</a>
        <a class="pill" href="/docs">OpenAPI /docs</a>
        <a class="pill" href="/?lang={'en' if lang == 'fa' else 'fa'}">{'English' if lang == 'fa' else 'فارسی (RTL)'}</a>
      </div>
    </nav>
    <p style="color:var(--muted);margin-bottom:18px">{sub}</p>
    <div class="kpis" id="kpis"></div>
    <div class="grid">
      <section class="card">
        <h2>Projects (ORM + Form + Realtime + Mail)</h2>
        <form onsubmit="addProject(event)"><input id="p-name" placeholder="New project name..." required><button>Add</button></form>
        <ul id="p-list"></ul>
      </section>
      <section class="card">
        <h2>Tasks &amp; Background Queue</h2>
        <form onsubmit="addTask(event)"><input id="t-title" placeholder="New task title..." required><button>Add</button></form>
        <ul id="t-list"></ul>
        <button style="margin-top:12px;width:100%" onclick="runBench()">Run Background TaskQueue Benchmark</button>
        <div id="bench-out" style="margin-top:8px;font-family:monospace;font-size:12px;color:#51c672"></div>
      </section>
    </div>
  </div>
  <script>
    async function refresh() {{
      const [ov, ps, ts] = await Promise.all([fetch('/api/overview').then(r=>r.json()), fetch('/api/projects/').then(r=>r.json()), fetch('/api/tasks/').then(r=>r.json())]);
      document.getElementById('kpis').innerHTML = `<div class="kpi"><div class="l">Projects</div><div class="v">${{ov.projects}}</div></div><div class="kpi"><div class="l">Tasks</div><div class="v">${{ov.tasks}}</div></div><div class="kpi"><div class="l">Realtime Events</div><div class="v">${{ov.realtime_events}}</div></div><div class="kpi"><div class="l">SQL Queries</div><div class="v">${{ov.sql_queries}}</div></div>`;
      document.getElementById('p-list').innerHTML = ps.map(p => `<li><span>${{p.name}}</span><span class="tag">${{p.status}}</span></li>`).join('');
      document.getElementById('t-list').innerHTML = ts.map(t => `<li><span>${{t.title}}</span><span class="tag">${{t.priority}}</span></li>`).join('');
    }}
    async function addProject(e) {{ e.preventDefault(); const i = document.getElementById('p-name'); await fetch('/api/projects/', {{ method:'POST', headers:{{'Content-Type':'application/json'}}, body:JSON.stringify({{name:i.value}}) }}); i.value=''; refresh(); }}
    async function addTask(e) {{ e.preventDefault(); const i = document.getElementById('t-title'); await fetch('/api/tasks/', {{ method:'POST', headers:{{'Content-Type':'application/json'}}, body:JSON.stringify({{title:i.value}}) }}); i.value=''; refresh(); }}
    async function runBench() {{ const r = await fetch('/api/jobs/benchmark', {{ method:'POST' }}).then(x=>x.json()); document.getElementById('bench-out').textContent = `Job #${{r.job_id}} finished in ${{r.result.ms}} ms (sum=${{r.result.sum}})`; }}
    refresh();
  </script>
</body></html>"""
        return Response(html, status=200)

    return app


if __name__ == "__main__":
    create_app().run(host="0.0.0.0", port=8000)
