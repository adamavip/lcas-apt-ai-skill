# 03b_secondary.R
# Add secondary data to each plot from its GPS point and its season.
#
#   site     population density and elevation, from the LCAS-APT toolbox's own
#            add_secondary_lcas() (R/lcas_toolbox), called unchanged
#   climate  NASA POWER daily point data (power.larc.nasa.gov, community AG,
#            grid of about 0.5 x 0.625 degree). Rainfall, temperature and
#            radiation over each plot's own season, from sowing to harvest, and
#            rainfall in the 30 days before sowing.
#   soil     SoilGrids 2.0 (ISRIC, files.isric.org), 1 km aggregated maps.
#            Topsoil, 0-30 cm, as the depth-weighted mean of the 0-5, 5-15 and
#            15-30 cm layers.
#
# Needs internet. Everything downloaded is kept in a cache folder, so a second
# run on the same plots downloads nothing. Soil needs the R package terra;
# without it only climate is added. If a source cannot be reached, the step
# logs it and the pipeline goes on without those variables.

suppressPackageStartupMessages(library(dplyr))

SECONDARY_VARS <- tibble::tribble(
  ~variable,              ~label,                                              ~kind,     ~unit,
  "geo_population_density", "Population density (2020)",                       "site",    "people/km2",
  "geo_elevation_m",      "Elevation",                                         "site",    "m",
  "clim_rain_presow_mm",  "Rainfall in the 30 days before sowing",             "climate", "mm",
  "clim_rain_mm",         "Season rainfall, sowing to harvest",                "climate", "mm",
  "clim_rain_days",       "Rainy days in the season (1 mm or more)",           "climate", "days",
  "clim_dry_spell_days",  "Longest dry spell in the season (days under 1 mm)", "climate", "days",
  "clim_tmax_mean",       "Mean daily maximum temperature in the season",      "climate", "degrees C",
  "clim_tmin_mean",       "Mean daily minimum temperature in the season",      "climate", "degrees C",
  "clim_heat_days",       "Days above 35 degrees C in the season",             "climate", "days",
  "clim_srad_mean",       "Mean daily solar radiation in the season",          "climate", "MJ/m2/day",
  "clim_gdd",             "Growing degree days in the season, base 10 degrees C", "climate", "degree days",
  "soil_clay_pct",        "Topsoil clay",                                      "soil",    "percent",
  "soil_sand_pct",        "Topsoil sand",                                      "soil",    "percent",
  "soil_soc_g_kg",        "Topsoil organic carbon",                            "soil",    "g/kg",
  "soil_ph",              "Topsoil pH in water",                               "soil",    "pH",
  "soil_n_g_kg",          "Topsoil total nitrogen",                            "soil",    "g/kg",
  "soil_cec_cmol_kg",     "Topsoil cation exchange capacity",                  "soil",    "cmol(c)/kg",
  "soil_bdod_g_cm3",      "Topsoil bulk density",                              "soil",    "g/cm3"
)

POWER_URL <- "https://power.larc.nasa.gov/api/temporal/daily/point"
POWER_PARAMS <- c(rain = "PRECTOTCORR", tmax = "T2M_MAX", tmin = "T2M_MIN", srad = "ALLSKY_SFC_SW_DWN")
SOILGRIDS_URL <- "https://files.isric.org/soilgrids/latest/data_aggregated/1000m"
# SoilGrids property, column name, factor from map units to the units above
SOIL_PROPS <- list(clay = c("soil_clay_pct", 0.1), sand = c("soil_sand_pct", 0.1), soc = c("soil_soc_g_kg", 0.1),
                   phh2o = c("soil_ph", 0.1), nitrogen = c("soil_n_g_kg", 0.01), cec = c("soil_cec_cmol_kg", 0.1),
                   bdod = c("soil_bdod_g_cm3", 0.01))
SOIL_DEPTHS <- c("0-5cm" = 5, "5-15cm" = 10, "15-30cm" = 15)

qc_row <- function(check, variable, n, action) tibble::tibble(check = check, variable = variable, n_records = n, action = action)

# ----------------------------------------------------------------- climate --
# Each plot's season: sowing date to harvest date. Where the harvest date is
# missing or implausible (under 60 or over 240 days after sowing), the season
# ends at the median season length of the other plots.
plot_seasons <- function(d) {
  start <- as.Date(d$sowing_date)
  end <- as.Date(if ("harvest_date" %in% names(d)) d$harvest_date else NA)
  len <- as.numeric(end - start)
  ok <- !is.na(len) & len >= 60 & len <= 240
  typical <- if (sum(ok) >= 30) round(median(len[ok])) else 120
  fixed <- !is.na(start) & !ok
  end[fixed] <- start[fixed] + typical
  list(start = start, end = end, n_end_estimated = sum(fixed), typical_days = typical)
}

power_cell <- function(lat, lon) c(lat = round(lat / 0.5) * 0.5, lon = round(lon / 0.625) * 0.625)

power_fetch <- function(lat, lon, from, to, cache_dir) {
  f <- file.path(cache_dir, sprintf("power_%.3f_%.3f_%s_%s.csv", lat, lon, format(from, "%Y%m%d"), format(to, "%Y%m%d")))
  if (file.exists(f)) return(readr::read_csv(f, show_col_types = FALSE, col_types = "Ddddd"))
  q <- list(parameters = paste(POWER_PARAMS, collapse = ","), community = "AG", longitude = lon, latitude = lat,
            start = format(from, "%Y%m%d"), end = format(to, "%Y%m%d"), format = "JSON")
  for (attempt in 1:3) {
    r <- tryCatch(httr::GET(POWER_URL, query = q, httr::timeout(120)), error = function(e) NULL)
    if (!is.null(r) && httr::status_code(r) == 200) break
    Sys.sleep(5 * attempt)
  }
  if (is.null(r) || httr::status_code(r) != 200) stop("NASA POWER did not answer for ", lat, ", ", lon)
  p <- jsonlite::fromJSON(httr::content(r, "text", encoding = "UTF-8"))$properties$parameter
  days <- names(p[[POWER_PARAMS[1]]])
  out <- tibble::tibble(date = as.Date(days, "%Y%m%d"))
  for (k in names(POWER_PARAMS)) {
    v <- unlist(p[[POWER_PARAMS[[k]]]][days]); v[v <= -999] <- NA
    out[[k]] <- unname(v)
  }
  readr::write_csv(out, f)
  out
}

longest_run <- function(x) { r <- rle(x); if (any(r$values)) max(r$lengths[r$values]) else 0L }

season_climate <- function(w, start, end) {
  pre <- w$rain[w$date >= start - 30 & w$date < start]
  s <- w[w$date >= start & w$date <= end, ]
  if (nrow(s) < 30 || mean(is.na(s$rain)) > 0.2) return(rep(NA_real_, 9))
  tmean <- (s$tmax + s$tmin) / 2
  c(sum(pre, na.rm = TRUE), sum(s$rain, na.rm = TRUE), sum(s$rain >= 1, na.rm = TRUE),
    longest_run(!is.na(s$rain) & s$rain < 1), mean(s$tmax, na.rm = TRUE), mean(s$tmin, na.rm = TRUE),
    sum(s$tmax > 35, na.rm = TRUE), mean(s$srad, na.rm = TRUE), sum(pmax(0, tmean - 10), na.rm = TRUE))
}

add_climate <- function(d, cache_dir) {
  ss <- plot_seasons(d)
  ok <- !is.na(ss$start) & !is.na(d$latitude) & !is.na(d$longitude)
  cells <- t(mapply(power_cell, d$latitude[ok], d$longitude[ok]))
  key <- paste(cells[, "lat"], cells[, "lon"])
  idx <- which(ok)
  vals <- matrix(NA_real_, nrow(d), 9, dimnames = list(NULL, SECONDARY_VARS$variable[SECONDARY_VARS$kind == "climate"]))
  groups <- split(seq_along(idx), key)
  message(sprintf("    climate: %d plots in %d NASA POWER cells", length(idx), length(groups)))
  i <- 0
  for (g in groups) {
    i <- i + 1
    if (i %% 25 == 0) message(sprintf("      %d of %d cells", i, length(groups)))
    rows <- idx[g]
    from <- min(ss$start[rows]) - 30; to <- max(ss$end[rows])
    w <- power_fetch(cells[g[1], "lat"], cells[g[1], "lon"], from, to, cache_dir)
    for (r in rows) vals[r, ] <- season_climate(w, ss$start[r], ss$end[r])
  }
  for (v in colnames(vals)) d[[v]] <- vals[, v]
  n_ok <- sum(!is.na(vals[, 1]))
  qc <- bind_rows(
    qc_row("season end set to the median season length (harvest date missing or implausible)", "harvest_date",
           ss$n_end_estimated, sprintf("%d days after sowing used", ss$typical_days)),
    qc_row("climate added from NASA POWER", "clim_*", n_ok, "season weather from sowing to harvest"),
    qc_row("no climate (no sowing date or GPS point)", "clim_*", nrow(d) - n_ok, "left empty"))
  list(data = d, qc = qc, n_cells = length(groups))
}

# -------------------------------------------------------------------- soil --
add_soil <- function(d, cache_dir) {
  if (!requireNamespace("terra", quietly = TRUE)) stop("the R package terra is needed for soil data")
  pts <- d %>% filter(!is.na(latitude), !is.na(longitude)) %>%
    transmute(lat = round(latitude, 2), lon = round(longitude, 2)) %>% distinct()
  f <- file.path(cache_dir, "soilgrids_points.csv")
  have <- if (file.exists(f)) readr::read_csv(f, show_col_types = FALSE) else NULL
  todo <- if (is.null(have)) pts else anti_join(pts, have, by = c("lat", "lon"))
  message(sprintf("    soil: %d locations at 0.01 degree, %d to read from SoilGrids", nrow(pts), nrow(todo)))
  if (nrow(todo)) {
    v <- terra::vect(as.data.frame(todo), geom = c("lon", "lat"), crs = "EPSG:4326")
    new <- todo
    for (p in names(SOIL_PROPS)) {
      acc <- 0
      for (dep in names(SOIL_DEPTHS)) {
        r <- terra::rast(sprintf("/vsicurl/%s/%s/%s_%s_mean_1000.tif", SOILGRIDS_URL, p, p, dep))
        x <- terra::extract(r, terra::project(v, terra::crs(r)))[, 2]
        x[x <= 0 & p %in% c("phh2o", "bdod", "cec")] <- NA
        acc <- acc + x * SOIL_DEPTHS[[dep]]
      }
      new[[SOIL_PROPS[[p]][1]]] <- acc / sum(SOIL_DEPTHS) * as.numeric(SOIL_PROPS[[p]][2])
    }
    have <- bind_rows(have, new)
    readr::write_csv(have, f)
  }
  d$..lat <- round(d$latitude, 2); d$..lon <- round(d$longitude, 2)
  soil_cols <- vapply(SOIL_PROPS, `[`, "", 1)
  d <- d[, setdiff(names(d), soil_cols)] %>%
    left_join(rename(have, ..lat = lat, ..lon = lon), by = c("..lat", "..lon")) %>% select(-..lat, -..lon)
  n_ok <- sum(!is.na(d$soil_clay_pct))
  list(data = d, qc = bind_rows(
    qc_row("soil added from SoilGrids 2.0", "soil_*", n_ok, "topsoil 0-30 cm, 1 km maps"),
    qc_row("no soil (no GPS point, or no SoilGrids value there)", "soil_*", nrow(d) - n_ok, "left empty")))
}

# ------------------------------------------------- the toolbox's own step --
# add_secondary_lcas() is called as the toolbox wrote it. It saves its downloads
# under tempdir(); here tempdir() is pointed at the cache folder, so the
# population and elevation maps are downloaded once and not on every run.
add_toolbox_geo <- function(d, cache_dir, toolbox_file) {
  for (p in c("sp", "sf", "terra", "geodata", "rio"))
    if (!requireNamespace(p, quietly = TRUE)) stop("the R package ", p, " is needed by the toolbox's add_secondary_lcas()")
  if (!file.exists(toolbox_file)) stop("toolbox file not found: ", toolbox_file)
  geo_dir <- file.path(cache_dir, "geodata")
  dir.create(geo_dir, recursive = TRUE, showWarnings = FALSE)
  env <- new.env(parent = globalenv())
  suppressPackageStartupMessages(sys.source(toolbox_file, envir = env))
  env$tempdir <- function(...) geo_dir
  ok <- which(!is.na(d$latitude) & !is.na(d$longitude))
  message(sprintf("    site: add_secondary_lcas() from the LCAS-APT toolbox on %d plots", length(ok)))
  g <- env$add_secondary_lcas(as.data.frame(d[ok, c("latitude", "longitude")]))
  g <- g[order(g$ID), ]
  pop <- grep("pop", names(g), value = TRUE)[1]; ele <- grep("elev", names(g), value = TRUE)[1]
  if (is.na(pop) || is.na(ele) || nrow(g) != length(ok)) stop("add_secondary_lcas() returned an unexpected table")
  d$geo_population_density <- NA_real_; d$geo_elevation_m <- NA_real_
  d$geo_population_density[ok] <- g[[pop]]; d$geo_elevation_m[ok] <- g[[ele]]
  list(data = d, qc = qc_row("population density and elevation added by the toolbox's add_secondary_lcas()", "geo_*",
                             sum(!is.na(d$geo_elevation_m)), "GPW v4 2020 and WorldClim 2.1 maps, through geodata"))
}

# --------------------------------------------------------------------- run --
lcas_secondary <- function(d, qc, cache_dir, toolbox_file) {
  dir.create(cache_dir, recursive = TRUE, showWarnings = FALSE)
  sources <- list()
  if (!all(c("latitude", "longitude") %in% names(d))) {
    return(list(data = d, qc = bind_rows(qc, qc_row("secondary data not added", "latitude, longitude", nrow(d), "no GPS point in the data")),
                sources = sources))
  }
  r <- tryCatch(add_toolbox_geo(d, cache_dir, toolbox_file), error = function(e) e)
  if (inherits(r, "error")) {
    qc <- bind_rows(qc, qc_row(paste("population and elevation not added:", conditionMessage(r)), "geo_*", nrow(d), "analysis goes on without them"))
  } else {
    d <- r$data; qc <- bind_rows(qc, r$qc)
    sources$site <- list(source = "add_secondary_lcas() of the LCAS-APT R toolbox (github.com/Systems-Agronomy/lcas), called unchanged",
                         data = "population density: GPW v4 2020, 5 arc-minutes; elevation: WorldClim 2.1, 30 arc-seconds")
  }
  r <- tryCatch(add_climate(d, cache_dir), error = function(e) e)
  if (inherits(r, "error")) {
    qc <- bind_rows(qc, qc_row(paste("climate not added:", conditionMessage(r)), "clim_*", nrow(d), "analysis goes on without climate"))
  } else {
    d <- r$data; qc <- bind_rows(qc, r$qc)
    sources$climate <- list(source = "NASA POWER daily point data, community AG (https://power.larc.nasa.gov)",
                            parameters = unname(POWER_PARAMS), cells = r$n_cells,
                            window = "each plot's season, sowing to harvest; rainfall also for the 30 days before sowing")
  }
  r <- tryCatch(add_soil(d, cache_dir), error = function(e) e)
  if (inherits(r, "error")) {
    qc <- bind_rows(qc, qc_row(paste("soil not added:", conditionMessage(r)), "soil_*", nrow(d), "analysis goes on without soil"))
  } else {
    d <- r$data; qc <- bind_rows(qc, r$qc)
    sources$soil <- list(source = "SoilGrids 2.0, ISRIC, 1 km aggregated maps (https://files.isric.org/soilgrids/latest/)",
                         depth = "0-30 cm, depth-weighted mean of 0-5, 5-15 and 15-30 cm")
  }
  sources$variables <- SECONDARY_VARS[SECONDARY_VARS$variable %in% names(d), ]
  list(data = d, qc = qc, sources = sources)
}
