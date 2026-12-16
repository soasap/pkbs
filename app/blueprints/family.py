"""The family features nobody else has (requirements D48 to D54).

  Home-visit seal     matchmaker marks the home visit done; a gold seal shows on the profile (D48)
  Parents' login      a second password the member gives to mother and father: they can look and shortlist only (D49)
  Pellichupulu        the matchmaker fixes the first meeting of two connected families (D50)
  References          two elders who know the family; the matchmaker calls them and confirms (D51)
  Photo blur          see app/blueprints/profile.py photo_blur (D52)
  Wedding services    marketplace of priests, caterers, halls ...: businesses join themselves, matchmakers approve and
                      verify them (gold seal), the Super Admin can feature them, members review them (D53, D58)
  Meetups             matchmakers hold family gatherings in each state at festival times (D54)
  Visit calendar      matchmakers open home-visit times on a month calendar; families book one (D36, D55)
  Success stories     both partners agree, a matchmaker approves, public page with first names only (D22)
"""
from datetime import date, datetime, timedelta

from flask import Blueprint, abort, flash, redirect, render_template, request, session, url_for

from app import db
from app.services import choices as C, mailer, members, security, youth
from app.services.security import current_user, login_required, role_required

bp = Blueprint("family", __name__)

VENDOR_KINDS = C.VENDOR_KINDS                       # D115: one list for the whole site

# Pages a parents' login may open. Everything else (messages, interests, profile edits, settings, payments) is closed.
FAMILY_OPEN = {"main.home", "main.dashboard", "main.how", "main.safety", "main.privacy", "main.terms", "main.healthz",
               "match.matches", "match.search", "match.go_to_ref", "match.shortlist", "match.toggle_shortlist",
               "profile.view", "profile.photo", "profile.photo_blur", "auth.logout", "static",
               "family.services", "family.meetups", "family.rsvp", "family.leave_family", "family.success_stories", "family.vendor_join",
               "extras.video", "extras.today", "extras.manifest", "extras.service_worker", "extras.install_app"}


@bp.before_app_request
def _parents_login_limits():
    """A parents' login can look and shortlist, nothing more."""
    if session.get("family") and request.endpoint and request.endpoint not in FAMILY_OPEN:
        flash("Parents' login can look at profiles and shortlist. Please ask your son or daughter for the rest.")
        return redirect(url_for("main.dashboard"))


def _log(member_id: int, kind: str, body: str) -> None:
    me = current_user()
    db.execute("INSERT INTO pk_member_log (member_id, author_id, kind, body, created_at) VALUES (?, ?, ?, ?, ?)",
               (member_id, me["id"] if me else None, kind, body[:4000], db.now()))


def _when(text: str):
    try:
        return datetime.fromisoformat((text or "").strip()).replace(second=0, microsecond=0)
    except ValueError:
        return None


# ---------- D48: home visit done -> seal ----------
@bp.route("/visit/<int:uid>", methods=["POST"])
@role_required(db.ROLE_ADMIN)
def mark_visit(uid):
    if not members.profile(uid):
        abort(404)
    note = (request.form.get("note") or "").strip()[:3000]
    db.execute("UPDATE pk_profiles SET visited_at = ?, visited_by = ? WHERE user_id = ?", (db.now(), current_user()["id"], uid))
    _log(uid, "visit", "Home visit done. " + (note or "Family met in person; details checked."))
    security.audit("home_visit", uid)
    flash("Home visit saved. The 'Visited at home' seal now shows on the profile.")
    done = members.refresh_cleared(uid, by=current_user())
    if not done and members.awaiting_signoff(uid):
        flash(f"Visit and checks complete - now waiting for the {members.awaiting_signoff(uid)} to approve this family.")
    elif not done and members.checks_needed(uid):
        flash("Still to tick before this family can use PKBS: " + (", ".join(members.checks_needed(uid)) or "nothing") + ".")
    return redirect(url_for("profile.view", uid=uid) + "#log")


# ---------- D95: visit check-in ("Arrived" / "Done" on the matchmaker's phone) ----------
@bp.route("/checkin/<int:uid>", methods=["POST"])
@role_required(db.ROLE_ADMIN)
def visit_checkin(uid):
    """Arrived: saves the time and, if the phone allows it, the location once. Done: saves the end time (visit length).
    Only the family's own matchmaker or someone above them."""
    from app.blueprints.admin import looks_after
    me = current_user()
    if not members.profile(uid):
        abort(404)
    if not looks_after(me, uid):
        abort(403)
    if request.form.get("action") == "done":
        c = db.query("SELECT id, arrived_at FROM pk_visit_checkins WHERE member_id = ? AND done_at IS NULL "
                     "ORDER BY id DESC LIMIT 1", (uid,), one=True)
        if not c:
            flash("Press Arrived first.")
        else:
            db.execute("UPDATE pk_visit_checkins SET done_at = ? WHERE id = ?", (db.now(), c["id"]))
            start = c["arrived_at"] if not isinstance(c["arrived_at"], str) else datetime.fromisoformat(c["arrived_at"])
            mins = max(1, int((db.now() - start).total_seconds() // 60))
            _log(uid, "visit", f"Visit check-out: {mins} minutes at the home.")
            flash(f"Visit finished: {mins} minutes. Now tick the checks and mark the home visit done.")
    else:
        def num(k, lo, hi):
            try:
                v = float(request.form.get(k, ""))
                return v if lo <= v <= hi else None
            except ValueError:
                return None
        lat, lng, acc = num("lat", -90, 90), num("lng", -180, 180), num("acc", 0, 100000)
        db.execute("INSERT INTO pk_visit_checkins (member_id, staff_id, arrived_at, lat, lng, accuracy_m) VALUES (?, ?, ?, ?, ?, ?)",
                   (uid, me["id"], db.now(), round(lat, 6) if lat is not None else None,
                    round(lng, 6) if lng is not None else None, int(acc) if acc is not None else None))
        _log(uid, "visit", "Visit check-in: arrived" + (" (location saved)" if lat is not None else " (no location)") + ".")
        flash("Arrived saved" + (" with your location." if lat is not None else ". Your phone did not share the location."))
    security.audit("visit_checkin", uid, request.form.get("action", "arrived"))
    return redirect(url_for("profile.view", uid=uid) + "#visit")


# ---------- D49: parents' login ----------
@bp.route("/parents", methods=["POST"])
@login_required
def parents_login():
    """Settings: set or remove the parents' password. Parents sign in with the member's email and this password."""
    me = current_user()
    if session.get("family") or me["role"] != db.ROLE_MEMBER:
        abort(403)
    if request.form.get("action") == "remove":
        db.execute("UPDATE pk_users SET family_hash = NULL, session_version = session_version + 1 WHERE id = ?", (me["id"],))
        security.login_user(db.query("SELECT * FROM pk_users WHERE id = ?", (me["id"],), one=True))
        flash("Parents' login removed.")
    else:
        new = request.form.get("family_password", "")
        if security.password_problem(new):
            flash(security.password_problem(new))
        elif security.check_password(me["password_hash"], new):
            flash("Please choose a different password from your own.")
        else:
            db.execute("UPDATE pk_users SET family_hash = ? WHERE id = ?", (security.hash_password(new), me["id"]))
            flash("Parents' login is on. They sign in with your email and this password; they can look and shortlist.")
    return redirect(url_for("auth.settings"))


@bp.route("/parents/leave", methods=["POST"])
def leave_family():
    security.logout_user()
    return redirect(url_for("main.home"))


# ---------- D50: pellichupulu arranged by the matchmakers ----------
def connections_of(uid: int) -> list:
    """People this member is connected with (interest accepted), for the 'arrange pellichupulu' list."""
    return db.query("SELECT p.user_id, p.first_name, p.last_name FROM pk_interests i JOIN pk_profiles p "
                    "ON p.user_id = CASE WHEN i.from_id = ? THEN i.to_id ELSE i.from_id END "
                    "WHERE i.status = 'accepted' AND (i.from_id = ? OR i.to_id = ?)", (uid, uid, uid))


def meetings_of(uid: int, upcoming_only: bool = False) -> list:
    rows = db.query("SELECT m.*, pa.first_name AS a_name, pb.first_name AS b_name FROM pk_meetings m "
                    "LEFT JOIN pk_profiles pa ON pa.user_id = m.a_id LEFT JOIN pk_profiles pb ON pb.user_id = m.b_id "
                    "WHERE (m.a_id = ? OR m.b_id = ?)" + (" AND m.status = 'planned'" if upcoming_only else "") +
                    " ORDER BY m.meet_at", (uid, uid))
    for r in rows:
        r["other"] = r["b_name"] if r["a_id"] == uid else r["a_name"]
        r["other_id"] = r["b_id"] if r["a_id"] == uid else r["a_id"]
    return rows


@bp.route("/meeting/<int:uid>", methods=["POST"])
@role_required(db.ROLE_ADMIN)
def arrange_meeting(uid):
    other = int(request.form.get("other") or 0)
    when = _when(request.form.get("meet_at"))
    place = (request.form.get("place") or "").strip()[:200]
    if other not in [c["user_id"] for c in connections_of(uid)] or not when or not place:
        flash("Choose a connected family, a date and time, and a place.")
        return redirect(url_for("profile.view", uid=uid) + "#meet")
    note = (request.form.get("note") or "").strip()[:500]
    db.execute("INSERT INTO pk_meetings (a_id, b_id, arranged_by, meet_at, place, note, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
               (uid, other, current_user()["id"], when, place, note or None, db.now()))
    nice = when.strftime("%A %d %B %Y, %I:%M %p")
    for a, b in ((uid, other), (other, uid)):
        pa, pb = members.profile(a), members.profile(b)
        _log(a, "note", f"Pellichupulu arranged with {pb['first_name']} ({members.ref(b)}) on {nice} at {place}.")
        mailer.send(pa["email"], "Your pellichupulu is arranged", "personal", sender="PKBS",
                    message=f"Namaste! The first meeting with {members.display_name(pb)}'s family is fixed for "
                            f"{nice} at {place}.\n{note}\nYour matchmaker will be with you. Please reply if the time "
                            "does not suit you.")
    security.audit("meeting_arranged", uid)
    flash("Pellichupulu arranged. Both families got an email, and it is in both logs.")
    return redirect(url_for("profile.view", uid=uid) + "#meet")


@bp.route("/meeting/<int:mid>/<status>", methods=["POST"])
@role_required(db.ROLE_ADMIN)
def meeting_status(mid, status):
    m = db.query("SELECT * FROM pk_meetings WHERE id = ?", (mid,), one=True)
    if not m or status not in ("done", "cancelled"):
        abort(404)
    db.execute("UPDATE pk_meetings SET status = ? WHERE id = ?", (status, mid))
    for u in (m["a_id"], m["b_id"]):
        _log(u, "note", f"Pellichupulu on {(m['meet_at'] if isinstance(m['meet_at'], str) else m['meet_at'].isoformat())[:16]} marked {status}.")
    flash(f"Meeting marked {status}.")
    return redirect(request.referrer or url_for("admin.my_work"))


# ---------- D51: references ----------
@bp.route("/references", methods=["GET", "POST"])
@login_required
def references():
    me = current_user()
    if me["role"] != db.ROLE_MEMBER:
        abort(404)
    rows = db.query("SELECT * FROM pk_references WHERE member_id = ? ORDER BY id", (me["id"],))
    if request.method == "POST":
        if request.form.get("delete", "").isdigit():
            db.execute("DELETE FROM pk_references WHERE id = ? AND member_id = ?", (int(request.form["delete"]), me["id"]))
            flash("Reference removed.")
        elif len(rows) >= 2:
            flash("Two references are enough.")
        else:
            name = (request.form.get("name") or "").strip()[:80]
            phone = (request.form.get("phone") or "").strip()[:30]
            if not name or not phone:
                flash("Please give the name and phone number.")
            else:
                db.execute("INSERT INTO pk_references (member_id, name, relation, phone, city, created_at) "
                           "VALUES (?, ?, ?, ?, ?, ?)", (me["id"], name, (request.form.get("relation") or "")[:40] or None,
                                                         phone, (request.form.get("city") or "").strip()[:80] or None, db.now()))
                flash("Thank you. Your matchmaker will call them.")
        return redirect(url_for("family.references"))
    return render_template("family/references.html", rows=rows)


@bp.route("/references/<int:rid>/<decision>", methods=["POST"])
@role_required(db.ROLE_ADMIN)
def check_reference(rid, decision):
    r = db.query("SELECT * FROM pk_references WHERE id = ?", (rid,), one=True)
    if not r or decision not in ("confirmed", "not_reached"):
        abort(404)
    db.execute("UPDATE pk_references SET status = ?, checked_by = ?, checked_at = ? WHERE id = ?",
               (decision, current_user()["id"], db.now(), rid))
    _log(r["member_id"], "call", f"Reference {r['name']} ({r['relation'] or 'elder'}): "
                                 + ("talked to them, confirmed." if decision == "confirmed" else "could not reach."))
    flash("Reference updated.")
    return redirect(url_for("profile.view", uid=r["member_id"]) + "#refs")


# ---------- D53 / D58: wedding services marketplace ----------
PRICE_RANGES = ["$ (budget)", "$$ (mid-range)", "$$$ (premium)", "Ask for a quote"]


def _vendor_fields(form) -> dict:
    return {"kind": form.get("kind") if form.get("kind") in VENDOR_KINDS else None,
            "name": (form.get("name") or "").strip()[:120],
            "contact_name": (form.get("contact_name") or "").strip()[:80] or None,
            "email": (form.get("email") or "").strip().lower()[:255] or None,
            "phone": (form.get("phone") or "").strip()[:30] or None,
            "city": (form.get("city") or "").strip()[:80] or None,
            "state": form.get("state") if form.get("state") in C.US_STATES else None,
            "website": (form.get("website") or "").strip()[:200] or None,
            "price_range": form.get("price_range") if form.get("price_range") in PRICE_RANGES else None,
            "about": (form.get("about") or "").strip()[:1000] or None,
            "note": (form.get("note") or "").strip()[:300] or None}


def _add_vendor(v: dict, status: str, added_by) -> None:
    db.execute("INSERT INTO pk_vendors (kind, name, contact_name, email, phone, city, state, website, price_range, about, "
               "note, status, added_by, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
               (v["kind"], v["name"], v["contact_name"], v["email"], v["phone"], v["city"], v["state"], v["website"],
                v["price_range"], v["about"], v["note"], status, added_by, db.now()))


def vendors_in(state=None, kind=None, limit=3000, q=None) -> list:
    """Approved vendors: featured first, then verified, then best rated. q = words in the name or city (D128)."""
    where, params = ["v.status = 'approved'"], []
    if q:
        where.append("(LOWER(v.name) LIKE ? OR LOWER(v.city) LIKE ?)"); params += [f"%{q.lower()}%"] * 2
    if state in C.US_STATES:
        where.append("v.state = ?"); params.append(state)
    if kind in VENDOR_KINDS:
        where.append("v.kind = ?"); params.append(kind)
    rows = db.query("SELECT v.*, (SELECT AVG(r.rating) FROM pk_vendor_reviews r WHERE r.vendor_id = v.id) AS rating, "
                    "(SELECT COUNT(*) FROM pk_vendor_reviews r WHERE r.vendor_id = v.id) AS reviews FROM pk_vendors v "
                    "WHERE " + " AND ".join(where) + " LIMIT ?", (*params, limit))
    today = db.now().date().isoformat()
    for r in rows:
        r["featured"] = bool(r["featured_until"]) and str(r["featured_until"])[:10] >= today
    return sorted(rows, key=lambda r: (not r["featured"], not r["verified_at"], -(r["rating"] or 0), r["name"].lower()))


@bp.route("/services", methods=["GET", "POST"])
def services():
    """D111: open to everyone, no login - families already settled can find wedding help too. Visitors reach a
    business through "Get a quote" (recorded as a lead, so PKBS can earn a commission); members also see phones."""
    me = current_user()
    if request.method == "POST":
        if not me:
            abort(403)
        if me["role"] < db.ROLE_ADMIN:
            abort(403)
        if request.form.get("delete", "").isdigit():
            db.execute("DELETE FROM pk_vendors WHERE id = ?", (int(request.form["delete"]),))
            flash("Removed.")
        else:
            v = _vendor_fields(request.form)
            if not v["kind"] or not v["name"]:
                flash("Please choose the kind and give the name.")
            else:
                _add_vendor(v, "approved", me["id"])
                flash("Added to wedding services.")
        return redirect(url_for("family.services"))
    state, kind = request.args.get("state") or "", request.args.get("kind") or ""
    from app.blueprints import plan as _plan
    if not me and not _plan.current_planner():
        # D116: the list itself is for signed-in families only; visitors see what is there and join free
        counts = db.query("SELECT kind, COUNT(*) AS n FROM pk_vendors WHERE status = 'approved' GROUP BY kind")
        total = sum(r["n"] for r in counts)
        n_states = db.scalar("SELECT COUNT(DISTINCT state) AS n FROM pk_vendors WHERE status = 'approved'") or 0
        return render_template("family/services_teaser.html", counts={r["kind"]: r["n"] for r in counts}, total=total,
                               n_states=n_states, kinds=VENDOR_KINDS)
    # D128: a table, 50 a page; a click on a business opens its own page with all its details
    q = (request.args.get("q") or "").strip()[:60]
    # D131: nothing until a State and a Kind are chosen ("All" is a choice); keeps the page short
    chosen = bool(state) and bool(kind)
    rows = vendors_in("" if state == "all" else state, "" if kind == "all" else kind, q=q) if chosen else []
    per, page = 50, max(1, request.args.get("page", 1, type=int))
    pages = max(1, (len(rows) + per - 1) // per)
    page = min(page, pages)
    return render_template("family/services.html", rows=rows[(page - 1) * per: page * per], total=len(rows), page=page,
                           pages=pages, q=q, kinds=VENDOR_KINDS, state=state, kind=kind, prices=PRICE_RANGES, chosen=chosen)


@bp.route("/services/<int:vid>")
def vendor_page(vid):
    """D128: one wedding business - all its details, reviews, Get a free quote and (members) a review."""
    me = current_user()
    from app.blueprints import plan as _plan
    pl = _plan.current_planner()
    if not me and not pl:
        return redirect(url_for("family.services"))
    row = db.query("SELECT v.*, (SELECT AVG(r.rating) FROM pk_vendor_reviews r WHERE r.vendor_id = v.id) AS rating, "
                   "(SELECT COUNT(*) FROM pk_vendor_reviews r WHERE r.vendor_id = v.id) AS reviews FROM pk_vendors v "
                   "WHERE v.id = ? AND v.status = 'approved'", (vid,), one=True)
    if not row:
        abort(404)
    row["featured"] = bool(row["featured_until"]) and str(row["featured_until"])[:10] >= db.now().date().isoformat()
    reviews = db.query("SELECT r.*, p.first_name FROM pk_vendor_reviews r LEFT JOIN pk_profiles p ON p.user_id = r.user_id "
                       "WHERE r.vendor_id = ? ORDER BY r.created_at DESC LIMIT 50", (vid,))
    mine = db.query("SELECT * FROM pk_vendor_reviews WHERE vendor_id = ? AND user_id = ?", (vid, me["id"]), one=True) if me else None
    p = members.profile(me["id"]) if me else None
    me_name = f"{(p or {}).get('first_name') or ''} {(p or {}).get('last_name') or ''}".strip() if me else (pl["name"] if pl else "")
    leads = db.query("SELECT status, COUNT(*) AS n FROM pk_vendor_leads WHERE vendor_id = ? GROUP BY status", (vid,)) \
        if me and me["role"] >= db.ROLE_ADMIN else []
    return render_template("family/vendor.html", v=row, reviews=reviews, mine=mine, me_name=me_name, leads=leads,
                           back=request.args.get("back") or url_for("family.services"))


@bp.route("/services/<int:vid>/quote", methods=["POST"])
def vendor_quote(vid):
    """D111: a signed-in family (member or Wedding Plan account, D112) asks a wedding business for a quote through PKBS.
    The request is kept (pk_vendor_leads) so the
    team can follow it up and PKBS can claim its commission when it turns into a booking; the business and PKBS
    are emailed, and the visitor gets a copy."""
    v = db.query("SELECT * FROM pk_vendors WHERE id = ? AND status = 'approved'", (vid,), one=True)
    if not v:
        abort(404)
    back = url_for("family.vendor_page", vid=vid)                # D128: back to the business's own page
    if request.form.get("website_url"):                       # hidden trap field: bots fill it, people don't
        return redirect(back)
    if security.too_many(f"quote:{security.client_ip()}", 10, 3600):
        flash("Too many requests from here. Please try again later.")
        return redirect(back)
    me = current_user()
    from app.blueprints import plan as _plan
    planner = _plan.current_planner()
    if not me and not planner:                                 # D112: sign up first (keeps spam out)
        flash("Please join free (Plan my wedding) or log in to ask for a quote.")
        return redirect(url_for("auth.join", mode="plan"))
    name = (request.form.get("name") or "").strip()[:80]
    email = (request.form.get("email") or "").strip().lower()[:255] or None
    phone = (request.form.get("phone") or "").strip()[:30] or None
    if not name or not (email or phone):
        flash("Please give your name and an email or phone, so the business can reach you.")
        return redirect(back)
    wday = request.form.get("wedding_date") or None
    try:
        wday = date.fromisoformat(wday).isoformat() if wday else None
    except ValueError:
        wday = None
    guests = request.form.get("guests", type=int)
    state = request.form.get("state") if request.form.get("state") in C.US_STATES else v["state"]
    msg = (request.form.get("message") or "").strip()[:1000] or None
    db.execute("INSERT INTO pk_vendor_leads (vendor_id, name, email, phone, wedding_date, city, state, guests, message, user_id, "
               "planner_id, status, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'new', ?)",
               (vid, name, email, phone, wday, (request.form.get("city") or "").strip()[:80] or None, state,
                guests if guests and guests > 0 else None, msg, me["id"] if me else None,
                planner["id"] if planner and not me else None, db.now()))
    _plan.link_quote_to_plan(v)                                # the plan checklist shows "Asked for a quote"
    facts = (f"From: {name}\nEmail: {email or '-'}\nPhone: {phone or '-'}\nWedding date: {wday or 'not set'}\n"
             f"Place: {request.form.get('city') or ''} {state or ''}\nGuests: {guests or '-'}\n\n{msg or ''}")
    if v["email"]:
        mailer.send(v["email"], f"New quote request through PKBS: {name}", "personal", sender="PKBS", background=True,
                    message=f"Namaste {v['contact_name'] or v['name']}! A family found you on PKBS wedding services:\n\n{facts}"
                            "\n\nPlease reply to them directly, and tell PKBS when it becomes a booking.")
    mailer.send("contact@pkbs.com", f"[PKBS lead] {v['kind']} {v['name']} - {name}", "personal", sender="PKBS website",
                background=True, message=f"New quote request for {v['name']} ({v['kind']}, {v['state'] or ''}):\n\n{facts}")
    if email:
        mailer.send(email, f"Your request to {v['name']}", "personal", sender="PKBS", background=True,
                    message=f"Namaste {name}! We sent your request to {v['name']} ({v['kind']}). They will contact you soon. "
                            "If you need any help, just reply to this email.")
    flash(f"Thank you! Your request went to {v['name']}. They will contact you soon.")
    return redirect(back)


@bp.route("/services/<int:vid>/review", methods=["POST"])
@login_required
def review_vendor(vid):
    me = current_user()
    if me["role"] != db.ROLE_MEMBER or session.get("family"):
        abort(403)
    rating = request.form.get("rating", "")
    if not db.query("SELECT 1 AS x FROM pk_vendors WHERE id = ? AND status = 'approved'", (vid,), one=True) \
            or not rating.isdigit() or not 1 <= int(rating) <= 5:
        abort(400)
    text = (request.form.get("review") or "").strip()[:1000] or None
    db.execute("DELETE FROM pk_vendor_reviews WHERE vendor_id = ? AND user_id = ?", (vid, me["id"]))
    db.execute("INSERT INTO pk_vendor_reviews (vendor_id, user_id, rating, review, created_at) VALUES (?, ?, ?, ?, ?)",
               (vid, me["id"], int(rating), text, db.now()))
    flash("Thank you for your review.")
    return redirect(url_for("family.vendor_page", vid=vid))


@bp.route("/vendors/join", methods=["GET", "POST"])
def vendor_join():
    """Public: a wedding business asks to be listed. A matchmaker checks it (and may visit) before it shows."""
    if request.method == "POST":
        if request.form.get("website_url"):                       # hidden trap field: bots fill it, people don't
            return redirect(url_for("main.home"))
        if security.too_many(f"vendor:{security.client_ip()}", 5, 3600):
            flash("Too many tries. Please try again later.")
            return redirect(url_for("family.vendor_join"))
        v = _vendor_fields(request.form)
        if not v["kind"] or not v["name"] or not v["email"] or not v["phone"] or not v["state"]:
            flash("Please fill in the kind of business, name, email, phone and state.")
            return render_template("family/vendor_join.html", kinds=VENDOR_KINDS, prices=PRICE_RANGES, f=request.form)
        _add_vendor(v, "pending", None)
        mailer.send(v["email"], "Thank you for joining PKBS wedding services", "personal", sender="PKBS",
                    message=f"Namaste! We received {v['name']}. A PKBS matchmaker in {v['state']} will contact you, and may "
                            "visit, before your listing goes live. Verified businesses get a gold seal.")
        flash("Thank you! A PKBS matchmaker will contact you before your listing goes live.")
        return redirect(url_for("family.vendor_join"))
    return render_template("family/vendor_join.html", kinds=VENDOR_KINDS, prices=PRICE_RANGES, f={})


@bp.route("/vendors/check", methods=["GET", "POST"])
@role_required(db.ROLE_ADMIN)
def check_vendors():
    """Matchmakers approve new businesses, mark them verified after a visit; the Super Admin can feature them."""
    me = current_user()
    if request.method == "POST":
        vid, action = request.form.get("vendor", ""), request.form.get("action")
        if not vid.isdigit():
            abort(400)
        vid = int(vid)
        if action in ("approve", "reject"):
            db.execute("UPDATE pk_vendors SET status = ? WHERE id = ?", ("approved" if action == "approve" else "rejected", vid))
        elif action == "verify":
            db.execute("UPDATE pk_vendors SET verified_at = ?, verified_by = ? WHERE id = ?", (db.now(), me["id"], vid))
        elif action == "feature" and me["role"] >= db.ROLE_SUPER:
            months = int(request.form.get("months") or 3)
            until = (db.now().date() + timedelta(days=31 * min(max(months, 1), 12))).isoformat()
            db.execute("UPDATE pk_vendors SET featured_until = ? WHERE id = ?", (until, vid))
        elif action == "commission" and me["role"] >= db.ROLE_SUPER:      # D111: PKBS share of each booking
            pct = request.form.get("pct", type=int)
            db.execute("UPDATE pk_vendors SET commission_pct = ? WHERE id = ?", (pct if pct and 0 < pct <= 50 else None, vid))
        elif action == "unfeature" and me["role"] >= db.ROLE_SUPER:
            db.execute("UPDATE pk_vendors SET featured_until = NULL WHERE id = ?", (vid,))
        else:
            abort(400)
        security.audit(f"vendor_{action}", None, f"vendor {vid}")
        flash("Done.")
        return redirect(url_for("family.check_vendors"))
    pending = db.query("SELECT * FROM pk_vendors WHERE status = 'pending' ORDER BY created_at")
    # D163: the listed businesses come 50 a page, with a state filter (the page used to carry all of them: 1.6 MB)
    state = request.args.get("state") if request.args.get("state") in C.US_STATES else None
    listed = vendors_in(state=state)
    per, total = 50, len(listed)
    pages = max(1, (total + per - 1) // per)
    page = min(max(request.args.get("page", 1, type=int) or 1, 1), pages)
    return render_template("family/check_vendors.html", pending=pending, listed=listed[(page - 1) * per: page * per],
                           total=total, page=page, pages=pages, state=state or "")


@bp.route("/vendors/suggest/<int:uid>", methods=["POST"])
@role_required(db.ROLE_ADMIN)
def suggest_vendors(uid):
    """The matchmaker emails a family the best wedding services in their state."""
    p = members.profile(uid)
    if not p:
        abort(404)
    rows = vendors_in(p.get("state"), limit=200)[:12]
    if not rows:
        flash(f"No wedding services listed in {p.get('state') or 'their state'} yet.")
        return redirect(url_for("profile.view", uid=uid))
    lines = [f"- {v['kind']}: {v['name']}" + (f", {v['city']}" if v["city"] else "") + (f" ({v['phone']})" if v["phone"] else "")
             + (" ✓ verified by PKBS" if v["verified_at"] else "") for v in rows]
    mailer.send(p["email"], "Wedding services near you", "personal", sender="PKBS",
                message="Namaste! Congratulations to both families. Here are wedding services in "
                        f"{p.get('state')} that PKBS families use:\n\n" + "\n".join(lines) +
                        "\n\nSee them all, with reviews, under Wedding services on PKBS.")
    _log(uid, "note", f"Wedding services list emailed ({len(rows)} businesses in {p.get('state')}).")
    flash("Wedding services list emailed to the family.")
    return redirect(url_for("profile.view", uid=uid) + "#log")


# ---------- D54: meetups ----------
@bp.route("/meetups", methods=["GET", "POST"])
@login_required
def meetups():
    me = current_user()
    if request.method == "POST":
        if me["role"] < db.ROLE_ADMIN:
            abort(403)
        if request.form.get("delete", "").isdigit():
            db.execute("DELETE FROM pk_events WHERE id = ?", (int(request.form["delete"]),))
            flash("Meetup removed.")
        else:
            title = (request.form.get("title") or "").strip()[:120]
            when = _when(request.form.get("starts_at"))
            state = request.form.get("state")
            if not title or not when or state not in C.US_STATES:
                flash("Please give a title, a date and time, and the state.")
            else:
                style = request.form.get("style") if request.form.get("style") in youth.MEETUP_STYLES else "family"   # D144
                db.execute("INSERT INTO pk_events (title, state, city, place, starts_at, note, created_by, created_at, style) "
                           "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                           (title, state, (request.form.get("city") or "").strip()[:80] or None,
                            (request.form.get("place") or "").strip()[:200] or None, when,
                            (request.form.get("note") or "").strip()[:500] or None, me["id"], db.now(), style))
                flash("Meetup added. Members in that state see it first.")
        return redirect(url_for("family.meetups"))
    mine = db.scalar("SELECT state FROM pk_profiles WHERE user_id = ?", (me["id"],)) or ""
    rows = db.query("SELECT e.*, (SELECT COUNT(*) FROM pk_event_rsvps r WHERE r.event_id = e.id) AS families, "
                    "(SELECT COALESCE(SUM(r.people), 0) FROM pk_event_rsvps r WHERE r.event_id = e.id) AS people, "
                    "(SELECT 1 FROM pk_event_rsvps r WHERE r.event_id = e.id AND r.user_id = ?) AS going "
                    "FROM pk_events e WHERE e.starts_at >= ? ORDER BY CASE WHEN e.state = ? THEN 0 ELSE 1 END, e.starts_at",
                    (me["id"], db.now().replace(hour=0, minute=0), mine))
    want = request.args.get("style", "")
    if want in youth.MEETUP_STYLES:
        rows = [r for r in rows if (r.get("style") or "family") == want]
    return render_template("family/meetups.html", rows=rows, my_state=mine, styles=youth.MEETUP_STYLES, want=want)


@bp.route("/meetups/<int:eid>/rsvp", methods=["POST"])
@login_required
def rsvp(eid):
    me = current_user()
    if not db.query("SELECT 1 AS x FROM pk_events WHERE id = ?", (eid,), one=True):
        abort(404)
    if db.query("SELECT 1 AS x FROM pk_event_rsvps WHERE event_id = ? AND user_id = ?", (eid, me["id"]), one=True):
        db.execute("DELETE FROM pk_event_rsvps WHERE event_id = ? AND user_id = ?", (eid, me["id"]))
        flash("You are no longer on the list.")
    else:
        people = request.form.get("people", "1")
        people = int(people) if people.isdigit() and 1 <= int(people) <= 10 else 1
        db.execute("INSERT INTO pk_event_rsvps (event_id, user_id, people, created_at) VALUES (?, ?, ?, ?)",
                   (eid, me["id"], people, db.now()))
        flash("See you there! Your family is on the list.")
    return redirect(url_for("family.meetups"))


# ---------- Home-visit calendar (D36 step 3): matchmakers open time slots, members book one ----------
import calendar as _cal  # noqa: E402


def _slot_time(s):
    v = s["starts_at"]
    return datetime.fromisoformat(v) if isinstance(v, str) else v


def send_visit_reminders() -> int:
    """D95: the day before a booked home visit, remind the family and the matchmaker by email (once per visit).
    Run by the morning cron job (scripts/send_daily_matches.py)."""
    tomorrow = date.today() + timedelta(days=1)
    rows = db.query("SELECT s.id, s.starts_at, s.member_id, s.admin_id, u.email, a.email AS mm_email, p.first_name, "
                    "p.family_city, p.family_state, p.city, p.state FROM pk_visit_slots s JOIN pk_users u ON u.id = s.member_id "
                    "LEFT JOIN pk_users a ON a.id = s.admin_id LEFT JOIN pk_profiles p ON p.user_id = s.member_id "
                    "WHERE s.status = 'booked' AND s.reminded_at IS NULL")
    sent = 0
    for r in rows:
        when = _slot_time(r)
        if when.date() != tomorrow:
            continue
        nice = when.strftime("%A %d %B, %I:%M %p")
        mailer.send(r["email"], "Reminder: your PKBS home visit is tomorrow", "personal", sender="PKBS",
                    message=f"Namaste! Your matchmaker visits your family tomorrow, {nice}. Please have the parents at home "
                            "and keep the original documents ready to show: photo ID, proof of date of birth, visa or "
                            "citizenship, job (offer letter or work badge) and education. Nothing is copied or kept.")
        if r["mm_email"]:
            place = ", ".join(x for x in (r["family_city"] or r["city"], r["family_state"] or r["state"]) if x)
            mailer.send(r["mm_email"], f"Tomorrow: home visit {r['first_name'] or ''} ({members.ref(r['member_id'])})",
                        "personal", sender="PKBS", message=f"Reminder: home visit tomorrow, {nice}, in {place}. "
                        "Press Arrived on the profile when you reach the home and Done when you leave.")
        db.execute("UPDATE pk_visit_slots SET reminded_at = ? WHERE id = ?", (db.now(), r["id"]))
        sent += 1
    return sent


def booked_visit(uid: int):
    """The member's booked (not yet done) home visit, with the matchmaker's first name."""
    return db.query("SELECT s.*, p.first_name AS mm_name FROM pk_visit_slots s LEFT JOIN pk_profiles p ON p.user_id = s.admin_id "
                    "WHERE s.member_id = ? AND s.status = 'booked' ORDER BY s.starts_at LIMIT 1", (uid,), one=True)


@bp.route("/calendar", methods=["GET", "POST"])
@role_required(db.ROLE_ADMIN)
def visit_calendar():
    """A matchmaker's month calendar of home-visit slots. The Super Admin can open anyone's (?admin=)."""
    me = current_user()
    owner = me
    if me["role"] >= db.ROLE_SUPER and request.values.get("admin", "").isdigit():
        owner = db.query("SELECT * FROM pk_users WHERE id = ? AND role >= 2", (int(request.values["admin"]),), one=True) or me
    if request.method == "POST":
        action = request.form.get("action")
        sid = request.form.get("slot", "")
        if action == "add":
            day = _when((request.form.get("day") or "") + "T" + (request.form.get("start") or "10:00"))
            count = int(request.form.get("count") or 1) if (request.form.get("count") or "1").isdigit() else 1
            minutes = int(request.form.get("minutes") or 90) if (request.form.get("minutes") or "90").isdigit() else 90
            minutes = min(max(minutes, 15), 480)
            if not day:
                flash("Please choose a day and a start time.")
            else:
                made = 0
                for k in range(min(count, 8)):
                    t = day + timedelta(minutes=k * (minutes + 30))         # 30 minutes to travel between homes
                    if not db.query("SELECT 1 AS x FROM pk_visit_slots WHERE admin_id = ? AND starts_at = ?", (owner["id"], t), one=True):
                        db.execute("INSERT INTO pk_visit_slots (admin_id, starts_at, minutes, created_at) VALUES (?, ?, ?, ?)",
                                   (owner["id"], t, minutes, db.now()))
                        made += 1
                flash(f"{made} visit time{'s' if made != 1 else ''} opened. Families can now book them.")
        elif sid.isdigit():
            slot = db.query("SELECT * FROM pk_visit_slots WHERE id = ? AND admin_id = ?", (int(sid), owner["id"]), one=True)
            if not slot:
                abort(404)
            if action == "cancel":
                db.execute("UPDATE pk_visit_slots SET status = 'cancelled' WHERE id = ?", (slot["id"],))
                if slot["member_id"]:
                    prof = members.profile(slot["member_id"])
                    mailer.send(prof["email"], "Your home visit time was cancelled", "personal", sender="PKBS",
                                message="Namaste! Your matchmaker had to cancel the home visit time you booked. "
                                        "Please choose another time on PKBS (My page, Book home visit). Sorry for the trouble.")
                    _log(slot["member_id"], "note", f"Home visit time {str(slot['starts_at'])[:16]} cancelled by the matchmaker.")
                flash("Time cancelled.")
            elif action == "done" and slot["member_id"]:
                db.execute("UPDATE pk_visit_slots SET status = 'done' WHERE id = ?", (slot["id"],))
                flash("Marked done. Now write what you saw and press 'Mark home visit done' on the profile.")
                return redirect(url_for("profile.view", uid=slot["member_id"]) + "#log")
        return redirect(url_for("family.visit_calendar", m=request.form.get("m", ""),
                                **({"admin": owner["id"]} if owner["id"] != me["id"] else {})))
    today = db.now().date()
    try:
        y, mth = (int(x) for x in (request.args.get("m") or today.strftime("%Y-%m")).split("-"))
        first = date(y, mth, 1)
    except ValueError:
        first = today.replace(day=1)
    nxt = (first.replace(day=28) + timedelta(days=4)).replace(day=1)
    prev = (first - timedelta(days=1)).replace(day=1)
    slots = db.query("SELECT s.*, p.first_name AS member_name FROM pk_visit_slots s LEFT JOIN pk_profiles p ON p.user_id = s.member_id "
                     "WHERE s.admin_id = ? AND s.starts_at >= ? AND s.starts_at < ? AND s.status <> 'cancelled' ORDER BY s.starts_at",
                     (owner["id"], first, nxt))
    by_day = {}
    for s_ in slots:
        s_["t"] = _slot_time(s_)
        by_day.setdefault(s_["t"].date(), []).append(s_)
    weeks = _cal.Calendar(firstweekday=6).monthdatescalendar(first.year, first.month)
    team = db.query("SELECT u.id, p.first_name, p.state FROM pk_users u LEFT JOIN pk_profiles p ON p.user_id = u.id "
                    "WHERE u.role = 2 ORDER BY p.state, p.first_name") if me["role"] >= db.ROLE_SUPER else []
    owner_name = db.scalar("SELECT first_name FROM pk_profiles WHERE user_id = ?", (owner["id"],)) or owner["email"]
    counts = {k: sum(1 for x in slots if x["status"] == k) for k in ("open", "booked", "done")}
    return render_template("family/calendar.html", weeks=weeks, by_day=by_day, first=first, prev=prev, nxt=nxt,
                           today=today, owner=owner, owner_name=owner_name, team=team, counts=counts)


@bp.route("/book-visit", methods=["GET", "POST"])
@login_required
def book_visit():
    """Members choose a home-visit time from their own matchmaker's open times (next 60 days)."""
    me = current_user()
    if me["role"] != db.ROLE_MEMBER:
        abort(404)
    mine = booked_visit(me["id"])
    if not mine and not members.visit_unlocked(me["id"]):        # D87: the visit fee comes first
        flash("Please pay the home-visit fee first. Then you can choose a time.")
        return redirect(url_for("billing.plans") + "#visit")
    if request.method == "POST":
        if request.form.get("action") == "cancel" and mine:
            db.execute("UPDATE pk_visit_slots SET status = 'open', member_id = NULL, booked_at = NULL WHERE id = ?", (mine["id"],))
            _log(me["id"], "note", f"Family cancelled the home visit time {str(mine['starts_at'])[:16]}.")
            flash("Your visit time is cancelled. You can choose another.")
        elif request.form.get("slot", "").isdigit() and not mine:
            sid = int(request.form["slot"])
            db.execute("UPDATE pk_visit_slots SET status = 'booked', member_id = ?, booked_at = ? "
                       "WHERE id = ? AND admin_id = ? AND status = 'open'", (me["id"], db.now(), sid, me["admin_id"]))
            got = db.query("SELECT * FROM pk_visit_slots WHERE id = ? AND member_id = ?", (sid, me["id"]), one=True)
            if got:
                when = _slot_time(got).strftime("%A %d %B %Y, %I:%M %p")
                _log(me["id"], "note", f"Family booked the home visit for {when}.")
                p = members.profile(me["id"])
                mm = db.query("SELECT email FROM pk_users WHERE id = ?", (got["admin_id"],), one=True)
                mailer.send(me["email"], "Your PKBS home visit is booked", "personal", sender="PKBS",
                            message=f"Namaste! Your matchmaker will visit your family on {when} at the address on your "
                                    "profile. Please have the parents at home. You can change the time on My page.")
                if mm:
                    mailer.send(mm["email"], f"Home visit booked: {p['first_name']} ({members.ref(me['id'])})", "personal",
                                sender="PKBS", message=f"{p['first_name']} {p.get('last_name') or ''} booked a home visit "
                                                       f"for {when}. {p.get('city') or ''}, {p.get('state') or ''}.")
                flash("Booked! We sent you an email with the day and time.")
            else:
                flash("Sorry, that time was just taken. Please choose another.")
        return redirect(url_for("family.book_visit"))
    days = {}
    if me["admin_id"]:
        now = db.now()
        for s_ in db.query("SELECT * FROM pk_visit_slots WHERE admin_id = ? AND status = 'open' AND starts_at > ? "
                           "AND starts_at < ? ORDER BY starts_at", (me["admin_id"], now, now + timedelta(days=60))):
            s_["t"] = _slot_time(s_)
            days.setdefault(s_["t"].date(), []).append(s_)
    mm_name = db.scalar("SELECT first_name FROM pk_profiles WHERE user_id = ?", (me["admin_id"],)) if me["admin_id"] else None
    return render_template("family/book_visit.html", days=days, mine=mine, mm_name=mm_name)


# ---------- Success stories (D22): both partners agree, a matchmaker approves, the public sees first names only ----------
@bp.route("/stories/share", methods=["GET", "POST"])
@login_required
def share_story():
    me = current_user()
    if me["role"] != db.ROLE_MEMBER:
        abort(404)
    conns = connections_of(me["id"])
    if request.method == "POST":
        other = int(request.form.get("other") or 0)
        story = (request.form.get("story") or "").strip()[:2000]
        partner = next((c for c in conns if c["user_id"] == other), None)
        if not partner or len(story) < 30:
            flash("Please choose your partner and write a few lines (at least 30 letters).")
            return redirect(url_for("family.share_story"))
        mine = members.profile(me["id"])
        wd = request.form.get("wedding_date") or None
        try:
            wd = date.fromisoformat(wd).isoformat() if wd else None
        except ValueError:
            wd = None
        db.execute("INSERT INTO pk_stories (a_id, b_id, a_name, b_name, city, state, wedding_date, story, created_at) "
                   "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                   (me["id"], other, mine["first_name"] or "Member", partner["first_name"] or "Member",
                    (request.form.get("city") or mine.get("city") or "")[:80] or None, mine.get("state"), wd, story, db.now()))
        pp = members.profile(other)
        mailer.send(pp["email"], "Please agree to share your story", "personal", sender="PKBS",
                    message=f"Namaste! {mine['first_name']} would like to share your story on PKBS (first names only). "
                            "Please open My page on PKBS and press 'I agree' if you are happy with it.")
        flash("Thank you! We asked your partner to agree. Then our team checks it and it goes on the Success stories page.")
        return redirect(url_for("main.dashboard"))
    return render_template("family/share_story.html", conns=conns)


@bp.route("/stories/<int:sid>/agree", methods=["POST"])
@login_required
def agree_story(sid):
    me = current_user()
    st = db.query("SELECT * FROM pk_stories WHERE id = ? AND b_id = ? AND status = 'waiting_partner'", (sid, me["id"]), one=True)
    if not st:
        abort(404)
    if request.form.get("answer") == "yes":
        db.execute("UPDATE pk_stories SET b_agreed = 1, status = 'pending' WHERE id = ?", (sid,))
        flash("Thank you! Our team will check the story and put it up.")
    else:
        db.execute("UPDATE pk_stories SET status = 'rejected' WHERE id = ?", (sid,))
        flash("Okay, the story will not be shared.")
    return redirect(url_for("main.dashboard"))


def stories_waiting_for(uid: int) -> list:
    return db.query("SELECT * FROM pk_stories WHERE b_id = ? AND status = 'waiting_partner'", (uid,))


@bp.route("/stories/check", methods=["GET", "POST"])
@role_required(db.ROLE_ADMIN)
def check_stories():
    if request.method == "POST":
        sid = request.form.get("story", "")
        decision = request.form.get("decision")
        if sid.isdigit() and decision in ("approved", "rejected"):
            db.execute("UPDATE pk_stories SET status = ?, approved_by = ?, approved_at = ? WHERE id = ? AND status = 'pending'",
                       (decision, current_user()["id"], db.now(), int(sid)))
            security.audit(f"story_{decision}", None, f"story {sid}")
            flash("Story " + ("published." if decision == "approved" else "not published."))
        return redirect(url_for("family.check_stories"))
    rows = db.query("SELECT * FROM pk_stories WHERE status IN ('pending', 'waiting_partner') ORDER BY created_at")
    return render_template("family/check_stories.html", rows=rows)


@bp.route("/success-stories")
def success_stories():
    """Public page: approved stories, first names only."""
    rows = db.query("SELECT a_name, b_name, city, state, wedding_date, story, approved_at FROM pk_stories "
                    "WHERE status = 'approved' ORDER BY approved_at DESC LIMIT 60")
    return render_template("family/success_stories.html", rows=rows)


# ---------- D150: invite a family ----------
@bp.route("/invite")
@login_required
def invite():
    """The member's invite link (copy or WhatsApp) and the families they invited."""
    me = current_user()
    if me["role"] != db.ROLE_MEMBER:
        abort(404)
    link = url_for("auth.join", ref=members.ref(me["id"]), mode="match", _external=True)
    return render_template("family/invite.html", link=link, rows=youth.my_referrals(me["id"]))
