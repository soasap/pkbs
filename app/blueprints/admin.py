"""Admin pages.

Admin (role 2):       approve or reject profiles and photos, handle reports, suspend members.
Super Admin (role 3): everything above, plus make or remove Admins, and see the audit log.
Both can call a person by voice or video (Jitsi, no phone numbers shown): see app/services/calls.py.
Both keep a private log per customer (visits, calls, notes, concerns) that the customer never sees.
Every admin action is written to pk_audit.
"""
from datetime import timedelta
from functools import wraps

from flask import Blueprint, Response, abort, current_app, flash, g, redirect, render_template, request, url_for

from app import db
from app.services import calls, charts, choices, health, insights, mailer, members, notify, org, portals, security
from app.services.security import current_user, role_required

bp = Blueprint("admin", __name__)


@bp.route("/")
@role_required(db.ROLE_ADMIN)
def dashboard():
    if current_user()["role"] < db.ROLE_SUPER and not request.args.get("all"):
        return redirect(url_for("admin.my_work"))          # matchmakers land on their own page
    # D107: all the numbers in one query (one trip to the database instead of twelve)
    me_id = current_user()["id"]
    stats = db.query(
        "SELECT (SELECT COUNT(*) FROM pk_users WHERE role = 1) AS members, "
        "(SELECT COUNT(*) FROM pk_profiles WHERE status = 'approved') AS approved, "
        "(SELECT COUNT(*) FROM pk_profiles WHERE status = 'pending') AS pending_profiles, "
        "(SELECT COUNT(*) FROM pk_photos WHERE status = 'pending') AS pending_photos, "
        "(SELECT COUNT(*) FROM pk_reports WHERE status = 'open') AS open_reports, "
        "(SELECT COUNT(*) FROM pk_users WHERE plan = 'premium') AS premium, "
        "(SELECT COUNT(*) FROM pk_interests) AS interests, "
        "(SELECT COUNT(*) FROM pk_interests WHERE status = 'accepted') AS accepted, "
        "(SELECT COUNT(*) FROM pk_users WHERE admin_id = ?) AS mine, "
        "(SELECT COUNT(*) FROM pk_users WHERE role >= 2) AS admins, "
        "(SELECT COUNT(*) FROM pk_users WHERE role = 1 AND admin_id IS NULL) AS unassigned, "
        "(SELECT COUNT(*) FROM pk_member_log WHERE kind = 'escalate' AND resolved_at IS NULL) AS to_validate, "
        "(SELECT COUNT(*) FROM pk_planners) AS planners, "
        "(SELECT COUNT(*) FROM pk_vendor_leads) AS leads, "
        "(SELECT COUNT(*) FROM pk_vendor_leads WHERE status = 'new') AS leads_new, "
        "(SELECT COALESCE(SUM(commission), 0) FROM pk_vendor_leads WHERE status = 'booked') AS commission",
        (me_id,), one=True)
    stats = {k: v or 0 for k, v in stats.items()}
    extra = {}
    if current_user()["role"] >= db.ROLE_SUPER:      # D106: pictures of the organization and the site's health
        tree = org.tree()
        regions = [{"name": t["region"], "manager": t["manager"], "states": len(t["states"]),
                    "scs": sum(1 for x in t["states"] if x["coordinator"]), "peddas": t["peddas"],
                    "members": t["families"], "done": t["done"], "engaged": t["engaged"],
                    "href": url_for("admin.organization", region=t["region"])} for t in tree]
        states = sorted(({"name": x["state"], "members": x["families"], "done": x["done"], "engaged": x["engaged"],
                          "sc": x["coordinator"], "region": t["region"],
                          "href": url_for("admin.organization", region=t["region"], state=x["state"])}
                         for t in tree for x in t["states"]), key=lambda x: -x["members"])
        extra = {"regions": regions, "top_states": states[:15], "checks": health.checks(),
                 "dbs": health.db_stats(), "days": health.daily()}
    return render_template("admin/dashboard.html", s=stats, **extra)


# ---------- profile approval ----------
@bp.route("/profiles")
@role_required(db.ROLE_ADMIN)
def profiles():
    rows = db.query("SELECT p.*, u.email, u.email_verified FROM pk_profiles p JOIN pk_users u ON u.id = p.user_id "
                    "WHERE p.status = 'pending' ORDER BY p.updated_at LIMIT 50")
    for r in rows:
        r["age"] = members.age(r)
        r["ref"] = members.ref(r["user_id"])
    return render_template("admin/profiles.html", rows=rows)


@bp.route("/profiles/<int:uid>/<decision>", methods=["POST"])
@role_required(db.ROLE_ADMIN)
def decide_profile(uid, decision):
    p = members.profile(uid)
    if not p or decision not in ("approve", "reject"):
        abort(404)
    if decision == "approve":
        db.execute("UPDATE pk_profiles SET status = 'approved', reject_reason = NULL, approved_at = ? WHERE user_id = ?",
                   (db.now(), uid))
        mailer.send(p["email"], "Your profile is live", "approved", link=url_for("match.matches", _external=True))
    else:
        reason = (request.form.get("reason") or "Please complete the profile with accurate details.")[:300]
        db.execute("UPDATE pk_profiles SET status = 'rejected', reject_reason = ? WHERE user_id = ?", (reason, uid))
        mailer.send(p["email"], "Your profile needs a small change", "rejected", reason=reason,
                    link=url_for("main.dashboard", _external=True))
    security.audit(f"profile_{decision}", uid)
    flash(f"Profile {members.ref(uid)} {'approved' if decision == 'approve' else 'sent back'}.")
    return redirect(url_for("admin.profiles"))


# ---------- photo approval ----------
@bp.route("/photos")
@role_required(db.ROLE_ADMIN)
def photos():
    rows = db.query("SELECT ph.id, ph.user_id, p.first_name, p.gender FROM pk_photos ph "
                    "JOIN pk_profiles p ON p.user_id = ph.user_id WHERE ph.status = 'pending' ORDER BY ph.id LIMIT 60")
    return render_template("admin/photos.html", rows=rows)


@bp.route("/photos/<int:pid>/<decision>", methods=["POST"])
@role_required(db.ROLE_ADMIN)
def decide_photo(pid, decision):
    if decision not in ("approve", "reject"):
        abort(404)
    ph = db.query("SELECT user_id FROM pk_photos WHERE id = ?", (pid,), one=True)
    if not ph:
        abort(404)
    if decision == "approve":
        db.execute("UPDATE pk_photos SET status = 'approved' WHERE id = ?", (pid,))
    else:
        db.execute("DELETE FROM pk_photos WHERE id = ?", (pid,))
    security.audit(f"photo_{decision}", ph["user_id"], f"photo {pid}")
    return redirect(url_for("admin.photos"))


# ---------- reports ----------
@bp.route("/reports")
@role_required(db.ROLE_ADMIN)
def reports():
    rows = db.query("SELECT r.*, p.first_name, p.last_name FROM pk_reports r LEFT JOIN pk_profiles p "
                    "ON p.user_id = r.target_id WHERE r.status = 'open' ORDER BY r.id LIMIT 100")
    # D163: how many reports each person has, in one query (was one query per row)
    ids = sorted({r["target_id"] for r in rows if r["target_id"]})
    counts = {}
    if ids:
        counts = {r["target_id"]: int(r["n"]) for r in db.query(
            f"SELECT target_id, COUNT(*) AS n FROM pk_reports WHERE target_id IN ({','.join('?' * len(ids))}) GROUP BY target_id",
            tuple(ids))}
    for r in rows:
        r["ref"] = members.ref(r["target_id"]) if r["target_id"] else "(deleted)"
        r["count"] = counts.get(r["target_id"], 0)
    return render_template("admin/reports.html", rows=rows)


@bp.route("/reports/<int:rid>/<decision>", methods=["POST"])
@role_required(db.ROLE_ADMIN)
def decide_report(rid, decision):
    r = db.query("SELECT * FROM pk_reports WHERE id = ?", (rid,), one=True)
    if not r or decision not in ("dismiss", "suspend"):
        abort(404)
    me = current_user()
    if decision == "suspend" and r["target_id"]:
        target = db.query("SELECT role FROM pk_users WHERE id = ?", (r["target_id"],), one=True)
        if target and target["role"] < me["role"]:
            _suspend(r["target_id"], True)
    db.execute("UPDATE pk_reports SET status = ?, handled_by = ?, handled_at = ? WHERE id = ?",
               ("action" if decision == "suspend" else "dismissed", me["id"], db.now(), rid))
    security.audit(f"report_{decision}", r["target_id"], f"report {rid}")
    return redirect(url_for("admin.reports"))


# ---------- members ----------
@bp.route("/members")
@role_required(db.ROLE_ADMIN)
def member_list():
    q = (request.args.get("q") or "").strip().lower()
    sql = ("SELECT u.id, u.email, u.role, u.is_active, u.plan, u.created_at, u.last_login_at, p.first_name, "
           "p.last_name, p.status, p.city, p.state, a.email AS admin_email FROM pk_users u "
           "LEFT JOIN pk_profiles p ON p.user_id = u.id LEFT JOIN pk_users a ON a.id = u.admin_id "
           "LEFT JOIN pk_profiles ap ON ap.user_id = u.admin_id")
    where, params, title = [], [], "All members"
    area = org.area_states(current_user())
    if request.args.get("area") and area:                # D89: a coordinator's / manager's whole area
        where.append(f"u.role = 1 AND {org.FAMILY_STATE} IN ({','.join('?' * len(area))})"); params += area
        title = "Families in my area · " + (current_user()["staff_area"] or "")
    elif request.args.get("mine"):
        where.append("u.admin_id = ?"); params.append(current_user()["id"]); title = "My members"
    elif request.args.get("admin", type=int):
        aid = request.args.get("admin", type=int)
        where.append("u.admin_id = ?"); params.append(aid)
        title = "Members of " + (db.scalar("SELECT email FROM pk_users WHERE id = ?", (aid,)) or "this admin")
    elif request.args.get("unassigned"):
        where.append("u.role = 1 AND u.admin_id IS NULL"); title = "Members without a matchmaker"
    if q:
        num = q.upper().replace("PK", "")
        cond = "LOWER(u.email) LIKE ? OR LOWER(p.first_name) LIKE ? OR LOWER(p.last_name) LIKE ?"
        params += [f"%{q}%"] * 3
        if num.isdigit():
            cond += " OR u.id = ?"
            params.append(int(num) - 10000)
        where.append(f"({cond})")
    if where:
        sql += " WHERE " + " AND ".join(where)
    rows = db.query(sql + " ORDER BY u.id DESC LIMIT 100", params)
    for r in rows:
        r["ref"] = members.ref(r["id"])
    return render_template("admin/members.html", rows=rows, q=q, title=title)


# ---------- Customer management and Matchmakers (admin) management ----------
# Customer management: Matchmakers and the Super Admin search brides and grooms.
# Matchmakers management: Super Admin only; search admins, change roles, give the location search.
# Names take a * wildcard: "Pri*" starts with Pri, "*reddy" ends with reddy, plain text means "contains".

def can_geo(u) -> bool:
    return portals.can(u, "geo")                        # D117: the Geo Portal (Super Admin, or given to this person)


def portal_required(key: str):
    """D117: the page belongs to a portal; the Super Admin, or staff given that portal, may open it."""
    def deco(view):
        @wraps(view)
        def wrapped(*a, **kw):
            u = current_user()
            if not u:
                return redirect(url_for("auth.login", next=request.path))
            if not portals.can(u, key):
                abort(403)
            return view(*a, **kw)
        return wrapped
    return deco


def _like(term: str) -> str:
    t = term.strip().lower().replace("%", "").replace("_", "")[:60]
    return t.replace("*", "%") if "*" in t else f"%{t}%"


LAST_PLACE = ("(SELECT COALESCE(e.city, '') || CASE WHEN e.region IS NOT NULL THEN ', ' || e.region ELSE '' END "
              "FROM pk_login_events e WHERE e.user_id = u.id ORDER BY e.id DESC LIMIT 1)")
LAST_PLACE_MYSQL = ("(SELECT CONCAT_WS(', ', e.city, e.region) FROM pk_login_events e WHERE e.user_id = u.id "
                    "ORDER BY e.id DESC LIMIT 1)")


def _people(kind: str, f: dict, me) -> list:
    """kind 'customers' (role 1) or 'admins' (role 2 and 3)."""
    where = ["u.role = 1"] if kind == "customers" else ["u.role >= 2"]
    params = []
    for key, col in (("first", "p.first_name"), ("last", "p.last_name"), ("city", "p.city"),
                     ("community", "p.community")):
        if f.get(key):
            where.append(f"LOWER({col}) LIKE ?"); params.append(_like(f[key]))
    if f.get("state"):
        where.append("p.state = ?"); params.append(f["state"])
    if f.get("q"):
        num = f["q"].upper().replace("PK", "")
        if num.isdigit():
            where.append("u.id = ?"); params.append(int(num) - 10000)
        else:
            where.append("LOWER(u.email) LIKE ?"); params.append(_like(f["q"]))
    if kind == "customers":
        if f.get("gender") in ("Woman", "Man"):
            where.append("p.gender = ?"); params.append(f["gender"])
        if f.get("status") in ("draft", "pending", "approved", "rejected"):
            where.append("p.status = ?"); params.append(f["status"])
        if f.get("mine"):
            where.append("u.admin_id = ?"); params.append(me["id"])
        if f.get("admin", "").isdigit():
            where.append("u.admin_id = ?"); params.append(int(f["admin"]))
        if f.get("returning"):
            where.append("u.returned_from IS NOT NULL")
        if f.get("account") == "active":
            where.append("u.is_active = 1 AND COALESCE(p.hidden, 0) = 0")
        elif f.get("account") == "deactivated":
            where.append("u.is_active = 0")
        elif f.get("account") == "hidden":
            where.append("p.hidden = 1")
        oldest, youngest = members._age_bounds_to_dates(f.get("age_min") or None, f.get("age_max") or None)
        if oldest:
            where.append("p.birth_date > ?"); params.append(oldest.isoformat())
        if youngest:
            where.append("p.birth_date <= ?"); params.append(youngest.isoformat())
    if f.get("from") and can_geo(me):
        t = _like(f["from"])
        where.append("EXISTS (SELECT 1 FROM pk_login_events e WHERE e.user_id = u.id AND (LOWER(e.city) LIKE ? "
                     "OR LOWER(e.region) LIKE ? OR LOWER(e.country) LIKE ?))")
        params += [t, t, t]
    last_place = LAST_PLACE_MYSQL if db._is_mysql() else LAST_PLACE
    rows = db.query(
        "SELECT u.id, u.email, u.role, u.is_active, u.plan, u.can_geo, u.returned_from, "
        "(SELECT d.left_at FROM pk_departed d WHERE d.id = u.returned_from) AS left_before, "
        "(SELECT d.reason FROM pk_departed d WHERE d.id = u.returned_from) AS left_reason, p.first_name, p.last_name, p.gender, "
        "p.birth_date, p.city, p.state, p.community, p.status, p.hidden, a.email AS admin_email, a.id AS admin_id, "
        "(SELECT COUNT(*) FROM pk_users m WHERE m.admin_id = u.id) AS n_members, "
        f"{last_place} AS last_place "
        "FROM pk_users u LEFT JOIN pk_profiles p ON p.user_id = u.id LEFT JOIN pk_users a ON a.id = u.admin_id "
        "WHERE " + " AND ".join(where) + " ORDER BY p.first_name, p.last_name LIMIT 200", params)
    for r in rows:
        r["ref"] = members.ref(r["id"])
        r["age"] = members.age(r) if r.get("birth_date") else None
    return rows


SEARCH_KEYS = ("first", "last", "city", "state", "community", "q", "gender", "status", "mine", "age_min", "age_max",
               "from", "returning", "account", "admin")
ACCOUNT_STATES = {"active": "Active", "deactivated": "Deactivated", "hidden": "Hidden", "removed": "Removed"}


def _filters():
    f = {k: (request.args.get(k) or "").strip() for k in SEARCH_KEYS}
    for k in ("age_min", "age_max"):
        f[k] = f[k] if f[k].isdigit() and 18 <= int(f[k]) <= 90 else ""
    return f


def _removed(f: dict) -> list:
    """Members who removed their profile (or were removed): from the private history, which keeps no names.
    Found by PK number, state, city, community, gender and age."""
    where, params = ["1 = 1"], []
    if f.get("q"):
        where.append("UPPER(d.former_ref) = ?"); params.append(f["q"].upper())
    if f.get("state"):
        where.append("d.state = ?"); params.append(f["state"])
    for key, col in (("city", "d.city"), ("community", "d.community")):
        if f.get(key):
            where.append(f"LOWER({col}) LIKE ?"); params.append(_like(f[key]))
    if f.get("gender") in ("Woman", "Man"):
        where.append("d.gender = ?"); params.append(f["gender"])
    year = db.now().year
    if f.get("age_min"):
        where.append("d.birth_year <= ?"); params.append(year - int(f["age_min"]))
    if f.get("age_max"):
        where.append("d.birth_year >= ?"); params.append(year - int(f["age_max"]) - 1)
    return db.query("SELECT d.*, a.email AS admin_email FROM pk_departed d LEFT JOIN pk_users a ON a.id = d.former_admin_id "
                    "WHERE " + " AND ".join(where) + " ORDER BY d.left_at DESC LIMIT 200", params)


@bp.route("/customers")
@role_required(db.ROLE_ADMIN)
def customers():
    me, f = current_user(), _filters()
    searched = any(f.values())
    if f.get("account") == "removed":
        return render_template("admin/customers.html", f=f, rows=[], removed=_removed(f), searched=searched,
                               geo=can_geo(me), states=ACCOUNT_STATES)
    rows = _people("customers", f, me) if searched else []
    return render_template("admin/customers.html", f=f, rows=rows, removed=None, searched=searched, geo=can_geo(me),
                           states=ACCOUNT_STATES)


@bp.route("/find")
@role_required(db.ROLE_ADMIN)
def find():                       # old address; the search now lives in Member search
    return redirect(url_for("admin.customers", **request.args))


@bp.route("/peddalu")
@role_required(db.ROLE_SUPER)
def admins():
    me, f = current_user(), _filters()
    searched = any(f.values()) or request.args.get("all")
    rows = _people("admins", f, me) if searched else []
    return render_template("admin/admins.html", f=f, rows=rows, searched=searched)


@bp.route("/bulk", methods=["POST"])
@role_required(db.ROLE_ADMIN)
def bulk():
    """Ticked people + one action: suspend, reactivate; Super Admin also make/remove Matchmaker, give/take geo."""
    me = current_user()
    action = request.form.get("action", "")
    if action == "email":
        return _bulk_email(me)
    done = 0
    for raw in request.form.getlist("ids")[:200]:
        if raw.isdigit() and _apply(me, int(raw), action, quiet=True):
            done += 1
    flash(f"Done for {done} of {len(request.form.getlist('ids'))}: {action.replace('_', ' ')}.")
    return redirect(request.referrer or url_for("admin.customers"))


@bp.route("/where")
@role_required(db.ROLE_ADMIN)
def where():
    """Where people join and log in from: a map and a table by state and country (Super Admin, or a Matchmaker
    the Super Admin has allowed)."""
    me = current_user()
    if not can_geo(me):
        abort(403)
    days = request.args.get("days", default=30, type=int)
    days = days if days in (1, 7, 30, 365) else 30
    from datetime import timedelta
    since = db.now() - timedelta(days=days)
    places = db.query("SELECT COALESCE(region, 'Unknown') AS region, COALESCE(country, 'Unknown') AS country, "
                      "COUNT(*) AS n, COUNT(DISTINCT user_id) AS people FROM pk_login_events WHERE created_at >= ? "
                      "GROUP BY region, country ORDER BY n DESC LIMIT 60", (since,))
    # D106: one point per place and kind - Regional Manager, State Coordinator, Matchmaker, Super Admin, member -
    # each drawn in its own colour (legend beside the map)
    kind = "CASE WHEN u.role >= 3 THEN 'super' WHEN u.role = 2 AND u.staff_level = 'region' THEN 'rm' WHEN u.role = 2 AND u.staff_level = 'state' THEN 'sc' WHEN u.role = 2 THEN 'mm' ELSE 'member' END"
    points = db.query("SELECT e.city, e.region, e.latitude, e.longitude, " + kind + " AS kind, "
                      "COUNT(*) AS n, COUNT(DISTINCT e.user_id) AS people FROM pk_login_events e "
                      "JOIN pk_users u ON u.id = e.user_id WHERE e.created_at >= ? AND e.latitude IS NOT NULL "
                      "GROUP BY e.city, e.region, e.latitude, e.longitude, " + kind + " "
                      "ORDER BY n DESC LIMIT 800", (since,))
    totals = db.query("SELECT SUM(CASE WHEN event_type = 'login' THEN 1 ELSE 0 END) AS logins, "
                      "SUM(CASE WHEN event_type = 'signup' THEN 1 ELSE 0 END) AS signups, "
                      "COUNT(DISTINCT user_id) AS people FROM pk_login_events WHERE created_at >= ?", (since,), one=True)
    pts = [{"city": p["city"], "region": p["region"], "lat": float(p["latitude"]), "lng": float(p["longitude"]),
            "n": p["n"], "people": p["people"], "kind": p["kind"]} for p in points]
    counts = {}
    for p in pts:
        counts[p["kind"]] = counts.get(p["kind"], 0) + p["people"]
    return render_template("admin/where.html", places=places, points=pts, totals=totals, days=days, counts=counts)


@bp.route("/where/people")
@role_required(db.ROLE_ADMIN)
def where_people():
    """Who logged in from one state / country in the chosen period, newest first. Each ID opens the profile."""
    me = current_user()
    if not can_geo(me):
        abort(403)
    days = request.args.get("days", default=30, type=int)
    days = days if days in (1, 7, 30, 365) else 30
    region, country = request.args.get("region", ""), request.args.get("country", "")
    from datetime import timedelta
    since = db.now() - timedelta(days=days)
    rows = db.query("SELECT u.id, u.email, u.role, u.plan, p.first_name, p.last_name, "
                    "COUNT(*) AS n, MAX(e.created_at) AS last_at, MAX(e.city) AS city, "
                    "SUM(CASE WHEN e.event_type = 'signup' THEN 1 ELSE 0 END) AS signups "
                    "FROM pk_login_events e JOIN pk_users u ON u.id = e.user_id "
                    "LEFT JOIN pk_profiles p ON p.user_id = u.id "
                    "WHERE e.created_at >= ? AND COALESCE(e.region, 'Unknown') = ? AND COALESCE(e.country, 'Unknown') = ? "
                    "GROUP BY u.id, u.email, u.role, u.plan, p.first_name, p.last_name ORDER BY last_at DESC LIMIT 500",
                    (since, region, country))
    return render_template("admin/where_people.html", rows=rows, region=region, country=country, days=days)


# ---------- admin team by area (one tab per state) ----------
@bp.route("/team")
@role_required(db.ROLE_ADMIN)
def team():
    states = db.query("SELECT p.state, COUNT(*) AS n FROM pk_users u JOIN pk_profiles p ON p.user_id = u.id "
                      "WHERE u.role >= ? AND p.state IS NOT NULL GROUP BY p.state ORDER BY p.state", (db.ROLE_ADMIN,))
    pick = request.args.get("state") or (states[0]["state"] if states else "")
    rows = db.query("SELECT u.id, u.email, u.role, u.is_active, u.last_login_at, p.first_name, p.last_name, p.city, "
                    "(SELECT COUNT(*) FROM pk_users m WHERE m.admin_id = u.id) AS n_members "
                    "FROM pk_users u JOIN pk_profiles p ON p.user_id = u.id "
                    "WHERE u.role >= ? AND p.state = ? ORDER BY p.city, p.first_name", (db.ROLE_ADMIN, pick))
    total = db.scalar("SELECT COUNT(*) AS n FROM pk_users WHERE role >= ?", (db.ROLE_ADMIN,))
    return render_template("admin/team.html", states=states, pick=pick, rows=rows, total=total)


def _suspend(uid, off: bool):
    db.execute("UPDATE pk_users SET is_active = ?, session_version = session_version + 1 WHERE id = ?",
               (0 if off else 1, uid))


def _apply(me, uid: int, action: str, quiet: bool = False) -> bool:
    """One action on one account. Returns True when done. Rules: never on yourself, only on accounts below
    your own level; role changes and the location-search permission are Super Admin only."""
    target = db.query("SELECT * FROM pk_users WHERE id = ?", (uid,), one=True)
    if not target or uid == me["id"] or target["role"] >= me["role"]:
        if quiet:
            return False
        abort(404 if not target or uid == me["id"] else 403)
    from app.services import assign
    super_only = ("make_admin", "remove_admin", "geo_on", "geo_off")
    if action in super_only and me["role"] < db.ROLE_SUPER:
        if quiet:
            return False
        abort(403)
    if action == "suspend":
        _suspend(uid, True)
        if target["role"] == db.ROLE_ADMIN:
            assign.move_members_of(uid)
    elif action == "reactivate":
        _suspend(uid, False)
    elif action in ("make_admin", "remove_admin"):
        db.execute("UPDATE pk_users SET role = ?, can_geo = 0, session_version = session_version + 1 WHERE id = ?",
                   (db.ROLE_ADMIN if action == "make_admin" else db.ROLE_MEMBER, uid))
        if action == "remove_admin":
            assign.move_members_of(uid)
            assign.assign(uid, force=True)
        else:
            db.execute("UPDATE pk_users SET admin_id = NULL WHERE id = ?", (uid,))   # Matchmakers are not looked after
    elif action in ("geo_on", "geo_off"):
        if target["role"] != db.ROLE_ADMIN:
            return False if quiet else abort(400)
        db.execute("UPDATE pk_users SET can_geo = ? WHERE id = ?", (1 if action == "geo_on" else 0, uid))
    else:
        if quiet:
            return False
        abort(404)
    security.audit(action, uid)
    return True


@bp.route("/members/<int:uid>/<action>", methods=["POST"])
@role_required(db.ROLE_ADMIN)
def member_action(uid, action):
    _apply(current_user(), uid, action)
    flash(f"Done: {action.replace('_', ' ')} for {members.ref(uid)}.")
    return redirect(request.referrer or url_for("admin.member_list"))


@bp.route("/left")
@role_required(db.ROLE_SUPER)
def departed():
    """Private history of members who left (Super Admin only). No names, photos or messages are kept."""
    rows = db.query("SELECT d.*, a.email AS admin_email, (SELECT u.id FROM pk_users u WHERE u.returned_from = d.id "
                    "LIMIT 1) AS back_id FROM pk_departed d LEFT JOIN pk_users a ON a.id = d.former_admin_id "
                    "ORDER BY d.id DESC LIMIT 300")
    reasons = db.query("SELECT COALESCE(reason, 'Not given') AS reason, COUNT(*) AS n FROM pk_departed "
                       "GROUP BY reason ORDER BY n DESC")
    return render_template("admin/departed.html", rows=rows, reasons=reasons)


@bp.route("/audit")
@role_required(db.ROLE_SUPER)
def audit():
    rows = db.query("SELECT a.*, u.email AS actor_email FROM pk_audit a LEFT JOIN pk_users u ON u.id = a.actor_id "
                    "ORDER BY a.id DESC LIMIT 200")
    return render_template("admin/audit.html", rows=rows)


@bp.route("/photo/<int:pid>")
@role_required(db.ROLE_ADMIN)
def photo(pid):
    ph = db.query("SELECT data FROM pk_photos WHERE id = ?", (pid,), one=True)
    if not ph:
        abort(404)
    return Response(bytes(ph["data"]), mimetype="image/jpeg", headers={"Cache-Control": "private, no-store"})


# ---------- who looks after whom ----------
def looks_after(me, uid: int) -> bool:
    """D85/D89: the Super Admin looks after everyone; a Regional Manager or State Coordinator every family in their
    region or state; a Matchmaker only the families assigned to him or her."""
    if me["id"] == uid:
        return False
    if me["role"] >= db.ROLE_SUPER:
        return True
    if me["role"] != db.ROLE_ADMIN:
        return False
    return db.scalar("SELECT admin_id FROM pk_users WHERE id = ?", (uid,)) == me["id"] or org.covers(me, uid)


can_call = looks_after          # calls follow the same rule


# ---------- verification panel: "we saw it with our own eyes" (D86) ----------
def _no_numbers(note: str) -> str:
    """Keep document numbers out of the note: any word of 5+ letters/digits that has a digit in it is hidden."""
    import re
    return re.sub(r"\b(?=[A-Za-z0-9-]*\d)[A-Za-z0-9-]{5,}\b", "•••", note)[:300]


@bp.route("/check/<int:uid>", methods=["POST"])
@role_required(db.ROLE_ADMIN)
def check(uid):
    """Tick (or untick) one item in the verification panel on a profile."""
    me = current_user()
    item, action = request.form.get("item", ""), request.form.get("action", "seen")
    if item not in members.CHECK_NAMES or not db.query("SELECT id FROM pk_users WHERE id = ? AND role = 1", (uid,), one=True):
        abort(404)
    if not looks_after(me, uid):
        abort(403)
    name = members.CHECK_NAMES[item]
    db.execute("DELETE FROM pk_checks WHERE member_id = ? AND item = ?", (uid, item))
    if action == "undo":
        text = f"Verification removed: {name}."
        flash(f"{name}: tick removed.")
    else:
        note = _no_numbers((request.form.get("note") or "").strip())
        db.execute("INSERT INTO pk_checks (member_id, item, note, checked_by, checked_at) VALUES (?, ?, ?, ?, ?)",
                   (uid, item, note or None, me["id"], db.now()))
        text = f"Seen with our own eyes: {name}." + (f" Note: {note}" if note else "")
        notify.add(uid, f"PKBS checked your {name.lower()}. A tick now shows on your profile.",
                   url_for("profile.view", uid=uid))
        flash(f"{name}: ticked as seen with your own eyes. Nothing was saved except the tick.")
    db.execute("INSERT INTO pk_member_log (member_id, author_id, kind, body, created_at) VALUES (?, ?, 'note', ?, ?)",
               (uid, me["id"], text, db.now()))
    security.audit("check_" + ("undo" if action == "undo" else "seen"), uid, text)
    if members.refresh_cleared(uid, may_close=(action == "undo"), by=me) and action != "undo":
        flash("All checks and the home visit are done: this family can now use PKBS.")
    elif action != "undo" and (who := members.awaiting_signoff(uid)):
        flash(f"All checks done - sent to the {who} to approve this family (they see it when they log in).")
    return redirect(url_for("profile.view", uid=uid) + "#checks")


@bp.route("/visit-fee/<int:uid>", methods=["POST"])
@role_required(db.ROLE_ADMIN)
def visit_fee(uid):
    """D87: set this family's own home-visit fee (0 = free), go back to the site amount, or mark it paid in person."""
    me = current_user()
    if not db.query("SELECT id FROM pk_users WHERE id = ? AND role = 1", (uid,), one=True):
        abort(404)
    if not looks_after(me, uid):
        abort(403)
    action = request.form.get("action", "")
    if action == "paid":
        how = (request.form.get("how") or "in person").strip()[:40]
        db.execute("UPDATE pk_users SET visit_paid_at = ? WHERE id = ?", (db.now(), uid))
        text = f"Home-visit fee marked paid ({how})."
    elif action == "default":
        db.execute("UPDATE pk_users SET visit_fee = NULL WHERE id = ?", (uid,))
        text = f"Home-visit fee back to the site amount (${members.visit_fee(uid)})."
    elif (request.form.get("fee") or "").strip().isdigit() and int(request.form["fee"]) <= 5000:
        fee = int(request.form["fee"])
        if me["role"] >= db.ROLE_SUPER:
            db.execute("UPDATE pk_users SET visit_fee = ? WHERE id = ?", (fee, uid))
            text = f"Home-visit fee for this family set to ${fee}."
        else:                                    # D88/D91: a matchmaker asks; coordinator / manager / Super Admin decides
            note = (request.form.get("note") or "").strip()[:1000]
            db.execute("DELETE FROM pk_requests WHERE member_id = ? AND kind = 'visit_fee' AND status = 'pending'", (uid,))
            db.execute("INSERT INTO pk_requests (member_id, kind, amount, note, asked_by, asked_at) VALUES (?, 'visit_fee', ?, ?, ?, ?)",
                       (uid, fee, note or None, me["id"], db.now()))
            text = f"Asked for approval: this family's home-visit fee ${fee}." + (f" Note: {note}" if note else "")
            org.advance_requests()                      # D91: goes to the State Coordinator, or up if vacant
    else:
        flash("Please type the fee in whole dollars (0 for free).")
        return redirect(url_for("profile.view", uid=uid) + "#checks")
    db.execute("INSERT INTO pk_member_log (member_id, author_id, kind, body, created_at) VALUES (?, ?, 'note', ?, ?)",
               (uid, me["id"], text, db.now()))
    security.audit("visit_fee", uid, text)
    flash(text)
    return redirect(url_for("profile.view", uid=uid) + "#checks")


@bp.route("/call/<int:uid>", methods=["POST"])
@role_required(db.ROLE_ADMIN)
def call(uid):
    """Start a call with one person and open the call room (the button opens it in a new tab)."""
    me = current_user()
    kind = request.form.get("kind", "video")
    target = db.query("SELECT id FROM pk_users WHERE id = ? AND is_active = 1", (uid,), one=True)
    if kind not in calls.KINDS or not target or uid == me["id"]:
        abort(404)
    if not can_call(me, uid):
        abort(403)
    return redirect(calls.url(calls.start(me, uid, kind)))


@bp.route("/calls")
@role_required(db.ROLE_ADMIN)
def call_list():
    """Recent calls: a matchmaker sees their own, the Super Admin sees everyone's."""
    me = current_user()
    where, params = ("", ()) if me["role"] >= db.ROLE_SUPER else ("WHERE c.caller_id = ?", (me["id"],))
    rows = db.query("SELECT c.*, pm.first_name AS member_name, pc.first_name AS caller_name FROM pk_calls c "
                    "LEFT JOIN pk_profiles pm ON pm.user_id = c.member_id "
                    f"LEFT JOIN pk_profiles pc ON pc.user_id = c.caller_id {where} ORDER BY c.id DESC LIMIT 100", params)
    for r in rows:
        r["ref"] = members.ref(r["member_id"])
        r["open"] = calls.is_open(r)
        r["url"] = calls.url(r)
    return render_template("admin/calls.html", rows=rows)


@bp.route("/calls/<int:cid>/end", methods=["POST"])
@role_required(db.ROLE_ADMIN)
def end_call(cid):
    me = current_user()
    c = calls.get(cid)
    if not c or (c["caller_id"] != me["id"] and me["role"] < db.ROLE_SUPER):
        abort(404)
    calls.end(cid)
    flash("Call ended. The Join bar is gone for them.")
    return redirect(request.referrer or url_for("admin.call_list"))


# ---------- private customer log (matchmakers and the Super Admin only; the customer never sees it) ----------
LOG_KINDS = {"visit": "Home visit", "call": "Call", "note": "Note", "concern": "Concern",
             "escalate": "Ask Super Admin to validate"}


def member_log(uid: int) -> list:
    rows = db.query("SELECT l.*, p.first_name AS author_name, u.email AS author_email FROM pk_member_log l "
                    "LEFT JOIN pk_users u ON u.id = l.author_id LEFT JOIN pk_profiles p ON p.user_id = l.author_id "
                    "WHERE l.member_id = ? ORDER BY l.id DESC", (uid,))
    for r in rows:
        r["label"] = LOG_KINDS.get(r["kind"], r["kind"])
    return rows


@bp.route("/log/<int:uid>", methods=["POST"])
@role_required(db.ROLE_ADMIN)
def add_log(uid):
    """Add one entry to a customer's private log. Entries are kept as written (no editing), so the story stays honest."""
    me = current_user()
    body = (request.form.get("body") or "").strip()[:4000]
    kind = request.form.get("kind", "note")
    if kind not in LOG_KINDS or not db.query("SELECT 1 AS x FROM pk_users WHERE id = ?", (uid,), one=True) or uid == me["id"]:
        abort(404)
    if body:
        db.execute("INSERT INTO pk_member_log (member_id, author_id, kind, body, created_at) VALUES (?, ?, ?, ?, ?)",
                   (uid, me["id"], kind, body, db.now()))
        security.audit("log_" + kind, uid)
        flash("Sent to the Super Admin to validate." if kind == "escalate" else "Saved in the customer log.")
    return redirect(url_for("profile.view", uid=uid) + "#log")


# ---------- Premium given by hand (Super Admin, D74) ----------
PAID_BY = ["Zelle", "Cash", "Check", "Card", "Bank transfer", "Free / gift"]


@bp.route("/premium/<int:uid>", methods=["POST"])
@role_required(db.ROLE_SUPER)
def give_premium(uid):
    """After a family pays PKBS directly (Zelle, cash, check...), the Super Admin turns on Premium for 3, 6 or 12
    months, or takes it away. Extends from the current end date if Premium is still running.
    Written to the customer log and the audit log; the member gets a bell and an email."""
    from datetime import date as _date, datetime as _dt
    me = current_user()
    u = db.query("SELECT id, email, role, plan, plan_until FROM pk_users WHERE id = ?", (uid,), one=True)
    if not u or u["role"] != db.ROLE_MEMBER:
        abort(404)
    action = request.form.get("months", "")
    paid_by = request.form.get("paid_by", "")
    note = (request.form.get("note") or "").strip()[:300]
    if action == "remove":
        db.execute("UPDATE pk_users SET plan = 'free', plan_until = NULL WHERE id = ?", (uid,))
        text = "Premium taken away by the Super Admin." + (f" Note: {note}" if note else "")
        flash("Premium removed.")
    elif action in ("3", "6", "12") and paid_by in PAID_BY:
        start = _date.today()
        until = u["plan_until"]
        if isinstance(until, str):
            until = _dt.fromisoformat(until)
        if u["plan"] == "premium" and until and until.date() > start:
            start = until.date()                                  # still running: add the months on top
        end = members_months(start, int(action))
        db.execute("UPDATE pk_users SET plan = 'premium', plan_until = ? WHERE id = ?",
                   (_dt.combine(end, _dt.min.time()), uid))
        text = f"Premium {action} months given by the Super Admin, until {end:%d %b %Y}. Paid by {paid_by}." + \
               (f" Note: {note}" if note else "")
        notify.add(uid, f"Your Premium is on until {end:%d %b %Y}. Thank you!", url_for("main.dashboard"))
        mailer.send(u["email"], "Your PKBS Premium is on", "premium_given", until=f"{end:%d %B %Y}",
                    link=url_for("main.dashboard", _external=True))
        flash(f"Premium on until {end:%d %b %Y}.")
    else:
        flash("Please choose how many months and how they paid.")
        return redirect(url_for("profile.view", uid=uid) + "#premium")
    db.execute("INSERT INTO pk_member_log (member_id, author_id, kind, body, created_at) VALUES (?, ?, 'note', ?, ?)",
               (uid, me["id"], text, db.now()))
    security.audit("premium_" + ("remove" if action == "remove" else action + "m"), uid, text)
    return redirect(url_for("profile.view", uid=uid) + "#premium")


@bp.route("/spotlight/<int:uid>", methods=["POST"])
@role_required(db.ROLE_SUPER)
def spotlight(uid):
    """Profile boost (D76): the Super Admin puts a member's profile first in matches and search for 7, 15 or
    30 days (after they pay PKBS), or ends it. Logged like Premium."""
    from datetime import datetime as _dt, timedelta
    me = current_user()
    u = db.query("SELECT id, role FROM pk_users WHERE id = ?", (uid,), one=True)
    if not u or u["role"] != db.ROLE_MEMBER:
        abort(404)
    days = request.form.get("days", "")
    paid_by = request.form.get("paid_by", "")
    if days == "end":
        db.execute("UPDATE pk_users SET boost_until = NULL WHERE id = ?", (uid,))
        text = "Spotlight ended by the Super Admin."
        flash("Spotlight ended.")
    elif days in ("7", "15", "30") and paid_by in PAID_BY:
        end = _dt.now() + timedelta(days=int(days))
        db.execute("UPDATE pk_users SET boost_until = ? WHERE id = ?", (end.replace(microsecond=0), uid))
        text = f"Spotlight for {days} days, until {end:%d %b %Y}. Paid by {paid_by}."
        notify.add(uid, f"Your profile is in the spotlight until {end:%d %b %Y}: it shows first in matches and search.",
                   url_for("main.dashboard"))
        flash(f"Spotlight on until {end:%d %b %Y}.")
    else:
        flash("Please choose how many days and how they paid.")
        return redirect(url_for("profile.view", uid=uid) + "#premium")
    db.execute("INSERT INTO pk_member_log (member_id, author_id, kind, body, created_at) VALUES (?, ?, 'note', ?, ?)",
               (uid, me["id"], text, db.now()))
    security.audit("spotlight_" + days, uid, text)
    return redirect(url_for("profile.view", uid=uid) + "#premium")


def members_months(start, months: int):
    """The same day `months` later (end of month when that day does not exist)."""
    import calendar
    y, m = divmod(start.month - 1 + months, 12)
    y, m = start.year + y, m + 1
    return start.replace(year=y, month=m, day=min(start.day, calendar.monthrange(y, m)[1]))


@bp.route("/escalations")
@role_required(db.ROLE_SUPER)
def escalations():
    """Super Admin queue: customers a matchmaker asked to be validated again."""
    rows = db.query("SELECT l.*, p.first_name AS author_name, pm.first_name AS member_name FROM pk_member_log l "
                    "LEFT JOIN pk_profiles p ON p.user_id = l.author_id "
                    "LEFT JOIN pk_profiles pm ON pm.user_id = l.member_id "
                    "WHERE l.kind = 'escalate' ORDER BY (l.resolved_at IS NULL) DESC, l.id DESC LIMIT 200")
    for r in rows:
        r["ref"] = members.ref(r["member_id"])
    return render_template("admin/escalations.html", rows=rows)


@bp.route("/log/<int:lid>/resolve", methods=["POST"])
@role_required(db.ROLE_SUPER)
def resolve_log(lid):
    row = db.query("SELECT * FROM pk_member_log WHERE id = ? AND kind = 'escalate'", (lid,), one=True)
    if not row:
        abort(404)
    db.execute("UPDATE pk_member_log SET resolved_at = ?, resolved_by = ? WHERE id = ? AND resolved_at IS NULL",
               (db.now(), current_user()["id"], lid))
    security.audit("validated", row["member_id"])
    flash("Marked as checked. Add a log entry with what you found.")
    return redirect(request.referrer or url_for("admin.escalations"))


# ---------- My work: each matchmaker's own page with charts (the Super Admin can open anyone's) ----------
STAGES = [  # (key, label, colour, SQL condition on u / p, customer-search link filters)
    ("draft", "Not started yet", "#c9a15a", "u.is_active = 1 AND p.status = 'draft'", {"status": "draft"}),
    ("pending", "Waiting for check", "#b8441f", "u.is_active = 1 AND p.status = 'pending'", {"status": "pending"}),
    ("rejected", "Sent back to fix", "#d4793f", "u.is_active = 1 AND p.status = 'rejected'", {"status": "rejected"}),
    ("live", "Live and verified", "#2f5a2a", "u.is_active = 1 AND p.status = 'approved' AND p.hidden = 0",
     {"status": "approved", "account": "active"}),
    ("hidden", "Hidden by themselves", "#173f3f", "u.is_active = 1 AND p.hidden = 1", {"account": "hidden"}),
    ("off", "Deactivated", "#7d1f2c", "u.is_active = 0", {"account": "deactivated"}),
]


MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
SERIES = [  # what is counted each month in the stacked bars: (label, colour, SQL with {who} and the date column)
    ("New customers", "#c9a15a", "SELECT COUNT(*) AS n FROM pk_users WHERE role = 1 AND admin_id {who} AND created_at >= ? AND created_at < ?"),
    ("Profiles approved", "#2f5a2a", "SELECT COUNT(*) AS n FROM pk_audit WHERE action = 'profile_approve' AND actor_id {who} AND created_at >= ? AND created_at < ?"),
    ("Photos checked", "#173f3f", "SELECT COUNT(*) AS n FROM pk_audit WHERE action LIKE 'photo_%' AND actor_id {who} AND created_at >= ? AND created_at < ?"),
    ("Home visits", "#7d1f2c", "SELECT COUNT(*) AS n FROM pk_member_log WHERE kind = 'visit' AND author_id {who} AND created_at >= ? AND created_at < ?"),
    ("Calls", "#b8441f", "SELECT COUNT(*) AS n FROM pk_calls WHERE caller_id {who} AND created_at >= ? AND created_at < ?"),
]


def _month_start(text: str, fallback):
    try:
        y, m = (int(x) for x in text.split("-")[:2])
        return fallback.replace(year=y, month=m, day=1) if 1 <= m <= 12 and 2000 <= y <= 2100 else fallback
    except ValueError:
        return fallback


def _add_months(d, k):
    m = d.month - 1 + k
    return d.replace(year=d.year + m // 12, month=m % 12 + 1, day=1)


@bp.route("/my-work")
@role_required(db.ROLE_ADMIN)
def my_work():
    """One matchmaker's page, or for the Super Admin all matchmakers together (pick one to see theirs).
    Date range by month (default: the last 6 months). Every slice and number opens the matching list."""
    me = current_user()
    who = me if me["role"] < db.ROLE_SUPER else None             # None = all matchmakers together
    if me["role"] >= db.ROLE_SUPER and request.args.get("admin", "").isdigit():
        who = db.query("SELECT * FROM pk_users WHERE id = ? AND role >= 2", (int(request.args["admin"]),), one=True)
    if who:
        w_sql, w_par = "= ?", [who["id"]]
    else:
        w_sql, w_par = "IN (SELECT id FROM pk_users WHERE role >= 2)", []
    n = lambda q, *a: db.scalar(q, a) or 0  # noqa: E731

    this_month = db.now().date().replace(day=1)
    start = _month_start(request.args.get("from", ""), _add_months(this_month, -5))
    last = _month_start(request.args.get("to", ""), this_month)
    if last < start:
        start, last = last, start
    if (last.year - start.year) * 12 + last.month - start.month > 23:              # at most 24 months on one chart
        start = _add_months(last, -23)
    end = _add_months(last, 1)

    # customers by stage (now, not limited by dates)
    base = f"FROM pk_users u JOIN pk_profiles p ON p.user_id = u.id WHERE u.role = 1 AND u.admin_id {w_sql}"
    link_who = {"admin": who["id"]} if who else {}
    parts = [{"key": key, "label": label, "colour": colour, "n": n(f"SELECT COUNT(*) AS n {base} AND {cond}", *w_par),
              "url": url_for("admin.customers", **link_who, **link)} for key, label, colour, cond, link in STAGES]
    stages = charts.pie(parts)
    total = sum(x["n"] for x in stages)
    removed = n(f"SELECT COUNT(*) AS n FROM pk_departed WHERE former_admin_id {w_sql}", *w_par)

    # work done in the date range
    rng = [start.isoformat(), end.isoformat()]
    def cnt(sql):
        return n(sql.format(who=w_sql), *w_par, *rng)
    work = [
        ("Profiles approved", cnt("SELECT COUNT(*) AS n FROM pk_audit WHERE action = 'profile_approve' AND actor_id {who} AND created_at >= ? AND created_at < ?"), "#2f5a2a", url_for("admin.profiles")),
        ("Profiles sent back", cnt("SELECT COUNT(*) AS n FROM pk_audit WHERE action = 'profile_reject' AND actor_id {who} AND created_at >= ? AND created_at < ?"), "#d4793f", url_for("admin.customers", status="rejected", **link_who)),
        ("Photos checked", cnt("SELECT COUNT(*) AS n FROM pk_audit WHERE action LIKE 'photo_%' AND actor_id {who} AND created_at >= ? AND created_at < ?"), "#173f3f", url_for("admin.photos")),
        ("Home visits written", cnt("SELECT COUNT(*) AS n FROM pk_member_log WHERE kind = 'visit' AND author_id {who} AND created_at >= ? AND created_at < ?"), "#7d1f2c", None),
        ("Calls made", cnt("SELECT COUNT(*) AS n FROM pk_calls WHERE caller_id {who} AND created_at >= ? AND created_at < ?"), "#b8441f", url_for("admin.call_list")),
        ("Notes and concerns", cnt("SELECT COUNT(*) AS n FROM pk_member_log WHERE kind IN ('note','concern','call') AND author_id {who} AND created_at >= ? AND created_at < ?"), "#c9a15a", None),
        ("Asked Super Admin to validate", cnt("SELECT COUNT(*) AS n FROM pk_member_log WHERE kind = 'escalate' AND author_id {who} AND created_at >= ? AND created_at < ?"), "#5a1420", url_for("admin.escalations") if me["role"] >= db.ROLE_SUPER else None),
    ]
    top = max([w[1] for w in work] + [1])

    todo = {
        "check": next(x["n"] for x in stages if x["key"] == "pending"),
        "not_started": next(x["n"] for x in stages if x["key"] == "draft"),
        "waiting_super": n(f"SELECT COUNT(*) AS n FROM pk_member_log WHERE kind = 'escalate' AND resolved_at IS NULL "
                           f"AND author_id {w_sql}", *w_par),
        "reports": n(f"SELECT COUNT(*) AS n FROM pk_reports r JOIN pk_users u ON u.id = r.target_id "
                     f"WHERE r.status = 'open' AND u.admin_id {w_sql}", *w_par),
    }

    # month by month, stacked. D163: one grouped query per series for the whole range (was one per series per month)
    month_key = "SUBSTR(CAST(created_at AS CHAR), 1, 7)"
    per = []
    for _l, _c, sql in SERIES:
        q = sql.format(who=w_sql).replace("SELECT COUNT(*) AS n", f"SELECT {month_key} AS m, COUNT(*) AS n", 1)
        per.append({str(r["m"]): int(r["n"] or 0) for r in db.query(f"{q} GROUP BY {month_key}", (*w_par, *rng))})
    months, m = [], start
    while m < end:
        key = f"{m.year:04d}-{m.month:02d}"
        vals = [x.get(key, 0) for x in per]
        months.append({"label": f"{MONTHS[m.month - 1]} {str(m.year)[2:]}", "vals": vals, "sum": sum(vals)})
        m = _add_months(m, 1)
    mtop = max([x["sum"] for x in months] + [1])

    if who:
        name = db.scalar("SELECT first_name FROM pk_profiles WHERE user_id = ?", (who["id"],)) or who["email"]
        place = db.query("SELECT city, state FROM pk_profiles WHERE user_id = ?", (who["id"],), one=True) or {}
    else:
        name, place = "All matchmakers", {}
    team = db.query("SELECT u.id, p.first_name, p.state FROM pk_users u LEFT JOIN pk_profiles p ON p.user_id = u.id "
                    "WHERE u.role = 2 ORDER BY p.state, p.first_name") if me["role"] >= db.ROLE_SUPER else []
    leaders = []
    if me["role"] >= db.ROLE_SUPER and not who:                # Super Admin: who did the most in this range
        leaders = db.query(
            "SELECT u.id, p.first_name, p.state, "
            "(SELECT COUNT(*) FROM pk_audit a WHERE a.actor_id = u.id AND a.action = 'profile_approve' AND a.created_at >= ? AND a.created_at < ?) AS approved, "
            "(SELECT COUNT(*) FROM pk_member_log l WHERE l.author_id = u.id AND l.kind = 'visit' AND l.created_at >= ? AND l.created_at < ?) AS visits, "
            "(SELECT COUNT(*) FROM pk_users c WHERE c.admin_id = u.id AND c.role = 1) AS customers "
            "FROM pk_users u LEFT JOIN pk_profiles p ON p.user_id = u.id WHERE u.role = 2 "
            "ORDER BY approved DESC, visits DESC, customers DESC LIMIT 10", rng + rng)
    return render_template("admin/my_work.html", who=who, name=name, place=place, stages=stages, total=total,
                           removed=removed, work=work, top=top, todo=todo, months=months, mtop=mtop, team=team,
                           series=SERIES, leaders=leaders, start=start, last=last,
                           f_from=start.strftime("%Y-%m"), f_to=last.strftime("%Y-%m"))


# ---------- personal emails, from PKBS <contact@pkbs.com> (matchmakers and the Super Admin) ----------
def _send_personal(me, uid: int, subject: str, message: str) -> bool:
    """Emails one person and writes it into their private log. Matchmakers email customers;
    the Super Admin can also email matchmakers. Never yourself."""
    target = db.query("SELECT email, role FROM pk_users WHERE id = ?", (uid,), one=True)
    if not target or uid == me["id"] or (target["role"] >= db.ROLE_ADMIN and me["role"] < db.ROLE_SUPER):
        return False
    sender = db.scalar("SELECT first_name FROM pk_profiles WHERE user_id = ?", (me["id"],)) or "PKBS team"
    mailer.send(target["email"], subject, "personal", message=message, sender=sender)
    db.execute("INSERT INTO pk_member_log (member_id, author_id, kind, body, created_at) VALUES (?, ?, 'note', ?, ?)",
               (uid, me["id"], f"Email sent: {subject}\n\n{message}"[:4000], db.now()))
    security.audit("email_sent", uid, subject)
    return True


def _email_fields():
    return (request.form.get("subject") or "").strip()[:150], (request.form.get("message") or "").strip()[:4000]


@bp.route("/email/<int:uid>", methods=["POST"])
@role_required(db.ROLE_ADMIN)
def email_member(uid):
    """Send email button on a profile."""
    subject, message = _email_fields()
    if not subject or not message:
        flash("Please write a subject and a message.")
        return redirect(url_for("profile.view", uid=uid) + "#email")
    if not _send_personal(current_user(), uid, subject, message):
        abort(404)
    flash("Email sent from PKBS. It is also in the customer log.")
    return redirect(url_for("profile.view", uid=uid) + "#log")


def _bulk_email(me):
    """Tick boxes + "Email the ticked people" on Find members and Matchmakers."""
    subject, message = _email_fields()
    ids = [int(x) for x in request.form.getlist("ids")[:200] if x.isdigit()]
    if not subject or not message or not ids:
        flash("Tick at least one person and write a subject and a message.")
        return redirect(request.referrer or url_for("admin.customers"))
    done = sum(1 for uid in ids if _send_personal(me, uid, subject, message))
    flash(f"Email sent to {done} of {len(ids)} people.")
    return redirect(request.referrer or url_for("admin.customers"))


# ---------- D88/D91/D102: "Your approval" - State Coordinator -> Regional Manager -> Super Admin ----------
REQUEST_KINDS = {"visit_fee": "Home-visit fee", "staff": "New staff post", "member_ok": "New family - approve after checks"}


def pending_requests() -> int:
    return db.scalar("SELECT COUNT(*) AS n FROM pk_requests WHERE status = 'pending'") or 0


@bp.route("/approvals", methods=["GET", "POST"])
@role_required(db.ROLE_ADMIN)
def approvals():
    """What the Matchmakers have asked for: read their note, set the amount, approve, decline or pass up.
    A State Coordinator sees requests from their state, a Regional Manager those passed up from their region,
    the Super Admin everything (D91)."""
    me = current_user()
    if me["role"] < db.ROLE_SUPER and not me.get("staff_level"):
        abort(403)
    if request.method == "POST":
        r = db.query("SELECT * FROM pk_requests WHERE id = ? AND status = 'pending'",
                     (int(request.form.get("rid", "0") or 0),), one=True)
        if not r:
            flash("That request was already decided.")
            return redirect(url_for("admin.approvals"))
        if not org.can_decide(me, r):
            abort(403)
        comment = (request.form.get("comment") or "").strip()[:1000]
        if comment:                                   # D102: every level can leave a comment on the request
            _request_comment(r, me, comment)
        if request.form.get("action") == "comment":
            flash("Comment saved.")
            return redirect(url_for("admin.approval_detail", rid=r["id"]))
        if request.form.get("action") == "up":
            stage = org.pass_up(r["id"])
            db.execute("INSERT INTO pk_member_log (member_id, author_id, kind, body, created_at) VALUES (?, ?, 'note', ?, ?)",
                       (r["member_id"], me["id"], f"Request passed up to the {org.STAGE_NAMES[stage]}.", db.now()))
            flash(f"Sent to the {org.STAGE_NAMES[stage]}.")
            return redirect(url_for("admin.approvals"))
        approve = request.form.get("action") == "approve"
        if approve and r["kind"] == "member_ok":        # D120: new family sign-off moves up its chain, then opens
            nxt = None if me["role"] >= db.ROLE_SUPER else org.next_staff_stage("member", org.level_stage(me))
            if nxt:
                db.execute("UPDATE pk_requests SET stage = ?, stage_at = ? WHERE id = ?", (nxt, db.now(), r["id"]))
                _request_comment(r, me, f"Approved - sent on to the {org.STAGE_NAMES[nxt]}.")
                d = org._decider(nxt, org.family_state(r["member_id"]))
                if d and d.get("id"):
                    notify.add(d["id"], "A new family is ready for your approval.", "/admin/approvals")
                flash(f"Approved - now waiting for the {org.STAGE_NAMES[nxt]}.")
                return redirect(url_for("admin.approvals"))
            if members.checks_needed(r["member_id"]):
                flash("A check was taken back meanwhile - this family is not ready yet.")
                return redirect(url_for("admin.approval_detail", rid=r["id"]))
            members.clear(r["member_id"])
        if approve and r["kind"] == "staff":            # D119: a staff post moves through its approval chain
            nxt = None if me["role"] >= db.ROLE_SUPER else org.next_staff_stage(r["proposed_level"] or "pedda", org.level_stage(me))
            if nxt:
                db.execute("UPDATE pk_requests SET stage = ?, stage_at = ? WHERE id = ?", (nxt, db.now(), r["id"]))
                _request_comment(r, me, f"Approved - sent on to the {org.STAGE_NAMES[nxt]}.")
                d = org._decider(nxt, org.family_state(r["member_id"]))
                if d and d.get("id"):
                    notify.add(d["id"], "A new staff post needs your approval.", "/admin/approvals")
                flash(f"Approved - now waiting for the {org.STAGE_NAMES[nxt]}.")
                return redirect(url_for("admin.approvals"))
            problem = _apply_staff_post(r["member_id"], r["proposed_level"], r["proposed_area"], me)
            if problem:
                flash(problem)
                return redirect(url_for("admin.approval_detail", rid=r["id"]))
        amount = (request.form.get("amount") or "").strip()
        if r["kind"] in ("staff", "member_ok"):
            amount = "0"
        if approve and (not amount.isdigit() or int(amount) > 5000):
            flash("Please type the amount in whole dollars (0 for free).")
            return redirect(url_for("admin.approval_detail", rid=r["id"]))
        reply = (request.form.get("reply") or "").strip()[:500]
        amt = int(amount) if approve else None
        db.execute("UPDATE pk_requests SET status = ?, decided_by = ?, decided_at = ?, decided_amount = ?, reply = ? "
                   "WHERE id = ?", ("approved" if approve else "declined", me["id"], db.now(), amt, reply or None, r["id"]))
        what = REQUEST_KINDS.get(r["kind"], r["kind"])
        if approve and r["kind"] == "visit_fee":
            db.execute("UPDATE pk_users SET visit_fee = ? WHERE id = ?", (amt, r["member_id"]))
        text = f"{org.title(me)} {'approved' if approve else 'declined'}: {what}" + (f" ${amt}" if approve else "") + \
               "." + (f" Reply: {reply}" if reply else "")
        if r["member_id"]:
            db.execute("INSERT INTO pk_member_log (member_id, author_id, kind, body, created_at) VALUES (?, ?, 'note', ?, ?)",
                       (r["member_id"], me["id"], text, db.now()))
        if r["asked_by"]:
            notify.add(r["asked_by"], text[:200], url_for("profile.view", uid=r["member_id"]) if r["member_id"] else None)
        security.audit("request_" + ("approve" if approve else "decline"), r["member_id"], text)
        flash(text)
        return redirect(url_for("admin.approvals"))
    rows = db.query(
        "SELECT r.*, p.first_name, p.last_name, p.city, p.state, a.first_name AS asked_name, au.email AS asked_email "
        "FROM pk_requests r LEFT JOIN pk_profiles p ON p.user_id = r.member_id "
        "LEFT JOIN pk_profiles a ON a.user_id = r.asked_by LEFT JOIN pk_users au ON au.id = r.asked_by "
        "WHERE r.status = 'pending' ORDER BY r.asked_at")
    mine = {r["id"] for r in org.waiting_for(me)}
    rows = [r for r in rows if r["id"] in mine]
    _staff_rows([r["asked_by"] for r in rows])                  # D107: every asker in one query
    org.family_states([r["member_id"] for r in rows])
    talk = {}                                                # comments per request, one query for all
    ids = [r["member_id"] for r in rows if r["member_id"]]
    for k in range(0, len(ids), 500):
        part = ids[k:k + 500]
        for c in db.query(f"SELECT body FROM pk_member_log WHERE member_id IN ({','.join('?' * len(part))}) "
                          "AND body LIKE '[Request %'", tuple(part)):
            rid = c["body"][9:].split("]", 1)[0]
            talk[rid] = talk.get(rid, 0) + 1
    # D161: requests that reached the Super Admin stage stay listed (a vacant post sends them there), but the
    # Super Admin sees them as "You", never as "Super Admin".
    by_state = {}
    for r in rows:
        r["stage_name"] = org.STAGE_NAMES.get(r["stage"] or "state", "")
        r["ref"] = members.ref(r["member_id"]) if r["member_id"] else ""
        r["what"] = REQUEST_KINDS.get(r["kind"], r["kind"]) if r["kind"] != "staff" else \
            "Staff post: " + org.STAFF_POSTS.get(r.get("proposed_level") or "pedda", "") + (f" ({r['proposed_area']})" if r.get("proposed_area") else "")
        r["family_state"] = (org.family_state(r["member_id"]) if r["member_id"] else None) or "—"
        r["asked_title"] = _asker_title(r["asked_by"])
        r["asked_role"] = _asker_role(r["asked_by"])
        r["comments"] = talk.get(str(r["id"]), 0)
        st = by_state.setdefault(r["family_state"], {"state": r["family_state"], "n": 0, "oldest": r["asked_at"],
                                                      "stages": {}})
        st["n"] += 1
        st["stages"][r["stage_name"]] = st["stages"].get(r["stage_name"], 0) + 1
    done = db.query("SELECT r.*, p.first_name, p.last_name FROM pk_requests r LEFT JOIN pk_profiles p ON p.user_id = r.member_id "
                    "WHERE r.status <> 'pending' AND (? = 1 OR r.decided_by = ?) ORDER BY r.decided_at DESC LIMIT 20",
                    (1 if me["role"] >= db.ROLE_SUPER else 0, me["id"]))
    site_fee = int(db.scalar("SELECT visit_fee FROM pk_site_switch WHERE id = 1") or 0)
    pick = request.args.get("state")
    shown = [r for r in rows if not pick or r["family_state"] == pick]
    return render_template("admin/approvals.html", rows=shown, states=sorted(by_state.values(), key=lambda x: -x["n"]),
                           pick=pick, total=len(rows), done=done, kinds=REQUEST_KINDS, site_fee=site_fee,
                           hours=org.ESCALATE_HOURS, my_stage=org.STAGE_NAMES.get(org.level_stage(me) or "", ""))


# ---------- D102: one request on its own page: the family, every comment, and the decision ----------
def _staff_rows(ids) -> dict:
    """{id: row} with role, staff post, name and state - many people in one query, remembered for this page (D107)."""
    memo = org._memo("people")
    need = [i for i in {x for x in ids if x} if i not in memo]
    for k in range(0, len(need), 500):
        part = need[k:k + 500]
        for u in db.query("SELECT u.id, u.role, u.staff_level, u.staff_area, p.first_name, p.last_name, p.state FROM pk_users u "
                          f"LEFT JOIN pk_profiles p ON p.user_id = u.id WHERE u.id IN ({','.join('?' * len(part))})", tuple(part)):
            memo[u["id"]] = u
    return {i: memo[i] for i in ids if i in memo}


def _asker_title(uid):
    u = _staff_rows([uid]).get(uid) if uid else None
    if not u:
        return "—"
    return f"{u['first_name'] or ''} {u['last_name'] or ''}".strip() + f" ({org.title(u)})"


def _asker_role(uid) -> str:
    """D161: the role word for colouring: 'sc', 'rm', 'mm' (Matchmaker) or ''."""
    u = _staff_rows([uid]).get(uid) if uid else None
    if not u or u["role"] >= db.ROLE_SUPER:
        return ""
    return {"state": "sc", "region": "rm"}.get(u.get("staff_level"), "mm")


def _request_comment(r, me, text):
    """Comments are kept in the private customer log, tagged with the request number."""
    db.execute("INSERT INTO pk_member_log (member_id, author_id, kind, body, created_at) VALUES (?, ?, 'note', ?, ?)",
               (r["member_id"], me["id"], f"[Request {r['id']}] {org.title(me)}: {text}", db.now()))


def _request_comments(r):
    if not r["member_id"]:
        return []
    rows = db.query("SELECT l.body, l.created_at, p.first_name, p.last_name FROM pk_member_log l "
                    "LEFT JOIN pk_profiles p ON p.user_id = l.author_id WHERE l.member_id = ? AND l.body LIKE ? ORDER BY l.id",
                    (r["member_id"], f"[Request {r['id']}] %"))
    for c in rows:
        head, _, text = c["body"].partition(": ")
        c["who"] = f"{c['first_name'] or ''} {c['last_name'] or ''}".strip()
        c["title"] = head.replace(f"[Request {r['id']}] ", "")
        c["text"] = text
    return rows


@bp.route("/approvals/<int:rid>")
@role_required(db.ROLE_ADMIN)
def approval_detail(rid):
    me = current_user()
    r = db.query("SELECT * FROM pk_requests WHERE id = ?", (rid,), one=True)
    if not r:
        abort(404)
    if r["status"] == "pending" and not org.can_decide(me, r) and me["role"] < db.ROLE_SUPER:
        abort(403)
    p = members.profile(r["member_id"]) if r["member_id"] else None
    log = db.query("SELECT l.body, l.created_at, l.kind, a.first_name AS by_name FROM pk_member_log l "
                   "LEFT JOIN pk_profiles a ON a.user_id = l.author_id WHERE l.member_id = ? ORDER BY l.id DESC LIMIT 12",
                   (r["member_id"],)) if r["member_id"] else []
    site_fee = int(db.scalar("SELECT visit_fee FROM pk_site_switch WHERE id = 1") or 0)
    return render_template("admin/approval_detail.html", r=r, p=p, ref=members.ref(r["member_id"]) if p else "",
                           what=(REQUEST_KINDS.get(r["kind"], r["kind"]) if r["kind"] != "staff" else "Staff post: "
                                 + org.STAFF_POSTS.get(r.get("proposed_level") or "pedda", "")
                                 + (f" ({r['proposed_area']})" if r.get("proposed_area") else "")), asker=_asker_title(r["asked_by"]),
                           stage=org.STAGE_NAMES.get(r["stage"] or "state", ""), comments=_request_comments(r),
                           log=log, checks=members.checks_needed(r["member_id"]) if p else [], site_fee=site_fee,
                           decider=_asker_title(r["decided_by"]) if r["decided_by"] else None,
                           can_act=r["status"] == "pending" and org.can_decide(me, r))


# ---------- D89: team structure (Matchmaker -> State Coordinator -> Regional Manager -> Super Admin) ----------
@bp.route("/team-structure")
@role_required(db.ROLE_ADMIN)
def org_chart():
    """Everyone sees the structure: 4 regions, their states, who holds each post (or Vacant), and counts."""
    return render_template("admin/org.html", tree=org.tree(), mine=current_user().get("staff_area"))


def _apply_staff_post(uid, level, area, by):
    """D119: give the post once every approval is in. Returns a problem in words, or None."""
    level = None if level in (None, "", "pedda") else level
    t = db.query("SELECT id, role, email FROM pk_users WHERE id = ?", (uid,), one=True)
    if not t or t["role"] >= db.ROLE_SUPER:
        return "That account cannot be given a staff post."
    if level and (h := org.holder(level, area)) and h["id"] != uid:
        return f"{area} already has a {org.TITLES[level]} ({h['first_name'] or h['email']}). Change that person first."
    db.execute("UPDATE pk_users SET role = ?, staff_level = ?, staff_area = ?, staff_since = ? WHERE id = ?",
               (db.ROLE_ADMIN, level, area if level else None, db.now(), uid))
    text = f"{t['email']} is now {org.TITLES[level]}" + (f" for {area}" if level and area else "") + "."
    security.audit("staff_role", uid, text + f" (approved by {org.title(by)})")
    notify.add(uid, f"You are now {org.TITLES[level]}" + (f" for {area}" if level and area else "") + " on PKBS.", "/admin/")
    return None


@bp.route("/propose-staff/<int:uid>", methods=["POST"])
@role_required(db.ROLE_ADMIN)
def propose_staff(uid):
    """D119: propose someone for a staff post. It goes through the approvals the Super Admin ticked in Site Management
    (by default: Matchmaker = State Coordinator, then Regional Manager; State Coordinator / Regional Manager = Super
    Admin). The proposer's own level counts as their approval."""
    me = current_user()
    post = request.form.get("post")
    area = (request.form.get("area") or "").strip() or None
    if post not in org.STAFF_POSTS or (post == "state" and area not in org.US_STATES) or (post == "region" and area not in org.REGIONS):
        flash("Please choose the post, and the state or region for it.")
        return redirect(url_for("profile.view", uid=uid) + "#propose")
    if post != "pedda" and me["role"] < db.ROLE_SUPER and org.level_stage(me) != "region":
        abort(403)                                        # only a Regional Manager (or the Super Admin) proposes leaders
    nxt = None if me["role"] >= db.ROLE_SUPER else org.next_staff_stage(post, org.level_stage(me))
    if not nxt:
        problem = _apply_staff_post(uid, post, area, me)
        flash(problem or f"Done: now {org.STAFF_POSTS[post]}" + (f" for {area}" if area and post != "pedda" else "") + ".")
        return redirect(url_for("profile.view", uid=uid) + "#propose")
    db.execute("DELETE FROM pk_requests WHERE member_id = ? AND kind = 'staff' AND status = 'pending'", (uid,))
    db.execute("INSERT INTO pk_requests (member_id, kind, note, asked_by, asked_at, stage, stage_at, proposed_level, proposed_area) "
               "VALUES (?, 'staff', ?, ?, ?, ?, ?, ?, ?)",
               (uid, (request.form.get("note") or "").strip()[:1000] or f"Proposed as {org.STAFF_POSTS[post]}", me["id"], db.now(),
                nxt, db.now(), post, area if post != "pedda" else None))
    org.advance_requests()
    flash(f"Proposed as {org.STAFF_POSTS[post]} - now waiting for the {org.STAGE_NAMES[nxt]}.")
    return redirect(url_for("profile.view", uid=uid) + "#propose")


@bp.route("/team/appointments")
@portal_required("team")
def staff_appointments():
    """Team Portal (D119): every proposal for a staff post - who was proposed, for which post, by whom, where it is
    waiting now, and the decisions already made - plus the approvals each post needs."""
    me = current_user()
    rows = db.query("SELECT r.*, p.first_name, p.last_name, p.state FROM pk_requests r LEFT JOIN pk_profiles p ON p.user_id = r.member_id "
                    "WHERE r.kind = 'staff' ORDER BY r.asked_at DESC LIMIT 200")
    mine = org.area_states(me)                       # D120: only your own part of the tree (Super Admin: all)
    rows = [r for r in rows if mine is None or r["asked_by"] == me["id"] or (org.family_state(r["member_id"]) in mine)]
    can = {r["id"] for r in org.waiting_for(me)}
    for r in rows:
        r["post"] = org.STAFF_POSTS.get(r["proposed_level"] or "pedda", "") + (f" ({r['proposed_area']})" if r["proposed_area"] else "")
        r["by"] = _asker_title(r["asked_by"])
        r["decider"] = _asker_title(r["decided_by"]) if r["decided_by"] else ""
        r["waiting"] = org.STAGE_NAMES.get(r["stage"] or "state", "") if r["status"] == "pending" else ""
        r["mine"] = r["id"] in can
    chain = org.staff_chain()
    return render_template("admin/appointments.html", rows=rows, chain=chain, posts=org.STAFF_POSTS, stages=org.STAGE_NAMES)


@bp.route("/team/home")
@portal_required("team")
def team_home():
    """D120 Team Portal home. Everyone has it, but each person sees only their own part of the tree: the Super Admin
    sees everybody; a Regional Manager the State Coordinators and Matchmakers of their region; a State Coordinator the
    Matchmakers of their state; a Matchmaker their own families and proposals. Top: what waits for *my* yes; then
    every approval moving through my area with a step bar (who already said yes, who is next); then my team."""
    me = current_user()
    team = org.team_below(me)
    mine = org.area_states(me)
    rows = db.query("SELECT r.*, p.first_name, p.last_name, p.state FROM pk_requests r LEFT JOIN pk_profiles p ON p.user_id = r.member_id "
                    "WHERE r.kind IN ('staff', 'member_ok') AND (r.status = 'pending' OR r.decided_at >= ?) "
                    "ORDER BY r.status <> 'pending', r.asked_at DESC LIMIT 300", (db.now() - timedelta(days=30),))
    org.family_states([r["member_id"] for r in rows])
    _staff_rows([r["asked_by"] for r in rows] + [r["decided_by"] for r in rows])
    rows = [r for r in rows if mine is None or r["asked_by"] == me["id"] or org.family_state(r["member_id"]) in mine]
    can = {r["id"] for r in org.waiting_for(me)}
    for r in rows:
        r["what"] = ("New family" if r["kind"] == "member_ok" else
                     org.STAFF_POSTS.get(r["proposed_level"] or "pedda", "") + (f" · {r['proposed_area']}" if r["proposed_area"] else ""))
        r["by"] = _asker_title(r["asked_by"])
        r["decider"] = _asker_title(r["decided_by"]) if r["decided_by"] else ""
        r["steps"] = org.steps_for(r)
        r["mine"] = r["id"] in can
    waiting = [r for r in rows if r["mine"] and r["status"] == "pending"]
    moving = [r for r in rows if r["status"] == "pending" and not r["mine"]]
    done = [r for r in rows if r["status"] != "pending"][:20]
    stats = {"rm": len(team["region"]), "sc": len(team["state"]), "mm": len(team["pedda"]),
             "families": sum(p["families"] or 0 for lvl in team.values() for p in lvl),
             "quiet": sum(1 for lvl in team.values() for p in lvl
                          if not p["last_login_at"] or str(p["last_login_at"]) < str(db.now() - timedelta(days=7)))}
    if not me.get("staff_level") and me["role"] < db.ROLE_SUPER:
        stats["families"] = db.scalar("SELECT COUNT(*) FROM pk_users WHERE admin_id = ? AND role = 1", (me["id"],)) or 0
    # D130: the team as ONE table in hierarchy order - Regional Manager, then each of their State Coordinators,
    # then that state's Matchmakers (level 0 / 1 / 2 gives the indent)
    tree_rows = []
    regions = sorted({r["region"] or "-" for lvl in team.values() for r in lvl})
    for reg in regions:
        tree_rows += [dict(r, lvl=0, post="Regional Manager", area=r["staff_area"]) for r in team["region"] if (r["region"] or "-") == reg]
        states = sorted({r["staff_area"] for r in team["state"] if (r["region"] or "-") == reg} |
                        {r["state"] for r in team["pedda"] if (r["region"] or "-") == reg and r["state"]})
        for st in states:
            tree_rows += [dict(r, lvl=1, post="State Coordinator", area=st) for r in team["state"] if r["staff_area"] == st]
            tree_rows += [dict(r, lvl=2, post="Matchmaker", area=st) for r in team["pedda"] if r["state"] == st]
    # D131: the Super Admin chooses Region -> State before the (long) team table shows; RM / SC see theirs at once
    t_region, t_state, t_chosen = request.args.get("region") or "", request.args.get("state") or "", True
    if me["role"] >= db.ROLE_SUPER:
        t_chosen = bool(t_region and t_state)
        if not t_chosen:
            tree_rows = []
        else:
            tree_rows = [r for r in tree_rows if (t_region == "all" or (r["region"] or "-") == t_region)
                         and (t_state == "all" or r["lvl"] == 0 or r["area"] == t_state)]
            who = request.args.get("who") or "all"                   # D132: one Matchmaker
            if who.isdigit():                                       # that Matchmaker with their SC and RM above
                me_row = next((r for r in tree_rows if r["id"] == int(who) and r["lvl"] == 2), None)
                tree_rows = [r for r in tree_rows if me_row and (r is me_row or (r["lvl"] == 1 and r["area"] == me_row["area"])
                                                                 or (r["lvl"] == 0 and r["region"] == me_row["region"]))]
    return render_template("admin/team_home.html", team=team, tree_rows=tree_rows, t_region=t_region, t_state=t_state,
                           t_chosen=t_chosen, regions=org.REGIONS, rm_names=_rm_names(),
                           people=_pick_people(me) if me["role"] >= db.ROLE_SUPER else None, who=request.args.get("who") or "", waiting=waiting, moving=moving, done=done, stats=stats,
                           chain=org.staff_chain(), posts=org.CHAIN_POSTS, stages=org.STAGE_NAMES, week_ago=str(db.now() - timedelta(days=7)))


TRAINING = [("family", "Family", "How a family uses PKBS - search, interests, messages, Premium, wedding plan, safety.", "👪"),
            ("matchmaker", "Matchmaker", "Daily work: my work, home visit and checks, the private log, photos, reports, calls.", "🙏"),
            ("state", "State Coordinator", "Your approvals, your Matchmakers, your state's families, staff appointments.", "📍"),
            ("region", "Regional Manager", "Your region's team, requests that pass up, empty states, new staff posts.", "🧭")]


TRAINING_LANGS = {"en": "English", "te": "తెలుగు", "hi": "हिन्दी", "ta": "தமிழ்", "kn": "ಕನ್ನಡ", "es": "Español",
                  "fr": "Français", "el": "Ελληνικά"}


@bp.route("/team/training")
@portal_required("team")
def team_training():
    """D121 Team Portal > Training: the four training videos (Family, Matchmaker, State Coordinator, Regional Manager).
    Everyone sees all four; the video for the person's own post is shown first and marked 'Your role'."""
    me = current_user()
    own = "region" if me.get("staff_level") == "region" else "state" if me.get("staff_level") == "state" else \
          None if me["role"] >= db.ROLE_SUPER else "matchmaker"
    vids = sorted(TRAINING, key=lambda v: v[0] != own)
    import os                                              # D126: every language a video has (training_<key>_<lang>.mp4)
    folder = os.path.join(current_app.static_folder, "video")
    have = {k: ["en"] + [l for l in TRAINING_LANGS if l != "en" and os.path.exists(os.path.join(folder, f"training_{k}_{l}.mp4"))]
            for k, *_ in TRAINING}
    return render_template("admin/training.html", vids=vids, own=own, have=have, lang_names=TRAINING_LANGS)


@bp.route("/staff-role/<int:uid>", methods=["POST"])
@role_required(db.ROLE_SUPER)
def staff_role(uid):
    """Super Admin: make a Matchmaker a State Coordinator or Regional Manager, or back to Matchmaker."""
    t = db.query("SELECT id, role, email FROM pk_users WHERE id = ?", (uid,), one=True)
    if not t or t["role"] != db.ROLE_ADMIN:
        abort(404)
    level, area = request.form.get("level") or None, (request.form.get("area") or "").strip() or None
    if level == "state" and area not in org.US_STATES:
        flash("Please choose the state.")
    elif level == "region" and area not in org.REGIONS:
        flash("Please choose the region.")
    elif level and (h := org.holder(level, area)) and h["id"] != uid:
        flash(f"{area} already has a {org.TITLES[level]} ({h['first_name'] or h['email']}). Change that person first.")
    else:
        if not level:
            area = None
        db.execute("UPDATE pk_users SET staff_level = ?, staff_area = ?, staff_since = ? WHERE id = ?",
                   (level, area, db.now() if level else None, uid))
        text = f"{t['email']} is now {org.TITLES[level]}" + (f" for {area}" if area else "") + "."
        security.audit("staff_role", uid, text)
        notify.add(uid, f"You are now {org.TITLES[level]}" + (f" for {area}" if area else "") + " on PKBS.",
                   url_for("admin.org_chart"))
        flash(text)
    return redirect(url_for("profile.view", uid=uid) + "#role")


# ---------- D90: Organization - a picture of the hierarchy you can click down through ----------
def _org_scope(me):
    """Where this person's organization chart starts: Super Admin = top; Regional Manager = their region;
    State Coordinator = their state. A Matchmaker has no chart."""
    if me["role"] >= db.ROLE_SUPER:
        return None, None
    if me.get("staff_level") == "region":
        return me["staff_area"], None
    if me.get("staff_level") == "state":
        return org.region_of(me["staff_area"]), me["staff_area"]
    abort(403)


@bp.route("/organization")
@bp.route("/organization/<region>")
@bp.route("/organization/<region>/<state>")
@role_required(db.ROLE_ADMIN)
def organization(region=None, state=None):
    me = current_user()
    top_region, top_state = _org_scope(me)
    if top_region and region != top_region:
        return redirect(url_for("admin.organization", region=top_region, state=top_state))
    if top_state and state != top_state:
        return redirect(url_for("admin.organization", region=top_region, state=top_state))
    if region and region not in org.REGIONS or state and state not in org.REGIONS.get(region, []):
        abort(404)
    tree = {t["region"]: t for t in org.tree()}
    view = {"region": region, "state": state}
    if not region:                                    # Super Admin -> 4 Regional Managers
        view["boxes"] = [{"label": r, "person": t["manager"], "sub": f"{len(t['states'])} states · {t['peddas']} Matchmakers · "
                          f"{t['families']} members", "href": url_for("admin.organization", region=r), "band": r, "open": "View this region"}
                         for r, t in tree.items()]
    elif not state:                                   # Regional Manager -> State Coordinators
        view["head"] = {"label": f"{region} · Regional Manager", "person": tree[region]["manager"], "band": region}
        view["boxes"] = [{"label": s["state"], "person": s["coordinator"], "sub": f"{s['peddas']} Matchmakers · {s['families']} members",
                          "href": url_for("admin.organization", region=region, state=s["state"]), "band": region,
                          "open": "SC details",
                          "quiet": not s["peddas"] and not s["families"]} for s in tree[region]["states"]]
    else:                                             # State Coordinator -> Matchmakers
        row = next(s for s in tree[region]["states"] if s["state"] == state)
        view["head"] = {"label": f"{state} · State Coordinator", "person": row["coordinator"], "band": region}
        view["boxes"] = [{"label": (p["city"] or state), "person": p, "sub": f"{p['families']} members",
                          "city": p["city"], "families": p["families"],
                          "href": url_for("admin.member_list", admin=p["id"]), "band": region,
                          "open": "View members"} for p in org.peddas_in(state)]
        for who, holder_row in ((org.short_title("state", state), row["coordinator"]),
                                (org.short_title("region", region), tree[region]["manager"])):
            # senior staff often still look after families of their own from before their promotion
            n = holder_row and db.scalar("SELECT COUNT(*) AS n FROM pk_users u JOIN pk_profiles p ON p.user_id = u.id "
                                         "WHERE u.admin_id = ? AND u.role = 1 AND p.state = ?", (holder_row["id"], state))
            if n:
                view["boxes"].insert(0, {"label": who, "person": holder_row, "sub": f"{n} members in {state}",
                                         "role": who, "families": n,
                                         "href": url_for("admin.member_list", admin=holder_row["id"]), "band": region,
                                         "open": "View members"})
    for b in view["boxes"] + ([view["head"]] if view.get("head") else []):
        b["call"] = bool(b.get("person")) and looks_after(me, b["person"]["id"])
    # D99/D101: the same level as a table (works for Vacant posts too); each row can be called directly
    if not region:
        view["table_head"] = ["Region", "Regional Manager", "In post since", "States", "Coordinators", "Matchmakers", "Members", "Engaged", "Weddings Done"]
        view["table_view"] = "View State Coordinators"
        view["table"] = [{"href": url_for("admin.organization", region=r), "open": "View this region", "who": t["manager"], "cells": [
            r, t["manager"], t["manager"] and (t["manager"]["staff_since"] or t["manager"]["created_at"]), len(t["states"]),
            sum(1 for x in t["states"] if x["coordinator"]), t["peddas"], t["families"], {"n": t["engaged"], "href": url_for("admin.weddings_list", kind="engaged", region=r)}, {"n": t["done"], "href": url_for("admin.weddings_list", kind="done", region=r)}]} for r, t in tree.items()]
    elif not state:
        view["table_head"] = ["State", "State Coordinator", "In post since", "Phone", "Matchmakers", "Members", "Engaged", "Weddings Done"]
        view["table_view"] = "View Admins"
        view["table"] = [{"href": url_for("admin.organization", region=region, state=x["state"]), "open": "SC details", "who": x["coordinator"], "cells": [
            x["state"], x["coordinator"], x["coordinator"] and (x["coordinator"]["staff_since"] or x["coordinator"]["created_at"]),
            x["coordinator"] and x["coordinator"]["phone"], x["peddas"], x["families"], {"n": x["engaged"], "href": url_for("admin.weddings_list", kind="engaged", state=x["state"])}, {"n": x["done"], "href": url_for("admin.weddings_list", kind="done", state=x["state"])}]} for x in tree[region]["states"]]
    else:
        # D101: at state level the Matchmakers are a table only (no boxes)
        view["table_head"] = ["First name", "Last name", "Role", "City", "Email", "Phone", "Joined", "Last login", "Members", "Engaged", "Weddings Done"]
        view["table_view"] = "View Members"
        wed = org.wedding_counts()["admin"]
        view["table"] = [{"href": b["href"], "open": "View members", "who": b["person"], "cells": [
            b["person"].get("first_name") or "", b["person"].get("last_name") or "", b.get("role") or org.short_title(None, state),
            b["person"].get("city"), b["person"].get("email"), b["person"].get("phone"), b["person"].get("created_at"),
            b["person"].get("last_login_at"), b["families"], {"n": wed.get(b["person"]["id"], {}).get("engaged", 0), "href": url_for("admin.weddings_list", kind="engaged", admin=b["person"]["id"])}, {"n": wed.get(b["person"]["id"], {}).get("done", 0), "href": url_for("admin.weddings_list", kind="done", admin=b["person"]["id"])}]} for b in view["boxes"]]
        view["boxes"] = []
    for row in view.get("table", []):
        row["call"] = bool(row.get("who")) and looks_after(me, row["who"]["id"])
    # D130: state by state - one framed, coloured table per state (State Coordinator on top, its Matchmakers below),
    # grouped under each Regional Manager. Super Admin: every region; Regional Manager: their region.
    state_tables = []
    sr = top_region or request.args.get("sr") or ""                # D131: Region -> State picker for the tables
    ss = request.args.get("ss") or ""
    if not state and sr and ss:
        mms = {}
        for p in org.people("pedda"):
            mms.setdefault(p["state"], []).append(p)
        for r, t in tree.items():
            if (region and r != region) or (sr != "all" and r != sr):
                continue
            sw = request.args.get("sw") or "all"                     # D132: one Matchmaker
            sts = [x for x in t["states"] if ss == "all" or x["state"] == ss]
            if sw.isdigit():
                sts = [x for x in sts if any(p["id"] == int(sw) for p in mms.get(x["state"], []))]
                mms = {k: [p for p in v if p["id"] == int(sw)] for k, v in mms.items()}
            if sts:
                state_tables.append({"region": r, "manager": t["manager"], "states": [
                    dict(x, matchmakers=sorted(mms.get(x["state"], []), key=lambda p: (p["city"] or "", p["first_name"] or "")))
                    for x in sts]})
    return render_template("admin/organization.html", view=view, top_region=top_region, top_state=top_state,
                           state_tables=state_tables, week_ago=str(db.now() - timedelta(days=7)), sr=sr, ss=ss,
                           regions=org.REGIONS, rm_names=_rm_names(), people=_pick_people(me), sw=request.args.get("sw") or "")


# ---------- D114: Finance portal (Super Admin) ----------
INCOME_CATS = ["Premium", "Home-visit fee", "Vendor commission", "Vendor featured listing", "Other income"]
REFUND_CAT = "Refund"
EXPENSE_CATS = ["Refund", "Staff pay (MM, SC, RM)", "Hosting (Render)", "Database (Aiven)", "Email (Resend)",
                "Payment fees (Stripe)", "Phone / SMS", "Marketing", "Events / meetups", "Legal / accounting",
                "Office / travel", "Taxes", "Other expense"]


def _money(c) -> str:
    return f"${(c or 0) / 100:,.2f}"


@bp.route("/finance", methods=["GET", "POST"])
@portal_required("finance")
def finance():
    """Money in and out for a year: totals, month by month, by category, the commission still to collect, members
    growth, and the ledger itself - Stripe payments arrive by themselves, everything else (bank deposits, staff pay,
    Render / Aiven bills ...) is typed in; "In bank" is ticked once it shows on the bank statement."""
    me = current_user()
    year = request.args.get("year", type=int) or db.now().year
    if request.method == "POST":
        act = request.form.get("action")
        if act == "add":
            d, cat = request.form.get("direction"), request.form.get("category", "")
            try:
                cents = round(float(request.form.get("amount") or 0) * 100)
            except ValueError:
                cents = 0
            day = request.form.get("entry_date") or db.now().date().isoformat()
            if d not in ("in", "out") or cat not in (INCOME_CATS if d == "in" else EXPENSE_CATS) or cents <= 0:
                flash("Please choose money in or out, a category that fits, and an amount.")
            else:
                db.execute("INSERT INTO pk_ledger (entry_date, direction, category, amount_cents, description, source, ref, "
                           "lead_id, in_bank, added_by, created_at) VALUES (?, ?, ?, ?, ?, 'manual', ?, ?, ?, ?, ?)",
                           (day[:10], d, cat, cents, (request.form.get("description") or "").strip()[:300] or None,
                            (request.form.get("ref") or "").strip()[:120] or None, request.form.get("lead_id", type=int),
                            1 if request.form.get("in_bank") else 0, me["id"], db.now()))
                flash("Added to the ledger.")
        elif act == "bank":
            db.execute("UPDATE pk_ledger SET in_bank = 1 - in_bank WHERE id = ?", (request.form.get("id", type=int),))
        elif act == "delete":
            db.execute("DELETE FROM pk_ledger WHERE id = ? AND source = 'manual'", (request.form.get("id", type=int),))
            flash("Removed.")
        elif act == "commission":                       # a booked lead's commission has been paid by the business
            lead = db.query("SELECT l.*, v.name AS vendor_name FROM pk_vendor_leads l LEFT JOIN pk_vendors v ON v.id = l.vendor_id "
                            "WHERE l.id = ?", (request.form.get("lead_id", type=int),), one=True)
            if lead and lead["commission"] and not db.scalar("SELECT COUNT(*) AS n FROM pk_ledger WHERE lead_id = ?", (lead["id"],)):
                db.execute("INSERT INTO pk_ledger (entry_date, direction, category, amount_cents, description, source, vendor_id, "
                           "lead_id, added_by, created_at) VALUES (?, 'in', 'Vendor commission', ?, ?, 'manual', ?, ?, ?, ?)",
                           (db.now().date().isoformat(), int(lead["commission"]) * 100,
                            f"Commission from {lead['vendor_name'] or 'vendor'} ({lead['name']})", lead["vendor_id"], lead["id"],
                            me["id"], db.now()))
                flash("Commission recorded as received.")
        return redirect(url_for("admin.finance", year=year) + "#ledger")

    rows = db.query("SELECT l.*, p.first_name, p.last_name, v.name AS vendor_name FROM pk_ledger l "
                    "LEFT JOIN pk_profiles p ON p.user_id = l.user_id LEFT JOIN pk_vendors v ON v.id = l.vendor_id "
                    "WHERE l.entry_date >= ? AND l.entry_date < ? ORDER BY l.entry_date DESC, l.id DESC",
                    (f"{year}-01-01", f"{year + 1}-01-01"))
    months = [{"m": m, "in": 0, "out": 0} for m in range(1, 13)]
    cats_in, cats_out = {}, {}
    for r in rows:
        m = int(str(r["entry_date"])[5:7])
        months[m - 1][r["direction"]] += r["amount_cents"]
        (cats_in if r["direction"] == "in" else cats_out)[r["category"]] = \
            (cats_in if r["direction"] == "in" else cats_out).get(r["category"], 0) + r["amount_cents"]
    tin, tout = sum(x["in"] for x in months), sum(x["out"] for x in months)
    this_m = db.now().month if year == db.now().year else 12
    not_in_bank = sum(r["amount_cents"] for r in rows if r["direction"] == "in" and not r["in_bank"])
    # commission: booked leads, expected vs already received
    booked = db.query("SELECT l.id, l.name, l.amount, l.commission, l.updated_at, v.name AS vendor_name, "
                      "(SELECT COUNT(*) FROM pk_ledger g WHERE g.lead_id = l.id) AS paid FROM pk_vendor_leads l "
                      "LEFT JOIN pk_vendors v ON v.id = l.vendor_id WHERE l.status = 'booked' ORDER BY l.updated_at DESC LIMIT 100")
    owed = [b for b in booked if b["commission"] and not b["paid"]]
    joined = {int(str(r["m"])[5:7]): r["n"] for r in db.query(
        "SELECT SUBSTR(CAST(created_at AS CHAR), 1, 7) AS m, COUNT(*) AS n FROM pk_users WHERE role = 1 AND created_at >= ? "
        "AND created_at < ? GROUP BY SUBSTR(CAST(created_at AS CHAR), 1, 7)", (f"{year}-01-01", f"{year + 1}-01-01"))}
    people = db.query("SELECT (SELECT COUNT(*) FROM pk_users WHERE role = 1) AS members, "
                      "(SELECT COUNT(*) FROM pk_users WHERE role = 1 AND plan = 'premium') AS premium, "
                      "(SELECT COUNT(*) FROM pk_users WHERE visit_paid_at IS NOT NULL) AS visit_paid, "
                      "(SELECT COUNT(*) FROM pk_planners) AS planners", one=True)
    payers = len({r["user_id"] for r in rows if r["direction"] == "in" and r["user_id"]})
    years = sorted({int(str(r["y"])[:4]) for r in db.query("SELECT MIN(entry_date) AS y FROM pk_ledger") if r["y"]} | {db.now().year})
    years = list(range(min(years), db.now().year + 1))
    # D114b: the deeper views - plans & coupons, refunds, payouts, regions, staff scorecard, vendor commissions, alerts
    y0, y1 = f"{year}-01-01", f"{year + 1}-01-01"
    plans = {}
    for r in rows:
        if r["direction"] == "in" and r["category"] == "Premium":
            key = (r["description"] or "Premium").replace("Premium ", "")
            price = r["amount_cents"] // 100
            label = f"{key} · {'Founding' if price in (49, 69, 109) else 'Regular'} ${price}"
            plans.setdefault(label, [0, 0])
            plans[label][0] += 1
            plans[label][1] += r["amount_cents"]
    refunds = [r for r in rows if r["direction"] == "out" and r["category"] == "Refund"]
    region_in = {}
    states = {x["user_id"]: x["state"] for x in db.query(
        "SELECT l.user_id, p.state FROM pk_ledger l JOIN pk_profiles p ON p.user_id = l.user_id WHERE l.entry_date >= ? AND l.entry_date < ?",
        (y0, y1))}
    vstates = {x["id"]: x["state"] for x in db.query("SELECT id, state FROM pk_vendors WHERE id IN (SELECT vendor_id FROM pk_ledger "
                                                      "WHERE vendor_id IS NOT NULL AND entry_date >= ? AND entry_date < ?)", (y0, y1))}
    for r in rows:
        if r["direction"] == "in":
            st = states.get(r["user_id"]) or vstates.get(r["vendor_id"])
            reg = org.region_of(st) or "Not linked"
            region_in[reg] = region_in.get(reg, 0) + r["amount_cents"]
    staff = db.query(
        "SELECT u.id, u.staff_level, u.staff_area, p.first_name, p.last_name, p.state, "
        "(SELECT COUNT(*) FROM pk_users m WHERE m.admin_id = u.id AND m.role = 1) AS members, "
        "(SELECT COUNT(*) FROM pk_profiles v WHERE v.visited_by = u.id AND v.visited_at >= ? AND v.visited_at < ?) AS visits, "
        "(SELECT COUNT(*) FROM pk_requests q WHERE q.decided_by = u.id AND q.decided_at >= ? AND q.decided_at < ?) AS decided, "
        "(SELECT COUNT(*) FROM pk_vendor_leads l WHERE l.handled_by = u.id AND l.status = 'booked') AS booked "
        "FROM pk_users u LEFT JOIN pk_profiles p ON p.user_id = u.id WHERE u.role = 2 AND u.is_active = 1", (y0, y1, y0, y1))
    wed = org.wedding_counts()["admin"]
    for x in staff:
        x["weddings"] = wed.get(x["id"], {}).get("done", 0)
        x["post"] = org.short_title(x["staff_level"], x["staff_area"] or x["state"])
        x["score"] = x["visits"] * 3 + x["weddings"] * 10 + x["decided"] + x["booked"] * 2
    staff.sort(key=lambda x: -x["score"])
    vend = db.query("SELECT v.id, v.name, v.kind, v.state, v.commission_pct, COUNT(l.id) AS leads, "
                    "SUM(CASE WHEN l.status = 'booked' THEN 1 ELSE 0 END) AS booked, "
                    "COALESCE(SUM(CASE WHEN l.status = 'booked' THEN l.commission ELSE 0 END), 0) AS due "
                    "FROM pk_vendors v JOIN pk_vendor_leads l ON l.vendor_id = v.id GROUP BY v.id, v.name, v.kind, v.state, v.commission_pct "
                    "ORDER BY due DESC LIMIT 40")
    got = {x["vendor_id"]: x["n"] for x in db.query("SELECT vendor_id, SUM(amount_cents) AS n FROM pk_ledger WHERE category = "
                                                      "'Vendor commission' AND vendor_id IS NOT NULL GROUP BY vendor_id")}
    for v in vend:
        v["received"] = (got.get(v["id"]) or 0) // 100
    late_bank = sum(1 for r in rows if r["direction"] == "in" and not r["in_bank"] and str(r["entry_date"])[:10]
                    < (db.now().date() - timedelta(days=7)).isoformat())
    fin_alerts = []
    if late_bank:
        fin_alerts.append(f"{late_bank} payments older than 7 days are still not ticked 'In bank' - check the Stripe payouts.")
    if owed:
        fin_alerts.append(f"{len(owed)} booked vendor leads still owe PKBS commission ({_money(sum(b['commission'] for b in owed) * 100)}).")
    if tout > tin:
        fin_alerts.append(f"Money out is higher than money in for {year} so far.")
    tab = request.args.get("tab", "overview")
    return render_template("admin/finance.html", year=year, years=years, rows=rows, months=months, cats_in=cats_in,
                           plans=sorted(plans.items(), key=lambda x: -x[1][1]), refunds=refunds, region_in=region_in,
                           staff=staff[:60], vend=vend, fin_alerts=fin_alerts, tab=tab,
                           cats_out=cats_out, tin=tin, tout=tout, month_in=months[this_m - 1]["in"], not_in_bank=not_in_bank,
                           owed=owed, owed_total=sum(b["commission"] for b in owed) * 100, joined=joined, people=people,
                           payers=payers, money=_money, income_cats=INCOME_CATS, expense_cats=EXPENSE_CATS)


@bp.route("/finance/ledger.csv")
@portal_required("finance")
def finance_csv():
    """The year's ledger as a CSV file (for the accountant / taxes)."""
    import csv
    import io
    year = request.args.get("year", type=int) or db.now().year
    rows = db.query("SELECT entry_date, direction, category, amount_cents, description, source, ref, in_bank FROM pk_ledger "
                    "WHERE entry_date >= ? AND entry_date < ? ORDER BY entry_date, id", (f"{year}-01-01", f"{year + 1}-01-01"))
    out = io.StringIO()
    w = csv.writer(out)
    w.writerow(["Date", "In/Out", "Category", "Amount (USD)", "Description", "Source", "Reference", "In bank"])
    for r in rows:
        w.writerow([str(r["entry_date"])[:10], r["direction"], r["category"], f"{r['amount_cents'] / 100:.2f}",
                    r["description"] or "", r["source"], r["ref"] or "", "yes" if r["in_bank"] else "no"])
    return Response(out.getvalue(), mimetype="text/csv",
                    headers={"Content-Disposition": f"attachment; filename=PKBS_ledger_{year}.csv"})


# ---------- D117: System Health, AI Portal, Site Management ----------
@bp.route("/system")
@portal_required("health")
def system():
    """System Health portal: health checks, database size and biggest tables, sign-ups and logins for 30 days."""
    return render_template("admin/system.html", checks=health.checks(), dbs=health.db_stats(), days=health.daily())


@bp.route("/ai")
@bp.route("/ai/<section>")
@portal_required("ai")
def ai(section="weekly"):
    """AI Portal (D118): seven smart summaries, each its own page - Trends, Smart alerts, Better matches, Profile helper,
    Fake profile check, Vendor upsell, Weekly summary. Worked out from the site's own data (no outside AI service)."""
    if section not in insights.SECTIONS:
        abort(404)
    return render_template("admin/ai.html", section=section, sections=insights.SECTIONS, d=insights.BUILD[section]())


@bp.route("/site", methods=["GET", "POST"])
@role_required(db.ROLE_SUPER)
def site():
    """Site Management (Super Admin only): which portals each staff member may open. Nobody chosen = the defaults of
    their level (Regional Manager / State Coordinator: Overview, Member, Team, Wedding; Matchmaker: Overview, Member,
    Wedding)."""
    me = current_user()
    if request.method == "POST" and request.form.get("action") == "chain":   # D119: who approves new staff
        org.save_staff_chain({k: request.form.getlist(f"chain_{k}") for k in org.CHAIN_POSTS}, me["id"])
        flash("Staff approvals saved.")
        return redirect(url_for("admin.site") + "#chain")
    if request.method == "POST":
        uid = request.form.get("uid", type=int)
        if request.form.get("action") == "reset":
            db.execute("DELETE FROM pk_portal_access WHERE user_id = ?", (uid,))
            flash("Back to the defaults for their level.")
        else:
            portals.save(uid, request.form.getlist("portal"), me["id"])
            flash("Portals saved.")
        return redirect(url_for("admin.site", level=request.args.get("level", "")) + f"#u{uid}")
    level = request.args.get("level") or "senior"
    where = {"region": "u.staff_level = 'region'", "state": "u.staff_level = 'state'",
             "pedda": "(u.staff_level IS NULL OR u.staff_level = '')", "senior": "u.staff_level IN ('region', 'state')"}
    rows = db.query("SELECT u.id, u.email, u.staff_level, u.staff_area, u.can_geo, p.first_name, p.last_name, p.state FROM pk_users u "
                    "LEFT JOIN pk_profiles p ON p.user_id = u.id WHERE u.role = 2 AND u.is_active = 1 AND "
                    + where.get(level, where["senior"]) + " ORDER BY u.staff_level, u.staff_area, p.first_name LIMIT 400")
    saved = {}
    for r in db.query("SELECT user_id, portal FROM pk_portal_access"):
        saved.setdefault(r["user_id"], set()).add(r["portal"])
    for r in rows:
        r["custom"] = r["id"] in saved
        r["has"] = portals.allowed(dict(r, role=2)) if not r["custom"] else (saved[r["id"]] - {"_set"}) | ({"geo"} if r["can_geo"] else set())
        g.pop("_pk_portals", None)
        r["post"] = org.short_title(r["staff_level"], r["staff_area"] or r["state"])
    return render_template("admin/site.html", rows=rows, level=level, grantable=portals.GRANTABLE, all=portals.PORTALS,
                           chain=org.staff_chain(), posts=org.CHAIN_POSTS, stages=org.STAGE_NAMES)


# ---------- D111: quote requests to wedding businesses (from the public Wedding services page) ----------
LEAD_STATUS = ["new", "contacted", "booked", "lost"]


@bp.route("/leads", methods=["GET", "POST"])
@role_required(db.ROLE_ADMIN)
def vendor_leads():
    """Every "Get a quote" request: follow it up (new / contacted / booked / lost); when booked, the booking amount and
    PKBS commission (the business's commission % if the Super Admin set one). Staff see their own area's requests."""
    me = current_user()
    mine = org.area_states(me) if (me["role"] >= db.ROLE_SUPER or me.get("staff_level")) else None
    if me["role"] < db.ROLE_SUPER and not me.get("staff_level"):
        p = members.profile(me["id"])
        mine = [p["state"]] if p and p.get("state") else []           # a Matchmaker: their own state
    if request.method == "POST":
        lid = request.form.get("lead", type=int)
        lead = db.query("SELECT l.*, v.commission_pct FROM pk_vendor_leads l LEFT JOIN pk_vendors v ON v.id = l.vendor_id "
                        "WHERE l.id = ?", (lid,), one=True)
        if not lead or (mine is not None and lead["state"] not in mine):
            abort(404)
        status = request.form.get("status") if request.form.get("status") in LEAD_STATUS else lead["status"]
        amount = request.form.get("amount", type=int)
        commission = request.form.get("commission", type=int)
        if status == "booked" and amount and not commission and lead["commission_pct"]:
            commission = round(amount * lead["commission_pct"] / 100)
        db.execute("UPDATE pk_vendor_leads SET status = ?, amount = ?, commission = ?, handled_by = ?, updated_at = ? WHERE id = ?",
                   (status, amount if amount and amount > 0 else None, commission if commission and commission >= 0 else None,
                    me["id"], db.now(), lid))
        flash("Saved.")
        return redirect(url_for("admin.vendor_leads", status=request.args.get("status", ""), region=request.args.get("region", ""),
                                state=request.args.get("state", ""), page=request.args.get("page", 1)) + f"#l{lid}")
    want = request.args.get("status")
    rows = db.query("SELECT l.*, v.name AS vendor_name, v.kind, v.commission_pct FROM pk_vendor_leads l "
                    "LEFT JOIN pk_vendors v ON v.id = l.vendor_id ORDER BY l.created_at DESC LIMIT 500")
    rows = [r for r in rows if mine is None or r["state"] in mine]
    counts = {s: sum(1 for r in rows if r["status"] == s) for s in LEAD_STATUS}
    money = {"booked": sum(r["amount"] or 0 for r in rows if r["status"] == "booked"),
             "commission": sum(r["commission"] or 0 for r in rows if r["status"] == "booked")}
    shown = [r for r in rows if not want or r["status"] == want]
    shown, region, state, chosen, tr, ts = _pick_area(me, shown)       # D131: Region -> State first
    total = len(shown)
    shown, page, pages = _page(shown)
    handlers = _staff_names({r["handled_by"] for r in shown} - {None})
    return render_template("admin/leads.html", rows=shown, counts=counts, money=money, want=want, statuses=LEAD_STATUS,
                           handlers=handlers, total=total, page=page, pages=pages, region=region, state=state,
                           chosen=chosen, top_region=tr, top_state=ts, regions=org.REGIONS, rm_names=_rm_names())


def _rm_names() -> dict:
    """D132: region -> its Regional Manager's name, for the first box of the picker."""
    out = {}
    for r in org.REGIONS:
        h = org.holder("region", r)
        if h:
            out[r] = f"{h.get('first_name') or ''} {h.get('last_name') or ''}".strip() or h.get("email")
    return out


def _pick_people(me) -> list:
    """D132: the Matchmakers this person may pick in the third box (their own area)."""
    return [{"id": p["id"], "name": f"{p['first_name'] or ''} {p['last_name'] or ''}".strip() or p["email"],
             "state": p["state"] or "", "region": p["region"] or ""}
            for p in org.people("pedda", org.area_states(me)) if p["is_active"]]


def _page(rows, per=50):
    """D131: one page of a long list -> (rows on this page, page, pages)."""
    pages = max(1, (len(rows) + per - 1) // per)
    page = min(max(1, request.args.get("page", 1, type=int)), pages)
    return rows[(page - 1) * per: page * per], page, pages


def _pick_area_args(me, rows, region, state, key="state"):
    """Like _pick_area, with region/state already worked out (still limited to the person's scope)."""
    saved = dict(request.args)
    tr, ts = _pick_area(me, [], key)[4:]
    region, state = tr or region, ts or state
    if region != "all":
        rows = [r for r in rows if org.region_of(r[key]) == region]
    if state != "all":
        rows = [r for r in rows if r[key] == state]
    return rows, region, state, True, tr, ts


def _pick_area(me, rows, key="state"):
    """D131: Region -> State choice from ?region=&state= (scope-limited). Returns (rows, region, state, chosen)."""
    top_region, top_state = (None, None) if me["role"] >= db.ROLE_SUPER else (
        (me["staff_area"], None) if me.get("staff_level") == "region" else
        ((org.region_of(me["staff_area"]), me["staff_area"]) if me.get("staff_level") == "state" else (None, None)))
    region = top_region or request.args.get("region") or ""
    state = top_state or request.args.get("state") or ""
    chosen = bool(region and state)
    if chosen:
        if region != "all":
            rows = [r for r in rows if org.region_of(r[key]) == region]
        if state != "all":
            rows = [r for r in rows if r[key] == state]
    return (rows if chosen else []), region, state, chosen, top_region, top_state


@bp.route("/weddings")
@role_required(db.ROLE_ADMIN)
def weddings_list():
    """D105: the couples behind an "Engaged" / "Weddings Done" number - for a region, a state or one Matchmaker."""
    me = current_user()
    _org_scope(me)
    kind, region, state = request.args.get("kind"), request.args.get("region"), request.args.get("state")
    admin_id = request.args.get("admin", type=int)
    mine = org.area_states(me)                     # None = everywhere (Super Admin)
    rows = [r for r in org.weddings() if mine is None or r["state"] in mine]
    if kind in ("done", "engaged"):
        rows = [r for r in rows if r["kind"] == kind]
    who = None
    if admin_id:
        rows = [r for r in rows if admin_id in (r["a_admin"], r["b_admin"])]
        who = _asker_title(admin_id)
        pick = {"chosen": True, "region": "", "state": "", "top_region": None, "top_state": None}
    else:                                          # D131: choose Region -> State first ("All" allowed)
        if region and not state and region in org.REGIONS:
            state = "all"                          # links from the chart that name only a region
        if state and not region:
            region = org.region_of(state) or "all"
        rows, region, state, chosen, tr, ts = _pick_area(me, rows) if not (region or state) else \
            _pick_area_args(me, rows, region, state)
        pick = {"chosen": chosen, "region": region, "state": state, "top_region": tr, "top_state": ts}
    total = len(rows)
    rows, page, pages = _page(rows)
    names = _staff_names({x for r in rows for x in (r["a_admin"], r["b_admin"]) if x})   # one query for all (D107)
    svc = {}                                                  # D109: services per couple, one query
    for x in db.query("SELECT story_id, source, COUNT(*) AS n FROM pk_wedding_services GROUP BY story_id, source"):
        svc.setdefault(x["story_id"], {})[x["source"]] = x["n"]
    for r in rows:
        r["matchmakers"] = ", ".join(names[x] for x in dict.fromkeys((r["a_admin"], r["b_admin"])) if x in names)
        r["svc"] = svc.get(r["id"], {})
    what = {"done": "Weddings Done", "engaged": "Engaged"}.get(kind, "Weddings")
    where = who or (state if state and state != "all" else "") or (region if region and region != "all" else "") or "All regions"
    return render_template("admin/weddings.html", rows=rows, what=what, where=where, kind=kind, total=total, page=page,
                           pages=pages, regions=org.REGIONS, rm_names=_rm_names(), admin_id=admin_id, **pick)


@bp.route("/weddings/<int:sid>")
@role_required(db.ROLE_ADMIN)
def wedding_detail(sid):
    """D105: one couple - when and where the wedding is / was, both members, their Matchmakers, their story."""
    me = current_user()
    _org_scope(me)
    r = next((x for x in org.weddings() if x["id"] == sid), None)
    mine = org.area_states(me)
    if not r or (mine is not None and r["state"] not in mine):
        abort(404)
    names = _staff_names({r["a_admin"], r["b_admin"]} - {None})
    services = db.query("SELECT w.*, v.name AS vendor_name, v.city AS vendor_city, v.phone AS vendor_phone FROM pk_wedding_services w "
                        "LEFT JOIN pk_vendors v ON v.id = w.vendor_id WHERE w.story_id = ? ORDER BY w.id", (sid,))
    booked = _staff_names({x["booked_by"] for x in services} - {None})
    vendors = db.query("SELECT id, kind, name, city FROM pk_vendors WHERE status = 'approved' AND (state = ? OR state IS NULL) "
                       "ORDER BY kind, name", (r["state"],))
    helpers = _staff_names(({r["a_admin"], r["b_admin"], me["id"]}) - {None})
    return render_template("admin/wedding_detail.html", r=r, names=names, services=services, booked=booked,
                           vendors=vendors, helpers=helpers, kinds=WEDDING_SERVICE_KINDS)


WEDDING_SERVICE_KINDS = choices.VENDOR_KINDS


@bp.route("/weddings/<int:sid>/services", methods=["POST"])
@role_required(db.ROLE_ADMIN)
def wedding_service(sid):
    """D109: add or remove one service of a wedding - the hall, decorator, caterer ... - through a PKBS vendor
    or an outside business, and which staff member booked it."""
    me = current_user()
    _org_scope(me)
    r = next((x for x in org.weddings() if x["id"] == sid), None)
    mine = org.area_states(me)
    if not r or (mine is not None and r["state"] not in mine):
        abort(404)
    if request.form.get("action") == "remove":
        db.execute("DELETE FROM pk_wedding_services WHERE id = ? AND story_id = ?", (request.form.get("sid", type=int), sid))
        flash("Service removed.")
        return redirect(url_for("admin.wedding_detail", sid=sid) + "#services")
    kind = request.form.get("kind")
    source = request.form.get("source")
    vendor_id = request.form.get("vendor_id", type=int) if source == "pkbs" else None
    outside = (request.form.get("outside_name") or "").strip()[:120] if source == "outside" else None
    if kind not in WEDDING_SERVICE_KINDS or source not in ("pkbs", "outside") or (source == "pkbs" and not vendor_id) \
            or (source == "outside" and not outside):
        flash("Please choose the service and either a PKBS vendor or the outside business name.")
        return redirect(url_for("admin.wedding_detail", sid=sid) + "#services")
    amount = request.form.get("amount", type=int)
    db.execute("INSERT INTO pk_wedding_services (story_id, kind, source, vendor_id, outside_name, booked_by, amount, note, "
               "added_by, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
               (sid, kind, source, vendor_id, outside, request.form.get("booked_by", type=int) or None,
                amount if amount and amount > 0 else None, (request.form.get("note") or "").strip()[:300] or None,
                me["id"], db.now()))
    flash(f"{kind} added.")
    return redirect(url_for("admin.wedding_detail", sid=sid) + "#services")


def _staff_names(ids) -> dict:
    """{user id: 'First Last (CT - MatchMaker)'} for a few staff ids."""
    out = {}
    for i, u in _staff_rows(list(ids)).items():
        if u:
            role = "Super Admin" if u["role"] >= db.ROLE_SUPER else org.short_title(u["staff_level"], u["staff_area"] or u["state"])
            out[i] = f"{u['first_name'] or ''} {u['last_name'] or ''}".strip() + f" ({role})"
    return out


@bp.route("/organization/list/<level>")
@role_required(db.ROLE_ADMIN)
def organization_list(level):
    """Organization sub-menu: every Regional Manager / State Coordinator / Matchmaker in one table, with calls."""
    me = current_user()
    if level not in ("region", "state", "pedda"):
        abort(404)
    _org_scope(me)
    top_region, top_state = _org_scope(me)
    # D131: nothing until Region (and State) are chosen; "All" shows everything in the person's scope
    region = top_region or request.args.get("region") or ""
    state = top_state or request.args.get("state") or ""
    chosen = bool(region) and (level == "region" or bool(state))
    rows = []
    if chosen:
        rows = org.people(level, org.area_states(me))
        if region != "all":
            rows = [r for r in rows if r["region"] == region]
        if level != "region" and state and state != "all":
            rows = [r for r in rows if (r["staff_area"] if level == "state" else r["state"]) == state]
        who = request.args.get("who") or "all"                       # D132: one Matchmaker
        if level == "pedda" and who.isdigit():
            rows = [r for r in rows if r["id"] == int(who)]
    for r in rows:
        r["call"] = looks_after(me, r["id"])
    names = {"region": "Regional Managers", "state": "State Coordinators", "pedda": "Matchmakers"}
    return render_template("admin/organization_list.html", rows=rows, level=level, title=names[level], chosen=chosen,
                           region=region, state=state, top_region=top_region, top_state=top_state, regions=org.REGIONS,
                           rm_names=_rm_names(), people=_pick_people(me) if level == "pedda" else None,
                           who=request.args.get("who") or "")
