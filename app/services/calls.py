"""Voice and video calls between a matchmaker (or the Super Admin) and a person, through Jitsi Meet.

No phone numbers are shown to anyone: each call gets a random room name, and both sides open it in the browser.
Only matchmakers and the Super Admin can start a call; the person sees a "Join call" bar on every page
for 30 minutes (or until the caller ends it).

Setting: JITSI_DOMAIN (default meet.jit.si, free). Later it can point to our own Jitsi server for full privacy.
On meet.jit.si the person who opens the room first (the matchmaker) signs in once with Google, GitHub or Facebook.
"""
import os
import secrets
from datetime import datetime, timedelta

from app import db
from app.services import security

RING_MINUTES = 30
KINDS = ("video", "voice")


def domain() -> str:
    return (os.getenv("JITSI_DOMAIN") or "meet.jit.si").strip().strip("/")


def url(call: dict) -> str:
    """The Jitsi address for a call. A voice call starts with the camera off."""
    extra = "#config.startWithVideoMuted=true" if call["kind"] == "voice" else ""
    return f"https://{domain()}/{call['room']}{extra}"


def start(caller: dict, member_id: int, kind: str) -> dict:
    room = "PKBS-" + secrets.token_hex(10)               # random: nobody can guess it
    cid = db.execute("INSERT INTO pk_calls (caller_id, member_id, room, kind, created_at) VALUES (?, ?, ?, ?, ?)",
                     (caller["id"], member_id, room, kind, db.now()))
    security.audit(f"call_{kind}", member_id)
    return get(cid)


def get(cid: int):
    return db.query("SELECT * FROM pk_calls WHERE id = ?", (cid,), one=True)


def end(cid: int) -> None:
    db.execute("UPDATE pk_calls SET ended_at = ? WHERE id = ? AND ended_at IS NULL", (db.now(), cid))


def is_open(call) -> bool:
    if not call or call["ended_at"] is not None:
        return False
    started = call["created_at"]
    if isinstance(started, str):                          # SQLite gives text, MySQL gives a datetime
        started = datetime.fromisoformat(started)
    return started >= db.now() - timedelta(minutes=RING_MINUTES)


def ringing_for(uid: int):
    """The newest open call for this person, with the caller's name, or None."""
    c = db.query("SELECT c.*, p.first_name AS caller_name FROM pk_calls c "
                 "LEFT JOIN pk_profiles p ON p.user_id = c.caller_id "
                 "WHERE c.member_id = ? AND c.ended_at IS NULL AND c.created_at >= ? ORDER BY c.id DESC LIMIT 1",
                 (uid, db.now() - timedelta(minutes=RING_MINUTES)), one=True)
    return c
