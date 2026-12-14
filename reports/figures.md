# Headline figures

Written by `tools/build_figures.py` at 2026-12-14T05:06 UTC (UTC, not local time). The app reads this file instead of keeping its own copy.

| Key | Value |
|---|---|
| `panel_rows` | 6776 |
| `panel_names` | 669 |
| `panel_years` | 2010-2025 |
| `mid_rows` | 2571 |
| `mid_names` | 427 |
| `best_rule` | among the 14 configurations fixed in advance, the highest of the smaller of the two universes' spreads |
| `best_method` | Shareholder yield (Boudoukh) |
| `best_spread_big` | 1.3 |
| `best_spread_mid` | 2.6 |
| `best_years_beaten` | 10/16 |
| `grid_max_method` | shareholder yield + free cash flow/assets + gross margin |
| `grid_max_spread_big` | 3.6 |
| `grid_max_spread_mid` | -1.7 |
| `search_best_method` | shareholder yield + free cash flow/assets + gross margin |
| `search_best_big` | 3.6 |
| `search_best_mid` | -1.7 |
| `four_signal_big` | 3.2 |
| `four_signal_mid` | -1.2 |
| `six_signal_big` | -0.9 |
| `six_signal_mid` | -4.3 |
| `single_best_in_both` | accruals |
| `single_best_big` | 1.3 |
| `single_best_mid` | 2.6 |
| `deflated_prob_pct` | 3 |
| `methods_tried` | 3325 |
| `walk_forward_windows_passed` | 1 |
| `walk_forward_windows_total` | 2 |
| `bootstrap_low` | 0.0 |
| `bootstrap_high` | 7.3 |
| `four_signal_mean` | 3.9 |
| `four_signal_mean_years` | 10/16 |
| `four_signal_p_adj6` | 0.43 |
| `index_return_pct` | 14.1 |
| `four_signal_return` | 18.5 |
| `alpha_pct` | 3.5 |
| `pit_rows_checked` | 2213 |
| `pit_change_5_pct` | 3.3 |
| `alert_buy_count` | 61 |
| `alert_sell_count` | 2 |
| `alerts_logged_days` | 2 |

| Source file | Last changed |
|---|---|
| factor_lab.csv | 2026-12-14T04:38:42 |
| factor_lab_mid.csv | 2026-12-14T03:36:51 |
| robustness.md | 2026-12-14T03:33:50 |
| alerts.md | 2026-12-14T00:58:07 |
| factor_lab.md | 2026-12-14T04:38:42 |
| survivorship.md | 2026-12-14T04:55:04 |
| factor_check.md | 2026-12-14T04:54:59 |
| point_in_time.md | 2026-12-14T04:17:22 |
| preset_methods.md | 2026-12-14T04:54:57 |
| data/panel.csv | 2026-12-14T03:27:46 |
| data/panel_mid.csv | 2026-12-14T03:28:57 |

A stale file is dangerous: the app would quote an old result as today's. `tools/data_check.py` fails the check named "figures" when this file is older than any source above, when a required number is empty, or when a spread here does not match the CSV it came from.
