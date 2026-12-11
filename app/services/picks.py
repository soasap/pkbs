"""Today's 5: daily hand-picked matches (requirement D63).

Each day every approved member gets up to 5 new people, the best smart-match scores (D56) among people who
fit both ways. Someone shown in the last 14 days is not shown again, so the list feels fresh.
The picks are saved in pk_daily_picks, so the list stays the same all day.
scripts/send_daily_matches.py emails them each morning (members can turn the email off in Settings).
"""
from datetime import date, timedelta

from app import db
from app.services import members

PER_DAY = 5
FRESH_DAYS = 14


def today(user: dict, day: date | None = None) -> list:
    """Returns the profiles picked for this member today, making the picks the first time."""
    day = day or date.today()
    rows = db.query("SELECT target_id, score FROM pk_daily_picks WHERE user_id = ? AND day = ?", (user["id"], day))
    if not rows:
        recent = {r["target_id"] for r in db.query(
            "SELECT target_id FROM pk_daily_picks WHERE user_id = ? AND day >= ?",
            (user["id"], day - timedelta(days=FRESH_DAYS)))}
        chosen = [p for p in members.suggested(user, limit=60) if p["user_id"] not in recent][:PER_DAY]
        for p in chosen:
            db.execute("INSERT INTO pk_daily_picks (user_id, day, target_id, score) VALUES (?, ?, ?, ?)",
                       (user["id"], day, p["user_id"], p.get("score")))
        rows = [{"target_id": p["user_id"], "score": p.get("score")} for p in chosen]
    out = []
    for r in rows:
        p = members.profile(r["target_id"])
        if p and p["status"] == "approved" and not p.get("hidden"):
            p["score"] = r["score"]
            out.append(p)
    return sorted(out, key=lambda p: -(p.get("score") or 0))
