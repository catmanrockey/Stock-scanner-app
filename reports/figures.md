# Headline figures

Written by `tools/build_figures.py` at 2026-12-28T23:25 UTC (UTC, not local time). The app reads this file instead of keeping its own copy.

| Key | Value |
|---|---|
| `panel_rows` | 6824 |
| `panel_names` | 664 |
| `panel_years` | 2010-2025 |
| `mid_rows` | 2700 |
| `mid_names` | 472 |
| `best_rule` | among the 14 configurations fixed in advance, the highest of the smaller of the two universes' spreads |
| `best_method` | Shareholder yield (Boudoukh) |
| `best_spread_big` | 0.9 |
| `best_spread_mid` | 3.4 |
| `best_years_beaten` | 10/16 |
| `grid_max_method` | shareholder yield + free cash flow/assets + gross margin |
| `grid_max_spread_big` | 3.7 |
| `grid_max_spread_mid` | -2.1 |
| `search_best_method` | shareholder yield + free cash flow/assets + gross margin |
| `search_best_big` | 3.7 |
| `search_best_mid` | -2.1 |
| `four_signal_big` | 2.5 |
| `four_signal_mid` | -0.8 |
| `six_signal_big` | 0.4 |
| `six_signal_mid` | -3.7 |
| `single_best_in_both` | low net operating assets |
| `single_best_big` | 1.9 |
| `single_best_mid` | 2.7 |
| `deflated_prob_pct` | 3 |
| `methods_tried` | 3325 |
| `walk_forward_windows_passed` | 0 |
| `walk_forward_windows_total` | 2 |
| `bootstrap_low` | -0.4 |
| `bootstrap_high` | 6.1 |
| `four_signal_mean` | 3.0 |
| `four_signal_mean_years` | 9/16 |
| `four_signal_p_adj6` | 0.503 |
| `index_return_pct` | 14.1 |
| `four_signal_return` | 17.9 |
| `alpha_pct` | 7.1 |
| `pit_rows_checked` | 2213 |
| `pit_change_5_pct` | 3.3 |
| `alert_buy_count` | 11 |
| `alert_sell_count` | 3 |
| `alerts_logged_days` | 4 |

| Source file | Last changed |
|---|---|
| factor_lab.csv | 2026-12-16T05:36:37 |
| factor_lab_mid.csv | 2026-12-16T05:37:53 |
| robustness.md | 2026-12-16T05:44:53 |
| alerts.md | 2026-12-28T23:25:02 |
| factor_lab.md | 2026-12-16T05:36:38 |
| survivorship.md | 2026-12-16T05:38:27 |
| factor_check.md | 2026-12-16T06:14:24 |
| point_in_time.md | 2026-12-16T05:38:33 |
| preset_methods.md | 2026-12-16T03:01:24 |
| data/panel.csv | 2026-12-16T02:53:44 |
| data/panel_mid.csv | 2026-12-15T18:37:16 |

A stale file is dangerous: the app would quote an old result as today's. `tools/data_check.py` fails the check named "figures" when a source above changes after this build (content hash), when a required number is empty, or when a spread here does not match the CSV it came from.
