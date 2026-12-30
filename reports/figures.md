# Headline figures

Written by `tools/build_figures.py` at 2026-12-30T21:48 UTC (UTC, not local time). The app reads this file instead of keeping its own copy.

| Key | Value |
|---|---|
| `panel_rows` | 6772 |
| `panel_names` | 663 |
| `panel_years` | 2010-2025 |
| `mid_rows` | 4123 |
| `mid_names` | 639 |
| `best_rule` | among the 14 configurations fixed in advance, the highest of the smaller of the two universes' spreads |
| `best_method` | Shareholder yield (Boudoukh) |
| `best_spread_big` | 1.3 |
| `best_spread_mid` | 2.2 |
| `best_years_beaten` | 10/16 |
| `grid_max_method` | shareholder yield + low PEG + ROIC |
| `grid_max_spread_big` | 4.0 |
| `grid_max_spread_mid` | 0.4 |
| `search_best_method` | shareholder yield + low PEG + ROIC |
| `search_best_big` | 4.0 |
| `search_best_mid` | 0.4 |
| `four_signal_big` | 2.1 |
| `four_signal_mid` | -0.8 |
| `six_signal_big` | 0.1 |
| `six_signal_mid` | -3.0 |
| `single_best_in_both` | low net operating assets |
| `single_best_big` | 2.1 |
| `single_best_mid` | 4.6 |
| `deflated_prob_pct` | 27 |
| `methods_tried` | 3325 |
| `walk_forward_windows_passed` | 0 |
| `walk_forward_windows_total` | 2 |
| `bootstrap_low` | -1.2 |
| `bootstrap_high` | 6.3 |
| `four_signal_mean` | 2.8 |
| `four_signal_mean_years` | 7/16 |
| `four_signal_p_adj6` | 0.796 |
| `index_return_pct` | 14.1 |
| `four_signal_return` | 17.4 |
| `alpha_pct` | 8.3 |
| `pit_rows_checked` | 2153 |
| `pit_change_5_pct` | 2.2 |
| `alert_buy_count` | 11 |
| `alert_sell_count` | 3 |
| `alerts_logged_days` | 4 |

| Source file | Last changed |
|---|---|
| factor_lab.csv | 2026-12-30T21:32:56 |
| factor_lab_mid.csv | 2026-12-30T21:35:07 |
| robustness.md | 2026-12-30T21:47:02 |
| alerts.md | 2026-12-28T23:25:02 |
| factor_lab.md | 2026-12-30T21:32:56 |
| survivorship.md | 2026-12-30T21:29:52 |
| factor_check.md | 2026-12-30T21:47:06 |
| point_in_time.md | 2026-12-30T21:47:52 |
| preset_methods.md | 2026-12-30T21:47:41 |
| data/panel.csv | 2026-12-30T20:45:43 |
| data/panel_mid.csv | 2026-12-30T21:22:54 |

A stale file is dangerous: the app would quote an old result as today's. `tools/data_check.py` fails the check named "figures" when a source above changes after this build (content hash), when a required number is empty, or when a spread here does not match the CSV it came from.
