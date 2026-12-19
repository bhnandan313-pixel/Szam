"""SQLite-backed store: users, projects, chat, API keys, usage, integrations.

Projects/chat persisted from the first version; users/keys/usage/integrations
were added for the SaaS pass. `init_db` runs idempotent migrations so
existing databases upgrade in place.
"""

import json
import sqlite3
import threading
import time
import uuid

from config import DB_PATH, DEFAULT_CREDITS

_lock = threading.Lock()
LOCAL_USER_ID = "local"


def _connect():
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn


def _ensure_column(conn, table, column, declaration):
    cols = [row[1] for row in conn.execute(f"PRAGMA table_info({table})").fetchall()]
    if column not in cols:
        conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {declaration}")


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
            CREATE TABLE IF NOT EXISTS users (
                id TEXT PRIMARY KEY,
                email TEXT NOT NULL UNIQUE,
                name TEXT NOT NULL DEFAULT '',
                password_hash TEXT NOT NULL DEFAULT '',
                plan TEXT NOT NULL DEFAULT 'free',
                credits INTEGER NOT NULL DEFAULT 100,
                created_at REAL NOT NULL
            );
            CREATE TABLE IF NOT EXISTS user_keys (
                id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                provider TEXT NOT NULL,
                label TEXT NOT NULL DEFAULT '',
                key_enc TEXT NOT NULL,
                hint TEXT NOT NULL DEFAULT '',
                model TEXT NOT NULL DEFAULT '',
                is_default INTEGER NOT NULL DEFAULT 0,
                created_at REAL NOT NULL,
                updated_at REAL NOT NULL,
                UNIQUE(user_id, provider)
            );
            CREATE TABLE IF NOT EXISTS usage_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL,
                project_id TEXT,
                action TEXT NOT NULL,
                credits INTEGER NOT NULL DEFAULT 0,
                detail TEXT NOT NULL DEFAULT '',
                created_at REAL NOT NULL
            );
            CREATE TABLE IF NOT EXISTS project_integrations (
                project_id TEXT PRIMARY KEY,
                supabase_url TEXT NOT NULL DEFAULT '',
                supabase_key_enc TEXT NOT NULL DEFAULT '',
                github_repo TEXT NOT NULL DEFAULT '',
                github_url TEXT NOT NULL DEFAULT '',
                updated_at REAL NOT NULL
            );
            """
        )
        # Migrations for databases created before users existed.
        _ensure_column(conn, "projects", "user_id", "TEXT NOT NULL DEFAULT 'local'")
        _ensure_column(conn, "users", "credits", "INTEGER NOT NULL DEFAULT 100")
        _ensure_column(conn, "users", "plan", "TEXT NOT NULL DEFAULT 'free'")

        now = time.time()
        conn.execute(
            "INSERT OR IGNORE INTO users (id, email, name, password_hash, plan, credits, created_at) "
            "VALUES (?, 'local@szam.dev', 'Local User', '', 'free', 1000000, ?)",
            (LOCAL_USER_ID, now),
        )


# ---------------------------------------------------------------- projects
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
        "user_id": row["user_id"] if "user_id" in row.keys() else LOCAL_USER_ID,
    }


def create_project(project_id, name, prompt="", user_id=LOCAL_USER_ID):
    now = time.time()
    with _lock, _connect() as conn:
        conn.execute(
            "INSERT INTO projects (id, name, prompt, created_at, updated_at, user_id) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (project_id, name, prompt, now, now, user_id or LOCAL_USER_ID),
        )
    return get_project(project_id)


def list_projects(user_id=None):
    query = (
        "SELECT p.*, (SELECT COUNT(*) FROM messages m "
        "WHERE m.project_id = p.id AND m.role = 'user') AS message_count "
        "FROM projects p"
    )
    params = []
    if user_id:
        query += " WHERE p.user_id = ?"
        params.append(user_id)
    query += " ORDER BY p.updated_at DESC"
    with _lock, _connect() as conn:
        rows = conn.execute(query, params).fetchall()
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
    allowed = {"name", "prompt", "published", "preview_mode", "user_id"}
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
        conn.execute("DELETE FROM project_integrations WHERE project_id = ?", (project_id,))
        conn.execute("DELETE FROM projects WHERE id = ?", (project_id,))


def add_message(project_id, role, text, steps=None):
    with _lock, _connect() as conn:
        cursor = conn.execute(
            "INSERT INTO messages (project_id, role, text, steps, created_at) "
            "VALUES (?, ?, ?, ?, ?)",
            (project_id, role, text,
             json.dumps(steps) if steps is not None else None, time.time()),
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
    return [{
        "id": str(row["id"]),
        "role": row["role"],
        "text": row["text"],
        "steps": json.loads(row["steps"]) if row["steps"] else None,
        "created_at": row["created_at"],
    } for row in rows]


# ---------------------------------------------------------------- users
def _row_to_user(row):
    if row is None:
        return None
    return {
        "id": row["id"], "email": row["email"], "name": row["name"],
        "password_hash": row["password_hash"], "plan": row["plan"],
        "credits": row["credits"], "created_at": row["created_at"],
    }


def create_user(email, name, password_hash):
    user_id = uuid.uuid4().hex[:16]
    now = time.time()
    with _lock, _connect() as conn:
        conn.execute(
            "INSERT INTO users (id, email, name, password_hash, plan, credits, created_at) "
            "VALUES (?, ?, ?, ?, 'free', ?, ?)",
            (user_id, email.lower().strip(), name, password_hash, DEFAULT_CREDITS, now),
        )
    return get_user(user_id)


def get_user(user_id):
    if not user_id:
        return None
    with _lock, _connect() as conn:
        row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    return _row_to_user(row)


def get_user_by_email(email):
    with _lock, _connect() as conn:
        row = conn.execute(
            "SELECT * FROM users WHERE lower(email) = lower(?)", (email,)
        ).fetchone()
    return _row_to_user(row)


def update_user(user_id, **fields):
    allowed = {"name", "plan", "credits", "password_hash"}
    updates = {k: v for k, v in fields.items() if k in allowed}
    if not updates:
        return get_user(user_id)
    assignments = ", ".join(f"{k} = ?" for k in updates)
    with _lock, _connect() as conn:
        conn.execute(
            f"UPDATE users SET {assignments} WHERE id = ?",
            list(updates.values()) + [user_id],
        )
    return get_user(user_id)


def add_credits(user_id, delta, action="bonus", project_id=None, detail=""):
    user = get_user(user_id)
    if not user:
        return None
    new_balance = max(0, int(user.get("credits", 0)) + int(delta))
    updated = update_user(user_id, credits=new_balance)
    record_usage(user_id, action, int(delta), project_id, detail)
    return updated


def record_usage(user_id, action, credits=0, project_id=None, detail=""):
    with _lock, _connect() as conn:
        conn.execute(
            "INSERT INTO usage_events (user_id, project_id, action, credits, detail, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (user_id, project_id, action, int(credits), detail, time.time()),
        )


def get_usage(user_id, limit=50):
    with _lock, _connect() as conn:
        rows = conn.execute(
            "SELECT * FROM usage_events WHERE user_id = ? ORDER BY id DESC LIMIT ?",
            (user_id, limit),
        ).fetchall()
    return [{
        "id": row["id"], "project_id": row["project_id"], "action": row["action"],
        "credits": row["credits"], "detail": row["detail"], "created_at": row["created_at"],
    } for row in rows]


# ---------------------------------------------------------------- user keys
def _row_to_key(row, include_secret=False):
    if row is None:
        return None
    key = {
        "id": row["id"], "user_id": row["user_id"], "provider": row["provider"],
        "label": row["label"], "hint": row["hint"], "model": row["model"],
        "is_default": bool(row["is_default"]),
        "created_at": row["created_at"], "updated_at": row["updated_at"],
    }
    if include_secret:
        key["key_enc"] = row["key_enc"]
    return key


def upsert_user_key(user_id, provider, key_enc, hint="", model="", label="", make_default=False):
    provider = provider.lower().strip()
    now = time.time()
    with _lock, _connect() as conn:
        existing = conn.execute(
            "SELECT id, is_default FROM user_keys WHERE user_id = ? AND provider = ?",
            (user_id, provider),
        ).fetchone()
        if existing:
            is_default = 1 if (make_default or existing["is_default"]) else 0
            conn.execute(
                "UPDATE user_keys SET key_enc=?, hint=?, model=?, label=?, is_default=?, updated_at=? "
                "WHERE id=?",
                (key_enc, hint, model, label, is_default, now, existing["id"]),
            )
            key_id = existing["id"]
        else:
            key_id = uuid.uuid4().hex[:16]
            count = conn.execute(
                "SELECT COUNT(*) AS c FROM user_keys WHERE user_id=?", (user_id,)
            ).fetchone()["c"]
            is_default = 1 if (make_default or count == 0) else 0
            conn.execute(
                "INSERT INTO user_keys (id, user_id, provider, label, key_enc, hint, model, is_default, created_at, updated_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (key_id, user_id, provider, label, key_enc, hint, model, is_default, now, now),
            )
        if is_default:
            conn.execute(
                "UPDATE user_keys SET is_default=0 WHERE user_id=? AND id != ?",
                (user_id, key_id),
            )
    return get_user_key(key_id, include_secret=True)


def get_user_key(key_id, include_secret=False):
    with _lock, _connect() as conn:
        row = conn.execute("SELECT * FROM user_keys WHERE id = ?", (key_id,)).fetchone()
    return _row_to_key(row, include_secret=include_secret)


def list_user_keys(user_id):
    with _lock, _connect() as conn:
        rows = conn.execute(
            "SELECT * FROM user_keys WHERE user_id = ? ORDER BY is_default DESC, updated_at DESC",
            (user_id,),
        ).fetchall()
    return [_row_to_key(row) for row in rows]


def get_default_key(user_id):
    with _lock, _connect() as conn:
        row = conn.execute(
            "SELECT * FROM user_keys WHERE user_id = ? ORDER BY is_default DESC, updated_at DESC LIMIT 1",
            (user_id,),
        ).fetchone()
    return _row_to_key(row, include_secret=True)


def get_key_by_provider(user_id, provider):
    with _lock, _connect() as conn:
        row = conn.execute(
            "SELECT * FROM user_keys WHERE user_id = ? AND lower(provider) = lower(?)",
            (user_id, provider),
        ).fetchone()
    return _row_to_key(row, include_secret=True)


def delete_user_key(user_id, key_id):
    with _lock, _connect() as conn:
        cursor = conn.execute(
            "DELETE FROM user_keys WHERE id = ? AND user_id = ?", (key_id, user_id)
        )
        deleted = cursor.rowcount > 0
        if deleted:
            # Promote the newest remaining key to default.
            row = conn.execute(
                "SELECT id FROM user_keys WHERE user_id = ? ORDER BY updated_at DESC LIMIT 1",
                (user_id,),
            ).fetchone()
            if row:
                conn.execute(
                    "UPDATE user_keys SET is_default=1 WHERE id = ?", (row["id"],)
                )
    return deleted


def set_default_key(user_id, key_id):
    with _lock, _connect() as conn:
        row = conn.execute(
            "SELECT id FROM user_keys WHERE id = ? AND user_id = ?", (key_id, user_id)
        ).fetchone()
        if not row:
            return None
        conn.execute("UPDATE user_keys SET is_default=0 WHERE user_id = ?", (user_id,))
        conn.execute("UPDATE user_keys SET is_default=1 WHERE id = ?", (key_id,))
    return get_user_key(key_id)


# ---------------------------------------------------------------- integrations
def get_project_integration(project_id):
    with _lock, _connect() as conn:
        row = conn.execute(
            "SELECT * FROM project_integrations WHERE project_id = ?", (project_id,)
        ).fetchone()
    if row is None:
        return {"project_id": project_id, "supabase_url": "", "supabase_key_enc": "",
                "github_repo": "", "github_url": "", "updated_at": None}
    return {
        "project_id": row["project_id"],
        "supabase_url": row["supabase_url"],
        "supabase_key_enc": row["supabase_key_enc"],
        "github_repo": row["github_repo"],
        "github_url": row["github_url"],
        "updated_at": row["updated_at"],
    }


def upsert_project_integration(project_id, **fields):
    allowed = {"supabase_url", "supabase_key_enc", "github_repo", "github_url"}
    updates = {k: v for k, v in fields.items() if k in allowed}
    existing = get_project_integration(project_id)
    merged = {**existing, **updates}
    now = time.time()
    with _lock, _connect() as conn:
        conn.execute(
            "INSERT INTO project_integrations "
            "(project_id, supabase_url, supabase_key_enc, github_repo, github_url, updated_at) "
            "VALUES (?, ?, ?, ?, ?, ?) "
            "ON CONFLICT(project_id) DO UPDATE SET "
            "supabase_url=excluded.supabase_url, supabase_key_enc=excluded.supabase_key_enc, "
            "github_repo=excluded.github_repo, github_url=excluded.github_url, updated_at=excluded.updated_at",
            (project_id, merged["supabase_url"], merged["supabase_key_enc"],
             merged["github_repo"], merged["github_url"], now),
        )
    return get_project_integration(project_id)
