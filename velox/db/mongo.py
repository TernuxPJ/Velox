"""MongoDB-compatible document store adapter (Flask-PyMongo parity, in-memory fallback)."""
from __future__ import annotations

import secrets
from typing import Any


class MongoCollection:
    def __init__(self, name: str):
        self.name = name
        self._docs: list[dict[str, Any]] = []

    def insert_one(self, doc: dict[str, Any]) -> str:
        copy = dict(doc)
        copy.setdefault("_id", secrets.token_hex(12))
        self._docs.append(copy)
        return str(copy["_id"])

    def find(self, query: dict[str, Any] | None = None) -> list[dict[str, Any]]:
        if not query:
            return list(self._docs)
        return [d for d in self._docs if all(d.get(k) == v for k, v in query.items())]

    def find_one(self, query: dict[str, Any]) -> dict[str, Any] | None:
        hits = self.find(query)
        return hits[0] if hits else None

    def delete_one(self, query: dict[str, Any]) -> int:
        for i, d in enumerate(self._docs):
            if all(d.get(k) == v for k, v in query.items()):
                self._docs.pop(i)
                return 1
        return 0


class MongoAdapter:
    def __init__(self, app: Any = None):
        self._collections: dict[str, MongoCollection] = {}
        if app is not None:
            app.extensions["mongo"] = self

    def __getitem__(self, name: str) -> MongoCollection:
        if name not in self._collections:
            self._collections[name] = MongoCollection(name)
        return self._collections[name]
