"""Creates the PKBS tables (safe to run again: it only adds what is missing).

python scripts/init_db.py           -> the TEST database (DATABASE_URL_TEST in .env)
python scripts/init_db.py --live    -> the LIVE database; asks you to type YES first
"""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from dotenv import load_dotenv  # noqa: E402

load_dotenv(Path(__file__).resolve().parent.parent / ".env")
if "--live" in sys.argv:
    if input("This changes the LIVE database. Type YES to continue: ") != "YES":
        sys.exit("Stopped.")
    os.environ.pop("DATABASE_URL_TEST", None)
    os.environ["RENDER"] = "1"          # makes the app use DATABASE_URL

from app import create_app, db  # noqa: E402

app = create_app()
with app.app_context():
    db.create_schema()
    print("New databases start with the site OFF (Coming Soon). Open it: UPDATE pk_site_switch SET live = TRUE;")
    print("Tables ready in:", app.config["DB_URL"].rsplit("/", 1)[-1].split("?")[0])
