"""Build the lean LCAS-APT XLSForm and its data dictionary from the LCAS module forms.

Usage:
    python form/build_form.py <path to LCAS "Modules" folder> <output folder>

Every question that exists in LCAS is copied from its module file (type, name,
label, relevance, constraint, choice list), so variable names and choice codes
stay identical to full LCAS. The only edits are listed in SPEC below and are
recorded in the "source" column of the data dictionary.

Requires: openpyxl
"""
import csv
import os
import re
import sys
from collections import OrderedDict

import openpyxl

SURVEY_COLS = ["type", "name", "label", "hint", "required", "relevant", "constraint",
               "constraint_message", "calculation", "choice_filter", "appearance", "default"]

# source labels used in the dictionary
CORE = "LCAS module (unchanged)"
MOD = "LCAS module (edited, see note)"
HARM = "LCAS harmonized dataset variable (not in current module forms)"
APT = "LCAS-APT extension (new)"
META = "Form metadata"

PLOT = "the largest ${crop_name} plot"


def copy(module, name, **over):
    return {"_op": "copy", "_module": module, "name": name, **over}


def new(module_label, source, **row):
    return {"_op": "new", "_module_label": module_label, "_source": source, **row}


def group(name, label):
    return {"_op": "group", "name": name, "label": label}


END = {"_op": "end"}

# (qc_min, qc_max) plausibility limits used by the R cleaning step
QC = {
    "local_to_acre": (0.01, 2000), "total_cultivated_land": (0, 100000), "total_crop_cult_area": (0, 100000),
    "surveyed_plot": (0, 100000), "seed_amount": (0, 2000), "fym_applied_qty": (0, 5000),
    "total_urea_applied": (0, 2000), "total_dap_applied": (0, 2000), "total_npk_applied": (0, 2000),
    "total_mop_applied": (0, 2000), "total_ssp_applied": (0, 2000), "total_znso4_applied": (0, 500),
    "total_production_lp": (0, 5000), "avg_farm_gate_price": (0, 100000),
}

FERT_HINT = "Whole season, all applications together. Enter 0 if not applied."

SPEC = [
    # ---- 02 survey metadata -------------------------------------------------
    group("survey", "Survey"),
    copy("df_survey", "deviceid"),
    copy("df_survey", "start_time"),
    copy("df_survey", "end_time"),
    copy("df_survey", "collection_date"),
    copy("df_survey", "UID", type="calculate", label="",
         _note="Was a text question with a calculation; made a hidden calculate so the enumerator is not asked."),
    new("02 Survey metadata", MOD, type="note", name="consentDisclaimer",
        label="Thank you for the opportunity to speak with you. This short interview (about 15 minutes) is about "
              "how you grew your crop this season on your largest plot. Your answers are used, without your name, "
              "to identify which agronomic practices deserve priority support in your area. Participation is "
              "voluntary and you can stop at any time.",
        _note="Consent text shortened for the lean form."),
    copy("df_survey", "consent"),
    END,
    # ---- 03 location --------------------------------------------------------
    group("location", "Location"),
    copy("df_location", "country", relevant="${consent} = 'yes'"),
    copy("df_location", "ADM1"),
    copy("df_location", "ADM2"),
    copy("df_location", "ADM3"),
    copy("df_location", "ADM4"),
    END,
    # ---- 05 respondent ------------------------------------------------------
    group("respondent", "Respondent and crop"),
    copy("df_respondent", "sex", label="Gender of the farmer",
         _note="Label no longer refers to ${name}: farmer name and mobile are not collected."),
    copy("df_respondent", "edu", label="Education level of the farmer",
         _note="Label no longer refers to ${name}."),
    copy("df_respondent", "crop_name"),
    copy("df_respondent", "survey_season"),
    new("05 Respondent", MOD, type="integer", name="harvest_year",
        label="Year in which ${crop_name} was harvested", required="yes",
        constraint=". >= 2015 and . <= number(format-date(today(), '%Y'))",
        constraint_message="Enter a harvest year between 2015 and this year.",
        _note="Was a select_one limited to 2018-2022; made an integer so the form does not expire."),
    END,
    # ---- 06 land unit -------------------------------------------------------
    group("land_unit_ownership", "Land unit and plot"),
    copy("df_landunit", "llu", label="Local land unit used by the farmer for the largest plot",
         _note="Label no longer refers to ${name}."),
    copy("df_landunit", "local_to_acre"),
    copy("df_landunit", "total_cultivated_land"),
    copy("df_landunit", "total_crop_cult_area"),
    copy("df_landunit", "surveyed_plot"),
    copy("df_landunit", "cropLarestAreaAcre"),
    copy("df_landunit", "ownership"),
    END,
    # ---- 07 site and crop establishment ------------------------------------
    group("site_characterstic_crop_establishment", "Site and crop establishment"),
    copy("df_site_char", "soil_texture"),
    copy("df_site_char", "drainage_class"),
    copy("df_site_char", "soil_perception", label="Farmer's perception of soil quality on the plot of ${surveyed_plot}__${llu}",
         _note="Label re-typed to remove a corrupted apostrophe."),
    copy("df_site_char", "previous_crop"),
    copy("df_site_char", "variety_name"),
    copy("df_site_char", "variety_name_other"),
    copy("df_site_char", "variety_type"),
    copy("df_site_char", "ce_method"),
    copy("df_site_char", "land_prep_method"),
    copy("df_site_char", "planting_date_dsr",
         label="Date of sowing or transplanting of ${crop_name} in ${surveyed_plot}__${llu} plot",
         _note="Label no longer quotes the previous-crop harvest date, which the lean form does not collect."),
    copy("df_site_char", "seeding_sowing_trans_date"),
    copy("df_site_char", "seed_amount"),
    copy("df_site_char", "seed_source"),
    END,
    # ---- 08 / 09 fertility --------------------------------------------------
    group("fertility_management", "Fertility management in the largest ${surveyed_plot}__${llu} for ${crop_name}"),
    copy("df_fert_mgmt", "fym_applied"),
    copy("df_fert_mgmt", "fym_applied_qty"),
    copy("df_fert_mgmt", "apply_minfert"),
    *[
        new("09 Detailed fertility", MOD, type="decimal", name="total_%s_applied" % code,
            label="Total %s applied to %s, in kg" % (lab, PLOT), hint=FERT_HINT, required="yes",
            relevant="${apply_minfert} = 'yes'", constraint=". >= 0",
            _note="In full LCAS this is calculated from basal and three top-dressings; "
                  "the lean form asks the season total directly under the same name.")
        for code, lab in [("urea", "Urea"), ("dap", "DAP"), ("npk", "NPK complex fertilizer"),
                          ("mop", "MoP (potash)"), ("ssp", "SSP"), ("znso4", "Zinc sulphate")]
    ],
    new("09 Detailed fertility", MOD, type="select_one grade_npk", name="grade_npk",
        label="Grade of the NPK complex fertilizer (N_P2O5_K2O)", required="yes",
        relevant="${apply_minfert} = 'yes' and ${total_npk_applied} > 0",
        _note="Full LCAS builds the grade from three questions; the lean form offers the common grades in one list."),
    END,
    # ---- 10 irrigation ------------------------------------------------------
    group("irrigation_management", "Irrigation in ${surveyed_plot}__${llu} for ${crop_name}"),
    copy("df_irri_mgmt", "access_to_irrgation"),
    copy("df_irri_mgmt", "irrigation_done"),
    copy("df_irri_mgmt", "source_of_irrigation"),
    copy("df_irri_mgmt", "irrigation_times", relevant="${irrigation_done} = 'yes'",
         _note="Relevance simplified: asked whenever the plot was irrigated."),
    copy("df_irri_mgmt", "constraint_factor"),
    END,
    # ---- 11 production constraints -----------------------------------------
    group("production_constraint", "Production constraints in ${surveyed_plot}__${llu} for ${crop_name}"),
    copy("df_prod_constraint", "face_drought"),
    copy("df_prod_constraint", "drought_growth_stage"),
    new("11 Production constraints", HARM, type="select_one severity", name="drought_severity",
        label="How severe was the drought stress?", required="yes", relevant="${face_drought} = 'yes'"),
    copy("df_prod_constraint", "flood_stress"),
    copy("df_prod_constraint", "flood_growth_stage"),
    new("11 Production constraints", HARM, type="select_one severity", name="flood_severity",
        label="How severe was the flood stress?", required="yes", relevant="${flood_stress} = 'yes'"),
    new("11 Production constraints", HARM, type="select_one severity0", name="weed_density",
        label="Weed pressure in %s this season" % PLOT, required="yes"),
    new("11 Production constraints", HARM, type="select_one severity0", name="insect_severity",
        label="Insect damage in %s this season" % PLOT, required="yes"),
    new("11 Production constraints", HARM, type="select_one severity0", name="disease_severity",
        label="Disease damage in %s this season" % PLOT, required="yes"),
    copy("df_prod_constraint", "insecticide_applied"),
    copy("df_prod_constraint", "pesticide_applied"),
    copy("df_prod_constraint", "lodging_perc"),
    END,
    # ---- 12 weed control ----------------------------------------------------
    group("weed_pest_control", "Weed control for ${crop_name}"),
    copy("df_weed_pest", "herbicide_applied"),
    copy("df_weed_pest", "herbicide_times_applied"),
    copy("df_weed_pest", "manual_weeding_times"),
    END,
    # ---- 13 harvest ---------------------------------------------------------
    group("harvest", "Harvest from ${surveyed_plot}__${llu} for ${crop_name}"),
    copy("df_harvest", "harvest_date"),
    copy("df_harvest", "harvest_date_calc"),
    copy("df_harvest", "harvest_days"),
    copy("df_harvest", "harvest_method"),
    copy("df_harvest", "crop_residue"),
    copy("df_harvest", "total_production_lp",
         label="Total ${crop_name} yield from ${surveyed_plot}__${llu} in QUINTAL (self-reported)",
         _note="Label re-typed to remove a corrupted dash."),
    copy("df_harvest", "qunital_per_acre"),
    copy("df_harvest", "ton_per_hc"),
    new("13 Harvest", MOD, type="note", name="summary_note",
        label="Check with the farmer: crop duration is __${harvest_days}__ days and yield is "
              "__${ton_per_hc}__ t/ha. If either looks wrong, go back and correct the dates, area or production.",
        _note="Note extended to show the calculated yield as an on-the-spot plausibility check."),
    copy("df_harvest", "avg_farm_gate_price"),
    copy("df_harvest", "production_compare_5_years"),
    END,
    # ---- 15 technology + APT extension -------------------------------------
    group("prioritization", "Priorities"),
    copy("df_tracking_tech", "new_practices"),
    new("LCAS-APT", APT, type="select_one apt_constraint", name="apt_main_constraint",
        label="In the farmer's own view, what was the single most important factor limiting "
              "${crop_name} yield on this plot this season?", required="yes"),
    new("LCAS-APT", APT, type="select_one apt_support", name="apt_support_wanted",
        label="Which kind of support would help the farmer most for the next ${crop_name} crop?", required="yes"),
    END,
    # ---- 18 geolocation -----------------------------------------------------
    new("18 Geolocation", MOD, type="geopoint", name="gps",
        label="GPS from the center of the ${surveyed_plot}__${llu} plot for ${crop_name}", required="yes",
        relevant="${consent} = 'yes'",
        _note="Full LCAS names this geopoint 'longitude'; renamed 'gps'. The import script splits it into "
              "latitude, longitude, altitude and accuracy, the names used in the harmonized dataset."),
]

EXTRA_CHOICES = OrderedDict([
    ("severity", [("Low", "Low"), ("Medium", "Medium"), ("High", "High")]),
    ("severity0", [("None", "None"), ("Low", "Low"), ("Medium", "Medium"), ("High", "High")]),
    ("grade_npk", [("12_32_16", "12:32:16"), ("10_26_26", "10:26:26"), ("14_35_14", "14:35:14"),
                   ("20_20_0", "20:20:0"), ("15_15_15", "15:15:15"), ("17_17_17", "17:17:17"),
                   ("Other", "Other / not known")]),
    ("apt_constraint", [
        ("WaterShortage", "Water shortage or drought"), ("ExcessWater", "Flood or waterlogging"),
        ("Weeds", "Weeds"), ("Insects", "Insect pests"), ("Diseases", "Diseases"),
        ("Nutrients", "Soil fertility or fertilizer (access, cost, timing)"),
        ("SeedVariety", "Seed quality or variety"), ("LatePlanting", "Late sowing or transplanting"),
        ("Labor", "Labor shortage"), ("Machinery", "Machinery not available in time"),
        ("CashCredit", "Lack of cash or credit for inputs"), ("Weather", "Other weather damage (heat, cold, storm, lodging)"),
        ("Other", "Other"), ("None", "No major constraint")]),
    ("apt_support", [
        ("IrrigationAccess", "Irrigation access or cheaper pumping"), ("SeedVariety", "Better seed or varieties"),
        ("FertilizerAdvice", "Fertilizer advice or soil testing"), ("FertilizerSupply", "Timely fertilizer supply"),
        ("WeedControl", "Weed control advice or products"), ("PestDiseaseControl", "Pest and disease control advice"),
        ("Mechanization", "Machinery services (sowing, transplanting, harvest)"),
        ("Credit", "Credit or input finance"), ("WeatherAdvisory", "Weather and timing advisories"),
        ("Market", "Better market or price"), ("Other", "Other"), ("None", "None needed")]),
])

MODULE_LABELS = {
    "df_survey": "02 Survey metadata", "df_location": "03 Location", "df_respondent": "05 Respondent",
    "df_landunit": "06 Land unit and ownership", "df_site_char": "07 Site characteristics and crop establishment",
    "df_fert_mgmt": "08 Fertility management", "df_irri_mgmt": "10 Irrigation",
    "df_prod_constraint": "11 Production constraints", "df_weed_pest": "12 Weed and pest control",
    "df_harvest": "13 Harvest", "df_tracking_tech": "15 Technology adoption",
}


def clean(v):
    if v is None:
        return ""
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    s = str(v).replace("\u00a0", " ")
    s = re.sub(r"[ \t]+", " ", s).strip()
    return s


def load_module(path):
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    out = {"survey": OrderedDict(), "choices": OrderedDict()}
    rows = list(wb["survey"].iter_rows(values_only=True))
    hdr = [clean(h) for h in rows[0]]
    for r in rows[1:]:
        d = {h: clean(r[i]) for i, h in enumerate(hdr) if h and i < len(r)}
        if d.get("name") and not d.get("type", "").startswith(("begin ", "end ")):
            out["survey"][d["name"]] = d
    rows = list(wb["choices"].iter_rows(values_only=True))
    hdr = [clean(h) for h in rows[0]]
    for r in rows[1:]:
        d = {h: clean(r[i]) for i, h in enumerate(hdr) if h and i < len(r)}
        d = {k: v for k, v in d.items() if v != ""}
        if d.get("list_name") and d.get("name"):
            out["choices"].setdefault(d["list_name"], []).append(d)
    return out


def main(modules_dir, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    cache = {}
    survey, dictionary = [], []
    choices = OrderedDict()   # list_name -> list of dict rows
    choice_cols = ["list_name", "name", "label"]

    def add_list(list_name, rows):
        if list_name in choices:
            return
        seen, kept = set(), []
        for r in rows:
            key = tuple(sorted((k, v) for k, v in r.items() if k != "label"))
            if key in seen:
                continue
            seen.add(key)
            kept.append(r)
            for k in r:
                if k not in choice_cols:
                    choice_cols.append(k)
        choices[list_name] = kept

    for item in SPEC:
        op = item["_op"]
        if op == "group":
            survey.append({"type": "begin group", "name": item["name"], "label": item["label"]})
            continue
        if op == "end":
            survey.append({"type": "end group"})
            continue
        note = item.get("_note", "")
        over = {k: v for k, v in item.items() if not k.startswith("_")}
        if op == "copy":
            mod = item["_module"]
            if mod not in cache:
                cache[mod] = load_module(os.path.join(modules_dir, mod + ".xlsx"))
            if item["name"] not in cache[mod]["survey"]:
                raise SystemExit("%s not found in %s" % (item["name"], mod))
            row = dict(cache[mod]["survey"][item["name"]])
            edited = any(row.get(k, "") != v for k, v in over.items() if k != "name")
            row.update(over)
            source = MOD if edited else CORE
            module_label = MODULE_LABELS[mod]
            if row["type"] in ("deviceid", "start", "end", "today"):
                source = META
        else:
            row = over
            source = item["_source"]
            module_label = item["_module_label"]
            mod = None
        row = {k: row.get(k, "") for k in SURVEY_COLS}
        survey.append(row)

        parts = row["type"].split()
        list_name = parts[1] if parts[0] in ("select_one", "select_multiple") and len(parts) > 1 else ""
        if list_name:
            if list_name in EXTRA_CHOICES:
                add_list(list_name, [{"list_name": list_name, "name": n, "label": l} for n, l in EXTRA_CHOICES[list_name]])
            else:
                add_list(list_name, cache[mod]["choices"][list_name])
        lo, hi = QC.get(row["name"], ("", ""))
        dictionary.append(OrderedDict([
            ("name", row["name"]), ("type", parts[0]), ("list_name", list_name), ("label", row["label"]),
            ("module", module_label), ("source", source), ("note", note), ("required", row["required"]),
            ("relevant", row["relevant"]), ("constraint", row["constraint"]), ("calculation", row["calculation"]),
            ("qc_min", lo), ("qc_max", hi),
            ("choices", " | ".join(OrderedDict.fromkeys(c["name"] for c in choices[list_name])) if list_name else ""),
        ]))

    # every ${ref} must point at a question that exists in the lean form
    names = {r.get("name") for r in survey if r.get("name")}
    bad = []
    for r in survey:
        for col in ("label", "relevant", "constraint", "calculation", "choice_filter", "hint"):
            for ref in re.findall(r"\$\{([^}]+)\}", r.get(col, "") or ""):
                if ref not in names:
                    bad.append((r.get("name"), col, ref))
    if bad:
        raise SystemExit("Dangling references: %s" % bad)

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "survey"
    ws.append(SURVEY_COLS)
    for r in survey:
        ws.append([r.get(c, "") or None for c in SURVEY_COLS])
    wc = wb.create_sheet("choices")
    wc.append(choice_cols)
    for rows in choices.values():
        for r in rows:
            wc.append([r.get(c) for c in choice_cols])
    wset = wb.create_sheet("settings")
    wset.append(["form_title", "form_id", "version", "instance_name", "allow_choice_duplicates"])
    wset.append(["LCAS-APT lean form", "lcas_apt_lean", "2026122001", "${UID}", "yes"])
    for sheet in (ws, wc, wset):
        sheet.freeze_panes = "A2"
        for cell in sheet[1]:
            cell.font = openpyxl.styles.Font(bold=True)
    for col, width in zip("ABCDEFGHIJ", (28, 30, 70, 40, 10, 45, 45, 40, 45, 25)):
        ws.column_dimensions[col].width = width
    for col, width in zip("ABC", (20, 32, 40)):
        wc.column_dimensions[col].width = width
    form_path = os.path.join(out_dir, "LCAS-APT_lean_form.xlsx")
    wb.save(form_path)

    dict_path = os.path.join(out_dir, "LCAS-APT_data_dictionary.csv")
    with open(dict_path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(dictionary[0].keys()))
        w.writeheader()
        w.writerows(dictionary)

    asked = [d for d in dictionary if d["type"] not in
             ("calculate", "note", "deviceid", "start", "end", "today")]
    by_source = OrderedDict()
    for d in dictionary:
        by_source[d["source"]] = by_source.get(d["source"], 0) + 1
    print("form:", form_path)
    print("dictionary:", dict_path)
    print("variables:", len(dictionary), "| questions asked:", len(asked),
          "| choice rows:", sum(len(v) for v in choices.values()))
    for k, v in by_source.items():
        print("  %-62s %d" % (k, v))


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    main(sys.argv[1], sys.argv[2])
