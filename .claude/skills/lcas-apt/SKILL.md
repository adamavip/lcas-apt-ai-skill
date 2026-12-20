---
name: lcas-apt
description: Run the LCAS-APT (Landscape Crop Assessment Survey - Agronomy Prioritization Tool) workflow. Use when someone has, or wants to collect, LCAS or LCAS-APT farm survey data and asks to adapt the lean XLSForm for a new crop or country, check a KoboToolbox/ODK export, run the R analytics pipeline, or turn its results into agronomy priorities, a yield gap summary or a short brief. Also use for questions like "what limits rice yield in this district" when an LCAS dataset or an insights.json file is available.
---

# LCAS-APT

LCAS-APT is a lean version of the LCAS household crop survey plus an R pipeline that ranks what limits yield. You have three jobs: prepare the form, run the pipeline, and explain the results. The R scripts do all the arithmetic. You never compute, estimate or round your way to a number that is not in the pipeline outputs.

## What is in the repository

| Path | What it is |
|---|---|
| `form/LCAS-APT_lean_form.xlsx` | The XLSForm (about 15 minutes per farmer). Upload to KoboToolbox or ODK Central. |
| `form/LCAS-APT_data_dictionary.csv` | One row per variable: label, type, choice codes, source module, plausibility limits. |
| `form/build_form.py` | Rebuilds both files from the LCAS module forms. Edit `SPEC` here, never the xlsx by hand. |
| `run_pipeline.R`, `R/01..05_*.R` | Import, clean, derive, prioritize, report. |
| `outputs/<run>/insights.json` | All results of a run, with units and caveats. Your only source of numbers. |
| `outputs/<run>/summary.md`, `tables/`, `figures/`, `qc_log.csv` | The same results as tables and charts. |

## Job 1: prepare or adapt the form

1. Ask which crop(s), country and admin levels the survey covers, if not stated.
2. Keep every existing variable `name` and choice code. They match full LCAS and the public harmonized data, which is what lets new data be pooled with the old. Change labels and hints freely.
3. To add a country, add its rows to the `country`, `state`, `district` and `subDistrict` choice lists with the same `filter` column logic. To add a crop, add it to the `crop` list and add crop-filtered rows to `season`, `variety`, `varType`, `cropEst` and `LandPrep`.
4. New questions get the prefix `apt_` and a row in `SPEC` with source `APT`. Push back on additions: each one costs interview time. The form should stay under 20 minutes.
5. Rebuild and validate:
   ```
   python form/build_form.py <LCAS Modules folder> form
   python -m pyxform.xls2xform form/LCAS-APT_lean_form.xlsx form/check.xml
   ```
   The builder stops if a question refers to a variable that is not in the form. Fix the cause; do not delete the check.

## Job 2: run the pipeline

```
Rscript run_pipeline.R --input <export.csv or .xlsx> --out outputs/<run name>
```

Add `--legacy` for public LCAS harmonized files such as `india_rice_17_18.csv`. Use `--min-n` to change the minimum number of plots per crop (default 100; do not go below 60).

Before interpreting anything, read `qc_log.csv`:

- If more than 20% of records lost their yield, area or dates, stop and report that first. The usual causes are a wrong land-unit conversion (`local_to_acre`) or production entered in kg instead of quintal.
- "variable missing from file" for many variables means the export is not from this form. Ask what it is.
- "code not in dictionary" on a `--legacy` run is expected, because older forms used other codes.

Never edit the data file to make a check pass. If records are wrong, say which and why, and let the survey team correct them at source.

## Job 3: explain the results

Read `insights.json`. Each crop has `yield_overall`, `yield_gap_by_state`, `yield_gap_by_district`, `drivers`, `model`, `constraints`, and, for lean-form data, `stated_constraint` and `stated_support`.

How to read the driver table:

- `expected_gain_t_ha` is the model's average predicted yield change if every plot moved to `best_level`, everything else unchanged. Rank management factors by it.
- `importance` says how much the model relies on a factor. It has no direction. Use it only to describe context factors (location, soil, stress).
- `share_at_best_pct` is how many plots are already there. A large gain with a small share is an opportunity; a large gain with a large share is mostly captured.
- Treat gains under 0.05 t/ha as too small to rank. Say they are small, do not order them.
- If `model.r_squared_oob` is below 0.2, do not present a ranking. Report yield levels, gaps and stresses only, and say the data do not explain yield variation well enough.

Rules for every answer:

1. Every number comes from `insights.json` or the tables, with its unit and the number of plots behind it.
2. Write about associations. Say "plots with more irrigations had higher yields", not "irrigation raises yield by". The survey cannot prove cause.
3. Check each top factor against agronomy before recommending it. Flag results that are likely confounded: fungicide or insecticide use often marks better-resourced farmers; a "best" nitrogen rate above the regional recommendation is not advice to apply more.
4. Where farmers' own stated constraint is available, set it beside the model ranking and point out where they agree and where they differ.
5. Carry the caveats in `insights.json` into the output. Self-reported yield is always mentioned.
6. Do not extend results to districts, crops or seasons that are not in the data.

### The prioritization brief

When asked for a brief, write one page per crop in this order:

1. **Coverage**: plots, areas, season, and how many records the checks removed.
2. **Yield and gap**: mean yield, attainable yield (90th percentile of local farmers), and the areas with the largest gap.
3. **Top three to five priorities**: for each, the factor, the typical and best observed level, the expected gain, the share of plots already there, and one sentence of agronomic reading.
4. **Stresses**: share of plots affected and the yield difference that goes with it.
5. **What farmers say**: main constraint and support wanted, if collected.
6. **Limits and next step**: what the data cannot show, and what would confirm the top priority (on-farm trial, crop cuts, a follow-up module from full LCAS).

Plain language, no jargon the extension officer would not use, numbers to two significant figures. Embed `figures/<crop>_priorities.png` when the output format allows.
