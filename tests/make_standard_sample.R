# Build a test file shaped like a KoboToolbox export of the LCAS-APT standard
# XLSForm template. It re-uses the same 600 real, anonymized records of the
# public LCAS India rice file (Bihar, 2018) as the other test files, so that no
# data are invented. Columns are the template's variables that the public file
# holds, under the template's names and group paths. The GPS point is written
# as the template exports it, one geopoint called "longitude". The NPK grade is
# split into grade_N, grade_P and grade_K. Season totals of fertilizer are
# recalculated with the template's own formulas, as the form would export them.
#
#   Rscript tests/make_standard_sample.R <india_rice_17_18.csv> <output.csv>

args <- commandArgs(trailingOnly = TRUE)
source("R/01_import.R")
xw <- readr::read_csv("form/LCAS-APT_standard_template_crosswalk.csv", show_col_types = FALSE)
xw <- xw[!is.na(xw$module_number), ]

raw <- read_any(args[1])
d <- lcas_import(args[1], format = "harmonized")
keep <- !is.na(d$ADM1) & d$ADM1 == "Bihar" & d$harvest_year == 2018
raw <- raw[keep, ]; d <- d[keep, ]
set.seed(1)
i <- sample(nrow(d), 600)
raw <- raw[i, ]; d <- d[i, ]
n <- function(v) if (v %in% names(raw)) suppressWarnings(as.numeric(raw[[v]])) else rep(NA_real_, nrow(raw))
z <- function(x) ifelse(is.na(x), 0, x)

out <- raw[, intersect(xw$variable, names(raw)), drop = FALSE]
# variables the public file names or codes differently from the template
for (v in c("UID", "consent", "country", "ADM1", "ADM2", "ADM3", "ADM4", "harvest_year", "seeding_sowing_trans_date", "harvest_date",
            "drainage_class", "irrigation_done", "face_drought", "flood_stress", "herbicide_applied")) out[[v]] <- d[[v]]
# personal data: the public file is anonymized; make sure nothing identifying is carried over
for (v in intersect(c("name", "mobile", "fname", "farmerName", "mobile_1"), names(out))) out[[v]] <- NULL
out$planting_date_dsr <- d$seeding_sowing_trans_date
out$longitude <- sprintf("%s %s %s %s", d$latitude, d$longitude, d$altitude, d$accuracy)
out$latitude <- NULL
g <- stringr::str_match(as.character(raw$grade_npk), "(\\d+)[_\\-:. ]+(\\d+)[_\\-:. ]+(\\d+)")
out$grade_N <- g[, 2]; out$grade_P <- g[, 3]; out$grade_K <- g[, 4]
# the template's calculations (survey sheet, total_*_applied)
for (p in c("dap", "npk", "npks", "mop", "ssp", "tsp", "znso4")) {
  out[[paste0("total_", p, "_applied")]] <- z(n(paste0("amt_", p, "_basal"))) + z(n(paste0("td1_amt_", p))) + z(n(paste0("td2_amt_", p))) + z(n(paste0("td3_amt_", p)))
}
out$total_urea_applied <- z(n("amt_urea_basal")) + z(n("td1_amt_urea")) + z(n("td2_amt_urea")) + z(n("td3_amt_npk"))   # as written in the template

module <- setNames(xw$module, xw$variable)
group <- gsub("[^a-z]+", "_", tolower(module[names(out)]))
names(out) <- ifelse(is.na(group), names(out), paste0("Main_survey/", group, "/", names(out)))
readr::write_csv(out, args[2], na = "")
message(nrow(out), " records, ", ncol(out), " columns written to ", args[2])
