# Worker report: composite safe-buy comparison

Date: 2026-12-29. Research only. No production code, frozen score, weights,
ranks, buy-zone rule, alerts, `reports/decisions.md` or existing report was
changed. Nothing was committed.

Files written:

- `scratch/worker_composite/eval_composite.py` — builds one common panel and
  runs the reference rules, 14 new composites, sensitivity checks and current
  examples.
- `scratch/worker_composite/common_panel.csv.gz` — 12,789 annual rows,
  1,327 tickers, 2010-2025, with fundamentals, price features, short-interest
  and insider features.
- `scratch/worker_composite/composite_results.csv` and
  `composite_results_primary.csv` — all results for 18 candidates x 3 panels.
- `scratch/worker_composite/sensitivity.csv` — 72 threshold rows.
- `scratch/worker_composite/current_examples.csv` — 18 candidates x 8 example
  stocks.
- `scratch/worker_composite/current_snapshot_counts.csv` — counts across the
  current scan.
- `scratch/worker_composite/analyst_cap_snapshot.py`, `current_analyst_cap.csv`,
  `analyst_cap_out.txt` — snapshot-only analyst-target ceiling proxy.
- `scratch/worker_composite/run_output.txt`, `summary.json`.

## 1. Bottom line

- **0 composites pass the strict protocol.** No wave-one or new composite is
  strong, stable and large enough to replace the frozen rule.
- The wave-one fundamental reference (`ey10_below15`: EY >= 10%, ROA > 0,
  price at least 15% below the 52W high) is still the best broad candidate:
  mean winsorised yearly excess **+4.80 / +5.38 / +7.78 pp** in large / mid /
  small, with **34.9 / 23.4 / 31.1 names per year**. Both halves are positive
  in large and mid; small second half is -0.26 pp. Its Bonferroni p is
  0.06 / 0.18 / 1.00, so it is exploratory, not proven.
- The price-only wave-one leader (`high85_trend200_mom`) is **not stable** on
  the common annual panel: mean excess **-5.88 large / +18.53 mid / +9.90
  small**. Its large-cap result has only 104 rows (6.5/year) and a negative
  second half (-0.85). This differs from the worker_price monthly panel
  (large excess +2.53%, all-universe raw +6.1%) because the common panel uses
  one July date per year and only panel universe names. Date and universe
  choice change the answer; treat the price rule as unproven.
- The most interesting **new selective composite** is
  `C05_ey8_off15_quality_trend`: EY >= 8%, ROA > 0, F-Score >= 5, accruals
  <= 0.03, Altman Z >= 1.8, 15% off high, above 200DMA. It is positive in
  both halves in all three universes (large +5.94/+10.74, mid +26.11/+0.80,
  small +25.04/+13.34) and mean excess **+7.83 / +2.34 / +9.74 pp**. But it
  holds only **2.4 / 1.4 / 2.7 names a year** and had fewer than 8 names in
  every year. It is a promising **wait/no-buy filter**, not a stand-alone
  proven strategy. Bonferroni p is 0.66 / 1.00 / 1.00.
- Adding short-interest, insider, buyback or days-to-cover filters either
  failed consistency (mid caps) or left too few names to mean anything.
  `C09_ey10_off15_trend_notHighDTC` has large +12.09 and small +9.94 mean
  excess, but large first half is -3.35, mid second half is -20.72, and it
  holds only 1.9-4.2 names/year.
- The current snapshot confirms the user's Best Buy concern: every strict
  candidate says **NO SAFE BUY** for BBY. The frozen safe buy is $95.10,
  price is $92.65, only 13.8% below the $107.54 52W high. The snapshot
  analyst-target ceiling is **$77.96**, and the 85% high cap is **$91.41**.
  On the current scan, strict composites keep only **0-9 of 356 frozen
  safe-buy rows** (0-2 of the 18 buy-zone rows), proving the desired
  selectivity and `NO SAFE BUY`/`WAIT` states are practical.
- Do not change the frozen rule from this study. Use the strongest selective
  checks only as a non-scoring research overlay with clear `NO SAFE BUY` /
  `WAIT` reasons, and collect forward records before promotion.

## 2. Common panel and test design

The three saved annual panels (`data/panel.csv`, `panel_mid.csv`,
`panel_sp600.csv`) were merged with the validated price features from
`scratch/worker_validation/panel_price_features.csv.gz`. Where the price file
had no match, `off_high_52` was filled from the panel's own `prox` field
(`1 - prox`). Short-interest and insider features were rebuilt with the
worker_news functions.

- Rows: **12,789**; tickers: **1,327**; years: **2010-2025**.
- Large panel: 6,824 rows, 664 tickers, 16 years. Mid: 2,700 rows, 472
  tickers, 14 years. Small: 3,265 rows, 414 tickers, 15 years.
- Returns: `fwd` is the saved next-12-month return. Forward 3-month and
  6-month returns come from the price feature file. Excess is the stock return
  minus the same-year universe mean. Winsorised excess clips `fwd` at 1/99
  within each year before subtracting the year mean.
- Missing inputs fail closed. A candidate must pass every gate to count as
  BUY. If the price is above the candidate safe buy or a valuation/quality gate
  fails -> `NO SAFE BUY`; if price is at/below the candidate safe buy but a
  trend/filter fails -> `WAIT`.
- Candidate safe buy: `min(frozen safe buy when available, cap x 52W high,
  price x EY / required EY)`. In the historical panel there is no frozen safe
  buy or fair value, so the historical mask is the equivalent gate:
  `EY >= required EY`, `off_high_52 >= cap`, plus the quality/trend/filter
  rules. The dollar safe buy is reconstructed for current examples.
- Shuffle test: 300 random draws per year with the same number of picks per
  year, sampled from that year's eligible rows. Bonferroni p multiplies the
  shuffle p by 18 candidates tested (4 references + 14 composites).
- Strict pass requires: >= 8 picks, positive winsorised excess, both halves
  positive, shuffle p <= 0.10, Bonferroni p <= 0.05, beat-universe > 50%, and
  no year worse than -15 pp. Exploratory pass is weaker (positive excess, both
  halves positive, shuffle p <= 0.10).
- This is in-sample research. Fundamentals are not strict point-in-time;
  restatements can leak. There is no historical fair value, safe buy, analyst
  target or quality score in the panels. The price files are close-only.

## 3. Candidates tested

Reference rules from wave one:

- `ref_ey10_below15`: EY >= 10%, ROA > 0, 15% off 52W high.
- `ref_high85_trend200_mom`: 15% off high, above 200DMA, positive 12-1 momentum.
- `ref_high80_trend200`: 20% off high, above 200DMA.
- `ref_vol_scaled_trend`: volatility-scaled cap, above 200DMA.

New composites (all 14 tested on the same panel):

| Candidate | Rule |
|---|---|
| `C01_ey10_off15_above200` | EY >= 10%, ROA > 0, 15% off high, above 200DMA |
| `C02_ey10_off15_above200_mom` | C01 plus positive 12-1 momentum |
| `C03_ey10_off20_above200` | EY >= 10%, ROA > 0, 20% off high, above 200DMA |
| `C04_ey10_off20_above200_mom` | C03 plus positive momentum |
| `C05_ey8_off15_quality_trend` | EY >= 8%, ROA > 0, F-Score >= 5, accruals <= 0.03, Altman >= 1.8, 15% off high, above 200DMA |
| `C06_quality_value_off15_trend_mom` | EY >= 4%, ROA > 0, ROIC >= 10%, F-Score >= 6, 15% off high, above 200DMA, positive momentum |
| `C07_ey10_off15_trend_lowDTC` | C01 plus low days-to-cover (bottom fifth; short-interest data required) |
| `C08_ey10_off15_trend_shortdrop` | C01 plus short interest dropped >= 20% |
| `C09_ey10_off15_trend_notHighDTC` | C01 plus avoid high days-to-cover (top fifth when data exists) |
| `C10_ey10_off15_trend_buyback` | C01 plus buyback proxy (shares in bottom fifth of yearly change) |
| `C11_ey10_off15_trend_insiderCluster` | C01 plus cluster insider buying in prior 3 months |
| `C12_strict_ey8_quality_off20_trend_mom` | EY >= 8%, ROA > 0, F-Score >= 5, accruals <= 0.03, Altman >= 1.8, 20% off high, above 200DMA, positive momentum |
| `C13_ey8_volscaled_trend` | EY >= 8%, ROA > 0, volatility-scaled cap, above 200DMA |
| `C14_quality_value_off20_trend_mom` | EY >= 4%, ROA > 0, ROIC >= 10%, F-Score >= 6, 20% off high, above 200DMA, positive momentum |

## 4. Common results table

Mean excess = winsorised yearly excess in percentage points. Names/year is
the average number of buy signals per year. Halves are raw yearly spread
(first half <= 2017 / second half >= 2018). Bonferroni p is after 18 tests.

| Candidate | Large | Mid | Small | Names/yr L/M/S | Half spreads L; M; S | Bonf p L/M/S |
|---|---:|---:|---:|---:|---|---|
| `ref_ey10_below15` | 4.80 | 5.38 | 7.78 | 34.9 / 23.4 / 31.1 | 4.3/2.5; 3.3/1.2; 2.2/-0.3 | 0.06 / 0.18 / 1.00 |
| `ref_high85_trend200_mom` | -5.88 | 18.53 | 9.90 | 6.5 / 4.9 / 10.9 | 15.3/-0.8; 16.7/30.7; 8.4/8.0 | 1.00 / 0.06 / 0.60 |
| `ref_high80_trend200` | 3.72 | 6.67 | 7.18 | 6.5 / 5.4 / 10.0 | -10.5/1.8; 20.7/-2.2; 7.4/3.8 | 1.00 / 0.54 / 1.00 |
| `ref_vol_scaled_trend` | -10.48 | 4.61 | 7.64 | 1.8 / 0.9 / 1.8 | -14.1/-17.4; 16.3/19.6; 1.3/1.6 | 1.00 / 1.00 / 1.00 |
| `C01_ey10_off15_above200` | 9.81 | -0.66 | 11.43 | 3.1 / 2.2 / 5.3 | -3.4/9.8; 13.2/-21.7; 32.1/10.1 | 0.18 / 1.00 / 0.72 |
| `C02_ey10_off15_above200_mom` | 4.45 | 21.37 | 13.37 | 1.1 / 0.9 / 3.1 | 17.5/1.2; 17.0/0.7; 26.3/14.3 | 1.00 / 0.18 / 0.84 |
| `C03_ey10_off20_above200` | 8.98 | 0.69 | 13.08 | 1.2 / 0.8 / 2.3 | -2.5/18.3; 16.0/-23.2; 34.6/10.3 | 1.00 / 1.00 / 1.00 |
| `C04_ey10_off20_above200_mom` | -6.24 | 68.94 | 22.47 | 0.3 / 0.2 / 0.8 | -13.2/-3.6; 54.5/114.4; -5.2/13.5 | 1.00 / NA / 1.00 |
| `C05_ey8_off15_quality_trend` | 7.83 | 2.34 | 9.74 | 2.4 / 1.4 / 2.7 | 5.9/10.7; 26.1/0.8; 25.0/13.3 | 0.66 / 1.00 / 1.00 |
| `C06_quality_value_off15_trend_mom` | 2.59 | 6.36 | 10.17 | 2.4 / 1.1 / 2.9 | 16.2/5.1; 18.8/-17.6; 7.4/7.2 | 1.00 / 1.00 / 1.00 |
| `C07_ey10_off15_trend_lowDTC` | 9.50 | -24.13 | 12.65 | 0.4 / 0.5 / 0.9 | NA/12.3; NA/-23.2; NA/26.5 | 1.00 / 1.00 / 1.00 |
| `C08_ey10_off15_trend_shortdrop` | 96.56 | 42.29 | 7.91 | 0.1 / 0.1 / 0.3 | NA/102.1; NA/43.9; NA/-7.1 | NA / NA / NA |
| `C09_ey10_off15_trend_notHighDTC` | 12.09 | 0.98 | 9.94 | 2.7 / 1.9 / 4.2 | -3.4/15.6; 13.2/-20.7; 32.1/7.4 | 0.12 / 1.00 / 1.00 |
| `C10_ey10_off15_trend_buyback` | 22.46 | 1.06 | 7.95 | 0.6 / 0.8 / 1.1 | -7.9/41.5; -15.7/-6.1; -1.7/9.6 | 0.54 / 1.00 / 1.00 |
| `C11_ey10_off15_trend_insiderCluster` | -34.36 | 0.27 | 26.91 | 0.1 / 0.1 / 0.5 | -28.5/-42.5; 21.5/-19.7; NA/27.5 | NA / NA / 1.00 |
| `C12_strict_ey8_quality_off20_trend_mom` | -9.41 | 48.91 | 24.00 | 0.3 / 0.1 / 0.4 | -13.2/-7.6; 49.6/44.9; -5.2/29.1 | 1.00 / NA / 1.00 |
| `C13_ey8_volscaled_trend` | -17.84 | 10.10 | 15.21 | 0.4 / 0.2 / 0.7 | -27.3/-16.9; 28.1/-23.8; 15.6/7.4 | 1.00 / NA / 1.00 |
| `C14_quality_value_off20_trend_mom` | -9.76 | 34.69 | 10.80 | 0.8 / 0.2 / 0.7 | -13.2/2.1; 39.0/26.8; -6.3/4.8 | 1.00 / NA / 1.00 |

Rows with very large `mean excess` such as C08 (one pick in large, one in mid),
C04, C11 and C12 are **not usable**: the sample is 1-13 picks over 14-16 years
and the result is dominated by one or two extreme winners. They are shown so
the search is not hidden, not as recommendations.

Exploratory passes (positive excess, both halves positive, shuffle p <= 0.10):
the large and mid `ref_ey10_below15`; large `C05`; mid `C02`;
mid and small `ref_high85_trend200_mom`; small `C01`, `C02`, `C03` and `C09`.
**None is a strict pass** after Bonferroni and sample/worst-year checks.

Key details for the leading composites:

- `C01` large: 50 picks total (3.1/year), only 2 of 16 years have >= 8 picks;
  worst year -69 pp; large p_bonf 0.18. Small: 80 picks, 5.3/year, 3 of 15
  years with >= 8, mean excess +11.43, Bonf p 0.72. Mid: 31 picks, -0.66.
- `C09` large: 43 picks (2.7/year), mean excess +12.09, but first half -3.35
  and worst year -69 pp; Bonf p 0.12. Mid: +0.98 with second half -20.72.
  Small: +9.94, 4.2/year, Bonf p 1.00.
- `C05`: 38 / 19 / 41 picks total (2.4 / 1.4 / 2.7 per year), **zero years**
  with >= 8 picks in any universe. All six half spreads are positive, but
  worst years are -31.25 / -38.00 / -22.93 pp, and Bonferroni p is 0.66 / 1.00
  / 1.00. It is the best selective idea, not a validated rule.

## 5. Threshold sensitivity

72 variants were tested: EY floors 8/10/12%, off-high caps 10/15/20/25%, with
and without positive momentum, across all three panels. Highlights:

- Large: `ey12/off15/trend` +7.13 (2.2 names/year, halves 2.4/3.4, p_bonf
  0.90); `ey10/off15/trend` +9.81 (3.1/year, halves -3.4/9.8, p_bonf 0.36);
  `ey10/off15/trend+mom` +4.45 (1.1/year, halves 17.5/1.2, p_bonf 1.00).
- Mid: `ey10/off15/trend+mom` +21.37 (0.9/year, halves 17.0/0.7, p_bonf 0.24);
  `ey12/off15/trend+mom` +31.80 (0.7/year, halves 39.5/4.3, p_bonf 0.24);
  `ey10/off15/trend` -0.66 (halves 13.2/-21.7, p_bonf 1.00).
- Small: `ey12/off15/trend` +15.87 (4.1/year, halves 19.0/17.9, p_bonf 0.18);
  `ey10/off15/trend` +11.43 (5.3/year, halves 32.1/10.1, p_bonf 0.84);
  `ey12/off15/trend+mom` +19.65 (2.5/year, halves 24.3/28.3, p_bonf 0.18).

The search does not produce a stable threshold across universes. Higher EY
floors or deeper off-high caps often look better but fall below 3-5 names a
year and have large worst-year losses. No threshold survives the 18-test
Bonferroni check.

## 6. Current examples (whole-market scan, 2026-12-28)

Current proxies: EY = 100 / P/E; ROA sign = ROE sign; ROIC = ROIC spread;
vol_1y for examples comes from worker_price's saved 1-year volatility. Safe
price = min(frozen safe, 52W-high cap, price x EY / required EY). `WAIT`
means the price is under the candidate safe buy but a trend/filter fails.

| Ticker | Price | Off 52W high | Frozen safe | `ref_ey10_below15` | `ref_high85_trend200_mom` | `C01_ey10_off15_above200` | `C05_ey8_off15_quality_trend` | `C09_..._notHighDTC` |
|---|---:|---:|---:|---|---|---|---|---|
| BBY | 92.65 | 13.8% | 95.10 | NO SAFE $70.19 | NO SAFE $91.41 | NO SAFE $70.19 | NO SAFE $87.74 | NO SAFE $70.19 |
| HRB | 48.21 | 17.8% | 71.42 | BUY $49.87 | BUY $49.87 | BUY $49.87 | BUY $49.87 | WAIT $49.87 (high DTC) |
| PRDO | 27.77 | 27.9% | 42.07 | BUY $28.93 | WAIT $32.73 | WAIT $28.93 | WAIT $32.73 | WAIT $28.93 |
| SAIC | 147.86 | 16.3% | 180.41 | NO SAFE $91.27 | BUY $150.08 | NO SAFE $91.27 | NO SAFE $114.09 | NO SAFE $91.27 |
| BRC | 78.22 | 21.2% | 91.73 | NO SAFE $45.48 | WAIT $84.40 | NO SAFE $45.48 | NO SAFE $56.85 | NO SAFE $45.48 |
| UNH | 350.35 | 24.1% | 365.81 | NO SAFE $175.18 | WAIT $365.81 | NO SAFE $175.18 | NO SAFE $218.97 | NO SAFE $175.18 |
| EVR | 279.25 | 28.2% | 295.54 | NO SAFE $182.52 | WAIT $295.54 | NO SAFE $182.52 | NO SAFE $228.15 | NO SAFE $182.52 |
| MLI | 52.67 | 25.9% | 53.94 | NO SAFE $39.01 | WAIT $53.94 | NO SAFE $39.01 | NO SAFE $48.77 | NO SAFE $39.01 |

Reasons behind the main results:

- **BBY**: EY 7.6% is below the 8-10% floor, 13.8% off high is below the
  15-20% caps, and the 85% high cap ($91.41) is below the $92.65 price. All
  strict candidates say NO SAFE BUY. Frozen safe $95.10 is only 11.6% below the
  52W high and $2.45 above the current price.
- **HRB**: EY 11.4%, off high 17.8%, above 200DMA, positive momentum; it passes
  C01, C05 and safety-reference rules at a capped safe around $49.87. Adding
  the high-DTC filter turns it to WAIT because DTC is 8.1.
- **PRDO**: EY 10.4%, 27.9% off high, but price is below the 200DMA, so all
  composites with a trend filter say WAIT. The fundamental-only reference says
  BUY at $28.93.
- **SAIC**: 16.3% off high, above 200DMA, positive momentum; price-only
  reference says BUY at $150.08, but EY 6.2% fails C01/C05.
- **BRC, UNH, EVR, MLI**: below 200DMA, so trend-filtered rules say WAIT;
  EY or quality rules also fail for most.

Current-scan counts (composite mask; snapshot proxies; corporate rows only):
`ref_ey10_below15` 575 of all corporate rows / 66 of 356 frozen safe-buy rows /
5 of 18 buy-zone rows; `ref_high85_trend200_mom` 414 / 22 / 2;
`C01` 63 / 9 / 2; `C05` 24 / 2 / 2; `C03` 41 / 3 / 0; `C09` 44 / 7 / 1;
`C12` 8 / 0 / 0; `C13` 26 / 3 / 0. This confirms a selective rule can return
very few names or none. It also shows the current snapshot has 0-2 buy-zone
names passing the strict composites, versus 18 frozen names.

## 7. Snapshot-only analyst-target ceiling (not historically tested)

Saved history has no analyst targets, so this is descriptive only. Using the
frozen margin (`Safe Buy / Fair Value`) and capping fair value at the analyst
target, then taking the lower of frozen safe, target-safe and 85% of 52W high:

| Ticker | Price | Fair value | Analyst target | Frozen safe | Target-safe | 85% high | Capped safe | Price above cap? |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| BBY | 92.65 | 121.92 | 99.95 | 95.10 | 77.96 | 91.41 | 77.96 | YES |
| HRB | 48.21 | 91.56 | 54.67 | 71.42 | 42.64 | 49.87 | 42.64 | YES |
| PRDO | 27.77 | 56.10 | 44.00 | 42.07 | 33.00 | 32.72 | 32.72 | no |
| SAIC | 147.86 | 231.29 | 169.90 | 180.41 | 132.52 | 150.08 | 132.52 | YES |
| BRC | 78.22 | 117.61 | 110.00 | 91.73 | 85.79 | 84.40 | 84.40 | no |
| UNH | 350.35 | 468.98 | 464.69 | 365.81 | 362.47 | 392.38 | 362.47 | no |
| EVR | 279.25 | 347.70 | 347.70 | 295.54 | 295.54 | 330.40 | 295.54 | no |
| MLI | 52.67 | 69.16 | 78.00 | 53.94 | 60.83 | 60.45 | 53.94 | no |

Among the 18 current buy-zone rows: 14 have analyst target below fair value;
14 have target-safe below frozen safe; **8 of 18** are above the capped safe
(BBY, HRB, ADBE, MCY, ACN, SAIC, MAT, UHS). All 18 capped safes are at or
below the frozen safe. This is strong circumstantial support for adding an
analyst-target ceiling as a warning, but it has no historical test.

## 8. Investor signal overlay (descriptive only)

The 13F data saved in the repo covers one current quarter for the signal test
and five trade periods for the outcome audit. From `worker_investor_signal`:
`active_buy_clean` had 74 names, +16.0 points from quarter-end to 2026-12-15
and +9.0 points from filing date, but it is one quarter, sector-concentrated,
and fires on **0 of the 18 buy-zone rows** and **0 of the 8 example stocks**.
High-conviction and consensus buying performed worse than their size tiers in
that quarter. `worker_investor_trades` found 30 managers, 170 filings and
82,874 stock trades >= $1M; buys did not beat sells or the market at 6 months
(buy-minus-sell spread -0.4%) and manager-level skill was not significant.
The overlay is therefore **not included in the historical composite table**;
there is not enough history to test it as a safe-buy rule. The full details
and good/bad trade lists are in `worker_investor_trades.md` and
`worker_investor_signal.md`.

## 9. What this means and what to test next

1. **Keep the frozen rule unchanged.** No composite passes the strict
   protocol; the best broad rule (`ey10_below15`) is exploratory and still has
   small worst-year losses and no analyst/point-in-time history.
2. If the app shows a research strict-buy column, use a selective overlay with
   explicit `NO SAFE BUY` / `WAIT` reasons. The best candidate families are:
   - `C05`: EY >= 8%, quality gates (F-Score, accruals, Altman), 15% off high,
     above 200DMA. It is positive in both halves in all universes but holds
     only 1-3 names/year, so show it as a **wait filter**, not a promise.
   - `C01`/`C09`: EY >= 10%, 15% off high, above 200DMA, optionally avoid
     high DTC. They remove BBY and keep HRB, but mid-cap and worst-year
     results are weak.
   - Analyst-target ceiling and 85% high cap as warnings on snapshot rows;
     they cut BBY and 7 other buy-zone names but are untested historically.
3. Before any promotion, collect point-in-time fundamentals, historical fair
   value/safe buy/analyst targets, dated earnings/news events, and delisted
   price coverage. Forward-test the chosen overlay on future saved scans with
   costs and compare against simply waiting for the frozen rule.
4. Next wave should test whether the selective quality+value+trend overlay
   improves the **frozen** buy-zone rows specifically (not the whole universe),
   with a pre-registered threshold and no new multiple testing.

## 10. Reproduce

```bash
/tmp/venv/bin/python scratch/worker_composite/eval_composite.py
/tmp/venv/bin/python scratch/worker_composite/analyst_cap_snapshot.py
```

`eval_composite.py` reuses `common_panel.csv.gz` when present; delete that file
to rebuild the short-interest/insider merge from source data.
