"""Emails (verify email, reset password, new interest ...) through Resend, like Natle.

Settings: RESEND_API_KEY, MAIL_FROM (default "PKBS <contact@pkbs.com>"), MAIL_REPLY_TO (default contact@pkbs.com).
Resend can send from contact@pkbs.com once pkbs.com is verified in Resend (its DNS records added at Squarespace).
Without a key (laptop, tests) the email is printed instead and kept in SENT, so tests can read it.
"""
import json
import os
import urllib.request

from flask import current_app, render_template

SENT: list = []          # last emails, for tests and the laptop


def send(to: str, subject: str, template: str, **ctx) -> bool:
    html = render_template(f"emails/{template}.html", site_url=current_app.config["SITE_URL"],
                           site_name=current_app.config["SITE_NAME"], **ctx)
    key = os.getenv("RESEND_API_KEY")
    SENT.append({"to": to, "subject": subject, "html": html})
    del SENT[:-50]
    if to.lower().endswith("@example.com"):              # test accounts: never really sent (D97)
        print(f"[email not sent: test address] to={to} subject={subject}")
        return False
    if not key or current_app.config.get("TESTING"):
        print(f"[email not sent: no RESEND_API_KEY] to={to} subject={subject}")
        return False
    body = {"from": os.getenv("MAIL_FROM") or f"{current_app.config['SITE_NAME']} <contact@pkbs.com>",
            "to": [to], "subject": subject, "html": html,
            "reply_to": os.getenv("MAIL_REPLY_TO") or "contact@pkbs.com"}
    req = urllib.request.Request("https://api.resend.com/emails", data=json.dumps(body).encode(), method="POST",
                                 headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json",
                                          "User-Agent": "pkbs/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=20):
            return True
    except Exception as e:
        current_app.logger.error("email to %s failed: %s", to, e)
        return False
