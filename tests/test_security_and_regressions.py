"""Security hardening, edge-case, and regression test suite for Velox."""
from __future__ import annotations

import asyncio
import base64
import json
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import MagicMock

from velox import (
    API,
    AdminPanel,
    AssetManager,
    Bundle,
    CORS,
    Column,
    Compress,
    Database,
    DebugToolbar,
    FileCache,
    HTTPException,
    JWTManager,
    LoginManager,
    MethodView,
    Model,
    ModelView,
    Namespace,
    NumberRange,
    PasswordField,
    PasswordHasher,
    RateLimiter,
    RedisCache,
    Request,
    Resource,
    Response,
    Scheduler,
    SecurityHeaders,
    SessionManager,
    TaskQueue,
    TemplateEngine,
    UserMixin,
    Velox,
    abort,
    jsonify,
    redirect,
    send_file,
    send_from_directory,
)
from velox.assets.bundler import minify_js


class VeloxSecurityAndRegressionTests(unittest.TestCase):
    def test_01_orm_blocks_sql_injection_and_is_thread_safe(self):
        db = Database(":memory:")

        @db.register
        class Item(Model):
            __tablename__ = "items"
            id = Column("INTEGER", primary_key=True)
            name = Column("TEXT", nullable=False)

        db.create_all()
        db.add(Item(name="alpha"))

        with self.assertRaises(ValueError):
            db.filter_by(Item, **{"name = 'alpha' OR 1": 1})

        errors: list[Exception] = []

        def worker(i: int) -> None:
            try:
                db.add(Item(name=f"item-{i}"))
            except Exception as exc:
                errors.append(exc)

        threads = [threading.Thread(target=worker, args=(i,)) for i in range(10)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        self.assertEqual(errors, [])
        self.assertEqual(db.count(Item), 11)

    def test_02_send_from_directory_blocks_prefix_traversal_and_bad_range(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            pub = root / "static"
            secret = root / "static_secret"
            pub.mkdir()
            secret.mkdir()
            (pub / "hello.txt").write_bytes(b"0123456789")
            (secret / "flag.txt").write_bytes(b"TOP_SECRET")

            app = Velox(__name__)

            @app.get("/files/<path:fname>")
            def serve(fname: str):
                return send_from_directory(pub, fname)

            client = app.test_client()
            # Classic startswith prefix bypass attempt
            self.assertEqual(client.get("/files/../static_secret/flag.txt").status_code, 404)
            # Malformed range should not crash with 500
            r_bad = client.get("/files/hello.txt", headers={"Range": "bytes=abc-def"})
            self.assertEqual(r_bad.status_code, 200)
            self.assertEqual(r_bad.body, b"0123456789")
            # Suffix range works
            r_suf = client.get("/files/hello.txt", headers={"Range": "bytes=-4"})
            self.assertEqual(r_suf.status_code, 206)
            self.assertEqual(r_suf.body, b"6789")

    def test_03_redirect_prevents_crlf_and_xss_and_send_file_sanitizes_disposition(self):
        r = redirect("/ok\r\nSet-Cookie: evil=1<script>alert(1)</script>")
        self.assertNotIn("\r", r.headers["Location"])
        self.assertNotIn("\n", r.headers["Location"])
        self.assertNotIn("<script>", r.text)
        self.assertIn("&lt;script&gt;", r.text)

        with tempfile.TemporaryDirectory() as td:
            fp = Path(td) / "report.txt"
            fp.write_text("hi", encoding="utf-8")
            rf = send_file(fp, as_attachment=True, download_name='bad"\r\nX-Injected: 1.txt')
            disp = rf.headers["Content-Disposition"]
            self.assertNotIn("\r", disp)
            self.assertNotIn("\n", disp)

    def test_04_template_engine_traversal_dunder_and_mixed_type_comparison(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            tpl_dir = root / "templates"
            tpl_dir.mkdir()
            (root / "secret.txt").write_text("SECRET_DATA", encoding="utf-8")
            (tpl_dir / "ok.html").write_text(
                '{% if count == "5" %}eq{% else %}neq{% endif %}:{{ obj.__class__ }}',
                encoding="utf-8",
            )
            (tpl_dir / "bad_inc.html").write_text('{% include "../secret.txt" %}', encoding="utf-8")

            eng = TemplateEngine(tpl_dir)
            with self.assertRaises(PermissionError):
                eng.render("../secret.txt")
            with self.assertRaises(PermissionError):
                eng.render("bad_inc.html")

            rendered = eng.render("ok.html", count=5, obj=object())
            self.assertEqual(rendered, "neq:")

    def test_05_jwt_security_hardening(self):
        # Missing secret must fail fast
        bare_jwt = JWTManager()
        with self.assertRaises(RuntimeError):
            bare_jwt.encode("alice")

        app = Velox(__name__, secret_key="super-strong-jwt-secret")
        jwt = JWTManager(app)

        @app.get("/protected")
        @jwt.required
        def protected():
            return {"ok": True}

        client = app.test_client()
        # Malformed base64/JSON must return 401, not 500
        self.assertEqual(client.get("/protected", headers={"Authorization": "Bearer !!!.@@@.###"}).status_code, 401)

        # alg=none forgery must be rejected
        h_none = base64.urlsafe_b64encode(json.dumps({"alg": "none", "typ": "JWT"}).encode()).rstrip(b"=").decode()
        p_none = base64.urlsafe_b64encode(json.dumps({"sub": "admin", "exp": int(time.time()) + 3600, "type": "access"}).encode()).rstrip(b"=").decode()
        self.assertEqual(client.get("/protected", headers={"Authorization": f"Bearer {h_none}.{p_none}."}).status_code, 401)

        # Refresh token must be rejected on @jwt.required access route
        refresh_tok = jwt.encode("alice", token_type="refresh")
        self.assertEqual(client.get("/protected", headers={"Authorization": f"Bearer {refresh_tok}"}).status_code, 401)

        # Future nbf token must be rejected
        nbf_tok = jwt.encode("alice", claims={"nbf": int(time.time()) + 600})
        self.assertEqual(client.get("/protected", headers={"Authorization": f"Bearer {nbf_tok}"}).status_code, 401)

        # Valid access token succeeds
        access_tok = jwt.encode("alice")
        self.assertEqual(client.get("/protected", headers={"Authorization": f"Bearer {access_tok}"}).status_code, 200)

    def test_06_session_fixation_prevention_and_login_rotation(self):
        app = Velox(__name__, secret_key="sess-secret")
        sm = SessionManager(app, server_side=True)
        lm = LoginManager(app)

        class U(UserMixin):
            def __init__(self, uid: str):
                self.id = uid

        lm.user_loader(lambda uid: U(uid))

        @app.post("/login")
        def do_login():
            lm.login_user(U("42"))
            return {"logged_in": True}

        client = app.test_client()
        # Attacker forces an unknown session cookie
        r1 = client.post("/login", headers={"Cookie": "velox_session=attacker-fixed-sid"})
        self.assertEqual(r1.status_code, 200)
        # Server must NOT store session under attacker's SID
        self.assertIsNone(sm.store.get("attacker-fixed-sid"))
        self.assertNotEqual(client.cookies.get("velox_session"), "attacker-fixed-sid")

        # Subsequent login rotates the existing SID
        first_sid = client.cookies["velox_session"]
        r2 = client.post("/login")
        self.assertEqual(r2.status_code, 200)
        second_sid = client.cookies["velox_session"]
        self.assertNotEqual(first_sid, second_sid)
        self.assertIsNone(sm.store.get(first_sid))

    def test_07_cors_blocks_wildcard_credentials_and_merges_vary(self):
        with self.assertRaises(ValueError):
            CORS(origins="*", supports_credentials=True)

        app = Velox(__name__)
        CORS(app, origins=["https://app.example.com"], supports_credentials=True)
        Compress(app, min_size=10)

        @app.get("/data")
        def data():
            return {"payload": "x" * 200}

        client = app.test_client()
        r = client.get("/data", headers={"Origin": "https://app.example.com", "Accept-Encoding": "gzip"})
        self.assertEqual(r.headers.get("Access-Control-Allow-Origin"), "https://app.example.com")
        self.assertEqual(r.headers.get("Access-Control-Allow-Credentials"), "true")
        vary = r.headers.get("Vary", "")
        self.assertIn("Origin", vary)
        self.assertIn("Accept-Encoding", vary)

        # Disallowed origin gets no ACAO header
        r_bad = client.get("/data", headers={"Origin": "https://evil.example.com"})
        self.assertNotIn("Access-Control-Allow-Origin", r_bad.headers)

    def test_08_password_hasher_validation(self):
        ph = PasswordHasher(iterations=10_000)
        h = ph.hash("secret123")
        self.assertTrue(ph.verify("secret123", h))
        self.assertFalse(ph.verify("secret123", "pbkdf2:md5:1000$AAAA$BBBB"))
        self.assertFalse(ph.verify("secret123", "other:sha256:1000$AAAA$BBBB"))
        self.assertFalse(ph.verify("secret123", "pbkdf2:sha256:99999999$AAAA$BBBB"))

    def test_09_xss_escaping_in_debug_toolbar_admin_and_openapi(self):
        app = Velox(__name__, debug=True)
        DebugToolbar(app)
        db = Database(":memory:", app=app)

        @db.register
        class Note(Model):
            __tablename__ = "notes"
            id = Column("INTEGER", primary_key=True)
            title = Column("TEXT", nullable=False)

        db.create_all()
        admin = AdminPanel(app, title="Admin </script><script>alert(1)</script>")
        admin.add_view(ModelView(Note, db))

        api = API(app, title="API <script>x</script>")
        ns = Namespace("notes", path="/notes")

        @ns.route("/")
        class NotesRes(Resource):
            def get(self):
                """List </script><img onerror=alert(1)>"""
                return jsonify([])

        api.add_namespace(ns)

        @app.get("/echo/<path:p>")
        def echo(p: str):
            return Response("<html><body>ok</body></html>")

        client = app.test_client()
        # DebugToolbar escapes req.path
        r_dbg = client.get("/echo/<script>alert(1)</script>")
        self.assertNotIn("<script>alert(1)</script>", r_dbg.text)
        self.assertIn("&lt;script&gt;", r_dbg.text)

        # Admin panel escapes title and handles invalid JSON payload cleanly
        r_adm = client.get("/admin")
        self.assertNotIn("</script><script>alert(1)", r_adm.text)
        self.assertIn("escHtml", r_adm.text)
        self.assertEqual(client.post("/admin/note", json_body=["not-a-dict"]).status_code, 400)
        self.assertEqual(client.post("/admin/note", json_body={}).status_code, 400)

        # OpenAPI docs escapes script breakout
        r_docs = client.get("/docs")
        self.assertNotIn("</script><img", r_docs.text)
        self.assertIn("escHtml", r_docs.text)

    def test_10_async_500_asgi_client_ip_error_hooks_url_for_and_method_view(self):
        app = Velox(__name__, debug=False)
        SecurityHeaders(app)

        @app.get("/boom")
        async def boom():
            raise RuntimeError("sensitive internal detail")

        @app.get("/ip")
        async def show_ip():
            from velox import request
            return {"ip": request.remote_addr}

        @app.get("/item/<string:slug>", endpoint="item_detail")
        def item_detail(slug: str):
            return {"slug": slug}

        class SafeView(MethodView):
            def get(self):
                return {"ok": True}

        app.router.add("/mv", SafeView.as_view("safe_view"), methods=["GET", "AS_VIEW"])

        # Async 500 returns 500 JSON without leaking internal exception in non-debug mode
        client = app.test_client()
        r_boom = asyncio.run(client.open_async("GET", "/boom"))
        self.assertEqual(r_boom.status_code, 500)
        self.assertNotIn("sensitive internal detail", r_boom.text)

        # HTTPException (404) still receives SecurityHeaders after_request hook
        r_404 = client.get("/does-not-exist")
        self.assertEqual(r_404.status_code, 404)
        self.assertEqual(r_404.headers.get("X-Content-Type-Options"), "nosniff")

        # ASGI extracts client remote_addr
        sent: list[dict] = []

        async def receive():
            return {"type": "http.request", "body": b"", "more_body": False}

        async def send(msg):
            sent.append(msg)

        asyncio.run(app.asgi({"type": "http", "method": "GET", "path": "/ip", "client": ("203.0.113.9", 54321)}, receive, send))
        self.assertEqual(json.loads(sent[1]["body"].decode())["ip"], "203.0.113.9")

        # Router.url_for handles backslashes without re.error
        self.assertEqual(app.url_for("item_detail", slug=r"a\1b"), r"/item/a\1b")

        # MethodView blocks non-HTTP methods like AS_VIEW
        self.assertEqual(client.open("AS_VIEW", "/mv").status_code, 405)

    def test_11_request_cookies_and_wsgi_content_length_resilience(self):
        req = Request(headers={"cookie": "bad name=1; good=ok"})
        self.assertIsInstance(req.cookies, dict)

        req_wsgi = Request.from_wsgi({"REQUEST_METHOD": "GET", "PATH_INFO": "/", "CONTENT_LENGTH": "not-a-number"})
        self.assertEqual(req_wsgi.data, b"")

    def test_12_cache_scheduler_assets_validators_and_studio_smoke(self):
        with tempfile.TemporaryDirectory() as td:
            fc = FileCache(td)
            fc.set("k", {"a": 1})
            self.assertEqual(fc.get("k"), {"a": 1})
            # Corrupt cache file must recover cleanly
            fc._path("k").write_text("{corrupt-json", encoding="utf-8")
            self.assertEqual(fc.get("k", "fallback"), "fallback")

            # AssetManager JS minifier preserves https:// URLs and blocks traversal
            self.assertIn("https://example.com/api", minify_js('const u = "https://example.com/api"; // comment'))
            src = Path(td) / "a.js"
            src.write_text('const x = "https://velox.dev";', encoding="utf-8")
            am = AssetManager(output_dir=Path(td) / "dist")
            am.register("evil", Bundle([src], "../escape.js", kind="js"))
            with self.assertRaises(PermissionError):
                am.build("evil")

        # RedisCache.delete delegates to Redis client when connected
        rc = RedisCache(url="redis://127.0.0.1:1/0")
        mock_redis = MagicMock()
        rc._client = mock_redis
        rc.delete("session:1")
        mock_redis.delete.assert_called_once_with("session:1")

        # Scheduler survives a failing job and still runs healthy jobs
        sched = Scheduler()
        ran = []

        def bad_job():
            raise RuntimeError("boom")

        def good_job():
            ran.append("ok")

        j_bad = sched.add_job("bad", bad_job, seconds=1)
        sched.add_job("good", good_job, seconds=1)
        sched.run_pending()
        self.assertEqual(ran, ["ok"])
        self.assertEqual(j_bad.last_error, "boom")

        # TaskQueue graceful shutdown
        tq = TaskQueue(workers=2)
        job = tq.enqueue(lambda a, b: a + b, 2, 3)
        self.assertEqual(tq.wait(job), 5)
        tq.shutdown(wait=True)

        # NumberRange handles non-numeric input safely & PasswordField does not echo value
        self.assertEqual(NumberRange(min=0, max=10)(None, "abc"), "Must be a valid number.")
        pf = PasswordField("Password")
        pf.name = "password"
        self.assertNotIn("my-secret", pf.render_html("my-secret"))

        # Studio example smoke test
        from examples.velox_studio_app import create_app
        studio = create_app()
        sc = studio.test_client()
        self.assertEqual(sc.get("/").status_code, 200)
        self.assertEqual(sc.get("/api/overview").status_code, 200)
        self.assertEqual(sc.get("/docs").status_code, 200)
        self.assertEqual(sc.get("/admin").status_code, 200)


if __name__ == "__main__":
    unittest.main()
