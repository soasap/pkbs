"""Fills the TEST database (or the laptop's SQLite file) with made-up people for development.

    python scripts/load_test_data.py            add the test data (skips if it is already there)
    python scripts/load_test_data.py --fresh    delete the old test data first, then add it again

What it adds (every email ends in @example.com, every password is  demo12345):
    1     Super Admin   superadmin@example.com
    200   Admins        admin001@example.com ... admin200@example.com
                        spread over all 50 states + DC, each with a home city (the area they look after)
    2000  Members       member0001@example.com ... member2000@example.com
                        women and men, ages 22-40, many languages, religions, cities, jobs and plans;
                        mostly approved profiles, plus some waiting, draft, rejected, hidden and suspended
    plus interests, shortlists, profile views, chats, blocks, reports, login places, and 30 members who left.
It also sets pk_site_switch.live = TRUE in this database so the full site opens on the laptop.

Safety: it refuses to run on Render, and refuses any MySQL database that is not DATABASE_URL_TEST.
"""
import os
import random
import sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from dotenv import load_dotenv  # noqa: E402

load_dotenv(Path(__file__).resolve().parent.parent / ".env")
if os.getenv("RENDER"):
    sys.exit("Refusing to add test data on the live server.")

from app import create_app, db  # noqa: E402
from app.services import choices as C, security  # noqa: E402

N_ADMINS = 200
N_MEMBERS = 2000
PASSWORD = "demo12345"
rnd = random.Random(2026)            # same data every time you run it


# ---------- word lists ----------
WOMEN = ["Ananya", "Priya", "Divya", "Kavya", "Meera", "Sneha", "Lakshmi", "Pooja", "Neha", "Shreya", "Aishwarya",
         "Ritu", "Sana", "Isha", "Nandini", "Harini", "Deepika", "Swathi", "Keerthi", "Riya", "Sravani", "Bhavana",
         "Pavani", "Mounika", "Aarti", "Simran", "Gurleen", "Fatima", "Ayesha", "Zara", "Mary", "Grace", "Anjali",
         "Tanvi", "Rashmi", "Shalini", "Vaishnavi", "Hema", "Lavanya", "Madhuri", "Radhika", "Sindhu", "Uma"]
MEN = ["Arjun", "Rahul", "Vikram", "Karthik", "Rohan", "Siddharth", "Aditya", "Ravi", "Nikhil", "Varun", "Pranav",
       "Harsha", "Sai", "Imran", "Manoj", "Tarun", "Ajay", "Kiran", "Vivek", "Rajesh", "Srinivas", "Venkat",
       "Mahesh", "Naveen", "Prakash", "Gurpreet", "Harjit", "Faisal", "Sameer", "John", "Thomas", "Abhishek",
       "Akash", "Deepak", "Gautam", "Krishna", "Mohan", "Pavan", "Rakesh", "Suresh", "Teja", "Vamsi", "Yash"]
LAST = ["Reddy", "Naidu", "Chowdary", "Sharma", "Patel", "Iyer", "Menon", "Gupta", "Rao", "Singh", "Khan", "Das",
        "Nair", "Pillai", "Varma", "Shah", "Desai", "Joshi", "Kulkarni", "Mehta", "Agarwal", "Banerjee", "Mukherjee",
        "Gill", "Sandhu", "Thomas", "Fernandes", "Hussain", "Shetty", "Hegde", "Murthy", "Krishnan", "Bhat"]
# (language, religion, community) mixes, so related fields fit together
BACKGROUNDS = [
    ("Telugu", "Hindu", ["Reddy", "Kamma", "Kapu", "Brahmin", "Velama", "Vysya", "Naidu"]),
    ("Tamil", "Hindu", ["Iyer", "Iyengar", "Mudaliar", "Chettiar", "Pillai", "Nadar"]),
    ("Hindi", "Hindu", ["Brahmin", "Rajput", "Agarwal", "Kayastha", "Yadav", "Jat"]),
    ("Gujarati", "Hindu", ["Patel", "Brahmin", "Lohana", "Vania"]),
    ("Gujarati", "Jain", ["Jain - Shwetambar", "Jain - Digambar"]),
    ("Marathi", "Hindu", ["Maratha", "Brahmin", "Kunbi"]),
    ("Kannada", "Hindu", ["Lingayat", "Vokkaliga", "Brahmin"]),
    ("Malayalam", "Hindu", ["Nair", "Ezhava", "Brahmin"]),
    ("Malayalam", "Christian", ["Syrian Catholic", "Orthodox", "Marthoma"]),
    ("Bengali", "Hindu", ["Brahmin", "Kayastha", "Baidya"]),
    ("Punjabi", "Sikh", ["Jat", "Khatri", "Arora", "Ramgarhia"]),
    ("Urdu", "Muslim", ["Sunni", "Shia", "Syed"]),
    ("Hindi", "Muslim", ["Sunni", "Shia"]),
    ("Konkani", "Christian", ["Roman Catholic"]),
    ("Odia", "Hindu", ["Brahmin", "Karana"]),
    ("English", "Spiritual", [""]),
]
BG_WEIGHTS = [18, 10, 14, 8, 2, 6, 5, 4, 3, 4, 6, 4, 2, 1, 2, 1]
# every state and DC with its main cities (admins cover these areas; members live in them)
PLACES = {
    "Alabama": ["Huntsville", "Birmingham"], "Alaska": ["Anchorage"], "Arizona": ["Phoenix", "Tempe", "Chandler"],
    "Arkansas": ["Little Rock", "Bentonville"], "California": ["San Jose", "Fremont", "Sunnyvale", "Irvine", "Los Angeles", "San Diego", "Sacramento"],
    "Colorado": ["Denver", "Boulder"], "Connecticut": ["Hartford", "Stamford"], "Delaware": ["Wilmington", "Newark"],
    "District of Columbia": ["Washington"], "Florida": ["Tampa", "Orlando", "Jacksonville", "Miami"],
    "Georgia": ["Atlanta", "Alpharetta", "Duluth"], "Hawaii": ["Honolulu"], "Idaho": ["Boise"],
    "Illinois": ["Chicago", "Naperville", "Schaumburg"], "Indiana": ["Indianapolis", "Carmel"], "Iowa": ["Des Moines"],
    "Kansas": ["Overland Park", "Wichita"], "Kentucky": ["Louisville", "Lexington"], "Louisiana": ["Baton Rouge", "New Orleans"],
    "Maine": ["Portland"], "Maryland": ["Baltimore", "Germantown", "Columbia"], "Massachusetts": ["Boston", "Burlington", "Worcester"],
    "Michigan": ["Detroit", "Troy", "Ann Arbor"], "Minnesota": ["Minneapolis", "Saint Paul"], "Mississippi": ["Jackson"],
    "Missouri": ["St. Louis", "Kansas City"], "Montana": ["Billings"], "Nebraska": ["Omaha", "Lincoln"], "Nevada": ["Las Vegas", "Reno"],
    "New Hampshire": ["Nashua", "Manchester"], "New Jersey": ["Edison", "Jersey City", "Princeton", "Parsippany"],
    "New Mexico": ["Albuquerque"], "New York": ["New York City", "Long Island", "Albany", "Buffalo"],
    "North Carolina": ["Charlotte", "Raleigh", "Cary", "Durham"], "North Dakota": ["Fargo"], "Ohio": ["Columbus", "Cleveland", "Cincinnati"],
    "Oklahoma": ["Oklahoma City", "Tulsa"], "Oregon": ["Portland", "Hillsboro"], "Pennsylvania": ["Philadelphia", "Pittsburgh", "Harrisburg"],
    "Rhode Island": ["Providence"], "South Carolina": ["Fort Mill", "Columbia", "Greenville"], "South Dakota": ["Sioux Falls"],
    "Tennessee": ["Nashville", "Memphis"], "Texas": ["Dallas", "Irving", "Plano", "Frisco", "Houston", "Austin", "San Antonio"],
    "Utah": ["Salt Lake City"], "Vermont": ["Burlington"], "Virginia": ["Ashburn", "Fairfax", "Richmond", "Herndon"],
    "Washington": ["Seattle", "Redmond", "Bellevue"], "West Virginia": ["Charleston"], "Wisconsin": ["Milwaukee", "Madison"],
    "Wyoming": ["Cheyenne"],
}
BIG_STATES = ["California", "Texas", "New Jersey", "New York", "Illinois", "Georgia", "North Carolina", "Virginia",
              "Washington", "Massachusetts", "Florida", "Pennsylvania", "Michigan", "Ohio", "Maryland", "Arizona"]
JOBS = [("Software engineer", "Computer science"), ("Doctor", "Medicine"), ("Data scientist", "Statistics"),
        ("Pharmacist", "Pharmacy"), ("Product manager", "Business"), ("Dentist", "Dentistry"), ("Teacher", "Education"),
        ("Accountant", "Accounting"), ("Architect", "Architecture"), ("Nurse practitioner", "Nursing"),
        ("Consultant", "Business"), ("Researcher", "Biology"), ("Lawyer", "Law"), ("Civil engineer", "Engineering"),
        ("Financial analyst", "Finance"), ("Physical therapist", "Health science"), ("Business owner", "Business"),
        ("Graduate student", "Computer science"), ("Designer", "Design"), ("Mechanical engineer", "Engineering")]
EMPLOYERS = ["Tech company", "Hospital", "University", "Bank", "Startup", "Consulting firm", "Pharma company",
             "Government", "Own business", "School district", "Retail company", "Insurance company"]
PARENT_JOBS = ["Retired teacher", "Business", "Engineer", "Doctor", "Homemaker", "Government service", "Farmer",
               "Bank officer", "Retired", "Professor"]
ABOUTS = [
    "Family comes first for me. I enjoy cooking, travelling and long walks, and I am looking for a kind, honest partner.",
    "I grew up between two cultures and love both. Weekends are for hiking, music and time with friends and family.",
    "Simple, cheerful and hard working. I value respect, good communication and a sense of humour.",
    "I work in healthcare and love helping people. Looking for someone caring who values family traditions.",
    "Foodie, cricket fan and movie lover. I would like a partner who is a best friend first.",
    "Calm and grounded, I enjoy reading, yoga and volunteering at the temple on weekends.",
    "Ambitious at work, relaxed at home. Looking for a partner to build a warm and happy home together.",
    "I love dancing, festivals and big family gatherings. My parents are helping me in this search.",
]
CHAT = ["Hi! Thank you for accepting my interest.", "Nice to connect. How is your week going?",
        "I saw you also like hiking. Any favourite trails?", "Would you like to talk on the phone this weekend?",
        "My parents would like to speak with yours too.", "Sounds good, let's plan a call on Sunday."]


def pick_weighted(pairs):
    items, weights = zip(*pairs)
    return rnd.choices(items, weights)[0]


def random_place(big_bias=True):
    state = rnd.choice(BIG_STATES) if big_bias and rnd.random() < 0.7 else rnd.choice(list(PLACES))
    return rnd.choice(PLACES[state]), state


def profile_row(uid, woman, status, hidden, first, place, for_admin=False):
    lang, religion, comms = rnd.choices(BACKGROUNDS, BG_WEIGHTS)[0]
    born = date(rnd.randint(1986, 2004), rnd.randint(1, 12), rnd.randint(1, 28))
    if for_admin:
        born = date(rnd.randint(1965, 1992), rnd.randint(1, 12), rnd.randint(1, 28))
    age = (date.today() - born).days // 365
    marital = pick_weighted([("Never married", 85), ("Divorced", 9), ("Widowed", 3), ("Awaiting divorce", 2), ("Annulled", 1)])
    job, field = rnd.choice(JOBS)
    city, state = place
    created_for = pick_weighted([("Myself", 60), ("My son", 15), ("My daughter", 15), ("My brother", 4),
                                 ("My sister", 4), ("My relative", 2)])
    if (created_for == "My son" and woman) or (created_for == "My daughter" and not woman):
        created_for = "Myself"
    now = db.now()
    return (
        uid, status, "Photos or details did not meet our guidelines." if status == "rejected" else None, hidden,
        created_for, first, rnd.choice(LAST), "Woman" if woman else "Man", "Man" if woman else "Woman",
        born.isoformat(), rnd.randint(150, 172) if woman else rnd.randint(163, 192), marital,
        "No" if marital == "Never married" else rnd.choice(C.CHILDREN), lang, religion, rnd.choice(comms) or None,
        1 if rnd.random() < 0.3 else 0, city, state,
        pick_weighted([("US citizen", 40), ("Green card", 25), ("H-1B / work visa", 25), ("Student visa", 5), ("Dependent visa", 5)]),
        pick_weighted([("United States", 45), ("India", 50), ("Canada", 3), ("United Kingdom", 2)]),
        pick_weighted([("Bachelor's", 30), ("Master's", 45), ("Doctorate", 8), ("Professional (MD, JD, CA ...)", 12), ("Diploma", 5)]),
        field, job, rnd.choice(EMPLOYERS), rnd.choice(C.INCOME[1:]),
        pick_weighted([("Vegetarian", 40), ("Eggetarian", 10), ("Non-vegetarian", 45), ("Vegan", 3), ("Jain", 2)]),
        pick_weighted([("No", 90), ("Occasionally", 8), ("Yes", 2)]),
        pick_weighted([("No", 60), ("Occasionally", 35), ("Yes", 5)]),
        pick_weighted([("Nuclear", 75), ("Joint", 20), ("Other", 5)]), rnd.choice(C.FAMILY_VALUES),
        rnd.choice(PARENT_JOBS), rnd.choice(PARENT_JOBS[3:]),
        rnd.choice(["1 brother", "1 sister", "1 brother, 1 sister", "2 sisters", "No siblings", "2 brothers"]),
        rnd.choice(ABOUTS), rnd.choice(C.STARS) if religion == "Hindu" else None,
        rnd.choice(C.RASIS) if religion == "Hindu" else None,
        rnd.choice(C.MANGLIK) if religion == "Hindu" else None,
        1 if rnd.random() < 0.6 else 0, 1 if rnd.random() < 0.2 else 0,
        pick_weighted([("members", 70), ("accepted", 25), ("hidden", 5)]),
        max(21, age - rnd.randint(2, 6)), age + rnd.randint(1, 6),
        rnd.choice([None, religion]), rnd.choice([None, None, lang]),
        rnd.choice([None, None, "Bachelor's", "Master's"]), now, now if status == "approved" else None,
    )


PROFILE_COLS = ("user_id, status, reject_reason, hidden, created_for, first_name, last_name, gender, looking_for, "
                "birth_date, height_cm, marital_status, has_children, mother_tongue, religion, community, "
                "community_no_bar, city, state, residency, grew_up_in, education, education_field, profession, "
                "employer, income, diet, smoke, drink, family_type, family_values, father_occupation, "
                "mother_occupation, siblings, about, star, rasi, manglik, phone_verified, id_verified, "
                "photo_visibility, pref_age_min, pref_age_max, pref_religions, pref_tongues, pref_education, "
                "updated_at, approved_at")


def many(sql, rows):
    """Insert many rows in one go (fast on Aiven too)."""
    if rows:
        cur = db.conn().cursor()
        cur.executemany(db._sql(sql), rows)
        db.conn().commit()


app = create_app()
with app.app_context():
    url = app.config["DB_URL"]
    if not url.startswith("sqlite") and url != os.getenv("DATABASE_URL_TEST"):
        sys.exit("Refusing: this is not the TEST database. Put DATABASE_URL_TEST in .env first.")
    if url.startswith("sqlite"):
        db.create_schema()

    if "--fresh" in sys.argv:
        db.execute("DELETE FROM pk_users WHERE email LIKE ?", ("%@example.com",))   # links clean up by CASCADE
        print("Old test data removed.")
    if db.scalar("SELECT COUNT(*) AS n FROM pk_users WHERE email = ?", ("superadmin@example.com",)):
        print("Test data is already there. Use --fresh to rebuild it.")
        sys.exit(0)

    pw = security.hash_password(PASSWORD)
    now = db.now()

    # 1. accounts: Super Admin, Admins, Members
    accounts = [("superadmin@example.com", 3, "free", None, 1)]
    accounts += [(f"admin{i:03d}@example.com", 2, "free", None, 1) for i in range(1, N_ADMINS + 1)]
    for i in range(1, N_MEMBERS + 1):
        premium = rnd.random() < 0.15
        until = now + timedelta(days=rnd.choice([30, 90, 365])) if premium else None
        accounts.append((f"member{i:04d}@example.com", 1, "premium" if premium else "free", until,
                         0 if rnd.random() < 0.02 else 1))
    many("INSERT INTO pk_users (email, password_hash, role, email_verified, is_active, plan, plan_until, created_at, "
         "last_login_at) VALUES (?, ?, ?, 1, ?, ?, ?, ?, ?)",
         [(e, pw, role, active, plan, until, now - timedelta(days=rnd.randint(0, 120)),
           now - timedelta(hours=rnd.randint(1, 600))) for e, role, plan, until, active in accounts])
    ids = {r["email"]: r["id"] for r in db.query("SELECT id, email FROM pk_users WHERE email LIKE ?", ("%@example.com",))}

    # 2. profiles. Admins: hidden from search; home city = the area they look after (every state and DC is covered)
    areas = [(c, s) for s in PLACES for c in PLACES[s]]
    areas = areas + [(rnd.choice(PLACES[s]), s) for s in BIG_STATES for _ in range(4)]
    rows = [profile_row(ids["superadmin@example.com"], False, "approved", 1, "Super", ("Fort Mill", "South Carolina"), True)]
    for i in range(1, N_ADMINS + 1):
        woman = i % 2 == 0
        rows.append(profile_row(ids[f"admin{i:03d}@example.com"], woman, "approved", 1,
                                rnd.choice(WOMEN if woman else MEN), areas[(i - 1) % len(areas)], True))
    member_ids = []
    for i in range(1, N_MEMBERS + 1):
        woman = i % 2 == 1
        status = pick_weighted([("approved", 85), ("pending", 8), ("draft", 5), ("rejected", 2)])
        uid = ids[f"member{i:04d}@example.com"]
        member_ids.append((uid, woman, status))
        rows.append(profile_row(uid, woman, status, 1 if rnd.random() < 0.03 else 0,
                                rnd.choice(WOMEN if woman else MEN), random_place()))
    many(f"INSERT INTO pk_profiles ({PROFILE_COLS}) VALUES ({', '.join('?' * len(rows[0]))})", rows)

    # 2b. every member gets an Admin: same city, else same state, else anyone; fewest members first
    #     (same rule as app/services/assign.py, done in one pass so it is fast on Aiven too)
    admins = db.query("SELECT u.id, LOWER(p.city) AS city, p.state FROM pk_users u JOIN pk_profiles p "
                      "ON p.user_id = u.id WHERE u.role = 2")
    load = {a["id"]: 0 for a in admins}
    where_of = {r["user_id"]: (r["city"], r["state"]) for r in db.query(
        "SELECT user_id, LOWER(city) AS city, state FROM pk_profiles WHERE user_id IN "
        "(SELECT id FROM pk_users WHERE role = 1 AND email LIKE ?)", ("%@example.com",))}
    links = []
    for uid, _w, _s in member_ids:
        city, state = where_of.get(uid, (None, None))
        pool = ([a for a in admins if a["city"] == city and a["state"] == state]
                or [a for a in admins if a["state"] == state] or admins)
        best = min(pool, key=lambda a: (load[a["id"]], a["id"]))
        load[best["id"]] += 1
        links.append((best["id"], uid))
    many("UPDATE pk_users SET admin_id = ? WHERE id = ?", links)

    # 3. activity between approved members (always woman <-> man, never to yourself, one per pair)
    women = [u for u, w, s in member_ids if w and s == "approved"]
    men = [u for u, w, s in member_ids if not w and s == "approved"]
    pairs = set()
    while len(pairs) < 6000:
        a, b = rnd.choice(women), rnd.choice(men)
        pairs.add((a, b) if rnd.random() < 0.5 else (b, a))
    interests = []
    for a, b in pairs:
        st = pick_weighted([("sent", 50), ("accepted", 30), ("declined", 20)])
        sent = now - timedelta(days=rnd.randint(0, 60))
        interests.append((a, b, st, "Hello! I liked your profile.", sent, None if st == "sent" else sent + timedelta(days=1)))
    many("INSERT INTO pk_interests (from_id, to_id, status, note, created_at, answered_at) VALUES (?, ?, ?, ?, ?, ?)", interests)

    accepted = [(a, b) for a, b, st, *_ in interests if st == "accepted"]
    msgs = []
    for a, b in rnd.sample(accepted, min(400, len(accepted))):
        t = now - timedelta(days=rnd.randint(0, 20))
        for k in range(rnd.randint(2, 6)):
            frm, to = (a, b) if k % 2 == 0 else (b, a)
            msgs.append((frm, to, CHAT[k % len(CHAT)], t + timedelta(minutes=10 * k), t + timedelta(minutes=10 * k + 5)))
    many("INSERT INTO pk_messages (from_id, to_id, body, created_at, read_at) VALUES (?, ?, ?, ?, ?)", msgs)

    def random_links(n):
        out = set()
        while len(out) < n:
            w, m = rnd.choice(women), rnd.choice(men)
            out.add((w, m) if rnd.random() < 0.5 else (m, w))
        return list(out)

    many("INSERT INTO pk_shortlist (user_id, target_id, created_at) VALUES (?, ?, ?)",
         [(a, b, now - timedelta(days=rnd.randint(0, 30))) for a, b in random_links(3000)])
    many("INSERT INTO pk_views (viewer_id, viewed_id, viewed_at) VALUES (?, ?, ?)",
         [(a, b, now - timedelta(hours=rnd.randint(1, 900))) for a, b in random_links(8000)])
    blocks = random_links(40)
    many("INSERT INTO pk_blocks (user_id, target_id, created_at) VALUES (?, ?, ?)", [(a, b, now) for a, b in blocks])
    many("INSERT INTO pk_reports (reporter_id, target_id, reason, details, status, created_at) VALUES (?, ?, ?, ?, ?, ?)",
         [(a, b, rnd.choice(C.REPORT_REASONS), "Made-up report for testing.", rnd.choice(["open", "open", "dismissed"]),
           now - timedelta(days=rnd.randint(0, 10))) for a, b in blocks[:25]])

    # 3b. made-up logins with places, so the Super Admin's login map has something to show
    COORDS = {"San Jose": (37.34, -121.89), "Fremont": (37.55, -121.99), "Sunnyvale": (37.37, -122.04),
              "Irvine": (33.68, -117.83), "Los Angeles": (34.05, -118.24), "San Diego": (32.72, -117.16),
              "Dallas": (32.78, -96.80), "Irving": (32.81, -96.95), "Plano": (33.02, -96.70), "Frisco": (33.15, -96.82),
              "Houston": (29.76, -95.37), "Austin": (30.27, -97.74), "Edison": (40.52, -74.41),
              "Jersey City": (40.73, -74.08), "New York City": (40.71, -74.01), "Chicago": (41.88, -87.63),
              "Naperville": (41.75, -88.15), "Atlanta": (33.75, -84.39), "Alpharetta": (34.08, -84.29),
              "Charlotte": (35.23, -80.84), "Raleigh": (35.78, -78.64), "Cary": (35.79, -78.78),
              "Fort Mill": (35.01, -80.95), "Seattle": (47.61, -122.33), "Redmond": (47.67, -122.12),
              "Bellevue": (47.61, -122.20), "Boston": (42.36, -71.06), "Ashburn": (39.04, -77.49),
              "Fairfax": (38.85, -77.31), "Phoenix": (33.45, -112.07), "Columbus": (39.96, -83.00),
              "Detroit": (42.33, -83.05), "Philadelphia": (39.95, -75.17), "Tampa": (27.95, -82.46),
              "Orlando": (28.54, -81.38), "Denver": (39.74, -104.99), "Minneapolis": (44.98, -93.27),
              "Baltimore": (39.29, -76.61), "Indianapolis": (39.77, -86.16), "Nashville": (36.16, -86.78)}
    places = {r["user_id"]: (r["city"], r["state"]) for r in db.query(
        "SELECT user_id, city, state FROM pk_profiles WHERE user_id IN (SELECT id FROM pk_users WHERE email LIKE ?)",
        ("%@example.com",))}
    events = []
    for uid, (city, state) in places.items():
        lat, lng = COORDS.get(city, (None, None))
        for k in range(rnd.randint(1, 4)):
            events.append((uid, "signup" if k == 0 else "login", city, state, "United States", "US", lat, lng,
                           now - timedelta(days=rnd.randint(0, 60), hours=rnd.randint(0, 23))))
    many("INSERT INTO pk_login_events (user_id, event_type, city, region, country, country_code, latitude, longitude, "
         "created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", events)

    # 3c. thirty members leave, so the Super Admin's "Members who left" page has something to show
    from app.blueprints.auth import LEAVE_REASONS, delete_member
    for uid in rnd.sample([u for u, _w, s in member_ids if s == "approved"], 30):
        delete_member(uid, "self", rnd.choice(LEAVE_REASONS + [None]), "test data")

    # 4. open the full site in this (test) database
    from app.services import site_switch
    site_switch.set_live(True)

    n = lambda q: db.scalar(q)  # noqa: E731
    print(f"Done. Super Admin 1, Admins {N_ADMINS}, Members {N_MEMBERS}.")
    print(f"Interests {n('SELECT COUNT(*) AS n FROM pk_interests')}, chats {n('SELECT COUNT(*) AS n FROM pk_messages')}, "
          f"states covered by admins {n('SELECT COUNT(DISTINCT p.state) AS n FROM pk_profiles p JOIN pk_users u ON u.id = p.user_id WHERE u.role = 2')}.")
    print(f"Log in: superadmin@example.com / admin001@example.com / member0001@example.com   password: {PASSWORD}")
    print("pk_site_switch.live = TRUE in this test database (full site open).")
