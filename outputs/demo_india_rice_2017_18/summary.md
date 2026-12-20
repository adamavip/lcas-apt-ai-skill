# LCAS-APT run summary

- Input file: `india_rice_17_18.csv`
- Run date: 2026-12-20
- Records received: 15212; kept after checks: 15212
- Pipeline version: 1.0.0

This file lists numbers only. Interpretation is left to the analyst or the LCAS-APT skill.

## Data quality checks

| check | variable | n_records | action |
|---|---|---|---|
| records received | - | 15212 | none |
| variable missing from file | planting_date_dsr | 15212 | analysis continues without it |
| variable missing from file | harvest_date_calc | 15212 | analysis continues without it |
| variable missing from file | apt_main_constraint | 15212 | analysis continues without it |
| variable missing from file | apt_support_wanted | 15212 | analysis continues without it |
| outside 0 to 2000 | seed_amount | 1 | set to missing |
| outside 0 to 5000 | fym_applied_qty | 299 | set to missing |
| outside 0 to 2000 | total_dap_applied | 3 | set to missing |
| code not in dictionary | ADM1 | 2138 | kept as recorded |
| code not in dictionary | ADM2 | 805 | kept as recorded |
| code not in dictionary | llu | 3 | kept as recorded |
| code not in dictionary | ownership | 2833 | kept as recorded |
| code not in dictionary | drainage_class | 221 | kept as recorded |
| code not in dictionary | previous_crop | 1 | kept as recorded |
| code not in dictionary | variety_type | 843 | kept as recorded |
| code not in dictionary | ce_method | 14404 | kept as recorded |
| code not in dictionary | seed_source | 10 | kept as recorded |
| code not in dictionary | grade_npk | 253 | kept as recorded |
| code not in dictionary | crop_residue | 8675 | kept as recorded |
| crop duration outside 60 to 240 days | harvest_date | 79 | both dates set to missing |
| GPS accuracy worse than 50 m | gps | 173 | kept, flagged |
| records kept | - | 15212 | none |
| yield outside plausible range for the crop | yield_t_ha | 3 | yield set to missing |
| NPK applied but grade unknown | grade_npk | 173 | grade 12:32:16 assumed |
| rate above 400 kg/ha | n_kg_ha | 18 | set to missing |
| rate above 250 kg/ha | p2o5_kg_ha | 22 | set to missing |
| rate above 250 kg/ha | k2o_kg_ha | 10 | set to missing |
| sowing more than 90 days from the state median | sowing_dev_days | 179 | set to missing |

## Rice

Plots: 15212, of which 15209 with a valid yield. Mean yield 4.31 t/ha, median 4.32, 10th percentile 2.59, 90th percentile 6.18.
Driver model: random forest on 15209 plots, out-of-bag R2 0.60, RMSE 0.87 t/ha.

### Yield gap by state

| area | n | mean_yield | median_yield | attainable_yield | yield_gap | yield_gap_pct |
|---|---|---|---|---|---|---|
| Andhra Pradesh | 1333 | 5.41 | 5.19 | 7.41 | 2.01 | 27.07 |
| WestBengal | 1536 | 4.19 | 4.45 | 5.77 | 1.58 | 27.41 |
| Odisha | 1336 | 3.90 | 3.95 | 5.44 | 1.54 | 28.33 |
| Chattisgarh | 505 | 3.92 | 3.95 | 5.44 | 1.51 | 27.81 |
| Bihar | 7141 | 3.97 | 3.95 | 5.44 | 1.47 | 27.01 |
| UttarPradesh | 2553 | 4.23 | 4.32 | 5.56 | 1.33 | 23.91 |
| Punjab | 388 | 7.37 | 7.41 | 8.48 | 1.11 | 13.09 |
| Haryana | 417 | 6.55 | 6.67 | 7.41 | 0.87 | 11.69 |

### Management factors, ranked by expected gain

| factor | typical_level | best_level | expected_gain_t_ha | share_at_best_pct | importance |
|---|---|---|---|---|---|
| Number of irrigations | 3 | 10 | 0.358 | 14.439 | 0.360 |
| Nitrogen rate (kg N/ha) | 119.6 | 172 | 0.077 | 10.093 | 0.150 |
| Potassium rate (kg K2O/ha) | 11.9 | 65.2 | 0.074 | 10.165 | 0.094 |
| Phosphorus rate (kg P2O5/ha) | 50 | 79.1 | 0.071 | 10.020 | 0.127 |
| Seed rate (kg/ha) | 27.2 | 11.9 | 0.061 | 10.494 | 0.218 |
| Fungicide or other pesticide applied | no | yes | 0.041 | 25.123 | 0.060 |
| Herbicide applied | no | yes | 0.038 | 43.908 | 0.103 |
| Seed source | PvtSeedDealer | GovernmentKVKSAU | 0.036 | 4.517 | 0.052 |
| Sowing or transplanting date (days from state median) | 0 | -7 | 0.033 | 25.097 | 0.087 |
| Insecticide applied | no | yes | 0.032 | 38.490 | 0.051 |
| Crop establishment method | Transplanted, random or machine | Transplanted in lines | 0.031 | 6.549 | 0.026 |
| Previous crop | Wheat | Rice | 0.024 | 7.213 | 0.110 |
| Zinc sulphate applied | no | yes | 0.020 | 17.910 | 0.016 |
| Number of manual weedings | 1 | 2 | 0.009 | 27.773 | 0.041 |
| Farmyard manure applied | no | no | -0.001 | 64.764 | 0.027 |
| Variety type | Improved | Hybrid | -0.009 | 22.592 | 0.051 |

### Context factors, by importance in the model

| factor | importance |
|---|---|
| Latitude | 0.625 |
| Longitude | 0.589 |
| State or province | 0.434 |
| Drought stress reported | 0.145 |
| Harvest year | 0.124 |
| Plot size (ha) | 0.116 |
| Flood stress reported | 0.054 |
| Access to irrigation | 0.044 |
| Land type (drainage class) | 0.041 |
| Soil texture | 0.017 |
| Farmer's education | 0.015 |
| Farmer's rating of soil quality | 0.010 |
| Farmer's gender | 0.001 |

### Reported stresses

| constraint | n | share_affected_pct | yield_difference_t_ha | std_error | mean_loss_per_plot_t_ha |
|---|---|---|---|---|---|
| Drought stress | 14267 | 55.06 | -0.21 | 0.02 | 0.11 |
| Flood stress | 14218 | 28.01 | -0.14 | 0.02 | 0.04 |
| Lodging on 20% or more of the plot | 15203 | 14.66 | -0.23 | 0.03 | 0.03 |
| High weed pressure | 15208 | 16.63 | -0.08 | 0.02 | 0.01 |
| High disease damage | 15208 | 2.75 | -0.01 | 0.06 | 0.00 |
| High insect damage | 15208 | 5.69 | 0.06 | 0.04 | 0.00 |

## Caveats

- Yields are self-reported by farmers for their largest plot, not measured by crop cut.
- The driver ranking shows associations in survey data. It does not prove that changing a practice causes the yield change shown.
- Expected gain is the model's average predicted change if every plot moved to the best commonly observed level, with all other recorded factors unchanged. It is an upper guide for ranking, not a forecast.
- Attainable yield is the 90th percentile of farmer yields in the same area, so the yield gap is relative to the best local farmers, not to a research-station potential.
- Constraint yield differences compare plots within the same district. Stress and management can be related, so they should be read as indicative.
- Results describe the surveyed plots. They represent the wider area only as far as the sampling does.
