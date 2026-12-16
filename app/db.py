"""Database access for PKBS.

One small layer that works with MySQL on Aiven (live and test) and with SQLite (automatic tests on the
laptop and in GitHub). Every query uses placeholders, written as ?; the layer turns them into %s for
MySQL. Text from visitors never becomes part of the SQL itself.
"""
import os
import sqlite3
import threading
import time
from datetime import date, datetime, timezone

from flask import current_app, g

ROLE_MEMBER, ROLE_ADMIN, ROLE_SUPER = 1, 2, 3

# SQLite: store dates and times as plain text (the same format MySQL shows).
sqlite3.register_adapter(datetime, lambda v: v.isoformat(sep=" "))
sqlite3.register_adapter(date, lambda v: v.isoformat())
sqlite3.register_converter("DATE", lambda b: date.fromisoformat(b.decode()[:10]))


def _is_mysql() -> bool:
    return current_app.config["DB_URL"].startswith("mysql")


def _connect():
    url = current_app.config["DB_URL"]
    if url.startswith("sqlite"):
        path = url.split("///", 1)[1] if "///" in url else ":memory:"
        if path == ":memory:":
            # One shared in-memory database per app, so tests see their own data.
            conn = current_app.extensions.setdefault("pkbs_memdb", None)
            if conn is None:
                conn = sqlite3.connect(":memory:", check_same_thread=False, detect_types=sqlite3.PARSE_DECLTYPES)
                conn.row_factory = sqlite3.Row
                conn.execute("PRAGMA foreign_keys = ON")
                current_app.extensions["pkbs_memdb"] = conn
            return conn
        conn = sqlite3.connect(path, detect_types=sqlite3.PARSE_DECLTYPES)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")      # SQLite checks links only when asked
        return conn
    import pymysql  # live and test MySQL

    # mysql://user:password@host:port/name
    rest = url.split("://", 1)[1]
    creds, hostpart = rest.rsplit("@", 1)
    user, password = creds.split(":", 1)
    hostport, name = hostpart.split("/", 1)
    host, port = (hostport.split(":") + ["3306"])[:2]
    args = dict(host=host, port=int(port), user=user, password=password, database=name.split("?")[0],
                charset="utf8mb4", cursorclass=pymysql.cursors.DictCursor, autocommit=True, connect_timeout=10)
    ca = os.getenv("DB_SSL_CA")
    if ca:
        args["ssl"] = {"ca": ca}
    return pymysql.connect(**args)


# D107 speed: on MySQL each worker thread keeps its connection open between page loads. Opening a new
# encrypted connection to Aiven costs several trips across the internet on every page; reusing one costs none.
# A connection that sat idle for a minute is checked (ping) first; one that broke is opened again.
# Autocommit is on: every statement is saved by itself (the app never needed longer transactions), so each
# page sees the newest data and no COMMIT trip is needed.
_POOL = threading.local()
IDLE_CHECK_SECONDS = 60
_GONE = (0, 2006, 2013, 2055)                    # MySQL "server has gone away" / "lost connection" codes


def _checkout():
    url = current_app.config["DB_URL"]
    c = getattr(_POOL, "c", None)
    if c is not None and getattr(_POOL, "url", None) == url:
        if time.time() - getattr(_POOL, "used", 0) > IDLE_CHECK_SECONDS:
            try:
                c.ping(reconnect=True)
            except Exception:                        # noqa: BLE001  open a fresh one below
                c = None
        if c is not None:
            _POOL.used = time.time()
            return c
    c = _connect()
    _POOL.c, _POOL.url, _POOL.used = c, url, time.time()
    return c


def _drop_pooled():
    c = getattr(_POOL, "c", None)
    _POOL.c = None
    if c is not None:
        try:
            c.close()
        except Exception:                            # noqa: BLE001
            pass


def conn():
    if "pkbs_db" not in g:
        g.pkbs_db = _checkout() if _is_mysql() else _connect()
    return g.pkbs_db


def release(exc=None):
    """End of a page: MySQL keeps its connection for the next page (dropped after an error); SQLite closes."""
    c = g.pop("pkbs_db", None)
    if c is None:
        return
    if _is_mysql():
        if exc is not None:
            _drop_pooled()
        return
    if not current_app.config["DB_URL"].startswith("sqlite:///:memory:") and current_app.config["DB_URL"] != "sqlite://":
        c.close()


def close(_exc=None):
    """Really close the connection (scripts use this to start again after a dropped connection)."""
    c = g.pop("pkbs_db", None)
    if _is_mysql():
        _drop_pooled()
        return
    if c is not None and not current_app.config["DB_URL"].startswith("sqlite:///:memory:") \
            and current_app.config["DB_URL"] != "sqlite://":
        c.close()


def _run(q, params):
    """Run one statement; if a kept MySQL connection turned out to be dead, open a new one and try once more."""
    try:
        cur = conn().cursor()
        cur.execute(_sql(q), tuple(params))
        return cur
    except Exception as e:                           # noqa: BLE001
        code = e.args[0] if getattr(e, "args", None) and isinstance(e.args[0], int) else None
        if not _is_mysql() or code not in _GONE:
            raise
        g.pop("pkbs_db", None)
        _drop_pooled()
        cur = conn().cursor()
        cur.execute(_sql(q), tuple(params))
        return cur


def _sql(q: str) -> str:
    """? -> %s for MySQL. A % written in the SQL itself (LIKE 'photo_%') is doubled first, because PyMySQL fills
    the values in with Python's % formatting and a lone % there breaks the page (D108 fix)."""
    return q.replace("%", "%%").replace("?", "%s") if _is_mysql() else q


def _row(r):
    return dict(r) if r is not None else None


def query(q, params=(), one=False):
    cur = _run(q, params)
    if one:
        return _row(cur.fetchone())
    return [_row(r) for r in cur.fetchall()]


def scalar(q, params=()):
    r = query(q, params, one=True)
    return next(iter(r.values())) if r else None


def execute(q, params=()):
    cur = _run(q, params)
    if not _is_mysql():                              # MySQL saves by itself (autocommit, D107)
        conn().commit()
    return cur.lastrowid


def now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None, microsecond=0)


# ---------- schema ----------
# How the tables fit together (every arrow is a real foreign key, checked by the database):
#
#   pk_users.admin_id → pk_users   (every member is looked after by one Admin; cleared if that admin is deleted)
#   pk_users ─┬─ pk_profiles   (one profile per account; deleted with the account)
#             ├─ pk_photos     (up to 6 per member; deleted with the account)
#             ├─ pk_interests  (from → to; one per pair and direction; never to yourself)
#             ├─ pk_messages   (only between members who accepted; deleted with either account)
#             ├─ pk_shortlist, pk_blocks, pk_views   (member → member lists)
#             ├─ pk_reports    (kept for safety records; the member link is cleared if an account is deleted)
#             └─ pk_audit      (admin actions; kept, member link cleared on delete)
#
#   pk_login_events (where each join / login came from: city, state, country; deleted with the account)
#   pk_users.returned_from → pk_departed.id   (someone who left and joined again; checked in code, see auth.join)
#   pk_departed     (private history of members who left: no name, photos or messages; email only as a hash)
#   pk_site_switch  (exactly one row; live = FALSE shows Coming Soon, TRUE opens the site)
#
# {ID} is the auto-numbered key, {REF} the matching type for links to it, {BLOB} the photo bytes.
# Times are stored in UTC. CHECK rules stop impossible values (unknown status, interest to yourself ...).
SCHEMA = """
CREATE TABLE IF NOT EXISTS pk_users (
  id {ID},
  email VARCHAR(255) NOT NULL UNIQUE,
  password_hash VARCHAR(255) NOT NULL,
  role SMALLINT NOT NULL DEFAULT 1 CHECK (role IN (1, 2, 3)),
  email_verified SMALLINT NOT NULL DEFAULT 0 CHECK (email_verified IN (0, 1)),
  is_active SMALLINT NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
  session_version INTEGER NOT NULL DEFAULT 1,
  plan VARCHAR(20) NOT NULL DEFAULT 'free' CHECK (plan IN ('free', 'premium')),
  plan_until DATETIME NULL,
  stripe_customer VARCHAR(64) NULL,
  created_at DATETIME NOT NULL,
  last_login_at DATETIME NULL,
  admin_id {REF} NULL,
  can_geo SMALLINT NOT NULL DEFAULT 0 CHECK (can_geo IN (0, 1)),
  returned_from {REF} NULL,
  family_hash VARCHAR(255) NULL,
  daily_email SMALLINT NOT NULL DEFAULT 1 CHECK (daily_email IN (0, 1)),
  boost_until DATETIME NULL,
  FOREIGN KEY (admin_id) REFERENCES pk_users(id) ON DELETE SET NULL
);
CREATE TABLE IF NOT EXISTS pk_profiles (
  user_id {REF} NOT NULL PRIMARY KEY,
  status VARCHAR(12) NOT NULL DEFAULT 'draft' CHECK (status IN ('draft', 'pending', 'approved', 'rejected')),
  reject_reason VARCHAR(300) NULL,
  hidden SMALLINT NOT NULL DEFAULT 0 CHECK (hidden IN (0, 1)),
  created_for VARCHAR(20) NULL,
  first_name VARCHAR(50) NULL,
  last_name VARCHAR(50) NULL,
  gender VARCHAR(10) NOT NULL CHECK (gender IN ('Woman', 'Man')),
  looking_for VARCHAR(10) NOT NULL CHECK (looking_for IN ('Woman', 'Man')),
  birth_date DATE NOT NULL,
  height_cm SMALLINT NULL CHECK (height_cm IS NULL OR height_cm BETWEEN 120 AND 230),
  marital_status VARCHAR(20) NULL,
  has_children VARCHAR(30) NULL,
  mother_tongue VARCHAR(30) NULL,
  religion VARCHAR(30) NULL,
  community VARCHAR(80) NULL,
  community_no_bar SMALLINT NOT NULL DEFAULT 0,
  city VARCHAR(80) NULL,
  state VARCHAR(30) NULL,
  country VARCHAR(40) NOT NULL DEFAULT 'United States',
  residency VARCHAR(30) NULL,
  grew_up_in VARCHAR(40) NULL,
  education VARCHAR(40) NULL,
  education_field VARCHAR(80) NULL,
  profession VARCHAR(80) NULL,
  employer VARCHAR(80) NULL,
  income VARCHAR(30) NULL,
  diet VARCHAR(20) NULL,
  smoke VARCHAR(12) NULL,
  drink VARCHAR(12) NULL,
  family_type VARCHAR(20) NULL,
  family_values VARCHAR(20) NULL,
  father_occupation VARCHAR(80) NULL,
  mother_occupation VARCHAR(80) NULL,
  siblings VARCHAR(120) NULL,
  about TEXT NULL,
  star VARCHAR(30) NULL,
  rasi VARCHAR(30) NULL,
  manglik VARCHAR(12) NULL,
  birth_time VARCHAR(10) NULL,
  birth_place VARCHAR(80) NULL,
  phone VARCHAR(30) NULL,
  phone_verified SMALLINT NOT NULL DEFAULT 0,
  id_verified SMALLINT NOT NULL DEFAULT 0,
  photo_visibility VARCHAR(12) NOT NULL DEFAULT 'members' CHECK (photo_visibility IN ('members', 'accepted', 'hidden')),
  pref_age_min SMALLINT NULL,
  pref_age_max SMALLINT NULL,
  pref_height_min SMALLINT NULL,
  pref_height_max SMALLINT NULL,
  pref_marital VARCHAR(120) NULL,
  pref_religions VARCHAR(200) NULL,
  pref_tongues VARCHAR(300) NULL,
  pref_states VARCHAR(600) NULL,
  pref_education VARCHAR(40) NULL,
  pref_diet VARCHAR(20) NULL,
  sub_caste VARCHAR(80) NULL,
  gothram VARCHAR(60) NULL,
  physical_status VARCHAR(30) NULL,
  weight VARCHAR(20) NULL,
  body_type VARCHAR(20) NULL,
  blood_group VARCHAR(5) NULL,
  citizenship VARCHAR(40) NULL,
  native_state VARCHAR(40) NULL,
  native_place VARCHAR(80) NULL,
  zip_code VARCHAR(10) NULL,
  college VARCHAR(120) NULL,
  employed_in VARCHAR(40) NULL,
  work_city VARCHAR(80) NULL,
  family_status VARCHAR(30) NULL,
  family_location VARCHAR(80) NULL,
  family_country VARCHAR(40) NULL,
  family_state VARCHAR(60) NULL,
  family_city VARCHAR(80) NULL,
  father_caste VARCHAR(80) NULL,
  mother_caste VARCHAR(80) NULL,
  brothers_detail VARCHAR(200) NULL,
  sisters_detail VARCHAR(200) NULL,
  brothers VARCHAR(3) NULL,
  brothers_married VARCHAR(3) NULL,
  sisters VARCHAR(3) NULL,
  sisters_married VARCHAR(3) NULL,
  about_family VARCHAR(1000) NULL,
  hobbies VARCHAR(600) NULL,
  languages_known VARCHAR(300) NULL,
  horoscope_match VARCHAR(20) NULL,
  contact_person VARCHAR(60) NULL,
  contact_relation VARCHAR(20) NULL,
  alt_phone VARCHAR(30) NULL,
  call_time VARCHAR(40) NULL,
  pref_community VARCHAR(200) NULL,
  pref_residency VARCHAR(200) NULL,
  pref_profession VARCHAR(200) NULL,
  pref_income VARCHAR(30) NULL,
  pref_smoke VARCHAR(20) NULL,
  pref_drink VARCHAR(20) NULL,
  pref_manglik VARCHAR(20) NULL,
  pref_physical VARCHAR(20) NULL,
  pref_about VARCHAR(1000) NULL,
  visited_at DATETIME NULL,
  visited_by {REF} NULL,
  photo_verified_at DATETIME NULL,
  photo_verified_by {REF} NULL,
  updated_at DATETIME NULL,
  approved_at DATETIME NULL,
  FOREIGN KEY (user_id) REFERENCES pk_users(id) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS pk_photos (
  id {ID},
  user_id {REF} NOT NULL,
  data {BLOB} NOT NULL,
  thumb {BLOB} NOT NULL,
  status VARCHAR(12) NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'approved', 'rejected')),
  is_main SMALLINT NOT NULL DEFAULT 0 CHECK (is_main IN (0, 1)),
  created_at DATETIME NOT NULL,
  FOREIGN KEY (user_id) REFERENCES pk_users(id) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS pk_interests (
  id {ID},
  from_id {REF} NOT NULL,
  to_id {REF} NOT NULL,
  status VARCHAR(10) NOT NULL DEFAULT 'sent' CHECK (status IN ('sent', 'accepted', 'declined')),
  note VARCHAR(300) NULL,
  created_at DATETIME NOT NULL,
  answered_at DATETIME NULL,
  UNIQUE (from_id, to_id),
  CHECK (from_id <> to_id),
  FOREIGN KEY (from_id) REFERENCES pk_users(id) ON DELETE CASCADE,
  FOREIGN KEY (to_id) REFERENCES pk_users(id) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS pk_messages (
  id {ID},
  from_id {REF} NOT NULL,
  to_id {REF} NOT NULL,
  body VARCHAR(2000) NOT NULL,
  created_at DATETIME NOT NULL,
  read_at DATETIME NULL,
  CHECK (from_id <> to_id),
  FOREIGN KEY (from_id) REFERENCES pk_users(id) ON DELETE CASCADE,
  FOREIGN KEY (to_id) REFERENCES pk_users(id) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS pk_shortlist (
  user_id {REF} NOT NULL,
  target_id {REF} NOT NULL,
  created_at DATETIME NOT NULL,
  PRIMARY KEY (user_id, target_id),
  CHECK (user_id <> target_id),
  FOREIGN KEY (user_id) REFERENCES pk_users(id) ON DELETE CASCADE,
  FOREIGN KEY (target_id) REFERENCES pk_users(id) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS pk_blocks (
  user_id {REF} NOT NULL,
  target_id {REF} NOT NULL,
  created_at DATETIME NOT NULL,
  PRIMARY KEY (user_id, target_id),
  CHECK (user_id <> target_id),
  FOREIGN KEY (user_id) REFERENCES pk_users(id) ON DELETE CASCADE,
  FOREIGN KEY (target_id) REFERENCES pk_users(id) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS pk_views (
  viewer_id {REF} NOT NULL,
  viewed_id {REF} NOT NULL,
  viewed_at DATETIME NOT NULL,
  PRIMARY KEY (viewer_id, viewed_id),
  FOREIGN KEY (viewer_id) REFERENCES pk_users(id) ON DELETE CASCADE,
  FOREIGN KEY (viewed_id) REFERENCES pk_users(id) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS pk_reports (
  id {ID},
  reporter_id {REF} NULL,
  target_id {REF} NULL,
  reason VARCHAR(40) NOT NULL,
  details VARCHAR(1000) NULL,
  status VARCHAR(12) NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'action', 'dismissed')),
  created_at DATETIME NOT NULL,
  handled_by {REF} NULL,
  handled_at DATETIME NULL,
  FOREIGN KEY (reporter_id) REFERENCES pk_users(id) ON DELETE SET NULL,
  FOREIGN KEY (target_id) REFERENCES pk_users(id) ON DELETE SET NULL,
  FOREIGN KEY (handled_by) REFERENCES pk_users(id) ON DELETE SET NULL
);
CREATE TABLE IF NOT EXISTS pk_audit (
  id {ID},
  actor_id {REF} NULL,
  target_id {REF} NULL,
  action VARCHAR(50) NOT NULL,
  details VARCHAR(500) NULL,
  created_at DATETIME NOT NULL,
  FOREIGN KEY (actor_id) REFERENCES pk_users(id) ON DELETE SET NULL,
  FOREIGN KEY (target_id) REFERENCES pk_users(id) ON DELETE SET NULL
);
CREATE TABLE IF NOT EXISTS pk_login_events (
  id {ID},
  user_id {REF} NOT NULL,
  event_type VARCHAR(10) NOT NULL CHECK (event_type IN ('login', 'signup')),
  ip_hash VARCHAR(64) NULL,
  country VARCHAR(60) NULL,
  country_code VARCHAR(2) NULL,
  region VARCHAR(80) NULL,
  city VARCHAR(80) NULL,
  latitude DECIMAL(7, 2) NULL,
  longitude DECIMAL(7, 2) NULL,
  created_at DATETIME NOT NULL,
  FOREIGN KEY (user_id) REFERENCES pk_users(id) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS pk_departed (
  id {ID},
  email_hash VARCHAR(64) NOT NULL,
  former_ref VARCHAR(12) NULL,
  joined_at DATETIME NULL,
  left_at DATETIME NOT NULL,
  how VARCHAR(12) NOT NULL DEFAULT 'self' CHECK (how IN ('self', 'removed')),
  reason VARCHAR(40) NULL,
  note VARCHAR(300) NULL,
  gender VARCHAR(10) NULL,
  birth_year SMALLINT NULL,
  state VARCHAR(30) NULL,
  city VARCHAR(80) NULL,
  community VARCHAR(80) NULL,
  plan VARCHAR(20) NULL,
  was_suspended SMALLINT NOT NULL DEFAULT 0 CHECK (was_suspended IN (0, 1)),
  former_admin_id {REF} NULL,
  FOREIGN KEY (former_admin_id) REFERENCES pk_users(id) ON DELETE SET NULL
);
CREATE TABLE IF NOT EXISTS pk_calls (
  id {ID},
  caller_id {REF} NULL,
  member_id {REF} NOT NULL,
  room VARCHAR(64) NOT NULL UNIQUE,
  kind VARCHAR(10) NOT NULL DEFAULT 'video' CHECK (kind IN ('video', 'voice')),
  created_at DATETIME NOT NULL,
  ended_at DATETIME NULL,
  FOREIGN KEY (caller_id) REFERENCES pk_users(id) ON DELETE SET NULL,
  FOREIGN KEY (member_id) REFERENCES pk_users(id) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS pk_member_log (
  id {ID},
  member_id {REF} NOT NULL,
  author_id {REF} NULL,
  kind VARCHAR(12) NOT NULL DEFAULT 'note' CHECK (kind IN ('note', 'visit', 'call', 'concern', 'escalate')),
  body VARCHAR(4000) NOT NULL,
  created_at DATETIME NOT NULL,
  resolved_at DATETIME NULL,
  resolved_by {REF} NULL,
  FOREIGN KEY (member_id) REFERENCES pk_users(id) ON DELETE CASCADE,
  FOREIGN KEY (author_id) REFERENCES pk_users(id) ON DELETE SET NULL,
  FOREIGN KEY (resolved_by) REFERENCES pk_users(id) ON DELETE SET NULL
);
CREATE TABLE IF NOT EXISTS pk_references (
  id {ID},
  member_id {REF} NOT NULL,
  name VARCHAR(80) NOT NULL,
  relation VARCHAR(40) NULL,
  phone VARCHAR(30) NULL,
  city VARCHAR(80) NULL,
  status VARCHAR(12) NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'confirmed', 'not_reached')),
  checked_by {REF} NULL,
  checked_at DATETIME NULL,
  created_at DATETIME NOT NULL,
  FOREIGN KEY (member_id) REFERENCES pk_users(id) ON DELETE CASCADE,
  FOREIGN KEY (checked_by) REFERENCES pk_users(id) ON DELETE SET NULL
);
CREATE TABLE IF NOT EXISTS pk_meetings (
  id {ID},
  a_id {REF} NOT NULL,
  b_id {REF} NOT NULL,
  arranged_by {REF} NULL,
  meet_at DATETIME NOT NULL,
  place VARCHAR(200) NOT NULL,
  status VARCHAR(10) NOT NULL DEFAULT 'planned' CHECK (status IN ('planned', 'done', 'cancelled')),
  note VARCHAR(500) NULL,
  created_at DATETIME NOT NULL,
  CHECK (a_id <> b_id),
  FOREIGN KEY (a_id) REFERENCES pk_users(id) ON DELETE CASCADE,
  FOREIGN KEY (b_id) REFERENCES pk_users(id) ON DELETE CASCADE,
  FOREIGN KEY (arranged_by) REFERENCES pk_users(id) ON DELETE SET NULL
);
CREATE TABLE IF NOT EXISTS pk_vendors (
  id {ID},
  kind VARCHAR(20) NOT NULL,                       -- D115: kinds listed in choices.VENDOR_KINDS
  name VARCHAR(120) NOT NULL,
  city VARCHAR(80) NULL,
  state VARCHAR(30) NULL,
  phone VARCHAR(30) NULL,
  website VARCHAR(200) NULL,
  note VARCHAR(300) NULL,
  added_by {REF} NULL,
  created_at DATETIME NOT NULL,
  status VARCHAR(10) NOT NULL DEFAULT 'approved' CHECK (status IN ('pending', 'approved', 'rejected')),
  contact_name VARCHAR(80) NULL,
  email VARCHAR(255) NULL,
  about VARCHAR(1000) NULL,
  price_range VARCHAR(40) NULL,
  verified_at DATETIME NULL,
  verified_by {REF} NULL,
  featured_until DATE NULL,
  FOREIGN KEY (added_by) REFERENCES pk_users(id) ON DELETE SET NULL,
  FOREIGN KEY (verified_by) REFERENCES pk_users(id) ON DELETE SET NULL
);
CREATE TABLE IF NOT EXISTS pk_vendor_reviews (
  vendor_id {REF} NOT NULL,
  user_id {REF} NOT NULL,
  rating SMALLINT NOT NULL CHECK (rating BETWEEN 1 AND 5),
  review VARCHAR(1000) NULL,
  created_at DATETIME NOT NULL,
  PRIMARY KEY (vendor_id, user_id),
  FOREIGN KEY (vendor_id) REFERENCES pk_vendors(id) ON DELETE CASCADE,
  FOREIGN KEY (user_id) REFERENCES pk_users(id) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS pk_events (
  id {ID},
  title VARCHAR(120) NOT NULL,
  state VARCHAR(30) NOT NULL,
  city VARCHAR(80) NULL,
  place VARCHAR(200) NULL,
  starts_at DATETIME NOT NULL,
  note VARCHAR(500) NULL,
  created_by {REF} NULL,
  created_at DATETIME NOT NULL,
  FOREIGN KEY (created_by) REFERENCES pk_users(id) ON DELETE SET NULL
);
CREATE TABLE IF NOT EXISTS pk_event_rsvps (
  event_id {REF} NOT NULL,
  user_id {REF} NOT NULL,
  people SMALLINT NOT NULL DEFAULT 1 CHECK (people BETWEEN 1 AND 10),
  created_at DATETIME NOT NULL,
  PRIMARY KEY (event_id, user_id),
  FOREIGN KEY (event_id) REFERENCES pk_events(id) ON DELETE CASCADE,
  FOREIGN KEY (user_id) REFERENCES pk_users(id) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS pk_visit_slots (
  id {ID},
  admin_id {REF} NOT NULL,
  starts_at DATETIME NOT NULL,
  minutes SMALLINT NOT NULL DEFAULT 90 CHECK (minutes BETWEEN 15 AND 480),
  status VARCHAR(10) NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'booked', 'done', 'cancelled')),
  member_id {REF} NULL,
  booked_at DATETIME NULL,
  note VARCHAR(300) NULL,
  created_at DATETIME NOT NULL,
  UNIQUE (admin_id, starts_at),
  FOREIGN KEY (admin_id) REFERENCES pk_users(id) ON DELETE CASCADE,
  FOREIGN KEY (member_id) REFERENCES pk_users(id) ON DELETE SET NULL
);
CREATE TABLE IF NOT EXISTS pk_stories (
  id {ID},
  a_id {REF} NULL,
  b_id {REF} NULL,
  a_name VARCHAR(50) NOT NULL,
  b_name VARCHAR(50) NOT NULL,
  city VARCHAR(80) NULL,
  state VARCHAR(30) NULL,
  wedding_date DATE NULL,
  story VARCHAR(2000) NOT NULL,
  b_agreed SMALLINT NOT NULL DEFAULT 0 CHECK (b_agreed IN (0, 1)),
  status VARCHAR(16) NOT NULL DEFAULT 'waiting_partner'
    CHECK (status IN ('waiting_partner', 'pending', 'approved', 'rejected')),
  approved_by {REF} NULL,
  approved_at DATETIME NULL,
  created_at DATETIME NOT NULL,
  FOREIGN KEY (a_id) REFERENCES pk_users(id) ON DELETE SET NULL,
  FOREIGN KEY (b_id) REFERENCES pk_users(id) ON DELETE SET NULL,
  FOREIGN KEY (approved_by) REFERENCES pk_users(id) ON DELETE SET NULL
);
CREATE TABLE IF NOT EXISTS pk_planners (
  id {ID},
  email VARCHAR(255) NOT NULL UNIQUE,
  password_hash VARCHAR(255) NOT NULL,
  name VARCHAR(80) NOT NULL,
  phone VARCHAR(30) NULL,
  is_active SMALLINT NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
  session_version INTEGER NOT NULL DEFAULT 1,
  created_at DATETIME NOT NULL,
  last_login_at DATETIME NULL
);
CREATE TABLE IF NOT EXISTS pk_wedding_plans (
  id {ID},
  planner_id {REF} NULL UNIQUE,
  user_id {REF} NULL UNIQUE,
  wedding_date DATE NULL,
  city VARCHAR(80) NULL,
  state VARCHAR(30) NULL,
  guests INTEGER NULL,
  budget INTEGER NULL,
  notes VARCHAR(1000) NULL,
  created_at DATETIME NOT NULL,
  updated_at DATETIME NULL,
  FOREIGN KEY (planner_id) REFERENCES pk_planners(id) ON DELETE CASCADE,
  FOREIGN KEY (user_id) REFERENCES pk_users(id) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS pk_plan_items (
  id {ID},
  plan_id {REF} NOT NULL,
  kind VARCHAR(20) NOT NULL,
  status VARCHAR(10) NOT NULL DEFAULT 'need' CHECK (status IN ('need', 'asked', 'booked', 'done')),
  vendor_id {REF} NULL,
  outside_name VARCHAR(120) NULL,
  amount INTEGER NULL,
  note VARCHAR(300) NULL,
  created_at DATETIME NOT NULL,
  FOREIGN KEY (plan_id) REFERENCES pk_wedding_plans(id) ON DELETE CASCADE,
  FOREIGN KEY (vendor_id) REFERENCES pk_vendors(id) ON DELETE SET NULL
);
CREATE TABLE IF NOT EXISTS pk_vendor_leads (
  id {ID},
  vendor_id {REF} NULL,
  name VARCHAR(80) NOT NULL,
  email VARCHAR(255) NULL,
  phone VARCHAR(30) NULL,
  wedding_date DATE NULL,
  city VARCHAR(80) NULL,
  state VARCHAR(30) NULL,
  guests INTEGER NULL,
  message VARCHAR(1000) NULL,
  user_id {REF} NULL,
  planner_id {REF} NULL,
  status VARCHAR(12) NOT NULL DEFAULT 'new' CHECK (status IN ('new', 'contacted', 'booked', 'lost')),
  amount INTEGER NULL,
  commission INTEGER NULL,
  handled_by {REF} NULL,
  created_at DATETIME NOT NULL,
  updated_at DATETIME NULL,
  FOREIGN KEY (vendor_id) REFERENCES pk_vendors(id) ON DELETE SET NULL,
  FOREIGN KEY (user_id) REFERENCES pk_users(id) ON DELETE SET NULL,
  FOREIGN KEY (planner_id) REFERENCES pk_planners(id) ON DELETE SET NULL,
  FOREIGN KEY (handled_by) REFERENCES pk_users(id) ON DELETE SET NULL
);
CREATE TABLE IF NOT EXISTS pk_settings (
  name VARCHAR(60) NOT NULL PRIMARY KEY,
  value VARCHAR(2000) NULL,
  updated_by {REF} NULL,
  updated_at DATETIME NULL
);
CREATE TABLE IF NOT EXISTS pk_portal_access (
  user_id {REF} NOT NULL,
  portal VARCHAR(20) NOT NULL,
  granted_by {REF} NULL,
  created_at DATETIME NOT NULL,
  PRIMARY KEY (user_id, portal),
  FOREIGN KEY (user_id) REFERENCES pk_users(id) ON DELETE CASCADE,
  FOREIGN KEY (granted_by) REFERENCES pk_users(id) ON DELETE SET NULL
);
CREATE TABLE IF NOT EXISTS pk_ledger (
  id {ID},
  entry_date DATE NOT NULL,
  direction VARCHAR(3) NOT NULL CHECK (direction IN ('in', 'out')),
  category VARCHAR(30) NOT NULL,
  amount_cents INTEGER NOT NULL CHECK (amount_cents >= 0),
  description VARCHAR(300) NULL,
  source VARCHAR(10) NOT NULL DEFAULT 'manual' CHECK (source IN ('stripe', 'manual')),
  ref VARCHAR(120) NULL,
  user_id {REF} NULL,
  vendor_id {REF} NULL,
  lead_id {REF} NULL,
  in_bank SMALLINT NOT NULL DEFAULT 0 CHECK (in_bank IN (0, 1)),
  added_by {REF} NULL,
  created_at DATETIME NOT NULL,
  FOREIGN KEY (user_id) REFERENCES pk_users(id) ON DELETE SET NULL,
  FOREIGN KEY (vendor_id) REFERENCES pk_vendors(id) ON DELETE SET NULL,
  FOREIGN KEY (lead_id) REFERENCES pk_vendor_leads(id) ON DELETE SET NULL,
  FOREIGN KEY (added_by) REFERENCES pk_users(id) ON DELETE SET NULL
);
CREATE TABLE IF NOT EXISTS pk_wedding_services (
  id {ID},
  story_id {REF} NOT NULL,
  kind VARCHAR(20) NOT NULL,
  source VARCHAR(10) NOT NULL CHECK (source IN ('pkbs', 'outside')),
  vendor_id {REF} NULL,
  outside_name VARCHAR(120) NULL,
  booked_by {REF} NULL,
  amount INTEGER NULL,
  note VARCHAR(300) NULL,
  added_by {REF} NULL,
  created_at DATETIME NOT NULL,
  FOREIGN KEY (story_id) REFERENCES pk_stories(id) ON DELETE CASCADE,
  FOREIGN KEY (vendor_id) REFERENCES pk_vendors(id) ON DELETE SET NULL,
  FOREIGN KEY (booked_by) REFERENCES pk_users(id) ON DELETE SET NULL,
  FOREIGN KEY (added_by) REFERENCES pk_users(id) ON DELETE SET NULL
);
CREATE TABLE IF NOT EXISTS pk_videos (
  id {ID},
  user_id {REF} NOT NULL UNIQUE,
  data {BLOB} NOT NULL,
  mime VARCHAR(20) NOT NULL,
  seconds SMALLINT NULL,
  status VARCHAR(10) NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'approved', 'rejected')),
  checked_by {REF} NULL,
  created_at DATETIME NOT NULL,
  FOREIGN KEY (user_id) REFERENCES pk_users(id) ON DELETE CASCADE,
  FOREIGN KEY (checked_by) REFERENCES pk_users(id) ON DELETE SET NULL
);
CREATE TABLE IF NOT EXISTS pk_selfies (
  id {ID},
  user_id {REF} NOT NULL UNIQUE,
  data {BLOB} NOT NULL,
  created_at DATETIME NOT NULL,
  FOREIGN KEY (user_id) REFERENCES pk_users(id) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS pk_notifications (
  id {ID},
  user_id {REF} NOT NULL,
  text VARCHAR(200) NOT NULL,
  link VARCHAR(200) NULL,
  read_at DATETIME NULL,
  created_at DATETIME NOT NULL,
  FOREIGN KEY (user_id) REFERENCES pk_users(id) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS pk_daily_picks (
  user_id {REF} NOT NULL,
  day DATE NOT NULL,
  target_id {REF} NOT NULL,
  score SMALLINT NULL,
  PRIMARY KEY (user_id, day, target_id),
  FOREIGN KEY (user_id) REFERENCES pk_users(id) ON DELETE CASCADE,
  FOREIGN KEY (target_id) REFERENCES pk_users(id) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS pk_saved_searches (
  id {ID},
  user_id {REF} NOT NULL,
  name VARCHAR(60) NOT NULL,
  query VARCHAR(500) NOT NULL,
  email_new SMALLINT NOT NULL DEFAULT 1 CHECK (email_new IN (0, 1)),
  last_sent_at DATETIME NULL,
  created_at DATETIME NOT NULL,
  FOREIGN KEY (user_id) REFERENCES pk_users(id) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS pk_checks (
  id {ID},
  member_id {REF} NOT NULL,
  item VARCHAR(20) NOT NULL,
  note VARCHAR(300) NULL,
  checked_by {REF} NULL,
  checked_at DATETIME NOT NULL,
  UNIQUE (member_id, item),
  FOREIGN KEY (member_id) REFERENCES pk_users(id) ON DELETE CASCADE,
  FOREIGN KEY (checked_by) REFERENCES pk_users(id) ON DELETE SET NULL
);
CREATE TABLE IF NOT EXISTS pk_requests (
  id {ID},
  member_id {REF} NULL,
  kind VARCHAR(20) NOT NULL,
  amount INTEGER NULL,
  note VARCHAR(1000) NULL,
  asked_by {REF} NULL,
  asked_at DATETIME NOT NULL,
  status VARCHAR(10) NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'approved', 'declined')),
  decided_by {REF} NULL,
  decided_at DATETIME NULL,
  decided_amount INTEGER NULL,
  reply VARCHAR(500) NULL,
  FOREIGN KEY (member_id) REFERENCES pk_users(id) ON DELETE CASCADE,
  FOREIGN KEY (asked_by) REFERENCES pk_users(id) ON DELETE SET NULL,
  FOREIGN KEY (decided_by) REFERENCES pk_users(id) ON DELETE SET NULL
);
CREATE TABLE IF NOT EXISTS pk_visit_checkins (
  id {ID},
  member_id {REF} NOT NULL,
  staff_id {REF} NULL,
  arrived_at DATETIME NOT NULL,
  lat DECIMAL(9,6) NULL,
  lng DECIMAL(9,6) NULL,
  accuracy_m INTEGER NULL,
  done_at DATETIME NULL,
  FOREIGN KEY (member_id) REFERENCES pk_users(id) ON DELETE CASCADE,
  FOREIGN KEY (staff_id) REFERENCES pk_users(id) ON DELETE SET NULL
);
CREATE TABLE IF NOT EXISTS pk_talks (
  user_id {REF} NOT NULL,
  other_id {REF} NOT NULL,
  topic VARCHAR(20) NOT NULL,
  created_at DATETIME NOT NULL,
  PRIMARY KEY (user_id, other_id, topic),
  FOREIGN KEY (user_id) REFERENCES pk_users(id) ON DELETE CASCADE,
  FOREIGN KEY (other_id) REFERENCES pk_users(id) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS pk_site_switch (
  id INTEGER NOT NULL PRIMARY KEY CHECK (id = 1),
  live BOOLEAN NOT NULL DEFAULT FALSE CHECK (live IN (0, 1))
);
"""
# Columns added after the first release. create_schema() adds any that an older database is missing,
# so a laptop or live database never has to be rebuilt by hand.
ADDED_COLUMNS = [("pk_users", "staff_since", "DATETIME NULL"),
                 ("pk_profiles", "father_country", "VARCHAR(40) NULL"), ("pk_profiles", "father_heritage", "VARCHAR(40) NULL"),
                 ("pk_profiles", "mother_country", "VARCHAR(40) NULL"), ("pk_profiles", "mother_heritage", "VARCHAR(40) NULL"),
                 ("pk_profiles", "pref_mixed", "VARCHAR(20) NULL"), ("pk_photos", "kind", "VARCHAR(10) NULL"),
                 ("pk_visit_slots", "reminded_at", "DATETIME NULL"),
                 ("pk_requests", "stage", "VARCHAR(10) NULL"), ("pk_requests", "stage_at", "DATETIME NULL"),
                 ("pk_users", "staff_level", "VARCHAR(10) NULL"), ("pk_users", "staff_area", "VARCHAR(40) NULL"),
                 ("pk_profiles", "cleared_at", "DATETIME NULL"), ("pk_users", "visit_fee", "INTEGER NULL"),
                 ("pk_users", "visit_paid_at", "DATETIME NULL"), ("pk_site_switch", "visit_fee", "INTEGER NULL"), ("pk_vendors", "commission_pct", "INTEGER NULL"), ("pk_requests", "proposed_level", "VARCHAR(10) NULL"), ("pk_requests", "proposed_area", "VARCHAR(30) NULL"),
                 ("pk_users", "family_hash", "VARCHAR(255) NULL"), ("pk_profiles", "visited_at", "DATETIME NULL"),
                 ("pk_profiles", "visited_by", "BIGINT NULL"),
                 ("pk_vendors", "status", "VARCHAR(10) NOT NULL DEFAULT 'approved'"),
                 ("pk_vendors", "contact_name", "VARCHAR(80) NULL"), ("pk_vendors", "email", "VARCHAR(255) NULL"),
                 ("pk_vendors", "about", "VARCHAR(1000) NULL"), ("pk_vendors", "price_range", "VARCHAR(40) NULL"),
                 ("pk_vendors", "verified_at", "DATETIME NULL"), ("pk_vendors", "verified_by", "BIGINT NULL"),
                 ("pk_vendors", "featured_until", "DATE NULL"),
                 ("pk_profiles", "photo_verified_at", "DATETIME NULL"), ("pk_profiles", "photo_verified_by", "BIGINT NULL"),
                 ("pk_users", "daily_email", "SMALLINT NOT NULL DEFAULT 1"),
                 ("pk_users", "boost_until", "DATETIME NULL"),
                 # D135 family suggestions, D137 no ghosting (reminder, matchmaker note, one "need more time")
                 ("pk_shortlist", "by_family", "SMALLINT NULL"), ("pk_interests", "reminded_at", "DATETIME NULL"),
                 ("pk_interests", "escalated_at", "DATETIME NULL"), ("pk_interests", "more_time", "SMALLINT NULL"),
                 # D139 lifestyle match
                 ("pk_profiles", "open_to_move", "VARCHAR(40) NULL"), ("pk_profiles", "want_children", "VARCHAR(20) NULL"),
                 ("pk_profiles", "after_marriage", "VARCHAR(30) NULL"), ("pk_profiles", "pets", "VARCHAR(20) NULL"),
                 # D140-D146 youth build: who runs the profile, prompts, privacy, meetup style, engaged
                 ("pk_profiles", "run_by", "VARCHAR(10) NULL"), ("pk_profiles", "prompts", "VARCHAR(1500) NULL"),
                 ("pk_profiles", "hide_same_work", "SMALLINT NULL"), ("pk_users", "incognito", "SMALLINT NULL"),
                 ("pk_events", "style", "VARCHAR(20) NULL"), ("pk_interests", "engaged_at", "DATETIME NULL"),
                 # D150 referrals: who invited this family, and when the inviter got the free Premium month
                 ("pk_profiles", "referred_by", "BIGINT NULL"), ("pk_profiles", "referral_rewarded_at", "DATETIME NULL")] + [("pk_profiles", c, t + " NULL") for c, t in [
    ("sub_caste", "VARCHAR(80)"),
    ("gothram", "VARCHAR(60)"),
    ("physical_status", "VARCHAR(30)"),
    ("weight", "VARCHAR(20)"),
    ("body_type", "VARCHAR(20)"),
    ("blood_group", "VARCHAR(5)"),
    ("citizenship", "VARCHAR(40)"),
    ("native_state", "VARCHAR(40)"),
    ("native_place", "VARCHAR(80)"),
    ("zip_code", "VARCHAR(10)"),
    ("college", "VARCHAR(120)"),
    ("employed_in", "VARCHAR(40)"),
    ("work_city", "VARCHAR(80)"),
    ("family_status", "VARCHAR(30)"),
    ("family_location", "VARCHAR(80)"),
    ("family_country", "VARCHAR(40)"),
    ("family_state", "VARCHAR(60)"),
    ("family_city", "VARCHAR(80)"),
    ("father_caste", "VARCHAR(80)"),
    ("mother_caste", "VARCHAR(80)"),
    ("brothers_detail", "VARCHAR(200)"),
    ("sisters_detail", "VARCHAR(200)"),
    ("brothers", "VARCHAR(3)"),
    ("brothers_married", "VARCHAR(3)"),
    ("sisters", "VARCHAR(3)"),
    ("sisters_married", "VARCHAR(3)"),
    ("about_family", "VARCHAR(1000)"),
    ("hobbies", "VARCHAR(600)"),
    ("languages_known", "VARCHAR(300)"),
    ("horoscope_match", "VARCHAR(20)"),
    ("contact_person", "VARCHAR(60)"),
    ("contact_relation", "VARCHAR(20)"),
    ("alt_phone", "VARCHAR(30)"),
    ("call_time", "VARCHAR(40)"),
    ("pref_community", "VARCHAR(200)"),
    ("pref_residency", "VARCHAR(200)"),
    ("pref_profession", "VARCHAR(200)"),
    ("pref_income", "VARCHAR(30)"),
    ("pref_smoke", "VARCHAR(20)"),
    ("pref_drink", "VARCHAR(20)"),
    ("pref_manglik", "VARCHAR(20)"),
    ("pref_physical", "VARCHAR(20)"),
    ("pref_about", "VARCHAR(1000)"),
]]

# Indexes for the searches and lists the site runs most often.
INDEXES = [
    "CREATE INDEX pk_idx_users_admin ON pk_users (admin_id, role)",
    "CREATE INDEX pk_idx_login_time ON pk_login_events (created_at)",
    "CREATE INDEX pk_idx_departed_email ON pk_departed (email_hash)",
    "CREATE INDEX pk_idx_departed_time ON pk_departed (left_at)",
    "CREATE INDEX pk_idx_login_user ON pk_login_events (user_id, created_at)",
    "CREATE INDEX pk_idx_prof_search ON pk_profiles (status, hidden, gender, birth_date)",
    "CREATE INDEX pk_idx_prof_place ON pk_profiles (state, religion, mother_tongue)",
    "CREATE INDEX pk_idx_photos_user ON pk_photos (user_id, status)",
    "CREATE INDEX pk_idx_int_to ON pk_interests (to_id, status)",
    "CREATE INDEX pk_idx_int_from ON pk_interests (from_id, created_at)",
    "CREATE INDEX pk_idx_msg_pair ON pk_messages (from_id, to_id, id)",
    "CREATE INDEX pk_idx_msg_unread ON pk_messages (to_id, read_at)",
    "CREATE INDEX pk_idx_views_viewed ON pk_views (viewed_id, viewed_at)",
    "CREATE INDEX pk_idx_reports_status ON pk_reports (status, created_at)",
    "CREATE INDEX pk_idx_audit_time ON pk_audit (created_at)",
    "CREATE INDEX pk_idx_calls_member ON pk_calls (member_id, ended_at, created_at)",
    "CREATE INDEX pk_idx_calls_caller ON pk_calls (caller_id, created_at)",
    "CREATE INDEX pk_idx_member_log ON pk_member_log (member_id, created_at)",
    "CREATE INDEX pk_idx_member_log_open ON pk_member_log (kind, resolved_at)",
    "CREATE INDEX pk_idx_refs_member ON pk_references (member_id)",
    "CREATE INDEX pk_idx_slots_member ON pk_visit_slots (member_id, status)",
    "CREATE INDEX pk_idx_stories_status ON pk_stories (status, approved_at)",
    "CREATE INDEX pk_idx_meet_a ON pk_meetings (a_id, meet_at)",
    "CREATE INDEX pk_idx_meet_b ON pk_meetings (b_id, meet_at)",
    "CREATE INDEX pk_idx_vendors_place ON pk_vendors (state, kind)",
    "CREATE INDEX pk_idx_vendors_status ON pk_vendors (status, state)",
    "CREATE INDEX pk_idx_events_time ON pk_events (state, starts_at)",
    "CREATE INDEX pk_idx_videos_status ON pk_videos (status, created_at)",
    "CREATE INDEX pk_idx_notes_user ON pk_notifications (user_id, read_at, id)",
    "CREATE INDEX pk_idx_picks_target ON pk_daily_picks (user_id, target_id)",
    "CREATE INDEX pk_idx_saved_user ON pk_saved_searches (user_id)",
    # D107 speed: staff posts, waiting requests, wedding counts and the 30-day charts
    "CREATE INDEX pk_idx_users_post ON pk_users (role, staff_level, staff_area)",
    "CREATE INDEX pk_idx_users_joined ON pk_users (created_at)",
    "CREATE INDEX pk_idx_users_seen ON pk_users (last_login_at)",
    "CREATE INDEX pk_idx_requests_open ON pk_requests (status, stage, asked_at)",
    "CREATE INDEX pk_idx_stories_place ON pk_stories (state, status)",
    # main photo of each card read from the index alone - the photo bytes are never touched
    "CREATE INDEX pk_idx_photos_main ON pk_photos (user_id, status, kind, is_main, id)",
    "CREATE INDEX pk_idx_wedsvc_story ON pk_wedding_services (story_id, kind)",
    "CREATE INDEX pk_idx_wedsvc_vendor ON pk_wedding_services (vendor_id)",
    "CREATE INDEX pk_idx_leads_status ON pk_vendor_leads (status, created_at)",
    "CREATE INDEX pk_idx_leads_vendor ON pk_vendor_leads (vendor_id, created_at)",
    "CREATE INDEX pk_idx_plan_items ON pk_plan_items (plan_id, kind)",
    "CREATE INDEX pk_idx_ledger_date ON pk_ledger (entry_date, direction)",
    "CREATE INDEX pk_idx_ledger_ref ON pk_ledger (ref)",
    # D163 speed review: the Finance staff table counted these row by row without an index (0.7 s locally)
    "CREATE INDEX pk_idx_prof_visited ON pk_profiles (visited_by, visited_at)",
    "CREATE INDEX pk_idx_requests_decided ON pk_requests (decided_by, decided_at)",
    "CREATE INDEX pk_idx_leads_handled ON pk_vendor_leads (handled_by, status)",
    "CREATE INDEX pk_idx_ledger_lead ON pk_ledger (lead_id)",
    "CREATE INDEX pk_idx_blocks_target ON pk_blocks (target_id, user_id)",
    "CREATE INDEX pk_idx_vreviews_vendor ON pk_vendor_reviews (vendor_id, rating)",
]


def create_schema():
    mysql = _is_mysql()
    ddl = SCHEMA.replace("{ID}", "BIGINT AUTO_INCREMENT PRIMARY KEY" if mysql else "INTEGER PRIMARY KEY AUTOINCREMENT")
    ddl = ddl.replace("{REF}", "BIGINT" if mysql else "INTEGER")
    ddl = ddl.replace("{BLOB}", "MEDIUMBLOB" if mysql else "BLOB")
    c = conn()
    cur = c.cursor()
    for stmt in [s.strip() for s in ddl.split(";") if s.strip()]:
        if mysql:
            stmt += " ENGINE=InnoDB DEFAULT CHARSET=utf8mb4"
        cur.execute(stmt)
    for table, col, sqltype in ADDED_COLUMNS:          # bring an older database up to date
        try:
            cur.execute(f"SELECT {col} FROM {table} WHERE 1 = 0")
        except Exception:
            if mysql:
                c.rollback()
            cur.execute(f"ALTER TABLE {table} ADD COLUMN {col} {sqltype}")
    for stmt in INDEXES:
        try:
            cur.execute(stmt)
        except Exception:
            pass  # already there
    if mysql:                                          # D115/D122: drop the old fixed lists of business kinds
        cur.execute("SELECT tc.TABLE_NAME AS t, tc.CONSTRAINT_NAME AS n FROM information_schema.TABLE_CONSTRAINTS tc "
                    "JOIN information_schema.CHECK_CONSTRAINTS cc ON cc.CONSTRAINT_SCHEMA = tc.CONSTRAINT_SCHEMA "
                    "AND cc.CONSTRAINT_NAME = tc.CONSTRAINT_NAME WHERE tc.TABLE_SCHEMA = DATABASE() "
                    "AND tc.TABLE_NAME IN ('pk_vendors', 'pk_wedding_services', 'pk_plan_items') "
                    "AND tc.CONSTRAINT_TYPE = 'CHECK' AND cc.CHECK_CLAUSE LIKE %s", ("%kind%",))
        for r in cur.fetchall():
            cur.execute(f"ALTER TABLE {r['t']} DROP CHECK `{r['n']}`")
    # The one switch row. A new database starts with live = FALSE (Coming Soon page).
    cur.execute("SELECT id FROM pk_site_switch WHERE id = 1")
    if not cur.fetchone():
        cur.execute("INSERT INTO pk_site_switch (id, live) VALUES (1, FALSE)")
    c.commit()
