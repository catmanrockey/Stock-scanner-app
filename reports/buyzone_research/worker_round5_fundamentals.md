# Round-five worker: fundamentals and valuation buy-zone rules (no pass-count)

Date: 2026-12-29. Research only. No production code, app file, frozen score,
buy-zone rule, alert or `reports/decisions.md` was changed.

## 1. Bottom line

- I pre-registered and tested **10 new fundamental/valuation buy-zone rules**
  on three annual panels (large, mid, small): **30 rule-universe comparisons**
  in total. **0 of 30 pass the strict bar. 1 of 30 is an exploratory pass**, and
  it is in small caps only.
- **None of the 10 is "good" under the round-five definition.** No rule is
  positive in both large and mid caps with positive halves, >=5 names per year
  and worst year >= -15 pp.
- The base pullback band (10-25% below the 52W high and above the 200-DMA — the
  SWK/SPOK/ECPG profile) was **not** a working zone by itself: large -1.42 pp
  (t -0.71), mid +0.68 pp, small +0.69 pp; beat-universe 42-46%.
- Adding fundamentals to that pullback band did not rescue it in large or mid
  caps. The only exploratory pass is `F06_cheap_vs_own_history_pb` in small
  caps: +8.15 pp, both halves positive, shuffle p 0.06, but worst year
  -25.58 pp, beat-universe 49.5%, Bonferroni p 1.00, and large/mid are
  negative. It is not usable.
- Among names 10-25% off their 52W high and above the 200-DMA, **no
  fundamental has a strong link to next-year excess**. The strongest rank
  correlations are weak (|Spearman| <= 0.08). Details in section 5.

## 2. What was tested (pre-registered before results — see `PREREGISTRATION.md`)

Data: `data/panel.csv` (large, 2010-2025, 6,824 rows), `data/panel_mid.csv`
(mid, 2012-2025, 2,700), `data/panel_sp600.csv` (small, 2011-2025, 3,265),
merged to price features at the annual July date from
`scratch/worker_validation/panel_price_features.csv.gz`. Multi-year fields use
only t-1, t-2, t-3. Risk-free rate is the previous calendar year's mean monthly
`rf` from `data/factors.csv`, annualised. **The panels are not strict
point-in-time**; restatements can leak. Hands-on tests used the shared harness
`tools/safe_buy_eval.py:evaluate_mask` (`--check` passed), 150 within-year
shuffles, 200 bootstraps, seed 20261229, Bonferroni n = 30 (10 rules x 3
universes). Train = 2010-2017, holdout = 2018-2025.

**Base band "PB"** = `off_high_52` between 10% and 25% **and** `px_vs_200 > 0`.
PB alone is a reference row, not one of the 10 ideas.

| # | Rule | Exact definition (all fail closed; all include PB) |
|---|---|---|
| F01 | `F01_roic_persist_pb` | ROIC >= 0.12 in each of years t, t-1, t-2 |
| F02 | `F02_roic_uptrend_pb` | ROIC >= 0.08 and ROIC - mean(ROIC t-1, t-2) >= 0.02 |
| F03 | `F03_cash_conversion_pb` | ROA > 0 and CFO/assets >= ROA and accruals <= 0.03 |
| F04 | `F04_profit_stability_pb` | ROA > 0 in years t, t-1, t-2 and std of the three ROAs <= 0.03 |
| F05 | `F05_fcf_erp_pb` | FCF/assets > 0 and FCF/assets - prior-year annualised risk-free rate >= 0.03 |
| F06 | `F06_cheap_vs_own_history_pb` | EY > 0, at least 2 of prior 3 EYs present, and EY >= 1.25 x median(prior 3 EY) |
| F07 | `F07_capital_allocation_pb` | shareholder yield >= 2%, net share change <= 0, FCF/assets > 0 |
| F08 | `F08_growth_streak_pb` | revenue growth > 0 in years t, t-1, t-2, EY > 0, EY percentile in year >= 0.50 |
| F09 | `F09_rank_band_quality_pb` | EY percentile in year 0.50-0.90, ROIC percentile >= 0.60, ROA > 0 |
| F10 | `F10_safety_gate_pb` | Altman Z >= 3.0, Ohlson O <= -2.0, FCF/assets > 0, accruals <= 0.03 |

These are new relative to the prior EY/FCF/Graham/PEG floors and the round-four
"dip + good data" rules: ROIC persistence and trend, cash conversion
(CFO/assets vs ROA), three-year profit stability, FCF yield over the
risk-free rate, valuation versus the stock's own history, rank-band valuation,
revenue-growth streaks, and a strict safety gate. The 13-test pass-count is
not used by any rule.

## 3. Results — all 30 comparisons (full period, winsorised yearly excess vs the same-year universe)

`n` = total selected rows; `names/yr` = average names in active years;
`h1/h2` = first half / second half mean excess (pp); `worst` = worst-year
excess (pp); `beat` = % of selected rows that beat the universe; `holdout` =
2018-2025 mean excess (pp).

### Large caps (2010-2025, 16 years; Bonferroni n=30)

| Rule | n | names/yr | excess pp | h1 | h2 | worst | beat % | t | p_shuffle | holdout | Verdict |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| PB reference | 704 | 44.0 | -1.42 | -1.86 | -0.97 | -13.01 | 42.8 | -0.71 | 0.91 | -0.97 | Reference; fail |
| F01 ROIC persistence | 196 | 14.0 | -0.80 | -0.72 | -0.86 | -21.50 | 49.0 | -0.26 | 0.58 | -0.86 | Fail |
| F02 ROIC uptrend | 139 | 9.9 | -3.08 | -2.39 | -3.61 | -23.07 | 42.5 | -1.02 | 0.92 | -3.61 | Fail |
| F03 Cash conversion | 569 | 35.6 | -0.29 | -0.28 | -0.29 | -14.18 | 44.1 | -0.13 | 0.58 | -0.29 | Fail |
| F04 Profit stability | 338 | 24.1 | -1.29 | 0.48 | -2.62 | -14.73 | 45.3 | -0.74 | 0.74 | -2.62 | Fail |
| F05 FCF over risk-free | 393 | 24.6 | -1.72 | -2.71 | -0.74 | -12.38 | 43.5 | -0.93 | 0.90 | -0.74 | Fail |
| F06 Cheap vs own history | 111 | 7.9 | -1.46 | -0.89 | -1.89 | -21.83 | 44.1 | -0.52 | 0.68 | -1.89 | Fail |
| F07 Capital allocation | 440 | 27.5 | -0.03 | -0.77 | 0.71 | -7.72 | 45.2 | -0.02 | 0.50 | 0.71 | Fail |
| F08 Growth streak | 24 | 2.2 | +2.12 | -2.43 | 3.83 | -23.55 | 58.3 | 0.33 | 0.36 | 3.83 | Fail (thin, halves, worst yr) |
| F09 Rank band + quality | 106 | 6.6 | +0.08 | -1.82 | 1.97 | -21.15 | 46.2 | 0.02 | 0.47 | 1.97 | Fail |
| F10 Safety gate | 190 | 11.9 | -0.75 | -2.21 | 0.71 | -16.83 | 45.8 | -0.25 | 0.60 | 0.71 | Fail |

### Mid caps (2012-2025, 14 years)

| Rule | n | names/yr | excess pp | h1 | h2 | worst | beat % | t | p_shuffle | holdout | Verdict |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| PB reference | 324 | 23.1 | +0.68 | 5.12 | -3.76 | -27.08 | 46.0 | 0.24 | 0.32 | -3.29 | Reference; fail |
| F01 ROIC persistence | 61 | 5.1 | -2.16 | -1.52 | -2.63 | -18.09 | 41.0 | -0.52 | 0.61 | -1.92 | Fail |
| F02 ROIC uptrend | 51 | 4.3 | -3.06 | -1.57 | -4.12 | -27.43 | 43.1 | -0.71 | 0.76 | -7.03 | Fail |
| F03 Cash conversion | 236 | 16.9 | +0.03 | 6.25 | -6.19 | -30.16 | 47.0 | 0.01 | 0.50 | -5.10 | Fail |
| F04 Profit stability | 98 | 8.2 | +1.23 | 1.57 | 0.99 | -13.75 | 52.0 | 0.45 | 0.42 | 1.27 | Fail (not significant) |
| F05 FCF over risk-free | 161 | 11.5 | +1.65 | 7.60 | -4.29 | -27.29 | 48.5 | 0.45 | 0.27 | -2.28 | Fail |
| F06 Cheap vs own history | 51 | 4.6 | -0.25 | 10.07 | -8.84 | -36.85 | 37.3 | -0.03 | 0.58 | -5.38 | Fail |
| F07 Capital allocation | 132 | 9.4 | +1.20 | 0.45 | 1.94 | -24.82 | 48.5 | 0.28 | 0.39 | 2.17 | Fail |
| F08 Growth streak | 10 | 1.4 | -9.38 | 4.36 | -14.87 | -24.02 | 30.0 | -1.72 | 0.75 | -10.33 | Fail |
| F09 Rank band + quality | 51 | 4.3 | +2.14 | 6.06 | -0.66 | -24.46 | 37.3 | 0.29 | 0.36 | -0.89 | Fail |
| F10 Safety gate | 89 | 6.4 | -1.35 | 1.76 | -4.46 | -56.26 | 44.9 | -0.22 | 0.60 | -1.82 | Fail |

### Small caps (2011-2025, 15 years)

| Rule | n | names/yr | excess pp | h1 | h2 | worst | beat % | t | p_shuffle | holdout | Verdict |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| PB reference | 526 | 35.1 | +0.69 | 1.88 | -0.67 | -6.83 | 42.4 | 0.55 | 0.34 | 0.72 | Reference; fail |
| F01 ROIC persistence | 142 | 10.9 | +2.32 | 6.57 | -1.32 | -24.42 | 42.3 | 0.67 | 0.31 | 0.92 | Fail |
| F02 ROIC uptrend | 112 | 10.2 | +0.63 | 5.10 | -1.93 | -36.04 | 41.1 | 0.11 | 0.48 | 2.91 | Fail |
| F03 Cash conversion | 341 | 24.4 | -0.55 | -0.17 | -0.94 | -10.55 | 40.8 | -0.30 | 0.57 | 0.59 | Fail |
| F04 Profit stability | 225 | 17.3 | +1.18 | 3.36 | -0.70 | -11.18 | 44.4 | 0.54 | 0.36 | 0.40 | Fail |
| F05 FCF over risk-free | 226 | 15.1 | +1.40 | 0.64 | 2.27 | -7.07 | 41.2 | 0.78 | 0.35 | 2.80 | Fail |
| F06 Cheap vs own history | 105 | 9.6 | **+8.15** | 11.86 | 6.04 | -25.58 | 49.5 | 1.49 | **0.06** | 9.88 | **Exploratory only**; worst yr and Bonferroni fail |
| F07 Capital allocation | 234 | 15.6 | +3.89 | -0.73 | 9.16 | -9.26 | 44.9 | 1.43 | 0.17 | 8.85 | Fail |
| F08 Growth streak | 26 | 2.9 | +0.74 | 8.26 | -5.28 | -35.61 | 42.3 | 0.12 | 0.54 | -6.33 | Fail |
| F09 Rank band + quality | 103 | 7.4 | +5.38 | 9.92 | 0.85 | -11.10 | 44.7 | 1.63 | 0.21 | 3.58 | Fail |
| F10 Safety gate | 122 | 8.7 | -4.08 | -0.47 | -7.68 | -52.60 | 40.2 | -0.86 | 0.87 | -5.08 | Fail |

No row has `passes_strict = True`. Only F06 small has `passes_exploratory =
True`. Its Bonferroni p is 1.00, beat-universe is 49.5% (below 50%), and its
worst year is -25.6 pp. It is not close to usable.

### Why the rules failed
- ROIC strength, improvement and persistence did not help in large or mid
  caps; the large-cap excess was negative for F01/F02.
- Cash conversion, profit stability, FCF-over-risk-free, capital allocation,
  rank-band quality and the safety gate were all weak or inconsistent across
  caps and halves. F04 is the only rule positive in both mid halves, yet its
  mean is only +1.23 pp (t 0.45, shuffle p 0.42, worst -13.75, beat 52.0%) and
  large caps are negative.
- The pullback band itself was weak in large caps (and mid/small flat), so
  fundamentals layered on it did not have a base edge to improve.
- Sample sizes were often fine (7-44 names/yr in large), so the failure is not
  only thin data. The exceptions F08 (1.4-2.9 names/yr) are both thin and
  unstable.

## 4. Train/holdout check
Full `train_holdout.csv` under the scratch folder. Highlights:
- F04 mid: train +1.14 pp, holdout +1.27 pp — consistent but weak and only one
  universe.
- F05 small: train -0.20, holdout +2.80; F07 small: train -1.78, holdout
  +8.85 — both driven by the later period; not reliable.
- F06 small exploratory: train +3.54, holdout +9.88 — later-period driven,
  worst year -25.6 pp.
- Most large-cap rules were negative in both train and holdout.

## 5. Descriptive question: among 10-25% off-high AND above-200-DMA names, which fundamentals link to next-year excess?

Post-registration descriptive study on 1,554 PB rows (large 704, mid 324,
small 526), 14-16 years. For each field, within each year I take the rank
correlation (Spearman) with winsorised next-year return, and the top-third
minus bottom-third mean return gap. **This is descriptive, not a set of tested
rules; it is for cycle 2 only.**

| Field | Years | Rows | Mean Spearman | Top minus bottom pp | t (yearly gap) |
|---|---:|---:|---:|---:|---:|
| Ohlson O (higher = more distress) | 16 | 1,236 | +0.080 | +5.22 | 1.45 |
| Earnings yield (EY) | 16 | 1,391 | +0.074 | +1.46 | 0.33 |
| ROIC change vs prior year | 15 | 1,173 | +0.069 | +1.64 | 0.51 |
| EY vs own prior-3y median | 15 | 1,178 | +0.068 | +3.08 | 0.74 |
| 1Y volatility (`vol`) | 16 | 1,554 | +0.062 | +11.44 | 2.51 |
| ROIC level | 16 | 1,385 | +0.051 | +0.38 | 0.09 |
| FCF/assets (and FCF minus RF) | 16 | 1,358 | +0.040 | +0.96 | 0.30 |
| Shareholder yield | 16 | 1,375 | +0.039 | +0.23 | 0.10 |
| Revenue growth | 16 | 1,554 | +0.025 | +3.79 | 0.84 |
| Prior-year ROIC | 15 | 1,195 | -0.023 | -3.95 | -0.99 |
| ROA 3-year std | 14 | 846 | -0.070 | -2.71 | -0.66 |
| Net operating assets (`noa`) | 16 | 1,475 | -0.069 | -1.61 | -0.68 |
| Gross profit/assets | 16 | 1,016 | -0.012 | -3.60 | -0.93 |
| Asset growth | 16 | 1,553 | -0.020 | -3.67 | -1.17 |
| Accruals | 16 | 1,551 | +0.011 | -0.93 | -0.24 |
| F-Score | 16 | 1,535 | -0.001 | -1.70 | -0.47 |

All rank correlations are weak (|rho| <= 0.08). The "higher Ohlson O is
positive" sign is the opposite of a safety story and is probably noise / a
junk rebound; "higher volatility is positive" contradicts the low-vol idea and
is likely a size/risk effect. EY, ROIC improvement and EY versus own history
are the only intuitively sensible positive signs, and even they have low t. No
fundamental strongly predicts next-year excess in this near-high pullback
subset.

## 6. The user's names (snapshot 2026-12-28, descriptive only)

| Ticker | Price | Off 52W high | Above 200-DMA | P/E | F-Score | ROE % | ROIC Spread % | FCF/EV % | Altman Z | Status |
|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---|
| SWK | 102.17 | 16.7% | yes | 18.3 | 7 | 9.4 | -2.8 | 9.9 | 2.2 | Tactical (no buy zone) |
| SPOK | 10.90 | 22.0% | yes | 12.4 | 5 | 12.8 | -3.4 | 16.4 | 3.6 | Cheap, not Core Quality |
| ECPG | 97.82 | 22.8% | yes | 6.2 | 5 | 34.5 | +20.8 | 16.0 | missing | Cheap, not Core Quality |

SWK/SPOK/ECPG are above their 200-DMA and 16.7-22.8% below their 52W high,
which is the pullback band studied here. They are **not near their 52W highs**
in the strict sense. None has a frozen safe buy. This study gives no rule that
validates them as buys; in particular, the PB pullback band alone was weak in
large caps. Full snapshot rows for these and BBY/MCY/HRB/SAIC/PRDO/EZPW are in
`scratch/worker_round5_fundamentals/snapshot_names.csv`. The panel rules cannot
be fully scored on the current snapshot because several panel fields
(3-year ROIC/ROA/EY history, Altman Z for ECPG, etc.) are missing there; no
current-snapshot rule result is claimed.

## 7. Limits and what cycle 2 could try

- Panels are not strict point-in-time; restatements can leak. The market
  sample ends in 2025; no delisted/foreign names beyond the panel construction.
- All 10 rules are annual July snapshots; they do not test intra-year timing or
  staged entry.
- The PB band covers 1,554 rows and 704 large-cap rows, so the mostly negative
  large-cap result is not from a tiny sample.
- Candidate directions for cycle 2 (not tested as rules here): combine
  EY-vs-own-history and ROIC improvement with a pullback band that is not
  capped at 25% off high; test the `off-high` band at different depths rather
  than fixed 10-25%; combine the weak positive signs (EY vs own history, ROIC
  trend) with the price structure worker's ideas; test volatility regime at
  entry properly. Any of these must be pre-registered and pass large **and**
  mid caps before anyone calls it good.
- No rule is called proven. No investment advice.

## 8. Files

- `reports/buyzone_research/worker_round5_fundamentals.md` — this report.
- `scratch/worker_round5_fundamentals/PREREGISTRATION.md` — rules written first.
- `scratch/worker_round5_fundamentals/run_fundamentals.py` — full script.
- `scratch/worker_round5_fundamentals/harness_results.csv` — full harness output (33 rows: 30 candidates + 3 PB references).
- `scratch/worker_round5_fundamentals/summary_all.csv` — compact joined summary.
- `scratch/worker_round5_fundamentals/train_holdout.csv` — train and holdout splits.
- `scratch/worker_round5_fundamentals/pb_descriptive.csv` — descriptive table.
- `scratch/worker_round5_fundamentals/snapshot_names.csv` — snapshot rows.
- `scratch/worker_round5_fundamentals/run.log` — run log.
- `scratch/worker_round5_fundamentals/summary.json` — metadata.

Reproduce: `/tmp/venv/bin/python scratch/worker_round5_fundamentals/run_fundamentals.py`
