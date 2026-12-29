# Path worker — how stocks move up and down

Date: 2026-12-29. Research only. No production file, frozen score, weight,
rank, buy-zone rule, alert, existing report or `reports/decisions.md` was
changed. Work is under `scratch/worker_round3_path/` only.

## 1. Bottom line

- I tested **new path and timing ideas** on saved month-end prices,
  2010-01 to 2025-11: **267,296 rows, 1,738 tickers, 191 months**. The main
  long-horizon test uses the **16 non-overlapping November cohorts**
  (**22,558 rows**); the short-horizon test uses month-end to next-month
  returns. All inputs are known at the month-end decision date.
- **No rule passes the strict evidence bar.** The shared harness found
  **0 strict passes** in 68 candidate-universe tests (23 all, 22 large because
  one candidate had <20 large-cap picks, 23 core panels). It found 19
  exploratory passes, all of which fail the strict `beat universe > 50%` check
  and the Bonferroni check; 5 also fail the worst-year check. Several are close
  to the already-tested `off15 + above 200DMA` baseline. Do not treat them as
  proven.
- **The clearest repeatable result is still the simple trend + not-near-high
  combination:** price at least 15% below its 52-week high and above its
  200-day average (`off15_above200_base`). Mean 12-month excess after
  per-year winsorisation was **+4.63 pp** (t 2.79, both halves positive,
  worst year -6.31 pp, 16 years active, ~116 names/yr) in the full universe;
  it was **+2.77 pp** in large caps and **+3.17 pp** in the core panels
  (large+mid+small). This is consistent with earlier workers. It is
  **exploratory**, not a safe-buy dollar rule.
- **New path findings mostly did not improve on that baseline:**
  - Absolute/time-series momentum (`12-1 > 0`, `6-1 > 0`, all three positive)
    and 200-day slope added **no edge** by themselves (12m spreads -0.02 to
    +0.15 pp, |t| < 0.3).
  - Relative strength (12-month return above the cross-sectional median) added
    a large-looking mean when layered on `off15 + above200`: **+8.30 pp**
    (n=519, 32 names/yr, halves +3.28/+13.33, worst -16.10 pp). It is thin,
    unstable and fails strict checks; use it only as a confidence note.
  - Trend quality (`12-1 momentum / 1Y volatility`) had almost no edge:
    top 20% gave +0.78 pp 12m (t 0.70); top 20% + above200 gave +1.09 pp
    (t 0.94). Reject as a standalone rule.
  - Low-volatility filters **hurt** in this sample: positive momentum + above
    200DMA + low 1Y volatility gave **-2.15 pp** 12m (t -1.84), and the lowest
    volatility quintile alone gave **-3.89 pp** (t -1.96). Do not add a
    low-volatility gate to the buy zone from this evidence.
  - Short-term oversold bounces are at best a weak timing hint, not a 12-month
    buy rule: `RSI(2) < 10` above 200DMA had a **+0.57 pp next-month** spread
    (t 2.01, 185 months) but **-6.85 pp 12-month** spread and a **-74.7 pp**
    worst year. `RSI(14) < 35` above 200DMA was tiny in the 12m sample and had
    a -75.4 pp worst year. Reject as a hard gate.
  - **Drawdown velocity did not give a clean, monotonic rule.** Among names at
    least 15% off their high and above 200DMA, fast 3-month drops (<= -20%)
    had only **24** November observations and a +45.5 pp mean excess (median
    +28.8 pp) with a worse next-year drawdown; slow declines (3m > -5%) had
    **1,570** observations and +4.20 pp mean excess (median -1.95 pp). The
    spread is driven by a tiny, volatile tail; do not add "buy slow drops /
    wait fast drops" as a rule yet.
  - Deep drawdowns have higher average 12-month returns but much higher risk:
    at 30-40% off high above 200DMA, mean excess **+9.35 pp** (n=238) with a
    mean next-year low of **-19.9%** and 37.9% chance of a -20% drawdown;
    at 0-5% off high, mean excess **-1.09 pp** (n=7,713) with a mean next-year
    low of **-16.2%**. Above 200DMA improves returns in every drawdown bucket
    versus below 200DMA. Near-high names (`off_high < 5%`) had a 12m spread of
    **-1.28 pp** (t -1.47).
  - Month-of-year differences are descriptive only: October has the highest
    average next-month return (+5.75%), July/August the weakest (-0.13% /
    -0.41%), but this is 16 years and not a stock-selection rule.
- **Practical reading:** use `off15 + above200` as a **WAIT / timing filter**
  on top of the frozen value rule (value still chooses what; path only says
  when not to buy). Relative strength can be an optional confidence label.
  Do not use absolute momentum, trend quality, low volatility, RSI, or
  drawdown velocity as hard buy rules. No path result proves a dollar safe-buy
  limit or replaces the frozen rule.

## 2. Exact rules and features tested

All features are computed at month-end from the saved daily adjusted closes
(no future prices):

- `off_high = 1 - close / 52-week high` (52-week high = 252-day rolling close
  maximum, at least 200 observations). `above200 = close > 200-day average`.
- `mom12_1 = close[-21] / close[-252] - 1`; `mom_6_1 = close[-21] /
  close[-126] - 1`; `mom_3_1 = close[-21] / close[-63] - 1`; `ret_3m =
  close / close[-63] - 1`; `ret_1m = close / close[-21] - 1`; `ret_1w =
  close / close[-5] - 1`.
- `vol_1y` = 252-day daily return standard deviation x sqrt(252); `vol_3m` =
  63-day; `vol_ratio_3m_1y = vol_3m / vol_1y`.
- `trend_quality (tq12) = mom12_1 / vol_1y`; `tq6 = mom_6_1 / vol_1y`;
  ranks are computed inside each decision month.
- `rsi14` / `rsi2` = Wilder RSI at month-end; `slope200_1m` = 200DMA /
  200DMA 21 trading days earlier - 1.
- `days_since_high` = trading days since the trailing 252-day closing high;
  `dd_change_3m` = current drawdown minus drawdown three monthly rows earlier.
- Relative strength: `rs12_top_tercile` = 12-month return rank >= 66.7% inside
  the decision month; `off15_above200_rs12_pos` = off-high >= 15%, above
  200DMA, and 12-month return rank >= 50%.
- Velocity: `off15_slow_above200` = off-high >= 15%, `ret_3m >= -5%`, above
  200DMA; `off15_fast_above200` = off-high >= 15%, `ret_3m <= -15%`, above
  200DMA.
- All rules can select zero names. Missing feature values fail closed.

Pre-registered candidates (23 total) are listed in section 4. I checked the
shared harness with `/tmp/venv/bin/python tools/safe_buy_eval.py --check`
before running it.

## 3. Data and method

- Source: `scratch/worker_round3_path/path_panel.parquet`, built from
  `scratch/worker_price/price_panel.parquet` plus extra daily-derived
  month-end features from `cache/daily_*.csv` and `cache/tiingo2_*.csv`.
  Builder: `scratch/worker_round3_path/build_path_features.py`.
- Coverage: 267,296 rows, 1,738 tickers, 191 months (2010-01 to 2025-11);
  22,558 November rows across 16 cohorts (2010-2025).
- Returns: existing 3/6/12-month forward returns from month-end closes.
  Per-period winsorisation uses the 1st/99th percentile inside each month
  (for 1-month) or each November cohort year (for 12-month). Excess is
  selected mean minus the equal-weight universe mean in the same period.
  "Spread" in the tables is the average of the active-period spreads (pp),
  with a t-statistic across periods. This is a simple spread t-stat, not a
  clustered regression.
- Feature IC: Spearman rank correlation inside each decision month with next
  month's excess return (191 months), and inside each November cohort with
  next-year excess return (16 years).
- Shared harness: `tools/safe_buy_eval.py:evaluate_mask`, applied to the
  November cohort with `fwd = fwd_12m`, `n_tested = 23` (the 23 candidates in
  this worker), 200 shuffles and 200 bootstraps, for three universe checks:
  all tickers, large-cap panel tickers, and core panels (large+mid+small,
  excluding `other`). The harness includes its own winsorisation, halves,
  worst-year, shuffle and Bonferroni checks; its horizon column uses the raw
  universe mean, so it can differ from the winsorised mean-spread column.
- Monthly 1-month observations are non-overlapping in time, but stocks in the
  same month are correlated; 3/6/12-month monthly panels would overlap, so the
  12-month test uses only November cohorts. Results are gross of costs and
  taxes.

## 4. Results

### 4.1 How each feature ranks next-period returns (IC)

Full table: `scratch/worker_round3_path/feature_ic.csv`.

| Feature | 1m rank IC | 1m t | 12m rank IC | 12m t |
|---|---:|---:|---:|---:|
| trend_quality (tq12) | +0.015 | 1.28 | +0.017 | 0.76 |
| mom12_1 | +0.015 | 1.30 | +0.015 | 0.70 |
| slope200_1m | +0.013 | 1.06 | +0.021 | 1.03 |
| ret_12m | +0.013 | 1.04 | +0.016 | 0.76 |
| dist_low (distance above 52W low) | +0.011 | 1.13 | +0.032 | 1.14 |
| px_vs_200 | +0.004 | 0.36 | +0.028 | 1.21 |
| ret_1m | -0.008 | -0.94 | +0.014 | 0.81 |
| rsi2 | -0.021 | -2.99 | -0.008 | -0.39 |
| rsi14 | -0.012 | -1.35 | +0.009 | 0.51 |
| vol_ratio_3m_1y | -0.011 | -1.63 | -0.015 | -0.84 |
| days_since_high | -0.007 | -0.72 | +0.004 | 0.23 |

No 12-month IC has |t| above 1.25. The short-term negative RSI(2) IC is the
only |t| near 3, but it is small in size and is not a 12-month edge.

### 4.2 Drawdown base rates (summary)

Full tables: `drawdown_base_rates_1m.csv`, `drawdown_base_rates_12m.csv`.
12-month values use November cohorts and winsorised excess.

| Off 52W high | Above 200DMA only: n | 12m excess (pp) | Hit 12m | Mean next-year low | Next-year low <= -20% |
|---|---:|---:|---:|---:|---:|
| 0-5% | 7,713 | -1.09 | 67.0% | -16.2% | 31.1% |
| 5-10% | 3,273 | -0.38 | 66.6% | -16.8% | 34.1% |
| 10-15% | 1,670 | +0.80 | 65.2% | -18.5% | 36.7% |
| 15-20% | 788 | +2.15 | 65.4% | -18.8% | 36.5% |
| 20-30% | 688 | +2.14 | 64.6% | -19.5% | 38.4% |
| 30-40% | 238 | +9.35 | 66.3% | -19.9% | 37.9% |
| 40%+ | 147 | +18.62 | 67.6% | -20.1% | 37.8% |

Below 200DMA, 15-20% off high was **-1.67 pp** (n=1,253) and 20-30% off was
**-2.37 pp** (n=2,120). Above 200DMA improved every bucket. Deep drawdowns
also have much larger positive outliers (mean next-year high +113% for the
40%+ above-200 bucket), so means overstate the typical outcome: the 40%+
above-200 median 12m return was +27.1% versus +10.8% at 0-5% off high, and
the chance of a -20% drawdown was similar. The 1-month monthly table was
almost flat across buckets (mean excess within about +/-0.7 pp); the 1-month
signal is noisy and small.

### 4.3 Drawdown speed / path shape

Full table: `velocity_table.csv`. All rows are names at least 15% off their
high, split by above/below 200DMA.

| Speed group (above 200DMA) | Monthly n | 1m excess (pp) | November n | 12m mean excess (pp) | 12m median excess (pp) | Mean next-year low |
|---|---:|---:|---:|---:|---:|---:|
| 3m return <= -20% | 313 | +2.94 | 24 | +45.50 | +28.78 | -21.5% |
| 3m return -20% to -10% | 2,022 | +0.68 | 135 | +3.12 | -1.54 | -25.0% |
| 3m return -10% to -5% | 1,769 | -0.20 | 132 | +0.18 | -5.44 | -24.1% |
| 3m return > -5% (slow) | 15,561 | +0.03 | 1,570 | +4.20 | -1.95 | -18.4% |
| Days since high <= 42 | 3,864 | +0.39 | 231 | +4.70 | -5.15 | -29.7% |
| Days since high 43-126 | 4,252 | +0.44 | 285 | +7.22 | -1.59 | -23.8% |
| Days since high > 126 | 11,549 | -0.09 | 1,345 | +3.70 | -1.95 | -16.6% |
| Drawdown worsened >=10 pp in 3m | 4,191 | +0.44 | 267 | +5.87 | -6.44 | -26.2% |
| Drawdown stable/improved | 13,155 | 0.00 | 1,372 | +3.47 | -1.27 | -17.5% |

Differences are not monotonic and the fast-drop cell is very small. Slow
decline had lower next-year drawdown than fast decline, which makes sense,
but the 12m mean excess of slow decline (+4.20) is close to the whole
off15+above200 group (+4.63). **Velocity did not produce a dependable extra
filter.**

### 4.4 All 23 candidate rules (full sample)

`m1` = monthly next-month spread (pp) and t; `m12` = November 12-month
spread (pp), t, first/second half, worst year, hit rate and selected count.
Full details: `candidate_results.csv`; train/test split: `candidate_splits.csv`.

| Candidate | 1m pp | 1m t | 12m n | 12m pp | 12m t | Half1 / Half2 | Worst yr | Hit |
|---|---:|---:|---:|---:|---:|---|---:|---:|
| tsmom12_pos | +0.01 | 0.17 | 13,193 | -0.02 | -0.04 | -0.27 / +0.23 | -3.79 | 65.4% |
| tsmom6_pos | -0.00 | -0.04 | 12,939 | +0.15 | 0.27 | -0.41 / +0.71 | -2.47 | 66.8% |
| tsmom_consensus_pos | -0.01 | -0.07 | 8,088 | -0.08 | -0.10 | -0.21 / +0.06 | -3.68 | 65.8% |
| slope200_pos_above200 | -0.04 | -0.34 | 11,847 | -0.09 | -0.15 | -0.49 / +0.31 | -3.77 | 66.4% |
| rs12_top_tercile | +0.11 | 0.92 | 7,036 | +1.34 | 1.32 | +0.24 / +2.43 | -3.57 | 66.0% |
| rs6_top_tercile | +0.05 | 0.52 | 7,372 | +0.82 | 0.91 | +0.01 / +1.63 | -5.33 | 65.8% |
| off15_above200_rs12_pos | +0.69 | 2.82 | 519 | +8.30 | 1.78 | +3.28 / +13.33 | -16.10 | 59.3% |
| off15_slow_above200 | -0.09 | -0.45 | 1,570 | +4.34 | 2.40 | +4.85 / +3.84 | -9.35 | 67.2% |
| off15_fast_above200 | +1.02 | 1.74 | 62 | +19.25 | 1.05 | +3.52 / +29.08 | -78.88 | 53.2% |
| tq12_top20 | +0.11 | 0.76 | 4,222 | +0.78 | 0.70 | -0.91 / +2.47 | -4.52 | 66.8% |
| tq12_top20_above200 | +0.06 | 0.39 | 3,905 | +1.09 | 0.94 | -0.71 / +2.90 | -4.61 | 66.9% |
| tq6_top20 | +0.04 | 0.33 | 4,414 | +0.05 | 0.04 | -0.32 / +0.42 | -9.66 | 66.1% |
| smooth_uptrend_lowvol | -0.28 | -1.68 | 6,297 | -2.15 | -1.84 | -1.05 / -3.25 | -11.11 | 68.5% |
| rsi14_oversold_above200 | -0.16 | -0.42 | 115 | +10.64 | 0.64 | +16.12 / +5.16 | -75.37 | 54.8% |
| rsi2_oversold_above200 | +0.57 | 2.01 | 912 | -6.85 | -1.33 | -9.80 / -3.91 | -74.70 | 64.3% |
| rsi14_overbought_above200 | -0.25 | -1.02 | 2,039 | +1.62 | 0.79 | +1.73 / +1.52 | -18.22 | 67.2% |
| pullback1m_above200 | +0.16 | 0.92 | 1,480 | +1.03 | 0.57 | +0.02 / +2.03 | -11.17 | 65.6% |
| shock1w_above200 | +0.07 | 0.33 | 1,019 | +0.55 | 0.34 | -0.92 / +2.02 | -13.44 | 66.1% |
| vol_rising_top20 | -0.11 | -1.34 | 4,410 | -0.65 | -0.66 | -1.27 / -0.03 | -8.29 | 64.5% |
| vol_low_bottom20 | -0.37 | -1.77 | 4,408 | -3.89 | -1.96 | -1.80 / -5.97 | -19.39 | 71.6% |
| off15_above200_base | +0.01 | 0.03 | 1,861 | +4.63 | 2.79 | +4.32 / +4.94 | -6.31 | 65.9% |
| off15_all_base | -0.04 | -0.34 | 7,959 | +1.11 | 1.16 | +1.37 / +0.85 | -6.01 | 62.9% |
| near_high_under5 | -0.25 | -1.35 | 7,719 | -1.28 | -1.47 | -1.01 / -1.55 | -8.86 | 67.7% |

Train/test split (2010-2017 vs 2018-2025, 8 November cohorts each):
- `off15_slow_above200`: 12m +4.85 pp (train) / +3.84 pp (test), both
  positive; hit rate 66.6% / 67.4%.
- `off15_above200_base`: +4.32 / +4.94 pp.
- `off15_above200_rs12_pos`: +3.28 / +13.33 pp, but test t is only 1.97 and
  the sample is thin.
- `off15_fast_above200`: train +3.52 (5 active years) / test +29.08 (8 years),
  with a -78.9 pp worst year overall; not usable.
- `tq12_top20`: train -0.91 / test +2.47 (t 1.30), not stable.
- `rsi2_oversold_above200`: 1m +0.31 train / +0.82 test (t 1.74), but 12m
  negative in both halves.
- `tsmom12_pos`: -0.27 / +0.23, no edge.

### 4.5 Shared harness result

Full table: `harness_results.csv`. **68 tests (23 rules x 3 universe checks),
0 strict passes, 19 exploratory passes.**

Key full-universe harness rows:

| Rule | n | Names/yr | Mean excess | Half1 / Half2 | Worst yr | Shuffle p | Bonf p | Strict |
|---|---:|---:|---:|---|---:|---:|---:|---|
| off15_above200_base | 1,861 | 116.3 | +4.63 | +4.32 / +4.94 | -6.31 | 0.005 | 0.060 | No |
| off15_slow_above200 | 1,570 | 98.1 | +4.34 | +4.85 / +3.84 | -9.35 | 0.005 | 0.187 | No |
| off15_above200_rs12_pos | 519 | 32.4 | +8.30 | +3.28 / +13.33 | -16.10 | 0.005 | 0.856 | No |
| off15_fast_above200 | 62 | 4.8 | +19.25 | +3.52 / +29.08 | -78.88 | 0.010 | 1.000 | No |
| tq12_top20 | 4,222 | 263.9 | +0.78 | -0.91 / +2.47 | -4.52 | 0.090 | 1.000 | No |
| rsi2_oversold_above200 | 912 | 57.0 | -6.85 | -9.80 / -3.91 | -74.70 | 0.96 | 1.000 | No |
| near_high_under5 | 7,719 | 482.4 | -1.28 | -1.01 / -1.55 | -8.86 | 1.00 | 1.000 | No |

Why they fail: the strict protocol requires both `beat universe > 50%` and
Bonferroni p <= 0.05 (plus worst year >= -15 pp). Every exploratory pass
fails the `beat universe > 50%` check and Bonferroni (p > 0.05); 5 also fail
the worst-year check. The `beat universe` check uses the raw year-average
return, while `mean excess` uses winsorised returns; a few very large winner
years lift the raw average above the typical selected stock. Even without
that gate, none of these rules has Bonferroni p <= 0.05 across all universes.
The large and core checks agree in direction for `off15_slow_above200`
(+4.26 pp large, +3.66 pp core), but large is only 30.7 names/yr and p_bonf
0.87.

### 4.6 Current snapshot check (descriptive, stale history warning)

`snapshot_examples.csv` applies the path filters to the eight example names
using scan price/52W high/200DMA fields dated 2026-12-28 and saved daily
history ending mostly 2026-12-11 (mixed dates; not a live signal):

| Ticker | Off high | Above 200DMA | 3m return | `off15_above200` | `off15_slow_above200` |
|---|---:|---:|---:|---|---|
| BBY | 13.85% | Yes | +3.90% | WAIT (filter fails) | WAIT (filter fails) |
| HRB | 17.83% | Yes | +7.34% | PASS (research) | PASS (research) |
| PRDO | 27.87% | No | -18.17% | WAIT | WAIT |
| SAIC | 16.26% | Yes | +21.50% | PASS (research) | PASS (research) |
| BRC | 21.22% | No | -9.70% | WAIT | WAIT |
| UNH | 24.10% | No | -6.13% | WAIT | WAIT |
| EVR | 28.16% | No | +0.29% | WAIT | WAIT |
| MLI | 25.94% | No | -14.62% | WAIT | WAIT |

BBY fails as it should because it is only 13.85% below its 52-week high.
The `rsi2_oversold_above200` snapshot shows BBY passing on RSI(2) = 1.78, but
that is from stale 2026-12-11 history and must **not** be read as a buy signal;
the 12-month evidence for RSI(2) is negative and unstable.

## 5. Failure reasons and limits

- **Not point-in-time universe:** ticker labels come from the saved annual
  panels (current/historical membership proxy) and `other` includes many
  micro/illiquid names. Delisted names are only partly covered.
- **Close-only prices:** no volume, open, high, low, bid/ask or intraday data.
  Splits/dividends are in adjusted close but extreme adjusted returns remain;
  I winsorised within period but a few very large winners still drive means.
- **Not point-in-time fundamentals:** this worker did not use fundamentals, so
  it avoids restatement leakage, but that also means it cannot test a value
  rule or a safe-buy dollar limit.
- **Small number of independent years:** 16 November cohorts, 8 in each
  train/test half. Monthly 1m tests have 191 months but cross-sectional
  correlation makes their t-stats optimistic; 3/6/12m monthly windows overlap.
- **Multiple testing:** 23 candidates x 3 universes; Bonferroni uses 23, but
  the full research program has tested many more rules. Treat every positive
  result as exploratory.
- **No costs/taxes:** short-horizon RSI(2) spreads are tiny and would likely
  vanish after trading costs; long-horizon rules still need turnover/cost
  checks.
- **Mixed snapshot dates:** current example history ends earlier than the
  scan date. Do not make live decisions from the snapshot table.
- **No evidence of a dollar safe-buy level:** these rules only rank or filter
  names. A safe-buy price still needs historical fair value/analyst targets
  and point-in-time fundamentals, which are not saved.

## 6. Candidate overlays that could work together

All are research-only and must not change frozen scores, ranks, alerts or
safe-buy dollar limits. Each can output **NO SAFE BUY** or **WAIT**.

1. **Path/timing gate (strongest simple layer): `off15_above200`.**
   Rule: if price is less than 15% below its 52-week high, or price is not
   above its 200-day average, show **WAIT** (or **NO SAFE BUY** if the frozen
   value rule is not met). It can only remove eligibility, never raise the
   frozen safe buy. Evidence: 12m +4.63 pp (t 2.79), both halves positive,
   worst -6.31 pp, 16 years, p_bonf 0.06; exploratory only. BBY fails it.
   Do not add the "slow decline" condition as a hard gate yet: it did not
   improve the full-universe result and its evidence is weaker.

2. **Relative-strength confidence note (optional, not a gate):**
   when a name passes `off15_above200`, mark it "stronger relative trend" if
   its 12-month return is above the cross-sectional median. Evidence:
   +8.30 pp 12m (n=519, 32 names/yr), halves +3.28/+13.33; thin and worst
   year -16.10, p_bonf 0.86. Use it as a note beside the research label, not
   as a buy trigger or a safe-buy adjustment.

3. **Short-term pullback note (optional, not a 12-month rule):**
   RSI(2) < 10 while above 200DMA had a small next-month spread (+0.57 pp,
   t 2.01) but negative 12-month results and a -74.7 pp worst year. Use only
   as "recently oversold" context for entry timing; require fresh prices and
   costs before any use. Never use it as a safe-buy price.

4. **Risk/volatility layer: do not add a low-volatility filter here.**
   Low volatility and rising/falling volatility did not help; low-vol quintile
   was -3.89 pp 12m (t -1.96). Position sizing should be tested separately by
   the risk worker with portfolio-level drawdown and turnover checks. The path
   base-rate table (deep drawdowns have higher mean but higher risk) supports
   smaller positions or staged entries for deep drawdowns, not a bigger claim.

5. **Architecture for the ensemble worker:** keep layers separate:
   - **Value/frozen rule** chooses *what* is cheap enough.
   - **Path/timing gate** chooses *when* to wait (off-high + 200DMA).
   - **Relative-strength/RSI notes** add context, not binary gates.
   - **Risk layer** chooses *how much* and handles exits.
   Test the combined overlay forward on new saved scans; do not promote any
   layer from this in-sample work.

## 7. Files and reproduction

- `scratch/worker_round3_path/build_path_features.py` — builds the month-end
  path panel from saved daily prices.
- `scratch/worker_round3_path/analyze_path.py` — all base rates, IC, candidate
  rules, train/test splits and shared-harness runs.
- `scratch/worker_round3_path/snapshot_examples.py` — eight-name snapshot check.
- `scratch/worker_round3_path/path_panel.parquet`
- `scratch/worker_round3_path/feature_ic.csv`
- `scratch/worker_round3_path/drawdown_base_rates_1m.csv`
- `scratch/worker_round3_path/drawdown_base_rates_12m.csv`
- `scratch/worker_round3_path/velocity_table.csv`
- `scratch/worker_round3_path/candidate_results.csv`
- `scratch/worker_round3_path/candidate_splits.csv`
- `scratch/worker_round3_path/harness_results.csv`
- `scratch/worker_round3_path/seasonality_1m.csv`
- `scratch/worker_round3_path/snapshot_examples.csv`
- `scratch/worker_round3_path/summary.json`
- `scratch/worker_round3_path/analysis.log`

Checks run:
- `/tmp/venv/bin/python tools/safe_buy_eval.py --check` — PASS.
- `/tmp/venv/bin/python scratch/worker_round3_path/build_path_features.py` — PASS.
- `/tmp/venv/bin/python scratch/worker_round3_path/analyze_path.py` — PASS
  (exit 0).
- `/tmp/venv/bin/python scratch/worker_round3_path/snapshot_examples.py` — PASS.

Nothing was committed or pushed. No production file was changed.
