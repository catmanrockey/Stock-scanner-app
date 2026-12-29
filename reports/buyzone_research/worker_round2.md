# Worker report: second safe-buy method search

Date: 2026-12-29. Research only. No production code, frozen score, weights,
ranks, buy-zone rules, alerts, `reports/decisions.md` or existing reports were
changed.

Files written:
- `scratch/worker_round2/search.py` — full reproducible search script.
- `scratch/worker_round2/results.csv` — 27 candidates x 3 universes, all metrics
  and failure reasons from the shared harness.
- `scratch/worker_round2/summary.csv` — one row per candidate.
- `scratch/worker_round2/snapshot_candidates.csv` and
  `scratch/worker_round2/snapshot_examples.csv` — current snapshot checks.
- `scratch/worker_round2/run.log` — run output.

## 1. Bottom line

I tested **25 new safe-buy candidates** and **2 wave-one benchmarks** on three
saved annual panels (large, mid, small) using
`tools/safe_buy_eval.py:evaluate_mask` (the shared harness; `--check` passes).
All candidates can return **NO SAFE BUY** when their gates fail.

- **No candidate passes the strict protocol in all three universes.**
- **One candidate passes strictly in one universe only:**
  `book_quality_off15_trend` in small caps: 96 selected rows, about 6.9 names
  per active year, 14 of 15 years active, mean excess **+14.99 pp**, t = **3.47**,
  shuffle p = **0.008**, Bonferroni p = **0.007**, worst-year excess **-9.42 pp**.
  But it is **negative in mid caps (-12.42 pp)** and only +2.40 pp in large caps,
  with very thin samples and one-year early/late drawdowns of -52.9% and -77.6%
  in those other universes. With 81 candidate-universe tests, this is a
  **fragile exploratory result, not a proven rule**.
- **The strongest new candidate by average excess** is
  `quality_trend_off20` (F-Score >= 6, ROIC >= 8%, price <= 80% of 52W high,
  price > 200-DMA): large **+11.26**, mid **+12.27**, small **+2.52 pp**;
  average **+8.68 pp**. But it selects only **3.2 names per active year**
  (minimum 1), is exploratory-positive in none of the three universes under the
  strict harness checks, and has a worst year of -62.9 pp in mid caps. It is a
  useful **research guard**, not a reliable standalone method.
- **Several new rules confirm the near-high filter is the main useful idea:**
  requiring price at least 15-20% below the 52-week high removes the near-high
  problem (0% of selected rows were within 15% of the high for every candidate
  in this run). Examples with broad samples such as `ey8_off15_mom_pos` give
  +4.09 / +3.62 / +6.35 pp (large/mid/small; 11.1 names/year, small-cap
  exploratory pass). `ey10_off20_stable` averages +6.38 pp but is negative in
  large caps (-4.11). `short_drop_value_off15` averages +7.19 pp but has only
  2.4 names/year and is negative in small caps.
- **Adding many gates makes the sample too thin or inconsistent.** FCF, Graham,
  low-volatility, double-value, deep-pullback, low-DTC, and most insider rules
  did not beat the universe consistently.
- **Current examples:** the best price/trend benchmark `high85_trend200_mom`
  triggers only **HRB** (cap $49.87 vs price $48.21) and **SAIC** (cap $150.08 vs
  price $147.86); **BBY is NO SAFE BUY** (85% high cap $91.41 vs price $92.65,
  and only 13.8% below its high). `quality_trend_off20` says NO SAFE BUY for all
  eight examples. This supports the user's concern that the frozen safe buy can
  sit too close to the high and that "no safe buy" must be a normal result.

## 2. Test design and limits

- **Data:** `data/panel.csv` (large, 2010-2025), `data/panel_mid.csv`
  (mid, 2012-2025), `data/panel_sp600.csv` (small, 2011-2025); price features
  from `scratch/worker_validation/panel_price_features.csv.gz`; 3-month insider
  activity from `data/insider_monthly.csv.gz`; latest short-interest report
  settled at least 12 days before the decision date from
  `data/short_interest.csv.gz`. The current snapshot is
  `data/whole_market_scan.csv.gz` (one date, no forward return).
- **Metrics:** 1-year winsorised forward excess vs the same-year universe;
  mean/median return, hit rate, active years, average names per active year,
  signal rate, worst-year excess, first-half/second-half excess, max drawdown,
  3/6-month horizon excess, shuffle p (120 shuffles), and Bonferroni-adjusted p
  with `n_tested = 27`. Strict criteria are those in `tools/safe_buy_eval.py`.
- **Lookahead guard:** price features use closes at or before the panel date;
  insider activity uses only whole months before the decision month; short
  interest uses a 12-day publication lag; cross-sectional ranks are computed
  within the decision date. Missing inputs fail closed.
- **Limits:** the panels are annual July observations, not monthly decisions;
  fundamentals may include restatements (not strict point-in-time); there is no
  historical Fair Value, Safe Buy, analyst target, quality score, or status
  path; delisted coverage is incomplete; returns are before costs/taxes; the
  current snapshot cannot prove anything without forward returns.
- **Snapshot proxies:** the whole-market scan does not contain identical fields
  to the annual panels. Earnings yield was built as `100/P/E`, book/market as
  `1/P/B`, FCF/EV % and ROIC spread are proxies for panel FCF/assets and ROIC,
  and ROE % is a proxy for ROA. RSI14, 3-month return, accrual history, share
  change, short-interest change and insider history are not in the snapshot, so
  rules needing them fail closed there. Proxy results are descriptive only.

## 3. Candidate catalog and results

Excess is average yearly excess in percentage points for large / mid / small.
"Avg names" is average names per active year; "Signal %" is share of eligible
rows selected; all candidates had 0% of selected rows within 15% of the 52-week
high. Strict/exploratory counts are from the harness.

| Candidate | Safe-buy formula / gate (fail = NO SAFE BUY) | Excess L / M / S (pp) | Avg names | Signal % | Strict / exploratory |
|---|---|---:|---:|---:|---:|
| `quality_trend_off20` (new) | min(0.80*high, quality-value proxy); F-Score>=6, ROIC>=8%, price>200DMA | 11.26 / 12.27 / 2.52 | 3.2 | 1.02 | 0 / 0 |
| `short_drop_value_off15` (new) | P*EY/8; short interest fell >=20%, EY>=8%, ROA>0, price<=85% high | 9.95 / 12.41 / -0.79 | 2.4 | 0.46 | 0 / 0 |
| `ey10_off20_stable` (new) | P*EY/10; EY>=10%, ROA>0, price<=80% high, 3m return>0 | -4.11 / 10.69 / 12.56 | 9.0 | 2.60 | 0 / 1 |
| `ey8_off15_trend200` (new) | P*EY/8; EY>=8%, ROA>0, price<=85% high, price>200DMA | 1.99 / -1.59 / 16.14 | 5.2 | 1.90 | 0 / 1 |
| `ey8_off15_mom_pos` (new) | P*EY/8; EY>=8%, ROA>0, price<=85% high, 12-1 momentum>0 | 4.09 / 3.62 / 6.35 | 11.1 | 3.95 | 0 / 1 |
| `insider_net_buy_value_off15` (new) | P*EY/8; insider net buying in 3m, EY>=8%, ROA>0, price<=85% high | 8.76 / 2.08 / 2.38 | 8.5 | 2.85 | 0 / 1 |
| `book_fcf_off15_trend` (new) | P*BM/0.40; BM>=0.40, FCF/assets>=4%, price<=85% high, price>200DMA | -3.32 / 3.08 / 8.85 | 4.1 | 1.34 | 0 / 0 |
| `buyback_ey_off15` (new) | P*EY/8; shares flat/down, EY>=8%, ROA>0, price<=85% high | 0.82 / 3.97 / 1.97 | 31.3 | 11.41 | 0 / 1 |
| `insider_cluster_value_off15` (new) | P*EY/8; >=2 insiders bought in 3m, EY>=8%, ROA>0, price<=85% high | 7.17 / -1.37 / -0.42 | 4.6 | 1.60 | 0 / 0 |
| `book_quality_off15_trend` (new) | P*BM/0.40; BM>=0.40, ROIC>=8%, price<=85% high, price>200DMA | 2.40 / -12.42 / 14.99 | 5.0 | 1.74 | 1 / 1 |
| `ey8_off15_rsi40` (new) | P*EY/8; EY>=8%, ROA>0, price<=85% high, RSI14>=40 | -0.19 / 2.99 / 2.16 | 29.5 | 11.49 | 0 / 1 |
| `no_heavy_sell_ey_off15` (new) | P*EY/8; insider activity exists, no heavy 3m selling, EY>=8%, ROA>0, price<=85% high | 4.08 / -0.65 / 0.71 | 15.8 | 5.92 | 0 / 1 |
| `altman_value_off15` (new) | P*EY/8; Altman Z>=2.0, EY>=8%, price<=85% high | -0.33 / 1.25 / 2.46 | 22.8 | 8.64 | 0 / 0 |
| `value_low_dtc` (new) | P*EY/8; EY>=8%, ROA>0, price<=85% high, days-to-cover<=5 | -0.79 / 0.20 / 3.24 | 31.8 | 6.36 | 0 / 0 |
| `ey_top_quintile_off15` (new) | P*EY/Q80_EY; EY top fifth that date, ROA>0, price<=85% high | 1.27 / 1.00 / 0.17 | 23.1 | 8.58 | 0 / 0 |
| `low_accrual_ey_off15` (new) | P*EY/8; accruals<=2%, EY>=8%, ROA>0, price<=85% high | 1.01 / 0.91 / -0.54 | 35.7 | 13.53 | 0 / 0 |
| `roic_ey_off15` (new) | P*EY/6; ROIC>=12%, EY>=6%, price<=85% high | 0.65 / -0.18 / 0.53 | 39.6 | 15.08 | 0 / 0 |
| `fcf_quality_off15` (new) | P*FCF_assets/5%; FCF/assets>=5%, EY>0, accruals<=2%, price<=85% high | -0.26 / -1.41 / -0.40 | 38.8 | 14.25 | 0 / 0 |
| `ey8_off15_fscore6` (new) | P*EY/8; EY>=8%, F-Score>=6, ROA>0, price<=85% high | 1.21 / -2.83 / -1.61 | 26.4 | 9.56 | 0 / 0 |
| `staged_recovery_85_75` (new) | first tranche at 85% high, add at 75%; only after 3m gain and RSI14>=45 | -3.05 / -6.84 / 5.70 | 8.7 | 3.33 | 0 / 1 |
| `graham_quality_off15` (new) | P*EY/8; EY>=8%, BM>=0.40, F-Score>=6, price<=85% high | 0.34 / -3.15 / -2.31 | 19.1 | 7.10 | 0 / 0 |
| `vol_scaled_cap_trend` (new) | high*(1 - (10% + 0.5*1Y vol)); price>200DMA | 5.98 / -22.30 / 10.78 | 2.0 | 0.28 | 0 / 0 |
| `double_value_quality_off15` (new) | P*EY/Q80_EY; EY top fifth, F-Score>=7, price<=85% high | -1.98 / -5.06 / -1.30 | 9.2 | 3.12 | 0 / 0 |
| `low_vol_ey_off15` (new) | P*EY/8; volatility bottom fifth, EY>=8%, ROA>0, price<=85% high | -9.55 / -2.03 / -2.52 | 3.7 | 1.07 | 0 / 0 |
| `deep_pullback_trend_value` (new) | P*EY/8; >=30% off high, price>200DMA, EY>0, ROA>0 | -16.82 / -14.68 / 10.65 | 1.7 | 0.31 | 0 / 0 |
| `BENCH_high85_trend200_mom` | min(frozen safe, 85% of high); price>200DMA, 12-1 momentum>0 | 7.33 / 18.33 / 8.61 | 7.7 | 3.03 | 0 / 2 |
| `BENCH_ey10_below_high15` | P*EY/10; EY>=10%, ROA>0, price<=85% high | 3.46 / 2.23 / 1.02 | 30.6 | 11.54 | 0 / 1 |

Exact failure details for the top rows:

- `quality_trend_off20`: large n=42, t=1.43, shuffle p=0.041, half1 +9.42, half2 +12.31, worst year -12.99, but only 3.8 names/year and fails Bonferroni/thin gate; mid n=26, t=0.77, p=0.058, worst year -62.88; small n=48, t=0.41, p=0.33, half2 -0.03, worst year -55.11.
- `short_drop_value_off15`: large n=12 across 6 years, t=0.95; mid n=18 across 7 years, t=3.10, shuffle p=0.091, but fails sample-size and worst-year gate; small n=18 across 7 years, mean excess -0.79.
- `ey10_off20_stable`: large n=114, mean -4.11, half1 -13.85; mid n=72, +10.69, worst year -21.65; small n=113, +12.56, shuffle p=0.058, worst year -38.75.
- `ey8_off15_trend200`: small n=98, +16.14, t=2.81, shuffle p=0.008, worst year -22.30; large/mid near zero or negative; fails strict due thin sample/Bonferroni/worst-year.
- `ey8_off15_mom_pos`: large n=205 +4.09, mid n=93 +3.62, small n=176 +6.35, p=0.033 small, worst year -48.11 mid, -25.45 large; broadest consistent positive new rule, but not strict.
- `book_quality_off15_trend`: the single strict pass; large n=59, t=0.34, worst -58.39; mid n=38, -12.42, worst -62.88; small n=96, t=3.47, worst -9.42, max drawdown -5.27, 14/15 active years, average 6.9 names. One pass in 81 tests is not enough.

## 4. Current examples (snapshot only)

| Ticker | Price | Frozen safe | 52W high | 200-DMA | Off high | Price vs 200DMA | P/E | EY proxy | F-Score | DTC |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| BBY | 92.65 | 95.10 | 107.54 | 80.01 | 13.8% | +15.8% | 13.2 | 7.58% | 7 | 5.9 |
| HRB | 48.21 | 71.42 | 58.67 | 41.25 | 17.8% | +16.9% | 8.8 | 11.36% | 7 | 8.1 |
| PRDO | 27.77 | 42.07 | 38.50 | 32.22 | 27.9% | -13.8% | 9.6 | 10.42% | 7 | 6.3 |
| SAIC | 147.86 | 180.41 | 176.57 | 120.95 | 16.3% | +22.2% | 16.2 | 6.17% | 6 | 5.8 |
| UNH | 350.35 | 365.81 | 461.62 | 371.57 | 24.1% | -5.7% | 20.0 | 5.00% | 7 | 1.6 |
| EVR | 279.25 | 295.54 | 388.71 | 305.08 | 28.2% | -8.5% | 15.3 | 6.54% | 5 | 2.3 |
| BRC | 78.22 | 91.73 | 99.29 | 84.46 | 21.2% | -7.4% | 17.2 | 5.81% | 9 | 1.5 |
| MLI | 52.67 | 53.94 | 71.12 | 60.32 | 25.9% | -12.7% | 13.5 | 7.41% | 5 | 3.1 |

Candidate outcomes for these examples:

- **`BENCH_high85_trend200_mom`:** HRB passes (min(frozen 71.42, 85% high
  49.87) = **$49.87**, price $48.21); SAIC passes (min(180.41, 150.08) =
  **$150.08**, price $147.86). BBY is **NO SAFE BUY** (85% high $91.41 is below
  its $92.65 price). PRDO, BRC, UNH, EVR and MLI are **NO SAFE BUY** because
  price is below the 200-DMA. This is the cleanest illustration of the user's
  BBY complaint.
- **`ey8_off15_trend200`:** only HRB passes (EY 11.36%, off high 17.8%, above
  200-DMA; safe-buy cap = min(P*EY/8 = $68.46, 85% high = $49.87) = **$49.87**).
  BBY fails EY (7.58% < 8%); PRDO fails trend despite EY 10.42%; SAIC, UNH,
  EVR, BRC and MLI have EY below 8%.
- **`ey10_off20_stable`:** no example passes. HRB is only 17.8% off high
  (<20%); PRDO has EY 10.42% and is 27.9% off high but the saved wide-price
  file shows a 3-month return of about -16%; other names have EY below 10%.
- **`quality_trend_off20`:** no example passes. BBY/HRB/SAIC fail the 20%
  off-high condition; PRDO/UNH/BRC fail the price-above-200-DMA condition;
  EVR/MLI fail F-Score/ROIC. The result is **NO SAFE BUY for all eight**.
- **`book_quality_off15_trend`:** no example passes (P/B gives book/market below
  0.40 for all except HRB, which lacks P/B). Snapshot proxy check found 1 of the
  356 safe-buy rows passing and 0 in the frozen buy zone; treat as unproven.
- **`short_drop_value_off15`, `insider_net_buy_value_off15`,
  `no_heavy_sell_ey_off15`:** cannot be confirmed on the snapshot because
  short-interest change and dated insider-buy history are not stored there.
  Snapshot Insider Signal shows no cluster and HRB shows heavy selling, so they
  fail closed.
- **`staged_recovery_85_75`** (approximate snapshot check using the saved wide
  price file, which ends 2026-12-14 and differs slightly from the scan):
  HRB (3m return +4.7%, RSI14 ~48) and SAIC (+16.6%, RSI14 ~52) pass the
  recovery filter; first tranche is 85% of high ($49.87 and $150.08) and add
  level is 75% of high ($44.00 and $132.43). Other examples fail the
  off-high/trend/RSI conditions.

## 5. Reading for the next comparison wave

- The only consistent theme across rounds is **do not buy near the 52-week
  high**. A 15-20% discount plus a trend/quality confirmation cuts near-high
  buys and makes NO SAFE BUY a normal output.
- The new rules that look least bad on broad samples are
  `ey8_off15_mom_pos` and `ey8_off15_trend200` (+ quality/price composite
  variants), but **none is statistically strong enough to replace the frozen
  rule**. Thin candidates like `quality_trend_off20` and
  `short_drop_value_off15` need larger samples and point-in-time data.
- `book_quality_off15_trend` must be treated as a single lucky-looking
  small-cap result until tested on independent data; do not promote it on the
  strength of one strict pass.
- Snapshot-only proxies (especially `ROA`/`ROIC` mapping and missing RSI,
  3-month return, accrual, short and insider histories) explain why several
  candidates show zero snapshot passes. Do not compare snapshot pass counts
  directly with panel results.
- To validate a fair-value/safe-buy dollar rule properly, missing inputs are
  still: point-in-time historical fundamentals, historical fair value/safe-buy
  and analyst targets, historical 52-week highs, and longer dated event/news
  history. The saved price history can validate price caps and trend filters
  only as an overlay.
- Recommendation: keep the frozen rule unchanged; if the app displays a
  stricter research safe buy, label it clearly and allow NO SAFE BUY / WAIT.
  Do not use this run alone to change scores, ranks, alerts or the frozen buy
  zone.
