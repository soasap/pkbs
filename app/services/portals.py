"""Portals (D117): the staff menu is a short list of portals, and the Super Admin decides who may open which.

Each portal is a group of pages. A staff member without any saved choice gets the defaults of their level; once the
Super Admin saves a choice for a person (Site Management portal), exactly those portals apply to them.
The Super Admin always has every portal. Site Management itself is never given to anyone else.
"""
from flask import g

from app import db

PORTALS = {
    "overview": ("📊", "Overview"),
    "member": ("👥", "Member Portal"),
    "team": ("🏛️", "Team Portal"),
    "wedding": ("💍", "Wedding Portal"),
    "finance": ("💰", "Finance Portal"),
    "geo": ("🌎", "Geo Portal"),
    "health": ("🩺", "System Health"),
    "ai": ("🤖", "AI Portal"),
    "site": ("⚙️", "Site Management"),
}
GRANTABLE = [k for k in PORTALS if k != "site"]
DEFAULTS = {"region": ["overview", "member", "team", "wedding"],
            "state": ["overview", "member", "team", "wedding"],
            None: ["overview", "member", "team", "wedding"]}       # D120: everyone has the Team Portal (own part only)


def allowed(u) -> set:
    """The portals this person may open (remembered for the page)."""
    if not u:
        return set()
    if u["role"] >= db.ROLE_SUPER:
        return set(PORTALS)
    if u["role"] < db.ROLE_ADMIN:
        return set()
    memo = getattr(g, "_pk_portals", None)
    if memo is not None and memo[0] == u["id"]:
        return memo[1]
    # D163: the whole (small) access table is read once per page, so a list of 50 staff costs one query, not 50
    every = getattr(g, "_pk_portal_rows", None)
    if every is None:
        every = {}
        for r in db.query("SELECT user_id, portal FROM pk_portal_access"):
            every.setdefault(r["user_id"], []).append(r["portal"])
        g._pk_portal_rows = every
    rows = every.get(u["id"], [])
    got = {p for p in rows if p in GRANTABLE} if rows else set(DEFAULTS.get(u.get("staff_level") or None, DEFAULTS[None]))
    if u.get("can_geo"):
        got.add("geo")                                   # the older "may see the login map" switch still counts
    g._pk_portals = (u["id"], got)
    return got


def can(u, key: str) -> bool:
    return key in allowed(u)


def save(uid: int, keys, by: int) -> None:
    """The Super Admin's choice for one person ('_set' marks that a choice was made, even an empty one)."""
    g.pop("_pk_portal_rows", None)
    g.pop("_pk_portals", None)
    db.execute("DELETE FROM pk_portal_access WHERE user_id = ?", (uid,))
    for k in ["_set"] + [k for k in keys if k in GRANTABLE]:
        db.execute("INSERT INTO pk_portal_access (user_id, portal, granted_by, created_at) VALUES (?, ?, ?, ?)",
                   (uid, k, by, db.now()))
