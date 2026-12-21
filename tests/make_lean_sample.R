# Build a test file shaped like a KoboToolbox export of the rapid form (the lean form in file names).
# It re-uses real, anonymized records from the public LCAS India rice file
# (Bihar, 2018) so that no data are invented. The two LCAS-APT extension
# questions did not exist in 2018 and are left blank.
#
#   Rscript tests/make_lean_sample.R <india_rice_17_18.csv> <output.csv>

args <- commandArgs(trailingOnly = TRUE)
source("R/01_import.R")
dict <- readr::read_csv("form/LCAS-APT_data_dictionary.csv", show_col_types = FALSE)

d <- lcas_import(args[1], format = "harmonized")
d <- d[!is.na(d$ADM1) & d$ADM1 == "Bihar" & d$harvest_year == 2018, ]
set.seed(1)
d <- d[sample(nrow(d), 600), ]

d$gps <- sprintf("%s %s %s %s", d$latitude, d$longitude, d$altitude, d$accuracy)
d$planting_date_dsr <- d$seeding_sowing_trans_date
keep <- intersect(c(dict$name, "gps"), names(d))
out <- d[, keep]
# Kobo writes group paths in front of the question name
names(out) <- ifelse(names(out) %in% c("gps", "UID"), names(out), paste0("form_group/", names(out)))
out[["_uuid"]] <- sprintf("test-%04d", seq_len(nrow(out)))
readr::write_csv(out, args[2], na = "")
message(nrow(out), " records written to ", args[2])
