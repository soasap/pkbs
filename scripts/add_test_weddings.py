"""Adds made-up weddings and engagements to the TEST database, so the Organization tables'
"Engaged" and "Weddings Done" columns and the Weddings list have something to show (D105).

    python scripts/add_test_weddings.py            about 240 weddings done + 120 engaged couples
    python scripts/add_test_weddings.py --n 600     a different total

Each couple is a test man and a test woman looked after in the same state. A wedding date in the past
means "Weddings Done", a date in the future means "Engaged". Running it again replaces the test couples.

Safety: same rules as load_test_data.py - it refuses on Render, refuses any MySQL database that is not
DATABASE_URL_TEST, and refuses a database whose name does not contain "test". Only @example.com people are used.
"""
import os
import random
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from dotenv import load_dotenv  # noqa: E402

load_dotenv(Path(__file__).resolve().parent.parent / ".env")
if os.getenv("RENDER"):
    sys.exit("Refusing to add test data on the live server.")

from app import create_app, db  # noqa: E402

STORIES = [
    "Our parents spoke first, then we talked every evening for a month. We knew.",
    "We met at a PKBS festival meetup and the families got along at once.",
    "Our matchmaker called both homes the same week. The rest is history.",
    "Same hometown roots, different US cities - PKBS brought us together.",
    "A shortlist, a video call, a home visit, and two very happy families.",
]

total = int(sys.argv[sys.argv.index("--n") + 1]) if "--n" in sys.argv else 360
app = create_app()
with app.app_context():
    url = app.config["DB_URL"]
    if not url.startswith("sqlite") and url != os.getenv("DATABASE_URL_TEST"):
        sys.exit("Refusing: this is not the TEST database. Put DATABASE_URL_TEST in .env first.")
    if not url.startswith("sqlite") and "test" not in (db.scalar("SELECT DATABASE() AS n") or "").lower():
        sys.exit("Refusing: DATABASE_URL_TEST does not point to a test database (its name must contain 'test').")
    db.create_schema()

    db.execute("DELETE FROM pk_stories WHERE a_id IN (SELECT id FROM pk_users WHERE email LIKE ?)", ("%@example.com",))
    people = db.query("SELECT u.id, p.first_name, p.last_name, p.gender, p.city, p.state FROM pk_users u "
                      "JOIN pk_profiles p ON p.user_id = u.id WHERE u.role = 1 AND u.is_active = 1 "
                      "AND u.admin_id IS NOT NULL AND u.email LIKE ?", ("%@example.com",))
    by_state = {}
    for p in people:
        by_state.setdefault(p["state"], {"Man": [], "Woman": []}).setdefault(p["gender"], []).append(p)
    rnd = random.Random(7)
    pairs = []
    for st, g in by_state.items():
        rnd.shuffle(g["Man"]); rnd.shuffle(g["Woman"])
        pairs += list(zip(g["Man"], g["Woman"]))
    rnd.shuffle(pairs)
    pairs = pairs[:total]
    super_id = db.scalar("SELECT id AS n FROM pk_users WHERE role = 3 ORDER BY id LIMIT 1")
    now = datetime.utcnow().replace(microsecond=0)
    for i, (a, b) in enumerate(pairs):
        engaged = i % 3 == 2                                  # one in three is engaged, the rest are married
        day = date.today() + (timedelta(days=rnd.randint(10, 200)) if engaged else -timedelta(days=rnd.randint(5, 400)))
        db.execute("INSERT INTO pk_stories (a_id, b_id, a_name, b_name, city, state, wedding_date, story, b_agreed, "
                   "status, approved_by, approved_at, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 1, 'approved', ?, ?, ?)",
                   (a["id"], b["id"], f"{a['first_name']} {a['last_name']}"[:50], f"{b['first_name']} {b['last_name']}"[:50],
                    a["city"] or b["city"], a["state"], day.isoformat(), rnd.choice(STORIES), super_id, now, now))
    done = sum(1 for i in range(len(pairs)) if i % 3 != 2)
    print(f"Added {len(pairs)} test couples: {done} weddings done, {len(pairs) - done} engaged.")
