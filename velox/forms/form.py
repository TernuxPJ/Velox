"""Declarative Form engine with validation & HTML rendering (WTForms / Flask-WTF parity)."""
from __future__ import annotations

import html
from typing import Any, Callable


class FormField:
    input_type = "text"

    def __init__(self, label: str = "", validators: list[Callable[..., Any]] | None = None, default: Any = ""):
        self.label = label
        self.validators = validators or []
        self.default = default
        self.name = ""

    def coerce(self, raw: Any) -> Any:
        return raw

    def render_html(self, value: Any = "") -> str:
        safe_name = html.escape(str(self.name), quote=True)
        safe_val = html.escape(str(value if value is not None else ""), quote=True)
        return f'<input type="{self.input_type}" name="{safe_name}" value="{safe_val}" />'


class StringField(FormField):
    input_type = "text"


class EmailField(FormField):
    input_type = "email"


class PasswordField(FormField):
    input_type = "password"

    def render_html(self, value: Any = "") -> str:
        safe_name = html.escape(str(self.name), quote=True)
        return f'<input type="password" name="{safe_name}" value="" />'


class IntegerField(FormField):
    input_type = "number"

    def coerce(self, raw: Any) -> Any:
        if raw in (None, ""):
            return None
        return int(raw)


class BooleanField(FormField):
    input_type = "checkbox"

    def coerce(self, raw: Any) -> bool:
        return str(raw).lower() in ("1", "true", "on", "yes")


class SelectField(FormField):
    def __init__(self, label: str = "", choices: list[tuple[str, str]] | None = None, **kw: Any):
        super().__init__(label=label, **kw)
        self.choices = choices or []


class Form:
    def __init__(self, formdata: dict[str, Any] | None = None):
        self.raw_data = dict(formdata or {})
        self.data: dict[str, Any] = {}
        self.errors: dict[str, list[str]] = {}
        for name, fld in self._fields().items():
            fld.name = name
            raw = self.raw_data.get(name, fld.default)
            try:
                self.data[name] = fld.coerce(raw)
            except Exception:
                self.data[name] = raw
                self.errors.setdefault(name, []).append("Invalid value format.")

    @classmethod
    def _fields(cls) -> dict[str, FormField]:
        return {k: v for k, v in cls.__dict__.items() if isinstance(v, FormField)}

    def validate(self) -> bool:
        for name, fld in self._fields().items():
            val = self.data.get(name)
            for v in fld.validators:
                err = v(self, val)
                if err:
                    self.errors.setdefault(name, []).append(err)
        return not self.errors
