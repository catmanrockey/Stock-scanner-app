# Worker news, events, analyst, insider and positioning research

Date: 2026-12-29. Worker: news/events/analyst/insider/short-interest.

This is research only. It does not change the frozen score, weights, ranks,
buy-zone rule, alerts, or `reports/decisions.md`. Production files were not
edited.

Files written:

- `scratch/worker_news/analyze_historical.py` — historical tests on saved panels.
- `scratch/worker_news/analyze_snapshot.py` — current whole-market snapshot audit.
- `scratch/worker_news/historical_signals.csv`, `baselines.csv`
- `scratch/worker_news/buyzone_snapshot.csv`, `examples_snapshot.csv`, `snapshot_summary.json`
- `reports/buyzone_research/worker_news.md` (this file)

## 1. Bottom line

1. **There is no saved historical news archive or labelled news sentiment.**
   Only 9 `cache/news_*.json` files exist (10 current headlines each, for AAPL,
   BBY, CFG, COKE, CPT, LULU, NVDA, ORLY, SPCX). Headlines are current and
   unlabelled; a news sentiment rule cannot be tested on the saved data and
   should not be added as if proven.
2. **Positioning signals are testable and modestly useful, but not strong
   enough to set a safe-buy price alone.** On saved panels (2010-2025 large,
   2012-2025 mid, 2011-2025 small):
   - High days-to-cover (top fifth) is a consistent **negative** signal:
     large -2.82pp yearly excess (t = -2.96), mid -1.68pp, small -1.39pp.
   - Short interest drop of 20%+ is consistently **positive**:
     large +5.91pp (t = +2.79), mid +4.82pp, small +7.14pp.
   - Low days-to-cover (bottom fifth) is positive in all three universes:
     large +3.53pp (t = +2.06), mid +2.88pp, small +2.98pp.
   - Big cluster insider buy (6-month window, $250k+) is positive in all three:
     large +3.73pp, mid +3.06pp, small +6.51pp, but t < 2 in every universe.
   - Buyback proxy (shares in bottom fifth of yearly change) is positive in all
     three: large +1.89pp (t = +2.05), mid +3.70pp, small +1.10pp.
   - Most simple insider buy/sell signals are weak or inconsistent across
     universes and should be confidence notes only, not hard gates.
3. **The snapshot-only fields give practical warning filters, not validated
   rules.** The biggest finding for the user's Best Buy example is the
   **analyst-target ceiling**:
   - BBY: frozen safe $95.10, fair value $121.92, analyst target $99.95.
     The frozen margin is 0.780 ($95.10 / $121.92). If fair value is capped at
     the analyst target and the same margin kept, the ceiling is
     **$99.95 x 0.780 = $77.96**. Price $92.65 is above that ceiling.
     So BBY's current safe buy is not supported by the analyst target.
   - The same cap cuts the frozen safe buy for 14 of 18 current `IN BUY ZONE`
     rows and puts 8 of 18 prices above the capped price (BBY, HRB, ADBE, MCY,
     ACN, SAIC, MAT, UHS). Using a stricter trigger, fair value more than 15%
     above the analyst target, flags 7 of 18 buy-zone rows; 6 of them are above
     the capped price (BBY, HRB, ADBE, ACN, SAIC, UHS); PRDO's capped price is
     $33.00 (still below its $27.77 price).
   - This has **no historical test** because saved history has no analyst
     targets. It is the highest-value candidate for another worker to test
     with point-in-time analyst data.
4. **Event/filing data has serious freshness limits.**
   - `10-Q Inflection` is missing for 3,274 of 6,540 rows. Of the 3,266 present,
     2,543 carry a parseable date; 765 of those dated rows (30%) are older than
     365 days, and 723 have no usable date (for example "Normal 10-Q trend" or
     "Not checked"). Seven of the 18 buy-zone rows have a stale dated 10-Q value
     (BBY 604 days, BRC 2,157, PRDO 3,194, EZPW 3,194, LOPE 5,020, ENS 2,554,
     HAL 5,660). Never use this field without checking the date printed in the
     string.
   - Fresh 10-Q warning (<=365 days): 411 rows in the whole scan, 18 safe-buy
     rows, 2 buy-zone rows (UHS and MLI). This is a small, useful warning set.
   - High-severity 8-K items (1.03, 3.01, 4.01, 4.02) in the last 90 days:
     126 rows in the whole scan, 5 safe-buy rows, 0 buy-zone rows.
   - 8-K Item 5.02 (executive/director change) in the last 90 days is too common
     to block buys: 1,084 rows in the whole scan, 133 safe-buy rows, 12 of 18
     buy-zone rows. Two or more 5.02 events in 90 days occur in 3 buy-zone rows
     (MAT, BRC, HAL) and 38 safe-buy rows; use only as a small caution.
   - Earnings within 7 days: 23 rows in the whole scan, 0 safe-buy rows and 0
     buy-zone rows. Within 14 days: 60 rows, 4 safe-buy rows, 0 buy-zone rows.
     UNH is the only buy-zone row within 21 days (18 days). Historical earnings
     dates are not saved, so this is a forward rule only.

## 2. What data was available and what was missing

| Data | Coverage and date range | Use in this study |
|---|---|---|
| `data/whole_market_scan.csv.gz` | 6,540 rows, snapshot date 2026-12-28; 18 `IN BUY ZONE`; 356 rows with a `Safe Buy / Stop` | Current snapshot only. Fields: `10-Q Inflection`, `8-K Red Flags`, `Next Earnings`, `Analyst Target`, `Insider Signal`, `Short % Float`, `Days to Cover`, `52W High`, `Accounting`, `Beneish Flag`. |
| `data/panel.csv` | 6,824 rows, 664 tickers, 2010-2025, yearly July dates, one-year `fwd` return | Historical large-cap test panel. `fwd` is decimal (0.15 = +15%). Panel is not point-in-time fundamentals; restatements can leak. Insider/short features are timed before the panel date, but panel `shares_chg` may not be point-in-time. |
| `data/panel_mid.csv` | 2,700 rows, 472 tickers, 2012-2025 | Historical mid-cap check. |
| `data/panel_sp600.csv` | 3,265 rows, 414 tickers, 2011-2025 | Historical small-cap check. |
| `data/insider_monthly.csv.gz` | 320,250 rows, 13,204 tickers, 2006-01 to 2026-09 | Summed over the 3 or 6 calendar months before each panel date. |
| `data/short_interest.csv.gz` | 1,849,900 rows, 2017-12-29 to 2026-11-30 | Latest settlement at least 12 days before each panel date (publication lag); 999.99 placeholder dropped. Panel coverage: 3,619 of 6,824 large rows, 1,576 mid, 2,114 small. |
| `data/wide_facts_extra.csv` | 10,243 rows | Not used; no event dates for this study. |
| `cache/news_*.json` | 9 tickers, 10 recent headlines each | Current only; no historical archive or sentiment labels. |
| `13F Overlap` in whole-market scan | All 3,266 filled rows say "Not checked (SEC 13F list unavailable)" | Not usable here. 13F/investor trade analysis is owned by the sibling investor worker. |
| `reports/events.md` | 30-day SEC filing events, 2026-12-17 run, 503 tickers | Confirms 431 material events mostly Form 4 (414) and 8-K (17); too recent and narrow for backtesting. |

## 3. Historical tests: 15 candidate signals

Method: for each panel row (stock-year), signal returns use the panel `fwd`
one-year return. `fwd` is winsorised at the 1st/99th percentile inside each
year. **Excess** is row return minus the same-year universe average; the
headline `yearly excess` and `t` use the equal-weighted average of yearly
signal spreads (so a year with many names does not dominate). `n / yr` is the
average number of names per year. A t above 2 (or below -2) is the usual
"probably not luck" mark; almost no signal clears it in all universes.

| Signal | Large n / yr | Large excess (t) | Mid n / yr | Mid excess (t) | Small n / yr | Small excess (t) |
|---|---:|---:|---:|---:|---:|---:|
| insider_cluster_buy_3m | 222 / 13.9 | +4.48pp (+1.72) | 107 / 8.2 | -0.87pp (-0.19) | 207 / 13.8 | +4.22pp (+1.20) |
| insider_big_cluster_buy_6m | 272 / 17.0 | +3.73pp (+1.37) | 129 / 9.9 | +3.06pp (+0.96) | 207 / 13.8 | +6.51pp (+1.83) |
| insider_net_buy_3m | 539 / 33.7 | +3.46pp (+1.35) | 247 / 17.6 | +0.97pp (+0.42) | 391 / 26.1 | +1.65pp (+0.99) |
| insider_buy_2x_sell_3m | 498 / 31.1 | +3.48pp (+1.31) | 231 / 16.5 | +1.32pp (+0.61) | 366 / 24.4 | +1.72pp (+0.89) |
| insider_no_sell_buy_3m | 400 / 25.0 | +3.20pp (+1.12) | 212 / 15.1 | +1.23pp (+0.68) | 301 / 20.1 | +1.36pp (+0.60) |
| insider_heavy_sell_3m_AVOID | 3505 / 219.1 | -0.53pp (-0.59) | 1047 / 74.8 | +0.60pp (+0.46) | 1127 / 75.1 | -1.44pp (-0.91) |
| insider_net_sell_3m_AVOID | 4650 / 290.6 | -0.64pp (-1.12) | 1585 / 113.2 | +0.07pp (+0.07) | 1790 / 119.3 | -0.87pp (-0.67) |
| short_low_days_to_cover | 717 / 89.6 | +3.53pp (+2.06) | 310 / 38.8 | +2.88pp (+1.26) | 419 / 52.4 | +2.98pp (+1.03) |
| short_high_days_to_cover_AVOID | 730 / 91.2 | -2.82pp (-2.96) | 318 / 39.8 | -1.68pp (-0.63) | 429 / 53.6 | -1.39pp (-0.83) |
| short_interest_spike_20_AVOID | 261 / 32.6 | -3.56pp (-1.25) | 153 / 19.1 | -0.35pp (-0.12) | 171 / 21.4 | -3.55pp (-0.77) |
| short_interest_drop_20 | 140 / 17.5 | +5.91pp (+2.79) | 59 / 8.4 | +4.82pp (+1.40) | 71 / 8.9 | +7.14pp (+1.48) |
| short_spike_and_high_dtc_AVOID | 31 / 3.9 | -1.15pp (-0.21) | 12 / 1.7 | +4.44pp (+0.39) | 4 / 1.3 | +16.71pp (+2.04) |
| insider_cluster_buy_and_low_dtc | 25 / 4.2 | +13.67pp (+1.49) | 16 / 2.0 | +7.52pp (+0.92) | 28 / 3.5 | -5.29pp (-1.12) |
| buyback_proxy_shares_bottom_quintile | 1289 / 80.6 | +1.89pp (+2.05) | 481 / 34.4 | +3.70pp (+1.83) | 475 / 31.7 | +1.10pp (+0.67) |
| dilution_proxy_shares_top_quintile_AVOID | 790 / 49.4 | -2.16pp (-1.63) | 495 / 35.4 | +0.79pp (+0.52) | 590 / 39.3 | -2.23pp (-1.28) |

Baselines: large mean forward return 14.79% (6,824 rows, 16 years), mid 14.70%
(2,700 rows, 14 years), small 19.35% (3,265 rows, 15 years), winsorised.

Large-cap details (raw mean, mean excess, median excess, hit rate, first half
2010-2017 vs second half 2018-2025):

| Signal | n | Raw mean | Mean excess | Median excess | Hit % | 1st half | 2nd half |
|---|---:|---:|---:|---:|---:|---:|---:|
| insider_cluster_buy_3m | 222 | 21.39% | +4.55pp | +3.01pp | 55.0% | +3.00pp | +5.97pp |
| insider_big_cluster_buy_6m | 272 | 24.24% | +5.71pp | +3.48pp | 55.9% | +2.70pp | +4.75pp |
| insider_net_buy_3m | 539 | 21.81% | +4.65pp | +1.50pp | 52.9% | +1.36pp | +5.57pp |
| insider_heavy_sell_3m_AVOID | 3505 | 13.46% | -0.36pp | -2.32pp | 46.1% | -0.60pp | -0.46pp |
| short_low_days_to_cover | 717 | 17.56% | +3.65pp | +0.69pp | 50.3% | — | +3.53pp |
| short_high_days_to_cover_AVOID | 730 | 11.06% | -2.85pp | -4.50pp | 42.7% | — | -2.82pp |
| short_interest_drop_20 | 140 | 23.08% | +6.62pp | +4.13pp | 54.3% | — | +5.91pp |
| short_interest_spike_20_AVOID | 261 | 9.90% | -1.93pp | -1.67pp | 47.5% | — | -3.56pp |
| buyback_proxy_shares_bottom_quintile | 1289 | 16.31% | +1.74pp | +0.37pp | 50.3% | +2.55pp | +1.23pp |
| dilution_proxy_shares_top_quintile_AVOID | 790 | 12.33% | -2.12pp | -3.88pp | 44.7% | -1.21pp | -3.12pp |

Verdicts on historical candidates:

- **Usable as confidence modifiers (not exact safe-buy price):**
  high days-to-cover (avoid/wait), short-interest drop 20%+ (positive),
  low days-to-cover (positive), big cluster insider buy 6m (mild positive),
  buyback proxy (mild positive), dilution proxy (mild avoid).
- **Weak/ambiguous, do not hard-gate:** simple insider net buys, no-sell buys,
  buy 2x sell, heavy sell, net sell. Heavy selling is negative in large/small
  but slightly positive in mid; it is not a reliable standalone veto.
- **Too thin / inconsistent, reject:** short spike + high days-to-cover,
  insider cluster buy + low days-to-cover, short-interest drop 20% in mid/small
  has only 8-9 names a year. Short data starts in 2018, so no pre-2018 half.

## 4. Current snapshot results (not a backtest)

Snapshot: 2026-12-28, 6,540 rows, 18 `IN BUY ZONE`, 356 rows with a frozen
`Safe Buy / Stop`.

| Candidate rule | All rows | Safe-buy rows | Buy-zone rows | Tickers in buy zone | Evidence status |
|---|---:|---:|---:|---|---|
| No buy if earnings <= 7 days | 23 | 0 | 0 | — | Untested historically; sensible forward rule |
| No buy if earnings <= 14 days | 60 | 4 | 0 | — | Untested historically; too tight for current market |
| No buy if earnings <= 21 days | 93 | 10 | 1 | UNH | Untested; only UNH affected |
| No new buy if recent 8-K high-severity 90d | 126 | 5 | 0 | — | Snapshot only; rare, strong face validity |
| No new buy if recent 8-K 5.02 90d | 1,084 | 133 | 12 | BBY, HRB, ADBE, LOPE, UNH, ACN, SAIC, MAT, EVR, BRC, HAL, MLI | Snapshot only; too common to hard-block |
| Wait if fresh 10-Q Early Warning | 281 | 9 | 1 | MLI | Snapshot only; needs date freshness |
| Wait if fresh 10-Q Watch or Early Warning | 411 | 18 | 2 | UHS, MLI | Snapshot only; 365-day freshness |
| Wait if fresh 10-Q deteriorating (Early Warning or OpM < -100bps and revenue < 0) | 325 | 12 | 1 | MLI | Snapshot only |
| Wait if analyst target < frozen safe | 10 | 10 | 4 | HRB, ADBE, SAIC, UHS | Snapshot only; no historical targets |
| Wait if fair value > 1.15 x analyst target | 365 | 21 | 7 | BBY, HRB, ADBE, PRDO, ACN, SAIC, UHS | Snapshot only; no historical targets |
| Analyst-target cap (target x frozen margin) puts price above ceiling | 209 | 209 | 8 | BBY, HRB, ADBE, MCY, ACN, SAIC, MAT, UHS | Snapshot only; unproven |
| Fair > 1.15 x target AND price above target-cap ceiling | 17 | 17 | 6 | BBY, HRB, ADBE, ACN, SAIC, UHS | Snapshot only; most selective target rule |
| Avoid if short > 10% float | 1,273 | 36 | 6 | BBY, HRB, EZPW, LOPE, MAT, ENS | Snapshot count; similar history exists only for days-to-cover |
| Avoid/wait if days-to-cover > 5 | 1,591 | 122 | 9 | BBY, HRB, EZPW, LOPE, PRDO, FCFS, SAIC, MAT, ENS | Backed by high-DTC history (negative all 3 universes) |
| Avoid if heavy insider selling | 687 | 76 | 1 | HRB | Weak historical evidence; caution only |
| Cluster buy positive note | — | 19 | 1 | MCY | Weak positive history; never raises safe buy |
| Avoid if Accounting Watch/Red Flag | 3,718 | 70 | 2 | MAT, UHS | Too broad; duplicate of existing checks |
| Avoid if Beneish Flag | — | — | 0 | — | Snapshot; 0 buy-zone rows |

Coverage details:

- `Analyst Target` exists for 2,524 of 6,540 rows, 320 of 356 safe-buy rows, and
  all 18 buy-zone rows. Among the 2,524 rows with both an analyst target and a
  52-week high, 944 (37.4%) have target above the 52-week high (14.4% of all
  rows when blank targets count as false). Analysts are often optimistic vs the
  recent high, so the target is a ceiling check, not a precise value.
- `10-Q Inflection`: 3,274 missing, 2,615 Clean, 436 Early Warning, 213 Watch,
  2 Not checked. Only 2,543 rows carry a parseable date: 1,778 fresh (<=365d),
  765 stale (>365d), 723 present with no usable date. Median age of dated rows
  is 89 days, but 75th percentile is 1,733 days and 90th percentile is 3,194
  days. Threshold advice: reject anything older than 365 days or with no date.
- `8-K Red Flags`: 1,642 rows have at least one 5.02; 177 have a high-severity
  item (1.03/3.01/4.01/4.02), 20 have 2.06. Recent 90-day counts: 1,084 for
  5.02, 126 for high severity.
- `Next Earnings` has two past dates in the whole scan (minimum -53 days).
  Treat dates before the scan date as stale; do not count them as upcoming.
- Short interest: `Short % Float` 71.1% filled, `Days to Cover` 79.7% filled.
  `Days to Cover` > 5 in 1,591 rows; among buy-zone rows 9 of 18 have > 5.

## 5. Example audit (current snapshot)

| Ticker | Price | Frozen safe | Fair | Analyst target | Target/fair | Target-cap ceiling* | Key flags | Result under candidate overlay |
|---|---:|---:|---:|---:|---:|---:|---|---|
| BBY | 92.65 | 95.10 | 121.92 | 99.95 | 0.82 | 77.96 | Fair 22% above target; DTC 5.9; short 11.1%; 10-Q stale 604d; latest 8-K 5.02 2026-12-11 | **WAIT / NO SAFE BUY**: price above target-cap ceiling; frozen safe is high vs analyst target |
| HRB | 48.21 | 71.42 | 91.56 | 54.67 | 0.60 | 42.64 | Target < safe; fair 65% above target; heavy insider selling; short 17.0%; DTC 8.1; fresh 10-Q clean | **WAIT / avoid**: price above ceiling; multiple warnings |
| ADBE | 209.30 | 332.65 | 426.47 | 232.39 | 0.54 | 181.27 | Target < safe; fair 46% above target; DTC 4.4; fresh 10-Q clean; 5.02 2026-12-01 | **WAIT**: price above ceiling |
| PRDO | 27.77 | 42.07 | 56.10 | 44.00 | 0.78 | 33.00 | Fair >1.15x target; DTC 6.3; 10-Q stale 3,194d; short 9.4% | **Lower safe to 33.00**; price still below cap (buy zone holds with a lower ceiling) |
| SAIC | 147.86 | 180.41 | 231.29 | 169.90 | 0.73 | 132.52 | Target < safe; fair 36% above target; DTC 5.8; fresh 10-Q clean; 5.02 2026-10-13 | **WAIT**: price above ceiling |
| BRC | 78.22 | 91.73 | 117.61 | 110.00 | 0.94 | 85.79 | Fair only 6% above target; low DTC 1.5 and low short 1.7% (positive); 10-Q stale 2,157d; two recent 5.02 | **Lower safe to 85.79**; price below cap; low short/DTC supports, stale 10-Q is a caution |
| UNH | 350.35 | 365.81 | 468.98 | 464.69 | 0.99 | 362.47 | Fair ~= target; low DTC 1.6; earnings in 18 days | **Small lower ceiling 362.47**; price below it; earnings-proximity caution only (18d) |
| EVR | 279.25 | 295.54 | 347.70 | 347.70 | 1.00 | 295.54 | Fair = target; low short 2.6%; fresh 10-Q clean | **No change**; frozen safe is already 15% below target |
| MLI | 52.67 | 53.94 | 69.16 | 78.00 | 1.13 | 60.83 | Fresh 10-Q Early Warning (OpM -577bps); short 2.6%; DTC 3.1; earnings in 36d | **WAIT**: fresh 10-Q Early Warning |
| UHS | 198.05 | 207.01 | 265.39 | 196.18 | 0.74 | 153.02 | Target < safe; fair 35% above target; fresh 10-Q Watch; Accounting Watch | **WAIT**: target ceiling + fresh 10-Q Watch |
| EZPW | 22.72 | 34.44 | 42.00 | 42.00 | 1.00 | 34.44 | Fair = target; short 29%; DTC 13.6; 10-Q stale 3,194d | Frozen safe unchanged; high short/DTC is a strong caution; price already 38.8% off high |
| LOPE | 112.23 | 150.87 | 193.43 | 184.33 | 0.95 | 143.77 | Fair 5% above target; short 10.7%; DTC 5.3; 10-Q stale 5,020d | Safe lower to 143.77; price well below cap; positioning caution |
| MCY | 73.24 | 78.06 | 91.84 | 82.00 | 0.89 | 69.70 | Fair 12% above target; DTC 5.0; insider Cluster Buy (3); fresh 10-Q clean | **WAIT** under broad target cap (price 73.24 > 69.70); positive insider note does not remove price risk |
| FCFS | 178.61 | 209.67 | 246.67 | 246.67 | 1.00 | 209.67 | Fair = target; DTC 6.1; fresh 10-Q clean | No target cut; DTC warning |
| ACN | 225.76 | 235.93 | 302.47 | 244.76 | 0.81 | 190.92 | Fair 24% above target; DTC 4.1; fresh 10-Q clean; 5.02 2026-12-07 | **WAIT**: price above target ceiling |

\*Target-cap ceiling = analyst target x (frozen safe / fair value). This keeps
the frozen margin of safety and caps fair value at the analyst target. It is
an illustrative candidate, not a tested rule. EVR, FCFS, EZPW, HAL and MLI have
fair value at or below the target or already have enough margin, so their safe
buy is not cut by this cap.

## 6. Proposed overlay for other workers to compare and test

Do not use these as exact safe-buy prices yet. Test them as a separate,
non-scoring overlay. They never change frozen status, score, rank or alerts.

**Layer A: event/filing warnings (snapshot-only; test when point-in-time data
exists):**

1. Fresh 10-Q Watch or Early Warning (date <= 365 days): `WAIT / NO NEW BUY`.
   Current buy-zone hits: UHS, MLI. Never use stale 10-Q strings (7 of 18
   buy-zone rows are stale).
2. High-severity 8-K (1.03, 3.01, 4.01, 4.02) in 90 days: `WAIT / NO NEW BUY`.
   No current buy-zone hit; rare.
3. Earnings within 7 days: `WAIT` (not tested; no current buy-zone hit).
4. Analyst-target ceiling: when fair value > 1.15 x analyst target, show a
   lower candidate safe buy = target x (frozen safe / fair). If price is above
   that, label `WAIT`. Current hits: BBY, HRB, ADBE, PRDO, ACN, SAIC, UHS;
   six become WAIT, PRDO gets a lower ceiling. This directly lowers BBY from
   $95.10 to $77.96 and makes it WAIT.
5. Multiple recent 5.02 events (>=2 in 90 days) or heavy insider selling:
   caution note or small confidence penalty only; do not hard-block.

**Layer B: positioning confidence (backed by historical panels; use small
weights, never raise the safe-buy price):**

- Negative confidence: high days-to-cover (top fifth / >5), recent short
  interest spike >=20%, dilution top quintile. High DTC is the strongest
  historical negative (large t -2.96).
- Positive confidence (never opens a name or raises price): short interest
  drop >=20%, low days-to-cover, big cluster insider buy 6m, buyback proxy.
- Keep these out of the exact price formula until they beat the frozen/refined
  rule in a proper forward test. They can explain warnings (e.g. BBY, HRB,
  EZPW, LOPE have high short/DTC) and support caution, not replace valuation.

**Data needed before a real rule:**

- Point-in-time analyst target and analyst count/dispersion (free saved history
  has none; prior report notes FMP free returned 402).
- Dated historical 10-Q revenue/operating-margin changes and 8-K items, with
  filing dates, to backtest filing warnings.
- Dated news headlines with a stable source and a pre-defined event category
  or sentiment label; current cache is only 9 tickers and 10 recent items each.
- Point-in-time panel fundamentals; current panel can leak restatements.
- 13F/investor positioning is missing from the whole-market scan (all rows say
  "Not checked"); the sibling investor worker covers the saved 13F overlap
  files separately.

## 7. Caveats

- Historical tests use annual July-to-July panel returns, not actual buy-zone
  entries. They test whether a signal predicts next-year returns; they do not
  prove a safe-buy price formula.
- Panel forwards and membership are survivorship-biased; panel fundamentals are
  not point-in-time. Short-interest data starts in 2018 and covers 53-65% of
  panel rows. No signal survived a strict multiple-testing correction in all
  universes; treat all as research candidates.
- Snapshot-only rules have no forward outcomes and cannot be called proven.
  The whole-market snapshot is one date (2026-12-28) and includes stale or
  missing fields.
- No production code, frozen rule, weights, ranks, alerts, or `decisions.md`
  were changed. No commits were made.
