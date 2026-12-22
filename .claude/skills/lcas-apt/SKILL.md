---
name: lcas-apt
description: Run the LCAS-APT (Landscape Crop Assessment Survey - Agronomy Prioritization Tool) workflow. Use when someone has, or wants to collect, LCAS or LCAS-APT farm survey data and asks to check a KoboToolbox/ODK export, run the R analytics pipeline, turn its results into agronomy priorities, a yield gap summary or a short brief, or adapt the rapid XLSForm for a new crop or country. Also use for questions like "what limits rice yield in this district" when an LCAS dataset or an insights.json file is available.
---

# LCAS-APT

LCAS-APT (Landscape Crop Assessment Survey and Agronomy Prioritization Tool) is defined by its protocol (Urfels et al., Version 1 in 2025, https://hdl.handle.net/10568/179281) and put to work on the LCAS-APT site (https://systems-agronomy.github.io/lcas-apt/): a standard XLSForm template of 18 modules, a variable dictionary, public datasets and an R toolbox. The standard survey is that template. This skill comes with an R pipeline that takes an export of the template to ranked priorities, and with an optional rapid form (69 questions, called the lean form in file names) that uses the template's names. Both are kept at https://github.com/adamavip/lcas-apt-ai-skill.

You have three jobs: run the pipeline, explain the results, and help with the survey. The R scripts do all the arithmetic. You never compute, estimate or round your way to a number that is not in the pipeline outputs.

## Where the files are

Paths in this file start at the folder that holds `run_pipeline.R`. That is this skill's own folder when the skill was installed from the zip, and the repository root when you are working in the repository. Call that folder `<home>`.

| Path | What it is |
|---|---|
| `run_pipeline.R`, `R/01..05_*.R` | Import, clean, derive, prioritize, report. |
| `R/03b_secondary.R` | Optional secondary data (`--secondary`): population and elevation from the toolbox's `add_secondary_lcas()`, season climate from NASA POWER, topsoil from SoilGrids. |
| `R/lcas_toolbox/add_secondary_lcas.R` | The LCAS-APT toolbox's own function, copied unchanged from github.com/Systems-Agronomy/lcas. |
| `R/04b_minimum.R` | Minimum variable sets: the top 5, 10 and 15 variables that explain yield, location left out. |
| `form/LCAS-APT_data_dictionary.csv` | The variables the pipeline works on: label, type, choice codes, source module, plausibility limits. |
| `form/LCAS-APT_standard_template_crosswalk.csv` | Every variable of the standard template: its module, whether the pipeline reads it, whether the rapid form asks it. |
| `form/LCAS-APT_protocol_v1_crosswalk.csv` | The variable names printed in the Protocol document, matched to the template's names. |
| `examples/standard_template_sample.csv` | 600 public records laid out as an export of the standard template, to try the pipeline on. The repository also has the Protocol-name and rapid-form layouts. |
| `form/LCAS-APT_lean_form.xlsx` | The optional rapid form. Upload to KoboToolbox or ODK Central. |
| `form/build_form.py` | Rebuilds the rapid form and the dictionary from the LCAS module forms. Edit `SPEC` here, never the xlsx by hand. |
| `<run folder>/insights.json` | All results of a run, with units and caveats. Your only source of numbers. |
| `<run folder>/summary.md`, `tables/`, `figures/`, `qc_log.csv` | The same results as tables and charts. |
| `outputs/demo_india_rice_2017_18/` | A finished run on 15,212 public rice plots from India, 2017-18. Use it to show what the results look like, and say it is a demonstration. |

## First, find out what you can run

Run `Rscript --version`.

**R is there** (a computer with R installed, as with Claude Code or Codex): do all three jobs. If the pipeline stops with "Install these R packages first", show the user the line it prints and install them only when they agree.

**R is not there** (the usual case in the claude.ai and ChatGPT chat apps, whose sandboxes run Python): do not rebuild the pipeline in Python or any other language. Two implementations would give two sets of numbers for the same survey. Without R you can still:

- Explain results from an `insights.json` the user uploads, with its `qc_log.csv` (Job 2). If they have none, give them the command in Job 1 to run on a computer with R, or show the demonstration run.
- Check an export before it is analysed: read the column names, strip group paths, and compare them with `form/LCAS-APT_data_dictionary.csv` and the crosswalks. Report which variables the pipeline needs are present, which are missing and which layout the file is in. Compute no yields, rates or rankings.
- Help with the survey (Job 3).

Say plainly, once, that the yield gap and the ranking need the R run.

## Personal data

A survey export holds names, phone numbers and GPS points of farmers. The pipeline uses none of the name and phone columns. Before a file goes to a chat app or leaves the survey team, tell the user to drop those columns (`name`, `mobile` and similar) and to follow their organisation's data rules. Never repeat a farmer's name or phone number in an answer. Report locations at district level, not as coordinates.

## Job 1: run the pipeline

```
Rscript <home>/run_pipeline.R --input <export.csv or .xlsx> --out <run folder>
```

The script can be called from any folder. Write the run folder where the user keeps their work, not inside the skill folder. Needs R (tested with R 4.6) with the packages readr, readxl, dplyr, stringr, ranger, ggplot2 and jsonlite.

The pipeline recognises the input from its column names and prints what it found ("read as: standard", "harmonized" or "protocol"):

- `standard`: an export of the standard template, of a form built from its modules, or of the rapid form. Nothing is renamed. Group paths are stripped, the GPS point (named `longitude` in the template, `gps` in the rapid form) is split, the NPK grade is built from `grade_N`, `grade_P`, `grade_K`, and fertilizer is summed across planting and three top-dressings.
- `harmonized`: a public LCAS harmonized file such as `india_rice_17_18.csv`.
- `protocol`: a form that uses the names printed in the Protocol document (`lp_area`, `lp_production`, `llu_to_slu`). Names are mapped and units converted. If the file has no crop variable, add `--crop Rice` (or the crop surveyed).

Use `--format` to force one of these if the guess is wrong. Use `--min-n` to change the minimum number of plots per crop (default 100; do not go below 60).

### Secondary data: `--secondary`

Add `--secondary` to give each plot environmental variables from its GPS point and its season:

- **Site**, through the toolbox's own `add_secondary_lcas()` (in `R/lcas_toolbox/`, called unchanged): population density (GPW v4, 2020) and elevation (WorldClim 2.1). Use this function for these variables; do not write another.
- **Climate**, from NASA POWER daily data over each plot's season (sowing to harvest): season rainfall, rainy days, longest dry spell, mean maximum and minimum temperature, days above 35 degrees C, solar radiation, growing degree days, and rainfall in the 30 days before sowing.
- **Soil**, from SoilGrids 2.0: topsoil (0-30 cm) clay, sand, organic carbon, pH, total nitrogen, cation exchange capacity and bulk density.

It needs internet and the R packages httr, terra, geodata, sp, sf and rio. Ask before you run it: the first run downloads about 330 MB of maps (mostly the elevation map) and calls NASA POWER once per half-degree cell. Downloads are kept in `secondary_cache/` beside `run_pipeline.R` (change with `--cache`), so later runs reuse them. NASA POWER receives only the centres of the half-degree cells, never a plot's own coordinates. If a source cannot be reached, the run goes on without it and `qc_log.csv` says so. `--toolbox <file>` points to a newer copy of `add_secondary_lcas.R`.

Each run also computes the minimum variable sets (see Job 2). Add `--no-minimum` to skip them; they take a few minutes on large files.

Before interpreting anything, read `qc_log.csv`:

- If more than 20% of records lost their yield, area or dates, stop and report that first. The usual causes are a wrong land-unit conversion (`local_to_acre`) or production entered in kg instead of quintal.
- "stored fertilizer total differs from the sum of applications" is expected on template exports: the template's formula for `total_urea_applied` adds `td3_amt_npk` where urea is meant. The pipeline uses the sum of the applications. Report how many records it touched.
- On a protocol run, the first rows of the log list the conversions and assumptions made at import (hectare assumed, kilograms to quintals, no consent variable). Report them.
- "variable missing from file" is expected for the severity questions and the two `apt_` questions on template and harmonized runs: the template does not ask them. If nearly every variable is missing, the layout was guessed wrong. Ask what the file is.
- "code not in dictionary" is expected on harmonized runs, where older surveys used other answer codes. The values are kept. Check that the crop establishment codes still make sense in the results.
- The pipeline does not read costs, prices, household economics or the greenhouse gas module. Say so if asked for costs or profit.
- Calculated variables in `analysis_data.csv` use the names of the site's R toolbox: `surveyed_plot_ha`, `yield_lp_t_ha`, `n_rate`, `p_rate`, `k_rate`.

For downloading from a survey server, anonymizing coordinates or combining surveys, point to the R toolbox on the LCAS-APT site. The pipeline does not do these.

Never edit the data file to make a check pass. If records are wrong, say which and why, and let the survey team correct them at source.

## Job 2: explain the results

Read `insights.json`. Each crop has `yield_overall`, `yield_gap_by_state`, `yield_gap_by_district`, `drivers`, `model`, `constraints`, `minimum_sets`, and, when the data allow, `crop_cut` (reported against crop-cut yield on plots that have both) and, for rapid-form data, `stated_constraint` and `stated_support`.

How to read the driver table:

- `expected_gain_t_ha` is the model's average predicted yield change if every plot moved to `best_level`, everything else unchanged. Rank management factors by it.
- `importance` says how much the model relies on a factor. It has no direction. Use it only to describe context factors (location, soil, stress).
- `share_at_best_pct` is how many plots are already there. A large gain with a small share is an opportunity; a large gain with a large share is mostly captured.
- Treat gains under 0.05 t/ha as too small to rank. Say they are small, do not order them.
- If `model.r_squared_oob` is below 0.2, do not present a ranking. Report yield levels, gaps and stresses only, and say the data do not explain yield variation well enough.

How to read `minimum_sets` (tables `<crop>_minimum_variables.csv` and `<crop>_minimum_variables_fit.csv`, chart `<crop>_minimum_variables.png`):

- The sets answer "which few variables explain most of the yield variation". They are nested: the top 5 are in the top 10, which are in the top 15. `kind` says whether a variable is management, plot and farmer (from the survey), site (elevation and population), climate or soil.
- Location (latitude, longitude, state, district, block, village) is left out on purpose, so that climate and soil stand for the environment. Without `--secondary`, the sets have no climate or soil variables; say so, and that the sets then miss most of what location carried.
- `performance.cv_r2` is the share of yield variation the set explains in districts held out of the model. Quote it, not `oob_r2`, when saying how well a set works, and compare each set with `all candidates`. If the top 5 come close to all candidates, a short list is enough for that crop and area. If `cv_r2` of `all candidates` is below 0.1 (it can be negative), do not present the sets as findings: say the variables do not predict yield in districts outside the model, which is common with few districts, one state or no secondary data, and that the sets should not guide survey design.
- `importance` has no direction. To say whether more of a variable goes with higher or lower yield, use the driver table for management factors, and for other variables say that the direction is not computed.
- The sets are associations and were chosen on all the data. When two variables carry the same information (phosphorus and nitrogen rate, rainfall and rainy days), which one is kept is partly chance: say so before anyone drops a question from a survey on this basis. Do not call the sets "the causes of yield".

Rules for every answer:

1. Every number comes from `insights.json` or the tables, with its unit and the number of plots behind it.
2. Write about associations. Say "plots with more irrigations had higher yields", not "irrigation raises yield by". The survey cannot prove cause.
3. Check each top factor against agronomy before recommending it. Flag results that are likely confounded: fungicide or insecticide use often marks better-resourced farmers; a "best" nitrogen rate above the regional recommendation is not advice to apply more.
4. Where farmers' own stated constraint is available, set it beside the model ranking and point out where they agree and where they differ.
5. Carry the caveats in `insights.json` into the output. Self-reported yield is always mentioned. If `crop_cut` is present, report the mean difference between reported and crop-cut yield.
6. Do not extend results to districts, crops or seasons that are not in the data.

### The prioritization brief

When asked for a brief, write one page per crop in this order:

1. **Coverage**: plots, areas, season, and how many records the checks removed.
2. **Yield and gap**: mean yield, attainable yield (90th percentile of local farmers), and the areas with the largest gap.
3. **Top three to five priorities**: for each, the factor, the typical and best observed level, the expected gain, the share of plots already there, and one sentence of agronomic reading.
4. **Stresses**: share of plots affected and the yield difference that goes with it.
5. **What farmers say**: main constraint and support wanted, if collected.
6. **Limits and next step**: what the data cannot show, and what would confirm the top priority (on-farm trial, crop cuts, the template's cropcut module).

Plain language, no jargon the extension officer would not use, numbers to two significant figures. Embed `figures/<crop>_priorities.png` when the output format allows.

## Job 3: help with the survey

For a standard LCAS-APT survey, point people to the standard template on the LCAS-APT site (https://systems-agronomy.github.io/lcas-apt/downloads/forms/standard-template.xlsx) and its module pages. Do not present the rapid form as the standard: it has no crop cut, costs or prices, and it has not been used with farmers. Offer it only when the full survey is too long. To adapt the rapid form:

1. Ask which crop(s), country and admin levels the survey covers, if not stated.
2. Keep every existing variable `name` and choice code. They are the template's, and they match the public LCAS data, which is what lets new data be pooled with the old. Change labels and hints freely.
3. To add a country, add its rows to the `country`, `state`, `district` and `subDistrict` choice lists with the same `filter` column logic. To add a crop, add it to the `crop` list and add crop-filtered rows to `season`, `variety`, `varType`, `cropEst` and `LandPrep`.
4. New questions get the prefix `apt_` and a row in `SPEC` with source `APT`. Push back on additions: each one costs interview time. The form should stay under 20 minutes.
5. Rebuild and validate:
   ```
   python form/build_form.py <LCAS Modules folder> form
   python -m pyxform.xls2xform form/LCAS-APT_lean_form.xlsx form/check.xml
   ```
   The builder stops if a question refers to a variable that is not in the form. Fix the cause; do not delete the check.
