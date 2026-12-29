# Worker report: independent stress tests of the leading safe-buy candidates

Date: 2026-12-29. Research only. No production code, frozen score, weights,
ranks, buy-zone rules, alerts, `reports/decisions.md` or existing reports were
changed. Scripts and result tables are in `scratch/worker_robustness2/`.

## 1. Bottom line

**None of the leading candidates survives a reasonable standard as a proven
safe-buy rule.** The strongest-looking numbers in the wave-one reports shrink
or fail when checked independently:

- The price candidates (`high85_trend200_mom`, `high80_trend200`,
  `vol_scaled_trend`, `high85_golden`) do **not** have a positive median result.
  Their positive mean is driven by a small number of huge winners and
  micro/low-priced names. After fair per-month winsorisation, mean excess is
  only **+1.78% / +0.45% / +0.03% / -0.47%**; the median excess is negative
  and only **40-44%** of signals beat the same-month universe. The trend
  filters improve the November-only cohort but do not beat the simpler price
  cap on the full monthly sample.
- The fundamental candidate `ey10_below_high15` has the most coherent result,
  but its headline `+13.8 / +13.1 / +9.3` points is a raw pooled figure, not a
  fair year-adjusted one. The same-year pooled edge is **+6.92 / +5.81 / +1.49
  points** and the average yearly spread is **+3.47 / +2.23 / +1.02 points**
  (yearly t **1.23 / 0.78 / 0.49**). In mid and small caps the median signal
  is below the universe (**-1.50 / -1.40 points**). It is not statistically
  proven, and its historical fundamentals are not point-in-time.
- The positioning signals (high days-to-cover, short-interest drop 20%+) are
  reproduced exactly, but cover only **2018-2025 (8 years)**, have small
  samples (short-interest drop: 140 large, 59 mid, 71 small), mixed out-of-period
  results, and do not survive correction for the 45 tests across three
  universes.
- `active_buy_clean` is reproduced exactly, but it is **one quarter** (Q3
  2026), its top 5 names supply **72%** of the total excess, and removing the
  top 5 cuts mean excess from **+15.97 to +4.77 points** with t **1.72**.
- The analyst-target ceiling is a snapshot-only idea. It has no saved history
  to test. It does explain the user's Best Buy concern: cap at the analyst
  target makes BBY's ceiling **$77.96**, below the **$92.65** price.
- The validation harness is sound on its core math (independently reproduced
  yearly clustered t-statistics exactly) and reports **0 strict passes**. Its
  `--check` passes. Its conclusions are not overturned here.

**Recommendation:** do not change the frozen score, buy-zone status, ranks or
alerts. If the app shows a stricter research label, it must be allowed to show
**NO SAFE BUY / WAIT**, must stay clearly labelled as research, and must not be
called proven. The best candidate to forward-test is a selective combination
of `ey10_below_high15` (or a score based on earnings yield + quality + margin of
safety) plus a hard near-high cap and trend/quality warnings, with thresholds
frozen before testing.

## 2. Data re-check and data-integrity findings

### 2.1 Independent raw-price rebuild

I rebuilt a random sample of 60 tickers directly from `cache/daily_*.csv` and
`cache/tiingo2_*.csv` and compared month-end close, trailing 252-day high,
200-day average and 12-1 momentum with the worker's
`scratch/worker_price/price_panel.parquet`.

- 60 of 60 sampled tickers matched exactly.
- Maximum differences: close `0.0`, high `0.0`, 200-DMA `0.0`, momentum `0.0`.
- Panel: **267,296 rows**, **1,738 tickers**, 191 months (2010-01 to 2025-11),
  0 duplicate ticker-dates, 0 non-positive closes, 0 cases where trailing high
  was below close.

So the price panel construction is reproducible and its rolling indicators do
not use future prices. The problems are in interpretation, universe and sample,
not in the formula that builds those columns.

### 2.2 Data limits that matter for every candidate

- The price panel is **close-only** (no volume, high/low) and covers only
  tickers with saved daily/Tiingo files. Universe labels come from the saved
  annual panels: large 657, mid 320, small 296, **other 465** tickers. This is
  a membership/proxy label, not a clean point-in-time index membership.
- Delisted-name coverage is incomplete; `other` contains names outside the
  saved S&P panels, and many small/priced-under-$5 names have the biggest
  returns. This is a survivorship/composition risk.
- Extreme outcomes are real-looking but dominate means. Examples in the main
  price rules: ACAD +1,124% (2012), MARA +2,470%, GME +1,811%, ACMR +429%,
  ADMA +350%. There are **128 outcomes above +300% or below -90%** in
  `high85_trend200_mom` alone.
- The worker's `fwd_12m_excess_w` clips the *global* 1st/99th percentile, not
  each month/year. That leaves monthly cross-sectional outliers able to move
  means. Per-month winsorisation and medians give a much more conservative
  picture (see below).
- Fundamental panels (`panel.csv`, `panel_mid.csv`, `panel_sp600.csv`) are
  annual July snapshots with 1-year forward returns. They are **not
  point-in-time fundamentals**; restatements can leak. There is no historical
  fair value, safe buy, analyst target, quality score or buy-zone status.
- The 13F data in `data/smart_money_overlap.csv.gz` is **one quarter** (Q3
  2026) with a prior-quarter share comparison. The investor-trades worker
  fetched six quarters from SEC into scratch; that history is not in the saved
  production data.
- `data/whole_market_scan.csv.gz` is one snapshot. It cannot prove any rule.

## 3. Price/technical candidates

### 3.1 Independent re-check of the headline metrics

All rules use `close <= safe price` and the stated filter. `raw excess` is the
same-month universe-adjusted mean without winsorisation. `winsor excess` is
the per-month 1st/99th percentile mean. `median excess` is the median
same-month excess of a signal.

| Rule | Signals | Tickers | Avg/month | Raw excess | Winsor excess (per month) | Median excess | Hit % | Beat universe % | Worker global-winsor mean excess |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `high85_trend200_mom` | 8,781 | 1,309 | 46.0 | +6.12% | **+1.78%** | **-6.81%** | 60.4 | 43.6 | +1.03% |
| `high80_trend200` | 9,853 | 1,390 | 51.6 | +5.18% | **+0.45%** | **-8.68%** | 62.7 | 42.6 | -0.33% |
| `vol_scaled_trend` | 2,020 | 860 | 11.3 | +6.86% | **+0.03%** | **-10.48%** | 58.6 | 40.3 | -1.17% |
| `high85_trend200` | 19,559 | 1,605 | 102.4 | +2.00% | -0.98% | -7.69% | 63.4 | 42.2 | -1.39% |
| `high85_golden` | 13,583 | 1,530 | 71.1 | +2.93% | -0.47% | -7.32% | 63.3 | 42.7 | -0.85% |
| `high85` | 96,409 | 1,697 | 504.8 | +4.46% | -2.96% | -7.90% | 64.5 | 40.8 | -3.53% |
| `high80` | 71,184 | 1,678 | 372.7 | +7.68% | -2.18% | -8.28% | 64.2 | 41.1 | -2.99% |

Key reading: the raw headline is **not** a reliable expected-return estimate.
The median signal beats its same-month universe only about 4 times in 10 for
every price rule. The mean is made by the right tail. The worker's own global
winsorised numbers already show that for four of the five named rules, and
per-month winsorisation shows it more clearly.

November cohort (non-overlapping) numbers from the worker's own table are
better for the trend filters (`high85_trend200_mom` +4.33% winsorised, t 1.20,
10/16 positive years; `high80_trend200` +3.30%, t 1.65, 11/16;
`vol_scaled_trend` +7.88%, t 1.78, 11/16; `high85_trend200` +3.33%, t 2.06;
`high85_golden` +3.85%, t 1.45). But these are 16 annual observations, and the
full monthly sample does not support the same conclusion.

### 3.2 Subsets: the edge is in cheap, small/other names

| Rule | Subset | N | Raw excess | Median excess |
|---|---|---:|---:|---:|
| `high85_trend200_mom` | all | 8,781 | +6.12% | -6.81% |
| | price >= $1 | 8,736 | +6.05% | -6.88% |
| | price >= $5 | 8,328 | +3.38% | -7.19% |
| | price >= $10 | 7,461 | **+1.52%** | -7.82% |
| | large / mid / small / other | 2,359 / 1,569 / 2,251 / 2,602 | +6.22 / +5.04 / +2.05 / +10.18% | negative in all |
| `high80_trend200` | all | 9,853 | +5.18% | -8.68% |
| | price >= $5 | 9,133 | +1.05% | -9.42% |
| | price >= $10 | 7,862 | **-1.21%** | -10.05% |
| `vol_scaled_trend` | all | 2,020 | +6.86% | -10.48% |
| | price >= $5 | 1,800 | **-1.22%** | -11.30% |
| | price >= $10 | 1,533 | **-5.44%** | -12.82% |
| `high85_golden` | price >= $5 | 12,875 | +0.36% | -7.70% |
| | price >= $10 | 11,426 | **-1.49%** | -8.35% |

Only 2-3% of all observations trigger `high85_trend200_mom`; it is a selective
rule, but its edge over $10 stocks disappears. `vol_scaled_trend` has the most
fragile profile: its raw edge turns negative once sub-$5 stocks are removed.

### 3.3 Concentration and leave-one-out

- `high85_trend200_mom`: top 5 tickers by summed excess are BE, ENPH, MARA,
  DAVE, CVNA; they supply **40.1%** of total summed excess. Leave-one-ticker-out
  mean excess ranges 5.51%-5.89% (small change), leave-one-year-out 5.03%-7.55%.
  Top return outliers: MARA +2,470%, GME +1,811%, MARA +1,537%/+1,511%, BE
  +1,447%.
- `high80_trend200`: top 5 tickers MARA, ACAD, BE, ENPH, GME supply **41.6%**;
  leave-one-ticker-out 4.74%-4.98%.
- `vol_scaled_trend`: top 5 tickers MARA, CVNA, ACAD, TNDM, DAVE supply
  **74.5%** of total summed excess. This is heavily driven by MARA's +2,470%
  and two other MARA observations; result is not broad.
- `high85_golden`: top 5 (BE, ENPH, MARA, ACAD, CVNA) supply **55.2%**.

Permutation test (preserve the number of picks each month, sample random names
from the same month, 400 draws): `high85_trend200_mom` p = **0.097** (one-sided),
`high80_trend200` p = 0.157, `vol_scaled_trend` p = 0.072, `high85_golden`
p = 0.234. Plain `high85` and `high80` have lower permutation p (0.0025) but
their monthly winsorised mean is negative and the trend/momentum filters do
not improve the fair full-sample result. Bonferroni correction over 24 tested
methods gives p = 1.00 for the four named rules.

### 3.4 Walk-forward, regimes and turnover

- Walk-forward selection of cap/filter on November cohorts: training on
  2010-2017 chose cap **70%** + 200-DMA (train +20.3 points, 50 signals);
  2018-2025 out-of-sample +16.7 points (335 signals). Training on 2018-2025
  chose cap 70% + 200DMA + momentum (train +114.6 points on 37 signals), which
  is an outlier-driven training result; 2010-2017 out-of-sample +31.0 points on
  only 9 signals. The selected parameters are not the headline 85%/80% caps,
  which shows threshold and period instability.
- Market regime (using lagged Fama-French market above 10-month average and
  positive 12-month market return): `high85_trend200_mom` raw excess is +5.57%
  when market_ok true (n=7,561) and +9.50% when false (n=1,220), but medians
  are -7.13% and -5.13% in both regimes. `vol_scaled_trend` raw excess is
  -2.65% in weak 12-month markets. The signal is not a reliable regime filter.
- Yearly November cohorts: `high85_trend200_mom` positive 10/16 years (worst
  -16.35%, best +42.95%, median +5.72%); `high80_trend200` 11/16 (worst -8.58%,
  best +39.02%); `vol_scaled_trend` 12/16 (worst -18.55%, best +52.72%).
- Rough turnover/cost: for the three main rules (`high85_trend200_mom`,
  `high80_trend200`, `vol_scaled_trend`), November cohorts replace about
  **96-100%** of names year to year; at 20bp round-trip this is about
  **0.19-0.20 percentage points per year**. That is material against a
  full-month winsorised edge of +0.45% for `high80_trend200`, and costs/taxes
  are not otherwise tested.

## 4. Fundamental candidate `ey10_below_high15`

### 4.1 Independent re-measurement

Definition: `ey >= 10` (earnings yield, percent), `roa > 0`, `prox <= 0.85`
(price at most 85% of trailing 52-week high), on annual panels. `fwd` is the
saved 1-year forward return. I recomputed from the panel CSVs.

| Panel | Signals | Tickers | Avg names/yr | Raw pass mean | Pooled raw edge | Same-year pooled edge | Yearly mean spread | Yearly t | Years positive | Median row excess | Beat universe % | H1 / H2 spread |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| large | 558 | 246 | 37.2 | 29.03% | +13.82 pp | **+6.92 pp** | **+3.47 pp** | **1.23** | 8/16 | +2.87 pp | 54.8 | +4.18 / +2.67 |
| mid | 330 | 165 | 23.6 | 28.32% | +13.14 pp | **+5.81 pp** | **+2.23 pp** | **0.78** | 8/14 | **-1.50 pp** | 48.5 | +2.90 / +1.73 |
| small | 466 | 192 | 31.1 | 29.16% | +9.32 pp | **+1.49 pp** | **+1.02 pp** | **0.49** | 7/15 | **-1.40 pp** | 48.1 | +1.36 / +0.71 |

The headline +13.82/+13.14/+9.32 points reproduces exactly, but it compares
selected rows with the pooled universe average across years. In fair same-year
terms the large/mid/small edges are roughly **half or less**; mid and small
median signals are negative. Only 7-8 years out of 14-16 have a positive
yearly spread. The older `panel_frames.csv` replicate gives large +10.40 raw
pooled edge, +3.92 yearly mean, t 1.35, 10/16 positive years.

Sensitivity and alternatives (large / mid / small raw pooled edge):
- `ey10_below_high20`: +15.70 / +16.75 / +13.65 pp raw, but yearly t 0.70 /
  0.14 / 0.49 and H2 **-2.49 pp** in mid.
- `ey_floor_10` alone (no near-high gate): +4.61 / +4.82 / +0.87 pp; yearly t
  0.91 / 1.44 / -0.26; still selects many near-high names.
- `below_high15` alone (no earnings-yield gate): +7.03 / +6.86 / +9.40 pp raw,
  but yearly t 0.18 / 0.56 / 0.79 and H2 negative in large/mid. Part of the
  apparent edge is the price drawdown condition plus year/size composition,
  not proven earnings-yield alpha.
- `ey15_below_high15`: +18.08 / +16.08 / +9.25 pp raw, yearly t 0.66 / 0.49 /
  0.12, n only 276/180/254 rows.
- `risk_adjusted_value`: +1.27 / +2.06 / +3.39 pp raw, yearly t -0.02 / -0.10 /
  0.79, H1 negative in large/mid; no reliable edge.

### 4.2 Concentration, permutation, and data issues

- Top 5 tickers supply **28.5%** (large; BBWI, MU, NFLX, WDC, TPR), **58.8%**
  (mid; CAR, AEO, GMCR, URBN, TEX), and **122%** (small; MTDR, BKE, NSP, DFIN,
  KTB) of total summed excess in large/mid/small respectively (the small top 5
  exceed 100% because the remaining names sum negative). Leave-one-year-out
  mean yearly edge stays positive: large 7.34-16.37 pp, mid 5.73-15.22 pp,
  small 2.51-11.24 pp, so no single year is the whole story, but the small
  result is thin and skewed to a few names.
- Sector mix: large has Financials 118 rows (21%), Energy 63, Industrials 62.
  The sector file only covers S&P 500 names, so sector bias for mid/small
  cannot be checked from this file.
- Row-level within-year permutation p: large 0.001, mid 0.004, small 0.242.
  With Bonferroni over 18 rules: 0.018 / 0.072 / 1.00; over 54 rule-universe
  tests: 0.054 / 0.216 / 1.00. However row-level permutation treats names in
  the same year as independent and overstates confidence; the yearly clustered
  t-stats (1.23 / 0.78 / 0.49) are the better guide and are not significant.
- **Restatement/point-in-time risk:** `panel.csv` mixes `companyfacts+...`
  sources (most rows include current companyfacts and/or hf data). The
  fundamentals are not a true as-filed point-in-time history; I cannot remove
  restatement leakage with saved data.
- **Definition mismatch found:** In `scratch/worker_fundamental/eval_fundamental.py`,
  the panel rule `ey10_below_high15` uses `roa > 0` (via `ey_floor_10`), but
  `current_eval` for `ey10_below_high15` checks `roic > 0`, and `current_fields`
  fills `roic` from **ROE %**, not ROIC or ROA. The eight example names are not
  affected because all are decided by EY/proximity, but live scan results can
  differ. Any implementation must use one consistent definition.
- Rough turnover: about 86-91% of names change year to year; at 20bp
  round-trip this is about 0.17-0.18 pp/year, small relative to the ~3.5 pp
  yearly large spread but not zero.

### 4.3 Current examples and Best Buy

`ey10_below_high15` current outputs from the worker's table: BBY **NO SAFE
BUY** (EY 7.6% < 10%, 13.8% off high), HRB **BUY** at $54.78 (frozen $71.42),
PRDO **BUY** at $28.93 (frozen $42.07), SAIC/BRC/UNH/EVR/MLI **NO SAFE BUY**
(EY 5.0-7.4%). BBY's formula ceiling would be $70.19, but the rule correctly
does not call it a buy.

## 5. News, events, analyst and positioning signals

### 5.1 Independent re-check

I rebuilt the short-interest join with a 12-calendar-day publication lag and
recomputed the signals on the annual panels. Saved short-interest rows:
1,523,889 after excluding the 999 placeholder; 0 duplicate ticker-settlement
rows. Values match the worker report:

| Signal | Panel | N | Avg names/yr | Yearly spread | Yearly t | Years positive | Ex-2020/21 edge | Median row excess |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| high days-to-cover (top fifth) | large | 730 | 91.3 | -2.82 pp | **-2.96** | 1/8 | -4.90 pp | -5.00 pp |
| | mid | 318 | 39.8 | -1.68 pp | -0.63 | 4/8 | -5.35 pp | -6.07 pp |
| | small | 429 | 53.6 | -1.39 pp | -0.83 | 4/8 | -3.46 pp | -5.32 pp |
| low days-to-cover (bottom fifth) | large | 717 | 89.6 | +3.53 pp | 2.06 | 7/8 | +2.03 pp | 0.00 pp |
| | mid | 310 | 38.8 | +2.88 pp | 1.26 | 6/8 | +2.73 pp | -0.83 pp |
| | small | 419 | 52.4 | +2.98 pp | 1.03 | 5/8 | +4.40 pp | -3.66 pp |
| short-interest drop >=20% | large | 140 | 17.5 | +5.91 pp | 2.79 | 6/8 | +3.40 pp | +3.73 pp |
| | mid | 59 | 8.4 | +4.82 pp | 1.40 | 5/7 | +5.87 pp | +5.29 pp |
| | small | 71 | 8.9 | +7.14 pp | 1.48 | 4/8 | **-1.13 pp** | +0.28 pp |
| short-interest spike >=20% | large | 261 | 32.6 | -3.56 pp | -1.25 | 2/8 | not shown | -1.82 pp |

All positioning tests start in 2018, so there is **no first-half 2010-2017
evidence**. After correction for the 15 signals x 3 universes = 45 tests:
- high days-to-cover large is the strongest two-sided result (p ~0.003;
  Bonferroni ~0.14);
- short-interest drop large one-sided p ~0.0026; Bonferroni over 45 ~0.12;
- low days-to-cover large one-sided p ~0.0197; Bonferroni ~0.89;
- nothing reaches 0.05 after correction, and mid/small t-values are below 1.5.
- Short-interest drop loses its sign in small caps outside 2020-21; it is not
  a consistent rule across universes.

No saved historical news archive or labelled sentiment exists: only 9
`cache/news_*.json` files with 10 current headlines each (AAPL, BBY, CFG, COKE,
CPT, LULU, NVDA, ORLY, SPCX). News sentiment therefore cannot be tested.

### 5.2 Current snapshot checks

- Current 18 `IN BUY ZONE` rows. Frozen safe rows in whole-market scan: 356.
- High days-to-cover > 5 on **9 of 18** buy-zone rows (matches worker notice).
- Analyst-target ceiling (frozen margin of safety x analyst target): the ceiling
  is below the frozen safe buy on **14 of 18** rows, and the current price is
  above that ceiling on **8 of 18** rows. For BBY: frozen safe $95.10, fair
  $121.92, analyst target $99.9524, margin 0.78002, ceiling **$77.96**, price
  $92.65 -> **WAIT / NO SAFE BUY**. HRB ceiling $42.64, price $48.21 -> WAIT;
  PRDO ceiling $33.00, price $27.77 -> not above ceiling; BRC $85.79 vs $78.22
  -> not above; UNH $362.47 vs $350.35 -> not above; EVR ceiling equals frozen
  $295.54; MLI ceiling $60.83 vs $52.67 -> not above.
- This ceiling is **snapshot-only**. Saved history has no analyst-target path,
  so it cannot be backtested. Treat it as a warning/illustration, not a proven
  rule.

## 6. Investor signals and investor-trade outcomes

### 6.1 `active_buy_clean` (one quarter only)

Independent rebuild from `data/smart_money_overlap.csv.gz` and saved
`data/wide_prices.parquet`: universe 5,251 whole-market corporations with a
valid price near latest date; 74 signals; mean quarter-end excess **+15.97
points** (size-tier adjusted, winsorised), median **+7.92 points**, t **2.68**;
filing-date window mean excess +8.98 points; raw mean quarter return +8.07%.
This matches the worker's numbers.

Stress results:
- Top 2 contributors OGN and PAYO supply **40.7%** of summed excess; top 5
  (adds SLGL, PRCT, CBIO) supply **72.1%**. Ex-top-2: n=72, mean excess +9.73
  points, t 2.35. Ex-top-5: n=69, mean excess +4.77 points, **t 1.72**.
  5/95% trimmed mean +10.19 points.
- Sectors: Healthcare 18, Technology 16, Consumer Cyclical 13, Industrials 9,
  Financial Services 9; tiers: small 27, mid 25, large 22.
- One quarter only; 22 candidates tested; the reported t=2.68 gives one-sided
  p=0.0036, Bonferroni over 22 = **0.080** even before accounting for one
  quarter/cross-sectional dependence.
- Current 18 `IN BUY ZONE` names: `active_buy_clean` fires on **0**. Only ACN
  has any tracked active/value buy, and ACN also has an active seller and puts
  bought.
- Recommendation: optional investor note/veto only, default **NO SIGNAL**; do
  not use it to set a safe-buy price.

### 6.2 Investor-trade audit verification

I checked the worker's saved outputs (`scratch/worker_investor_trades/`):
30 managers, 170 raw SEC filing files, **109,932 stock trades**, five trade
periods (2025-09-30 to 2026-09-30), **0 duplicate (fund, ticker, period,
action) rows**. The key report numbers reproduce from the saved tables:

- Fama-French market basis, >= $1m, 6-month: NEW +0.5% (n=3,509), ADD -1.1%
  (n=18,769), TRIM -0.1% (n=15,552), SELL -2.6% (n=2,694); pool buys -0.8% vs
  sells -0.5%, buy-minus-sell -0.4%. Filing-date buy-minus-sell is also about
  -0.4%. (Note: equal-weight stock benchmark shows much larger raw returns but
  the signed buy-minus-sell difference remains small.)
- Manager FF-basis results for the 23 managers with >=20 trades: mean signed
  excess **-1.04%**, median +0.11%, t **-1.31**, 14 positive / 9 negative —
  exactly the report's headline.
- Filing-date manager table shows huge positive t-values for index-like
  managers State Street (+5.97%, t 9.9 on 7,142 trades) and Fidelity (+5.03%,
  t 4.73 on 1,764); this is because their thousands of positions are highly
  correlated/index-flow-like and the filing-date window differs, not evidence
  of stock-picking skill. Manager-equal-weight filing-basis mean is -3.65%
  (report: -3.7%), consistent with the report's conclusion. The report's
  main manager table uses the FF basis (State Street +0.1), so the headline is
  not using the misleading filing-basis large-firm number.
- Trade-level signed excess (FF market, 6m) pooled mean -0.50%, median -1.07%;
  grouping by ticker-period to reduce cross-manager duplication gives mean
  -0.93%, t -2.40 across 11,616 clusters. Top 5 tickers by signed excess sum
  (AXTI, SNDK, MU, FCEL, HYMC) dominate positive contributors, but total
  signed sum is negative; removing top 5 makes mean more negative (-0.83%).
- The extreme examples are real in the saved adjusted-price data but are
  repeated across many managers and are not independent evidence: SNDK
  +857.8% 6-month, ICHR +509%, UCTT +463%, PRAX +422%; worst GOSS -94.7%,
  SION -86.9%, MVIS -84.4%, CMPX -80.3%. Reported price per share can differ
  from split-adjusted market close by the split factor (e.g., SNDK 8x, GOSS
  80x), so do not compare those two columns without split context. The
  worker's data-fix notes and the extreme-trade list are reproducible from the
  saved tables.
- Overall: no reliable evidence that following these 13F buys/sells beats the
  market or that any manager has proven skill. The audit is descriptive, with
  only 3 usable 6-month cohorts and 1 usable 12-month cohort; sample size and
  45-day lag prevent a strong conclusion in either direction.

## 7. Validation harness check

- `python tools/safe_buy_eval.py --check` passes ("all self-check cases pass").
- I independently recomputed yearly clustered t-statistics for
  `E_consensus_selective` (large) and `baseline_frozen_factor_top20` (large):
  my yearly t values **1.71** and **1.536** match the saved table exactly. The
  harness's `t_stat` uses one value per active year, not individual stock rows,
  so it is not inflated by within-year stock correlation. (It uses a normal
  approximation with only 14-16 years; small-sample t would be slightly more
  conservative, but this does not change the conclusion.)
- The harness reports **0 strict passes** and a few exploratory passes
  (`baseline_frozen_factor_top20` large +3.05 pp, `E_consensus_selective`
  large +1.10 pp and small +1.93 pp; shuffle p 0.003-0.073; Bonferroni p
  0.66-1.00). Note `baseline_frozen_factor_top20` is a four-factor percentile
  baseline, not the app's frozen weighted composite; the panel cannot
  reproduce the app's actual fair value/safe-buy/score path.
- Snapshot calibration remains descriptive only; candidate proxies on the
  snapshot (e.g., using FCF/EV as earnings-yield proxy) cannot prove a rule.

## 8. Best Buy and example-name conclusions

| Ticker | Price | Frozen safe | 52W high | Price cap 85% high | Trend/mom condition | Price candidate result | Fundamental `ey10_below_high15` | Analyst-target ceiling |
|---|---:|---:|---:|---:|---|---|---|---:|
| BBY | 92.65 | 95.10 | 107.54 | 91.41 | passes | **NO SAFE BUY** (above cap) | **NO SAFE BUY** (EY 7.6%, 13.8% off high) | 77.96, **WAIT** |
| HRB | 48.21 | 71.42 | 58.67 | 49.87 | passes | BUY (below 85% cap) | BUY ($54.78) | 42.64, WAIT |
| PRDO | 27.77 | 42.07 | 38.50 | 32.73 | fails 200-DMA (mom -4.0) | WAIT (trend filter) | BUY ($28.93) | 33.00 |
| SAIC | 147.86 | 180.41 | 176.57 | 150.08 | passes | BUY (below 85% cap) | NO SAFE BUY (EY 6.2%) | 132.52, WAIT |
| BRC | 78.22 | 91.73 | 99.29 | 84.40 | fails 200-DMA (mom -2.7) | WAIT (trend filter) | NO SAFE BUY (EY 5.8%) | 85.79 |
| UNH | 350.35 | 365.81 | 461.62 | 392.38 | fails 200-DMA (mom +7.8) | WAIT (trend filter) | NO SAFE BUY (EY 5.0%) | 362.47 |
| EVR | 279.25 | 295.54 | 388.71 | 330.40 | fails 200-DMA (mom -16.8) | WAIT (trend filter) | NO SAFE BUY (EY 6.5%) | 295.54 |
| MLI | 52.67 | 53.94 | 71.12 | 60.45 | fails 200-DMA (mom -8.2) | WAIT (trend filter) | NO SAFE BUY (EY 7.4%) | 60.83 |

No price method triggers BBY at the current price. The cleanest fixed-price
guard for BBY is the 85% of 52-week-high cap (**$91.41**), which is below
today's $92.65; this directly addresses the near-high complaint without
claiming a full proven strategy. The earnings-yield rule also rejects BBY and
requires a larger discount because BBY's EY is only 7.6%. HRB/SAIC trigger
some price rules while BRC/UNH/EVR/MLI are rejected by the 200-day trend
filter; these are judgments under research rules, not proven outcomes.

## 9. Files written

All under `scratch/worker_robustness2/` unless noted:

- `stress_price.py`, `stress_price.log` — independent raw-price rebuild,
  candidate re-measurement, subset/price/universe splits, concentration,
  permutation, walk-forward, market-regime splits, snapshot example checks.
- `price_raw_verification.csv`, `price_stress_metrics.csv`,
  `price_subsets.csv`, `price_concentration.csv`, `price_permutation.csv`,
  `price_walkforward.csv`, `snapshot_examples_check.csv`.
- `stress_fund_news.py`, `stress_fund_news.log` (plus `stress_news.log`,
  `stress_snap.log`) — fundamental candidate re-measurement, short-interest
  rebuild, snapshot target-cap/DTC checks.
- `fundamental_stress_metrics.csv`, `fundamental_concentration.csv`,
  `fundamental_by_year.csv`, `fundamental_permutation.csv`,
  `news_stress_metrics.csv`, `news_significance.csv`,
  `snapshot_buyzone_check.csv`.
- `stress_investor.py`, `stress_investor.log`,
  `stress_investor_signal.log` — independent investor-signal rebuild and
  investor-trade audit checks.
- `investor_active_buy_clean_rows.csv`.
- `reports/buyzone_research/worker_robustness.md` — this report.

No production file, existing report, cache, frozen rule, or Git state was
changed by this worker. Raw SEC filings fetched by the investor-trades worker
remain in `scratch/worker_investor_trades/raw/`; they are scratch inputs, not
committed production data.

## 10. What would be needed to prove a replacement

1. Point-in-time historical fundamentals as filed (no restatements), historical
   fair values, historical analyst targets, and historical safe-buy/quality
   fields — none exist in the saved data today.
2. A clean split-adjusted price universe with better delisted-name coverage and
   consistent $1/$5 price floors and liquidity screens.
3. A pre-registered rule with thresholds fixed before looking, tested on
   multiple independent periods (walk-forward), with median and winsorised
   returns, real turnover/tax costs, and a multiple-testing correction showing
   a stable edge across large/mid/small universes.
4. Forward paper-testing of any candidate on new scans before it changes the
   frozen score, status, ranks or alerts. For now, `ey10_below_high15`,
   `high85_trend200_mom`/`high80_trend200`, high days-to-cover avoidance, and
   `active_buy_clean` are watch-list research ideas only, not a validated
   replacement.
