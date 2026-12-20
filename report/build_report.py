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

TITLE = "LCAS-APT: a standardized lean data collection tool with a rapid analytics pipeline for AI-ready agronomy insights"
SHORT = "LCAS-APT"
DATE = "December 2026"
AUTHORS = [("Adama Ndour", 1), ("Deo-Gratias Judrita Mawugnon Hougni", 1), ("Anton Urfels", 2),
           ("Vimbayi Grace Petrova Chimonyo", 1)]
AFFIL = {1: "International Maize and Wheat Improvement Center (CIMMYT)", 2: "International Rice Research Institute (IRRI)"}
CITATION = ("Ndour, A., Hougni, D.-G.J.M., Urfels, A. and Chimonyo, V.G.P. 2026. LCAS-APT: a standardized lean data "
            "collection tool with a rapid analytics pipeline for AI-ready agronomy insights. CGIAR Sustainable Farming "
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
TOC = [("1", "s1", "Why a lean version of LCAS"), ("2", "s2", "The lean form"), ("3", "s3", "The analytics pipeline"),
       ("4", "s4", "The AI skill"), ("5", "s5", "Demonstration on public rice data"), ("6", "s6", "Limits and next steps"),
       ("A", "sa", "Annex: variables in the lean form")]
toc_html = "".join(f'<li><span class="n">{n}</span><a href="#{i}">{t}</a><span class="pg">{TOC_PAGES.get(i, "")}</span></li>' for n, i, t in TOC)

N_ALL, N_Y = crop["n"], crop["n_with_yield"]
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
nit = next(d for d in drivers if d["variable"] == "n_kg_ha")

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
            out.append(f'<tr class="grp"><td colspan="4">{e(last)}</td></tr>')
        lab = d["label"] or {"calculate": "Calculated in the form", "deviceid": "Device identifier", "start": "Interview start time",
                             "end": "Interview end time", "today": "Date of interview"}.get(d["type"], "")
        lab = lab.replace("${surveyed_plot}__${llu}", "[plot]").replace("[${surveyed_plot}__${llu}]", "[plot]")
        lab = re.sub(r"\$\{crop_name\}", "[crop]", lab)
        lab = re.sub(r"\$\{(\w+)\}", r"[\1]", lab).replace("[[plot]]", "[plot]").replace("[plot] plot", "[plot]")
        lab = re.sub(r"\s+", " ", lab).strip()
        lab = re.sub(r"\[\[plot\]\s*\]", "[plot]", lab).replace(" ?", "?").replace("( ", "(")
        if len(lab) > 118:
            lab = lab[:115].rsplit(" ", 1)[0] + "…"
        t, cls = tag[d["source"]]
        typ = d["type"].replace("select_one", "single choice").replace("select_multiple", "multiple choice").replace("geopoint", "GPS point")
        out.append(f'<tr><td class="var">{e(d["name"])}</td><td>{e(lab)}</td><td>{e(typ)}</td><td><span class="tag {cls}">{t}</span></td></tr>')
    return ('<table class="annex"><thead><tr><th>Variable</th><th>Question or content</th><th>Type</th><th>Origin</th></tr></thead>'
            f'<tbody>{"".join(out)}</tbody></table>')


def authors_html(sep=", "):
    return sep.join(f'{e(n)}<sup>{a}</sup>' for n, a in AUTHORS)


STEPS = [("1", "Import", "Reads csv or xlsx, strips group prefixes, splits the GPS point. The --legacy option maps older LCAS files onto the lean names."),
         ("2", "Clean", "Checks types, limits, codes, dates, coordinates, consent and duplicates. Logs every action."),
         ("3", "Derive", "Plot area, yield in t/ha, N, P2O5 and K2O rates, sowing date against the state median, stress flags."),
         ("4", "Prioritize", "Yield gap by area, ranked management factors, stress prevalence and yield difference."),
         ("5", "Report", "Tables, charts, a numbers-only summary and insights.json for the AI skill.")]
steps_html = "".join(f'<div class="step"><div class="num">{n}</div><h4>{t}</h4><p>{d}</p></div>' for n, t, d in STEPS)

CSS = f"""
@page {{ size: A4; margin: 24mm 19mm 21mm 19mm;
  @top-left {{ content: "CGIAR Sustainable Farming Science Program Report  |  {SHORT}"; font: 7.5pt Arial, sans-serif; color: {GREY}; padding-top: 9mm; vertical-align: top; }}
  @bottom-left {{ content: "{SHORT} technical report  |  {DATE}"; font: 7.5pt Arial, sans-serif; color: {GREY}; }}
  @bottom-right {{ content: "Page " counter(page) " of " counter(pages); font: 7.5pt Arial, sans-serif; color: {GREY}; }} }}
@page bleed {{ margin: 0; @top-left {{ content: none; }} @bottom-left {{ content: none; }} @bottom-right {{ content: none; }} }}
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
code {{ font: 8.8pt Consolas, "Courier New", monospace; background: {PAPER}; padding: 0 1.2mm; border-radius: 1mm; }}
sup {{ font-size: 62%; line-height: 0; }}
.kicker {{ font: bold 8pt Arial, sans-serif; letter-spacing: .14em; text-transform: uppercase; color: {GREEN}; display: flex; align-items: center; gap: 3mm; margin-bottom: 2.5mm; }}
.kicker::before {{ content: ""; width: 12mm; height: 1.6mm; background: {MINT}; }}
section {{ break-before: page; }}
#s2 h3 {{ margin-top: 3.6mm; }} #s2 .lead {{ font-size: 10.8pt; }}
.lead {{ font-size: 11.3pt; line-height: 1.5; color: #24332d; }}
/* cover */
.cover, .back {{ page: bleed; width: 210mm; height: 297mm; background: {GREEN}; color: #fff; position: relative; overflow: hidden; break-after: page; }}
.cover .lockup {{ position: absolute; left: 19mm; top: 15mm; width: 37mm; }}
.cover .block {{ position: absolute; left: 19mm; right: 22mm; top: 47mm; }}
.cover h1 {{ color: {MINT}; font-size: 28pt; line-height: 1.16; margin: 0 0 7mm; }}
.cover .type {{ font-size: 15pt; margin: 0 0 1mm; }}
.cover .authors {{ font-size: 10.2pt; line-height: 1.5; margin-top: 7mm; max-width: 150mm; color: #e9f3ef; }}
.cover .prog {{ position: absolute; left: 19mm; bottom: 131mm; font-size: 8pt; color: #fff; }}
.cover img.art {{ position: absolute; left: 0; bottom: 0; width: 210mm; height: 127mm; object-fit: cover; object-position: 50% 62%; }}
/* front matter */
.front {{ font-size: 9pt; line-height: 1.5; }}
.front h3 {{ font: bold 9pt Arial, sans-serif; margin: 5.5mm 0 1mm; }}
.front .who {{ font-size: 10.5pt; }}
.cc {{ border-top: .3mm solid {KHAKI}; margin-top: 7mm; padding-top: 3mm; color: #444; }}
/* contents */
.toc {{ list-style: none; padding: 0; margin: 2mm 0 0; }}
.toc li {{ display: flex; align-items: baseline; gap: 3mm; padding: 1.7mm 0; border-bottom: .2mm solid #dcdccf; margin: 0; }}
.toc .n {{ font: bold 8pt Arial; color: {GREEN}; width: 8mm; }} .toc a {{ text-decoration: none; color: {INK}; flex: 1; }}
.toc .pg {{ color: {GREY}; font-variant-numeric: tabular-nums; }}
/* tiles */
.tiles {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 3mm; margin: 5mm 0 6mm; break-inside: avoid; }}
.tile {{ background: {GREEN}; color: #fff; padding: 4mm 3.6mm 3.6mm; }}
.tile b {{ display: block; font: normal 22pt/1 Georgia, serif; color: {MINT}; margin-bottom: 1.8mm; }}
.tile span {{ font-size: 8.3pt; line-height: 1.35; display: block; }}
/* figures and tables */
figure {{ margin: 4mm 0 5mm; break-inside: avoid; }}
figure img {{ width: 100%; display: block; }}
figure.banner img {{ height: 38mm; object-fit: cover; }}
figure.tall img {{ height: 72mm; object-fit: cover; object-position: 50% 35%; }}
table.tight td {{ padding: 1.05mm 2.2mm; }}
figure.chart {{ border-top: .5mm solid {GREEN}; padding-top: 3mm; }}
figure.chart .ft {{ font: bold 10pt Arial; color: {GREEN}; margin-bottom: .6mm; }}
figure.chart .fs {{ font-size: 8.5pt; color: {GREY}; margin-bottom: 2.5mm; }}
figcaption {{ font-size: 7.8pt; color: {GREY}; margin-top: 1.6mm; }}
table {{ width: 100%; border-collapse: collapse; font-size: 8.8pt; margin: 3mm 0 5mm; break-inside: avoid; }}
th {{ background: {GREEN}; color: #fff; text-align: left; font-weight: bold; padding: 1.9mm 2.2mm; vertical-align: bottom; line-height: 1.25; }}
td {{ padding: 1.6mm 2.2mm; border-bottom: .2mm solid #dcdccf; vertical-align: top; }}
tbody tr:nth-child(even) td {{ background: {PAPER}; }}
.n {{ text-align: right; font-variant-numeric: tabular-nums; }}
.two {{ display: grid; grid-template-columns: 1fr 1fr; gap: 7mm; }}
.box {{ background: {PAPER}; border-left: 1.6mm solid {MINT}; padding: 3.5mm 4.5mm; margin: 4mm 0 5mm; break-inside: avoid; }}
.box p:last-child, .box ul:last-child {{ margin-bottom: 0; }}
.steps {{ display: grid; grid-template-columns: repeat(5, 1fr); gap: 2.2mm; margin: 4mm 0 5mm; break-inside: avoid; }}
.step {{ background: {PAPER}; padding: 3mm 2.8mm; border-top: 1.2mm solid {GREEN}; position: relative; }}
.step .num {{ font: 17pt/1 Georgia, serif; color: {KHAKI}; margin-bottom: 1.5mm; }}
.step p {{ font-size: 7.9pt; line-height: 1.38; margin: 0; }}
.cmd {{ background: {GREEN}; color: {MINT2}; font: 8.8pt Consolas, "Courier New", monospace; padding: 2.8mm 4mm; margin: 3mm 0 4mm; }}
.annex {{ font-size: 7.4pt; break-inside: auto; }} .annex td {{ padding: .95mm 1.8mm; }} .annex tr {{ break-inside: avoid; }}
.annex thead {{ display: table-header-group; }}

.annex td:nth-child(3), .annex td:nth-child(4) {{ white-space: nowrap; }}
.annex .var {{ font-family: Consolas, "Courier New", monospace; white-space: nowrap; }}
.annex .grp td {{ background: #e6e4d6 !important; font-weight: bold; color: {GREEN}; break-after: avoid; }}
.tag {{ font-size: 6.6pt; padding: .3mm 1.5mm; border-radius: 1mm; white-space: nowrap; }}
.t1 {{ background: #e8ece9; }} .t2 {{ background: #d9d6c6; }} .t3 {{ background: #cfc9a8; color: {INK}; }} .t4 {{ background: {GREEN}; color: {MINT}; }} .t5 {{ background: #f0f0f0; color: {GREY}; }}
/* back */
.back .inner {{ position: absolute; left: 19mm; right: 30mm; bottom: 26mm; }}
.back .lockup {{ width: 37mm; margin-bottom: 10mm; display: block; }}
.back p {{ font-size: 9.3pt; color: #e9f3ef; max-width: 135mm; }}
.back a {{ color: {MINT}; text-decoration: none; }}
.back img.art {{ position: absolute; left: 0; top: 0; width: 210mm; height: 118mm; object-fit: cover; }}
"""

HTML = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<title>{e(TITLE)}</title>
<meta name="author" content="{e('; '.join(n for n, _ in AUTHORS))}">
<meta name="keywords" content="agronomy; surveys; yield gaps; data collection; artificial intelligence; rice; farming systems">
<style>{CSS}</style></head><body>

<div class="cover">
  <img class="lockup" src="brand/cgiar-sustainable-farming-lockup.png" alt="CGIAR Sustainable Farming">
  <div class="block">
    <h1>{e(TITLE)}</h1>
    <p class="type">Technical report</p>
    <p>{DATE}</p>
    <p class="authors">{authors_html()}</p>
  </div>
  <div class="prog">Sustainable Farming Science Program</div>
  <img class="art" src="images/cover_landscape_print.jpg" alt="Illustration of a patchwork of small rice and wheat plots with two people at a field edge">
</div>

<section class="front" style="break-before:auto">
  <div class="kicker">About this report</div>
  <h3>Authors</h3>
  <p class="who">{authors_html()}</p>
  <p><sup>1</sup> {AFFIL[1]}<br><sup>2</sup> {AFFIL[2]}</p>
  <h3>Suggested citation</h3>
  <p>{e(CITATION)}</p>
  <h3>Acknowledgements</h3>
  <p>This work was carried out under the CGIAR Sustainable Farming Science Program. We would like to thank all funders who supported this research through their contributions to the CGIAR Trust Fund: <a href="https://www.cgiar.org/funders/">https://www.cgiar.org/funders/</a>.</p>
  <p>LCAS-APT builds on the Landscape Crop Assessment Survey (LCAS), developed under the Cereal Systems Initiative for South Asia (CSISA) by CIMMYT, IRRI, IFPRI, IWMI and Cornell University with support from the Bill &amp; Melinda Gates Foundation and USAID. The module forms, R scripts and public datasets used here come from the LCAS site, <a href="https://systems-agronomy.github.io/lcas/">systems-agronomy.github.io/lcas</a>.</p>
  <h3>Use of artificial intelligence</h3>
  <p>The cover and section illustrations were generated with Google Gemini (Nano Banana 3). They are illustrations and do not show real people or places. An AI assistant (Claude, Anthropic) helped write the code and draft this report. The authors are responsible for the content.</p>
  <h3>Disclaimer</h3>
  <p>This report has not been peer reviewed. The opinions expressed are those of the authors and do not necessarily reflect the views of CGIAR, CIMMYT, IRRI or the funders. The results in section 5 come from a demonstration on public survey data and are not recommendations.</p>
  <h3>Contact</h3>
  <p>Adama Ndour, CIMMYT, <a href="mailto:adama.ndour@cimmyt.org">adama.ndour@cimmyt.org</a></p>
  <p class="cc">© 2026 CIMMYT and IRRI. This publication is licensed for use under a Creative Commons Attribution 4.0 International Licence (CC BY 4.0). To view this licence, visit <a href="https://creativecommons.org/licenses/by/4.0">https://creativecommons.org/licenses/by/4.0</a>.</p>
</section>

<section>
  <div class="kicker">Summary</div>
  <h2>A 15-minute survey that ends in a ranked list of agronomy priorities</h2>
  <p class="lead">LCAS-APT (Landscape Crop Assessment Survey - Agronomy Prioritization Tool) is a lean farm survey form, an R pipeline that ranks what limits yield, and an AI skill that runs the pipeline and explains the results. It keeps the variable names of LCAS, so new data can be pooled with existing LCAS datasets.</p>
  <div class="tiles">
    <div class="tile"><b>{len(ASKED)}</b><span>questions at most, against 277 across the LCAS module forms</span></div>
    <div class="tile"><b>5</b><span>pipeline steps, run with one command</span></div>
    <div class="tile"><b>{N_ALL:,}</b><span>public rice plots used for the demonstration</span></div>
    <div class="tile"><b>{MODEL['r_squared_oob'] * 100:.0f}%</b><span>of yield variation explained by the driver model, out of sample</span></div>
  </div>
  <p>The form asks about one plot per farmer: location, the crop and its establishment, fertilizer, irrigation, stresses, weed control and harvest. Two new questions record what the farmer sees as the main constraint and the support that would help most. The pipeline checks the data against a dictionary, calculates yield and nutrient rates, estimates the yield gap by area and ranks management factors by the yield gain that goes with them.</p>
  <p>No new survey could be fielded before the end of 2026, so the pipeline was demonstrated on the public LCAS rice dataset for India. There, the number of irrigations stood well ahead of every other management factor. The form has passed technical validation but has not been used with farmers. A pilot is the next step.</p>
  <h3>Contents</h3>
  <ol class="toc">
    {toc_html}
  </ol>
</section>

<section id="s1">
  <div class="kicker">Section 1</div>
  <h2>Why a lean version of LCAS</h2>
  <figure class="tall"><img src="images/survey_interview_print.jpg" alt="Illustration of an enumerator with a tablet talking with a farmer at the edge of a rice field"><figcaption>Illustration generated with AI. It does not show real people.</figcaption></figure>
  <p class="lead">LCAS gives decision-makers plot-level evidence on how crops are grown and what they yield. Its full interview is designed to last up to 45 minutes, which limits how often and how widely it can be run.</p>
  <p>LCAS was pioneered in South Asia under CSISA. Its site reports more than 50,000 records collected by spring 2023, of which 25,012 are public, for rice and wheat in India, Nepal and Bangladesh. The survey has 18 modules, from site characteristics to cost of cultivation and greenhouse gas tracking, and a toolbox of R scripts for import, cleaning and reporting.</p>
  <p>The CGIAR Sustainable Farming Science Program asked for a standardized data collection tool supported by a rapid analytics pipeline that produces AI-ready insights through a repository of R scripts. Three gaps separated LCAS from that request.</p>
  <ul>
    <li><b>Length.</b> A program team that needs priorities for a new area within a season cannot always afford a 45-minute interview per household.</li>
    <li><b>Prioritization.</b> The LCAS toolbox cleans and describes data. It has no step that ranks what limits yield.</li>
    <li><b>AI readiness.</b> Results come as tables and reports written for analysts. A language model needs them in one file, with units, sample sizes and caveats attached.</li>
  </ul>
  <p>LCAS-APT closes these gaps without breaking from LCAS. Every question it keeps has the same name and the same answer codes, so a lean survey adds to the LCAS evidence base.</p>
</section>

<section id="s2">
  <div class="kicker">Section 2</div>
  <h2>The lean form</h2>
  <p class="lead">The form asks at most {len(ASKED)} questions. {len(ALWAYS)} are asked of every farmer and {len(ASKED) - len(ALWAYS)} appear only when an earlier answer calls for them.</p>
  <p>We estimate the interview at about 15 minutes from the question count. That figure has not been timed in the field. The form covers one plot per farmer, the largest plot of the surveyed crop, for rice, wheat or maize. It is an XLSForm for KoboToolbox or ODK Central and passes ODK Validate.</p>
  <p>A script builds the form by copying each question from its LCAS module file, so names, choice codes, skip logic and constraints match full LCAS. The annex lists every variable.</p>
  <div class="two">
    <div>
      <h3>What the form keeps</h3>
      <table class="tight"><thead><tr><th>LCAS module</th><th class="n">Variables</th></tr></thead><tbody>
      <tr><td>Survey metadata, consent and location</td><td class="n">12</td></tr>
      <tr><td>Respondent, crop, land unit and plot</td><td class="n">12</td></tr>
      <tr><td>Site and crop establishment</td><td class="n">13</td></tr>
      <tr><td>Fertility management</td><td class="n">10</td></tr>
      <tr><td>Irrigation</td><td class="n">5</td></tr>
      <tr><td>Production constraints</td><td class="n">12</td></tr>
      <tr><td>Weed control</td><td class="n">3</td></tr>
      <tr><td>Harvest</td><td class="n">11</td></tr>
      <tr><td>Technology adoption and geolocation</td><td class="n">2</td></tr>
      <tr><td>New LCAS-APT questions</td><td class="n">2</td></tr>
      </tbody></table>
    </div>
    <div>
      <h3>Where the variables come from</h3>
      <table><thead><tr><th>Origin</th><th class="n">Variables</th></tr></thead><tbody>
      <tr><td>LCAS module, unchanged</td><td class="n">{SRC['LCAS module (unchanged)']}</td></tr>
      <tr><td>LCAS module, edited</td><td class="n">{SRC['LCAS module (edited, see note)']}</td></tr>
      <tr><td>LCAS public dataset (stress ratings)</td><td class="n">{SRC['LCAS harmonized dataset variable (not in current module forms)']}</td></tr>
      <tr><td>Form metadata</td><td class="n">{SRC['Form metadata']}</td></tr>
      <tr><td>New for LCAS-APT</td><td class="n">{SRC['LCAS-APT extension (new)']}</td></tr>
      </tbody></table>
      <div class="box"><h4>Left out</h4><p>Crop cuts, detailed fertilizer timing, cost of cultivation, household economics, greenhouse gas tracking and weed species. Farmer name and mobile number are not collected.</p></div>
    </div>
  </div>
  <h3>Three choices that save most of the time</h3>
  <ul>
    <li><b>Fertilizer as season totals.</b> The form asks for six products (urea, DAP, NPK, MoP, SSP, zinc sulphate) as one total each. Full LCAS asks each product at basal and three top-dressings. The lean totals carry the names LCAS gives its calculated totals.</li>
    <li><b>One rating per stress.</b> Weed, insect and disease pressure are rated none, low, medium or high, using the codes of the public LCAS dataset.</li>
    <li><b>No economics.</b> Prices and costs take the longest to recall. Only the farm gate price at harvest is kept.</li>
  </ul>
  <p><b>Two new questions.</b> The farmer names the main factor that limited yield on the plot this season and the support that would help most for the next crop. Farmers' own priorities can then be set beside the statistical ranking.</p>
</section>

<section id="s3">
  <div class="kicker">Section 3</div>
  <h2>The analytics pipeline</h2>
  <figure class="banner"><img src="images/plots_to_priorities_print.jpg" alt="Illustration of farm plots turning into a grid of tiles and then a ranked bar list"><figcaption>From plots to priorities. Illustration generated with AI.</figcaption></figure>
  <p class="lead">One command takes a KoboToolbox or ODK export to a ranked list of priorities.</p>
  <div class="cmd">Rscript run_pipeline.R --input export.csv --out outputs/my_run</div>
  <div class="steps">{steps_html}</div>
  <h3>How priorities are ranked</h3>
  <p><b>Yield gap.</b> Attainable yield is the 90th percentile of farmer yields in the same state or district. The gap is attainable yield minus mean yield, so it measures distance to the best local farmers and not to a research-station potential.</p>
  <p><b>Management factors.</b> A random forest predicts plot yield from 16 management factors and 13 site, farmer and location factors. For each management factor, the pipeline predicts the average yield change if every plot moved to the best commonly observed level, with everything else as recorded. Factors are ranked by that expected gain.</p>
  <p><b>Stresses and farmers' view.</b> For drought, flood, lodging and high weed, insect or disease pressure, the pipeline reports the share of plots affected and the yield difference against other plots in the same district. The answers to the two new questions are tabulated when present.</p>
  <div class="box"><h4>What makes the output AI-ready</h4><p>Each run writes <code>insights.json</code>. It holds every result with its unit, the number of plots behind it, the data checks and the caveats that apply. A language model can then explain the results without doing arithmetic, and a person can trace each number in a brief back to the file. Nothing is changed silently: each check and the action taken is written to <code>qc_log.csv</code>.</p></div>
</section>

<section id="s4">
  <div class="kicker">Section 4</div>
  <h2>The AI skill</h2>
  <p class="lead">The skill is a set of written instructions that an AI assistant loads when someone opens the repository and asks about LCAS data. It does three jobs, and the R scripts do all the arithmetic.</p>
  <div class="steps" style="grid-template-columns: repeat(3, 1fr)">
    <div class="step"><div class="num">A</div><h4>Adapt the form</h4><p>Adds a crop or a country's administrative units without renaming variables, then rebuilds and validates the form. New questions are discouraged: each one costs interview time.</p></div>
    <div class="step"><div class="num">B</div><h4>Run the pipeline</h4><p>Runs the five steps and reads the data-check log first. If more than 20% of records lose their yield, area or dates, it stops and reports that before anything else.</p></div>
    <div class="step"><div class="num">C</div><h4>Write the brief</h4><p>One page per crop: coverage, yield and gap, the top three to five priorities, stresses, what farmers say, and what the data cannot show.</p></div>
  </div>
  <h3>Rules the skill works under</h3>
  <ul>
    <li>Every number comes from <code>insights.json</code>, with its unit and the number of plots behind it. The assistant does not calculate.</li>
    <li>Results are described as associations. A survey cannot prove that a practice causes a yield change.</li>
    <li>Expected gains under 0.05 t/ha are reported as small and are not ranked.</li>
    <li>If the model explains less than 20% of yield variation, no ranking is given. The brief then reports yield levels, gaps and stresses only.</li>
    <li>Each top factor is checked against agronomy before it is recommended. Pesticide use, for example, often marks better-resourced farmers, and a best observed nitrogen rate above the regional recommendation is not advice to apply more.</li>
    <li>Results are not extended to districts, crops or seasons that are not in the data.</li>
  </ul>
  <div class="box"><h4>Example requests</h4><ul><li>“Run LCAS-APT on this export and write the prioritization brief.”</li><li>“Add Nepal's provinces and districts to the lean form.”</li><li>“What limits rice yield most in the districts with the largest yield gap?”</li></ul></div>
  <p>The skill is a plain text file in the repository. Any team can read it, change the rules and see exactly what the assistant has been told to do.</p>
</section>

<section id="s5">
  <div class="kicker">Section 5</div>
  <h2>Demonstration on public rice data</h2>
  <p class="lead">Run on {N_ALL:,} rice plots from eight Indian states, the pipeline puts the number of irrigations well ahead of every other management factor.</p>
  <p>The data are the public LCAS rice file for India, 2017 and 2018, run with the <code>--legacy</code> option. Three records failed the yield check, leaving {N_Y:,}. Mean yield was {YO['mean']:.2f} t/ha and the 90th percentile {YO['p90']:.2f} t/ha. The driver model explained {MODEL['r_squared_oob'] * 100:.0f}% of yield variation out of sample (error {MODEL['rmse_oob']:.2f} t/ha).</p>
  <figure class="chart"><div class="ft">Number of irrigations has the largest expected yield gain, {float(irr['expected_gain_t_ha']):.2f} t/ha</div><div class="fs">Average predicted change if all plots moved to the best commonly observed level. Pale bars are under 0.05 t/ha, too small to rank.</div>{svg_pri}<figcaption>Source: LCAS-APT pipeline run on the public LCAS India rice file, {N_Y:,} plots, 2017 and 2018.</figcaption></figure>
  {driver_table()}
  <div class="box"><h4>Reading the ranking</h4><p>Plots at the best observed level had {irr['best_level']} irrigations against a typical {irr['typical_level']}, and {float(irr['share_at_best_pct']):.0f}% of plots were already there. Nitrogen, potassium, phosphorus and seed rate follow with expected gains of {float(top[4]['expected_gain_t_ha']):.2f} to {float(top[1]['expected_gain_t_ha']):.2f} t/ha each. The best observed nitrogen rate of {float(nit['best_level']):.0f} kg N/ha, against a typical {float(nit['typical_level']):.0f}, is a pattern in the data and not a recommendation to apply more. The remaining factors fall under 0.05 t/ha and are not ranked. Location carried more weight in the model than any management factor: latitude, longitude and state were its three most important predictors.</p></div>
  <h3 style="break-before: page; margin-top: 0">Yield gap by state</h3>
  <p>The gap to the best local farmers is between {min(float(d['yield_gap']) for d in gaps):.1f} and {max(float(d['yield_gap']) for d in gaps):.1f} t/ha. It is smallest, as a share of attainable yield, in Punjab and Haryana, where mean yields are highest.</p>
  <figure class="chart"><div class="ft">Farmers in the eastern states reach about three quarters of the yield of their best neighbours</div><div class="fs">Mean and attainable rice yield by state, self-reported, t/ha.</div>{svg_gap}<figcaption>Source: as above. n is the number of plots. The gap is attainable minus mean yield, in t/ha and as a share of attainable yield.</figcaption></figure>
  <h3>Reported stresses</h3>
  <p>Drought was reported on {float(drought['share_affected_pct']):.0f}% of plots, and those plots yielded {abs(float(drought['yield_difference_t_ha'])):.2f} t/ha less than others in the same district. Flood was reported on {float(flood['share_affected_pct']):.0f}% of plots and lodging on {float(lodging['share_affected_pct']):.0f}%.</p>
  <figure class="chart"><div class="ft">Drought is the most common stress; lodging goes with the largest yield difference per affected plot</div><div class="fs">Share of plots affected. In brackets: yield difference against other plots in the same district.</div>{svg_stress}<figcaption>Source: as above.</figcaption></figure>
  <div class="box"><h4>Test of the lean export path</h4><p>The public file predates the lean form. To test the route a real survey would take, 600 public Bihar records were laid out as KoboToolbox would export the lean form. That file went through all five steps without the <code>--legacy</code> option.</p></div>
</section>

<section id="s6">
  <div class="kicker">Section 6</div>
  <h2>Limits and next steps</h2>
  <p class="lead">The form has not been used with farmers. Interview time, question wording and skip logic are untested, and a pilot of 30 to 50 interviews would settle all three.</p>
  <table><thead><tr><th style="width:34%">Limit</th><th>What it means and what would address it</th></tr></thead><tbody>
  <tr><td><b>Yields are self-reported</b></td><td>They refer to the farmer's largest plot and are not measured. Crop cuts on a subsample, using the LCAS crop-cut module, would show how far they can be trusted.</td></tr>
  <tr><td><b>The ranking shows associations</b></td><td>Irrigation count also reflects water access and farm resources. The top priority in an area should be confirmed with on-farm trials before it guides investment.</td></tr>
  <tr><td><b>The two new questions have no data yet</b></td><td>The pipeline tabulates them when present. The demonstration file predates them.</td></tr>
  <tr><td><b>Administrative lists cover nine Indian states</b></td><td>Other countries need their own lists. The skill explains how to add them.</td></tr>
  <tr><td><b>Only rice has been run</b></td><td>Wheat and maize are in the form and the pipeline but have not been tested on data.</td></tr>
  <tr><td><b>The skill has not been evaluated with users</b></td><td>It has been written and used by the authors only.</td></tr>
  </tbody></table>
  <h3>Next steps</h3>
  <ol>
    <li>Pilot the form with 30 to 50 farmers, time the interview and revise the wording.</li>
    <li>Add administrative lists and varieties for the first countries outside India.</li>
    <li>Run the pipeline on the public LCAS wheat data and compare with published LCAS analyses.</li>
    <li>Publish the repository under an open licence and link it from the LCAS site.</li>
    <li>Have program agronomists use the skill on pilot data and record where its briefs need correction.</li>
  </ol>
  <h3>What is in the package</h3>
  <table class="tight" style="break-inside:auto"><thead><tr><th style="width:44%">File</th><th>Content</th></tr></thead><tbody>
  <tr><td><code>form/LCAS-APT_lean_form.xlsx</code>, <code>build_form.py</code></td><td>The XLSForm and the script that rebuilds it from the LCAS modules</td></tr>
  <tr><td><code>form/LCAS-APT_data_dictionary.csv</code></td><td>{len(dictionary)} variables with label, codes, origin and plausibility limits</td></tr>
  <tr><td><code>run_pipeline.R</code> and <code>R/</code></td><td>The five pipeline steps</td></tr>
  <tr><td><code>.claude/skills/lcas-apt/SKILL.md</code></td><td>The AI skill</td></tr>
  <tr><td><code>outputs/demo_india_rice_2017_18/</code></td><td>Tables, charts and <code>insights.json</code> of the demonstration run</td></tr>
  </tbody></table>
  <p>The package is available from the corresponding author.</p>
</section>

<section id="sa">
  <div class="kicker">Annex</div>
  <h2>Variables in the lean form</h2>
  <p>Variables are listed in form order. [crop] and [plot] stand for the crop and plot named earlier in the interview. Origin: <span class="tag t1">LCAS</span> copied without change; <span class="tag t2">LCAS, edited</span> label, type or relevance changed; <span class="tag t3">LCAS dataset</span> in the public harmonized data but not in the current module forms; <span class="tag t4">New</span> added for LCAS-APT.</p>
  {annex_table()}
</section>

<div class="back" style="break-before:page; break-after:auto">
  <img class="art" src="images/plots_to_priorities_print.jpg" alt="">
  <div class="inner">
    <img class="lockup" src="brand/cgiar-sustainable-farming-lockup.png" alt="CGIAR Sustainable Farming">
    <p>The CGIAR Sustainable Farming Science Program integrates agronomic practices, plant health innovations and farming-system approaches to raise productivity and profitability on smallholder farms while using water and fertilizer more efficiently.</p>
    <p><a href="https://www.cgiar.org">www.cgiar.org</a></p>
    <p style="font-size:8pt; margin-top:8mm; color:#b9cdc5">© 2026 CIMMYT and IRRI. Licensed under CC BY 4.0. Illustrations generated with AI.</p>
  </div>
</div>
</body></html>
"""

with open(OUT, "w", encoding="utf-8", newline="\n") as fh:
    fh.write(HTML)
print("written", OUT, len(HTML), "characters")
