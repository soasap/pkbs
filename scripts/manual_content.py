"""Words for the PKBS manuals (D93). scripts/make_manuals.py turns these into PDFs in the manuals folder.

Keep this file up to date with every change:
  - PAGE_NOTES: one plain sentence per page (endpoint) that has no docstring. A test fails if a page is missing.
  - TABLE_NOTES / ENV_NOTES / SERVICES: what each database table, setting and outside service is for.
  - ROLE_GUIDES: the step-by-step work of each role, with the flow diagrams drawn from FLOWS.
Never put a key, password, connection line or real person's details here. Setting NAMES only.
"""

# ---------------------------------------------------------------- pages without a docstring
PAGE_NOTES = {
    "main.home": "Front page for visitors: the PKBS story, how it works, sign-up buttons.",
    "main.dashboard": "My page (members): profile status, the steps to open the profile, counts, Today's 5.",
    "main.how": "How it works: the PKBS process in pictures for families.",
    "main.privacy": "Privacy policy.", "main.terms": "Terms of use and refund policy.",
    "billing.ask_refund": "Settings button: ask for a refund (within 3 business days, or the visit fee before the visit).",
    "main.safety": "Safety tips for families.", "main.healthz": "Health check for Render (returns OK).",
    "auth.join": "Create an account (email, password, who the profile is for).",
    "auth.login": "Sign in.", "auth.logout": "Sign out.", "auth.forgot": "Forgot password: sends a reset link.",
    "auth.reset": "Choose a new password from the emailed link.", "auth.verify": "Email confirmation link.",
    "auth.resend_verify": "Send the confirmation email again.",
    "auth.settings": "Settings: password, email, daily email, parents' login, hide or delete the profile.",
    "profile.edit": "Edit my profile, one step at a time (about, place, education, family, lifestyle, horoscope...).",
    "profile.my_photos": "Add, order and hide my photos.",
    "profile.view": "One profile. Staff also see call buttons, the verification panel, home visit, Pellichupulu, the private customer log.",
    "match.search": "Search families with filters; results as cards.", "match.matches": "Suggested matches with a match score.",
    "match.interests": "Interests sent and received.", "match.send_interest": "Send an interest (button).",
    "match.answer_interest": "Accept or decline an interest.", "match.withdraw_interest": "Take back an interest.",
    "match.inbox": "Messages with connected families.", "match.thread": "One conversation.",
    "match.shortlist": "My shortlist.", "match.toggle_shortlist": "Add to / remove from the shortlist (button).",
    "match.visitors": "Who viewed my profile (Premium).", "match.block": "Block a profile.",
    "match.blocked": "Profiles I blocked.", "match.report": "Report a profile to the team.",
    "match.saved_action": "Run, rename or delete a saved search.",
    "billing.plans": "Plans: home-visit fee (step 1), Premium 3/6/12 months after clearing; Super Admin sets the usual visit fee here.",
    "billing.checkout": "Starts a Premium payment on Stripe.", "billing.success": "Back from Stripe: applies the payment once.",
    "extras.today": "Today's 5 best matches.", "extras.my_video": "Record or upload a 30-second video.",
    "extras.selfie": "Take a live selfie for the photo check.", "extras.selfie_image": "Shows a selfie to staff.",
    "extras.check_selfies": "Staff: compare selfies with photos, mark Same person.",
    "extras.check_videos": "Staff: approve or reject videos.", "extras.decide_selfie": "Staff decision on a selfie.",
    "extras.decide_video": "Staff decision on a video.", "extras.notifications": "My bell: notifications.",
    "extras.install_app": "How to put PKBS on the phone home screen.", "extras.manifest": "Phone app manifest file.",
    "extras.daily_email": "Turn the daily matches email on or off.",
    "family.meetups": "Community meetups: list, RSVP.", "family.rsvp": "RSVP to a meetup.",
    "family.services": "Wedding services marketplace (priests, caterers, halls...).",
    "family.references": "Two family-elder references.", "family.check_reference": "Staff: mark a reference confirmed.",
    "family.share_story": "Share our success story.", "family.agree_story": "The other family agrees to the story.",
    "family.check_stories": "Staff: approve success stories.", "family.mark_visit": "Staff: mark the home visit done.",
    "family.arrange_meeting": "Staff: arrange a Pellichupulu meeting and email both families.",
    "family.meeting_status": "Staff: mark a meeting done or cancelled.", "family.leave_family": "Leave a parents' login.",
    "family.review_vendor": "Review a wedding business.",
    "admin.dashboard": "Overview (Super Admin): numbers, charts of joins and plans, what needs attention.",
    "admin.customers": "Member search: search brides and grooms with many filters; bulk actions; call buttons.",
    "admin.member_list": "Members list: all, My families, My area, or one matchmaker's families.",
    "admin.admins": "Matchmakers management (Super Admin): search staff, change roles, location search permission.",
    "admin.find": "Old search address, sends to Find members.", "admin.team": "Staff by state.",
    "admin.member_action": "One action on one account (suspend, reactivate, make matchmaker...).",
    "admin.profiles": "Profiles waiting for a check: approve or ask for a change.",
    "admin.decide_profile": "Staff decision on a profile.", "admin.photos": "Photos waiting for a check.",
    "admin.decide_photo": "Staff decision on a photo.", "admin.photo": "Shows a photo to staff.",
    "admin.reports": "Reports from families.", "admin.decide_report": "Close a report.",
    "admin.audit": "Audit log: every staff action with time and person.", "admin.resolve_log": "Mark a To-validate item checked.",
    "admin.end_call": "End a call.",
    "admin.approval_detail": "One request for approval: the family, what was asked, every comment by level, and Approve / Decline / Pass up.", "admin.organization": "Organization chart: Super Admin -> Regional Managers -> State Coordinators -> Matchmakers, with calls.",
    "static": "Pictures, styles and scripts of the site.",
}

# ---------------------------------------------------------------- database tables
TABLE_NOTES = {
    "pk_users": "Every account: email, password hash, role (1 member, 2 staff, 3 Super Admin), staff level and area, matchmaker (admin_id), plan, visit fee.",
    "pk_profiles": "The family profile: all details, status (draft/pending/approved/rejected), visited_at, cleared_at, photo check.",
    "pk_photos": "Profile photos (image data in the database) and their check status.",
    "pk_interests": "Interests between two families and the answer.", "pk_messages": "Chat messages.",
    "pk_shortlist": "Shortlisted profiles.", "pk_blocks": "Blocked profiles.", "pk_views": "Who viewed whom.",
    "pk_reports": "Reports about a profile.", "pk_audit": "Audit log of staff actions and payments (stripe_paid rows stop double payments).",
    "pk_login_events": "Each login with city / region / country from GeoLite (Login map).",
    "pk_departed": "Members who left (no names kept), for 'returning member' notes.",
    "pk_calls": "Voice / video calls started by staff.", "pk_member_log": "Private customer log written by staff.",
    "pk_references": "Two family references per member.", "pk_meetings": "Pellichupulu meetings arranged by staff.",
    "pk_vendors": "Wedding businesses.", "pk_vendor_reviews": "Reviews of wedding businesses.",
    "pk_events": "Meetups.", "pk_event_rsvps": "Who is coming to a meetup.", "pk_visit_slots": "Home-visit times opened by matchmakers.",
    "pk_stories": "Success stories.", "pk_settings": "Small site settings kept in the database (for example who approves new staff).", "pk_portal_access": "Which portals each staff member may open (set by the Super Admin in Site Management).", "pk_ledger": "Finance: every money in and out (Stripe payments by themselves, the rest typed in), and whether it is in the bank.", "pk_planners": "Wedding Plan accounts (families planning a wedding, no matchmaking profile).", "pk_wedding_plans": "One wedding plan per planner or member: date, place, guests, budget.", "pk_plan_items": "Checklist of a wedding plan: hall, priest ... need / asked / booked / done.", "pk_vendor_leads": "Quote requests to wedding businesses from the public Wedding services page (for commission).", "pk_wedding_services": "Each wedding's services (hall, decorator ...): through a PKBS vendor or outside, who booked it.", "pk_videos": "30-second profile videos.", "pk_selfies": "Live selfies, deleted after the check.",
    "pk_notifications": "Bell notifications.", "pk_daily_picks": "Today's 5 picks per member per day.",
    "pk_saved_searches": "Saved searches and their email alerts.",
    "pk_checks": "Verification ticks: which document a matchmaker saw, who, when, short note (no documents, no numbers).",
    "pk_requests": "Requests for approval (for now: a family's visit fee), the stage (state/region/super) and the decision.",
    "pk_site_switch": "One row: live (Coming Soon on/off) and the usual home-visit fee.",
}

# ---------------------------------------------------------------- settings (names only, never values)
ENV_NOTES = {
    "ELEVENLABS_API_KEY": ("laptop .env only (never Render)", "ElevenLabs key for the training-video voice (D126). Used only by scripts/training/make_voice_elevenlabs.py."),
    "ELEVENLABS_VOICE_ID": ("laptop .env only (never Render)", "Suresh garu's cloned voice in ElevenLabs (D126)."),
    "SECRET_KEY": ("Render web + cron, laptop .env", "Signs sessions and links. Long random text."),
    "DATABASE_URL": ("Render web + cron, laptop .env", "MySQL connection to the LIVE database pkbs on Aiven (service pelli)."),
    "DATABASE_URL_TEST": ("Laptop .env only - never on Render", "The TEST database pkbs_test. Test data scripts only run here."),
    "DB_SSL_CA": ("Render (/etc/secrets/ca.pem), laptop", "Path of the Aiven CA certificate for the SSL connection."),
    "SITE_URL": ("Render", "https://pkbs.com - used in emails, links and Stripe payments."),
    "SITE_NAME": ("Render", "PKBS."),
    "RESEND_API_KEY": ("Render web + cron", "Sends email through Resend."),
    "MAIL_FROM": ("Render", "From address for emails."), "MAIL_REPLY_TO": ("Render", "Reply-to address."),
    "STRIPE_SECRET_KEY": ("Render web", "Stripe payments."), "STRIPE_WEBHOOK_SECRET": ("Render web", "Checks Stripe's webhook calls."),
    "STRIPE_PRICE_3M": ("Render web", "Stripe Price ID, Premium 3 months."), "STRIPE_PRICE_6M": ("Render web", "Premium 6 months."),
    "STRIPE_PRICE_12M": ("Render web", "Premium 12 months."),
    "GOOGLE_CLIENT_ID": ("Render web", "Sign in with Google (D155): OAuth client ID from Google Cloud. Button hidden until set."),
    "GOOGLE_CLIENT_SECRET": ("Render web", "Sign in with Google: the client secret that goes with GOOGLE_CLIENT_ID."),
    "MAXMIND_ACCOUNT_ID": ("Render web", "MaxMind account for the GeoLite city file (Login map)."),
    "MAXMIND_LICENSE_KEY": ("Render web", "MaxMind licence key."),
    "GEOIP_DB_PATH": ("optional", "Where the GeoLite file is; default data/GeoLite2-City.mmdb."),
    "JITSI_DOMAIN": ("optional", "Video-call server; default meet.jit.si."),
    "FREE_INTERESTS_PER_DAY": ("optional", "Interests a free member can send per day."),
    "EMAIL_REDIRECT_TO": ("Laptop only - never on Render", "Sends every email to one test inbox."),
    "OPENAI_API_KEY": ("laptop, for art scripts only", "Only for making site pictures (scripts/make_photos.py)."),
    "GOOGLE_API_KEY": ("laptop, for art scripts only", "Only for making site pictures."),
    "IMAGE_PROVIDER": ("laptop", "Picture scripts."), "IMAGE_MODEL": ("laptop", "Picture scripts."), "IMAGE_REF_MODEL": ("laptop", "Picture scripts."),
    "TEST_SITE": ("Render test service only", "1 = this is the test copy: yellow TEST SITE banner and the Report a problem button."),
    "REPORT_TO": ("Render test service (optional)", "Where problem reports go; default contact@pkbs.com."),
    "RENDER": ("set by Render", "Tells scripts they run on Render (test-data scripts refuse)."),
    "RENDER_GIT_COMMIT": ("set by Render", "The commit being run; part of the build number - a new build signs everyone out once (D110)."),
    "GITHUB_ACTIONS": ("set by GitHub", "Tests on GitHub."),
}

SERVICES = [
    ("Render (render.com)", "Hosts the site: web service 'pkbs' (Ohio, Starter) and cron job 'pkbs-daily-email' (7 AM ET)."),
    ("Aiven (aiven.io)", "MySQL databases on service 'pelli': pkbs (live) and pkbs_test (test). SSL required."),
    ("Squarespace Domains", "pkbs.com DNS: A record @ -> Render, CNAME www -> Render."),
    ("Stripe (stripe.com)", "Card payments: Premium 3/6/12 months and the home-visit fee. Webhook https://pkbs.com/plans/webhook."),
    ("Resend (resend.com)", "Sends all emails (welcome, verify, matches, receipts)."),
    ("MaxMind GeoLite2", "City / country of each login (downloaded at every Render build by scripts/get_geoip.py)."),
    ("Jitsi Meet (meet.jit.si)", "Voice and video calls between staff and families."),
    ("GitHub (soasap/pkbs)", "The code. Render deploys on every push to main."),
    ("MySQL Workbench", "Runs the SQL files in /sql on the live and test databases."),
    ("Google Fonts", "Site fonts."),
    ("Google Maps (links only)", "Directions button and the map link of a visit check-in. No key, nothing sent to Google by PKBS."),
    ("Render test service (pkbs-test)", "A second copy of the site on the TEST database pkbs_test with TEST_SITE=1, for testers."),
]

# ---------------------------------------------------------------- flow diagrams (boxes joined by arrows)
FLOWS = {
    "family": ["Join and fill the profile", "Pay home-visit fee (refundable before the visit)", "Book a visit time",
               "Matchmaker visits, sees documents", "All ticks done: profile opens", "Search, interests, chat",
               "Premium (optional)", "Pellichupulu", "Wedding!"],
    "visit": ["Family pays the fee (or fee $0)", "Family books a slot; both get a reminder the day before",
              "At the door press Arrived (location saved once)", "Meet the parents",
              "Look at originals: ID, birth, visa, job, education", "Tick each one, note without numbers",
              "Press Done when you leave", "Mark home visit done", "Family is cleared automatically"],
    "approval": ["Matchmaker asks (amount + reason)", "State Coordinator decides", "48 h or vacant: Regional Manager",
                 "48 h or vacant: Super Admin", "Decision: bell note + customer log"],
    "daily_pedda": ["Open My work", "Answer new families", "Call / video-call waiting families", "Do booked visits",
                    "Tick checks", "Arrange Pellichupulu", "Write the customer log"],
    "daily_coord": ["Open Needs approval", "Decide fee requests", "Open My area", "Find families waiting too long",
                    "Help or cover a Matchmaker", "Second look at difficult cases"],
    "daily_region": ["Needs approval (passed up)", "Org chart: each state", "Talk to coordinators", "Cover vacant states",
                     "Suggest new staff to Super Admin"],
    "daily_super": ["Needs approval (green button)", "To validate", "Overview numbers", "Org chart: fill posts",
                    "Prices & fees", "Audit log and Login map"],
}

# ---------------------------------------------------------------- role guides (process only)
COMMON_STAFF_RULES = [
    "Documents are seen, never kept (D43): no photos, no copies, no document numbers. Only the tick is saved.",
    "Talk only to families you look after. Every action is in the audit log.",
    "Staff sessions end after 30 idle minutes; sign in again.",
    "A higher level can always do the work of any level below it in their area.",
]

ROLE_GUIDES = {
    "pedda": {
        "title": "Matchmaker (Matchmaker) Manual",
        "who": "You look after the families assigned to you. You are their first and closest contact at PKBS.",
        "reports": "Your State Coordinator (or the Regional Manager / Super Admin while that post is vacant).",
        "flows": [("Your day", "daily_pedda"), ("A home visit, step by step", "visit"), ("When you need a different fee", "approval")],
        "sections": [
            ("Where things are", [
                "Left menu, Today: My work - families waiting for you.",
                "People: My members - everyone assigned to you. Find members - search.",
                "Family: Visit calendar - open visit times (families book them).",
                "Talk: Calls and My bell."]),
            ("Visit check-in (on your phone)", [
                "Open the family's profile on your phone. At the door press 'Arrived': the time and your location are saved once (allow location when the phone asks).",
                "When you leave press 'Done': the visit length is saved. 'Directions' opens Google Maps to the family's city.",
                "The family and you get an email reminder the day before a booked visit."]),
            ("Calling a family", [
                "Open the family's profile: 'Call (from you, their Matchmaker)' box - Voice call or Video call.",
                "The call opens in a new tab; the family sees a 'Join call' bar on PKBS.",
                "Call within one day of a new family joining, and the day before every visit."]),
            ("Verification panel (on the profile)", [
                "Photo ID, Date of birth, Visa / immigration status, Job and employer, Education are needed. Income is optional.",
                "Marital status papers only when the profile says divorced or widowed.",
                "Press 'We saw it' for each; write a short note without any number. Undo if you made a mistake.",
                "When the visit is marked done and every needed tick is there, the family is cleared automatically."]),
            ("Home-visit fee", [
                "The usual fee is set by the Super Admin. A family can pay on Stripe, or you press 'Mark paid in person' for cash / Zelle.",
                "For a different amount (for example $0 for a referral) type the amount and the reason and press 'Ask for approval' - it goes to your State Coordinator first.",
                "Refunds (D153): the family gets the full fee back within 3 business days of paying, or any time before the visit. After the visit it is not refunded. Tell the family before they pay."]),
            ("Young members and no ghosting (D135-D146)", [
                "No ghosting: when one of your families leaves an interest unanswered for 7 days, your bell says so. Call them kindly and help them answer Yes or No thanks.",
                "Engaged: when a couple presses 'We are engaged', your bell tells you. Call both families to congratulate them and offer the Wedding Plan and vendors.",
                "Meetups: plan meetups with a kind (cricket, hike, coffee, volunteering, festival, games, family). Only checked members can join, which keeps them safe.",
                "Families who run the profile for their son or daughter must tick 'said yes' before accepting. Remind parents that the final yes is the young person's."]),
            ("Who to contact", [
                "Questions about a family or a fee: your State Coordinator.",
                "Something serious (false details, money requests, safety): write 'Ask Super Admin to validate' in the customer log."]),
        ]},
    "state": {
        "title": "State Coordinator Manual",
        "who": "You look after every family and every Matchmaker in one state.",
        "reports": "Your Regional Manager (or the Super Admin while that post is vacant).",
        "flows": [("Your day", "daily_coord"), ("How requests move", "approval"), ("The family journey", "family")],
        "sections": [
            ("Where things are", [
                "Today: Needs approval - fee requests from your state (green button in the header shows how many).",
                "Organization: Org chart - your state, its Matchmakers and their families, with call buttons.",
                "The table under the chart lists each Matchmaker: city, joined, phone and number of families.",
                "People: My area - every family in your state."]),
            ("Deciding a request", [
                "Read the Matchmaker's note and the latest customer log; open the profile if needed.",
                "Type the amount and press 'Yes, approve', or Decline, or 'Pass up' to the Regional Manager.",
                "If you do nothing for 48 hours the request moves up by itself."]),
            ("Covering for a Matchmaker", [
                "You can call, tick checks and mark visits for any family in your state.",
                "Write in the customer log what you did so the Matchmaker knows."]),
            ("Growing the state", ["Organise meetups; find and suggest new Matchmakers to your Regional Manager."]),
        ]},
    "region": {
        "title": "Regional Manager Manual",
        "who": "You look after one of the four regions: Northeast, Midwest, South or West - every state, coordinator, Matchmaker and family in it.",
        "reports": "The Super Admin.",
        "flows": [("Your week", "daily_region"), ("How requests move", "approval")],
        "sections": [
            ("Where things are", [
                "Organization: Org chart - your region; click a state to see its coordinator and Matchmakers.",
                "Under the boxes a table lists every state: coordinator (or Vacant), in post since, phone, Matchmakers, families.",
                "Lists: Regional Managers, State Coordinators, Matchmakers with phone, families and call buttons.",
                "Today: Needs approval - requests passed up to you; you can also decide ones still waiting for a coordinator."]),
            ("Every week", [
                "Look at each state: families waiting for a visit, requests waiting, complaints.",
                "Call each State Coordinator; cover any state whose coordinator post is vacant.",
                "Suggest new State Coordinators and Matchmakers to the Super Admin."]),
        ]},
    "super": {
        "title": "Super Admin Manual",
        "who": "You are above everyone. You can do the work of any role, decide any request, and fill every post.",
        "reports": "-",
        "flows": [("Your day", "daily_super"), ("How requests move", "approval"), ("The family journey", "family")],
        "sections": [
            ("Every day", [
                "Press the green 'Your approval' button: only requests that reached you are counted, but the page lets you decide any.",
                "To validate: customers a matchmaker asked you to check again.",
                "Overview: numbers and charts; Login map: where people join and sign in from."]),
            ("Filling posts", [
                "Organization > Org chart shows Vacant posts.",
                "Under the chart a table gives each region / state / Matchmaker: name or Vacant, in post since (or joined), phone, people under them and families. 'Open' (under View State Coordinators / View Admins / View Families) goes one level down.",
                "Open the person's profile > Staff role > choose State Coordinator or Regional Manager and the state or region > Save.",
                "One person per post. To move someone, change the old holder first."]),
            ("Money", [
                "Plans page: the usual home-visit fee (0 = free). A family's own fee comes from approved requests.",
                "Premium is sold only after a family is cleared. Founding prices come from Stripe promotion codes.",
                "Give Premium by hand on a profile when paid outside the site."]),
            ("Making a Super Admin", ["Only with sql/make_super_admin.sql in MySQL Workbench - never a site button (D78)."]),
            ("The test site", [
                "A second copy of PKBS on the test database (pkbs_test) for testers, with the yellow TEST SITE banner.",
                "Give testers test logins (superadmin@example.com, regional / state / admin / member accounts; password demo12345).",
                "Their 'Report a problem' button emails contact@pkbs.com with their name, role, area, sign-in time, page, browser and last pages."]),
            ("The Master Manual", ["Has every technical detail. Keep it in your manuals folder only; it is not on GitHub or the site."]),
        ]},
    "family": {
        "title": "Family User Guide",
        "who": "For brides, grooms and their parents using PKBS.",
        "reports": "Your Matchmaker (matchmaker) is your contact person.",
        "flows": [("Your journey on PKBS", "family")],
        "sections": [
            ("Getting started", [
                "Join with your email, confirm it, then fill your profile step by step (My page > Edit my profile).",
                "Family step: each parent's country of origin and heritage (optional). If they differ, the profile shows 'Mixed heritage'.",
                "Partner preferences: say whether mixed heritage is fine for you.",
                "Add clear recent photos. Parents' photos are optional and show only after both families accept an interest.",
                "Press 'Send my profile for checking'."]),
            ("Home visit", [
                "Pay the home-visit fee on the Plans page (some families have no fee). Changed your mind? Settings > Ask for a refund: full refund within 3 business days of paying, or any time before the visit.",
                "Choose a visit time. Your Matchmaker visits your family and looks at original documents: photo ID, date of birth, visa, job, education.",
                "Nothing is photographed, copied or kept. After the visit your profile opens to other families."]),
            ("Finding a match", [
                "Today's 5, Matches and Search. Send interests; when both accept you can chat.",
                "Premium (3, 6 or 12 months) gives unlimited interests, contact details and who viewed you."]),
            ("Made for young members (D135-D146)", [
                "Who runs the profile: at sign-up choose 'I run it, my family supports' or 'My parents run it with me'. Either way the final yes belongs to the bride or groom; when parents run it, Accept asks them to tick 'Our son / daughter said yes'.",
                "Parents' login (Settings): parents look at profiles and press 'Suggest to my son or daughter'. The suggestion shows first on the Shortlist, marked 'Suggested by your family'.",
                "Real people only: every member is checked by a person at PKBS (home visit, or a live selfie matched with the photos). Look for the green 'Real person' tick.",
                "No ghosting: answer every interest with Accept or No thanks within 7 days. Need longer? Press 'Need more time' once for 7 more days. Your profile shows how many you answered on time.",
                "My prompts: answer up to 3 fun questions ('My perfect Sunday...'). They show on your profile and help start a conversation. No phone numbers, emails or links.",
                "Video first: add a 30-second video (Video profile). Cards show 'Video intro' and your profile shows the video above the photos.",
                "Lifestyle: tell us if you would move city, want children, where you want to live after marriage, and about pets. Matches use these answers.",
                "Privacy (Settings): hide your profile from people at your own company; browse quietly so you do not show in 'Who viewed me'.",
                "Talk before yes: once connected, open 'Talk before yes' for 8 topics (money, in-laws, roles, careers, children, faith, health, dreams). Tick each one you have talked about; both ticks turn it green.",
                "Engaged? Press 'We are engaged' at the end of Talk before yes. Both Matchmakers are told, and your free Wedding Plan and story page are ready.",
                "Meetups: cricket, hikes, coffee meets, volunteering, festivals and games nights in your state. Choose a kind at the top of the Meetups page.",
                "Invite a family (left menu, Premium): share your link by WhatsApp. When that family finishes its home visit and checks, you get one month of Premium free - for every family you bring."]),
            ("Safety", [
                "Never send money to anyone. Report anything strange with the Report button.",
                "Your Matchmaker can call you on PKBS - you will see a 'Join call' bar."]),
            ("Help", ["Contact your Matchmaker through the call bar or reply to any PKBS email."]),
        ]},
}

SCREEN_CAPTIONS = {
    "org_chart": "Organization chart (Super Admin view)", "org_state": "One state: coordinator and Matchmakers",
    "approvals": "Your approval", "verify": "Verification panel on a family's profile",
    "steps": "A new family's steps on My page", "plans": "Plans: home-visit fee and Premium",
    "overview": "Overview with charts", "login_map": "Login map: where people sign in from (map and pie charts)",
    "team_structure": "All states table", "my_work": "A Matchmaker's My work page",
}
SCREENS_FOR = {
    "master": list(SCREEN_CAPTIONS), "super": ["overview", "approvals", "org_chart", "login_map", "plans"],
    "region": ["org_chart", "org_state", "approvals"], "state": ["org_state", "approvals", "verify"],
    "pedda": ["my_work", "verify"], "family": ["steps", "plans"],
}
