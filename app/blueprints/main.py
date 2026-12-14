"""Public pages (home, safety, terms, privacy) and the member's own dashboard."""
from flask import Blueprint, abort, redirect, render_template, request, url_for

from app import db
from app.services import calls, forms, members, photos, picks
from app.services.security import current_user, login_required

bp = Blueprint("main", __name__)


@bp.route("/")
def home():
    if current_user():
        return redirect(url_for("main.dashboard"))
    return render_template("pages/home.html")


@bp.route("/how-it-works")
def how():
    return render_template("pages/how.html")


@bp.route("/healthz")
def healthz():
    try:
        db.scalar("SELECT 1 AS ok")
        return {"status": "ok"}, 200
    except Exception:
        return {"status": "database not reachable"}, 503


@bp.route("/dashboard")
@login_required
def dashboard():
    me = current_user()
    if me["role"] >= db.ROLE_ADMIN:
        return redirect(url_for("admin.dashboard"))    # admins don't have a member page
    p = members.profile(me["id"])
    pics = photos.list_for(me["id"], approved_only=False)
    n = lambda q, *a: db.scalar(q, a) or 0  # noqa: E731
    counts = {
        "new_interests": n("SELECT COUNT(*) AS n FROM pk_interests WHERE to_id = ? AND status = 'sent'", me["id"]),
        "accepted": n("SELECT COUNT(*) AS n FROM pk_interests WHERE (from_id = ? OR to_id = ?) AND status = 'accepted'",
                      me["id"], me["id"]),
        "unread": n("SELECT COUNT(*) AS n FROM pk_messages WHERE to_id = ? AND read_at IS NULL", me["id"]),
        "visitors": n("SELECT COUNT(*) AS n FROM pk_views WHERE viewed_id = ?", me["id"]),
    }
    from app.blueprints.family import booked_visit, meetings_of, stories_waiting_for
    cleared = bool(p.get("cleared_at"))
    journey = None if cleared else {           # D87: the steps before the family gets into the site
        "sent": p["status"] in ("pending", "approved"), "fee": members.visit_fee(me["id"]),
        "unlocked": members.visit_unlocked(me["id"]), "visited": bool(p.get("visited_at")),
        "needed": members.checks_needed(me["id"])}
    return render_template("pages/dashboard.html", p=p, journey=journey, meetings=meetings_of(me["id"], upcoming_only=True),
                           visit=booked_visit(me["id"]), stories_waiting=stories_waiting_for(me["id"]), ref=members.ref(me["id"]), counts=counts,
                           score=members.completeness(p, bool(pics)), missing=members.missing_required(p),
                           has_photo=bool(pics), my_photo=members.main_photo_id(me["id"]), order=forms.ORDER, steps=forms.STEPS,
                           has_video=bool(db.query("SELECT 1 AS x FROM pk_videos WHERE user_id = ?", (me["id"],), one=True)),
                           suggestions=[members.card(r) | {"photo": members.main_photo_id(r["user_id"])
                                                            if r["photo_visibility"] == "members" else None}
                                        for r in picks.today(me)] if p["status"] == "approved" and cleared else [])


@bp.route("/safety")
def safety():
    return render_template("pages/safety.html")


@bp.route("/terms")
def terms():
    return render_template("pages/terms.html")


@bp.route("/privacy")
def privacy():
    return render_template("pages/privacy.html")


@bp.route("/call/<int:cid>")
@login_required
def join_call(cid):
    """The person joins the call their matchmaker started (only their own call, only while it is open)."""
    c = calls.get(cid)
    if not c or c["member_id"] != current_user()["id"] or not calls.is_open(c):
        abort(404)
    return redirect(calls.url(c))


@bp.route("/lang/<code>")
def set_lang(code):
    """Header button: switch the site between English and Telugu (D75). Kept for a year in a cookie."""
    from flask import make_response, request, session
    from app.services import i18n
    code = code if code in i18n.LANGS else "en"
    session["lang"] = code
    back = request.referrer if request.referrer and request.referrer.startswith(request.host_url) else url_for("main.home")
    resp = make_response(redirect(back))
    resp.set_cookie("lang", code, max_age=365 * 24 * 3600, samesite="Lax")
    return resp



@bp.route("/help/how-pkbs-works.pdf")
def guide():
    """'How PKBS works' - the Family User Guide as a PDF, open to everyone (D96)."""
    from pathlib import Path
    from flask import abort, send_file
    path = Path(__file__).resolve().parents[2] / "manuals" / "PKBS_Family_User_Guide.pdf"
    if not path.exists():
        abort(404)
    return send_file(path, mimetype="application/pdf", download_name="How_PKBS_works.pdf")


MANUALS = {"family": ("PKBS_Family_User_Guide.pdf", "Family User Guide"),
           "pedda": ("PKBS_Matchmaker_Manual.pdf", "Matchmaker Manual"),
           "state": ("PKBS_State_Coordinator_Manual.pdf", "State Coordinator Manual"),
           "region": ("PKBS_Regional_Manager_Manual.pdf", "Regional Manager Manual"),
           "super": ("PKBS_Super_Admin_Manual.pdf", "Super User Manual"),
           "master": ("PKBS_Master_Manual.pdf", "System Manual")}


@bp.route("/help/manual")
@login_required
def manual():
    """My manual (D93): each person gets the PDF for their own role. D113: the Super Admin can open every manual
    (?which=family / pedda / state / region / super / master); the System (Master) Manual only for the Super Admin,
    never cached by the browser."""
    from pathlib import Path
    from flask import abort, send_file
    me = current_user()
    which = request.args.get("which")
    if me["role"] >= db.ROLE_SUPER:
        key = which if which in MANUALS else "super"
    elif me["role"] == db.ROLE_ADMIN:
        key = {"region": "region", "state": "state"}.get(me.get("staff_level") or "", "pedda")
    else:
        key = "family"
    name = MANUALS[key][0]
    path = Path(__file__).resolve().parents[2] / "manuals" / name
    if not path.exists():
        abort(404)
    resp = send_file(path, mimetype="application/pdf", download_name=name, as_attachment=request.args.get("download") == "1")
    if key == "master":
        resp.headers["Cache-Control"] = "no-store"
    return resp


@bp.route("/report-problem", methods=["POST"])
def report_problem():
    """D97 test site: 'Report a problem'. The tester types only what went wrong; who they are, their role and area,
    when they signed in, the page, the browser and the last pages they opened are added by the site and emailed
    to REPORT_TO (contact@pkbs.com)."""
    from datetime import datetime, timezone
    from flask import current_app, flash, session
    from app.services import mailer, org, security
    if not current_app.config.get("TEST_SITE"):
        abort(404)
    me = current_user()
    text = (request.form.get("message") or "").strip()[:4000]
    if not text:
        flash("Please write what went wrong.")
        return redirect(request.referrer or url_for("main.home"))
    if security.too_many(f"problem:{request.remote_addr}", 10, 3600):
        flash("Thank you - we already have several reports from you this hour.")
        return redirect(request.referrer or url_for("main.home"))
    p = members.profile(me["id"]) if me else None
    login_at = session.get("login_at")
    facts = [
        ("Reported by", f"{(p or {}).get('first_name') or ''} {(p or {}).get('last_name') or ''}".strip() or "Not signed in"),
        ("Email", me["email"] if me else "-"), ("Account no.", members.ref(me["id"]) if me else "-"),
        ("Role", org.title(me) if me else "Visitor"),
        ("Area", (me.get("staff_area") or (p or {}).get("state") or "-") if me else "-"),
        ("Signed in at (UTC)", datetime.fromtimestamp(login_at, timezone.utc).strftime("%Y-%m-%d %H:%M") if login_at else "-"),
        ("Sent at (UTC)", datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")),
        ("Page", (request.form.get("page") or request.referrer or "-")[:300]),
        ("Screen", (request.form.get("screen") or "-")[:40]),
        ("Browser", (request.headers.get("User-Agent") or "-")[:300]),
        ("Site", current_app.config["SITE_URL"]),
    ]
    trail = session.get("trail") or []
    mailer.send(current_app.config["REPORT_TO"], f"[PKBS test] Problem from {facts[3][1]}: {text[:60]}", "problem",
                message=text, facts=facts, trail=trail, background=True)
    security.audit("problem_report", me["id"] if me else None, text[:300])
    flash("Thank you! Your report was sent to the PKBS team.")
    return redirect(request.referrer or url_for("main.home"))
