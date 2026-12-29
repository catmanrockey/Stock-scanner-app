# Worker validation: safe-buy evaluation harness and calibration

Date: 2026-12-29. Research only. No production app behavior, frozen score,
weights, ranks, buy-zone rules, alerts or `reports/decisions.md` changed.

## 1. What this worker did

This worker built a fair, repeatable test harness for candidate safe-buy
methods and ran five calibration candidates plus ten threshold variants on the
saved annual panels and the current whole-market snapshot.

The harness tests two separate questions:

1. **Selection:** should a stock get a safe-buy price at all? A rule can return
   **NO SAFE BUY** or **WAIT** for any stock and in any year.
2. **Price level:** where should the safe-buy price sit? The saved history has
   no historical fair value, safe buy or analyst target path, so a new price
   level cannot be proven on the annual panels. It can only be stress-tested on
   the current snapshot or forward-tested later.

Files created:

- `tools/safe_buy_eval.py` — reusable harness with offline self-check.
- `scratch/worker_validation/results_panel.csv` — all primary + sensitivity results.
- `scratch/worker_validation/results_panel_primary.csv` — primary + baseline rows.
- `scratch/worker_validation/results_sensitivity.csv` — threshold variants.
- `scratch/worker_validation/results_horizons.csv` — 3/6/12-month horizon checks.
- `scratch/worker_validation/snapshot_buyzone.csv` — current 18 IN BUY ZONE rows
  with frozen and refined labels.
- `scratch/worker_validation/snapshot_candidates.csv` — snapshot proxy results.
- `scratch/worker_validation/panel_price_features.csv.gz` — cached price features.
- `scratch/worker_validation/run_summary.json` — coverage and snapshot counts.

## 2. What the saved data can and cannot test

| Data | Rows / names | Period | Honest use |
|---|---|---|---|
| `data/panel.csv` (large) | 6,824 rows / 664 tickers | 2010–2025, 16 yearly cohorts | Annual fundamental signals with 1-year forward return. **Not point-in-time:** restatements can leak. No historical price, fair value, safe buy, analyst target, quality score or status. |
| `data/panel_mid.csv` | 2,700 rows / 472 tickers | 2012–2025, 14 cohorts | Same limits. |
| `data/panel_sp600.csv` | 3,265 rows / 414 tickers | 2011–2025, 15 cohorts | Same limits. |
| Saved daily/Tiingo closes | 1,947 files | 1968–2026, mostly 2010+ | Close-only price features and 3/6/12-month forward returns. No intraday or volume. |
| `data/wide_prices.parquet` | 6,269 tickers | 2024-11 to 2026-12 | Recent cross-check only; too short for a cycle test. |
| `data/whole_market_scan.csv.gz` | 6,540 rows, 356 safe-buy rows, 18 IN BUY ZONE | One snapshot | Descriptive only. No forward return yet. |

Price-feature coverage and agreement with the panel's saved 1-year return:

| Universe | Price feature coverage | Price `fwd_12m` coverage | Correlation with panel `fwd` | Median absolute gap |
|---|---:|---:|---:|---:|
| large | 98.5% | 99.6% | 0.99955 | 0.0001 pp |
| mid | 94.8% | 94.9% | 0.99986 | 0.0000 pp |
| small | 97.7% | 100.0% | 0.99980 | 0.0000 pp |

The price-derived 12-month return agrees with the saved panel forward return, so
the 3/6/12-month horizon checks use the same return basis.

Other limits:

- The panels have annual July observations, not monthly decisions. Results are
  one-year hold tests, not a live trading record.
- The fundamental panels are not true point-in-time data (prior inventory says
  restatements can leak). This harness uses only saved fields at the dated row
  and price features only up to the decision date, but it cannot remove the
  panel's restatement risk.
- Delisted names are only partly covered. Missing forward returns are dropped
  from both the selected and universe sides, which can still bias the result.
- Returns are before transaction costs and taxes. A yearly rule would pay
  turnover costs; a high-turnover rule is not proven by these gross numbers.
- The 18-row current buy-zone snapshot has no future return. It cannot prove a
  rule.

## 3. Evaluation protocol

Every candidate gets the same treatment:

1. **Decision date only:** price features use closes at or before the panel date
   (a stale price more than 10 calendar days old is missing). Fundamental fields
   are the saved row at that date.
2. **Fail closed:** a missing input makes a strict rule false. A rule may select
   zero names in a year; that is a real **NO SAFE BUY** outcome.
3. **Equal-weight yearly portfolio:** selected names are equally weighted for
   the next 12 months; years with no picks hold cash (0%).
4. **Winsorised returns:** each year's 1st/99th percentiles cap outliers for the
   headline mean excess. Raw median and hit rate are also reported.
5. **Headline excess:** selected yearly mean minus the equal-weight universe
   mean in the same year. Positive means the rule beat the average stock that
   year.
6. **Robustness checks:** first half vs second half, worst year, max drawdown of
   the annual equity curve, number of active years, average names per active
   year, share of years with no picks, and 3/6/12-month horizon excess.
7. **Luck checks:** 300 within-year shuffles preserve the number of picks in
   each year. `p_shuffle` is the chance a random same-sized basket beats the
   rule. `p_bonferroni` multiplies the normal one-sided t p-value by the 15
   candidates tested. These p-values are descriptive: stocks in the same year
   are correlated, so t-statistics are optimistic.

Acceptance gates (set before looking at results):

- **Enough sample:** active in at least 60% of years and at least 5 names per
  active year on average.
- **Positive edge:** yearly mean excess > 0 and row-level event excess > 0.
- **Both halves positive.**
- **Exploratory pass:** all above plus `p_shuffle <= 0.10`.
- **Strict pass:** exploratory pass plus beat the universe on >50% of selected
  names, `p_bonferroni <= 0.05`, and worst-year excess no worse than -15
  percentage points.

These are research gates, not an official rule change. A rule must clear the
strict gate on more than one universe and then survive cost, point-in-time and
forward tests before it can touch the app.

## 4. Current snapshot baseline and Best Buy

`data/whole_market_scan.csv.gz` has:

- 6,540 rows, 5,440 corporations.
- 356 rows with a frozen `Safe Buy / Stop`; 18 rows with `Status == IN BUY ZONE`.
- Of the 356 safe-buy rows, **24** have a frozen safe buy above the 52-week high,
  **65** are at or above 90% of the 52-week high, and **37** are at or above 95%.
- Of the 18 IN BUY ZONE rows, **2** have a frozen safe buy above the 52-week high
  (HRB 121.7% of high, PRDO 109.3%) and **5** have a safe buy at or above 90% of
  the high (HRB, EZPW, ADBE, PRDO, SAIC). BBY is just below that line at 88.4%
  of its high.

Frozen status and research refined-label counts on the 18 IN BUY ZONE rows:

| Label | Count | Names |
|---|---:|---|
| Research: clean | 8 | BBY, ADBE, LOPE, MCY, FCFS, ACN, BRC, UHS |
| Research: wait (above refined safe) | 5 | UNH, MAT, EVR, HAL, MLI |
| Research: watch (valuation confidence) | 2 | HRB, PRDO |
| Research: low confidence | 1 | ENS |
| Research: data conflict (price) | 2 | EZPW, SAIC |

### Best Buy (BBY)

| Field | Value |
|---|---:|
| Price | $92.65 |
| Frozen Fair Value | $121.92 |
| Frozen Safe Buy / Stop | $95.10 |
| 52-week high | $107.54 |
| Price below 52-week high | 13.8% |
| Safe buy as % of 52-week high | 88.4% |
| Refined safe buy | $95.10 |
| Refined confidence | 100 |
| Refined label | Research: clean |
| Refined required margin of safety | 22% |

**Why the refined overlay still reads 95.10:** the frozen nonfinancial large-cap
margin of safety is 22% (`121.92 × 0.78 = 95.10`). The refined overlay uses a
22% base margin at confidence 100, and its 52-week-high cap and saved-history
cap do not bind below 95.10. It therefore returns the same 95.10 and labels BBY
clean. It does reduce other names such as HRB (71.42 to 55.74), BRC (91.73 to
87.03) and UNH (365.81 to 342.36), but it does not fix BBY because BBY is still
only 13.8% below its high and has a high fair value relative to the high.

A selective rule needs a **near-high gate or a lower cap** (for example, not
more than 85% of the 52-week high or at least 15% below the high) and must allow
**WAIT / NO SAFE BUY**. In the calibration below, the illustrative candidate
price caps safe buy at 85% of the 52-week high and 75% of fair value, giving BBY
$91.41 (`min(95.10, 121.92 × 0.75, 107.54 × 0.85)`); price $92.65 is above it,
so the result is **WAIT — above candidate safe**.

## 5. Primary calibration results (annual panels)

Rules tested on all three universes:

- **A_quality_value_not_near_high:** F-Score ≥ 6, earnings yield ≥ 4%,
  ROIC ≥ 10%, price at least 15% below 52-week high, price within 5% of or above
  200-day average. Missing input fails.
- **B_valuation_quality_top30:** inside each date, earnings yield, F-Score and
  ROIC each in the top 30%, at least 10% below 52-week high, within 10% of or
  above the 200-day average.
- **C_low_vol_value:** earnings yield and book/market top 30%, lower half
  volatility, F-Score ≥ 5, at least 10% below high, within 10% of 200-day average.
- **D_drawdown_recovery:** at least 20% below high, above the 200-day average,
  positive 12-1 momentum, F-Score ≥ 5, positive earnings yield, Altman Z ≥ 1.8.
- **E_consensus_selective:** all six inputs present and at least 5 of 6 true:
  F-Score ≥ 6, earnings yield ≥ 5%, FCF/assets > 2%, Altman Z ≥ 1.8, within 5%
  of or above 200-day average, at least 15% below high.
- Baselines: all universe, the existing frozen four-signal factor mix top 20%,
  price at least 15% below high, and 15% below high plus above 200-day average.

Flags: **E** = exploratory pass, **S** = strict pass. No rule reached **S**.
The table reports winsorised yearly excess in percentage points (`Mean ex`),
median selected 1-year return (`Med fwd`), `Hit` = % with positive return,
`Beat univ` = % above same-year universe mean, `Worst yr` = worst yearly excess,
`H1`/`H2` = first/second-half mean excess, `CAGRspr` = CAGR difference against
equal-weight universe including cash in empty years.

### Large caps (2010–2025)

| Rule | Picks | Rate | Yrs | Avg/yr | Mean ex | Med fwd | Hit | Beat univ | Worst yr | H1 | H2 | Shuffle p | Bonf p | CAGRspr | Flags |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| baseline_all_universe | 6824 | 100.0% | 16/16 | 426.5 | 0.0 | 12.2% | 68.0% | 46.0% | 0.0 | 0.0 | 0.0 | 1.00 | — | 0.0 | -/- |
| baseline_frozen_factor_top20 | 729 | 10.7% | 16/16 | 45.6 | 3.1 | 12.7% | 64.7% | 49.0% | -9.0 | 3.7 | 2.4 | 0.00 | 0.93 | 2.7 | E/- |
| baseline_drawdown15 | 2019 | 29.6% | 16/16 | 126.2 | 0.3 | 17.7% | 70.7% | 48.3% | -13.2 | 2.4 | -1.7 | 0.31 | 1.00 | -0.6 | -/- |
| baseline_drawdown15_above200 | 263 | 3.9% | 16/16 | 16.4 | 0.0 | 11.9% | 63.9% | 42.6% | -17.7 | -2.8 | 2.9 | 0.48 | 1.00 | -1.6 | -/- |
| A_quality_value_not_near_high | 220 | 3.2% | 16/16 | 13.8 | 1.5 | 15.0% | 70.5% | 45.9% | -19.5 | -0.7 | 3.7 | 0.26 | 1.00 | 0.5 | -/- |
| B_valuation_quality_top30 | 95 | 1.4% | 16/16 | 5.9 | -0.6 | 10.2% | 67.4% | 41.1% | -24.0 | -2.7 | 1.4 | 0.58 | 1.00 | -2.7 | -/- |
| C_low_vol_value | 79 | 1.2% | 15/16 | 5.3 | 0.1 | 12.9% | 68.4% | 49.4% | -22.7 | 5.8 | -4.8 | 0.48 | 1.00 | -0.9 | -/- |
| D_drawdown_recovery | 18 | 0.3% | 5/16 | 3.6 | -7.1 | 3.8% | 72.2% | 27.8% | -42.1 | -13.0 | -5.6 | 0.70 | 1.00 | -13.0 | -/- |
| E_consensus_selective | 1672 | 24.5% | 16/16 | 104.5 | 1.1 | 13.4% | 69.7% | 48.2% | -3.8 | 0.4 | 1.8 | 0.06 | 0.66 | 1.1 | E/- |

### Mid caps (2012–2025)

| Rule | Picks | Rate | Yrs | Avg/yr | Mean ex | Med fwd | Hit | Beat univ | Worst yr | H1 | H2 | Shuffle p | Bonf p | CAGRspr | Flags |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| baseline_all_universe | 2700 | 100.0% | 14/14 | 192.9 | 0.0 | 10.7% | 64.6% | 45.4% | 0.0 | 0.0 | 0.0 | 1.00 | — | 0.0 | -/- |
| baseline_frozen_factor_top20 | 332 | 12.3% | 14/14 | 23.7 | 1.0 | 8.0% | 59.3% | 42.8% | -12.7 | -1.5 | 3.5 | 0.27 | 1.00 | 0.2 | -/- |
| baseline_drawdown15 | 976 | 36.1% | 14/14 | 69.7 | 1.7 | 14.9% | 66.2% | 46.5% | -9.3 | 3.7 | -0.3 | 0.04 | 1.00 | 1.1 | -/- |
| baseline_drawdown15_above200 | 162 | 6.0% | 14/14 | 11.6 | 4.6 | 6.3% | 58.6% | 48.1% | -25.9 | 6.1 | 3.2 | 0.07 | 1.00 | 2.4 | E/- |
| A_quality_value_not_near_high | 109 | 4.0% | 14/14 | 7.8 | 3.1 | 5.6% | 57.8% | 45.0% | -20.2 | 10.4 | -4.2 | 0.23 | 1.00 | 1.3 | -/- |
| B_valuation_quality_top30 | 49 | 1.8% | 13/14 | 3.8 | 2.2 | 12.5% | 61.2% | 46.9% | -40.9 | 14.2 | -8.1 | 0.31 | 1.00 | 0.7 | -/- |
| C_low_vol_value | 42 | 1.6% | 13/14 | 3.2 | -0.9 | 9.6% | 69.0% | 54.8% | -30.2 | 9.5 | -9.8 | 0.52 | 1.00 | -2.5 | -/- |
| D_drawdown_recovery | 10 | 0.4% | 5/14 | 2.0 | 31.0 | 17.9% | 50.0% | 70.0% | -7.3 | 21.2 | 37.6 | 0.01 | 0.74 | -1.0 | -/- |
| E_consensus_selective | 644 | 23.9% | 14/14 | 46.0 | 0.4 | 12.3% | 66.3% | 45.7% | -13.8 | 1.1 | -0.4 | 0.39 | 1.00 | 0.4 | -/- |

### Small caps (2011–2025)

| Rule | Picks | Rate | Yrs | Avg/yr | Mean ex | Med fwd | Hit | Beat univ | Worst yr | H1 | H2 | Shuffle p | Bonf p | CAGRspr | Flags |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| baseline_all_universe | 3265 | 100.0% | 15/15 | 217.7 | 0.0 | 12.1% | 65.0% | 43.1% | 0.0 | 0.0 | 0.0 | 1.00 | — | 0.0 | -/- |
| baseline_frozen_factor_top20 | 349 | 10.7% | 15/15 | 23.3 | 2.0 | 11.6% | 61.9% | 46.1% | -14.3 | -0.9 | 5.3 | 0.16 | 1.00 | 1.2 | -/- |
| baseline_drawdown15 | 1414 | 43.3% | 15/15 | 94.3 | 2.2 | 18.6% | 68.7% | 45.8% | -5.8 | 2.0 | 2.4 | 0.06 | 0.27 | 1.9 | E/- |
| baseline_drawdown15_above200 | 301 | 9.2% | 15/15 | 20.1 | 6.7 | 15.6% | 63.1% | 47.2% | -6.0 | 9.1 | 3.9 | 0.01 | 0.13 | 6.4 | E/- |
| A_quality_value_not_near_high | 151 | 4.6% | 14/15 | 10.8 | -0.9 | 20.4% | 70.9% | 41.7% | -26.3 | -0.1 | -1.7 | 0.59 | 1.00 | -1.3 | -/- |
| B_valuation_quality_top30 | 47 | 1.4% | 14/15 | 3.4 | -7.2 | 15.6% | 63.8% | 46.8% | -68.0 | -0.2 | -14.1 | 0.85 | 1.00 | -7.8 | -/- |
| C_low_vol_value | 53 | 1.6% | 11/15 | 4.8 | -10.7 | 6.2% | 58.5% | 34.0% | -75.7 | -8.4 | -12.1 | 0.92 | 1.00 | -10.8 | -/- |
| D_drawdown_recovery | 22 | 0.7% | 11/15 | 2.0 | -2.5 | 10.1% | 54.5% | 40.9% | -33.8 | 0.2 | -4.8 | 0.55 | 1.00 | -10.1 | -/- |
| E_consensus_selective | 674 | 20.6% | 15/15 | 44.9 | 1.9 | 14.5% | 66.5% | 43.0% | -6.2 | 2.1 | 1.8 | 0.07 | 1.00 | 1.9 | E/- |

### Multi-horizon check (large caps, percentage points)

| Rule | 3-month excess | 6-month excess | 12-month excess |
|---|---:|---:|---:|
| baseline_frozen_factor_top20 | 0.76 | 1.90 | 2.59 |
| baseline_drawdown15_above200 | 1.13 | 2.40 | 1.91 |
| A_quality_value_not_near_high | 2.14 | 2.62 | 2.42 |
| B_valuation_quality_top30 | -0.09 | 0.29 | -1.75 |
| C_low_vol_value | 0.84 | 0.98 | -1.52 |
| D_drawdown_recovery | 5.00 | 1.95 | -10.39 |
| E_consensus_selective | 0.80 | 0.90 | 0.56 |

The 3/6-month returns use the same yearly universe baseline. The A rule is
positive at all three horizons in large caps, but it fails both halves and
worst-year risk at 12 months. D is a warning: a small 3-month pop reverses to a
-10.4pp 12-month excess.

## 6. Threshold sensitivity

Ten threshold variants were run (15 total candidate variants, used for the
Bonferroni count):

- A at off-high 10%/15%/20% and F-Score 5/6/7.
- B at top 20% and top 10%.
- D at off-high 15% and 25%.
- E requiring 4 of 6 and all 6 of 6 conditions.

Exploratory passes among the sensitivity rows:

| Universe | Rule | Picks | Mean ex | Event ex | Beat univ | Worst yr | Shuffle p | Bonf p |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| large | A_off10_f6 | 517 | 1.8 | 1.6 | 46.4% | -9.6 | 0.10 | 1.00 |
| small | A_off20_f6 | 73 | 14.4 | 4.6 | 43.8% | -17.4 | 0.01 | 0.29 |
| small | E_4of6 | 1300 | 1.4 | 0.8 | 44.4% | -6.5 | 0.07 | 1.00 |

No sensitivity variant passed strict. The wide changes when thresholds move
(for example, A_off10_f6 is +1.8pp in large caps but -0.8pp in small caps;
A_off20_f6 is +14.4pp in small caps but +0.8pp in large caps) show that these
thresholds are not stable enough to promote. Full rows are in
`results_sensitivity.csv`.

## 7. Current-snapshot application (illustrative only)

The five primary rules were mapped to current scan fields as proxies:

- earnings yield proxy = `FCF/EV %`; ROIC proxy = `ROIC Spread %`;
  book/market proxy = inverse `P/B`; volatility = `3Y Vol %`.
- The illustrative candidate safe price for a selected frozen-safe row is
  `min(frozen safe, fair value × (1 - MOS), 0.85 × 52-week high)`, with
  MOS 25% (30% if 3-year volatility ≥ 45%). A selected row is **BUY** when price
  is at or below that price, otherwise **WAIT**. Rows that fail selection get
  **NO SAFE BUY**.
- This is a calibration mapping, not a validated production formula. It only
  tests selectivity and the BBY price cap on the current snapshot.

| Rule | Selected all corps | Selected safe pool (of 356) | Buy now | Wait | Frozen 18 kept buy / wait / no safe | BBY check |
|---|---:|---:|---:|---:|---|---|
| A_quality_value_not_near_high | 76 | 15 | 6 | 9 | 4 / 0 / 14 | NO SAFE BUY |
| B_valuation_quality_top30 | 120 | 28 | 8 | 20 | 5 / 1 / 12 | WAIT — above candidate safe |
| C_low_vol_value | 23 | 0 | 0 | 0 | 0 / 0 / 18 | NO SAFE BUY |
| D_drawdown_recovery | 43 | 1 | 0 | 1 | 0 / 0 / 18 | NO SAFE BUY |
| E_consensus_selective | 427 | 46 | 17 | 29 | 11 / 1 / 6 | WAIT — above candidate safe |

This shows the desired selectivity behavior: a rule can remove most of the 356
safe-buy rows, can keep zero rows in the safe-buy pool, and can turn BBY from
buy to **WAIT** or **NO SAFE BUY**. But the current snapshot has no forward
return, so these counts are not evidence that any rule makes money.

## 8. What passes and what fails

**Strict acceptance: 0 of 15 candidate variants / 3 universes.** No candidate
cleared the full protocol.

**Exploratory passes (not enough to promote):**

| Universe | Rule | Picks | Mean ex | Event ex | Beat univ | Worst yr | Shuffle p | Bonf p |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| large | baseline_frozen_factor_top20 | 729 | 3.1 | 3.0 | 49.0% | -9.0 | 0.00 | 0.93 |
| large | E_consensus_selective | 1672 | 1.1 | 1.0 | 48.2% | -3.8 | 0.06 | 0.66 |
| large | A_off10_f6 | 517 | 1.8 | 1.6 | 46.4% | -9.6 | 0.10 | 1.00 |
| mid | baseline_drawdown15_above200 | 162 | 4.6 | 5.5 | 48.1% | -25.9 | 0.07 | 1.00 |
| small | baseline_drawdown15 | 1414 | 2.2 | 3.3 | 45.8% | -5.8 | 0.06 | 0.27 |
| small | baseline_drawdown15_above200 | 301 | 6.7 | 3.8 | 47.2% | -6.0 | 0.01 | 0.13 |
| small | E_consensus_selective | 674 | 1.9 | 0.7 | 43.0% | -6.2 | 0.07 | 1.00 |
| small | A_off20_f6 | 73 | 14.4 | 4.6 | 43.8% | -17.4 | 0.01 | 0.29 |
| small | E_4of6 | 1300 | 1.4 | 0.8 | 44.4% | -6.5 | 0.07 | 1.00 |

Why they fail strict:

- **Existing frozen factor mix top 20%** is the strongest large-cap baseline
  (+3.1pp/year, shuffle p 0.00) but it is a factor screen, not a safe-buy price
  rule; it fails mid caps (1.0pp, p 0.27), fails both halves in mid/small, fails
  the multiple-testing bar (Bonferroni p 0.93), and has beat-universe 49%.
- **E_consensus_selective** is the only primary rule with a modest positive mean
  in all three universes (+1.1 large, +0.4 mid, +1.9 small), low worst-year loss
  and both halves positive in large/small, but it is not selective (20–25% of the
  panel) and beat-universe is below 50%; it fails strict on Bonferroni p and
  average-name success. It is a starting hint, not a safe-buy rule.
- **A_quality_value_not_near_high** adds a 15% off-high requirement and lowers
  pick count to 3–5% of names; it fails because early/late halves disagree, the
  worst year is -20 to -26pp, and it does not beat the universe on most names.
- **B_valuation_quality_top30** and **C_low_vol_value** are closest to "deep
  value" but are negative or near zero and have large drawdowns; small caps are
  much worse (-7pp and -11pp).
- **D_drawdown_recovery** is too thin: only 18 large-cap picks across 5 years and
  10 mid-cap picks across 5 years. Its high mid-cap mean (31pp) rests on 10
  observations and does not hold in large caps (-7pp). It fails the sample-size
  gate.
- **Price-only drawdown** helps in small caps (+2.2pp) but fails large caps over
  both halves and has a weak shuffle p in most universes. It is not a universal
  rule.
- **Sensitivity** moves signs and magnitudes widely; no threshold set is stable
  across all three universes.

## 9. Recommendation and next comparison wave

Do **not** change the frozen score, weights, ranks, buy-zone rule or alerts yet.
Add only a non-scoring research view if needed, and keep the frozen rule as the
source of truth.

Before any rule replaces the frozen safe buy, require:

1. **Strict protocol pass in at least two universes** (large + mid or large +
   small), not one universe only.
2. **Point-in-time data:** a historical safe-buy test needs historical fair
   value, safe buy, analyst target, quality score, 52-week high and status. The
   saved panels lack these fields. A true test needs point-in-time snapshots or
   a documented proxy with its bias measured.
3. **Cost and turnover:** rerun winners with 10 bps per side and report net
   excess, not only gross. The current harness is gross.
4. **Forward paper test:** run the candidate in the existing scan/paper ledger
   for at least 6–12 months, with `NO SAFE BUY` and `WAIT` states recorded. One
   snapshot cannot promote a rule.
5. **Separate the price level from the selection rule:** prove the selection
   first; then test whether a lower cap (for example, 85% of 52-week high or a
   larger margin of safety) improves entry prices without cutting returns.

What the next comparison wave should test:

- Run the top methods from the other workers (fundamental, price, news, investor
  signal) through `tools/safe_buy_eval.py` on the same universes and gates.
- Focus on combinations that add a hard near-high cap / off-high gate to
  quality-value methods, and test whether a 15–20% off-high gate is enough to fix
  BBY-style buys without losing the edge.
- Test investor-trade signals (13F consensus buys, new positions, manager skill,
  selling warnings) as an overlay, not as a standalone safe-buy level.
- Test news/catalyst/insider/short-interest signals with explicit event dates
  and no lookahead; keep the current snapshot descriptive.
- Add cost/turnover and point-in-time checks to the harness before choosing a
  winner.

## 10. How to reproduce and add a candidate

Run the offline self-check and full calibration:

```bash
/tmp/venv/bin/python tools/safe_buy_eval.py --check
/tmp/venv/bin/python tools/safe_buy_eval.py --run
# rebuild the price-feature cache after changing cache files:
/tmp/venv/bin/python tools/safe_buy_eval.py --run --refresh-price-cache
```

The self-check covers hand-worked forward returns, percentile direction,
a winning/empty/all-name synthetic panel, fail-closed missing inputs, and a
check that future prices cannot change features at the decision date.

To add a candidate:

1. Write a function `rule(df) -> bool Series` using only fields available at the
   decision date; missing inputs should make the result false.
2. Add it to `panel_rules()` or `sensitivity_rules()` in
   `tools/safe_buy_eval.py`.
3. Run `--check` first, then `--run`. Read
   `scratch/worker_validation/results_panel_primary.csv` and the sensitivity CSV.
4. Count every new rule in `n_tested` for the Bonferroni check. Do not select a
   rule after seeing one good year or one universe.

## 11. Bottom line

- The harness is ready and self-checked; 15 candidate variants and 4 baselines
  were tested across large, mid and small panels.
- **No candidate passes the strict protocol.** A few exploratory passes exist,
  but they are not strong enough to replace the frozen rule.
- The current snapshot confirms why the user is right about Best Buy: frozen
  safe buy is $95.10, the refined overlay also returns $95.10, and price is
  $92.65 only 13.8% below its $107.54 high. A near-high cap to 85% of the high
  gives $91.41 and turns BBY to **WAIT**.
- The safe-buy system should allow **NO SAFE BUY** and **WAIT**. Current
  snapshot proxies keep only 0–46 of 356 frozen safe-buy rows depending on the
  rule, which shows the desired selectivity is possible.
- Do not change the app's frozen scoring or buy-zone behavior from this report
  alone. Use the harness to compare the other workers' methods, then forward
  test the best one with point-in-time data and costs.
