"""Site health for the Super Admin's Overview page (D106).

checks()   - a short list of OK / warning lines: database reachable (and how fast), which settings are present,
             GeoIP file, manuals, test-site mode. Settings are shown as "set" / "not set" only - never their values.
db_stats() - database type, size, and row counts of the biggest tables (for a bar chart; on MySQL the counts are
             MySQL's own quick estimates).
daily()    - new sign-ups and logins per day for the last 30 days (for a bar chart).
"""
import os
import re
import time
from datetime import date, timedelta

from flask import current_app

from app import db

SETTINGS = [("SECRET_KEY", "Sign-in security key"), ("RESEND_API_KEY", "Email sending"), ("MAIL_FROM", "Email sender"),
            ("STRIPE_SECRET_KEY", "Payments (Stripe)"), ("STRIPE_WEBHOOK_SECRET", "Payment confirmations"),
            ("SITE_URL", "Site address"), ("DB_SSL_CA", "Database certificate")]


def checks() -> list:
    """[{'name', 'ok', 'detail'}] - shown as green / amber pills."""
    out = []
    t0 = time.perf_counter()
    try:
        db.scalar("SELECT 1 AS n")
        ms = (time.perf_counter() - t0) * 1000
        out.append({"name": "Database", "ok": ms < 500, "detail": f"answering in {ms:.0f} ms"})
    except Exception as e:                       # noqa: BLE001  the page must still show
        out.append({"name": "Database", "ok": False, "detail": f"not answering ({type(e).__name__})"})
    for env, label in SETTINGS:
        here = bool(os.getenv(env)) or (env == "SECRET_KEY" and bool(current_app.config.get("SECRET_KEY")))
        out.append({"name": label, "ok": here, "detail": f"{env}: {'set' if here else 'not set'}"})
    geo = os.getenv("GEOIP_DB_PATH", "data/GeoLite2-City.mmdb")
    out.append({"name": "Login map file", "ok": os.path.exists(geo), "detail": "found" if os.path.exists(geo) else "missing"})
    man = os.path.join(os.path.dirname(current_app.root_path), "manuals")
    n = len([f for f in os.listdir(man) if f.endswith(".pdf")]) if os.path.isdir(man) else 0
    out.append({"name": "Manuals (PDF)", "ok": n >= 5, "detail": f"{n} built"})
    test = bool(current_app.config.get("TEST_SITE"))
    out.append({"name": "Test-site mode", "ok": True, "detail": "ON (yellow bar + Report a problem)" if test else "off"})
    return out


def db_stats() -> dict:
    """{'kind', 'size_mb', 'tables': [(name, rows)] biggest first}."""
    url = current_app.config.get("DB_URL", "")
    names = sorted(set(re.findall(r"CREATE TABLE IF NOT EXISTS (pk_\w+)", db.SCHEMA)))
    rows = []
    if not url.startswith("sqlite"):              # D107: MySQL keeps row counts itself - one quick query, not 30
        got = {r["t"]: int(r["n"] or 0) for r in db.query(
            "SELECT table_name AS t, table_rows AS n FROM information_schema.TABLES WHERE table_schema = DATABASE()")}
        rows = [(t, got[t]) for t in names if t in got]
    else:
        for t in names:
            try:
                rows.append((t, db.scalar(f"SELECT COUNT(*) AS n FROM {t}") or 0))
            except Exception:                    # noqa: BLE001  a table not made yet
                continue
    rows.sort(key=lambda r: -r[1])
    size = None
    try:
        if url.startswith("sqlite"):
            path = url.split("sqlite:///", 1)[-1]
            size = os.path.getsize(path) / 1e6 if os.path.exists(path) else None
        else:
            size = (db.scalar("SELECT SUM(data_length + index_length) AS n FROM information_schema.TABLES "
                              "WHERE table_schema = DATABASE()") or 0) / 1e6
    except Exception:                            # noqa: BLE001
        size = None
    return {"kind": "SQLite (laptop)" if url.startswith("sqlite") else "MySQL (Aiven)", "size_mb": size,
            "tables": rows[:12], "total_rows": sum(r[1] for r in rows)}


def daily(days: int = 30) -> list:
    """[{'day', 'joined', 'logins'}] for the last `days` days, oldest first."""
    start = date.today() - timedelta(days=days - 1)
    joined = {str(r["d"])[:10]: r["n"] for r in db.query(
        "SELECT DATE(created_at) AS d, COUNT(*) AS n FROM pk_users WHERE created_at >= ? GROUP BY DATE(created_at)",
        (start.isoformat(),))}
    logins = {str(r["d"])[:10]: r["n"] for r in db.query(
        "SELECT DATE(last_login_at) AS d, COUNT(*) AS n FROM pk_users WHERE last_login_at >= ? GROUP BY DATE(last_login_at)",
        (start.isoformat(),))}
    out = []
    for i in range(days):
        d = (start + timedelta(days=i)).isoformat()
        out.append({"day": d, "joined": joined.get(d, 0), "logins": logins.get(d, 0)})
    return out
