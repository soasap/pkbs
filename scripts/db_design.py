"""Builds the database-design appendix for the requirements PDF straight from app/db.py, so it is always current.

    python scripts/db_design.py          writes docs/DB_DESIGN.md and docs/8_database_er.mmd (+ .png if mmdc exists)

For every table: each column with its type and size, NULL or NOT NULL, default, rules (CHECK),
the primary key (single or composite), unique keys, every link (foreign key) and what happens on delete,
and the indexes. It also draws an ER diagram (Mermaid) of all tables and links.
"""
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
DOCS = ROOT / "docs"

PLAIN = {  # one line per table, in words
    "pk_users": "Every account: members, matchmakers and the Super Admin. Login, role, plan, assigned matchmaker.",
    "pk_profiles": "The matrimonial profile (one per account) and the partner wishes.",
    "pk_photos": "Profile photos (up to 6), with a small thumbnail; checked by a matchmaker.",
    "pk_interests": "Interest sent from one member to another, and the answer.",
    "pk_messages": "Chat messages between two connected members.",
    "pk_shortlist": "Profiles a member saved to look at later.",
    "pk_blocks": "Members someone blocked (both then disappear for each other).",
    "pk_views": "Who viewed whose profile (last time only).",
    "pk_reports": "Safety reports about a member, and how they were handled.",
    "pk_audit": "Every admin action, for the Super Admin's audit log.",
    "pk_login_events": "Where each join and login came from (city, state, country, map point).",
    "pk_departed": "Private history of members who left. No name, photos or messages; email only as a hash.",
    "pk_calls": "Voice / video calls a matchmaker or the Super Admin started with a person (random Jitsi room, no phone numbers).",
    "pk_member_log": "Private customer log: what matchmakers saw on visits and calls, concerns, and requests for the Super Admin to validate. Never shown to the customer.",
    "pk_references": "Two elders who know the family; the matchmaker calls them and confirms (phones seen only by matchmakers).",
    "pk_meetings": "Pellichupulu (first meetings) the matchmaker arranged between two connected families.",
    "pk_vendors": "Wedding services marketplace: businesses by state; pending until approved, verified seal, featured until a date.",
    "pk_vendor_reviews": "Members' star ratings and reviews of wedding businesses (one per member per business).",
    "pk_events": "Family meetups by state, planned by matchmakers.",
    "pk_event_rsvps": "Which family is coming to which meetup, and how many people.",
    "pk_visit_slots": "Home-visit calendar: times each matchmaker opens, and which family booked each one.",
    "pk_stories": "Success stories: written by one partner, agreed by the other, published by a matchmaker.",
    "pk_planners": "D112: Wedding Plan accounts - their own sign-in, separate from matchmaking members (no profile, no home visit).",
    "pk_wedding_plans": "D112: one plan per planner or member - wedding date, city, state, guests, budget, notes.",
    "pk_plan_items": "D112: the plan checklist - Hall, Priest, Caterer ... with need / asked / booked / done, vendor or outside name, amount.",
    "pk_settings": "D119: small named settings (e.g. staff_approvals = which levels approve each kind of new staff post).",
    "pk_portal_access": "D117: portals a staff member may open, chosen by the Super Admin (no rows = the defaults of their level; a '_set' row marks a saved choice).",
    "pk_ledger": "D114: finance ledger - each money in / out with date, category, amount (cents), Stripe or typed in, linked member / vendor / lead, and in_bank once it shows on the bank statement.",
    "pk_vendor_leads": "D111: quote requests sent to a wedding business through PKBS (anyone, no login) - new / contacted / booked / lost, booking amount and PKBS commission.",
    "pk_wedding_services": "D109: services used at each wedding - hall, decorator, caterer ... - through a PKBS vendor or outside, and which staff member booked it.",
    "pk_videos": "Video profile: one short video per member, checked by a matchmaker before it shows.",
    "pk_selfies": "Selfie photo check: a live selfie waiting for the matchmaker; deleted right after the check.",
    "pk_notifications": "The bell: new interests, acceptances, messages and today's matches for each member.",
    "pk_daily_picks": "Today's 5: the matches picked for each member each day (no repeats within 14 days).",
    "pk_site_switch": "The one ON/OFF row: live = FALSE shows Coming Soon, TRUE opens the site.",
}
TYPES = {"{ID}": "BIGINT AUTO_INCREMENT", "{REF}": "BIGINT", "{BLOB}": "MEDIUMBLOB"}


def parse():
    from app.db import INDEXES, SCHEMA
    tables = []
    for m in re.finditer(r"CREATE TABLE IF NOT EXISTS (\w+) \((.*?)\n\);", SCHEMA, re.S):
        name, body = m.group(1), m.group(2)
        t = {"name": name, "cols": [], "pk": [], "unique": [], "fks": [], "checks": [], "indexes": []}
        for raw in [ln.strip().rstrip(",") for ln in body.strip().split("\n") if ln.strip()]:
            if raw.startswith("PRIMARY KEY"):
                t["pk"] = [c.strip() for c in re.search(r"\((.*)\)", raw).group(1).split(",")]
            elif raw.startswith("UNIQUE"):
                t["unique"].append([c.strip() for c in re.search(r"\((.*)\)", raw).group(1).split(",")])
            elif raw.startswith("FOREIGN KEY"):
                fk = re.match(r"FOREIGN KEY \((\w+)\) REFERENCES (\w+)\((\w+)\)(?: ON DELETE ([A-Z ]+))?", raw)
                t["fks"].append({"col": fk.group(1), "table": fk.group(2), "ref": fk.group(3),
                                 "on_delete": (fk.group(4) or "NO ACTION").strip()})
            elif raw.startswith("CHECK"):
                t["checks"].append(raw[len("CHECK"):].strip())
            else:
                col, rest = raw.split(None, 1)
                for k, v in TYPES.items():
                    rest = rest.replace(k, v)
                is_id = "AUTO_INCREMENT" in rest
                typ = re.match(r"([A-Z]+(?:\([^)]*\))?(?: AUTO_INCREMENT)?)", rest).group(1)
                check = re.search(r"CHECK \((.*)\)$", rest)
                default = re.search(r"DEFAULT ('[^']*'|\S+)", rest)
                t["cols"].append({
                    "name": col, "type": typ.replace(" AUTO_INCREMENT", ""), "auto": is_id,
                    "null": "NULL" if (" NULL" in rest and "NOT NULL" not in rest) or not ("NOT NULL" in rest or is_id or "PRIMARY KEY" in rest) else "NOT NULL",
                    "default": default.group(1) if default else "",
                    "rule": check.group(1) if check else "",
                    "unique": " UNIQUE" in rest,
                })
                if is_id or "PRIMARY KEY" in rest:
                    t["pk"] = [col]
        for ix in INDEXES:
            im = re.match(r"CREATE INDEX (\w+) ON (\w+) \((.*)\)", ix)
            if im and im.group(2) == name:
                t["indexes"].append((im.group(1), im.group(3)))
        tables.append(t)
    return tables


def markdown(tables) -> str:
    out = ["## Appendix A. Database design (generated from app/db.py)", "",
           f"{len(tables)} tables. Names on the left of an arrow point to the table on the right. "
           "**PK** = primary key, **FK** = link to another table, **composite** = a key made of two columns. "
           "Types are MySQL (Aiven); the laptop's SQLite uses the matching types.", "",
           "![Database diagram](8_database_er.png)", ""]
    for t in tables:
        out += [f"### {t['name']}", "", PLAIN.get(t["name"], ""), ""]
        pk = ", ".join(t["pk"])
        keys = [f"**Primary key:** {pk}{' (composite)' if len(t['pk']) > 1 else ''}"]
        uniq = [", ".join(u) + (" (composite)" if len(u) > 1 else "") for u in t["unique"]]
        uniq += [c["name"] for c in t["cols"] if c["unique"]]
        if uniq:
            keys.append("**Unique:** " + "; ".join(uniq))
        if t["fks"]:
            keys.append("**Links:** " + "; ".join(f"`{f['col']}` → `{f['table']}.{f['ref']}` (on delete: {f['on_delete'].lower()})"
                                                for f in t["fks"]))
        if t["checks"]:
            keys.append("**Table rules:** " + "; ".join(f"`{c}`" for c in t["checks"]))
        if t["indexes"]:
            keys.append("**Indexes:** " + "; ".join(f"{n} ({c})" for n, c in t["indexes"]))
        out += ["  \n".join(keys), "", "| Column | Type / size | Null | Default | Key | Rule |", "|---|---|---|---|---|---|"]
        fk_cols = {f["col"]: f for f in t["fks"]}
        for c in t["cols"]:
            key = []
            if c["name"] in t["pk"]:
                key.append("PK" + (" (auto)" if c["auto"] else ""))
            if c["name"] in fk_cols:
                key.append(f"FK → {fk_cols[c['name']]['table']}")
            if c["unique"]:
                key.append("unique")
            rule = c["rule"].replace("|", "\\|")
            out.append(f"| `{c['name']}` | {c['type']} | {c['null']} | {c['default']} | {', '.join(key)} | {rule} |")
        out.append("")
    return "\n".join(out)


def mermaid(tables) -> str:
    """Picture of the tables: pk_users in the middle, the tables that link to it on both sides.
    Each box shows its keys (PK, composite PK, FK). Lines are the links, labelled with the column and on-delete."""
    lines = ["flowchart LR",
             "    classDef parent fill:#7d1f2c,stroke:#c9a15a,color:#fff",
             "    classDef child fill:#fbf1dc,stroke:#c9a15a,color:#3a2520",
             "    classDef alone fill:#e2eedf,stroke:#2f5a2a,color:#3a2520"]
    for t in tables:
        fk_cols = {f["col"]: f["table"] for f in t["fks"]}
        rows = [f"<b>{t['name']}</b>"]
        pk = t["pk"]
        rows.append(("PK (composite): " if len(pk) > 1 else "PK: ") + ", ".join(pk))
        for u in t["unique"]:
            rows.append("UNIQUE: " + ", ".join(u))
        rows += [f"FK: {c}" for c in fk_cols]
        lines.append(f'    {t["name"]}["{"<br/>".join(rows)}"]')
    children = [t for t in tables if t["fks"] and t["name"] != "pk_users"]
    half = (len(children) + 1) // 2
    for n, t in enumerate(children):
        for f in t["fks"]:
            label = f"{f['col']} · {f['on_delete'].lower()}"
            if n < half:
                lines.append(f'    {t["name"]} ---|"{label}"| {f["table"]}')
            else:
                lines.append(f'    {f["table"]} ---|"{label}"| {t["name"]}')
    for f in next(t for t in tables if t["name"] == "pk_users")["fks"]:
        lines.append(f'    pk_users ---|"{f["col"]} · {f["on_delete"].lower()} (self)"| pk_users')
    lines.append("    class pk_users parent")
    lines += [f"    class {t['name']} child" for t in children]
    lines += [f"    class {t['name']} alone" for t in tables if not t["fks"] and t["name"] != "pk_users"]
    return "\n".join(lines)


def main():
    tables = parse()
    (DOCS / "DB_DESIGN.md").write_text(markdown(tables), encoding="utf-8")
    mmd = DOCS / "8_database_er.mmd"
    mmd.write_text(mermaid(tables), encoding="utf-8")
    mmdc = shutil.which("mmdc")
    if mmdc:
        cfg = DOCS / "_mmd.json"
        cfg.write_text('{"theme":"base","themeVariables":{"primaryColor":"#fbf1dc","primaryBorderColor":"#c9a15a",'
                       '"lineColor":"#9a7b4f","fontFamily":"Arial","background":"#fbf5ea","edgeLabelBackground":"#fbf5ea","clusterBkg":"#fffaf0","clusterBorder":"#c9a15a"}}')
        subprocess.run([mmdc, "-i", str(mmd), "-o", str(DOCS / "8_database_er.png"), "-c", str(cfg), "-b", "#fbf5ea",
                        "-s", "2", "-w", "1400"], check=False, capture_output=True)
        cfg.unlink(missing_ok=True)
    print(f"Wrote docs/DB_DESIGN.md ({len(tables)} tables) and the ER diagram.")


if __name__ == "__main__":
    main()
