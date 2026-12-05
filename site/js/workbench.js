"use strict";
(() => {
  const FILES = {
    "app_async.py": {
      title: "examples/app_async.py",
      meta: "velox.core · WSGI 1.0 + ASGI 3.0",
      code: `from velox import Velox, Blueprint, Compress, jsonify

app = Velox(__name__, debug=True)
Compress(app, min_size=256)

users = Blueprint("users", url_prefix="/users")

@users.get("/<int:uid>")
async def get_user(uid: int):
    # Works identically under WSGI and ASGI 3.0
    return jsonify({"id": uid, "engine": "Velox", "async": True})

app.register_blueprint(users)

if __name__ == "__main__":
    app.run(port=8000)`
    },
    "auth_jwt.py": {
      title: "examples/auth_jwt.py",
      meta: "velox.auth · JWT + Sessions + RBAC",
      code: `from velox import Velox, JWTManager, PasswordHasher, roles_required, g, jsonify

app = Velox(__name__, secret_key="velox-production-key")
jwt = JWTManager(app, access_ttl=3600)
hasher = PasswordHasher()

@app.post("/auth/token")
def issue_token():
    pw_hash = hasher.hash("s3cr3t!")
    assert hasher.verify("s3cr3t!", pw_hash)
    token = jwt.encode("user-42", claims={"roles": ["admin"]})
    return jsonify({"access_token": token})

@app.get("/admin/metrics")
@jwt.required
@roles_required("admin")
def admin_metrics():
    return jsonify({"subject": g.current_identity, "ok": True})`
    },
    "orm_api.py": {
      title: "examples/orm_api.py",
      meta: "velox.db + velox.api · SQLite ORM + OpenAPI 3.1",
      code: `from velox import Velox, Database, Model, Column, API, Namespace, Resource, jsonify

app = Velox(__name__)
db = Database(":memory:", app=app)

@db.register
class Project(Model):
    __tablename__ = "projects"
    id = Column("INTEGER", primary_key=True)
    name = Column("TEXT", nullable=False)

db.create_all()
db.add(Project(name="Velox Core"))

api = API(app, title="Velox REST API", version="1.0.0")
ns = Namespace("projects", path="/projects")

@ns.route("/")
class ProjectList(Resource):
    def get(self):
        """Return all projects."""
        return jsonify([p.to_dict() for p in db.all(Project)])

api.add_namespace(ns)  # Auto-serves /openapi.json and /docs`
    },
    "security.py": {
      title: "examples/security.py",
      meta: "velox.security · CORS + CSP + RateLimiter + CSRF",
      code: `from velox import Velox, CORS, SecurityHeaders, RateLimiter, CSRFProtect, jsonify

app = Velox(__name__, secret_key="ultra-secret")
CORS(app, origins="*")
SecurityHeaders(app, csp="default-src 'self'", hsts_max_age=31536000)
limiter = RateLimiter(app)
csrf = CSRFProtect(app)

@app.post("/api/submit")
@limiter.limit(10, per_seconds=60)
def submit():
    return jsonify({"accepted": True})`
    },
    "templates.py": {
      title: "examples/templates.py",
      meta: "velox.templates · Inheritance + Auto-Escaping",
      code: `from velox import TemplateEngine, Markup

engine = TemplateEngine("templates")
html = engine.render_string(
    "<h1>{{ title|upper }}</h1>"
    "{% if items %}<ul>{% for x in items %}<li>{{ x }}</li>{% endfor %}</ul>{% endif %}"
    "{{ badge }}",
    title="velox",
    items=["WSGI", "ASGI", "<escaped>"],
    badge=Markup("<span class='ok'>Live</span>"),
)`
    },
    "realtime.py": {
      title: "examples/realtime.py",
      meta: "velox.realtime · Event Rooms & Broadcast",
      code: `from velox import Velox, Realtime

app = Velox(__name__)
rt = Realtime(app)

@rt.on("chat.message")
def on_message(payload):
    print("Received:", payload)

rt.join_room("lobby", "sid-101")
rt.emit("chat.message", {"user": "ali", "text": "Hello Velox!"}, room="lobby")`
    },
    "admin_forms.py": {
      title: "examples/admin_forms.py",
      meta: "velox.forms + velox.admin · Validation & Admin CRUD",
      code: `from velox import Form, EmailField, IntegerField, DataRequired, Email, NumberRange

class SignupForm(Form):
    email = EmailField("Email", [DataRequired(), Email()])
    age = IntegerField("Age", [NumberRange(min=18, max=120)])

form = SignupForm({"email": "dev@velox.dev", "age": "26"})
assert form.validate() is True`
    },
    "tasks_cache.py": {
      title: "examples/tasks_cache.py",
      meta: "velox.cache + velox.tasks · TTL Cache & Background Queue",
      code: `from velox import Velox, Cache, TaskQueue, Scheduler

app = Velox(__name__)
cache = Cache(app)
queue = TaskQueue(app, workers=4)
sched = Scheduler(app)

@cache.cached(timeout=60)
def compute_report(n: int) -> int:
    return n * 42

job = queue.enqueue(compute_report, 10)
print("Result:", queue.wait(job))`
    },
  };

  function selectFile(name) {
    const f = FILES[name];
    if (!f) return;
    document.querySelectorAll(".wb-file").forEach((b) => b.classList.toggle("active", b.dataset.file === name));
    const titleEl = document.getElementById("wb-title");
    const metaEl = document.getElementById("wb-meta");
    const copyBtn = document.getElementById("wb-copy");
    const codeEl = document.getElementById("wb-code");
    if (titleEl) titleEl.textContent = f.title;
    if (metaEl) metaEl.textContent = f.meta;
    if (copyBtn) copyBtn.dataset.copy = f.code;
    if (codeEl && window.rubixoHighlight) window.rubixoHighlight(codeEl, f.code, "python");
  }

  document.addEventListener("click", (e) => {
    const btn = e.target.closest(".wb-file");
    if (btn && btn.dataset.file) selectFile(btn.dataset.file);
  });

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", () => selectFile("app_async.py"));
  } else {
    selectFile("app_async.py");
  }
})();
