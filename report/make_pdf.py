"""Make report/LCAS-APT_technical_report.pdf.

    python report/make_pdf.py [outputs/<run folder>]

Run from the repository root. Needs Google Chrome or Microsoft Edge, and the
Python package pymupdf (pip install pymupdf). Steps: build the HTML, print it,
read the page each section starts on, rebuild with those page numbers in the
contents list, print again, then set the PDF title, authors and keywords.
"""
import json
import os
import pathlib
import subprocess
import sys

import pymupdf

ROOT = pathlib.Path(__file__).resolve().parent.parent
HTML = ROOT / "report" / "LCAS-APT_technical_report.html"
PDF = ROOT / "report" / "LCAS-APT_technical_report.pdf"
WORK = ROOT / "report" / "LCAS-APT_technical_report.work.pdf"   # printed here, moved to PDF at the end
TOC = ROOT / "report" / "toc_pages.json"
BRAND = ROOT / "report" / "brand"
HEADINGS = {"sum": "Summary", "s1": "Where this work fits in LCAS-APT", "s2": "The analytics pipeline", "s3": "The AI skill",
            "s4": "Demonstration on public rice data", "s5": "An optional rapid form", "s6": "Limits and next steps",
            "sa": "The pipeline's data dictionary"}
BROWSERS = [r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
            r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
            "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "/usr/bin/google-chrome", "/usr/bin/chromium"]


def build():
    subprocess.run([sys.executable, str(ROOT / "report" / "build_report.py"), *sys.argv[1:]], cwd=ROOT, check=True)


def print_pdf():
    browser = next((b for b in BROWSERS if os.path.exists(b)), None)
    if browser is None:
        sys.exit("Chrome or Edge not found. Open the HTML file and print it to PDF by hand (A4, background graphics on).")
    subprocess.run([browser, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                    f"--print-to-pdf={WORK}", HTML.as_uri()], check=True, stderr=subprocess.DEVNULL)


def big_text(page):
    return " ".join(span["text"] for block in page.get_text("dict")["blocks"] for line in block.get("lines", [])
                    for span in line["spans"] if span["size"] > 18)


def section_pages():
    doc = pymupdf.open(WORK)
    pages = {}
    for key, heading in HEADINGS.items():
        for number, page in enumerate(doc, start=1):
            if heading in big_text(page):
                pages[key] = number
                break
    doc.close()
    return pages


def stamp(doc):
    """Put the program template's page furniture on every page but the covers: the thin contour band on the
    left edge, the lockup top left and the CGIAR logo bottom left (positions as in the LCAS-APT Protocol v1).
    The contents page also gets the wide contour band on the right."""
    mm = 72 / 25.4
    xref = {}
    for page in list(doc)[1:-1]:
        w, h = page.rect.width, page.rect.height
        for name, rect in (("sfp-contour-band-thin.png", pymupdf.Rect(0, 0, 13 * mm, h)),
                           ("cgiar-sustainable-farming-lockup.png", pymupdf.Rect(25 * mm, 10 * mm, 59.6 * mm, 23.9 * mm)),
                           ("cgiar-logo-khaki.png", pymupdf.Rect(25 * mm, h - 17 * mm, 33.1 * mm, h - 7.6 * mm))):
            if name in xref:
                page.insert_image(rect, xref=xref[name])
            else:
                xref[name] = page.insert_image(rect, filename=str(BRAND / name))
        if big_text(page).startswith("Contents"):
            page.insert_image(pymupdf.Rect(w - 68 * mm, 0, w, h), filename=str(BRAND / "sfp-contour-band-wide.png"), keep_proportion=False)


if TOC.exists():
    TOC.unlink()
build()
print_pdf()
pages = section_pages()
missing = set(HEADINGS) - set(pages)
if missing:
    sys.exit(f"Could not find the start page of: {sorted(missing)}")
TOC.write_text(json.dumps(pages), encoding="utf-8")
build()
print_pdf()
if section_pages() != pages:
    sys.exit("Page numbers moved after the contents list was filled in. Run again.")

doc = pymupdf.open(WORK)
stamp(doc)
doc.set_metadata({
    "title": "LCAS-APT analytics pipeline and AI skill: from a survey export to AI-ready agronomy priorities",
    "author": "Adama Ndour; Deo-Gratias Judrita Mawugnon Hougni; Anton Urfels; Vimbayi Grace Petrova Chimonyo",
    "subject": "CGIAR Sustainable Farming Science Program technical report",
    "keywords": "agronomy; surveys; yield gaps; data collection; artificial intelligence; rice; farming systems",
})
n = len(doc)
tmp = PDF.with_suffix(".tmp.pdf")
doc.save(tmp, garbage=3, deflate=True)
doc.close()
WORK.unlink()
try:
    os.replace(tmp, PDF)
except PermissionError:
    sys.exit(f"{PDF.name} is open in another program. Close it there, then rename {tmp.name} to {PDF.name}.")
print(f"{PDF.relative_to(ROOT)}: {n} pages, {PDF.stat().st_size / 1e6:.1f} MB, contents pages {pages}")
