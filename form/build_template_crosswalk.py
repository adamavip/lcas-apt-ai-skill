"""Crosswalk between the LCAS-APT standard XLSForm template and this repository.

    python form/build_template_crosswalk.py <standard-template.xlsx>

The template is the one on the LCAS-APT site:
https://systems-agronomy.github.io/lcas-apt/downloads/forms/standard-template.xlsx
Writes form/LCAS-APT_standard_template_crosswalk.csv, one row per variable of
the template, with its module, whether the pipeline reads it and whether the
rapid form collects it. Needs openpyxl.
"""
import csv
import sys

import openpyxl

MODULES = {  # template group -> module number and name on the LCAS-APT site
    "survey": ("02", "Survey metadata"), "location": ("03", "Location"), "cropcut_details": ("04", "Cropcut"),
    "respondent": ("05", "Respondent"), "land_unit_ownership": ("06", "Land unit and ownership"),
    "site_characterstic_crop_establishment": ("07", "Site characteristics and crop establishment"),
    "fertility_management": ("08", "Fertility management"),
    "detailed_fertility_management": ("09", "Detailed fertility management"),
    "irrigation_management": ("10", "Irrigation"), "production_constraint": ("11", "Production constraints"),
    "weed_pest_control": ("12", "Weed and pest control"), "weed_identification": ("12", "Weed and pest control"),
    "harvest": ("13", "Harvest"), "household_economics_market_info": ("14", "Household economics and market"),
    "tracking_technology": ("15", "Technology adoption"), "cultivation_cost": ("16", "Cost of cultivation"),
    "tracking_ghg_emissions": ("17", "Greenhouse gas tracking"),
}
TOP_LEVEL = {"cropcut_done": ("04", "Cropcut"), "coc_consent": ("16", "Cost of cultivation"), "longitude": ("18", "Geolocation")}
PRODUCTS = ("urea", "dap", "npk", "npks", "mop", "ssp", "tsp", "znso4")
# read by R/01_import.R on top of the variables in the data dictionary
READ_EXTRA = ({f"amt_{p}_basal" for p in PRODUCTS} | {f"td{i}_amt_{p}" for p in PRODUCTS for i in (1, 2, 3)}
              | {"grade_N", "grade_P", "grade_K", "total_npks_applied", "total_tsp_applied", "longitude", "grainYield_tonPerHa"})
NOTES = {"longitude": "The plot GPS point. The rapid form calls it gps",
         "grade_N": "Rapid form asks the grade as one question, grade_npk", "grade_P": "See grade_N", "grade_K": "See grade_N",
         "total_urea_applied": "Template formula adds td3_amt_npk where td3_amt_urea is meant; the pipeline sums the applications itself",
         "grainYield_tonPerHa": "Crop-cut yield, compared with reported yield when present",
         "name": "Personal data: dropped at import", "mobile": "Personal data: dropped at import",
         "farmerName": "Personal data: dropped at import", "mobile_1": "Personal data: dropped at import",
         "fname": "Personal data: dropped at import"}

dictionary = {r["name"]: r for r in csv.DictReader(open("form/LCAS-APT_data_dictionary.csv", encoding="utf-8"))}
asked_in_rapid = {n for n, r in dictionary.items()}

rows = list(openpyxl.load_workbook(sys.argv[1], read_only=True, data_only=True)["survey"].iter_rows(values_only=True))
head = list(rows[0])
ti, ni, li = head.index("type"), head.index("name"), head.index("label")
stack, out = [], []
for r in rows[1:]:
    typ = str(r[ti] or "").strip()
    name = str(r[ni] or "").strip()
    if typ.startswith("begin"):
        stack.append(name)
        continue
    if typ.startswith("end") and typ != "end":
        if stack:
            stack.pop()
        continue
    if not typ or typ == "note":
        continue
    module = TOP_LEVEL.get(name) or next((MODULES[g] for g in reversed(stack) if g in MODULES), ("", ""))
    kind = "calculated" if typ == "calculate" else "automatic" if typ in ("start", "end", "today", "deviceid") else "question"
    if name == "UID":
        kind = "automatic"
    label = " ".join(str(r[li] or "").split())[:120]
    for p in PRODUCTS:
        if name in {f"amt_{p}_basal", f"td1_amt_{p}", f"td2_amt_{p}", f"td3_amt_{p}"} and name not in NOTES and p in ("urea", "dap", "npk", "mop", "ssp", "znso4"):
            NOTES[name] = f"Rapid form asks the season total, total_{p}_applied"
    out.append([module[0], module[1], name, typ.split()[0], kind,
                "yes" if name in dictionary or name in READ_EXTRA else "no",
                "yes" if name in asked_in_rapid else "no", NOTES.get(name, ""), label])

names = {o[2] for o in out}
if READ_EXTRA - names:
    raise SystemExit(f"not in the template: {sorted(READ_EXTRA - names)}")
with open("form/LCAS-APT_standard_template_crosswalk.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh)
    w.writerow(["module_number", "module", "variable", "type", "kind", "read_by_pipeline", "in_rapid_form", "note", "label"])
    w.writerows(out)
    for n, r in dictionary.items():
        if n not in names and r["type"] != "note":
            w.writerow(["", "(not in the standard template)", n, r["type"], "question", "yes", "yes", r["source"], ""])

print(f"{'module':48}{'variables':>10}{'questions':>10}{'read':>6}{'rapid':>6}")
for num in sorted({o[0] for o in out}):
    rs = [o for o in out if o[0] == num]
    print(f"{num} {rs[0][1]:45}{len(rs):>10}{sum(o[4] == 'question' for o in rs):>10}{sum(o[5] == 'yes' for o in rs):>6}{sum(o[6] == 'yes' for o in rs):>6}")
print(f"{'all':48}{len(out):>10}{sum(o[4] == 'question' for o in out):>10}{sum(o[5] == 'yes' for o in out):>6}{sum(o[6] == 'yes' for o in out):>6}")
print("rapid-form variables not in the template:", [n for n, r in dictionary.items() if n not in names and r["type"] != "note"])
