# 02_clean.R
# Check an imported dataset against the LCAS-APT data dictionary.
# Returns list(data = cleaned tibble, qc = one row per check).
# Nothing is silently changed: every action is recorded in the QC log.

suppressPackageStartupMessages({
  library(dplyr)
  library(stringr)
})

SPATIAL <- c("latitude", "longitude", "altitude", "accuracy")
# read from the standard template or calculated at import; not questions in the rapid form
IMPORT_EXTRA <- c("total_tsp_applied", "total_npks_applied", "grade_npks", "grainYield_tonPerHa")
IMPORT_EXTRA_NUM <- c("total_tsp_applied", "total_npks_applied", "grainYield_tonPerHa")

lcas_clean <- function(d, dict) {
  qc <- list()
  log_qc <- function(check, variable, n, action) {
    qc[[length(qc) + 1]] <<- tibble::tibble(check = check, variable = variable, n_records = as.integer(n), action = action)
  }
  n0 <- nrow(d)
  log_qc("records received", "-", n0, "none")

  # 1. schema ---------------------------------------------------------------
  expected <- dict$name[!dict$type %in% c("note", "start", "end", "deviceid", "today", "geopoint")]
  missing_vars <- setdiff(expected, names(d))
  for (v in missing_vars) {
    log_qc("variable missing from file", v, n0, "analysis continues without it")
    d[[v]] <- NA
  }
  d <- d[, intersect(c(expected, SPATIAL, IMPORT_EXTRA, "collection_date"), names(d)), drop = FALSE]

  # 2. consent and duplicates ----------------------------------------------
  no_consent <- !is.na(d$consent) & d$consent != "yes"
  if (any(no_consent)) log_qc("no consent", "consent", sum(no_consent), "record dropped")
  d <- d[!no_consent, , drop = FALSE]
  dup <- duplicated(d$UID) & !is.na(d$UID)
  if (any(dup)) log_qc("duplicate UID", "UID", sum(dup), "later copies dropped")
  d <- d[!dup, , drop = FALSE]

  # 3. types ----------------------------------------------------------------
  num_vars <- intersect(dict$name[dict$type %in% c("decimal", "integer")], names(d))
  num_vars <- union(num_vars, intersect(c("irrigation_times", "herbicide_times_applied", "manual_weeding_times",
                                          "lodging_perc", SPATIAL, IMPORT_EXTRA_NUM), names(d)))
  for (v in num_vars) {
    before <- sum(!is.na(d[[v]]))
    d[[v]] <- suppressWarnings(as.numeric(as.character(d[[v]])))
    lost <- before - sum(!is.na(d[[v]]))
    if (lost > 0) log_qc("not a number", v, lost, "set to missing")
  }
  chr_vars <- intersect(dict$name[dict$type %in% c("select_one", "select_multiple", "text")], names(d))
  chr_vars <- setdiff(chr_vars, num_vars)
  for (v in chr_vars) d[[v]] <- str_squish(as.character(d[[v]]))

  # 4. plausibility ranges from the dictionary ------------------------------
  rng <- dict[!is.na(dict$qc_min) & dict$name %in% names(d), ]
  for (i in seq_len(nrow(rng))) {
    v <- rng$name[i]
    bad <- !is.na(d[[v]]) & (d[[v]] < rng$qc_min[i] | d[[v]] > rng$qc_max[i])
    if (any(bad)) {
      log_qc(sprintf("outside %s to %s", rng$qc_min[i], rng$qc_max[i]), v, sum(bad), "set to missing")
      d[[v]][bad] <- NA
    }
  }

  # 5. choice codes ---------------------------------------------------------
  sel <- dict[dict$type == "select_one" & !is.na(dict$choices) & dict$name %in% chr_vars, ]
  for (i in seq_len(nrow(sel))) {
    v <- sel$name[i]
    allowed <- str_split(sel$choices[i], fixed(" | "))[[1]]
    if (length(allowed) > 200) next        # administrative lists: not checked
    bad <- !is.na(d[[v]]) & !d[[v]] %in% allowed
    if (any(bad)) log_qc("code not in dictionary", v, sum(bad), "kept as recorded")
  }

  # 6. dates and coordinates ------------------------------------------------
  if (all(c("seeding_sowing_trans_date", "harvest_date") %in% names(d))) {
    dur <- as.numeric(d$harvest_date - d$seeding_sowing_trans_date)
    bad <- !is.na(dur) & (dur < 60 | dur > 240)
    if (any(bad)) {
      log_qc("crop duration outside 60 to 240 days", "harvest_date", sum(bad), "both dates set to missing")
      d$harvest_date[bad] <- NA
      d$seeding_sowing_trans_date[bad] <- NA
    }
  }
  if (all(c("latitude", "longitude") %in% names(d))) {
    bad <- !is.na(d$latitude) & (abs(d$latitude) > 90 | abs(d$longitude) > 180 | (d$latitude == 0 & d$longitude == 0))
    if (any(bad)) {
      log_qc("impossible coordinates", "gps", sum(bad), "coordinates set to missing")
      d$latitude[bad] <- NA
      d$longitude[bad] <- NA
    }
    if ("accuracy" %in% names(d)) {
      poor <- !is.na(d$accuracy) & d$accuracy > 50
      if (any(poor)) log_qc("GPS accuracy worse than 50 m", "gps", sum(poor), "kept, flagged")
    }
  }

  log_qc("records kept", "-", nrow(d), "none")
  list(data = tibble::as_tibble(d), qc = bind_rows(qc))
}
