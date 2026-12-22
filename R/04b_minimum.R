# 04b_minimum.R
# Minimum variable sets: which few variables explain most of the variation in
# yield? For one crop it returns the top 5, top 10 and top 15 variables, and how
# well each set predicts yield.
#
# Candidates are the management factors, the plot and farmer factors, and the
# secondary data (population, elevation, climate, soil) when the run added them.
# Location itself (latitude, longitude, state, district, block, village) is left
# out on purpose: the environment it stands for is meant to come through the
# climate and soil variables, and a set that names places cannot be used
# anywhere else.
#
# Method. Recursive elimination with a random forest: fit on all candidates,
# drop the least important (by permutation importance), refit, and repeat. The
# fifth of the variables is dropped at each step above 20, then one at a time,
# so each set is chosen after refitting without the variables dropped before
# it. Each set is then checked by cross-validation in which whole districts
# are held out, which tells how well it predicts yield in districts the model
# has not seen. Variables were chosen on all the data, so these scores are
# slightly optimistic. The sets show associations, not causes, and when two
# variables carry the same information the one kept is partly a matter of
# chance.

suppressPackageStartupMessages({
  library(dplyr)
  library(ranger)
})

LOCATION_VARS <- c("latitude", "longitude", "ADM1", "ADM2", "ADM3", "ADM4", "village", "gps", "country")
MIN_SET_SIZES <- c(15, 10, 5)

candidate_vars <- function() {
  sec <- if (exists("SECONDARY_VARS")) SECONDARY_VARS[, c("variable", "label", "kind")] else NULL
  bind_rows(PREDICTORS %>% mutate(kind = ifelse(kind == "context", "plot and farmer", kind)), sec) %>%
    filter(!variable %in% LOCATION_VARS) %>% distinct(variable, .keep_all = TRUE)
}

cv_groups <- function(d, k, seed) {
  for (g in c("ADM2", "ADM1")) {
    if (g %in% names(d) && length(unique(na.omit(d[[g]]))) >= k) {
      x <- ifelse(is.na(d[[g]]), "Not recorded", as.character(d[[g]]))
      set.seed(seed)
      ids <- unique(x); fold <- setNames(sample(rep_len(seq_len(k), length(ids))), ids)
      return(list(fold = unname(fold[x]), by = c(ADM2 = "district", ADM1 = "state")[[g]], n_groups = length(ids)))
    }
  }
  set.seed(seed)
  list(fold = sample(rep_len(seq_len(k), nrow(d))), by = "plot (no district recorded)", n_groups = nrow(d))
}

minimum_sets <- function(d, sizes = MIN_SET_SIZES, trees = 300, folds = 5, seed = 2026) {
  cand <- candidate_vars()
  pm <- prep_model_data(d, cand$variable)
  m <- pm$m; vars <- pm$vars
  if (length(vars) <= min(sizes)) return(list(skipped = TRUE, reason = sprintf("only %d usable candidate variables", length(vars))))
  fit <- function(vs, data = m, importance = "permutation")
    ranger(yield_lp_t_ha ~ ., data = data[, c("yield_lp_t_ha", vs)], num.trees = trees, importance = importance,
           respect.unordered.factors = "order", min.node.size = 10, seed = seed)

  # recursive elimination
  path <- list(); chosen <- list(); cur <- vars
  repeat {
    rf <- fit(cur)
    imp <- sort(rf$variable.importance, decreasing = TRUE)
    path[[length(path) + 1]] <- tibble::tibble(n_vars = length(cur), oob_r2 = rf$r.squared)
    if (length(path) == 1) chosen[["all candidates"]] <- list(imp = imp, oob_r2 = rf$r.squared)
    if (length(cur) %in% sizes) chosen[[sprintf("top %d", length(cur))]] <- list(imp = imp, oob_r2 = rf$r.squared)
    if (length(cur) <= min(sizes)) break
    n_next <- if (length(cur) > 20) max(20, floor(length(cur) * 0.8)) else length(cur) - 1
    cur <- names(imp)[seq_len(n_next)]
  }

  # cross-validation with whole districts held out
  dy <- d[!is.na(d$yield_lp_t_ha), ]
  cvg <- cv_groups(dy, folds, seed)
  y <- m$yield_lp_t_ha
  perf <- bind_rows(lapply(names(chosen), function(s) {
    vs <- names(chosen[[s]]$imp)
    pred <- rep(NA_real_, nrow(m))
    for (k in seq_len(folds)) {
      test <- cvg$fold == k
      pred[test] <- predict(fit(vs, m[!test, ], "none"), m[test, ])$predictions
    }
    tibble::tibble(set = s, n_vars = length(vs), oob_r2 = chosen[[s]]$oob_r2,
                   cv_r2 = 1 - sum((y - pred)^2) / sum((y - mean(y))^2), cv_rmse_t_ha = sqrt(mean((y - pred)^2)))
  }))

  lab <- setNames(cand$label, cand$variable); knd <- setNames(cand$kind, cand$variable)
  sets <- bind_rows(lapply(setdiff(names(chosen), "all candidates"), function(s) {
    imp <- chosen[[s]]$imp
    tibble::tibble(set = s, rank = seq_along(imp), variable = names(imp), label = unname(lab[names(imp)]),
                   kind = unname(knd[names(imp)]), importance = unname(imp))
  }))
  list(
    skipped = FALSE, sets = sets, performance = perf, path = bind_rows(path),
    method = list(
      candidates = length(vars), candidates_dropped = pm$dropped,
      left_out = intersect(LOCATION_VARS, names(d)),
      kinds = as.list(table(knd[vars])),
      selection = "recursive elimination with a random forest (ranger, 300 trees), by permutation importance; a fifth dropped per step above 20 variables, then one at a time",
      validation = sprintf("%d-fold cross-validation holding out whole %ss (%d groups)", folds, sub(" .*", "", cvg$by), cvg$n_groups),
      importance = "increase in squared prediction error (t/ha squared) when the variable is shuffled, in the model of that set",
      note = "Variables were chosen on all the data, so cross-validation scores are slightly optimistic. Associations, not causes."
    )
  )
}
