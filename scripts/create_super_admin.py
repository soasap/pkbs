"""Makes an existing account the Super Admin.

1. Join on the site with your email first.
2. python scripts/create_super_admin.py you@yourmail.com          (test database)
   python scripts/create_super_admin.py you@yourmail.com --live   (live database; asks for YES)
"""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from dotenv import load_dotenv  # noqa: E402

load_dotenv(Path(__file__).resolve().parent.parent / ".env")
args = [a for a in sys.argv[1:] if not a.startswith("--")]
if not args:
    sys.exit("Usage: python scripts/create_super_admin.py you@yourmail.com [--live]")
if "--live" in sys.argv:
    if input("This changes the LIVE database. Type YES to continue: ") != "YES":
        sys.exit("Stopped.")
    os.environ.pop("DATABASE_URL_TEST", None)
    os.environ["RENDER"] = "1"

from app import create_app, db  # noqa: E402

app = create_app()
with app.app_context():
    email = args[0].strip().lower()
    if not db.query("SELECT id FROM pk_users WHERE email = ?", (email,), one=True):
        sys.exit(f"No account for {email}. Join on the site first.")
    db.execute("UPDATE pk_users SET role = 3, email_verified = 1 WHERE email = ?", (email,))
    db.execute("UPDATE pk_profiles SET status = 'approved', approved_at = ? WHERE user_id = "
               "(SELECT id FROM pk_users WHERE email = ?)", (db.now(), email))
    print(f"{email} is now the Super Admin.")
