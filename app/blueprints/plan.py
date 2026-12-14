"""Wedding Plan (D112): for families whose match is already settled and who only want help with the wedding.

They get their own simple sign-in (pk_planners) - no matchmaking profile, no home visit, no fee - and a plan page:
wedding date, place, guests and budget, plus a checklist (hall, priest, caterer ...) where each item is
"need / asked for a quote / booked / done", linked to a PKBS vendor or an outside business, with the amount.
A signed-in matchmaking member can use the same plan page with their own account.

Pages:
    /plan            the plan (sign-in needed)
    /account/join?mode=plan    open a Wedding Plan account (same join page, "Plan my wedding" chosen)
    /account/login?mode=plan   sign in (same login page)        /plan/logout   sign out

The planner's session keys are separate from members' (session["planner"]); a new build signs them out too (D110).
"""
from datetime import date
from functools import wraps

from flask import Blueprint, abort, current_app, flash, g, redirect, render_template, request, session, url_for

from app import db
from app.services import choices as C, mailer, security
from app.services.security import current_user

bp = Blueprint("plan", __name__)

PLAN_KINDS = C.VENDOR_KINDS
ITEM_STATUS = [("need", "Still need"), ("asked", "Asked for a quote"), ("booked", "Booked"), ("done", "Done")]


# ---------- who is planning ----------
def current_planner():
    """The signed-in Wedding Plan account, or None."""
    if "planner" not in g:
        g.planner = None
        pid = session.get("planner")
        if pid:
            p = db.query("SELECT * FROM pk_planners WHERE id = ?", (pid,), one=True)
            if p and p["is_active"] and p["session_version"] == session.get("planner_sv") \
                    and session.get("planner_build") == current_app.config.get("BUILD_ID"):
                g.planner = p
            else:
                for k in ("planner", "planner_sv", "planner_build"):
                    session.pop(k, None)
    return g.planner


def _owner():
    """('planner', id) or ('member', id) for the person whose plan this is, or None."""
    p = current_planner()
    if p:
        return "planner", p["id"]
    u = current_user()
    if u and u["role"] == db.ROLE_MEMBER:
        return "member", u["id"]
    return None


def planner_required(view):
    @wraps(view)
    def wrapped(*a, **kw):
        if not _owner():
            return redirect(url_for("auth.login", mode="plan", next=request.path))
        return view(*a, **kw)
    return wrapped


def my_plan(create: bool = True):
    """The plan row of the person signed in (made on first visit)."""
    who, oid = _owner()
    col = "planner_id" if who == "planner" else "user_id"
    plan = db.query(f"SELECT * FROM pk_wedding_plans WHERE {col} = ?", (oid,), one=True)
    if not plan and create:
        pid = db.execute(f"INSERT INTO pk_wedding_plans ({col}, created_at) VALUES (?, ?)", (oid, db.now()))
        for k in C.PLAN_START_KINDS:                    # a ready checklist of the usual things
            db.execute("INSERT INTO pk_plan_items (plan_id, kind, status, created_at) VALUES (?, ?, 'need', ?)",
                       (pid, k, db.now()))
        plan = db.query("SELECT * FROM pk_wedding_plans WHERE id = ?", (pid,), one=True)
    return plan


# ---------- sign in / join ----------
def _login_planner(p):
    """D124: one account at a time - signing in as a Wedding Plan account signs out any member / staff account in
    this browser first (and a member or staff sign-in clears the Wedding Plan account: security.login_user)."""
    session.clear()
    session.permanent = True
    session["planner"] = p["id"]
    session["planner_sv"] = p["session_version"]
    session["planner_build"] = current_app.config.get("BUILD_ID")
    db.execute("UPDATE pk_planners SET last_login_at = ? WHERE id = ?", (db.now(), p["id"]))


def join():
    """Open a Wedding Plan account: name, email, password - nothing else needed."""
    if current_planner():                                     # D124: a signed-in member may still open one (signs them out)
        return redirect(url_for("plan.home"))
    f = request.form
    if request.method == "POST":
        if f.get("website_url"):                              # bots fill the hidden field
            return redirect(url_for("main.home"))
        if security.too_many(f"planjoin:{security.client_ip()}", 8, 3600):
            flash("Too many sign-ups from this connection. Please try again later.")
            return render_template("plan/join.html", f=f), 429
        email = (f.get("email") or "").strip().lower()
        name = (f.get("name") or "").strip()[:80]
        pw = f.get("password", "")
        problem = None
        if not name:
            problem = "Please give your name."
        elif "@" not in email or "." not in email.split("@")[-1] or len(email) > 255:
            problem = "Please enter a valid email address."
        elif security.password_problem(pw):
            problem = security.password_problem(pw)
        elif pw != f.get("confirm", ""):
            problem = "The two passwords do not match."
        elif not f.get("agree"):
            problem = "Please accept the Terms and Privacy Policy."
        elif db.query("SELECT id FROM pk_planners WHERE email = ?", (email,), one=True):
            problem = "That email already has a Wedding Plan account. Please sign in."
        if problem:
            flash(problem)
            return render_template("plan/join.html", f=f), 400
        pid = db.execute("INSERT INTO pk_planners (email, password_hash, name, phone, created_at) VALUES (?, ?, ?, ?, ?)",
                         (email, security.hash_password(pw), name, (f.get("phone") or "").strip()[:30] or None, db.now()))
        p = db.query("SELECT * FROM pk_planners WHERE id = ?", (pid,), one=True)
        _login_planner(p)
        g.pop("planner", None)
        plan = my_plan()
        wday = f.get("wedding_date") or None
        try:
            wday = date.fromisoformat(wday).isoformat() if wday else None
        except ValueError:
            wday = None
        db.execute("UPDATE pk_wedding_plans SET wedding_date = ?, city = ?, state = ?, updated_at = ? WHERE id = ?",
                   (wday, (f.get("city") or "").strip()[:80] or None, f.get("state") if f.get("state") in C.US_STATES else None,
                    db.now(), plan["id"]))
        mailer.send(email, "Your PKBS Wedding Plan", "personal", sender="PKBS", background=True,
                    message=f"Namaste {name}! Your Wedding Plan is ready. Tick off the hall, priest, caterer and more, "
                            "and ask PKBS wedding businesses for free quotes. Congratulations to both families!")
        flash("Welcome! Your wedding plan is ready.")
        return redirect(url_for("plan.home"))
    return render_template("plan/join.html", f={})


def login():
    if current_planner():                                     # D124: a signed-in member / staff can switch to a plan account
        return redirect(url_for("plan.home"))
    if request.method == "POST":
        email = (request.form.get("email") or "").strip().lower()
        if security.too_many(f"planlogin:{security.client_ip()}", 20, 900) or security.too_many(f"planlogin:{email}", 8, 900):
            flash("Too many tries. Please wait 15 minutes and try again.")
            return render_template("auth/login.html", mode="plan"), 429
        p = db.query("SELECT * FROM pk_planners WHERE email = ?", (email,), one=True)
        if not p or not security.check_password(p["password_hash"], request.form.get("password", "")):
            flash("The email or password is not right.")
            return render_template("auth/login.html", mode="plan"), 401
        if not p["is_active"]:
            flash("This account is closed. Please contact us if you think this is a mistake.")
            return render_template("auth/login.html", mode="plan"), 403
        _login_planner(p)
        nxt = request.args.get("next", "")
        return redirect(nxt if nxt.startswith("/") and not nxt.startswith("//") else url_for("plan.home"))
    return render_template("auth/login.html", mode="plan")


@bp.route("/logout", methods=["POST"])
def logout():
    """Sign out of the Wedding Plan account."""
    for k in ("planner", "planner_sv", "planner_build"):
        session.pop(k, None)
    flash("Signed out of your Wedding Plan.")
    return redirect(url_for("main.home"))                     # D125: straight back to the sign-in (home page)


# ---------- the plan ----------
@bp.route("/", methods=["GET", "POST"])
@planner_required
def home():
    """The plan: details, checklist with status / business / amount, budget left, and the quote requests sent."""
    plan = my_plan()
    if request.method == "POST":
        act = request.form.get("action")
        if act == "details":
            wday = request.form.get("wedding_date") or None
            try:
                wday = date.fromisoformat(wday).isoformat() if wday else None
            except ValueError:
                wday = None
            guests, budget = request.form.get("guests", type=int), request.form.get("budget", type=int)
            db.execute("UPDATE pk_wedding_plans SET wedding_date = ?, city = ?, state = ?, guests = ?, budget = ?, notes = ?, "
                       "updated_at = ? WHERE id = ?",
                       (wday, (request.form.get("city") or "").strip()[:80] or None,
                        request.form.get("state") if request.form.get("state") in C.US_STATES else None,
                        guests if guests and guests > 0 else None, budget if budget and budget > 0 else None,
                        (request.form.get("notes") or "").strip()[:1000] or None, db.now(), plan["id"]))
            flash("Saved.")
        elif act == "item":
            iid = request.form.get("item", type=int)
            item = db.query("SELECT * FROM pk_plan_items WHERE id = ? AND plan_id = ?", (iid, plan["id"]), one=True)
            if not item:
                abort(404)
            status = request.form.get("status") if request.form.get("status") in dict(ITEM_STATUS) else item["status"]
            vid = request.form.get("vendor_id", type=int)
            amount = request.form.get("amount", type=int)
            db.execute("UPDATE pk_plan_items SET status = ?, vendor_id = ?, outside_name = ?, amount = ?, note = ? WHERE id = ?",
                       (status, vid or None, None if vid else ((request.form.get("outside_name") or "").strip()[:120] or None),
                        amount if amount and amount > 0 else None, (request.form.get("note") or "").strip()[:300] or None, iid))
            flash(f"{item['kind']} saved.")
            return redirect(url_for("plan.home") + f"#i{iid}")
        elif act == "add" and request.form.get("kind") in PLAN_KINDS:
            db.execute("INSERT INTO pk_plan_items (plan_id, kind, status, created_at) VALUES (?, ?, 'need', ?)",
                       (plan["id"], request.form["kind"], db.now()))
        elif act == "remove":
            db.execute("DELETE FROM pk_plan_items WHERE id = ? AND plan_id = ?", (request.form.get("item", type=int), plan["id"]))
        return redirect(url_for("plan.home"))
    items = db.query("SELECT i.*, v.name AS vendor_name, v.phone AS vendor_phone FROM pk_plan_items i "
                     "LEFT JOIN pk_vendors v ON v.id = i.vendor_id WHERE i.plan_id = ? ORDER BY i.id", (plan["id"],))
    vendors = {}
    for v in db.query("SELECT id, kind, name, city, verified_at FROM pk_vendors WHERE status = 'approved' AND (state = ? OR ? IS NULL) "
                      "ORDER BY verified_at IS NULL, name LIMIT 400", (plan["state"], plan["state"])):
        vendors.setdefault(v["kind"], []).append(v)
    who, oid = _owner()
    leads = db.query("SELECT l.*, v.name AS vendor_name, v.kind FROM pk_vendor_leads l LEFT JOIN pk_vendors v ON v.id = l.vendor_id "
                     f"WHERE l.{'planner_id' if who == 'planner' else 'user_id'} = ? ORDER BY l.created_at DESC LIMIT 50", (oid,))
    spent = sum(i["amount"] or 0 for i in items if i["status"] in ("booked", "done"))
    done = sum(1 for i in items if i["status"] in ("booked", "done"))
    days = None
    if plan["wedding_date"]:
        days = (date.fromisoformat(str(plan["wedding_date"])[:10]) - date.today()).days
    return render_template("plan/home.html", plan=plan, items=items, vendors=vendors, leads=leads, spent=spent,
                           done=done, days=days, statuses=ITEM_STATUS, kinds=PLAN_KINDS, planner=current_planner())


@bp.app_context_processor
def _planner_ctx():
    try:
        return {"planner": current_planner()}
    except Exception:                                  # noqa: BLE001  pages without a database still render
        return {"planner": None}


def link_quote_to_plan(vendor) -> None:
    """After a quote request: the matching checklist item of the sender's plan becomes "Asked for a quote"."""
    if not _owner():
        return
    plan = my_plan()
    item = db.query("SELECT * FROM pk_plan_items WHERE plan_id = ? AND kind = ? ORDER BY id LIMIT 1",
                    (plan["id"], vendor["kind"]), one=True)
    if item and item["status"] == "need":
        db.execute("UPDATE pk_plan_items SET status = 'asked', vendor_id = ? WHERE id = ?", (vendor["id"], item["id"]))
    elif not item:
        db.execute("INSERT INTO pk_plan_items (plan_id, kind, status, vendor_id, created_at) VALUES (?, ?, 'asked', ?, ?)",
                   (plan["id"], vendor["kind"], vendor["id"], db.now()))
