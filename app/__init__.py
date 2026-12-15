"""PKBS: a matrimonial site for Indian families in the United States (more countries later).

Laptop:  python wsgi.py           Render:  gunicorn wsgi:app
Settings come from .env (laptop) or Render's Environment page; see .env.example.
"""
import os
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask, render_template, request

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")


def _db_url() -> str:
    url = os.getenv("DATABASE_URL", "")
    on_server = bool(os.getenv("RENDER") or os.getenv("GITHUB_ACTIONS"))
    if not on_server and os.getenv("DATABASE_URL_TEST"):
        url = os.environ["DATABASE_URL_TEST"]          # laptop: always the test database
    return url or "sqlite:///" + str(ROOT / "pkbs_local.db")


def create_app(test_config: dict | None = None) -> Flask:
    app = Flask(__name__)
    on_render = bool(os.getenv("RENDER"))
    app.config.update(
        SECRET_KEY=os.getenv("SECRET_KEY") or os.urandom(32),
        DB_URL=_db_url(),
        SITE_URL=os.getenv("SITE_URL", "http://127.0.0.1:5000").rstrip("/"),
        SITE_NAME=os.getenv("SITE_NAME", "PKBS"),
        MAX_CONTENT_LENGTH=8 * 1024 * 1024,          # photo uploads
        SEND_FILE_MAX_AGE_DEFAULT=60 * 60 * 24,      # D107: browsers keep pictures for a day (the CSS address changes on every deploy)
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=on_render,
        PERMANENT_SESSION_LIFETIME=60 * 60 * 24 * 14,
        FREE_INTERESTS_PER_DAY=int(os.getenv("FREE_INTERESTS_PER_DAY", "5")),
        TEST_SITE=(os.getenv("TEST_SITE") or "").strip().lower() in ("1", "true", "yes"),   # D97: the test copy
        REPORT_TO=os.getenv("REPORT_TO") or "contact@pkbs.com",
        TESTING=False,
    )
    if test_config:
        app.config.update(test_config)

    from app import db
    from app.services import org, portals, security, site_switch

    app.teardown_appcontext(db.release)   # D107: MySQL connection kept for the next page
    security.init_app(app)
    site_switch.init_app(app)          # Coming Soon page until pk_site_switch.live = TRUE

    from app.blueprints.admin import bp as admin_bp
    from app.blueprints.auth import bp as auth_bp
    from app.blueprints.billing import bp as billing_bp
    from app.blueprints.main import bp as main_bp
    from app.blueprints.match import bp as match_bp
    from app.blueprints.profile import bp as profile_bp
    from app.blueprints.family import bp as family_bp
    from app.blueprints.extras import bp as extras_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp, url_prefix="/account")
    app.register_blueprint(profile_bp, url_prefix="/profile")
    app.register_blueprint(match_bp)
    app.register_blueprint(admin_bp, url_prefix="/admin")
    app.register_blueprint(billing_bp, url_prefix="/plans")
    app.register_blueprint(family_bp, url_prefix="/family")
    from app.blueprints.plan import bp as plan_bp
    app.register_blueprint(plan_bp, url_prefix="/plan")         # D112: Plan my wedding
    app.register_blueprint(extras_bp)                       # video, selfie, kundli, app + bell, today's 5

    from app.services import choices, forms, google_login, logo

    from flask import url_for

    # Pictures of one person: the woman is in basics.jpg, the man in about.jpg.
    PERSON_ART = {"basics", "about"}
    ART_STANDIN = {"young_couple": "hero_couple"}   # D156: new picture -> the picture shown until it is made

    def art(name: str, gender: str | None = None) -> str:
        """A page picture: the photo (img/photos/<name>.jpg, made by scripts/make_photos.py) when it exists,
        otherwise the drawn picture (img/art/<name>.svg, made by scripts/make_art.py).
        For a one-person picture, pass the profile's gender so a man sees a man and a woman sees a woman."""
        if name in PERSON_ART and gender in ("Man", "Woman"):
            name = "about" if gender == "Man" else "basics"
        if name in ART_STANDIN and not (Path(app.static_folder) / "img" / "photos" / f"{name}.jpg").exists():
            name = ART_STANDIN[name]                    # D156: until the new photo is made, show the old one
        if (Path(app.static_folder) / "img" / "photos" / f"{name}.jpg").exists():
            return url_for("static", filename=f"img/photos/{name}.jpg")
        return url_for("static", filename=f"img/art/{name}.svg")

    # the stylesheet's change time goes into its address, so browsers fetch the new one after every deploy
    css_file = os.path.join(app.static_folder, "css", "pkbs.css")
    css_v = str(int(os.path.getmtime(css_file))) if os.path.exists(css_file) else "1"
    # D110: every new build (deploy) signs everyone out once. Render checks the code out fresh for each build, so the
    # file time changes; the commit is added too. All workers of one build share the same value.
    app.config.setdefault("BUILD_ID", f"{(os.getenv('RENDER_GIT_COMMIT') or 'local')[:12]}-{css_v}")

    @app.context_processor
    def _globals():
        return {"C": choices, "site_name": app.config["SITE_NAME"], "art": art,
                "ROLE_NAME": {1: "Member", 2: "Matchmaker", 3: "Super Admin"},
                "PEDDA": i18n.t("Matchmaker"), "PEDDALU": i18n.t("Matchmakers"), "ringing": _ringing(), "bell": _bell(),
                "t": i18n.t, "LANG": i18n.lang(), "LANGS": i18n.LANGS,
                "STEP_ICONS": forms.STEP_ICONS, "founding": _founding(), "admin_side": _admin_side(),
                "member_side": _member_side(), "css_v": css_v, "approvals_n": _approvals(), "staff_title": org.title, "nav_on": _nav_on, "how_label": org.how_label, "post_counts": org.post_counts, "portal_ok": _portal_ok, "PORTALS": portals.PORTALS, "logo_words": logo.words_for, "google_on": google_login.enabled()}

    def _side(u):
        """Which left menu this page gets (D83/D84): "admin" for staff, "member" for members, on every
        logged-in page except the home page. The top header then keeps only the main few links."""
        from flask import request
        if not u or request.endpoint in (None, "main.home", "static"):
            return None
        return "admin" if u["role"] >= 2 else "member"

    def _admin_side():
        from app.services.security import current_user
        try:
            return _side(current_user()) == "admin"
        except Exception:
            return False

    def _member_side():
        from app.services.security import current_user
        try:
            return _side(current_user()) == "member"
        except Exception:
            return False

    def _founding():
        """The founding-families offer, shown to free members only (D80)."""
        from app.services.security import current_user
        try:
            u = current_user()
            if not u or u["role"] != 1 or u.get("plan") == "premium":
                return None
            from app.blueprints.billing import founding_offer
            return founding_offer()
        except Exception:
            return None

    from app.services import i18n                         # Telugu / English (D75)

    def _bell():
        """Unread notifications for the bell in the header."""
        from app.services import notify
        from app.services.security import current_user
        try:
            u = current_user()
            return notify.unread(u["id"]) if u else 0
        except Exception:
            return 0

    def _nav_on(endpoint, args=None):
        """Is this menu link the page we are on? Links that differ only by ?mine=1 / ?area=1 / level are told apart."""
        if request.endpoint != endpoint:
            return False
        here = {**request.args.to_dict(), **(request.view_args or {})}
        if args:
            return all(str(here.get(k)) == str(v) for k, v in args.items())
        return not any(here.get(k) for k in ("mine", "area", "admin", "unassigned"))

    def _portal_ok(key):
        """D117: may the signed-in staff member open this portal?"""
        from app.services.security import current_user
        try:
            return portals.can(current_user(), key)
        except Exception:                              # noqa: BLE001
            return False

    def _approvals():
        """D88: how many requests wait for the Super Admin (the glowing button in the header)."""
        from flask import g
        from app.services.security import current_user
        if hasattr(g, "_pk_approvals_n"):                # D107: counted once per page load
            return g._pk_approvals_n
        g._pk_approvals_n = 0
        try:
            u = current_user()
            if not u or u["role"] < db.ROLE_ADMIN or (u["role"] < db.ROLE_SUPER and not u.get("staff_level")):
                return 0
            n = len(org.waiting_for(u, own_only=True))   # D91: what waits at this person's own level
            if u["role"] >= db.ROLE_SUPER:
                n += db.scalar("SELECT COUNT(*) AS n FROM pk_member_log WHERE kind = 'escalate' AND resolved_at IS NULL") or 0
            g._pk_approvals_n = n
            return n
        except Exception:
            return 0

    @app.before_request
    def _fresh_memo():
        """D107: the per-page stores start empty on every request (tests can share one app context)."""
        from flask import g
        g.pop("_pk_memo", None)
        g.pop("_pk_approvals_n", None)
        g.pop("_pk_portals", None)

    @app.before_request
    def _trail():
        """D97 test site: remember the last pages a tester opened, so a problem report shows how they got there."""
        if not app.config.get("TEST_SITE") or request.method != "GET" or (request.endpoint or "") in ("static", None):
            return None
        from flask import session
        from datetime import datetime as _dt, timezone as _tz
        trail = (session.get("trail") or [])[-11:]
        trail.append(f"{_dt.now(_tz.utc):%H:%M:%S} {request.full_path.rstrip('?')[:120]}")
        session["trail"] = trail
        return None

    # D87: a family gets into the site only after the home visit and the checks ("cleared").
    # Until then they can still sign in to finish the profile, pay the visit fee, book the visit and see Plans.
    LOCKED = ("match.", "extras.today", "family.meetups", "family.rsvp")

    @app.before_request
    def _until_cleared():
        from flask import flash, redirect, url_for
        from app.services import members
        from app.services.security import current_user
        ep = request.endpoint or ""
        if not (ep.startswith(LOCKED) or ep == "profile.view"):
            return None
        u = current_user()
        if not u or u["role"] != db.ROLE_MEMBER or members.is_cleared(u["id"]):
            return None
        if ep == "profile.view" and (request.view_args or {}).get("uid") == u["id"]:
            return None                        # their own profile is fine
        flash("Your profile opens to other families after your home visit and document checks. Here are your next steps.")
        return redirect(url_for("main.dashboard") + "#steps")

    def _ringing():
        """An open call for the signed-in person (shows the "Join call" bar on every page)."""
        from app.services import calls
        from app.services.security import current_user
        try:
            u = current_user()
            return calls.ringing_for(u["id"]) if u else None
        except Exception:
            return None

    @app.errorhandler(403)
    def _403(_):
        return render_template("pages/error.html", code=403, title="This page is private",
                               message="You don't have permission to open this page."), 403

    @app.errorhandler(404)
    def _404(_):
        return render_template("pages/error.html", code=404, title="Page not found",
                               message="This page may have moved, or the link has a typo."), 404

    @app.errorhandler(413)
    def _413(_):
        return render_template("pages/error.html", code=413, title="That file is too big",
                               message="Please choose a photo smaller than 8 MB."), 413

    @app.errorhandler(500)
    def _500(e):
        app.logger.error("Server error on %s %s", request.method, request.path,
                         exc_info=getattr(e, "original_exception", e))
        return render_template("pages/error.html", code=500, title="Something went wrong",
                               message="We have noted it and will fix it soon. Please try again in a moment."), 500

    with app.app_context():
        if app.config["DB_URL"].startswith("sqlite"):
            db.create_schema()          # SQLite (tests and quick local runs) builds itself

    return app
