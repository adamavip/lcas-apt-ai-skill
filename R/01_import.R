# 01_import.R
# Read an LCAS-APT export (KoboToolbox / ODK Central, csv or xlsx) or a legacy
# LCAS harmonized file, and return one data frame that uses the variable names
# of the LCAS-APT data dictionary.

suppressPackageStartupMessages({
  library(readr)
  library(dplyr)
  library(stringr)
})

read_any <- function(path) {
  ext <- tolower(tools::file_ext(path))
  if (ext %in% c("xlsx", "xls")) {
    as.data.frame(readxl::read_excel(path, guess_max = 1e5), check.names = FALSE)
  } else {
    as.data.frame(
      readr::read_csv(path, guess_max = 1e5, show_col_types = FALSE, name_repair = "minimal",
                      locale = readr::locale(encoding = "latin1")),
      check.names = FALSE
    )
  }
}

parse_date_any <- function(x) {
  if (inherits(x, "Date")) return(x)
  if (inherits(x, "POSIXt")) return(as.Date(x))
  x <- str_squish(as.character(x))
  out <- rep(as.Date(NA), length(x))
  # the pattern decides the format, so "19-06-2017" is never read as year 19
  formats <- c("^\\d{4}-\\d{1,2}-\\d{1,2}" = "%Y-%m-%d", "^\\d{1,2}-\\d{1,2}-\\d{4}$" = "%d-%m-%Y",
               "^\\d{1,2}/\\d{1,2}/\\d{4}$" = "%d/%m/%Y", "^\\d{1,2}-[A-Za-z]{3}-\\d{4}$" = "%d-%b-%Y",
               "^\\d{1,2}-[A-Za-z]{3}-\\d{2}$" = "%d-%b-%y")
  for (p in names(formats)) {
    hit <- !is.na(x) & str_detect(x, p)
    out[hit] <- suppressWarnings(as.Date(substr(x[hit], 1, 11), format = formats[[p]]))
  }
  out
}

# Split an ODK geopoint ("lat lon alt acc") into the four harmonized columns.
split_gps <- function(d) {
  if ("gps" %in% names(d) && !all(c("latitude", "longitude") %in% names(d))) {
    parts <- str_split_fixed(as.character(d$gps), "\\s+", 4)
    suppressWarnings({
      d$latitude  <- as.numeric(parts[, 1])
      d$longitude <- as.numeric(parts[, 2])
      d$altitude  <- as.numeric(parts[, 3])
      d$accuracy  <- as.numeric(parts[, 4])
    })
  }
  d
}

# Map the public harmonized LCAS files (e.g. data/india_rice_17_18.csv) onto
# the lean schema. Only renames and re-codes; no values are invented.
map_legacy <- function(d) {
  ren <- c(ADM1 = "adm_1", ADM2 = "adm_2", ADM3 = "adm_3", ADM4 = "adm_4",
           seeding_sowing_trans_date = "transplanting_date")
  for (new in names(ren)) if (ren[[new]] %in% names(d) && !new %in% names(d)) d[[new]] <- d[[ren[[new]]]]

  if (!"UID" %in% names(d)) d$UID <- sprintf("legacy_%06d", seq_len(nrow(d)))
  if ("Year" %in% names(d)) d$harvest_year <- ifelse(is.na(d$harvest_year), d$Year, d$harvest_year)
  if ("Crop" %in% names(d)) d$crop_name <- d$Crop
  d$consent <- "yes"                      # public files contain consenting households only
  d$country[is.na(d$country)] <- "India"  # the 2017-18 rice file is India only

  # In the legacy rice form, dry_field held the land type (Upland ... VeryLowLand).
  if ("dry_field" %in% names(d) && !"drainage_class" %in% names(d)) d$drainage_class <- d$dry_field

  # Season totals: use the stored total, otherwise add basal + three top-dressings.
  for (f in c("urea", "dap", "npk", "mop", "ssp", "znso4")) {
    tot <- paste0("total_", f, "_applied")
    parts <- intersect(c(paste0("amt_", f, "_basal"), paste0("td", 1:3, "_amt_", f)), names(d))
    summed <- if (length(parts)) rowSums(sapply(d[parts], function(v) suppressWarnings(as.numeric(v))), na.rm = TRUE) else NA_real_
    if (!tot %in% names(d)) d[[tot]] <- NA_real_
    d[[tot]] <- ifelse(is.na(d[[tot]]), summed, d[[tot]])
  }

  yes_no <- function(cond) ifelse(cond, "yes", "no")
  d$herbicide_applied <- yes_no(!is.na(d$herbicide_times_applied) & d$herbicide_times_applied > 0)
  d$irrigation_done   <- yes_no(!is.na(d$irrigation_times) & d$irrigation_times > 0)
  # Legacy files have no yes/no stress question: severity "None" means no stress,
  # a blank severity means the question was not answered.
  for (s in list(c("face_drought", "drought_severity"), c("flood_stress", "flood_severity"))) {
    sev <- d[[s[2]]]
    d[[s[1]]] <- ifelse(is.na(sev), NA, ifelse(sev == "None", "no", "yes"))
    d[[s[2]]] <- ifelse(!is.na(sev) & sev == "None", NA, sev)
  }
  d
}

lcas_import <- function(path, legacy = FALSE) {
  d <- read_any(path)
  # KoboToolbox prefixes columns with the group path ("harvest/harvest_date").
  names(d) <- sub("^.*[/:]", "", names(d))
  d <- d[, !duplicated(names(d)), drop = FALSE]
  if (legacy) d <- map_legacy(d)
  d <- split_gps(d)
  # Kobo also exports _gps_latitude etc.
  for (v in c("latitude", "longitude", "altitude")) {
    alt <- paste0("_gps_", v)
    if (!v %in% names(d) && alt %in% names(d)) d[[v]] <- d[[alt]]
  }
  if ("_gps_precision" %in% names(d) && !"accuracy" %in% names(d)) d$accuracy <- d[["_gps_precision"]]
  if (!"UID" %in% names(d) || all(is.na(d$UID))) {
    d$UID <- if ("_uuid" %in% names(d)) d[["_uuid"]] else sprintf("row_%06d", seq_len(nrow(d)))
  }
  for (v in intersect(c("seeding_sowing_trans_date", "harvest_date", "planting_date_dsr", "collection_date"), names(d))) {
    d[[v]] <- parse_date_any(d[[v]])
  }
  if (!"seeding_sowing_trans_date" %in% names(d) && "planting_date_dsr" %in% names(d)) {
    d$seeding_sowing_trans_date <- d$planting_date_dsr
  }
  tibble::as_tibble(d)
}
