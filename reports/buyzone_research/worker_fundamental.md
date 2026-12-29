# Worker report: fundamental-valuation safe-buy methods

Date: 2026-12-29. Research only. No production code, frozen score, weights,
ranks, buy-zone rules, alerts, `reports/decisions.md` or existing reports were
changed.

Script and data outputs:
- `scratch/worker_fundamental/eval_fundamental.py`
- `scratch/worker_fundamental/results.csv` (18 candidates x 3 panels)
- `scratch/worker_fundamental/sensitivity.csv` (threshold checks)
- `scratch/worker_fundamental/current_examples.csv` (8 examples x 18 candidates)
- `scratch/worker_fundamental/current_scan_counts.csv`
- `scratch/worker_fundamental/run_output.txt`, `summary.json`

## 1. Bottom line

**No fundamental formula tested here is proven to beat the universe.** Every
candidate has a yearly-spread t-stat below 2, most below 1, and several fail
when the sample is split in half. The panel is annual, not point-in-time
fundamentals, and it has no historical `Fair Value`, `Safe Buy / Stop`, or
price level to test a dollar limit order directly. A historical row can only
test whether the valuation condition was met; the dollar safe buy is rebuilt
as `price x (signal / required signal)`.

The clearest useful result is a **selectivity and near-high filter**, not a
more complex intrinsic-value model:

- Pure earnings-yield and book-yield rules still pick many names near their
  52-week high (50-66% of selected rows were within 15% of the 52-week high).
- Adding **"price at least 15-20% below the 52-week high"** to an earnings
  yield rule removes that near-high problem and gives the largest positive
  spreads in this study. It also naturally returns **NO SAFE BUY** when the
  price is too high or earnings yield is too low.
- The best combined candidate is `ey10_below_15` (10% earnings yield and
  price at least 15% below the 52-week high): large +13.82 points, mid +13.14
  points, small +9.32 points pooled edge; both halves positive in large and
  mid, nearly flat in small second half; 0% of selected rows are near the high.
  Its t-stats are only 1.14 / 0.71 / 0.38, so this is a **candidate to test**,
  not a validated replacement rule.
- Best Buy is **NO SAFE BUY** under this candidate (EY 7.6% < 10% and only
  13.8% below its 52-week high). HRB and PRDO are the only names among the
  eight examples that pass it; HRB becomes NO SAFE BUY under the stricter
  20%-below-high version.

## 2. Data and test design

Panels read:
- `data/panel.csv`: 6,824 rows, 664 S&P 500 tickers, 2010-2025.
- `data/panel_mid.csv`: 2,700 rows, 472 mid-cap tickers, 2012-2025.
- `data/panel_sp600.csv`: 3,265 rows, 414 small-cap tickers, 2011-2025.

Each row is a July 1 snapshot with the next 12-month return in `fwd`. All
candidates use only fields already in that row. Normalized candidates use a
shifted prior-3-year median (current year excluded).

For every candidate and every panel the script reports:
- pass count and average names per year, years with at least 8 names;
- pass mean and median forward return versus the universe mean and median;
- pooled edge, percentage of pass rows with positive return;
- average yearly spread (equal-weight per year, pass mean minus universe mean);
- worst yearly spread and its year;
- first-half (<=2017) and second-half (>=2018) average yearly spread;
- t-stat of the yearly spread (one-sided normal p is in `results.csv`);
- share of selected rows within 15% of the 52-week high (`prox > 0.85`).

Panel limits that matter:
- Fundamentals are **not strict point-in-time**; later restatements can leak.
- `fwd` is price return with dividends only if the saved files include them;
  it is the same return field used by the existing panel research.
- The panel lacks historical price, fair value, safe buy, analyst target,
  quality score, and buy-zone status, so it cannot reproduce the app's frozen
  safe-buy dollar directly.
- Coefficients and thresholds were chosen after looking at these panels, so
  the results are in-sample. Multiple testing makes the low t-stats weaker.
- No candidate was tested on 2026 or on live forward data.

## 3. Candidate catalog and verdicts

All dollar safe-buy formulas below use the current scan price as `P`; `EY` is
earnings yield in percent (`100 / P/E`), `BM` is book/market (`1 / P/B`), and
`ROIC` is the panel's ROIC ratio. If the gate fails, the candidate says
**NO SAFE BUY**.

| Candidate | Safe-buy formula / gate | Large / Mid / Small edge | Verdict |
|---|---|---:|---|
| `ey_floor_8` | `P * EY / 8`; EY >= 8%, ROA > 0 | +3.05 / +1.93 / +0.94 | Weak positive, still 53-63% near highs |
| `ey_floor_10` | `P * EY / 10`; EY >= 10%, ROA > 0 | +4.61 / +4.82 / +0.87 | Best simple large/mid floor; still 50-59% near highs |
| `ey_floor_12_quality` | `P * EY / 12`; EY >= 12%, F-Score >= 6, accruals <= 0.03 | +4.48 / +0.55 / +0.84 | Too unstable across halves; selective only |
| `book_yield_050` | `P * BM / 0.50`; BM >= 0.50, ROIC >= 8%, ROA > 0 | +3.19 / +3.49 / +0.77 | Modest large/mid, weak small; mixed halves |
| `fcf_asset_6` | `P * FCF/assets / 0.06`; FCF/assets >= 6%, EY > 0, accruals <= 0.02 | -0.27 / -1.13 / -1.47 | Fails; many near-high names |
| `shareholder_yield_4` | `P * SY / 4`; SY >= 4%, F-Score >= 5, EY > 0 | +1.32 / +0.53 / +0.77 | Fails; low edge and mixed halves |
| `graham_mos20` | `0.80 * P * sqrt(0.225 * EY% * BM)`; Graham/price >= 1.25, F-Score >= 6, accruals <= 0.03 | +2.61 / +2.08 / +0.36 | Not reliable; large first half negative |
| `roic_adjusted_ey` | `P * EY / req`; `req = 9 - 4 * clip((ROIC - 0.08)/0.17)`; F-Score >= 5 | +2.40 / +0.80 / +0.55 | Fails current best-buy test; BBY still passes |
| `risk_adjusted_value` | `P * min(EY/8, BM/0.50)`; EY >= 8%, BM >= 0.50, Altman >= 1.8, Ohlson <= 0, accruals <= 0.03, F-Score >= 6 | +1.27 / +2.06 / +3.39 | Very selective; only small caps positive in second half |
| `normalized_ey_3y` | prior-3-year median EY / 8; EY >= 8%, ROA > 0, F-Score >= 5 | +0.75 / -3.07 / -4.12 | Fails |
| `normalized_fcf_3y` | prior-3-year median FCF/assets / 6%; CFO/assets >= 6%, accruals <= 0.02, F-Score >= 5 | +0.04 / -2.74 / -1.70 | Fails |
| `garp_peg_08` | `P * 0.80 / PEG`; PEG <= 0.80, F-Score >= 6, ROIC >= 10%, EY > 0 | +0.03 / -0.04 / -2.20 | Fails; PEG coverage is thin |
| `ey8_below_high20` | `P * EY / 8`; EY >= 8%, ROA > 0, price <= 80% of 52W high | +12.68 / +13.17 / +13.19 | Strongest pooled result; mid second half negative; t < 0.8 |
| `ey10_below_high15` | `P * EY / 10`; EY >= 10%, ROA > 0, price <= 85% of 52W high | +13.82 / +13.14 / +9.32 | Best combined candidate; positive halves large/mid; small second half flat |
| `ey10_below_high20` | `P * EY / 10`; EY >= 10%, ROA > 0, price <= 80% of 52W high | +15.70 / +16.75 / +13.65 | Highest pooled edge; mid second half negative, one -39 pt year |
| `graham_below_high15` | `0.80 * Graham`; Graham/price >= 1.25, F-Score >= 6, accruals <= 0.03, ROIC >= 10%, price <= 85% of high | +12.68 / +6.74 / +4.34 | Too few names (14/yr large) and unstable halves |
| `quality_defensive_ey8` | `P * EY / 8`; EY >= 8%, BM >= 0.40, 3Y vol <= 25%, ROIC >= 10%, F-Score >= 6, accruals <= 0.03 | -5.60 / -7.86 / -13.73 | Fails badly; volatility filter selects worse names |
| `ey8_cap20_below_high15` | `P * EY / 8`; EY 8-20%, ROA > 0, ROIC >= 8%, F-Score >= 6, price <= 85% of high | +6.94 / +3.86 / +5.49 | Fails half stability; capping EY removes tail but does not fix it |

Full columns for all candidates and panels are in `results.csv`.

## 4. Best candidate details

### `ey10_below_high15` (recommended research candidate)

Rule:
- buy only if `EY >= 10%` (P/E <= 10), `ROA > 0`, and `Price <= 0.85 * 52W High`;
- safe-buy price = `Price * EY / 10`;
- otherwise **NO SAFE BUY** (no forced name).

| Panel | Names/yr | Years >= 8 names | Pass mean | Univ. mean | Pooled edge | Hit rate >0 | Worst year | H1 edge | H2 edge | t |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Large | 34.88 | 14 of 16 | 29.03% | 15.21% | +13.82 | 75.09% | -11.57 (2019) | +4.29 | +2.48 | 1.14 |
| Mid | 23.57 | 12 of 14 | 28.32% | 15.18% | +13.14 | 72.12% | -18.30 (2014) | +3.41 | +1.13 | 0.71 |
| Small | 31.07 | 14 of 15 | 29.16% | 19.83% | +9.32 | 72.53% | -9.40 (2015) | +2.20 | -0.26 | 0.38 |

Selected-row median forward return: large 23.40% (universe 12.22%), mid 20.84%
(universe 10.68%), small 20.76% (universe 12.07%). Selected rows within 15% of
the 52-week high: **0%** by construction.

Threshold sensitivity:
- Raising the earnings floor from 7% to 12% improves the large-cap pooled
  edge from +1.93 to +6.57 (without the high guard).
- Tightening the high guard from no guard to <= 75% of high raises the EY8
  pooled edge: large +3.05 -> +16.51, small +0.94 -> +18.70, but mid stays
  unstable (+16.44 pooled, second half -4.28).
- EY10 with a 15%-below-high guard is the best balance of sample size and
  half stability; EY10 with a 20%-below-high guard has a higher pooled edge
  but one -39.17 point year in mid caps. Do not use that one without more
  testing.

### `ey_floor_10` (simple benchmark)

Rule: `EY >= 10%`, `ROA > 0`; safe-buy = `Price * EY / 10`. It has positive
large and mid edges and 85 / 52 names per year, but 59% / 54% of selected
names were within 15% of the 52-week high. It is useful as a valuation floor,
not as a complete "good price" rule.

### `ey_floor_12_quality` / `risk_adjusted_value` (selective no-buy gates)

These are useful when the goal is to return **NO SAFE BUY most of the time**:
`ey_floor_12_quality` selects only 1.9% of the current 6,540-name scan
(124 names); `risk_adjusted_value` selects 1.2% (80 names). Their historical
returns are not consistent enough to promote them as a rule, but their
survival/quality gates are reasonable **veto** conditions.

## 5. Current examples (whole-market scan, 2026-12-28)

Current fields are proxies, not the panel fundamentals:
- `EY` = `100 / P/E`; `BM` = `1 / P/B`.
- Panel `roic` is approximated by scan `ROE % / 100` (comment in report; this
  is why `roic_adjusted_ey` is approximate and rejected on BBY).
- Panel `fcf_a` is approximated by scan `FCF/EV % / 100`; `accruals` by
  `Accruals % / 100`.
- `prox` = `Price / 52W High`.
- Normalized 3-year candidates cannot be rebuilt from the one current
  snapshot; they return "NO SAFE BUY - needs 3 years of saved inputs".

| Ticker | Price | Frozen safe | Below 52W high | EY | `ey8_below_high20` | `ey10_below_high15` | `ey10_below_high20` |
|---|---:|---:|---:|---:|---:|---:|---:|
| BBY | 92.65 | 95.10 | 13.8% | 7.6% | NO (87.74) | NO (70.19) | NO (70.19) |
| HRB | 48.21 | 71.42 | 17.8% | 11.4% | NO (68.48) | **BUY (54.78)** | NO (54.78) |
| PRDO | 27.77 | 42.07 | 27.9% | 10.4% | **BUY (36.16)** | **BUY (28.93)** | **BUY (28.93)** |
| SAIC | 147.86 | 180.41 | 16.3% | 6.2% | NO (114.09) | NO (91.27) | NO (91.27) |
| BRC | 78.22 | 91.73 | 21.2% | 5.8% | NO (56.85) | NO (45.48) | NO (45.48) |
| UNH | 350.35 | 365.81 | 24.1% | 5.0% | NO (218.97) | NO (175.18) | NO (175.18) |
| EVR | 279.25 | 295.54 | 28.2% | 6.5% | NO (228.15) | NO (182.52) | NO (182.52) |
| MLI | 52.67 | 53.94 | 25.9% | 7.4% | NO (48.77) | NO (39.01) | NO (39.01) |

Numbers in brackets are the candidate safe-buy dollar price when the inputs
exist; a NO means the current price is above that price or a gate failed.
For BBY, the frozen safe buy is 95.10 and the price is 92.65, but the
earnings-yield + high-guard candidates say NO because EY is only 7.6% and the
price is only 13.8% below its 52-week high.

Current scan-wide counts (6,540 names, direct-field candidates only):

| Candidate | Names with BUY | Share of scan |
|---|---:|---:|
| `ey_floor_10` | 700 | 10.70% |
| `ey8_below_high20` | 652 | 9.97% |
| `ey10_below_high15` | 585 | 8.94% |
| `ey10_below_high20` | 460 | 7.03% |
| `ey_floor_12_quality` | 124 | 1.90% |
| `graham_below_high15` | 124 | 1.90% |
| `risk_adjusted_value` | 80 | 1.22% |
| `quality_defensive_ey8` | 46 | 0.70% |

These are **illustrative current outputs**, not returns. The current scan is
one snapshot, and the candidate's "safe buy" dollar is not the frozen
`Safe Buy / Stop` and does not change any frozen label.

## 6. What failed and why

- **FCF and shareholder yield alone fail**: they select too many names, often
  near highs, and have no edge over the universe. `fcf_asset_6` has more
  near-high names (60-73%) than the EY rules.
- **Graham number alone is not enough**: large-cap edge is small and its first
  half is negative; Graham with 30% margin of safety is somewhat better in
  mid caps but not stable in small caps.
- **ROIC-adjusted required yield is misleading in the current snapshot**:
  high accounting ROE lowers the required yield and lets BBY pass. Its
  historical large-cap t-stat is 1.90, but it still selected 66% near-high
  names. Reject.
- **Normalized 3-year earnings/FCF**: small caps have negative edges, likely
  because stale or restated history adds noise. Reject.
- **PEG/GARP**: coverage is thin (PEG missing for roughly half the panel) and
  results are negative in small caps. Reject.
- **Near-high guard is the most valuable addition**: it directly removes the
  user's complaint and improves the average result, but it is a price-timing
  condition. Fundamental data alone did not give a reliable "cheap enough"
  price.

## 7. Caveats and validation needed before adoption

- This is a **research candidate**, not a proven rule. The multiple-testing
  bar and out-of-sample validation are not met (t < 2, no walk-forward test).
- To validate properly, we need **point-in-time historical fundamentals**
  (earnings, book value, shares, FCF), historical price on the exact signal
  date, and historical 52-week highs. The current panels approximate the
  signal and lack the dollar safe-buy / fair-value fields.
- The candidate's "price below 85% of 52-week high" uses `prox`, which is
  computed from the panel's price window; verify the live app's `52W High`
  uses the same definition before porting.
- The current examples use scan ratios that are not identical to the panel
  ratios (ROE vs ROIC; FCF/EV vs FCF/assets). Any implementation must map
  fields explicitly and return **NO SAFE BUY** when inputs are missing.
- Do not change the frozen score, status, ranks, alerts, or `decisions.md`
  from this report. If adopted later, the new method should be a separate
  non-scoring research view first, with a fixed forward test period.

## 8. Top 3 recommendations for the next comparison round

1. **`ey10_below_high15`** — primary candidate. Safe buy = `Price * (EY / 10)`.
   Buy only if EY >= 10%, ROA > 0, and price is at least 15% below the 52-week
   high; otherwise NO SAFE BUY. Best balance: large +13.82, mid +13.14, small
   +9.32 pooled edge; positive halves in large/mid; 0% near-high; 24-35 names
   per year. Not proven (t 0.38-1.14).
2. **`ey_floor_10`** — simple benchmark. Safe buy = `Price * (EY / 10)`, buy
   if EY >= 10% and ROA > 0. Consistent large/mid edge (+4.61 / +4.82), but
   more frequently near highs; use only with the high guard.
3. **`risk_adjusted_value` / `ey_floor_12_quality`** — selective veto-style
   candidates. Both return NO SAFE BUY for almost all current names (80-124 of
   6,540) and reject BBY; their historical returns are too mixed to adopt as
   the main rule, but their quality/accrual/Altman/Ohlson gates are useful as
   additional veto checks once the main candidate is accepted.
