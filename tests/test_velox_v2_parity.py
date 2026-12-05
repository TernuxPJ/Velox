import tempfile
import unittest
from pathlib import Path

from velox import (
    Column,
    Database,
    FileStorage,
    MethodView,
    Model,
    RedisCache,
    Scheduler,
    TemplateEngine,
    Velox,
    flash,
    get_flashed_messages,
    jsonify,
    request,
    secure_filename,
    send_from_directory,
)
from velox.cli.main import main as cli_main


class VeloxV2ParityTests(unittest.TestCase):
    def test_01_multipart_file_upload_and_secure_filename(self):
        self.assertEqual(secure_filename("../../evil file!!.png"), "evil_file.png")
        app = Velox(__name__)

        @app.post("/upload")
        def upload():
            f = request.files.get("avatar")
            return jsonify({"field": request.form.get("title"), "name": f.filename if f else "", "size": f.size if f else 0})

        boundary = "VeloxBoundary123"
        body = (
            f"--{boundary}\r\n"
            'Content-Disposition: form-data; name="title"\r\n\r\n'
            f"ProfilePic\r\n"
            f"--{boundary}\r\n"
            'Content-Disposition: form-data; name="avatar"; filename="my photo.png"\r\n'
            "Content-Type: image/png\r\n\r\n"
            f"PNGDATA123\r\n"
            f"--{boundary}--\r\n"
        ).encode("utf-8")

        r = app.test_client().post(
            "/upload",
            data=body,
            headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
        )
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json["field"], "ProfilePic")
        self.assertEqual(r.json["name"], "my_photo.png")
        self.assertEqual(r.json["size"], 10)

    def test_02_flash_messages_method_view_and_app_context(self):
        app = Velox(__name__)

        class PingView(MethodView):
            def get(self):
                flash("Welcome to Velox v2!", "success")
                msgs = get_flashed_messages(with_categories=True)
                return jsonify({"flashes": msgs})

        app.router.add("/ping", PingView.as_view("ping"), methods=["GET"])
        r = app.test_client().get("/ping")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json["flashes"], [["success", "Welcome to Velox v2!"]])

        with app.app_context():
            from velox import current_app
            self.assertIs(current_app._get_current(), app)

    def test_03_send_from_directory_and_range_206(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td)
            (p / "hello.txt").write_bytes(b"0123456789ABCDEF")
            app = Velox(__name__)

            @app.get("/files/<path:name>")
            def dl(name: str):
                return send_from_directory(p, name)

            c = app.test_client()
            r_full = c.get("/files/hello.txt")
            self.assertEqual(r_full.status_code, 200)
            self.assertEqual(r_full.body, b"0123456789ABCDEF")

            r_part = c.get("/files/hello.txt", headers={"Range": "bytes=4-9"})
            self.assertEqual(r_part.status_code, 206)
            self.assertEqual(r_part.body, b"456789")
            self.assertEqual(r_part.headers.get("Content-Range"), "bytes 4-9/16")

    def test_04_templates_include_elif_loop_and_filters(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td)
            (p / "part.html").write_text("<b>{{ tag|capitalize }}</b>", encoding="utf-8")
            (p / "main.html").write_text(
                '{% include "part.html" %}'
                '{% if score > 90 %}A{% elif score > 70 %}B{% else %}C{% endif %}'
                '{% for item in items %}[{{ loop.index }}:{{ item }}]{% endfor %}'
                '{{ data|tojson }}',
                encoding="utf-8",
            )
            out = TemplateEngine(p).render("main.html", tag="velox", score=80, items=["x", "y"], data={"ok": True})
            self.assertIn("<b>Velox</b>", out)
            self.assertIn("B[1:x][2:y]", out)
            self.assertIn("&quot;ok&quot;: true", out)

    def test_05_orm_update_count_paginate_redis_and_cron(self):
        db = Database(":memory:")

        @db.register
        class Post(Model):
            __tablename__ = "posts"
            id = Column("INTEGER", primary_key=True)
            title = Column("TEXT", nullable=False)

        db.create_all()
        for i in range(1, 8):
            db.add(Post(title=f"Post {i}"))
        self.assertEqual(db.count(Post), 7)
        p1 = db.get(Post, 1)
        p1.title = "Updated Post 1"
        db.update(p1)
        self.assertEqual(db.get(Post, 1).title, "Updated Post 1")

        page = db.paginate(Post, page=2, per_page=3)
        self.assertEqual(page["total"], 7)
        self.assertEqual(page["pages"], 3)
        self.assertEqual(len(page["items"]), 3)

        rc = RedisCache()
        rc.set("k", {"v": 2}, timeout=30)
        self.assertEqual(rc.get("k"), {"v": 2})

        sched = Scheduler()
        hits = []
        sched.add_cron("*/1 * * * *", lambda: hits.append(1))
        self.assertTrue(len(sched.jobs) == 1)

        self.assertEqual(cli_main(["version"]), 0)


if __name__ == "__main__":
    unittest.main()
