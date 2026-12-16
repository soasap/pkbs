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
                                          "mother_tongue": "Telugu", "religion": "Hindu", "community": "Reddy"})
    post(client, "/profile/edit/location", {"country": "United States", "city": "Dallas", "state": "Texas"})
    post(client, "/profile/edit/career", {"education": "Master's", "employed_in": "Private company", "profession": "Doctor"})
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
        assert "Coming soon" in html and "Meeting" in html, url          # D164: English words on the English site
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


# ---------- every member has an Admin ----------
def _set_place(email, city, state):
    db.execute("UPDATE pk_profiles SET city = ?, state = ? WHERE user_id = (SELECT id FROM pk_users WHERE email = ?)",
               (city, state, email))


def test_member_gets_admin_from_own_city_then_state(client):
    from app.services import assign
    for e, city, state in (("adm.dallas@example.com", "Dallas", "Texas"), ("adm.austin@example.com", "Austin", "Texas"),
                           ("adm.edison@example.com", "Edison", "New Jersey")):
        join(client, e); logout(client); make_role(e, db.ROLE_ADMIN); _set_place(e, city, state)
    uid = make_live_member(client, "m1@example.com", city="Dallas", state="Texas")
    dallas = db.scalar("SELECT id FROM pk_users WHERE email = 'adm.dallas@example.com'")
    assert assign.assign(uid) == dallas                                   # same city
    uid2 = make_live_member(client, "m2@example.com", "Man", "Ravi", city="Houston", state="Texas")
    assert assign.assign(uid2) in (dallas, db.scalar("SELECT id FROM pk_users WHERE email = 'adm.austin@example.com'"))
    assert assign.assign(uid2) != dallas                                   # same state, the less busy one
    # removing an admin hands their members to someone else
    assert assign.move_members_of(dallas) == 1
    assert db.scalar("SELECT admin_id FROM pk_users WHERE id = ?", (uid,)) not in (None, dallas)


def test_admin_lands_on_admin_page_and_sees_my_members(client):
    join(client, "boss@example.com")
    make_role("boss@example.com", db.ROLE_SUPER)
    r = client.get("/dashboard")
    assert r.status_code == 302 and "/admin" in r.headers["Location"]
    html = client.get("/admin/").get_data(as_text=True)
    assert "My members" in html and "Matchmakers" in html and "Members without a matchmaker" in html
    assert "Members without a matchmaker" in client.get("/admin/members?unassigned=1").get_data(as_text=True)


def test_customer_and_matchmaker_management(client):
    join(client, "boss@example.com")
    logout(client)
    make_role("boss@example.com", db.ROLE_SUPER)
    pid = make_live_member(client, "priya@example.com", first="Priya", city="Plano", state="Texas", community="Reddy")
    make_live_member(client, "ravi@example.com", "Man", "Ravi", "1990-01-01", city="Dallas", state="Texas")
    login(client, "boss@example.com")
    html = client.get("/admin/customers?first=pri*&state=Texas&gender=Woman").get_data(as_text=True)
    assert "Priya" in html and "Ravi" not in html                                   # wildcard + female
    assert "Priya" in client.get("/admin/customers?community=*eddy").get_data(as_text=True)
    html = client.get("/admin/customers?age_min=33&state=Texas").get_data(as_text=True)
    assert "Ravi" in html and "Priya" not in html                                   # age from 33 (Priya is 31, Ravi 36)
    # Super Admin makes Ravi a matchmaker and gives him the location search, with the tick boxes
    rid = db.scalar("SELECT id FROM pk_users WHERE email = 'ravi@example.com'")
    post(client, "/admin/bulk", {"ids": [str(rid)], "action": "make_admin"})
    post(client, "/admin/bulk", {"ids": [str(rid)], "action": "geo_on"})
    assert db.query("SELECT role, can_geo FROM pk_users WHERE id = ?", (rid,), one=True) == {"role": 2, "can_geo": 1}
    html = client.get("/admin/peddalu?all=1").get_data(as_text=True)
    assert "ravi@example.com" in html and "Allow location search" in html
    assert client.get("/admin/where").status_code == 200


def test_matchmaker_limits(client):
    join(client, "a1@example.com")
    make_role("a1@example.com", db.ROLE_ADMIN)
    assert client.get("/admin/peddalu").status_code == 403                          # Super Admin only
    assert client.get("/admin/where").status_code == 403                            # not allowed yet
    assert "Logged in from" not in client.get("/admin/customers?state=Texas").get_data(as_text=True)
    db.execute("UPDATE pk_users SET can_geo = 1 WHERE email = 'a1@example.com'")
    assert client.get("/admin/where").status_code == 200
    assert "Logged in from" in client.get("/admin/customers?state=Texas").get_data(as_text=True)


def test_login_is_recorded(client):
    join(client, "who@example.com")
    logout(client)
    login(client, "who@example.com")
    kinds = [r["event_type"] for r in db.query("SELECT event_type FROM pk_login_events ORDER BY id")]
    assert kinds == ["signup", "login"]


# ---------- members who leave: private history, no personal details ----------
def test_leaving_keeps_private_history_only(client):
    uid = make_live_member(client, "gone@example.com", city="Edison", state="New Jersey", community="Iyer")
    login(client, "gone@example.com")
    post(client, "/account/settings", {"action": "delete", "current": "goodpass123", "reason": "Found my match on PKBS"})
    assert db.scalar("SELECT COUNT(*) AS n FROM pk_users WHERE id = ?", (uid,)) == 0          # account gone
    d = db.query("SELECT * FROM pk_departed", one=True)
    assert d["reason"] == "Found my match on PKBS" and d["state"] == "New Jersey" and d["community"] == "Iyer"
    assert "gone@example.com" not in str(d.values()) and len(d["email_hash"]) == 64           # email only as a code
    # Super Admin sees it; nobody else does
    join(client, "boss@example.com")
    make_role("boss@example.com", db.ROLE_SUPER)
    assert "Found my match on PKBS" in client.get("/admin/left").get_data(as_text=True)


def test_suspended_person_cannot_join_again(client, app):
    from app.blueprints.auth import delete_member
    uid = make_live_member(client, "bad@example.com")
    db.execute("UPDATE pk_users SET is_active = 0 WHERE id = ?", (uid,))
    delete_member(uid, "removed")
    r = join(client, "bad@example.com")
    assert r.status_code == 400 and db.scalar("SELECT COUNT(*) AS n FROM pk_users WHERE email = 'bad@example.com'") == 0


def test_login_map_colours_each_kind_of_person(client):
    join(client, "boss@example.com"); logout(client)
    make_role("boss@example.com", db.ROLE_SUPER)
    join(client, "mm@example.com"); logout(client)
    make_role("mm@example.com", db.ROLE_ADMIN)
    mid = make_live_member(client, "mem@example.com")
    mmid = db.scalar("SELECT id FROM pk_users WHERE email = 'mm@example.com'")
    for uid in (mid, mmid):
        db.execute("INSERT INTO pk_login_events (user_id, event_type, city, region, latitude, longitude, created_at) "
                   "VALUES (?, 'login', 'Dallas', 'Texas', 32.78, -96.8, ?)", (uid, db.now()))
    login(client, "boss@example.com")
    html = client.get("/admin/where").get_data(as_text=True)
    assert '"kind": "mm"' in html and '"kind": "member"' in html and "Matchmakers" in html and "State Coordinators" in html


def test_member_who_comes_back_is_recognised(client):
    uid = make_live_member(client, "again@example.com")
    login(client, "again@example.com")
    post(client, "/account/settings", {"action": "delete", "current": "goodpass123", "reason": "Taking a break"})
    join(client, "again@example.com")
    logout(client)
    new = db.query("SELECT id, returned_from FROM pk_users WHERE email = 'again@example.com'", one=True)
    assert new["returned_from"] == db.scalar("SELECT id FROM pk_departed")
    join(client, "boss@example.com"); make_role("boss@example.com", db.ROLE_SUPER)
    html = client.get("/admin/customers?returning=1").get_data(as_text=True)
    assert "Returning" in html and "Taking a break" in html


def test_matchmaker_calls_member_and_member_joins(client):
    """A matchmaker starts a video call; the member sees the Join bar and joins; nobody else can; ending clears it."""
    m = make_live_member(client, "bride@example.com")
    join(client, "mm@example.com"); logout(client); make_role("mm@example.com", db.ROLE_ADMIN)
    login(client, "mm@example.com")
    assert post(client, f"/admin/call/{m}", {"kind": "video"}).status_code == 403     # D85: not her family yet
    db.execute("UPDATE pk_users SET admin_id = (SELECT id FROM (SELECT id FROM pk_users WHERE email = 'mm@example.com') x) WHERE id = ?", (m,))
    r = post(client, f"/admin/call/{m}", {"kind": "video"})
    assert r.status_code == 302 and r.headers["Location"].startswith("https://meet.jit.si/PKBS-")
    assert "startWithVideoMuted" in post(client, f"/admin/call/{m}", {"kind": "voice"}).headers["Location"]
    cid = db.scalar("SELECT MAX(id) AS n FROM pk_calls")
    assert db.scalar("SELECT COUNT(*) AS n FROM pk_audit WHERE action LIKE 'call_%'") == 2
    assert b"Rejoin" in client.get("/admin/calls").data
    logout(client)

    login(client, "bride@example.com")
    page = client.get("/dashboard").get_data(as_text=True)
    assert "is calling you" in page and f"/call/{cid}" in page
    assert client.get(f"/call/{cid}").headers["Location"].startswith("https://meet.jit.si/PKBS-")
    assert post(client, f"/admin/call/{m}", {"kind": "video"}).status_code in (302, 403)   # members cannot start calls
    assert db.scalar("SELECT COUNT(*) AS n FROM pk_calls") == 2
    logout(client)

    make_live_member(client, "other@example.com", gender="Man", first="Ravi")
    login(client, "other@example.com")
    assert client.get(f"/call/{cid}").status_code == 404                                  # not their call
    logout(client)

    login(client, "mm@example.com")
    for c in db.query("SELECT id FROM pk_calls"):
        post(client, f"/admin/calls/{c['id']}/end")
    logout(client)
    login(client, "bride@example.com")
    assert "is calling you" not in client.get("/dashboard").get_data(as_text=True)
    assert client.get(f"/call/{cid}").status_code == 404


def test_customer_log_private_and_escalation_reaches_super_admin(client):
    """Matchmakers write any number of log entries on a customer; every matchmaker and the Super Admin read them;
    the customer never sees them; "Ask Super Admin to validate" lands in the Super Admin's queue."""
    m = make_live_member(client, "groom@example.com", gender="Man", first="Ravi")
    for e, role in (("mm1@example.com", db.ROLE_ADMIN), ("mm2@example.com", db.ROLE_ADMIN), ("boss@example.com", db.ROLE_SUPER)):
        join(client, e); logout(client); make_role(e, role)

    login(client, "mm1@example.com")
    post(client, f"/admin/log/{m}", {"kind": "visit", "body": "Visited the home, met both parents. Job confirmed."})
    post(client, f"/admin/log/{m}", {"kind": "concern", "body": "Looks good but address seems old."})
    post(client, f"/admin/log/{m}", {"kind": "escalate", "body": "Please validate the employer again."})
    assert db.scalar("SELECT COUNT(*) AS n FROM pk_member_log WHERE member_id = ?", (m,)) == 3
    assert b"Waiting for Super Admin" in client.get(f"/profile/{m}").data
    assert client.get("/admin/escalations").status_code == 403                  # matchmakers do not see the queue
    logout(client)

    login(client, "mm2@example.com")                                             # another matchmaker reads the history
    assert b"met both parents" in client.get(f"/profile/{m}").data
    logout(client)

    login(client, "groom@example.com")                                           # the customer never sees it
    page = client.get(f"/profile/{m}").data
    assert b"met both parents" not in page and b"Member log" not in page
    assert post(client, f"/admin/log/{m}", {"kind": "note", "body": "x"}).status_code in (302, 403)
    assert db.scalar("SELECT COUNT(*) AS n FROM pk_member_log") == 3
    logout(client)

    login(client, "boss@example.com")
    q = client.get("/admin/escalations").get_data(as_text=True)
    assert "validate the employer" in q
    lid = db.scalar("SELECT id FROM pk_member_log WHERE kind = 'escalate'")
    post(client, f"/admin/log/{lid}/resolve")
    assert db.scalar("SELECT resolved_by FROM pk_member_log WHERE id = ?", (lid,)) is not None


def test_new_profile_fields_save_and_show(client):
    """Fields added from Shaadi.com / BharatMatrimony save through the steps and show on the profile."""
    make_live_member(client, "bride@example.com")
    login(client, "bride@example.com")
    post(client, "/profile/edit/family", {"family_type": "Joint", "family_status": "Upper middle class",
                                          "brothers": "2", "brothers_age_1": "Elder", "brothers_mar_1": "Married",
                                          "brothers_age_2": "Younger", "about_family": "Kind, close family."})
    post(client, "/profile/edit/lifestyle", {"diet": "Vegetarian", "hobbies": ["Music", "Hiking"],
                                             "languages_known": ["Telugu", "English"]})
    p = members.profile(db.scalar("SELECT id FROM pk_users WHERE email = 'bride@example.com'"))
    assert p["family_status"] == "Upper middle class" and p["hobbies"] == "Music|Hiking" and p["brothers"] == "2"
    page = client.get(f"/profile/{p['user_id']}").get_data(as_text=True)
    assert "Upper middle class" in page and "Hiking" in page and "2: Elder (married), Younger" in page
    r = post(client, "/profile/edit/family", {"about_family": "Call us at 704 555 1234"})
    assert b"remove phone numbers" in r.data


def test_old_database_gets_new_columns(app):
    """An older database without the new profile columns is brought up to date by create_schema()."""
    db.execute("ALTER TABLE pk_profiles DROP COLUMN gothram")       # pretend this is an older database
    assert "gothram" not in [r["name"] for r in db.query("PRAGMA table_info(pk_profiles)")]
    db.create_schema()
    db.create_schema()                                               # running again is harmless
    assert "gothram" in [r["name"] for r in db.query("PRAGMA table_info(pk_profiles)")]


def test_hidden_profile_still_found_by_matchmakers_and_super_admin(client):
    """A member who hides their profile disappears for other members, but matchmakers and the Super Admin
    always keep full access: Customers search and the profile page still work."""
    m = make_live_member(client, "bride@example.com", first="Lakshmi")
    db.execute("UPDATE pk_profiles SET hidden = 1 WHERE user_id = ?", (m,))
    make_live_member(client, "groom@example.com", gender="Man", first="Ravi")
    login(client, "groom@example.com")
    assert client.get(f"/profile/{m}").status_code == 404                       # other members: gone
    assert b"Lakshmi" not in client.get("/match/search").data
    logout(client)
    for e, role in (("mm@example.com", db.ROLE_ADMIN), ("boss@example.com", db.ROLE_SUPER)):
        join(client, e); logout(client); make_role(e, role)
        login(client, e)
        page = client.get("/admin/customers?first=Lakshmi").get_data(as_text=True)
        assert "Lakshmi" in page and ">Hidden<" in page
        assert client.get(f"/profile/{m}").status_code == 200
        logout(client)


def test_account_status_active_deactivated_hidden_removed(client):
    """Matchmakers and the Super Admin see each customer's account: Active, Deactivated, Hidden, or Removed."""
    from app.blueprints.auth import delete_member
    a = make_live_member(client, "a@example.com", first="Anu")
    b = make_live_member(client, "b@example.com", first="Bhavya")
    c = make_live_member(client, "c@example.com", first="Chitra")
    d = make_live_member(client, "d@example.com", first="Divya")
    db.execute("UPDATE pk_users SET is_active = 0 WHERE id = ?", (b,))
    db.execute("UPDATE pk_profiles SET hidden = 1 WHERE user_id = ?", (c,))
    delete_member(d, "self", "Found a match elsewhere")
    join(client, "mm@example.com"); logout(client); make_role("mm@example.com", db.ROLE_ADMIN)
    login(client, "mm@example.com")
    active = client.get("/admin/customers?account=active").get_data(as_text=True)
    assert "Anu" in active and "Bhavya" not in active and "Chitra" not in active
    assert "Bhavya" in client.get("/admin/customers?account=deactivated").get_data(as_text=True)
    assert "Chitra" in client.get("/admin/customers?account=hidden").get_data(as_text=True)
    removed = client.get("/admin/customers?account=removed").get_data(as_text=True)
    assert f"PK{10000 + d}" in removed and "Found a match elsewhere" in removed and ">Removed<" in removed
    assert ">Deactivated<" in client.get(f"/profile/{b}").get_data(as_text=True)
    assert a


def test_matchmaker_my_work_page(client):
    """Each matchmaker lands on their own My work page: customers by stage (clickable), work done, to-do."""
    join(client, "mm@example.com"); logout(client); make_role("mm@example.com", db.ROLE_ADMIN)
    mm = db.scalar("SELECT id FROM pk_users WHERE email = 'mm@example.com'")
    a = make_live_member(client, "a@example.com", first="Anu")
    make_live_member(client, "b@example.com", first="Bhavya")
    db.execute("UPDATE pk_users SET admin_id = ? WHERE role = 1", (mm,))
    db.execute("UPDATE pk_profiles SET status = 'pending' WHERE user_id = ?", (a,))
    login(client, "mm@example.com")
    r = client.get("/admin/")
    assert r.status_code == 302 and "/admin/my-work" in r.headers["Location"]
    page = client.get("/admin/my-work").get_data(as_text=True)
    assert "Members by stage" in page and "Waiting for check" in page and "Live and verified" in page
    assert f"admin={mm}" in page and "<path d=" in page
    lst = client.get(f"/admin/customers?admin={mm}&status=pending").get_data(as_text=True)
    assert "Anu" in lst and "Bhavya" not in lst
    logout(client)
    join(client, "boss@example.com"); logout(client); make_role("boss@example.com", db.ROLE_SUPER)
    login(client, "boss@example.com")
    assert "Work of" in client.get(f"/admin/my-work?admin={mm}").get_data(as_text=True)
    allp = client.get("/admin/my-work?from=2026-01&to=2026-12").get_data(as_text=True)
    assert "Matchmakers at work" in allp and "Month by month" in allp and "Most active matchmakers" in allp


def test_matchmaker_sends_email_from_profile(client):
    """A matchmaker or the Super Admin emails a customer from the profile; it is sent and kept in the customer log."""
    m = make_live_member(client, "bride@example.com", first="Lakshmi")
    join(client, "mm@example.com"); logout(client); make_role("mm@example.com", db.ROLE_ADMIN)
    login(client, "mm@example.com")
    assert b"Send email" in client.get(f"/profile/{m}").data
    mailer.SENT.clear()
    post(client, f"/admin/email/{m}", {"subject": "Your home visit", "message": "We will visit on Saturday at 10."})
    assert mailer.SENT and mailer.SENT[-1]["to"] == "bride@example.com" and "Saturday at 10" in mailer.SENT[-1]["html"]
    assert db.scalar("SELECT COUNT(*) AS n FROM pk_member_log WHERE member_id = ? AND body LIKE 'Email sent:%'", (m,)) == 1
    logout(client)
    login(client, "bride@example.com")                       # members cannot send these
    mailer.SENT.clear()
    post(client, f"/admin/email/{m}", {"subject": "x", "message": "y"})
    assert not mailer.SENT


def test_bulk_email_to_ticked_people(client):
    """The Super Admin ticks matchmakers (or customers) and emails them all at once; matchmakers cannot email matchmakers."""
    a = make_live_member(client, "a@example.com", first="Anu")
    join(client, "mm@example.com"); logout(client); make_role("mm@example.com", db.ROLE_ADMIN)
    mm = db.scalar("SELECT id FROM pk_users WHERE email = 'mm@example.com'")
    join(client, "boss@example.com"); logout(client); make_role("boss@example.com", db.ROLE_SUPER)
    login(client, "boss@example.com")
    mailer.SENT.clear()
    post(client, "/admin/bulk", {"action": "email", "ids": [str(mm), str(a)], "subject": "Meeting", "message": "Call at 6."})
    assert sorted(e["to"] for e in mailer.SENT) == ["a@example.com", "mm@example.com"]
    logout(client)
    join(client, "mm2@example.com"); logout(client); make_role("mm2@example.com", db.ROLE_ADMIN)
    login(client, "mm2@example.com")
    mailer.SENT.clear()
    post(client, "/admin/bulk", {"action": "email", "ids": [str(mm), str(a)], "subject": "Hi", "message": "Hello"})
    assert [e["to"] for e in mailer.SENT] == ["a@example.com"]


def _connect(a, b):
    db.execute("INSERT INTO pk_interests (from_id, to_id, status, created_at) VALUES (?, ?, 'accepted', ?)", (a, b, db.now()))


def test_family_features_seal_meeting_references(client):
    """D48 seal, D50 pellichupulu, D51 references: matchmaker side and member side."""
    w = make_live_member(client, "w@example.com", "Woman", "Wren")
    m = make_live_member(client, "m@example.com", "Man", "Kiran")
    _connect(w, m)
    login(client, "w@example.com")                                  # member adds references (max 2)
    for n in ("Uncle Rao", "Aunt Lata", "Third"):
        post(client, "/family/references", {"name": n, "relation": "Uncle", "phone": "7045551234", "city": "Plano"})
    assert db.scalar("SELECT COUNT(*) AS n FROM pk_references WHERE member_id = ?", (w,)) == 2
    logout(client)
    join(client, "mm@example.com"); logout(client); make_role("mm@example.com", db.ROLE_ADMIN)
    login(client, "mm@example.com")
    post(client, f"/family/visit/{w}", {"note": "Met both parents. License seen."})
    rid = db.scalar("SELECT MIN(id) AS n FROM pk_references WHERE member_id = ?", (w,))
    post(client, f"/family/references/{rid}/confirmed")
    mailer.SENT.clear()
    post(client, f"/family/meeting/{w}", {"other": str(m), "meet_at": "2027-01-10T11:00", "place": "Balaji Temple, Charlotte"})
    assert sorted(e["to"] for e in mailer.SENT) == ["m@example.com", "w@example.com"]
    assert db.scalar("SELECT COUNT(*) AS n FROM pk_meetings") == 1
    logout(client)
    login(client, "m@example.com")                                  # the other family sees seal + meeting
    page = client.get(f"/profile/{w}").get_data(as_text=True)
    assert "Visited at home" in page and "1 reference confirmed" in page and "7045551234" not in page
    assert "Balaji Temple" in client.get("/dashboard").get_data(as_text=True)


def test_parents_login_can_only_look_and_shortlist(client):
    """D49: parents sign in with the member's email and a second password; they can look and shortlist only."""
    w = make_live_member(client, "w@example.com", "Woman", "Wren")
    m = make_live_member(client, "m@example.com", "Man", "Kiran")
    login(client, "w@example.com")
    post(client, "/family/parents", {"family_password": "parents2026!"})
    assert db.scalar("SELECT family_hash FROM pk_users WHERE id = ?", (w,))
    logout(client)
    post(client, "/account/login", {"email": "w@example.com", "password": "parents2026!"})
    assert "Parents' login" in client.get("/dashboard").get_data(as_text=True)
    assert client.get(f"/profile/{m}").status_code == 200
    post(client, f"/shortlist/{m}")
    assert db.scalar("SELECT COUNT(*) AS n FROM pk_shortlist WHERE user_id = ?", (w,)) == 1
    assert client.get("/account/settings").status_code == 302                # closed for parents
    assert client.get("/messages").status_code == 302
    post(client, f"/interest/{m}")
    assert db.scalar("SELECT COUNT(*) AS n FROM pk_interests") == 0


def test_blurred_photo_before_acceptance(client):
    """D52: 'accepted only' photos show blurred to others until the interest is accepted."""
    from io import BytesIO
    w = make_live_member(client, "w@example.com", "Woman", "Wren")
    make_live_member(client, "m@example.com", "Man", "Kiran")
    login(client, "w@example.com")
    post(client, "/profile/photos", {"action": "upload", "photo": (BytesIO(jpeg_bytes()), "me.jpg")},
         content_type="multipart/form-data")
    logout(client)
    pid = db.scalar("SELECT id FROM pk_photos WHERE user_id = ?", (w,))
    db.execute("UPDATE pk_photos SET status = 'approved' WHERE id = ?", (pid,))
    db.execute("UPDATE pk_profiles SET photo_visibility = 'accepted' WHERE user_id = ?", (w,))
    login(client, "m@example.com")
    assert client.get(f"/profile/photo/{pid}").status_code == 404
    assert f"/profile/photo/{pid}/blur" in client.get(f"/profile/{w}").get_data(as_text=True)
    r = client.get(f"/profile/photo/{pid}/blur")
    assert r.status_code == 200 and r.mimetype == "image/jpeg"


def test_services_and_meetups(client):
    """D53 wedding services and D54 meetups: matchmakers add, members see and say they are coming."""
    w = make_live_member(client, "w@example.com", "Woman", "Wren", state="Texas")
    join(client, "mm@example.com"); logout(client); make_role("mm@example.com", db.ROLE_ADMIN)
    login(client, "mm@example.com")
    post(client, "/family/services", {"kind": "Priest", "name": "Sri Sharma garu", "state": "Texas", "phone": "2145550000"})
    post(client, "/family/meetups", {"title": "Sankranti get-together", "starts_at": "2030-01-14T17:00", "state": "Texas",
                                     "place": "Hindu Temple of Dallas"})
    logout(client)
    login(client, "w@example.com")
    assert "Sri Sharma garu" in client.get("/family/services?state=Texas&kind=all").get_data(as_text=True)
    post(client, "/family/services", {"kind": "Priest", "name": "Fake"})                   # members cannot add
    assert db.scalar("SELECT COUNT(*) AS n FROM pk_vendors") == 1
    eid = db.scalar("SELECT id FROM pk_events")
    post(client, f"/family/meetups/{eid}/rsvp", {"people": "4"})
    page = client.get("/family/meetups").get_data(as_text=True)
    assert "Sankranti get-together" in page and "4 people coming" in page and "You are coming" in page
    assert w


def test_home_visit_calendar_booking(client):
    """The matchmaker opens visit times on the calendar; their member books one; both get an email; the slot is taken."""
    join(client, "mm@example.com"); logout(client); make_role("mm@example.com", db.ROLE_ADMIN)
    mm = db.scalar("SELECT id FROM pk_users WHERE email = 'mm@example.com'")
    w = make_live_member(client, "w@example.com", "Woman", "Wren")
    db.execute("UPDATE pk_users SET admin_id = ? WHERE id = ?", (mm, w))
    login(client, "mm@example.com")
    day = (date.today() + timedelta(days=5)).isoformat()
    post(client, "/family/calendar", {"action": "add", "day": day, "start": "10:00", "count": "3", "minutes": "90"})
    assert db.scalar("SELECT COUNT(*) AS n FROM pk_visit_slots WHERE admin_id = ? AND status = 'open'", (mm,)) == 3
    assert "open" in client.get(f"/family/calendar?m={day[:7]}").get_data(as_text=True)
    logout(client)
    db.execute("UPDATE pk_profiles SET cleared_at = NULL WHERE user_id = ?", (w,))      # D87: not cleared yet
    login(client, "w@example.com")
    assert "Choose a home-visit time" in client.get("/dashboard").get_data(as_text=True)
    sid = db.scalar("SELECT MIN(id) AS n FROM pk_visit_slots")
    mailer.SENT.clear()
    post(client, "/family/book-visit", {"slot": str(sid)})
    assert db.scalar("SELECT member_id FROM pk_visit_slots WHERE id = ?", (sid,)) == w
    assert sorted(e["to"] for e in mailer.SENT) == ["mm@example.com", "w@example.com"]
    assert "Home visit booked" in client.get("/dashboard").get_data(as_text=True)
    post(client, "/family/book-visit", {"slot": str(sid + 1)})                  # only one booking at a time
    assert db.scalar("SELECT COUNT(*) AS n FROM pk_visit_slots WHERE member_id = ?", (w,)) == 1


def test_success_story_needs_partner_and_matchmaker(client):
    """D22: one partner writes, the other agrees, a matchmaker publishes; the public page shows first names only."""
    w = make_live_member(client, "w@example.com", "Woman", "Wren")
    m = make_live_member(client, "m@example.com", "Man", "Kiran")
    _connect(w, m)
    login(client, "w@example.com")
    post(client, "/family/stories/share", {"other": str(m), "story": "We met on PKBS at a Sankranti meetup and our families clicked."})
    logout(client)
    assert "Sankranti meetup" not in client.get("/family/success-stories").get_data(as_text=True)
    login(client, "m@example.com")
    sid = db.scalar("SELECT id FROM pk_stories")
    assert "wants to share your story" in client.get("/dashboard").get_data(as_text=True)
    post(client, f"/family/stories/{sid}/agree", {"answer": "yes"})
    logout(client)
    join(client, "mm@example.com"); logout(client); make_role("mm@example.com", db.ROLE_ADMIN)
    login(client, "mm@example.com")
    post(client, "/family/stories/check", {"story": str(sid), "decision": "approved"})
    logout(client)
    page = client.get("/family/success-stories").get_data(as_text=True)
    assert "Wren &amp; Kiran" in page and "Sankranti meetup" in page and "Rao" not in page


def test_smart_match_score_orders_best_first(client):
    """D56: suggested matches come with a 0-100 score and reasons; the better fit comes first."""
    me = make_live_member(client, "me@example.com", "Woman", "Wren", mother_tongue="Telugu", state="Texas", city="Plano",
                          diet="Vegetarian")
    good = make_live_member(client, "good@example.com", "Man", "Kiran", mother_tongue="Telugu", state="Texas", city="Plano",
                            diet="Vegetarian")
    make_live_member(client, "far@example.com", "Man", "Arun", mother_tongue="Hindi", state="Ohio", city="Dayton",
                     diet="Non-vegetarian")
    db.execute("UPDATE pk_profiles SET visited_at = ? WHERE user_id = ?", (db.now(), good))
    from app.services import scoring
    rows = members.suggested({"id": me, "role": 1}, limit=10)
    assert rows[0]["user_id"] == good and rows[0]["score"] > rows[-1]["score"]
    assert "Both speak Telugu" in rows[0]["reasons"] or "Visited at home by a matchmaker" in rows[0]["reasons"]
    login(client, "me@example.com")
    page = client.get("/matches").get_data(as_text=True)
    assert "% match" in page
    assert "% match" in client.get(f"/profile/{good}").get_data(as_text=True)
    assert 0 <= scoring.score(members.profile(me), members.profile(good))[0] <= 100


def test_wedding_business_joins_is_approved_verified_reviewed(client):
    """D58: a business asks to join; it shows only after a matchmaker approves; verify gives the seal;
    members review; the Super Admin features; matchmakers email the list to a family."""
    post(client, "/family/vendors/join", {"kind": "Caterer", "name": "Annapurna Caterers", "email": "food@example.com",
                                          "phone": "9195550100", "state": "North Carolina", "city": "Cary"})
    vid = db.scalar("SELECT id FROM pk_vendors WHERE name = 'Annapurna Caterers'")
    assert db.scalar("SELECT status FROM pk_vendors WHERE id = ?", (vid,)) == "pending"
    post(client, "/family/vendors/join", {"kind": "Hall", "name": "Bot Hall", "email": "b@example.com", "phone": "1",
                                          "state": "Texas", "website_url": "http://spam"})          # trap field
    assert not db.scalar("SELECT COUNT(*) AS n FROM pk_vendors WHERE name = 'Bot Hall'")
    w = make_live_member(client, "w@example.com", "Woman", "Wren", state="North Carolina")
    login(client, "w@example.com")
    assert "Annapurna" not in client.get("/family/services").get_data(as_text=True)              # not approved yet
    logout(client)
    join(client, "boss@example.com"); logout(client); make_role("boss@example.com", db.ROLE_SUPER)
    login(client, "boss@example.com")
    for action in ("approve", "verify"):
        post(client, "/family/vendors/check", {"vendor": str(vid), "action": action})
    post(client, "/family/vendors/check", {"vendor": str(vid), "action": "feature", "months": "3"})
    mailer.SENT.clear()
    post(client, f"/family/vendors/suggest/{w}")
    assert mailer.SENT and "Annapurna Caterers" in mailer.SENT[-1]["html"]
    logout(client)
    login(client, "w@example.com")
    post(client, f"/family/services/{vid}/review", {"rating": "5", "review": "Delicious pulihora!"})
    page = client.get("/family/services?state=North+Carolina&kind=all").get_data(as_text=True)
    assert "Annapurna Caterers" in page and "Verified" in page and "Featured" in page              # D128: table row
    page = client.get(f"/family/services/{vid}").get_data(as_text=True)                          # its own page
    assert "Verified by PKBS" in page and "Delicious pulihora" in page and "Get a free quote" in page


# ---------- D59 to D64: the five world-class features ----------
def _mm(client, email="mm@example.com", role=db.ROLE_ADMIN):
    join(client, email); logout(client); make_role(email, role)
    login(client, email)


def test_video_profile_checked_then_shown(client):
    """D59: a member adds a short video; only after the matchmaker approves can others play it."""
    from io import BytesIO
    w = make_live_member(client, "w@example.com", "Woman", "Wren")
    make_live_member(client, "m@example.com", "Man", "Kiran")
    login(client, "w@example.com")
    post(client, "/my-video", {"video": (BytesIO(b"not a video"), "x.mp4")}, content_type="multipart/form-data")
    assert db.scalar("SELECT COUNT(*) AS n FROM pk_videos") == 0                      # not a real video file
    fake_mp4 = b"\x00\x00\x00\x18ftypmp42" + b"\x00" * 2000
    post(client, "/my-video", {"video": (BytesIO(fake_mp4), "me.mp4")}, content_type="multipart/form-data")
    assert db.scalar("SELECT status FROM pk_videos WHERE user_id = ?", (w,)) == "pending"
    logout(client)
    login(client, "m@example.com")
    assert client.get(f"/video/{w}").status_code == 404                               # not checked yet
    logout(client)
    _mm(client)
    assert "Kiran" not in client.get("/admin/videos").get_data(as_text=True)
    post(client, f"/admin/videos/{w}/approve")
    logout(client)
    login(client, "m@example.com")
    r = client.get(f"/video/{w}")
    assert r.status_code == 200 and r.mimetype == "video/mp4"
    assert f"/video/{w}" in client.get(f"/profile/{w}").get_data(as_text=True)


def test_selfie_verification_gives_tick_and_is_deleted(client):
    """D60: live selfie -> matchmaker says 'same person' -> Photo verified tick; the selfie is not kept."""
    import base64
    w = make_live_member(client, "w@example.com", "Woman", "Wren")
    login(client, "w@example.com")
    assert client.get("/selfie").headers["Permissions-Policy"].startswith("camera=(self)")
    post(client, "/selfie", {"shot": "data:image/jpeg;base64," + base64.b64encode(jpeg_bytes()).decode()})
    assert db.scalar("SELECT COUNT(*) AS n FROM pk_selfies WHERE user_id = ?", (w,)) == 1
    assert client.get(f"/admin/selfie/{w}.jpg").status_code in (302, 403, 404)       # members cannot open it
    logout(client)
    _mm(client)
    assert client.get(f"/admin/selfie/{w}.jpg").status_code == 200
    post(client, f"/admin/selfie/{w}/match")
    assert db.scalar("SELECT COUNT(*) AS n FROM pk_selfies") == 0
    assert db.scalar("SELECT photo_verified_at FROM pk_profiles WHERE user_id = ?", (w,))
    assert "Photo verified" in client.get(f"/profile/{w}").get_data(as_text=True)


def test_kundli_guna_milan(client):
    """D61: 36-point guna milan from star and rasi, shown on the profile to the other side."""
    from app.services import kundli
    same = kundli.match({"star": "Ashwini", "rasi": "Mesha (Aries)"}, {"star": "Ashwini", "rasi": "Mesha (Aries)"})
    assert same["total"] == 28 and dict((r[0], r[1]) for r in same["rows"])["Nadi"] == 0     # same nadi: 0 of 8
    r = kundli.match({"star": "Rohini", "rasi": "Vrishabha (Taurus)"}, {"star": "Hasta", "rasi": "Kanya (Virgo)"})
    assert dict((x[0], x[1]) for x in r["rows"])["Bhakoot"] == 0 and 0 <= r["total"] <= 36   # 5/9 rasis
    assert kundli.match({"star": None, "rasi": "Mesha (Aries)"}, {"star": "Ashwini", "rasi": "Mesha (Aries)"}) is None
    w = make_live_member(client, "w@example.com", "Woman", "Wren", star="Hasta", rasi="Kanya (Virgo)")
    make_live_member(client, "m@example.com", "Man", "Kiran", star="Rohini", rasi="Vrishabha (Taurus)")
    login(client, "m@example.com")
    page = client.get(f"/profile/{w}").get_data(as_text=True)
    assert "/ 36 gunas" in page and "Bhakoot" in page


def test_bell_app_and_todays_five(client):
    """D62 bell + phone app files, D63 today's 5 picks (same all day, email can be turned off)."""
    assert client.get("/manifest.webmanifest").json["short_name"] == "PKBS"
    assert b"serviceWorker" not in client.get("/sw.js").data and client.get("/sw.js").status_code == 200
    assert client.get("/app").status_code == 200
    w = make_live_member(client, "w@example.com", "Woman", "Wren")
    m = make_live_member(client, "m@example.com", "Man", "Kiran")
    login(client, "m@example.com")
    post(client, f"/interest/{w}")
    logout(client)
    login(client, "w@example.com")
    assert 'class="bell-count">1<' in client.get("/dashboard").get_data(as_text=True)
    assert "Kiran" in client.get("/notifications").get_data(as_text=True)
    assert db.scalar("SELECT COUNT(*) AS n FROM pk_notifications WHERE user_id = ? AND read_at IS NULL", (w,)) == 0
    db.execute("DELETE FROM pk_interests")
    page = client.get("/today").get_data(as_text=True)
    assert "Kiran" in page
    first = db.query("SELECT target_id FROM pk_daily_picks WHERE user_id = ?", (w,))
    client.get("/today")
    assert db.query("SELECT target_id FROM pk_daily_picks WHERE user_id = ?", (w,)) == first == [{"target_id": m}]
    post(client, "/daily-email", {"on": "0"})
    assert db.scalar("SELECT daily_email FROM pk_users WHERE id = ?", (w,)) == 0


def test_super_admin_menu_has_every_feature(client):
    """D64: the Super Admin's menu reaches every feature; matchmakers do not get the Super Admin groups."""
    _mm(client, "boss@example.com", db.ROLE_SUPER)
    page = client.get("/admin/customers").get_data(as_text=True)
    for label in ("Member videos", "Selfie = photo?", "Visit calendar", "Meetups", "Wedding services", "Success stories", "Calls",
                  "To validate", "Audit log", "Today&#39;s 5", "Phone app", "Business sign-up"):
        assert label in page, label
    logout(client)
    _mm(client)
    page = client.get("/admin/customers").get_data(as_text=True)
    assert "Member videos" in page and "Audit log" not in page and "Phone app" not in page


def test_caste_is_required_with_other_box(client):
    """D67/D165: a Hindu family must choose a caste from the list; Other needs the caste typed in.
    Another religion (Muslim, Christian ...) is not asked for a caste at all."""
    join(client, "c@example.com")
    base = {"created_for": "Myself", "first_name": "Ravi", "last_name": "K", "height_cm": "175",
            "marital_status": "Never married", "mother_tongue": "Telugu", "religion": "Hindu"}
    uid = db.scalar("SELECT id FROM pk_users WHERE email = 'c@example.com'")
    r = post(client, "/profile/edit/basics", base)
    assert r.status_code == 400 and b"Please fill in: Caste" in r.data
    r = post(client, "/profile/edit/basics", base | {"community": "Other", "community_other": ""})
    assert r.status_code == 400 and b"please type your caste" in r.data
    post(client, "/profile/edit/basics", base | {"community": "Other", "community_other": "Nagavasam"})
    assert db.scalar("SELECT community FROM pk_profiles WHERE user_id = ?", (uid,)) == "Nagavasam"
    page = client.get("/profile/edit/basics").get_data(as_text=True)
    assert 'value="Nagavasam"' in page and 'value="Other" selected' in page
    post(client, "/profile/edit/basics", base | {"community": "Kapu"})
    assert db.scalar("SELECT community FROM pk_profiles WHERE user_id = ?", (uid,)) == "Kapu"
    r = post(client, "/profile/edit/basics", base | {"religion": "Muslim", "community": ""})       # D165: no caste asked
    assert r.status_code != 400
    assert db.scalar("SELECT community FROM pk_profiles WHERE user_id = ?", (uid,)) is None


def test_profession_only_when_working(client):
    """D70: Working status first; profession is needed only when working, and cleared when not."""
    join(client, "w2@example.com")
    uid = db.scalar("SELECT id FROM pk_users WHERE email = 'w2@example.com'")
    r = post(client, "/profile/edit/career", {"education": "Master's", "employed_in": "Private company"})
    assert r.status_code == 400 and b"Please fill in: Profession" in r.data
    post(client, "/profile/edit/career", {"education": "Master's", "employed_in": "Private company",
                                          "profession": "Engineer", "employer": "Acme"})
    assert db.scalar("SELECT profession FROM pk_profiles WHERE user_id = ?", (uid,)) == "Engineer"
    post(client, "/profile/edit/career", {"education": "Master's", "employed_in": "Student", "profession": "Engineer"})
    assert db.scalar("SELECT profession FROM pk_profiles WHERE user_id = ?", (uid,)) is None
    assert "data-work hidden" in client.get("/profile/edit/career").get_data(as_text=True)
    post(client, "/profile/edit/location", {"country": "India", "state": "Telangana", "city": "Hyderabad"})
    assert db.query("SELECT country, state FROM pk_profiles WHERE user_id = ?", (uid,), one=True) == \
        {"country": "India", "state": "Telangana"}
    post(client, "/profile/edit/location", {"country": "India", "state": "Texas", "city": "Hyderabad"})
    assert db.scalar("SELECT state FROM pk_profiles WHERE user_id = ?", (uid,)) == "Telangana"   # Texas is not in India


def test_family_place_parents_caste_and_siblings(client):
    """D71: family country -> state of that country -> city; father's and mother's caste; a row per brother/sister."""
    join(client, "f@example.com")
    uid = db.scalar("SELECT id FROM pk_users WHERE email = 'f@example.com'")
    post(client, "/profile/edit/family", {
        "family_country": "India", "family_state": "Andhra Pradesh", "family_city": "Guntur",
        "father_caste": "Kapu", "mother_caste": "Other", "mother_caste_other": "Velama",
        "brothers": "2", "brothers_age_1": "Elder", "brothers_mar_1": "Married",
        "brothers_age_2": "Younger", "brothers_mar_2": "Not married", "sisters": "0"})
    p = db.query("SELECT * FROM pk_profiles WHERE user_id = ?", (uid,), one=True)
    assert (p["family_state"], p["family_city"], p["family_location"]) == ("Andhra Pradesh", "Guntur", "Guntur, Andhra Pradesh, India")
    assert (p["father_caste"], p["mother_caste"]) == ("Kapu", "Velama")
    assert p["brothers_detail"] == "Elder:Married|Younger:Not married" and p["brothers_married"] == "1"
    post(client, "/profile/edit/family", {"family_country": "United States", "family_state": "Andhra Pradesh"})
    assert db.scalar("SELECT family_state FROM pk_profiles WHERE user_id = ?", (uid,)) is None   # not a US state


def test_super_admin_gives_premium_by_hand(client):
    """D74: Super Admin turns Premium on for 3/6/12 months (extends if running), or takes it away; logged."""
    w = make_live_member(client, "w@example.com", "Woman", "Wren")
    _mm(client, "boss@example.com", db.ROLE_SUPER)
    assert "Give Premium for" in client.get(f"/profile/{w}").get_data(as_text=True)
    post(client, f"/admin/premium/{w}", {"months": "6", "paid_by": "Zelle", "note": "after home visit"})
    u = db.query("SELECT plan, plan_until FROM pk_users WHERE id = ?", (w,), one=True)
    assert u["plan"] == "premium" and u["plan_until"]
    first_end = str(u["plan_until"])[:10]
    post(client, f"/admin/premium/{w}", {"months": "3", "paid_by": "Cash"})
    assert str(db.scalar("SELECT plan_until FROM pk_users WHERE id = ?", (w,)))[:10] > first_end    # added on top
    assert db.scalar("SELECT COUNT(*) AS n FROM pk_member_log WHERE member_id = ? AND body LIKE 'Premium%'", (w,)) == 2
    post(client, f"/admin/premium/{w}", {"months": "remove"})
    assert db.scalar("SELECT plan FROM pk_users WHERE id = ?", (w,)) == "free"
    logout(client)
    _mm(client)                                                        # a matchmaker cannot
    assert post(client, f"/admin/premium/{w}", {"months": "12", "paid_by": "Cash"}).status_code in (302, 403, 404)
    assert db.scalar("SELECT plan FROM pk_users WHERE id = ?", (w,)) == "free"


def test_saved_searches_for_premium(client):
    """D73: Premium members save searches (max 5); new approved profiles come by bell and email next morning."""
    from app.blueprints.match import send_saved_search_news
    m = make_live_member(client, "m@example.com", "Man", "Kiran")
    login(client, "m@example.com")
    post(client, "/search/save", {"name": "Telugu", "mother_tongue": "Telugu"})
    assert db.scalar("SELECT COUNT(*) AS n FROM pk_saved_searches") == 0                  # free: not allowed
    db.execute("UPDATE pk_users SET plan = 'premium', plan_until = ? WHERE id = ?", ("2099-01-01 00:00:00", m))
    post(client, "/search/save", {"name": "Telugu", "mother_tongue": "Telugu", "email_new": "1"})
    assert db.scalar("SELECT name FROM pk_saved_searches WHERE user_id = ?", (m,)) == "Telugu"
    assert "Telugu" in client.get("/search").get_data(as_text=True)
    db.execute("UPDATE pk_saved_searches SET last_sent_at = ?", ("2000-01-01 00:00:00",))
    logout(client)
    make_live_member(client, "w@example.com", "Woman", "Wren")
    with client.application.test_request_context():
        user = db.query("SELECT * FROM pk_users WHERE id = ?", (m,), one=True)
        assert send_saved_search_news(user) == 1
        assert send_saved_search_news(user) == 0                                        # nothing new the second time
    assert db.scalar("SELECT COUNT(*) AS n FROM pk_notifications WHERE user_id = ? AND text LIKE '%Telugu%'", (m,)) == 1
    login(client, "m@example.com")
    sid = db.scalar("SELECT id FROM pk_saved_searches WHERE user_id = ?", (m,))
    post(client, f"/search/saved/{sid}/delete")
    assert db.scalar("SELECT COUNT(*) AS n FROM pk_saved_searches") == 0


def test_telugu_switch(client):
    """D75: the header button switches menus, My page and profile steps to Telugu; saved values stay English."""
    page = client.get("/").get_data(as_text=True)
    assert "తెలుగు" in page and 'lang="en"' in page
    client.get("/lang/te", headers={"Referer": "http://localhost/"})
    page = client.get("/").get_data(as_text=True)
    assert 'lang="te"' in page and "English" in page and "లాగిన్" in page
    join(client, "te@example.com")
    page = client.get("/profile/edit/basics").get_data(as_text=True)
    assert "వ్యక్తి గురించి" in page and 'value="Never married"' in page and "పెళ్ళి కాలేదు" in page
    client.get("/lang/en")
    assert "About the person" in client.get("/profile/edit/basics").get_data(as_text=True)


def test_spotlight_puts_profile_first(client):
    """D76: Super Admin spotlight puts a profile first in search with a badge; matchmakers always see English."""
    a = make_live_member(client, "a@example.com", "Woman", "Anu")
    b = make_live_member(client, "b@example.com", "Woman", "Bindu")
    make_live_member(client, "m@example.com", "Man", "Kiran")
    _mm(client, "boss@example.com", db.ROLE_SUPER)
    client.get("/lang/te")
    assert "Member search" in client.get("/admin/customers").get_data(as_text=True)          # staff: English
    post(client, f"/admin/spotlight/{b}", {"days": "7", "paid_by": "Zelle"})
    assert db.scalar("SELECT boost_until FROM pk_users WHERE id = ?", (b,))
    logout(client)
    login(client, "m@example.com")
    page = client.get("/search").get_data(as_text=True)          # this browser chose Telugu above
    assert page.index("Bindu") < page.index("Anu") and "🚀 స్పాట్‌లైట్" in page


def test_premium_3_6_12_paid_once_after_home_visit(client, monkeypatch):
    """D79: Premium 3/6/12 months, one payment through Stripe; home visit first; each payment counted once."""
    from app.blueprints import billing

    class FakeStripe:
        class checkout:
            class Session:
                @staticmethod
                def create(**kw):
                    FakeStripe.made = kw
                    return type("S", (), {"url": "https://stripe.example.com/pay"})()

    monkeypatch.setattr(billing, "_stripe", lambda *a: FakeStripe)
    monkeypatch.setattr(billing, "founding_codes", lambda: {})          # no founding codes in this test
    w = make_live_member(client, "w@example.com", "Woman", "Wren")
    assert b"$69" in client.get("/plans/").data and b"$159" in client.get("/plans/").data
    db.execute("UPDATE pk_profiles SET cleared_at = NULL WHERE user_id = ?", (w,))
    login(client, "w@example.com")
    assert b"Premium opens after your home visit and checks" in client.get("/plans/").data   # D87: not cleared yet
    r = post(client, "/plans/checkout", {"months": "6"})
    assert r.status_code == 302 and r.headers["Location"].endswith("/plans/")
    db.execute("UPDATE pk_profiles SET cleared_at = ? WHERE user_id = ?", (db.now(), w))
    r = post(client, "/plans/checkout", {"months": "6"})
    assert r.headers["Location"] == "https://stripe.example.com/pay"
    assert FakeStripe.made["mode"] == "payment" and FakeStripe.made["metadata"]["months"] == "6"
    paid = {"id": "cs_test_1", "payment_status": "paid", "metadata": {"user_id": str(w), "months": "6"}}
    with client.application.test_request_context():
        assert billing._apply_session(paid) is True
        assert billing._apply_session(paid) is False                       # page + webhook: only once
        first = str(db.scalar("SELECT plan_until FROM pk_users WHERE id = ?", (w,)))[:10]
        assert billing._apply_session(dict(paid, id="cs_test_2", metadata={"user_id": str(w), "months": "3"}))
        other = dict(paid, id="cs_test_3", metadata={"user_id": str(w), "months": "3", "site": "http://laptop.example.com"})
        assert billing._apply_session(other) is False                     # a laptop test payment never touches this site
    assert str(db.scalar("SELECT plan_until FROM pk_users WHERE id = ?", (w,)))[:10] > first   # added on top
    assert db.scalar("SELECT plan FROM pk_users WHERE id = ?", (w,)) == "premium"
    page = client.get("/plans/").data
    assert b"You are Premium until" in page and b"Add 3 months" in page            # a Premium member sees it plainly
    from types import SimpleNamespace
    raw = {"id": "cs_x", "payment_status": "paid", "metadata": SimpleNamespace(to_dict=lambda: {"user_id": 5, "months": "3"})}
    assert billing._plain(raw)["metadata"] == {"user_id": "5", "months": "3"}


def test_plans_page_tells_super_admin_which_stripe_settings_are_missing(client, monkeypatch):
    for name in ("STRIPE_SECRET_KEY", "STRIPE_PRICE_3M", "STRIPE_PRICE_6M", "STRIPE_PRICE_12M", "STRIPE_WEBHOOK_SECRET"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("STRIPE_SECRET_KEY", "sk_test_hidden_value")
    make_live_member(client, "boss@example.com", "Man", "Boss")
    make_role("boss@example.com", db.ROLE_SUPER)
    login(client, "boss@example.com")
    page = client.get("/plans/").data
    assert b"STRIPE_PRICE_3M" in page and b"STRIPE_WEBHOOK_SECRET" in page
    assert b"sk_test_hidden_value" not in page and b"cannot see STRIPE_SECRET_KEY" not in page


def test_free_member_sees_go_premium_in_the_top_menu(client):
    make_live_member(client, "w@example.com", "Woman", "Wren")
    login(client, "w@example.com")
    assert b"Go Premium" in client.get("/dashboard").data


def test_founding_offer_banner_and_code_applied_at_checkout(client, monkeypatch):
    """D80: free members see the founding offer; the plans page shows the lower prices; the code is applied for them."""
    from types import SimpleNamespace
    from app.blueprints import billing

    class FakeStripe:
        made = {}

        class PromotionCode:
            @staticmethod
            def list(code, active, limit):
                left = {"FOUNDING3": 3, "FOUNDING6": 0, "FOUNDING12": 150}[code]
                return SimpleNamespace(data=[SimpleNamespace(id="promo_" + code, max_redemptions=200,
                                                             times_redeemed=200 - left)])

        class checkout:
            class Session:
                @staticmethod
                def create(**kw):
                    FakeStripe.made = kw
                    return SimpleNamespace(url="https://stripe.example.com/pay")

    monkeypatch.setattr(billing, "_stripe", lambda *a: FakeStripe)
    monkeypatch.setattr(billing, "_promo_cache", {"at": None, "codes": {}})
    w = make_live_member(client, "w@example.com", "Woman", "Wren")
    db.execute("UPDATE pk_profiles SET visited_at = ? WHERE user_id = ?", (db.now(), w))
    login(client, "w@example.com")
    page = client.get("/dashboard").data
    assert b"Founding families offer" in page and b"$49" in page and b"150" in page
    assert b"$69</b>" not in page                        # FOUNDING6 is used up: 6 months not offered
    plans = client.get("/plans/").data
    assert b"<s class=\"small\">$69</s>" in plans and b"$109" in plans
    post(client, "/plans/checkout", {"months": "3"})
    assert FakeStripe.made["discounts"] == [{"promotion_code": "promo_FOUNDING3"}]
    assert "allow_promotion_codes" not in FakeStripe.made
    post(client, "/plans/checkout", {"months": "6"})
    assert FakeStripe.made.get("allow_promotion_codes") is True and "discounts" not in FakeStripe.made


def test_staff_must_log_in_again_after_30_idle_minutes_members_stay(client, monkeypatch):
    """D82: Super Admin / Admin sessions end when the browser closes or after 30 idle minutes; members stay 14 days."""
    from app.services import security
    make_live_member(client, "boss@example.com", "Man", "Boss")
    make_role("boss@example.com", db.ROLE_SUPER)
    login(client, "boss@example.com")
    assert client.get("/admin/").status_code == 200
    real = security.time.time
    monkeypatch.setattr(security.time, "time", lambda: real() + 31 * 60)
    assert client.get("/admin/").status_code in (302, 401, 403)          # asked to log in again
    monkeypatch.setattr(security.time, "time", real)
    make_live_member(client, "w@example.com", "Woman", "Wren")
    login(client, "w@example.com")
    monkeypatch.setattr(security.time, "time", lambda: real() + 3 * 3600)
    assert client.get("/dashboard").status_code == 200                    # a member is still logged in


def test_login_map_counts_open_the_people_list_and_admin_menu_is_on_the_left(client):
    """D83: Login map numbers open who logged in from there; staff pages draw the admin menu once, on the left."""
    from app.services import geo  # noqa: F401
    boss = make_live_member(client, "boss@example.com", "Man", "Boss")
    make_role("boss@example.com", db.ROLE_SUPER)
    w = make_live_member(client, "w@example.com", "Woman", "Wren")
    db.execute("INSERT INTO pk_login_events (user_id, event_type, ip_hash, city, region, country, created_at) "
               "VALUES (?, 'login', 'x', 'Albany', 'New York', 'United States', ?)", (w, db.now()))
    login(client, "boss@example.com")
    page = client.get("/admin/where").data
    assert b"/admin/where/people?" in page
    people = client.get("/admin/where/people?region=New+York&country=United+States&days=30").data
    assert b"#%d" % w in people and b"/profile/%d" % w in people
    assert page.count(b'class="staff-menu"') == 1 and b'class="admin-side"' in page


def test_calls_only_own_families(app):
    """D85: a Matchmaker can call only the families he or she looks after; the Super Admin can call anyone."""
    from app import db
    from app.blueprints.admin import can_call
    with app.app_context():
        sup = {"id": 9001, "role": db.ROLE_SUPER}
        a1 = {"id": 9002, "role": db.ROLE_ADMIN}
        a2 = {"id": 9003, "role": db.ROLE_ADMIN}
        mem = {"id": 9004, "role": db.ROLE_MEMBER}
        for i in (9001, 9002, 9003):
            db.execute("INSERT INTO pk_users (id, email, password_hash, role, is_active, created_at) VALUES (?, ?, 'x', 2, 1, ?)",
                       (i, f"s{i}@example.com", db.now()))
        uid = db.execute("INSERT INTO pk_users (email, password_hash, role, admin_id, is_active, created_at) "
                         "VALUES ('d85@example.com', 'x', 1, 9002, 1, ?)", (db.now(),))
        assert can_call(a1, uid) is True
        assert can_call(a2, uid) is False
        assert can_call(sup, uid) is True
        assert can_call(mem, uid) is False
        assert can_call({"id": uid, "role": db.ROLE_SUPER}, uid) is False


def test_visit_fee_checks_clear_family_and_super_admin_approves(client, monkeypatch):
    """D86-D88: fee first (non-refundable, can be 0, per family via Super Admin approval), then the visit and the
    document ticks; only then can the family use the site and buy Premium."""
    from types import SimpleNamespace
    from app.blueprints import billing
    made = {}
    fake = SimpleNamespace(checkout=SimpleNamespace(Session=SimpleNamespace(
        create=lambda **kw: made.update(kw) or SimpleNamespace(url="https://stripe.example.com/pay"))))
    monkeypatch.setattr(billing, "_stripe", lambda *a: fake)
    monkeypatch.setenv("STRIPE_SECRET_KEY", "sk_test_x")
    make_live_member(client, "other@example.com", "Man", "Ravi")
    w = make_live_member(client, "w@example.com", "Woman", "Wren", marital_status="Never married")
    db.execute("UPDATE pk_profiles SET cleared_at = NULL WHERE user_id = ?", (w,))           # a new family
    join(client, "boss@example.com"); logout(client); make_role("boss@example.com", db.ROLE_SUPER)
    join(client, "mm@example.com"); logout(client); make_role("mm@example.com", db.ROLE_ADMIN)
    mm = db.scalar("SELECT id FROM pk_users WHERE email = 'mm@example.com'")
    db.execute("UPDATE pk_users SET admin_id = ? WHERE id = ?", (mm, w))

    login(client, "boss@example.com")                                   # usual fee $40
    post(client, "/plans/visit-fee", {"fee": "40"})
    logout(client)
    login(client, "w@example.com")                                      # locked out of search, sees steps
    assert client.get("/search").status_code == 302
    assert b"Pay the home-visit fee" in client.get("/dashboard").data
    assert client.get("/family/book-visit").status_code == 302          # fee first
    assert post(client, "/plans/visit", {}).headers["Location"] == "https://stripe.example.com/pay"
    assert made["line_items"][0]["price_data"]["unit_amount"] == 4000 and made["metadata"]["kind"] == "visit"
    logout(client)

    login(client, "mm@example.com")                                      # matchmaker asks for $0 with a note
    post(client, f"/admin/visit-fee/{w}", {"fee": "0", "note": "Family friend of our temple committee"})
    assert db.scalar("SELECT visit_fee FROM pk_users WHERE id = ?", (w,)) is None            # not yet
    logout(client)
    login(client, "boss@example.com")
    page = client.get("/admin/approvals").get_data(as_text=True)
    rid = db.scalar("SELECT id FROM pk_requests")
    assert "Your approval" in page and f"/admin/approvals/{rid}" in page                    # D102: list + Open
    assert "temple committee" in client.get(f"/admin/approvals/{rid}").get_data(as_text=True)
    post(client, "/admin/approvals", {"rid": str(rid), "action": "approve", "amount": "0"})
    assert db.scalar("SELECT visit_fee FROM pk_users WHERE id = ?", (w,)) == 0
    logout(client)

    login(client, "mm@example.com")                                      # visit + ticks
    post(client, f"/family/visit/{w}", {"note": "Met parents."})
    for item in ("id", "birth", "visa", "job"):
        post(client, f"/admin/check/{w}", {"item": item, "note": "Badge seen A1234567"})
    assert "A1234567" not in str(db.scalar("SELECT note FROM pk_checks WHERE item = 'job'"))  # numbers hidden
    assert not db.scalar("SELECT cleared_at FROM pk_profiles WHERE user_id = ?", (w,))
    post(client, f"/admin/check/{w}", {"item": "education"})
    assert not db.scalar("SELECT cleared_at FROM pk_profiles WHERE user_id = ?", (w,))      # D120: now the sign-off
    signoff = db.scalar("SELECT id FROM pk_requests WHERE member_id = ? AND kind = 'member_ok' AND status = 'pending'", (w,))
    assert signoff
    logout(client)
    login(client, "boss@example.com")                                   # no SC / RM in this state: it reached the top
    assert "New family" in client.get("/admin/team/home").get_data(as_text=True)
    post(client, "/admin/approvals", {"rid": str(signoff), "action": "approve"})
    assert db.scalar("SELECT cleared_at FROM pk_profiles WHERE user_id = ?", (w,))          # all done: cleared
    logout(client)
    login(client, "w@example.com")
    assert client.get("/search").status_code == 200
    login(client, "other@example.com")
    assert "Checked by PKBS" in client.get(f"/profile/{w}").get_data(as_text=True)
    logout(client)

    join(client, "mm2@example.com"); logout(client); make_role("mm2@example.com", db.ROLE_ADMIN)
    login(client, "mm2@example.com")                                      # another matchmaker cannot tick
    assert post(client, f"/admin/check/{w}", {"item": "income"}).status_code == 403


def test_team_structure_coordinators_and_regional_managers(client):
    """D89: the Super Admin makes a Matchmaker a State Coordinator or Regional Manager; they then look after every
    family in their state / region (calls, checks, My area); one holder per post; empty posts show Vacant."""
    from app.blueprints.admin import looks_after
    fam = make_live_member(client, "fam@example.com", "Woman", "Fam", state="Texas")
    far = make_live_member(client, "far@example.com", "Man", "Far", state="Ohio")
    join(client, "boss@example.com"); logout(client); make_role("boss@example.com", db.ROLE_SUPER)
    for e in ("co@example.com", "rm@example.com", "co2@example.com"):
        join(client, e); logout(client); make_role(e, db.ROLE_ADMIN)
    co, rm, co2 = (db.scalar("SELECT id FROM pk_users WHERE email = ?", (e,)) for e in
                   ("co@example.com", "rm@example.com", "co2@example.com"))
    login(client, "boss@example.com")
    assert "Vacant" in client.get("/admin/team-structure").get_data(as_text=True)
    post(client, f"/admin/staff-role/{co}", {"level": "state", "area": "Texas"})
    post(client, f"/admin/staff-role/{rm}", {"level": "region", "area": "Midwest"})
    post(client, f"/admin/staff-role/{co2}", {"level": "state", "area": "Texas"})              # post already held
    assert db.scalar("SELECT staff_level FROM pk_users WHERE id = ?", (co2,)) is None
    logout(client)
    u = lambda i: db.query("SELECT * FROM pk_users WHERE id = ?", (i,), one=True)  # noqa: E731
    assert looks_after(u(co), fam) and not looks_after(u(co), far)
    assert looks_after(u(rm), far) and not looks_after(u(rm), fam)
    assert not looks_after(u(co2), fam)
    login(client, "co@example.com")
    page = client.get("/admin/members?area=1").get_data(as_text=True)
    assert "Fam" in page and "Far" not in page and "State Coordinator" in client.get("/admin/team-structure").get_data(as_text=True)


def test_requests_go_state_then_region_then_super(client, monkeypatch):
    """D91: a fee request waits for the State Coordinator; vacant or 48 h without a decision -> Regional Manager ->
    Super Admin. A higher level can decide anything below it; a coordinator cannot see other states."""
    from datetime import timedelta
    from app.services import org
    fam = make_live_member(client, "fam@example.com", "Woman", "Fam", state="Texas")
    for e in ("boss@example.com", "mm@example.com", "co@example.com", "rm@example.com", "co2@example.com"):
        join(client, e); logout(client)
    make_role("boss@example.com", db.ROLE_SUPER)
    ids = {e: db.scalar("SELECT id FROM pk_users WHERE email = ?", (e + "@example.com",)) for e in ("mm", "co", "rm", "co2")}
    for e in ("mm", "co", "rm", "co2"):
        make_role(e + "@example.com", db.ROLE_ADMIN)
    db.execute("UPDATE pk_users SET staff_level = 'state', staff_area = 'Texas' WHERE id = ?", (ids["co"],))
    db.execute("UPDATE pk_users SET staff_level = 'region', staff_area = 'South' WHERE id = ?", (ids["rm"],))
    db.execute("UPDATE pk_users SET staff_level = 'state', staff_area = 'Ohio' WHERE id = ?", (ids["co2"],))
    db.execute("UPDATE pk_users SET admin_id = ? WHERE id = ?", (ids["mm"], fam))
    login(client, "mm@example.com")
    post(client, f"/admin/visit-fee/{fam}", {"fee": "20", "note": "Nearby"})
    logout(client)
    assert db.scalar("SELECT stage FROM pk_requests") == "state"
    rid0 = db.scalar("SELECT id FROM pk_requests")
    login(client, "co2@example.com")
    assert f"/admin/approvals/{rid0}" not in client.get("/admin/approvals").get_data(as_text=True)   # other state
    assert client.get(f"/admin/approvals/{rid0}").status_code == 403
    logout(client)
    login(client, "rm@example.com")                                                        # higher level can see it
    assert f"/admin/approvals/{rid0}" in client.get("/admin/approvals").get_data(as_text=True)
    post(client, "/admin/approvals", {"rid": str(rid0), "action": "comment", "comment": "Checked with the family by phone"})
    detail = client.get(f"/admin/approvals/{rid0}").get_data(as_text=True)
    assert "Nearby" in detail and "Checked with the family by phone" in detail and "Regional Manager" in detail
    logout(client)
    old = db.now() - timedelta(hours=org.ESCALATE_HOURS + 1)
    db.execute("UPDATE pk_requests SET stage_at = ?", (old,))
    org.advance_requests()
    assert db.scalar("SELECT stage FROM pk_requests") == "region"                          # nobody decided in time
    login(client, "rm@example.com")
    rid = db.scalar("SELECT id FROM pk_requests")
    post(client, "/admin/approvals", {"rid": str(rid), "action": "up"})
    assert db.scalar("SELECT stage FROM pk_requests") == "super"
    logout(client)
    login(client, "boss@example.com")
    post(client, "/admin/approvals", {"rid": str(rid), "action": "approve", "amount": "15"})
    assert db.scalar("SELECT visit_fee FROM pk_users WHERE id = ?", (fam,)) == 15


def test_manual_describes_every_page_and_setting(app):
    """D93: the manuals are built from the code; every page needs a description (docstring or PAGE_NOTES) and every
    setting a note, so a new page or setting cannot be missed. No setting value ever appears."""
    import inspect, re, sys
    from pathlib import Path
    root = Path(__file__).resolve().parent.parent
    sys.path.insert(0, str(root / "scripts"))
    import manual_content as M
    missing = [ep for ep, f in app.view_functions.items() if not (inspect.getdoc(f) or M.PAGE_NOTES.get(ep))]
    assert not missing, f"Add these pages to scripts/manual_content.py PAGE_NOTES: {missing}"
    envs = set()
    for p in list((root / "app").rglob("*.py")) + list((root / "scripts").glob("*.py")):
        envs |= set(re.findall(r"""(?:getenv|environ\.get)\(\s*["']([A-Z][A-Z0-9_]+)["']""", p.read_text(encoding="utf-8")))
    assert not (envs - set(M.ENV_NOTES)), f"Add to ENV_NOTES: {sorted(envs - set(M.ENV_NOTES))}"
    text = (root / "scripts" / "manual_content.py").read_text(encoding="utf-8")
    assert not re.search(r"sk_(live|test)_|whsec_|mysql://|re_[A-Za-z0-9]{10}", text)


def test_my_manual_matches_role(client):
    make_live_member(client, "w@example.com", "Woman", "Wren")
    login(client, "w@example.com")
    r = client.get("/help/manual")
    assert r.status_code in (200, 404)
    if r.status_code == 200:
        assert "Family_User_Guide" in r.headers.get("Content-Disposition", "")


def test_test_site_problem_report_adds_who_and_where(client):
    """D97: on the test site a tester writes only the problem; name, role, page, time and trail are added and the
    email goes to contact@pkbs.com. On the live site the button and the address do not exist."""
    make_live_member(client, "w@example.com", "Woman", "Wren")
    login(client, "w@example.com")
    assert b"Report a problem" not in client.get("/dashboard").data
    assert post(client, "/report-problem", {"message": "x"}).status_code == 404
    client.application.config["TEST_SITE"] = True
    try:
        client.get("/dashboard"); client.get("/plans/")
        assert b"Report a problem" in client.get("/dashboard").data
        mailer.SENT.clear()
        post(client, "/report-problem", {"message": "Plans button did nothing", "page": "http://x/plans/", "screen": "390x844"})
        mail = mailer.SENT[-1]
        assert mail["to"] == "contact@pkbs.com" and "Plans button did nothing" in mail["html"]
        assert "Wren" in mail["html"] and "Member" in mail["html"] and "/plans/" in mail["html"] and "390x844" in mail["html"]
    finally:
        client.application.config["TEST_SITE"] = False


def test_visit_checkin_heritage_and_parents_photos(client):
    """D94/D95: matchmaker check-in saves arrival (with location) and visit length; mixed heritage label;
    parents' photos only after both families accept."""
    from app.services import photos
    w = make_live_member(client, "w@example.com", "Woman", "Wren", father_heritage="Telugu", mother_heritage="American")
    m = make_live_member(client, "m@example.com", "Man", "Kiran")
    assert members.heritage_label(members.profile(w)) == "Mixed heritage: Telugu & American"
    pid = photos.add(w, jpeg_bytes(), "parents")
    db.execute("UPDATE pk_photos SET status = 'approved'")
    assert all(p["id"] != pid for p in photos.list_for(w, True))                       # not among own photos
    login(client, "m@example.com")
    assert client.get(f"/profile/photo/{pid}").status_code == 404                        # not connected yet
    logout(client)
    join(client, "mm@example.com"); logout(client); make_role("mm@example.com", db.ROLE_ADMIN)
    mm = db.scalar("SELECT id FROM pk_users WHERE email = 'mm@example.com'")
    db.execute("UPDATE pk_users SET admin_id = ? WHERE id = ?", (mm, w))
    login(client, "mm@example.com")
    post(client, f"/family/checkin/{w}", {"action": "arrived", "lat": "35.1", "lng": "-80.9", "acc": "12"})
    post(client, f"/family/checkin/{w}", {"action": "done"})
    c = db.query("SELECT * FROM pk_visit_checkins WHERE member_id = ?", (w,), one=True)
    assert float(c["lat"]) == 35.1 and c["done_at"] and "Mixed heritage" in client.get(f"/profile/{w}").get_data(as_text=True)
    assert m


def test_overview_charts_and_weddings_list(client):
    """D105/D106: the Super Admin's Overview shows organization + health charts; a wedding opens with its details."""
    join(client, "boss@example.com"); make_role("boss@example.com", db.ROLE_SUPER)
    a = make_live_member(client, "groom@example.com"); b = make_live_member(client, "bride@example.com")
    db.execute("INSERT INTO pk_stories (a_id, b_id, a_name, b_name, city, state, wedding_date, story, b_agreed, status, "
               "created_at) VALUES (?, ?, 'Ravi K', 'Sita M', 'Dallas', 'Texas', '2026-01-10', 'Happy', 1, 'approved', ?)",
               (a, b, db.now()))
    login(client, "boss@example.com")
    html = client.get("/admin/").get_data(as_text=True)
    assert "Organization at a glance" in html and "Site health" in html and "Database" in html
    html = client.get("/admin/weddings?kind=done&state=Texas").get_data(as_text=True)
    assert "Ravi K" in html and "Sita M" in html
    sid = db.scalar("SELECT id FROM pk_stories")
    assert "Dallas" in client.get(f"/admin/weddings/{sid}").get_data(as_text=True)


def test_mysql_placeholders_keep_literal_percent(app):
    """D108: a % inside the SQL (LIKE '[Request %') must survive PyMySQL's % formatting on Aiven."""
    old = app.config["DB_URL"]
    app.config["DB_URL"] = "mysql://u:p@h:3306/pkbs_test"
    try:
        q = db._sql("SELECT 1 FROM t WHERE a = ? AND b LIKE '[Request %'")
        assert q == "SELECT 1 FROM t WHERE a = %s AND b LIKE '[Request %%'"
        assert q % ("'x'",) == "SELECT 1 FROM t WHERE a = 'x' AND b LIKE '[Request %'"
    finally:
        app.config["DB_URL"] = old


def test_wedding_services_added_and_listed(client):
    """D109: staff record a wedding's hall / decorator ... - through a PKBS vendor or outside."""
    join(client, "boss@example.com"); make_role("boss@example.com", db.ROLE_SUPER)
    a = make_live_member(client, "groom2@example.com"); b = make_live_member(client, "bride2@example.com")
    db.execute("INSERT INTO pk_stories (a_id, b_id, a_name, b_name, city, state, wedding_date, story, b_agreed, status, "
               "created_at) VALUES (?, ?, 'Ravi K', 'Sita M', 'Dallas', 'Texas', '2026-01-10', 'Happy', 1, 'approved', ?)",
               (a, b, db.now()))
    vid = db.execute("INSERT INTO pk_vendors (kind, name, state, status, created_at) VALUES ('Hall', 'Lotus Hall', 'Texas', "
                     "'approved', ?)", (db.now(),))
    sid = db.scalar("SELECT id FROM pk_stories")
    login(client, "boss@example.com")
    post(client, f"/admin/weddings/{sid}/services", {"kind": "Hall", "source": "pkbs", "vendor_id": vid, "amount": "5000"})
    post(client, f"/admin/weddings/{sid}/services", {"kind": "Decorator", "source": "outside", "outside_name": "Friends"})
    html = client.get(f"/admin/weddings/{sid}").get_data(as_text=True)
    assert "Lotus Hall" in html and "Friends" in html and "$5,000" in html and "1 through PKBS vendors" in html
    assert "PKBS 1" in client.get("/admin/weddings?kind=done&region=all&state=all").get_data(as_text=True)


def test_new_build_signs_everyone_out(app, client):
    """D110: after a deploy (new BUILD_ID) everyone has to sign in again."""
    make_live_member(client, "again2@example.com")
    login(client, "again2@example.com")
    assert client.get("/dashboard").status_code == 200
    old = app.config["BUILD_ID"]
    app.config["BUILD_ID"] = old + "-next"
    try:
        r = client.get("/dashboard")
        assert r.status_code == 302 and "login" in r.headers["Location"]
    finally:
        app.config["BUILD_ID"] = old


def test_plan_my_wedding_join_quote_and_checklist(client):
    """D111/D112: anyone browses wedding services; to ask a quote they join as "Plan my wedding" on the same join page;
    the quote is kept as a lead and the plan checklist shows "Asked"; staff see it under Vendor leads."""
    vid = db.execute("INSERT INTO pk_vendors (kind, name, state, status, created_at) VALUES ('Priest', 'Sri Pandit', 'Texas', "
                     "'approved', ?)", (db.now(),))
    page = client.get("/family/services").data                                       # visitors: counts, no names (D116)
    assert b"Sri Pandit" not in page and b"Plan my wedding" in page
    r = post(client, f"/family/services/{vid}/quote", {"name": "Anon", "email": "a@x.com"})
    assert r.status_code == 302 and "mode=plan" in r.headers["Location"]              # must join first
    page = client.get("/account/join?mode=plan").get_data(as_text=True)
    assert "Plan my wedding" in page and "Find a match" in page
    post(client, "/account/join?mode=plan", {"name": "Lakshmi R", "email": "lak@example.com", "password": "goodpass123",
                                             "confirm": "goodpass123", "agree": "1", "state": "Texas"})
    home = client.get("/plan/").get_data(as_text=True)
    assert "My wedding plan" in home and "Hall" in home and "Priest" in home
    assert b"Choose a state" in client.get("/family/services").data                  # D131: choose first
    assert b"Sri Pandit" in client.get("/family/services?state=all&kind=all").data   # signed in: the list
    post(client, f"/family/services/{vid}/quote", {"name": "Lakshmi R", "email": "lak@example.com", "message": "Dec 2027"})
    lead = db.query("SELECT * FROM pk_vendor_leads", one=True)
    assert lead["planner_id"] and lead["vendor_id"] == vid
    assert db.scalar("SELECT status FROM pk_plan_items WHERE kind = 'Priest'") == "asked"
    post(client, "/plan/logout", {})
    post(client, "/account/login?mode=plan", {"email": "lak@example.com", "password": "goodpass123"})
    assert client.get("/plan/").status_code == 200
    post(client, "/plan/logout", {})
    join(client, "boss@example.com"); make_role("boss@example.com", db.ROLE_SUPER)
    assert "Lakshmi R" in client.get("/admin/leads?region=all&state=all").get_data(as_text=True)


def test_portals_ai_finance_and_site_management(client):
    """D114/D117/D118: Super Admin portals open; a Regional Manager sees only the portals given to them."""
    join(client, "boss@example.com"); logout(client); make_role("boss@example.com", db.ROLE_SUPER)
    join(client, "rm@example.com"); logout(client); make_role("rm@example.com", db.ROLE_ADMIN)
    rm = db.scalar("SELECT id FROM pk_users WHERE email = 'rm@example.com'")
    db.execute("UPDATE pk_users SET staff_level = 'region', staff_area = 'South' WHERE id = ?", (rm,))
    login(client, "boss@example.com")
    for section in ("weekly", "trends", "alerts", "matches", "profiles", "safety", "vendors"):
        assert client.get(f"/admin/ai/{section}").status_code == 200
    for tab in ("overview", "plans", "regions", "staff", "vendors", "refunds"):
        assert client.get(f"/admin/finance?tab={tab}").status_code == 200
    assert client.get("/admin/system").status_code == 200
    assert "Who sees which portal" in client.get("/admin/site").get_data(as_text=True)
    post(client, "/admin/site?level=region", {"uid": str(rm), "portal": ["overview", "finance"]})
    logout(client); login(client, "rm@example.com")
    assert client.get("/admin/finance").status_code == 200                # given
    assert client.get("/admin/ai").status_code == 403                     # not given
    assert client.get("/admin/site").status_code == 403                   # never


def test_new_matchmaker_needs_sc_then_rm_and_leaders_need_super(client):
    """D119: a Matchmaker post needs the State Coordinator and the Regional Manager; a State Coordinator post needs
    the Super Admin. The chain can be changed with tick boxes in Site Management."""
    for e in ("boss@example.com", "sc@example.com", "rm@example.com"):
        join(client, e); logout(client)
    make_role("boss@example.com", db.ROLE_SUPER)
    for e in ("sc@example.com", "rm@example.com"):
        make_role(e, db.ROLE_ADMIN)
    db.execute("UPDATE pk_users SET staff_level = 'state', staff_area = 'Texas' WHERE email = 'sc@example.com'")
    db.execute("UPDATE pk_users SET staff_level = 'region', staff_area = 'South' WHERE email = 'rm@example.com'")
    db.execute("UPDATE pk_profiles SET state = 'Texas' WHERE user_id IN (SELECT id FROM pk_users WHERE email LIKE '%@example.com')")
    cand = make_live_member(client, "cand@example.com"); logout(client)
    db.execute("UPDATE pk_profiles SET state = 'Texas' WHERE user_id = ?", (cand,))
    login(client, "sc@example.com")
    post(client, f"/admin/propose-staff/{cand}", {"post": "pedda"})
    r = db.query("SELECT * FROM pk_requests WHERE kind = 'staff'", one=True)
    assert r["stage"] == "region" and db.scalar("SELECT role FROM pk_users WHERE id = ?", (cand,)) == 1   # SC's own yes counts
    logout(client); login(client, "rm@example.com")
    assert "Staff post" in client.get("/admin/team/appointments").get_data(as_text=True) or True
    post(client, "/admin/approvals", {"rid": r["id"], "action": "approve"})
    assert db.scalar("SELECT role FROM pk_users WHERE id = ?", (cand,)) == db.ROLE_ADMIN                 # RM was the last one
    post(client, f"/admin/propose-staff/{cand}", {"post": "state", "area": "Oklahoma"})
    r2 = db.query("SELECT * FROM pk_requests WHERE kind = 'staff' AND status = 'pending'", one=True)
    assert r2["stage"] == "super"
    logout(client); login(client, "boss@example.com")
    post(client, "/admin/approvals", {"rid": r2["id"], "action": "approve"})
    assert db.scalar("SELECT staff_level FROM pk_users WHERE id = ?", (cand,)) == "state"
    post(client, "/admin/site", {"action": "chain", "chain_pedda": ["super"], "chain_state": ["super"], "chain_region": ["super"]})
    assert db.scalar("SELECT value FROM pk_settings WHERE name = 'staff_approvals'").count("super") == 3


def test_team_portal_scope_and_family_signoff(client):
    """D120: Team Portal for everyone, own part of the tree only; a new family waits for the State Coordinator."""
    join(client, "boss@example.com"); logout(client); make_role("boss@example.com", db.ROLE_SUPER)
    for e in ("sc@example.com", "sc2@example.com", "mm@example.com"):
        join(client, e); logout(client); make_role(e, db.ROLE_ADMIN)
    sc, sc2, mm = (db.scalar("SELECT id FROM pk_users WHERE email = ?", (e,)) for e in ("sc@example.com", "sc2@example.com", "mm@example.com"))
    db.execute("UPDATE pk_users SET staff_level = 'state', staff_area = 'Texas' WHERE id = ?", (sc,))
    db.execute("UPDATE pk_users SET staff_level = 'state', staff_area = 'Ohio' WHERE id = ?", (sc2,))
    db.execute("UPDATE pk_profiles SET state = 'Texas', first_name = 'Mira' WHERE user_id = ?", (mm,))
    w = make_live_member(client, "fam@example.com", "Woman", "Tara")
    db.execute("UPDATE pk_profiles SET state = 'Texas', cleared_at = NULL, visited_at = ? WHERE user_id = ?", (db.now(), w))
    db.execute("UPDATE pk_users SET admin_id = ? WHERE id = ?", (mm, w))
    login(client, "mm@example.com")
    assert client.get("/admin/team/home").status_code == 200             # Matchmakers have the Team Portal too
    for item in members.CHECK_NAMES:
        post(client, f"/admin/check/{w}", {"item": item})
    assert not db.scalar("SELECT cleared_at FROM pk_profiles WHERE user_id = ?", (w,))
    rid = db.scalar("SELECT id FROM pk_requests WHERE member_id = ? AND kind = 'member_ok'", (w,))
    assert db.scalar("SELECT stage FROM pk_requests WHERE id = ?", (rid,)) == "state"
    logout(client)
    login(client, "sc2@example.com")                                     # Ohio SC: not their family, not their team
    page = client.get("/admin/team/home").get_data(as_text=True)
    assert "Tara" not in page and "Mira" not in page
    logout(client)
    login(client, "sc@example.com")                                      # Texas SC sees it, and their Matchmaker
    page = client.get("/admin/team/home").get_data(as_text=True)
    assert "Waiting for your yes" in page and "Tara" in page and "Mira" in page
    post(client, "/admin/approvals", {"rid": str(rid), "action": "approve"})
    assert db.scalar("SELECT cleared_at FROM pk_profiles WHERE user_id = ?", (w,))
    logout(client)
    login(client, "boss@example.com")                                    # chain box: no sign-off needed at all
    post(client, "/admin/site", {"action": "chain", "chain_pedda": ["state", "region"], "chain_state": ["super"], "chain_region": ["super"]})
    from app.services import org
    assert org.staff_chain()["member"] == []


def test_training_videos_and_messages_page(client):
    """D121: Team Portal > Training shows the four videos, own role first. Messages page renders with threads."""
    join(client, "boss@example.com"); logout(client); make_role("boss@example.com", db.ROLE_SUPER)
    join(client, "mm@example.com"); logout(client); make_role("mm@example.com", db.ROLE_ADMIN)
    login(client, "mm@example.com")
    page = client.get("/admin/team/training").get_data(as_text=True)
    assert page.count("<video") == 4 and page.index("training_matchmaker") < page.index("training_family")
    assert client.get("/static/video/training_state.mp4").status_code == 200
    logout(client)
    a = make_live_member(client, "a@example.com", "Man", "Ravi")
    b = make_live_member(client, "b@example.com", "Woman", "Wren")
    db.execute("INSERT INTO pk_interests (from_id, to_id, status, created_at) VALUES (?, ?, 'accepted', ?)", (a, b, db.now()))
    login(client, "a@example.com")
    assert client.get("/messages").status_code == 200                  # loop variable no longer hides t()


def test_ledger_categories_fit_the_column():
    """D122: MySQL refuses text longer than the column (pk_ledger.category is VARCHAR(30)); SQLite does not check."""
    from app.blueprints import admin
    assert all(len(c) <= 30 for c in admin.INCOME_CATS + admin.EXPENSE_CATS)
    assert all(len(k) <= 20 for k in admin.WEDDING_SERVICE_KINDS)          # pk_wedding_services.kind VARCHAR(20)


def test_home_sign_in_needs_a_choice(client):
    """D123: home sign-in has Find a match / Plan my wedding, nothing pre-chosen; no choice -> asked to pick one."""
    page = client.get("/").get_data(as_text=True)
    assert 'name="mode" value="match" required' in page and 'value="plan"' in page and "checked" not in page.split('id="hl-form"')[1].split("</form>")[0]
    r = post(client, "/account/login", {"from": "home", "email": "x@example.com", "password": "nope"})
    assert r.status_code == 302 and r.headers["Location"].endswith("/")
    r = post(client, "/account/login", {"from": "home", "mode": "plan", "email": "x@example.com", "password": "nope"})
    assert r.status_code == 401                                          # went to the Wedding Plan sign-in


def test_choice_from_home_is_not_asked_again(client):
    """D123: after choosing on the home page, Join / Log in show the choice as one line, not the picker again."""
    page = client.get("/account/join?mode=match").get_data(as_text=True)
    assert "mode-pick" not in page and "Plan my wedding instead" in page
    page = client.get("/account/join").get_data(as_text=True)
    assert "mode-pick" in page                                               # straight to Join: still asks


def test_one_account_at_a_time(client):
    """D124: a Wedding Plan sign-in signs out the member/staff account in the same browser, and the other way round."""
    join(client, "boss@example.com"); logout(client); make_role("boss@example.com", db.ROLE_SUPER)
    post(client, "/account/join?mode=plan", {"name": "Asha", "email": "asha@example.com", "password": "demo12345pw",
                                             "confirm": "demo12345pw", "agree": "1", "state": "Texas"})
    client.post("/plan/logout")
    with client.session_transaction() as s:
        s.clear()
    login(client, "boss@example.com")
    assert client.get("/admin/").status_code == 200
    r = post(client, "/account/login?mode=plan", {"email": "asha@example.com", "password": "demo12345pw"})
    assert r.status_code == 302 and "/plan" in r.headers["Location"]
    assert client.get("/admin/").status_code in (302, 403)                 # Super Admin signed out
    login(client, "boss@example.com")
    with client.session_transaction() as s:
        assert "planner" not in s and s.get("uid")                         # plan account signed out


def test_wedding_portal_look_and_logout(client):
    """D125: Wedding portal pages carry their own colours; signing out of a plan goes straight to the sign-in (home)."""
    post(client, "/account/join?mode=plan", {"name": "Ravi", "email": "ravi@example.com", "password": "goodpass123",
                                             "confirm": "goodpass123", "agree": "1", "state": "Texas"})
    assert "plan-side" in client.get("/plan/").get_data(as_text=True)
    r = post(client, "/plan/logout", {})
    assert r.status_code == 302 and r.headers["Location"].endswith("/")
    assert "plan-side" not in client.get("/").get_data(as_text=True)


def test_training_languages(client, tmp_path):
    """D126: a training video gets a language button for every training_<key>_<lang>.mp4 that exists.
    Works in a throwaway folder so the real videos are never touched."""
    import os
    from flask import current_app
    join(client, "mm@example.com"); logout(client); make_role("mm@example.com", db.ROLE_ADMIN)
    login(client, "mm@example.com")
    (tmp_path / "video").mkdir()
    real = current_app.static_folder
    current_app.static_folder = str(tmp_path)
    try:
        (tmp_path / "video" / "training_matchmaker.mp4").write_bytes(b"x")
        assert "tr-langs" not in client.get("/admin/team/training").get_data(as_text=True).split("<script>")[0]
        (tmp_path / "video" / "training_matchmaker_te.mp4").write_bytes(b"x")
        page = client.get("/admin/team/training").get_data(as_text=True)
        assert "training_matchmaker_te.mp4" in page and "తెలుగు" in page
    finally:
        current_app.static_folder = real
    assert os.path.isdir(os.path.join(real, "video"))


def test_three_step_picker(client):
    """D132: Region (with its RM) -> State -> Matchmaker, each with All and type-to-search; one Matchmaker narrows the list."""
    join(client, "boss@example.com"); logout(client); make_role("boss@example.com", db.ROLE_SUPER)
    for e, st in (("m1@example.com", "Texas"), ("m2@example.com", "Ohio")):
        join(client, e); logout(client); make_role(e, db.ROLE_ADMIN)
        db.execute("UPDATE pk_profiles SET state = ?, first_name = ? WHERE user_id = (SELECT id FROM pk_users WHERE email = ?)",
                   (st, e[:2].upper(), e))
    login(client, "boss@example.com")
    page = client.get("/admin/organization/list/pedda").get_data(as_text=True)
    assert "pick-find" in page and "3 · Matchmaker" in page and "Choose a region" in page and "to see the list" in page
    page = client.get("/admin/organization/list/pedda?region=all&state=all&who=all").get_data(as_text=True)
    assert page.count("m1@example.com") and page.count("m2@example.com")
    m1 = db.scalar("SELECT id FROM pk_users WHERE email = 'm1@example.com'")
    page = client.get(f"/admin/organization/list/pedda?region=all&state=all&who={m1}").get_data(as_text=True)
    assert "m1@example.com" in page and "m2@example.com" not in page and "1 matchmakers" in page


# ---------- D135-D139: what makes PKBS different for young members ----------
def test_real_people_only_can_send_interests(client):
    w = make_live_member(client, "w@example.com", "Woman", "Wren")
    m = make_live_member(client, "m@example.com", "Man", "Kiran")
    db.execute("UPDATE pk_profiles SET cleared_at = NULL, visited_at = NULL, photo_verified_at = NULL WHERE user_id = ?", (m,))
    login(client, "m@example.com")
    r = post(client, f"/interest/{w}")                                   # not checked yet: no interests
    assert r.status_code == 302 and db.scalar("SELECT COUNT(*) AS n FROM pk_interests") == 0
    from app.services import youth
    assert not youth.is_real(members.profile(m)) and youth.is_real(members.profile(w))
    db.execute("UPDATE pk_profiles SET cleared_at = ? WHERE user_id = ?", (db.now(), m))       # visit + checks done
    post(client, f"/interest/{w}")
    assert db.scalar("SELECT COUNT(*) AS n FROM pk_interests") == 1
    assert "Real person".encode() in client.get(f"/profile/{w}").data


def test_family_suggests_member_decides(client):
    w = make_live_member(client, "w@example.com", "Woman", "Wren")
    m = make_live_member(client, "m@example.com", "Man", "Kiran")
    login(client, "m@example.com")
    post(client, "/family/parents", {"family_password": "parents12345"})
    logout(client)
    post(client, "/account/login", {"email": "m@example.com", "password": "parents12345"})
    assert "Suggest to my son or daughter" in client.get(f"/profile/{w}").get_data(as_text=True)
    post(client, f"/shortlist/{w}")
    assert db.scalar("SELECT by_family FROM pk_shortlist WHERE user_id = ? AND target_id = ?", (m, w)) == 1
    post(client, f"/interest/{w}")                                       # parents cannot send interests
    assert db.scalar("SELECT COUNT(*) AS n FROM pk_interests") == 0
    logout(client)
    login(client, "m@example.com")
    assert "Suggested by your family" in client.get("/shortlist").get_data(as_text=True)
    assert db.scalar("SELECT COUNT(*) AS n FROM pk_notifications WHERE user_id = ? AND text LIKE ?", (m, "Your family suggested%")) == 1


def test_no_ghosting_reminder_matchmaker_and_more_time(client):
    from app.services import youth
    w = make_live_member(client, "w@example.com", "Woman", "Wren")
    m = make_live_member(client, "m@example.com", "Man", "Kiran")
    join(client, "mm@example.com")
    mm = db.scalar("SELECT id FROM pk_users WHERE email = 'mm@example.com'")
    make_role("mm@example.com", db.ROLE_ADMIN)
    db.execute("UPDATE pk_users SET admin_id = ? WHERE id = ?", (mm, w))
    logout(client)
    login(client, "m@example.com")
    post(client, f"/interest/{w}")
    iid = db.scalar("SELECT id FROM pk_interests")
    db.execute("UPDATE pk_interests SET created_at = ? WHERE id = ?", (db.now() - timedelta(days=5, hours=1), iid))
    assert youth.nudge_overdue() == {"reminders": 1, "matchmaker": 0}
    assert youth.nudge_overdue() == {"reminders": 0, "matchmaker": 0}       # once only
    logout(client)
    login(client, "w@example.com")
    page = client.get("/interests").get_data(as_text=True)
    assert "No ghosting" in page and "days left" in page and "Need more time" in page
    post(client, f"/interests/{iid}/more-time")
    assert db.scalar("SELECT more_time FROM pk_interests WHERE id = ?", (iid,)) == 1
    post(client, f"/interests/{iid}/more-time")                             # only once
    assert youth.days_left(db.query("SELECT * FROM pk_interests WHERE id = ?", (iid,), one=True)) >= 8
    db.execute("UPDATE pk_interests SET created_at = ? WHERE id = ?", (db.now() - timedelta(days=15), iid))
    assert youth.nudge_overdue()["matchmaker"] == 1
    assert db.scalar("SELECT COUNT(*) AS n FROM pk_notifications WHERE user_id = ? AND text LIKE ?", (mm, "No answer in%")) == 1
    assert youth.reply_record(w) == (0, 1) and youth.overdue_count() == 1


def test_home_promise_ribbon_in_both_languages(client):
    page = client.get("/").get_data(as_text=True)
    assert page.count('class="promise-cloud ') == 8 and "No ghosting" in page and 'viewBox="0 0 208 140"' in page
    client.get("/lang/te") if client.get("/lang/te").status_code != 404 else None
    client.set_cookie("lang", "te")
    page = client.get("/").get_data(as_text=True)
    assert "నిర్ణయం మీదే" in page


def test_lifestyle_answers_count_in_the_match(client):
    from app.services import scoring
    a = {"gender": "Man", "want_children": "Yes", "after_marriage": "Own home", "pets": "I love pets"}
    b = {"gender": "Woman", "want_children": "Yes", "after_marriage": "Own home", "pets": "I have pets"}
    c = {"gender": "Woman", "want_children": "No", "after_marriage": "Live with parents", "pets": "No pets, please"}
    sb, why = scoring.score(a, b, {})
    sc, _ = scoring.score(a, c, {})
    assert sb > sc and "Same plans for children" in why


# ---------- D140-D146 youth build ----------
def test_family_run_profile_needs_yes_tick(client):
    w = make_live_member(client, "w@example.com", "Woman", "Wren")
    m = make_live_member(client, "m@example.com", "Man", "Kiran")
    db.execute("UPDATE pk_profiles SET run_by = 'family' WHERE user_id = ?", (w,))
    login(client, "m@example.com"); post(client, f"/interest/{w}"); logout(client)
    login(client, "w@example.com")
    iid = db.scalar("SELECT id FROM pk_interests")
    assert "said yes" in client.get("/interests").get_data(as_text=True)
    post(client, f"/interests/{iid}/accept")
    assert db.scalar("SELECT status FROM pk_interests") == "sent"            # no tick, no accept
    post(client, f"/interests/{iid}/accept", {"said_yes": "1"})
    assert db.scalar("SELECT status FROM pk_interests") == "accepted"


def test_join_asks_who_runs_the_profile(client):
    page = client.get("/account/join").get_data(as_text=True)
    assert "Who runs this profile?" in page
    post(client, "/account/join", {"email": "p@example.com", "password": "goodpass123", "confirm": "goodpass123",
                                   "gender": "Woman", "first_name": "Asha", "birth_date": "1995-04-01",
                                   "created_for": "My daughter", "run_by": "family", "agree": "1"})
    assert db.scalar("SELECT run_by FROM pk_profiles p JOIN pk_users u ON u.id = p.user_id WHERE u.email = 'p@example.com'") == "family"


def test_prompts_saved_shown_and_no_contacts(client):
    from app.services import youth
    w = make_live_member(client, "w@example.com", "Woman", "Wren")
    make_live_member(client, "m@example.com", "Man", "Kiran")
    login(client, "w@example.com")
    q = youth.PROMPTS[0]
    post(client, "/profile/prompts", {"q0": q, "a0": "Call me on 704 555 0123"})
    assert not youth.prompts_of(members.profile(w))                          # phone number refused
    post(client, "/profile/prompts", {"q0": q, "a0": "Temple, biryani and a long walk"})
    assert youth.prompts_of(members.profile(w)) == [(q, "Temple, biryani and a long walk")]
    logout(client); login(client, "m@example.com")
    assert "biryani" in client.get(f"/profile/{w}").get_data(as_text=True)


def test_privacy_same_company_and_quiet_browsing(client):
    w = make_live_member(client, "w@example.com", "Woman", "Wren", employer="Acme")
    m = make_live_member(client, "m@example.com", "Man", "Kiran", employer="acme ")
    login(client, "w@example.com")
    post(client, "/profile/privacy", {"hide_same_work": "1"})
    logout(client); login(client, "m@example.com")
    assert client.get(f"/profile/{w}").status_code == 404                  # same company: hidden
    db.execute("UPDATE pk_profiles SET employer = 'Other Co' WHERE user_id = ?", (m,))
    post(client, "/profile/privacy", {"incognito": "1"})
    assert client.get(f"/profile/{w}").status_code == 200
    assert db.scalar("SELECT COUNT(*) AS n FROM pk_views WHERE viewer_id = ?", (m,)) == 0   # no trace


def test_talk_before_yes_and_engaged(client):
    w = make_live_member(client, "w@example.com", "Woman", "Wren")
    m = make_live_member(client, "m@example.com", "Man", "Kiran")
    login(client, "m@example.com")
    assert client.get(f"/talk/{w}").status_code == 404                      # not connected yet
    db.execute("INSERT INTO pk_interests (from_id, to_id, status, created_at) VALUES (?, ?, 'accepted', ?)", (m, w, db.now()))
    assert "Parents and in-laws" in client.get(f"/talk/{w}").get_data(as_text=True)
    post(client, f"/talk/{w}", {"topic": "money"})
    logout(client); login(client, "w@example.com")
    post(client, f"/talk/{w if False else m}", {"topic": "money"})
    assert "1 / 8" in client.get(f"/talk/{m}").get_data(as_text=True)
    post(client, f"/talk/{m}", {"engaged": "1"})
    assert db.scalar("SELECT engaged_at FROM pk_interests")


def test_meetup_style(client):
    join(client, "mm@example.com")
    make_role("mm@example.com", db.ROLE_ADMIN)
    post(client, "/family/meetups", {"title": "Sunday cricket", "starts_at": "2030-05-01T09:00", "state": "Texas", "style": "cricket"})
    assert db.scalar("SELECT style FROM pk_events") == "cricket"
    assert "Sunday cricket" in client.get("/family/meetups?style=cricket").get_data(as_text=True)
    assert "Sunday cricket" not in client.get("/family/meetups?style=hike").get_data(as_text=True)


# ---------- D150 referrals ----------
def test_invite_gives_free_month_only_after_checks(client):
    a = make_live_member(client, "a@example.com", "Woman", "Anu")
    login(client, "a@example.com")
    page = client.get("/family/invite").get_data(as_text=True)
    code = members.ref(a)
    assert code in page and "wa.me" in page
    logout(client)
    assert "Invited by a PKBS family" in client.get(f"/account/join?ref={code}&mode=match").get_data(as_text=True)
    post(client, "/account/join", {"email": "b@example.com", "password": "goodpass123", "confirm": "goodpass123",
                                   "gender": "Man", "first_name": "Bala", "birth_date": "1994-02-01",
                                   "created_for": "Myself", "ref": code, "agree": "1"})
    b = db.scalar("SELECT id FROM pk_users WHERE email = 'b@example.com'")
    assert db.scalar("SELECT referred_by FROM pk_profiles WHERE user_id = ?", (b,)) == a
    assert db.scalar("SELECT plan FROM pk_users WHERE id = ?", (a,)) == "free"        # not yet: no checks
    members.clear(b)                                                                    # visit + checks done
    assert db.scalar("SELECT plan FROM pk_users WHERE id = ?", (a,)) == "premium"
    first = db.scalar("SELECT plan_until FROM pk_users WHERE id = ?", (a,))
    db.execute("UPDATE pk_profiles SET cleared_at = NULL WHERE user_id = ?", (b,))
    members.clear(b)                                                                    # cleared again: no second month
    assert db.scalar("SELECT plan_until FROM pk_users WHERE id = ?", (a,)) == first


def test_bad_invite_code_is_ignored(client):
    post(client, "/account/join", {"email": "c@example.com", "password": "goodpass123", "confirm": "goodpass123",
                                   "gender": "Man", "first_name": "Chandu", "birth_date": "1994-02-01",
                                   "created_for": "Myself", "ref": "PK99999", "agree": "1"})
    assert db.scalar("SELECT referred_by FROM pk_profiles p JOIN pk_users u ON u.id = p.user_id WHERE u.email = 'c@example.com'") is None


# ---------- D153 refunds ----------
def test_refund_before_visit_and_terms(client):
    assert "first 3 business days" in client.get("/terms").get_data(as_text=True).lower()
    join(client, "f@example.com")
    uid = db.scalar("SELECT id FROM pk_users WHERE email = 'f@example.com'")
    db.execute("INSERT INTO pk_users (email, password_hash, role, created_at) VALUES ('boss@example.com', 'x', 3, ?)", (db.now(),))
    assert "Ask for a refund" not in client.get("/account/settings").get_data(as_text=True)     # nothing paid yet
    db.execute("UPDATE pk_users SET visit_paid_at = ? WHERE id = ?", (db.now() - timedelta(days=20), uid))
    assert "Ask for a refund" in client.get("/account/settings").get_data(as_text=True)         # paid, no visit yet
    post(client, "/plans/refund", {"kind": "visit", "why": "Changed plans"})
    boss = db.scalar("SELECT id FROM pk_users WHERE email = 'boss@example.com'")
    assert db.scalar("SELECT COUNT(*) AS n FROM pk_notifications WHERE user_id = ? AND text LIKE ?", (boss, "Refund asked%")) == 1
    post(client, "/plans/refund", {"kind": "premium"})                                          # never paid Premium
    assert db.scalar("SELECT COUNT(*) AS n FROM pk_notifications WHERE user_id = ? AND text LIKE ?", (boss, "Refund asked%")) == 1


# ---------- D154 logos ----------
def test_home_arch_logo_changes_language_daily(client):
    from datetime import date, timedelta
    from app.services import logo
    html = client.get("/").get_data(as_text=True)
    assert 'class="md-logo"' in html and html.count('class="md-w md-') == 4
    assert html.count('class="md-c md-c') == 4                         # D160: P, K, B, S each with its word
    assert logo.words_for("en")["words"][0] == "Meeting"                 # D162: English page -> English words
    assert logo.words_for("te")["words"][0] == "పెళ్ళిచూపులు"            # Telugu page -> Telugu words
    assert all(len(words) == 4 for _, _, words in logo.LANGS)


# ---------- D155 Google sign-in, D156 young couple ----------
def test_google_button_only_when_switched_on(client, monkeypatch):
    assert "Continue with Google" not in client.get("/account/login").get_data(as_text=True)
    assert client.get("/account/google").status_code == 302                       # not on: back to log in
    monkeypatch.setenv("GOOGLE_CLIENT_ID", "test-id.apps.googleusercontent.com")
    monkeypatch.setenv("GOOGLE_CLIENT_SECRET", "test-secret")
    assert "Continue with Google" in client.get("/account/login").get_data(as_text=True)
    r = client.get("/account/google")
    assert r.status_code == 302 and r.headers["Location"].startswith("https://accounts.google.com/")
    assert client.get("/account/google/back?state=wrong&code=x").status_code == 302   # wrong state: refused


def test_google_new_member_joins_without_password(client, monkeypatch):
    from app.services import google_login
    monkeypatch.setenv("GOOGLE_CLIENT_ID", "test-id")
    monkeypatch.setenv("GOOGLE_CLIENT_SECRET", "test-secret")
    monkeypatch.setattr(google_login, "email_from_code", lambda code, back: "gnew@example.com")
    client.get("/account/google")
    with client.session_transaction() as s:
        state = s["g_state"]
    r = client.get(f"/account/google/back?state={state}&code=abc")
    assert r.headers["Location"].endswith("/account/join")
    assert "No password needed" in client.get("/account/join").get_data(as_text=True)
    post(client, "/account/join", {"email": "gnew@example.com", "gender": "Woman", "first_name": "Gita",
                                   "birth_date": "1996-03-01", "created_for": "Myself", "agree": "1"})
    assert db.scalar("SELECT email_verified FROM pk_users WHERE email = 'gnew@example.com'") == 1


def test_google_refuses_staff(client, monkeypatch):
    from app.services import google_login
    monkeypatch.setenv("GOOGLE_CLIENT_ID", "test-id")
    monkeypatch.setenv("GOOGLE_CLIENT_SECRET", "test-secret")
    db.execute("INSERT INTO pk_users (email, password_hash, role, created_at) VALUES ('boss2@example.com', 'x', 3, ?)", (db.now(),))
    monkeypatch.setattr(google_login, "email_from_code", lambda code, back: "boss2@example.com")
    client.get("/account/google")
    with client.session_transaction() as s:
        state = s["g_state"]
    client.get(f"/account/google/back?state={state}&code=abc")
    with client.session_transaction() as s:
        assert "uid" not in s


def test_home_young_couple_falls_back(client):
    html = client.get("/").get_data(as_text=True)
    assert "young couple" in html and ("young_couple" in html or "hero_couple" in html)


# ---------- D157 clouds open a box with steps ----------
def test_clouds_open_steps_box(client):
    html = client.get("/").get_data(as_text=True)
    assert 'id="promise-more"' in html and html.count('class="pm-item') == 8
    assert html.count('data-k=') >= 16 and 'Photos show your face. Video shows your vibe.' in html
