import sqlite3
from app.config import DATABASE_URL
import os

def get_db_path() -> str:
    """
    Extract filesystem path from sqlite DATABASE_URL.

    Supports:
    - sqlite:///app.db        (local dev)
    - sqlite:////data/app.db (Docker)
    """
    if not DATABASE_URL or not DATABASE_URL.startswith("sqlite:"):
        raise RuntimeError("DATABASE_URL must start with sqlite:")

    path = DATABASE_URL.replace("sqlite:///", "", 1)

    abs_path = os.path.abspath(path)

    os.makedirs(os.path.dirname(abs_path), exist_ok=True)

    return abs_path




def get_connection():
    """
    Returns a SQLite connection.
    check_same_thread=False allows usage across FastAPI requests.
    """
    conn = sqlite3.connect(get_db_path(), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """
    Initialize database schema.
    Must be called on app startup.
    """
    conn = get_connection()
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS messages (
            message_id TEXT PRIMARY KEY,
            from_msisdn TEXT NOT NULL,
            to_msisdn TEXT NOT NULL,
            ts TEXT NOT NULL,
            text TEXT,
            created_at TEXT NOT NULL
        );
        """
    )
    conn.commit()
    conn.close()
