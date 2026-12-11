"""Public pages (home, safety, terms, privacy) and the member's own dashboard."""
from flask import Blueprint, abort, redirect, render_template, url_for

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
    return render_template("pages/dashboard.html", p=p, meetings=meetings_of(me["id"], upcoming_only=True),
                           visit=booked_visit(me["id"]), stories_waiting=stories_waiting_for(me["id"]), ref=members.ref(me["id"]), counts=counts,
                           score=members.completeness(p, bool(pics)), missing=members.missing_required(p),
                           has_photo=bool(pics), my_photo=members.main_photo_id(me["id"]), order=forms.ORDER, steps=forms.STEPS,
                           has_video=bool(db.query("SELECT 1 AS x FROM pk_videos WHERE user_id = ?", (me["id"],), one=True)),
                           suggestions=[members.card(r) | {"photo": members.main_photo_id(r["user_id"])
                                                            if r["photo_visibility"] == "members" else None}
                                        for r in picks.today(me)] if p["status"] == "approved" else [])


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

