"""Velox Studio — Exact Rubixo-Styled Full-Stack SaaS Workspace (Zero Emoji, 100% Inline SVG)."""
from __future__ import annotations

import time
from velox import (
    API, AdminPanel, CORS, Cache, Column, Compress, DataRequired, Database, DebugToolbar,
    Form, I18n, JWTManager, Length, Mail, Message, Model, ModelView, Namespace,
    PasswordHasher, RateLimiter, Realtime, Resource, Response, Scheduler, SecurityHeaders,
    SessionManager, StringField, TaskQueue, Velox, g, jsonify, request,
)
from velox.ui.theme import icon, render_page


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
    i18n.add_translations("en", {"hero": "Velox Studio", "sub": "Full-stack Python SaaS running all 18 Velox subsystems with Rubixo UI and local Geist + Vazirmatn fonts."})
    i18n.add_translations("fa", {"hero": "میزکار Velox Studio", "sub": "پروژه کامل پایتون با هر ۱۸ زیرسیستم Velox، دیزاین دقیق Rubixo و فونت‌های آفلاین Geist و Vazirmatn."})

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
    db.add(Task(title="Ship Velox v1.0.0 with Rubixo UI", priority="High", status="Done"))
    db.add(Task(title="Benchmark ASGI async routes", priority="Medium", status="Open"))
    db.add(Activity(event="system.boot", detail="Velox Studio initialized"))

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
            """Create a new project."""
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
        body = f"""
  <section class="hero" style="padding:40px 0 56px">
    <div class="container">
      <div class="hero-badge"><span class="dot"></span><span>v1.0 · Unified WSGI + ASGI · 18 Subsystems</span></div>
      <h1 style="font-size:clamp(30px,4.5vw,48px)">{title} <span class="accent">Live.</span></h1>
      <p class="hero-sub">{sub}</p>
      <div class="hero-cta" style="margin-bottom:28px">
        <a class="btn btn-primary" href="/admin">{icon("shield")}<span>Open Admin Workbench</span></a>
        <a class="btn btn-secondary" href="/docs">{icon("code")}<span>Interactive OpenAPI</span></a>
      </div>

      <div id="kpis" class="bento-grid" style="margin-bottom:18px"></div>

      <div class="bento-grid">
        <article class="bento-card span-6">
          <h3 style="display:flex;align-items:center;gap:8px">{icon("layers")}<span>Projects (ORM + Form + Realtime)</span></h3>
          <form style="display:flex;gap:8px;width:100%" onsubmit="addProject(event)">
            <input class="vx-in" style="flex:1" id="p-name" placeholder="New project name..." required>
            <button class="btn btn-primary sm">{icon("plus")}<span>Add</span></button>
          </form>
          <div id="p-list" style="width:100%;display:flex;flex-direction:column;gap:8px"></div>
        </article>

        <article class="bento-card span-6">
          <h3 style="display:flex;align-items:center;gap:8px">{icon("cpu")}<span>Tasks &amp; Background Queue</span></h3>
          <form style="display:flex;gap:8px;width:100%" onsubmit="addTask(event)">
            <input class="vx-in" style="flex:1" id="t-title" placeholder="New task title..." required>
            <button class="btn btn-primary sm">{icon("plus")}<span>Add</span></button>
          </form>
          <div id="t-list" style="width:100%;display:flex;flex-direction:column;gap:8px"></div>
          <button class="btn btn-secondary sm" style="width:100%;margin-top:6px" onclick="runBench()">{icon("play")}<span>Run Background TaskQueue Benchmark</span></button>
          <div id="bench-out" style="font-family:var(--font-mono);font-size:12px;color:#51c672"></div>
        </article>
      </div>
    </div>
  </section>
  <script>
    async function refresh() {{
      const [ov, ps, ts] = await Promise.all([fetch('/api/overview').then(r=>r.json()), fetch('/api/projects/').then(r=>r.json()), fetch('/api/tasks/').then(r=>r.json())]);
      document.getElementById('kpis').innerHTML = `
        <article class="bento-card span-4"><p>Projects</p><h3>${{ov.projects}}</h3></article>
        <article class="bento-card span-4"><p>Tasks</p><h3>${{ov.tasks}}</h3></article>
        <article class="bento-card span-4"><p>SQL Queries</p><h3>${{ov.sql_queries}}</h3></article>`;
      document.getElementById('p-list').innerHTML = ps.map(p => `<div style="display:flex;justify-content:space-between;align-items:center;padding:9px 12px;background:#070a10;border:1px solid var(--border);border-radius:10px;font-size:13px"><span>${{p.name}}</span><code>${{p.status}}</code></div>`).join('');
      document.getElementById('t-list').innerHTML = ts.map(t => `<div style="display:flex;justify-content:space-between;align-items:center;padding:9px 12px;background:#070a10;border:1px solid var(--border);border-radius:10px;font-size:13px"><span>${{t.title}}</span><code>${{t.priority}}</code></div>`).join('');
    }}
    async function addProject(e) {{ e.preventDefault(); const i = document.getElementById('p-name'); await fetch('/api/projects/', {{ method:'POST', headers:{{'Content-Type':'application/json'}}, body:JSON.stringify({{name:i.value}}) }}); i.value=''; refresh(); }}
    async function addTask(e) {{ e.preventDefault(); const i = document.getElementById('t-title'); await fetch('/api/tasks/', {{ method:'POST', headers:{{'Content-Type':'application/json'}}, body:JSON.stringify({{title:i.value}}) }}); i.value=''; refresh(); }}
    async function runBench() {{ const r = await fetch('/api/jobs/benchmark', {{ method:'POST' }}).then(x=>x.json()); document.getElementById('bench-out').textContent = `Job #${{r.job_id}} finished in ${{r.result.ms}} ms (sum=${{r.result.sum}})`; }}
    refresh();
  </script>"""
        return Response(render_page(title, body, active_nav="home", lang=lang, direction=direction), status=200)

    return app


if __name__ == "__main__":
    create_app().run(host="0.0.0.0", port=8000)
