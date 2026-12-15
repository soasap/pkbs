"""Plans: Free and Premium for 3, 6 or 12 months, paid once through Stripe (D35, D79). No auto-renew.

Settings (Render Environment): STRIPE_SECRET_KEY, STRIPE_PRICE_3M, STRIPE_PRICE_6M, STRIPE_PRICE_12M,
STRIPE_WEBHOOK_SECRET. Each price is a one-time Stripe Price. Card details are typed on Stripe's own page and
never touch PKBS. Until the keys are set, the Plans page shows the plans with a "coming soon" note.

Rules (D87):
- Step 1: the family pays the home-visit fee (set by the Super Admin, can be 0, can differ per family). D153: refunded
  in full within 3 business days of paying, or any time before the visit happens.
- Step 2: the matchmaker visits and ticks the checks. Only then does the family get into the site (cleared).
- Step 3: Premium can be bought only after the family is cleared, so nobody pays for Premium and then fails.
- Paying again while Premium is still on adds the months on top (same as the Super Admin's manual Premium).
- The launch "founding families" price is a Stripe promotion code typed on Stripe's page (no code change).
"""
import json
import os
import time
from datetime import date, datetime

from flask import Blueprint, abort, current_app, flash, redirect, render_template, request, url_for

from app import db
from app.services import mailer, members, notify
from app.services.security import current_user, login_required

bp = Blueprint("billing", __name__)

# months -> (Render setting with the Stripe Price ID, price shown on the page in USD)
PLANS = {"3": ("STRIPE_PRICE_3M", 69), "6": ("STRIPE_PRICE_6M", 99), "12": ("STRIPE_PRICE_12M", 159)}


# Founding families offer (D80): the first 200 families get these prices. Each code is a Stripe promotion code
# (made in Stripe > Coupons, limited to 200). It is applied for them at checkout, so nobody has to type it.
FOUNDING = {"3": ("FOUNDING3", 49), "6": ("FOUNDING6", 69), "12": ("FOUNDING12", 109)}
_promo_cache = {"at": None, "codes": {}}          # "at" = when Stripe was last asked (None = never)

SETTINGS = ["STRIPE_SECRET_KEY", *(env for env, _ in PLANS.values()), "STRIPE_WEBHOOK_SECRET"]


def missing_settings() -> list:
    """Names (never values) of the Stripe settings this server cannot see. Shown to the Super Admin only."""
    return [name for name in SETTINGS if not (os.getenv(name) or "").strip()]


def _stripe(plans_needed: bool = True):
    key = (os.getenv("STRIPE_SECRET_KEY") or "").strip()
    if not key or (plans_needed and not all((os.getenv(env) or "").strip() for env, _ in PLANS.values())):
        return None
    import stripe
    stripe.api_key = key
    return stripe


def founding_codes() -> dict:
    """months -> {"id": Stripe promotion code id, "left": uses left} for the founding codes still open.
    Asked from Stripe at most every 10 minutes; empty when Stripe is not set up or cannot be reached."""
    stripe = _stripe()
    if not stripe:
        return {}
    if _promo_cache["at"] is not None and time.monotonic() - _promo_cache["at"] < 600:
        return _promo_cache["codes"]
    codes = {}
    try:
        for months, (code, _price) in FOUNDING.items():
            found = stripe.PromotionCode.list(code=code, active=True, limit=1).data
            if found:
                pc = found[0]
                left = (pc.max_redemptions - pc.times_redeemed) if pc.max_redemptions else None
                if left is None or left > 0:
                    codes[months] = {"id": pc.id, "left": left}
    except Exception as e:
        print(f"founding codes check failed: {e}")
    _promo_cache.update(at=time.monotonic(), codes=codes)
    return codes


def founding_offer() -> dict | None:
    """What the founding banner and the Plans page show: the prices still on offer and the spots left."""
    codes = founding_codes()
    if not codes:
        return None
    lefts = [c["left"] for c in codes.values() if c["left"] is not None]
    return {"prices": {m: FOUNDING[m][1] for m in codes}, "left": max(lefts) if lefts else None}


def visited(uid: int) -> bool:
    """True when a matchmaker has done this family's home visit (D36)."""
    return bool(db.scalar("SELECT visited_at FROM pk_profiles WHERE user_id = ?", (uid,)))


def visit_paid(uid: int, how: str) -> None:
    """D87: the home-visit fee is paid; the family can now choose a visit time."""
    db.execute("UPDATE pk_users SET visit_paid_at = ? WHERE id = ?", (db.now(), uid))
    db.execute("INSERT INTO pk_member_log (member_id, author_id, kind, body, created_at) VALUES (?, NULL, 'note', ?, ?)",
               (uid, f"Home-visit fee ${members.visit_fee(uid)} paid online ({how}).", db.now()))
    notify.add(uid, "Thank you! Your home-visit fee is paid. Please choose a visit time.", url_for("family.book_visit"))


def add_premium(uid: int, months: int, how: str) -> date:
    """Turn Premium on for `months`, on top of any time still left. Returns the new end date."""
    from app.blueprints.admin import members_months
    u = db.query("SELECT email, plan, plan_until FROM pk_users WHERE id = ?", (uid,), one=True)
    start = date.today()
    until = u["plan_until"]
    if isinstance(until, str):
        until = datetime.fromisoformat(until)
    if u["plan"] == "premium" and until and until.date() > start:
        start = until.date()
    end = members_months(start, months)
    db.execute("UPDATE pk_users SET plan = 'premium', plan_until = ? WHERE id = ?",
               (datetime.combine(end, datetime.min.time()), uid))
    text = f"Premium {months} months paid online ({how}), until {end:%d %b %Y}."
    db.execute("INSERT INTO pk_member_log (member_id, author_id, kind, body, created_at) VALUES (?, NULL, 'note', ?, ?)",
               (uid, text, db.now()))
    notify.add(uid, f"Your Premium is on until {end:%d %b %Y}. Thank you!", url_for("main.dashboard"))
    mailer.send(u["email"], "Your PKBS Premium is on", "premium_given", until=f"{end:%d %B %Y}",
                link=url_for("main.dashboard", _external=True))
    return end


def _plain(s) -> dict:
    """The few fields we need from a Stripe Checkout session, as a plain dict (works on every stripe version)."""
    meta = s["metadata"] or {}
    meta = meta.to_dict() if hasattr(meta, "to_dict") else dict(meta)
    return {"id": s["id"], "payment_status": s["payment_status"], "metadata": {k: str(v) for k, v in meta.items()}}


def _apply_session(s: dict) -> bool:
    """Give Premium for one paid Checkout session, only once (the page and Stripe's webhook both call this)."""
    meta = s.get("metadata") or {}
    uid, months, kind = meta.get("user_id", ""), meta.get("months", ""), meta.get("kind", "premium")
    if s.get("payment_status") != "paid" or not uid.isdigit() or (kind != "visit" and months not in PLANS):
        return False
    if meta.get("site", current_app.config["SITE_URL"]) != current_app.config["SITE_URL"]:
        return False                                   # paid on another copy (laptop test), not this site
    if db.scalar("SELECT role FROM pk_users WHERE id = ?", (int(uid),)) != db.ROLE_MEMBER:
        return False                                   # unknown account or staff: never change it
    if db.scalar("SELECT COUNT(*) AS n FROM pk_audit WHERE action = 'stripe_paid' AND details = ?", (s["id"],)):
        return False                                   # already done for this payment
    if kind == "visit":
        visit_paid(int(uid), "Stripe")
    else:
        add_premium(int(uid), int(months), "Stripe")
    db.execute("INSERT INTO pk_audit (actor_id, action, target_id, details, created_at) VALUES (?, 'stripe_paid', ?, ?, ?)",
               (int(uid), int(uid), s["id"], db.now()))
    # D114: the money goes into the finance ledger by itself (Stripe pays it out to the bank a few days later)
    cents = int(s.get("amount_total") or 0)
    if cents and not db.scalar("SELECT COUNT(*) AS n FROM pk_ledger WHERE ref = ?", (s["id"],)):
        db.execute("INSERT INTO pk_ledger (entry_date, direction, category, amount_cents, description, source, ref, user_id, "
                   "created_at) VALUES (?, 'in', ?, ?, ?, 'stripe', ?, ?, ?)",
                   (db.now().date().isoformat(), "Home-visit fee" if kind == "visit" else "Premium",
                    cents, "Home-visit fee" if kind == "visit" else f"Premium {months} months", s["id"], int(uid), db.now()))
    return True


@bp.route("/")
def plans():
    me = current_user()
    until = None
    if me and me["role"] == db.ROLE_MEMBER and me["plan"] == "premium" and me["plan_until"]:
        until = me["plan_until"] if not isinstance(me["plan_until"], str) else datetime.fromisoformat(me["plan_until"])
    fam = me and me["role"] == db.ROLE_MEMBER
    visit = None
    if fam:
        visit = {"fee": members.visit_fee(me["id"]), "paid": bool(me.get("visit_paid_at")),
                 "unlocked": members.visit_unlocked(me["id"]), "visited": visited(me["id"])}
    site_fee = int(db.scalar("SELECT visit_fee FROM pk_site_switch WHERE id = 1") or 0)
    return render_template("pages/plans.html", ready=_stripe() is not None, plans=PLANS, offer=founding_offer(),
                           premium_until=until, visit=visit, site_fee=site_fee, card_ok=bool((os.getenv("STRIPE_SECRET_KEY") or "").strip()),
                           cleared=bool(fam and members.is_cleared(me["id"])),
                           missing=missing_settings() if me and me["role"] >= db.ROLE_SUPER else [])


@bp.route("/checkout", methods=["POST"])
@login_required
def checkout():
    stripe = _stripe()
    months = request.form.get("months", "")
    me = current_user()
    if not stripe or months not in PLANS or me["role"] != db.ROLE_MEMBER:
        abort(400)
    if not members.is_cleared(me["id"]):
        flash("Premium opens after your home visit and checks are complete.")
        return redirect(url_for("billing.plans"))
    s = stripe.checkout.Session.create(
        mode="payment",
        line_items=[{"price": (os.getenv(PLANS[months][0]) or "").strip(), "quantity": 1}],
        customer_email=me["email"], client_reference_id=str(me["id"]),
        metadata={"user_id": str(me["id"]), "months": months, "site": current_app.config["SITE_URL"]},
        **({"discounts": [{"promotion_code": promo["id"]}]} if (promo := founding_codes().get(months))
           else {"allow_promotion_codes": True}),           # founding price applied for them, or a code box
        success_url=url_for("billing.success", _external=True) + "?session_id={CHECKOUT_SESSION_ID}",
        cancel_url=url_for("billing.plans", _external=True))
    return redirect(s.url, code=303)


@bp.route("/visit", methods=["POST"])
@login_required
def pay_visit():
    """D87: pay the home-visit fee on Stripe's page (the amount comes from PKBS, no Stripe product needed)."""
    stripe = _stripe(False)
    me = current_user()
    if not stripe or me["role"] != db.ROLE_MEMBER:
        abort(400)
    if members.visit_unlocked(me["id"]):
        return redirect(url_for("family.book_visit"))
    fee = members.visit_fee(me["id"])
    s = stripe.checkout.Session.create(
        mode="payment",
        line_items=[{"quantity": 1, "price_data": {"currency": "usd", "unit_amount": fee * 100, "product_data": {
            "name": "PKBS home visit",
            "description": "Your matchmaker visits your family and checks your details in person."}}}],
        customer_email=me["email"], client_reference_id=str(me["id"]),
        metadata={"user_id": str(me["id"]), "kind": "visit", "site": current_app.config["SITE_URL"]},
        success_url=url_for("billing.success", _external=True) + "?session_id={CHECKOUT_SESSION_ID}",
        cancel_url=url_for("billing.plans", _external=True) + "#visit")
    return redirect(s.url, code=303)


@bp.route("/visit-fee", methods=["POST"])
@login_required
def site_visit_fee():
    """Super Admin: the usual home-visit fee for every family (0 = free). A family's own amount still wins."""
    from app.services import security
    me = current_user()
    if me["role"] < db.ROLE_SUPER:
        abort(403)
    fee = (request.form.get("fee") or "").strip()
    if not fee.isdigit() or int(fee) > 5000:
        flash("Please type the fee in whole dollars (0 for free).")
    else:
        db.execute("UPDATE pk_site_switch SET visit_fee = ? WHERE id = 1", (int(fee),))
        security.audit("site_visit_fee", None, f"${int(fee)}")
        flash(f"Usual home-visit fee is now ${int(fee)}.")
    return redirect(url_for("billing.plans") + "#visit")


@bp.route("/success")
@login_required
def success():
    stripe = _stripe(False)
    sid = request.args.get("session_id", "")
    kind = "premium"
    if stripe and sid:
        try:
            s = _plain(stripe.checkout.Session.retrieve(sid))
            if s["metadata"].get("user_id") == str(current_user()["id"]):
                kind = s["metadata"].get("kind", "premium")
                _apply_session(s)
        except Exception as e:
            print(f"checkout check failed: {e}")
    if kind == "visit":
        flash("Thank you! Your home-visit fee is paid. Please choose a visit time.")
        return redirect(url_for("family.book_visit"))
    flash("Thank you! Your payment is received and Premium is on.")
    return redirect(url_for("main.dashboard"))


@bp.route("/webhook", methods=["POST"])
def webhook():
    """Stripe confirms each payment here too (in case the member closed the page). Checked with the webhook secret."""
    stripe = _stripe(False)
    if not stripe:
        abort(400)
    payload = request.get_data()
    try:
        stripe.Webhook.construct_event(payload, request.headers.get("Stripe-Signature", ""),
                                       os.getenv("STRIPE_WEBHOOK_SECRET", ""))
    except Exception:
        abort(400)
    event = json.loads(payload)
    if event["type"] in ("checkout.session.completed", "checkout.session.async_payment_succeeded"):
        _apply_session(event["data"]["object"])
    return {"ok": True}


# ---------- D153: refunds ----------
# Home-visit fee: full refund within 3 business days of paying, or any time before the visit happens.
# Premium: full refund within 3 business days of paying, and within 7 days if no contact was opened and no chat started.
# The member asks here; every Super Admin is told on the bell and the request is written in the customer log.
# The Super Admin refunds in Stripe (or by the way the family paid) and records it in Finance as "Refund".
def business_days_since(when) -> int:
    if not when:
        return 999
    if isinstance(when, str):
        when = datetime.fromisoformat(when)
    d, n, today = when.date(), 0, date.today()
    while d < today:
        d = date.fromordinal(d.toordinal() + 1)
        if d.weekday() < 5:
            n += 1
    return n


def refund_options(me) -> list:
    """What this member may ask to have refunded right now: [(kind, label)]."""
    out = []
    if me.get("visit_paid_at") and (business_days_since(me["visit_paid_at"]) <= 3 or not visited(me["id"])):
        out.append(("visit", "Home-visit fee"))
    last = db.query("SELECT entry_date, created_at FROM pk_ledger WHERE user_id = ? AND direction = 'in' AND category = 'Premium' "
                    "ORDER BY id DESC LIMIT 1", (me["id"],), one=True) if me.get("plan") == "premium" else None
    if last and business_days_since(last["created_at"]) <= 5:          # 3 business days, or 7 days without contacts
        out.append(("premium", "Premium"))
    return out


@bp.route("/refund", methods=["POST"])
@login_required
def ask_refund():
    me = current_user()
    kind = request.form.get("kind")
    opts = dict(refund_options(me)) if me["role"] == db.ROLE_MEMBER else {}
    if kind not in opts:
        flash("This payment can no longer be refunded online. Please write to contact@pkbs.com and we will help.")
        return redirect(url_for("auth.settings"))
    why = (request.form.get("why") or "").strip()[:300]
    db.execute("INSERT INTO pk_member_log (member_id, author_id, kind, body, created_at) VALUES (?, ?, 'note', ?, ?)",
               (me["id"], me["id"], f"Refund asked by the family: {opts[kind]}." + (f" Reason: {why}" if why else ""), db.now()))
    for r in db.query("SELECT id FROM pk_users WHERE role = ? AND is_active = 1", (db.ROLE_SUPER,)):
        notify.add(r["id"], f"Refund asked: {opts[kind]} for {members.ref(me['id'])}. Please refund within 10 days.",
                   f"/profile/{me['id']}#log")
    flash("Your refund request is in. We pay it back to the same card or account within 10 days.")
    return redirect(url_for("auth.settings"))
