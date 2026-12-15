"""Rules about members: who can see whom, search, suggested matches, profile completeness."""
from datetime import date, datetime

from app import db
from app.services import choices

PAGE_SIZE = 12

# A profile is shown to others only when approved, cleared (home visit + checks, D87), not hidden, and active.
VISIBLE = ("p.status = 'approved' AND p.cleared_at IS NOT NULL AND p.hidden = 0 AND u.is_active = 1 "
           "AND NOT EXISTS (SELECT 1 FROM pk_blocks b WHERE (b.user_id = ? AND b.target_id = p.user_id) "
           "OR (b.user_id = p.user_id AND b.target_id = ?))")


def to_date(v):
    if v is None or isinstance(v, date):
        return v.date() if isinstance(v, datetime) else v
    return date.fromisoformat(str(v)[:10])


def to_dt(v):
    if v is None or isinstance(v, datetime):
        return v
    return datetime.fromisoformat(str(v))


def age(p) -> int | None:
    b = to_date(p.get("birth_date")) if p else None
    if not b:
        return None
    t = date.today()
    return t.year - b.year - ((t.month, t.day) < (b.month, b.day))


def profile(uid):
    return db.query("SELECT p.*, u.email, u.is_active, u.plan, u.plan_until, u.boost_until, u.role, u.email_verified, "
                    "u.created_at AS joined_at, u.last_login_at, u.staff_level, u.staff_area FROM pk_profiles p JOIN pk_users u ON u.id = p.user_id "
                    "WHERE p.user_id = ?", (uid,), one=True)


def main_photo_ids(uids) -> dict:
    """D107: {uid: main approved photo id or None} for a whole page of cards in one query (remembered for the page)."""
    from app.services.org import _memo
    memo = _memo("photo")
    need = [u for u in {x for x in uids if x} if u not in memo]
    for k in range(0, len(need), 500):
        part = need[k:k + 500]
        for r in db.query("SELECT user_id, id FROM pk_photos WHERE user_id IN (" + ",".join("?" * len(part)) + ") "
                          "AND (kind IS NULL OR kind = 'self') AND status = 'approved' ORDER BY is_main DESC, id", tuple(part)):
            memo.setdefault(r["user_id"], r["id"])         # the first row per member is the main photo
        for u in part:
            memo.setdefault(u, None)
    return {u: memo.get(u) for u in uids if u}


def main_photo_id(uid, approved_only=True):
    if approved_only:
        return main_photo_ids([uid]).get(uid)
    q = "SELECT id FROM pk_photos WHERE user_id = ? AND (kind IS NULL OR kind = 'self')"
    return db.scalar(q + " ORDER BY is_main DESC, id LIMIT 1", (uid,))


# ---------- relationship between two members ----------
def interest_between(a, b):
    return db.query("SELECT * FROM pk_interests WHERE (from_id = ? AND to_id = ?) OR (from_id = ? AND to_id = ?) "
                    "ORDER BY id DESC LIMIT 1", (a, b, b, a), one=True)


def connected(a, b) -> bool:
    """True when one sent an interest and the other accepted it."""
    i = interest_between(a, b)
    return bool(i and i["status"] == "accepted")


def blocked_either(a, b) -> bool:
    return bool(db.query("SELECT 1 AS x FROM pk_blocks WHERE (user_id = ? AND target_id = ?) OR "
                         "(user_id = ? AND target_id = ?)", (a, b, b, a), one=True))


def can_view(viewer, target_profile) -> bool:
    if not target_profile:
        return False
    if viewer and (viewer["id"] == target_profile["user_id"] or viewer["role"] >= db.ROLE_ADMIN):
        return True
    if not viewer:
        return False
    return (target_profile["status"] == "approved" and target_profile.get("cleared_at") and not target_profile["hidden"]
            and target_profile["is_active"] and not blocked_either(viewer["id"], target_profile["user_id"]))


def can_see_photos(viewer, target_profile) -> bool:
    if viewer and (viewer["id"] == target_profile["user_id"] or viewer["role"] >= db.ROLE_ADMIN):
        return True
    vis = target_profile["photo_visibility"]
    if vis == "members":
        return bool(viewer)
    if vis == "accepted":
        return bool(viewer) and connected(viewer["id"], target_profile["user_id"])
    return False


def can_talk(viewer, other_profile) -> bool:
    """Contact details and chat open when both accepted AND at least one of the two is Premium.
    (Big sites ask both to pay; PKBS needs only one, so a free member can still answer a Premium one.)"""
    from app.services.security import is_premium
    if viewer["id"] == other_profile["user_id"] or viewer["role"] >= db.ROLE_ADMIN:
        return True
    if not connected(viewer["id"], other_profile["user_id"]):
        return False
    return is_premium(viewer) or is_premium(other_profile)


can_see_contact = can_talk


# ---------- completeness ----------
FIELDS_FOR_SCORE = ["first_name", "last_name", "birth_date", "height_cm", "marital_status", "mother_tongue",
                    "religion", "city", "state", "residency", "education", "profession", "income", "diet",
                    "family_type", "about", "pref_age_min", "pref_age_max"]
REQUIRED_TO_SUBMIT = ["first_name", "last_name", "gender", "birth_date", "height_cm", "marital_status",
                      "mother_tongue", "religion", "city", "state", "education", "profession", "about"]


def completeness(p, has_photo: bool) -> int:
    filled = sum(1 for f in FIELDS_FOR_SCORE if p.get(f))
    score = filled / len(FIELDS_FOR_SCORE) * 85 + (15 if has_photo else 0)
    return int(round(score))


def missing_required(p) -> list:
    return [f for f in REQUIRED_TO_SUBMIT if not p.get(f)]


# ---------- search ----------
def _age_bounds_to_dates(age_min, age_max):
    t = date.today()
    oldest = date(t.year - int(age_max) - 1, t.month, min(t.day, 28)) if age_max else None
    youngest = date(t.year - int(age_min), t.month, min(t.day, 28)) if age_min else None
    return oldest, youngest


def search(viewer, f: dict, page: int = 1):
    """Profiles the viewer may see, filtered. Returns (rows, total)."""
    me = viewer["id"]
    where = [VISIBLE, "p.user_id <> ?"]
    params = [me, me, me]
    mine = profile(me) or {}
    gender = f.get("gender") or mine.get("looking_for")
    if gender:
        where.append("p.gender = ?")
        params.append(gender)
    oldest, youngest = _age_bounds_to_dates(f.get("age_min"), f.get("age_max"))
    if oldest:
        where.append("p.birth_date > ?")
        params.append(oldest.isoformat())
    if youngest:
        where.append("p.birth_date <= ?")
        params.append(youngest.isoformat())
    for key, col in [("religion", "religion"), ("mother_tongue", "mother_tongue"), ("state", "state"),
                     ("marital_status", "marital_status"), ("diet", "diet"), ("residency", "residency")]:
        val = f.get(key)
        if val:
            where.append(f"p.{col} = ?")
            params.append(val)
    if f.get("community"):
        where.append("LOWER(p.community) LIKE ?")
        params.append("%" + f["community"].strip().lower()[:40] + "%")
    if f.get("height_min"):
        where.append("p.height_cm >= ?")
        params.append(int(f["height_min"]))
    if f.get("education_min") in choices.EDU_RANK:
        ok = [e for e in choices.EDUCATION if choices.EDU_RANK[e] >= choices.EDU_RANK[f["education_min"]]]
        where.append("p.education IN (" + ",".join("?" * len(ok)) + ")")
        params += ok
    if f.get("_since"):                          # saved-search email: only profiles approved after this time
        where.append("p.approved_at > ?")
        params.append(f["_since"])
    if f.get("with_photo"):
        where.append("EXISTS (SELECT 1 FROM pk_photos ph WHERE ph.user_id = p.user_id AND ph.status = 'approved' "
                     "AND (ph.kind IS NULL OR ph.kind = 'self'))")
    sql_where = " AND ".join(where)
    total = db.scalar(f"SELECT COUNT(*) AS n FROM pk_profiles p JOIN pk_users u ON u.id = p.user_id WHERE {sql_where}",
                      params) or 0
    order = "p.approved_at DESC" if f.get("sort") == "newest" else "u.last_login_at DESC"
    rows = db.query(f"SELECT p.*, u.plan, u.plan_until, u.boost_until, u.last_login_at FROM pk_profiles p "
                    f"JOIN pk_users u ON u.id = p.user_id WHERE {sql_where} "
                    f"ORDER BY CASE WHEN u.boost_until > ? THEN 0 WHEN u.plan = 'premium' THEN 1 ELSE 2 END, {order} "
                    f"LIMIT {PAGE_SIZE} OFFSET {(max(1, page) - 1) * PAGE_SIZE}", params + [db.now()])
    return rows, total


def _split(v):
    return [x for x in (v or "").split("|") if x]


def fits(prefs: dict, other: dict) -> bool:
    """Does `other` fit the partner preferences in `prefs`? Empty preferences accept anyone."""
    a = age(other)
    if prefs.get("pref_age_min") and a and a < prefs["pref_age_min"]:
        return False
    if prefs.get("pref_age_max") and a and a > prefs["pref_age_max"]:
        return False
    h = other.get("height_cm")
    if prefs.get("pref_height_min") and h and h < prefs["pref_height_min"]:
        return False
    if prefs.get("pref_height_max") and h and h > prefs["pref_height_max"]:
        return False
    for pref, col in [("pref_religions", "religion"), ("pref_tongues", "mother_tongue"),
                      ("pref_marital", "marital_status"), ("pref_states", "state")]:
        allowed = _split(prefs.get(pref))
        if allowed and other.get(col) not in allowed:
            return False
    if prefs.get("pref_education") in choices.EDU_RANK and other.get("education") in choices.EDU_RANK:
        if choices.EDU_RANK[other["education"]] < choices.EDU_RANK[prefs["pref_education"]]:
            return False
    if prefs.get("pref_diet") and prefs["pref_diet"] != "Any" and other.get("diet") \
            and prefs["pref_diet"] != other["diet"]:
        return False
    return True


def suggested(viewer, limit=12):
    """Members who fit my preferences AND whose preferences I fit (mutual matches), best match score first."""
    mine = profile(viewer["id"])
    if not mine or not mine.get("looking_for"):
        return []
    rows = db.query(f"SELECT p.*, u.last_login_at, u.plan, u.plan_until, u.boost_until FROM pk_profiles p JOIN pk_users u "
                    f"ON u.id = p.user_id WHERE {VISIBLE} AND p.user_id <> ? AND p.gender = ? "
                    f"AND NOT EXISTS (SELECT 1 FROM pk_interests i WHERE (i.from_id = ? AND i.to_id = p.user_id) "
                    f"OR (i.from_id = p.user_id AND i.to_id = ?)) "
                    f"ORDER BY u.last_login_at DESC LIMIT 300",
                    (viewer["id"], viewer["id"], viewer["id"], mine["looking_for"], viewer["id"], viewer["id"]))
    out = [r for r in rows if fits(mine, r) and fits(r, mine)]
    from app.services import scoring                       # smart match score, best first (D56)
    ranked = scoring.rank(mine, out, viewer["id"])
    ranked.sort(key=lambda r: 0 if is_spotlight(r) else 1)   # spotlight (D76) first, best score within each
    return ranked[:limit]


def is_spotlight(p) -> bool:
    """Profile boost (D76): the Super Admin put this profile in the spotlight until boost_until."""
    until = p.get("boost_until")
    if not until:
        return False
    if isinstance(until, str):
        until = datetime.fromisoformat(until)
    return until > datetime.now()


def card(p) -> dict:
    """Short facts for a profile card."""
    bits = [f"{age(p)} yrs" if age(p) else "", choices.height_label(p.get("height_cm")).split(" (")[0],
            p.get("religion") or "", p.get("mother_tongue") or ""]
    where = ", ".join(x for x in [p.get("city"), p.get("state")] if x)
    return {"id": p["user_id"], "name": display_name(p), "line1": " · ".join(b for b in bits if b),
            "line2": " · ".join(x for x in [p.get("profession"), where] if x),
            "premium": p.get("plan") == "premium", "visited": bool(p.get("visited_at")),
            "verified": bool(p.get("photo_verified_at")), "spotlight": is_spotlight(p),
            "real": bool(p.get("photo_verified_at") or p.get("visited_at") or p.get("cleared_at")),   # D136
            "score": p.get("score"), "reasons": p.get("reasons") or []}


def display_name(p) -> str:
    """First name and the first letter of the last name, until both sides accept."""
    last = (p.get("last_name") or "")[:1]
    return f"{p.get('first_name') or 'Member'} {last + '.' if last else ''}".strip()


def ref(uid) -> str:
    """A friendly profile number like PK10042 (not the internal id)."""
    return f"PK{10000 + int(uid)}"


# ---------- D86 / D87: verification checks and "cleared" ----------
# A matchmaker looks at each document in person (or on a video call) and ticks it. The document itself is never
# uploaded, copied or kept (D43): only the tick, who ticked it, when, and a short note without numbers.
CHECKS = [
    ("id", "Photo ID", "Driver's license, passport or green card. Name and age match the profile."),
    ("birth", "Date of birth", "Birth certificate or passport. Date of birth matches the profile."),
    ("visa", "Visa / immigration status", "Citizen, green card, H-1B, H-4, F-1... matches what the profile says."),
    ("job", "Job and employer", "Offer letter, work badge or company email. Company and job title match."),
    ("income", "Income", "Recent pay stub or W-2 is close to the income on the profile. (Optional)"),
    ("education", "Education", "Degree certificate or transcript matches the profile."),
    ("marital", "Marital status", "Divorce or other papers. Needed only when the profile says divorced or widowed."),
]
CHECK_NAMES = {k: name for k, name, _ in CHECKS}
REQUIRED = ("id", "birth", "visa", "job", "education")      # income is optional


def checks_of(uid: int) -> dict:
    """item -> row (note, checked_at, by_name) for one member."""
    rows = db.query("SELECT c.item, c.note, c.checked_at, p.first_name AS by_name FROM pk_checks c "
                    "LEFT JOIN pk_profiles p ON p.user_id = c.checked_by WHERE c.member_id = ?", (uid,))
    return {r["item"]: r for r in rows if r["item"] in CHECK_NAMES}


def checks_needed(uid: int) -> list:
    """Names of the required checks still missing (marital only for divorced / widowed / separated)."""
    need = list(REQUIRED)
    status = (db.scalar("SELECT marital_status FROM pk_profiles WHERE user_id = ?", (uid,)) or "").lower()
    if status and "never" not in status:
        need.append("marital")
    done = checks_of(uid)
    return [CHECK_NAMES[k] for k in need if k not in done]


def refresh_cleared(uid: int, may_close: bool = False, by=None) -> bool:
    """Open the member to the site once the home visit is done, every required check is ticked and (D120) the
    levels ticked in Site Management have signed off (default: the State Coordinator). `by` = the staff member who
    just finished; their own level counts as a yes. With may_close (a tick was taken back) a cleared member is closed
    again and a waiting sign-off is withdrawn. Returns True when the member is cleared."""
    from app.services import notify, org
    row = db.query("SELECT visited_at, cleared_at FROM pk_profiles WHERE user_id = ?", (uid,), one=True)
    if not row:
        return False
    ok = bool(row["visited_at"]) and not checks_needed(uid)
    if not ok:
        db.execute("DELETE FROM pk_requests WHERE member_id = ? AND kind = 'member_ok' AND status = 'pending'", (uid,))
        if row["cleared_at"] and may_close:
            db.execute("UPDATE pk_profiles SET cleared_at = NULL WHERE user_id = ?", (uid,))
        return bool(row["cleared_at"] and not may_close)
    if row["cleared_at"]:
        return True
    nxt = org.next_staff_stage("member", org.level_stage(by) if by else None)
    if nxt:                                                  # D120: someone above still signs off
        if not db.scalar("SELECT COUNT(*) FROM pk_requests WHERE member_id = ? AND kind = 'member_ok' AND status = 'pending'", (uid,)):
            db.execute("INSERT INTO pk_requests (member_id, kind, note, asked_by, asked_at, stage, stage_at) "
                       "VALUES (?, 'member_ok', ?, ?, ?, ?, ?)",
                       (uid, "Home visit and every check done - please look and approve this family.",
                        by["id"] if by else None, db.now(), nxt, db.now()))
            org.advance_requests()
            d = org._decider(nxt, org.family_state(uid))
            if d and d.get("id"):
                notify.add(d["id"], "A new family is ready for your approval.", "/admin/approvals")
        return False
    clear(uid)
    return True


def clear(uid: int) -> None:
    """Open the family to the site (all checks and sign-offs done)."""
    from app.services import notify
    db.execute("UPDATE pk_profiles SET cleared_at = ? WHERE user_id = ? AND cleared_at IS NULL", (db.now(), uid))
    notify.add(uid, "Your home visit and checks are complete. Your profile is now open to families on PKBS!", "/dashboard")
    from app.services import youth
    youth.reward_referral(uid)                       # D150: the family who invited them gets a free month


def awaiting_signoff(uid: int) -> str | None:
    """D120: the level a finished family is waiting for, or None."""
    from app.services import org
    st = db.scalar("SELECT stage FROM pk_requests WHERE member_id = ? AND kind = 'member_ok' AND status = 'pending'", (uid,))
    return org.STAGE_NAMES.get(st or "state") if st is not None or db.scalar(
        "SELECT COUNT(*) FROM pk_requests WHERE member_id = ? AND kind = 'member_ok' AND status = 'pending'", (uid,)) else None


def is_cleared(uid: int) -> bool:
    return bool(db.scalar("SELECT cleared_at FROM pk_profiles WHERE user_id = ?", (uid,)))


# ---------- D87: home-visit fee (set by the Super Admin; can be 0; can differ per family) ----------
def visit_fee(uid: int) -> int:
    """US dollars this family pays before the home visit. The family's own amount wins over the site amount."""
    own = db.scalar("SELECT visit_fee FROM pk_users WHERE id = ?", (uid,))
    if own is not None:
        return int(own)
    return int(db.scalar("SELECT visit_fee FROM pk_site_switch WHERE id = 1") or 0)


def visit_unlocked(uid: int) -> bool:
    """True when the family may book the home visit: fee paid, or the fee is 0."""
    return visit_fee(uid) == 0 or bool(db.scalar("SELECT visit_paid_at FROM pk_users WHERE id = ?", (uid,)))


# ---------- D94: heritage of the two parents ----------
def heritage_label(p) -> str | None:
    """'Telugu' when both parents share it, 'Mixed heritage: Telugu & American' when they differ, None when unknown."""
    f, m = (p or {}).get("father_heritage"), (p or {}).get("mother_heritage")
    if not f and not m:
        return None
    if f and m and f != m:
        return f"Mixed heritage: {f} & {m}"
    return f or m
