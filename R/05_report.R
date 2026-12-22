# 05_report.R
# Write the outputs of one pipeline run:
#   tables/*.csv        one file per result table
#   figures/*.png       three charts per crop
#   insights.json       everything above in one machine-readable file
#   summary.md          a plain, numbers-only summary (no interpretation)
#
# insights.json is the hand-over point to the AI skill: it carries the
# numbers, their units, how they were computed and the caveats that apply.

suppressPackageStartupMessages({
  library(dplyr)
  library(ggplot2)
  library(jsonlite)
})

INK <- "#1f2a37"; ACCENT <- "#2a78d6"; MUTED <- "#8a94a3"

theme_apt <- function() {
  theme_minimal(base_size = 11) +
    theme(panel.grid.minor = element_blank(), panel.grid.major.y = element_blank(),
          plot.title = element_text(face = "bold", colour = INK), plot.title.position = "plot",
          plot.subtitle = element_text(colour = MUTED), axis.title = element_text(colour = MUTED),
          axis.text = element_text(colour = INK))
}

md_table <- function(df, digits = 2) {
  if (is.null(df) || !nrow(df)) return("_No data._")
  df <- as.data.frame(df)
  for (j in seq_along(df)) if (is.numeric(df[[j]])) df[[j]] <- ifelse(is.na(df[[j]]), "", format(round(df[[j]], digits), nsmall = 0, trim = TRUE))
  df[is.na(df)] <- ""
  c(paste0("| ", paste(names(df), collapse = " | "), " |"),
    paste0("|", paste(rep("---", ncol(df)), collapse = "|"), "|"),
    apply(df, 1, function(r) paste0("| ", paste(r, collapse = " | "), " |")))
}

CAVEATS <- c(
  "Yields are self-reported by farmers for their largest plot, not measured by crop cut.",
  "The driver ranking shows associations in survey data. It does not prove that changing a practice causes the yield change shown.",
  "Expected gain is the model's average predicted change if every plot moved to the best commonly observed level, with all other recorded factors unchanged. It is an upper guide for ranking, not a forecast.",
  "Attainable yield is the 90th percentile of farmer yields in the same area, so the yield gap is relative to the best local farmers, not to a research-station potential.",
  "Constraint yield differences compare plots within the same district. Stress and management can be related, so they should be read as indicative.",
  "Results describe the surveyed plots. They represent the wider area only as far as the sampling does.",
  "Minimum variable sets leave location out and are chosen by recursive elimination on all the data, so their cross-validated scores are slightly optimistic. Where two variables carry the same information, which one is kept is partly a matter of chance. Like the driver ranking, they show associations, not causes."
)

write_crop_outputs <- function(res, out_dir) {
  crop <- tolower(res$crop)
  tdir <- file.path(out_dir, "tables"); fdir <- file.path(out_dir, "figures")
  dir.create(tdir, recursive = TRUE, showWarnings = FALSE)
  dir.create(fdir, recursive = TRUE, showWarnings = FALSE)
  save_tab <- function(x, name) if (!is.null(x) && nrow(x)) readr::write_csv(x, file.path(tdir, sprintf("%s_%s.csv", crop, name)))
  save_tab(res$yield_gap_by_state, "yield_gap_by_state")
  save_tab(res$yield_gap_by_district, "yield_gap_by_district")
  save_tab(res$drivers, "drivers")
  save_tab(res$constraints, "constraints")
  save_tab(res$stated_constraint, "stated_constraint")
  save_tab(res$stated_support, "stated_support")
  ms <- res$minimum_sets
  if (!is.null(ms) && !isTRUE(ms$skipped)) {
    save_tab(min_set_membership(ms), "minimum_variables")
    save_tab(ms$performance, "minimum_variables_fit")
    plot_minimum_sets(res$crop, ms, file.path(fdir, sprintf("%s_minimum_variables.png", crop)))
  }

  mg <- res$drivers %>% filter(kind == "management", !is.na(expected_gain_t_ha)) %>% slice_max(expected_gain_t_ha, n = 10)
  if (nrow(mg)) {
    p <- ggplot(mg, aes(expected_gain_t_ha, reorder(factor, expected_gain_t_ha))) +
      geom_col(fill = ACCENT, width = 0.65) +
      geom_text(aes(label = sprintf("%.2f", expected_gain_t_ha)), hjust = -0.15, size = 3.2, colour = INK) +
      scale_x_continuous(expand = expansion(mult = c(0, 0.15))) +
      labs(title = sprintf("%s: management factors ranked by expected yield gain", res$crop),
           subtitle = "Average predicted change if all plots moved to the best commonly observed level",
           x = "Expected gain (t/ha)", y = NULL) + theme_apt()
    ggsave(file.path(fdir, sprintf("%s_priorities.png", crop)), p, width = 8, height = 4.2, dpi = 150, bg = "white")
  }
  yg <- res$yield_gap_by_state
  if (!is.null(yg) && nrow(yg)) {
    p <- ggplot(yg, aes(y = reorder(area, attainable_yield))) +
      geom_segment(aes(x = mean_yield, xend = attainable_yield, yend = area), colour = MUTED, linewidth = 1.2) +
      geom_point(aes(x = mean_yield), colour = INK, size = 3) +
      geom_point(aes(x = attainable_yield), colour = ACCENT, size = 3) +
      labs(title = sprintf("%s: mean yield (dark) and attainable yield (blue) by state", res$crop),
           subtitle = "Attainable yield is the 90th percentile of farmer yields in the state",
           x = "Yield (t/ha)", y = NULL) + theme_apt()
    ggsave(file.path(fdir, sprintf("%s_yield_gap.png", crop)), p, width = 8, height = 0.45 * nrow(yg) + 1.6, dpi = 150, bg = "white")
  }
  ct <- res$constraints
  if (!is.null(ct) && nrow(ct)) {
    p <- ggplot(ct, aes(share_affected_pct, reorder(constraint, share_affected_pct))) +
      geom_col(fill = ACCENT, width = 0.65) +
      geom_text(aes(label = sprintf("%.0f%%  (%+.2f t/ha)", share_affected_pct, yield_difference_t_ha)),
                hjust = -0.08, size = 3.2, colour = INK) +
      scale_x_continuous(expand = expansion(mult = c(0, 0.35))) +
      labs(title = sprintf("%s: share of plots affected by each stress", res$crop),
           subtitle = "In brackets: yield difference of affected plots against others in the same district",
           x = "Plots affected (%)", y = NULL) + theme_apt()
    ggsave(file.path(fdir, sprintf("%s_constraints.png", crop)), p, width = 8, height = 3.6, dpi = 150, bg = "white")
  }
}

# The sets are nested: each variable of the top 15 is listed once, with the
# smallest set it belongs to and its importance in the top-15 model.
min_set_membership <- function(ms) {
  sizes <- sort(unique(as.integer(sub("top ", "", ms$sets$set))))
  big <- ms$sets %>% filter(set == sprintf("top %d", max(sizes)))
  in_set <- vapply(big$variable, function(v) {
    s <- sizes[vapply(sizes, function(k) v %in% ms$sets$variable[ms$sets$set == sprintf("top %d", k)], logical(1))]
    sprintf("top %d", min(s))
  }, "")
  big %>% mutate(smallest_set = unname(in_set)) %>%
    arrange(as.integer(sub("top ", "", smallest_set)), desc(importance)) %>%
    mutate(rank = row_number()) %>% select(rank, variable, label, kind, smallest_set, importance)
}

KIND_COLOURS <- c(management = "#033529", "plot and farmer" = "#A8A07D", site = "#8a94a3", climate = "#2a78d6", soil = "#9a6b3f")

plot_minimum_sets <- function(crop_name, ms, file) {
  tb <- min_set_membership(ms) %>% mutate(group = factor(smallest_set, levels = unique(smallest_set)),
                                          label = factor(label, levels = rev(label)))
  pf <- ms$performance
  r2 <- paste(sprintf("%s %.2f", pf$set, pf$cv_r2), collapse = ", ")
  p <- ggplot(tb, aes(importance, label, fill = kind)) + geom_col(width = 0.7) +
    facet_grid(group ~ ., scales = "free_y", space = "free_y", switch = "y") +
    scale_fill_manual(values = KIND_COLOURS, name = NULL) +
    labs(title = sprintf("%s: the variables that explain most of the yield variation, location left out", crop_name),
         subtitle = paste("R2 with whole districts held out:", r2),
         x = "Importance in the top-15 model (increase in squared error when shuffled)", y = NULL) +
    theme_apt() + theme(legend.position = "top", legend.justification = "left", strip.placement = "outside",
                        strip.text.y.left = element_text(angle = 0, face = "bold", colour = INK))
  ggsave(file, p, width = 8.5, height = 0.27 * nrow(tb) + 2.2, dpi = 150, bg = "white")
}

summary_md <- function(meta, qc, results) {
  L <- c("# LCAS-APT run summary", "",
         sprintf("- Input file: `%s`", meta$input_file),
         sprintf("- Run date: %s", meta$run_date),
         sprintf("- Records received: %d; kept after checks: %d", meta$n_received, meta$n_kept),
         sprintf("- Pipeline version: %s", meta$pipeline_version), "",
         "This file lists numbers only. Interpretation is left to the analyst or the LCAS-APT skill.", "",
         "## Data quality checks", "", md_table(qc), "")
  for (res in results) {
    L <- c(L, sprintf("## %s", res$crop), "")
    if (isTRUE(res$skipped)) { L <- c(L, sprintf("Not analysed: %s.", res$reason), ""); next }
    yo <- res$yield_overall
    L <- c(L,
      sprintf("Plots: %d, of which %d with a valid yield. Mean yield %.2f t/ha, median %.2f, 10th percentile %.2f, 90th percentile %.2f.",
              res$n, res$n_with_yield, yo$mean, yo$median, yo$p10, yo$p90),
      sprintf("Driver model: random forest on %d plots, out-of-bag R2 %.2f, RMSE %.2f t/ha.",
              res$model$n, res$model$r_squared_oob, res$model$rmse_oob), "",
      "### Yield gap by state", "", md_table(res$yield_gap_by_state), "",
      "### Management factors, ranked by expected gain", "",
      md_table(res$drivers %>% filter(kind == "management") %>%
                 select(factor, typical_level, best_level, expected_gain_t_ha, share_at_best_pct, importance), 3), "",
      "### Context factors, by importance in the model", "",
      md_table(res$drivers %>% filter(kind == "context") %>% arrange(desc(importance)) %>% select(factor, importance), 3), "",
      "### Reported stresses", "", md_table(res$constraints), "")
    if (!is.null(res$crop_cut)) {
      cc <- res$crop_cut
      L <- c(L, "### Reported and crop-cut yield", "",
             sprintf("On %d plots with both, reported yield averaged %.2f t/ha and crop-cut yield %.2f t/ha (reported minus crop cut: %.2f t/ha).",
                     cc$n, cc$mean_reported_t_ha, cc$mean_crop_cut_t_ha, cc$mean_difference_t_ha), "")
    }
    if (!is.null(res$stated_constraint)) L <- c(L, "### Main constraint named by farmers", "", md_table(res$stated_constraint, 1), "")
    if (!is.null(res$stated_support)) L <- c(L, "### Support farmers ask for", "", md_table(res$stated_support, 1), "")
    ms <- res$minimum_sets
    if (!is.null(ms) && isTRUE(ms$skipped)) L <- c(L, "### Minimum variable sets", "", sprintf("Not computed: %s.", ms$reason), "")
    if (!is.null(ms) && !isTRUE(ms$skipped)) {
      L <- c(L, "### Minimum variable sets (location left out)", "",
             sprintf("%d candidate variables. Left out: %s. Selection: %s. Validation: %s.", ms$method$candidates,
                     paste(ms$method$left_out, collapse = ", "), ms$method$selection, ms$method$validation), "",
             md_table(ms$performance, 3), "", md_table(min_set_membership(ms), 3), "")
    }
  }
  c(L, "## Caveats", "", paste0("- ", CAVEATS))
}

lcas_report <- function(meta, qc, results, out_dir) {
  dir.create(out_dir, recursive = TRUE, showWarnings = FALSE)
  readr::write_csv(qc, file.path(out_dir, "qc_log.csv"))
  for (res in results) if (!isTRUE(res$skipped)) write_crop_outputs(res, out_dir)
  insights <- list(
    meta = meta,
    units = list(yield = "t/ha, self-reported, at farmer-reported moisture", nutrients = "kg/ha of N, P2O5, K2O",
                 expected_gain_t_ha = "t/ha, model-predicted average change", share = "percent of plots",
                 r2 = "share of yield variation explained, 0 to 1", importance = "increase in squared prediction error, (t/ha) squared, when a variable is shuffled"),
    caveats = CAVEATS, qc = qc, crops = results
  )
  write_json(insights, file.path(out_dir, "insights.json"), pretty = TRUE, auto_unbox = TRUE, digits = 4, na = "null", dataframe = "rows")
  writeLines(summary_md(meta, qc, results), file.path(out_dir, "summary.md"), useBytes = TRUE)
  invisible(insights)
}
