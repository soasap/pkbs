"""Finding a match: search, suggested matches, interests, shortlist, who viewed me, messages, block, report."""
from datetime import timedelta

from flask import Blueprint, abort, current_app, flash, redirect, render_template, request, session, url_for

from app import db
from app.services import choices, mailer, members, notify, security, youth
from app.services.security import current_user, is_premium, login_required

bp = Blueprint("match", __name__)


def _needs_live_profile(me):
    """Only members whose own profile is approved can contact others (keeps fake accounts out)."""
    p = members.profile(me["id"])
    if me["role"] < db.ROLE_ADMIN and (not p or p["status"] != "approved"):
        flash("Your profile needs to be approved before you can send interests or messages.")
        return False
    if me["role"] < db.ROLE_ADMIN and not youth.is_real(p):          # D136: real people only
        flash("PKBS is for real people only. Please verify your photos with a quick selfie (or finish your home "
              "visit) and then you can send interests and messages.")
        return False
    return True


def _cards(rows):
    me = current_user()
    if me and me["role"] == db.ROLE_MEMBER:
        rows = youth.drop_hidden(me["id"], rows)               # D143: hidden from my company
    members.main_photo_ids([r["user_id"] for r in rows])      # D107: all photos for the page in one query
    vids = youth.with_video([r["user_id"] for r in rows])      # D142: video intro badge
    out = []
    for r in rows:
        c = members.card(r)
        c["video"] = r["user_id"] in vids
        c["photo"] = members.main_photo_id(r["user_id"]) if r.get("photo_visibility") == "members" else None
        out.append(c)
    return out


# ---------- search and suggested matches ----------
SEARCH_KEYS = ["age_min", "age_max", "religion", "mother_tongue", "state", "marital_status", "education_min",
               "diet", "residency", "community", "with_photo", "sort"]
SAVED_MAX = 5


def saved_of(uid):
    return db.query("SELECT * FROM pk_saved_searches WHERE user_id = ? ORDER BY id", (uid,))


@bp.route("/search")
@login_required
def search():
    me = current_user()
    f = {k: v for k, v in request.args.items() if v and k in SEARCH_KEYS}
    page = request.args.get("page", 1, type=int)
    rows, total = members.search(me, f, page)
    return render_template("match/search.html", cards=_cards(rows), total=total, f=f, page=page,
                           pages=max(1, -(-total // members.PAGE_SIZE)), saved=saved_of(me["id"]),
                           premium=is_premium(me), saved_max=SAVED_MAX)


# ---------- saved searches (Premium, D73) ----------
@bp.route("/search/save", methods=["POST"])
@login_required
def save_search():
    """Keeps the current filters under a name; one click runs it again, and new matches come by email and bell."""
    from urllib.parse import urlencode
    me = current_user()
    if not is_premium(me):
        flash("Saved searches come with Premium.")
        return redirect(url_for("billing.plans"))
    f = {k: request.form[k] for k in SEARCH_KEYS if request.form.get(k)}
    name = (request.form.get("name") or "").strip()[:60] or "My search"
    if len(saved_of(me["id"])) >= SAVED_MAX:
        flash(f"You can keep up to {SAVED_MAX} saved searches. Please delete one first.")
    elif not f:
        flash("Please choose at least one filter before saving.")
    else:
        db.execute("INSERT INTO pk_saved_searches (user_id, name, query, email_new, last_sent_at, created_at) "
                   "VALUES (?, ?, ?, ?, ?, ?)", (me["id"], name, urlencode(f)[:500],
                                                  1 if request.form.get("email_new") else 0, db.now(), db.now()))
        flash(f"Saved \"{name}\". We will tell you when new profiles match it.")
    return redirect(url_for("match.search", **f))


@bp.route("/search/saved/<int:sid>/<action>", methods=["POST"])
@login_required
def saved_action(sid, action):
    me = current_user()
    row = db.query("SELECT * FROM pk_saved_searches WHERE id = ? AND user_id = ?", (sid, me["id"]), one=True)
    if not row or action not in ("delete", "email"):
        abort(404)
    if action == "delete":
        db.execute("DELETE FROM pk_saved_searches WHERE id = ?", (sid,))
        flash("Saved search deleted.")
    else:
        db.execute("UPDATE pk_saved_searches SET email_new = ? WHERE id = ?", (0 if row["email_new"] else 1, sid))
        flash("Email for new matches turned " + ("off." if row["email_new"] else "on."))
    return redirect(url_for("match.search"))


def send_saved_search_news(user: dict) -> int:
    """Morning job (scripts/send_daily_matches.py): new profiles for each saved search -> bell + email."""
    from urllib.parse import parse_qsl
    sent = 0
    for row in saved_of(user["id"]):
        f = dict(parse_qsl(row["query"]))
        f["_since"] = row["last_sent_at"] or row["created_at"]
        _, new = members.search(user, f, 1)
        db.execute("UPDATE pk_saved_searches SET last_sent_at = ? WHERE id = ?", (db.now(), row["id"]))
        if not new:
            continue
        f.pop("_since")
        link = url_for("match.search", _external=True, **f)
        notify.add(user["id"], f"{new} new profile{'s' if new > 1 else ''} for your search \"{row['name']}\".",
                   url_for("match.search", **f))
        if row["email_new"]:
            mailer.send(user["email"], f"{new} new profile{'s' if new > 1 else ''} for \"{row['name']}\"", "saved_search",
                        name=row["name"], count=new, link=link)
        sent += 1
    return sent


@bp.route("/matches")
@login_required
def matches():
    me = current_user()
    return render_template("match/matches.html", cards=_cards(members.suggested(me, limit=24)))


@bp.route("/go")
@login_required
def go_to_ref():
    """Open a profile by its number, e.g. PK10042."""
    ref = (request.args.get("ref") or "").upper().replace("PK", "").strip()
    if not ref.isdigit():
        flash("Please type a profile number like PK10042.")
        return redirect(url_for("match.search"))
    return redirect(url_for("profile.view", uid=int(ref) - 10000))


# ---------- interests ----------
@bp.route("/interest/<int:uid>", methods=["POST"])
@login_required
def send_interest(uid):
    me = current_user()
    target = members.profile(uid)
    if uid == me["id"] or not members.can_view(me, target) or target["status"] != "approved":
        abort(404)
    if not _needs_live_profile(me):
        p = members.profile(me["id"])
        return redirect(url_for("extras.selfie") if p and p["status"] == "approved" else url_for("profile.view", uid=uid))
    if members.interest_between(me["id"], uid):
        flash("You are already connected or waiting for an answer.")
        return redirect(url_for("profile.view", uid=uid))
    if not is_premium(me):
        since = db.now() - timedelta(days=1)
        sent_today = db.scalar("SELECT COUNT(*) AS n FROM pk_interests WHERE from_id = ? AND created_at > ?",
                               (me["id"], since)) or 0
        limit = current_app.config["FREE_INTERESTS_PER_DAY"]
        if sent_today >= limit:
            flash(f"Free members can send {limit} interests a day. Premium members can send as many as they like.")
            return redirect(url_for("billing.plans"))
    note = (request.form.get("note") or "").strip()[:300]
    db.execute("INSERT INTO pk_interests (from_id, to_id, status, note, created_at) VALUES (?, ?, 'sent', ?, ?)",
               (me["id"], uid, note or None, db.now()))
    mailer.send(target["email"], "Someone is interested in your profile", "interest",
                link=url_for("match.interests", _external=True))
    notify.add(uid, f"{members.display_name(members.profile(me['id']))} sent you an interest.", url_for("match.interests"))
    flash("Interest sent. We'll let you know when they answer.")
    return redirect(url_for("profile.view", uid=uid))


@bp.route("/interests")
@login_required
def interests():
    me = current_user()
    box = request.args.get("box", "received")
    if box == "sent":
        rows = db.query("SELECT i.*, p.* FROM pk_interests i JOIN pk_profiles p ON p.user_id = i.to_id "
                        "WHERE i.from_id = ? ORDER BY i.id DESC", (me["id"],))
        other = "to_id"
    elif box == "accepted":
        rows = db.query("SELECT i.*, p.* FROM pk_interests i JOIN pk_profiles p ON p.user_id = "
                        "CASE WHEN i.from_id = ? THEN i.to_id ELSE i.from_id END "
                        "WHERE (i.from_id = ? OR i.to_id = ?) AND i.status = 'accepted' ORDER BY i.answered_at DESC",
                        (me["id"], me["id"], me["id"]))
        other = None
    else:
        box = "received"
        rows = db.query("SELECT i.*, p.* FROM pk_interests i JOIN pk_profiles p ON p.user_id = i.from_id "
                        "WHERE i.to_id = ? ORDER BY CASE WHEN i.status = 'sent' THEN 0 ELSE 1 END, i.id DESC",
                        (me["id"],))
        other = "from_id"
    items = []
    for r in rows:
        oid = r[other] if other else (r["to_id"] if r["from_id"] == me["id"] else r["from_id"])
        items.append({"interest_id": r["id"], "status": r["status"], "note": r["note"], "uid": oid,
                      "card": members.card(r), "real": youth.is_real(r),
                      "left": youth.days_left(r) if r["status"] == "sent" else None,       # D137
                      "more": box == "received" and youth.can_ask_more_time(r)})
    mine = members.profile(me["id"]) or {}
    return render_template("match/interests.html", items=items, box=box, family_run=mine.get("run_by") == "family")


@bp.route("/interests/<int:iid>/<answer>", methods=["POST"])
@login_required
def answer_interest(iid, answer):
    me = current_user()
    i = db.query("SELECT * FROM pk_interests WHERE id = ? AND to_id = ?", (iid, me["id"]), one=True)
    if not i or answer not in ("accept", "decline") or i["status"] != "sent":
        abort(404)
    status = "accepted" if answer == "accept" else "declined"
    mine = members.profile(me["id"])
    if status == "accepted" and mine and mine.get("run_by") == "family" and not request.form.get("said_yes"):
        flash("Please tick that your son or daughter said yes. On PKBS the final yes is theirs.")   # D140
        return redirect(url_for("match.interests"))
    db.execute("UPDATE pk_interests SET status = ?, answered_at = ? WHERE id = ?", (status, db.now(), iid))
    if status == "accepted":
        sender = members.profile(i["from_id"])
        mailer.send(sender["email"], "Good news: your interest was accepted", "accepted",
                    link=url_for("profile.view", uid=me["id"], _external=True))
        notify.add(i["from_id"], f"{members.display_name(members.profile(me['id']))} accepted your interest.",
                   url_for("profile.view", uid=me["id"]))
        flash("Accepted! You are now connected. Contact details and chat open when one of you has Premium.")
    else:
        flash("Declined. They will not be told the reason.")
    return redirect(url_for("match.interests"))


@bp.route("/interests/<int:iid>/more-time", methods=["POST"])
@login_required
def more_time(iid):
    """D137: one 'Need more time' per interest adds 7 days; the sender is told."""
    if youth.ask_more_time(iid, current_user()["id"]):
        flash(f"Done. You have {youth.MORE_TIME_DAYS} more days. We told them you are thinking about it.")
    else:
        flash("More time can be asked only once, before the answer is due.")
    return redirect(url_for("match.interests"))


@bp.route("/interests/<int:iid>/withdraw", methods=["POST"])
@login_required
def withdraw_interest(iid):
    me = current_user()
    db.execute("DELETE FROM pk_interests WHERE id = ? AND from_id = ? AND status = 'sent'", (iid, me["id"]))
    flash("Interest withdrawn.")
    return redirect(url_for("match.interests", box="sent"))


# ---------- shortlist and visitors ----------
@bp.route("/shortlist/<int:uid>", methods=["POST"])
@login_required
def toggle_shortlist(uid):
    me = current_user()
    if db.query("SELECT 1 AS x FROM pk_shortlist WHERE user_id = ? AND target_id = ?", (me["id"], uid), one=True):
        db.execute("DELETE FROM pk_shortlist WHERE user_id = ? AND target_id = ?", (me["id"], uid))
        flash("Removed from your shortlist.")
    elif members.can_view(me, members.profile(uid)) and uid != me["id"]:
        fam = 1 if session.get("family") else None                    # D135: the parents' login suggests
        db.execute("INSERT INTO pk_shortlist (user_id, target_id, created_at, by_family) VALUES (?, ?, ?, ?)",
                   (me["id"], uid, db.now(), fam))
        if fam:
            notify.add(me["id"], f"Your family suggested {members.display_name(members.profile(uid))}. "
                                 "Have a look - the choice is yours.", url_for("match.shortlist"))
            flash("Suggested. Your son or daughter will see it on their shortlist; the choice is theirs.")
        else:
            flash("Added to your shortlist.")
    return redirect(request.referrer or url_for("match.shortlist"))


@bp.route("/shortlist")
@login_required
def shortlist():
    me = current_user()
    rows = db.query(f"SELECT p.*, u.plan, u.plan_until, s.by_family FROM pk_shortlist s JOIN pk_profiles p ON p.user_id = s.target_id "
                    f"JOIN pk_users u ON u.id = p.user_id WHERE s.user_id = ? AND {members.VISIBLE} "
                    f"ORDER BY s.by_family DESC, s.created_at DESC", (me["id"], me["id"], me["id"]))
    cards = _cards(rows)
    fam = {r["user_id"] for r in rows if r.get("by_family")}
    for c in cards:
        c["family"] = c["id"] in fam                                    # D135
    return render_template("match/list.html", title="My shortlist", cards=cards,
                           empty="Tap 'Shortlist' on any profile to keep it here. Profiles your family suggests show here too.")


@bp.route("/visitors")
@login_required
def visitors():
    me = current_user()
    rows = db.query(f"SELECT p.*, u.plan, u.plan_until FROM pk_views v JOIN pk_profiles p ON p.user_id = v.viewer_id "
                    f"JOIN pk_users u ON u.id = p.user_id WHERE v.viewed_id = ? AND {members.VISIBLE} "
                    f"ORDER BY v.viewed_at DESC LIMIT 50", (me["id"], me["id"], me["id"]))
    if not is_premium(me):
        return render_template("match/list.html", title="Who viewed my profile", cards=[], locked=len(rows),
                               empty="")
    return render_template("match/list.html", title="Who viewed my profile", cards=_cards(rows),
                           empty="Nobody yet. A complete profile with a photo gets many more visits.")


# ---------- messages (only between members who both accepted) ----------
@bp.route("/messages")
@login_required
def inbox():
    me = current_user()
    rows = db.query("SELECT i.from_id, i.to_id FROM pk_interests i WHERE (i.from_id = ? OR i.to_id = ?) "
                    "AND i.status = 'accepted'", (me["id"], me["id"]))
    threads = []
    for r in rows:
        oid = r["to_id"] if r["from_id"] == me["id"] else r["from_id"]
        p = members.profile(oid)
        if not p or members.blocked_either(me["id"], oid):
            continue
        last = db.query("SELECT body, created_at, from_id FROM pk_messages WHERE (from_id = ? AND to_id = ?) "
                        "OR (from_id = ? AND to_id = ?) ORDER BY id DESC LIMIT 1", (me["id"], oid, oid, me["id"]), one=True)
        unread = db.scalar("SELECT COUNT(*) AS n FROM pk_messages WHERE from_id = ? AND to_id = ? AND read_at IS NULL",
                           (oid, me["id"])) or 0
        threads.append({"uid": oid, "name": members.display_name(p), "last": last, "unread": unread,
                        "open": members.can_talk(me, p)})
    threads.sort(key=lambda t: str(t["last"]["created_at"]) if t["last"] else "", reverse=True)
    return render_template("match/inbox.html", threads=threads)


@bp.route("/messages/<int:uid>", methods=["GET", "POST"])
@login_required
def thread(uid):
    me = current_user()
    other = members.profile(uid)
    if not other or not members.connected(me["id"], uid) or members.blocked_either(me["id"], uid):
        abort(404)
    if not members.can_talk(me, other):
        flash("Chat opens when one of you has Premium. Upgrade to start the conversation.")
        return redirect(url_for("billing.plans"))
    if request.method == "POST":
        body = (request.form.get("body") or "").strip()[:2000]
        if not _needs_live_profile(me):                                 # D136: real people only
            return redirect(url_for("extras.selfie"))
        if security.too_many(f"msg:{me['id']}", 60, 3600):
            flash("You are sending messages very fast. Please wait a little.")
        elif body:
            db.execute("INSERT INTO pk_messages (from_id, to_id, body, created_at) VALUES (?, ?, ?, ?)",
                       (me["id"], uid, body, db.now()))
            if not db.scalar("SELECT COUNT(*) AS n FROM pk_notifications WHERE user_id = ? AND read_at IS NULL "
                             "AND link = ?", (uid, url_for("match.thread", uid=me["id"]))):   # one bell per chat
                notify.add(uid, f"New message from {members.display_name(members.profile(me['id']))}.",
                           url_for("match.thread", uid=me["id"]))
        return redirect(url_for("match.thread", uid=uid))
    db.execute("UPDATE pk_messages SET read_at = ? WHERE from_id = ? AND to_id = ? AND read_at IS NULL",
               (db.now(), uid, me["id"]))
    msgs = db.query("SELECT * FROM pk_messages WHERE (from_id = ? AND to_id = ?) OR (from_id = ? AND to_id = ?) "
                    "ORDER BY id DESC LIMIT 200", (me["id"], uid, uid, me["id"]))[::-1]
    return render_template("match/thread.html", other=other, msgs=msgs, name=members.display_name(other))


# ---------- safety: block and report ----------
@bp.route("/block/<int:uid>", methods=["POST"])
@login_required
def block(uid):
    me = current_user()
    if uid == me["id"]:
        abort(400)
    if request.form.get("undo"):
        db.execute("DELETE FROM pk_blocks WHERE user_id = ? AND target_id = ?", (me["id"], uid))
        flash("Unblocked.")
        return redirect(url_for("match.blocked"))
    if not db.query("SELECT 1 AS x FROM pk_blocks WHERE user_id = ? AND target_id = ?", (me["id"], uid), one=True):
        db.execute("INSERT INTO pk_blocks (user_id, target_id, created_at) VALUES (?, ?, ?)", (me["id"], uid, db.now()))
    flash("Blocked. You will not see each other, and they cannot contact you.")
    return redirect(url_for("match.search"))


@bp.route("/blocked")
@login_required
def blocked():
    me = current_user()
    rows = db.query("SELECT b.target_id, p.first_name, p.last_name FROM pk_blocks b "
                    "LEFT JOIN pk_profiles p ON p.user_id = b.target_id WHERE b.user_id = ?", (me["id"],))
    return render_template("match/blocked.html", rows=rows)


@bp.route("/report/<int:uid>", methods=["GET", "POST"])
@login_required
def report(uid):
    me = current_user()
    target = members.profile(uid)
    if not target or uid == me["id"]:
        abort(404)
    if request.method == "POST":
        reason = request.form.get("reason")
        if reason not in choices.REPORT_REASONS:
            flash("Please choose a reason.")
        elif security.too_many(f"report:{me['id']}", 10, 86400):
            flash("Thank you, we already have your reports for today.")
            return redirect(url_for("match.search"))
        else:
            db.execute("INSERT INTO pk_reports (reporter_id, target_id, reason, details, created_at) "
                       "VALUES (?, ?, ?, ?, ?)", (me["id"], uid, reason,
                                                  (request.form.get("details") or "").strip()[:1000], db.now()))
            if request.form.get("also_block"):
                if not members.blocked_either(me["id"], uid):
                    db.execute("INSERT INTO pk_blocks (user_id, target_id, created_at) VALUES (?, ?, ?)",
                               (me["id"], uid, db.now()))
            flash("Thank you. Our team will look at this report. We never tell the member who reported them.")
            return redirect(url_for("match.search"))
    return render_template("match/report.html", target=target, name=members.display_name(target))


# ---------- D145 talk before yes, D146 engaged ----------
@bp.route("/talk/<int:uid>", methods=["GET", "POST"])
@login_required
def talk(uid):
    """Guided topics for two connected members; each ticks what they have talked about. 'We are engaged' at the end."""
    me = current_user()
    other = members.profile(uid)
    if not other or not members.connected(me["id"], uid) or members.blocked_either(me["id"], uid):
        abort(404)
    if request.method == "POST":
        if request.form.get("engaged"):
            youth.mark_engaged(me["id"], uid)
            flash("💍 Congratulations! Your matchmakers have been told. Start your free Wedding Plan and share your story.")
        else:
            youth.toggle_talk(me["id"], uid, request.form.get("topic", ""))
        return redirect(url_for("match.talk", uid=uid))
    engaged = db.scalar("SELECT engaged_at FROM pk_interests WHERE status = 'accepted' AND ((from_id = ? AND to_id = ?) "
                        "OR (from_id = ? AND to_id = ?))", (me["id"], uid, uid, me["id"]))
    return render_template("match/talk.html", other=other, name=members.display_name(other), topics=youth.TALK_TOPICS,
                           state=youth.talk_state(me["id"], uid), engaged=engaged)
