"""Build the one-page setup guide for the LCAS-APT skill.

    python skill/build_flyer.py

Run from the repository root. Writes skill/LCAS-APT_skill_setup.html, prints
it to skill/LCAS-APT_skill_setup.pdf with Chrome or Edge and saves a picture of
the page as skill/LCAS-APT_skill_setup.png. Needs the Python package pymupdf.

Colours, type and the lockup follow report/brand/README.md. The photos in
report/images are real: the rice harvest is the cover photo of the LCAS-APT
Protocol v1 (hdl.handle.net/10568/179281) and the maize farmer comes from the
CIMMYT slide template (2026). The QR code
(skill/qr_download.svg) points to the skill folder of the repository. To make
it again: segno.make(URL, error="m").save("skill/qr_download.svg", scale=1,
border=2, dark="#033529", light="#ffffff", xmldecl=False, omitsize=True).

The menu names in the steps were read from the Claude and ChatGPT help pages
on the date in CHECKED. Read those pages again before changing the date:
https://support.claude.com/en/articles/12512180-use-skills-in-claude
https://help.openai.com/en/articles/20001066-skills-in-chatgpt
"""
import os
import pathlib
import subprocess
import sys

import pymupdf

ROOT = pathlib.Path(__file__).resolve().parent.parent
HERE = ROOT / "skill"
HTML, PDF, PNG = (HERE / f"LCAS-APT_skill_setup.{x}" for x in ("html", "pdf", "png"))
REPO = "github.com/adamavip/lcas-apt-ai-skill"
CHECKED = "21 December 2026"  # date the menu names were read; not printed on the page
EMAIL = "adama.ndour@cgiar.org"
GREEN, MINT, KHAKI, INK, GREY, PAPER = "#033529", "#18F2BE", "#A8A07D", "#1c1c1c", "#5f5f5f", "#F6F7F3"
BROWSERS = [r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
            r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
            "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "/usr/bin/google-chrome", "/usr/bin/chromium"]

QR = (HERE / "qr_download.svg").read_text(encoding="utf-8")

CSS = f"""
@page {{ size: A4; margin: 0; }}
* {{ box-sizing: border-box; }}
html, body {{ margin: 0; padding: 0; }}
html {{ background: {GREEN}; }}
body {{ width: 210mm; height: 297mm; overflow: hidden; font-family: Arial, Helvetica, sans-serif; font-size: 8.35pt;
        line-height: 1.4; color: {INK}; background: #fff; -webkit-print-color-adjust: exact; print-color-adjust: exact; position: relative; }}
h1, h2, h3 {{ font-family: Georgia, "Times New Roman", serif; font-weight: normal; margin: 0; color: {GREEN}; }}
p {{ margin: 0; }}
code {{ font-family: Consolas, "Courier New", monospace; font-size: 0.94em; }}
b {{ color: {GREEN}; }}
a {{ color: inherit; text-decoration: none; }}

/* header: as the cover of the program's reports, the photo sits in a frame of the grain-weave pattern */
.head {{ position: relative; height: 70mm; background: {GREEN}; color: #fff; overflow: hidden; }}
.head .frame {{ position: absolute; right: 0; top: 0; width: 96mm; height: 100%; background: url(../report/brand/sfp-weave-pattern.jpg) center / cover; }}
.head .frame img {{ position: absolute; left: 5mm; top: 5mm; right: 0; width: 91mm; height: 60mm; object-fit: cover; object-position: 30% 10%; }}
.head .txt {{ position: absolute; left: 19mm; top: 8mm; width: 90mm; }}
.head .lockup {{ width: 33mm; display: block; }}
.head .type {{ margin-top: 5mm; font-size: 9.5pt; color: {MINT}; font-weight: bold; }}
.head h1 {{ margin-top: 1.2mm; font-size: 21.5pt; line-height: 1.1; color: #fff; }}
.head .sub {{ margin-top: 2.6mm; font-size: 8.8pt; line-height: 1.42; color: #d9d3b8; }}
.credit {{ position: absolute; right: 2.5mm; bottom: 7mm; font-size: 5.6pt; color: #fff; text-shadow: 0 0 1.5mm rgba(0,0,0,0.8); }}

/* body: contour band on the left edge, as on the inner pages of the program's reports */
.band {{ position: absolute; left: 0; top: 70mm; width: 9mm; height: 199mm; object-fit: cover; }}
.body {{ padding: 5mm 13mm 0 19mm; }}
.does {{ display: grid; grid-template-columns: repeat(3, 1fr); border-top: 0.5mm solid {GREEN}; border-bottom: 0.2mm solid #cfcab3; }}
.does > div {{ padding: 2mm 3.5mm 2.2mm 0; }}
.does > div + div {{ border-left: 0.2mm solid #cfcab3; padding-left: 3.5mm; }}
.does h3 {{ font-size: 10.5pt; margin-bottom: 0.8mm; }}

h2 {{ font-size: 12.5pt; margin: 3.8mm 0 1.6mm; }}
.k {{ font-family: Georgia, serif; color: {KHAKI}; font-size: 10pt; display: inline-block; width: 4.5mm; flex: none; }}
.step1 {{ display: flex; gap: 1mm; padding: 1.6mm 0; border-top: 0.2mm solid #cfcab3; border-bottom: 0.2mm solid #cfcab3; }}

.apps {{ display: grid; grid-template-columns: 1fr 1fr; gap: 6mm; margin-top: 2.4mm; }}
.app {{ background: #f3f1e9; border-top: 0.6mm solid {GREEN}; border-bottom: 0.2mm solid {KHAKI}; padding: 2.2mm 4mm 2.4mm 4mm; }}
.app h3 {{ font-size: 13pt; }}
.app .plans {{ font-size: 7.3pt; color: {GREY}; margin: 0.2mm 0 1.2mm 0; }}
.app ol {{ list-style: none; margin: 0; padding: 0; }}
.app li {{ display: flex; gap: 1mm; margin-top: 1.3mm; }}
.app .alt {{ display: block; font-size: 7.2pt; color: {GREY}; margin-top: 0.5mm; line-height: 1.32; }}
.ui {{ font-weight: bold; color: {GREEN}; white-space: nowrap; }}

.agents {{ margin-top: 2.4mm; padding: 1.6mm 0; border-top: 0.2mm solid #cfcab3; border-bottom: 0.2mm solid #cfcab3; }}

.two {{ display: grid; grid-template-columns: 1.06fr 0.94fr; gap: 7mm; }}
.two h3 {{ font-size: 10.5pt; margin-bottom: 1mm; }}
.cmd {{ background: {PAPER}; color: {INK}; border-left: 0.6mm solid {GREEN}; padding: 1.5mm 2.6mm; margin: 1.6mm 0; font-family: Consolas, "Courier New", monospace;
        font-size: 7.1pt; white-space: nowrap; }}
.asks {{ list-style: none; margin: 0; padding: 0; border-top: 0.2mm solid #cfcab3; }}
.asks li {{ display: flex; gap: 1mm; padding: 0.9mm 0; font-size: 8pt; border-bottom: 0.2mm solid #cfcab3; font-style: italic; }}
.asks .k {{ font-style: normal; }}
.asks .tag {{ font-style: normal; font-size: 6.8pt; color: {GREY}; white-space: nowrap; }}

.care {{ margin-top: 3.2mm; display: grid; grid-template-columns: 1fr 1fr; gap: 7mm; font-size: 7.6pt; color: #333; }}
.care p {{ border-top: 0.5mm solid {GREEN}; padding-top: 1.5mm; }}

.foot {{ position: absolute; left: 0; right: 0; bottom: 0; height: 28mm; background: {GREEN}; color: #fff; overflow: hidden; }}
.foot .photo {{ position: absolute; left: 0; top: 0; width: 78mm; height: 100%; object-fit: cover; object-position: 50% 24%; }}
.foot .logo {{ position: absolute; left: 86mm; top: 8.5mm; width: 9mm; }}
.foot .qr {{ position: absolute; right: 13mm; top: 3.5mm; width: 21mm; height: 21mm; background: #fff; padding: 0.6mm; }}
.foot .qr svg {{ width: 100%; height: 100%; display: block; }}
.foot .txt {{ position: absolute; right: 38mm; top: 3.4mm; width: 70mm; text-align: right; font-size: 7.2pt; line-height: 1.42; color: #dbe7e2; }}
.foot .get {{ font-family: Georgia, serif; font-size: 12pt; color: #fff; line-height: 1.15; }}
.foot .url {{ font-size: 8.6pt; color: {MINT}; font-weight: bold; margin-bottom: 1.2mm; }}
.foot .credit {{ left: 2.5mm; right: auto; bottom: 2mm; }}
"""

HTML_TEXT = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<title>LCAS-APT skill: how to set it up in Claude or ChatGPT</title>
<style>{CSS}</style></head><body>

<div class="head">
  <div class="frame"><img src="../report/images/photo_rice_harvest.jpg" alt="Five women harvesting rice by hand"></div>
  <div class="txt">
    <img class="lockup" src="../report/brand/cgiar-sustainable-farming-lockup.png" alt="CGIAR Sustainable Farming">
    <p class="type">AI skill - Setup guide</p>
    <h1>The LCAS-APT skill in Claude or ChatGPT</h1>
    <p class="sub">Add one file to your AI assistant. It then checks a farm survey export, runs the LCAS-APT analytics pipeline and explains what limits yield in the area surveyed.</p>
  </div>
  <div class="credit">Photo: cover of the LCAS-APT Protocol v1</div>
</div>
<img class="band" src="../report/brand/sfp-contour-band-thin.png" alt="">

<div class="body">
  <div class="does">
    <div><h3>Checks a survey export</h3><p>Compares the file with the LCAS-APT standard template and lists what is missing, before any analysis.</p></div>
    <div><h3>Runs the pipeline</h3><p>One R command gives the yield gap, the management factors ranked by expected yield gain, and the stresses.</p></div>
    <div><h3>Explains the results</h3><p>Writes a one-page brief per crop. Every number comes from the pipeline's results file, never from the assistant.</p></div>
  </div>

  <h2>Set it up</h2>
  <p class="step1"><span class="k">1</span><span><b>Download</b> <code>lcas-apt-skill.zip</code> from <b><a href="https://{REPO}/tree/main/skill">{REPO}</a></b>, folder <code>skill</code>. Keep the file zipped.</span></p>

  <div class="apps">
    <div class="app">
      <h3>Claude</h3>
      <p class="plans">Any plan, including Free</p>
      <ol>
        <li><span class="k">2</span><p>Open <span class="ui">Settings &gt; Capabilities</span> and turn on <span class="ui">Code execution and file creation</span>.</p></li>
        <li><span class="k">3</span><p>Click <span class="ui">Plugins</span> in the sidebar, then <span class="ui">Add &gt; Upload plugin</span>, and choose the zip.
          <span class="alt">If the sidebar shows Customize: Customize &gt; Skills &gt; + &gt; Create skill &gt; Upload a skill.</span></p></li>
        <li><span class="k">4</span><p>Start a new chat and ask about your LCAS-APT data. Claude loads the skill when the question calls for it.</p></li>
      </ol>
    </div>
    <div class="app">
      <h3>ChatGPT</h3>
      <p class="plans">Business, Enterprise, Edu and Healthcare workspaces</p>
      <ol>
        <li><span class="k">2</span><p>If uploading is off, ask your workspace admin to turn on <span class="ui">Enable skill uploading</span>.</p></li>
        <li><span class="k">3</span><p>Click <span class="ui">Plugins</span> in the sidebar, open the <span class="ui">Skills</span> tab, then <span class="ui">Add &gt; Upload from your computer</span>.
          <span class="alt">Choose the zip. ChatGPT scans it before you can use it.</span></p></li>
        <li><span class="k">4</span><p>Start a new chat and ask about your LCAS-APT data.
          <span class="alt">No Skills tab on your plan? Unzip the file, attach SKILL.md to a chat and ask ChatGPT to follow it.</span></p></li>
      </ol>
    </div>
  </div>

  <p class="agents"><b>Claude Code or Codex on your own computer:</b> unzip the file and put the <code>lcas-apt</code> folder in <code>~/.claude/skills/</code> (Claude Code) or <code>~/.agents/skills/</code> (Codex). With R installed, the skill runs the pipeline for you.</p>

  <h2>Use it</h2>
  <div class="two">
    <div>
      <h3>The numbers come from R</h3>
      <p>The yield gap and the ranking are computed by R scripts inside the zip. The chat apps usually have no R. There, unzip the file, run one command on a computer with R, and upload the <code>insights.json</code> it writes:</p>
      <p class="cmd">Rscript lcas-apt/run_pipeline.R --input my_export.csv --out my_run</p>
      <p>R packages needed: readr, readxl, dplyr, stringr, ranger, ggplot2, jsonlite. No R yet? Ask for the demonstration run on 15,212 rice plots, which is in the zip.</p>
    </div>
    <div>
      <h3>Things to ask</h3>
      <ul class="asks">
        <li><span class="k">a</span><span>Show me the LCAS-APT demonstration run and write the brief for rice.</span></li>
        <li><span class="k">b</span><span>Check this export against the LCAS-APT dictionary. What is missing?</span></li>
        <li><span class="k">c</span><span>Here is my insights.json. What should we work on first in these districts?</span></li>
        <li><span class="k">d</span><span>Run the pipeline on my_export.csv. <span class="tag">(needs R)</span></span></li>
      </ul>
    </div>
  </div>

  <div class="care">
    <p><b>Before you share survey data:</b> remove farmers' names and phone numbers from the export. The pipeline does not use them. Follow your organisation's data rules.</p>
    <p><b>Read the results with care:</b> the ranking shows associations in survey data. Confirm the top priority with on-farm trials before acting on it.</p>
  </div>
</div>

<div class="foot">
  <img class="photo" src="../report/images/photo_maize_farmer.jpg" alt="A farmer and two children walking through a maize field">
  <img class="logo" src="../report/brand/cgiar-logo-khaki.png" alt="CGIAR">
  <div class="txt">
    <div class="get">Get the skill</div>
    <div class="url"><a href="https://{REPO}/tree/main/skill">{REPO}</a></div>
    CGIAR Sustainable Farming Science Program<br>
    CIMMYT and IRRI<br>
    <a href="mailto:{EMAIL}">{EMAIL}</a>
  </div>
  <div class="qr">{QR}</div>
  <div class="credit">Photo: CIMMYT</div>
</div>

</body></html>
"""

HTML.write_text(HTML_TEXT, encoding="utf-8", newline="\n")

browser = next((b for b in BROWSERS if os.path.exists(b)), None)
if browser is None:
    sys.exit(f"Chrome or Edge not found. Open {HTML.name} and print it to PDF by hand (A4, no margins, background graphics on).")
work = PDF.with_suffix(".work.pdf")
subprocess.run([browser, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", f"--print-to-pdf={work}", HTML.as_uri()],
               check=True, stderr=subprocess.DEVNULL)
doc = pymupdf.open(work)
n = len(doc)
doc.set_metadata({"title": "LCAS-APT skill: how to set it up in Claude or ChatGPT",
                  "author": "Adama Ndour; Deo-Gratias Judrita Mawugnon Hougni; Anton Urfels; Vimbayi Grace Petrova Chimonyo",
                  "subject": "CGIAR Sustainable Farming Science Program"})
doc[0].get_pixmap(dpi=200).save(PNG)
tmp = PDF.with_suffix(".tmp.pdf")
doc.save(tmp, garbage=3, deflate=True)
doc.close()
work.unlink()
try:
    os.replace(tmp, PDF)
except PermissionError:
    sys.exit(f"{PDF.name} is open in another program. Close it there, then rename {tmp.name} to {PDF.name}.")
if n != 1:
    sys.exit(f"The guide runs to {n} pages. Shorten the text until it fits on one.")
print(f"{PDF.relative_to(ROOT).as_posix()}: 1 page, {PDF.stat().st_size / 1e3:.0f} kB; {PNG.name} {PNG.stat().st_size / 1e3:.0f} kB")
