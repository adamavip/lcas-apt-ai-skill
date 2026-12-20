# 03_derive.R
# Add the calculated variables used for prioritization: area, yield, nutrient
# rates, timing and simple management indicators.

suppressPackageStartupMessages({
  library(dplyr)
  library(stringr)
})

ACRE_TO_HA <- 0.404686
# plausible plot-level grain yield, t/ha (self-reported)
YIELD_LIMITS <- list(Rice = c(0.3, 12), Wheat = c(0.3, 9), Maize = c(0.3, 14))

# nutrient content of products, fraction of product weight (N, P2O5, K2O)
NUTRIENTS <- list(urea = c(0.46, 0, 0), dap = c(0.18, 0.46, 0), mop = c(0, 0, 0.60), ssp = c(0, 0.16, 0))

parse_grade <- function(g) {
  m <- str_match(as.character(g), "(\\d+)[_\\-:. ]+(\\d+)[_\\-:. ]+(\\d+)")
  matrix(suppressWarnings(as.numeric(m[, 2:4])), ncol = 3) / 100
}

lcas_derive <- function(d, qc = NULL) {
  add_qc <- function(check, variable, n, action) {
    qc <<- bind_rows(qc, tibble::tibble(check = check, variable = variable, n_records = as.integer(n), action = action))
  }
  z <- function(x) ifelse(is.na(x), 0, x)

  d$plot_area_ha <- d$surveyed_plot / d$local_to_acre * ACRE_TO_HA
  d$yield_t_ha <- (d$total_production_lp * 0.1) / d$plot_area_ha     # 1 quintal = 0.1 t
  d$yield_t_ha[!is.finite(d$yield_t_ha)] <- NA

  lim <- t(sapply(as.character(d$crop_name), function(cr) if (cr %in% names(YIELD_LIMITS)) YIELD_LIMITS[[cr]] else c(0.3, 15)))
  bad <- !is.na(d$yield_t_ha) & (d$yield_t_ha < lim[, 1] | d$yield_t_ha > lim[, 2])
  if (any(bad)) {
    add_qc("yield outside plausible range for the crop", "yield_t_ha", sum(bad), "yield set to missing")
    d$yield_t_ha[bad] <- NA
  }

  # nutrients ---------------------------------------------------------------
  kg <- function(f) z(d[[paste0("total_", f, "_applied")]])
  grade <- parse_grade(d$grade_npk)
  npk_unknown <- kg("npk") > 0 & is.na(grade[, 1])
  if (any(npk_unknown)) {
    add_qc("NPK applied but grade unknown", "grade_npk", sum(npk_unknown), "grade 12:32:16 assumed")
    grade[npk_unknown, ] <- matrix(c(0.12, 0.32, 0.16), nrow = sum(npk_unknown), ncol = 3, byrow = TRUE)
  }
  grade[is.na(grade)] <- 0
  nut <- sapply(1:3, function(j) {
    kg("urea") * NUTRIENTS$urea[j] + kg("dap") * NUTRIENTS$dap[j] + kg("mop") * NUTRIENTS$mop[j] +
      kg("ssp") * NUTRIENTS$ssp[j] + kg("npk") * grade[, j]
  })
  d$n_kg_ha    <- nut[, 1] / d$plot_area_ha
  d$p2o5_kg_ha <- nut[, 2] / d$plot_area_ha
  d$k2o_kg_ha  <- nut[, 3] / d$plot_area_ha
  for (v in c("n_kg_ha", "p2o5_kg_ha", "k2o_kg_ha")) {
    cap <- c(n_kg_ha = 400, p2o5_kg_ha = 250, k2o_kg_ha = 250)[[v]]
    bad <- !is.na(d[[v]]) & d[[v]] > cap
    if (any(bad)) {
      add_qc(sprintf("rate above %s kg/ha", cap), v, sum(bad), "set to missing")
      d[[v]][bad] <- NA
    }
  }
  d$zinc_applied <- ifelse(kg("znso4") > 0, "yes", "no")
  d$fym_applied  <- ifelse(is.na(d$fym_applied), NA, d$fym_applied)

  # timing ------------------------------------------------------------------
  d$sowing_date <- d$seeding_sowing_trans_date
  d$crop_duration_days <- as.numeric(d$harvest_date - d$sowing_date)
  d <- d %>%
    group_by(crop_name, ADM1, harvest_year) %>%
    mutate(sowing_dev_days = as.numeric(sowing_date - median(sowing_date, na.rm = TRUE))) %>%
    ungroup()
  bad <- !is.na(d$sowing_dev_days) & abs(d$sowing_dev_days) > 90
  if (any(bad)) {
    add_qc("sowing more than 90 days from the state median", "sowing_dev_days", sum(bad), "set to missing")
    d$sowing_dev_days[bad] <- NA
  }

  # management indicators ---------------------------------------------------
  d$seed_rate_kg_ha <- d$seed_amount / d$plot_area_ha
  d$seed_rate_kg_ha[!is.na(d$seed_rate_kg_ha) & d$seed_rate_kg_ha > 400] <- NA
  d$irrigations <- ifelse(!is.na(d$irrigation_done) & d$irrigation_done == "no", 0, d$irrigation_times)
  d$herbicide_applied <- ifelse(is.na(d$herbicide_applied) & !is.na(d$herbicide_times_applied),
                                ifelse(d$herbicide_times_applied > 0, "yes", "no"), d$herbicide_applied)
  d$manual_weedings <- d$manual_weeding_times

  # establishment method, simplified to the classes used across crops
  ce <- as.character(d$ce_method)
  d$establishment <- case_when(
    is.na(ce) ~ NA_character_,
    str_detect(ce, regex("line", ignore_case = TRUE)) & str_detect(ce, regex("manual|puddled", ignore_case = TRUE)) ~ "Transplanted in lines",
    str_detect(ce, regex("random|puddled|transplant", ignore_case = TRUE)) ~ "Transplanted, random or machine",
    str_detect(ce, regex("drill|zero|linesowing|line_?sowing", ignore_case = TRUE)) ~ "Drill or line sown",
    str_detect(ce, regex("broadcast|beushen", ignore_case = TRUE)) ~ "Broadcast",
    TRUE ~ "Other"
  )

  # constraint flags --------------------------------------------------------
  high <- function(v) if (v %in% names(d)) ifelse(is.na(d[[v]]), NA, d[[v]] == "High") else NA
  d$c_drought <- ifelse(is.na(d$face_drought), NA, d$face_drought == "yes")
  d$c_flood   <- ifelse(is.na(d$flood_stress), NA, d$flood_stress == "yes")
  d$c_weeds_high   <- high("weed_density")
  d$c_insects_high <- high("insect_severity")
  d$c_disease_high <- high("disease_severity")
  d$c_lodging      <- ifelse(is.na(d$lodging_perc), NA, d$lodging_perc >= 20)

  list(data = d, qc = qc)
}
