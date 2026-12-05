import asyncio
import gzip
import tempfile
import unittest
from pathlib import Path

from velox import (
    API,
    AdminPanel,
    AssetManager,
    Blueprint,
    Bundle,
    CORS,
    CSRFProtect,
    Cache,
    Column,
    Compress,
    DataRequired,
    Database,
    DebugToolbar,
    Email,
    EmailField,
    Field,
    FileCache,
    Form,
    I18n,
    IntegerField,
    JWTManager,
    Length,
    LoginManager,
    Mail,
    Markup,
    Message,
    MigrationManager,
    Model,
    ModelView,
    MongoAdapter,
    Namespace,
    NumberRange,
    PasswordHasher,
    RateLimiter,
    Realtime,
    Resource,
    Scheduler,
    Schema,
    SecurityHeaders,
    SessionManager,
    StringField,
    TaskQueue,
    TemplateEngine,
    URLSafeTimedSerializer,
    UserMixin,
    Velox,
    __version__,
    g,
    jsonify,
    login_required,
    request,
    roles_required,
    signals,
)
from velox.cli.main import main as cli_main


class VeloxCompleteTestSuite(unittest.TestCase):
    def test_01_core_routing_blueprints_async_and_signals(self):
        app = Velox(__name__, secret_key="test-secret")
        bp = Blueprint("users", url_prefix="/users")
        fired = []
        sig = signals.signal("user-hit")
        sig.connect(lambda sender, **kw: fired.append(kw["uid"]))

        @bp.get("/<int:uid>")
        async def get_user(uid: int):
            sig.send(app, uid=uid)
            return jsonify({"id": uid, "ver": __version__})

        app.register_blueprint(bp)
        client = app.test_client()
        r = client.get("/users/42")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json["id"], 42)
        self.assertEqual(fired, [42])
        self.assertEqual(app.url_for("users.get_user", uid=7), "/users/7")

        # ASGI 3.0 dispatch check
        sent = []
        async def run_asgi():
            async def receive():
                return {"type": "http.request", "body": b"", "more_body": False}
            async def send(msg):
                sent.append(msg)
            await app.asgi({"type": "http", "method": "GET", "path": "/users/9", "query_string": b"", "headers": []}, receive, send)
        asyncio.run(run_asgi())
        self.assertEqual(sent[0]["status"], 200)
        self.assertIn(b'"id": 9', sent[1]["body"])

    def test_02_signing_and_http_compress(self):
        s = URLSafeTimedSerializer("k123")
        tok = s.dumps({"role": "admin"})
        self.assertEqual(s.loads(tok, max_age=60)["role"], "admin")

        app = Velox(__name__)
        Compress(app, min_size=50)
        @app.get("/big")
        def big():
            return "Velox!" * 100

        r = app.test_client().get("/big", headers={"Accept-Encoding": "gzip"})
        self.assertEqual(r.headers.get("Content-Encoding"), "gzip")
        self.assertEqual(gzip.decompress(r.body).decode(), "Velox!" * 100)

    def test_03_templates_inheritance_and_escaping(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td)
            (p / "base.html").write_text("<html>{% block body %}base{% endblock %}</html>", encoding="utf-8")
            (p / "child.html").write_text(
                '{% extends "base.html" %}{% block body %}<h1>{{ title|upper }}</h1>'
                '{% if show %}<ul>{% for x in items %}<li>{{ x }}</li>{% endfor %}</ul>{% endif %}'
                '{{ raw }}{% endblock %}',
                encoding="utf-8",
            )
            eng = TemplateEngine(p)
            out = eng.render("child.html", title="velox", show=True, items=["a", "<script>"], raw=Markup("<b>ok</b>"))
            self.assertIn("<h1>VELOX</h1>", out)
            self.assertIn("&lt;script&gt;", out)
            self.assertIn("<b>ok</b>", out)

    def test_04_security_cors_headers_limiter_hash_csrf(self):
        app = Velox(__name__, secret_key="sec-key")
        CORS(app, origins="*")
        SecurityHeaders(app)
        limiter = RateLimiter(app)
        csrf = CSRFProtect(app)
        hasher = PasswordHasher(iterations=10_000)

        h = hasher.hash("s3cr3t!")
        self.assertTrue(hasher.verify("s3cr3t!", h))
        self.assertFalse(hasher.verify("wrong", h))

        @app.post("/submit")
        @limiter.limit(2, per_seconds=60)
        def submit():
            return jsonify({"ok": True})

        client = app.test_client()
        self.assertEqual(client.post("/submit").status_code, 403)
        tok = csrf.generate_token()
        r1 = client.post("/submit", headers={"X-CSRF-Token": tok})
        self.assertEqual(r1.status_code, 200)
        self.assertEqual(r1.headers.get("X-Frame-Options"), "DENY")
        self.assertEqual(r1.headers.get("Access-Control-Allow-Origin"), "*")
        self.assertEqual(client.post("/submit", headers={"X-CSRF-Token": tok}).status_code, 200)
        self.assertEqual(client.post("/submit", headers={"X-CSRF-Token": tok}).status_code, 429)

    def test_05_auth_jwt_login_session_rbac(self):
        app = Velox(__name__, secret_key="auth-secret")
        SessionManager(app, server_side=True)
        lm = LoginManager(app)
        jwt = JWTManager(app)

        class User(UserMixin):
            def __init__(self, uid: str, roles: list[str]):
                self.id = uid
                self.roles = roles

        users = {"1": User("1", ["admin"])}
        lm.user_loader(lambda uid: users.get(uid))

        @app.post("/login")
        def do_login():
            lm.login_user(users["1"])
            return jsonify({"logged_in": True})

        @app.get("/me")
        @login_required
        @roles_required("admin")
        def me():
            return jsonify({"uid": g.current_user.id})

        @app.get("/jwt-me")
        @jwt.required
        def jwt_me():
            return jsonify({"sub": g.current_identity})

        c = app.test_client()
        self.assertEqual(c.get("/me").status_code, 401)
        self.assertEqual(c.post("/login").status_code, 200)
        self.assertEqual(c.get("/me").json["uid"], "1")
        token = jwt.encode("user-99", claims={"roles": ["admin"]})
        self.assertEqual(c.get("/jwt-me", headers={"Authorization": f"Bearer {token}"}).json["sub"], "user-99")

    def test_06_db_orm_migrations_schema_mongo_admin_api(self):
        app = Velox(__name__)
        db = Database(":memory:", app=app)

        @db.register
        class Item(Model):
            __tablename__ = "items"
            id = Column("INTEGER", primary_key=True)
            name = Column("TEXT", nullable=False)

        db.create_all()
        it = db.add(Item(name="Bolt"))
        self.assertEqual(it.id, 1)
        self.assertEqual(db.get(Item, 1).name, "Bolt")

        mig = MigrationManager(db)
        mig.add("001", "add notes", "CREATE TABLE notes (id INTEGER PRIMARY KEY, body TEXT);", "DROP TABLE notes;")
        self.assertEqual(mig.upgrade(), ["001"])
        self.assertTrue(mig.downgrade("001"))

        class ItemSchema(Schema):
            name = Field(str, required=True)
        self.assertEqual(ItemSchema().load({"name": "Flash"})["name"], "Flash")

        mongo = MongoAdapter(app)
        mongo["events"].insert_one({"kind": "deploy"})
        self.assertEqual(mongo["events"].find_one({"kind": "deploy"})["kind"], "deploy")

        admin = AdminPanel(app)
        admin.add_view(ModelView(Item, db))
        api = API(app, title="Velox API")
        ns = Namespace("items", path="/items")

        @ns.route("/")
        class ItemsRes(Resource):
            def get(self):
                """Return all items."""
                return jsonify([x.to_dict() for x in db.all(Item)])

        api.add_namespace(ns)
        c = app.test_client()
        self.assertEqual(c.get("/admin/item").json["items"][0]["name"], "Bolt")
        self.assertEqual(c.get("/api/items/").json[0]["name"], "Bolt")
        self.assertEqual(c.get("/openapi.json").json["openapi"], "3.1.0")
        self.assertEqual(c.get("/docs").status_code, 200)

    def test_07_realtime_forms_i18n_assets_cache_mail_tasks_debug_cli(self):
        app = Velox(__name__, debug=True)
        DebugToolbar(app)
        @app.get("/page")
        def page():
            return "<html><body>Hello</body></html>"
        self.assertIn("velox-debug-toolbar", app.test_client().get("/page").text)

        rt = Realtime(app)
        got = []
        rt.on("chat")(lambda d: got.append(d))
        rt.join_room("lobby", "sid-1")
        rt.emit("chat", {"msg": "hi"}, room="lobby")
        self.assertEqual(got, [{"msg": "hi"}])
        self.assertEqual(rt.room_members("lobby"), {"sid-1"})

        class SignupForm(Form):
            email = EmailField("Email", [DataRequired(), Email()])
            age = IntegerField("Age", [NumberRange(min=18)])
            name = StringField("Name", [Length(min=2)])
        f = SignupForm({"email": "dev@velox.dev", "age": "24", "name": "Ali"})
        self.assertTrue(f.validate())

        i18n = I18n(app)
        i18n.add_translations("fa", {"welcome": "خوش آمدی {name}"})
        i18n.set_locale("fa")
        self.assertTrue(i18n.is_rtl())
        self.assertEqual(i18n._("welcome", name="Velox"), "خوش آمدی Velox")

        with tempfile.TemporaryDirectory() as td:
            p = Path(td)
            (p / "a.css").write_text("/* c */ body { color: #fff; }\n", encoding="utf-8")
            am = AssetManager(app, output_dir=p / "dist")
            am.register("main", Bundle([p / "a.css"], "app.min.css", kind="css"))
            out_css = am.build("main")
            self.assertEqual(out_css.read_text(encoding="utf-8"), "body{color:#fff;}")

            fc = FileCache(p / "cache")
            fc.set("k", {"v": 1}, timeout=60)
            self.assertEqual(fc.get("k"), {"v": 1})

        cache = Cache(app)
        calls = []
        @cache.cached(timeout=60)
        def compute(x):
            calls.append(x)
            return x * 2
        self.assertEqual(compute(5), 10)
        self.assertEqual(compute(5), 10)
        self.assertEqual(len(calls), 1)

        mail = Mail(app, suppress_send=True)
        mail.send(Message(subject="Hi", recipients=["a@b.com"], body="Velox"))
        self.assertEqual(len(mail.outbox), 1)

        sched = Scheduler(app)
        ticks = []
        sched.add_job("ping", lambda: ticks.append(1), seconds=0.01)
        self.assertEqual(sched.run_pending(), ["ping"])

        q = TaskQueue(app, workers=2)
        job = q.enqueue(lambda a, b: a + b, 20, 22)
        self.assertEqual(q.wait(job), 42)
        self.assertEqual(job.status, "finished")

        self.assertEqual(cli_main(["version"]), 0)
        self.assertEqual(cli_main(["info"]), 0)


if __name__ == "__main__":
    unittest.main()
