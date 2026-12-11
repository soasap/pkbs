"""Builds docs/PKBS_Requirements.pdf: the requirements, then two appendices at the bottom.

    pip install markdown playwright
    python -m playwright install chromium
    python scripts/build_requirements_pdf.py

    Appendix A  Database design: every table, column, size, primary / composite key and link.
                Made fresh from app/db.py each time (scripts/db_design.py), so it never goes stale.
    Appendix B  Workflow diagrams, taken from docs/FLOW.md. If the Mermaid tool (mmdc) is installed,
                the pictures are redrawn from FLOW.md first.

Edit REQUIREMENTS.md / FLOW.md / STRENGTHS.md (or the tables in app/db.py), then run this again.
It also writes docs/PKBS_Strengths.pdf from docs/STRENGTHS.md.
"""
import re
import shutil
import subprocess
import sys
from pathlib import Path

import markdown
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
NEW_PAGE = '<div style="break-before: page"></div>'
MMD_CONFIG = ('{"theme":"base","themeVariables":{"primaryColor":"#fbf1dc","primaryBorderColor":"#c9a15a",'
              '"lineColor":"#9a7b4f","fontFamily":"Arial","background":"#fbf5ea","edgeLabelBackground":"#fbf5ea","clusterBkg":"#fffaf0","clusterBorder":"#c9a15a"}}')
CSS = """
@page { size: Letter; margin: 16mm 14mm 18mm; }
body { font: 10.5pt/1.5 "Segoe UI", Arial, sans-serif; color: #3a2520; }
h1 { font: 700 26pt Georgia, serif; color: #7d1f2c; margin: 0 0 4px; }
h2 { font: 700 15pt Georgia, serif; color: #7d1f2c; border-bottom: 2px solid #c9a15a; padding-bottom: 3px;
     margin-top: 22px; break-after: avoid; }
h3 { font: 700 12pt Georgia, serif; color: #173f3f; margin-top: 14px; break-after: avoid; }
p, li { orphans: 3; widows: 3; }
table { border-collapse: collapse; width: 100%; margin: 8px 0 12px; font-size: 9.5pt; break-inside: auto; }
tr { break-inside: avoid; }
th { background: #7d1f2c; color: #fff; text-align: left; padding: 5px 7px; }
td { border-bottom: 1px solid #eadcc6; padding: 5px 7px; vertical-align: top; }
tr:nth-child(even) td { background: #fbf5ea; }
code { background: #f5e8cf; padding: 0 4px; border-radius: 3px; font-size: 9pt; }
img { max-width: 100%; max-height: 200mm; display: block; margin: 8px auto; break-inside: avoid; }
hr { border: 0; height: 5px; margin: 14px 0;
     background: linear-gradient(90deg, #7d1f2c 0 25%, #2f5a2a 25% 50%, #173f3f 50% 75%, #b8441f 75%); }
strong { color: #5a1420; }
"""


def flow_diagrams():
    """(number, title, picture file, mermaid text) for every diagram in FLOW.md."""
    out = []
    text = (DOCS / "FLOW.md").read_text(encoding="utf-8")
    for m in re.finditer(r"^## (\d+)\. (.+?)\n(.*?)```mermaid\n(.*?)```", text, re.S | re.M):
        num = m.group(1)
        pic = next((f.name for f in sorted(DOCS.glob(f"{num}_*.png"))), None)
        out.append((num, m.group(2).strip(), pic, m.group(4)))
    return out


def redraw(diagrams):
    """Redraw each workflow picture from FLOW.md when mmdc is installed (otherwise keep the old pictures)."""
    mmdc = shutil.which("mmdc")
    if not mmdc:
        print("mmdc not found: using the pictures already in docs/")
        return
    cfg = DOCS / "_mmd.json"
    cfg.write_text(MMD_CONFIG)
    for num, _title, pic, code in diagrams:
        if not pic:
            continue
        src = DOCS / f"_{num}.mmd"
        src.write_text(code, encoding="utf-8")
        subprocess.run([mmdc, "-i", str(src), "-o", str(DOCS / pic), "-c", str(cfg), "-b", "#fbf5ea",
                        "-s", "2", "-w", "1600"], check=False, capture_output=True)
        src.unlink(missing_ok=True)
    cfg.unlink(missing_ok=True)


ORDER = ["9", "10", "5", "1", "6", "2", "7", "4", "3"]  # order in the PDF: big picture first


def appendix_b(diagrams) -> str:
    parts = ["## Appendix B. Workflow diagrams (from docs/FLOW.md)", "",
             "Updated together with the requirements. Section 6 lists what each one shows."]
    by_num = {d[0]: d for d in diagrams}
    nums = [n for n in ORDER if n in by_num] + [d[0] for d in diagrams if d[0] not in ORDER]
    for i, num in enumerate(nums, 1):
        _n, title, pic, _code = by_num[num]
        if pic:
            parts += ["", NEW_PAGE if i > 1 else "", f"### B{i}. {title}", "", f"![{title}]({pic})"]
    return "\n".join(parts)


def main():
    subprocess.run([sys.executable, str(ROOT / "scripts" / "db_design.py")], check=True)
    diagrams = flow_diagrams()
    redraw(diagrams)
    full = "\n\n".join([
        (DOCS / "REQUIREMENTS.md").read_text(encoding="utf-8"),
        NEW_PAGE, (DOCS / "DB_DESIGN.md").read_text(encoding="utf-8"),
        NEW_PAGE, appendix_b(diagrams),
    ])
    html_body = markdown.markdown(full, extensions=["tables"])
    html = f"<!doctype html><html><head><meta charset='utf-8'><style>{CSS}</style></head><body>{html_body}</body></html>"
    page_file = DOCS / "_requirements.html"
    page_file.write_text(html, encoding="utf-8")
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page()
            page.goto(page_file.as_uri())
            page.pdf(path=str(DOCS / "PKBS_Requirements.pdf"), format="Letter", print_background=True,
                     display_header_footer=True, header_template="<span></span>",
                     footer_template="<div style='font:8px Arial;color:#9a7b4f;width:100%;text-align:center'>"
                                     "PKBS requirements · page <span class='pageNumber'></span> of <span class='totalPages'></span></div>",
                     margin={"top": "16mm", "bottom": "18mm", "left": "14mm", "right": "14mm"})
            browser.close()
    finally:
        page_file.unlink(missing_ok=True)
    print("Wrote", DOCS / "PKBS_Requirements.pdf")
    strengths_pdf()


def strengths_pdf():
    """docs/STRENGTHS.md -> docs/PKBS_Strengths.pdf: the one-page story of what makes PKBS special."""
    body = markdown.markdown((DOCS / "STRENGTHS.md").read_text(encoding="utf-8"), extensions=["tables"])
    extra = "h2 { margin-top: 14px; } li { margin-bottom: 3px; } body { font-size: 10pt; }"
    page_file = DOCS / "_strengths.html"
    page_file.write_text(f"<!doctype html><html><head><meta charset='utf-8'><style>{CSS}{extra}</style></head>"
                         f"<body>{body}</body></html>", encoding="utf-8")
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page()
            page.goto(page_file.as_uri())
            page.pdf(path=str(DOCS / "PKBS_Strengths.pdf"), format="Letter", print_background=True,
                     margin={"top": "14mm", "bottom": "14mm", "left": "14mm", "right": "14mm"})
            browser.close()
    finally:
        page_file.unlink(missing_ok=True)
    print("Wrote", DOCS / "PKBS_Strengths.pdf")


if __name__ == "__main__":
    main()
