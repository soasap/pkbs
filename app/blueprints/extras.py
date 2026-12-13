"""The five features the best sites in the world have (requirements D59 to D63), done the PKBS way.

  Video profile        a short video (up to 30 seconds) about yourself; a matchmaker checks it first (D59)
  Selfie check         a live selfie from the phone camera; the matchmaker compares it with the photos and
                       marks "Photo verified". The selfie is deleted right after the check (D60)
  Kundli match         36-point guna milan from star and rasi, on the profile page (D61, app/services/kundli.py)
  App + bell           install PKBS on the phone home screen (PWA) and a notification bell on every page (D62)
  Today's 5            five fresh hand-picked matches every day, also by email each morning (D63)
"""
import base64
import io
import json
import shutil
import subprocess
import tempfile

from flask import (Blueprint, Response, abort, current_app, flash, make_response, redirect, render_template, request,
                   send_from_directory, url_for)

from app import db
from app.services import mailer, members, notify, picks, security
from app.services.security import current_user, login_required, role_required

bp = Blueprint("extras", __name__)

VIDEO_MAX_BYTES = 7 * 1024 * 1024        # about 30 seconds from a phone at normal quality
VIDEO_MAX_SECONDS = 30


# ---------- D59: video profile ----------
def _video_type(data: bytes):
    """Only real video files: MP4 / MOV (phones) and WebM (computers)."""
    if len(data) > 12 and data[4:8] == b"ftyp":
        return "video/quicktime" if data[8:10] == b"qt" else "video/mp4"
    if data[:4] == b"\x1a\x45\xdf\xa3":
        return "video/webm"
    return None


def _seconds(data: bytes):
    """Length in seconds when ffprobe is on the computer; None when it is not (the matchmaker checks then)."""
    if not shutil.which("ffprobe"):
        return None
    with tempfile.NamedTemporaryFile(suffix=".video") as f:
        f.write(data)
        f.flush()
        try:
            out = subprocess.run(["ffprobe", "-v", "quiet", "-print_format", "json", "-show_format", f.name],
                                 capture_output=True, timeout=20, text=True).stdout
            return round(float(json.loads(out)["format"]["duration"]))
        except Exception:
            return None


@bp.route("/my-video", methods=["GET", "POST"])
@login_required
def my_video():
    me = current_user()
    if request.method == "POST":
        if request.form.get("action") == "delete":
            db.execute("DELETE FROM pk_videos WHERE user_id = ?", (me["id"],))
            flash("Video removed.")
            return redirect(url_for("extras.my_video"))
        f = request.files.get("video")
        data = f.read(VIDEO_MAX_BYTES + 1) if f and f.filename else b""
        kind = _video_type(data)
        secs = _seconds(data) if kind else None
        if security.too_many(f"video:{me['id']}", 6, 3600):
            flash("Too many uploads. Please try again later.")
        elif not data:
            flash("Please choose a video.")
        elif len(data) > VIDEO_MAX_BYTES:
            flash("This video is too big. Please keep it under 30 seconds (about 7 MB).")
        elif not kind:
            flash("Please upload an MP4, MOV or WebM video.")
        elif secs and secs > VIDEO_MAX_SECONDS + 2:
            flash(f"This video is {secs} seconds. Please keep it to {VIDEO_MAX_SECONDS} seconds.")
        else:
            db.execute("DELETE FROM pk_videos WHERE user_id = ?", (me["id"],))
            db.execute("INSERT INTO pk_videos (user_id, data, mime, seconds, status, created_at) "
                       "VALUES (?, ?, ?, ?, 'pending', ?)", (me["id"], data, kind, secs, db.now()))
            flash("Video saved. It will show on your profile after a quick check by your matchmaker.")
        return redirect(url_for("extras.my_video"))
    v = db.query("SELECT id, status, seconds, created_at FROM pk_videos WHERE user_id = ?", (me["id"],), one=True)
    return render_template("extras/my_video.html", v=v, max_seconds=VIDEO_MAX_SECONDS)


@bp.route("/video/<int:uid>")
@login_required
def video(uid):
    """Plays a member's video for people allowed to see their photos (the same privacy choice)."""
    me = current_user()
    v = db.query("SELECT data, mime, status FROM pk_videos WHERE user_id = ?", (uid,), one=True)
    if not v:
        abort(404)
    if me["id"] != uid and me["role"] < db.ROLE_ADMIN:
        owner = members.profile(uid)
        if v["status"] != "approved" or not members.can_view(me, owner) or not members.can_see_photos(me, owner):
            abort(404)
    resp = Response(bytes(v["data"]), mimetype=v["mime"])
    resp.headers["Cache-Control"] = "private, max-age=3600"
    return resp


def has_video(uid: int, approved_only=True) -> bool:
    q = "SELECT 1 AS x FROM pk_videos WHERE user_id = ?" + (" AND status = 'approved'" if approved_only else "")
    return bool(db.query(q, (uid,), one=True))


@bp.route("/admin/videos")
@role_required(db.ROLE_ADMIN)
def check_videos():
    rows = db.query("SELECT v.user_id, v.seconds, v.created_at, p.first_name, p.gender FROM pk_videos v "
                    "JOIN pk_profiles p ON p.user_id = v.user_id WHERE v.status = 'pending' ORDER BY v.id LIMIT 40")
    return render_template("extras/check_videos.html", rows=rows)


@bp.route("/admin/videos/<int:uid>/<decision>", methods=["POST"])
@role_required(db.ROLE_ADMIN)
def decide_video(uid, decision):
    if decision not in ("approve", "reject"):
        abort(404)
    me = current_user()
    if decision == "approve":
        db.execute("UPDATE pk_videos SET status = 'approved', checked_by = ? WHERE user_id = ?", (me["id"], uid))
        notify.add(uid, "Your video is now on your profile.", url_for("profile.view", uid=uid))
    else:
        db.execute("DELETE FROM pk_videos WHERE user_id = ?", (uid,))
        notify.add(uid, "Your video could not be used. Please record a new one (face clear, no contact details).",
                   url_for("extras.my_video"))
    security.audit(f"video_{decision}", uid)
    return redirect(url_for("extras.check_videos"))


# ---------- D60: selfie check ----------
def _small_jpeg(raw: bytes) -> bytes:
    from PIL import Image, ImageOps
    img = ImageOps.exif_transpose(Image.open(io.BytesIO(raw))).convert("RGB")
    img.thumbnail((640, 640))
    out = io.BytesIO()
    img.save(out, "JPEG", quality=80)
    return out.getvalue()


@bp.route("/selfie", methods=["GET", "POST"])
@login_required
def selfie():
    me = current_user()
    p = members.profile(me["id"])
    if request.method == "POST":
        raw = b""
        shot = request.form.get("shot") or ""
        if shot.startswith("data:image/"):
            try:
                raw = base64.b64decode(shot.split(",", 1)[1])
            except Exception:
                raw = b""
        elif request.files.get("selfie"):
            raw = request.files["selfie"].read(8 * 1024 * 1024)
        try:
            data = _small_jpeg(raw) if raw else None
        except Exception:
            data = None
        if security.too_many(f"selfie:{me['id']}", 6, 3600):
            flash("Too many tries. Please try again later.")
        elif not data:
            flash("We could not read that picture. Please try again.")
        else:
            db.execute("DELETE FROM pk_selfies WHERE user_id = ?", (me["id"],))
            db.execute("INSERT INTO pk_selfies (user_id, data, created_at) VALUES (?, ?, ?)", (me["id"], data, db.now()))
            flash("Thank you! Your matchmaker will compare it with your photos. The selfie is deleted after the check.")
        return redirect(url_for("extras.selfie"))
    waiting = bool(db.query("SELECT 1 AS x FROM pk_selfies WHERE user_id = ?", (me["id"],), one=True))
    resp = make_response(render_template("extras/selfie.html", p=p, waiting=waiting))
    resp.headers["Permissions-Policy"] = "camera=(self), microphone=(), geolocation=()"   # camera on this page only
    return resp


@bp.route("/admin/selfies")
@role_required(db.ROLE_ADMIN)
def check_selfies():
    rows = db.query("SELECT s.user_id, s.created_at, p.first_name, p.gender FROM pk_selfies s "
                    "JOIN pk_profiles p ON p.user_id = s.user_id ORDER BY s.id LIMIT 40")
    members.main_photo_ids([r["user_id"] for r in rows])
    for r in rows:
        r["photo"] = members.main_photo_id(r["user_id"])
    return render_template("extras/check_selfies.html", rows=rows)


@bp.route("/admin/selfie/<int:uid>.jpg")
@role_required(db.ROLE_ADMIN)
def selfie_image(uid):
    s = db.query("SELECT data FROM pk_selfies WHERE user_id = ?", (uid,), one=True)
    if not s:
        abort(404)
    resp = Response(bytes(s["data"]), mimetype="image/jpeg")
    resp.headers["Cache-Control"] = "no-store"
    return resp


@bp.route("/admin/selfie/<int:uid>/<decision>", methods=["POST"])
@role_required(db.ROLE_ADMIN)
def decide_selfie(uid, decision):
    if decision not in ("match", "nomatch"):
        abort(404)
    me = current_user()
    if decision == "match":
        db.execute("UPDATE pk_profiles SET photo_verified_at = ?, photo_verified_by = ? WHERE user_id = ?",
                   (db.now(), me["id"], uid))
        notify.add(uid, "Your photos are verified. A 'Photo verified' tick now shows on your profile.",
                   url_for("profile.view", uid=uid))
    else:
        notify.add(uid, "Your selfie did not match your photos. Please add a recent clear photo and try again.",
                   url_for("extras.selfie"))
    db.execute("DELETE FROM pk_selfies WHERE user_id = ?", (uid,))       # never kept after the check
    security.audit(f"selfie_{decision}", uid)
    return redirect(url_for("extras.check_selfies"))


# ---------- D62: notification bell ----------
@bp.route("/notifications")
@login_required
def notifications():
    me = current_user()
    rows = notify.latest(me["id"])
    notify.mark_read(me["id"])
    return render_template("extras/notifications.html", rows=rows)


# ---------- D62: app on the phone (PWA) ----------
@bp.route("/manifest.webmanifest")
def manifest():
    data = {"name": current_app.config["SITE_NAME"], "short_name": "PKBS", "start_url": "/dashboard",
            "display": "standalone", "background_color": "#fff8ef", "theme_color": "#8a1c2b",
            "description": "Pellichupulu · Kutumbalu · Bandhutvalu · Sambaralu",
            "icons": [{"src": url_for("static", filename="img/app-192.png"), "sizes": "192x192", "type": "image/png"},
                      {"src": url_for("static", filename="img/app-512.png"), "sizes": "512x512", "type": "image/png",
                       "purpose": "any maskable"}]}
    return Response(json.dumps(data), mimetype="application/manifest+json")


@bp.route("/sw.js")
def service_worker():
    """Served from the site root so it can look after every page."""
    resp = send_from_directory(current_app.static_folder, "js/sw.js", mimetype="application/javascript")
    resp.headers["Cache-Control"] = "no-cache"
    return resp


@bp.route("/app")
def install_app():
    return render_template("extras/install.html")


# ---------- D63: today's 5 ----------
@bp.route("/today")
@login_required
def today():
    me = current_user()
    p = members.profile(me["id"])
    if me["role"] >= db.ROLE_ADMIN:
        return render_template("extras/today.html", cards=[], staff=True)
    rows = picks.today(me) if p and p["status"] == "approved" else []
    members.main_photo_ids([r["user_id"] for r in rows])
    cards = [members.card(r) | {"photo": members.main_photo_id(r["user_id"]) if r["photo_visibility"] == "members" else None}
             for r in rows]
    return render_template("extras/today.html", cards=cards, staff=False, approved=p and p["status"] == "approved")


@bp.route("/daily-email", methods=["POST"])
@login_required
def daily_email():
    me = current_user()
    on = 1 if request.form.get("on") == "1" else 0
    db.execute("UPDATE pk_users SET daily_email = ? WHERE id = ?", (on, me["id"]))
    flash("Daily match email turned on." if on else "Daily match email turned off.")
    return redirect(request.referrer or url_for("main.dashboard"))


def send_daily(user: dict) -> int:
    """Makes today's picks for one member, rings the bell and emails them (used by scripts/send_daily_matches.py)."""
    rows = picks.today(user)
    if not rows:
        return 0
    link = url_for("extras.today", _external=True)
    notify.add(user["id"], f"Today's {len(rows)} matches are ready for you.", url_for("extras.today"))
    if user.get("daily_email", 1):
        mailer.send(user["email"], f"Today's {len(rows)} matches for you", "daily",
                    names=[members.display_name(r) for r in rows], link=link)
    return len(rows)
