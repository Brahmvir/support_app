import sqlite3
from pathlib import Path
from typing import Any

VALID_STATUSES=("new", "drafted", "approved", "rejected")

Schema= """
CREATE TABLE IF NOT EXISTS tickets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_name TEXT NOT NULL,
    subject TEXT NOT NULL,
    body TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'new'
        CHECK (status IN ('new', 'drafted', 'approved', 'rejected')),
    suggested_reply TEXT,
    final_reply TEXT,
    rejection_reason TEXT,
    updated_at TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE (customer_name, subject, body)
);
"""


def get_connection(db_path: str | Path) -> sqlite3.Connection:
    conn=sqlite3.connect(str(db_path))
    conn.row_factory=sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON;")
    return conn


def init_db(db_path: str | Path):
    conn=get_connection(db_path)
    try:
        with conn:
            conn.executescript(Schema)
    finally:
        conn.close()


def insert_tickets(db_path: str | Path, tickets: list[dict[str, Any]]) -> int:
    if not tickets:
        return 0

    sql= """
    INSERT OR IGNORE INTO tickets (customer_name, subject, body)
    VALUES (?, ?, ?);
    """
    rows=[
        (
            t["customer_name"].strip(),
            t["subject"].strip(),
            t["body"].strip(),
        )
        for t in tickets
    ]

    conn=get_connection(db_path)
    try:
        with conn:
            cur=conn.executemany(sql, rows)
        return cur.rowcount
    finally:
        conn.close()


def list_tickets(db_path: str | Path, status: str | None=None) -> list[dict[str, Any]]:
    conn=get_connection(db_path)
    try:
        if status is not None:
            if status not in VALID_STATUSES:
                raise ValueError(f"Invalid status filter: {status}")
            rows=conn.execute(
                "SELECT * FROM tickets WHERE status=? ORDER BY id ASC;",
                (status,),
            ).fetchall()
        else:#get all tickets
            rows=conn.execute(
                "SELECT * FROM tickets ORDER BY id ASC;",
            ).fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()


def get_ticket(db_path: str | Path, ticket_id: int) -> dict[str, Any] | None:
    conn=get_connection(db_path)
    try:
        row=conn.execute(
            "SELECT * FROM tickets WHERE id=?;",
            (ticket_id,),
        ).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def save_suggested_reply(db_path: str | Path, ticket_id: int, suggested_reply: str):
    sql= """
    UPDATE tickets
    SET suggested_reply=?,
        rejection_reason=NULL,
        status= 'drafted',
        updated_at=datetime('now')
    WHERE id=?;
    """
    cleaned_reply = suggested_reply.strip()
    if not cleaned_reply:
        raise ValueError("Suggested reply cannot be empty.")
    
    conn=get_connection(db_path)
    try:
        with conn:
            cur=conn.execute(sql, (cleaned_reply, ticket_id))
        if cur.rowcount == 0:
            raise ValueError(f"Ticket not found: {ticket_id}")
    finally:
        conn.close()


def approve_ticket(db_path: str | Path, ticket_id: int, final_reply: str):
    cleaned_fr=final_reply.strip()
    if not cleaned_fr:
        raise ValueError("Approved final_reply cannot be empty.")

    sql= """
    UPDATE tickets
    SET final_reply=?,
        rejection_reason=NULL,
        status= 'approved',
        updated_at=datetime('now')
    WHERE id=?;
    """
    conn=get_connection(db_path)
    try:
        with conn:
          cur=conn.execute(sql, (cleaned_fr, ticket_id))
        if cur.rowcount == 0:
            raise ValueError(f"Ticket not found: {ticket_id}")
    finally:
        conn.close()


def reject_ticket(db_path: str | Path, ticket_id: int, rejection_reason: str | None):
    reason=rejection_reason.strip() if rejection_reason else None
    sql= """
    UPDATE tickets
    SET final_reply=NULL,
        rejection_reason=?,
        status= 'rejected',
        updated_at=datetime('now')
    WHERE id=?;
    """
    conn=get_connection(db_path)
    try:
        with conn:
            cur=conn.execute(sql, (reason, ticket_id))
        if cur.rowcount == 0:
            raise ValueError(f"Ticket not found: {ticket_id}")
    finally:
        conn.close()


def get_status_counts(db_path: str | Path) -> dict[str, int]:
    counts={s: 0 for s in VALID_STATUSES}
    conn=get_connection(db_path)
    try:
        rows=conn.execute(
            "SELECT status, COUNT(*) AS total FROM tickets GROUP BY status;",
        ).fetchall()
        for row in rows:
            counts[row["status"]] = row["total"]
        return counts
    finally:
        conn.close()
        
        