# Headline figures

Written by `tools/build_figures.py` at 2026-12-13T21:23 UTC (UTC, not local time). The app reads this file instead of keeping its own copy.

| Key | Value |
|---|---|
| `panel_rows` | 6844 |
| `panel_names` | 655 |
| `panel_years` | 2010-2025 |
| `mid_rows` | 2571 |
| `mid_names` | 427 |
| `best_rule` | among the 14 configurations fixed in advance, the highest of the smaller of the two universes' spreads |
| `best_method` | Shareholder yield (Boudoukh) |
| `best_spread_big` | 1.1 |
| `best_spread_mid` | 3.7 |
| `best_years_beaten` | 11/16 |
| `grid_max_method` | shareholder yield + free cash flow/assets + gross margin |
| `grid_max_spread_big` | 3.3 |
| `grid_max_spread_mid` | -0.8 |
| `search_best_method` | shareholder yield + free cash flow/assets + gross margin |
| `search_best_big` | 3.3 |
| `search_best_mid` | -0.8 |
| `four_signal_big` | 2.5 |
| `four_signal_mid` | 0.2 |
| `six_signal_big` | -0.1 |
| `six_signal_mid` | -2.7 |
| `single_best_in_both` | shareholder yield |
| `single_best_big` | 1.1 |
| `single_best_mid` | 3.7 |
| `deflated_prob_pct` | 17 |
| `methods_tried` | 3325 |
| `walk_forward_windows_passed` | 0 |
| `walk_forward_windows_total` | 2 |
| `bootstrap_low` | -0.3 |
| `bootstrap_high` | 5.3 |
| `four_signal_mean` | 3.1 |
| `four_signal_mean_years` | 8/16 |
| `four_signal_p_adj6` | 0.51 |
| `index_return_pct` | 14.1 |
| `four_signal_return` | 17.5 |
| `alpha_pct` | 3.0 |
| `pit_rows_checked` | 2213 |
| `pit_change_5_pct` | 3.3 |
| `alert_buy_count` | 61 |
| `alert_sell_count` | 2 |
| `alerts_logged_days` | 2 |

| Source file | Last changed |
|---|---|
| factor_lab.csv | 2026-12-13T21:19:11 |
| factor_lab_mid.csv | 2026-12-13T13:16:52 |
| robustness.md | 2026-12-13T21:22:44 |
| alerts.md | 2026-12-13T13:47:04 |
| factor_lab.md | 2026-12-13T21:19:11 |
| survivorship.md | 2026-12-13T21:23:07 |
| factor_check.md | 2026-12-13T21:22:46 |
| point_in_time.md | 2026-12-13T21:23:00 |
| preset_methods.md | 2026-12-13T21:22:56 |
| data/panel.csv | 2026-12-13T21:17:46 |
| data/panel_mid.csv | 2026-12-13T20:58:05 |

A stale file is dangerous: the app would quote an old result as today's. `tools/data_check.py` fails the check named "figures" when this file is older than any source above, when a required number is empty, or when a spread here does not match the CSV it came from.
