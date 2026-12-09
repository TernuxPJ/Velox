"""Lightweight SQLite ORM (Flask-SQLAlchemy parity)."""
from __future__ import annotations

import math
import re
import sqlite3
import threading
from dataclasses import dataclass
from typing import Any, TypeVar

T = TypeVar("T", bound="Model")

_IDENT_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def _validate_ident(name: str, kind: str = "identifier") -> str:
    if not isinstance(name, str) or not _IDENT_RE.match(name):
        raise ValueError(f"Invalid SQL {kind}: {name!r}")
    return name


@dataclass
class Column:
    col_type: str = "TEXT"
    primary_key: bool = False
    nullable: bool = True
    unique: bool = False
    default: Any = None


class Model:
    """Declarative base model for Velox SQLite ORM."""

    __tablename__: str = ""
    _db: "Database | None" = None

    def __init__(self, **kwargs: Any):
        for name, col in self._columns().items():
            val = kwargs.get(name, col.default)
            setattr(self, name, val)

    @classmethod
    def _table(cls) -> str:
        return _validate_ident(cls.__tablename__ or f"{cls.__name__.lower()}s", "table name")

    @classmethod
    def _columns(cls) -> dict[str, Column]:
        return {k: v for k, v in cls.__dict__.items() if isinstance(v, Column)}

    def to_dict(self) -> dict[str, Any]:
        return {k: getattr(self, k, None) for k in self._columns()}


class Database:
    """Manages SQLite connections, DDL generation, and thread-safe CRUD operations."""

    def __init__(self, uri: str = ":memory:", app: Any = None):
        self.uri = uri.replace("sqlite:///", "")
        self.conn = sqlite3.connect(self.uri, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self._lock = threading.RLock()
        self.models: list[type[Model]] = []
        self.query_count = 0
        if app is not None:
            self.init_app(app)

    def init_app(self, app: Any) -> None:
        app.extensions["db"] = self

    def register(self, model_cls: type[T]) -> type[T]:
        model_cls._db = self
        if model_cls not in self.models:
            self.models.append(model_cls)
        return model_cls

    def execute(self, sql: str, params: tuple[Any, ...] = ()) -> sqlite3.Cursor:
        with self._lock:
            self.query_count += 1
            cur = self.conn.execute(sql, params)
            self.conn.commit()
            return cur

    def create_all(self) -> None:
        for m in self.models:
            defs = []
            for name, col in m._columns().items():
                col_name = _validate_ident(name, "column name")
                parts = [f'"{col_name}"', col.col_type]
                if col.primary_key:
                    parts.append("PRIMARY KEY AUTOINCREMENT" if col.col_type.upper() == "INTEGER" else "PRIMARY KEY")
                if not col.nullable and not col.primary_key:
                    parts.append("NOT NULL")
                if col.unique:
                    parts.append("UNIQUE")
                defs.append(" ".join(parts))
            self.execute(f'CREATE TABLE IF NOT EXISTS "{m._table()}" ({", ".join(defs)})')

    def add(self, instance: T) -> T:
        cols = [_validate_ident(k, "column name") for k, c in instance._columns().items() if not (c.primary_key and getattr(instance, k, None) is None)]
        vals = tuple(getattr(instance, k) for k in cols)
        ph = ", ".join("?" for _ in cols)
        quoted_cols = ", ".join(f'"{k}"' for k in cols)
        cur = self.execute(f'INSERT INTO "{instance._table()}" ({quoted_cols}) VALUES ({ph})', vals)  # nosec B608
        for k, c in instance._columns().items():
            if c.primary_key and getattr(instance, k, None) is None:
                setattr(instance, k, cur.lastrowid)
        return instance

    def all(self, model_cls: type[T]) -> list[T]:
        rows = self.execute(f'SELECT * FROM "{model_cls._table()}"').fetchall()  # nosec B608
        return [model_cls(**dict(r)) for r in rows]

    def filter_by(self, model_cls: type[T], **criteria: Any) -> list[T]:
        if not criteria:
            return self.all(model_cls)
        valid_cols = model_cls._columns()
        clauses = []
        for k in criteria:
            if k not in valid_cols:
                raise ValueError(f"Unknown column {k!r} for model {model_cls.__name__}")
            clauses.append(f'"{_validate_ident(k, "column name")}" = ?')
        clause = " AND ".join(clauses)
        rows = self.execute(f'SELECT * FROM "{model_cls._table()}" WHERE {clause}', tuple(criteria.values())).fetchall()  # nosec B608
        return [model_cls(**dict(r)) for r in rows]

    def get(self, model_cls: type[T], pk_value: Any) -> T | None:
        pk = next((k for k, c in model_cls._columns().items() if c.primary_key), "id")
        res = self.filter_by(model_cls, **{pk: pk_value})
        return res[0] if res else None

    def delete(self, instance: Model) -> None:
        pk = _validate_ident(next((k for k, c in instance._columns().items() if c.primary_key), "id"), "column name")
        self.execute(f'DELETE FROM "{instance._table()}" WHERE "{pk}" = ?', (getattr(instance, pk),))  # nosec B608

    def count(self, model_cls: type[T]) -> int:
        row = self.execute(f'SELECT COUNT(*) AS c FROM "{model_cls._table()}"').fetchone()  # nosec B608
        return int(row["c"]) if row else 0

    def update(self, instance: T) -> T:
        pk = _validate_ident(next((k for k, c in instance._columns().items() if c.primary_key), "id"), "column name")
        cols = [_validate_ident(k, "column name") for k in instance._columns() if k != pk]
        sets = ", ".join(f'"{k}" = ?' for k in cols)
        vals = tuple(getattr(instance, k) for k in cols) + (getattr(instance, pk),)
        self.execute(f'UPDATE "{instance._table()}" SET {sets} WHERE "{pk}" = ?', vals)  # nosec B608
        return instance

    def paginate(self, model_cls: type[T], *, page: int = 1, per_page: int = 20) -> dict[str, Any]:
        page = max(1, int(page))
        per_page = max(1, int(per_page))
        total = self.count(model_cls)
        offset = (page - 1) * per_page
        rows = self.execute(f'SELECT * FROM "{model_cls._table()}" LIMIT ? OFFSET ?', (per_page, offset)).fetchall()  # nosec B608
        return {
            "items": [model_cls(**dict(r)) for r in rows],
            "page": page,
            "per_page": per_page,
            "total": total,
            "pages": max(1, math.ceil(total / per_page)),
        }
