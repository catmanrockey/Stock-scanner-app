# Headline figures

Written by `tools/build_figures.py` at 2026-12-15T02:09 UTC (UTC, not local time). The app reads this file instead of keeping its own copy.

| Key | Value |
|---|---|
| `panel_rows` | 6840 |
| `panel_names` | 666 |
| `panel_years` | 2010-2025 |
| `mid_rows` | 2700 |
| `mid_names` | 472 |
| `best_rule` | among the 14 configurations fixed in advance, the highest of the smaller of the two universes' spreads |
| `best_method` | Shareholder yield (Boudoukh) |
| `best_spread_big` | 1.4 |
| `best_spread_mid` | 3.4 |
| `best_years_beaten` | 11/16 |
| `grid_max_method` | shareholder yield + low PEG + low net operating assets |
| `grid_max_spread_big` | 3.4 |
| `grid_max_spread_mid` | 1.8 |
| `search_best_method` | shareholder yield + low PEG + low net operating assets |
| `search_best_big` | 3.4 |
| `search_best_mid` | 1.8 |
| `four_signal_big` | 2.4 |
| `four_signal_mid` | -0.8 |
| `six_signal_big` | -0.1 |
| `six_signal_mid` | -3.7 |
| `single_best_in_both` | shareholder yield |
| `single_best_big` | 1.4 |
| `single_best_mid` | 3.4 |
| `deflated_prob_pct` | 15 |
| `methods_tried` | 3325 |
| `walk_forward_windows_passed` | 0 |
| `walk_forward_windows_total` | 2 |
| `bootstrap_low` | -0.6 |
| `bootstrap_high` | 6.0 |
| `four_signal_mean` | 2.9 |
| `four_signal_mean_years` | 9/16 |
| `four_signal_p_adj6` | 0.57 |
| `index_return_pct` | 14.1 |
| `four_signal_return` | 17.6 |
| `alpha_pct` | 3.4 |
| `pit_rows_checked` | 2213 |
| `pit_change_5_pct` | 3.3 |
| `alert_buy_count` | 61 |
| `alert_sell_count` | 2 |
| `alerts_logged_days` | 2 |

| Source file | Last changed |
|---|---|
| factor_lab.csv | 2026-12-15T01:51:12 |
| factor_lab_mid.csv | 2026-12-15T02:05:39 |
| robustness.md | 2026-12-15T01:53:53 |
| alerts.md | 2026-12-14T15:41:55 |
| factor_lab.md | 2026-12-15T01:51:12 |
| survivorship.md | 2026-12-15T01:51:14 |
| factor_check.md | 2026-12-15T01:51:17 |
| point_in_time.md | 2026-12-15T01:51:41 |
| preset_methods.md | 2026-12-15T01:51:33 |
| data/panel.csv | 2026-12-15T01:48:14 |
| data/panel_mid.csv | 2026-12-15T01:58:31 |

A stale file is dangerous: the app would quote an old result as today's. `tools/data_check.py` fails the check named "figures" when this file is older than any source above, when a required number is empty, or when a spread here does not match the CSV it came from.
