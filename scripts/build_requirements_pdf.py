"""Builds docs/PKBS_Requirements.pdf from docs/REQUIREMENTS.md (with the diagram pictures in docs/).

    pip install markdown playwright
    python -m playwright install chromium
    python scripts/build_requirements_pdf.py

Edit REQUIREMENTS.md, then run this again. The PDF uses the PKBS theme colours.
"""
from pathlib import Path

import markdown
from playwright.sync_api import sync_playwright

DOCS = Path(__file__).resolve().parent.parent / "docs"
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
img { max-width: 100%; max-height: 230mm; display: block; margin: 8px auto; break-inside: avoid; }
hr { border: 0; height: 5px; margin: 14px 0;
     background: linear-gradient(90deg, #7d1f2c 0 25%, #2f5a2a 25% 50%, #173f3f 50% 75%, #b8441f 75%); }
strong { color: #5a1420; }
"""


def main():
    html_body = markdown.markdown((DOCS / "REQUIREMENTS.md").read_text(encoding="utf-8"), extensions=["tables"])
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


if __name__ == "__main__":
    main()
