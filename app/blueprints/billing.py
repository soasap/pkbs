"""Plans: Free and Premium for 3, 6 or 12 months, paid once through Stripe (D35, D79). No auto-renew.

Settings (Render Environment): STRIPE_SECRET_KEY, STRIPE_PRICE_3M, STRIPE_PRICE_6M, STRIPE_PRICE_12M,
STRIPE_WEBHOOK_SECRET. Each price is a one-time Stripe Price. Card details are typed on Stripe's own page and
never touch PKBS. Until the keys are set, the Plans page shows the plans with a "coming soon" note.

Rules:
- The home visit comes first (D36): a member can pay only after their matchmaker has visited the family.
- Paying again while Premium is still on adds the months on top (same as the Super Admin's manual Premium).
- The launch "founding families" price is a Stripe promotion code typed on Stripe's page (no code change).
"""
import json
import os
import time
from datetime import date, datetime

from flask import Blueprint, abort, current_app, flash, redirect, render_template, request, url_for

from app import db
from app.services import mailer, notify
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


def _stripe():
    key = (os.getenv("STRIPE_SECRET_KEY") or "").strip()
    if not key or not all((os.getenv(env) or "").strip() for env, _ in PLANS.values()):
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
    uid, months = meta.get("user_id", ""), meta.get("months", "")
    if s.get("payment_status") != "paid" or not uid.isdigit() or months not in PLANS:
        return False
    if meta.get("site", current_app.config["SITE_URL"]) != current_app.config["SITE_URL"]:
        return False                                   # paid on another copy (laptop test), not this site
    if db.scalar("SELECT role FROM pk_users WHERE id = ?", (int(uid),)) != db.ROLE_MEMBER:
        return False                                   # unknown account or staff: never change it
    if db.scalar("SELECT COUNT(*) AS n FROM pk_audit WHERE action = 'stripe_paid' AND details = ?", (s["id"],)):
        return False                                   # already done for this payment
    add_premium(int(uid), int(months), "Stripe")
    db.execute("INSERT INTO pk_audit (actor_id, action, target_id, details, created_at) VALUES (?, 'stripe_paid', ?, ?, ?)",
               (int(uid), int(uid), s["id"], db.now()))
    return True


@bp.route("/")
def plans():
    me = current_user()
    until = None
    if me and me["role"] == db.ROLE_MEMBER and me["plan"] == "premium" and me["plan_until"]:
        until = me["plan_until"] if not isinstance(me["plan_until"], str) else datetime.fromisoformat(me["plan_until"])
    return render_template("pages/plans.html", ready=_stripe() is not None, plans=PLANS, offer=founding_offer(),
                           premium_until=until,
                           visited=bool(me and me["role"] == db.ROLE_MEMBER and visited(me["id"])),
                           missing=missing_settings() if me and me["role"] >= db.ROLE_SUPER else [])


@bp.route("/checkout", methods=["POST"])
@login_required
def checkout():
    stripe = _stripe()
    months = request.form.get("months", "")
    me = current_user()
    if not stripe or months not in PLANS or me["role"] != db.ROLE_MEMBER:
        abort(400)
    if not visited(me["id"]):
        flash("Premium opens after your home visit. Please book a time with your matchmaker first.")
        return redirect(url_for("family.book_visit"))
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


@bp.route("/success")
@login_required
def success():
    stripe = _stripe()
    sid = request.args.get("session_id", "")
    if stripe and sid:
        try:
            s = _plain(stripe.checkout.Session.retrieve(sid))
            if s["metadata"].get("user_id") == str(current_user()["id"]):
                _apply_session(s)
        except Exception as e:
            print(f"checkout check failed: {e}")
    flash("Thank you! Your payment is received and Premium is on.")
    return redirect(url_for("main.dashboard"))


@bp.route("/webhook", methods=["POST"])
def webhook():
    """Stripe confirms each payment here too (in case the member closed the page). Checked with the webhook secret."""
    stripe = _stripe()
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
