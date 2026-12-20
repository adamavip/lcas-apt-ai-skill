#!/usr/bin/env Rscript
# LCAS-APT rapid analytics pipeline
#
#   Rscript run_pipeline.R --input <export.csv|xlsx> --out <folder> [--legacy] [--min-n 100]
#
#   --input    KoboToolbox / ODK export of the LCAS-APT lean form, or with
#              --legacy a public LCAS harmonized file (data/india_rice_17_18.csv)
#   --out      folder for outputs (created if needed)
#   --legacy   map legacy LCAS column names onto the lean schema first
#   --min-n    minimum plots with a valid yield to analyse a crop (default 100)
#
# Run it from the repository root. Needs: readr, readxl, dplyr, stringr,
# ranger, ggplot2, jsonlite.

PIPELINE_VERSION <- "1.0.0"

args <- commandArgs(trailingOnly = TRUE)
get_arg <- function(flag, default = NULL) {
  i <- match(flag, args)
  if (is.na(i)) return(default)
  if (i == length(args)) stop("Missing value for ", flag)
  args[i + 1]
}
input <- get_arg("--input")
out_dir <- get_arg("--out", "outputs")
legacy <- "--legacy" %in% args
min_n <- as.integer(get_arg("--min-n", "100"))
dict_path <- get_arg("--dictionary", file.path("form", "LCAS-APT_data_dictionary.csv"))
if (is.null(input) || !file.exists(input)) stop("Give an existing file with --input")
if (!file.exists(dict_path)) stop("Data dictionary not found: ", dict_path, " (run from the repository root)")

for (f in sprintf("R/%s.R", c("01_import", "02_clean", "03_derive", "04_prioritize", "05_report"))) source(f)

dict <- readr::read_csv(dict_path, show_col_types = FALSE)

message("1/5 import")
raw <- lcas_import(input, legacy = legacy)
message("2/5 clean")
cl <- lcas_clean(raw, dict)
message("3/5 derive")
dv <- lcas_derive(cl$data, cl$qc)
d <- dv$data
dir.create(out_dir, recursive = TRUE, showWarnings = FALSE)
readr::write_csv(d, file.path(out_dir, "analysis_data.csv"))

message("4/5 prioritize")
crops <- names(sort(table(d$crop_name), decreasing = TRUE))
results <- lapply(crops, function(cr) { message("    ", cr); lcas_prioritize(d, cr, min_n = min_n) })

message("5/5 report")
meta <- list(
  input_file = basename(input), source_format = if (legacy) "legacy LCAS harmonized file" else "LCAS-APT lean form export",
  run_date = format(Sys.Date()), pipeline_version = PIPELINE_VERSION, r_version = R.version.string,
  n_received = nrow(raw), n_kept = nrow(d), crops = crops, min_n = min_n
)
lcas_report(meta, dv$qc, results, out_dir)
message("Done. Outputs in ", normalizePath(out_dir))
