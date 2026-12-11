"""Admin pages.

Admin (role 2):       approve or reject profiles and photos, handle reports, suspend members.
Super Admin (role 3): everything above, plus make or remove Admins, and see the audit log.
Every admin action is written to pk_audit.
"""
from flask import Blueprint, Response, abort, flash, redirect, render_template, request, url_for

from app import db
from app.services import mailer, members, security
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
           "p.last_name, p.status FROM pk_users u LEFT JOIN pk_profiles p ON p.user_id = u.id")
    params = []
    if q:
        num = q.upper().replace("PK", "")
        sql += " WHERE LOWER(u.email) LIKE ? OR LOWER(p.first_name) LIKE ? OR LOWER(p.last_name) LIKE ?"
        params = [f"%{q}%"] * 3
        if num.isdigit():
            sql += " OR u.id = ?"
            params.append(int(num) - 10000)
    rows = db.query(sql + " ORDER BY u.id DESC LIMIT 100", params)
    for r in rows:
        r["ref"] = members.ref(r["id"])
    return render_template("admin/members.html", rows=rows, q=q)


# ---------- admin team by area (one tab per state) ----------
@bp.route("/team")
@role_required(db.ROLE_ADMIN)
def team():
    states = db.query("SELECT p.state, COUNT(*) AS n FROM pk_users u JOIN pk_profiles p ON p.user_id = u.id "
                      "WHERE u.role >= ? AND p.state IS NOT NULL GROUP BY p.state ORDER BY p.state", (db.ROLE_ADMIN,))
    pick = request.args.get("state") or (states[0]["state"] if states else "")
    rows = db.query("SELECT u.id, u.email, u.role, u.is_active, u.last_login_at, p.first_name, p.last_name, p.city "
                    "FROM pk_users u JOIN pk_profiles p ON p.user_id = u.id "
                    "WHERE u.role >= ? AND p.state = ? ORDER BY p.city, p.first_name", (db.ROLE_ADMIN, pick))
    total = db.scalar("SELECT COUNT(*) AS n FROM pk_users WHERE role >= ?", (db.ROLE_ADMIN,))
    return render_template("admin/team.html", states=states, pick=pick, rows=rows, total=total)


def _suspend(uid, off: bool):
    db.execute("UPDATE pk_users SET is_active = ?, session_version = session_version + 1 WHERE id = ?",
               (0 if off else 1, uid))


@bp.route("/members/<int:uid>/<action>", methods=["POST"])
@role_required(db.ROLE_ADMIN)
def member_action(uid, action):
    me = current_user()
    target = db.query("SELECT * FROM pk_users WHERE id = ?", (uid,), one=True)
    if not target or uid == me["id"]:
        abort(404)
    if target["role"] >= me["role"]:
        abort(403)                    # you can only act on accounts below your own level
    if action == "suspend":
        _suspend(uid, True)
    elif action == "reactivate":
        _suspend(uid, False)
    elif action in ("make_admin", "remove_admin"):
        if me["role"] < db.ROLE_SUPER:
            abort(403)
        db.execute("UPDATE pk_users SET role = ?, session_version = session_version + 1 WHERE id = ?",
                   (db.ROLE_ADMIN if action == "make_admin" else db.ROLE_MEMBER, uid))
    else:
        abort(404)
    security.audit(action, uid)
    flash(f"Done: {action.replace('_', ' ')} for {members.ref(uid)}.")
    return redirect(request.referrer or url_for("admin.member_list"))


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
