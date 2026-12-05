"""HTML auto-escaping & safe Markup string (MarkupSafe parity)."""
from __future__ import annotations

import html
from typing import Any


class Markup(str):
    """String subclass marked as already-safe HTML (bypassing auto-escape)."""

    def __add__(self, other: Any) -> "Markup":
        return Markup(super().__add__(other if isinstance(other, Markup) else escape(other)))


def escape(value: Any) -> Markup:
    if isinstance(value, Markup):
        return value
    return Markup(html.escape(str(value), quote=True))
