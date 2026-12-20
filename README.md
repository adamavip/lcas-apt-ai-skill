# LCAS-APT

Landscape Crop Assessment Survey - Agronomy Prioritization Tool.

A lean, standardized farm survey form, an R pipeline that turns its data into ranked agronomy priorities, and an AI skill that runs the pipeline and explains the results. It builds on [LCAS](https://systems-agronomy.github.io/lcas/) and keeps its variable names, so new data can be pooled with existing LCAS datasets.

## Contents

| Path | What it is |
|---|---|
| `form/LCAS-APT_lean_form.xlsx` | XLSForm for KoboToolbox or ODK Central. 69 questions at most, about 15 minutes. |
| `form/LCAS-APT_data_dictionary.csv` | Variable names, labels, choice codes, source module and plausibility limits. |
| `form/build_form.py` | Rebuilds the form and dictionary from the LCAS module forms. |
| `run_pipeline.R`, `R/` | The analytics pipeline: import, clean, derive, prioritize, report. |
| `.claude/skills/lcas-apt/SKILL.md` | The AI skill. Loaded automatically when this folder is opened in Claude Code. |
| `examples/lean_export_sample.csv` | 600 public LCAS records in the lean export layout, for testing. |
| `outputs/demo_india_rice_2017_18/` | A full run on the public India rice dataset (15,212 plots). |
| `report/LCAS-APT_technical_report.pdf` | The technical report for CGSpace (14 pages). Rebuild with `python report/make_pdf.py`. Brand notes are in `report/brand/README.md`. |
| [Short report](https://claude.ai/artifact/8BJSqSfUSJsNsyzyF2t1Qm) | An earlier 2-3 page version as an editable doc. |

## Collect data

Upload `form/LCAS-APT_lean_form.xlsx` to KoboToolbox or ODK Central. The administrative lists currently cover nine Indian states. For another country, add its units to the `choices` sheet as described in the skill file.

## Run the analysis

```
Rscript run_pipeline.R --input my_export.csv --out outputs/my_run
```

For public LCAS harmonized files add `--legacy`:

```
Rscript run_pipeline.R --input india_rice_17_18.csv --out outputs/demo --legacy
```

R packages needed: readr, readxl, dplyr, stringr, ranger, ggplot2, jsonlite.

Each run writes:

- `summary.md`: all result tables, numbers only
- `insights.json`: the same results with units, method notes and caveats, for the AI skill or any other program
- `tables/`, `figures/`: one CSV per table and three charts per crop
- `qc_log.csv`: every data check and what was done about it
- `analysis_data.csv`: the cleaned plot-level data with calculated variables

## Ask the AI skill

Open this folder in Claude Code and ask, for example:

- "Run LCAS-APT on `exports/bihar_kharif.csv` and write the prioritization brief."
- "Add Nepal's provinces and districts to the lean form."
- "What limits rice yield most in the districts with the largest yield gap?"

The skill takes every number from `insights.json`. It does not calculate.

## Rebuild the form

```
python form/build_form.py <path to LCAS Modules folder> form
```

Needs Python with `openpyxl`. The LCAS module forms are in the `gh-pages` branch of [Systems-Agronomy/lcas](https://github.com/Systems-Agronomy/lcas), folder `Modules`.

## How the prioritization works

1. **Yield gap.** Attainable yield is the 90th percentile of farmer yields in a state or district. The gap is attainable minus mean yield.
2. **Driver ranking.** A random forest predicts plot yield from management, site and location. For each management factor the pipeline predicts the average yield change if all plots moved to the best commonly observed level, with everything else unchanged.
3. **Stresses.** Share of plots reporting drought, flood, high weed, insect or disease pressure and lodging, with the yield difference against other plots in the same district.
4. **Farmers' view.** The two LCAS-APT questions on the main constraint and the support wanted.

These are associations in survey data with self-reported yields. They rank where to look first. They do not replace trials.
