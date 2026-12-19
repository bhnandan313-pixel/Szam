"""SQLite-backed store for projects and chat history.

Before this module existed, projects lived only as folders on disk and
chat/agent state lived in memory — restarting the backend lost every
project's name, history, and publish state. Now everything the Lovable-style
UI needs (project list, chat history, publish flag, preview mode) persists.
"""

import json
import sqlite3
import threading
import time

from config import DB_PATH

_lock = threading.Lock()


def _connect():
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with _lock, _connect() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS projects (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                prompt TEXT NOT NULL DEFAULT '',
                created_at REAL NOT NULL,
                updated_at REAL NOT NULL,
                published INTEGER NOT NULL DEFAULT 0,
                preview_mode TEXT NOT NULL DEFAULT 'html'
            );
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                project_id TEXT NOT NULL,
                role TEXT NOT NULL,
                text TEXT NOT NULL,
                steps TEXT,
                created_at REAL NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_messages_project
                ON messages(project_id, id);
            """
        )


def _row_to_project(row):
    if row is None:
        return None
    return {
        "id": row["id"],
        "name": row["name"],
        "prompt": row["prompt"],
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
        "published": bool(row["published"]),
        "preview_mode": row["preview_mode"],
    }


def create_project(project_id, name, prompt=""):
    now = time.time()
    with _lock, _connect() as conn:
        conn.execute(
            "INSERT INTO projects (id, name, prompt, created_at, updated_at) "
            "VALUES (?, ?, ?, ?, ?)",
            (project_id, name, prompt, now, now),
        )
    return get_project(project_id)


def list_projects():
    with _lock, _connect() as conn:
        rows = conn.execute(
            "SELECT p.*, (SELECT COUNT(*) FROM messages m "
            "WHERE m.project_id = p.id AND m.role = 'user') AS message_count "
            "FROM projects p ORDER BY p.updated_at DESC"
        ).fetchall()
    projects = []
    for row in rows:
        project = _row_to_project(row)
        project["message_count"] = row["message_count"]
        projects.append(project)
    return projects


def get_project(project_id):
    with _lock, _connect() as conn:
        row = conn.execute(
            "SELECT * FROM projects WHERE id = ?", (project_id,)
        ).fetchone()
    return _row_to_project(row)


def update_project(project_id, **fields):
    allowed = {"name", "prompt", "published", "preview_mode"}
    updates = {k: v for k, v in fields.items() if k in allowed}
    if not updates:
        return get_project(project_id)
    if "published" in updates:
        updates["published"] = 1 if updates["published"] else 0
    assignments = ", ".join(f"{k} = ?" for k in updates)
    values = list(updates.values()) + [time.time(), project_id]
    with _lock, _connect() as conn:
        conn.execute(
            f"UPDATE projects SET {assignments}, updated_at = ? WHERE id = ?",
            values,
        )
    return get_project(project_id)


def touch_project(project_id):
    with _lock, _connect() as conn:
        conn.execute(
            "UPDATE projects SET updated_at = ? WHERE id = ?",
            (time.time(), project_id),
        )


def delete_project(project_id):
    with _lock, _connect() as conn:
        conn.execute("DELETE FROM messages WHERE project_id = ?", (project_id,))
        conn.execute("DELETE FROM projects WHERE id = ?", (project_id,))


def add_message(project_id, role, text, steps=None):
    with _lock, _connect() as conn:
        cursor = conn.execute(
            "INSERT INTO messages (project_id, role, text, steps, created_at) "
            "VALUES (?, ?, ?, ?, ?)",
            (
                project_id,
                role,
                text,
                json.dumps(steps) if steps is not None else None,
                time.time(),
            ),
        )
        message_id = cursor.lastrowid
    touch_project(project_id)
    return message_id


def get_messages(project_id):
    with _lock, _connect() as conn:
        rows = conn.execute(
            "SELECT * FROM messages WHERE project_id = ? ORDER BY id ASC",
            (project_id,),
        ).fetchall()
    messages = []
    for row in rows:
        messages.append({
            "id": str(row["id"]),
            "role": row["role"],
            "text": row["text"],
            "steps": json.loads(row["steps"]) if row["steps"] else None,
            "created_at": row["created_at"],
        })
    return messages
