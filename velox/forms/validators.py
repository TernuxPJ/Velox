"""Form field validators (WTForms parity)."""
from __future__ import annotations

import re
from typing import Any

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class DataRequired:
    def __init__(self, message: str = "This field is required."):
        self.message = message

    def __call__(self, form: Any, value: Any) -> str | None:
        if value is None or (isinstance(value, str) and not value.strip()):
            return self.message
        return None


class Length:
    def __init__(self, min: int = 0, max: int = 10_000, message: str | None = None):
        self.min = min
        self.max = max
        self.message = message or f"Length must be between {min} and {max}."

    def __call__(self, form: Any, value: Any) -> str | None:
        s = str(value or "")
        if len(s) < self.min or len(s) > self.max:
            return self.message
        return None


class Email:
    def __init__(self, message: str = "Invalid email address."):
        self.message = message

    def __call__(self, form: Any, value: Any) -> str | None:
        if value and not _EMAIL_RE.match(str(value).strip()):
            return self.message
        return None


class NumberRange:
    def __init__(self, min: float | None = None, max: float | None = None):
        self.min = min
        self.max = max

    def __call__(self, form: Any, value: Any) -> str | None:
        if value is None or value == "":
            return None
        try:
            num = float(value)
        except (ValueError, TypeError):
            return "Must be a valid number."
        if self.min is not None and num < self.min:
            return f"Must be >= {self.min}."
        if self.max is not None and num > self.max:
            return f"Must be <= {self.max}."
        return None


class EqualTo:
    def __init__(self, fieldname: str, message: str = "Fields must match."):
        self.fieldname = fieldname
        self.message = message

    def __call__(self, form: Any, value: Any) -> str | None:
        if value != form.data.get(self.fieldname):
            return self.message
        return None
