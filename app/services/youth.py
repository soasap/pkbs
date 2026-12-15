"""What makes PKBS different for young members (D135-D137, from the youth comparison of 15 Dec 2026).

D135  You decide, your family supports: a parents' login can suggest a profile (it lands on the member's
      shortlist marked "Suggested by your family" and rings the bell). Only the member sends or answers interests.
D136  100% real people: only a checked member (photo verified with a live selfie, or met at home by the
      matchmaker) can send interests or messages. Cards and profiles show "Real person, checked by PKBS".
D137  No ghosting: every interest gets "Yes" or "No thanks" within 7 days. Day 5: a reminder on the bell.
      Day 7 passed: the member's matchmaker is told and calls. One "Need more time" adds 7 days.
      The profile shows how many interests the member answered on time.
D140  Who runs the profile (asked at sign-up): "I run it, my family supports" or "My parents run it with me".
      When parents run it, accepting an interest needs a tick: "our son / daughter said yes".
D141  Profile prompts: up to 3 short answers to fun questions ("My perfect Sunday...") shown on the profile.
D142  Video first: cards show "Video intro"; the profile shows the 30-second video above the photos.
D143  Privacy: hide my profile from people at my own company; browse quietly (no "who viewed me" trace).
D144  Modern meetups: each meetup has a style (cricket, hike, coffee, volunteering, festival, family).
D145  Talk before yes: after connecting, guided topics (money, in-laws, roles...) both can tick as talked about.
D146  Engaged: "We are engaged" on the talk page tells both matchmakers and opens the wedding plan and story.
D150  Referrals: every member has an invite link. When the invited family finishes its home visit and checks
      (cleared), the member who invited them gets one free month of Premium - once per family. Fake families
      cannot earn it, because nobody is cleared without a matchmaker's visit.
"""
import re
from datetime import datetime, timedelta

from app import db
from app.services import members, notify

ANSWER_DAYS = 7        # D137: days to answer an interest
REMIND_DAY = 5         # D137: reminder on this day
MORE_TIME_DAYS = 7     # D137: one "Need more time" adds this many days


# ---------- D136: real people only ----------
def is_real(p) -> bool:
    """True when a person at PKBS has checked this member: a live selfie matched the photos, or the matchmaker
    visited the family (cleared = visit and checks done)."""
    return bool(p and (p.get("photo_verified_at") or p.get("visited_at") or p.get("cleared_at")))


# ---------- D137: no ghosting ----------
def _dt(v):
    return datetime.fromisoformat(v) if isinstance(v, str) else v


def due_at(i: dict) -> datetime:
    """When this interest must be answered."""
    return _dt(i["created_at"]) + timedelta(days=ANSWER_DAYS + (MORE_TIME_DAYS if i.get("more_time") else 0))


def days_left(i: dict) -> int:
    return (due_at(i).date() - db.now().date()).days


def can_ask_more_time(i: dict) -> bool:
    return i["status"] == "sent" and not i.get("more_time") and days_left(i) >= 0


def ask_more_time(iid: int, uid: int) -> bool:
    """D137: the receiver asks for 7 more days, once. The sender is told politely."""
    i = db.query("SELECT * FROM pk_interests WHERE id = ? AND to_id = ?", (iid, uid), one=True)
    if not i or not can_ask_more_time(i):
        return False
    db.execute("UPDATE pk_interests SET more_time = 1 WHERE id = ?", (iid,))
    notify.add(i["from_id"], f"{members.display_name(members.profile(uid))} is thinking about your interest and will "
                             f"answer within {MORE_TIME_DAYS + max(days_left(i), 0)} days.")
    return True


def reply_record(uid: int) -> tuple:
    """(answered on time, all that had to be answered) for interests this member received. Interests still
    inside their time are not counted, so a new member starts clean."""
    rows = db.query("SELECT created_at, answered_at, status, more_time FROM pk_interests WHERE to_id = ?", (uid,))
    now = db.now()
    done = total = 0
    for r in rows:
        due = due_at(r)
        if r["status"] == "sent" and due >= now:
            continue                       # still has time
        total += 1
        if r["answered_at"] and _dt(r["answered_at"]) <= due:
            done += 1
    return done, total


def nudge_overdue() -> dict:
    """D137 daily job (scripts/send_daily_matches.py): day-5 reminders to the member, and a note to the member's
    matchmaker when 7 days have passed with no answer. Each is sent once per interest."""
    now = db.now()
    sent = {"reminders": 0, "matchmaker": 0}
    rows = db.query("SELECT i.*, u.admin_id FROM pk_interests i JOIN pk_users u ON u.id = i.to_id "      # last 30 days only,
                    "WHERE i.status = 'sent' AND (i.reminded_at IS NULL OR i.escalated_at IS NULL) "     # so old ones never
                    "AND i.created_at > ?", (now - timedelta(days=30),))                                 # flood the bell
    for i in rows:
        left = (due_at(i) - now).total_seconds() / 86400
        who = members.display_name(members.profile(i["from_id"]))
        if i["reminded_at"] is None and left <= ANSWER_DAYS - REMIND_DAY and left > 0:
            notify.add(i["to_id"], f"Please answer {who}'s interest: Yes or No thanks. "
                                   f"{max(int(left), 1)} day{'s' if int(left) != 1 else ''} left.", "/interests")
            db.execute("UPDATE pk_interests SET reminded_at = ? WHERE id = ?", (now, i["id"]))
            sent["reminders"] += 1
        if i["escalated_at"] is None and left <= 0:
            name = members.display_name(members.profile(i["to_id"]))
            if i["admin_id"]:
                notify.add(i["admin_id"], f"No answer in {ANSWER_DAYS}+ days: {name} has not answered {who}'s interest. "
                                          "Please give them a call.", f"/profile/{i['to_id']}")
                sent["matchmaker"] += 1
            db.execute("UPDATE pk_interests SET escalated_at = ?, reminded_at = COALESCE(reminded_at, ?) WHERE id = ?",
                       (now, now, i["id"]))
    return sent


def overdue_count() -> int:
    """For the Super Admin alerts: interests past their answer time."""
    t = db.now()
    return db.scalar("SELECT COUNT(*) AS n FROM pk_interests WHERE status = 'sent' AND "
                     "((more_time = 1 AND created_at < ?) OR ((more_time IS NULL OR more_time = 0) AND created_at < ?))",
                     (t - timedelta(days=ANSWER_DAYS + MORE_TIME_DAYS), t - timedelta(days=ANSWER_DAYS))) or 0


# ---------- D141: profile prompts ----------
PROMPTS = ["My perfect Sunday looks like...", "A Telugu movie I can watch again and again...",
           "The way to my heart is...", "Green flag I look for...", "My family would describe me as...",
           "A festival I never miss...", "After work you will find me...", "My favourite food from home...",
           "Something I am learning right now...", "Together we could..."]
PROMPT_MAX = 3
_CONTACT = re.compile(r"@|https?://|www\.|\d[\d\s().-]{6,}\d")       # no emails, links or phone numbers


def prompts_of(p) -> list:
    """[(question, answer)] from the stored text (one 'question::answer' per line)."""
    out = []
    for line in (p.get("prompts") or "").split("\n"):
        if "::" in line:
            q, a = line.split("::", 1)
            if q in PROMPTS and a.strip():
                out.append((q, a.strip()))
    return out[:PROMPT_MAX]


def save_prompts(uid: int, pairs: list) -> str | None:
    """Save up to 3 (question, answer). Returns a problem to show, or None."""
    keep, seen = [], set()
    for q, a in pairs:
        a = " ".join((a or "").split())[:200]
        if not a or q not in PROMPTS or q in seen:
            continue
        if _CONTACT.search(a):
            return "Please leave out phone numbers, emails and links. They are shared after both families say yes."
        seen.add(q)
        keep.append(f"{q}::{a}")
    db.execute("UPDATE pk_profiles SET prompts = ? WHERE user_id = ?", ("\n".join(keep[:PROMPT_MAX]) or None, uid))
    return None


# ---------- D142: video first ----------
def with_video(ids: list) -> set:
    """Members among ids who have an approved 30-second video."""
    if not ids:
        return set()
    marks = ", ".join("?" for _ in ids)
    return {r["user_id"] for r in db.query(f"SELECT user_id FROM pk_videos WHERE status = 'approved' AND user_id IN ({marks})",
                                           tuple(ids))}


# ---------- D143: privacy ----------
def hidden_by_work(viewer_id: int, p) -> bool:
    """True when this member asked to be hidden from people at their own company and the viewer works there."""
    if not p or not p.get("hide_same_work") or not (p.get("employer") or "").strip():
        return False
    mine = db.scalar("SELECT employer FROM pk_profiles WHERE user_id = ?", (viewer_id,)) or ""
    return mine.strip().lower() == p["employer"].strip().lower()


def drop_hidden(viewer_id: int, rows: list) -> list:
    """Remove from a list the members who hide from the viewer's company (one query for the viewer)."""
    mine = (db.scalar("SELECT employer FROM pk_profiles WHERE user_id = ?", (viewer_id,)) or "").strip().lower()
    if not mine:
        return rows
    return [r for r in rows if not (r.get("hide_same_work") and (r.get("employer") or "").strip().lower() == mine)]


# ---------- D144: modern meetups ----------
MEETUP_STYLES = {"family": "👪 Family get-together", "cricket": "🏏 Cricket", "hike": "🥾 Hike",
                 "coffee": "☕ Coffee meet", "volunteer": "🤝 Volunteering", "festival": "🪔 Festival", "games": "🎲 Games night"}


# ---------- D145: talk before yes ----------
TALK_TOPICS = [
    ("money", "💰 Money", ["Do we share one account or keep our own?", "Saving, spending and helping parents: what feels right?"]),
    ("family", "👪 Parents and in-laws", ["Will we live with parents, near them, or on our own?", "How often will we visit each family?"]),
    ("roles", "🏠 Home and roles", ["Who cooks, cleans, pays bills? How do we share it?", "Both working: how do we keep time for each other?"]),
    ("career", "💼 Careers and moving", ["Would either of us move city for a job?", "Studies or a business planned in the next years?"]),
    ("children", "👶 Children", ["Do we want children, and when?", "How do we want to raise them: languages, values?"]),
    ("faith", "🪔 Faith and festivals", ["Which festivals and poojas matter to us?", "How do we mix both families' ways?"]),
    ("health", "🩺 Health and habits", ["Anything about health the other should know?", "Food, drinks, fitness: what matters?"]),
    ("dreams", "✨ Dreams", ["Where do we see ourselves in five years?", "One thing we want to do together?"]),
]


def talk_state(me_id: int, other_id: int) -> dict:
    """{topic: (I ticked, they ticked)}."""
    rows = db.query("SELECT user_id, topic FROM pk_talks WHERE (user_id = ? AND other_id = ?) OR (user_id = ? AND other_id = ?)",
                    (me_id, other_id, other_id, me_id))
    out = {k: [False, False] for k, _, _ in TALK_TOPICS}
    for r in rows:
        if r["topic"] in out:
            out[r["topic"]][0 if r["user_id"] == me_id else 1] = True
    return out


def toggle_talk(me_id: int, other_id: int, topic: str) -> None:
    if topic not in {k for k, _, _ in TALK_TOPICS}:
        return
    if db.query("SELECT 1 AS x FROM pk_talks WHERE user_id = ? AND other_id = ? AND topic = ?", (me_id, other_id, topic), one=True):
        db.execute("DELETE FROM pk_talks WHERE user_id = ? AND other_id = ? AND topic = ?", (me_id, other_id, topic))
    else:
        db.execute("INSERT INTO pk_talks (user_id, other_id, topic, created_at) VALUES (?, ?, ?, ?)",
                   (me_id, other_id, topic, db.now()))


# ---------- D146: engaged ----------
def mark_engaged(me_id: int, other_id: int) -> bool:
    """Both families are told and both matchmakers get a note. Returns False when they are not connected."""
    i = db.query("SELECT * FROM pk_interests WHERE status = 'accepted' AND ((from_id = ? AND to_id = ?) OR (from_id = ? AND to_id = ?))",
                 (me_id, other_id, other_id, me_id), one=True)
    if not i:
        return False
    if not i.get("engaged_at"):
        db.execute("UPDATE pk_interests SET engaged_at = ? WHERE id = ?", (db.now(), i["id"]))
        a, b = members.display_name(members.profile(me_id)), members.display_name(members.profile(other_id))
        notify.add(other_id, f"💍 {a} marked you as engaged. Congratulations from all of PKBS!", "/plan/")
        for uid in (me_id, other_id):
            mm = db.scalar("SELECT admin_id FROM pk_users WHERE id = ?", (uid,))
            if mm:
                notify.add(mm, f"💍 Engaged: {a} and {b}. Please call both families to congratulate them.", f"/profile/{uid}")
    return True


# ---------- D150: invite a family, get a free Premium month ----------
REFERRAL_DAYS = 30


def referrer_from(code: str):
    """The member id behind an invite code like PK12613, or None."""
    code = (code or "").upper().replace("PK", "").strip()
    if not code.isdigit():
        return None
    uid = int(code) - 10000
    return uid if db.scalar("SELECT id FROM pk_users WHERE id = ? AND role = 1 AND is_active = 1", (uid,)) else None


def reward_referral(uid: int) -> bool:
    """Called when a family is cleared: gives the member who invited them 30 more days of Premium, once."""
    p = db.query("SELECT referred_by, referral_rewarded_at, first_name FROM pk_profiles WHERE user_id = ?", (uid,), one=True)
    if not p or not p.get("referred_by") or p.get("referral_rewarded_at"):
        return False
    who = p["referred_by"]
    u = db.query("SELECT plan, plan_until, role, is_active FROM pk_users WHERE id = ?", (who,), one=True)
    if not u or u["role"] != 1 or not u["is_active"]:
        return False
    now = db.now()
    until = _dt(u["plan_until"]) if u.get("plan_until") else None
    start = until if (u["plan"] == "premium" and until and until > now) else now
    end = start + timedelta(days=REFERRAL_DAYS)
    db.execute("UPDATE pk_users SET plan = 'premium', plan_until = ? WHERE id = ?", (end, who))
    db.execute("UPDATE pk_profiles SET referral_rewarded_at = ? WHERE user_id = ?", (now, uid))
    db.execute("INSERT INTO pk_member_log (member_id, author_id, kind, body, created_at) VALUES (?, NULL, 'note', ?, ?)",
               (who, f"Referral reward: 30 days of Premium for inviting family {members.ref(uid)} (until {end:%d %b %Y}).", now))
    notify.add(who, f"🎁 Thank you! The family you invited is now checked. You get one free month of Premium "
                    f"(until {end:%d %b %Y}).", "/family/invite")
    return True


def my_referrals(uid: int) -> list:
    return db.query("SELECT p.user_id, p.first_name, p.cleared_at, p.referral_rewarded_at, u.created_at FROM pk_profiles p "
                    "JOIN pk_users u ON u.id = p.user_id WHERE p.referred_by = ? ORDER BY u.created_at DESC", (uid,))
