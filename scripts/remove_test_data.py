"""Removes the made-up test people that scripts/load_test_data.py added.

    python scripts/remove_test_data.py          asks you to type YES first
    python scripts/remove_test_data.py --yes    no question (for quick laptop resets)

What it removes: every account whose email ends in @example.com (Super Admin, 200 Admins, 2000 members),
and with them, automatically, their profiles, photos, interests, messages, lists and login places.
It also clears the test "members who left" history rows and the audit / report rows left with no people.
Real accounts (any other email) are never touched.

Safety: it refuses to run on Render, and refuses any MySQL database that is not DATABASE_URL_TEST.
"""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from dotenv import load_dotenv  # noqa: E402

load_dotenv(Path(__file__).resolve().parent.parent / ".env")
if os.getenv("RENDER"):
    sys.exit("Refusing to remove data on the live server.")

from app import create_app, db  # noqa: E402
from app.blueprints.auth import email_hash  # noqa: E402

TEST_EMAILS = (["superadmin@example.com"]
               + [f"admin{i:03d}@example.com" for i in range(1, 201)]
               + [f"member{i:04d}@example.com" for i in range(1, 2001)])

app = create_app()
with app.app_context():
    url = app.config["DB_URL"]
    if not url.startswith("sqlite") and url != os.getenv("DATABASE_URL_TEST"):
        sys.exit("Refusing: this is not the TEST database. Put DATABASE_URL_TEST in .env first.")
    if url.startswith("sqlite"):
        db.create_schema()
    elif "test" not in (db.scalar("SELECT DATABASE() AS n") or "").lower():
        sys.exit("Refusing: DATABASE_URL_TEST does not point to a test database (its name must contain 'test').")

    count = db.scalar("SELECT COUNT(*) AS n FROM pk_users WHERE email LIKE ?", ("%@example.com",))
    print(f"Test accounts found: {count}")
    if "--yes" not in sys.argv and input("Type YES to remove all test data: ").strip() != "YES":
        sys.exit("Nothing removed.")

    db.execute("DELETE FROM pk_ledger WHERE ref LIKE ?", ("test-%",))                      # D114 test money
    db.execute("DELETE FROM pk_vendor_leads WHERE email LIKE ?", ("%@example.com",))        # D111 test leads
    db.execute("DELETE FROM pk_planners WHERE email LIKE ?", ("%@example.com",))            # D112 (plans go with them)
    db.execute("DELETE FROM pk_stories WHERE a_id IN (SELECT id FROM pk_users WHERE email LIKE ?)", ("%@example.com",))
    db.execute("DELETE FROM pk_vendors WHERE note = 'test data'")             # D109 test vendors
    db.execute("DELETE FROM pk_users WHERE email LIKE ?", ("%@example.com",))   # links clean up by CASCADE
    hashes = [email_hash(e) for e in TEST_EMAILS]
    for i in range(0, len(hashes), 500):
        part = hashes[i:i + 500]
        db.execute(f"DELETE FROM pk_departed WHERE email_hash IN ({','.join('?' * len(part))})", tuple(part))
    db.execute("DELETE FROM pk_departed WHERE note = ?", ("test data",))   # leavers made by load_test_data
    db.execute("DELETE FROM pk_audit WHERE actor_id IS NULL AND target_id IS NULL")
    db.execute("DELETE FROM pk_reports WHERE reporter_id IS NULL AND target_id IS NULL")
    print(f"Removed {count} test accounts and everything linked to them. Real accounts were not touched.")
