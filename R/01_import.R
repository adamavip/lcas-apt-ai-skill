# 01_import.R
# Read survey data and return one data frame that uses the variable names of
# the pipeline's data dictionary, which are the LCAS standard names. Three
# layouts are understood:
#   standard    an export of the LCAS-APT standard XLSForm template, of a form
#               built from its modules, or of the rapid form in form/
#   harmonized  a public LCAS harmonized file (e.g. india_rice_17_18.csv)
#   protocol    a form that uses the variable names printed in the tables of
#               the LCAS-APT Protocol Version 1
# Exports can come from KoboToolbox or ODK Central, as csv or xlsx.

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

`%|na|%` <- function(a, b) if (length(a) != 1 || is.na(a)) b else unname(a)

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

# Bring the plot GPS point to latitude, longitude, altitude and accuracy.
# The standard template names the geopoint "longitude"; the rapid form "gps".
split_gps <- function(d) {
  to_num <- function(x) suppressWarnings(as.numeric(as.character(x)))
  for (base in c("gps", "longitude")) {
    if (!base %in% names(d)) next
    x <- as.character(d[[base]])
    if (!any(str_detect(x, "\\S\\s+\\S"), na.rm = TRUE)) next      # a plain number, not a geopoint
    parts <- str_split_fixed(str_squish(x), " ", 4)
    d$latitude  <- to_num(parts[, 1])
    d$longitude <- to_num(parts[, 2])
    d$altitude  <- to_num(parts[, 3])
    d$accuracy  <- to_num(parts[, 4])
    return(d)
  }
  # KoboToolbox (_gps_latitude) and ODK Central (gps-Latitude) write one column per part
  for (base in c("gps", "longitude")) {
    for (v in c("latitude", "longitude", "altitude")) {
      alt <- intersect(c(paste0("_", base, "_", v), paste0(base, "-", str_to_title(v))), names(d))
      if (length(alt) && (!v %in% names(d) || all(is.na(d[[v]])))) d[[v]] <- to_num(d[[alt[1]]])
    }
    alt <- intersect(c(paste0("_", base, "_precision"), paste0(base, "-Accuracy")), names(d))
    if (length(alt) && !"accuracy" %in% names(d)) d$accuracy <- to_num(d[[alt[1]]])
  }
  d
}

FERT_PRODUCTS <- c("urea", "dap", "npk", "npks", "mop", "ssp", "tsp", "znso4")

# Season total per fertilizer product. Where the file holds each application
# (planting and three top-dressings), the total is their sum; a stored total
# is used only when no application is recorded. Differences are logged.
fert_totals <- function(d, note) {
  to_num <- function(x) suppressWarnings(as.numeric(as.character(x)))
  for (f in FERT_PRODUCTS) {
    tot <- paste0("total_", f, "_applied")
    parts <- intersect(c(paste0("amt_", f, "_basal"), paste0("td", 1:3, "_amt_", f)), names(d))
    stored <- if (tot %in% names(d)) to_num(d[[tot]]) else rep(NA_real_, nrow(d))
    if (length(parts)) {
      m <- matrix(unlist(lapply(d[parts], to_num)), nrow = nrow(d))
      has <- rowSums(!is.na(m)) > 0
      summed <- rowSums(m, na.rm = TRUE)
      differ <- has & !is.na(stored) & abs(summed - stored) > 0.01
      if (any(differ)) note("stored fertilizer total differs from the sum of applications", tot, sum(differ), "sum of applications used")
      d[[tot]] <- ifelse(has, summed, stored)
    } else if (tot %in% names(d)) {
      d[[tot]] <- stored
    }
  }
  # the standard template asks the NPK grade as three numbers
  if (all(c("grade_N", "grade_P", "grade_K") %in% names(d))) {
    g <- cbind(to_num(d$grade_N), to_num(d$grade_P), to_num(d$grade_K))
    built <- ifelse(rowSums(is.na(g)) > 0, NA, sprintf("%s_%s_%s", g[, 1], g[, 2], g[, 3]))
    d$grade_npk <- if ("grade_npk" %in% names(d)) ifelse(is.na(d$grade_npk), built, as.character(d$grade_npk)) else built
  }
  d
}

# Map the public harmonized LCAS files (e.g. data/india_rice_17_18.csv) onto
# the pipeline schema. Only renames and re-codes; no values are invented.
map_harmonized <- function(d) {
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

# ---- LCAS-APT Protocol Version 1 -------------------------------------------
# Protocol name (lower case) -> pipeline name. The protocol document does not
# spell names in a consistent case, so matching ignores case.
PROTOCOL_RENAMES <- c(
  gender = "sex", cultivated_cropland = "total_cultivated_land", crop_cultivated_cropland = "total_crop_cult_area",
  adm0 = "country", lp_area = "surveyed_plot", lp_ownership = "ownership", lp_soil_texture = "soil_texture",
  lp_soil_quality = "soil_perception", lp_drainage_class = "drainage_class", lp_prev_crop = "previous_crop",
  planting_date = "planting_date_dsr", irr_applied = "irrigation_done", irr_source = "source_of_irrigation",
  irr_number = "irrigation_times", herb_number = "herbicide_times_applied", weeding_number = "manual_weeding_times",
  insecticide_apply = "insecticide_applied", pesticide_apply = "pesticide_applied",
  yield_5year_compare = "production_compare_5_years", farm_gate_price = "avg_farm_gate_price"
)
# Protocol product -> pipeline product.
PROTOCOL_FERT <- c(urea = "urea", dap = "dap", npk = "npk", npks = "npks", mop = "mop", ssp = "ssp", tsp = "tsp", zinc = "znso4")
ACRE_IN_HA <- 0.404686

# Map a form that uses the names in the Protocol v1 tables onto the pipeline schema.
# Renames, sums and unit conversions only. Each assumption goes to the QC log.
map_protocol <- function(d, crop = NULL) {
  log <- list()
  note <- function(check, variable, n, action) {
    log[[length(log) + 1]] <<- tibble::tibble(check = check, variable = variable, n_records = as.integer(n), action = action)
  }
  n <- nrow(d)
  src <- d
  low <- tolower(names(src))
  has <- function(v) tolower(v) %in% low
  get <- function(v) src[[which(low == tolower(v))[1]]]
  num <- function(v) suppressWarnings(as.numeric(as.character(get(v))))
  yes_no <- function(x) {
    x <- tolower(str_squish(as.character(x)))
    ifelse(x %in% c("yes", "y", "1", "true"), "yes", ifelse(x %in% c("no", "n", "0", "false"), "no", NA))
  }

  out <- list()
  # 1. variables that only change name
  for (p in names(PROTOCOL_RENAMES)) if (has(p)) out[[PROTOCOL_RENAMES[[p]]]] <- get(p)
  # 2. variables with the same name, whatever their case in the file
  same <- c("edu", "llu", "ADM1", "ADM2", "latitude", "longitude", "variety_name", "variety_type", "ce_method",
            "seed_amount", "seed_source", "fym_applied", "drought_severity", "flood_severity", "insect_severity",
            "disease_severity", "lodging_perc", "harvest_date", "harvest_method", "consent", "UID", "_uuid",
            "collection_date", "survey_season")
  for (v in same) if (has(v)) out[[v]] <- get(v)
  if (!length(out)) stop("No LCAS-APT Protocol v1 variables found in the file")
  d <- as.data.frame(out, check.names = FALSE, stringsAsFactors = FALSE)

  # 3. village: the protocol's ADM3 is the pipeline's ADM4
  if (has("ADM3")) d$ADM4 <- get("ADM3")

  # 4. crop
  crop_col <- intersect(c("survey_crop", "surveycrop", "crop_name", "crop"), low)
  if (length(crop_col)) {
    d$crop_name <- str_to_title(str_squish(as.character(get(crop_col[1]))))
  } else if (!is.null(crop)) {
    d$crop_name <- str_to_title(crop)
    note("no crop variable in file", "crop_name", n, sprintf("set to '%s' from --crop", str_to_title(crop)))
  } else {
    stop("The file has no crop variable (survey_crop). Give the crop with --crop, e.g. --crop Rice")
  }

  # 5. area: the protocol records local units per standard unit, the pipeline per acre
  if (has("llu_to_slu")) {
    slu <- if (has("slu")) tolower(str_squish(as.character(get("slu")))) else rep(NA_character_, n)
    acre <- !is.na(slu) & str_detect(slu, "acre")
    known <- acre | (!is.na(slu) & str_detect(slu, "^ha$|hect"))
    if (any(!known)) note("standard land unit not given or not recognised", "slu", sum(!known), "hectare assumed")
    d$local_to_acre <- num("llu_to_slu") * ifelse(acre, 1, ACRE_IN_HA)
  }

  # 6. production: kilograms in the protocol, quintals in the pipeline
  if (has("lp_production")) {
    d$total_production_lp <- num("lp_production") / 100
    note("production converted", "lp_production", n, "kilograms to quintals")
  }

  # 7. fertilizer: season total per product from basal and three top-dressings
  for (p in unique(PROTOCOL_FERT)) {
    cols <- unlist(lapply(names(PROTOCOL_FERT)[PROTOCOL_FERT == p], function(q) paste0(q, c("_basal", "_td1", "_td2", "_td3"))))
    cols <- cols[vapply(cols, has, logical(1))]
    if (length(cols)) {
      m <- sapply(cols, num)
      if (is.null(dim(m))) m <- matrix(m, nrow = n)
      d[[paste0("total_", p, "_applied")]] <- rowSums(m, na.rm = TRUE)
    }
  }
  if (any(vapply(c("gypsum_basal", "gypsum_td1"), has, logical(1)))) note("gypsum not used", "gypsum_*", n, "no N, P or K; left out")
  if (all(vapply(c("grade_n", "grade_p", "grade_k"), has, logical(1)))) {
    g <- cbind(num("grade_n"), num("grade_p"), num("grade_k"))
    d$grade_npk <- ifelse(rowSums(is.na(g)) > 0, NA, sprintf("%s_%s_%s", g[, 1], g[, 2], g[, 3]))
  }
  d$apply_minfert <- if (has("fert_app_number")) ifelse(is.na(num("fert_app_number")), NA, ifelse(num("fert_app_number") > 0, "yes", "no")) else NA

  # 8. yes/no answers and severity levels in the pipeline's spelling
  for (v in intersect(c("irrigation_done", "fym_applied", "insecticide_applied", "pesticide_applied", "consent"), names(d))) {
    d[[v]] <- yes_no(d[[v]])
  }
  if (!"consent" %in% names(d)) {
    d$consent <- "yes"
    note("no consent variable in file", "consent", n, "all records treated as consenting")
  }
  for (v in intersect(c("drought_severity", "flood_severity", "insect_severity", "disease_severity"), names(d))) {
    x <- str_squish(as.character(d[[v]]))
    lev <- str_detect(x, regex("^(none|low|medium|high)$", ignore_case = TRUE))
    d[[v]] <- ifelse(!is.na(lev) & lev, str_to_title(x), x)
  }
  # The protocol asks for severity only. "None" is read as no stress.
  for (s in list(c("face_drought", "drought_severity"), c("flood_stress", "flood_severity"))) {
    if (!s[2] %in% names(d)) next
    sev <- d[[s[2]]]
    none <- !is.na(sev) & str_detect(sev, regex("^(none|no|0|nil)$", ignore_case = TRUE))
    d[[s[1]]] <- ifelse(is.na(sev), NA, ifelse(none, "no", "yes"))
    d[[s[2]]] <- ifelse(none, NA, sev)
  }
  if ("herbicide_times_applied" %in% names(d)) {
    h <- suppressWarnings(as.numeric(as.character(d$herbicide_times_applied)))
    d$herbicide_applied <- ifelse(is.na(h), NA, ifelse(h > 0, "yes", "no"))
  }
  attr(d, "import_log") <- dplyr::bind_rows(log)
  d
}

# Guess the layout from the column names.
detect_format <- function(nm) {
  low <- tolower(sub("^.*[/:]", "", nm))
  if (any(c("lp_area", "lp_production", "llu_to_slu") %in% low)) return("protocol")
  if ("adm_1" %in% low) return("harmonized")
  "standard"
}

lcas_import <- function(path, legacy = FALSE, format = NULL, crop = NULL) {
  d <- read_any(path)
  # KoboToolbox prefixes columns with the group path ("harvest/harvest_date").
  names(d) <- sub("^.*[/:]", "", names(d))
  d <- d[, !duplicated(names(d)), drop = FALSE]
  if (is.null(format) || format == "auto") format <- if (legacy) "harmonized" else detect_format(names(d))
  format <- c(legacy = "harmonized", rapid = "standard")[format] %|na|% format
  log <- list()
  note <- function(check, variable, n, action) {
    log[[length(log) + 1]] <<- tibble::tibble(check = check, variable = variable, n_records = as.integer(n), action = action)
  }
  if (format == "harmonized") d <- map_harmonized(d)
  if (format == "protocol") {
    d <- map_protocol(d, crop)
    log <- list(attr(d, "import_log"))
  } else {
    d <- fert_totals(d, note)
  }
  import_log <- dplyr::bind_rows(log)
  if (!nrow(import_log)) import_log <- NULL
  d <- split_gps(d)
  if (!"UID" %in% names(d) || all(is.na(d$UID))) {
    d$UID <- if ("_uuid" %in% names(d)) d[["_uuid"]] else sprintf("row_%06d", seq_len(nrow(d)))
  }
  for (v in intersect(c("seeding_sowing_trans_date", "harvest_date", "planting_date_dsr", "collection_date"), names(d))) {
    d[[v]] <- parse_date_any(d[[v]])
  }
  if (!"seeding_sowing_trans_date" %in% names(d) && "planting_date_dsr" %in% names(d)) {
    d$seeding_sowing_trans_date <- d$planting_date_dsr
  }
  if (!"harvest_year" %in% names(d) && "harvest_date" %in% names(d)) {
    d$harvest_year <- as.integer(format(d$harvest_date, "%Y"))
  }
  d <- tibble::as_tibble(d)
  attr(d, "source_format") <- format
  attr(d, "import_log") <- import_log
  d
}
