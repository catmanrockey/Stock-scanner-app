# Headline figures

Written by `tools/build_figures.py` at 2026-12-13T12:04 UTC (UTC, not local time). The app reads this file instead of keeping its own copy.

| Key | Value |
|---|---|
| `panel_rows` | 4731 |
| `panel_names` | 522 |
| `panel_years` | 2010-2025 |
| `mid_rows` | 2576 |
| `mid_names` | 429 |
| `best_rule` | among the 14 configurations fixed in advance, the highest of the smaller of the two universes' spreads |
| `best_method` | Shareholder yield (Boudoukh) |
| `best_spread_big` | 2.4 |
| `best_spread_mid` | 3.6 |
| `best_years_beaten` | 11/16 |
| `grid_max_method` | book/market + accruals + low net operating assets |
| `grid_max_spread_big` | 4.6 |
| `grid_max_spread_mid` | 0.0 |
| `search_best_method` | book/market + accruals + low net operating assets |
| `search_best_big` | 4.6 |
| `search_best_mid` | 0.0 |
| `four_signal_big` | 4.0 |
| `four_signal_mid` | 0.3 |
| `six_signal_big` | 0.0 |
| `six_signal_mid` | -3.2 |
| `single_best_in_both` | accruals |
| `single_best_big` | 2.5 |
| `single_best_mid` | 2.5 |
| `deflated_prob_pct` | 36 |
| `methods_tried` | 3325 |
| `walk_forward_windows_passed` | 1 |
| `walk_forward_windows_total` | 2 |
| `bootstrap_low` | 1.2 |
| `bootstrap_high` | 8.7 |
| `four_signal_mean` | 4.8 |
| `four_signal_mean_years` | 10/16 |
| `four_signal_p_adj6` | 0.24 |
| `index_return_pct` | 14.1 |
| `four_signal_return` | 19.8 |
| `alpha_pct` | -1.1 |
| `pit_rows_checked` | 2213 |
| `pit_change_5_pct` | 3.3 |
| `alert_buy_count` | 61 |
| `alert_sell_count` | 2 |
| `alerts_logged_days` | 2 |

| Source file | Last changed |
|---|---|
| factor_lab.csv | 2026-12-13T11:59:55 |
| factor_lab_mid.csv | 2026-12-13T12:00:55 |
| robustness.md | 2026-12-13T12:01:28 |
| alerts.md | 2026-12-13T06:30:04 |
| factor_lab.md | 2026-12-13T11:59:55 |
| survivorship.md | 2026-12-13T12:04:16 |
| factor_check.md | 2026-12-13T12:01:41 |
| point_in_time.md | 2026-12-13T06:32:29 |
| preset_methods.md | 2026-12-13T12:00:56 |
| data/panel.csv | 2026-12-13T11:50:38 |
| data/panel_mid.csv | 2026-12-13T11:50:39 |

A stale file is dangerous: the app would quote an old result as today's. `tools/data_check.py` fails the check named "figures" when this file is older than any source above, when a required number is empty, or when a spread here does not match the CSV it came from.
