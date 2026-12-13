"""Takes the screenshots used in the manuals (D93) from the laptop TEST database, into manuals/screens/.

    python scripts/load_test_data.py --fresh      (once, if the test database is empty)
    python scripts/make_manual_screens.py
    python scripts/make_manuals.py

Uses DATABASE_URL_TEST (never the live database). Needs Playwright with Chromium.
"""
import os
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
OUT = ROOT / "manuals" / "screens"
PORT = 5123

# who signs in -> list of (screen name, address, css selector to crop or None)
PLAN = [
    ("superadmin@example.com", [("overview", "/admin/", None), ("approvals", "/admin/approvals", None),
                                ("org_chart", "/admin/organization", ".org-chart"), ("login_map", "/admin/where", None),
                                ("team_structure", "/admin/team-structure", None), ("plans", "/plans/", None)]),
    ("TEXAS_COORDINATOR", [("org_state", "/admin/organization", None)]),
    ("MEMBER0001_PEDDA", [("my_work", "/admin/my-work", None), ("verify", "/profile/MEMBER0001#checks", None)]),
    ("member0001@example.com", [("steps", "/dashboard", "#steps")]),
]


def main():
    if os.getenv("RENDER"):
        sys.exit("Not on Render.")
    test_url = os.getenv("DATABASE_URL_TEST")
    if test_url:
        os.environ["DATABASE_URL"] = test_url            # screenshots only ever read the test database
    from app import create_app, db
    app = create_app({"SECRET_KEY": "screens"})
    with app.app_context():
        m1 = db.scalar("SELECT id FROM pk_users WHERE email = 'member0001@example.com'")
        pedda = db.scalar("SELECT a.email FROM pk_users u JOIN pk_users a ON a.id = u.admin_id WHERE u.id = ?", (m1,))
        coord = db.scalar("SELECT email FROM pk_users WHERE staff_level = 'state' AND staff_area = 'Texas'")
    if not m1:
        sys.exit("No test data: run python scripts/load_test_data.py --fresh first.")
    threading.Thread(target=lambda: app.run(port=PORT), daemon=True).start()
    time.sleep(1.5)
    from playwright.sync_api import sync_playwright
    OUT.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        b = p.chromium.launch()
        for who, shots in PLAN:
            who = {"TEXAS_COORDINATOR": coord, "MEMBER0001_PEDDA": pedda}.get(who, who)
            if not who:
                continue
            pg = b.new_page(viewport={"width": 1280, "height": 860})
            pg.goto(f"http://127.0.0.1:{PORT}/account/login")
            pg.fill("input[name=email]", who)
            pg.fill("input[name=password]", "demo12345")
            pg.click("main button.btn")
            pg.wait_for_timeout(600)
            for name, url, sel in shots:
                pg.goto(f"http://127.0.0.1:{PORT}" + url.replace("MEMBER0001", str(m1)))
                pg.wait_for_timeout(700)
                target = pg.locator(sel).first if sel and pg.locator(sel).count() else None
                (target or pg).screenshot(path=str(OUT / f"{name}.png"), **({} if target else {"full_page": False}))
                print("saved", name)
            pg.close()
        b.close()


if __name__ == "__main__":
    main()
