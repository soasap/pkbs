"""Adds made-up weddings and engagements to the TEST database, so the Organization tables'
"Engaged" and "Weddings Done" columns and the Weddings list have something to show (D105) - plus, for the
weddings done, their services (hall, decorator, caterer ...), some through test PKBS vendors and some outside (D109).
Test vendors (one per kind per state, email @example.com, note "test data") are added the first time.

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
    # D109: test vendors (once) and each wedding's services
    kinds = ["Hall", "Decorator", "Caterer", "Photographer", "Priest"]
    if not db.scalar("SELECT COUNT(*) AS n FROM pk_vendors WHERE note = 'test data'"):
        names = {"Hall": "Banquet Hall", "Decorator": "Mandap Decor", "Caterer": "Kitchen Caterers",
                 "Photographer": "Studio", "Priest": "Pandit Services"}
        for st in sorted({p["state"] for p in people if p["state"]}):
            for k in kinds:
                db.execute("INSERT INTO pk_vendors (kind, name, city, state, phone, email, note, status, created_at) "
                           "VALUES (?, ?, ?, ?, ?, ?, 'test data', 'approved', ?)",
                           (k, f"{st} {names[k]}", None, st, f"(555) 01{rnd.randint(10, 99)}",
                            f"vendor.{k.lower()}.{st.replace(' ', '').lower()}@example.com", now))
    vendors = {}
    for v in db.query("SELECT id, kind, state FROM pk_vendors WHERE note = 'test data'"):
        vendors[(v["state"], v["kind"])] = v["id"]
    stories = db.query("SELECT s.id, s.state, s.wedding_date, ua.admin_id FROM pk_stories s "
                       "JOIN pk_users ua ON ua.id = s.a_id WHERE ua.email LIKE ?", ("%@example.com",))
    outside = {"Hall": "Community Temple Hall", "Decorator": "Family friends", "Caterer": "Aunty's Kitchen",
               "Photographer": "Cousin with a camera", "Priest": "Local temple priest"}
    added = 0
    for st in stories:
        if str(st["wedding_date"])[:10] > date.today().isoformat():
            continue                                          # engaged couples have not booked yet
        for k in rnd.sample(kinds, rnd.randint(2, 5)):
            through = rnd.random() < 0.6 and (st["state"], k) in vendors
            db.execute("INSERT INTO pk_wedding_services (story_id, kind, source, vendor_id, outside_name, booked_by, amount, "
                       "note, added_by, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, NULL, ?, ?)",
                       (st["id"], k, "pkbs" if through else "outside", vendors.get((st["state"], k)) if through else None,
                        None if through else outside[k], st["admin_id"] if through else None,
                        rnd.choice([800, 1500, 2500, 4000, 6500, 9000]), super_id, now))
            added += 1
    print(f"Added {added} wedding services.")
    done = sum(1 for i in range(len(pairs)) if i % 3 != 2)
    print(f"Added {len(pairs)} test couples: {done} weddings done, {len(pairs) - done} engaged.")
