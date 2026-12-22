# 04_prioritize.R
# The Agronomy Prioritization step. For one crop it returns:
#   yield_gap    yield level and gap to the attainable yield, by area
#   drivers      management and site factors ranked by their link with yield
#   constraints  how common each stress is and the yield difference that goes with it
#   stated       what farmers themselves name as the main constraint (rapid form only)
#
# The driver ranking is a random forest on plot-level yield. For each
# management factor it estimates the average yield change if every plot moved
# to the best commonly observed level, holding everything else as recorded.
# These are associations in survey data, not experimental effects.

suppressPackageStartupMessages({
  library(dplyr)
  library(ranger)
})

# variable, label, kind ("management" can be changed by the farmer; "context" cannot)
PREDICTORS <- tibble::tribble(
  ~variable,            ~label,                                   ~kind,
  "sowing_dev_days",    "Sowing or transplanting date (days from state median)", "management",
  "n_rate",            "Nitrogen rate (kg N/ha)",                "management",
  "p_rate",         "Phosphorus rate (kg P2O5/ha)",           "management",
  "k_rate",          "Potassium rate (kg K2O/ha)",             "management",
  "zinc_applied",       "Zinc sulphate applied",                  "management",
  "fym_applied",        "Farmyard manure applied",                "management",
  "irrigations",        "Number of irrigations",                  "management",
  "variety_type",       "Variety type",                           "management",
  "establishment",      "Crop establishment method",              "management",
  "seed_rate_kg_ha",    "Seed rate (kg/ha)",                      "management",
  "seed_source",        "Seed source",                            "management",
  "herbicide_applied",  "Herbicide applied",                      "management",
  "manual_weedings",    "Number of manual weedings",              "management",
  "insecticide_applied", "Insecticide applied",                   "management",
  "pesticide_applied",  "Fungicide or other pesticide applied",   "management",
  "previous_crop",      "Previous crop",                          "management",
  "soil_texture",       "Soil texture",                           "context",
  "drainage_class",     "Land type (drainage class)",             "context",
  "soil_perception",    "Farmer's rating of soil quality",        "context",
  "access_to_irrgation", "Access to irrigation",                  "context",
  "surveyed_plot_ha",       "Plot size (ha)",                         "context",
  "edu",                "Farmer's education",                     "context",
  "sex",                "Farmer's gender",                        "context",
  "c_drought",          "Drought stress reported",                "context",
  "c_flood",            "Flood stress reported",                  "context",
  "ADM1",               "State or province",                      "context",
  "harvest_year",       "Harvest year",                           "context",
  "latitude",           "Latitude",                               "context",
  "longitude",          "Longitude",                              "context"
)

CONSTRAINTS <- c(c_drought = "Drought stress", c_flood = "Flood stress", c_weeds_high = "High weed pressure",
                 c_insects_high = "High insect damage", c_disease_high = "High disease damage",
                 c_lodging = "Lodging on 20% or more of the plot")

lump_rare <- function(x, min_share = 0.03) {
  x <- as.character(x)
  tab <- prop.table(table(x))
  rare <- names(tab)[tab < min_share]
  x[x %in% rare] <- "Other (rare)"
  x
}

fmt_level <- function(v) if (is.numeric(v)) format(round(v, 1), nsmall = 0, trim = TRUE) else as.character(v)

yield_gap_table <- function(d, by, min_n) {
  d %>%
    filter(!is.na(yield_lp_t_ha), !is.na(.data[[by]])) %>%
    group_by(area = .data[[by]]) %>%
    summarise(n = n(), mean_yield = mean(yield_lp_t_ha), median_yield = median(yield_lp_t_ha),
              attainable_yield = unname(quantile(yield_lp_t_ha, 0.9)), .groups = "drop") %>%
    filter(n >= min_n) %>%
    mutate(yield_gap = attainable_yield - mean_yield,
           yield_gap_pct = 100 * yield_gap / attainable_yield) %>%
    arrange(desc(yield_gap))
}

constraint_table <- function(d) {
  out <- lapply(names(CONSTRAINTS), function(v) {
    x <- d[[v]]
    ok <- !is.na(x) & !is.na(d$yield_lp_t_ha) & !is.na(d$ADM2)
    if (sum(ok) < 50 || length(unique(x[ok])) < 2) return(NULL)
    dd <- data.frame(y = d$yield_lp_t_ha[ok], x = as.numeric(x[ok]), a = factor(d$ADM2[ok]))
    # difference within the same district, so areas with more stress and
    # lower yields for other reasons do not drive the estimate
    dd$y_dm <- dd$y - ave(dd$y, dd$a)
    dd$x_dm <- dd$x - ave(dd$x, dd$a)
    fit <- summary(lm(y_dm ~ 0 + x_dm, data = dd))$coefficients
    tibble::tibble(constraint = CONSTRAINTS[[v]], n = sum(ok), share_affected_pct = 100 * mean(dd$x),
                   yield_difference_t_ha = fit[1, 1], std_error = fit[1, 2])
  })
  res <- bind_rows(out)
  if (!nrow(res)) return(res)
  res %>%
    mutate(mean_loss_per_plot_t_ha = pmax(0, -yield_difference_t_ha) * share_affected_pct / 100) %>%
    arrange(desc(mean_loss_per_plot_t_ha))
}

stated_table <- function(d, v) {
  if (!v %in% names(d) || all(is.na(d[[v]]))) return(NULL)
  d %>% filter(!is.na(.data[[v]])) %>% count(answer = .data[[v]], name = "n") %>%
    mutate(share_pct = 100 * n / sum(n)) %>% arrange(desc(n))
}

# Plots with a yield and the predictors usable for a model: predictors less than
# half recorded or constant are dropped, missing numbers take the median and
# missing categories become "Not recorded". Shared by the driver ranking and
# the minimum variable sets (04b_minimum.R).
prep_model_data <- function(d, vars) {
  vars <- vars[vars %in% names(d)]
  m <- d[!is.na(d$yield_lp_t_ha), c("yield_lp_t_ha", vars)]
  keep <- vapply(vars, function(v) sum(!is.na(m[[v]])) >= 0.5 * nrow(m) && length(unique(na.omit(m[[v]]))) > 1, logical(1))
  dropped <- vars[!keep]
  vars <- vars[keep]
  imputed <- c()
  for (v in vars) {
    x <- m[[v]]
    if (is.logical(x)) x <- ifelse(x, "yes", "no")
    if (is.numeric(x)) {
      if (anyNA(x)) { imputed[v] <- sum(is.na(x)); x[is.na(x)] <- median(x, na.rm = TRUE) }
    } else {
      x <- lump_rare(x)
      if (anyNA(x)) { imputed[v] <- sum(is.na(x)); x[is.na(x)] <- "Not recorded" }
      x <- factor(x)
    }
    m[[v]] <- x
  }
  list(m = m[, c("yield_lp_t_ha", vars)], vars = vars, dropped = dropped, imputed = imputed)
}

driver_table <- function(d, seed = 2026, pd_sample = 500) {
  pm <- prep_model_data(d, PREDICTORS$variable)
  m <- pm$m; vars <- pm$vars; dropped <- pm$dropped; imputed <- pm$imputed
  set.seed(seed)
  rf <- ranger(yield_lp_t_ha ~ ., data = m, num.trees = 500, importance = "permutation",
               respect.unordered.factors = "order", min.node.size = 10, seed = seed)

  s <- m[sample(nrow(m), min(pd_sample, nrow(m))), ]
  base <- mean(predict(rf, s)$predictions)
  rows <- lapply(vars, function(v) {
    info <- PREDICTORS[PREDICTORS$variable == v, ]
    x <- m[[v]]
    row <- tibble::tibble(variable = v, factor = info$label, kind = info$kind,
                          importance = unname(rf$variable.importance[[v]]),
                          typical_level = NA_character_, best_level = NA_character_,
                          expected_gain_t_ha = NA_real_, share_at_best_pct = NA_real_)
    if (info$kind != "management") return(row)
    if (is.numeric(x)) {
      grid <- unique(unname(quantile(x, c(0.1, 0.25, 0.5, 0.75, 0.9))))
      row$typical_level <- fmt_level(median(x))
    } else {
      grid <- setdiff(levels(x), c("Not recorded", "Other (rare)", "Other"))
      row$typical_level <- names(which.max(table(x)))
    }
    if (length(grid) < 2) return(row)
    pd <- vapply(grid, function(g) {
      s2 <- s
      s2[[v]] <- if (is.numeric(x)) g else factor(g, levels = levels(x))
      mean(predict(rf, s2)$predictions)
    }, numeric(1))
    best <- grid[which.max(pd)]
    row$best_level <- fmt_level(best)
    row$expected_gain_t_ha <- max(pd) - base
    row$share_at_best_pct <- if (is.numeric(x)) {
      # share of plots already on the favourable side of the median
      100 * mean(if (best >= median(x)) x >= best else x <= best)
    } else 100 * mean(x == best)
    row
  })
  res <- bind_rows(rows) %>% arrange(desc(kind == "management"), desc(expected_gain_t_ha))
  list(table = res,
       model = list(n = nrow(m), r_squared_oob = rf$r.squared, rmse_oob = sqrt(rf$prediction.error),
                    mean_yield = mean(m$yield_lp_t_ha), predictors_used = vars, predictors_dropped = dropped,
                    values_imputed = as.list(imputed)))
}

# Farmer-reported yield against crop-cut yield on the plots that have both.
crop_cut_table <- function(d) {
  if (!"yield_cropcut_t_ha" %in% names(d)) return(NULL)
  ok <- !is.na(d$yield_cropcut_t_ha) & !is.na(d$yield_lp_t_ha)
  if (sum(ok) < 30) return(NULL)
  r <- d$yield_lp_t_ha[ok]; cc <- d$yield_cropcut_t_ha[ok]
  list(n = sum(ok), mean_reported_t_ha = mean(r), mean_crop_cut_t_ha = mean(cc), mean_difference_t_ha = mean(r - cc),
       correlation = if (sd(r) > 0 && sd(cc) > 0) cor(r, cc) else NA_real_,
       note = "Difference is reported minus crop-cut yield on the same plots. All other results use reported yield.")
}

lcas_prioritize <- function(d, crop, min_n = 100, min_n_area = 30, minimum = TRUE) {
  dc <- d[!is.na(d$crop_name) & d$crop_name == crop, ]
  n_yield <- sum(!is.na(dc$yield_lp_t_ha))
  if (n_yield < min_n) {
    return(list(crop = crop, n = nrow(dc), n_with_yield = n_yield, skipped = TRUE,
                reason = sprintf("only %d plots with a valid yield; %d needed", n_yield, min_n)))
  }
  drv <- driver_table(dc)
  list(
    crop = crop, n = nrow(dc), n_with_yield = n_yield, skipped = FALSE,
    yield_overall = list(mean = mean(dc$yield_lp_t_ha, na.rm = TRUE), median = median(dc$yield_lp_t_ha, na.rm = TRUE),
                         p10 = unname(quantile(dc$yield_lp_t_ha, 0.1, na.rm = TRUE)),
                         p90 = unname(quantile(dc$yield_lp_t_ha, 0.9, na.rm = TRUE))),
    yield_gap_by_state = yield_gap_table(dc, "ADM1", min_n_area),
    yield_gap_by_district = yield_gap_table(dc, "ADM2", min_n_area),
    drivers = drv$table, model = drv$model,
    constraints = constraint_table(dc),
    crop_cut = crop_cut_table(dc),
    stated_constraint = stated_table(dc, "apt_main_constraint"),
    stated_support = stated_table(dc, "apt_support_wanted"),
    minimum_sets = if (minimum) minimum_sets(dc) else NULL
  )
}
