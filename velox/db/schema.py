"""Declarative Schema validation & serialization (Flask-Marshmallow parity)."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any


class ValidationError(ValueError):
    def __init__(self, messages: dict[str, list[str]]):
        self.messages = messages
        super().__init__(str(messages))


@dataclass
class Field:
    field_type: type = str
    required: bool = False
    default: Any = None
    dump_only: bool = False


class Schema:
    @classmethod
    def _fields(cls) -> dict[str, Field]:
        return {k: v for k, v in cls.__dict__.items() if isinstance(v, Field)}

    def load(self, data: dict[str, Any]) -> dict[str, Any]:
        errors: dict[str, list[str]] = {}
        result: dict[str, Any] = {}
        for name, fld in self._fields().items():
            if fld.dump_only:
                continue
            if name not in data or data[name] is None:
                if fld.required:
                    errors.setdefault(name, []).append("Missing required field.")
                elif fld.default is not None:
                    result[name] = fld.default
                continue
            try:
                result[name] = fld.field_type(data[name])
            except Exception:
                errors.setdefault(name, []).append(f"Expected {fld.field_type.__name__}.")
        if errors:
            raise ValidationError(errors)
        return result

    def dump(self, obj: Any) -> dict[str, Any]:
        src = obj.to_dict() if hasattr(obj, "to_dict") else (obj if isinstance(obj, dict) else obj.__dict__)
        return {name: src.get(name, fld.default) for name, fld in self._fields().items()}
