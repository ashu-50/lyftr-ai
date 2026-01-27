import sqlite3
from datetime import datetime

from app.models import get_connection


def insert_message(message: dict) -> str:
    """
    Inserts a message into DB.
    Returns:
      - 'created' if inserted
      - 'duplicate' if message_id already exists
    """
    conn = get_connection()
    try:
        conn.execute(
            """
            INSERT INTO messages (
                message_id, from_msisdn, to_msisdn, ts, text, created_at
            ) VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                message["message_id"],
                message["from"],
                message["to"],
                message["ts"],
                message.get("text"),
                datetime.utcnow().isoformat() + "Z",
            ),
        )
        conn.commit()
        return "created"
    except sqlite3.IntegrityError:
        return "duplicate"
    finally:
        conn.close()

def list_messages(
    limit: int,
    offset: int,
    from_msisdn: str | None,
    since: str | None,
    q: str | None,
):
    conn = get_connection()
    where_clauses = []
    params = []

    if from_msisdn:
        where_clauses.append("from_msisdn = ?")
        params.append(from_msisdn)

    if since:
        where_clauses.append("ts >= ?")
        params.append(since)

    if q:
        where_clauses.append("LOWER(text) LIKE ?")
        params.append(f"%{q.lower()}%")

    where_sql = ""
    if where_clauses:
        where_sql = "WHERE " + " AND ".join(where_clauses)

    total_query = f"SELECT COUNT(*) FROM messages {where_sql}"
    total = conn.execute(total_query, params).fetchone()[0]

    data_query = f"""
        SELECT message_id, from_msisdn, to_msisdn, ts, text
        FROM messages
        {where_sql}
        ORDER BY ts ASC, message_id ASC
        LIMIT ? OFFSET ?
    """
    rows = conn.execute(data_query, params + [limit, offset]).fetchall()

    conn.close()

    data = [dict(row) for row in rows]
    return data, total

def get_stats():
    conn = get_connection()

    total_messages = conn.execute(
        "SELECT COUNT(*) FROM messages"
    ).fetchone()[0]

    senders_count = conn.execute(
        "SELECT COUNT(DISTINCT from_msisdn) FROM messages"
    ).fetchone()[0]

    rows = conn.execute(
        """
        SELECT from_msisdn, COUNT(*) as count
        FROM messages
        GROUP BY from_msisdn
        ORDER BY count DESC
        LIMIT 10
        """
    ).fetchall()

    messages_per_sender = [
        {"from": row["from_msisdn"], "count": row["count"]}
        for row in rows
    ]

    row = conn.execute(
        """
        SELECT MIN(ts) as first_ts, MAX(ts) as last_ts
        FROM messages
        """
    ).fetchone()

    first_message_ts = row["first_ts"]
    last_message_ts = row["last_ts"]

    conn.close()

    return {
        "total_messages": total_messages,
        "senders_count": senders_count,
        "messages_per_sender": messages_per_sender,
        "first_message_ts": first_message_ts,
        "last_message_ts": last_message_ts,
    }
