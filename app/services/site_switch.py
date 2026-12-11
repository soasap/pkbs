"""The site's ON/OFF switch, kept in the database: table pk_site_switch, one row, column live.

live = FALSE (a new database starts here): visitors see only the Coming Soon page.
    Still open while OFF: sign-in pages (so the Super Admin can get in), /healthz and pictures/CSS.
    Admins and the Super Admin who are signed in see the whole site, to test it before launch.
live = TRUE: the full site is open to everyone.

Turn it on or off in MySQL Workbench (live database):
    UPDATE pk_site_switch SET live = TRUE;      -- site goes live
    UPDATE pk_site_switch SET live = FALSE;     -- back to Coming Soon
The site notices within 30 seconds; no restart or deploy needed.
"""
import time
from datetime import datetime

from flask import render_template, request

from app import db

CHECK_EVERY = 30                         # seconds between database look-ups
_cache = {"value": None, "at": 0.0}

# Pages that stay open while the site is OFF
OPEN_WHILE_OFF = {"static", "main.healthz", "auth.join", "auth.verify", "auth.resend",
                  "auth.login", "auth.logout", "auth.forgot", "auth.reset"}


def is_live() -> bool:
    now = time.monotonic()
    if _cache["value"] is None or now - _cache["at"] > CHECK_EVERY:
        try:
            _cache["value"] = bool(db.scalar("SELECT live FROM pk_site_switch WHERE id = 1"))
        except Exception:
            _cache["value"] = False          # database unreachable: show Coming Soon, never a broken site
        _cache["at"] = now
    return _cache["value"]


def set_live(on: bool) -> None:
    db.execute("UPDATE pk_site_switch SET live = ? WHERE id = 1", (1 if on else 0,))
    _cache["value"] = None                    # look again on the next request


def init_app(app):
    @app.before_request
    def _coming_soon():
        if request.endpoint in OPEN_WHILE_OFF or is_live():
            return None
        from app.services.security import current_user
        u = current_user()
        if u and u["role"] >= db.ROLE_ADMIN:
            return None                       # admins test the full site before launch
        return render_template("pages/coming_soon.html", year=datetime.now().year), 200
