# PKBS

A safe matrimonial site for Indian families in the United States (more countries later).
Built the same way as Natle: Flask, Aiven MySQL, Render, GitHub.

**How it works, with pictures:** see [docs/FLOW.md](docs/FLOW.md) and the four PNG diagrams in `docs/`.

## What is inside

| Folder / file | What it does |
|---|---|
| `app/__init__.py` | Starts the app, settings, error pages |
| `app/db.py` | Database access and the full table design (tables, links, rules, indexes) |
| `app/services/security.py` | Login sessions, roles, form protection, rate limits, safety headers |
| `app/services/members.py` | Who can see whom, search, mutual matches, profile completeness |
| `app/services/forms.py` | The 8 profile steps: one line per field |
| `app/services/photos.py` | Photo checks, resizing, removing hidden location data |
| `app/services/choices.py` | All dropdown lists (languages, religions, states ...) |
| `app/services/mailer.py` | Emails through Resend |
| `app/blueprints/*.py` | Pages: main, auth (accounts), profile, match, admin, billing |
| `app/templates/` | The HTML pages and emails |
| `app/static/css/pkbs.css` | All styles; the colours are at the top |
| `scripts/` | Create tables, make the Super Admin, add demo members |
| `tests/` | 31 checks, run on a throwaway database |

## Run on the laptop

```
python -m venv pkb_env
pkb_env\Scripts\activate
pip install -r requirements.txt
python -m pytest -q
python scripts/load_test_data.py        (test data: 1 Super Admin, 50 Admins (one per state), 1000 members of many origins; password demo12345)
python scripts/remove_test_data.py      (removes all that test data again; asks you to type YES)
python wsgi.py                     (open http://127.0.0.1:5000)
```
Without a `.env`, the laptop uses a local file database (`pkbs_local.db`), so you can try everything first.

## Roles

1 Member · 2 Admin (checks profiles, photos, reports) · 3 Super Admin (also makes Admins, sees the audit log).

## Render

- Build: `pip install -r requirements.txt` · Start: `gunicorn wsgi:app` · Health check: `/healthz`
- Environment: the names in `.env.example`; Secret File `ca.pem` with `DB_SSL_CA=/etc/secrets/ca.pem`

## Coming Soon switch
A new database starts with the site **OFF**: visitors see only the Coming Soon page
(`app/templates/pages/coming_soon.html`). Signed-in admins still see the full site to test it.
The switch is one table with one row and one column: `pk_site_switch.live` (TRUE / FALSE).
In MySQL Workbench on the live database:

    UPDATE pk_site_switch SET live = TRUE;      -- site goes live
    UPDATE pk_site_switch SET live = FALSE;     -- back to Coming Soon

(The script `python scripts/site_switch.py on --live` does the same.)

The site notices within 30 seconds. No deploy needed.
