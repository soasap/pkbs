"""Admin pages.

Admin (role 2):       approve or reject profiles and photos, handle reports, suspend members.
Super Admin (role 3): everything above, plus make or remove Admins, and see the audit log.
Both can call a person by voice or video (Jitsi, no phone numbers shown): see app/services/calls.py.
Both keep a private log per customer (visits, calls, notes, concerns) that the customer never sees.
Every admin action is written to pk_audit.
"""
from flask import Blueprint, Response, abort, flash, redirect, render_template, request, url_for

from app import db
from app.services import calls, mailer, members, security
from app.services.security import current_user, role_required

bp = Blueprint("admin", __name__)


@bp.route("/")
@role_required(db.ROLE_ADMIN)
def dashboard():
    n = lambda q, *p: db.scalar(q, p) or 0  # noqa: E731
    stats = {
        "members": n("SELECT COUNT(*) AS n FROM pk_users WHERE role = 1"),
        "approved": n("SELECT COUNT(*) AS n FROM pk_profiles WHERE status = 'approved'"),
        "pending_profiles": n("SELECT COUNT(*) AS n FROM pk_profiles WHERE status = 'pending'"),
        "pending_photos": n("SELECT COUNT(*) AS n FROM pk_photos WHERE status = 'pending'"),
        "open_reports": n("SELECT COUNT(*) AS n FROM pk_reports WHERE status = 'open'"),
        "premium": n("SELECT COUNT(*) AS n FROM pk_users WHERE plan = 'premium'"),
        "interests": n("SELECT COUNT(*) AS n FROM pk_interests"),
        "accepted": n("SELECT COUNT(*) AS n FROM pk_interests WHERE status = 'accepted'"),
        "mine": n("SELECT COUNT(*) AS n FROM pk_users WHERE admin_id = ?", current_user()["id"]),
        "admins": n("SELECT COUNT(*) AS n FROM pk_users WHERE role >= 2"),
        "unassigned": n("SELECT COUNT(*) AS n FROM pk_users WHERE role = 1 AND admin_id IS NULL"),
        "to_validate": n("SELECT COUNT(*) AS n FROM pk_member_log WHERE kind = 'escalate' AND resolved_at IS NULL"),
    }
    return render_template("admin/dashboard.html", s=stats)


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
    for r in rows:
        r["ref"] = members.ref(r["target_id"]) if r["target_id"] else "(deleted)"
        r["count"] = db.scalar("SELECT COUNT(*) AS n FROM pk_reports WHERE target_id = ?", (r["target_id"],)) or 0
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
           "LEFT JOIN pk_profiles p ON p.user_id = u.id LEFT JOIN pk_users a ON a.id = u.admin_id")
    where, params, title = [], [], "All members"
    if request.args.get("mine"):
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


# ---------- Customer management and Pelli Peddalu (admin) management ----------
# Customer management: Pelli Peddalu and the Super Admin search brides and grooms.
# Pelli Peddalu management: Super Admin only; search admins, change roles, give the location search.
# Names take a * wildcard: "Pri*" starts with Pri, "*reddy" ends with reddy, plain text means "contains".

def can_geo(u) -> bool:
    return u["role"] >= db.ROLE_SUPER or bool(u.get("can_geo"))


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
        if f.get("returning"):
            where.append("u.returned_from IS NOT NULL")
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
        "p.birth_date, p.city, p.state, p.community, p.status, a.email AS admin_email, a.id AS admin_id, "
        "(SELECT COUNT(*) FROM pk_users m WHERE m.admin_id = u.id) AS n_members, "
        f"{last_place} AS last_place "
        "FROM pk_users u LEFT JOIN pk_profiles p ON p.user_id = u.id LEFT JOIN pk_users a ON a.id = u.admin_id "
        "WHERE " + " AND ".join(where) + " ORDER BY p.first_name, p.last_name LIMIT 200", params)
    for r in rows:
        r["ref"] = members.ref(r["id"])
        r["age"] = members.age(r) if r.get("birth_date") else None
    return rows


SEARCH_KEYS = ("first", "last", "city", "state", "community", "q", "gender", "status", "mine", "age_min", "age_max",
               "from", "returning")


def _filters():
    f = {k: (request.args.get(k) or "").strip() for k in SEARCH_KEYS}
    for k in ("age_min", "age_max"):
        f[k] = f[k] if f[k].isdigit() and 18 <= int(f[k]) <= 90 else ""
    return f


@bp.route("/customers")
@role_required(db.ROLE_ADMIN)
def customers():
    me, f = current_user(), _filters()
    searched = any(f.values())
    rows = _people("customers", f, me) if searched else []
    return render_template("admin/customers.html", f=f, rows=rows, searched=searched, geo=can_geo(me))


@bp.route("/find")
@role_required(db.ROLE_ADMIN)
def find():                       # old address; the search now lives in Customer management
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
    """Ticked people + one action: suspend, reactivate; Super Admin also make/remove Pelli Pedda, give/take geo."""
    me = current_user()
    action = request.form.get("action", "")
    done = 0
    for raw in request.form.getlist("ids")[:200]:
        if raw.isdigit() and _apply(me, int(raw), action, quiet=True):
            done += 1
    flash(f"Done for {done} of {len(request.form.getlist('ids'))}: {action.replace('_', ' ')}.")
    return redirect(request.referrer or url_for("admin.customers"))


@bp.route("/where")
@role_required(db.ROLE_ADMIN)
def where():
    """Where people join and log in from: a map and a table by state and country (Super Admin, or a Pelli Pedda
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
    # one point per place and kind: matchmakers (role 2-3) and members (role 1) are drawn differently
    points = db.query("SELECT e.city, e.region, e.latitude, e.longitude, CASE WHEN u.role >= 2 THEN 1 ELSE 0 END AS mm, "
                      "COUNT(*) AS n, COUNT(DISTINCT e.user_id) AS people FROM pk_login_events e "
                      "JOIN pk_users u ON u.id = e.user_id WHERE e.created_at >= ? AND e.latitude IS NOT NULL "
                      "GROUP BY e.city, e.region, e.latitude, e.longitude, CASE WHEN u.role >= 2 THEN 1 ELSE 0 END "
                      "ORDER BY n DESC LIMIT 600", (since,))
    totals = db.query("SELECT SUM(CASE WHEN event_type = 'login' THEN 1 ELSE 0 END) AS logins, "
                      "SUM(CASE WHEN event_type = 'signup' THEN 1 ELSE 0 END) AS signups, "
                      "COUNT(DISTINCT user_id) AS people FROM pk_login_events WHERE created_at >= ?", (since,), one=True)
    pts = [{"city": p["city"], "region": p["region"], "lat": float(p["latitude"]), "lng": float(p["longitude"]),
            "n": p["n"], "people": p["people"], "mm": bool(p["mm"])} for p in points]
    return render_template("admin/where.html", places=places, points=pts, totals=totals, days=days)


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
            db.execute("UPDATE pk_users SET admin_id = NULL WHERE id = ?", (uid,))   # Pelli Peddalu are not looked after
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


# ---------- voice / video calls (matchmakers and the Super Admin) ----------
@bp.route("/call/<int:uid>", methods=["POST"])
@role_required(db.ROLE_ADMIN)
def call(uid):
    """Start a call with one person and open the call room (the button opens it in a new tab)."""
    me = current_user()
    kind = request.form.get("kind", "video")
    target = db.query("SELECT id FROM pk_users WHERE id = ? AND is_active = 1", (uid,), one=True)
    if kind not in calls.KINDS or not target or uid == me["id"]:
        abort(404)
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
