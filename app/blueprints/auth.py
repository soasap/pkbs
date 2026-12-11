"""Join, confirm email, log in and out, forgot password, change password, hide or delete account."""
import hashlib
import re
from datetime import date

from flask import Blueprint, abort, current_app, flash, redirect, render_template, request, session, url_for
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer

from app import db
from app.services import mailer, security
from app.services.security import current_user, login_required

bp = Blueprint("auth", __name__)
EMAIL_RE = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]{2,}")
MIN_AGE = 18


def _signer(salt):
    return URLSafeTimedSerializer(current_app.config["SECRET_KEY"], salt=salt)


def _fp(text: str) -> str:
    return hashlib.sha256((text or "").encode()).hexdigest()[:16]


def age_on(birth: date, today: date | None = None) -> int:
    today = today or date.today()
    return today.year - birth.year - ((today.month, today.day) < (birth.month, birth.day))


def _safe_next(target: str) -> str:
    return target if target and target.startswith("/") and not target.startswith("//") else url_for("main.dashboard")


def send_verify_email(user):
    token = _signer("verify").dumps({"id": user["id"], "e": _fp(user["email"])})
    mailer.send(user["email"], "Please confirm your email", "verify",
                link=url_for("auth.verify", token=token, _external=True))


# ---------- join ----------
@bp.route("/join", methods=["GET", "POST"])
def join():
    if current_user():
        return redirect(url_for("main.dashboard"))
    form = request.form
    if request.method == "POST":
        if security.too_many(f"join:{security.client_ip()}", 8, 3600):
            flash("Too many sign-ups from this connection. Please try again later.")
            return render_template("auth/join.html", form=form), 429
        email = form.get("email", "").strip().lower()
        password = form.get("password", "")
        try:
            birth = date.fromisoformat(form.get("birth_date", ""))
        except ValueError:
            birth = None
        problem = None
        if not EMAIL_RE.fullmatch(email) or len(email) > 255:
            problem = "Please enter a valid email address."
        elif security.password_problem(password):
            problem = security.password_problem(password)
        elif password != form.get("confirm", ""):
            problem = "The two passwords do not match."
        elif form.get("gender") not in ("Woman", "Man"):
            problem = "Please choose whether the profile is for a bride or a groom."
        elif not birth or age_on(birth) < MIN_AGE:
            problem = f"Members must be at least {MIN_AGE} years old."
        elif age_on(birth) > 90:
            problem = "Please check the date of birth."
        elif not form.get("agree"):
            problem = "Please accept the Terms and Privacy Policy."
        elif db.query("SELECT id FROM pk_users WHERE email = ?", (email,), one=True):
            problem = "That email already has an account. Please log in, or use Forgot password."
        if problem:
            flash(problem)
            return render_template("auth/join.html", form=form), 400
        now = db.now()
        uid = db.execute("INSERT INTO pk_users (email, password_hash, created_at) VALUES (?, ?, ?)",
                         (email, security.hash_password(password), now))
        gender = form["gender"]
        db.execute("INSERT INTO pk_profiles (user_id, status, created_for, first_name, gender, looking_for, "
                   "birth_date, updated_at) VALUES (?, 'draft', ?, ?, ?, ?, ?, ?)",
                   (uid, form.get("created_for") or "Myself", form.get("first_name", "").strip()[:50], gender,
                    "Man" if gender == "Woman" else "Woman", birth.isoformat(), now))
        user = db.query("SELECT * FROM pk_users WHERE id = ?", (uid,), one=True)
        send_verify_email(user)
        security.login_user(user)
        flash("Welcome! We sent you an email to confirm your address. Next, let's build your profile.")
        return redirect(url_for("profile.edit", step="basics"))
    return render_template("auth/join.html", form=form)


@bp.route("/verify/<token>")
def verify(token):
    try:
        data = _signer("verify").loads(token, max_age=7 * 24 * 3600)
    except (BadSignature, SignatureExpired):
        flash("That confirmation link is not valid any more. Log in and ask for a new one.")
        return redirect(url_for("auth.login"))
    user = db.query("SELECT * FROM pk_users WHERE id = ?", (data["id"],), one=True)
    if user and _fp(user["email"]) == data["e"]:
        db.execute("UPDATE pk_users SET email_verified = 1 WHERE id = ?", (user["id"],))
        flash("Thank you, your email is confirmed.")
    return redirect(url_for("main.dashboard") if current_user() else url_for("auth.login"))


@bp.route("/verify/resend", methods=["POST"])
@login_required
def resend_verify():
    u = current_user()
    if not security.too_many(f"verify:{u['id']}", 3, 3600):
        send_verify_email(u)
    flash("We sent a new confirmation email.")
    return redirect(url_for("main.dashboard"))


# ---------- log in and out ----------
@bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user():
        return redirect(url_for("main.dashboard"))
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        ip_key, email_key = f"login:{security.client_ip()}", f"login:{email}"
        if security.too_many(ip_key, 20, 900) or security.too_many(email_key, 8, 900):
            flash("Too many tries. Please wait 15 minutes and try again.")
            return render_template("auth/login.html"), 429
        user = db.query("SELECT * FROM pk_users WHERE email = ?", (email,), one=True)
        if not user or not security.check_password(user["password_hash"], request.form.get("password", "")):
            flash("The email or password is not right.")
            return render_template("auth/login.html"), 401
        if not user["is_active"]:
            flash("This account is suspended. Please contact us if you think this is a mistake.")
            return render_template("auth/login.html"), 403
        security.login_user(user)
        return redirect(_safe_next(request.args.get("next", "")))
    return render_template("auth/login.html")


@bp.route("/logout", methods=["POST"])
def logout():
    security.logout_user()
    flash("You are logged out.")
    return redirect(url_for("main.home"))


# ---------- forgot password ----------
@bp.route("/forgot", methods=["GET", "POST"])
def forgot():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        if not security.too_many(f"forgot:{security.client_ip()}", 5, 3600):
            user = db.query("SELECT * FROM pk_users WHERE email = ?", (email,), one=True)
            if user and user["is_active"]:
                token = _signer("reset").dumps({"id": user["id"], "p": _fp(user["password_hash"])})
                mailer.send(email, "Reset your password", "reset",
                            link=url_for("auth.reset", token=token, _external=True))
        flash("If that email has an account, we sent a link to reset the password. It works for one hour.")
        return redirect(url_for("auth.login"))
    return render_template("auth/forgot.html")


@bp.route("/reset/<token>", methods=["GET", "POST"])
def reset(token):
    try:
        data = _signer("reset").loads(token, max_age=3600)
    except (BadSignature, SignatureExpired):
        data = None
    user = db.query("SELECT * FROM pk_users WHERE id = ?", (data["id"],), one=True) if data else None
    if not user or _fp(user["password_hash"]) != data["p"]:
        return render_template("auth/reset.html", expired=True)
    if request.method == "POST":
        pw = request.form.get("password", "")
        problem = security.password_problem(pw) or (
            "The two passwords do not match." if pw != request.form.get("confirm") else None)
        if problem:
            flash(problem)
        else:
            db.execute("UPDATE pk_users SET password_hash = ?, session_version = session_version + 1 WHERE id = ?",
                       (security.hash_password(pw), user["id"]))
            security.logout_user()
            flash("Your password is changed. Please log in with the new one.")
            return redirect(url_for("auth.login"))
    return render_template("auth/reset.html", expired=False)


# ---------- account settings ----------
@bp.route("/settings", methods=["GET", "POST"])
@login_required
def settings():
    u = current_user()
    if request.method == "POST":
        action = request.form.get("action")
        if action == "password":
            new = request.form.get("password", "")
            if not security.check_password(u["password_hash"], request.form.get("current", "")):
                flash("The current password is not right.")
            elif security.password_problem(new):
                flash(security.password_problem(new))
            elif new != request.form.get("confirm"):
                flash("The two new passwords do not match.")
            else:
                db.execute("UPDATE pk_users SET password_hash = ?, session_version = session_version + 1 WHERE id = ?",
                           (security.hash_password(new), u["id"]))
                security.login_user(db.query("SELECT * FROM pk_users WHERE id = ?", (u["id"],), one=True))
                flash("Password changed. Other devices are logged out.")
        elif action == "hide":
            hidden = 1 if request.form.get("hidden") == "1" else 0
            db.execute("UPDATE pk_profiles SET hidden = ? WHERE user_id = ?", (hidden, u["id"]))
            flash("Your profile is hidden from search." if hidden else "Your profile is visible again.")
        elif action == "delete":
            if not security.check_password(u["password_hash"], request.form.get("current", "")):
                flash("Please type your password to delete the account.")
            elif u["role"] >= db.ROLE_SUPER:
                flash("The Super Admin account cannot be deleted here.")
            else:
                delete_member(u["id"])
                security.logout_user()
                flash("Your account and profile are deleted. We wish you all the best.")
                return redirect(url_for("main.home"))
        return redirect(url_for("auth.settings"))
    prof = db.query("SELECT hidden FROM pk_profiles WHERE user_id = ?", (u["id"],), one=True) or {"hidden": 0}
    return render_template("auth/settings.html", hidden=prof["hidden"])


def delete_member(uid: int) -> None:
    """Removes a member. The database links (ON DELETE CASCADE) remove their profile, photos, interests,
    messages and lists; reports and admin records are kept with the member link cleared."""
    db.execute("UPDATE pk_reports SET details = NULL WHERE reporter_id = ?", (uid,))
    db.execute("DELETE FROM pk_users WHERE id = ?", (uid,))
    db.execute("INSERT INTO pk_audit (actor_id, target_id, action, details, created_at) VALUES (?, ?, ?, ?, ?)",
               (None, None, "account_deleted", f"member #{uid}", db.now()))
