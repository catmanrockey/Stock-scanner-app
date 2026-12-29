# Round-four dip worker — "in a dip with good evidence they are doing good"

Date: 2026-12-29. Research only. No production code, data, app file, frozen
score, weight, rank, buy-zone rule, alert, `reports/decisions.md` or another
worker's file was changed. Work is under `scratch/worker_round4_dip/` only.

## 1. Bottom line

- I tested **10 pre-registered "dip + good data" rules** on the saved annual
  panels (12,789 rows, 1,327 tickers, 2010-2025, large/mid/small) and
  pre-registered two interaction tests. The rules were fixed in
  `scratch/worker_round4_dip/preregistration.md` before any result was read.
- **No rule passes the strict evidence bar: 0 strict passes in 60
  candidate-universe-period comparisons** (10 rules x 3 universes x 2 periods).
  **7 comparisons pass the weaker exploratory gate**, all in mid or small
  caps; every one fails the Bonferroni check (n=72), most fail
  `beat universe > 50%`, and some have a very bad year. They are not proven.
- **"Good data" did not work better in dips than near highs.** The
  difference-in-differences is negative for the good-data level score in all
  three universes (-0.87 large, -7.43 mid, -6.12 small, in pp), and the
  improving score is mixed (+6.53 mid, +8.21 small, -0.42 large) with t
  statistics below 1 except one negative small-cap value (-1.75). No
  reliable interaction.
- **Dip plus good data adds little beyond the already-known trend filter.**
  The simple reference `off-high >=15% & above 200DMA` gave +6.66 pp in small
  caps (full) and +5.80 pp in small holdout, better than or similar to most
  "good data" rules. The good-data level alone was about flat everywhere
  (+0.18 / -0.13 / -0.29 pp). So the evidence still points to the **dip depth
  and 200DMA trend**, not to "good data" as the missing edge.
- **Deep vs moderate dips did not give a clean new rule.** Deep dips
  (30-45% off high) with good data had large-cap +3.03 pp (n=322, both halves
  positive but second half -0.76, worst -18.7) and small +1.91; moderate dips
  (15-30%) with good data were negative in large (-2.64) and mid (-0.67),
  +4.73 small. No monotonic story across universes.
- **The best-looking exploratory rows are thin and unstable across the
  train/test split.** `R08_dip15_good_mom12` in mid caps: full +12.67 pp
  (t 2.74, both halves positive, worst -14.12, n=129, 9.2 names/yr), but
  holdout only +4.88 pp and large holdout -5.51 pp. `R05` stable dip+good in
  small caps: full +6.44 (worst -26.5) and holdout +10.55 (n=78, 9.8/yr),
  but Bonferroni p 0.54 and beat universe 53.8%. Do not use as a rule.

## 2. Data and method

- Source: `scratch/worker_composite/common_panel.csv.gz` (12,789 annual July
  rows, 1,327 tickers, 2010-2025) merged with extra fields from
  `data/panel.csv`, `data/panel_mid.csv`, `data/panel_sp600.csv` on
  `(panel, ticker, year)`: `gpa, noa, asset_growth, cfo_a, gp_margin, rev1m,
  peg, max_ret, mom`.
- Fundamental changes were computed inside `(panel, ticker)`, sorted by year,
  only when the previous row is exactly `year - 1`:
  `d_fscore, d_roic, d_roa, d_fcf_a, d_accruals, d_gp_margin`. Improvement is
  `d_fscore > 0`, `d_roic > 0`, `d_roa > 0`, `d_fcf_a > 0`, `d_accruals < 0`,
  `d_gp_margin > 0`. Prior-year rows only, so no future data is used.
- Dip = `off_high_52 = 1 - close / 52W high`.
- Shared harness: `tools/safe_buy_eval.py:evaluate_mask` (`--check` passed).
  Periods: full 2010-2025 and holdout 2018-2025. 100 within-year shuffles,
  200 bootstraps, horizons on. Strict gates are the shared ones. Bonferroni
  `n_tested = 72` (60 candidate comparisons + 12 interaction checks).
- Costs: same simple approximation as round three (equal weight, one-way
  turnover = 0.5 x sum |weight change|, cost = one-way turnover x 1.0%, i.e.
  0.5% per side, no taxes or slippage). Costs are 0.74-0.97 pp/year for these
  low-turnover annual rules (82-97% one-way turnover).
- Train/test split (2010-2017 vs 2018-2025) was also computed as a simple
  winsorised yearly spread and is in `train_test_splits.csv`.

### Pre-registered rules (all fail closed on missing fields)

1. `R01_dip15_good_level`: off >= 15% AND F-score >= 5 AND accruals <= 0.03 AND
   FCF/assets > 0 AND ROIC > 0.
2. `R02_dip15_good_quality`: off >= 15% AND F-score >= 6 AND ROIC >= 0.08 AND
   accruals <= 0.03 AND Altman >= 1.8.
3. `R03_dip15_improving`: off >= 15% AND d_F-score >= 1 AND d_ROIC > 0 AND
   d_accruals <= 0.
4. `R04_dip15_level_plus_improving`: off >= 15% AND F >= 5 AND ROIC > 0 AND
   accruals <= 0.03 AND d_ROIC > 0.
5. `R05_dip15_good_above200_stable`: R01 AND price above 200DMA AND 3-month
   return >= -10%.
6. `R06_moderate_dip15_30_good`: 15% <= off < 30% AND F >= 5 AND ROIC >= 0.05
   AND accruals <= 0.03 AND above 200DMA.
7. `R07_deep_dip30_45_good`: 30% <= off < 45% AND F >= 5 AND FCF/assets > 0
   AND accruals <= 0.05.
8. `R08_dip15_good_mom12`: R01 AND 12-1 momentum > 0.
9. `R09_dip15_good_no_heavy_sell`: R01 AND not heavy insider selling 3m
   (missing/False before coverage counts as no recorded heavy selling; this is
   a weak "not recorded" flag).
10. `R10_dip15_good_si_drop_holdout`: R01 AND short data present AND short
    interest fell >= 20%. Short data starts 2018, so full-period active-year
    gate is expected to fail; thin sample.

Reference rows (not new candidates): all rows, `off >= 15%`,
`off >= 15% & above 200DMA`, and R01 good level without the dip requirement.

## 3. Results — strict and exploratory

Full tables: `harness_results.csv`, `sample_counts.csv`. Values below are
winsorised yearly excess in pp, gross of cost; net = gross minus 0.74-0.97 pp
estimated cost per year. Full period, 2010-2025:

| Rule | Large: n / names-yr / pp / t | Mid: n / names-yr / pp / t | Small: n / names-yr / pp / t |
|---|---|---|---|
| `R01_dip15_good_level` | 1107 / 69.2 / +0.52 / 0.27 | 517 / 36.9 / +2.09 / 1.10 | 724 / 48.3 / +0.19 / 0.11 |
| `R02_dip15_good_quality` | 647 / 40.4 / -0.79 / -0.44 | 304 / 21.7 / -2.10 / -1.04 | 331 / 22.1 / +0.13 / 0.04 |
| `R03_dip15_improving` | 180 / 12.0 / -1.79 / -0.54 | 71 / 5.5 / +4.95 / 0.53 | 123 / 8.8 / +3.77 / 1.28 |
| `R04_dip15_level_plus_improving` | 732 / 48.8 / -1.64 / -0.60 | 291 / 22.4 / +8.18 / 1.59 | 471 / 33.6 / +0.91 / 0.47 |
| `R05_dip15_good_above200_stable` | 112 / 7.5 / +5.06 / 0.99 | 72 / 5.5 / -2.17 / -0.45 | 113 / 8.7 / +6.44 / 1.40 |
| `R06_moderate_dip15_30_good` | 137 / 8.6 / -2.64 / -0.51 | 71 / 5.1 / -0.67 / -0.12 | 132 / 8.8 / +4.73 / 1.03 |
| `R07_deep_dip30_45_good` | 322 / 20.1 / +3.03 / 0.81 | 163 / 12.5 / -1.00 / -0.20 | 224 / 17.2 / +1.91 / 0.54 |
| `R08_dip15_good_mom12` | 333 / 20.8 / +0.45 / 0.16 | 129 / 9.2 / +12.67 / 2.74 | 250 / 16.7 / +1.13 / 0.36 |
| `R09_dip15_good_no_heavy_sell` | 696 / 43.5 / +0.89 / 0.44 | 378 / 27.0 / +3.10 / 1.09 | 553 / 36.9 / +0.34 / 0.22 |
| `R10_dip15_good_si_drop` | 30 / 4.3 / -1.10 / -0.12 | 17 / 2.4 / +3.14 / 0.34 | 17 / 2.4 / -6.98 / -0.70 |

Holdout 2018-2025 (full table in `harness_results.csv`): the main pattern is
weaker. `R01` large -0.02, mid -0.62, small +0.78. `R02` +0.13 / -1.54 / +3.66.
`R04` +1.01 / +0.13 / -0.76. `R05` +11.81 / -5.91 / +10.55. `R08`
-5.51 / +4.88 / -0.48. `R06` +2.47 / -9.34 / +10.09. Half-to-half changes
and train/test changes are large, which is why nothing is proven.

### The 7 exploratory passes (all fail strict; Bonferroni p is for n=72)

| Rule | Universe | Period | n / names-yr | Gross pp | t | Shuffle p | Bonf p | Halves | Worst yr | Beat universe |
|---|---|---|---:|---:|---:|---:|---:|---|---:|---:|
| `R02_dip15_good_quality` | small | holdout | 256 / 32.0 | +3.66 | 0.97 | 0.069 | 1.00 | +6.09 / +1.24 | -16.73 | 48.4% |
| `R04_dip15_level_plus_improving` | mid | full | 291 / 22.4 | +8.18 | 1.59 | 0.010 | 1.00 | +17.53 / +0.17 | -7.66 | 50.2% |
| `R05_dip15_good_above200_stable` | small | full | 113 / 8.7 | +6.44 | 1.40 | 0.040 | 1.00 | +4.01 / +8.52 | -26.52 | 49.6% |
| `R05_dip15_good_above200_stable` | small | holdout | 78 / 9.8 | +10.55 | 2.44 | 0.040 | 0.54 | +6.14 / +14.97 | -4.63 | 53.8% |
| `R06_moderate_dip15_30_good` | small | full | 132 / 8.8 | +4.73 | 1.03 | 0.099 | 1.00 | +3.90 / +5.69 | -29.23 | 47.7% |
| `R06_moderate_dip15_30_good` | small | holdout | 94 / 11.8 | +10.09 | 1.95 | 0.020 | 1.00 | +9.82 / +10.36 | -3.61 | 53.2% |
| `R08_dip15_good_mom12` | mid | full | 129 / 9.2 | +12.67 | 2.74 | 0.010 | 0.22 | +19.50 / +5.83 | -14.12 | 53.5% |

Train/test check (simple winsorised spread):
- `R04` mid: train +21.06 pp (5 years) vs test +0.13 pp (8 years). Not stable.
- `R08` mid: train +23.05 vs test +4.88; large train +6.42 vs test -5.51;
  small train +2.96 vs test -0.48. Not stable across universes or halves.
- `R05` large train -2.66 vs test +11.81, worst year -28.16; mid test -5.91;
  only small is positive in both halves (+6.14/+14.97 in holdout) but n=78
  and worst year -26.52 in full sample. Fragile.
- `R06` mid train +10.88 vs test -9.34; small test +10.09 but worst year
  -29.23 in full. Fragile.

### Reference rows (same panels, not new candidates)

| Reference | Large full | Mid full | Small full |
|---|---:|---:|---:|
| `REF_good_level_no_dip` (good data alone) | +0.18 (t 0.53) | -0.13 (t -0.19) | -0.29 (t -0.42) |
| `REF_off15` (dip alone) | +0.33 (t 0.17) | +1.70 (t 1.13) | +2.23 (t 2.09, exploratory) |
| `REF_off15_above200` | +0.04 (t 0.01) | +4.63 (t 0.93, exploratory) | +6.66 (t 2.39, exploratory) |

This confirms the earlier finding: the simple `off-high >=15% + above 200DMA`
filter is at least as good as the new "dip + good data" rules in mid and small
caps, and "good data" alone is flat. None of these reference rows is strict.

## 4. Interaction — does good data work better in a dip?

Pre-registered `I1` (good-data level score) and `I2` (improving score):
top quintile minus bottom quintile of the score inside the group, using
winsorised excess versus the full universe in each year. Full table:
`interaction_results.csv`. Values are pp; `dip - near_high` is the
difference-in-differences (positive would mean good data matters more in a
dip).

| Universe | Score | Dip spread | Near-high spread | Dip minus near-high |
|---|---|---:|---:|---:|
| large | I1 level | +1.82 | +2.69 | -0.87 |
| large | I2 improving | -0.38 | +0.04 | -0.42 |
| mid | I1 level | -0.82 | +6.61 | -7.43 |
| mid | I2 improving | +3.35 | -3.18 | +6.53 |
| small | I1 level | -6.66 | -0.54 | -6.12 |
| small | I2 improving | -0.37 | -8.58 | +8.21 |

All spreads have few years (12-16) and |t| below 1.1 except one small-cap
improving result (t -1.75). The level score has a **negative interaction in
all three universes**; the improving score is mixed. There is no evidence
that "doing good" fundamentals help more in a dip than near a high.

## 5. Snapshot check (descriptive only, 2026-12-28 scan)

`snapshot_dip_check.csv` applies the dip groups and a simple good-data proxy
to the 18 `IN BUY ZONE` rows and the 8 example names (17 unique rows shown
because examples overlap). Proxy checks (snapshot fields, percent units):
F-Score >= 5, Accruals <= 3%, Altman Z >= 1.8, FCF/EV > 0, ROIC Spread > 0,
ROE > 0. These are **one-date proxies, not the panel fundamentals**, and the
proxy passes on almost every buy-zone name (17 of 18), so it is **not
discriminating** and cannot be backtested.

| Group | Names |
|---|---|
| Not a dip (off < 15%) | BBY (13.8% off high) |
| Moderate dip 15-30% | ACN, BRC, EVR, FCFS, HAL, HRB, MLI, PRDO, SAIC, UHS, UNH |
| Deep dip 30-45% | ADBE, EZPW, LOPE, MAT, MCY |
| Very deep >=45% | ENS (45.6%) |

Only **5** of the 17 are above their 200DMA: ACN (22.4% off), BBY (not a
dip), HRB (17.8%), SAIC (16.3%), UHS (18.8%). Under the proxy these four
(ACN, HRB, SAIC, UHS) are the only "moderate dip + above 200DMA + good-data
proxy" names. This is a **descriptive watch list only**; the backtest above
does not prove the good-data layer, and news safety is not tested here (see
the news worker).

## 6. Failure reasons and limits

- **Not point-in-time fundamentals.** Panels are annual July snapshots;
  restatements can leak. Fundamental changes use the prior-year panel row
  only, but that row may itself be restated.
- **Annual observations and 16 years.** Only 16 annual cohorts; holdout is 8
  years. Cross-sectional correlation makes t-stats optimistic; the mid/small
  exploratory results have few names per year.
- **Multiple testing.** 60 candidate comparisons + 12 interaction checks;
  Bonferroni n=72 makes every candidate p 0.22-1.00. Prior research already
  tried many related rules, so true multiple-testing pressure is higher.
- **Survivorship / membership proxy.** Panels use current/historical
  membership proxies, not strict point-in-time index membership; delisted
  names are incomplete. Close-only prices, no liquidity, volume, bid/ask or
  market impact; costs are a simple 0.5% per side.
- **"Good data" is broad.** At the panel level, the good-data defaults
  (F >= 5, ROIC > 0, accruals <= 3%, FCF > 0) select 40-70 names/year, so
  they are not very selective; stricter quality (R02) did worse, not better.
- **Insider/short flags.** `heavy_sell_3m` is recorded as False when data is
  missing, so R09 is weak; short-interest data starts 2018, so R10 cannot
  pass the full-period year gate. Both were tested anyway and were thin/weak.
- **Snapshot proxy not comparable.** Snapshot `ROIC Spread %`, `FCF/EV %`
  and `Accruals %` are different definitions from panel `roic`, `fcf_a`,
  `accruals`; the snapshot is one date with no forward return.
- **No dollar safe-buy level.** This worker tested selection rules, not a
  price ceiling. Any future use must keep `min(frozen safe, ...)` and never
  raise the frozen safe buy.

## 7. What would prove it

- Strict pass on strict point-in-time fundamentals with delisted names, costs
  and turnover, in more than one universe and both halves, with >=5 names in
  most years, worst year >= -15 pp, Bonferroni p <= 0.05 counting every rule
  tried (including all earlier waves), and a pre-registered forward test on
  saved future scans. Nothing here meets that bar; the frozen rule should
  stay unchanged.

## 8. Files

Under `scratch/worker_round4_dip/`:
- `preregistration.md` — rules and protocol fixed before results.
- `run_dip.py` — reproducible script.
- `dip_panel.pkl` — merged panel with change features and scores.
- `harness_results.csv` — all 78 harness rows (60 candidates + 18 references).
- `sample_counts.csv` — selected counts by rule/universe/year.
- `interaction_results.csv` — I1/I2 interaction table.
- `train_test_splits.csv` — 2010-2017 vs 2018-2025 simple spreads.
- `snapshot_dip_check.csv` — snapshot descriptive table.
- `compact_results.txt`, `run.log`, `summary.json`.

Checks run:
- `/tmp/venv/bin/python tools/safe_buy_eval.py --check` — PASS.
- `/tmp/venv/bin/python scratch/worker_round4_dip/run_dip.py` — exit 0.

Nothing was committed or pushed.
