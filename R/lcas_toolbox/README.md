# Code from the LCAS-APT R toolbox

`add_secondary_lcas.R` is copied without any change from the LCAS toolbox, https://github.com/Systems-Agronomy/lcas, file `code/add_secondary_lcas.R`, commit 25e4fb8 (2024-07-19). It adds population density (GPW v4, 2020, 5 arc-minutes) and elevation (WorldClim 2.1, 30 arc-seconds) for each GPS point, through the R package geodata.

The pipeline calls it as it is, from `R/03b_secondary.R`, when the run uses `--secondary`. Its downloads are kept in the pipeline's cache folder instead of R's temporary folder, so they are not repeated on the next run. To use a newer version of the toolbox, give the pipeline the path to the file with `--toolbox <path to add_secondary_lcas.R>`.

The toolbox repository has no license file. Ask its maintainers before this copy is shared outside the team.
