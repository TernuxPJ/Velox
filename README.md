<p align="center">
  <img src="branding/velox-banner.png" alt="Velox — Unified Python Web Framework" width="100%" />
</p>

<h1 align="center">Velox</h1>
<p align="center">
  <strong>One unified, batteries-included WSGI &amp; ASGI Python web framework — 18 subsystems, zero fragmentation, zero required runtime dependencies.</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/version-2.0.0-2563EB?style=for-the-badge" alt="Version" />
  <img src="https://img.shields.io/badge/python-3.10%2B-38BDF8?style=for-the-badge" alt="Python 3.10+" />
  <img src="https://img.shields.io/badge/subsystems-18%20built--in-0EA5E9?style=for-the-badge" alt="18 Subsystems" />
  <img src="https://img.shields.io/badge/dependencies-0%20required-22C55E?style=for-the-badge" alt="Zero Dependencies" />
  <img src="https://img.shields.io/badge/license-MIT-64748B?style=for-the-badge" alt="MIT License" />
</p>

---

## Why Velox?

Instead of stitching together 30+ separate micro-packages with mismatched versions and inconsistent APIs, **Velox** ships **18 tightly integrated subsystems** inside a single installable `velox` package — supporting both **WSGI 1.0** and **ASGI 3.0 (`async`/`await`)** out of the box.

## Architecture (18 Built-in Subsystems)

| # | Module | Capabilities |
|---|--------|--------------|
| 1 | `velox.core` | WSGI + ASGI engine, typed URL router, Blueprints, Signals, Timed HMAC Signing, `VeloxTestClient` |
| 2 | `velox.http` | `Request`, `Response`, `StreamingResponse`, `jsonify`, `redirect`, `send_file`, Gzip `Compress` |
| 3 | `velox.templates` | Auto-escaping `Markup`, `{{ var\|filter }}`, `{% if %}`, `{% for %}`, `{% extends %}`/`{% block %}` |
| 4 | `velox.security` | `CORS`, `SecurityHeaders` (CSP/HSTS), sliding-window `RateLimiter`, `PasswordHasher`, `CSRFProtect` |
| 5 | `velox.auth` | HS256 `JWTManager`, session `LoginManager` + `UserMixin`, `@roles_required` RBAC |
| 6 | `velox.db` | SQLite ORM (`Database`/`Model`/`Column`), `MigrationManager`, `Schema` validator, `MongoAdapter` |
| 7 | `velox.api` | Class-based `Resource`, `Namespace`, auto-generated OpenAPI 3.1 (`/openapi.json`) & `/docs` |
| 8 | `velox.realtime` | Event & room pub/sub broker (`Realtime`, `join_room`, `leave_room`, `emit`) |
| 9 | `velox.forms` | Declarative `Form`, typed fields, validators (`DataRequired`, `Email`, `Length`, `NumberRange`, `EqualTo`) |
| 10 | `velox.admin` | Auto-generated Obsidian `AdminPanel` & `ModelView` CRUD endpoints |
| 11 | `velox.i18n` | Translation catalogs (`gettext`/`_`), currency formatting, automatic RTL detection (`fa`, `ar`, `he`, `ur`) |
| 12 | `velox.assets` | CSS & JS `AssetManager` / `Bundle` minification & SHA-256 cache fingerprinting |
| 13 | `velox.cache` | `MemoryCache`, `FileCache`, TTL expiry, and `@cache.cached()` decorator |
| 14 | `velox.session` | Server-side & signed-cookie `SessionManager` |
| 15 | `velox.mail` | Sync SMTP `Mail` + `Message` with built-in testing outbox |
| 16 | `velox.tasks` | Interval `Scheduler` + thread-pool `TaskQueue` with job status/results |
| 17 | `velox.debug` | Floating Obsidian HTML `DebugToolbar` with latency & SQL query counter |
| 18 | `velox.cli` | `velox new`, `velox version`, `velox info` command-line tooling |

## Quickstart

```python
from velox import Velox, CORS, SecurityHeaders, JWTManager, jsonify

app = Velox(__name__, debug=True)
CORS(app)
SecurityHeaders(app)
jwt = JWTManager(app)

@app.get("/hello/<slug:name>")
async def hello(name: str):
    return jsonify({"message": f"Hello, {name}!", "engine": "Velox"})

if __name__ == "__main__":
    app.run(port=8000)
```

## Testing

```bash
python3 -m unittest discover -s tests -v
```
