"""Crosswalk between the LCAS-APT Protocol Version 1 and the rapid form.

    python form/build_crosswalk.py

Writes form/LCAS-APT_protocol_v1_crosswalk.csv and prints coverage by module.
The file also marks the protocol variables that the pipeline reads.
Protocol variables are typed from the core and optional module tables of
Urfels, Assefa et al. (2025), https://hdl.handle.net/10568/179281, with their
spelling kept. Version 1 has the core variables of Version 0.1 plus three in
module 6 (marked in the note column) and five optional modules. Standard library only. Run from the repository root.
"""
import csv

SAME, RENAMED, REDUCED, OUT = "same name", "different name", "collected in reduced form", "not in rapid form"
P = []  # (module number, module, protocol variable, rapid-form variable, status, note)


def add(num, module, items):
    for item in items:
        var, lean, status, note = (list(item) + ["", OUT, ""])[:4] if len(item) > 1 else (item[0], "", OUT, "")
        P.append((num, module, var, lean, status, note))


def split(product, lean=None):
    """One fertilizer product asked at basal and three top-dressings."""
    return [(f"{product}_{t}", lean, REDUCED, "Asked as one season total") if lean else (f"{product}_{t}",)
            for t in ("basal", "td1", "td2", "td3")]


add(1, "Demographics", [("name", "", OUT, "Left out on purpose: personal data"), ("gender", "sex", RENAMED), ("marital_status",),
                        ("edu", "edu", SAME), ("mobile_number", "", OUT, "Left out on purpose: personal data"), ("hh_mem",),
                        ("hh_mem_adult",), ("Hh_mem_female",)])
add(2, "Farm system and farm size", [
    ("llu", "llu", SAME), ("slu", "", OUT, "The rapid form converts to acres"),
    ("llu_to_slu", "local_to_acre", RENAMED, "Local units per acre, not per hectare"),
    ("cultivated_cropland", "total_cultivated_land", RENAMED), ("crop_cultivated_cropland", "total_crop_cult_area", RENAMED),
    ("leased_in_cropland",), ("leased_out_cropland",), ("owned_cropland",), ("plot_number",), ("crops_cultivated",),
    ("Cattle_headcount",), ("Sheep_headcount",), ("Goat_headcount",), ("Pig_headcount",), ("Chicked_heacount",),
    ("Draught_headount",), ("Aquaculture",)])
add(3, "Transition tracking", [("Group_member",), ("Training_participate",), ("Mobile_advisory",)])
add(4, "Location", [
    ("plot_polygon", "", OUT, "The rapid form takes one GPS point, not the four corners"),
    ("latitude", "gps", REDUCED, "One GPS point, split into latitude and longitude at import"),
    ("longitude", "gps", REDUCED, "One GPS point, split into latitude and longitude at import"),
    ("ADM0", "country", RENAMED), ("ADM1", "ADM1", SAME), ("ADM2", "ADM2", SAME),
    ("ADM3", "ADM4", RENAMED, "Village. The rapid form uses ADM3 for the block and ADM4 for the village")])
add(5, "Crop cut", [(f"{v}_quad_{q}",) for q in (1, 2, 3) for v in ("tagb", "grain_weight", "moist")] + [("plant_n_quad_1",)])
add(6, "Plot characteristics", [
    ("lp_area", "surveyed_plot", RENAMED), ("lp_ownership", "ownership", RENAMED),
    ("lp_worker", "", OUT, "New in Version 1"), ("Lp_dec_maker", "", OUT, "New in Version 1"),
    ("Lp_main_dec_decision", "", OUT, "New in Version 1"), ("lp_walkdistance",),
    ("lp_soil_texture", "soil_texture", RENAMED), ("lp_soil_quality", "soil_perception", RENAMED),
    ("lp_drainage_class", "drainage_class", RENAMED), ("lp_crop_number",), ("lp_prev_crop", "previous_crop", RENAMED),
    ("lp_Intercrop",), ("fallow_duration",), ("(fallow residue management, unnamed)",), ("lp_prev_crop_hd",),
    ("lp_prev_crop_tillage",), ("lp_next_crop",), ("plot_avg_drytime",), ("(plot wet enough for planting, unnamed)",)])
add(7, "Crop establishment", [
    ("Planting_material",), ("variety_number",), ("variety_name", "variety_name", SAME), ("variety_type", "variety_type", SAME),
    ("ce_method", "ce_method", SAME), ("planting_date", "planting_date_dsr", RENAMED), ("planting_delay_reason",),
    ("seed_amount", "seed_amount", SAME), ("seed_source", "seed_source", SAME), ("seed_price",), ("line_distance",)])
add(8, "Inorganic fertilizer", [("Fert_app_number",), ("fertilizer_names", "", OUT, "The rapid form asks yes or no (apply_minfert)")]
    + split("dap", "total_dap_applied") + split("npk", "total_npk_applied") + split("urea", "total_urea_applied") + split("npks")
    + split("mop", "total_mop_applied") + split("ssp", "total_ssp_applied") + split("tsp") + split("zinc", "total_znso4_applied")
    + split("gypsum")
    + [(g, "grade_npk", REDUCED, "One list of common NPK grades") for g in ("grade_N", "grade_P", "grade_K")] + [("grade_S",)]
    + [(f"price_{p}",) for p in ("dap", "npk", "urea", "npks", "mop", "ssp", "tsp", "zinc", "gypsum")]
    + [("(date of each application, unnamed)",), ("fert_timely_available",), ("avg_fert_delay",)])
add(9, "Organic fertilizer", [("fym_applied", "fym_applied", SAME), ("fym_reason_no",),
                              ("fym_number", "", OUT, "The rapid form asks the quantity (fym_applied_qty)")])
add(10, "Irrigation", [
    ("irr_applied", "irrigation_done", RENAMED), ("irr_source", "source_of_irrigation", RENAMED), ("irr_season",),
    ("irr_number", "irrigation_times", RENAMED), ("pump_use",), ("pump_energy",), ("pump_hp",),
    ("(pump rented or service, listed as well_depth)",), ("well_depth",), ("irrig_time",), ("irr_cost_type",), ("irr_cost",)])
add(11, "Weed and pest control", [
    ("herb_number", "herbicide_times_applied", RENAMED), ("herb1_name",), ("herb1_das",), ("herb2_name",), ("herb2_das",),
    ("herb_name3",), ("herb3_das",), ("weeding_number", "manual_weeding_times", RENAMED), ("man_weeding1_das",),
    ("man_weeding2_das",), ("man_weeding3_das",), ("Pest_ctrl_number",), ("Pest_ctrl_type",),
    ("insecticide_apply", "insecticide_applied", RENAMED), ("insecticide_name",), ("Disease_ctrl_number",), ("Disease_ctrl_type",),
    ("pesticide_apply", "pesticide_applied", RENAMED), ("pesticide_name",)])
add(12, "Production constraints", [
    ("drought_severity", "drought_severity", SAME), ("flood_severity", "flood_severity", SAME),
    ("insect_severity", "insect_severity", SAME), ("disease_severity", "disease_severity", SAME), ("pest_severity",),
    ("lodging_perc", "lodging_perc", SAME), ("heat_severity",)])
add(13, "Harvest", [
    ("harvest_date", "harvest_date", SAME), ("harvest_method", "harvest_method", SAME), ("crop_residue", "crop_residue", SAME),
    ("threshing_method",), ("lp_production", "total_production_lp", RENAMED, "Asked in quintals"),
    ("yield_5year_compare", "production_compare_5_years", RENAMED)])
add(14, "Market", [("total_crop_production",), ("ag_income_share",), ("crop_income_share",), ("market_distance",),
                   ("farm_gate_price", "avg_farm_gate_price", RENAMED), ("Off_farm_income_sources",)])

add("O1", "Optional: household assets", [("asset_ownership",)])
add("O2", "Optional: food security", [(f"FIES_{i}",) for i in range(1, 9)])
add("O3", "Optional: water security", [(f"water_sec_{i}",) for i in range(1, 14)])
add("O4", "Optional: climate risk and perception", [(f"worry_{v}",) for v in (
    "seed_quality", "fert_quality", "seeds_availability", "fert_availability", "sickness_people", "sickness_animals",
    "late_onset_rainfall", "little_rainfall", "much_rainfall", "dry_spells", "irrigation_shortage", "irrigation_equipment",
    "soil_erosion", "diseases", "pests", "damage_grazing", "theft", "input_prices", "produce_prices", "postharvest_loss")]
    + [(f"climate_{v}",) for v in ("real", "negative_impact", "local_impact", "long_time", "local_change", "rain_unpredictable",
                                   "drought_often", "dry_spells", "floods_frequent", "action_possible", "adapt_willing",
                                   "adapt_ability")])
add("O5", "Optional: gender and youth", [("(separate ODK form)", "", OUT, "Run as its own survey")])

dictionary = {r["name"]: r for r in csv.DictReader(open("form/LCAS-APT_data_dictionary.csv", encoding="utf-8"))}
for num, module, var, lean, status, note in P:
    if lean and lean not in dictionary:
        raise SystemExit(f"{var}: {lean} is not in the data dictionary")
    if bool(lean) != (status != OUT):
        raise SystemExit(f"{var}: status and rapid-form variable disagree")

# Protocol variables that R/01_import.R reads (map_protocol). Checked against that file below.
READ = {"gender", "cultivated_cropland", "crop_cultivated_cropland", "ADM0", "lp_area", "lp_ownership", "lp_soil_texture",
        "lp_soil_quality", "lp_drainage_class", "lp_prev_crop", "planting_date", "irr_applied", "irr_source", "irr_number",
        "herb_number", "weeding_number", "insecticide_apply", "pesticide_apply", "yield_5year_compare", "farm_gate_price",
        "edu", "llu", "slu", "llu_to_slu", "ADM1", "ADM2", "ADM3", "latitude", "longitude", "variety_name", "variety_type",
        "ce_method", "seed_amount", "seed_source", "fym_applied", "drought_severity", "flood_severity", "insect_severity",
        "disease_severity", "lodging_perc", "harvest_date", "harvest_method", "lp_production", "grade_N", "grade_P", "grade_K",
        "Fert_app_number"}
READ |= {f"{p}_{t}" for p in ("urea", "dap", "npk", "npks", "mop", "ssp", "tsp", "zinc") for t in ("basal", "td1", "td2", "td3")}
protocol_vars = {r[2] for r in P}
if READ - protocol_vars:
    raise SystemExit(f"read list has names that are not protocol variables: {sorted(READ - protocol_vars)}")
r_code = open("R/01_import.R", encoding="utf-8").read().lower()
for v in READ:
    key = v.lower().rsplit("_", 1)[0] if v.lower().endswith(("_basal", "_td1", "_td2", "_td3")) else v.lower()
    if key not in r_code:
        raise SystemExit(f"{v} is in the read list but not in R/01_import.R")

mapped = {lean for *_, lean, status, _ in P if lean}
skip = ("calculate", "note", "deviceid", "start", "end", "today")
extra = [n for n, r in dictionary.items() if n not in mapped and r["type"] not in skip]

with open("form/LCAS-APT_protocol_v1_crosswalk.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh)
    w.writerow(["protocol_module_number", "protocol_module", "protocol_variable", "read_by_pipeline", "rapid_form_variable",
                "status", "note"])
    for r in P:
        w.writerow([r[0], r[1], r[2], "yes" if r[2] in READ else "no", r[3], r[4], r[5]])
    for n in extra:
        w.writerow(["", "(not in protocol v1)", "", "", n, "rapid form only", dictionary[n]["module"]])

print(f"{'module':32}{'protocol':>9}{'covered':>9}")
for num in list(range(1, 15)) + ["O1", "O2", "O3", "O4", "O5"]:
    rows_ = [r for r in P if r[0] == num]
    print(f"{num:>2} {rows_[0][1]:29}{len(rows_):>9}{sum(1 for r in rows_ if r[3]):>9}")
core = [r for r in P if isinstance(r[0], int)]
cov = sum(1 for r in core if r[3])
print(f"core protocol variables read by the pipeline {sum(1 for r in core if r[2] in READ)}")
print(f"core protocol variables {len(core)}, covered {cov}: same name {sum(r[4] == SAME for r in P)}, "
      f"different name {sum(r[4] == RENAMED for r in P)}, reduced {sum(r[4] == REDUCED for r in P)}")
print(f"rapid-form variables mapped to the protocol {len(mapped)}; asked in the rapid form but not in the protocol {len(extra)}:")
print(", ".join(extra))
