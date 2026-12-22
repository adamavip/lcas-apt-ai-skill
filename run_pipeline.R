#!/usr/bin/env Rscript
# LCAS-APT rapid analytics pipeline
#
#   Rscript run_pipeline.R --input <export.csv|xlsx> --out <folder> [--format auto] [--crop Rice] [--min-n 100]
#                          [--secondary] [--cache <folder>] [--toolbox <file>] [--no-minimum]
#
#   --input    KoboToolbox / ODK export, csv or xlsx
#   --out      folder for outputs (created if needed)
#   --format   auto (default, from the column names), or one of
#                standard    the LCAS-APT standard XLSForm template, a form
#                            built from its modules, or the rapid form in form/
#                harmonized  a public LCAS harmonized file (india_rice_17_18.csv)
#                protocol    a form that uses the variable names of the
#                            LCAS-APT Protocol Version 1 tables
#   --crop     crop name, for protocol-name files that have no crop variable
#   --legacy   same as --format harmonized
#   --min-n    minimum plots with a valid yield to analyze a crop (default 100)
#   --secondary  add secondary data for each plot (needs internet): population
#                and elevation from the toolbox's add_secondary_lcas(), season
#                climate from NASA POWER and topsoil from SoilGrids
#   --cache    folder that keeps the secondary-data downloads (default:
#              secondary_cache beside this file)
#   --toolbox  path to the toolbox's add_secondary_lcas.R (default: the copy in
#              R/lcas_toolbox)
#   --no-minimum  skip the minimum variable sets (top 5, 10 and 15 variables)
#
# Can be run from any folder: the R scripts and the data dictionary are found
# beside this file. Needs: readr, readxl, dplyr, stringr, ranger, ggplot2,
# jsonlite. With --secondary also httr, and for the toolbox step and soil
# terra, geodata, sp, sf and rio.

PIPELINE_VERSION <- "1.3.0"

args <- commandArgs(trailingOnly = TRUE)
# Folder this script is in, so it can be called from anywhere
self <- sub("^--file=", "", grep("^--file=", commandArgs(FALSE), value = TRUE))
home <- if (length(self)) dirname(normalizePath(self[1])) else getwd()
get_arg <- function(flag, default = NULL) {
  i <- match(flag, args)
  if (is.na(i)) return(default)
  if (i == length(args)) stop("Missing value for ", flag)
  args[i + 1]
}
input <- get_arg("--input")
out_dir <- get_arg("--out", "outputs")
legacy <- "--legacy" %in% args
fmt <- get_arg("--format", if (legacy) "harmonized" else "auto")
if (!fmt %in% c("auto", "standard", "harmonized", "protocol", "rapid", "legacy")) stop("--format must be auto, standard, harmonized or protocol")
crop_arg <- get_arg("--crop")
min_n <- as.integer(get_arg("--min-n", "100"))
secondary <- "--secondary" %in% args
minimum <- !"--no-minimum" %in% args
cache_dir <- get_arg("--cache", file.path(home, "secondary_cache"))
toolbox_file <- get_arg("--toolbox", file.path(home, "R", "lcas_toolbox", "add_secondary_lcas.R"))
dict_path <- get_arg("--dictionary", file.path(home, "form", "LCAS-APT_data_dictionary.csv"))
if (is.null(input) || !file.exists(input)) stop("Give an existing file with --input")
if (!file.exists(dict_path)) stop("Data dictionary not found: ", dict_path)

need <- c("readr", "readxl", "dplyr", "stringr", "ranger", "ggplot2", "jsonlite")
if (secondary) need <- c(need, "httr")
lacking <- need[!vapply(need, requireNamespace, logical(1), quietly = TRUE)]
if (length(lacking)) stop("Install these R packages first: install.packages(c(", paste0('"', lacking, '"', collapse = ", "), "))")

for (f in c("01_import", "02_clean", "03_derive", "03b_secondary", "04_prioritize", "04b_minimum", "05_report")) source(file.path(home, "R", paste0(f, ".R")))

dict <- readr::read_csv(dict_path, show_col_types = FALSE)

message("1/5 import")
raw <- lcas_import(input, format = fmt, crop = crop_arg)
fmt <- attr(raw, "source_format")
message("    read as: ", fmt)
message("2/5 clean")
cl <- lcas_clean(raw, dict)
if (!is.null(attr(raw, "import_log"))) cl$qc <- dplyr::bind_rows(cl$qc[1, ], attr(raw, "import_log"), cl$qc[-1, ])
message("3/5 derive")
dv <- lcas_derive(cl$data, cl$qc)
d <- dv$data
sources <- NULL
if (secondary) {
  message("3b/5 secondary data (population, elevation, climate, soil)")
  sc <- lcas_secondary(d, dv$qc, cache_dir, toolbox_file)
  d <- sc$data; dv$qc <- sc$qc; sources <- sc$sources
}
dir.create(out_dir, recursive = TRUE, showWarnings = FALSE)
readr::write_csv(d, file.path(out_dir, "analysis_data.csv"))

message("4/5 prioritize")
crops <- names(sort(table(d$crop_name), decreasing = TRUE))
results <- lapply(crops, function(cr) { message("    ", cr); lcas_prioritize(d, cr, min_n = min_n, minimum = minimum) })

message("5/5 report")
meta <- list(
  input_file = basename(input), source_format = c(standard = "LCAS-APT standard template or rapid form export",
                    harmonized = "LCAS harmonized dataset", protocol = "form with LCAS-APT Protocol v1 variable names")[[fmt]],
  run_date = format(Sys.Date()), pipeline_version = PIPELINE_VERSION, r_version = R.version.string,
  n_received = nrow(raw), n_kept = nrow(d), crops = crops, min_n = min_n,
  secondary_data = if (is.null(sources)) "not added (run with --secondary to add it)" else sources
)
lcas_report(meta, dv$qc, results, out_dir)
message("Done. Outputs in ", normalizePath(out_dir))
