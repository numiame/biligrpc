"""
SQLite database for sessions and favorites.
"""
import sqlite3
import uuid
import time
from pathlib import Path
from contextlib import contextmanager

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "dy2scroll.db"


def _ensure_db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)


def get_connection() -> sqlite3.Connection:
    _ensure_db()
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


@contextmanager
def get_db():
    conn = get_connection()
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db():
    """Create tables if not exist."""
    with get_db() as conn:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS sessions (
            session_id TEXT PRIMARY KEY,
            user_id INTEGER,
            access_key TEXT NOT NULL DEFAULT '',
            sessdata TEXT NOT NULL DEFAULT '',
            bili_jct TEXT NOT NULL DEFAULT '',
            extra TEXT NOT NULL DEFAULT '',
            created_at INTEGER NOT NULL,
            updated_at INTEGER NOT NULL,
            expires_at INTEGER NOT NULL
        );

        CREATE TABLE IF NOT EXISTS favorites (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id TEXT NOT NULL,
            bvid TEXT NOT NULL,
            aid INTEGER DEFAULT 0,
            cid INTEGER DEFAULT 0,
            title TEXT NOT NULL DEFAULT '',
            cover TEXT NOT NULL DEFAULT '',
            author TEXT NOT NULL DEFAULT '',
            avatar TEXT NOT NULL DEFAULT '',
            created_at INTEGER NOT NULL,
            FOREIGN KEY (session_id) REFERENCES sessions(session_id),
            UNIQUE(session_id, bvid)
        );

        CREATE TABLE IF NOT EXISTS history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id TEXT NOT NULL,
            bvid TEXT NOT NULL,
            title TEXT NOT NULL DEFAULT '',
            cover TEXT NOT NULL DEFAULT '',
            author TEXT NOT NULL DEFAULT '',
            avatar TEXT NOT NULL DEFAULT '',
            viewed_at INTEGER NOT NULL,
            FOREIGN KEY (session_id) REFERENCES sessions(session_id)
        );
        CREATE INDEX IF NOT EXISTS idx_history_session ON history(session_id);
        CREATE INDEX IF NOT EXISTS idx_favorites_session ON favorites(session_id);
        """)


# ─── Session Operations ─────────────────────────────────────────────

def create_session(user_id: int, access_key: str = "",
                   sessdata: str = "", bili_jct: str = "",
                   extra: str = "") -> str:
    now = int(time.time())
    session_id = str(uuid.uuid4())
    with get_db() as conn:
        conn.execute(
            """INSERT INTO sessions
               (session_id, user_id, access_key, sessdata, bili_jct, extra, created_at, updated_at, expires_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (session_id, user_id, access_key, sessdata, bili_jct, extra,
             now, now, now + 86400 * 30)
        )
    return session_id


def get_session(session_id: str) -> dict | None:
    with get_db() as conn:
        row = conn.execute(
            "SELECT * FROM sessions WHERE session_id = ?",
            (session_id,)
        ).fetchone()
        if row:
            return dict(row)
    return None


def update_session(session_id: str, **kwargs):
    if not kwargs:
        return
    kwargs["updated_at"] = int(time.time())
    sets = ", ".join(f"{k} = ?" for k in kwargs)
    vals = list(kwargs.values()) + [session_id]
    with get_db() as conn:
        conn.execute(
            f"UPDATE sessions SET {sets} WHERE session_id = ?",
            vals
        )


def delete_session(session_id: str):
    with get_db() as conn:
        conn.execute("DELETE FROM sessions WHERE session_id = ?", (session_id,))


def validate_session(session_id: str) -> dict | None:
    """Returns session dict if valid, None otherwise."""
    session = get_session(session_id)
    if not session:
        return None
    if session["expires_at"] < int(time.time()):
        delete_session(session_id)
        return None
    return session


# ─── Favorites Operations ───────────────────────────────────────────

def add_favorite(session_id: str, bvid: str, aid: int = 0, cid: int = 0,
                 title: str = "", cover: str = "",
                 author: str = "", avatar: str = "") -> bool:
    now = int(time.time())
    with get_db() as conn:
        try:
            conn.execute(
                """INSERT OR REPLACE INTO favorites
                   (session_id, bvid, aid, cid, title, cover, author, avatar, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (session_id, bvid, aid, cid, title, cover, author, avatar, now)
            )
            return True
        except Exception:
            return False


def remove_favorite(session_id: str, bvid: str) -> bool:
    with get_db() as conn:
        cursor = conn.execute(
            "DELETE FROM favorites WHERE session_id = ? AND bvid = ?",
            (session_id, bvid)
        )
        return cursor.rowcount > 0


def get_favorites(session_id: str) -> list:
    with get_db() as conn:
        rows = conn.execute(
            "SELECT * FROM favorites WHERE session_id = ? ORDER BY created_at DESC",
            (session_id,)
        ).fetchall()
        return [dict(r) for r in rows]


def is_favorite(session_id: str, bvid: str) -> bool:
    with get_db() as conn:
        row = conn.execute(
            "SELECT 1 FROM favorites WHERE session_id = ? AND bvid = ?",
            (session_id, bvid)
        ).fetchone()
        return row is not None


# ─── History Operations ─────────────────────────────────────────────

def add_history(session_id: str, bvid: str, title: str = "",
                cover: str = "", author: str = "", avatar: str = ""):
    now = int(time.time())
    with get_db() as conn:
        # Upsert: delete old entry if exists, then insert
        conn.execute(
            "DELETE FROM history WHERE session_id = ? AND bvid = ?",
            (session_id, bvid)
        )
        conn.execute(
            """INSERT INTO history
               (session_id, bvid, title, cover, author, avatar, viewed_at)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (session_id, bvid, title, cover, author, avatar, now)
        )


def get_history(session_id: str, limit: int = 50) -> list:
    with get_db() as conn:
        rows = conn.execute(
            "SELECT * FROM history WHERE session_id = ? ORDER BY viewed_at DESC LIMIT ?",
            (session_id, limit)
        ).fetchall()
        return [dict(r) for r in rows]
