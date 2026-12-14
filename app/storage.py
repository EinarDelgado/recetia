"""Persistencia en SQLite (ver specs/data-model.md).

Sesiones anónimas: no hay registro de usuarios (fuera del alcance).
"""

from __future__ import annotations

import json
import sqlite3
import threading
from datetime import UTC, datetime
from pathlib import Path

from app.models import AgentStep, Message, Recipe, SessionView, new_id

SCHEMA = """
CREATE TABLE IF NOT EXISTS sessions (
    id          TEXT PRIMARY KEY,
    created_at  TEXT NOT NULL,
    updated_at  TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS session_ingredients (
    session_id  TEXT NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
    name        TEXT NOT NULL,
    category    TEXT NOT NULL DEFAULT 'otro',
    raw_input   TEXT NOT NULL DEFAULT '',
    PRIMARY KEY (session_id, name)
);
CREATE TABLE IF NOT EXISTS recipes (
    id          TEXT PRIMARY KEY,
    session_id  TEXT NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
    parent_id   TEXT REFERENCES recipes(id),
    title       TEXT NOT NULL,
    adjustment  TEXT,
    data        TEXT NOT NULL,
    created_at  TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS messages (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id  TEXT NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
    role        TEXT NOT NULL CHECK (role IN ('user', 'assistant')),
    content     TEXT NOT NULL,
    intent      TEXT,
    created_at  TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS agent_runs (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id  TEXT NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
    agent       TEXT NOT NULL,
    action      TEXT NOT NULL,
    detail      TEXT,
    status      TEXT NOT NULL,
    duration_ms INTEGER NOT NULL,
    created_at  TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_recipes_session ON recipes(session_id);
CREATE INDEX IF NOT EXISTS idx_messages_session ON messages(session_id);
"""


def _now() -> str:
    return datetime.now(UTC).isoformat()


class Storage:
    def __init__(self, path: Path | str):
        self.path = str(path)
        if self.path != ":memory:":
            Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._conn = sqlite3.connect(self.path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA foreign_keys = ON")
        self._conn.executescript(SCHEMA)

    def close(self) -> None:
        self._conn.close()

    # ---------------------------------------------------------------- sesiones
    def create_session(self) -> str:
        sid = new_id()
        with self._lock, self._conn:
            self._conn.execute(
                "INSERT INTO sessions (id, created_at, updated_at) VALUES (?, ?, ?)",
                (sid, _now(), _now()),
            )
        return sid

    def session_exists(self, sid: str) -> bool:
        row = self._conn.execute("SELECT 1 FROM sessions WHERE id = ?", (sid,)).fetchone()
        return row is not None

    def _touch(self, sid: str) -> None:
        self._conn.execute("UPDATE sessions SET updated_at = ? WHERE id = ?", (_now(), sid))

    def set_ingredients(self, sid: str, ingredients: list[dict]) -> None:
        with self._lock, self._conn:
            self._conn.execute("DELETE FROM session_ingredients WHERE session_id = ?", (sid,))
            self._conn.executemany(
                "INSERT OR IGNORE INTO session_ingredients (session_id, name, category, raw_input) "
                "VALUES (?, ?, ?, ?)",
                [(sid, i["name"], i.get("category", "otro"), i.get("input", "")) for i in ingredients],
            )
            self._touch(sid)

    def get_ingredients(self, sid: str) -> list[str]:
        rows = self._conn.execute(
            "SELECT name FROM session_ingredients WHERE session_id = ? ORDER BY rowid", (sid,)
        ).fetchall()
        return [r["name"] for r in rows]

    # ----------------------------------------------------------------- recetas
    def save_recipes(self, sid: str, recipes: list[Recipe]) -> None:
        with self._lock, self._conn:
            self._conn.executemany(
                "INSERT OR REPLACE INTO recipes (id, session_id, parent_id, title, adjustment, data, "
                "created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                [
                    (r.id, sid, r.parent_id, r.title, r.adjustment, r.model_dump_json(), _now())
                    for r in recipes
                ],
            )
            self._touch(sid)

    def get_recipe(self, sid: str, recipe_id: str) -> Recipe | None:
        row = self._conn.execute(
            "SELECT data FROM recipes WHERE session_id = ? AND id = ?", (sid, recipe_id)
        ).fetchone()
        return Recipe.model_validate_json(row["data"]) if row else None

    def list_recipes(self, sid: str) -> list[Recipe]:
        rows = self._conn.execute(
            "SELECT data FROM recipes WHERE session_id = ? ORDER BY created_at, rowid", (sid,)
        ).fetchall()
        return [Recipe.model_validate_json(r["data"]) for r in rows]

    def latest_recipe(self, sid: str) -> Recipe | None:
        row = self._conn.execute(
            "SELECT data FROM recipes WHERE session_id = ? ORDER BY created_at DESC, rowid DESC LIMIT 1",
            (sid,),
        ).fetchone()
        return Recipe.model_validate_json(row["data"]) if row else None

    # ---------------------------------------------------------------- mensajes
    def add_message(self, sid: str, role: str, content: str, intent: str | None = None) -> None:
        with self._lock, self._conn:
            self._conn.execute(
                "INSERT INTO messages (session_id, role, content, intent, created_at) "
                "VALUES (?, ?, ?, ?, ?)",
                (sid, role, content, intent, _now()),
            )
            self._touch(sid)

    def list_messages(self, sid: str) -> list[Message]:
        rows = self._conn.execute(
            "SELECT role, content, intent, created_at FROM messages WHERE session_id = ? ORDER BY id",
            (sid,),
        ).fetchall()
        return [Message(**dict(r)) for r in rows]

    # ------------------------------------------------------------ trazabilidad
    def log_trace(self, sid: str, steps: list[AgentStep]) -> None:
        with self._lock, self._conn:
            self._conn.executemany(
                "INSERT INTO agent_runs (session_id, agent, action, detail, status, duration_ms, "
                "created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                [(sid, s.agent, s.action, s.detail, s.status, s.duration_ms, _now()) for s in steps],
            )

    def agent_stats(self) -> list[dict]:
        rows = self._conn.execute(
            "SELECT agent, COUNT(*) AS runs, CAST(AVG(duration_ms) AS INTEGER) AS avg_ms, "
            "SUM(status != 'ok') AS with_issues FROM agent_runs GROUP BY agent ORDER BY agent"
        ).fetchall()
        return [dict(r) for r in rows]

    def session_view(self, sid: str) -> SessionView:
        row = self._conn.execute("SELECT created_at FROM sessions WHERE id = ?", (sid,)).fetchone()
        return SessionView(
            session_id=sid,
            created_at=row["created_at"],
            ingredients=self.get_ingredients(sid),
            recipes=self.list_recipes(sid),
            messages=self.list_messages(sid),
        )


def dumps(obj) -> str:
    return json.dumps(obj, ensure_ascii=False)
