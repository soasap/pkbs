"""Turns the PKBS site ON (full site) or OFF (Coming Soon page). The switch lives in the database.

    python scripts/site_switch.py              shows the switch (test database)
    python scripts/site_switch.py on           test database on the laptop
    python scripts/site_switch.py on --live    live database (asks you to type YES)
    python scripts/site_switch.py off --live   back to Coming Soon

Same as typing in MySQL Workbench:  UPDATE pk_site_switch SET live = TRUE;   (or FALSE)
The live site notices within 30 seconds; no deploy needed.
"""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from dotenv import load_dotenv  # noqa: E402

load_dotenv(Path(__file__).resolve().parent.parent / ".env")
args = [a.lower() for a in sys.argv[1:] if not a.startswith("--")]
if args and args[0] not in ("on", "off"):
    sys.exit("Usage: python scripts/site_switch.py [on|off] [--live]")
if "--live" in sys.argv:
    if input("This changes the LIVE site. Type YES to continue: ") != "YES":
        sys.exit("Stopped.")
    os.environ.pop("DATABASE_URL_TEST", None)
    os.environ["RENDER"] = "1"

from app import create_app, db  # noqa: E402
from app.services import site_switch  # noqa: E402

app = create_app()
with app.app_context():
    if args:
        site_switch.set_live(args[0] == "on")
    live = db.scalar("SELECT live FROM pk_site_switch WHERE id = 1")
    print("live = TRUE: full site is open." if live else "live = FALSE: Coming Soon page.")
