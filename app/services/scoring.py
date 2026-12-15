"""Smart match score (step 1 of AI matching, requirement D56).

Every suggested match already fits both sides' partner wishes (members.fits). This adds a 0 to 100 score that
puts the best ones first, with the reasons in plain words ("Both speak Telugu", "Visited at home" ...).

It also learns a little from the member's own behaviour: the people they sent interest to or shortlisted
(their language, state, community, diet) count extra. Later steps, once many members join:
  2. learn from which interests get accepted across the whole site,
  3. read "About me" texts with AI to compare values and habits.
"""
from collections import Counter
from datetime import datetime, timedelta

from app import db
from app.services import choices, members

# Points for each kind of fit. They add up to 100.
WEIGHTS = {"age": 12, "tongue": 14, "community": 10, "place": 12, "education": 8, "diet": 8, "values": 6,
           "habits": 6, "hobbies": 8, "trust": 10, "active": 6}


def _split(v):
    return [x for x in (v or "").split("|") if x]


def _taste(viewer_id: int) -> dict:
    """What the member's own interests and shortlist have in common (their 'taste')."""
    rows = db.query("SELECT p.mother_tongue, p.state, p.community, p.diet FROM pk_profiles p WHERE p.user_id IN ("
                    "SELECT to_id FROM pk_interests WHERE from_id = ? UNION SELECT target_id FROM pk_shortlist WHERE user_id = ?)",
                    (viewer_id, viewer_id))
    taste = {}
    for col in ("mother_tongue", "state", "community", "diet"):
        common = Counter(r[col] for r in rows if r[col]).most_common(1)
        if common and common[0][1] >= 2:                      # liked at least twice: a real pattern
            taste[col] = common[0][0]
    return taste


def score(me: dict, other: dict, taste: dict | None = None) -> tuple[int, list]:
    """Returns (score 0-100, up to 3 short reasons)."""
    pts, why = 0.0, []

    a, b = members.age(me), members.age(other)
    if a and b:
        lo, hi = me.get("pref_age_min"), me.get("pref_age_max")
        if lo and hi:
            centre, half = (lo + hi) / 2, max((hi - lo) / 2, 1)
            pts += WEIGHTS["age"] * max(0.0, 1 - abs(b - centre) / (half * 2))
        else:
            pts += WEIGHTS["age"] * max(0.0, 1 - abs(a - b) / 10)

    if me.get("mother_tongue") and me["mother_tongue"] == other.get("mother_tongue"):
        pts += WEIGHTS["tongue"]; why.append(f"Both speak {me['mother_tongue']}")
    elif me.get("mother_tongue") and me["mother_tongue"] in _split(other.get("languages_known")):
        pts += WEIGHTS["tongue"] * .6; why.append(f"Also speaks {me['mother_tongue']}")

    if me.get("community") and other.get("community") and me["community"].strip().lower() == other["community"].strip().lower():
        pts += WEIGHTS["community"]; why.append(f"Same community ({other['community']})")
    elif me.get("community_no_bar") or other.get("community_no_bar"):
        pts += WEIGHTS["community"] * .5

    if me.get("city") and me["city"].strip().lower() == (other.get("city") or "").strip().lower() and me.get("state") == other.get("state"):
        pts += WEIGHTS["place"]; why.append(f"Both in {other['city']}")
    elif me.get("state") and me["state"] == other.get("state"):
        pts += WEIGHTS["place"] * .7; why.append(f"Both in {other['state']}")
    elif me.get("native_state") and me["native_state"] == other.get("native_state") and me["native_state"] != "Not from India":
        pts += WEIGHTS["place"] * .5; why.append(f"Families from {other['native_state']}")

    ra, rb = choices.EDU_RANK.get(me.get("education")), choices.EDU_RANK.get(other.get("education"))
    if ra is not None and rb is not None:
        pts += WEIGHTS["education"] * max(0.0, 1 - abs(ra - rb) / 3)

    if me.get("diet") and me["diet"] == other.get("diet"):
        pts += WEIGHTS["diet"]; why.append(f"{other['diet']} like you")
    if me.get("family_values") and me["family_values"] == other.get("family_values"):
        pts += WEIGHTS["values"]; why.append(f"{other['family_values']} family values")

    # D139 lifestyle: the same plans for children and for life after marriage, no clash over pets or moving
    life = 0.0
    if me.get("want_children") and other.get("want_children"):
        if me["want_children"] == other["want_children"] or "Maybe later" in (me["want_children"], other["want_children"]):
            life += .4; why.append("Same plans for children")
        else:
            life -= .6
    if me.get("after_marriage") and me["after_marriage"] == other.get("after_marriage") and me["after_marriage"] != "Open to talk":
        life += .3; why.append("Same plan for after marriage")
    pets = {me.get("pets"), other.get("pets")}
    if "I have pets" in pets and "No pets, please" in pets:
        life -= .3
    elif pets <= {"I have pets", "I love pets"} and None not in pets:
        life += .2; why.append("Both love pets")
    stay = (me.get("open_to_move", "") or "").startswith("No") and (other.get("open_to_move", "") or "").startswith("No")
    if stay and me.get("city") and (me.get("city") or "").strip().lower() != (other.get("city") or "").strip().lower():
        life -= .3
    pts += WEIGHTS["values"] * life

    habits = 0.0
    for pref, col in (("pref_smoke", "smoke"), ("pref_drink", "drink")):
        want = me.get(pref)
        if not want or want == choices.DOESNT_MATTER or other.get(col) in (None, "", "No") or \
                (want == "Occasionally is fine" and other.get(col) == "Occasionally"):
            habits += .5
    pts += WEIGHTS["habits"] * habits

    shared = set(_split(me.get("hobbies"))) & set(_split(other.get("hobbies")))
    if shared:
        pts += WEIGHTS["hobbies"] * min(1.0, len(shared) / 3)
        why.append("Both enjoy " + ", ".join(sorted(shared)[:2]).lower())

    trust = 0.0
    if other.get("visited_at"):
        trust += .7; why.insert(0, "Visited at home by a matchmaker")
    if other.get("id_verified") or other.get("phone_verified"):
        trust += .3
    pts += WEIGHTS["trust"] * min(trust, 1.0)

    last = other.get("last_login_at")
    if isinstance(last, str):
        try:
            last = datetime.fromisoformat(last)
        except ValueError:
            last = None
    if last and last > db.now() - timedelta(days=14):
        pts += WEIGHTS["active"]
    elif last and last > db.now() - timedelta(days=60):
        pts += WEIGHTS["active"] * .5

    for col, label in (("mother_tongue", "language"), ("state", "state"), ("community", "community"), ("diet", "diet")):
        if taste and taste.get(col) and taste[col] == other.get(col):
            pts += 3                                        # learned from the member's own likes
    return max(0, min(100, round(pts))), why[:3]


def rank(me: dict, rows: list, viewer_id: int) -> list:
    """Adds 'score' and 'reasons' to each row and sorts best first."""
    taste = _taste(viewer_id)
    for r in rows:
        r["score"], r["reasons"] = score(me, r, taste)
    return sorted(rows, key=lambda r: r["score"], reverse=True)
