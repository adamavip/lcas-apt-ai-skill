"""Pack the LCAS-APT skill as skill/lcas-apt-skill.zip.

    python skill/build_skill_zip.py

Run from the repository root. The zip holds one folder, lcas-apt/, with
SKILL.md at its root and the pipeline, dictionary, forms, one example file and
the demonstration run beside it, in the same layout as the repository. It
follows the Agent Skills format (agentskills.io), so the same file can be
added to Claude or ChatGPT, or unzipped into the skills folder of a coding
agent.
"""
import pathlib
import re
import sys
import zipfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
NAME = "lcas-apt"
OUT = ROOT / "skill" / f"{NAME}-skill.zip"
DEMO = "outputs/demo_india_rice_2017_18"

# (path in the repository, path inside the skill folder)
FILES = [(f".claude/skills/{NAME}/SKILL.md", "SKILL.md"), ("run_pipeline.R", "run_pipeline.R")]
FILES += [(f"R/{f.name}", f"R/{f.name}") for f in sorted((ROOT / "R").glob("*.R"))]
FILES += [(f"form/{f}", f"form/{f}") for f in (
    "LCAS-APT_data_dictionary.csv", "LCAS-APT_standard_template_crosswalk.csv", "LCAS-APT_protocol_v1_crosswalk.csv",
    "LCAS-APT_lean_form.xlsx", "build_form.py")]
FILES += [("examples/standard_template_sample.csv", "examples/standard_template_sample.csv")]
FILES += [(f"{DEMO}/{f}", f"{DEMO}/{f}") for f in ("insights.json", "summary.md", "qc_log.csv")]
FILES += [(f"{DEMO}/{d}/{f.name}", f"{DEMO}/{d}/{f.name}") for d in ("tables", "figures")
          for f in sorted((ROOT / DEMO / d).iterdir())]


def check_skill(text):
    """Stop if SKILL.md would be refused on upload."""
    m = re.match(r"---\n(.*?)\n---\n", text, re.S)
    if not m:
        sys.exit("SKILL.md must start with a YAML block between --- lines")
    front = dict(line.split(": ", 1) for line in m.group(1).splitlines() if ": " in line)
    name, desc = front.get("name", ""), front.get("description", "")
    if name != NAME or not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", name) or len(name) > 64:
        sys.exit(f"name must be '{NAME}': lowercase letters, digits and hyphens, at most 64 characters")
    if not desc or len(desc) > 1024 or "<" in desc or ">" in desc:
        sys.exit("description must have 1 to 1024 characters and no angle brackets")
    return len(desc)


missing = [src for src, _ in FILES if not (ROOT / src).is_file()]
if missing:
    sys.exit(f"Missing: {missing}")
n_desc = check_skill((ROOT / FILES[0][0]).read_text(encoding="utf-8"))

OUT.parent.mkdir(exist_ok=True)
with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    for src, dst in FILES:
        # Fixed date and plain permissions, so the same files always give the same zip
        info = zipfile.ZipInfo(f"{NAME}/{dst}", date_time=(2026, 12, 21, 0, 0, 0))
        info.compress_type = zipfile.ZIP_DEFLATED
        info.external_attr = 0o644 << 16
        z.writestr(info, (ROOT / src).read_bytes())

print(f"{OUT.relative_to(ROOT).as_posix()}: {len(FILES)} files, {OUT.stat().st_size / 1e3:.0f} kB, "
      f"description {n_desc} characters")
