"""Adds a few made-up approvals to the TEST database so the Team Portal has something to show (D127):

    3 staff proposals (D119)   a family proposed as Matchmaker in Texas      -> waiting for the Texas State Coordinator
                               a family proposed as Matchmaker in Ohio        -> SC already said yes, waiting for the RM
                               a Matchmaker proposed as State Coordinator     -> waiting for the Super Admin
    2 new-family sign-offs (D120)  home visit and checks done                 -> waiting for the State Coordinator
    Premium (D127)             4 test members whose Premium ends in 3-12 days, 3 whose Premium ended 2-20 days ago
                               (AI Portal > Smart alerts: renewals and win-backs)
    Meetups (D144)             6 upcoming meetups of different kinds (cricket, hike, coffee...) in TX, NC, GA, NJ, CA

    python scripts/add_test_proposals.py

Running it again replaces them (they are marked "[test]" in their note). Only test people (@example.com) are used.
Safety: same rules as load_test_data.py - refuses on Render, refuses any MySQL database that is not
DATABASE_URL_TEST, and refuses a database whose name does not contain "test".
"""
import os
import sys
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from dotenv import load_dotenv  # noqa: E402

load_dotenv(Path(__file__).resolve().parent.parent / ".env")
if os.getenv("RENDER"):
    sys.exit("Refusing to add test data on the live server.")

from app import create_app, db  # noqa: E402
from app.services import members, org  # noqa: E402

EX = "%@example.com"


def family_in(state, skip):
    """A cleared test family in this state (not one already used)."""
    rows = db.query("SELECT u.id, p.first_name FROM pk_users u JOIN pk_profiles p ON p.user_id = u.id WHERE u.role = 1 "
                    "AND u.is_active = 1 AND u.email LIKE ? AND p.state = ? AND p.cleared_at IS NOT NULL ORDER BY u.id LIMIT 20",
                    (EX, state))
    return next((r for r in rows if r["id"] not in skip), None)


def new_family_in(state, skip):
    """A not-yet-cleared test family in this state (for the sign-off)."""
    rows = db.query("SELECT u.id, u.admin_id FROM pk_users u JOIN pk_profiles p ON p.user_id = u.id WHERE u.role = 1 "
                    "AND u.is_active = 1 AND u.email LIKE ? AND p.state = ? ORDER BY u.id DESC LIMIT 40", (EX, state))
    return next((r for r in rows if r["id"] not in skip), None)


app = create_app()
with app.app_context():
    url = app.config["DB_URL"]
    if not url.startswith("sqlite") and url != os.getenv("DATABASE_URL_TEST"):
        sys.exit("Refusing: this is not the TEST database. Put DATABASE_URL_TEST in .env first.")
    if not url.startswith("sqlite") and "test" not in (db.scalar("SELECT DATABASE() AS n") or "").lower():
        sys.exit("Refusing: DATABASE_URL_TEST does not point to a test database (its name must contain 'test').")
    db.create_schema()
    now = datetime.now().replace(microsecond=0)
    db.execute("DELETE FROM pk_requests WHERE note LIKE ?", ("[test]%",))

    sc_tx, sc_oh = org.holder("state", "Texas"), org.holder("state", "Ohio")
    rm_south = org.holder("region", "South")
    mm_tx = db.query("SELECT u.id FROM pk_users u JOIN pk_profiles p ON p.user_id = u.id WHERE u.role = 2 AND "
                     "(u.staff_level IS NULL OR u.staff_level = '') AND p.state = 'Texas' AND u.email LIKE ? LIMIT 1", (EX,), one=True)
    mm_ga = db.query("SELECT u.id FROM pk_users u JOIN pk_profiles p ON p.user_id = u.id WHERE u.role = 2 AND "
                     "(u.staff_level IS NULL OR u.staff_level = '') AND p.state = 'Georgia' AND u.email LIKE ? LIMIT 1", (EX,), one=True)
    used, made = set(), 0

    def add(member, kind, note, by, stage, level=None, area=None, hours_ago=6):
        global made
        if not member:
            return
        used.add(member)
        db.execute("INSERT INTO pk_requests (member_id, kind, note, asked_by, asked_at, stage, stage_at, proposed_level, proposed_area) "
                   "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                   (member, kind, "[test] " + note, by, now - timedelta(hours=hours_ago), stage, now - timedelta(hours=1), level, area))
        made += 1

    f = family_in("Texas", used)
    add(f and f["id"], "staff", "Very good with families in Houston; speaks Telugu and English.",
        mm_tx and mm_tx["id"], "state", "pedda", hours_ago=20)
    f = family_in("Ohio", used)
    add(f and f["id"], "staff", "Helped five families at the Columbus temple meetups.",
        sc_oh and sc_oh["id"], "region", "pedda", hours_ago=30)
    add(mm_ga and mm_ga["id"], "staff", "Two years as Matchmaker; ready to lead Georgia.",
        rm_south and rm_south["id"], "super", "state", "Georgia", hours_ago=10)
    for st in ("Texas", "Ohio"):
        nf = new_family_in(st, used)
        if nf:                                     # visit + every check done, so approving really opens the family
            db.execute("UPDATE pk_profiles SET visited_at = COALESCE(visited_at, ?), cleared_at = NULL WHERE user_id = ?", (now, nf["id"]))
            for item in members.CHECK_NAMES:
                db.execute("DELETE FROM pk_checks WHERE member_id = ? AND item = ?", (nf["id"], item))
                db.execute("INSERT INTO pk_checks (member_id, item, note, checked_by, checked_at) VALUES (?, ?, ?, ?, ?)",
                           (nf["id"], item, "test data", nf["admin_id"], now - timedelta(days=1)))
            add(nf["id"], "member_ok", "Home visit and every check done - please look and approve this family.",
                nf["admin_id"], "state", hours_ago=4)
    # ---------- Premium ending soon / just ended (test members member0011... and up) ----------
    prem = db.query("SELECT u.id FROM pk_users u JOIN pk_profiles p ON p.user_id = u.id WHERE u.role = 1 AND u.is_active = 1 "
                    "AND u.email LIKE ? AND p.cleared_at IS NOT NULL ORDER BY u.id LIMIT 60", (EX,))
    prem = [r["id"] for r in prem if r["id"] not in used][20:27]          # skip the first ones (used in other tests)
    for uid, days in zip(prem, [3, 6, 9, 12, -2, -9, -20]):
        db.execute("UPDATE pk_users SET plan = ?, plan_until = ? WHERE id = ?",
                   ("premium" if days > 0 else "free", now + timedelta(days=days), uid))
    print(f"Premium: {sum(1 for d in [3, 6, 9, 12] if prem)} ending within 14 days, 3 ended in the last 30 days.")
    # ---------- D144 modern meetups ----------
    db.execute("DELETE FROM pk_events WHERE note LIKE ? OR note LIKE ?", ("[test]%", "%(test meetup)"))
    for days, style, title, state, city, place in [
            (5, "cricket", "Sunday tape-ball cricket", "Texas", "Irving", "Valley Ranch park"),
            (9, "hike", "Morning hike and chai", "North Carolina", "Charlotte", "Crowders Mountain trailhead"),
            (12, "coffee", "Young professionals coffee meet", "Georgia", "Alpharetta", "Avalon, coffee shop"),
            (18, "volunteer", "Temple food drive volunteers", "New Jersey", "Edison", "Temple hall"),
            (25, "festival", "Sankranti muggulu and kites", "Texas", "Frisco", "Community park"),
            (33, "games", "Board games night", "California", "San Jose", "Community centre")]:
        db.execute("INSERT INTO pk_events (title, state, city, place, starts_at, note, created_at, style) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                   (title, state, city, place, (now + timedelta(days=days)).replace(hour=10, minute=0, second=0),
                    "Only checked members. Bring a friend from PKBS. (test meetup)", now, style))
    print("Meetups: 6 test meetups added (cricket, hike, coffee, volunteering, festival, games).")
    print(f"Added {made} test approvals (3 staff proposals, 2 new-family sign-offs). See Team Portal > My team.")
