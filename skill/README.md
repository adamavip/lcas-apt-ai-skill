# The LCAS-APT skill, ready to install

| File | What it is |
|---|---|
| [`lcas-apt-skill.zip`](lcas-apt-skill.zip) | The skill: `SKILL.md`, the R pipeline, the data dictionary and crosswalks, the rapid form, one example export and the demonstration run. One folder, `lcas-apt/`, in the Agent Skills format. |
| [`LCAS-APT_skill_setup.pdf`](LCAS-APT_skill_setup.pdf) | One-page setup guide to print or share. The same page as a picture: [`LCAS-APT_skill_setup.png`](LCAS-APT_skill_setup.png). |
| `build_skill_zip.py`, `build_flyer.py` | The scripts that make the two files above. |
| `qr_download.svg` | The guide's QR code. Its photos are in `../report/images/`: the rice harvest photo is from the cover of the LCAS-APT Protocol v1; the maize farmer photo is from the CIMMYT slide template. |

## Set it up

Download `lcas-apt-skill.zip` and keep it zipped.

**Claude** (any plan, including Free)

1. Open Settings > Capabilities and turn on "Code execution and file creation".
2. Click Plugins in the sidebar, then Add > Upload plugin, and choose the zip. If the sidebar shows Customize instead: Customize > Skills > + > Create skill > Upload a skill.
3. Start a new chat and ask about your LCAS-APT data.

**ChatGPT** (Business, Enterprise, Edu and Healthcare workspaces)

1. If uploading is off, ask your workspace admin to turn on "Enable skill uploading".
2. Click Plugins in the sidebar, open the Skills tab, then Add > Upload from your computer, and choose the zip. ChatGPT scans the file before you can use it.
3. Start a new chat and ask about your LCAS-APT data.

If your ChatGPT plan has no Skills tab, unzip the file, attach `SKILL.md` to a chat and ask ChatGPT to follow it.

**Claude Code or Codex on your own computer**

Unzip the file and put the `lcas-apt` folder in `~/.claude/skills/` (Claude Code) or `~/.agents/skills/` (Codex).

These menu names were read from the [Claude](https://support.claude.com/en/articles/12512180-use-skills-in-claude) and [ChatGPT](https://help.openai.com/en/articles/20001066-skills-in-chatgpt) help pages on 21 December 2026. They change often.

## What works where

The yield gap and the ranking are computed by the R scripts in the zip.

| Where | What the skill can do |
|---|---|
| Claude Code or Codex on a computer with R | Everything: check an export, run the pipeline, explain the results, help with the survey form. |
| Claude or ChatGPT chat apps, which usually have no R | Check an export against the dictionary, explain an `insights.json` you upload, show the demonstration run, help with the survey form. |

To get an `insights.json` for the chat apps, unzip the file and run this on a computer with R:

```
Rscript lcas-apt/run_pipeline.R --input my_export.csv --out my_run
```

R packages needed: readr, readxl, dplyr, stringr, ranger, ggplot2, jsonlite.

## Before you share survey data

Remove farmers' names and phone numbers from the export. The pipeline does not use them. Follow your organisation's data rules.

## Status

The zip was unpacked into an empty folder and the pipeline was run from there on the example file; it gave the same results as the repository. The upload itself has not been tried in Claude or ChatGPT by the authors yet.

## Rebuild

```
python skill/build_skill_zip.py
python skill/build_flyer.py
```

The first needs only Python. The second needs Chrome or Edge and the Python package `pymupdf`.
