"""Adds made-up weddings and the whole wedding-business side to the TEST database, so every page has something to show:

    weddings and engagements (D105)       about 240 married + 120 engaged couples, each with its services (D109)
    wedding businesses (D115)             1,500 vendors in every state and every kind (hall, resort, priest, caterer,
                                          decorator, photographer, videographer, makeup, mehendi, music, jewelry,
                                          clothing, invitations, planner, transport, sweets) - verified, featured,
                                          commission %, reviews from test members
    Wedding Plan families (D112)          200 planners with their plans and checklists
    vendor leads (D111)                   about 2,500 quote requests - new / contacted / booked / lost, amounts, commission
    finance (D114)                        a year of ledger entries: Premium and home-visit payments, commission received,
                                          and expenses (staff pay, Render, Aiven, Resend, Stripe fees, marketing ...)

    python scripts/add_test_weddings.py              everything above
    python scripts/add_test_weddings.py --vendors 3000 --n 600     other sizes

Running it again replaces all of it. Everything is marked as test data (emails @example.com, vendor note "test data",
ledger reference "test-...") and scripts/remove_test_data.py removes it.

Safety: same rules as load_test_data.py - it refuses on Render, refuses any MySQL database that is not
DATABASE_URL_TEST, and refuses a database whose name does not contain "test".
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
from app.services import choices as C, security  # noqa: E402

STORIES = [
    "Our parents spoke first, then we talked every evening for a month. We knew.",
    "We met at a PKBS festival meetup and the families got along at once.",
    "Our matchmaker called both homes the same week. The rest is history.",
    "Same hometown roots, different US cities - PKBS brought us together.",
    "A shortlist, a video call, a home visit, and two very happy families.",
]
PREFIX = ["Sri Lakshmi", "Annapurna", "Godavari", "Krishna", "Kalyan", "Sri Venkateswara", "Amaravati", "Tirumala",
          "Mangalya", "Subhakaryam", "Sankranti", "Navaratna", "Swagatham", "Sapthapadi", "Kalyanam", "Pelli Pandiri",
          "Sitara", "Mallika", "Saraswati", "Bhimavaram", "Konaseema", "Charminar", "Vijaya", "Shubham", "Akshaya"]
WORD = {"Hall": "Banquet Hall", "Resort": "Resort & Lawns", "Priest": "Pandit Services", "Caterer": "Caterers",
        "Decorator": "Mandap Decor", "Photographer": "Photography", "Videographer": "Films", "Makeup": "Bridal Makeup",
        "Mehendi": "Mehendi Arts", "Music": "Sannai & DJ", "Jewelry": "Jewellers", "Clothing": "Silks", "Invitations": "Cards",
        "Planner": "Wedding Planners", "Transport": "Wedding Cars", "Sweets": "Sweets & Cakes"}
ABOUT = {"Hall": "Hall for 300-800 guests, mandap stage, parking, vegetarian kitchen.",
         "Resort": "Outdoor mandap by the lake, rooms for guests, destination packages.",
         "Priest": "Telugu Vedic weddings - muhurtham, pelli, vratham and gruhapravesam.",
         "Caterer": "Andhra and Telangana menus, banana-leaf meals, live dosa counter.",
         "Decorator": "Mandap, flowers, stage and entrance decor in traditional style.",
         "Photographer": "Candid and traditional photos, albums, pre-wedding shoots.",
         "Videographer": "Wedding films, drone shots, same-day edits.",
         "Makeup": "Bridal makeup and hair, saree draping, family makeup.",
         "Mehendi": "Bridal and guest mehendi, organic henna.",
         "Music": "Sannai melam, nadaswaram, DJ for the sangeet.",
         "Jewelry": "Temple jewellery, kasu mala, rentals and custom sets.",
         "Clothing": "Pattu sarees, pelli sarees, sherwanis and dhotis.",
         "Invitations": "Traditional and digital wedding cards, Telugu printing.",
         "Planner": "Full wedding planning - venue, vendors, day-of coordination.",
         "Transport": "Decorated cars, baraat horse, guest shuttles.",
         "Sweets": "Laddus, ariselu, pootharekulu and wedding cakes."}
PRICE = ["$ (budget)", "$$ (mid-range)", "$$$ (premium)", "Ask for a quote"]
BOOKING = {"Hall": (6000, 25000), "Resort": (15000, 60000), "Priest": (500, 2500), "Caterer": (8000, 30000),
           "Decorator": (3000, 15000), "Photographer": (2500, 9000), "Videographer": (2500, 8000), "Makeup": (600, 2500),
           "Mehendi": (300, 1500), "Music": (800, 4000), "Jewelry": (2000, 20000), "Clothing": (1500, 10000),
           "Invitations": (300, 2000), "Planner": (5000, 20000), "Transport": (500, 3000), "Sweets": (500, 3000)}
REVIEWS = ["Very good, on time and polite.", "Our families loved it.", "Good value for money.", "Highly recommend!",
           "Some delays, but the result was beautiful.", "Exactly what we wanted.", "Professional and kind."]
KINDS = [k for k in C.VENDOR_KINDS if k != "Other"]


def arg(name, default):
    return int(sys.argv[sys.argv.index(name) + 1]) if name in sys.argv else default


def bulk(sql, rows, chunk=500):
    """Many rows in few trips: PyMySQL turns executemany of one INSERT into multi-row INSERTs."""
    if not rows:
        return
    cur = db.conn().cursor()
    for i in range(0, len(rows), chunk):
        cur.executemany(db._sql(sql), rows[i:i + chunk])
    if not db._is_mysql():
        db.conn().commit()


def day_in_year(rnd, start: date, end: date) -> date:
    return start + timedelta(days=rnd.randint(0, max(0, (end - start).days)))


app = create_app()
with app.app_context():
    url = app.config["DB_URL"]
    if not url.startswith("sqlite") and url != os.getenv("DATABASE_URL_TEST"):
        sys.exit("Refusing: this is not the TEST database. Put DATABASE_URL_TEST in .env first.")
    if not url.startswith("sqlite") and "test" not in (db.scalar("SELECT DATABASE() AS n") or "").lower():
        sys.exit("Refusing: DATABASE_URL_TEST does not point to a test database (its name must contain 'test').")
    db.create_schema()
    rnd = random.Random(7)
    now = datetime.now().replace(microsecond=0)
    today = date.today()
    jan1 = date(today.year, 1, 1)
    ex = "%@example.com"

    # ---------- start clean (only test rows) ----------
    db.execute("DELETE FROM pk_ledger WHERE ref LIKE ?", ("test-%",))
    db.execute("DELETE FROM pk_vendor_leads WHERE email LIKE ?", (ex,))
    db.execute("DELETE FROM pk_planners WHERE email LIKE ?", (ex,))
    db.execute("DELETE FROM pk_stories WHERE a_id IN (SELECT id FROM pk_users WHERE email LIKE ?)", (ex,))
    db.execute("DELETE FROM pk_vendors WHERE note = ?", ("test data",))
    print("Old test wedding / business data removed.", flush=True)

    people = db.query("SELECT u.id, u.admin_id, u.plan, u.visit_paid_at, u.created_at, p.first_name, p.last_name, p.gender, "
                      "p.city, p.state FROM pk_users u JOIN pk_profiles p ON p.user_id = u.id WHERE u.role = 1 "
                      "AND u.is_active = 1 AND u.email LIKE ?", (ex,))
    staff = db.query("SELECT u.id, p.state FROM pk_users u JOIN pk_profiles p ON p.user_id = u.id WHERE u.role = 2 "
                     "AND u.is_active = 1 AND u.email LIKE ?", (ex,))
    super_id = db.scalar("SELECT id AS n FROM pk_users WHERE role = 3 ORDER BY id LIMIT 1")
    states = sorted({p["state"] for p in people if p["state"]}) or list(C.US_STATES)
    cities = {}
    for p in people:
        if p["city"]:
            cities.setdefault(p["state"], set()).add(p["city"])
    cities = {s: sorted(c) for s, c in cities.items()}
    weight = {s: sum(1 for p in people if p["state"] == s) + 3 for s in states}
    staff_by_state = {}
    for s in staff:
        staff_by_state.setdefault(s["state"], []).append(s["id"])

    # ---------- weddings (D105) ----------
    total = arg("--n", 360)
    by_state = {}
    for p in people:
        if p["admin_id"]:
            by_state.setdefault(p["state"], {"Man": [], "Woman": []}).setdefault(p["gender"], []).append(p)
    pairs = []
    for st, g in by_state.items():
        rnd.shuffle(g["Man"]); rnd.shuffle(g["Woman"])
        pairs += list(zip(g["Man"], g["Woman"]))
    rnd.shuffle(pairs)
    pairs = pairs[:total]
    rows = []
    for i, (a, b) in enumerate(pairs):
        engaged = i % 3 == 2                                  # one in three is engaged, the rest are married
        day = today + (timedelta(days=rnd.randint(10, 200)) if engaged else -timedelta(days=rnd.randint(5, 400)))
        rows.append((a["id"], b["id"], f"{a['first_name']} {a['last_name']}"[:50], f"{b['first_name']} {b['last_name']}"[:50],
                     a["city"] or b["city"], a["state"], day.isoformat(), rnd.choice(STORIES), 1, "approved", super_id, now, now))
    bulk("INSERT INTO pk_stories (a_id, b_id, a_name, b_name, city, state, wedding_date, story, b_agreed, status, approved_by, "
         "approved_at, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", rows)
    print(f"Couples: {len(pairs)}", flush=True)

    # ---------- wedding businesses (D115) ----------
    nv = arg("--vendors", 1500)
    pick_state = rnd.choices(states, weights=[weight[s] for s in states], k=nv)
    rows = []
    for i, st in enumerate(pick_state):
        k = KINDS[i % len(KINDS)]
        city = rnd.choice(cities.get(st) or [None])
        verified = rnd.random() < 0.4
        featured = rnd.random() < 0.06
        rows.append((k, f"{rnd.choice(PREFIX)} {WORD[k]}" + (f" {city}" if city and rnd.random() < 0.5 else ""), city, st,
                     f"(555) 01{rnd.randint(10, 99)}", f"vendor{i + 1:04d}@example.com",
                     rnd.choice(["Ravi", "Padma", "Srinivas", "Lakshmi", "Venkat", "Anitha", "Kiran", "Sujatha"]),
                     ABOUT[k], rnd.choice(PRICE), "pending" if rnd.random() < 0.04 else "approved",
                     now - timedelta(days=rnd.randint(1, 340)) if verified else None,
                     rnd.choice(staff_by_state.get(st) or [super_id]) if verified else None,
                     (today + timedelta(days=rnd.randint(20, 150))).isoformat() if featured else None,
                     rnd.choice([5, 8, 10, 12]) if rnd.random() < 0.7 else None, "test data",
                     now - timedelta(days=rnd.randint(20, 360))))
    # every value is a placeholder, so PyMySQL can send hundreds of rows in one INSERT
    bulk("INSERT INTO pk_vendors (kind, name, city, state, phone, email, contact_name, about, price_range, status, verified_at, "
         "verified_by, featured_until, commission_pct, note, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", rows)
    vendors = db.query("SELECT id, kind, state, commission_pct FROM pk_vendors WHERE note = 'test data' AND status = 'approved'")
    by_sk, by_s = {}, {}
    for v in vendors:
        by_sk.setdefault((v["state"], v["kind"]), []).append(v)
        by_s.setdefault(v["state"], []).append(v)
    print(f"Vendors: {nv}", flush=True)

    # reviews from test members of the same state
    members_by_state = {}
    for p in people:
        members_by_state.setdefault(p["state"], []).append(p["id"])
    seen, rows = set(), []
    for v in vendors:
        for _ in range(rnd.randint(0, 4)):
            uid = rnd.choice(members_by_state.get(v["state"]) or [people[0]["id"]])
            if (v["id"], uid) in seen:
                continue
            seen.add((v["id"], uid))
            rows.append((v["id"], uid, rnd.choices([5, 4, 3, 2], weights=[50, 32, 13, 5])[0], rnd.choice(REVIEWS),
                         now - timedelta(days=rnd.randint(1, 300))))
    bulk("INSERT INTO pk_vendor_reviews (vendor_id, user_id, rating, review, created_at) VALUES (?, ?, ?, ?, ?)", rows)
    print(f"Reviews: {len(rows)}", flush=True)

    # ---------- each wedding's services (D109) ----------
    stories = db.query("SELECT s.id, s.state, s.wedding_date, ua.admin_id FROM pk_stories s JOIN pk_users ua ON ua.id = s.a_id "
                       "WHERE ua.email LIKE ?", (ex,))
    outside = {"Hall": "Community Temple Hall", "Decorator": "Family friends", "Caterer": "Aunty's Kitchen",
               "Photographer": "Cousin with a camera", "Priest": "Local temple priest", "Makeup": "Salon near home",
               "Music": "Family band", "Clothing": "Bought in India", "Invitations": "Printed in India"}
    rows = []
    for st in stories:
        if str(st["wedding_date"])[:10] > today.isoformat():
            continue                                          # engaged couples have not booked yet
        for k in rnd.sample(list(outside), rnd.randint(3, 6)):
            pool = by_sk.get((st["state"], k))
            through = bool(pool) and rnd.random() < 0.6
            v = rnd.choice(pool) if through else None
            lo, hi = BOOKING[k]
            rows.append((st["id"], k, "pkbs" if through else "outside", v["id"] if v else None,
                         None if through else outside[k], st["admin_id"] if through else None,
                         rnd.randrange(lo, hi, 100), None, super_id, now))
    bulk("INSERT INTO pk_wedding_services (story_id, kind, source, vendor_id, outside_name, booked_by, amount, note, added_by, "
         "created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", rows)
    print(f"Wedding services: {len(rows)}", flush=True)

    # ---------- Wedding Plan families (D112) ----------
    pw = security.hash_password("demo12345")
    names = ["Lakshmi", "Ramesh", "Sravani", "Mahesh", "Divya", "Karthik", "Bhavana", "Naveen", "Swathi", "Prasad"]
    surn = ["Reddy", "Rao", "Naidu", "Chowdary", "Varma", "Sastry", "Gupta", "Kumar", "Murthy", "Raju"]
    rows = [(f"planner{i + 1:03d}@example.com", pw, f"{rnd.choice(names)} {rnd.choice(surn)}", f"(555) 01{rnd.randint(10, 99)}",
             now - timedelta(days=rnd.randint(1, 300))) for i in range(arg("--planners", 200))]
    bulk("INSERT INTO pk_planners (email, password_hash, name, phone, created_at) VALUES (?, ?, ?, ?, ?)", rows)
    planners = db.query("SELECT id, name, email, phone FROM pk_planners WHERE email LIKE ?", (ex,))
    rows = []
    for p in planners:
        st = rnd.choices(states, weights=[weight[s] for s in states])[0]
        rows.append((p["id"], (today + timedelta(days=rnd.randint(-30, 330))).isoformat(), rnd.choice(cities.get(st) or [None]), st,
                     rnd.choice([150, 250, 400, 600]), rnd.choice([25000, 40000, 60000, 90000]), now))
    bulk("INSERT INTO pk_wedding_plans (planner_id, wedding_date, city, state, guests, budget, created_at) "
         "VALUES (?, ?, ?, ?, ?, ?, ?)", rows)
    plans = db.query("SELECT w.id, w.planner_id, w.state, w.wedding_date, w.city FROM pk_wedding_plans w "
                     "JOIN pk_planners p ON p.id = w.planner_id WHERE p.email LIKE ?", (ex,))
    rows = []
    for pl in plans:
        for k in C.PLAN_START_KINDS:
            status = rnd.choices(["need", "asked", "booked", "done"], weights=[35, 25, 30, 10])[0]
            v = rnd.choice(by_sk.get((pl["state"], k)) or [None]) if status != "need" else None
            lo, hi = BOOKING[k]
            rows.append((pl["id"], k, status, v["id"] if v else None,
                         rnd.randrange(lo, hi, 100) if status in ("booked", "done") else None, now))
    bulk("INSERT INTO pk_plan_items (plan_id, kind, status, vendor_id, amount, created_at) VALUES (?, ?, ?, ?, ?, ?)", rows)
    print(f"Planners: {len(planners)} with plans", flush=True)

    # ---------- vendor leads (D111) ----------
    rows = []
    planner_by_id = {p["id"]: p for p in planners}
    member_rows = [p for p in people if p["state"] in by_s]
    for i in range(arg("--leads", 2500)):
        if i % 3 == 0 and plans:                              # a third from Wedding Plan families
            pl = rnd.choice(plans)
            who = planner_by_id[pl["planner_id"]]
            st, uid, pid = pl["state"], None, who["id"]
            name, email = who["name"], who["email"]
        else:
            m = rnd.choice(member_rows)
            st, uid, pid = m["state"], m["id"], None
            name, email = f"{m['first_name']} {m['last_name']}", f"lead.member{m['id']}@example.com"
        v = rnd.choice(by_s.get(st) or vendors)
        status = rnd.choices(["new", "contacted", "booked", "lost"], weights=[25, 30, 30, 15])[0]
        lo, hi = BOOKING.get(v["kind"], (500, 5000))
        amount = rnd.randrange(lo, hi, 100) if status == "booked" else None
        commission = round(amount * v["commission_pct"] / 100) if amount and v["commission_pct"] else None
        when = now - timedelta(days=rnd.randint(0, (today - jan1).days), hours=rnd.randint(0, 23))
        rows.append((v["id"], name, email, f"(555) 01{rnd.randint(10, 99)}",
                     (today + timedelta(days=rnd.randint(20, 300))).isoformat(), rnd.choice(cities.get(st) or [None]), st,
                     rnd.choice([150, 250, 400, 600]), "Please send your packages and dates.", uid, pid, status, amount,
                     commission, rnd.choice(staff_by_state.get(st) or [super_id]) if status != "new" else None, when,
                     min(now, when + timedelta(days=rnd.randint(1, 20))) if status != "new" else None))
    bulk("INSERT INTO pk_vendor_leads (vendor_id, name, email, phone, wedding_date, city, state, guests, message, user_id, "
         "planner_id, status, amount, commission, handled_by, created_at, updated_at) "
         "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", rows)
    print(f"Vendor leads: {len(rows)}", flush=True)

    # ---------- finance ledger (D114) ----------
    rows, n = [], 0

    def money(day, d, cat, dollars, what, uid=None, vid=None, lid=None, bank=None):
        global n
        n += 1
        rows.append((day.isoformat(), d, cat, int(round(dollars * 100)), what, "stripe" if cat in ("Premium", "Home-visit fee") else "manual",
                     f"test-{n:05d}", uid, vid, lid, (1 if rnd.random() < 0.85 else 0) if bank is None else bank, super_id, now))

    for p in people:
        if p["plan"] == "premium":
            months, price = rnd.choice([("3", 69), ("6", 99), ("12", 159), ("3", 49), ("12", 109)])
            money(day_in_year(rnd, jan1, today), "in", "Premium", price, f"Premium {months} months", uid=p["id"])
        if p["visit_paid_at"] and rnd.random() < 0.8:
            money(day_in_year(rnd, jan1, today), "in", "Home-visit fee", rnd.choice([50, 50, 50, 75, 25]), "Home-visit fee", uid=p["id"])
    booked = db.query("SELECT id, vendor_id, commission, updated_at FROM pk_vendor_leads WHERE status = 'booked' AND commission "
                      "IS NOT NULL AND email LIKE ?", (ex,))
    for b in booked:
        if rnd.random() < 0.6:
            money(min(today, (b["updated_at"] if isinstance(b["updated_at"], datetime) else datetime.fromisoformat(str(b["updated_at"]))).date()
                      + timedelta(days=rnd.randint(5, 30))), "in", "Vendor commission", b["commission"],
                  "Commission received", vid=b["vendor_id"], lid=b["id"])
    for v in [v for v in vendors if rnd.random() < 0.05]:
        money(day_in_year(rnd, jan1, today), "in", "Vendor featured listing", rnd.choice([99, 199, 299]), "Featured listing", vid=v["id"])
    m = jan1
    while m <= today:
        last = min(today, (m.replace(day=28) + timedelta(days=4)).replace(day=1) - timedelta(days=1))
        for cat, lo, hi, what in [("Staff pay (MM, SC, RM)", 6000, 14000, "Monthly staff pay"),
                                  ("Hosting (Render)", 14, 14, "Render pkbs + pkbs-test"), ("Database (Aiven)", 19, 19, "Aiven MySQL"),
                                  ("Email (Resend)", 0, 20, "Resend"), ("Payment fees (Stripe)", 40, 260, "Stripe fees"),
                                  ("Marketing", 200, 1500, "Facebook / Instagram ads"), ("Phone / SMS", 20, 60, "Phone line")]:
            money(last if cat.startswith("Staff") else m + timedelta(days=rnd.randint(0, 25)), "out", cat,
                  rnd.randint(lo, hi), f"{what} {m:%b}", bank=1 if last < today - timedelta(days=5) else 0)
        if m.month in (3, 6, 9, 12):
            money(m + timedelta(days=15), "out", "Events / meetups", rnd.randint(800, 3000), f"Festival meetup {m:%b}")
        m = (m.replace(day=28) + timedelta(days=4)).replace(day=1)
    money(jan1 + timedelta(days=40), "out", "Legal / accounting", 1800, "Lawyer review of Terms")
    bulk("INSERT INTO pk_ledger (entry_date, direction, category, amount_cents, description, source, ref, user_id, vendor_id, "
         "lead_id, in_bank, added_by, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", rows)
    print(f"Ledger entries: {len(rows)}", flush=True)
    print("Done. Test planners sign in with planner001@example.com ... / demo12345 (choose 'Plan my wedding').")
