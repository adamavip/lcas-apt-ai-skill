# Build a test file shaped like an export of the LCAS-APT Protocol Version 1
# core modules. It re-uses the same 600 real, anonymized records of the public
# LCAS India rice file (Bihar, 2018) as tests/make_lean_sample.R, under the
# protocol's variable names and units, so that no data are invented. Protocol
# variables the public file does not hold (crop cut, prices, pump details) are
# absent. Where the public file gives a season total but no split, the total
# is written to the basal column.
#
#   Rscript tests/make_protocol_sample.R <india_rice_17_18.csv> <output.csv>

args <- commandArgs(trailingOnly = TRUE)
source("R/01_import.R")

d <- lcas_import(args[1], format = "harmonized")
d <- d[!is.na(d$ADM1) & d$ADM1 == "Bihar" & d$harvest_year == 2018, ]
set.seed(1)
d <- d[sample(nrow(d), 600), ]
n <- function(v) if (v %in% names(d)) suppressWarnings(as.numeric(d[[v]])) else rep(NA_real_, nrow(d))

out <- data.frame(
  survey_crop = d$crop_name, gender = d$sex, edu = d$edu,
  llu = d$llu, slu = "ha", llu_to_slu = n("local_to_acre") / ACRE_IN_HA,
  cultivated_cropland = d$total_cultivated_land, crop_cultivated_cropland = d$total_crop_cult_area,
  ADM0 = d$country, ADM1 = d$ADM1, ADM2 = d$ADM2, ADM3 = d$ADM4, latitude = d$latitude, longitude = d$longitude,
  lp_area = d$surveyed_plot, lp_ownership = d$ownership, lp_soil_texture = d$soil_texture,
  lp_soil_quality = d$soil_perception, lp_drainage_class = d$drainage_class, lp_prev_crop = d$previous_crop,
  variety_name = d$variety_name, variety_type = d$variety_type, ce_method = d$ce_method,
  planting_date = d$seeding_sowing_trans_date, seed_amount = d$seed_amount, seed_source = d$seed_source,
  check.names = FALSE, stringsAsFactors = FALSE
)
split_differs <- 0
for (p in c("urea", "dap", "npk", "npks", "mop", "ssp", "tsp", "znso4")) {
  q <- if (p == "znso4") "zinc" else p
  parts <- cbind(n(paste0("amt_", p, "_basal")), n(paste0("td1_amt_", p)), n(paste0("td2_amt_", p)), n(paste0("td3_amt_", p)))
  total <- n(paste0("total_", p, "_applied"))
  off <- !is.na(total) & abs(rowSums(parts, na.rm = TRUE) - total) > 0.01
  split_differs <- split_differs + sum(off)
  parts[off, ] <- cbind(total[off], 0, 0, 0)
  for (j in 1:4) out[[paste0(q, c("_basal", "_td1", "_td2", "_td3")[j])]] <- parts[, j]
}
g <- stringr::str_match(as.character(d$grade_npk), "(\\d+)[_\\-:. ]+(\\d+)[_\\-:. ]+(\\d+)")
out$grade_N <- g[, 2]; out$grade_P <- g[, 3]; out$grade_K <- g[, 4]
out$fym_applied <- d$fym_applied
out$irr_applied <- d$irrigation_done
out$irr_source <- d$source_of_irrigation
out$irr_number <- d$irrigation_times
out$herb_number <- ifelse(is.na(d$herbicide_times_applied), 0, d$herbicide_times_applied)
out$weeding_number <- d$manual_weeding_times
out$insecticide_apply <- d$insecticide_applied
out$pesticide_apply <- d$pesticide_applied
sev <- function(flag, level) ifelse(is.na(flag), NA, ifelse(flag == "no", "None", level))
out$drought_severity <- sev(d$face_drought, d$drought_severity)
out$flood_severity <- sev(d$flood_stress, d$flood_severity)
out$insect_severity <- d$insect_severity
out$disease_severity <- d$disease_severity
out$lodging_perc <- d$lodging_perc
out$harvest_date <- d$harvest_date
out$harvest_method <- d$harvest_method
out$lp_production <- n("total_production_lp") * 100          # quintals to kilograms
out$yield_5year_compare <- d$production_compare_5_years
out$farm_gate_price <- d$avg_farm_gate_price

names(out) <- paste0("core/", names(out))                     # Kobo writes group paths
out[["_uuid"]] <- sprintf("test-%04d", seq_len(nrow(out)))
readr::write_csv(out, args[2], na = "")
message(nrow(out), " records written to ", args[2], "; season total written as basal for ", split_differs, " product records")
