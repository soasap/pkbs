"""Plans: Free and Premium (monthly or yearly) through Stripe, the same way as Natle.

Settings: STRIPE_SECRET_KEY, STRIPE_PRICE_MONTHLY, STRIPE_PRICE_YEARLY, STRIPE_WEBHOOK_SECRET.
Card details are typed on Stripe's own page and never touch PKBS.
Until the keys are set, the Plans page shows the plans with a "coming soon" note.
"""
import json
import os
from datetime import datetime

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for

from app import db
from app.services.security import current_user, login_required

bp = Blueprint("billing", __name__)
PRICES = {"monthly": "STRIPE_PRICE_MONTHLY", "yearly": "STRIPE_PRICE_YEARLY"}


def _stripe():
    key = os.getenv("STRIPE_SECRET_KEY")
    if not key or not all(os.getenv(v) for v in PRICES.values()):
        return None
    import stripe
    stripe.api_key = key
    return stripe


@bp.route("/")
def plans():
    return render_template("pages/plans.html", ready=_stripe() is not None)


@bp.route("/checkout", methods=["POST"])
@login_required
def checkout():
    stripe = _stripe()
    choice = request.form.get("plan")
    if not stripe or choice not in PRICES:
        abort(400)
    me = current_user()
    s = stripe.checkout.Session.create(
        mode="subscription",
        line_items=[{"price": os.getenv(PRICES[choice]), "quantity": 1}],
        customer_email=me["email"], client_reference_id=str(me["id"]),
        subscription_data={"metadata": {"user_id": str(me["id"])}},
        allow_promotion_codes=True,
        success_url=url_for("billing.success", _external=True) + "?session_id={CHECKOUT_SESSION_ID}",
        cancel_url=url_for("billing.plans", _external=True))
    return redirect(s.url, code=303)


def _apply_subscription(user_id: int, sub: dict) -> None:
    active = sub.get("status") in ("active", "trialing")
    end = sub.get("current_period_end") or ((sub.get("items") or {}).get("data") or [{}])[0].get("current_period_end")
    until = datetime.utcfromtimestamp(end) if end else None
    db.execute("UPDATE pk_users SET plan = ?, plan_until = ?, stripe_customer = COALESCE(?, stripe_customer) WHERE id = ?",
               ("premium" if active else "free", until if active else None, sub.get("customer"), user_id))


@bp.route("/success")
@login_required
def success():
    stripe = _stripe()
    sid = request.args.get("session_id", "")
    if stripe and sid:
        try:
            s = json.loads(str(stripe.checkout.Session.retrieve(sid, expand=["subscription"])))
            if s.get("status") == "complete" and isinstance(s.get("subscription"), dict) \
                    and int(s["client_reference_id"]) == current_user()["id"]:
                _apply_subscription(current_user()["id"], s["subscription"])
        except Exception as e:
            print(f"checkout check failed: {e}")
    flash("Thank you! Premium is active.")
    return redirect(url_for("main.dashboard"))


@bp.route("/manage", methods=["POST"])
@login_required
def manage():
    stripe = _stripe()
    me = current_user()
    if not stripe or not me.get("stripe_customer"):
        return redirect(url_for("billing.plans"))
    portal = stripe.billing_portal.Session.create(customer=me["stripe_customer"],
                                                  return_url=url_for("billing.plans", _external=True))
    return redirect(portal.url, code=303)


@bp.route("/webhook", methods=["POST"])
def webhook():
    """Stripe tells us about renewals and cancellations. Checked with the webhook secret."""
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
    obj = event["data"]["object"]
    if event["type"].startswith("customer.subscription."):
        uid = (obj.get("metadata") or {}).get("user_id")
        if uid and uid.isdigit():
            _apply_subscription(int(uid), obj)
    return {"ok": True}
