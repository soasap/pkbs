"""AI Portal (D118): seven smart summaries of what is happening on the site, each its own page.

They are worked out from the site's own data with clear rules and statistics (no outside AI service, no member data
leaves the site). Each section returns {"headline", "cards": [(number, label)], "rows": [...], "cols": [...], "note"}.

    trends     sign-ups by state, age and profession: last 30 days against the 30 before; a 90-day projection
    alerts     Premium ending soon, members gone quiet, approvals waiting past 48 h, Wedding Plans close to the date
    matches    who gets interest and who does not; pairs that viewed each other but nobody sent an interest yet
    profiles   live profiles missing what gets replies (photo, about text, profession, family details)
    safety     possible fake or risky accounts: one phone on many accounts, many messages fast, many reports
    vendors    engaged couples and Wedding Plans still needing a business, with PKBS businesses in their state
    weekly     the Monday summary: what happened this week and what to do next
"""
from datetime import datetime, date, timedelta

from app import db

SECTIONS = {
    "trends": ("📈", "Trends"),
    "alerts": ("🚨", "Smart alerts"),
    "matches": ("💞", "Better matches"),
    "profiles": ("✍️", "Profile helper"),
    "safety": ("🛡️", "Fake profile check"),
    "vendors": ("🏪", "Vendor upsell"),
    "weekly": ("🗓️", "Weekly summary"),
}


def _age(b) -> int | None:
    if not b:
        return None
    b = date.fromisoformat(str(b)[:10])
    t = date.today()
    return t.year - b.year - ((t.month, t.day) < (b.month, b.day))


def trends() -> dict:
    t = db.now()
    a, b = t - timedelta(days=30), t - timedelta(days=60)
    rows = db.query("SELECT p.state, SUM(CASE WHEN u.created_at >= ? THEN 1 ELSE 0 END) AS now_n, "
                    "SUM(CASE WHEN u.created_at >= ? AND u.created_at < ? THEN 1 ELSE 0 END) AS before_n "
                    "FROM pk_users u JOIN pk_profiles p ON p.user_id = u.id WHERE u.role = 1 AND u.created_at >= ? "
                    "GROUP BY p.state", (a, b, a, b))
    for r in rows:
        r["now_n"], r["before_n"] = int(r["now_n"] or 0), int(r["before_n"] or 0)
        r["change"] = round((r["now_n"] - r["before_n"]) * 100 / r["before_n"]) if r["before_n"] else (100 if r["now_n"] else 0)
    rows.sort(key=lambda r: -r["now_n"])
    total_now, total_before = sum(r["now_n"] for r in rows), sum(r["before_n"] for r in rows)
    recent = db.query("SELECT p.birth_date, p.profession FROM pk_users u JOIN pk_profiles p ON p.user_id = u.id "
                      "WHERE u.role = 1 AND u.created_at >= ?", (a,))
    ages, jobs = {}, {}
    for r in recent:
        x = _age(r["birth_date"])
        if x:
            band = "21-25" if x <= 25 else "26-30" if x <= 30 else "31-35" if x <= 35 else "36+"
            ages[band] = ages.get(band, 0) + 1
        if r["profession"]:
            jobs[r["profession"]] = jobs.get(r["profession"], 0) + 1
    members = db.scalar("SELECT COUNT(*) AS n FROM pk_users WHERE role = 1") or 0
    projected = members + total_now * 3
    top_age = max(ages, key=ages.get) if ages else "-"
    top_job = max(jobs, key=jobs.get) if jobs else "-"
    growth = round((total_now - total_before) * 100 / total_before) if total_before else 0
    return {"headline": f"{total_now} new members in 30 days ({'+' if growth >= 0 else ''}{growth}% against the 30 before). "
                        f"Most join aged {top_age}; most common job: {top_job}.",
            "cards": [(total_now, "Joined, last 30 days"), (total_before, "Joined, 30 days before"),
                      (f"{'+' if growth >= 0 else ''}{growth}%", "Change"), (f"{projected:,}", "Members in 90 days (if this pace holds)")],
            "cols": ["State", "Last 30 days", "30 days before", "Change"],
            "rows": [[r["state"] or "-", r["now_n"], r["before_n"], f"{'+' if r['change'] >= 0 else ''}{r['change']}%"] for r in rows[:20]],
            "extra": [("Age of new members", sorted(ages.items())), ("Top professions", sorted(jobs.items(), key=lambda x: -x[1])[:8])],
            "note": "The 90-day figure simply repeats the last 30 days three times - a guide, not a promise."}


def alerts() -> dict:
    t = db.now()
    expiring = db.query("SELECT u.id, u.email, u.plan_until, p.first_name, p.last_name, p.state FROM pk_users u "
                        "JOIN pk_profiles p ON p.user_id = u.id WHERE u.role = 1 AND u.plan = 'premium' AND u.plan_until IS NOT NULL "
                        "AND u.plan_until >= ? AND u.plan_until < ? ORDER BY u.plan_until LIMIT 200", (t, t + timedelta(days=14)))
    ended = db.query("SELECT u.id, u.email, u.plan_until, p.first_name, p.last_name, p.state FROM pk_users u "      # D127: win back
                     "JOIN pk_profiles p ON p.user_id = u.id WHERE u.role = 1 AND u.plan_until IS NOT NULL "
                     "AND u.plan_until >= ? AND u.plan_until < ? ORDER BY u.plan_until DESC LIMIT 200", (t - timedelta(days=30), t))
    quiet = db.scalar("SELECT COUNT(*) AS n FROM pk_users WHERE role = 1 AND is_active = 1 AND last_login_at IS NOT NULL "
                      "AND last_login_at < ?", (t - timedelta(days=30),)) or 0
    stuck = db.scalar("SELECT COUNT(*) AS n FROM pk_requests WHERE status = 'pending' AND asked_at < ?", (t - timedelta(hours=48),)) or 0
    soon = db.scalar("SELECT COUNT(*) AS n FROM pk_wedding_plans WHERE wedding_date >= ? AND wedding_date < ?",
                     (t.date().isoformat(), (t.date() + timedelta(days=60)).isoformat())) or 0
    from app.services.youth import overdue_count                     # D137
    ghosts = overdue_count()
    leads_new = db.scalar("SELECT COUNT(*) AS n FROM pk_vendor_leads WHERE status = 'new' AND created_at < ?",
                          (t - timedelta(days=3),)) or 0

    def until(r):
        d = r["plan_until"] if not isinstance(r["plan_until"], str) else datetime.fromisoformat(r["plan_until"])
        days = (d.date() - t.date()).days
        return (f"Ends in {days} day{'s' if days != 1 else ''}" if days >= 0 else f"Ended {-days} day{'s' if days != -1 else ''} ago") \
            + f" ({str(r['plan_until'])[:10]})"
    return {"headline": f"{len(expiring)} Premium plans end in the next 14 days - offer a renewal. {len(ended)} ended in the last "
                        f"30 days - call them back. {quiet:,} members have not logged in for 30+ days. {stuck} approvals waited over 48 hours.",
            "cards": [(len(expiring), "Premium ending in 14 days"), (len(ended), "Premium ended (30 days)"), (f"{quiet:,}", "Quiet 30+ days"),
                      (stuck, "Approvals over 48 h"), (ghosts, "Interests unanswered 7+ days"), (leads_new, "Vendor leads untouched 3+ days"), (soon, "Wedding Plans within 60 days")],
            "cols": ["Member", "State", "Premium", "Profile"],
            "rows": [[f"{r['first_name'] or ''} {r['last_name'] or ''}", r["state"] or "-", until(r), ("profile", r["id"])]
                     for r in (expiring[:40] + ended[:40])],
            "note": "Renewal offers and a matchmaker call to quiet members bring the most revenue back."}


def matches() -> dict:
    lonely = db.query("SELECT u.id, p.first_name, p.last_name, p.state, p.gender, "
                      "(SELECT COUNT(*) FROM pk_views v WHERE v.viewed_id = u.id) AS views, "
                      "(SELECT COUNT(*) FROM pk_interests i WHERE i.to_id = u.id) AS got FROM pk_users u "
                      "JOIN pk_profiles p ON p.user_id = u.id WHERE u.role = 1 AND p.status = 'approved' AND p.cleared_at IS NOT NULL "
                      "ORDER BY got, views LIMIT 40")
    mutual = db.scalar("SELECT COUNT(*) AS n FROM pk_views a JOIN pk_views b ON a.viewer_id = b.viewed_id AND a.viewed_id = b.viewer_id "
                       "WHERE a.viewer_id < a.viewed_id AND NOT EXISTS (SELECT 1 FROM pk_interests i WHERE "
                       "(i.from_id = a.viewer_id AND i.to_id = a.viewed_id) OR (i.from_id = a.viewed_id AND i.to_id = a.viewer_id))") or 0
    sent = db.scalar("SELECT COUNT(*) AS n FROM pk_interests") or 0
    acc = db.scalar("SELECT COUNT(*) AS n FROM pk_interests WHERE status = 'accepted'") or 0
    rate = round(acc * 100 / sent) if sent else 0
    return {"headline": f"{mutual:,} pairs looked at each other's profiles but nobody sent an interest yet - a matchmaker nudge "
                        f"can turn these into connections. {rate}% of interests are accepted.",
            "cards": [(f"{mutual:,}", "Viewed each other, no interest yet"), (f"{sent:,}", "Interests sent"), (f"{rate}%", "Accepted")],
            "cols": ["Member", "State", "Views", "Interests received", "Profile"],
            "rows": [[f"{r['first_name'] or ''} {r['last_name'] or ''}", r["state"] or "-", r["views"], r["got"], ("profile", r["id"])]
                     for r in lonely],
            "note": "These live members get the least attention - better photos, a fuller profile or a personal introduction helps."}


def profiles() -> dict:
    rows = db.query("SELECT u.id, p.first_name, p.last_name, p.state, p.about, p.profession, p.father_occupation, "
                    "(SELECT COUNT(*) FROM pk_photos ph WHERE ph.user_id = u.id AND ph.status = 'approved') AS photos "
                    "FROM pk_users u JOIN pk_profiles p ON p.user_id = u.id WHERE u.role = 1 AND p.status = 'approved' LIMIT 3000")
    weak = []
    counts = {"No approved photo": 0, "Short or no About me": 0, "No profession": 0, "No family details": 0}
    for r in rows:
        miss = []
        if not r["photos"]:
            miss.append("No approved photo")
        if len((r["about"] or "").strip()) < 80:
            miss.append("Short or no About me")
        if not r["profession"]:
            miss.append("No profession")
        if not r["father_occupation"]:
            miss.append("No family details")
        for m in miss:
            counts[m] += 1
        if miss:
            weak.append([f"{r['first_name'] or ''} {r['last_name'] or ''}", r["state"] or "-", ", ".join(miss), ("profile", r["id"])])
    return {"headline": f"{len(weak):,} live profiles are missing something that gets replies. Biggest gap: "
                        f"{max(counts, key=counts.get).lower()}.",
            "cards": [(f"{v:,}", k) for k, v in counts.items()],
            "cols": ["Member", "State", "What to add", "Profile"], "rows": weak[:80],
            "note": "Their matchmaker can call and help write a warm About me (family, values, what they hope for)."}


def safety() -> dict:
    phones = db.query("SELECT p.phone, COUNT(*) AS n FROM pk_profiles p WHERE p.phone IS NOT NULL AND p.phone <> '' "
                      "GROUP BY p.phone HAVING COUNT(*) > 2 ORDER BY n DESC LIMIT 30")
    fast = db.query("SELECT m.from_id AS id, COUNT(*) AS n FROM pk_messages m WHERE m.created_at >= ? GROUP BY m.from_id "
                    "HAVING COUNT(*) >= 40 ORDER BY n DESC LIMIT 30", (db.now() - timedelta(days=1),))
    reported = db.query("SELECT target_id AS id, COUNT(*) AS n FROM pk_reports WHERE target_id IS NOT NULL GROUP BY target_id "
                        "HAVING COUNT(*) >= 2 ORDER BY n DESC LIMIT 30")
    rows = [[f"Phone {r['phone']}", f"used on {r['n']} accounts", "Check if one person runs many profiles", ""] for r in phones]
    rows += [[f"Account {members_ref(r['id'])}", f"{r['n']} messages in 24 h", "Possible spam or scam", ("profile", r["id"])] for r in fast]
    rows += [[f"Account {members_ref(r['id'])}", f"reported {r['n']} times", "Look at the reports", ("profile", r["id"])] for r in reported]
    return {"headline": f"{len(rows)} things to look at: {len(phones)} phones on many accounts, {len(fast)} very fast senders, "
                        f"{len(reported)} accounts reported more than once.",
            "cards": [(len(phones), "Phones on 3+ accounts"), (len(fast), "40+ messages in 24 h"), (len(reported), "Reported 2+ times")],
            "cols": ["Who", "What we saw", "Why it matters", "Profile"], "rows": rows,
            "note": "Signals only - a matchmaker checks before anything is done. Test data shares phone numbers on purpose."}


def members_ref(uid) -> str:
    from app.services import members
    return members.ref(uid)


def vendors() -> dict:
    t = date.today().isoformat()
    couples = db.query("SELECT s.id, s.a_name, s.b_name, s.state, s.wedding_date, "
                       "(SELECT COUNT(*) FROM pk_wedding_services w WHERE w.story_id = s.id) AS services FROM pk_stories s "
                       "WHERE s.status IN ('pending', 'approved') AND s.wedding_date > ? ORDER BY s.wedding_date LIMIT 300", (t,))
    need = [c for c in couples if not c["services"]]
    plans = db.scalar("SELECT COUNT(*) AS n FROM pk_plan_items WHERE status = 'need'") or 0
    supply = {r["state"]: r["n"] for r in db.query("SELECT state, COUNT(*) AS n FROM pk_vendors WHERE status = 'approved' GROUP BY state")}
    avg_comm = db.scalar("SELECT AVG(commission) AS n FROM pk_vendor_leads WHERE status = 'booked' AND commission IS NOT NULL") or 0
    return {"headline": f"{len(need)} engaged couples have no wedding business booked yet, and Wedding Plan checklists have "
                        f"{plans:,} items still needed. At about ${avg_comm:,.0f} commission per booking, that is real income.",
            "cards": [(len(need), "Engaged couples with nothing booked"), (f"{plans:,}", "Checklist items still needed"),
                      (f"${avg_comm:,.0f}", "Average commission per booking")],
            "cols": ["Couple", "State", "Wedding date", "PKBS businesses in the state", "Details"],
            "rows": [[f"{c['a_name']} & {c['b_name']}", c["state"] or "-", str(c["wedding_date"])[:10], supply.get(c["state"], 0),
                      ("wedding", c["id"])] for c in need[:60]],
            "note": "Their matchmaker can send the 'Wedding services near you' email from the member's profile."}


def weekly() -> dict:
    t = db.now()
    wk = t - timedelta(days=7)
    n = lambda q, *p: db.scalar(q, p) or 0  # noqa: E731
    facts = [("New members", n("SELECT COUNT(*) AS n FROM pk_users WHERE role = 1 AND created_at >= ?", wk)),
             ("Profiles approved", n("SELECT COUNT(*) AS n FROM pk_profiles WHERE approved_at >= ?", wk)),
             ("Interests sent", n("SELECT COUNT(*) AS n FROM pk_interests WHERE created_at >= ?", wk)),
             ("Vendor quote requests", n("SELECT COUNT(*) AS n FROM pk_vendor_leads WHERE created_at >= ?", wk)),
             ("Wedding Plan families joined", n("SELECT COUNT(*) AS n FROM pk_planners WHERE created_at >= ?", wk)),
             ("Money in ($)", round(n("SELECT COALESCE(SUM(amount_cents), 0) AS n FROM pk_ledger WHERE direction = 'in' AND entry_date >= ?",
                                      wk.date().isoformat()) / 100))]
    todo = []
    a = alerts()
    for num, label in a["cards"]:
        if str(num) not in ("0", "0%"):
            todo.append(f"{label}: {num}")
    return {"headline": "This week at PKBS: " + ", ".join(f"{v:,} {k.lower()}" for k, v in facts[:4]) + ".",
            "cards": [(f"{v:,}", k) for k, v in facts],
            "cols": ["To do next"], "rows": [[x] for x in todo] or [["Nothing urgent - a calm week."]],
            "note": "This is the summary the Monday email will carry once email sending is switched on for it."}


BUILD = {"trends": trends, "alerts": alerts, "matches": matches, "profiles": profiles, "safety": safety, "vendors": vendors,
         "weekly": weekly}
