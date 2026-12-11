"""In-site notifications: the bell at the top of every page (requirement D62).

add() is called wherever something happens for a member (new interest, accepted, new message, video
approved, photo verified, today's matches ready). The app on the phone (PWA) shows the same bell.
"""
from app import db


def add(user_id: int, text: str, link: str | None = None):
    db.execute("INSERT INTO pk_notifications (user_id, text, link, created_at) VALUES (?, ?, ?, ?)",
               (user_id, text[:200], (link or "")[:200] or None, db.now()))


def unread(user_id: int) -> int:
    return db.scalar("SELECT COUNT(*) AS n FROM pk_notifications WHERE user_id = ? AND read_at IS NULL",
                     (user_id,)) or 0


def latest(user_id: int, limit: int = 50):
    return db.query("SELECT * FROM pk_notifications WHERE user_id = ? ORDER BY id DESC LIMIT ?", (user_id, limit))


def mark_read(user_id: int):
    db.execute("UPDATE pk_notifications SET read_at = ? WHERE user_id = ? AND read_at IS NULL", (db.now(), user_id))
