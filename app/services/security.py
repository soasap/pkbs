"""Login sessions, roles, form protection (CSRF), simple rate limits and safety headers."""
import hmac
import secrets
import time
from datetime import timedelta
from functools import wraps

from flask import abort, current_app, flash, g, redirect, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from app import db

MIN_PASSWORD = 8


# ---------- passwords ----------
def hash_password(raw: str) -> str:
    return generate_password_hash(raw)


def check_password(stored: str, raw: str) -> bool:
    return bool(stored) and check_password_hash(stored, raw)


def password_problem(raw: str) -> str | None:
    if len(raw or "") < MIN_PASSWORD:
        return f"Please use at least {MIN_PASSWORD} characters for the password."
    if raw.lower() in {"password", "password1", "12345678", "123456789", "qwertyui", "iloveyou"}:
        return "That password is too easy to guess. Please choose another."
    return None


# ---------- who is logged in ----------
STAFF_IDLE_SECONDS = 30 * 60       # D82: matchmakers and the Super Admin log in again after 30 idle minutes


def login_user(user: dict) -> None:
    """Members stay logged in for 14 days. Staff (Admin, Super Admin) are asked for the password again
    when the browser is closed or after 30 minutes with no activity (D82)."""
    session.clear()
    session.permanent = user["role"] < 2
    session["uid"] = user["id"]
    session["sv"] = user["session_version"]
    session["seen"] = int(time.time())
    session["login_at"] = int(time.time())          # D97: shown in test-site problem reports
    session["build"] = current_app.config.get("BUILD_ID")   # D110: a new deploy asks everyone to sign in again
    db.execute("UPDATE pk_users SET last_login_at = ? WHERE id = ?", (db.now(), user["id"]))


def logout_user() -> None:
    session.clear()


def current_user():
    if "user" not in g:
        g.user = None
        uid = session.get("uid")
        if uid:
            u = db.query("SELECT * FROM pk_users WHERE id = ?", (uid,), one=True)
            # A suspended account, or a password change, ends every session.
            idle = int(time.time()) - session.get("seen", 0)
            if u and u["is_active"] and u["session_version"] == session.get("sv") \
                    and session.get("build") == current_app.config.get("BUILD_ID") \
                    and not (u["role"] >= 2 and idle > STAFF_IDLE_SECONDS):
                g.user = u
                if idle > 60:
                    session["seen"] = int(time.time())     # refresh at most once a minute
            else:
                session.clear()
    return g.user


def login_required(view):
    @wraps(view)
    def wrapped(*a, **kw):
        if not current_user():
            flash("Please log in first.")
            return redirect(url_for("auth.login", next=request.full_path))
        return view(*a, **kw)
    return wrapped


def role_required(level: int):
    def deco(view):
        @wraps(view)
        def wrapped(*a, **kw):
            u = current_user()
            if not u:
                return redirect(url_for("auth.login", next=request.full_path))
            if u["role"] < level:
                abort(403)
            return view(*a, **kw)
        return wrapped
    return deco


def is_premium(user) -> bool:
    if not user:
        return False
    if user["role"] >= db.ROLE_ADMIN:
        return True
    until = user.get("plan_until")
    if user.get("plan") == "premium" and until:
        if isinstance(until, str):
            from datetime import datetime
            until = datetime.fromisoformat(until)
        return until > db.now()
    return False


# ---------- form protection ----------
def csrf_token() -> str:
    if "csrf" not in session:
        session["csrf"] = secrets.token_urlsafe(32)
    return session["csrf"]


def _check_csrf():
    if request.method in ("POST", "PUT", "DELETE") and request.endpoint not in CSRF_EXEMPT:
        sent = request.form.get("csrf_token") or request.headers.get("X-CSRF-Token", "")
        if not sent or not hmac.compare_digest(sent, session.get("csrf", "")):
            abort(400, "The form expired. Please go back, refresh the page and try again.")


CSRF_EXEMPT = {"billing.webhook"}


# ---------- simple rate limits (per process; enough for one Render instance) ----------
_hits: dict = {}


def too_many(key: str, limit: int, per_seconds: int) -> bool:
    now = time.time()
    hits = [t for t in _hits.get(key, []) if now - t < per_seconds]
    hits.append(now)
    _hits[key] = hits
    return len(hits) > limit


def client_ip() -> str:
    return (request.headers.get("X-Forwarded-For") or request.remote_addr or "").split(",")[0].strip()


def audit(action: str, target_id=None, details: str = "") -> None:
    u = current_user()
    db.execute("INSERT INTO pk_audit (actor_id, target_id, action, details, created_at) VALUES (?, ?, ?, ?, ?)",
               (u["id"] if u else None, target_id, action[:50], (details or "")[:500], db.now()))


def init_app(app):
    app.permanent_session_lifetime = timedelta(days=14)

    @app.before_request
    def _before():
        g.pop("user", None)          # look up the logged-in member fresh for every request
        g.pop("planner", None)       # and the Wedding Plan account (D112)
        _check_csrf()

    @app.after_request
    def _headers(resp):
        resp.headers.setdefault("X-Content-Type-Options", "nosniff")
        resp.headers.setdefault("X-Frame-Options", "DENY")
        resp.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        resp.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
        if app.config["SESSION_COOKIE_SECURE"]:
            resp.headers.setdefault("Strict-Transport-Security", "max-age=31536000")
        if current_user() and resp.mimetype == "text/html":
            # Back button after logout shows nothing private. Only pages: pictures, styles and photos keep their
            # own caching, so a browser does not fetch them again on every page (D107 speed).
            resp.headers["Cache-Control"] = "no-store"
        return _gzip(resp)

    @app.context_processor
    def _ctx():
        u = current_user()
        return {"me": u, "csrf_token": csrf_token, "is_premium": is_premium(u),
                "ROLE_ADMIN": db.ROLE_ADMIN, "ROLE_SUPER": db.ROLE_SUPER}


def _gzip(resp):
    """D107 speed: pages travel about 4 times smaller when the browser accepts gzip (every browser does)."""
    import gzip
    from flask import request
    if (resp.direct_passthrough or resp.status_code < 200 or resp.status_code >= 300 or "Content-Encoding" in resp.headers
            or resp.mimetype not in ("text/html", "application/json", "text/css", "application/javascript")
            or "gzip" not in (request.headers.get("Accept-Encoding") or "").lower()):
        return resp
    data = resp.get_data()
    if len(data) < 1500:
        return resp
    resp.set_data(gzip.compress(data, compresslevel=5))
    resp.headers["Content-Encoding"] = "gzip"
    resp.headers["Vary"] = "Accept-Encoding"
    return resp
