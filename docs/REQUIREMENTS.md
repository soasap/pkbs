# PKBS Requirements

**Pellichupulu · Kutumbalu · Bandhutvalu · Sambaralu**
*Manasulu kalise vela: where families, relationships and celebrations come together*

| | |
|---|---|
| Document | PKBS requirements, workflows and decisions (the one place we keep everything) |
| Version | 2.3 · 10 December 2026 |
| Owner | Suresh Kolluru |
| Source file | `docs/REQUIREMENTS.md` (edit this) → `docs/PKBS_Requirements.pdf` (built from it) |

---

## 1. What PKBS is

PKBS is a matrimonial site for Indian families. It starts in the **United States** for **all Indians**
(every language, religion and community), and other countries come later. It works like the top
Indian matrimonial sites, aiming to be better on three points: **trust** (every profile checked by a person),
**privacy** (phone and photos stay hidden until the member chooses) and **family** (parents and
relatives can run a profile).

The name comes from the four parts of the theme picture:

| Word | Meaning | Colour | On the site |
|---|---|---|---|
| Pellichupulu | Meeting for marriage | Maroon `#7d1f2c` | Matches, search, profiles |
| Kutumbalu | Families | Green `#2f5a2a` | Profiles made by parents and relatives; family details |
| Bandhutvalu | Relationships | Deep teal `#173f3f` | Interests, connections, chat |
| Sambaralu | Celebrations | Orange-red `#b8441f` | The happy ending: families meet |

### 1.1 Our strengths (what makes PKBS special)
The big matrimonial sites check people online. PKBS meets them. These are our strengths, the things we
tell families, and the promises the site is built to keep. (Kept in `docs/STRENGTHS.md`; also section 1.1 of the
requirements. Update both when a strength is added.)

#### 1. Met in person, at home
- **A matchmaker (పెళ్ళి పెద్ద) visits every family before Premium opens.** They go to the address on the profile,
  meet the person **and the parents**, and take the profile photos right there.
- **Every detail is checked face to face:** community and caste, job and employer, education, family, address.
- **Always in person.** No video visits. This in-person touch is our strength.
- **The visit is included in Premium.** No extra fee.
- **Families book the visit themselves** from their matchmaker's calendar of open times; both sides get an email.
- **ID documents are looked at, never copied or stored.** The matchmaker writes "license seen, name and age match"
  without the number, so no stolen data can ever hurt a family.

#### 2. One matchmaker for every family, from their own area
- Each member has **one పెళ్ళి పెద్ద** from the same city (else the same state), who knows the community.
- If a matchmaker leaves, their families move to another matchmaker in the area automatically.
- Admin, పెళ్ళి పెద్ద and Matchmaker are three names for the same caring person.

#### 3. Everything written down, nothing hidden from us
- **Private customer log:** every visit, call, note and concern is written on the family's record, and every matchmaker
  who opens the family later reads the whole story. The family never sees it.
- **Entries cannot be edited**, so the record stays honest.
- **Second check by the Super Admin:** a matchmaker who is unsure asks "please validate", and it goes straight to the
  Super Admin's queue.
- **Audit log:** every admin action is recorded.

#### 4. Matchmakers who are accountable
- **Each matchmaker has their own page (My work):** customers by stage in a colour chart (not started, waiting,
  live, hidden, deactivated), what they did month by month (approvals, photos, home visits, calls), and what is
  waiting. Every number opens the list behind it.
- **The Super Admin sees all matchmakers together**, by date range, with the most active matchmakers listed,
  and can open any one matchmaker's page.

#### 5. Safe talking, no numbers given away
- **Matchmakers call families from the site** (voice or video) without anyone's phone number being shown.
- Phone, email and full name open **only after both sides accept** and one has Premium.
- Phone numbers, emails and links are blocked in every text box on the profile.
- Block and report in one click; reports go to the matchmakers.
- **Emails come from PKBS (contact@pkbs.com)**, never from a matchmaker's own address: a matchmaker presses
  "Send email" on a profile, or ticks several people and emails them at once. Every email is saved in the customer log.

#### 6. Privacy that families can trust
- A member can hide their profile at any time; matchmakers still look after them.
- A member who leaves is fully removed. Only an anonymous history line is kept (no name, photos or messages;
  email only as a one-way code).
- Someone we deactivated cannot join again with the same email; someone who comes back is welcomed and recognised.
- Where people log in from is shown on a map to the Super Admin for safety (only city and state; the address of the
  computer is kept only as a code).

#### 7. Made for Indian families in the US
- Parents, brothers and sisters can create and run a profile for a son, daughter or sibling.
- Every field families expect from the big sites: gothram, sub-caste, star, rasi, manglik, native place,
  family status, brothers and sisters married, and more. We leave out what hurts (no skin colour).
- Telugu culture in the look and the words, open to every Indian language, religion and community.

#### 8. Smart matches with reasons
- Every match shows a **% match** and why: same language, same place, same diet, shared hobbies, visited at home.
- The best matches come first, and the list learns from the families each member likes.

#### 9. Fair prices
- Free to join, build a profile, see matches and send interests.
- Premium for 3, 6 or 12 months at about half the price of the big sites (proposal: $49, $79, $129),
  **with the home visit included**.

#### 10. Only at PKBS (built)
1. **"Visited at home" seal:** a gold seal on the profile saying which పెళ్ళి పెద్ద visited the family and when; a badge on every card.
2. **Parents' login:** with the member's permission, mother and father sign in with their own password to look and shortlist.
3. **Pellichupulu arranged by us:** the matchmaker fixes the first meeting (day, time, place) and emails both families.
4. **References:** two elders who know the family; the matchmaker calls them and confirms. Others see "references confirmed".
5. **Gentle photo privacy:** photos stay softly blurred until an interest is accepted, a comfort for girls' families.
6. **After the wedding:** a marketplace of priests, caterers, halls, decorators and more across the US; businesses our
   matchmakers visited carry a gold **✓ Verified by PKBS** seal, and families leave star reviews.
7. **Success stories, with both partners' permission:** first names only, checked by a matchmaker before they go up.
8. **Meetups by state:** family gatherings at festival times, planned by our matchmakers; families say how many are coming.

#### 11. The best of the world's sites, done our way (built)
The five features the top matrimonial sites in the world are known for, now in PKBS, each with a family touch:
1. **Video profile:** a 30-second hello in your own words. A matchmaker checks it before anyone sees it, and it
   follows the same privacy choice as the photos.
2. **Selfie photo check:** a live selfie from the phone camera; the matchmaker compares it with the photos and gives a
   green **✔ Photo verified** tick. The selfie is deleted right after the check. With the home visit, this keeps
   fake profiles out twice over.
3. **Kundli match (36 gunas):** from the two stars and rasis, all 8 kootas (Varna, Vashya, Tara, Yoni, Graha Maitri,
   Gana, Bhakoot, Nadi) on the profile, with plain words for each. Shown as a guide: we still ask families to see
   their own priest.
4. **PKBS on the phone + the bell:** install PKBS on the home screen like an app (iPhone and Android, no app store);
   a 🔔 bell on every page for new interests, acceptances, messages and today's matches, plus emails.
5. **Today's 5:** five fresh, hand-picked matches every morning on My page and by email, best match first, nobody
   repeated within two weeks. Members can stop the email any time.

#### 12. Everything in one place for the Super Admin
- One grouped menu reaches every feature: People, Checks (profiles, photos, videos, selfies, reports, stories,
  businesses), Family (visit calendar, meetups, wedding services, success stories), Talk (calls, bell, login map),
  Super Admin (to validate, left members, audit log) and the member side (today's 5, video, selfie, phone app, plans,
  terms, privacy). Later we decide which of these each matchmaker gets.

#### 13. Telugu, Premium and Spotlight (built)
- **తెలుగు / English:** one button in the header turns the whole member side into Telugu: menus, profile form,
  search, messages, settings and every help page. Matchmaker and Super Admin pages stay English.
- **Saved searches (Premium):** keep up to 5 searches, run them with a click, and get an email when someone new fits.
- **Who viewed my profile:** Premium members see the names; free members see how many.
- **Premium given in person:** after a family pays (Zelle, cash, check...), the Super Admin turns on Premium for 3, 6
  or 12 months from the profile; it is written in the customer log.
- **🚀 Spotlight:** a paid profile boost; the profile shows first in matches and search for 7, 15 or 30 days.

## 2. Decisions so far

| # | Decision | Status |
|---|---|---|
| D1 | Built on the Natle model: Flask, own login and security, Aiven MySQL, Render, Resend email, Stripe | Done |
| D2 | Three roles: Member, Admin, Super Admin | Done |
| D3 | Free + Premium, like the top sites. **No free trial.** | Done |
| D4 | Contact details and chat open when both accept **and at least one of the two is Premium** | Done |
| D5 | Free members: 5 interests a day (setting `FREE_INTERESTS_PER_DAY`) | Done |
| D6 | Community / caste is free text for now | Waiting for Suresh's list |
| D7 | Site ON/OFF switch in the database: table `pk_site_switch`, column `live` | Done |
| D8 | Two databases: **test** (laptop) and **production** (Render) | Code done; Aiven setup next |
| D9 | Test data: 1 Super Admin, 50 Admins (one per state; 5 with location search, 2 suspended), 1000 members of many origins (mostly Telugu: Kapu, Reddy, Chowdary and others; 15% living in India; family in India or the US; parents' castes, some inter-caste; brothers and sisters elder/younger, married or not); member0001-0020 free and home-visited for payment tests | Done |
| D10 | Admins each look after an area (their home city and state), shown as a tab per state | Done |
| D11 | Theme from the picture: maroon, green, teal, orange-red, gold, cream | Done |
| D12 | All pictures are drawn by us (no stock photos), one per page and profile step | Done |
| D13 | Logo: PKBS medallion with the four words turning around it | Done |
| D14 | Home page laid out like the theme picture, with login on top of it | Done |
| D15 | Calling and video between matchmakers / Super Admin and people: free Jitsi calls from the site, no phone numbers shown (9.1) | Done (Jitsi); real phone calls (Twilio) later if needed |
| D16 | Photo-style pictures made by an image service, drawings as fallback | Script ready; needs an API key |
| D17 | Personal pictures from the member's own photo, seen only by them and admins | Proposal (7.2) |
| D18 | Personal pictures are made once per member and kept for their whole membership | Decided |
| D20 | Every page fits one screen: the home page never scrolls; long content gets its own page ("How it works") | Done |
| D21 | Header: maroon velvet with gold line, mango-leaf toran below it, marigold and jasmine strands hanging at both sides | Done |
| D22 | Success stories: a connected member writes the story, the partner presses "I agree" on My page, a matchmaker publishes it (Stories tab); public page with first names, city and wedding month only (link in the header and footer) | Done |
| D23 | Every member is looked after by one Admin (same city, else same state, fewest members); members move on when an admin leaves | Done |
| D24 | Admins and the Super Admin land on the admin page; their menu shows Admin, Find, My members (and Admins for the Super Admin) | Done |
| D25 | Find page: search by first name, last name, city, state, email or PK number, bride or groom, status; Super Admin can switch to Admins | Done |
| D26 | Profile steps shown as a ribbon of coloured medallions; every page keeps the same width | Done |
| D27 | On screen, admins are called పెళ్ళి పెద్దలు · Matchmakers (role 2 inside the code) | Done |
| D28 | Customer management (Matchmakers + Super Admin): names with * wildcard, age from/to, female/male, state, caste/community, status, my members; tick rows to suspend/reactivate | Done |
| D29 | Matchmaker management (Super Admin only): search matchmakers, see their members, make/remove, suspend, give or take the location search | Done |
| D30 | Where people log in from (like Natle): city/state/country per join and login, map + table; Super Admin always, matchmakers only when allowed | Done |
| D31 | Header and admin tabs light up on hover; the current page stays darker with a gold underline | Done |
| D32 | When a member deletes their account, a private history line is kept (join/leave dates, reason, state, city, gender, birth year, community, plan, matchmaker); no name, photos, phone or messages; email only as a one-way code. Super Admin only. A suspended person's email cannot join again | Done |
| D33 | Someone who left and joins again with the same email is recognised: the new account links to the old history line and shows a "Returning" label (with when and why they left) to matchmakers and the Super Admin | Done |
| D34 | Login map shows matchmakers as green pins and members as maroon-gold dots, each can be switched on or off | Done |
| D35 | Plans follow the big sites' format: free to join, build a profile, search and send a few interests; **Premium** (3, 6 or 12 months) to see contacts and talk; later a **Pelli Pedda Assisted** plan where a matchmaker searches for you. Prices: section 4.6 (proposal) | Decided; prices open (O4) |
| D36 | **What makes PKBS different:** before Premium opens, the matchmaker visits the family at the address they gave, meets the parents, takes the photos and checks every detail in person (community, job, education, family). Always in person: no video visits. The visit is part of Premium (no extra fee). Everything is transparent and written in a visit log | Decided; to build (4.12) |
| D37 | Admin = పెళ్ళి పెద్ద = Matchmaker: three names for the same role (role 2) | Decided |
| D40 | Profile has every field from Shaadi.com and BharatMatrimony, each once; remove later any that feel wrong (4.2) | Done |
| D41 | Email: contact@pkbs.com on Zoho Mail (like Natle); sending from the site through Resend | Done (see D47) |
| D42 | **Account status** for matchmakers and the Super Admin: every customer shows **Active**, **Deactivated** (we switched them off) or **Hidden** (they hid themselves; matchmakers still see them). The Account filter also lists **Removed** profiles (they deleted their account, or we removed it) from the private history: no names kept, found by PK number, place, community, gender, age. "Suspend" is now called "Deactivate" on screen | Done |
| D43 | ID documents (driver's license, green card, passport) are **looked at in person, never copied or stored**. The matchmaker writes in the customer log which document was seen and that name and age matched, without the number | Decided |
| D44 | **My work page** for every matchmaker: customers by stage (colour donut), month-by-month stacked bars (new customers, approvals, photos, home visits, calls) for a chosen date range, work-done bars, to-do cards; every number opens its list. Matchmakers land there after login. The Super Admin sees all matchmakers together, the most active ones, and any one matchmaker's page | Done |
| D45 | Our strengths are kept in one document (`docs/STRENGTHS.md`, section 1.1, and `PKBS_Strengths.pdf`) and updated whenever we add a strength | Done |
| D46 | **Send email** from a profile (matchmakers and the Super Admin): a compose box opens, the email goes from PKBS <contact@pkbs.com> to that person, and is saved in their customer log. Tick several people on Customers or Matchmakers and "Email the ticked people". Matchmakers email customers; the Super Admin can also email matchmakers. Sending from contact@pkbs.com needs pkbs.com verified in Resend (DNS records), planned with SPF/DKIM | Done (sending turns on with Resend) |
| D47 | Email for PKBS: contact@pkbs.com on Zoho Mail Lite (third user added to the existing plan, about $12 a year). Mail in and out works; SPF and DKIM records still to add so mail does not land in spam | Working; SPF/DKIM next |
| D48 | "Visited at home" gold seal on the profile and a badge on cards: the matchmaker presses "Mark home visit done" with a note; shows who and when. Confirmed references show as "✓ references confirmed" | Done |
| D49 | Parents' login: in Settings the member sets a second password; parents sign in with the member's email and that password and can only look at profiles and shortlist (no messages, interests, edits, settings or payments). Turning it off or changing the main password ends their sessions | Done |
| D50 | Pellichupulu: on a profile the matchmaker picks a connected family, date, time and place; both families get an email, it goes into both logs, and it shows on both My pages; mark done or cancelled | Done |
| D51 | References: the member adds up to two elders (name, relation, phone, city); the matchmaker calls and marks Confirmed or Not reached (written in the log). Phones are seen only by matchmakers | Done |
| D52 | Photos set to "only people I accept" now show softly blurred (instead of nothing) until the interest is accepted | Done |
| D53 | Wedding services directory (grew into the marketplace, D58) | Done |
| D54 | Meetups page: matchmakers plan family meetups by state (festival times); members see their state first and say how many are coming | Done |
| D55 | **Home-visit calendar:** each matchmaker opens visit times on a month calendar (day, first time, how many, 1 to 2 hours; 30 minutes kept for travel). Their families see the open times on My page ("Book your home visit") and book one; both get an email and it is in the log. Booked times show the family's name; the matchmaker marks done (then writes the visit) or cancels (the family is emailed). The Super Admin can open any matchmaker's calendar | Done |
| D56 | **Smart match score (AI matching, step 1):** every suggested match gets a 0 to 100 score with the reasons ("Both speak Telugu", "Both in Texas", "Visited at home"...), from age, language, community, place, education, diet, family values, habits, hobbies, trust (home visit, verified) and recent activity, plus what the member's own interests and shortlist have in common. Matches are shown best first; the score shows on cards and profiles. Step 2 (learn from accepted interests site-wide) and step 3 (compare "About me" texts with AI) come when there are thousands of members | Step 1 done |
| D57 | **Terms and refund policy** (written after reading Shaadi.com's and the Matrimony.com group's terms, kept simpler and fairer): 18+ and free to marry; one profile; family-made profiles need the person's agreement; honest profiles, no AI photos; home visit and verification explained (ID seen, never stored; seal is not a guarantee); Premium 3/6/12 months, charged only after the home visit, auto-renews until cancelled with a reminder email; **refunds:** not charged before Premium starts, full refund within 7 days if no contacts opened, no refund after that but renewal can be stopped any time, renewal stopped when you marry, unused full months refunded if PKBS closes, no refund if deactivated for breaking the terms; conduct rules; liability limited to 12 months' payments; disputes first by email for 30 days. Privacy page updated (home visits, notes, references, calls, login places, parents' login, history kept after leaving). **Both are drafts for a US lawyer to review** (governing state, arbitration, auto-renew laws) | Draft done; lawyer review before launch |
| D58 | **Wedding services marketplace:** businesses (priests, caterers, halls, decorators, photographers, mehendi, music) ask to join on a public page ("For wedding businesses" in the footer); a matchmaker approves them, and after visiting marks them **✓ Verified by PKBS**; the Super Admin can **feature** a business for 1 to 12 months (shown first); members give 1 to 5 stars and a review; matchmakers can email a family the best services in their state from the profile. Order: featured, verified, best rated. Fees for listing or featuring to be decided (O13) | Done |
| D59 | **Video profile:** one video per member, up to 30 seconds (MP4, MOV or WebM, under 7 MB; the length is checked when ffprobe is on the server). It waits for a matchmaker (Checks → Videos), then plays on the profile for people who may see the photos. Table `pk_videos` | Done |
| D60 | **Selfie photo check:** the member takes a live selfie (phone or computer camera, or the phone's own camera); the matchmaker compares it with the main photo (Checks → Selfies) and marks Same person (green ✔ Photo verified on profile and cards) or Not the same. The selfie is deleted either way (like ID documents, D43). The camera is allowed on this page only. Table `pk_selfies`, profile columns `photo_verified_at`, `photo_verified_by`. Automatic face matching with AI can come later | Done |
| D61 | **Kundli match (Ashta Koota, 36 gunas)** from star and rasi, shown on the profile when both have them: 8 kootas with points and plain words, verdict (28+ very good, 24+ good, 18+ acceptable). Marked as a guide; a priest checks birth time, Manglik dosha and remedies | Done |
| D62 | **App on the phone + notification bell:** PKBS installs to the home screen (PWA: manifest, icons, a service worker that keeps only the look, never private pages; "Get the app" page with iPhone and Android steps). A 🔔 bell in the header with the unread count: new interest, interest accepted, new message (one per chat until read), video approved or not, photos verified, today's matches. Table `pk_notifications`. Real phone push messages (when the site is closed) come later with web-push keys | Done (push later) |
| D63 | **Today's 5:** up to five new mutual matches each day, best score first, nobody repeated within 14 days, same list all day (table `pk_daily_picks`); shown on My page and the Today page. `scripts/send_daily_matches.py` runs each morning (Render Cron Job): makes the picks, rings the bell, emails them. Members can stop the email (`pk_users.daily_email`) | Done; cron job at go-live |
| D64 | **Super Admin menu has every feature**, in groups (People, Checks, Family, Talk, Super Admin, Member side). Matchmakers see People, Checks, Family and Talk; which extra ones each matchmaker gets is decided later | Done |
| D65 | **How matchmakers are paid:** a monthly commission on the Premium paid by the families each matchmaker looks after, plus a success bonus (a percentage) when a marriage happens through their work. Exact percentages to be set (proposal: about 20% of Premium; bonus amount open). Contractor and tax rules with the lawyer | Decided; numbers open (O12) |
| D66 | **Wedding-business fees:** start with a monthly listing fee and a featured fee (to be shown first). Commission on bookings comes later, once bookings and payments go through PKBS (when families pay the business directly, a commission cannot be checked). Keep fees low at the start so businesses join | Decided; amounts open (O13) |
| D67 | **Caste is required** on "About the person": a dropdown of Kapu, Reddy, Chowdary and Other; choosing Other opens a box beside it to type the caste. Sub-caste and gothram stay optional | Done |
| D68 | **"Where you live"** (was "Where they live"): Country comes first (United States or India), then a State from that country, then City. A member in India gets a matchmaker in the same city or state when there is one, otherwise any active matchmaker | Done |
| D73 | **Saved searches (Premium):** on the Search page a Premium member can save up to 5 searches with a name, run one with a click, and turn on "email me when new profiles match". Each morning the same job as Today's 5 checks every saved search for newly approved profiles and rings the bell + emails. Table `pk_saved_searches`. ("Who viewed my profile" already existed: Visitors page, names for Premium, count for free members) | Done |
| D74 | **Super Admin gives Premium by hand:** on a member's profile, the Super Admin picks 3, 6 or 12 months and how the family paid (Zelle, cash, check, card, bank transfer, free/gift) with a note. If Premium is still running, the months are added on top; "Take Premium away" turns it off. Written to the customer log and audit log; the member gets a bell and an email. Used until online payment (Stripe) is live, and for payments after the home visit | Done |
| D84 | **Everyone's menu is on the left, the header stays short:** once logged in, every page (except the home page) has the full menu on the left. Members: Find (My page, Today's 5, Matches, Search), Connect (Interests, Messages, Shortlist, Who viewed me), My profile (Edit profile, Photos, Video profile, Selfie check, Home visit, References), Family (Meetups, Wedding services, Success stories, Share our story), Premium (Plans, Phone app). Admins and the Super Admin: the admin menu (D83) on every page, including profiles. The header keeps only My page / Super Admin, Go Premium, the bell, Settings, Log out and the language switch. On phones the menu folds into a \"☰ Menu\" button | Done |
| D85 | Voice/video calls: a Pelli Pedda can call only the families he or she looks after (admin_id = them); the Super Admin can call anyone. The call box and the 📞/🎥 list buttons show only when allowed, and the server refuses (403) otherwise. | 2026-12-13 |
| D86 | **Verification panel ("seen with our own eyes"):** on each customer's profile the matchmaker ticks Photo ID, Date of birth, Visa / immigration status, Job and employer, Income (optional), Education and Marital status (only when divorced/widowed) after looking at the original in person or on a video call. Only the tick, who, when and a short note are kept; document numbers in the note are hidden automatically. Nothing is uploaded or stored (D43). Other families see "✔ Checked by PKBS: ..." (labels only). Only the family's own matchmaker or the Super Admin can tick or undo. | 2026-12-13 |
| D87 | **New order for a family (replaces "home visit before paying" in D36):** 1) finish the profile, 2) pay the home-visit fee (non-refundable; the Super Admin sets the usual amount on Plans, can be $0, and a family can have its own amount), 3) book the visit, 4) matchmaker visits and ticks the required checks, 5) the family is "cleared": only then can they search, see matches, send interests, open other profiles, and appear to others. Premium can be bought only after clearing, so nobody pays Premium and then fails. Until cleared they can still sign in to edit the profile, pay, book the visit and read their bell. The visit fee is paid on Stripe (amount from PKBS, no Stripe product needed) or marked "paid in person". | 2026-12-13 |
| D88 | **"Needs your approval" (Super Admin's daily list):** a green button with a count in the Super Admin's header and menu. A matchmaker asks for something (for now: a family's home-visit fee, with a note); the Super Admin reads the note and the latest customer log lines, sets the amount, and approves or declines with a reply. The matchmaker gets a bell note; it is written in the customer log and the audit log. The count also includes customers waiting in "To validate". | 2026-12-13 |
| D89 | **Team structure:** Families → Pelli Pedda → State Coordinator → Regional Manager (4 US Census regions: Northeast, Midwest, South, West) → Super Admin. The middle levels are staff accounts (role 2) with pk_users.staff_level ('state' / 'region', empty = Pelli Pedda) and staff_area (the state or region); the Super Admin stays role 3, so nothing changes for existing accounts. A coordinator/manager looks after every family in their area (calls, verification, "My area" list); a family's state is their Pelli Pedda's state, else their own. One holder per post; empty posts show Vacant and are filled as the work grows. The Super Admin sets the role on the person's profile (Staff role). "Team structure" page for all staff. First draft of the manual: docs/STAFF_ROLES.md. | 2026-12-13 |
| D90 | **Organization menu (glamorous org chart):** left menu group "Organization" for the Super Admin and senior staff: Org chart (Super Admin box → 4 Regional Manager boxes → click → State Coordinator boxes → click → Pelli Pedda boxes → click → their families), plus lists of Regional Managers, State Coordinators and Pelli Peddalu with phone, families and 📞/🎥 call buttons. A Regional Manager's chart starts at their region, a coordinator's at their state. Staff menu redesigned with icons, "Today" group first (Needs approval, My work, Overview, To validate). | 2026-12-13 |
| D91 | **Approval chain:** a request waits for the family's State Coordinator; if that post is vacant or nobody decides within 48 hours it moves to the Regional Manager, then the Super Admin. "Pass up ▲" sends it on at once. A higher level can always decide (and do any work) below it in their area; the Super Admin can act as any role. The green button counts only what waits at the person's own level. | 2026-12-13 |
| D92 | **Communities framework:** app/services/markets.py lists the communities (Telugu open; Kannada, Tamil, Malayalam next; North Indian later). Site languages come from the open communities that have a word list (i18n DICTS), so a new community = add its words + switch it on. Families living in India come later. | 2026-12-13 |
| D93 | **Manuals:** scripts/make_manuals.py writes six PDFs into /manuals (old ones deleted each time): Master Manual (Super Admin only, not on GitHub or the site: every page, table, setting NAME, outside service, script, deploy steps, screens, decisions, hierarchy diagram), Super Admin, Regional Manager, State Coordinator, Pelli Pedda manuals and the Family User Guide (process, flow diagrams, where things are, who to call, screens). Technical parts are read from the code; words are in scripts/manual_content.py; a test fails if a new page or setting has no description. Screens: scripts/make_manual_screens.py (test database). "My manual" / "User guide" in the left menus opens the person's own manual. Rebuilt with every change. | 2026-12-13 |
| D94 | **Heritage and parents' photos:** Family step asks each parent's country of origin and heritage (language / community; optional). Different heritages show "Mixed heritage: Telugu & American" on the profile; Partner preferences ask about mixed heritage. Parents' photos are optional (up to 2) and are shown only after both families accept an interest. | 2026-12-13 |
| D95 | **Visit check-in:** on the family's profile the matchmaker presses 📍 Arrived (time + phone location once, if allowed) and ✅ Done (visit length); Directions opens Google Maps. The morning job emails the family and the matchmaker the day before a booked visit. No Kafka or tracking: one location at arrival only. | 2026-12-13 |
| D96 | **"How ... works" links:** every staff left menu has Help → "Super Admin Manual" / "Regional Manager Manual" / "State Coordinator Manual" / "Pelli Pedda Manual" (their own manual, view or download). Families: "How PKBS works" in the menu and a download on the How it works page. | 2026-12-13 |
| D97 | **Test site:** a second Render web service (e.g. pkbs-test) on the TEST database with TEST_SITE=1: yellow TEST SITE banner and a 🐞 Report a problem button. The tester types only the problem; the site adds name, email, account no., role, area, sign-in time, sent time, page, screen size, browser and the last 12 pages, and emails it to contact@pkbs.com (REPORT_TO). Emails to @example.com test accounts are never really sent. | 2026-12-13 |
| D98 | **Big test data:** load_test_data.py now makes 10,000 members and 1,000 Pelli Peddalu by default (--members / --admins to change), 4 Regional Managers, a State Coordinator in every state except Wyoming, Vermont, North Dakota, drawn cartoon portraits (scripts/test_faces.py, never real people) for 70% of members and parents' drawings for some, mixed heritage, visit check-ins, visits booked for tomorrow, 2% of families waiting for a visit and requests at every approval stage. | 2026-12-13 |
| D99 | **Tables under the organization chart:** top level lists each region (manager or Vacant, in post since, states, coordinators filled, Pelli Peddalu, families); a region lists each state (coordinator or Vacant, in post since, phone, Pelli Peddalu, families); a state lists each Pelli Pedda (city, joined, phone, families). pk_users.staff_since records when a person took the post. | 2026-12-13 |
| D100 | **Manuals rebuild themselves:** Render's Build Command runs `python scripts/make_manuals.py --build` at every deploy, so the PDFs on the site always match the live code (a failure there never stops a deploy). Kasi also rebuilds them with every change so the laptop and GitHub copies stay current. | 2026-12-13 |
| D101 | **Organization tables, polished:** at state level the Pelli Peddalu are shown only as a compact table (first name, last name, role, city, email, phone, joined, last login, families, 📞 voice, 🎥 video, Open); senior staff's own families show as a row ("SC · own families"). Every level's table has voice / video call buttons per person and a small "Open" button under the column "View State Coordinators / View Admins / View Families". Box buttons: "View this region", "SC details". Names and avatars take their region's colour; buttons are light lemon-green with red text. Staff Help links read "Super Admin Manual", "Regional Manager Manual", etc. The home page's big guide button became a small round PDF tag next to "How it works" in the header. | 2026-12-13 |
| D102 | **Approvals made clear:** the header shows a small green "Your approval (n)" pill instead of the big box. The approvals page first shows a small state-wise table (state, how many waiting, waiting for whom, oldest, Open); then the requests table (family, state, what, asked by with real title, suggested amount, waiting for, comments count). Clicking Open goes to a detail page with the family card, the request, every comment from Pelli Pedda / SC / RM / Super Admin with name and title, and Approve / Decline / Pass up / Save comment only. The reply box names the real asker. The Checks menu became "Waiting for a check" with clear names: New profiles, Member photos, Selfie = photo?, Member videos, Reported profiles, Wedding stories, Wedding businesses. | 2026-12-13 |
| D103 | Manual links ("Super Admin Manual" etc., and the member "How PKBS works") open the PDF in a new browser tab, so the PKBS page stays open behind it. The separate "Download PDF" link was removed (the PDF viewer in the new tab has its own download button). | 2026-12-13 |
| D104 | Staff menu tidied: the Super Admin's manual link reads "Super User Manual" on one slim line; gold tabs are shorter. Organization shows "Regional Managers 3/4" and "Current Coordinators 12/51 states" (filled posts / all posts), each on one line. In English the word "Pelli Pedda" is now "Matchmaker" everywhere (Telugu pages still say పెళ్ళి పెద్ద); the manual file is PKBS_Matchmaker_Manual.pdf. The org chart shows boxes only at the top (4 regions); a region\'s page shows its State Coordinators as the table only. The Role column uses short names: "MA - SC", "NE - RM", "CT - MatchMaker" (no more "own families"). | 2026-12-13 |
| D105 | **Weddings in the Organization tables:** every level (region, state, Matchmaker) has "Engaged" and "Weddings Done" columns. A couple = a success story agreed by both partners; wedding date ahead = Engaged, otherwise Weddings Done; counted by state, and per Matchmaker when either partner is one of their members. Each number opens the Weddings list (couple, date, city, state, status, Matchmakers), and each couple opens a detail page (date, place, both members, their Matchmakers, their story). scripts/add_test_weddings.py adds ~360 test couples to the TEST database. Next: which wedding services (hall, decoration, ...) came through PKBS vendors. | 2026-12-13 |
| D106 | **Overview charts (Super Admin):** tabs "Overview / Where". Below the numbers: members-by-region donut, each region's bar (married / engaged / still looking) with RM, SCs and Matchmakers, top 15 states - every bar opens that region or state. **Site health:** database answering time, which settings are set (names only, never values), login-map file, manuals, test-site mode; database size and the biggest tables; sign-ups and logins for the last 30 days. **Where map:** each kind of person in its own colour - Regional Managers purple, State Coordinators blue, Matchmakers green, Super Admin red, members gold - with a tick-box legend beside the map. Everyone who joins is called a **Member** across the site (Customers -> Find members / Member search, Customer log -> Member log, Families columns -> Members). | 2026-12-13 |
| D107 | **Speed:** the slowness was not missing indexes but too many small trips to the database (every staff page asked ~110 questions - one per state post and one per waiting request). Now each page reads all staff posts in one query, all families' states in one query, the approval count once, askers / Matchmaker names in one query, and the Overview numbers in one query (MySQL row counts from its own table list). Pages went from 100-365 queries to 3-15. Five indexes added (staff posts, join / login dates, waiting requests, weddings by state). "Report a problem" sends its email in the background so the page answers at once. GeoIP: MaxMind allows a limited number of downloads a day and every deploy of both services downloads it - the test service does not need it (test logins already carry places), so its MAXMIND_LICENSE_KEY can be removed. | 2026-12-13 |
| D108 | **Speed, round 2:** (1) the MySQL connection is kept open between pages (each worker thread reuses its own; checked with a ping after a minute idle; reopened by itself if Aiven dropped it) - before, every page opened a new encrypted connection to Aiven, several trips across the internet. Autocommit is on, so no COMMIT trip either. (2) Photos, styles and pictures were being re-downloaded on every page for signed-in people (a "no-store" header was put on everything) - now only HTML pages get it; photos are kept by the browser for an hour, pictures for a day. (3) Pages are sent gzip-compressed (about 4 times smaller). (4) Card photos for a whole page come in one query, read from a new covering index (the photo bytes are never touched); a photo request reads only the size it sends. Render Start Command suggestion: gunicorn wsgi:app --workers 2 --threads 2 --timeout 60. | 2026-12-13 |
| D109 | **Wedding services:** each wedding's detail page lists its services - Hall, Decorator, Caterer, Photographer, Priest, Mehendi, Music, Other - each marked "PKBS vendor" (picked from the approved vendors of that state) or "Outside" (business name typed in), with who from PKBS booked it, the amount and a note; staff add or remove rows there. The Weddings list shows "PKBS n / Outside n" per couple. New table pk_wedding_services (deleted with the wedding). add_test_weddings.py also adds test vendors (one per kind per state, note "test data") and ~840 test services; remove_test_data.py removes them. Also fixed: "Your approval" error on MySQL - a % written inside SQL is now doubled before PyMySQL fills in the values. | 2026-12-13 |
| D110 | **New build = sign in again:** every new deploy signs everyone out once (staff and members), so nobody keeps working on an old session after the site changed. The build number = Render's commit + the time the code was checked out for that build (the same for all workers). Staff are still also signed out after 30 minutes idle or when the browser closes (D82). Trade-off: on the live site members also sign in again after each deploy. | 2026-12-13 |
| D111 | **Wedding services open to everyone:** the Wedding services page needs no login, so families whose match is already settled can find halls, priests, caterers ... A "Get a free quote" request is kept as a **vendor lead** (pk_vendor_leads), emailed to the business, to contact@pkbs.com and to the family. Staff follow leads under "Vendor leads" (new / contacted / booked / lost; booking amount; PKBS commission, filled from the business's commission % that the Super Admin sets under Wedding businesses). Phones and websites show to signed-in people only, so visitors go through PKBS (commission). | 2026-12-13 |
| D112 | **Plan my wedding:** the same Log in and Join pages ask "Find a match" or "Plan my wedding" (radio choice). Plan my wedding = a simple free account (pk_planners: name, email, password; no profile, no home visit) with a **wedding plan** page: date and countdown, place, guests, budget and budget left, and a checklist (Hall, Priest, Caterer, Decorator, Photographer, Mehendi, Music, Other) - each "Still need / Asked for a quote / Booked / Done" with a PKBS vendor or outside business and the amount; plus their quote requests. Asking a business for a quote needs an account (member or Wedding Plan) - keeps spam out; the checklist item turns to "Asked" by itself. Members can use the same plan page. Overview shows Wedding Plan families, quote requests and commission. | 2026-12-13 |
| D113 | **Staff menu redesign:** one simple column of groups that open and close - Today, Organization, Members, Waiting for a check, Weddings, Finance, Talk, Manuals, Super Admin, Member side - each with sub-menus (e.g. Organization > Lists; Waiting for a check > Profiles & photos / Weddings; Weddings > Wedding businesses / Families). Sub-menus can hold more sub-menus. The group of the page you are on opens by itself; others remember being left open. **Manuals** group: your own manual, and for the Super Admin every manual - Family User Guide, Matchmaker, State Coordinator, Regional Manager, Super User and the System (Master) Manual. The System Manual is served to the Super Admin only and never cached (it holds setting names only, no values). | 2026-12-13 |
| D114 | **Finance portal (Super Admin):** year tabs; money in, money out, net, this month, not yet in the bank, commission owed by businesses, members / premium, paying families and average; month-by-month chart (with members who joined); income and expenses by kind; "Commission to collect" (booked leads - one click records it as received); the ledger (pk_ledger) - Stripe payments arrive by themselves, everything else (staff pay, Render, Aiven, Resend, Stripe fees, marketing, events, legal, taxes ...) is typed in; "In bank" ticked when seen on the bank statement; CSV for the accountant. No bank is connected - the bank side is the "In bank" tick. | 2026-12-13 |
| D115 | **More kinds of wedding businesses** (one list in choices.py): Banquet hall, Resort / venue, Priest, Caterer, Decorator, Photographer, Videographer, Makeup & hair, Mehendi, Music / DJ, Jewelry, Sarees & sherwanis, Invitations, Wedding planner, Cars & transport, Sweets & cake, Other. The database no longer fixes the list (the old CHECK on pk_vendors is dropped by the setup SQL / create_schema). Test data: 1,500 vendors across all states and kinds, ~2,800 reviews, 200 Wedding Plan families with checklists, 2,500 vendor leads, ~1,100 ledger entries. | 2026-12-13 |
| D116 | **Vendor list only after sign-in:** visitors see how many businesses of each kind PKBS has and a "Plan my wedding - join free" button; the names, phones and quotes show to signed-in families only (members or Wedding Plan accounts). The public header stays exactly as before (the site's look is unchanged); the only new thing outside is the small "Find a match / Plan my wedding" choice on Log in and Join. Wedding Plan families get their own Wedding portal tabs (My wedding plan / Find wedding businesses / My quote requests) and never see matchmaking pages. | 2026-12-13 |
| D117 | **Portals:** the staff menu is a short list of portals - Overview, Member Portal, Team Portal, Wedding Portal (incl. vendor management), Finance Portal, Geo Portal, System Health, AI Portal, Manuals, Site Management - each with sub-menus. **Site Management** (Super Admin only): tick which portals each RM / SC / Matchmaker may open (pk_portal_access; nobody chosen = level defaults: RM/SC Overview+Member+Team+Wedding, Matchmaker Overview+Member+Wedding). Finance, Geo, System Health and AI pages check the portal, so a portal given to an RM really opens for them. Finance Portal also: Plans & coupons (founding vs regular), By region, Staff scorecard, Vendor commissions (due / received / owed), Refunds & payouts, money alerts, year-end CSV and printable report. | 2026-12-13 |
| D118 | **AI Portal** - seven pages: Weekly summary, Trends (sign-ups by state / age / job, 30 vs 30 days, 90-day projection), Smart alerts (Premium ending in 14 days, quiet members, approvals over 48 h, untouched leads, weddings within 60 days), Better matches (pairs who viewed each other with no interest yet; least-noticed members), Profile helper (live profiles missing photo / About me / job / family), Fake profile check (one phone on many accounts, 40+ messages a day, reported twice), Vendor upsell (engaged couples with nothing booked; checklist items still needed; average commission). Worked out from the site's own data with clear rules - no outside AI service, no member data leaves the site. | 2026-12-13 |
| D119 | **New staff posts need approval:** anyone senior proposes a person from their profile ("Propose for a staff post"). Default chain: Matchmaker = State Coordinator then Regional Manager (no Super Admin needed); State Coordinator or Regional Manager = Super Admin. The proposer's own level counts as their yes; a vacant or slow level passes up by itself. The Super Admin changes the chain with tick boxes in Site Management (pk_settings). Team Portal > Staff appointments lists every proposal, where it waits and who decided. | 2026-12-13 |
| D120 | **Team Portal for everyone, own part only + new-family sign-off:** every staff member has the Team Portal ("My team"), but sees only the people below them - Super Admin: everyone; Regional Manager: their State Coordinators and Matchmakers; State Coordinator: their Matchmakers; Matchmaker: their own families and proposals. The page shows numbers, "Waiting for your yes", approvals moving through the area with a step bar (who already said yes, who is next), recent decisions, and the team as cards (families, active / quiet 7+ days). **New family:** when the Matchmaker finishes the home visit and every check, the family now waits for the State Coordinator's yes before PKBS opens to them (on login, no emails; a vacant or slow level passes up after 48 h). The Super Admin changes who signs off with the same tick boxes in Site Management (untick all = opens straight away). Site Management grid now scrolls inside its card on phones (the page no longer slides left). | 2026-12-13 |
| D121 | **Training videos in the Team Portal:** Team Portal > Training videos has four short captioned videos of the real screens - Family, Matchmaker, State Coordinator, Regional Manager (about 1 minute each, no sound so they can be watched anywhere). Everyone sees all four; their own role comes first, marked "Your role". Made from the test site with scripts/training (capture.js + make.py); remake after big page changes. Also fixed: the Messages page gave Error 500 when a family had conversations (a loop variable named `t` hid the translate function). | 2026-12-13 |
| D122 | **Manuals and training videos stay current; male voice for the videos.** Every build that changes pages also rebuilds the role manuals (Render rebuilds them on each deploy too) and the four training videos (screens captured again from the test site). Voice: a male Windows voice reads the captions (`scripts/training/make_training_voice.ps1`, no internet or key); each screen lasts as long as its speech. A clone of Suresh garu's own voice is not possible with the tools here. Also fixed: `add_test_weddings.py` stopped on the test database because old fixed-kind CHECKs were still on pk_wedding_services / pk_plan_items - the site and the Workbench script now drop every kind CHECK on pk_vendors, pk_wedding_services and pk_plan_items. | 2026-12-13 |
| D123 | **Home page sign-in asks "Find a match" or "Plan my wedding".** Two small radio buttons sit above the Email box on the home page; nothing is pre-chosen. Log in or Create a free profile without a choice shows "Please select one of these." (the server checks too). Find a match signs in / joins as a family member; Plan my wedding as a Wedding Plan account. Everything from "మనసులు కలిసే వేళ" down sits a little lower on the home page. | 2026-12-13 |
| D124 | **One account at a time in a browser.** Signing in as a Wedding Plan account signs out a member or staff account in the same browser, and a member / staff sign-in signs out the Wedding Plan account. A signed-in member or staff member who opens the Plan my wedding sign-in is no longer sent into their own plan - they can sign in to the plan account (which signs them out). Home page: the Find a match choice shows a couple (👫) instead of a ring, so it no longer looks like a second radio button; a choice made on the home page is not asked again on Join / Log in (one line with a link to switch). | 2026-12-13 |
| D125 | **Wedding portal has its own look; plan sign-out goes to the sign-in.** Wedding Plan accounts (and /plan pages) get rose-plum header and buttons on a blush background with marigold gold - same layout, different colours from the member side. Signing out of a Wedding Plan goes straight back to the home page sign-in (with the Find a match / Plan my wedding choice), like the member sign-out. | 2026-12-13 |
| D126 | **Training videos in Suresh garu's own voice, English and Telugu (more languages later).** ElevenLabs Starter (yearly, $60) with an Instant Voice Clone of his voice; key and voice id only in the laptop .env. `make_voice_elevenlabs.py` speaks every screen in each language (English: narration.json; Telugu: narration_te.json; a new language = one more narration_<code>.json) and only re-speaks screens whose words changed. Videos are built per language; the Training page shows a language button (English / తెలుగు / ...) on each video. Captions stay in English for now. | 2026-12-13 |
| D127 | **Test approvals for the Team Portal.** `scripts/add_test_proposals.py` (test database only) adds 3 staff proposals (Texas Matchmaker waiting for the SC; Ohio Matchmaker waiting for the RM; Georgia State Coordinator waiting for the Super Admin) and 2 new-family sign-offs waiting for the State Coordinator, so My team and Staff appointments show the step bars. Running it again replaces them. | 2026-12-13 |
| D128 | **Wedding businesses as a table, one page per business.** The vendor list is a plain table (Business, Kind, City, State, Price, Rating; Featured / Verified tags), 50 a page, filtered by state, kind, or words in the name or city. Clicking a business opens its own page with every detail, reviews, Get a free quote, a member's review, and for staff the e-mail, commission and quote requests so far, and Remove. Wedding Portal menu shows Vendor list, Approve & verify vendors and Vendor leads directly (no extra sub-menu). AI Portal > Smart alerts also lists Premium that ended in the last 30 days (win-backs); add_test_proposals.py adds 4 ending soon and 3 just ended for testing. | 2026-12-13 |
| D129 | **"Your approval" only in the left menu.** The green "Your approval" pill in the staff header is removed; the left menu (Overview > Your approval, with its count) is the one place. | 2026-12-14 |
| D130 | **Team as tables.** Team Portal > My team shows the team as one table in hierarchy order (Regional Manager, then each State Coordinator, then that state's Matchmakers, indented; families, last seen, status). Org chart adds "State by state": one framed table per state, each in its own colour - the state, its State Coordinator and phone, counts on top; its Matchmakers below. | 2026-12-14 |
| D131 | **Short pages: choose first, then the data.** Long lists show nothing until a choice is made, with "All" in every box: Wedding businesses (State + Kind), Org chart state tables and the Regional Manager / State Coordinator / Matchmaker lists (Region, then State - the State box lists only that region's states), Vendor leads and Weddings (Region + State), Team table for the Super Admin. Results come 50 a page with Previous / Next. RM / SC pickers are fixed to their own area. Rule for every new page: no 20-30 screen lists. | 2026-12-14 |
| D132 | **Three-step picker with search.** Region (shown with its Regional Manager's name) -> State (only that region's states) -> Matchmaker (only that state's Matchmakers), each with "All" and a "Type to search…" box; "Show me" brings the table below. Used on the Matchmakers list, Org chart state tables and My team (Super Admin); Region -> State on the other lists; the Wedding businesses State and Kind boxes also have type-to-search. | 2026-12-14 |
| D133 | **Left menus stand apart from the page.** Every left menu (staff portals and member pages) uses its own font (Trebuchet), reddish bold labels (same size), a light lemon-green background on the open group and on hover, and a stronger lemon-green highlight with a green edge on the page you are on. | 2026-12-14 |
| D134 | **Slower training-video voice.** build_videos.py plays the voice 15% slower (TEMPO=0.85, same pitch) with 2 seconds of quiet after each screen (PAUSE=2.0). No new ElevenLabs credits needed; both can be changed when building. | 2026-12-14 |
| D135 | **You decide, your family supports.** The parents' login can now suggest a profile ("Suggest to my son or daughter"): it lands on the member's shortlist marked "Suggested by your family" (shown first) and rings their bell. Only the member sends and answers interests and messages. Settings explains it under the same title. | 2026-12-15 |
| D136 | **Real people only.** Only a checked member (photo verified with a live selfie, or home visit and checks done) can send interests or messages; cards show "✔ Real person" and profiles "✔ Real person, checked by PKBS". | 2026-12-15 |
| D137 | **No ghosting.** Every interest needs "Accept" or "No thanks" within 7 days; the page shows the days left. Day 5: a bell reminder. Day 7 passed: the member's matchmaker gets a bell note to call (only interests from the last 30 days). One "Need more time" adds 7 days and tells the sender. Profiles show "Answers on time: x / y". The Super Admin alerts count interests unanswered 7+ days. Run daily by scripts/send_daily_matches.py. | 2026-12-15 |
| D138 | **Promise ribbon on the home page.** Before login, five promises float past one by one in a light cream cloud with a gold border (real people, you decide, no ghosting, own matchmaker, hello to wedding in one place), 6 seconds each, in the visitor's language. | 2026-12-15 |
| D139 | **Lifestyle match.** Lifestyle step asks: open to moving, want children, where to live after marriage, pets. The match score uses them (same plans for children or after marriage add points and show as reasons; a clash takes points away). Shown on the profile. | 2026-12-15 |
| D140 | **Who runs the profile.** Sign-up asks: "I run it, my family supports" or "My parents run it with me (the final yes is mine)". When parents run it, Accept needs the tick "Our son / daughter said yes". | 2026-12-15 |
| D141 | **Profile prompts.** Up to 3 fun questions with short answers (10 to choose from), shown on the profile; phone numbers, emails and links are refused. Member menu: My prompts. | 2026-12-15 |
| D142 | **Video first.** Cards show "🎥 Video intro" for members with an approved 30-second video; the profile shows the video above the photos. | 2026-12-15 |
| D143 | **Privacy.** Settings: hide my profile from people at my own company (employer matches, case ignored); browse quietly (no entry in "Who viewed me"). | 2026-12-15 |
| D144 | **Modern meetups.** Each meetup has a kind (family, cricket, hike, coffee, volunteering, festival, games); the page filters by kind. Test data adds 6. | 2026-12-15 |
| D145 | **Talk before yes.** Connected members open 8 guided topics (money, in-laws, roles, careers, children, faith, health, dreams); each ticks what they talked about; both ticks turn a topic green. | 2026-12-15 |
| D146 | **We are engaged.** On the Talk before yes page; tells the other person and both Matchmakers, and points to the free Wedding Plan and Share our story. The promise ribbon now has 8 promises (6 s each). | 2026-12-15 |
| D147 | **Training videos follow the new features, and speak slower.** The Family video now has 13 screens (real person, no ghosting, prompts, talk before yes, meetups, family suggestions, engaged, privacy); English and Telugu words updated. Voice plays at TEMPO 0.78 (about 22% slower, same pitch) with 2 s after each screen. Staff videos rebuilt at the new pace. | 2026-12-15 |
| D148 | **"How PKBS runs as a business" video** (docs/PKBS_How_We_Run.mp4): 15 slides on what the leaders do, our journey and money, the people engine, daily / weekly rhythm, numbers to watch, city-by-city growth, trust, customer care (incl. state refund laws such as California Civil Code 1694.1), money rules, first 90 days, risks. English and Telugu narration ready for the ElevenLabs voice (scripts/business_video). | 2026-12-15 |
| D149 | **Promise clouds.** The home-page promises are now real cloud shapes (puffy arcs) in soft rose, sky blue, cream, lavender, mint and peach, the words in 2-3 short lines, drifting slowly from the right edge of the screen to the left, a new cloud every 6 seconds (about 32 s to cross a computer screen, 15 s a phone). Database: run `python scripts/init_db.py` (test) and `--live` once after this build so the new columns and the pk_talks table exist on Aiven. | 2026-12-15 |
| D150 | **Invite a family, get a free Premium month.** Every member has an invite link (Member menu > 🎁 Invite a family: copy or WhatsApp). The join page remembers who invited (pk_profiles.referred_by). When the invited family is cleared (home visit, checks and sign-off), the inviter gets 30 more days of Premium (on top of any Premium left), once per family, with a bell note and a customer-log line. Fake families cannot earn it because nobody is cleared without a matchmaker's visit. Bad or unknown codes are ignored. | 2026-12-15 |
| D151 | **Smooth left menu.** Staff-menu groups slide open and closed over about 0.4 s (CSS ::details-content); browsers without it open at once as before. | 2026-12-15 |
| D152 | **Shiny clouds.** The promise clouds are glossy: a white-to-pastel sheen, a soft shine on top, a white rim, a gently breathing glow, a light that sweeps across each cloud and three twinkling sparkles. The words inside are finer (not bold) in a soft maroon. Brighter pastel colours. Motion turns off for people who ask their computer for less motion. | 2026-12-15 |
| D153 | **Refunds (Suresh garu: "we give refunds").** Any payment: full refund within 3 business days of paying. Home-visit fee: also refunded any time before the visit happens; not after the visit. Premium: also within 7 days if no contact was opened and no chat started. Members press Settings > "Ask for a refund" (shown only while a payment can be refunded); every Super Admin gets a bell note and the request goes in the customer log; the money goes back to the same card or account within 10 days (Super Admin refunds in Stripe and records "Refund" in Finance). Terms, Plans page, manuals and audio guide updated. This also meets California's 3-business-day dating-service rule (Civil Code 1694.1). | 2026-12-15 |
| D154 | **New logos (Suresh garu picked from 6 animated designs on the logo canvas).** Website home page: option E, a gold temple arch with a swaying marigold toran; four tassels hang above P K B S and each word lights up with its letter, then PKBS glows (12-second loop). It is bigger than the old round logo and takes the place of the logo and four cloud badges in the middle of the home card. The four words change language every day in turn: English, Telugu, Hindi, Tamil, Kannada (app/services/logo.py); the letters PKBS stay. Phone app icon (install to home screen): option F, four lit diyas round PKBS on maroon (app-192.png, app-512.png, app-icon.svg). Header, favicon and Coming Soon keep the round logo. | 2026-12-15 |
| D155 | **Sign in with Google (one click).** "Continue with Google" on the home sign-in box, Log in and Join. A member whose email is already with us is logged in. A new email goes to Join with the email filled in and marked confirmed by Google; no password needed (they still choose bride or groom, name, date of birth and accept the Terms; Forgot password can set one later). Staff (Matchmakers, Super Admins) cannot use Google; they keep password plus code. We keep only the email. Switched on by GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET in Render; the button is hidden until both are set. | 2026-12-15 |
| D156 | **Young couple on the home page.** The top-left home picture (పెళ్ళిచూపులు) becomes a modern first meeting: a young Telugu-American couple laughing over filter coffee at a bright cafe, today's clothes, same warm golden light. Made on the laptop with `python scripts/make_photos.py --from-picture --only young_couple` (about $0.04); until then the old picture shows (ART_STANDIN in app/__init__.py). | 2026-12-15 |
| D157 | **Clouds that stand out and explain themselves.** The promise clouds use rich jewel colours (maroon-rose, peacock blue, emerald, royal purple, saffron, rani pink) with white words, so they no longer melt into the cream page. Pointing the mouse at any cloud stops all of them. Clicking or tapping a cloud (or Enter) opens a box with a catchy line for young members and the exact steps (what you do, what PKBS does) for that promise; the clouds stay still while it is open. In English and Telugu. | 2026-12-15 |
| D158 | **Home logo simplified (Suresh garu).** The arch and the marigold toran are taken out of the D154 home logo, so the four words and the letters P K B S are bigger in the same space and read clearly: the words hang on thin gold threads above their letters, in light gold on the maroon card, and still change language every day. Clouds drift slower: 44 s to cross a wide screen (was 32), 20 s on a phone (was 15), a new cloud every 8 s. | 2026-12-15 |
| D159 | **Final logos (Suresh garu).** Home page: design option B, the turning mandala, big (350 px) in the middle of the maroon card with no square tile round it, so only the gold circle shows and it blends into the card. The petals turn one way and the word wheel the other; the four words light up one by one round a glowing P, which becomes PKBS with "మనసులు కలిసే వేళ" (12-second loop); the words change language every day as in D154. The temple-arch logo of D154/D158 is removed (partials/logo_toran.html deleted, now partials/logo_mandala.html). The repeated Telugu tagline under the logo is hidden on the home card, and the card grows with its content so the sign-in box is never cut off. Phone app icon: design option C, two wedding rings (gold and rose) with a heart and PKBS below (app-192.png, app-512.png, app-icon.svg), replacing option F. | 2026-12-15 |
| D160 | **Logo spells PKBS; softer clouds; "Select one" (Suresh garu).** The mandala centre no longer shows "మనసులు కలిసే వేళ" every round: it shows P with పెళ్ళిచూపులు under it, then K with కుటుంబాలు, B with బంధుత్వాలు, S with సంబరాలు, one after another (in step with the wheel word lighting up, in the day's language), and last PKBS glows (12-second loop). The eight promise clouds now each have their own colour (rose, peacock blue, saffron, royal purple, emerald, rani pink, turquoise, gold) in soft, silky mid-tones with a stronger sheen, so the colours show without outshining the pictures below. | 2026-12-15 |
| D161 | **Your approval page clearer (Suresh garu).** The words "Super Admin" no longer appear on the Super Admin's own approval list: requests at that stage show a red "You" badge (they stay listed, because a vacant State Coordinator or Regional Manager post sends requests up, and hiding them would leave families waiting with nobody able to see them); the page text names only the State Coordinator and Regional Manager. "Asked by" shows the role in its colour (State Coordinator green, Regional Manager blue, Matchmaker saffron). Every boxed form on the site (form.card.stack, and the new compact Add a service box on Wedding services, about half its old size, two columns, centred) gets a thick deep-maroon frame, a darker sand body, its title on a maroon band and short input boxes, so forms no longer melt into the page; State / Kind pickers above lists are short (230 px). Left-menu group headers (Overview, Member Portal, Wedding Portal, Finance Portal, Geo Portal ...) are a thick, glowing royal blue so they stand apart from the reddish links inside. "Open" is now "View" and sits next to "Waiting"; dates move to the last column (all three tables). View on a state now jumps down to that state's requests (it used to reload the same spot, so it looked like nothing happened). The three levels have their own bright glowing colours: State Coordinator green, Regional Manager deep blue, Super Admin red; your own level shows as a red "You" badge, so a Super Admin never sees "Super Admin" on their own list. Home page: a paper-clip note "Select one and log in" points at the two choices 3 seconds after the page opens, for 4 seconds, and again every 30 seconds while no choice is made (for everyone, every visit: the site cannot tell a new visitor from a returning one and the choice is never pre-ticked); "Create a free profile" is now a smaller "Join free" button, the same size as Log in. | 2026-12-15 |
| D162 | **Logo words follow the page language (Suresh garu).** The four mandala words follow the language the visitor picks: English normally, Telugu after "తెలుగు", and Hindi, Tamil, Kannada, Spanish or Japanese words are ready for the day those languages are switched on (replaces the daily language turn of D154). | 2026-12-15 |
| D163 | **Speed and table review (mega build).** Every page was timed as a visitor, a member and the Super Admin, counting database queries. Fixes: 6 new indexes (profiles visited_by+visited_at, requests decided_by+decided_at, vendor leads handled_by+status, ledger lead_id, blocks target_id+user_id, vendor reviews vendor_id+rating) took Finance from 0.87 s to 0.07 s; My work's monthly chart now uses one grouped query per series (was one per series per month); Reports counts all at once (was one query per row); Site Management reads portal access once per page (was once per staff member, 52 queries); Wedding businesses check list comes 50 a page with a state filter (was every business on one 1.6 MB page); the approval requests table wraps long columns so View stays on screen. Run init_db (test and live) or the new Workbench SQL to add the indexes. | 2026-12-15 |
| D164 | **No Telugu on the English site (Suresh garu).** On the English site there is no Telugu anywhere: the page title and footer tagline say "Where hearts meet", the four home pictures, the How it works pillars, the round header logo, Coming Soon, Terms and the promise boxes use English words. Everything turns Telugu only after the visitor presses "తెలుగు" (the only Telugu left on English pages is that button itself). All of these follow the chosen language through services/logo.py and t(). Checked by scanning 24 pages as a visitor and a member. | 2026-12-15 |
| D165 | **Religion first, then caste; all Telugu castes (Suresh garu).** Religion is chosen first. Caste is asked, and required, only when the religion is Hindu; for Muslim, Christian and every other religion the caste, sub-caste, "community no bar" and gothram boxes hide and are not needed. The caste list now has the Telugu communities of both Andhra Pradesh and Telangana, A to Z (Brahmin - Niyogi / Vaidiki / Other, Kamma / Chowdary, Reddy, Kapu, Munnuru Kapu, Turpu Kapu, Velama, Balija, Telaga, Ontari, Arya Vysya / Komati, Kshatriya / Raju, Golla / Yadava, Goud / Gouda, Mudiraj / Mutrasi, Padmashali, Viswabrahmin / Vishwakarma, Kuruma / Kuruba, Gangaputra, Rajaka / Chakali, Nayi Brahmin, Kummari, Madiga, Mala, Lambadi / Banjara / Sugali, Koya, Gond, Erukala and more), then "Prefer not to say"; "Other" still lets a family type their own. Father's and mother's caste use the same list. Karnataka, Tamil Nadu and Kerala communities (with sub-divisions) come when those communities open. | 2026-12-15 |
| D166 | **No Religion box (Suresh garu: PKBS is for Hindu Telugu families).** Replaces the religion part of D165. The profile no longer asks for a religion, partner preferences no longer have a religion choice, and search has no religion filter; cards show the caste instead. Caste is required for everyone, from the Telugu list (no Christian or Muslim entries); a family of any other faith or community picks "Other" and types what they want to show, so nobody is turned away. Older profiles keep their saved religion in the database, but it is not shown or used. Note from Kasi: if PKBS is described publicly as only for one religion, have a US lawyer confirm the wording first. | 2026-12-15 |
| D83 | **Admin menu on the left:** on every staff page all admin functions (People, Checks, Family, Talk, Super Admin, Member side) are in one sidebar on the left; the top header keeps only the main links; each page keeps its own small tabs (for example the Login map's 24 hours / 7 days / 30 days / year). On phones the sidebar sits on top. Login map: the Logins and People numbers for each state open the list of who logged in from there (ID, name, email, member or matchmaker, city, logins, last login); each ID opens that person's profile | Done |
| D82 | **Staff log in again; members stay logged in:** members stay logged in for 14 days. The Super Admin and Admins (Pelli Peddalu) are asked for the password again when the browser is closed or after 30 minutes with no activity. Password only, no two-step code (Suresh garu's choice, 13 Dec 2026) | Done |
| D81 | **Login map works on the live site:** Render downloads MaxMind's free GeoLite2-City file on every build (`scripts/get_geoip.py`; Build Command `pip install -r requirements.txt && python scripts/get_geoip.py`; settings `MAXMIND_ACCOUNT_ID`, `MAXMIND_LICENSE_KEY` in Render only). The laptop keeps its own copy in `data/`. If the download fails the build still goes on and the map is simply empty | Done (code); Render settings next |
| D80 | **Founding families offer is shown, not hidden:** free members see a gold "👑 Go Premium" button in the top menu and a bright offer bar on every member page ("The first 200 families save up to $50: 3 months $49 · 6 months $69 · 12 months $109 · Only N spots left! Claim my offer →") that opens the Plans page. Plans shows the list price struck through and the offer price. The code (FOUNDING3 / FOUNDING6 / FOUNDING12, made in Stripe > Coupons with a 200 limit) is applied automatically at payment; nobody types it. Spots left come from Stripe (checked every 10 minutes); a code that is used up or switched off in Stripe disappears from the site by itself. If the coupon amounts change in Stripe, change `FOUNDING` in `billing.py` too | Done |
| D79 | **Premium paid online, 3 / 6 / 12 months, one payment, no auto-renew:** list prices $69 / $99 / $159 (Assisted later about $349 for 3 months). Launch "founding families" offer $49 / $69 / $109 for the first 200 families (codes FOUNDING3 $20 off, FOUNDING6 $30 off, FOUNDING12 $50 off) through a Stripe promotion code typed on Stripe's page. Pay buttons show only after the home visit (D36); before it the Plans page offers "Book my home visit". Paying again while Premium is on adds the months on top; each Stripe payment is counted once (success page + webhook `checkout.session.completed`). Settings: `STRIPE_SECRET_KEY`, `STRIPE_PRICE_3M`, `STRIPE_PRICE_6M`, `STRIPE_PRICE_12M`, `STRIPE_WEBHOOK_SECRET`. PKBS has its own Stripe account under the same Stripe login (statement name PKBS). Price comparison: `docs/PKBS_Premium_Price_Comparison.pdf` | Done (code); Stripe set-up next |
| D78 | **Making another Super Admin stays a script, never a button:** the site lets the Super Admin make or remove Admins (Pelli Peddalu), suspend and give location search, but there is no button to make a Super Admin, so nobody can hand out the top role by mistake. To make one: the person joins first, put their email in `sql/make_super_admin.sql` and run it in MySQL Workbench on PKBS Prod (no Python script) | Decided |
| D77 | **Home sign-in panel restyled:** compact layout B (360 px wide, short 29 px boxes, sitting low under the tagline so the four pictures lead): Email and Password on the left, Log in and Create a free profile on the right, light champagne-ivory panel (so it stands out on the maroon page) with a polished gold gradient edge and a soft gold glow; white email / password boxes with gold frames; maroon links and note; "Log in" deep maroon with gold letters; "Create a free profile" polished gold with maroon letters (the main button); "Forgot password?" and "How it works" on one line. Stacks neatly on phones | Done |
| D76 | **Spotlight (profile boost):** after a member pays PKBS, the Super Admin puts their profile in the spotlight for 7, 15 or 30 days (or ends it) from a box on the profile. Spotlight profiles show first in matches and search (then Premium, then the rest) with a "🚀 Spotlight" badge. Logged in the customer log and audit; the member gets a bell. Column `pk_users.boost_until`. Price to set (O14) | Done |
| D75 | **Telugu / English:** a "తెలుగు" / "English" button in the header switches the site; the choice is kept for a year. The whole member side is translated, the standard way big sites do it: menus, home, How it works, Safety, Plans, join / login / password pages, My page, all 8 profile steps (every label and choice), search, matches, interests, messages, visitors, shortlist, settings, photos, video, selfie, the app page, notifications, Today's 5, references, success stories, wedding services, meetups and the business sign-up. Terms and Privacy stay English (the legal text). New words are added in `app/services/i18n.py`, one line per phrase. Saved values stay English in the database, so search and matching are not affected. Matchmaker and Super Admin pages always stay English (no switch shown to them) | Done (first part) |
| D72 | **Place fields stack:** Country, State and City (also native state and place) always sit one under the other in the left column, with other fields beside them on the right so the rows stay even with no gaps, on every form (profile steps, wedding-business sign-up, suggest a business). State always comes before City. The browser's saved-address autofill is turned off on these boxes, so typing a city never changes the country or state by itself | Done |
| D71 | **Family step:** "Family lives in" is now Country (India or United States), then a State from that country, then City. Father's caste and Mother's caste (same list as caste, with Other to type in) under the occupations. Brothers and Sisters: choosing how many opens one row for each, with Elder / Younger and Married / Not married; the profile shows e.g. "2: Elder (married), Younger" | Done |
| D70 | **Working status before profession** (Education and career step): Working status is required (private company, government, business, defence, not working, student). Profession (required), employer, work city and income are asked only when working; for Not working or Student they are hidden and cleared | Done |
| D69 | **Profile step pictures follow the gender:** a man sees a man's picture, a woman a woman's. The same on My page (Hello …). Once the member has a photo, their own main photo shows there instead, with "Change my picture" (or "Add my picture") under it | Done |
| D38 | **Private customer log:** on every customer's profile, matchmakers write as many entries as they like (home visit, call, note, concern). Every matchmaker and the Super Admin read the whole history; the customer never sees it. Entries cannot be edited | Done |
| D39 | **Ask Super Admin to validate:** a matchmaker can post a log entry that goes to the Super Admin's "To validate" queue; the Super Admin checks, writes what they found and marks it checked | Done |
| D19 | Personal pictures saved as files (one folder per member), only the path kept in the database | Decided; live storage choice open (O10) |

## 3. People and roles

| Role | Code | Can do |
|---|---|---|
| Visitor | none | Home, safety tips, plans, join, log in. Sees **no** profiles. |
| Member | 1 | Own profile and photos, matches, search, interests, shortlist, chat (rules below), block, report, settings |
| Admin | 2 | Check profiles and photos, handle reports, suspend and reactivate members, see admins by area |
| Super Admin | 3 | Everything an Admin does, plus make or remove Admins, the audit log, and the site switch |

A profile can be made **for**: myself, my son, my daughter, my brother, my sister, a relative or a friend.

## 4. What the site must do

### 4.1 Accounts
- Join: who it is for, bride or groom, first name, date of birth (**18 or over**), email, password.
- Password: at least 8 characters and not a common password. Stored only as a secure hash.
- Email confirmation link. Profiles can't be sent for checking until the email is confirmed.
- Log in: limited to 8 tries per email in 15 minutes, then wait.
- Forgot password: emailed link, works **once** and for **1 hour** only.
- Changing the password logs out every other device.

### 4.2 Profile (8 steps + photos)
Every field Shaadi.com and BharatMatrimony ask for is here, each once (D40). New ones are marked **(new)**.
Only the starred basics are required; the rest are optional. Fields shown in two columns.

1. **About the person**: for whom, names, height, marital status, children, mother tongue, religion, community,
   community no bar; **(new)** sub-caste, gothram, physical status, weight, body type, blood group
2. **Where you live**: country first (United States only for now, D68), then state and city, residency (citizen, green card, visa), grew up in; **(new)** citizenship,
   ZIP code (never shown to members), native state in India, native place / hometown
3. **Education and career**: education, field, profession, employer, income; **(new)** college / university,
   employed in (private, government, business, defence, not working, student), work location
4. **Family**: family type, values, parents' work, siblings; **(new)** family status, where the family lives,
   brothers / married, sisters / married, "About our family"
5. **Lifestyle**: diet, smoking, drinking; **(new)** hobbies and interests (25 choices), languages spoken
6. **Horoscope** (optional): star, rasi, manglik, birth time and place; **(new)** horoscope match (must / not necessary)
7. **In their own words**: about, phone; **(new)** contact person and relation, other phone, best time to call
   (all contact details shared only after both accept). Phone numbers, emails and links are blocked in every text box.
8. **Partner preferences**: age, height, marital status, religions, languages, states, education, diet; **(new)**
   community, residency, profession, minimum income, smoking, drinking, manglik, physical status, "What we are looking for"
9. **Photos**: up to 6; location data is removed; visible to all members, only to accepted members, or hidden

Left out on purpose: **complexion / skin tone** (Shaadi.com removed it in 2020 after complaints; we do not ask it).
An older database gets the new columns automatically the next time the site starts (no rebuild needed).

Status path: **draft → pending → approved** (or **rejected** with a reason, then fix and resend).

### 4.3 Matching and search
- Matches are ranked by the smart match score (D56), best first, with the reasons on each card.
- **Matches**: people who fit my wishes **and** whose wishes I fit (both ways).
- **Search**: age, state, religion, language, community, education, diet, residency, with photo only.
- **Go to PK number**: every member has a number such as PK10234.
- Only approved, visible, active members of the other gender appear; blocked people never appear.
- Premium members rank higher in search.

### 4.4 Interests and connections
- Send interest with a short note. Needs my own profile approved; free members get 5 a day.
- One interest per pair and direction; never to yourself.
- The receiver accepts or declines; the sender can withdraw while it is still waiting.
- Accepted means **connected**: "accepted-only" photos open.

### 4.5 Talking
- After both accept and **at least one is Premium**, both see full name, phone, email and chat.
- If neither is Premium, both see an invitation to upgrade; either one upgrading opens it for both.
- Messages are only between connected members.

### 4.6 Premium (same format as the big sites, D35)
- Gives: unlimited interests, "who viewed me", higher ranking, and opens talking (full contact and chat) for the pair.
- Admins are treated as Premium so they can check everything.
- Paid through Stripe: 3 / 6 / 12 months, one payment each, no auto-renew (D79).

**How the big sites charge (US App Store prices, checked December 2026)**

| Site | Free | Paid plans (USD) | Extra |
|---|---|---|---|
| Shaadi.com (NRI app) | join, profile, browse, send interest | Gold 3 months $109.99 · Diamond 6 months $159.99 · Platinum+ 12 months $349.99 | "Plus" plans add top placement; Personalised plan gives a relationship advisor |
| BharatMatrimony | join, profile, browse, send interest | Gold 3 months $109.99 · Diamond 3 months $139.99 · Platinum 3 months $169.99 · 6-month plans $199.99 to $299.99 | Profile highlighter $9 / 15 days; assisted service "TUM" $399.99 |

What their paid plans open: contact numbers, unlimited chat, hidden photos and full names, voice and video calls, WhatsApp.

**PKBS proposal (Suresh decides, open item O4)**

| Plan | Length | Proposed price | Gives |
|---|---|---|---|
| Free | always | $0 | join, 8-step profile, photos, matches, search, 5 interests a day |
| Premium | 3 months | $69 list, $49 founding offer (D79) | everything above + unlimited interests, who viewed me, contacts and chat |
| Premium | 6 months | $99 list, $69 founding offer | same, longer |
| Premium | 12 months | $159 list, $109 founding offer | same, best value |
| Pelli Pedda Assisted | 3 months | about $349 (later) | a matchmaker from your area searches, shortlists and talks to the other family for you |

**How PKBS is different from them**
- **Home visit (D36):** before Premium opens, a matchmaker (పెళ్ళి పెద్ద) from the member's own city or state goes to the family's home, meets the parents, takes the photos and checks every detail in person, and writes it in a visit log. The big sites only check online.
- Made for families: a parent can create and run the profile for a son or daughter.
- Telugu culture in the look and words (Pellichupulu · Kutumbalu · Bandhutvalu · Sambaralu).
- Lower prices than the big sites, and no free trial (D3).
- Privacy: a member who leaves is fully removed; only an anonymous history line is kept (D32).

### 4.7 Safety
- **Block**: both disappear for each other everywhere.
- **Report** with a reason, optionally also blocking. Goes to the admin team.
- Admin can suspend: the account stops and all its sessions end at once.
- A visitor never sees profiles. Members see first name + initial until connected.

### 4.8 Admin and Super Admin
- Customer log on every profile (D38) and the Super Admin's "To validate" queue (D39). Voice/video calls (9.1).
- Queues: profiles to check, photos to check, reports.
- Members list: find by email, name or PK number; suspend or reactivate.
- **Admins by area**: one tab per state, admins listed by city.
- Super Admin: make or remove Admins, audit log of every admin action.

### 4.9 Settings
- Change password, hide profile (out of search, data kept), delete account (everything removed).

### 4.10 Success stories (Sambaralu)
- **Public page** "Success stories": anyone can see it, with no login, because happy couples build trust for new
  members. A link from the home page and the menu.
- **Who can send one:** two members who connected on PKBS. One partner fills in a short form: a photo of the two of
  them, a few lines of their story, wedding or engagement date (optional), city and state.
- **Both must agree:** the other partner gets a notice on their PKBS page and must press "Yes, share our story".
  Nothing is shown until both agree.
- **Admin checks it:** stories wait in an admin queue (approve / reject with reason), like profiles.
- **Privacy:** first names only (for example "Priya & Arjun, Dallas"); no surnames, phone or email. Either partner can
  remove the story any time.
- **Found my match:** sending a story also offers to hide both profiles from search, with one click.
- **Data:** table `pk_stories`: id, the two members (linked to `pk_users`, cleared if an account is deleted), names
  shown, story text, photo file path, date, city, state, status (waiting for partner / pending / approved / rejected),
  who approved and when.

### 4.11 Coming Soon switch
- `UPDATE pk_site_switch SET live = TRUE;` opens the site within 30 seconds; `FALSE` shows Coming Soon.
- While off: visitors see only Coming Soon; admins can still log in and test the full site.
- A new database always starts OFF. The table holds exactly one row and only true/false.

### 4.12 Home visit before Premium (D36, to build)
1. **Free first:** anyone joins free, builds a profile, looks at matches and sends a few interests (like the big sites).
2. **Wants to subscribe:** the member presses "Subscribe" and chooses a Premium plan. The matchmaker for their city
   (else state) is assigned as today (D23).
3. **Schedule a day (built, D55):** the matchmaker opens visit times on their calendar; the member picks one on
   My page ("Book your home visit"); both get an email.
4. **Visit in person, always:** the matchmaker goes to the address on the profile, meets the person and the
   parents, takes the photos there, and checks: community / caste, job and employer, education, family details,
   address. No video visits.
5. **Visit log:** the matchmaker writes what they found in the customer's private log (D38, already built):
   who was met, each detail checked, anything suspicious. Any number of entries, kept for every matchmaker and the
   Super Admin to read later; the customer never sees them. If unsure, "Ask Super Admin to validate" (D39).
6. **Result:** all good → payment goes through and Premium opens, with a "Verified by పెళ్ళి పెద్ద" badge on the
   profile. Something not true → the matchmaker explains what to fix; no charge.
7. The visit is included in the Premium price (no separate fee).

Built with `pk_visit_slots` (the calendar) and `pk_member_log` (what was found). Still to build: payment opening Premium only after the visit.

## 5. Data design

Every link between tables is a real foreign key checked by the database. Rules (CHECK) stop impossible
values: an unknown status, an interest to yourself, a second switch row, a height outside 120 to 230 cm.

| Table | Holds | Linked to |
|---|---|---|
| `pk_users` | account, role, plan, login safety | parent of everything |
| `pk_profiles` | the profile and partner wishes | one per user, deleted with the user |
| `pk_photos` | photos and thumbnails | user, deleted with the user |
| `pk_interests` | who sent interest to whom, status | both users, deleted with either |
| `pk_messages` | chat between connected members | both users |
| `pk_shortlist`, `pk_blocks`, `pk_views` | member lists | both users |
| `pk_reports` | safety reports | kept; the user link is cleared if an account is deleted |
| `pk_audit` | every admin action | kept; the user link is cleared if an account is deleted |
| `pk_login_events` | where each join / login came from (city, state, country, map point; address kept only as a hash) | user, deleted with the user |
| `pk_departed` | private history of members who left (no name, photos or messages; email only as a hash) | former matchmaker, cleared if deleted |
| `pk_videos` | one short video per member, waiting or approved | user, deleted with the user |
| `pk_selfies` | a live selfie waiting for the photo check (deleted after) | user, deleted with the user |
| `pk_notifications` | the bell: what is new for each member | user, deleted with the user |
| `pk_daily_picks` | today's 5 for each member (composite key: member, day, person) | both users |
| `pk_site_switch` | the one ON/OFF row | none |

The full design (every column, its type and size, primary and composite keys, links and indexes) is in
**Appendix A** at the bottom. It is made from the code each time the PDF is built, so it always matches.

## 6. Workflows

All workflow diagrams are in **Appendix B** at the bottom, one per page. They are redrawn from
`docs/FLOW.md` each time the PDF is built, and updated whenever a requirement changes.

| Diagram | Shows |
|---|---|
| B1 | Behind the scenes: laptop → GitHub → Render → live site, the databases, and every outside service (Google AI, Resend email, Stripe, map file) |
| B2 | Every path a member can take: each page and what can be done on it |
| B3 | The whole life cycle: site switch, join, returning members, matchmaker assigned, approval, matches, interests, Premium, reports, settings, leaving |
| B4 | A member's journey, step by step |
| B5 | One interest, from sent to talking |
| B6 | Who can see what (visitor, member, matchmaker, Super Admin) |
| B7 | Matchmakers and the Super Admin: customer and matchmaker management, bulk actions, login map, members who left |
| B8 | Where things run (short version of B1) |
| B9 | The tables and their links (short map; Appendix A has every column) |

## 7. Look and feel

- **Colours** from the theme picture: maroon, green, deep teal, orange-red on cream, with gold lines.
- A thin four-colour band under the top menu on every page; the tagline in the footer.
- **Logo**: PKBS in a maroon medallion; the four words turn slowly around it, each in its colour.
- **Home page** follows the picture, inside a rich maroon-velvet card with gold glow, gold dots and
  floating gold sparkles (the same richness as Natle's home page). Four corner pictures from the theme picture,
  each with its word as a coloured badge: **Pellichupulu** (couple, top left), **Kutumbalu** (family, top right),
  **Bandhutvalu** (family members together, bottom left), **Sambaralu** (jasmine and mangalsutra plate, bottom right).
  In the middle: the turning logo, the four cloud badges, the tagline, and login with "Create a free profile".
- **Pictures** (drawn by us, sharp at any size), one for each place:

| Where | Picture |
|---|---|
| About the person | A young woman with jasmine |
| In their own words | A young man |
| Where you live | Traditional house with pillars, kolam, tulasi and coconut tree |
| Education and career | A graduate with books and laptop |
| Family | Grandparents and parents sitting together, talking |
| Lifestyle | Trekking in the hills |
| Horoscope | Rasi wheel with a lit diya |
| Partner preferences | Couple exchanging garlands under a mandapam |
| Photos | Picture frames and a camera |
| Log in, join, forgot password | Couple, garlands, home; jasmine and banana-leaf corners |

### 7.1 Photo-style pictures (plan)

The drawings can be replaced by photo-style pictures made by an image service, using
`scripts/make_photos.py`. The site shows the photo when it exists and the drawing when it does not.
All pictures share one style (warm golden light, cream and gold, maroon, green, teal and orange-red silks,
jasmine and marigolds) and show made-up people only, with no text or logos.

| Picture | Shape | Where | What it shows |
|---|---|---|---|
| hero_couple | 3:4 | Home top left; Log in | Bride and groom in South Indian wedding clothes, smiling at each other |
| hero_family | 3:4 | Home top right; My page | Three generations laughing together on a carved sofa |
| basics | 3:4 | Step 1 About the person | Young woman in a maroon silk saree, jasmine in her hair |
| about | 3:4 | Step 7 In their own words | Young man in a cream kurta with angavastram |
| location | 4:3 | Step 2 Where you live | Traditional house: tiled roof, pillared veranda, kolam, tulasi, coconut trees |
| career | 4:3 | Step 3 Education and career | Graduate in cap and gown in a library |
| family | 4:3 | Step 4 Family | Family talking over tea in a courtyard, swing behind |
| lifestyle | 4:3 | Step 5 Lifestyle | Young couple trekking on a mountain trail at sunrise |
| horoscope | 1:1 | Step 6 Horoscope | Brass diya beside an astrology chart, marigolds |
| partner | 4:3 | Step 8 Partner preferences; Join | Garland exchange under a mandapam |
| photos | 1:1 | Photos page | Family photo album and a camera with jasmine |
| location_city | 4:3 | Spare | American suburban home with rangoli and marigold garland |

**Home page corners with the same people as the theme picture** (`--from-picture`): the theme picture is sent to
Google's Gemini image model as a reference, and it makes four new scenes with those same people:
**Pellichupulu** (the young woman offers coffee and sweets at the marriage meeting, parents watching),
**Kutumbalu** (one whole family together at home), **Bandhutvalu** (the bride's and groom's fathers greet each
other, the two mothers hold hands), **Sambaralu** (celebrating after the wedding with both families). About $0.16.

Cost: about $0.04 a picture with Google Imagen 4 (about $0.50 for all 12), or about $0.20 each with
OpenAI. Keys and the model name stay in `.env` (`IMAGE_PROVIDER`, `IMAGE_MODEL`, `GOOGLE_API_KEY`,
`OPENAI_API_KEY`). Model names change often (OpenAI retired two image models in 2026), so the model is a setting.

### 7.2 Proposed: "My PKBS pictures" (personal pictures, seen only by the member)

**Idea (Suresh, 10 Dec 2026):** after a member joins and logs in, PKBS makes pictures of **them** from their
own photo, in the theme style: on the home page as the bride or groom, in front of a traditional house, as a
graduate, with family, trekking. Each page shows the member's own picture instead of the general one.
**Only that member (when logged in), Admins and the Super Admin can see them. Visitors and other members never can.**

How it would work:
1. **During registration**, on the photos step, the member ticks a clear consent box: their photo is sent to the
   image service to make their own set of pictures, nobody else but admins can see them, and they can delete
   them any time.
2. As soon as an admin **approves** the main photo, PKBS calls the image API in the background and makes the
   **whole set at once**: one picture with the member's own face for every area of the site (home page, each
   profile step, photos page, My page). Making them only after approval means we never pay for fake or
   unsuitable photos.
3. Wherever the member goes on the site, that area shows **them**: themselves as the bride or groom on the home
   page, in front of a traditional house on "Where you live", as a graduate on "Education", with family on
   "Family", trekking on "Lifestyle", and so on.
4. **Storage: files in a folder, the path in the database.** Each picture is saved as a file, one folder per member:
   `member_pictures/<member id>/<scene>.jpg` (for example `member_pictures/10234/pellichupulu.jpg`). The database keeps
   only the path, in a new table `pk_my_pictures`, so admins can preview every picture a member has in one place.
5. Pages use: the member's own picture, else the photo-style picture, else the drawing.
6. **Made once, kept for life.** The set is made one time, when the profile is approved, and kept for the member's
   whole time on PKBS. It is never remade on each visit, so each member costs us only once. A new set is made only
   if the member replaces their main photo and an admin approves it (how often to allow this is still to decide).
   The member can "Delete all" at any time; the set is also deleted with the account.

Table `pk_my_pictures` (one row per picture):

| Column | Holds |
|---|---|
| `id` | number |
| `user_id` | the member; linked to `pk_users`, deleted with the account (and the files are removed too) |
| `scene` | pellichupulu, kutumbalu, bandhutvalu, sambaralu, location, career, lifestyle ... (one of each per member) |
| `file_path` | where the file is, e.g. `member_pictures/10234/pellichupulu.jpg` |
| `source_photo_id` | which approved main photo it was made from |
| `model`, `cost_cents`, `created_at` | which image model made it, what it cost, when |

Rules: the folder is **private**, never under `static/`, so nobody can open a picture by guessing its address. Every
picture is served through a checked page (member themselves, Admin or Super Admin only), as in 7.2 above.
Admins get a "Member pictures" page that shows the whole set for one member.

**Where the folder lives on the live site**: Render wipes a service's own disk on every deploy and restart, so
pictures saved there would disappear. Two choices:

| Choice | Cost | Note |
|---|---|---|
| Render persistent disk mounted at `member_pictures/` | about $0.25 per GB a month, needs a paid instance | Simplest; one server only |
| Cloud file storage (Cloudflare R2, Amazon S3, Google Cloud Storage) | Small; R2 has a free tier | Path in the database becomes the file's key in the bucket; grows without limit |

About 8 pictures × 200 KB = 1.6 MB per member, so 2,000 members ≈ 3.2 GB. On the laptop it is just a folder
(kept out of Git).

Points to decide:

| Point | Note |
|---|---|
| Cost | About 8 pictures × $0.04 to $0.20 ≈ $0.30 to $1.60 per member. For 2,000 members: about $650 to $3,200. A good **Premium perk**, or one free set per member |
| "Different ages" | Showing someone younger or older can feel odd; suggest the same age in different scenes, with an optional "our wedding day" picture |
| Privacy | The photo goes to an outside service: say so in the Privacy page, and pick a service that does not train on our pictures |
| Safety | Only the member's own photo, only after admin approval; pictures of other people cannot be uploaded for this |
| Service rules | Each image service has rules about editing photos of real people; check before building |
| Who sees them | The member (when logged in), Admins and the Super Admin. Never visitors, never other members, never in search or matches |
| No downloading | Admins and the Super Admin can only **view** them: no download button, no "save image", no dragging; shown with a faint "PKBS · admin view" mark; the page tells the browser not to keep a copy. Every admin view is written in the audit log. Note: no website can fully stop a screenshot or a phone camera, so the mark and the log are what make misuse traceable |

Status: **proposal**, waiting for Suresh's go-ahead (open item O9).

## 8. Where it runs

| Part | Laptop (development) | Production |
|---|---|---|
| Code | `C:\kolluru\suresh_vc_workspace\pkbs`, venv `pkb_env` | GitHub `soasap/pkbs` → Render |
| Database | **Test** database (`DATABASE_URL_TEST`) or the local file | **Production** database (`DATABASE_URL`) on Aiven |
| Site switch | ON (to try everything) | OFF until launch day |
| Test data | Yes (`scripts/load_test_data.py` adds, `scripts/remove_test_data.py` removes) | **Never**: the script refuses |

![Where it runs](4_where_it_runs.png)

## 9. Calling and video

Goal: admins can call members, and connected members can talk by voice or video, **without anyone
showing their own phone number**. Prices checked on 10 December 2026.

| Option | What it gives | Cost | Good | Watch out |
|---|---|---|---|---|
| **Jitsi Meet** (open source, run by us) | Video and voice inside the PKBS page, no phone numbers | Free software; we pay for a small server | No numbers shared; we control it | Someone must run and update the server |
| **Jitsi as a Service** (JaaS, by 8x8) | Same Jitsi video, hosted for us | Free for unlimited minutes on up to 25 endpoints, then paid packages | Easiest way to put video in the site | Price above the free part not listed publicly |
| **Twilio** (pay as you go) | A PKBS phone number; admins call members from the browser; masked calls between members | Number $1.15/month; calls to US phones about 1.4¢/minute; browser leg 0.4¢/minute; recording 0.25¢/minute | Real phone calls, numbers stay hidden, can record for safety | Costs grow with minutes; needs development |
| **Google Voice** (free Basic plan, US) | Each admin gets a free US number for calls and texts | Free; paid plans $10 or $20 per month per person | Zero cost to start | Meant for personal use; 200 separate Google accounts to manage; no link to the site |
| **WhatsApp / WhatsApp Business app** | Free voice and video calls | Free | Everyone already has it | Shows phone numbers; needs one phone per admin; nothing in the site |

**Rough example (Twilio)**: 10,000 minutes a month of admin calls to members' phones is about
10,000 × (1.4¢ + 0.4¢) ≈ **$180 a month**, plus $1.15 for the number.

**Suggestion for discussion**

1. **Members ↔ members**: video and voice inside PKBS with Jitsi, opened only for a connected pair that can
   talk (same rule as chat). No numbers are ever shared. Start on the JaaS free part; move to our own
   Jitsi server when we grow.
2. **Admins → members**: start with one PKBS Twilio number and browser calling from the admin
   pages, so admins never use their own phones and every call is logged. Google Voice is the
   zero-cost stop-gap for a few admins while we build it.
3. Decide after a month of real numbers.

### 9.1 Built: matchmaker calls with Jitsi (free)
- **Who can call:** matchmakers and the Super Admin, from Customers (📞 voice / 🎥 video on each row), from
  Matchmaker management (Super Admin calling a matchmaker) and from any profile page. Members cannot start calls.
- **How it works:** each call gets a random room name (table `pk_calls`). The call opens in a new tab for the
  caller. The person sees a green "… is calling you · Join call" bar on every PKBS page for 30 minutes or until the
  caller presses End. Only that person can open their call.
- **No phone numbers** are shown to either side; nothing from our database goes to Jitsi except the random room name.
  Calls are encrypted on the way and not recorded.
- **Calls page** (admin tab "Calls"): a matchmaker sees their own calls, the Super Admin sees everyone's; Rejoin / End.
  Every call is also written to the audit log.
- **Service:** setting `JITSI_DOMAIN`, default `meet.jit.si` (free, run by 8x8). On meet.jit.si the caller signs in
  once with Google, GitHub or Facebook to open the room; the person joins without an account.
- **Full privacy later:** run our own Jitsi server (free software, about $10–$20 a month for the server) and set
  `JITSI_DOMAIN` to it. No code change.
- **Next (not built):** calls between two connected members (same rule as chat); real phone ringing via Twilio.

## 10. Project rules (security)

- Secrets (keys, passwords, database addresses) live only in `.env`, Render and GitHub secrets, never in chat or in Git.
- Test and seed scripts never touch the production database; live scripts ask for `--live` and typing YES.
- Render never gets `DATABASE_URL_TEST`. Check `git status` before every push.
- Test data uses `example.com` emails only.
- Photos have location data removed and are shown only through a permission check.

## 11. Go-live checklist

1. Test on the laptop with test data until it feels right.
2. Create the **pkbs** (production) and **pkbs_test** databases in Aiven, each with its own user.
3. Run `scripts/init_db.py --live` (switch starts OFF), push to GitHub, create the Render service.
4. Point the PKBS domain at Render; certificate issued.
5. Join on the live site, then run `sql/make_super_admin.sql` (with your email) in Workbench on PKBS Prod.
6. Add Resend and Stripe keys on Render.
7. Add a Render **Cron Job** for Today's 5: `python scripts/send_daily_matches.py` every day at 7 AM Eastern (D63).
8. Live site shows Coming Soon; admins test it signed in.
9. Launch day: `UPDATE pk_site_switch SET live = TRUE;`

## 12. Open items

| # | Item | Who |
|---|---|---|
| O1 | Community / caste list | Suresh |
| O2 | Exact PKBS domain | Suresh |
| O3 | Calls: stay on free meet.jit.si, or own Jitsi server later; member-to-member calls? (9.1) | Suresh + Kasi |
| O4 | Premium prices: 3 / 6 / 12 months and the Assisted plan (proposal in 4.6) | Suresh |
| O5 | Aiven production and test databases | Suresh (Kasi guides) |
| O6 | Photo-style pictures: get a Google AI Studio key, run `scripts/make_photos.py` | Suresh (script ready) |
| O7 | Cream background: keep or change | Suresh |
| O8 | Other countries after the US | Later |
| O9 | "My PKBS pictures" (7.2): go ahead? free set or Premium perk? | Suresh |
| O12 | Matchmaker pay amounts: the commission % on Premium and the marriage bonus (way decided in D65); contractor and tax rules with the lawyer | Suresh |
| O14 | Spotlight price (7 / 15 / 30 days) | Suresh |
| O13 | Wedding-business fee amounts: monthly listing and featured fees (way decided in D66); booking commission later | Suresh |
| O11 | Lawyer to review Terms and Privacy (governing state, arbitration, auto-renew rules) before launch | Suresh |
| O10 | Where member picture files live on the live site: Render disk or cloud storage | Suresh + Kasi |

## 13. Change log

| Version | Date | What changed |
|---|---|---|
| 2.9 | 11 Dec 2026 | Whole member side in Telugu (D75); Spotlight / profile boost by the Super Admin (D76); staff always English |
| 2.8 | 11 Dec 2026 | Telugu / English switch: menus, home, My page and profile steps in Telugu (D75) |
| 2.7 | 11 Dec 2026 | Saved searches for Premium with morning email of new matches (D73); Super Admin gives or removes Premium by hand with how they paid (D74) |
| 2.6 | 11 Dec 2026 | Profile form page rewritten cleanly: every step is drawn as rows of two fields (left, right) from one layout list, so fields always line up; browser address autofill off on country/state/city; checked in a browser on all 8 steps and on a phone |
| 2.5 | 11 Dec 2026 | Caste required with Other box (D67); Where you live with Country first, US or India (D68); step pictures by gender and own photo with Change my picture (D69); Working status before profession (D70); Family step with country/state/city, parents' caste and a row per brother and sister (D71); Country, State, City stacked in one column everywhere (D72). Zoho SPF + DKIM verified, Resend pkbs.com verified, PKBS sending key in .env |
| 2.4 | 11 Dec 2026 | Five world-class features built: video profile (D59), selfie photo check with ✔ Photo verified (D60), kundli 36-guna match (D61), phone app + notification bell (D62), Today's 5 daily matches with morning email (D63). Super Admin menu in groups reaching every feature (D64). Matchmaker pay: monthly commission + marriage bonus (D65); business fees: monthly listing + featured, booking commission later (D66). 4 new tables. Strengths sections 11 and 12. Audio training guide (new customer, trainee matchmaker, Super Admin, questions to ask) (`docs/PKBS_Audio_Guide.txt`; `scripts/make_audio_guide.ps1` makes `docs/PKBS_Audio_Guide.wav` with the Windows voice, kept out of git) |
| 2.3 | 10 Dec 2026 | Wedding services marketplace (D58). Terms, refund policy and privacy page drafted (D57). Smart match score (D56). Home-visit calendar (D55) and success stories (D22) built. Seven new family features built (D48 to D54): home-visit seal, parents' login, pellichupulu, references, blurred photos, wedding services, meetups; 5 new tables. Send email from profile and to ticked people (D46); contact@pkbs.com live on Zoho (D47); seven planned ideas (D48 to D54, strengths section 9). My work pages with charts (D44); strengths document (D45). Account status Active / Deactivated / Hidden / Removed (D42); ID documents seen, not stored (D43); hidden profiles always visible to matchmakers; footer and My page menu restyled. Profile fields from Shaadi.com and BharatMatrimony added, two-column form (D40). Zoho email planned (D41). Private customer log for matchmakers (D38, table pk_member_log) and "Ask Super Admin to validate" queue (D39). Home visit gates Premium, always in person, visit log, included in Premium (D36, 4.12); Admin = Pelli Pedda = Matchmaker (D37). Matchmaker voice/video calls with Jitsi (9.1, table pk_calls). Home visit by a matchmaker before sign-in is what makes PKBS different (D36, 4.12, shown on How it works). Plans follow the big sites' format (D35, 4.6 with their prices and our proposal). Test-data scripts: `load_test_data.py` adds, `remove_test_data.py` removes. New diagrams: behind the scenes (B1) and every member path (B2). Appendix A: full database design (tables, columns, sizes, keys, links) made from the code; Appendix B: all workflows at the bottom; life-cycle and matchmaker diagrams updated |
| 2.2 | 10 Dec 2026 | Returning members recognised; matchmaker pins on the login map |
| 2.1 | 10 Dec 2026 | Private history of members who leave, reason for leaving, richer look |
| 2.0 | 10 Dec 2026 | Matchmakers (Pelli Peddalu), customer and matchmaker management, login map, highlighted tabs |
| 1.9 | 10 Dec 2026 | Admin per member, admin landing page, Find page, step ribbon (D23 to D26) |
| 1.8 | 10 Dec 2026 | Added success stories (4.10) |
| 1.7 | 10 Dec 2026 | One-screen home page, "How it works" page, maroon header with toran and hanging garlands |
| 1.6 | 10 Dec 2026 | Member pictures: files in a folder per member, path in `pk_my_pictures`, admin preview, live storage options |
| 1.5 | 10 Dec 2026 | Personal pictures are made once per member and kept for life (7.2, D18) |
| 1.4 | 10 Dec 2026 | Four home scenes made from the theme picture's people (Pellichupulu, Kutumbalu, Bandhutvalu, Sambaralu) |
| 1.3 | 10 Dec 2026 | Home page: four corner pictures with word badges, rich maroon and gold card like Natle |
| 1.2 | 10 Dec 2026 | Added the proposal for personal pictures made from the member's own photo, seen by the member and admins only (7.2) |
| 1.1 | 10 Dec 2026 | Added the photo-style picture plan (7.1) and the script that makes them |
| 1.0 | 10 Dec 2026 | First full version: requirements, decisions, data design, 7 workflow diagrams, theme, pictures, calling analysis, go-live list |
