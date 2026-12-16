# Notes for Kasi (the assistant) — read this first in a new chat

Memory could not be saved from the chat, so these notes keep what Kasi should remember about working with
Suresh garu on PKBS. Paste or attach this file at the start of a new chat. No passwords, keys or emails here.

## How to talk and work
- Call him **సురేష్ గారు** (never just "Suresh"). He calls the assistant **Kasi**.
- Reply in Telugu with English tech words. He often speaks by voice.
- Manual steps: **one step at a time**, wait for "done" before the next.
- Commands always at the **very bottom** of the message.
- Clean, simple code with a header comment in each file.
- Build what he asks (not only document it); add every decision to `docs/REQUIREMENTS.md` (D-numbers) and
  highlights to `docs/STRENGTHS.md`; keep the PDF appendices (DB design, workflows) up to date.
- Never ask him to paste keys, passwords, DATABASE_URL, Stripe values, codes, EIN, bank or ID details in chat.
  Secrets live only in `.env`, Render Environment and GitHub secrets. Check `git status` before every push
  (no `.env`, `pkb_env`, `pkbs_local.db`, `*.mmdb`, `member_pictures/`, `docs/*.wav`).

## The project
- Folder: `C:\kolluru\suresh_vc_workspace\pkbs` (also natle, vensun). GitHub: soasap/pkbs. Hosting: Render;
  database: Aiven MySQL (pkbs / pkbs_test); laptop uses SQLite.
- PKBS = Pellichupulu · Kutumbalu · Bandhutvalu · Sambaralu: matrimonial site for Indian families in the US.
- Roles: member, matchmaker (Admin = పెళ్ళి పెద్ద = Matchmaker, same role), Super Admin.
- Key difference: every family gets an in-person **home visit** before Premium; payment taken after the visit.
- Email: contact@pkbs.com on Zoho (SPF + DKIM verified 11 Dec 2026); site mail via Resend (pkbs.com verified,
  PKBS sending key in `.env`).
- Test logins (test data only): superadmin@example.com, admin001@example.com, member0001@example.com.
- Test data (D87): member0001-0010 = new families ($50 visit fee, not visited; 0001-0005 have fee requests in Needs your approval). member0011-0020 = cleared and free (Premium payment test). member0001's matchmaker is admin013 in the last local load.
- Tests: `python -m pytest -q` (69 on 11 Dec 2026). PDF: `python scripts\build_requirements_pdf.py`.
- Audio guide: `powershell -ExecutionPolicy Bypass -File scripts\make_audio_guide.ps1`.
- **Every build that changes pages (D122, Suresh garu asked: manuals and training videos must always stay current):**
  1. Manuals: `python scripts/make_manuals.py` (Render also rebuilds them on every deploy: `make_manuals.py --build`).
  2. Training videos: run the site on port 5077 with test data -> `node scripts/training/capture.js` ->
     `python3 scripts/training/build_videos.py` -> copy `out/training_*.mp4` to `app/static/video/`.
     Update `scenes.json` captions when a screen's job changes. Voice: build_videos.py writes `narration.json`;
     if the words changed, Suresh garu runs `make_training_voice.ps1` (Windows male voice) and the new
     `voice\*.wav` files are staged back and the videos rebuilt. Voice files are kept out of git.
     D126: preferred voice = Suresh garu's ElevenLabs clone: he runs `python scripts/training/make_voice_elevenlabs.py`,
     I stage `scripts/training/voice/<lang>/*.mp3` and rebuild (English + Telugu; more via narration_<lang>.json).

## Decided on 11 Dec 2026
- Matchmaker pay: monthly commission on their families' Premium + a marriage bonus (amounts open).
- Wedding businesses: monthly listing fee + featured fee now; booking commission later.
- Caste required (Kapu, Reddy, Chowdary, Other + type). "Where you live": Country (US only for now) → State → City.
- Working status before profession. Family: country/state/city (India or US), parents' caste, a row per sibling.

## Decided / done on 12 Dec 2026
- **Remember:** another Super Admin is made only with `sql/make_super_admin.sql` in MySQL Workbench on PKBS Prod,
  never a site button and no Python script (D78). The person joins on the site first.
- Aiven service **pelli** = PKBS (databases `pkbs` live, `pkbs_test` test); service **vensun** = VenSun.
  Workbench connections "PKBS Prod" and "PKBS Test". Tables made with `sql/pkbs_live_setup.sql` and
  `sql/pkbs_test_setup.sql` (28 tables each; live starts with live = 0, Coming Soon).
- Render: project **pelli**, web service `pkbs` (Ohio, Starter $7). Join page is `/account/join`, login `/account/login`.
  Render needs the **pelli** CA certificate as Secret File `ca.pem` (an old one from another project fails the SSL handshake).
- Premium (D79): 3/6/12 months $69/$99/$159, one payment, no auto-renew; founding offer $49/$69/$109 by Stripe
  promotion code; pay buttons only after the home visit. PKBS gets its own Stripe account under the same login.
- Live: https://pkbs.com (Coming Soon until `UPDATE pk_site_switch SET live = TRUE;`). Cron job `pkbs-daily-email`
  at 12:00 UTC (7 AM Eastern). Suresh garu is Super Admin on live.

- D80: Go Premium button + founding offer bar for free members; founding code applied automatically at checkout.

## Still open
- Premium prices; matchmaker % and bonus; business fee amounts; lawyer review of Terms/Privacy;
  finish go-live (Super Admin account, pkbs.com DNS, daily-email cron), Stripe; business bank account; real phone push notifications; AI matching steps 2–3.

## Manuals (D93) - every change
- After any change: update scripts/manual_content.py if needed, then `python scripts/make_manuals.py` (screens: `python scripts/make_manual_screens.py` against the test db first).
- manuals/PKBS_Master_Manual.pdf is git-ignored (Super Admin only). Never put key values in manual_content.py (a test checks).
- Approval chain D91: State Coordinator -> Regional Manager -> Super Admin, 48 h or vacant moves up.

## Test site (D97) - Render setup (user does it)
- New Web Service "pkbs-test" from the same repo/branch, same Build/Start commands, Starter plan.
- Environment: same as pkbs, but DATABASE_URL -> /pkbs_test, SITE_URL -> https://pkbs-test.onrender.com, TEST_SITE=1. No Stripe live keys (test keys fine), no cron job.
- Test logins: superadmin@example.com, regional / state / admin / member accounts, password demo12345.
- Test data: python scripts/load_test_data.py --fresh  (10,000 members; long on Aiven).

## Render Build Command (both pkbs and pkbs-test) - D100
pip install -r requirements.txt && python scripts/get_geoip.py && python scripts/make_manuals.py --build

- D131 rule (Suresh garu): portal pages stay sleek - long lists need a choice first (Region -> State, Kind ...; always an "All" option) and 50 rows a page. Use admin/_pick.html (region_state, pager) and admin._page / _pick_area.

- 15 Dec 2026: if Suresh garu says "pause" / "stop" on a voice call, first ask "నిజంగా ఆపమంటారా?" and stop only after he confirms (household talk can sound like it).
- 15 Dec 2026: English site must never show Telugu (only the తెలుగు button). Check every build with scratchpad te_scan.js.
