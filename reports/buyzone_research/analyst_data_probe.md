# Real analyst-data feasibility probe

Research only, 2026-12-16. No app, score, rank, bucket, buy-zone test, panel or existing report changed. No key was printed or written.

Script: `scratch/buyzone_analyst_probe.py`

## 1. How the app gets analyst data today

There are two separate paths.

### Scan field: `Analyst Target`

The saved whole-market scan gets `Analyst Target` from **Yahoo Finance** through `yfinance`:

- `android_scanner_app.py`, `_cached_audit_ticker` / `_audit_ticker_compute`: `tk = yf.Ticker(ticker)`, `info = tk.info`, then `analyst_target = info.get("targetMeanPrice")`.
- A sanity guard rejects a target below `0.3x` or above `3.0x` the current price.
- The target is written to the scan row as `Analyst Target` and is used by the scoring engine.

### Fair value: analyst target is one method in the median

`tools/scoring.py`, `fair_value_methods`:

- Financials: P/E model, P/B model, analyst target.
- Nonfinancials: DCF, sector P/E, earnings power, analyst target.
- The engine takes the **median** of the methods that produced a positive value.
- The `Valuation Model` label lists the methods that entered the median.

So Fair Value equals Analyst Target **by construction** when the analyst target is the middle value. This is not a rounding bug. It is the median rule doing what it says.

### Live lookup panel: FMP, Finnhub, Business Quant

`android_scanner_app.py`, `analyst_snapshot`:

- FMP stable endpoints:
  - `analyst-estimates` for forward EPS/revenue estimates and analyst counts.
  - `price-target-consensus` for consensus/median/high/low target.
  - `ratings-historical` for a rating snapshot.
- Finnhub is optional (recommendation trends, insider trades, earnings surprises).
- Business Quant is optional (estimates).
- The result is cached for 24 hours per ticker.
- This live panel is **not** used by the frozen score, rank or buy zone.

## 2. How often Fair Value equals Analyst Target

From `data/whole_market_scan.csv.gz`:

| Scope | Rows | Both Fair Value and Analyst Target | Exact equality (1 cent) | Within 2% |
|---|---:|---:|---:|---:|
| All scan rows | 6,536 | 2,352 (36.0%) | 233 (9.9% of both) | 356 (15.1% of both) |
| `IN BUY ZONE` rows | 24 | 24 (100%) | 3 (12.5%) | — |

The three buy-zone names where Fair Value equals Analyst Target are:

| Ticker | Fair Value | Analyst Target | Valuation Model |
|---|---:|---:|---|
| EZPW | $42.00 | $42.00 | Median of P/E model, P/B model and analyst target |
| FCFS | $246.67 | $246.67 | Median of P/E model, P/B model and analyst target |
| EVR | $353.50 | $353.50 | Median of P/E model, P/B model and analyst target |

All three are financial-sector names with a three-method median. The target is the middle value, so the median picks it exactly.

This matters for a refined buy zone because about **1 in 10** scan rows with both fields has Fair Value exactly equal to the analyst target. A rule that penalises “fair value equals analyst target” will affect many names, not only EZPW. It should be framed as **valuation confidence is low because the median is the analyst target**, not as “the fair value is wrong.”

## 3. FMP live probe

Environment: `FMP_API_KEY` is set. The key was read from the environment only and was never printed or written.

Sample: 10 current `IN BUY ZONE` names:

`EZPW, FCFS, EVR, BBY, HRB, AYI, ADBE, LOPE, MCY, PRDO`

The first three are the names where Fair Value equals Analyst Target. The other seven are other buy-zone names.

### Calls and results

Three FMP stable endpoints were tested per ticker, the same endpoints the app uses:

- `analyst-estimates` (`period=annual`, `limit=8`)
- `price-target-consensus`
- `ratings-historical` (`limit=1`)

| Result | Count |
|---|---:|
| Calls attempted | 30 |
| HTTP 200 | 3 |
| HTTP 402 | 27 |
| Tickers with all three endpoints working | 1 of 10 (ADBE) |
| Tickers blocked on all three endpoints | 9 of 10 |

The HTTP 402 body says:

> Premium Query Parameter: 'Special Endpoint : This value set for 'symbol' is not available under your current subscription...'

This is a **symbol-level restriction**, not a temporary network failure. It also affected large listed names such as BBY, HRB, AYI, LOPE, MCY and PRDO, not only OTC or microcap names.

FMP’s own documentation says the Basic/free plan’s Historical Ratings endpoint is limited to **AAPL, TSLA, AMZN and 84 more supported symbols** (86 symbols). It also says the endpoint is **not** a history of individual brokerage recommendations; it is a structured record of FMP’s own rating values and financial score fields. Source: <https://site.financialmodelingprep.com/insights/platform/how-to-retrieve-historical-rating-scores-using-a-free-api>.

### The one working name: ADBE

| Field | Value |
|---|---:|
| Saved scan Analyst Target (Yahoo) | $232.00 |
| FMP target consensus | $240.39 |
| FMP target median | $235.00 |
| FMP target high | $300.00 |
| FMP target low | $175.00 |
| Saved-vs-FMP difference | +3.6% |
| FMP rating | A- |
| FMP overall score | 4 |
| Rating date | 2026-12-16 |

Forward annual estimates returned:

| Fiscal year | EPS average | EPS analysts | Revenue average | Revenue analysts |
|---|---:|---:|---:|---:|
| 2027 | $27.97 | 17 | $28.18bn | 26 |
| 2028 | $30.48 | 28 | $29.24bn | 34 |
| 2029 | $32.75 | 5 | $29.78bn | 10 |
| 2030 | $32.85 | 1 | $31.46bn | 6 |

Data-quality observations:

- **Target level differs by source.** Yahoo’s saved mean target is $232.00; FMP’s consensus is $240.39, 3.6% higher. FMP’s median is $235.00. A refined formula should name the source and prefer median/consensus consistently, not mix them.
- **Target range is wide.** The FMP range is $175–$300 around a $240.39 consensus. High is about 25% above consensus and low is about 27% below. That is high dispersion; the academic evidence says high-dispersion consensus targets can be weak or negative predictors.
- **Estimate depth falls quickly.** FY2027 has 17 EPS analysts and FY2028 has 28, but FY2029 has 5 and FY2030 has 1. Do not use FY2030 as a broad consensus.
- **The rating is FMP’s own score, not a broker rating.** The fields are `rating`, `overallScore`, `discountedCashFlowScore`, `returnOnEquityScore`, `returnOnAssetsScore`, `debtToEquityScore`, `priceToEarningsScore` and `priceToBookScore`. The app labels this row “Latest analyst rating.” That label is too strong; it is an FMP rating snapshot, not a history of brokerage recommendations.

## 4. Call limits and coverage

From `reports/get_keys.md` and `reports/buyzone_research/analyst_sources.md`:

- FMP free plan: **250 calls/day**.
- The live analyst panel makes **3 FMP calls per ticker**.
- All 24 current buy-zone names would need **72 calls/day** to refresh the panel, if their symbols were allowed. That fits the 250-call quota.
- The full 6,536-row scan would need about **19,608 calls/day** for all three endpoints. That does not fit the quota; it would take about 78 days at 250 calls/day.
- The 24-hour per-ticker cache helps the live lookup, but it does not solve the symbol restriction.

The main blocker is therefore **symbol coverage**, not just the daily quota. In this sample, only 1 of 10 buy-zone names worked. The remaining 14 buy-zone names were not tested to avoid using more quota; coverage across all 24 is likely low, but not measured.

## 5. Can this support a refined buy-zone formula?

**Not as a universe-wide factor with the current free FMP key.** A refined formula that uses analyst targets, ratings or estimate revisions for all buy-zone names needs analyst data on most or all of those names. The free key returned HTTP 402 on 9 of 10 sampled buy-zone names and on 27 of 30 calls. That is not enough coverage to score or rank the universe.

What the current key can support:

- A **live single-stock analyst panel** for the small set of symbols the free plan allows (ADBE worked). Useful as context in the lookup, not as a score.
- A **current-snapshot check** for individual names the user opens, with source labels and dates.
- A **warning flag** when the saved yfinance target is the median method and Fair Value equals it. This needs no FMP call and works on all 2,352 rows with both fields. It is already the kind of check in `formula_candidate.md`.

What it cannot support:

- A universe-wide analyst target factor, rating factor or estimate-revision factor.
- A historical analyst-factor backtest. The saved scan has one current snapshot; the free FMP endpoints do not provide point-in-time consensus or revision history for the broad universe.
- A reliable “analyst rating” signal from `ratings-historical`, because it is FMP’s own rating score, not broker ratings.

To build a real analyst factor, the app needs a paid feed with broad symbol coverage and point-in-time history:

- **FMP paid** (Starter/Premium) for broader symbol access and estimates/targets.
- **Finnhub Estimate-1 or Estimate-2** for ~10–20 years of estimates and upgrades/downgrades.
- **Benzinga via Massive/Polygon** for individual rating actions and target changes since 2011/2012.
- **LSEG I/B/E/S, FactSet, Zacks or Visible Alpha** for institutional point-in-time consensus and revisions.

Details and prices are in `reports/buyzone_research/analyst_sources.md`.

## 6. Practical implications for the refined buy zone

1. **Use the saved Yahoo target as one noisy method, not as fair value.** The app already does this through the median. The new part should be a confidence penalty when the median is the analyst target.
2. **Measure analyst dependence directly.** With the saved fields: `analyst_dependence = abs(Fair Value / Analyst Target - 1) <= 0.02`. This flags 3 of 24 buy-zone names and 356 of 2,352 rows with both fields.
3. **Do not call FMP `ratings-historical` an analyst rating.** Either relabel it as “FMP rating snapshot” or replace it with a real broker-rating feed.
4. **Prefer median and dispersion over a single mean target.** The ADBE case shows a 3.6% gap between Yahoo’s mean target and FMP’s consensus, and a $175–$300 range around a $240 consensus.
5. **Require a minimum number of analysts.** ADBE’s FY2030 EPS has 1 analyst; that is not a consensus. A refined formula should require at least 3 analysts for any target/estimate input and should flag high dispersion.
6. **Treat the free FMP key as a single-stock context tool.** Do not use it to fill analyst fields for the whole scan or to backtest an analyst factor.

## 7. What was not verified

- The other 14 current buy-zone names were not tested for FMP symbol access.
- Paid FMP symbol coverage and history were not tested; only the free key was available.
- Finnhub was not tested because `FINNHUB_API_KEY` is not set in this environment.
- Business Quant was not tested here. `reports/get_keys.md` says the free plan returns only an AAPL preview and other tickers answer `plan_required`.
- The exact FMP `price-target-consensus` methodology (which analysts are included, staleness rules, mean vs median) was not verified beyond the returned fields.
- The saved Yahoo `targetMeanPrice` is a current snapshot; it has no saved contributor count, dispersion or history, so it cannot be used for a historical analyst-factor backtest.
