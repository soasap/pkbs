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
- Tests: `python -m pytest -q` (69 on 11 Dec 2026). PDF: `python scripts\build_requirements_pdf.py`.
- Audio guide: `powershell -ExecutionPolicy Bypass -File scripts\make_audio_guide.ps1`.

## Decided on 11 Dec 2026
- Matchmaker pay: monthly commission on their families' Premium + a marriage bonus (amounts open).
- Wedding businesses: monthly listing fee + featured fee now; booking commission later.
- Caste required (Kapu, Reddy, Chowdary, Other + type). "Where you live": Country (US only for now) → State → City.
- Working status before profession. Family: country/state/city (India or US), parents' caste, a row per sibling.

## Still open
- Premium prices; matchmaker % and bonus; business fee amounts; lawyer review of Terms/Privacy;
  Aiven + Render + Stripe go-live; business bank account; real phone push notifications; AI matching steps 2–3.
