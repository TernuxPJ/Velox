"""Velox — Unified, Batteries-Included Python Web Framework (WSGI + ASGI)."""
from __future__ import annotations

__version__ = "2.0.0"

from .admin import AdminPanel, ModelView
from .api import API, Namespace, Resource
from .assets import AssetManager, Bundle
from .auth import JWTManager, LoginManager, UserMixin, login_required, roles_required
from .cache import Cache, FileCache, MemoryCache, RedisCache
from .core import (
    BadSignature,
    Blueprint,
    HTTPException,
    Route,
    Router,
    Signal,
    SignalNamespace,
    SignatureExpired,
    Signer,
    URLSafeTimedSerializer,
    Velox,
    VeloxError,
    MethodView,
    VeloxTestClient,
    flash,
    get_flashed_messages,
    abort,
    current_app,
    g,
    got_request_exception,
    request,
    request_finished,
    request_started,
    signals,
)
from . import ecosystem
from .debug import DebugToolbar
from .db import Column, Database, Field, MigrationManager, Model, MongoAdapter, Schema, ValidationError
from .forms import (
    BooleanField,
    DataRequired,
    Email,
    EmailField,
    EqualTo,
    Form,
    FormField,
    IntegerField,
    Length,
    NumberRange,
    PasswordField,
    SelectField,
    StringField,
)
from .http import Compress, FileStorage, Request, Response, StreamingResponse, jsonify, redirect, secure_filename, send_file, send_from_directory
from .i18n import I18n
from .mail import Mail, Message
from .realtime import Realtime
from .security import CORS, CSRFProtect, PasswordHasher, RateLimiter, SecurityHeaders
from .session import SessionManager
from .tasks import Job, Scheduler, TaskQueue
from .templates import Markup, TemplateEngine, escape, render_template_string

__all__ = [
    "__version__",
    "Velox", "Blueprint", "Router", "Route", "VeloxTestClient", "MethodView", "flash", "get_flashed_messages",
    "Request", "Response", "StreamingResponse", "jsonify", "redirect", "send_file", "send_from_directory", "Compress", "FileStorage", "secure_filename",
    "request", "current_app", "g", "abort", "VeloxError", "HTTPException",
    "Signal", "SignalNamespace", "signals", "request_started", "request_finished", "got_request_exception",
    "Signer", "URLSafeTimedSerializer", "BadSignature", "SignatureExpired",
    "Markup", "escape", "TemplateEngine", "render_template_string",
    "CORS", "SecurityHeaders", "RateLimiter", "PasswordHasher", "CSRFProtect",
    "JWTManager", "LoginManager", "UserMixin", "login_required", "roles_required",
    "Database", "Model", "Column", "MigrationManager", "Schema", "Field", "ValidationError", "MongoAdapter",
    "API", "Namespace", "Resource",
    "Realtime",
    "Form", "FormField", "StringField", "IntegerField", "EmailField", "PasswordField", "BooleanField", "SelectField",
    "DataRequired", "Length", "Email", "NumberRange", "EqualTo",
    "AdminPanel", "ModelView",
    "I18n",
    "AssetManager", "Bundle",
    "Cache", "MemoryCache", "FileCache", "RedisCache",
    "SessionManager",
    "Mail", "Message",
    "Scheduler", "TaskQueue", "Job",
    "DebugToolbar", "ecosystem",
]
