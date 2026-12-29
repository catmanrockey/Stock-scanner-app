# Worker report: round-three market regime and context study

Date: 2026-12-29. Worker: **regime** (round three). Research only. No
production file, frozen score, weight, rank, bucket, buy-zone rule, alert,
existing report or `reports/decisions.md` was changed. Scripts and tables are
under `scratch/worker_round3_regime/`.

## 1. Bottom line

- I built **causal market-context proxies** for 191 months (2010-01 to
  2025-11) from saved data: Fama-French market trend/vol/drawdown from
  `data/factors.csv`, equal-weight stock breadth, return/momentum dispersion
  and sector dispersion from the saved month-end price panel and
  `data/sectors.csv`.
- **No regime overlay passes the strict evidence bar.** The shared harness
  tested **9 primary masks x 3 panels = 27 tests** and found **0 strict
  passes**. Four large-cap tests are exploratory only: `ey10_below_high15`
  and versions with `trend_up`, `not_deep_dd` or `not_risk_off`. All four
  have Bonferroni p = 0.98-1.00 and do not beat the base rule by enough to
  matter.
- **Regime gating does not reliably improve the value rule.** Annual
  `ey10_below_high15` with `trend_up` is +3.76 pp large (test 2018-2025
  +3.60 pp, t 0.62) versus +3.47 pp for the base rule (base test +2.67 pp,
  t 0.53). Mid and small are weaker: trend_up test +0.57 vs base +1.73 (mid)
  and +0.29 vs base +0.71 (small). The `vol_normal` overlay is clearly worse in the test period
  (-4.12 large, -2.24 mid, -2.42 small). A `not_risk_off` overlay selected the
  same large rows as `trend_up` (428 signals vs 558 for the base), removing
  130 signals.
- **The monthly price rule is sensitive to market vol, but not in a stable
  way.** `high85_trend200_mom` had mean monthly excess +1.78 pp overall
  (train 3.44, test 1.12). Adding `vol_normal` raised it to +3.77 pp overall
  (train 3.21, test 4.07) and cut the worst month from -63.07 to -25.84.
  Adding `not_risk_off` gave +2.27 pp overall (test 1.59). Adding `trend_up`
  gave only +0.90 pp (test -0.31). These are overlapping monthly windows and
  many tests; treat as exploratory.
- **Worst regimes often had higher later market returns.** High-vol months had
  next-12m equal-weight universe mean +44.5% versus +16.3% in normal-vol
  months; Risk-off months +28.8% versus Risk-on +15.2%; Deep drawdown +27.6%.
  This is descriptive and overlapping, not a timing rule. Do **not** turn
  "Risk-off" into an automatic no-buy signal.
- **Current snapshot is mixed and cautious.** Using saved wide prices to
  2026-12-14, the equal-weight index is above its 200-day average but only
  **26.2%** of wide tickers are above their 200-day average, and the scan
  shows **32.3%** above 200DMA. The factor context (latest saved 2026-10) is
  trend Up, vol 13.4% (Normal), drawdown -1.6%; the rule classifies the
  snapshot as **Risk-off** only because breadth is below 35%. This is a
  context note, not a buy/sell signal.
- **Recommendation:** keep the frozen rule. Do not add a regime gate or change
  score/status/ranks from this study. If shown, add a research-only "Market
  context" line with the date and plain meaning; keep the value/price rule as
  the main decision. The simple `off-high >=15% and above 200DMA` timing
  filter from the path worker remains the clearest research overlay.

## 2. Context definitions (all causal)

Factor context (`scratch/worker_round3_regime/build_context.py`):

- `mkt_total = (mkt_rf + rf) / 100` from `data/factors.csv`, compounded into
  `ff_index`; `ff_ma10` is its 10-month average.
- `ff_trend_up`: index > its 10-month average.
- `ff_dd`: index / running peak - 1.
- `ff_vol12`: 12-month rolling standard deviation of monthly market return x
  sqrt(12).

Price/sector context from `scratch/worker_price/price_panel.parquet`:

- `breadth_200`: share of stocks with price above their 200-day average that
  month.
- `breadth_mom`: share with positive 12-1 momentum.
- `disp_ret`: cross-sectional standard deviation of 1-month return (1/99
  winsorised inside the month).
- `disp_mom`: same for 12-1 momentum.
- `sector_disp`: standard deviation of sector mean 1-month returns across
  sectors with at least 5 stocks, using `data/sectors.csv`.
- Dispersion flags compare the current value with the **prior 24-month median
  shifted by one month** (at least 12 prior months), so they use no current or
  future information.

States:

| State | Rule |
|---|---|
| `trend_state` | Up if factor index > 10-month average, else Down |
| `vol_state` | High if 12-month market vol > 20%, else Normal |
| `breadth_state` | Strong if >=60% above 200DMA, Weak if <40%, else Mixed |
| `dd_state` | Deep if market drawdown <= -15%, else Normal |
| `disp_state` | High/Low by current return dispersion vs prior 24-month median |
| `regime` | Risk-off if trend down OR vol >25% OR breadth <35%; Risk-on if trend up AND vol <=20% AND breadth >=50%; else Neutral |

Month counts: Risk-on 125, Risk-off 39, Neutral 27; trend Up 158 / Down 33;
vol Normal 166 / High 25; breadth Strong 110 / Mixed 55 / Weak 26; drawdown
Normal 172 / Deep 19; dispersion Low 96 / High 95.

## 3. Tests run

### 3.1 Shared harness (annual panels, 9 masks x 3 universes)

Rules: `ey10_below_high15`, `ey8_below_high15`, `c05_ey8_quality_trend`, plus
six pre-registered overlays on `ey10` (`trend_up`, `vol_normal`,
`breadth_ok`, `not_deep_dd`, `not_risk_off`) and `c05` (`not_risk_off`).
`n_tested = 9` per universe; train <=2017, test >=2018.

| Panel | Rule | n | Names/yr | Mean excess pp | t | Shuffle p | Bonferroni p | Halves | Worst pp |
|---|---|---:|---:|---:|---:|---:|---:|---|---:|
| large | `ey10_below_high15` | 558 | 37.2 | +3.47 | 1.23 | 0.025 | 0.98 | +4.18 / +2.67 | -11.09 |
| large | `ey10_trend_up` | 428 | 32.9 | +3.76 | 1.17 | 0.008 | 1.00 | +3.89 / +3.60 | -11.09 |
| large | `ey10_vol_normal` | 434 | 33.4 | +0.98 | 0.39 | 0.26 | 1.00 | +4.18 / -4.12 | -11.09 |
| large | `ey10_breadth_ok` | 328 | 29.8 | +2.98 | 1.02 | 0.11 | 1.00 | +6.15 / -0.83 | -11.09 |
| large | `ey10_not_deep_dd` | 428 | 32.9 | +3.76 | 1.17 | 0.008 | 1.00 | +3.89 / +3.60 | -11.09 |
| large | `ey10_not_risk_off` | 428 | 32.9 | +3.76 | 1.17 | 0.008 | 1.00 | +3.89 / +3.60 | -11.09 |
| large | `c05_ey8_quality_trend` | 38 | 2.9 | +8.97 | 1.48 | 0.09 | 0.62 | +6.16 / +11.37 | -30.97 |
| mid | `ey10_below_high15` | 330 | 23.6 | +2.23 | 0.78 | 0.17 | 1.00 | +2.31 / +2.16 | -16.92 |
| mid | `ey10_trend_up` | 280 | 21.5 | +1.65 | 0.55 | 0.25 | 1.00 | +2.31 / +0.88 | -16.92 |
| mid | `ey10_vol_normal` | 248 | 20.7 | +0.33 | 0.11 | 0.46 | 1.00 | +2.31 / -2.43 | -16.92 |
| small | `ey10_below_high15` | 466 | 31.1 | +1.02 | 0.49 | 0.34 | 1.00 | +0.75 / +1.32 | -9.27 |
| small | `c05_ey8_quality_trend` | 40 | 3.1 | +17.43 | 2.04 | — | — | +24.72 / +11.19 | -17.90 |

Full rows for all 27 tests are in `harness_results.csv`. **0 strict passes.**
The 4 exploratory passes are the large-cap `ey10` base and the `trend_up`,
`not_deep_dd`, `not_risk_off` overlays, all with Bonferroni p >= 0.98.
`c05` small is thin (40 signals over 13 years, ~3 per year) and fails the
worst-year/thin/Bonferroni checks; it also has `beat_universe_pct` = 50.0%
(the gate needs >50%) and Bonferroni p = 0.18.

### 3.2 Annual overlays: train vs test

From `annual_overlays.csv` (yearly spread, winsorised, pp):

| Overlay | Large all | Large test 2018-25 | Mid all | Mid test | Small all | Small test |
|---|---:|---:|---:|---:|---:|---:|
| `ey10` base | +3.47 | +2.67 (t 0.53) | +2.23 | +1.73 | +1.02 | +0.71 |
| `ey10_trend_up` | +3.76 | +3.60 (t 0.62) | +1.65 | +0.57 (t 0.14) | +0.83 | +0.29 (t 0.10) |
| `ey10_vol_normal` | +0.98 | -4.12 (t -1.40) | +0.33 | -2.24 (t -0.71) | -0.38 | -2.42 (t -1.21) |
| `ey10_breadth_ok` | +2.98 | -0.83 (t -0.18) | — | — | — | — |
| `c05_not_risk_off` | +9.81 | — | +9.65 | — | — | — |

The `vol_normal` and `breadth_ok` overlays are not stable out of sample. In
this sample the `not_risk_off` overlay selected the same rows as `trend_up`
(428 large signals vs 558 for the base), removing 130 signals; it is not
identical to the base. Its large test edge is higher than the base, but the
mid and small test edges are lower.

### 3.3 Monthly price rule by regime

`high85_trend200_mom` base: 8,781 signals, 191 months, mean winsorised
excess **+1.78 pp** (train +3.44, test +1.12), median monthly excess -6.81%,
43.6% of signals beat the same-month universe, worst month -63.07 pp,
November spread +6.77 pp (t 1.70, 11/16 positive years).

| Overlay | Kept share | All months mean excess w | Train | Test | Worst month |
|---|---:|---:|---:|---:|---:|
| none (base) | 100% | +1.78 | +3.44 | +1.12 | -63.07 |
| `O1_mom_trend_up` | 83.2% | +0.90 | +3.64 | -0.31 | -63.07 |
| `O2_mom_vol_normal` | 82.4% | +3.77 | +3.21 | +4.07 | -25.84 |
| `O3_mom_breadth_ok` | 86.5% | +1.22 | +3.76 | +0.14 | -63.07 |
| `O4_mom_not_deep_dd` | 93.4% | +1.93 | +3.69 | +1.26 | -63.07 |
| `O5_mom_not_risk_off` | 77.8% | +2.27 | +3.68 | +1.59 | -25.84 |
| `O6_high80_trend_up` | 86.9% | -0.46 | -0.21 | -0.58 | -58.24 |

State split for `high85_trend200_mom` (mean winsorised excess, pp):

- Vol Normal +3.77 (166 months) vs High -7.60 (25 months).
- Risk-off +0.04 (39 months) vs Risk-on +3.28 (125) vs Neutral -2.14 (27).
- Trend Up +0.90 (158) vs Down +6.12 (33).
- Breadth Strong +3.43 (110) vs Mixed -2.89 (55) vs Weak +5.32 (26).
- Deep drawdown -0.34 (19) vs Normal +1.93 (172).
- Dispersion high +1.57 (95) vs low +1.96 (96).

These splits are small-sample, overlapping and not independent tests. They
show why a simple "only buy in Risk-on" rule is not supported: trend-down and
weak-breadth periods had higher later excess in this sample.

### 3.4 Value rule by earnings-yield dispersion (descriptive)

For `ey10_below_high15`, using the causal prior-year dispersion split
(`ey_disp_causal_state`):

| Panel | High dispersion | Low dispersion |
|---|---|---|
| large | +7.33 pp (118 signals, 2 years) | +3.44 pp (294, 10 years) |
| mid | +14.89 pp (3 years) | -1.09 pp (8 years) |
| small | +2.22 pp (8 years) | -1.84 pp (4 years) |

The direction is interesting (value works better when valuations are more
dispersed) but the causal split has only 2-10 active years per bucket and an
Unknown bucket; treat it as a hypothesis for a longer sample, not a rule.

## 4. Current snapshot context (descriptive)

`wide_prices.parquet` ends 2026-12-14 for broad coverage; factor context is
latest saved 2026-10.

- Equal-weight index 9.08 vs 200-day average 7.92 (above), drawdown from
  2024 high -1.1%, 1-year vol 51.0%.
- Wide tickers: 26.2% above 200DMA, 32.5% positive 12-1 momentum
  (5,773 tickers). Whole-market scan (2026-12-28): 32.3% above 200DMA,
  42.1% positive 12-1 momentum, median 30.6% below 52W high.
- Factor context: trend Up, 12-month vol 13.4% (Normal), drawdown -1.6%.
- Classified state: trend Up, vol Normal (factor), breadth Weak, regime
  Risk-off (because breadth <35%). Sector breadth 1-month 9.1% positive,
  sector dispersion 3.76%.

Plain meaning: the broad price trend is up and market drawdown is small, but
most stocks are below their 200-day average and breadth is narrow. A sharp
selloff in the last few months left many names well below their highs. This
is a **mixed, cautious** context; it is not a signal to buy or avoid.

## 5. Files written

All under `scratch/worker_round3_regime/`:

- `build_context.py`, `analysis.py`
- `context_monthly.csv`, `context_summary.json`
- `ey_dispersion_by_year.csv`, `context_forward_returns.csv`
- `monthly_rules.csv`, `monthly_rule_by_state.csv`, `monthly_overlays.csv`
- `annual_rules.csv`, `annual_rule_by_state.csv`, `annual_overlays.csv`
- `harness_results.csv`, `snapshot_context.json`, `run.log`

## 6. Limits and checks

- Not point-in-time fundamentals; annual July rows; overlapping monthly
  windows; no transaction costs in this worker's tables; close-only prices;
  incomplete delisted coverage; sector map covers S&P 500 names only.
- Factor context is monthly and one month lagged relative to July panel rows
  (prior-month end), which is causal but coarse.
- `run.log` shows the analysis completed and wrote all tables. `build_context`
  and `analysis` exited 0. I did not rerun them after the runner restart; I
  read the saved outputs and wrote this report from them.
- Recommendation: research-only market-context line, no frozen-rule change.
