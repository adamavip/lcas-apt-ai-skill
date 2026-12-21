"""Build the LCAS-APT technical report (HTML, then PDF with Chrome).

    python report/build_report.py [outputs/<run folder>]

Every figure and number in the results section is read from the pipeline
outputs, so the report cannot drift from the analysis. Standard library only.
Run from the repository root. To make the PDF, run report/make_pdf.py, which
calls this script, prints with Chrome or Edge and fills in the contents page.
"""
import csv
import html
import json
import os
import re
import sys

RUN = sys.argv[1] if len(sys.argv) > 1 else "outputs/demo_india_rice_2017_18"
OUT = "report/LCAS-APT_technical_report.html"

GREEN, MINT, MINT2, KHAKI, INK, GREY, PAPER = "#033529", "#18F2BE", "#58FBD4", "#A8A07D", "#1c1c1c", "#747474", "#F6F7F3"

TITLE_MAIN = "LCAS-APT analytics pipeline and AI skill"
TITLE_SUB = "From an export of the standard LCAS-APT survey to AI-ready agronomy priorities"
TITLE = f"{TITLE_MAIN}: from a survey export to AI-ready agronomy priorities"
SHORT = "LCAS-APT analytics pipeline and AI skill"
DATE = "December 2026"
REPO_URL = "https://github.com/adamavip/lcas-apt-ai-skill"
AUTHORS = [("Adama Ndour", 1), ("Deo-Gratias Judrita Mawugnon Hougni", 1), ("Anton Urfels", 2),
           ("Vimbayi Grace Petrova Chimonyo", 1)]
AFFIL = {1: "International Maize and Wheat Improvement Center (CIMMYT)", 2: "International Rice Research Institute (IRRI)"}
CITATION = (f"Ndour, A., Hougni, D.-G.J.M., Urfels, A. and Chimonyo, V.G.P. 2026. {TITLE}. CGIAR Sustainable Farming "
            "Science Program Technical Report. Texcoco, Mexico: CIMMYT.")


def rows(path):
    with open(path, encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def e(s):
    return html.escape(str(s), quote=True)


ins = json.load(open(os.path.join(RUN, "insights.json"), encoding="utf-8"))
crop = ins["crops"][0]
drivers = rows(os.path.join(RUN, "tables", "rice_drivers.csv"))
gaps = rows(os.path.join(RUN, "tables", "rice_yield_gap_by_state.csv"))
stress = rows(os.path.join(RUN, "tables", "rice_constraints.csv"))
dictionary = rows("form/LCAS-APT_data_dictionary.csv")
# Page numbers for the contents list. make_pdf.py writes this file after a first print.
TOC_PAGES = json.load(open("report/toc_pages.json")) if os.path.exists("report/toc_pages.json") else {}
TOC = [("", "sum", "Summary"), ("1", "s1", "Where this work fits in LCAS-APT"), ("2", "s2", "The analytics pipeline"), ("3", "s3", "The AI skill"),
       ("4", "s4", "Demonstration on public rice data"), ("5", "s5", "An optional rapid form"), ("6", "s6", "Limits and next steps"),
       ("A", "sa", "Annex: the pipeline's data dictionary")]
toc_html = "".join(f'<li><span class="n">{n}</span><a href="#{i}">{t}</a><span class="pg">{TOC_PAGES.get(i, "")}</span></li>' for n, i, t in TOC)

N_ALL, N_Y = crop["n"], crop["n_with_yield"]


def urea_total_differs(path):
    """Plots of the template-layout test file where the stored urea total is not the sum of the urea applications."""
    num = lambda v: float(v) if v not in ("", "NA") else None
    n = 0
    for r in rows(path):
        r = {k.rsplit("/", 1)[-1]: v for k, v in r.items()}
        parts = [num(r[k]) for k in ("amt_urea_basal", "td1_amt_urea", "td2_amt_urea", "td3_amt_urea")]
        if any(v is not None for v in parts) and abs(sum(v or 0 for v in parts) - (num(r["total_urea_applied"]) or 0)) > 0.01:
            n += 1
    return n


UREA_DIFF = urea_total_differs("examples/standard_template_sample.csv")
YO, MODEL = crop["yield_overall"], crop["model"]
ASKED = [d for d in dictionary if d["type"] not in ("calculate", "note", "deviceid", "start", "end", "today")]
ALWAYS = [d for d in ASKED if not d["relevant"]]
SRC = {}
for d in dictionary:
    SRC[d["source"]] = SRC.get(d["source"], 0) + 1
STATE_NAMES = {"WestBengal": "West Bengal", "UttarPradesh": "Uttar Pradesh", "Chattisgarh": "Chhattisgarh"}

# ---------------------------------------------------------------- charts ----
FONT = "Arial, Helvetica, sans-serif"


def chart_priorities():
    mg = [d for d in drivers if d["kind"] == "management" and d["expected_gain_t_ha"] not in ("", "NA")]
    mg = sorted(mg, key=lambda d: -float(d["expected_gain_t_ha"]))[:8]
    peak = float(mg[0]["expected_gain_t_ha"])
    left, y0, band, width = 250, 10, 26, 330
    out = [f'<svg viewBox="0 0 680 {y0 + band * len(mg) + 6}" role="img" aria-label="Management factors ranked by expected yield gain" font-family="{FONT}" font-size="12">']
    for i, d in enumerate(mg):
        g = float(d["expected_gain_t_ha"])
        y = y0 + i * band
        ranked = g >= 0.05
        fill = GREEN if i == 0 else (KHAKI if ranked else "#d9d6c6")
        label = re.sub(r" \(.*\)$", "", d["factor"])
        out.append(f'<text x="{left - 10}" y="{y + 13}" text-anchor="end" fill="{INK}">{e(label)}</text>')
        out.append(f'<rect x="{left}" y="{y}" width="{g / peak * width:.1f}" height="18" fill="{fill}"/>')
        out.append(f'<text x="{left + g / peak * width + 8:.1f}" y="{y + 13}" fill="{INK}" font-weight="{"bold" if i == 0 else "normal"}">{g:.2f} t/ha</text>')
    out.append("</svg>")
    return "".join(out), mg


def chart_gap():
    gs = sorted(gaps, key=lambda d: -float(d["attainable_yield"]))
    lo, hi = 3.0, 9.0
    left, y0, band, width = 190, 34, 27, 410
    x = lambda v: left + (float(v) - lo) / (hi - lo) * width
    h = y0 + band * len(gs) + 26
    out = [f'<svg viewBox="0 0 680 {h}" role="img" aria-label="Mean and attainable rice yield by state" font-family="{FONT}" font-size="12">']
    for t in range(3, 10):
        out.append(f'<line x1="{x(t)}" x2="{x(t)}" y1="{y0 - 8}" y2="{h - 24}" stroke="#e3e3dc"/>')
        out.append(f'<text x="{x(t)}" y="{h - 8}" text-anchor="middle" fill="{GREY}" font-size="11">{t}</text>')
    out.append(f'<text x="{left + width + 12}" y="{h - 8}" fill="{GREY}" font-size="11">t/ha</text>')
    out.append(f'<circle cx="{left}" cy="12" r="5" fill="{KHAKI}"/><text x="{left + 10}" y="16" fill="{INK}">Mean yield</text>')
    out.append(f'<circle cx="{left + 110}" cy="12" r="5" fill="{GREEN}"/><text x="{left + 120}" y="16" fill="{INK}">Attainable yield (90th percentile of farmers)</text>')
    for i, d in enumerate(gs):
        y = y0 + i * band + 10
        name = STATE_NAMES.get(d["area"], d["area"])
        out.append(f'<text x="{left - 14}" y="{y + 4}" text-anchor="end" fill="{INK}">{e(name)} <tspan fill="{GREY}" font-size="10.5">n={int(d["n"]):,}</tspan></text>')
        out.append(f'<line x1="{x(d["mean_yield"])}" x2="{x(d["attainable_yield"])}" y1="{y}" y2="{y}" stroke="#c9c6b4" stroke-width="5"/>')
        out.append(f'<circle cx="{x(d["mean_yield"])}" cy="{y}" r="6" fill="{KHAKI}"/>')
        out.append(f'<circle cx="{x(d["attainable_yield"])}" cy="{y}" r="6" fill="{GREEN}"/>')
        out.append(f'<text x="{x(d["attainable_yield"]) + 12}" y="{y + 4}" fill="#5c5c5c" font-size="11" paint-order="stroke" stroke="#fff" stroke-width="5" stroke-linejoin="round">gap {float(d["yield_gap"]):.2f} ({float(d["yield_gap_pct"]):.0f}%)</text>')
    out.append("</svg>")
    return "".join(out), gs


def chart_stress():
    ss = sorted(stress, key=lambda d: -float(d["share_affected_pct"]))
    left, y0, band, width = 250, 10, 30, 300
    out = [f'<svg viewBox="0 0 680 {y0 + band * len(ss) + 4}" role="img" aria-label="Share of plots affected by each stress" font-family="{FONT}" font-size="12">']
    for i, d in enumerate(ss):
        s, diff = float(d["share_affected_pct"]), float(d["yield_difference_t_ha"])
        y = y0 + i * band
        out.append(f'<text x="{left - 10}" y="{y + 15}" text-anchor="end" fill="{INK}">{e(d["constraint"])}</text>')
        out.append(f'<rect x="{left}" y="{y}" width="{s / 60 * width:.1f}" height="21" fill="{GREEN if i == 0 else KHAKI}"/>')
        out.append(f'<text x="{left + s / 60 * width + 8:.1f}" y="{y + 15}" fill="{INK}">{s:.0f}% of plots <tspan fill="{GREY}">({diff:+.2f} t/ha)</tspan></text>')
    out.append("</svg>")
    return "".join(out), ss


svg_pri, top = chart_priorities()
svg_gap, gs = chart_gap()
svg_stress, ss = chart_stress()
drought = next(d for d in stress if d["constraint"].startswith("Drought"))
flood = next(d for d in stress if d["constraint"].startswith("Flood"))
lodging = next(d for d in stress if d["constraint"].startswith("Lodging"))
irr = top[0]
nit = next(d for d in drivers if d["variable"] == "n_rate")

# ------------------------------------------------------------ small parts ---


def gap_table():
    body = "".join(
        f'<tr><td>{e(STATE_NAMES.get(d["area"], d["area"]))}</td><td class="n">{int(d["n"]):,}</td>'
        f'<td class="n">{float(d["mean_yield"]):.2f}</td><td class="n">{float(d["attainable_yield"]):.2f}</td>'
        f'<td class="n">{float(d["yield_gap"]):.2f}</td><td class="n">{float(d["yield_gap_pct"]):.0f}%</td></tr>'
        for d in sorted(gaps, key=lambda d: -float(d["yield_gap"])))
    return ('<table><thead><tr><th>State</th><th class="n">Plots</th><th class="n">Mean yield (t/ha)</th>'
            '<th class="n">Attainable yield (t/ha)</th><th class="n">Gap (t/ha)</th><th class="n">Gap, share of attainable</th>'
            f'</tr></thead><tbody>{body}</tbody></table>')


def driver_table():
    def lvl(v):
        try:
            return f"{float(v):.0f}"
        except ValueError:
            return {"no": "No", "yes": "Yes", "PvtSeedDealer": "Private dealer", "GovernmentKVKSAU": "Government, KVK or university"}.get(v, v)
    body = "".join(
        f'<tr><td>{e(d["factor"])}</td><td>{e(lvl(d["typical_level"]))}</td><td>{e(lvl(d["best_level"]))}</td>'
        f'<td class="n">{float(d["expected_gain_t_ha"]):.2f}</td><td class="n">{float(d["share_at_best_pct"]):.0f}%</td></tr>'
        for d in top[:5])
    return ('<table><thead><tr><th>Management factor</th><th>Typical level</th><th>Best observed level</th>'
            '<th class="n">Expected gain (t/ha)</th><th class="n">Plots already there</th></tr></thead>'
            f'<tbody>{body}</tbody></table>')


def annex_table():
    tag = {"LCAS module (unchanged)": ("LCAS", "t1"), "LCAS module (edited, see note)": ("LCAS, edited", "t2"),
           "LCAS harmonized dataset variable (not in current module forms)": ("LCAS dataset", "t3"),
           "LCAS-APT extension (new)": ("New", "t4"), "Form metadata": ("Metadata", "t5")}
    out, last = [], None
    for d in dictionary:
        if d["type"] == "note":
            continue
        if d["module"] != last:
            last = d["module"]
            out.append(f'<tr class="grp"><td colspan="5">{e(last)}</td></tr>')
        lab = d["label"] or {"calculate": "Calculated in the form", "deviceid": "Device identifier", "start": "Interview start time",
                             "end": "Interview end time", "today": "Date of interview"}.get(d["type"], "")
        lab = lab.replace("${surveyed_plot}__${llu}", "[plot]").replace("[${surveyed_plot}__${llu}]", "[plot]")
        lab = re.sub(r"\$\{crop_name\}", "[crop]", lab)
        lab = re.sub(r"\$\{(\w+)\}", r"[\1]", lab).replace("[[plot]]", "[plot]").replace("[plot] plot", "[plot]")
        lab = re.sub(r"\s+", " ", lab).strip()
        lab = re.sub(r"\[\[plot\]\s*\]", "[plot]", lab).replace(" ?", "?").replace("( ", "(")
        if len(lab) > 96:
            lab = lab[:93].rsplit(" ", 1)[0] + "…"
        t, cls = tag[d["source"]]
        typ = d["type"].replace("select_one", "single choice").replace("select_multiple", "multiple choice").replace("geopoint", "GPS point")
        pv = PROTO.get(d["name"], [])
        proto = pv[0] if len(pv) == 1 else (f"{pv[0]}, {pv[1]}" if len(pv) == 2 else (f"{pv[0]} and {len(pv) - 1} more" if pv else ""))
        out.append(f'<tr><td class="var">{e(d["name"])}</td><td>{e(lab)}</td><td>{e(typ)}</td><td><span class="tag {cls}">{t}</span></td><td class="var">{e(proto)}</td></tr>')
    return ('<table class="annex"><thead><tr><th>Variable</th><th>Question or content</th><th>Type</th><th>Origin</th><th>Name in Protocol v1</th></tr></thead>'
            f'<tbody>{"".join(out)}</tbody></table>')


def authors_html(sep=", "):
    return sep.join(f'{e(n)}<sup>{a}</sup>' for n, a in AUTHORS)


STEPS = [("1", "Import", "Reads csv or xlsx and recognises the layout: the standard template, a public LCAS file or Protocol-document names. Brings them to the standard names."),
         ("2", "Clean", "Checks types, limits, codes, dates, coordinates, consent and duplicates. Logs every action."),
         ("3", "Derive", "Plot area, yield in t/ha, N, P2O5 and K2O rates, sowing date against the state median, stress flags."),
         ("4", "Prioritize", "Yield gap by area, ranked management factors, stress prevalence and yield difference."),
         ("5", "Report", "Tables, charts, a numbers-only summary and insights.json for the AI skill.")]
steps_html = "".join(f'<tr><td><span class="k">{n}</span>{t}</td><td>{d}</td></tr>' for n, t, d in STEPS)

# Page layout follows the program's report template (LCAS-APT Protocol v1): contour band on the left edge,
# lockup top left, CGIAR logo bottom left. make_pdf.py stamps the band and both logos on every inner page.
CSS = f"""
@page {{ size: A4; margin: 27mm 19mm 22mm 25mm;
  @top-right {{ content: "CGIAR Sustainable Farming Science Program Report  |  {SHORT}"; font: bold 7.3pt Arial, sans-serif; color: {GREEN};
               vertical-align: top; padding-top: 15.5mm; }}
  @bottom-right {{ content: "{DATE}  |  Page " counter(page) " of " counter(pages); font: 7.3pt Arial, sans-serif; color: {GREY};
                  vertical-align: top; padding-top: 7.5mm; }} }}
@page bleed {{ margin: 0; @top-right {{ content: none; }} @bottom-right {{ content: none; }} }}
@page toc {{ @top-right {{ content: none; }} @bottom-right {{ content: none; }} }}
* {{ box-sizing: border-box; -webkit-print-color-adjust: exact; print-color-adjust: exact; }}
html {{ font: 10pt/1.52 Arial, Helvetica, sans-serif; color: {INK}; }}
body {{ margin: 0; }}
h1, h2, h3 {{ font-family: Georgia, "Times New Roman", serif; font-weight: normal; color: {GREEN}; }}
h2 {{ font-size: 21pt; line-height: 1.18; margin: 0 0 4mm; break-after: avoid; }}
h3 {{ font-size: 12.5pt; margin: 6.5mm 0 1.6mm; break-after: avoid; }}
h4 {{ font: bold 9.5pt Arial, sans-serif; color: {GREEN}; margin: 0 0 1mm; }}
p {{ margin: 0 0 2.9mm; }}
a {{ color: {GREEN}; }}
ul, ol {{ margin: 0 0 3mm; padding-left: 5mm; }} li {{ margin-bottom: 1.3mm; }}
code {{ font: 8.8pt Consolas, "Courier New", monospace; background: {PAPER}; padding: 0 1.2mm; }}
sup {{ font-size: 62%; line-height: 0; }}
h2 .no {{ color: {KHAKI}; display: inline-block; min-width: 9mm; }}
h2 .no.wide {{ min-width: 0; margin-right: 3mm; }}
section {{ break-before: page; }}
#s2 h3 {{ margin-top: 4mm; }}
/* cover */
.cover, .back {{ page: bleed; width: 210mm; height: 297mm; position: relative; overflow: hidden; break-after: page; }}
.cover {{ background: {GREEN}; color: #fff; }}
.cover .lockup {{ position: absolute; left: 25mm; top: 23mm; width: 34mm; }}
.cover .block {{ position: absolute; left: 25mm; right: 24mm; top: 52mm; }}
.cover h1 {{ color: #fff; font-size: 27pt; line-height: 1.16; margin: 0 0 4mm; }}
.cover .sub {{ font: 13.5pt/1.32 Georgia, serif; color: #d9d3b8; margin: 0 0 9mm; max-width: 150mm; }}
.cover .type {{ font-size: 12pt; margin: 0; color: {MINT}; font-weight: bold; letter-spacing: .02em; }}
.cover .date {{ font-size: 10.5pt; margin: 0.6mm 0 0; }}
.cover .authors {{ font-size: 9.6pt; line-height: 1.5; margin-top: 6mm; max-width: 150mm; color: #e9f3ef; }}
.cover .frame {{ position: absolute; left: 0; right: 0; bottom: 0; height: 129mm; background: url(brand/sfp-weave-pattern.jpg) center / cover; }}
.cover .frame img {{ position: absolute; left: 10mm; top: 2mm; width: 190mm; height: 123mm; object-fit: cover; object-position: 50% 30%; }}
.cover .credit {{ position: absolute; right: 13mm; bottom: 6.5mm; font-size: 6.5pt; color: #fff; text-shadow: 0 0 1.5mm rgba(0,0,0,.8); }}
/* front matter */
.front {{ font-size: 9pt; line-height: 1.5; }}
.front h3 {{ font: bold 9pt Arial, sans-serif; margin: 4.6mm 0 1mm; }}
.front .who {{ font-size: 10.5pt; }}
.cc {{ border-top: .3mm solid {KHAKI}; margin-top: 7mm; padding-top: 3mm; color: #444; }}
/* contents: the wide contour band sits on the right of this page (stamped by make_pdf.py) */
.contents {{ max-width: 104mm; page: toc; }}
.contents h2 {{ margin-bottom: 7mm; }}
.toc {{ list-style: none; padding: 0; margin: 0; font-size: 10.5pt; }}
.toc li {{ display: flex; align-items: baseline; gap: 3mm; padding: 2.4mm 0; border-bottom: .2mm solid #d9d6c6; margin: 0; }}
.toc .n {{ font: 10.5pt Georgia, serif; color: {KHAKI}; width: 9mm; }} .toc a {{ text-decoration: none; color: {INK}; flex: 1; }}
.toc .pg {{ color: {GREEN}; font-variant-numeric: tabular-nums; }}
/* key figures */
.glance {{ display: grid; grid-template-columns: repeat(4, 1fr); border-top: .5mm solid {GREEN}; border-bottom: .2mm solid #cfcab3;
          margin: 5mm 0 6mm; break-inside: avoid; }}
.glance div {{ padding: 3.2mm 3.5mm 3.2mm 0; }}
.glance div + div {{ border-left: .2mm solid #cfcab3; padding-left: 3.5mm; }}
.glance b {{ display: block; font: normal 21pt/1 Georgia, serif; color: {GREEN}; margin-bottom: 1.6mm; }}
.glance span {{ font-size: 8.2pt; line-height: 1.35; display: block; color: #444; }}
/* figures and tables */
figure {{ margin: 4mm 0 5mm; break-inside: avoid; }}
figure img {{ width: 100%; display: block; }}
figure.photo img {{ height: 42mm; object-fit: cover; object-position: 50% 32%; }}
.tcap {{ font: bold 8.8pt Arial, sans-serif; color: {GREEN}; margin: 5mm 0 1.6mm; break-after: avoid; }}
.tcap + table {{ margin-top: 0; }}
table.tight td {{ padding: 1.05mm 2.2mm; }}
table.pairs {{ font-size: 7.1pt; table-layout: fixed; }} table.pairs th:nth-child(odd) {{ width: 24%; }} table.pairs td {{ overflow-wrap: anywhere; }} table.pairs .var {{ font-family: Consolas, 'Courier New', monospace; }} table.pairs td:nth-child(even), table.pairs th:nth-child(even) {{ border-right: 2mm solid #fff; }}
table.cov {{ font-size: 8.2pt; }} table.cov td {{ padding: .8mm 2.2mm; }} table.cov .tot td {{ font-weight: bold; border-top: .4mm solid {GREEN}; background: #fff !important; }}
figure.chart {{ border-top: .5mm solid {GREEN}; padding-top: 3mm; }}
figure.chart svg {{ width: 88%; display: block; }}
figure.chart .ft {{ font: bold 10pt Arial; color: {GREEN}; margin-bottom: .6mm; }}
figure.chart .fs {{ font-size: 8.5pt; color: {GREY}; margin-bottom: 2.5mm; }}
figcaption {{ font-size: 7.8pt; color: {GREY}; margin-top: 1.6mm; }}
table {{ width: 100%; border-collapse: collapse; font-size: 8.8pt; margin: 3mm 0 5mm; break-inside: avoid; }}
th {{ background: {GREEN}; color: #fff; text-align: left; font-weight: bold; padding: 1.9mm 2.2mm; vertical-align: bottom; line-height: 1.25; }}
td {{ padding: 1.6mm 2.2mm; border-bottom: .2mm solid #dcdccf; vertical-align: top; }}
tbody tr:nth-child(even) td {{ background: {PAPER}; }}
.n {{ text-align: right; font-variant-numeric: tabular-nums; }}
.two {{ display: grid; grid-template-columns: 1fr 1fr; gap: 7mm; }}
.box {{ background: #f3f1e9; border-top: .6mm solid {GREEN}; border-bottom: .2mm solid {KHAKI}; padding: 3.2mm 4.5mm 3.4mm; margin: 4.5mm 0 5mm; break-inside: avoid; }}
.box .bt {{ font: bold 9pt Arial, sans-serif; color: {GREEN}; margin-bottom: 1.4mm; }}
.box p:last-child, .box ul:last-child {{ margin-bottom: 0; }}
table.list td:first-child {{ font-weight: bold; color: {GREEN}; white-space: nowrap; }}
table.list .k {{ font: 9pt Georgia, serif; color: {KHAKI}; font-weight: normal; display: inline-block; width: 5mm; }}
.cmd {{ background: {PAPER}; color: {INK}; border-left: .6mm solid {GREEN}; font: 8.8pt Consolas, "Courier New", monospace; padding: 2.4mm 4mm; margin: 3mm 0 4mm; }}
.annex {{ font-size: 7.4pt; break-inside: auto; }} .annex td {{ padding: .95mm 1.8mm; }} .annex tr {{ break-inside: avoid; }}
.annex thead {{ display: table-header-group; }}

.annex td:nth-child(3), .annex td:nth-child(4) {{ white-space: nowrap; }}
.annex .var {{ font-family: Consolas, "Courier New", monospace; white-space: nowrap; }}
.annex .grp td {{ background: #e6e4d6 !important; font-weight: bold; color: {GREEN}; break-after: avoid; }}
.tag {{ font-size: 6.6pt; padding: .3mm 1.5mm; border-radius: 1mm; white-space: nowrap; }}
.t1 {{ background: #e8ece9; }} .t2 {{ background: #d9d6c6; }} .t3 {{ background: #cfc9a8; color: {INK}; }} .t4 {{ background: {GREEN}; color: {MINT}; }} .t5 {{ background: #f0f0f0; color: {GREY}; }}
/* back page, after the program template */
.back {{ background: #fff; }}
.back .band {{ position: absolute; left: 0; top: 0; width: 13mm; height: 297mm; }}
.back .about {{ position: absolute; left: 25mm; right: 22mm; top: 196mm; display: grid; grid-template-columns: 34mm 1fr; gap: 9mm; }}
.back .about img {{ width: 34mm; }}
.back h3 {{ font: bold 11pt Arial, sans-serif; color: {GREEN}; margin: 0 0 2mm; line-height: 1.25; }}
.back .rule {{ width: 11mm; height: .8mm; background: {KHAKI}; margin-bottom: 3mm; }}
.back p {{ font-size: 8.6pt; line-height: 1.5; color: {INK}; margin-bottom: 4mm; }}
.back .links {{ display: flex; gap: 9mm; font-size: 8.2pt; color: {GREEN}; }}
.back .links b {{ color: {KHAKI}; font-weight: bold; margin-right: 1.5mm; }}
.back a {{ color: {GREEN}; text-decoration: none; }}
.back .cc {{ position: absolute; left: 68mm; top: 252mm; font-size: 7.3pt; color: {GREY}; border: 0; margin: 0; padding: 0; }}
.back svg.corner {{ position: absolute; right: 0; bottom: 0; width: 210mm; height: 46mm; }}
"""

# ------------------------------------------------------------ crosswalks ---
# The standard template of the LCAS-APT site, variable by variable.
T_ROWS = [r for r in rows("form/LCAS-APT_standard_template_crosswalk.csv") if r["module_number"]]
T_READ = [r for r in T_ROWS if r["read_by_pipeline"] == "yes"]
T_RAPID = [r for r in T_ROWS if r["in_rapid_form"] == "yes"]
T_ASKED = [r for r in T_ROWS if r["kind"] == "question"]
T_NAMES = {r["variable"] for r in T_ROWS}
FORM_ONLY = [d for d in dictionary if d["type"] != "note" and d["name"] not in T_NAMES]
FERT_Q = sum(1 for r in T_ASKED if r["module_number"] == "09")
# The variable names printed in the tables of the Protocol document.
XWALK = rows("form/LCAS-APT_protocol_v1_crosswalk.csv")
P_ROWS = [r for r in XWALK if r["protocol_module_number"].isdigit()]
P_COVERED = [r for r in P_ROWS if r["rapid_form_variable"]]
P_READ = [r for r in P_ROWS if r["read_by_pipeline"] == "yes"]
PROTO = {}
for r in P_COVERED:
    PROTO.setdefault(r["rapid_form_variable"], []).append(r["protocol_variable"])
NOT_READ = {
    "04": "Quadrant weights and moisture",
    "05": "Name and mobile (personal data), social group",
    "07": "Third crop, previous crop tillage, nursery, delays",
    "08": "Soil health card, manure in earlier years",
    "09": "Timing of each application, prices, sources",
    "10": "Growth stages irrigated, pump, energy, well depth",
    "11": "Product names and how they were applied",
    "12": "Herbicide names and timing, weed species",
    "13": "Threshing method",
    "14": "The whole module",
    "16": "The whole module",
    "17": "The whole module",
}


def coverage_table():
    body, modules = [], []
    for r in T_ROWS:
        if (r["module_number"], r["module"]) not in modules:
            modules.append((r["module_number"], r["module"]))
    for num, name in modules:
        rs = [r for r in T_ROWS if r["module_number"] == num]
        read = sum(1 for r in rs if r["read_by_pipeline"] == "yes")
        kept = sum(1 for r in rs if r["in_rapid_form"] == "yes")
        body.append(f'<tr><td>{num}. {e(name)}</td><td class="n">{len(rs)}</td><td class="n">{read}</td><td class="n">{kept}</td>'
                    f'<td>{e(NOT_READ.get(num, "Nothing" if read == len(rs) else ""))}</td></tr>')
    body.append(f'<tr class="tot"><td>All modules</td><td class="n">{len(T_ROWS)}</td><td class="n">{len(T_READ)}</td>'
                f'<td class="n">{len(T_RAPID)}</td><td></td></tr>')
    return ('<table class="tight cov"><thead><tr><th style="width:33%">Module of the standard template</th><th class="n" style="width:10%">Variables</th>'
            '<th class="n" style="width:7%">Read</th><th class="n" style="width:10%">In the rapid form</th><th>Main items not read</th>'
            f'</tr></thead><tbody>{"".join(body)}</tbody></table>')


PROTOCOL_V1 = ("Urfels, A., Assefa, B., Silva, J.V., Aubert, C., Samaddar, A., Ajay, A., Schmitter, P., Senthilkumar, K., Kumar, V., "
               "Ragasa, C., McDonald, A.J. and Vanlauwe, B. 2025. LCAS-APT Protocol: Landscape Crop Assessment Survey and Agronomy "
               "Prioritization Tool Version 1. New Delhi, India: International Rice Research Institute and CGIAR Sustainable Farming Program.")
PROTOCOL_V01 = ("Urfels, A., Assefa, B., Silva, J.V., Aubert, C., Samaddar, A., Ajay, A., Schmitter, P., Senthilkumar, K., Kumar, V., "
                "McDonald, A. and Vanlauwe, B. 2024. LCAS-APT Protocol (Landscape Crop Assessment Survey and Agronomy Prioritization "
                "Tool) Version 0.1. Los Baños, Philippines: International Rice Research Institute.")

HTML = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<title>{e(TITLE)}</title>
<meta name="author" content="{e('; '.join(n for n, _ in AUTHORS))}">
<meta name="keywords" content="agronomy; surveys; yield gaps; data collection; artificial intelligence; rice; farming systems">
<style>{CSS}</style></head><body>

<div class="cover">
  <img class="lockup" src="brand/cgiar-sustainable-farming-lockup.png" alt="CGIAR Sustainable Farming">
  <div class="block">
    <h1>{e(TITLE_MAIN)}</h1>
    <p class="sub">{e(TITLE_SUB)}</p>
    <p class="type">Technical report</p>
    <p class="date">{DATE}</p>
    <p class="authors">{authors_html()}</p>
  </div>
  <div class="frame"><img src="images/photo_maize_farmer.jpg" alt="A farmer and two children walking through a maize field"></div>
  <div class="credit">Photo: CIMMYT</div>
</div>

<section class="front" style="break-before:auto">
  <h3 style="margin-top:0">Authors</h3>
  <p class="who">{authors_html()}</p>
  <p><sup>1</sup> {AFFIL[1]}<br><sup>2</sup> {AFFIL[2]}</p>
  <h3>Suggested citation</h3>
  <p>{e(CITATION)}</p>
  <h3>Deliverable</h3>
  <p>This report documents a 2026 deliverable of the CGIAR Sustainable Farming Science Program: “Standardized data collection tool (LCAS-APT; Landscape Crop Assessment Survey-Agronomy Prioritization Tool) supported by rapid analytics pipeline for AI-ready insights through a repository of R scripts.” The repository is at <a href="{REPO_URL}">{REPO_URL}</a>.</p>
  <h3>Builds on</h3>
  <p>{e(PROTOCOL_V1)} <a href="https://hdl.handle.net/10568/179281">https://hdl.handle.net/10568/179281</a></p>
  <p>The LCAS-APT site, with the standard XLSForm template (version 9052301), the variable dictionary, public datasets and the R toolbox: <a href="https://systems-agronomy.github.io/lcas-apt/">https://systems-agronomy.github.io/lcas-apt/</a>, read in December 2026.</p>
  <h3>Acknowledgements</h3>
  <p>This work was carried out under the CGIAR Sustainable Farming Science Program. We would like to thank all funders who supported this research through their contributions to the CGIAR Trust Fund: <a href="https://www.cgiar.org/funders/">https://www.cgiar.org/funders/</a>.</p>
  <p>LCAS-APT was developed under the CGIAR Initiative on Excellence in Agronomy and continues under the Sustainable Farming Science Program, with IRRI, CIMMYT, IITA, CIP, IWMI, AfricaRice, IFPRI and university partners. It grew out of the Landscape Crop Assessment Survey of the Cereal Systems Initiative for South Asia (CSISA), which was supported by the Bill &amp; Melinda Gates Foundation and USAID. Forms and public data are from the LCAS-APT site and its repositories.</p>
  <h3>Disclaimer</h3>
  <p>This report has not been peer reviewed. The opinions expressed are those of the authors and do not necessarily reflect the views of CGIAR, CIMMYT, IRRI or the funders. The results in section 4 come from a demonstration on public survey data and are not recommendations.</p>
  <h3>Photos</h3>
  <p>Cover: CIMMYT. Figure 1: from the cover of the LCAS-APT Protocol Version 1.</p>
  <h3>Contact</h3>
  <p>Adama Ndour, CIMMYT, <a href="mailto:adama.ndour@cgiar.org">adama.ndour@cgiar.org</a></p>
  <p class="cc">© 2026 CIMMYT and IRRI. This publication is licensed for use under a Creative Commons Attribution 4.0 International Licence (CC BY 4.0). To view this licence, visit <a href="https://creativecommons.org/licenses/by/4.0">https://creativecommons.org/licenses/by/4.0</a>.</p>
</section>

<section class="contents">
  <h2>Contents</h2>
  <ol class="toc">
    {toc_html}
  </ol>
</section>

<section id="sum">
  <h2>Summary</h2>
  <p>LCAS-APT, the Landscape Crop Assessment Survey and Agronomy Prioritization Tool, is a short household survey about a farmer's largest plot, with tools that turn the answers into agronomy priorities. Its protocol reached Version 1 in December 2025 (Urfels et al.). The LCAS-APT site now holds the working standard: an XLSForm template of 18 modules, a variable dictionary, public datasets and an R toolbox that imports, cleans and describes survey data.</p>
  <p>For this deliverable, the standardized data collection tool is that standard template. We did not create a new standard survey. What we added is the analysis that follows data collection: an R pipeline that turns an export of the template into a ranked list of what limits yield with one command, a results file that AI models can read, and an AI skill that runs the pipeline and explains its results. All three are in one repository of R scripts.</p>
  <div class="glance">
    <div><b>1</b><span>command from a survey export to ranked priorities</span></div>
    <div><b>{len(T_READ)}</b><span>of the standard template's {len(T_ROWS)} variables read by the pipeline</span></div>
    <div><b>{N_ALL:,}</b><span>public rice plots used for the demonstration</span></div>
    <div><b>{MODEL['r_squared_oob'] * 100:.0f}%</b><span>of yield variation explained by the driver model, out of sample</span></div>
  </div>
  <p>The pipeline uses the variable names of the standard template, so an export can be analysed without renaming any column. It also reads the public LCAS datasets and any form that uses the variable names printed in the Protocol document. Tasks that the LCAS-APT R toolbox already does are left to the toolbox: downloading data from survey servers, adding climate and soil data, and combining surveys.</p>
  <p>No new survey could be run before the end of 2026, so the pipeline was tested in two ways. First, it was run on the public LCAS rice dataset for India ({N_ALL:,} plots), where the number of irrigations had by far the largest expected yield gain of all management factors. Second, public records were laid out as an export of the standard template, and the pipeline read them correctly. It has not yet been run on an export from a live survey.</p>
</section>

<section id="s1">
  <h2><span class="no">1</span>Where this work fits in LCAS-APT</h2>
  <figure class="photo"><img src="images/photo_rice_harvest.jpg" alt="Five women harvesting rice by hand"><figcaption>Figure 1. Harvesting rice by hand. Photo from the cover of the LCAS-APT Protocol Version 1.</figcaption></figure>
  <p>The Landscape Crop Assessment Survey began in South Asia under CSISA. Its site reports more than 50,000 records collected, of which 25,012 are public, for rice, wheat and lentil in India and Nepal. The LCAS-APT Protocol turns that experience into a standard for any crop and country. Version 0.1 was published in December 2024 and Version 1 in December 2025, under the Sustainable Farming Science Program. The survey is short by design: it interviews the main decision-maker about the largest plot only, against a benchmark of 30 minutes on average and 45 at most.</p>
  <p>The LCAS-APT site (<a href="https://systems-agronomy.github.io/lcas-apt/">systems-agronomy.github.io/lcas-apt</a>) holds the working version of the standard. Its XLSForm template has 18 modules and {len(T_ROWS)} variables, of which {len(T_ASKED)} are questions. Beside it are templates adapted for Nepal and Thailand, a variable dictionary, six public datasets and an R toolbox. The template uses the variable names of the public LCAS datasets, so new surveys can be pooled with old ones.</p>
  <p>For 2026, Version 1 of the protocol names stronger reporting, visualization and analytics pipelines among its next steps. This report works on that step. Table 1 sets what the site offers beside what is added here.</p>
  <p class="tcap">Table 1. What the LCAS-APT site offers and what this work adds</p>
  <table class="tight"><thead><tr><th style="width:19%">Part of LCAS-APT</th><th style="width:40%">On the LCAS-APT site</th><th>Added in this report</th></tr></thead><tbody>
  <tr><td>Survey</td><td>The standard XLSForm template, single-module forms, and templates for Nepal and Thailand</td><td>No new standard. An optional rapid form of {len(ASKED)} questions under the template's names (section 5)</td></tr>
  <tr><td>Import and cleaning</td><td>R functions to download from ODK or KoboToolbox, rename variables with a country dictionary, add climate and soil data, and anonymize</td><td>Checks of ranges, codes, dates, duplicates and consent, each logged with the number of records it touched</td></tr>
  <tr><td>Calculated variables</td><td>R functions for area in hectares, yield and nutrient rates</td><td>The same variables under the same names, with the NPK grade recorded for each plot</td></tr>
  <tr><td>Reporting and analytics</td><td>An R Markdown report with a map, summary statistics and a random forest plot of variable importance. A causal forest notebook on yield drivers</td><td>Yield gap by state and district, management factors ranked by expected yield gain in t/ha, and stresses with their yield difference</td></tr>
  <tr><td>AI-ready insights</td><td>None that we found</td><td>One results file written for AI models, and an AI skill that runs the pipeline and explains the results</td></tr>
  <tr><td>How it runs</td><td>Functions called in turn in an R session</td><td>One command from export to results</td></tr>
  </tbody></table>
</section>

<section id="s2">
  <h2><span class="no">2</span>The analytics pipeline</h2>
  <p>One command takes a KoboToolbox or ODK export of the standard template to a ranked list of what limits yield. The same command reads the public LCAS files and the rapid form of section 5. The command runs five steps in turn (Table 2).</p>
  <div class="cmd">Rscript run_pipeline.R --input export.csv --out outputs/my_run</div>
  <p class="tcap">Table 2. The five steps of the pipeline</p>
  <table class="tight list"><thead><tr><th style="width:21%">Step</th><th>What it does</th></tr></thead><tbody>{steps_html}</tbody></table>
  <h3>How priorities are ranked</h3>
  <p><b>Yield gap.</b> Attainable yield is the 90th percentile of farmer yields in the same state or district. The gap is attainable yield minus mean yield, so it measures distance to the best local farmers and not to a research-station potential.</p>
  <p><b>Management factors.</b> A random forest predicts plot yield from 16 management factors and 13 site, farmer and location factors. For each management factor, the pipeline predicts the average yield change if every plot moved to the best commonly observed level, with everything else as recorded. Factors are ranked by that expected gain.</p>
  <p><b>Stresses and farmers' view.</b> For drought, flood, lodging and high weed, insect or disease pressure, the pipeline reports the share of plots affected and the yield difference against other plots in the same district. The rapid form's two questions on farmers' own priorities are tabulated when present.</p>
  <div class="box"><p class="bt">Box 1. What makes the output AI-ready</p><p>Each run writes <code>insights.json</code>. It holds every result with its unit, the number of plots behind it, the data checks and the caveats that apply. A language model can then explain the results without doing arithmetic, and a person can trace each number in a brief back to the file. Nothing is changed silently: each check and the action taken is written to <code>qc_log.csv</code>.</p></div>
  <h3 style="break-before: page; margin-top: 0">What it reads</h3>
  <p>The pipeline works in the variable names of the standard template, so an export needs no renaming. It removes the group paths that KoboToolbox adds to column names, splits the plot GPS point into latitude and longitude, and builds the NPK grade from the three numbers the template records. Of the template's {len(T_ROWS)} variables it reads {len(T_READ)}. Farmer names and phone numbers are dropped at the first step.</p>
  <p>For fertilizer, the pipeline adds up eight products across planting and three top-dressings. Where a total stored in the file differs from that sum, the sum is used and the difference is logged. Crop-cut yield, when the survey pulled it in, is set beside the yield the farmer reported.</p>
  <p class="tcap">Table 3. Variables of the standard template read by the pipeline, by module</p>
  {coverage_table()}
  <p>Two other layouts are recognised from their column names: the public LCAS harmonized files, and forms that use the names printed in the Protocol document, such as <code>lp_area</code>. Of the protocol's {len(P_ROWS)} core variables, {len(P_READ)} are read that way. Calculated variables carry the names of the site's R toolbox (<code>surveyed_plot_ha</code>, <code>yield_lp_t_ha</code>, <code>n_rate</code>, <code>p_rate</code>, <code>k_rate</code>), so the cleaned file can go on to the toolbox's other functions.</p>
</section>

<section id="s3">
  <h2><span class="no">3</span>The AI skill</h2>
  <p>The skill is a set of written instructions that an AI assistant loads when someone opens the repository and asks about LCAS-APT data. It does three jobs (Table 4), and the R scripts do all the arithmetic.</p>
  <p class="tcap">Table 4. The three jobs of the AI skill</p>
  <table class="tight list"><thead><tr><th style="width:24%">Job</th><th>What the skill does</th></tr></thead><tbody>
    <tr><td><span class="k">A</span>Run the pipeline</td><td>Runs the five steps and reads the data-check log first. If more than 20% of records lose their yield, area or dates, it stops and reports that before anything else.</td></tr>
    <tr><td><span class="k">B</span>Write the brief</td><td>One page per crop: coverage, yield and gap, the top three to five priorities, stresses, what farmers say, and what the data cannot show.</td></tr>
    <tr><td><span class="k">C</span>Help with the survey</td><td>Points to the standard template for a full survey. For the rapid form, adds a crop or a country's administrative units without renaming variables, then rebuilds and validates it.</td></tr>
  </tbody></table>
  <h3>Rules the skill works under</h3>
  <ul>
    <li>Every number comes from <code>insights.json</code>, with its unit and the number of plots behind it. The assistant does not calculate.</li>
    <li>Results are described as associations. A survey cannot prove that a practice causes a yield change.</li>
    <li>Expected gains under 0.05 t/ha are reported as small and are not ranked.</li>
    <li>If the model explains less than 20% of yield variation, no ranking is given. The brief then reports yield levels, gaps and stresses only.</li>
    <li>Each top factor is checked against agronomy before it is recommended. Pesticide use, for example, often marks better-resourced farmers, and a best observed nitrogen rate above the regional recommendation is not advice to apply more.</li>
    <li>Results are not extended to districts, crops or seasons that are not in the data.</li>
  </ul>
  <div class="box"><p class="bt">Box 2. Example requests</p><ul><li>“Run LCAS-APT on this export and write the prioritization brief.”</li><li>“What limits rice yield most in the districts with the largest yield gap?”</li><li>“Which checks did this export fail, and how many records did each one touch?”</li></ul></div>
  <p>The skill is a plain text file in the repository. Any team can read it, change the rules and see exactly what the assistant has been told to do.</p>
</section>

<section id="s4">
  <h2><span class="no">4</span>Demonstration on public rice data</h2>
  <p>The data are the public LCAS rice dataset for India, {N_ALL:,} plots in eight states in 2017 and 2018, which the LCAS-APT site offers under the standard names. Three records failed the yield check, leaving {N_Y:,}. Mean yield was {YO['mean']:.2f} t/ha and the 90th percentile {YO['p90']:.2f} t/ha. The driver model explained {MODEL['r_squared_oob'] * 100:.0f}% of yield variation out of sample (error {MODEL['rmse_oob']:.2f} t/ha).</p>
  <figure class="chart"><div class="ft">Figure 2. Number of irrigations has the largest expected yield gain, {float(irr['expected_gain_t_ha']):.2f} t/ha</div><div class="fs">Average predicted change if all plots moved to the best commonly observed level. Pale bars are under 0.05 t/ha, too small to rank.</div>{svg_pri}<figcaption>Source: LCAS-APT pipeline run on the public LCAS India rice file, {N_Y:,} plots, 2017 and 2018.</figcaption></figure>
  <p class="tcap">Table 5. The five management factors with the largest expected yield gain</p>
  {driver_table()}
  <div class="box"><p class="bt">Box 3. Reading the ranking</p><p>Plots at the best observed level had {irr['best_level']} irrigations against a typical {irr['typical_level']}, and {float(irr['share_at_best_pct']):.0f}% of plots were already there. Nitrogen, potassium, phosphorus and seed rate follow with expected gains of {float(top[4]['expected_gain_t_ha']):.2f} to {float(top[1]['expected_gain_t_ha']):.2f} t/ha each. The best observed nitrogen rate of {float(nit['best_level']):.0f} kg N/ha, against a typical {float(nit['typical_level']):.0f}, is a pattern in the data and not a recommendation to apply more. The remaining factors fall under 0.05 t/ha and are not ranked. Location carried more weight in the model than any management factor: latitude, longitude and state were its three most important predictors.</p></div>
  <h3 style="break-before: page; margin-top: 0">Yield gap by state</h3>
  <p>The gap to the best local farmers is between {min(float(d['yield_gap']) for d in gaps):.1f} and {max(float(d['yield_gap']) for d in gaps):.1f} t/ha. It is smallest, as a share of attainable yield, in Punjab and Haryana, where mean yields are highest.</p>
  <figure class="chart"><div class="ft">Figure 3. Farmers in the eastern states reach about three quarters of the yield of their best neighbours</div><div class="fs">Mean and attainable rice yield by state, self-reported, t/ha.</div>{svg_gap}<figcaption>Source: as above. n is the number of plots. The gap is attainable minus mean yield, in t/ha and as a share of attainable yield.</figcaption></figure>
  <h3>Reported stresses</h3>
  <p>Drought was reported on {float(drought['share_affected_pct']):.0f}% of plots, and those plots yielded {abs(float(drought['yield_difference_t_ha'])):.2f} t/ha less than others in the same district. Flood was reported on {float(flood['share_affected_pct']):.0f}% of plots and lodging on {float(lodging['share_affected_pct']):.0f}%.</p>
  <figure class="chart"><div class="ft">Figure 4. Drought is the most common stress; lodging goes with the largest yield difference per affected plot</div><div class="fs">Share of plots affected. In brackets: yield difference against other plots in the same district.</div>{svg_stress}<figcaption>Source: as above.</figcaption></figure>
  <div class="box"><p class="bt">Box 4. Test of the three layouts</p><p>To test the route a new survey would take, 600 public Bihar records were laid out as an export of the standard template, under the Protocol document's names, and as a rapid-form export. The pipeline recognised each layout and returned identical plot areas, yields, nutrient rates and stress flags.</p></div>
</section>

<section id="s5">
  <h2><span class="no">5</span>An optional rapid form</h2>
  <p>The standard template holds {len(T_ASKED)} questions, {FERT_Q} of them on fertilizer. Skip logic hides many, but some uses still need less: a first look at a new area, or a short module added to another survey. For those cases we propose a rapid form drawn from the template. It sits beside the template as an option and does not replace it.</p>
  <p>The form asks at most {len(ASKED)} questions. {len(ALWAYS)} are asked of every farmer and {len(ASKED) - len(ALWAYS)} appear only when an earlier answer calls for them. From the question count we estimate about 15 minutes per interview, a figure that has not been timed in the field. The form is an XLSForm for KoboToolbox or ODK Central and passes ODK Validate. {len(T_RAPID)} of its variables are in the standard template under the same names and answer codes, so data from the two forms can be pooled without a dictionary.</p>
  <h3>Three choices that save most of the time</h3>
  <ul>
    <li><b>Fertilizer as season totals.</b> The template asks ten products at planting and at three top-dressings, with the days after sowing of each. The rapid form asks six products as one total each and the NPK grade as one question. Nitrogen, phosphorus and potassium rates can still be calculated. Timing cannot.</li>
    <li><b>No crop cut, costs or greenhouse gas questions.</b> The template's crop cut, household economics, cost of cultivation and greenhouse gas modules are left out. Yield is the production the farmer reports. Where a visit at harvest is possible, the crop cut module should be added back.</li>
    <li><b>Irrigation and weed control in outline.</b> The template records the pump, its energy source, well depth, and the name and timing of each herbicide. The rapid form keeps the source and number of irrigations, whether herbicide was used and the number of hand weedings.</li>
  </ul>
  <h3>Questions the template does not have</h3>
  <p>The form has {len(FORM_ONLY)} variables that are not in the standard template. Five record how severe drought, flood, insect and disease damage were and how dense the weeds. They are in the site's variable dictionary and in the public data, but the template asks only whether drought or flood occurred. One asks the NPK grade as a single choice, and the GPS point is named <code>gps</code>. Two are new. The farmer names the main factor that limited yield on the plot this season and the support that would help most for the next crop, so that farmers' own priorities can be set beside the statistical ranking.</p>
  <h3>Names in the Protocol document</h3>
  <p>The tables of the Protocol document print different names for some of the same variables, for example <code>gender</code> for <code>sex</code> and <code>lp_area</code> for <code>surveyed_plot</code>. The template, the public datasets, the rapid form and the pipeline all use the second set. The annex shows the two side by side, and a crosswalk file in the repository holds the full comparison.</p>
</section>

<section id="s6">
  <h2><span class="no">6</span>Limits and next steps</h2>
  <p class="tcap" style="margin-top:0">Table 6. Limits of this work</p>
  <table class="tight"><thead><tr><th style="width:34%">Limit</th><th>What it means and what would address it</th></tr></thead><tbody>
  <tr><td><b>No export from a live survey has been run</b></td><td>The template input was tested on public records laid out as a template export. A first live export will show whether the column names written by ODK Central or KoboToolbox need more handling.</td></tr>
  <tr><td><b>Part of the template is not analysed yet</b></td><td>Costs, prices, household economics, greenhouse gas questions and the timing of each fertilizer application are not read. The public data hold no crop cuts, so the comparison of crop-cut and reported yield has not run on real measurements.</td></tr>
  <tr><td><b>The ranking shows associations</b></td><td>Irrigation count also reflects water access and farm resources. The top priority in an area should be confirmed with on-farm trials, or with causal analysis such as the causal forest notebook on the LCAS-APT site.</td></tr>
  <tr><td><b>Only rice in India has been run</b></td><td>Yield limits for wheat and maize are in the pipeline but untested, and no data from outside India has been run.</td></tr>
  <tr><td><b>Some steps overlap with the site's R toolbox</b></td><td>Both calculate area, yield and nutrient rates. The pipeline uses the toolbox's variable names but its own code. Bringing the two into one set of functions needs agreement with the toolbox's maintainers.</td></tr>
  <tr><td><b>The rapid form and the skill are untested with users</b></td><td>The form has not been used with farmers, so interview time, wording and skip logic are unknown. The skill has been used by the authors only.</td></tr>
  </tbody></table>
  <div class="box"><p class="bt">Box 5. Three points noted in the standard template (version 9052301)</p><ul>
  <li>The calculation of <code>total_urea_applied</code> adds the third top-dressing of NPK, <code>td3_amt_npk</code>, where urea is meant. In the template-layout test file the stored total differed from the sum of urea applications on {UREA_DIFF} of 600 plots.</li>
  <li>The plot GPS point is named <code>longitude</code>, so exports carry the whole point under that name.</li>
  <li>The choice lists hold a severity scale that no question uses, while the variable dictionary lists <code>drought_severity</code>, <code>flood_severity</code>, <code>insect_severity</code> and <code>disease_severity</code>.</li>
  </ul></div>
  <h3>Next steps</h3>
  <ol>
    <li>Run the pipeline on a first live export of the standard template.</li>
    <li>Agree with the toolbox's maintainers how the pipeline joins the site's R toolbox, host the repository beside it, and link it with Carob as the protocol plans.</li>
    <li>Add input costs and the timing of fertilizer applications to the analysis.</li>
    <li>Run the public LCAS wheat data and the Nepal datasets.</li>
    <li>Have program agronomists use the skill on new survey data and record where its briefs need correction.</li>
    <li>Decide with the template's maintainers whether the rapid form is worth a pilot of 30 to 50 interviews.</li>
  </ol>
</section>

<section id="sa">
  <h2><span class="no wide">Annex</span>The pipeline's data dictionary</h2>
  <p>The pipeline checks every input against these variables. All but {len(FORM_ONLY)} are variables of the standard template. They are listed in the order the rapid form asks them, with its question text. [crop] and [plot] stand for the crop and plot named earlier in the interview. The last column gives the name printed in the tables of the Protocol document, where there is one. Origin: <span class="tag t1">LCAS</span> copied from an LCAS module form without change; <span class="tag t2">LCAS, edited</span> label, type or relevance changed; <span class="tag t3">LCAS dataset</span> in the LCAS variable dictionary and public data but not asked in the template; <span class="tag t4">New</span> added in this work.</p>
  <p class="tcap">Table A1. Variables the pipeline checks, in the order of the rapid form</p>
  {annex_table()}
  <h3>Files in the repository, <a href="{REPO_URL}">{REPO_URL.replace("https://", "")}</a></h3>
  <p class="tcap" style="margin-top:2mm">Table A2. Main files of the repository</p>
  <table class="tight" style="break-inside:auto"><thead><tr><th style="width:52%">File</th><th>Content</th></tr></thead><tbody>
  <tr><td><code>run_pipeline.R</code> and <code>R/</code></td><td>The five pipeline steps</td></tr>
  <tr><td><code>form/LCAS-APT_data_dictionary.csv</code></td><td>The {len(dictionary)} variables the pipeline works on, with label, codes, origin and plausibility limits</td></tr>
  <tr><td><code>form/LCAS-APT_standard_template_crosswalk.csv</code></td><td>The template's {len(T_ROWS)} variables by module, marked as read by the pipeline and as asked in the rapid form</td></tr>
  <tr><td><code>form/LCAS-APT_protocol_v1_crosswalk.csv</code></td><td>The variables of the Protocol document, matched to the template's names</td></tr>
  <tr><td><code>.claude/skills/lcas-apt/SKILL.md</code></td><td>The AI skill</td></tr>
  <tr><td><code>outputs/demo_india_rice_2017_18/</code></td><td>Tables, charts and <code>insights.json</code> of the demonstration run</td></tr>
  <tr><td><code>examples/</code></td><td>Test files in the standard-template, Protocol-name and rapid-form layouts, 600 public records each</td></tr>
  <tr><td><code>form/LCAS-APT_lean_form.xlsx</code></td><td>The rapid form, with the script that rebuilds it (<code>build_form.py</code>)</td></tr>
  </tbody></table>
</section>

<div class="back" style="break-before:page; break-after:auto">
  <img class="band" src="brand/sfp-contour-band-thin.png" alt="">
  <div class="about">
    <img src="brand/cgiar-sustainable-farming-lockup.png" alt="CGIAR Sustainable Farming">
    <div>
      <h3>About CGIAR Sustainable Farming<br>Science Program</h3>
      <div class="rule"></div>
      <p>The CGIAR Sustainable Farming Science Program integrates agronomic practices, plant health innovations and farming-system approaches to raise productivity and profitability on smallholder farms while using water and fertilizer more efficiently.</p>
      <div class="links"><span><b>Web</b><a href="https://sfp.cgiar.org">sfp.cgiar.org</a></span><span><b>Email</b><a href="mailto:sfp@cgiar.org">sfp@cgiar.org</a></span><span><b>X</b>@CgiarFarming</span></div>
    </div>
  </div>
  <svg class="corner" viewBox="0 0 210 46" preserveAspectRatio="none"><path d="M0 46 L0 26 C 40 30, 70 38, 96 46 Z" fill="{KHAKI}"/><path d="M168 46 C 182 40, 196 30, 210 18 L210 46 Z" fill="{GREEN}"/></svg>
  <p class="cc">© 2026 CIMMYT and IRRI. Licensed under CC BY 4.0.</p>
</div>
</body></html>
"""

with open(OUT, "w", encoding="utf-8", newline="\n") as fh:
    fh.write(HTML)
print("written", OUT, len(HTML), "characters")
