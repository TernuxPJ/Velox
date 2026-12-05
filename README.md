<p align="center">
  <img src="branding/velox-banner.png" alt="Velox — Unified Python Web Framework" width="100%" />
</p>

<p align="center">
  <strong>One unified, batteries-included WSGI &amp; ASGI Python web framework — 18 native subsystems, full bundled ecosystem, Rubixo-styled Admin &amp; OpenAPI UI, offline fonts, and zero required runtime dependencies.</strong>
</p>

<p align="center">
  <a href="https://ternuxpj.github.io/Velox/"><img src="https://img.shields.io/badge/Live%20Docs-GitHub%20Pages-2563EB?style=for-the-badge" alt="Live Docs" /></a>
  <img src="https://img.shields.io/badge/version-2.0.0-38BDF8?style=for-the-badge" alt="Version 2.0.0" />
  <img src="https://img.shields.io/badge/python-3.10%2B-0EA5E9?style=for-the-badge" alt="Python 3.10+" />
  <img src="https://img.shields.io/badge/subsystems-18%20built--in-22C55E?style=for-the-badge" alt="18 Subsystems" />
  <img src="https://img.shields.io/badge/tests-12%2F12%20passing-10B981?style=for-the-badge" alt="12/12 Tests" />
  <img src="https://img.shields.io/badge/license-MIT-64748B?style=for-the-badge" alt="MIT License" />
</p>

---

## Highlights in Velox v2.0.0

- **Dual WSGI 1.0 &amp; ASGI 3.0 Core** — Write sync `def` or `async def` handlers seamlessly with typed URL routes (`<int:id>`, `<slug:name>`, `<path:file>`), `Blueprint`, `MethodView`, `app.app_context()`, `flash()` / `get_flashed_messages()`, `signals`, and `VeloxTestClient`.
- **Production File Handling** — Built-in RFC 7578 `multipart/form-data` uploads (`request.files`, `FileStorage.save()`, `secure_filename()`) and path-safe `send_from_directory()` with `Accept-Ranges: bytes` / `206 Partial Content` streaming.
- **Built-in Rubixo-Styled UI &amp; Offline Fonts** — Ships `Geist`, `Geist Mono`, and `Vazirmatn` WOFF2 fonts inside the package (`/_velox/fonts/*`), a Workbench-style **Admin Panel (`/admin`)**, interactive **OpenAPI 3.1 Docs (`/docs`)**, and a **modern color-coded request logger** with zero emojis and crisp inline SVG icons.
- **Full Bundled Ecosystem (`velox.ecosystem`)** — All 36+ upstream Flask / Pallets / `pallets-eco` Python packages bundled cleanly inside `velox/_ecosystem/` and accessible via `velox.ecosystem.list_packages()` and `velox.ecosystem.load(...)`.

---

## Installation

```bash
pip install -U git+https://github.com/TernuxPJ/Velox.git
```

Optional production extras:

```bash
pip install "velox[redis,asgi,postgres]"
```

---

## Architecture — 18 Unified Subsystems

| # | Module | Capabilities |
|---|--------|--------------|
| 1 | `velox.core` | WSGI + ASGI engine, typed Router, `Blueprint`, `MethodView`, `flash()`, `app_context()`, `signals`, Timed HMAC Signing, `VeloxTestClient`, modern ANSI logger |
| 2 | `velox.http` | `Request`, `Response`, `StreamingResponse`, `jsonify`, `redirect`, `send_file`, `send_from_directory` (`Range 206`), `multipart` `FileStorage` &amp; `secure_filename`, Gzip `Compress` |
| 3 | `velox.templates` | Auto-escaping `Markup`, `{% extends %}`/`{% block %}`, `{% include %}`, `{% if %}`/`{% elif %}`/`{% else %}`, `{% for %}` (`loop.index`/`first`/`last`), 15 filters incl. `tojson` |
| 4 | `velox.security` | `CORS`, CSP/HSTS `SecurityHeaders`, sliding-window `RateLimiter`, PBKDF2 `PasswordHasher`, `CSRFProtect` |
| 5 | `velox.auth` | Pure-Python HS256 `JWTManager`, session `LoginManager` + `UserMixin`, `@login_required`, `@roles_required` RBAC |
| 6 | `velox.db` | SQLite ORM (`Database`/`Model`/`Column` + `update`/`count`/`paginate`), `MigrationManager`, `Schema` validator, `MongoAdapter` |
| 7 | `velox.api` | Class-based `Resource` &amp; `Namespace`, automatic OpenAPI 3.1 (`/openapi.json`) &amp; interactive `/docs` |
| 8 | `velox.realtime` | Event &amp; room pub/sub broker (`Realtime`, `on`, `emit`, `join_room`, `leave_room`) |
| 9 | `velox.forms` | Declarative `Form`, typed fields, validators (`DataRequired`, `Email`, `Length`, `NumberRange`, `EqualTo`) |
| 10 | `velox.admin` | Rubixo Workbench-styled `AdminPanel` &amp; `ModelView` live CRUD (`/admin`) |
| 11 | `velox.i18n` | Translation catalogs (`gettext`/`_`), currency formatting, automatic RTL detection (`fa`, `ar`, `he`, `ur`) |
| 12 | `velox.assets` | CSS/JS `AssetManager` &amp; `Bundle` minification + SHA-256 fingerprinting |
| 13 | `velox.cache` | `MemoryCache`, `FileCache`, `RedisCache` (auto-fallback), TTL expiry, `@cache.cached()` |
| 14 | `velox.session` | Server-side &amp; signed-cookie `SessionManager` |
| 15 | `velox.mail` | SMTP `Mail` + `Message` sender with built-in testing outbox |
| 16 | `velox.tasks` | Interval &amp; cron `Scheduler` (`add_cron`) + thread-pool `TaskQueue` |
| 17 | `velox.debug` | Gzip-safe floating `DebugToolbar` with latency &amp; SQL query counter |
| 18 | `velox.cli` | `velox version`, `velox info`, `velox new <project>` |

---

## Quickstart

```python
from velox import (
    Velox, CORS, SecurityHeaders, Compress, DebugToolbar,
    Database, Model, Column, AdminPanel, ModelView,
    API, Namespace, Resource, jsonify,
)

app = Velox(__name__, debug=True)
Compress(app)
CORS(app)
SecurityHeaders(app)
DebugToolbar(app)

db = Database(":memory:", app=app)

@db.register
class Project(Model):
    __tablename__ = "projects"
    id = Column("INTEGER", primary_key=True)
    name = Column("TEXT", nullable=False)

db.create_all()
db.add(Project(name="Velox Core"))

admin = AdminPanel(app, title="Velox Admin")
admin.add_view(ModelView(Project, db))

api = API(app, title="Velox API", version="2.0.0")
ns = Namespace("projects", path="/projects")

@ns.route("/")
class Projects(Resource):
    def get(self):
        """Return all projects."""
        return jsonify([p.to_dict() for p in db.all(Project)])

api.add_namespace(ns)

@app.get("/hello/<slug:name>")
async def hello(name: str):
    return jsonify({"framework": "Velox", "version": "2.0.0", "hello": name})

if __name__ == "__main__":
    app.run(port=8000)
```

---

## Full-Stack Starter (`examples/velox_studio_app.py`)

Run the included bilingual (English + Persian RTL) starter project featuring Pro Admin, OpenAPI `/docs`, SQLite ORM CRUD, Realtime events, and background `TaskQueue`:

```bash
python3 examples/velox_studio_app.py
```

## Bundled Ecosystem Bridge

```python
import velox

print(velox.ecosystem.list_packages())
jinja2 = velox.ecosystem.load("jinja2")
```

## Testing &amp; CLI

```bash
python3 -m unittest discover -s tests -v
velox version
velox info
velox new my_service
```

---

<p align="center">
  <strong><a href="https://ternuxpj.github.io/Velox/">Live Documentation Portal</a></strong> · Built under the MIT License
</p>
