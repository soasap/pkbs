"""Builds the PKBS manuals as PDFs in the manuals folder (D93). Run after every change:

    python scripts/make_manuals.py

D100: Render runs it at every build too (Build Command ends with: && python scripts/make_manuals.py --build),
so the manuals on the site always match the code that is live, without anyone remembering.

It deletes the old PDFs and writes fresh ones:
    manuals/PKBS_Master_Manual.pdf           Super Admin only: everything, incl. every page, table, setting name, script
    manuals/PKBS_Super_Admin_Manual.pdf      process guides, one per role (flow diagrams, where things are, who to call)
    manuals/PKBS_Regional_Manager_Manual.pdf
    manuals/PKBS_State_Coordinator_Manual.pdf
    manuals/PKBS_Pelli_Pedda_Manual.pdf
    manuals/PKBS_Family_User_Guide.pdf

The technical parts are read from the code itself (pages from Flask, tables from app/db.py, setting names from
os.getenv calls, scripts from their docstrings), so they are always current. The words are in
scripts/manual_content.py. Screenshots are taken from manuals/screens/*.png when present
(make them with: python scripts/make_manual_screens.py). Never contains a key, password or connection line.
"""
import ast
import inspect
import re
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from reportlab.graphics.shapes import Drawing, Line, Polygon, Rect, String  # noqa: E402
from reportlab.lib import colors  # noqa: E402
from reportlab.lib.enums import TA_CENTER  # noqa: E402
from reportlab.lib.pagesizes import letter  # noqa: E402
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet  # noqa: E402
from reportlab.lib.units import inch  # noqa: E402
from reportlab.platypus import (Image, KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer,  # noqa: E402
                                Table, TableStyle)

import manual_content as M  # noqa: E402

OUT = ROOT / "manuals"
SCREENS = OUT / "screens"
FILES = {"master": "PKBS_Master_Manual.pdf", "super": "PKBS_Super_Admin_Manual.pdf",
         "region": "PKBS_Regional_Manager_Manual.pdf", "state": "PKBS_State_Coordinator_Manual.pdf",
         "pedda": "PKBS_Pelli_Pedda_Manual.pdf", "family": "PKBS_Family_User_Guide.pdf"}
MAROON, GOLD, CREAM, INK = colors.HexColor("#7d1f2c"), colors.HexColor("#c9a227"), colors.HexColor("#fff8ec"), colors.HexColor("#2b1a10")
REGION_COLORS = {"Northeast": "#1f5f8b", "Midwest": "#2f7a3a", "South": "#a5401f", "West": "#6a2d8f"}

ss = getSampleStyleSheet()
H1 = ParagraphStyle("H1", parent=ss["Heading1"], textColor=MAROON, fontSize=20, spaceAfter=8)
H2 = ParagraphStyle("H2", parent=ss["Heading2"], textColor=MAROON, fontSize=14, spaceBefore=10, spaceAfter=4)
H3 = ParagraphStyle("H3", parent=ss["Heading3"], textColor=INK, fontSize=11.5, spaceBefore=6, spaceAfter=2)
BODY = ParagraphStyle("B", parent=ss["BodyText"], fontSize=10, leading=14, textColor=INK)
SMALL = ParagraphStyle("S", parent=BODY, fontSize=8, leading=10.5)
CAP = ParagraphStyle("C", parent=SMALL, alignment=TA_CENTER, textColor=colors.HexColor("#6b5a4a"))
TITLE = ParagraphStyle("T", parent=H1, fontSize=30, leading=36, alignment=TA_CENTER)


def esc(s) -> str:
    return (str(s or "")).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def bullets(items):
    return [Paragraph("&bull; " + esc(i), BODY) for i in items]


def table(rows, widths, header=True, font=8):
    data = [[Paragraph(esc(c) if not isinstance(c, Paragraph) else c, ParagraphStyle("t", parent=SMALL, fontSize=font,
             leading=font + 2.5)) if not isinstance(c, Paragraph) else c for c in r] for r in rows]
    t = Table(data, colWidths=widths, repeatRows=1 if header else 0)
    st = [("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#e2d3b5")), ("VALIGN", (0, 0), (-1, -1), "TOP"),
          ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, CREAM])]
    if header:
        st += [("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#f3e2b8"))]
    t.setStyle(TableStyle(st))
    return t


# ---------------------------------------------------------------- drawings
def flow_diagram(steps, width=7.0 * inch, per_row=3):
    """Boxes left-to-right in rows (snake order), joined by arrows."""
    bw, bh, gx, gy = (width - (per_row - 1) * 26) / per_row, 46, 26, 26
    rows = (len(steps) + per_row - 1) // per_row
    h = rows * bh + (rows - 1) * gy + 8
    d = Drawing(width, h)
    pos = []
    for i, text in enumerate(steps):
        r, c = divmod(i, per_row)
        if r % 2:
            c = per_row - 1 - c
        x, y = c * (bw + gx), h - 4 - (r + 1) * bh - r * gy
        pos.append((x, y))
        first, last = i == 0, i == len(steps) - 1
        d.add(Rect(x, y, bw, bh, rx=9, ry=9, fillColor=MAROON if first or last else CREAM,
                   strokeColor=GOLD, strokeWidth=1.4))
        words, line, lines = text.split(), "", []
        for w in words:
            if len(line + " " + w) > int(bw / 5.3):
                lines.append(line)
                line = w
            else:
                line = (line + " " + w).strip()
        lines.append(line)
        for k, ln in enumerate(lines[:3]):
            d.add(String(x + bw / 2, y + bh / 2 + 5 - k * 11 + (len(lines[:3]) - 1) * 5.5 - 5, ln, fontSize=8.6,
                         textAnchor="middle", fillColor=colors.white if first or last else INK, fontName="Helvetica-Bold"))
        d.add(String(x + 9, y + bh - 11, str(i + 1), fontSize=7, fillColor=GOLD, fontName="Helvetica-Bold"))
    for (x1, y1), (x2, y2) in zip(pos, pos[1:]):
        if abs(y1 - y2) < 1:                         # same row
            sx, ex = (x1 + bw, x2) if x2 > x1 else (x1, x2 + bw)
            sy = y1 + bh / 2
            d.add(Line(sx, sy, ex, sy, strokeColor=GOLD, strokeWidth=1.6))
            tip = ex
            dirn = 1 if x2 > x1 else -1
            d.add(Polygon([tip, sy, tip - 6 * dirn, sy + 4, tip - 6 * dirn, sy - 4], fillColor=GOLD, strokeColor=GOLD))
        else:                                        # down to next row
            cx = x1 + bw / 2
            d.add(Line(cx, y1, cx, y2 + bh, strokeColor=GOLD, strokeWidth=1.6))
            d.add(Polygon([cx, y2 + bh, cx - 4, y2 + bh + 6, cx + 4, y2 + bh + 6], fillColor=GOLD, strokeColor=GOLD))
    return d


def hierarchy_diagram(width=7.0 * inch):
    """Super Admin -> 4 regions -> example states -> Pelli Peddalu -> Families."""
    from app.services import org
    d = Drawing(width, 330)

    def box(x, y, w, h, text, sub="", fill=CREAM, ink=INK):
        d.add(Rect(x, y, w, h, rx=8, ry=8, fillColor=fill, strokeColor=GOLD, strokeWidth=1.2))
        d.add(String(x + w / 2, y + h / 2 + (3 if sub else -3), text, fontSize=9, textAnchor="middle", fillColor=ink,
                     fontName="Helvetica-Bold"))
        if sub:
            d.add(String(x + w / 2, y + h / 2 - 9, sub, fontSize=7, textAnchor="middle", fillColor=ink))

    def link(x1, y1, x2, y2):
        d.add(Line(x1, y1, x2, y2, strokeColor=GOLD, strokeWidth=1.2))

    box(width / 2 - 70, 285, 140, 38, "Super Admin", "above everyone", MAROON, colors.white)
    rw = (width - 30) / 4
    for i, (region, states) in enumerate(org.REGIONS.items()):
        x = i * (rw + 10)
        link(width / 2, 285, x + rw / 2, 252)
        box(x, 214, rw, 38, region, "Regional Manager", colors.HexColor(REGION_COLORS[region]), colors.white)
        link(x + rw / 2, 214, x + rw / 2, 196)
        box(x + 8, 158, rw - 16, 38, "State Coordinator", f"one per state ({len(states)})")
        link(x + rw / 2, 158, x + rw / 2, 140)
        box(x + 16, 102, rw - 32, 38, "Pelli Peddalu", "matchmakers")
        link(x + rw / 2, 102, x + rw / 2, 84)
        box(x + 24, 46, rw - 48, 38, "Families", "brides & grooms")
    d.add(String(width / 2, 18, "A higher level can do the work of any level below it. Empty posts stay Vacant until filled.",
                 fontSize=8, textAnchor="middle", fillColor=INK))
    return d


def screen(name, width=6.6 * inch):
    p = SCREENS / f"{name}.png"
    if not p.exists():
        return []
    from PIL import Image as PI
    im = PI.open(p).convert("RGB")
    w, h = im.size
    jpg = OUT / ".cache" / f"{name}.jpg"                    # JPEG keeps the PDFs small
    jpg.parent.mkdir(exist_ok=True)
    im.save(jpg, "JPEG", quality=78, optimize=True)
    p = jpg
    hgt = min(width * h / w, 7.2 * inch)
    return [KeepTogether([Image(str(p), width=hgt * w / h, height=hgt),
                          Paragraph(esc(M.SCREEN_CAPTIONS.get(name, name)), CAP), Spacer(1, 10)])]


# ---------------------------------------------------------------- facts read from the code
def site_facts():
    from app import create_app, db
    app = create_app({"DB_URL": "sqlite:///:memory:", "TESTING": True, "SECRET_KEY": "manual"})
    pages = []
    for rule in sorted(app.url_map.iter_rules(), key=lambda r: r.rule):
        f = app.view_functions[rule.endpoint]
        try:
            src = inspect.getsource(inspect.unwrap(f))
            full = inspect.getsource(sys.modules[f.__module__])
        except (OSError, TypeError):
            src = full = ""
        who = "Everyone"
        m = re.search(r"@role_required\(db\.ROLE_(\w+)\)\s*\n\s*def " + re.escape(f.__name__) + r"\b", full)
        if m:
            who = {"ADMIN": "Staff", "SUPER": "Super Admin", "MEMBER": "Members"}.get(m.group(1), m.group(1))
        elif re.search(r"@login_required\s*\n\s*def " + re.escape(f.__name__) + r"\b", full):
            who = "Signed in"
        tpl = ", ".join(sorted(set(re.findall(r'render_template\(\s*"([^"]+)"', src))))
        doc = (inspect.getdoc(f) or "").split("\n\n")[0].replace("\n", " ")
        pages.append({"url": rule.rule, "methods": ",".join(sorted(rule.methods - {"HEAD", "OPTIONS"})),
                      "endpoint": rule.endpoint, "who": who, "template": tpl,
                      "what": M.PAGE_NOTES.get(rule.endpoint) or doc})
    tables = []
    for m in re.finditer(r"CREATE TABLE IF NOT EXISTS (\w+) \((.*?)\n\);", db.SCHEMA, re.S):
        cols = [c.strip().split()[0] for c in m.group(2).split("\n")
                if c.strip() and not c.strip().startswith(("FOREIGN", "PRIMARY KEY (", "UNIQUE (", "CHECK"))]
        cols += [c for t, c, _ in db.ADDED_COLUMNS if t == m.group(1) and c not in cols]
        tables.append((m.group(1), cols))
    envs = set()
    for p in list((ROOT / "app").rglob("*.py")) + list((ROOT / "scripts").glob("*.py")) + [ROOT / "wsgi.py"]:
        if p.exists():
            envs |= set(re.findall(r"""(?:getenv|environ\.get)\(\s*["']([A-Z][A-Z0-9_]+)["']""", p.read_text(encoding="utf-8")))
    scripts = []
    for p in sorted((ROOT / "scripts").glob("*.py")):
        try:
            doc = ast.get_docstring(ast.parse(p.read_text(encoding="utf-8"))) or ""
        except SyntaxError:
            doc = ""
        scripts.append((p.name, doc.split("\n\n")[0].replace("\n", " ")))
    templates = sorted(str(p.relative_to(ROOT / "app" / "templates")) for p in (ROOT / "app" / "templates").rglob("*.html"))
    decisions = re.findall(r"^\| (D\d+) \| (.+?) \|", (ROOT / "docs" / "REQUIREMENTS.md").read_text(encoding="utf-8"), re.M)
    return {"pages": pages, "tables": tables, "envs": sorted(envs), "scripts": scripts, "templates": templates,
            "decisions": decisions}


# ---------------------------------------------------------------- building
def cover(title, who):
    return [Spacer(1, 1.6 * inch), Paragraph("PKBS", ParagraphStyle("k", parent=TITLE, textColor=GOLD, fontSize=44, leading=50)),
            Paragraph("Pellichupulu · Kutumbalu · Bandhutvalu · Sambaralu", CAP), Spacer(1, 0.4 * inch),
            Paragraph(esc(title), TITLE), Spacer(1, 0.2 * inch), Paragraph(esc(who), CAP),
            Spacer(1, 2.2 * inch), Paragraph(f"Made {date.today():%d %B %Y} from the live code. A new copy is made with every change.", CAP),
            PageBreak()]


def role_story(key):
    g = M.ROLE_GUIDES[key]
    out = [Paragraph(esc(g["title"]), H1), Paragraph(f"<b>Who you are:</b> {esc(g['who'])}", BODY),
           Paragraph(f"<b>You report to:</b> {esc(g['reports'])}", BODY), Spacer(1, 6)]
    for title, flow in g["flows"]:
        out += [KeepTogether([Paragraph(esc(title), H2), flow_diagram(M.FLOWS[flow]), Spacer(1, 6)])]
    if key != "family":
        out += [KeepTogether([Paragraph("The team", H2), hierarchy_diagram(), Spacer(1, 4)])]
    for title, items in g["sections"]:
        out += [Paragraph(esc(title), H2)] + bullets(items)
    if key != "family":
        out += [Paragraph("Rules for every staff member", H2)] + bullets(M.COMMON_STAFF_RULES)
    shots = [s for n in M.SCREENS_FOR.get(key, []) for s in screen(n)]
    if shots:
        out += [PageBreak(), Paragraph("What the screens look like", H2)] + shots
    return out


def master(facts):
    from app.services import org
    out = cover("Master Manual", "Super Admin only. Every page, table, setting name, script and process. Keep it private.")
    out += [Paragraph("Contents", H1)] + bullets([
        "1. The big picture and the organization chart", "2. Every role's process (flows)",
        "3. Navigation: the left menus", "4. Every page of the site", "5. Database tables",
        "6. Settings (environment variable names) and outside services", "7. Scripts, SQL files, deploy",
        "8. Screens and charts", "9. Decisions log"]) + [PageBreak()]
    out += [Paragraph("1. The big picture", H1)] + bullets([
        "PKBS is a Flask website for Telugu families in the US (next: Kannada, Tamil, Malayalam, then North Indian "
        "communities - see app/services/markets.py).",
        "Every family is visited at home by a Pelli Pedda; documents are seen, never kept.",
        "Hosting: Render (web service + daily email cron). Database: MySQL on Aiven. Payments: Stripe. Email: Resend."])
    out += [Paragraph("Organization chart", H2), hierarchy_diagram(), Paragraph("Regions and states", H3),
            table([["Region", "States"]] + [[r, ", ".join(s)] for r, s in org.REGIONS.items()], [1.1 * inch, 5.9 * inch]),
            KeepTogether([Paragraph("The family journey", H2), flow_diagram(M.FLOWS["family"])]),
            KeepTogether([Paragraph("How a request for approval moves", H2), flow_diagram(M.FLOWS["approval"])]), PageBreak()]
    out += [Paragraph("2. Every role's process", H1)]
    for key in ("super", "region", "state", "pedda", "family"):
        g = M.ROLE_GUIDES[key]
        out += [Paragraph(esc(g["title"]), H2), Paragraph(esc(g["who"]), BODY)]
        for title, flow in g["flows"][:1]:
            out += [KeepTogether([Paragraph(esc(title), H3), flow_diagram(M.FLOWS[flow])])]
        for title, items in g["sections"]:
            out += [Paragraph(esc(title), H3)] + bullets(items)
    out += [PageBreak(), Paragraph("3. Navigation", H1), Paragraph(
        "Staff: the left menu (app/templates/admin/_nav.html) in groups - Today, Organization, People, Checks, Family, "
        "Talk, Super Admin, Member side. Senior staff also see Organization and Needs approval. Members: the left menu "
        "(app/templates/partials/_member_nav.html) - Find, Connect, My profile, Family, Premium. The header keeps only "
        "home, the green Needs approval button (senior staff), Go Premium (members), the bell, Settings, Log out.", BODY)]
    out += [PageBreak(), Paragraph(f"4. Every page of the site ({len(facts['pages'])} addresses)", H1),
            Paragraph("Who: Everyone / Signed in / Staff / Super Admin. Staff pages also check the area a person looks after.", SMALL),
            table([["Address", "Who", "What it does", "Template"]] +
                  [[p["url"] + (f"  ({p['methods']})" if p["methods"] != "GET" else ""), p["who"], p["what"], p["template"]]
                   for p in facts["pages"]], [1.85 * inch, 0.7 * inch, 3.15 * inch, 1.3 * inch], font=7)]
    out += [PageBreak(), Paragraph(f"5. Database tables ({len(facts['tables'])})", H1),
            Paragraph("Built by app/db.py (SCHEMA + ADDED_COLUMNS + INDEXES). On Aiven they are created with the SQL files "
                      "in /sql, made by scripts/make_workbench_sql.py.", BODY),
            table([["Table", "What it keeps", "Columns"]] +
                  [[t, M.TABLE_NOTES.get(t, ""), ", ".join(c)] for t, c in facts["tables"]],
                  [1.2 * inch, 2.4 * inch, 3.4 * inch], font=7)]
    out += [PageBreak(), Paragraph("6. Settings (names only - values live in .env / Render, never here)", H1),
            table([["Setting", "Where it is set", "What it is for"]] +
                  [[e, *M.ENV_NOTES.get(e, ("?", "Add a note in scripts/manual_content.py"))] for e in facts["envs"]],
                  [1.8 * inch, 1.8 * inch, 3.4 * inch]),
            Paragraph("Outside services and addresses", H2),
            table([["Service", "What PKBS uses it for"]] + [list(s) for s in M.SERVICES], [1.8 * inch, 5.2 * inch])]
    out += [PageBreak(), Paragraph("7. Scripts, SQL files, deploy", H1),
            table([["Script", "What it does"]] + [[n, d] for n, d in facts["scripts"]], [1.9 * inch, 5.1 * inch]),
            Paragraph("SQL files (MySQL Workbench)", H2), table([["File", "Use"]] + [
                ["sql/pkbs_live_setup.sql", "Live database pkbs: adds missing tables/columns. Safe to run again."],
                ["sql/pkbs_test_setup.sql", "Test database pkbs_test: same."],
                ["sql/make_super_admin.sql", "Make an account Super Admin (type the email first)."]], [2.2 * inch, 4.8 * inch]),
            Paragraph("Deploy, step by step", H2)] + bullets([
                "Run the two setup SQL files in Workbench when tables change (before pushing).",
                "git status, then git add only the intended files, commit, push. Render deploys main automatically.",
                "Build: pip install -r requirements.txt && python scripts/get_geoip.py && python scripts/make_manuals.py --build. Start: gunicorn wsgi:app.",
                "Coming Soon until: UPDATE pk_site_switch SET live = TRUE;",
                "The manuals rebuild themselves at every Render build (D100); on the laptop: python scripts/make_manuals.py."]) + [
            Paragraph(f"Templates ({len(facts['templates'])})", H2), Paragraph(esc(", ".join(facts["templates"])), SMALL)]
    shots = [s for n in M.SCREENS_FOR["master"] for s in screen(n)]
    out += [PageBreak(), Paragraph("8. Screens and charts", H1), Paragraph(
        "Overview: join and plan charts. Login map: a US map coloured by logins plus pie charts by region and country; "
        "click a number to see the people. Organization: the clickable chart. Screens below are from test data.", BODY)] + \
        (shots or [Paragraph("Screens appear here after running scripts/make_manual_screens.py.", SMALL)])
    out += [PageBreak(), Paragraph("9. Decisions log (docs/REQUIREMENTS.md)", H1),
            table([["No.", "Decision"]] + [[n, re.sub(r"\*\*", "", t)[:600]] for n, t in facts["decisions"]],
                  [0.5 * inch, 6.5 * inch], font=7)]
    return out


def footer(title):
    def draw(canvas, doc):
        canvas.saveState()
        canvas.setStrokeColor(GOLD)
        canvas.line(0.7 * inch, 0.6 * inch, letter[0] - 0.7 * inch, 0.6 * inch)
        canvas.setFont("Helvetica", 7.5)
        canvas.setFillColor(colors.HexColor("#6b5a4a"))
        canvas.drawString(0.7 * inch, 0.42 * inch, f"PKBS · {title}")
        canvas.drawRightString(letter[0] - 0.7 * inch, 0.42 * inch, f"Page {doc.page}")
        canvas.restoreState()
    return draw


def build(key, story, title):
    path = OUT / FILES[key]
    doc = SimpleDocTemplate(str(path), pagesize=letter, leftMargin=0.7 * inch, rightMargin=0.7 * inch,
                            topMargin=0.7 * inch, bottomMargin=0.8 * inch, title=f"PKBS {title}", author="PKBS")
    doc.build(story, onFirstPage=footer(title), onLaterPages=footer(title))
    return path


def main():
    OUT.mkdir(exist_ok=True)
    for old in OUT.glob("*.pdf"):                       # the old copies go; fresh ones replace them
        old.unlink()
    facts = site_facts()
    made = [build("master", master(facts), "Master Manual")]
    for key in ("super", "region", "state", "pedda", "family"):
        g = M.ROLE_GUIDES[key]
        made.append(build(key, cover(g["title"], g["who"]) + role_story(key), g["title"]))
    for p in made:
        print(f"wrote {p.relative_to(ROOT)}  ({p.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    if "--build" in sys.argv:          # D100: at every Render build; a problem here never stops the site deploying
        try:
            main()
        except Exception as e:          # noqa: BLE001
            print(f"manuals not rebuilt ({e}); the PDFs from GitHub are used")
    else:
        main()
