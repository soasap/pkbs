"""Team structure (D89): Members -> Matchmaker -> State Coordinator -> Regional Manager -> Super Admin.

All three middle levels are staff accounts with role 2 (ROLE_ADMIN); pk_users.staff_level says which:
    NULL      Matchmaker        looks after the families assigned to them (pk_users.admin_id)
    'state'   State Coordinator  looks after every family in one US state (pk_users.staff_area = the state)
    'region'  Regional Manager   looks after every family in one of the 4 regions (staff_area = the region)
The Super Admin (role 3) is above everyone. Posts can stay empty ("Vacant") until there is work for them.

A family's state is their Matchmaker's state when they have one, otherwise the family's own state.
"""
from datetime import date

from flask import g

from app import db
from app.services.choices import US_STATES

# The 4 US Census regions.
REGIONS = {
    "Northeast": ["Connecticut", "Maine", "Massachusetts", "New Hampshire", "New Jersey", "New York",
                  "Pennsylvania", "Rhode Island", "Vermont"],
    "Midwest": ["Illinois", "Indiana", "Iowa", "Kansas", "Michigan", "Minnesota", "Missouri", "Nebraska",
                "North Dakota", "Ohio", "South Dakota", "Wisconsin"],
    "South": ["Alabama", "Arkansas", "Delaware", "District of Columbia", "Florida", "Georgia", "Kentucky", "Louisiana",
              "Maryland", "Mississippi", "North Carolina", "Oklahoma", "South Carolina", "Tennessee", "Texas",
              "Virginia", "West Virginia"],
    "West": ["Alaska", "Arizona", "California", "Colorado", "Hawaii", "Idaho", "Montana", "Nevada", "New Mexico",
             "Oregon", "Utah", "Washington", "Wyoming"],
}
# D104: short names shown before a title, e.g. "MA SC" (Massachusetts State Coordinator), "NE RM" (Northeast Regional Manager)
STATE_CODES = {
    "Alabama": "AL", "Alaska": "AK", "Arizona": "AZ", "Arkansas": "AR", "California": "CA", "Colorado": "CO",
    "Connecticut": "CT", "Delaware": "DE", "District of Columbia": "DC", "Florida": "FL", "Georgia": "GA", "Hawaii": "HI",
    "Idaho": "ID", "Illinois": "IL", "Indiana": "IN", "Iowa": "IA", "Kansas": "KS", "Kentucky": "KY", "Louisiana": "LA",
    "Maine": "ME", "Maryland": "MD", "Massachusetts": "MA", "Michigan": "MI", "Minnesota": "MN", "Mississippi": "MS",
    "Missouri": "MO", "Montana": "MT", "Nebraska": "NE", "Nevada": "NV", "New Hampshire": "NH", "New Jersey": "NJ",
    "New Mexico": "NM", "New York": "NY", "North Carolina": "NC", "North Dakota": "ND", "Ohio": "OH", "Oklahoma": "OK",
    "Oregon": "OR", "Pennsylvania": "PA", "Rhode Island": "RI", "South Carolina": "SC", "South Dakota": "SD",
    "Tennessee": "TN", "Texas": "TX", "Utah": "UT", "Vermont": "VT", "Virginia": "VA", "Washington": "WA",
    "West Virginia": "WV", "Wisconsin": "WI", "Wyoming": "WY",
}
REGION_CODES = {"Northeast": "NE", "Midwest": "MW", "South": "S", "West": "W"}


def short_title(level: str | None, area: str | None) -> str:
    """Role column text: 'MA - SC' (Massachusetts State Coordinator), 'NE - RM' (Northeast Regional Manager),
    'CT - MatchMaker' (a Matchmaker in Connecticut)."""
    if level == "region":
        return f"{REGION_CODES.get(area or '', area or '')} - RM"
    code = STATE_CODES.get(area or '', area or '')
    return f"{code} - SC" if level == "state" else (f"{code} - MatchMaker" if code else "MatchMaker")


TITLES = {None: "Matchmaker", "": "Matchmaker", "state": "State Coordinator", "region": "Regional Manager"}

# SQL for a family's state; needs "p" = the family's pk_profiles and "ap" = their Matchmaker's pk_profiles.
FAMILY_STATE = "COALESCE(ap.state, p.state)"


def region_of(state: str | None) -> str | None:
    return next((r for r, states in REGIONS.items() if state in states), None)


def title(u) -> str:
    """The person's job title as shown on the site."""
    if not u:
        return ""
    if u["role"] >= db.ROLE_SUPER:
        return "Super Admin"
    if u["role"] == db.ROLE_ADMIN:
        t = TITLES.get(u.get("staff_level"), "Matchmaker")
        return t + (f" · {u['staff_area']}" if u.get("staff_level") and u.get("staff_area") else "")
    return "Member"


def area_states(u) -> list | None:
    """States this staff member covers: None = everywhere (Super Admin), [] = only their own families."""
    if u["role"] >= db.ROLE_SUPER:
        return None
    level, area = u.get("staff_level"), u.get("staff_area")
    if level == "state" and area:
        return [area]
    if level == "region" and area in REGIONS:
        return list(REGIONS[area])
    return []


def _memo(name: str) -> dict:
    """D107 speed: a small store that lives for one page load only, so the same row is not fetched 100 times."""
    if not hasattr(g, "_pk_memo"):
        g._pk_memo = {}
    return g._pk_memo.setdefault(name, {})


def family_states(uids) -> dict:
    """{uid: state} for many families in one query (remembered for this page load)."""
    memo = _memo("fstate")
    need = [u for u in {x for x in uids if x} if u not in memo]
    for i in range(0, len(need), 500):
        part = need[i:i + 500]
        for r in db.query(f"SELECT u.id, {FAMILY_STATE} AS s FROM pk_users u JOIN pk_profiles p ON p.user_id = u.id "
                          f"LEFT JOIN pk_profiles ap ON ap.user_id = u.admin_id WHERE u.id IN ({','.join('?' * len(part))})",
                          tuple(part)):
            memo[r["id"]] = r["s"]
        for u in part:
            memo.setdefault(u, None)
    return {u: memo.get(u) for u in uids if u}


def family_state(uid: int) -> str | None:
    return family_states([uid]).get(uid)


def covers(u, uid: int) -> bool:
    """True when this State Coordinator / Regional Manager covers this family's state."""
    states = area_states(u)
    return bool(states) and family_state(uid) in states


def post_counts() -> dict:
    """D104: filled posts for the small numbers in the staff menu: State Coordinators x / all states, Regional Managers x / 4."""
    rows = db.query("SELECT staff_level, COUNT(DISTINCT staff_area) AS n FROM pk_users "
                    "WHERE role = 2 AND is_active = 1 AND staff_level IN ('state', 'region') GROUP BY staff_level")
    got = {r["staff_level"]: r["n"] for r in rows}
    return {"sc": got.get("state", 0), "states": sum(len(v) for v in REGIONS.values()),
            "rm": got.get("region", 0), "regions": len(REGIONS)}


def holder(level: str, area: str):
    """Who holds this post now (or None = Vacant). All posts are read in one query per page load (D107)."""
    memo = _memo("holders")
    if "_loaded" not in memo:
        for r in db.query("SELECT u.id, u.email, u.created_at, u.staff_since, u.last_login_at, u.staff_level, u.staff_area, "
                          "p.first_name, p.last_name, p.phone, p.city FROM pk_users u "
                          "LEFT JOIN pk_profiles p ON p.user_id = u.id "
                          "WHERE u.role = 2 AND u.is_active = 1 AND u.staff_level IN ('state', 'region') ORDER BY u.id DESC"):
            memo[(r.pop("staff_level"), r.pop("staff_area"))] = r
        memo["_loaded"] = True
    return memo.get((level, area))


# ---------- D105: weddings - a couple's success story (agreed by both). Date in the future = Engaged, else Weddings Done ----------
WEDDING_SQL = ("SELECT s.id, s.a_id, s.b_id, s.a_name, s.b_name, s.city, s.state, s.wedding_date, s.story, s.status, "
               "s.approved_at, s.created_at, ua.admin_id AS a_admin, ub.admin_id AS b_admin FROM pk_stories s "
               "LEFT JOIN pk_users ua ON ua.id = s.a_id LEFT JOIN pk_users ub ON ub.id = s.b_id "
               "WHERE s.status IN ('pending', 'approved')")


def wedding_kind(row) -> str:
    """'engaged' when the wedding date is still ahead, else 'done'."""
    d = str(row.get("wedding_date") or "")[:10]
    return "engaged" if d and d > date.today().isoformat() else "done"


def weddings() -> list:
    """Every agreed couple, newest wedding date first, each with kind = 'done' / 'engaged'."""
    rows = db.query(WEDDING_SQL + " ORDER BY s.wedding_date DESC")
    for r in rows:
        r["kind"] = wedding_kind(r)
    return rows


def wedding_counts() -> dict:
    """{'state': {state: {'done': n, 'engaged': n}}, 'admin': {matchmaker id: {...}}} for the Organization tables."""
    out = {"state": {}, "admin": {}}
    for r in weddings():
        out["state"].setdefault(r["state"], {"done": 0, "engaged": 0})[r["kind"]] += 1
        for aid in {r["a_admin"], r["b_admin"]} - {None}:
            out["admin"].setdefault(aid, {"done": 0, "engaged": 0})[r["kind"]] += 1
    return out


def tree() -> list:
    """The whole structure for the Team structure page: regions -> states, with holders and counts."""
    peddas = {r["state"]: r["n"] for r in db.query(
        "SELECT p.state, COUNT(*) AS n FROM pk_users u JOIN pk_profiles p ON p.user_id = u.id "
        "WHERE u.role = 2 AND u.is_active = 1 AND (u.staff_level IS NULL OR u.staff_level = '') GROUP BY p.state")}
    fams = {r["s"]: r["n"] for r in db.query(
        f"SELECT {FAMILY_STATE} AS s, COUNT(*) AS n FROM pk_users u JOIN pk_profiles p ON p.user_id = u.id "
        "LEFT JOIN pk_profiles ap ON ap.user_id = u.admin_id WHERE u.role = 1 AND u.is_active = 1 "
        f"GROUP BY {FAMILY_STATE}")}
    wed = wedding_counts()["state"]
    out = []
    for region, states in REGIONS.items():
        rows = [{"state": s, "coordinator": holder("state", s), "peddas": peddas.get(s, 0), "families": fams.get(s, 0),
                 "done": wed.get(s, {}).get("done", 0), "engaged": wed.get(s, {}).get("engaged", 0)}
                for s in states if s in US_STATES]
        out.append({"region": region, "manager": holder("region", region), "states": rows,
                    "peddas": sum(r["peddas"] for r in rows), "families": sum(r["families"] for r in rows),
                    "done": sum(r["done"] for r in rows), "engaged": sum(r["engaged"] for r in rows)})
    return out


def people(level: str, states: list | None = None) -> list:
    """Staff at one level ('region', 'state' or 'pedda'), optionally only inside some states, with counts."""
    cond = {"region": "u.staff_level = 'region'", "state": "u.staff_level = 'state'",
            "pedda": "(u.staff_level IS NULL OR u.staff_level = '')"}[level]
    rows = db.query(
        "SELECT u.id, u.email, u.is_active, u.last_login_at, u.staff_level, u.staff_area, p.first_name, p.last_name, "
        "p.city, p.state, p.phone, u.created_at, u.staff_since, "
        "(SELECT COUNT(*) FROM pk_users m WHERE m.admin_id = u.id AND m.role = 1) AS families "
        f"FROM pk_users u LEFT JOIN pk_profiles p ON p.user_id = u.id WHERE u.role = 2 AND {cond} "
        "ORDER BY u.staff_area, p.state, p.first_name")
    for r in rows:
        r["region"] = r["staff_area"] if level == "region" else region_of(r["staff_area"] if level == "state" else r["state"])
        r["title"] = title(dict(r, role=2))
    if states is not None:
        rows = [r for r in rows if (r["staff_area"] if level == "state" else r["state"]) in states
                or (level == "region" and r["staff_area"] in {region_of(s) for s in states})]
    return rows


def peddas_in(state: str) -> list:
    return [r for r in people("pedda") if r["state"] == state and r["is_active"]]


# ---------- D91: who decides a request (Matchmaker asks -> State Coordinator -> Regional Manager -> Super Admin) ----------
# A request waits at the first level that has someone in the post. If nobody there decides within ESCALATE_HOURS,
# or the post is vacant, it moves up by itself. The Super Admin can decide any request at any time.
ESCALATE_HOURS = 48
STAGES = ("state", "region", "super")
STAGE_NAMES = {"state": "State Coordinator", "region": "Regional Manager", "super": "Super Admin"}


def _decider(stage: str, state: str | None):
    if stage == "state":
        return holder("state", state) if state else None
    if stage == "region":
        reg = region_of(state)
        return holder("region", reg) if reg else None
    return {"id": None}                                   # the Super Admin always exists


def advance_requests() -> None:
    """Move waiting requests up when their post is vacant or nobody decided in time. Cheap; run on page loads."""
    from datetime import timedelta
    from app.services import notify
    memo = _memo("advance")
    if memo.get("done"):                                   # once per page load is enough
        return
    memo["done"] = True
    rows = db.query("SELECT id, member_id, stage, stage_at, asked_at FROM pk_requests WHERE status = 'pending'")
    family_states([r["member_id"] for r in rows])
    for r in rows:
        stage = r["stage"] or "state"
        since = r["stage_at"] or r["asked_at"]
        if isinstance(since, str):
            from datetime import datetime
            since = datetime.fromisoformat(since)
        state = family_state(r["member_id"]) if r["member_id"] else None
        moved = r["stage"] is None
        while stage != "super" and (not _decider(stage, state) or since + timedelta(hours=ESCALATE_HOURS) < db.now()):
            stage = STAGES[STAGES.index(stage) + 1]
            since, moved = db.now(), True
        if moved:
            db.execute("UPDATE pk_requests SET stage = ?, stage_at = ? WHERE id = ?", (stage, since, r["id"]))
            d = _decider(stage, state)
            if d and d.get("id"):
                notify.add(d["id"], "A request needs your approval.", "/admin/approvals")


def pass_up(rid: int) -> str:
    """Send a request to the next level now. Returns the new stage."""
    r = db.query("SELECT stage FROM pk_requests WHERE id = ?", (rid,), one=True)
    stage = STAGES[min(STAGES.index(r["stage"] or "state") + 1, 2)]
    db.execute("UPDATE pk_requests SET stage = ?, stage_at = ? WHERE id = ?", (stage, db.now(), rid))
    _memo("advance").clear()
    advance_requests()                                     # skips a vacant level straight away
    return db.scalar("SELECT stage FROM pk_requests WHERE id = ?", (rid,))


def can_decide(u, req, own_only: bool = False) -> bool:
    """A higher level can always do a lower level's work (D91): the Super Admin decides anything; a Regional Manager
    anything in their region (also what still waits for a State Coordinator); a State Coordinator their state.
    own_only = only what waits at this person's own level (the number on their green button)."""
    stage = req["stage"] or "state"
    if u["role"] >= db.ROLE_SUPER:
        return stage == "super" if own_only else True
    state = family_state(req["member_id"]) if req["member_id"] else None
    if u.get("staff_level") == "state":
        return stage == "state" and u.get("staff_area") == state
    if u.get("staff_level") == "region":
        return (stage == "region" or (not own_only and stage == "state")) and u.get("staff_area") == region_of(state)
    return False


def waiting_for(u, own_only: bool = False) -> list:
    """Pending requests this person may decide now."""
    advance_requests()
    rows = db.query("SELECT * FROM pk_requests WHERE status = 'pending' ORDER BY asked_at")
    family_states([r["member_id"] for r in rows])
    return [r for r in rows if can_decide(u, r, own_only)]


def how_label(u) -> str:
    """Left-menu link to the person's own manual (D96): 'Super User Manual', 'Matchmaker Manual', ..."""
    if u["role"] >= db.ROLE_SUPER:
        return "Super User Manual"
    if u["role"] == db.ROLE_ADMIN:
        return f"{TITLES.get(u.get('staff_level'), 'Matchmaker')} Manual"
    return "How PKBS works"


# ---------- D119: who approves a new staff post (Matchmaker, State Coordinator, Regional Manager) ----------
STAFF_POSTS = {"pedda": "Matchmaker", "state": "State Coordinator", "region": "Regional Manager"}
STAFF_CHAIN_DEFAULT = {"pedda": ["state", "region"], "state": ["super"], "region": ["super"], "member": ["state"]}
# D120: the same tick boxes also say who signs off a new family after the Matchmaker's home visit and checks.
CHAIN_POSTS = {**STAFF_POSTS, "member": "New family (after the Matchmaker's visit and checks)"}


def staff_chain() -> dict:
    """{post: [stages that must approve, in order]} - set by the Super Admin in Site Management (tick boxes)."""
    import json
    raw = db.scalar("SELECT value FROM pk_settings WHERE name = 'staff_approvals'")
    try:
        got = json.loads(raw) if raw else {}
    except ValueError:
        got = {}
    return {k: [x for x in STAGES if x in got.get(k, v)] for k, v in STAFF_CHAIN_DEFAULT.items()}


def save_staff_chain(chain: dict, by: int) -> None:
    import json
    value = json.dumps({k: [x for x in STAGES if x in chain.get(k, [])] for k in CHAIN_POSTS})
    db.execute("DELETE FROM pk_settings WHERE name = 'staff_approvals'")
    db.execute("INSERT INTO pk_settings (name, value, updated_by, updated_at) VALUES ('staff_approvals', ?, ?, ?)",
               (value, by, db.now()))


def level_stage(u) -> str | None:
    """The approval stage a person stands at: 'super', 'region', 'state' or None (a Matchmaker)."""
    if u["role"] >= db.ROLE_SUPER:
        return "super"
    return u.get("staff_level") if u.get("staff_level") in ("state", "region") else None


def next_staff_stage(post: str, after: str | None) -> str | None:
    """The next stage that still has to approve a new `post`, after the stage `after` (None = from the start)."""
    chain = staff_chain().get(post, ["super"])
    rank = {None: -1, "state": 0, "region": 1, "super": 2}
    for st in chain:
        if rank[st] > rank[after]:
            return st
    return None


# ---------- D120: Team Portal - everyone sees only the people below them ----------
def team_below(u) -> dict:
    """{'region': [...], 'state': [...], 'pedda': [...]} - the staff below this person. Super Admin: everyone;
    Regional Manager: the State Coordinators and Matchmakers of their region; State Coordinator: the Matchmakers of
    their state; Matchmaker: nobody (they see their own families and proposals)."""
    if u["role"] >= db.ROLE_SUPER:
        return {"region": people("region"), "state": people("state"), "pedda": people("pedda")}
    level, states = u.get("staff_level"), area_states(u)
    out = {"region": [], "state": [], "pedda": []}
    if level == "region":
        out["state"] = people("state", states)
    if level in ("region", "state"):
        out["pedda"] = people("pedda", states)
    return out


def steps_for(req) -> list:
    """The approval steps of one request as [(label, 'done'|'now'|'next'|'skip')] for the step bar in the Team Portal."""
    post = "member" if req["kind"] == "member_ok" else (req.get("proposed_level") or "pedda") if req["kind"] == "staff" else None
    chain = staff_chain().get(post, list(STAGES)) if post else list(STAGES)
    first = "Matchmaker's checks" if post == "member" else "Proposed"
    out = [(first, "done")]
    rank = {"state": 0, "region": 1, "super": 2}
    now = req["stage"] or "state"
    for st in STAGES:
        if st not in chain and st != now:
            continue
        if req["status"] != "pending":
            state = "done" if req["status"] == "approved" and rank[st] <= rank[now] else "skip"
        else:
            state = "done" if rank[st] < rank[now] else "now" if st == now else "next"
        out.append((STAGE_NAMES[st], state))
    end = {"approved": "Approved", "declined": "Declined"}.get(req["status"], "Final")
    out.append((end, "done" if req["status"] == "approved" else "bad" if req["status"] == "declined" else "next"))
    return out
