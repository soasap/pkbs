"""Join, confirm email, log in and out, forgot password, change password, hide or delete account."""
import hashlib
import re
import secrets
from datetime import date

from flask import Blueprint, abort, current_app, flash, redirect, render_template, request, session, url_for
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer

from app import db
from app.services import choices as C, geo, mailer, security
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
    if request.args.get("mode") == "plan":             # D112: "Plan my wedding" on the same join page
        from app.blueprints import plan
        return plan.join()
    if current_user():
        return redirect(url_for("main.dashboard"))
    form = request.form
    if request.method == "POST":
        if security.too_many(f"join:{security.client_ip()}", 8, 3600):
            flash("Too many sign-ups from this connection. Please try again later.")
            return render_template("auth/join.html", form=form), 429
        email = form.get("email", "").strip().lower()
        password = form.get("password", "")
        by_google = bool(session.get("google_email")) and session.get("google_email") == email    # D155
        if by_google:
            password = secrets.token_urlsafe(24) + "aA1"           # nobody knows it; Forgot password sets a real one
        try:
            birth = date.fromisoformat(form.get("birth_date", ""))
        except ValueError:
            birth = None
        problem = None
        if not EMAIL_RE.fullmatch(email) or len(email) > 255:
            problem = "Please enter a valid email address."
        elif security.password_problem(password):
            problem = security.password_problem(password)
        elif not by_google and password != form.get("confirm", ""):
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
        elif db.scalar("SELECT COUNT(*) AS n FROM pk_departed WHERE email_hash = ? AND was_suspended = 1",
                       (email_hash(email),)):
            problem = "This email cannot be used to join. Please contact us if you think this is a mistake."
        if problem:
            flash(problem)
            return render_template("auth/join.html", form=form), 400
        now = db.now()
        uid = db.execute("INSERT INTO pk_users (email, password_hash, created_at) VALUES (?, ?, ?)",
                         (email, security.hash_password(password), now))
        gender = form["gender"]
        from app.services import youth
        referred_by = youth.referrer_from(form.get("ref", ""))                                # D150
        run_by = form.get("run_by") if form.get("run_by") in C.RUN_BY else \
            ("self" if (form.get("created_for") or "Myself") == "Myself" else "family")      # D140
        db.execute("INSERT INTO pk_profiles (user_id, status, created_for, first_name, gender, looking_for, "
                   "birth_date, updated_at, run_by) VALUES (?, 'draft', ?, ?, ?, ?, ?, ?, ?)",
                   (uid, form.get("created_for") or "Myself", form.get("first_name", "").strip()[:50], gender,
                    "Man" if gender == "Woman" else "Woman", birth.isoformat(), now, run_by))
        if referred_by:
            db.execute("UPDATE pk_profiles SET referred_by = ? WHERE user_id = ?", (referred_by, uid))
        # came back? link the new account to their old history line so matchmakers can check them
        before = db.scalar("SELECT id FROM pk_departed WHERE email_hash = ? ORDER BY id DESC LIMIT 1", (email_hash(email),))
        if before:
            db.execute("UPDATE pk_users SET returned_from = ? WHERE id = ?", (before, uid))
        if by_google:                                               # Google already checked the email
            db.execute("UPDATE pk_users SET email_verified = 1 WHERE id = ?", (uid,))
        user = db.query("SELECT * FROM pk_users WHERE id = ?", (uid,), one=True)
        if not by_google:
            send_verify_email(user)
        security.login_user(user)
        geo.record(uid, "signup")
        flash("Welcome! We sent you an email to confirm your address. Next, let's build your profile.")
        return redirect(url_for("profile.edit", step="basics"))
    if not form and session.get("google_email"):
        form = {"email": session["google_email"]}
    return render_template("auth/join.html", form=form, google_email=session.get("google_email"))


# ---------- D155: sign in with Google (members only) ----------
@bp.route("/google")
def google_start():
    """Continue with Google: sends a member to Google's own sign-in page (D155)."""
    from app.services import google_login
    if not google_login.enabled():
        flash("Sign in with Google is not switched on yet. Please use your email and password.")
        return redirect(url_for("auth.login"))
    state = secrets.token_urlsafe(24)
    session["g_state"] = state
    return redirect(google_login.auth_url(state, url_for("auth.google_back", _external=True)))


@bp.route("/google/back")
def google_back():
    """Google sends the member back here: log in, or finish joining with the email Google confirmed (D155)."""
    from app.services import google_login
    state = session.pop("g_state", None)
    if not google_login.enabled() or not state or request.args.get("state") != state or not request.args.get("code"):
        flash("Google sign-in did not finish. Please try again.")
        return redirect(url_for("auth.login"))
    if security.too_many(f"google:{security.client_ip()}", 20, 900):
        flash("Too many tries. Please wait 15 minutes and try again.")
        return redirect(url_for("auth.login"))
    email = google_login.email_from_code(request.args["code"], url_for("auth.google_back", _external=True))
    if not email:
        flash("Google could not confirm your email. Please try again, or use your email and password.")
        return redirect(url_for("auth.login"))
    user = db.query("SELECT * FROM pk_users WHERE email = ?", (email,), one=True)
    if user:
        if user["role"] >= 2:
            flash("Staff accounts sign in with their password and code, not Google.")
            return redirect(url_for("auth.login"))
        if not user["is_active"]:
            flash("This account is suspended. Please contact us if you think this is a mistake.")
            return redirect(url_for("auth.login"))
        security.login_user(user)
        db.execute("UPDATE pk_users SET email_verified = 1 WHERE id = ?", (user["id"],))
        geo.record(user["id"], "login")
        return redirect(url_for("main.dashboard"))
    session["google_email"] = email                       # new here: finish joining, no password needed
    flash("Google confirmed your email. A few details and your profile is ready.")
    return redirect(url_for("auth.join"))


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
    picked = request.args.get("mode") or request.form.get("mode")
    if request.method == "POST" and request.form.get("from") == "home" and picked not in ("match", "plan"):
        flash("Please select one of these: Find a match or Plan my wedding.")   # D123: home page choice is required
        return redirect(url_for("main.home"))
    mode = "plan" if picked == "plan" else "match"
    if mode == "plan":                                  # D112: Wedding Plan sign-in on the same page
        from app.blueprints import plan
        return plan.login()
    if current_user():
        return redirect(url_for("main.dashboard"))
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        ip_key, email_key = f"login:{security.client_ip()}", f"login:{email}"
        if security.too_many(ip_key, 20, 900) or security.too_many(email_key, 8, 900):
            flash("Too many tries. Please wait 15 minutes and try again.")
            return render_template("auth/login.html", mode=mode), 429
        user = db.query("SELECT * FROM pk_users WHERE email = ?", (email,), one=True)
        typed = request.form.get("password", "")
        parents = bool(user and user.get("family_hash") and not security.check_password(user["password_hash"], typed)
                       and security.check_password(user["family_hash"], typed))      # parents' login (D49)
        if not user or not (parents or security.check_password(user["password_hash"], typed)):
            flash("The email or password is not right.")
            return render_template("auth/login.html", mode=mode), 401
        if not user["is_active"]:
            flash("This account is suspended. Please contact us if you think this is a mistake.")
            return render_template("auth/login.html", mode=mode), 403
        security.login_user(user)
        if parents:
            session["family"] = True
            flash("Welcome! This is the parents' login: you can look at profiles and shortlist.")
        geo.record(user["id"], "login")
        return redirect(_safe_next(request.args.get("next", "")))
    return render_template("auth/login.html", mode=mode)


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
                delete_member(u["id"], "self", request.form.get("reason"), request.form.get("note"))
                security.logout_user()
                flash("Your account and profile are deleted. We wish you all the best.")
                return redirect(url_for("main.home"))
        return redirect(url_for("auth.settings"))
    prof = db.query("SELECT hidden, hide_same_work FROM pk_profiles WHERE user_id = ?", (u["id"],), one=True) or {"hidden": 0}
    from app.blueprints.billing import refund_options
    return render_template("auth/settings.html", hidden=prof["hidden"], leave_reasons=LEAVE_REASONS, me_profile=prof,
                           refunds=refund_options(u) if u["role"] == db.ROLE_MEMBER else [])


LEAVE_REASONS = ["Found my match on PKBS", "Found my match elsewhere", "Taking a break", "Not enough matches",
                 "Too expensive", "Privacy worries", "Other"]


def email_hash(email: str) -> str:
    """A one-way code for an email: we can recognise it again, but nobody can read it back."""
    import hashlib
    salt = current_app.config.get("SECRET_KEY") or ""
    return hashlib.sha256(f"{salt}:email:{email.strip().lower()}".encode()).hexdigest()


def delete_member(uid: int, how: str = "self", reason: str | None = None, note: str | None = None) -> None:
    """Removes a member. First a private history line is kept in pk_departed (when they joined and left, why,
    state, city, gender, birth year, community, plan, their matchmaker; no name, photos, phone or messages;
    email only as a hash). Then the database links (ON DELETE CASCADE) remove their profile, photos,
    interests, messages and lists; reports and admin records are kept with the member link cleared."""
    u = db.query("SELECT u.*, p.gender, p.birth_date, p.state, p.city, p.community FROM pk_users u "
                 "LEFT JOIN pk_profiles p ON p.user_id = u.id WHERE u.id = ?", (uid,), one=True)
    if u:
        born = str(u.get("birth_date") or "")[:4]
        db.execute("INSERT INTO pk_departed (email_hash, former_ref, joined_at, left_at, how, reason, note, gender, "
                   "birth_year, state, city, community, plan, was_suspended, former_admin_id) "
                   "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                   (email_hash(u["email"]), f"PK{10000 + uid}", u["created_at"], db.now(), how,
                    (reason or None) and reason[:40], (note or None) and note[:300], u.get("gender"),
                    int(born) if born.isdigit() else None, u.get("state"), u.get("city"), u.get("community"),
                    u["plan"], 0 if u["is_active"] else 1, u.get("admin_id")))
    db.execute("UPDATE pk_reports SET details = NULL WHERE reporter_id = ?", (uid,))
    from app.services import assign
    assign.move_members_of(uid)            # an Admin leaving: their members go to another admin first
    db.execute("DELETE FROM pk_users WHERE id = ?", (uid,))
    db.execute("INSERT INTO pk_audit (actor_id, target_id, action, details, created_at) VALUES (?, ?, ?, ?, ?)",
               (None, None, "account_deleted", f"member #{uid}", db.now()))
