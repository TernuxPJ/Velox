"""Unified Bridge to all 62 Full-Source Ecosystem Packages Bundled Inside Velox."""
from __future__ import annotations

import importlib
import sys
from pathlib import Path
from typing import Any

ECOSYSTEM_DIR = Path(__file__).resolve().parent / "_ecosystem"

BUNDLED_PACKAGES: list[dict[str, Any]] = [
  {
    "package": "blinker",
    "source_repo": "blinker",
    "category": "01_core_pallets",
    "files": 4
  },
  {
    "package": "click",
    "source_repo": "click",
    "category": "01_core_pallets",
    "files": 18
  },
  {
    "package": "flask",
    "source_repo": "flask",
    "category": "01_core_pallets",
    "files": 26
  },
  {
    "package": "itsdangerous",
    "source_repo": "itsdangerous",
    "category": "01_core_pallets",
    "files": 9
  },
  {
    "package": "jinja2",
    "source_repo": "jinja",
    "category": "01_core_pallets",
    "files": 26
  },
  {
    "package": "markupsafe",
    "source_repo": "markupsafe",
    "category": "01_core_pallets",
    "files": 5
  },
  {
    "package": "quart",
    "source_repo": "quart",
    "category": "01_core_pallets",
    "files": 35
  },
  {
    "package": "werkzeug",
    "source_repo": "werkzeug",
    "category": "01_core_pallets",
    "files": 61
  },
  {
    "package": "flask_bcrypt",
    "source_repo": "flask-bcrypt",
    "category": "02_auth_security_cors",
    "files": 1
  },
  {
    "package": "test_bcrypt",
    "source_repo": "flask-bcrypt",
    "category": "02_auth_security_cors",
    "files": 1
  },
  {
    "package": "flask_cors",
    "source_repo": "flask-cors",
    "category": "02_auth_security_cors",
    "files": 5
  },
  {
    "package": "flask_jwt_extended",
    "source_repo": "flask-jwt-extended",
    "category": "02_auth_security_cors",
    "files": 11
  },
  {
    "package": "flask_limiter",
    "source_repo": "flask-limiter",
    "category": "02_auth_security_cors",
    "files": 15
  },
  {
    "package": "flask_login",
    "source_repo": "flask-login",
    "category": "02_auth_security_cors",
    "files": 8
  },
  {
    "package": "flask_security",
    "source_repo": "flask-security",
    "category": "02_auth_security_cors",
    "files": 123
  },
  {
    "package": "flask_talisman",
    "source_repo": "flask-talisman",
    "category": "02_auth_security_cors",
    "files": 3
  },
  {
    "package": "flask_migrate",
    "source_repo": "Flask-Migrate",
    "category": "03_database_orm",
    "files": 18
  },
  {
    "package": "flask_marshmallow",
    "source_repo": "flask-marshmallow",
    "category": "03_database_orm",
    "files": 6
  },
  {
    "package": "flask_pymongo",
    "source_repo": "flask-pymongo",
    "category": "03_database_orm",
    "files": 5
  },
  {
    "package": "flask_sqlalchemy",
    "source_repo": "flask-sqlalchemy",
    "category": "03_database_orm",
    "files": 11
  },
  {
    "package": "flask_socketio",
    "source_repo": "Flask-SocketIO",
    "category": "04_api_realtime",
    "files": 3
  },
  {
    "package": "flask_restful",
    "source_repo": "flask-restful",
    "category": "04_api_realtime",
    "files": 10
  },
  {
    "package": "flask_restx",
    "source_repo": "flask-restx",
    "category": "04_api_realtime",
    "files": 24
  },
  {
    "package": "flask_smorest",
    "source_repo": "flask-smorest",
    "category": "04_api_realtime",
    "files": 17
  },
  {
    "package": "flask_admin",
    "source_repo": "flask-admin",
    "category": "05_forms_admin_i18n",
    "files": 285
  },
  {
    "package": "flask_assets",
    "source_repo": "flask-assets",
    "category": "05_forms_admin_i18n",
    "files": 1
  },
  {
    "package": "flask_babel",
    "source_repo": "flask-babel",
    "category": "05_forms_admin_i18n",
    "files": 2
  },
  {
    "package": "flask_wtf",
    "source_repo": "flask-wtf",
    "category": "05_forms_admin_i18n",
    "files": 10
  },
  {
    "package": "wtforms",
    "source_repo": "wtforms",
    "category": "05_forms_admin_i18n",
    "files": 57
  },
  {
    "package": "cachelib",
    "source_repo": "cachelib",
    "category": "06_caching_sessions_mail_utils",
    "files": 14
  },
  {
    "package": "flask_apscheduler",
    "source_repo": "flask-apscheduler",
    "category": "06_caching_sessions_mail_utils",
    "files": 6
  },
  {
    "package": "flask_caching",
    "source_repo": "flask-caching",
    "category": "06_caching_sessions_mail_utils",
    "files": 15
  },
  {
    "package": "flask_compress",
    "source_repo": "flask-compress",
    "category": "06_caching_sessions_mail_utils",
    "files": 4
  },
  {
    "package": "flask_debugtoolbar",
    "source_repo": "flask-debugtoolbar",
    "category": "06_caching_sessions_mail_utils",
    "files": 172
  },
  {
    "package": "flask_mail",
    "source_repo": "flask-mail",
    "category": "06_caching_sessions_mail_utils",
    "files": 2
  },
  {
    "package": "flask_rq",
    "source_repo": "flask-rq",
    "category": "06_caching_sessions_mail_utils",
    "files": 8
  },
  {
    "package": "flask_session",
    "source_repo": "flask-session",
    "category": "06_caching_sessions_mail_utils",
    "files": 21
  },
  {
    "package": "click_bash42_completion",
    "source_repo": "click-bash4.2-completion",
    "category": "08_pallets_eco_extra",
    "files": 1
  },
  {
    "package": "croniter",
    "source_repo": "croniter",
    "category": "08_pallets_eco_extra",
    "files": 2
  },
  {
    "package": "flask_alembic",
    "source_repo": "flask-alembic",
    "category": "08_pallets_eco_extra",
    "files": 4
  },
  {
    "package": "flask_classful",
    "source_repo": "flask-classful",
    "category": "08_pallets_eco_extra",
    "files": 1
  },
  {
    "package": "config",
    "source_repo": "flask-dramatiq",
    "category": "08_pallets_eco_extra",
    "files": 1
  },
  {
    "package": "example",
    "source_repo": "flask-dramatiq",
    "category": "08_pallets_eco_extra",
    "files": 1
  },
  {
    "package": "flask_dramatiq",
    "source_repo": "flask-dramatiq",
    "category": "08_pallets_eco_extra",
    "files": 1
  },
  {
    "package": "flask_environments",
    "source_repo": "flask-environments",
    "category": "08_pallets_eco_extra",
    "files": 1
  },
  {
    "package": "flask_jsonschema",
    "source_repo": "flask-jsonschema",
    "category": "08_pallets_eco_extra",
    "files": 1
  },
  {
    "package": "tests",
    "source_repo": "flask-jsonschema",
    "category": "08_pallets_eco_extra",
    "files": 1
  },
  {
    "package": "flask_jwt",
    "source_repo": "flask-jwt",
    "category": "08_pallets_eco_extra",
    "files": 1
  },
  {
    "package": "flask_negotiate",
    "source_repo": "flask-negotiate",
    "category": "08_pallets_eco_extra",
    "files": 1
  },
  {
    "package": "flask_openid",
    "source_repo": "flask-openid",
    "category": "08_pallets_eco_extra",
    "files": 1
  },
  {
    "package": "flask_orjson",
    "source_repo": "flask-orjson",
    "category": "08_pallets_eco_extra",
    "files": 3
  },
  {
    "package": "flask_principal",
    "source_repo": "flask-principal",
    "category": "08_pallets_eco_extra",
    "files": 1
  },
  {
    "package": "flask_pydantic",
    "source_repo": "flask-pydantic",
    "category": "08_pallets_eco_extra",
    "files": 5
  },
  {
    "package": "flask_social",
    "source_repo": "flask-social",
    "category": "08_pallets_eco_extra",
    "files": 13
  },
  {
    "package": "flask_sqlalchemy_lite",
    "source_repo": "flask-sqlalchemy-lite",
    "category": "08_pallets_eco_extra",
    "files": 5
  },
  {
    "package": "flask_stache",
    "source_repo": "flask-stache",
    "category": "08_pallets_eco_extra",
    "files": 1
  },
  {
    "package": "flask_ujson",
    "source_repo": "flask-ujson",
    "category": "08_pallets_eco_extra",
    "files": 3
  },
  {
    "package": "secure_cookie",
    "source_repo": "secure-cookie",
    "category": "08_pallets_eco_extra",
    "files": 4
  },
  {
    "package": "wtforms_appengine",
    "source_repo": "wtforms-appengine",
    "category": "08_pallets_eco_extra",
    "files": 6
  },
  {
    "package": "wtforms_dateutil",
    "source_repo": "wtforms-dateutil",
    "category": "08_pallets_eco_extra",
    "files": 1
  },
  {
    "package": "wtforms_django",
    "source_repo": "wtforms-django",
    "category": "08_pallets_eco_extra",
    "files": 6
  },
  {
    "package": "wtforms_sqlalchemy",
    "source_repo": "wtforms-sqlalchemy",
    "category": "08_pallets_eco_extra",
    "files": 3
  }
]


def enable_ecosystem_path() -> Path:
    """Adds `velox/_ecosystem` to sys.path so all bundled full-source packages are directly importable."""
    p = str(ECOSYSTEM_DIR)
    if p not in sys.path:
        sys.path.append(p)
    return ECOSYSTEM_DIR


def load(module_name: str) -> Any:
    """Loads any bundled full-source ecosystem module by name (e.g. `velox.ecosystem.load('jinja2')`)."""
    enable_ecosystem_path()
    return importlib.import_module(module_name)


def list_packages() -> list[str]:
    """Returns sorted names of all bundled full-source packages inside Velox."""
    return sorted(item["package"] for item in BUNDLED_PACKAGES)
