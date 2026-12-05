"""Role-Based Access Control decorator (Flask-Security parity)."""
from __future__ import annotations

import functools
from typing import Any, Callable

from ..core.context import g
from ..core.exceptions import abort


def roles_required(*required_roles: str):
    def decorator(fn: Callable[..., Any]) -> Callable[..., Any]:
        @functools.wraps(fn)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            user = getattr(g, "current_user", None)
            claims = getattr(g, "jwt_claims", None) or {}
            user_roles = set(getattr(user, "roles", []) or []) | set(claims.get("roles", []) or [])
            if not set(required_roles).issubset(user_roles):
                abort(403, f"Missing required roles: {', '.join(required_roles)}")
            return fn(*args, **kwargs)
        return wrapper
    return decorator
