"""My profile: fill it in step by step, add photos, send it for approval, and view other profiles."""
from flask import Blueprint, Response, abort, flash, redirect, render_template, request, url_for

from app import db
from app.services import choices as C, forms, members, org, photos, security, youth
from app.services.security import current_user, login_required

bp = Blueprint("profile", __name__)


# ---------- edit my profile (one step at a time) ----------
@bp.route("/edit/<step>", methods=["GET", "POST"])
@login_required
def edit(step):
    if step not in forms.ORDER:
        abort(404)
    me = current_user()
    p = members.profile(me["id"])
    if step == "photos":
        return redirect(url_for("profile.my_photos"))
    if request.method == "POST":
        values, problems = forms.clean(step, request.form)
        if problems:
            for msg in problems:
                flash(msg)
            p.update(values)
            return render_template("profile/edit.html", step=step, p=p, steps=forms.STEPS, order=forms.ORDER, limits=forms.TEXT_LIMITS, rows=forms.layout(step),
                           work_fields=forms.WORK_FIELDS, place_fields=forms.PLACE_FIELDS, wide_kinds=forms.WIDE_KINDS,
                           my_photo=members.main_photo_id(current_user()["id"])), 400
        sets = ", ".join(f"{k} = ?" for k in values)
        # Changing an approved profile sends it back for a quick check.
        status = "pending" if p["status"] in ("approved", "rejected") else p["status"]
        db.execute(f"UPDATE pk_profiles SET {sets}, status = ?, updated_at = ? WHERE user_id = ?",
                   (*values.values(), status, db.now(), me["id"]))
        if step == "location":
            from app.services import assign
            moved = (values.get("city") or "").lower() != (p.get("city") or "").lower() or values.get("state") != p.get("state")
            assign.assign(me["id"], force=moved)
        if status == "pending" and p["status"] == "approved":
            flash("Saved. Because the profile changed, an admin will check it again soon.")
        nxt = forms.ORDER[forms.ORDER.index(step) + 1]
        return redirect(url_for("profile.edit", step=nxt) if request.form.get("go") == "next"
                        else url_for("profile.edit", step=step))
    return render_template("profile/edit.html", step=step, p=p, steps=forms.STEPS, order=forms.ORDER, limits=forms.TEXT_LIMITS, rows=forms.layout(step),
                           work_fields=forms.WORK_FIELDS, place_fields=forms.PLACE_FIELDS, wide_kinds=forms.WIDE_KINDS,
                           my_photo=members.main_photo_id(current_user()["id"]))


@bp.route("/submit", methods=["POST"])
@login_required
def submit():
    """Send the finished profile to the admins for approval."""
    me = current_user()
    p = members.profile(me["id"])
    missing = members.missing_required(p)
    if missing:
        flash("Please finish these first: " + ", ".join(m.replace("_", " ") for m in missing) + ".")
        return redirect(url_for("main.dashboard"))
    if not me["email_verified"]:
        flash("Please confirm your email address first (check your inbox).")
        return redirect(url_for("main.dashboard"))
    db.execute("UPDATE pk_profiles SET status = 'pending', updated_at = ? WHERE user_id = ?", (db.now(), me["id"]))
    flash("Thank you! Your profile is with our team for a quick check, usually within a day.")
    return redirect(url_for("main.dashboard"))


# ---------- my photos ----------
@bp.route("/photos", methods=["GET", "POST"])
@login_required
def my_photos():
    me = current_user()
    p = members.profile(me["id"])
    if request.method == "POST":
        action = request.form.get("action")
        if action == "upload":
            f = request.files.get("photo")
            if security.too_many(f"photo:{me['id']}", 20, 3600):
                flash("Too many uploads. Please try again later.")
            elif not f or not f.filename:
                flash("Please choose a photo.")
            else:
                try:
                    kind = request.form.get("kind", "self")
                    photos.add(me["id"], f.read(), kind)
                    flash("Parents' photo added. Families see it only after both of you accept an interest."
                          if kind == "parents" else "Photo added. It will show to others after a quick check.")
                except photos.PhotoError as e:
                    flash(str(e))
        elif action in ("delete", "main"):
            pid = request.form.get("photo_id", type=int)
            own = db.query("SELECT id FROM pk_photos WHERE id = ? AND user_id = ?", (pid, me["id"]), one=True)
            if own and action == "delete":
                db.execute("DELETE FROM pk_photos WHERE id = ?", (pid,))
                if not db.scalar("SELECT COUNT(*) AS n FROM pk_photos WHERE user_id = ? AND is_main = 1", (me["id"],)):
                    first = db.scalar("SELECT id FROM pk_photos WHERE user_id = ? ORDER BY id LIMIT 1", (me["id"],))
                    if first:
                        db.execute("UPDATE pk_photos SET is_main = 1 WHERE id = ?", (first,))
            elif own:
                db.execute("UPDATE pk_photos SET is_main = 0 WHERE user_id = ?", (me["id"],))
                db.execute("UPDATE pk_photos SET is_main = 1 WHERE id = ?", (pid,))
        elif action == "visibility":
            vis = request.form.get("photo_visibility")
            if vis in ("members", "accepted", "hidden"):
                db.execute("UPDATE pk_profiles SET photo_visibility = ? WHERE user_id = ?", (vis, me["id"]))
                flash("Photo privacy saved.")
        return redirect(url_for("profile.my_photos"))
    return render_template("profile/photos.html", p=p, photos=photos.list_for(me["id"], approved_only=False),
                           parent_photos=photos.list_for(me["id"], approved_only=False, kind="parents"),
                           max_photos=photos.MAX_PHOTOS, max_parent=photos.MAX_PARENT_PHOTOS, order=forms.ORDER, steps=forms.STEPS, step="photos")


@bp.route("/photo/<int:photo_id>")
@bp.route("/photo/<int:photo_id>/<size>")
@login_required
def photo(photo_id, size="thumb"):
    """Sends a photo only to someone allowed to see it."""
    me = current_user()
    col = "data" if size == "full" else "thumb"          # D107: read only the size that is sent
    ph = db.query(f"SELECT id, user_id, status, {col} AS img, kind FROM pk_photos WHERE id = ?", (photo_id,), one=True)
    if not ph:
        abort(404)
    owner = members.profile(ph["user_id"])
    is_staff = me["role"] >= db.ROLE_ADMIN
    if me["id"] != ph["user_id"] and not is_staff:
        if ph["status"] != "approved" or not members.can_view(me, owner) or not members.can_see_photos(me, owner):
            abort(404)
        if ph["kind"] == "parents" and not members.can_see_contact(me, owner):
            abort(404)                                   # D94: parents' photos only after both accept
    resp = Response(bytes(ph["img"]), mimetype="image/jpeg")
    resp.headers["Cache-Control"] = "private, max-age=3600"
    return resp


@bp.route("/photo/<int:photo_id>/blur")
@login_required
def photo_blur(photo_id):
    """D52: before an interest is accepted, 'accepted-only' photos show softly blurred instead of not at all."""
    import io
    from PIL import Image, ImageFilter
    me = current_user()
    ph = db.query("SELECT user_id, status, thumb FROM pk_photos WHERE id = ?", (photo_id,), one=True)
    if not ph or ph["status"] != "approved":
        abort(404)
    owner = members.profile(ph["user_id"])
    if not members.can_view(me, owner) or owner["photo_visibility"] != "accepted":
        abort(404)
    img = Image.open(io.BytesIO(bytes(ph["thumb"]))).convert("RGB")
    img = img.resize((max(1, img.width // 8), max(1, img.height // 8))).resize(img.size).filter(ImageFilter.GaussianBlur(10))
    out = io.BytesIO()
    img.save(out, "JPEG", quality=70)
    resp = Response(out.getvalue(), mimetype="image/jpeg")
    resp.headers["Cache-Control"] = "private, max-age=3600"
    return resp


# ---------- view a profile ----------
@bp.route("/<int:uid>")
@login_required
def view(uid):
    me = current_user()
    p = members.profile(uid)
    if not members.can_view(me, p) or (me["role"] == db.ROLE_MEMBER and youth.hidden_by_work(me["id"], p)):
        abort(404)                                                    # D143: hidden from my own company
    if me["id"] != uid and not me.get("incognito"):                   # D143: browse quietly leaves no trace
        db.execute("DELETE FROM pk_views WHERE viewer_id = ? AND viewed_id = ?", (me["id"], uid))
        db.execute("INSERT INTO pk_views (viewer_id, viewed_id, viewed_at) VALUES (?, ?, ?)", (me["id"], uid, db.now()))
    show_photos = members.can_see_photos(me, p)
    pics = photos.list_for(uid, approved_only=(me["id"] != uid and me["role"] < db.ROLE_ADMIN)) if show_photos else []
    parent_pics = photos.list_for(uid, approved_only=(me["id"] != uid and me["role"] < db.ROLE_ADMIN), kind="parents") \
        if me["id"] == uid or me["role"] >= db.ROLE_ADMIN or members.can_see_contact(me, p) else []
    interest = members.interest_between(me["id"], uid)
    contact = members.can_see_contact(me, p)
    shortlisted = bool(db.query("SELECT 1 AS x FROM pk_shortlist WHERE user_id = ? AND target_id = ?",
                                (me["id"], uid), one=True))
    # Full name only after both accept; before that, first name and initial.
    name = f"{p['first_name'] or ''} {p['last_name'] or ''}".strip() if contact else members.display_name(p)
    # The private customer log: only matchmakers and the Super Admin, never the customer.
    log = staff = None
    from app.blueprints import family
    if me["role"] >= db.ROLE_ADMIN and me["id"] != uid:
        from app.blueprints.admin import LOG_KINDS, member_log
        log = {"rows": member_log(uid), "kinds": LOG_KINDS}
        staff = {"connections": family.connections_of(uid), "meetings": family.meetings_of(uid),
                 "visit": family.booked_visit(uid),
                 "refs": db.query("SELECT * FROM pk_references WHERE member_id = ? ORDER BY id", (uid,))}
    blurred = None
    if not show_photos and p["photo_visibility"] == "accepted":
        blurred = members.main_photo_id(uid)
    visited_by = db.scalar("SELECT first_name FROM pk_profiles WHERE user_id = ?", (p["visited_by"],)) \
        if p.get("visited_by") else None
    match = None
    if me["id"] != uid and me["role"] == db.ROLE_MEMBER:
        from app.services import scoring
        mine = members.profile(me["id"])
        if mine and mine.get("gender") != p.get("gender"):
            match = scoring.score(mine, p, scoring._taste(me["id"]))
    kundli = None
    if match is not None or (me["id"] != uid and me["role"] == db.ROLE_MEMBER):
        from app.services import kundli as K
        kundli = K.for_pair(members.profile(me["id"]) or {}, p)
    # Video: same privacy as photos; the owner and matchmakers also see one that is waiting for a check.
    v = db.query("SELECT status FROM pk_videos WHERE user_id = ?", (uid,), one=True)
    video = None
    if v and (me["id"] == uid or me["role"] >= db.ROLE_ADMIN):
        video = v["status"]
    elif v and v["status"] == "approved" and show_photos:
        video = "approved"
    from app.blueprints.admin import looks_after
    call_ok = me["role"] >= db.ROLE_ADMIN and looks_after(me, uid)
    checks = members.checks_of(uid) if p["role"] == db.ROLE_MEMBER else {}
    seen = [name for k, name, _ in members.CHECKS if k in checks]       # shown to everyone as ticks (labels only)
    checkin = None                                                        # D95: last visit check-in
    if staff is not None:
        checkin = db.query("SELECT c.*, p2.first_name AS by_name FROM pk_visit_checkins c LEFT JOIN pk_profiles p2 "
                           "ON p2.user_id = c.staff_id WHERE c.member_id = ? ORDER BY c.id DESC LIMIT 1", (uid,), one=True)
    verify = None                                                         # D86/D87 panel, staff only
    if staff is not None and p["role"] == db.ROLE_MEMBER:
        u = db.query("SELECT visit_fee, visit_paid_at FROM pk_users WHERE id = ?", (uid,), one=True)
        verify = {"edit": call_ok, "needed": members.checks_needed(uid), "fee": members.visit_fee(uid),
                  "own_fee": u["visit_fee"], "paid_at": u["visit_paid_at"], "unlocked": members.visit_unlocked(uid),
                  "asked": db.query("SELECT amount, asked_at FROM pk_requests WHERE member_id = ? AND kind = 'visit_fee' "
                                    "AND status = 'pending'", (uid,), one=True)}
    refs_ok = db.scalar("SELECT COUNT(*) AS n FROM pk_references WHERE member_id = ? AND status = 'confirmed'", (uid,)) or 0
    return render_template("profile/view.html", p=p, pics=pics, show_photos=show_photos, interest=interest,
                           contact=contact, shortlisted=shortlisted, age=members.age(p), name=name,
                           ref=members.ref(uid), mine=(me["id"] == uid), log=log, staff=staff,
                           blurred=blurred, visited_by=visited_by, refs_ok=refs_ok, match=match,
                           kundli=kundli, video=video, now_str=str(db.now()), call_ok=call_ok,
                           checks=checks, check_list=members.CHECKS, seen=seen, verify=verify,
                           org_regions=org.REGIONS, us_states=C.US_STATES,
                           parent_pics=parent_pics, heritage=members.heritage_label(p), checkin=checkin,
                           real=youth.is_real(p), replies=youth.reply_record(uid),           # D136, D137
                           prompts=youth.prompts_of(p))                                      # D141


# ---------- D141: profile prompts ----------
@bp.route("/prompts", methods=["GET", "POST"])
@login_required
def prompts():
    """Up to 3 short answers to fun questions, shown on the profile. No phone numbers, emails or links."""
    me = current_user()
    p = members.profile(me["id"])
    if not p or me["role"] != db.ROLE_MEMBER:
        abort(404)
    if request.method == "POST":
        pairs = [(request.form.get(f"q{i}", ""), request.form.get(f"a{i}", "")) for i in range(youth.PROMPT_MAX)]
        problem = youth.save_prompts(me["id"], pairs)
        flash(problem or "Saved. Your answers now show on your profile.")
        return redirect(url_for("profile.prompts"))
    have = youth.prompts_of(p)
    rows = have + [("", "")] * (youth.PROMPT_MAX - len(have))
    return render_template("profile/prompts.html", rows=rows, questions=youth.PROMPTS)


# ---------- D143: privacy ----------
@bp.route("/privacy", methods=["POST"])
@login_required
def privacy():
    """Settings: hide from people at my own company; browse quietly (no trace in 'who viewed me')."""
    me = current_user()
    if me["role"] != db.ROLE_MEMBER:
        abort(404)
    db.execute("UPDATE pk_profiles SET hide_same_work = ? WHERE user_id = ?", (1 if request.form.get("hide_same_work") else None, me["id"]))
    db.execute("UPDATE pk_users SET incognito = ? WHERE id = ?", (1 if request.form.get("incognito") else None, me["id"]))
    flash("Privacy saved.")
    return redirect(url_for("auth.settings"))
