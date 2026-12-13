"""Test set-up: a fresh in-memory database for every test, so nothing real is ever touched."""
import io
import re
from datetime import date

import pytest
from PIL import Image

from app import create_app, db
from app.services import mailer, security, site_switch


@pytest.fixture
def app():
    app = create_app({"DB_URL": "sqlite:///:memory:", "TESTING": True, "SECRET_KEY": "test",
                      "SERVER_NAME": "localhost", "FREE_INTERESTS_PER_DAY": 2})
    security._hits.clear()
    mailer.SENT.clear()
    with app.app_context():
        site_switch.set_live(True)        # most tests use the full site; test_coming_soon turns it off
        yield app


@pytest.fixture
def client(app):
    return app.test_client()


def csrf(client):
    """Read the form token the way a browser would (from any page with a form)."""
    html = client.get("/account/login").get_data(as_text=True)
    m = re.search(r'name="csrf_token" value="([^"]+)"', html)
    if not m:  # logged in: the login page redirects, so use the dashboard
        html = client.get("/dashboard", follow_redirects=True).get_data(as_text=True)   # admins go on to /admin
        m = re.search(r'name="csrf_token" value="([^"]+)"', html)
    return m.group(1)


def post(client, url, data=None, **kw):
    data = dict(data or {})
    data["csrf_token"] = csrf(client)
    return client.post(url, data=data, **kw)


def join(client, email, gender="Woman", first="Asha", birth="1995-04-01"):
    return post(client, "/account/join", {"email": email, "password": "goodpass123", "confirm": "goodpass123",
                                          "gender": gender, "first_name": first, "birth_date": birth,
                                          "created_for": "Myself", "agree": "1"})


def logout(client):
    post(client, "/account/logout")


def login(client, email):
    return post(client, "/account/login", {"email": email, "password": "goodpass123"})


FULL = {"last_name": "Rao", "height_cm": 165, "marital_status": "Never married", "mother_tongue": "Telugu",
        "religion": "Hindu", "city": "Charlotte", "state": "North Carolina", "education": "Master's",
        "profession": "Engineer", "about": "Kind, family-minded, loves music and hiking.", "diet": "Vegetarian"}


def make_live_member(client, email, gender="Woman", first="Asha", birth="1995-04-01", **extra):
    """A member with a complete, approved and cleared profile (fast, straight in the database)."""
    join(client, email, gender, first, birth)
    uid = db.scalar("SELECT id FROM pk_users WHERE email = ?", (email,))
    vals = dict(FULL, **extra)
    sets = ", ".join(f"{k} = ?" for k in vals)
    db.execute(f"UPDATE pk_profiles SET {sets}, status = 'approved', approved_at = ?, cleared_at = ? WHERE user_id = ?",
               (*vals.values(), db.now(), db.now(), uid))       # cleared = home visit + checks done (D87)
    db.execute("UPDATE pk_users SET email_verified = 1 WHERE id = ?", (uid,))
    logout(client)
    return uid


def make_role(email, role):
    db.execute("UPDATE pk_users SET role = ? WHERE email = ?", (role, email))


def jpeg_bytes(size=(600, 800), with_gps=False):
    img = Image.new("RGB", size, (200, 120, 90))
    out = io.BytesIO()
    if with_gps:
        exif = Image.Exif()
        exif[0x8825] = {2: (35.0, 13.0, 0.0)}   # GPS latitude
        img.save(out, "JPEG", exif=exif)
    else:
        img.save(out, "JPEG")
    return out.getvalue()


__all__ = ["csrf", "post", "join", "login", "logout", "make_live_member", "make_role", "jpeg_bytes", "date"]
