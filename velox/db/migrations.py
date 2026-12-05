"""Versioned SQL Migration Manager (Flask-Migrate parity)."""
from __future__ import annotations

from dataclasses import dataclass
from .orm import Database


@dataclass
class Migration:
    version: str
    description: str
    up_sql: str
    down_sql: str = ""


class MigrationManager:
    def __init__(self, db: Database):
        self.db = db
        self.migrations: list[Migration] = []
        self.db.execute("CREATE TABLE IF NOT EXISTS _velox_migrations (version TEXT PRIMARY KEY, description TEXT)")

    def add(self, version: str, description: str, up_sql: str, down_sql: str = "") -> None:
        self.migrations.append(Migration(version, description, up_sql, down_sql))

    def applied_versions(self) -> set[str]:
        rows = self.db.execute("SELECT version FROM _velox_migrations").fetchall()
        return {r["version"] for r in rows}

    def upgrade(self) -> list[str]:
        done = self.applied_versions()
        applied: list[str] = []
        for m in self.migrations:
            if m.version not in done:
                self.db.conn.executescript(m.up_sql)
                self.db.execute("INSERT INTO _velox_migrations (version, description) VALUES (?, ?)", (m.version, m.description))
                applied.append(m.version)
        return applied

    def downgrade(self, version: str) -> bool:
        done = self.applied_versions()
        for m in reversed(self.migrations):
            if m.version == version and version in done:
                if m.down_sql:
                    self.db.conn.executescript(m.down_sql)
                self.db.execute("DELETE FROM _velox_migrations WHERE version = ?", (version,))
                return True
        return False
