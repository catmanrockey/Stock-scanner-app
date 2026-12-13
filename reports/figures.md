# Headline figures

Written by `tools/build_figures.py` at 2026-12-13T19:24 UTC (UTC, not local time). The app reads this file instead of keeping its own copy.

| Key | Value |
|---|---|
| `panel_rows` | 6824 |
| `panel_names` | 659 |
| `panel_years` | 2010-2025 |
| `mid_rows` | 2572 |
| `mid_names` | 428 |
| `best_rule` | among the 14 configurations fixed in advance, the highest of the smaller of the two universes' spreads |
| `best_method` | Shareholder yield (Boudoukh) |
| `best_spread_big` | 0.9 |
| `best_spread_mid` | 3.7 |
| `best_years_beaten` | 10/16 |
| `grid_max_method` | shareholder yield + free cash flow/assets + gross margin |
| `grid_max_spread_big` | 3.3 |
| `grid_max_spread_mid` | -0.8 |
| `search_best_method` | shareholder yield + free cash flow/assets + gross margin |
| `search_best_big` | 3.3 |
| `search_best_mid` | -0.8 |
| `four_signal_big` | 2.8 |
| `four_signal_mid` | 0.2 |
| `six_signal_big` | 1.0 |
| `six_signal_mid` | -2.7 |
| `single_best_in_both` | low net operating assets |
| `single_best_big` | 1.2 |
| `single_best_mid` | 2.8 |
| `deflated_prob_pct` | 7 |
| `methods_tried` | 3325 |
| `walk_forward_windows_passed` | 0 |
| `walk_forward_windows_total` | 2 |
| `bootstrap_low` | -0.3 |
| `bootstrap_high` | 6.8 |
| `four_signal_mean` | 3.4 |
| `four_signal_mean_years` | 9/16 |
| `four_signal_p_adj6` | 0.42 |
| `index_return_pct` | 14.1 |
| `four_signal_return` | 17.9 |
| `alpha_pct` | 2.6 |
| `pit_rows_checked` | 2213 |
| `pit_change_5_pct` | 3.3 |
| `alert_buy_count` | 61 |
| `alert_sell_count` | 2 |
| `alerts_logged_days` | 2 |

| Source file | Last changed |
|---|---|
| factor_lab.csv | 2026-12-13T19:17:56 |
| factor_lab_mid.csv | 2026-12-13T13:16:52 |
| robustness.md | 2026-12-13T19:24:00 |
| alerts.md | 2026-12-13T13:47:04 |
| factor_lab.md | 2026-12-13T19:17:56 |
| survivorship.md | 2026-12-13T19:24:35 |
| factor_check.md | 2026-12-13T19:24:03 |
| point_in_time.md | 2026-12-13T19:24:24 |
| preset_methods.md | 2026-12-13T19:24:18 |
| data/panel.csv | 2026-12-13T19:16:14 |
| data/panel_mid.csv | 2026-12-13T13:13:31 |

A stale file is dangerous: the app would quote an old result as today's. `tools/data_check.py` fails the check named "figures" when this file is older than any source above, when a required number is empty, or when a spread here does not match the CSV it came from.
