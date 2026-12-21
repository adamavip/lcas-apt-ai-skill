"""Build the one-page setup guide for the LCAS-APT skill.

    python skill/build_flyer.py

Run from the repository root. Writes skill/LCAS-APT_skill_setup.html, prints
it to skill/LCAS-APT_skill_setup.pdf with Chrome or Edge and saves a picture of
the page as skill/LCAS-APT_skill_setup.png. Needs the Python package pymupdf.

Colours, type and the lockup follow report/brand/README.md. The QR code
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
CHECKED = "21 December 2026"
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
body {{ width: 210mm; height: 296.6mm; overflow: hidden; font-family: Arial, Helvetica, sans-serif; font-size: 8.35pt;
        line-height: 1.38; color: {INK}; background: #fff; -webkit-print-color-adjust: exact; print-color-adjust: exact; position: relative; }}
h1, h2, h3 {{ font-family: Georgia, "Times New Roman", serif; font-weight: normal; margin: 0; }}
p {{ margin: 0; }}
code {{ font-family: Consolas, "Courier New", monospace; font-size: 0.94em; }}
b {{ color: {GREEN}; }}

.head {{ position: relative; height: 65mm; background: {GREEN}; color: #fff; overflow: hidden; }}
.head .art {{ position: absolute; right: 0; top: 0; width: 86mm; height: 65mm; object-fit: cover; object-position: 40% 38%;
              clip-path: polygon(14mm 0, 100% 0, 100% 100%, 0 100%); }}
.head .txt {{ position: absolute; left: 13mm; top: 7.5mm; width: 112mm; }}
.head .lockup {{ width: 33mm; display: block; }}
.kicker {{ margin-top: 5mm; font-size: 7pt; letter-spacing: 0.16em; text-transform: uppercase; color: {MINT}; font-weight: bold; }}
.head h1 {{ margin-top: 1.4mm; font-size: 23pt; line-height: 1.08; color: {MINT}; }}
.head .sub {{ margin-top: 2.4mm; font-size: 9pt; line-height: 1.4; color: #e8f1ed; max-width: 100mm; }}

.body {{ padding: 6mm 13mm 0 13mm; }}
.does {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 6mm; }}
.does div {{ border-top: 0.9mm solid {KHAKI}; padding-top: 2mm; }}
.does h3 {{ font-size: 11pt; color: {GREEN}; margin-bottom: 0.6mm; }}
.does .n {{ font-family: Georgia, serif; color: {KHAKI}; font-size: 11pt; margin-right: 1.4mm; }}

.label {{ font-size: 7.2pt; letter-spacing: 0.16em; text-transform: uppercase; color: {GREEN}; font-weight: bold;
          margin: 5.2mm 0 2.2mm 0; display: flex; align-items: center; gap: 3mm; }}
.label::after {{ content: ""; flex: 1; height: 0.25mm; background: #cfd6d1; }}

.step1 {{ display: flex; align-items: center; gap: 3.2mm; background: {GREEN}; color: #fff; padding: 2mm 4mm; border-radius: 1.6mm; }}
.step1 b {{ color: {MINT}; }}
.step1 code {{ color: {MINT}; }}
.num {{ flex: none; width: 5.4mm; height: 5.4mm; border-radius: 50%; background: {GREEN}; color: {MINT}; font-family: Georgia, serif;
        font-size: 9pt; display: flex; align-items: center; justify-content: center; line-height: 1; }}
.step1 .num {{ background: {MINT}; color: {GREEN}; }}

.apps {{ display: grid; grid-template-columns: 1fr 1fr; gap: 5mm; margin-top: 2.4mm; }}
.app {{ background: {PAPER}; border-radius: 1.6mm; padding: 2.8mm 4mm 3mm 4mm; }}
.app h2 {{ font-size: 14pt; color: {GREEN}; }}
.app .plans {{ font-size: 7.3pt; color: {GREY}; margin: 0.2mm 0 1.6mm 0; }}
.app ol {{ list-style: none; margin: 0; padding: 0; }}
.app li {{ display: flex; gap: 2.6mm; margin-top: 1.9mm; }}
.app li .num {{ margin-top: 0.2mm; }}
.app .alt {{ display: block; font-size: 7.2pt; color: {GREY}; margin-top: 0.5mm; line-height: 1.32; }}
.ui {{ font-weight: bold; color: {GREEN}; white-space: nowrap; }}

.agents {{ margin-top: 2.4mm; border: 0.25mm solid #cfd6d1; border-radius: 1.6mm; padding: 2mm 4mm; }}

.two {{ display: grid; grid-template-columns: 1.06fr 0.94fr; gap: 7mm; }}
.two h3 {{ font-size: 11pt; color: {GREEN}; margin-bottom: 1mm; }}
.cmd {{ background: {GREEN}; color: {MINT}; border-radius: 1.2mm; padding: 1.5mm 2.6mm; margin: 1.5mm 0; font-family: Consolas, "Courier New", monospace;
        font-size: 7.3pt; white-space: nowrap; }}
.asks {{ list-style: none; margin: 0; padding: 0; }}
.asks li {{ border-left: 0.9mm solid {MINT}; background: {PAPER}; padding: 1mm 2.6mm; margin-bottom: 1.2mm; font-style: italic; }}
.asks .tag {{ font-style: normal; font-size: 6.8pt; color: {GREY}; white-space: nowrap; }}

.care {{ margin-top: 4mm; display: grid; grid-template-columns: 1fr 1fr; gap: 7mm; font-size: 7.6pt; color: #333; }}
.care p {{ border-top: 0.25mm solid #cfd6d1; padding-top: 1.5mm; }}

.foot {{ position: absolute; left: 0; right: 0; bottom: 0; height: 29mm; background: {GREEN}; color: #fff; overflow: hidden; }}
.foot .art {{ position: absolute; left: 0; top: 50%; width: 104mm; transform: translateY(-50%); }}
.foot .fade {{ position: absolute; left: 74mm; top: 0; width: 31mm; height: 100%; background: linear-gradient(90deg, rgba(3,53,41,0), {GREEN} 82%); }}
.foot .qr {{ position: absolute; right: 13mm; top: 4mm; width: 21mm; height: 21mm; background: #fff; border-radius: 1mm; padding: 0.6mm; }}
.foot .qr svg {{ width: 100%; height: 100%; display: block; }}
.foot .txt {{ position: absolute; right: 38mm; top: 3.6mm; width: 66mm; text-align: right; font-size: 7pt; line-height: 1.38; color: #dbe7e2; }}
.foot .get {{ font-family: Georgia, serif; font-size: 11.5pt; color: {MINT}; line-height: 1.15; }}
.foot .url {{ font-size: 8.6pt; color: #fff; font-weight: bold; margin-bottom: 1mm; }}
.foot a {{ color: inherit; text-decoration: none; }}
"""

HTML_TEXT = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<title>LCAS-APT skill: how to set it up in Claude or ChatGPT</title>
<style>{CSS}</style></head><body>

<div class="head">
  <img class="art" src="../report/images/survey_interview_print.jpg" alt="A survey worker with a tablet talks with a farmer in a rice field">
  <div class="txt">
    <img class="lockup" src="../report/brand/cgiar-sustainable-farming-lockup.png" alt="CGIAR Sustainable Farming">
    <div class="kicker">AI skill &nbsp;·&nbsp; Setup guide</div>
    <h1>The LCAS-APT skill<br>in Claude or ChatGPT</h1>
    <p class="sub">Add one file to your AI assistant. It then checks a farm survey export, runs the LCAS-APT analytics pipeline and explains what limits yield in the area surveyed.</p>
  </div>
</div>

<div class="body">
  <div class="does">
    <div><h3><span class="n">1</span>Checks a survey export</h3><p>Compares the file with the LCAS-APT standard template and lists what is missing, before any analysis.</p></div>
    <div><h3><span class="n">2</span>Runs the pipeline</h3><p>One R command gives the yield gap, the management factors ranked by expected yield gain, and the stresses.</p></div>
    <div><h3><span class="n">3</span>Explains the results</h3><p>Writes a one-page brief per crop. Every number comes from the pipeline's results file, never from the assistant.</p></div>
  </div>

  <div class="label">Set it up</div>
  <div class="step1"><span class="num">1</span><p><b>Download</b> <code>lcas-apt-skill.zip</code> from <b><a href="https://{REPO}/tree/main/skill" style="color:inherit;text-decoration:none">{REPO}</a></b>, folder <code>skill</code>. Keep the file zipped.</p></div>

  <div class="apps">
    <div class="app">
      <h2>Claude</h2>
      <p class="plans">Any plan, including Free</p>
      <ol>
        <li><span class="num">2</span><p>Open <span class="ui">Settings &gt; Capabilities</span> and turn on <span class="ui">Code execution and file creation</span>.</p></li>
        <li><span class="num">3</span><p>Click <span class="ui">Plugins</span> in the sidebar, then <span class="ui">Add &gt; Upload plugin</span>, and choose the zip.
          <span class="alt">If the sidebar shows Customize: Customize &gt; Skills &gt; + &gt; Create skill &gt; Upload a skill.</span></p></li>
        <li><span class="num">4</span><p>Start a new chat and ask about your LCAS-APT data. Claude loads the skill when the question calls for it.</p></li>
      </ol>
    </div>
    <div class="app">
      <h2>ChatGPT</h2>
      <p class="plans">Business, Enterprise, Edu and Healthcare workspaces</p>
      <ol>
        <li><span class="num">2</span><p>If uploading is off, ask your workspace admin to turn on <span class="ui">Enable skill uploading</span>.</p></li>
        <li><span class="num">3</span><p>Click <span class="ui">Plugins</span> in the sidebar, open the <span class="ui">Skills</span> tab, then <span class="ui">Add &gt; Upload from your computer</span>.
          <span class="alt">Choose the zip. ChatGPT scans it before you can use it.</span></p></li>
        <li><span class="num">4</span><p>Start a new chat and ask about your LCAS-APT data.
          <span class="alt">No Skills tab on your plan? Unzip the file, attach SKILL.md to a chat and ask ChatGPT to follow it.</span></p></li>
      </ol>
    </div>
  </div>

  <p class="agents"><b>Claude Code or Codex on your own computer:</b> unzip the file and put the <code>lcas-apt</code> folder in <code>~/.claude/skills/</code> (Claude Code) or <code>~/.agents/skills/</code> (Codex). With R installed, the skill runs the pipeline for you.</p>

  <div class="label">Use it</div>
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
        <li>Show me the LCAS-APT demonstration run and write the brief for rice.</li>
        <li>Check this export against the LCAS-APT dictionary. What is missing?</li>
        <li>Here is my insights.json. What should we work on first in these districts?</li>
        <li>Run the pipeline on my_export.csv. <span class="tag">(needs R)</span></li>
      </ul>
    </div>
  </div>

  <div class="care">
    <p><b>Before you share survey data:</b> remove farmers' names and phone numbers from the export. The pipeline does not use them. Follow your organisation's data rules.</p>
    <p><b>Read the results with care:</b> the ranking shows associations in survey data. Confirm the top priority with on-farm trials before acting on it.</p>
  </div>
</div>

<div class="foot">
  <img class="art" src="../report/images/plots_to_priorities_print.jpg" alt="">
  <div class="fade"></div>
  <div class="txt">
    <div class="get">Get the skill</div>
    <div class="url"><a href="https://{REPO}/tree/main/skill">{REPO}</a></div>
    CGIAR Sustainable Farming Science Program<br>
    CIMMYT and IRRI &nbsp;·&nbsp; adama.ndour@cimmyt.org<br>
    Menu names as on the Claude and ChatGPT help pages, {CHECKED}
  </div>
  <div class="qr">{QR}</div>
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
