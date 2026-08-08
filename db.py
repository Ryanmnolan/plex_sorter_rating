import sqlite3
import os
import threading

DB_PATH = os.environ.get("DB_PATH", "/data/app.db")

_lock = threading.Lock()


def _connect():
    return sqlite3.connect(DB_PATH, timeout=30)


def init_db():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    with _connect() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS activity (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                title TEXT,
                media_type TEXT,
                rating TEXT,
                status TEXT NOT NULL,   -- moved | dry_run | skipped | error
                message TEXT,
                source TEXT,            -- webhook | scan | retry
                rating_key TEXT,
                plex_type TEXT
            )
            """
        )
        # Lightweight migration for DBs created before rating_key/plex_type existed
        existing_cols = {row[1] for row in conn.execute("PRAGMA table_info(activity)")}
        if "rating_key" not in existing_cols:
            conn.execute("ALTER TABLE activity ADD COLUMN rating_key TEXT")
        if "plex_type" not in existing_cols:
            conn.execute("ALTER TABLE activity ADD COLUMN plex_type TEXT")
        conn.commit()


def log_event(title, media_type, rating, status, message, source, rating_key=None, plex_type=None):
    with _lock, _connect() as conn:
        conn.execute(
            "INSERT INTO activity (timestamp, title, media_type, rating, status, message, source, rating_key, plex_type) "
            "VALUES (datetime('now'), ?, ?, ?, ?, ?, ?, ?, ?)",
            (title, media_type, rating, status, message, source, rating_key, plex_type),
        )
        conn.commit()


def get_recent(limit=100, status=None, search=None):
    with _connect() as conn:
        conn.row_factory = sqlite3.Row
        query = "SELECT * FROM activity WHERE 1=1"
        params = []
        if status:
            query += " AND status = ?"
            params.append(status)
        if search:
            query += " AND title LIKE ?"
            params.append(f"%{search}%")
        query += " ORDER BY id DESC LIMIT ?"
        params.append(limit)
        rows = conn.execute(query, params).fetchall()
        return [dict(r) for r in rows]


def get_stats():
    with _connect() as conn:
        conn.row_factory = sqlite3.Row
        by_rating = conn.execute(
            "SELECT rating, COUNT(*) as count FROM activity "
            "WHERE status IN ('moved','dry_run') GROUP BY rating ORDER BY count DESC"
        ).fetchall()
        by_status = conn.execute(
            "SELECT status, COUNT(*) as count FROM activity GROUP BY status"
        ).fetchall()
        total = conn.execute("SELECT COUNT(*) as c FROM activity").fetchone()["c"]
        return {
            "by_rating": [dict(r) for r in by_rating],
            "by_status": [dict(r) for r in by_status],
            "total": total,
        }
