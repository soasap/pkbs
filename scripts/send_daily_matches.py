"""Morning job: Today's 5 (D63) for every approved member, new profiles for Premium members' saved searches (D73),
the day-before reminders for booked home visits (D95), and the no-ghosting reminders (D137: day 5 to the member,
after day 7 to their matchmaker).

    python scripts/send_daily_matches.py            every approved member
    python scripts/send_daily_matches.py --dry      count only, nothing saved or sent

Run it once each morning (a Render Cron Job at 7 AM Eastern). Members who turned the email off still get
the picks on their page and on the bell, just no email. Running it twice on one day sends nothing new
twice, because each member's picks are made only once a day.
"""
import os
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from dotenv import load_dotenv  # noqa: E402

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

from app import create_app, db  # noqa: E402

app = create_app()
dry = "--dry" in sys.argv
with app.app_context(), app.test_request_context(base_url=app.config["SITE_URL"]):
    from app.blueprints.extras import send_daily
    from app.blueprints.match import send_saved_search_news
    from app.services.security import is_premium

    people = db.query("SELECT u.id, u.email, u.role, u.daily_email, u.plan, u.plan_until FROM pk_users u JOIN pk_profiles p ON p.user_id = u.id "
                      "WHERE u.role = 1 AND u.is_active = 1 AND p.status = 'approved' AND p.hidden = 0")
    done = db.query("SELECT DISTINCT user_id FROM pk_daily_picks WHERE day = ?", (date.today(),))
    done = {r["user_id"] for r in done}
    todo = [u for u in people if u["id"] not in done]
    print(f"Approved members: {len(people)}; already picked today: {len(done & {u['id'] for u in people})}; to do: {len(todo)}")
    if dry:
        sys.exit(0)
    sent = 0
    for u in todo:
        if send_daily(u):
            sent += 1
    saved = sum(send_saved_search_news(u) for u in people if is_premium(u))
    from app.blueprints.family import send_visit_reminders
    print(f"Home-visit reminders sent: {send_visit_reminders()}")
    from app.services.youth import nudge_overdue
    print(f"No-ghosting nudges (D137): {nudge_overdue()}")
    print(f"Saved searches with new profiles: {saved}")
    print(f"Done. {sent} members got today's matches{'' if os.getenv('RESEND_API_KEY') else ' (emails printed, no RESEND_API_KEY)'}.")
