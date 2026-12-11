"""PKBS checks: run with  python -m pytest -q   (uses a throwaway in-memory database)."""
import re
from datetime import date, timedelta

from conftest import jpeg_bytes, join, login, logout, make_live_member, make_role, post

from app import db
from app.services import mailer, members, photos


# ---------- public pages and safety basics ----------
def test_public_pages_open(client):
    for path in ["/", "/account/join", "/account/login", "/account/forgot", "/safety", "/terms", "/privacy", "/plans/",
                 "/healthz"]:
        assert client.get(path).status_code == 200, path


def test_member_pages_need_login(client):
    for path in ["/dashboard", "/search", "/matches", "/interests", "/messages", "/profile/edit/basics", "/admin/"]:
        r = client.get(path)
        assert r.status_code == 302 and "/account/login" in r.headers["Location"], path


def test_forms_need_the_csrf_token(client):
    r = client.post("/account/login", data={"email": "a@example.com", "password": "x"})
    assert r.status_code == 400


def test_safety_headers(client):
    r = client.get("/")
    assert r.headers["X-Frame-Options"] == "DENY" and r.headers["X-Content-Type-Options"] == "nosniff"


def test_friendly_404(client):
    r = client.get("/no-such-page")
    assert r.status_code == 404 and b"Page not found" in r.data


# ---------- joining ----------
def test_join_creates_account_and_sends_confirmation(client):
    r = join(client, "asha@example.com")
    assert r.status_code == 302 and "/profile/edit/basics" in r.headers["Location"]
    u = db.query("SELECT * FROM pk_users WHERE email = 'asha@example.com'", one=True)
    assert u and u["password_hash"].startswith(("scrypt:", "pbkdf2:"))      # never stored as plain text
    assert any("confirm" in m["subject"].lower() for m in mailer.SENT)


def test_join_refuses_under_18(client):
    too_young = (date.today() - timedelta(days=17 * 365)).isoformat()
    r = join(client, "kid@example.com", birth=too_young)
    assert r.status_code == 400 and b"at least 18" in r.data


def test_join_refuses_duplicate_email_and_weak_password(client):
    join(client, "dup@example.com")
    logout(client)
    assert join(client, "dup@example.com").status_code == 400
    r = post(client, "/account/join", {"email": "weak@example.com", "password": "12345678", "confirm": "12345678",
                                       "gender": "Man", "first_name": "R", "birth_date": "1990-01-01", "agree": "1"})
    assert r.status_code == 400


def test_email_confirmation_link_works(client):
    join(client, "v@example.com")
    link = re.search(r'href="([^"]+/account/verify/[^"]+)"', mailer.SENT[-1]["html"]).group(1)
    client.get(link.replace("http://localhost", ""))
    assert db.scalar("SELECT email_verified FROM pk_users WHERE email = 'v@example.com'") == 1


# ---------- login, logout, forgot password ----------
def test_login_logout(client):
    join(client, "l@example.com")
    logout(client)
    assert client.get("/dashboard").status_code == 302
    assert login(client, "l@example.com").status_code == 302
    assert client.get("/dashboard").status_code == 200


def test_wrong_password_and_rate_limit(client):
    join(client, "rl@example.com")
    logout(client)
    codes = [post(client, "/account/login", {"email": "rl@example.com", "password": "wrong"}).status_code
             for _ in range(9)]
    assert codes[0] == 401 and codes[-1] == 429


def test_forgot_password_full_flow(client):
    join(client, "f@example.com")
    logout(client)
    post(client, "/account/forgot", {"email": "f@example.com"})
    link = re.search(r'href="[^"]*(/account/reset/[^"]+)"', mailer.SENT[-1]["html"]).group(1)
    assert client.get(link).status_code == 200
    post(client, link, {"password": "brandnew123", "confirm": "brandnew123"})
    assert post(client, "/account/login", {"email": "f@example.com", "password": "brandnew123"}).status_code == 302
    logout(client)
    assert b"expired" in client.get(link).data                 # a used link stops working


def test_forgot_password_does_not_reveal_accounts(client):
    r = post(client, "/account/forgot", {"email": "nobody@example.com"}, follow_redirects=True)
    assert b"If that email has an account" in r.data and not mailer.SENT


# ---------- profile steps and approval ----------
def test_profile_steps_and_submit(client):
    join(client, "p@example.com")
    db.execute("UPDATE pk_users SET email_verified = 1 WHERE email = 'p@example.com'")
    post(client, "/profile/edit/basics", {"created_for": "Myself", "first_name": "Priya", "last_name": "Reddy",
                                          "height_cm": "160", "marital_status": "Never married",
                                          "mother_tongue": "Telugu", "religion": "Hindu"})
    post(client, "/profile/edit/location", {"city": "Dallas", "state": "Texas"})
    post(client, "/profile/edit/career", {"education": "Master's", "profession": "Doctor"})
    r = post(client, "/profile/edit/about", {"about": "Call me at 555-123-4567"})
    assert r.status_code == 400                                 # no phone numbers in "About me"
    post(client, "/profile/edit/about", {"about": "Warm, curious, loves cooking."})
    post(client, "/profile/submit")
    assert db.scalar("SELECT status FROM pk_profiles p JOIN pk_users u ON u.id = p.user_id "
                     "WHERE u.email = 'p@example.com'") == "pending"


def test_unapproved_profiles_are_invisible(client):
    a = make_live_member(client, "a@example.com", "Woman", "Anu")
    db.execute("UPDATE pk_profiles SET status = 'pending' WHERE user_id = ?", (a,))
    make_live_member(client, "b@example.com", "Man", "Ravi")
    login(client, "b@example.com")
    assert client.get(f"/profile/{a}").status_code == 404
    assert b"Anu" not in client.get("/search").data


def test_admin_approves_profile(client):
    a = make_live_member(client, "a@example.com", "Woman", "Anu")
    db.execute("UPDATE pk_profiles SET status = 'pending' WHERE user_id = ?", (a,))
    make_live_member(client, "boss@example.com", "Man", "Boss")
    make_role("boss@example.com", db.ROLE_ADMIN)
    login(client, "boss@example.com")
    assert b"Anu" in client.get("/admin/profiles").data
    post(client, f"/admin/profiles/{a}/approve")
    assert db.scalar("SELECT status FROM pk_profiles WHERE user_id = ?", (a,)) == "approved"
    assert db.scalar("SELECT COUNT(*) AS n FROM pk_audit WHERE action = 'profile_approve'") == 1


def test_members_cannot_open_admin(client):
    make_live_member(client, "m@example.com")
    login(client, "m@example.com")
    assert client.get("/admin/").status_code == 403


def test_admin_cannot_act_on_super_admin(client):
    make_live_member(client, "boss@example.com", "Man", "Boss")
    make_role("boss@example.com", db.ROLE_SUPER)
    make_live_member(client, "adm@example.com", "Man", "Adm")
    make_role("adm@example.com", db.ROLE_ADMIN)
    boss = db.scalar("SELECT id FROM pk_users WHERE email = 'boss@example.com'")
    login(client, "adm@example.com")
    assert post(client, f"/admin/members/{boss}/suspend").status_code == 403


# ---------- search, matches, interests, chat ----------
def test_search_shows_only_the_other_gender(client):
    make_live_member(client, "w@example.com", "Woman", "Wren")
    make_live_member(client, "m2@example.com", "Man", "Arjun")
    make_live_member(client, "m@example.com", "Man", "Kiran")
    login(client, "m@example.com")
    html = client.get("/search").get_data(as_text=True)
    assert "Wren" in html and "Arjun" not in html


def test_search_filters(client):
    make_live_member(client, "w1@example.com", "Woman", "Tara", state="Texas")
    make_live_member(client, "w2@example.com", "Woman", "Uma", state="Ohio")
    make_live_member(client, "m@example.com", "Man", "Kiran")
    login(client, "m@example.com")
    html = client.get("/search?state=Ohio").get_data(as_text=True)
    assert "Uma" in html and "Tara" not in html


def test_mutual_matches_respect_both_preferences(client):
    w = make_live_member(client, "w@example.com", "Woman", "Wren", pref_age_min=25, pref_age_max=35)
    make_live_member(client, "old@example.com", "Man", "Oldman", birth="1960-01-01")
    m = make_live_member(client, "m@example.com", "Man", "Kiran", birth="1992-01-01")
    login(client, "m@example.com")
    ids = [r["user_id"] for r in members.suggested({"id": m})]
    assert w in ids
    logout(client)
    login(client, "old@example.com")
    assert w not in [r["user_id"] for r in members.suggested({"id": db.scalar(
        "SELECT id FROM pk_users WHERE email = 'old@example.com'")})]


def test_interest_accept_and_chat_needs_one_premium(client):
    w = make_live_member(client, "w@example.com", "Woman", "Wren")
    m = make_live_member(client, "m@example.com", "Man", "Kiran")
    login(client, "m@example.com")
    post(client, f"/interest/{w}", {"note": "Hello"})
    assert b"Interest sent" in client.get(f"/profile/{w}").data
    logout(client)
    login(client, "w@example.com")
    iid = db.scalar("SELECT id FROM pk_interests WHERE from_id = ? AND to_id = ?", (m, w))
    post(client, f"/interests/{iid}/accept")
    assert members.connected(w, m)
    r = client.get(f"/messages/{m}")
    assert r.status_code == 302 and "/plans" in r.headers["Location"]     # nobody is Premium yet
    assert b"Kiran R." in client.get(f"/profile/{m}").data                # full name still hidden
    db.execute("UPDATE pk_users SET plan = 'premium', plan_until = ? WHERE id = ?",
               (db.now() + timedelta(days=30), m))                        # one of them upgrades
    assert client.get(f"/messages/{m}").status_code == 200                # now both can talk
    post(client, f"/messages/{m}", {"body": "Hi Kiran!"})
    assert db.scalar("SELECT COUNT(*) AS n FROM pk_messages") == 1
    assert b"Kiran Rao" in client.get(f"/profile/{m}").data               # full name after connecting
    assert b"m@example.com" in client.get(f"/profile/{m}").data           # contact shown


def test_free_daily_interest_limit(client):
    ws = [make_live_member(client, f"w{i}@example.com", "Woman", f"W{i}") for i in range(3)]
    make_live_member(client, "m@example.com", "Man", "Kiran")
    login(client, "m@example.com")
    for w in ws:
        post(client, f"/interest/{w}")
    assert db.scalar("SELECT COUNT(*) AS n FROM pk_interests") == 2           # limit is 2 in tests


def test_cannot_interest_yourself_or_twice(client):
    w = make_live_member(client, "w@example.com", "Woman", "Wren")
    m = make_live_member(client, "m@example.com", "Man", "Kiran")
    login(client, "m@example.com")
    assert post(client, f"/interest/{m}").status_code == 404
    post(client, f"/interest/{w}")
    post(client, f"/interest/{w}")
    assert db.scalar("SELECT COUNT(*) AS n FROM pk_interests") == 1


def test_block_hides_both_ways(client):
    w = make_live_member(client, "w@example.com", "Woman", "Wren")
    m = make_live_member(client, "m@example.com", "Man", "Kiran")
    login(client, "w@example.com")
    post(client, f"/block/{m}")
    assert client.get(f"/profile/{m}").status_code == 404
    logout(client)
    login(client, "m@example.com")
    assert client.get(f"/profile/{w}").status_code == 404
    assert b"Wren" not in client.get("/search").data


def test_report_reaches_admins(client):
    w = make_live_member(client, "w@example.com", "Woman", "Wren")
    make_live_member(client, "m@example.com", "Man", "Kiran")
    login(client, "m@example.com")
    post(client, f"/report/{w}", {"reason": "Asking for money", "details": "asked for gift cards", "also_block": "1"})
    assert db.scalar("SELECT COUNT(*) AS n FROM pk_reports WHERE target_id = ?", (w,)) == 1
    assert members.blocked_either(w, db.scalar("SELECT id FROM pk_users WHERE email = 'm@example.com'"))


# ---------- photos ----------
def test_photo_upload_privacy_and_approval(client, app):
    w = make_live_member(client, "w@example.com", "Woman", "Wren")
    make_live_member(client, "m@example.com", "Man", "Kiran")
    login(client, "w@example.com")
    from io import BytesIO
    post(client, "/profile/photos", {"action": "upload", "photo": (BytesIO(jpeg_bytes(with_gps=True)), "me.jpg")},
         content_type="multipart/form-data")
    pid = db.scalar("SELECT id FROM pk_photos WHERE user_id = ?", (w,))
    assert pid and client.get(f"/profile/photo/{pid}").status_code == 200     # owner sees it
    logout(client)
    login(client, "m@example.com")
    assert client.get(f"/profile/photo/{pid}").status_code == 404             # not approved yet
    db.execute("UPDATE pk_photos SET status = 'approved' WHERE id = ?", (pid,))
    assert client.get(f"/profile/photo/{pid}").status_code == 200
    db.execute("UPDATE pk_profiles SET photo_visibility = 'accepted' WHERE user_id = ?", (w,))
    assert client.get(f"/profile/photo/{pid}").status_code == 404             # only for accepted now


def test_photo_location_data_is_removed():
    from PIL import Image
    import io
    full, thumb = photos.process(jpeg_bytes(with_gps=True))
    assert 0x8825 not in Image.open(io.BytesIO(full)).getexif()


def test_not_an_image_is_refused():
    try:
        photos.process(b"not an image")
        assert False
    except photos.PhotoError:
        pass


# ---------- database rules ----------
def test_database_refuses_impossible_values(client):
    w = make_live_member(client, "w@example.com", "Woman", "Wren")
    for bad in [("INSERT INTO pk_interests (from_id, to_id, created_at) VALUES (?, ?, ?)", (w, w, db.now())),
                ("INSERT INTO pk_interests (from_id, to_id, created_at) VALUES (?, ?, ?)", (w, 99999, db.now())),
                ("UPDATE pk_profiles SET status = 'whatever' WHERE user_id = ?", (w,))]:
        try:
            db.execute(*bad)
            assert False, bad
        except Exception:
            db.conn().rollback()


def test_deleting_account_removes_everything(client):
    w = make_live_member(client, "w@example.com", "Woman", "Wren")
    m = make_live_member(client, "m@example.com", "Man", "Kiran")
    login(client, "m@example.com")
    post(client, f"/interest/{w}")
    post(client, f"/shortlist/{w}")
    post(client, f"/report/{w}", {"reason": "Other"})
    post(client, "/account/settings", {"action": "delete", "current": "goodpass123"})
    for table, col in [("pk_users", "id"), ("pk_profiles", "user_id"), ("pk_interests", "from_id"),
                       ("pk_shortlist", "user_id")]:
        assert db.scalar(f"SELECT COUNT(*) AS n FROM {table} WHERE {col} = ?", (m,)) == 0, table
    assert db.scalar("SELECT COUNT(*) AS n FROM pk_reports WHERE reporter_id IS NULL") == 1   # report kept, link cleared


# ---------- Coming Soon switch (pk_site_switch.live) ----------
def test_coming_soon_switch(client):
    from app.services import site_switch
    site_switch.set_live(False)
    for url in ("/", "/search", "/plans/", "/profile/edit/basics"):
        html = client.get(url).get_data(as_text=True)
        assert "Coming soon" in html and "పెళ్ళిచూపులు" in html, url
    assert client.get("/healthz").status_code == 200
    assert client.get("/account/login").status_code == 200          # Super Admin can still sign in
    # a signed-in member still sees Coming Soon; an admin sees the full site
    join(client, "boss@example.com")
    assert "Coming soon" in client.get("/dashboard").get_data(as_text=True)
    make_role("boss@example.com", db.ROLE_SUPER)
    assert "Coming soon" not in client.get("/dashboard").get_data(as_text=True)
    logout(client)
    # switch ON: everyone sees the real site
    site_switch.set_live(True)
    assert "Coming soon" not in client.get("/").get_data(as_text=True)


def test_switch_table_is_one_true_false_row(app):
    import sqlite3
    db.execute("UPDATE pk_site_switch SET live = FALSE")
    assert db.scalar("SELECT live FROM pk_site_switch") == 0
    db.execute("UPDATE pk_site_switch SET live = TRUE")        # what you type in Workbench
    assert db.scalar("SELECT live FROM pk_site_switch") == 1
    for bad in ("INSERT INTO pk_site_switch (id, live) VALUES (2, 1)",   # never a second row
                "UPDATE pk_site_switch SET live = 5"):                   # only true/false
        try:
            db.execute(bad)
            assert False, bad
        except sqlite3.IntegrityError:
            pass


def test_admins_by_area_page(client):
    join(client, "boss@example.com")
    make_role("boss@example.com", db.ROLE_SUPER)
    db.execute("UPDATE pk_profiles SET state = 'Texas', city = 'Dallas' WHERE user_id = "
               "(SELECT id FROM pk_users WHERE email = 'boss@example.com')")
    html = client.get("/admin/team?state=Texas").get_data(as_text=True)
    assert "Texas (1)" in html and "Dallas" in html and "boss@example.com" in html


def test_page_pictures_use_photo_when_there(app, client, tmp_path):
    from pathlib import Path
    photo = Path(app.static_folder) / "img" / "photos" / "partner.jpg"
    made = not photo.exists()
    if made:
        assert "img/art/partner.svg" in client.get("/account/join").get_data(as_text=True)   # no photo: the drawing
        photo.parent.mkdir(parents=True, exist_ok=True)
        photo.write_bytes(jpeg_bytes())
    try:
        assert "img/photos/partner.jpg" in client.get("/account/join").get_data(as_text=True)
    finally:
        if made:
            photo.unlink()
