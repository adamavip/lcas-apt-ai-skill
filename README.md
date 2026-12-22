# LCAS-APT

Analytics pipeline and AI skill for the Landscape Crop Assessment Survey and Agronomy Prioritization Tool.

LCAS-APT is defined by its protocol ([Version 1](https://hdl.handle.net/10568/179281), December 2025, Urfels et al.) and put to work on the [LCAS-APT site](https://systems-agronomy.github.io/lcas-apt/): a standard XLSForm template of 18 modules, a variable dictionary, public datasets and an R toolbox that imports, cleans and describes survey data.

The standard survey is the site's template. This repository adds the step from a prepared file to a decision:

- one command that takes an export of the template to ranked agronomy priorities
- data checks driven by a dictionary, each logged with the number of records it touched
- yield gap by state and district, management factors ranked by expected yield gain, and stresses with their yield difference
- optional secondary data for each plot: population and elevation through the toolbox's own `add_secondary_lcas()`, season climate from NASA POWER and topsoil from SoilGrids
- minimum variable sets: the top 5, 10 and 15 variables that explain yield, with location left out so that climate and soil stand for it
- `insights.json`, a results file written for AI models
- an AI skill that runs the pipeline and explains the results

The pipeline works in the template's variable names, so an export needs no renaming. It does not download from survey servers or combine surveys. The site's R toolbox does that.

It recognizes three layouts from the column names:

| Layout | What it is |
|---|---|
| `standard` | An export of the standard template, of a form built from its modules, or of the rapid form kept here |
| `harmonized` | A public LCAS harmonized file such as `india_rice_17_18.csv` |
| `protocol` | A form that uses the variable names printed in the tables of the Protocol document (`lp_area`, `lp_production`, ...) |

File names still say "lean form". That is the rapid form, a 69-question subset of the template.

## Contents

| Path | What it is |
|---|---|
| `run_pipeline.R`, `R/` | The analytics pipeline: import, clean, derive, optional secondary data, prioritize, minimum variable sets, report. |
| `R/lcas_toolbox/` | `add_secondary_lcas()` from the LCAS-APT toolbox (github.com/Systems-Agronomy/lcas), copied unchanged and called by the secondary-data step. |
| `form/LCAS-APT_data_dictionary.csv` | The variables the pipeline works on: names, labels, choice codes, source module and plausibility limits. |
| `form/LCAS-APT_standard_template_crosswalk.csv` | The template's 327 variables by module: whether the pipeline reads each one and whether the rapid form asks it. Rebuild with `python form/build_template_crosswalk.py <standard-template.xlsx>`. |
| `form/LCAS-APT_protocol_v1_crosswalk.csv` | The variables of the Protocol document, matched to the template's names. Rebuild with `python form/build_crosswalk.py`. |
| `.claude/skills/lcas-apt/SKILL.md` | The AI skill. Loaded automatically when this folder is opened in Claude Code. |
| `skill/lcas-apt-skill.zip` | The skill packed for Claude, ChatGPT and coding agents, with the pipeline inside. Setup steps are in `skill/README.md` and on the one-page guide `skill/LCAS-APT_skill_setup.png`. |
| `examples/standard_template_sample.csv` | 600 public LCAS records laid out as a KoboToolbox export of the standard template, for testing. |
| `examples/protocol_v1_sample.csv` | The same 600 records under the Protocol document's names and units. |
| `examples/lean_export_sample.csv` | The same 600 records in the rapid form's export layout. |
| `form/LCAS-APT_lean_form.xlsx` | The optional rapid form, an XLSForm for KoboToolbox or ODK Central. 69 questions at most, about 15 minutes (not timed in the field). |
| `form/build_form.py` | Rebuilds the rapid form and the dictionary from the LCAS module forms. |
| `tests/` | Scripts that build the three example files from the public India rice file. |
| `outputs/demo_india_rice_2017_18/` | A full run on the public India rice dataset (15,212 plots). |
| [Short report](https://claude.ai/artifact/8BJSqSfUSJsNsyzyF2t1Qm) | An earlier 2-3 page version as an editable doc. |

## Use the skill in Claude or ChatGPT

Download [`skill/lcas-apt-skill.zip`](skill/lcas-apt-skill.zip) and follow the one-page guide, [`skill/LCAS-APT_skill_setup.png`](skill/LCAS-APT_skill_setup.png). The chat apps usually have no R: there the skill checks exports and explains a results file, and the pipeline is run with one command on a computer with R. Details are in [`skill/README.md`](skill/README.md).

## Collect data

For a standard survey, use the template on the LCAS-APT site ([standard-template.xlsx](https://systems-agronomy.github.io/lcas-apt/downloads/forms/standard-template.xlsx)) or build a form from its modules. For a shorter survey, upload `form/LCAS-APT_lean_form.xlsx` to KoboToolbox or ODK Central. It uses the template's names and answer codes, so data from the two can be pooled. Its administrative lists cover nine Indian states. For another country, add its units to the `choices` sheet as described in the skill file.

## Run the analysis

```
Rscript run_pipeline.R --input my_export.csv --out outputs/my_run
```

The pipeline prints which layout it found. To force one, add `--format standard`, `--format harmonized` or `--format protocol`. A file under Protocol-document names with no crop variable needs `--crop`:

```
Rscript run_pipeline.R --input examples/standard_template_sample.csv --out outputs/test_standard
Rscript run_pipeline.R --input my_protocol_names_export.csv --out outputs/my_run --crop Rice
```

From an export of the standard template the pipeline reads 110 of the 327 variables. It adds up fertilizer across planting and three top-dressings itself, builds the NPK grade from `grade_N`, `grade_P` and `grade_K`, and splits the plot GPS point, which the template names `longitude`. When the survey pulled in a crop-cut yield (`grainYield_tonPerHa`), it is compared with the reported yield. Costs, prices, household economics and the greenhouse gas module are not read. Names and phone numbers are dropped at import.

The template input has been tested on public records laid out as a template export, not yet on an export from a live survey.

Calculated variables in `analysis_data.csv` carry the names of the site's R toolbox: `surveyed_plot_ha`, `yield_lp_t_ha`, `n_rate`, `p_rate`, `k_rate` (kg of N, P2O5 and K2O per hectare).

R packages needed: readr, readxl, dplyr, stringr, ranger, ggplot2, jsonlite.

### Secondary data and minimum variable sets

```
Rscript run_pipeline.R --input my_export.csv --out outputs/my_run --secondary
```

`--secondary` adds, for each plot with a GPS point:

- population density (GPW v4, 2020) and elevation (WorldClim 2.1), from the toolbox's `add_secondary_lcas()`, called unchanged
- season climate from NASA POWER daily data, from sowing to harvest: rainfall, rainy days, longest dry spell, mean maximum and minimum temperature, days above 35 degrees C, solar radiation, growing degree days, and rainfall in the 30 days before sowing
- topsoil (0-30 cm) from SoilGrids 2.0: clay, sand, organic carbon, pH, total nitrogen, cation exchange capacity, bulk density

It needs internet and the R packages httr, terra, geodata, sp, sf and rio. The first run downloads about 330 MB of maps. Downloads stay in `secondary_cache/` (or the folder given with `--cache`), so later runs reuse them. NASA POWER is sent only the centres of half-degree cells, not plot coordinates.

Every run then looks for the smallest sets of variables that explain yield: top 5, top 10 and top 15. Candidates are the management factors, plot and farmer factors, and the secondary data when added. Latitude, longitude, state, district, block and village are left out, so that the environment comes through climate and soil instead of place names. The sets come from recursive elimination with a random forest. Each set is scored by cross-validation that holds out whole districts. Add `--no-minimum` to skip this step.

Each run writes:

- `summary.md`: all result tables, numbers only
- `insights.json`: the same results with units, method notes and caveats, for the AI skill or any other program
- `tables/`, `figures/`: one CSV per table and four charts per crop, including the minimum variable sets
- `qc_log.csv`: every data check and what was done about it
- `analysis_data.csv`: the cleaned plot-level data with calculated variables

## Ask the AI skill

Open this folder in Claude Code and ask, for example:

- "Run LCAS-APT on `exports/bihar_kharif.csv` and write the prioritization brief."
- "Which checks did this export fail, and how many records did each one touch?"
- "What limits rice yield most in the districts with the largest yield gap?"

The skill takes every number from `insights.json`. It does not calculate.

## Rebuild the rapid form

```
python form/build_form.py <path to LCAS Modules folder> form
```

Needs Python with `openpyxl`. The LCAS module forms are in the `gh-pages` branch of [Systems-Agronomy/lcas](https://github.com/Systems-Agronomy/lcas), folder `Modules`.

## How the prioritization works

1. **Yield gap.** Attainable yield is the 90th percentile of farmer yields in a state or district. The gap is attainable minus mean yield.
2. **Driver ranking.** A random forest predicts plot yield from management, site and location. For each management factor the pipeline predicts the average yield change if all plots moved to the best commonly observed level, with everything else unchanged.
3. **Stresses.** Share of plots reporting drought, flood, high weed, insect or disease pressure and lodging, with the yield difference against other plots in the same district.
4. **Farmers' view.** The rapid form's two questions on the main constraint and the support wanted, when present.

These are associations in survey data with self-reported yields. They rank where to look first. They do not replace trials.
