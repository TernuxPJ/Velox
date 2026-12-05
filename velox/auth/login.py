"""Session-based User Login Manager (Flask-Login parity)."""
from __future__ import annotations

import functools
from typing import Any, Callable

from ..core.context import g, request
from ..core.exceptions import abort


class UserMixin:
    is_authenticated: bool = True
    is_active: bool = True
    roles: list[str] = []

    def get_id(self) -> str:
        return str(getattr(self, "id", ""))


class LoginManager:
    def __init__(self, app: Any = None):
        self._user_loader: Callable[[str], Any] | None = None
        if app is not None:
            self.init_app(app)

    def init_app(self, app: Any) -> None:
        app.extensions["login_manager"] = self

        @app.before_request
        def _load_user(req):
            uid = req.session.get("_user_id")
            g.current_user = self._user_loader(str(uid)) if (uid and self._user_loader) else None
            return None

    def user_loader(self, fn: Callable[[str], Any]) -> Callable[[str], Any]:
        self._user_loader = fn
        return fn

    def login_user(self, user: Any) -> None:
        request.session["_user_id"] = user.get_id()
        g.current_user = user

    def logout_user(self) -> None:
        request.session.pop("_user_id", None)
        g.current_user = None


def login_required(fn: Callable[..., Any]) -> Callable[..., Any]:
    @functools.wraps(fn)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        if not getattr(g, "current_user", None):
            abort(401, "Authentication required.")
        return fn(*args, **kwargs)
    return wrapper
