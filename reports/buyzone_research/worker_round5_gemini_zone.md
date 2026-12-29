# Round-five cycle-3 worker: Gemini's 10 buy-zone ideas tested

Date: 2026-12-29. Research only. No production code, app file, frozen score,
weights, ranks, buy-zone rule, alert, `reports/decisions.md`, production data,
`data/investor_*` or another worker's file was changed.

## 1. Bottom line

- I pre-registered and tested **Gemini's 10 cycle-3 ideas** (from
  `gemini_round5_c3_ideas.md`) against the saved data, on top of the frozen
  four-signal top quintile wherever possible.
- **0 of the 10 is a good buy-zone rule. 0 strict passes, 0 "promising" rules.**
- **2 are not testable with saved data as written:** G05 (quarterly operating
  margin expansion + YTD price weakness) and G08 (debt-service floor). Missing
  fields are listed in section 4.
- **1 result is an exploratory pass, and only a labelled stand-in:**
  G03 large caps (FCF/assets > trailing 12m T-bill + 3%, NOT the Gemini
  FCF/market-cap vs 10-year-Treasury rule) has mean excess +1.78 pp (t 0.99,
  halves +2.86 / +0.70, worst year -12.04 pp, beat-universe 49.02%, Bonferroni
  p 1.00). It fails beat-universe and the multiple-testing bar and is not the
  rule Gemini wrote. It is not good.
- **G02 (short-interest capitulation)** selected **0 names** under the
  pre-registered stand-in (`short_shares / shares_as_filed >= 0.15` and
  `change_pct <= -20` in large caps 2018-2025). Mid and small panels have no
  share-count field, so G02 is not testable there. This is a data-proxy result,
  not a verdict on the original rule (which uses short % of float).
- The other tested ideas (G01, G04, G06, G07, G09, G10) are all thin, unstable
  or negative; details in section 3. The frozen rule stays unchanged, and
  nothing here is a buy signal or advice.

## 2. What was tested and how

- **Universe:** frozen top quintile from
  `tools/safe_buy_eval.py:_rule_frozen_mix` (book/market + gross profit/assets
  + accruals + Ohlson O, equal weight, top 20% within each date) on the saved
  annual July panels: `data/panel.csv` (large, 2010-2025, 6,824 rows),
  `data/panel_mid.csv` (mid, 2012-2025, 2,700 rows), `data/panel_sp600.csv`
  (small, 2011-2025, 3,265 rows). Price features come from
  `scratch/worker_validation/panel_price_features.csv.gz`.
- **Harness:** `tools/safe_buy_eval.py:evaluate_mask` (`--check` passed):
  same-year winsorised (1%/99%) mean excess vs the equal-weight eligible
  universe, t across active years, halves split at the panel midpoint, worst
  year, beat-universe %, 300 shuffles, 300 bootstraps, seed 20261229.
- **Tests counted:** **22** comparisons = 7 testable ideas x 3 universes plus
  G02 in large only. Bonferroni `n_tested = 22`. Every comparison is in
  `results_all.csv`.
- **No lookahead:** each signal uses only data known at the July decision date.
  For 13F signals, only filings with `filed <= decision date` are used. Panel
  `fwd` is the outcome only. Missing inputs fail closed; a rule may select
  zero names.
- **Pre-registration:** `scratch/worker_round5_gemini_zone/PRE_REGISTRATION.md`
  was written before results. One data-availability note was added before any
  result was seen: G02 mid/small are not testable because `panel_mid` and
  `panel_sp600` lack `shares_as_filed`; hence 22 tests, not 24.
- **Limits:** annual July panels are **not strict point-in-time** (restatements
  can leak); static universe labels; some panels are short (mid starts 2012,
  small starts 2011). 13F long history is 22 funds, 2013-06-30..2026-09-30,
  with partial ticker mapping (17.5% of reported value unmapped on average in
  cycle 1). `data/sectors.csv` is a current sector map and covers 83.6% of
  large-panel tickers, 21.2% of mid and 4.8% of small. Short interest starts
  Dec 2017. Insider data is monthly counts/dollars, not person-level. No
  transaction costs are applied in the harness results.

## 3. Status and results of all 10 ideas

`n` = selected rows; `names/yr` = average selected names per active year;
`exc` = mean winsorised yearly excess vs same-year universe (pp); `h1/h2` =
first/second half excess (pp); `worst` = worst active year (pp); `beat` =
share of selected rows beating raw same-year universe mean; `Bonf p` uses
`n_tested = 22`; `E` = exploratory pass; `S` = strict pass.

| ID | Name | Status | Result (key numbers) |
|---|---|---|---|
| G01 | 13F institutional conviction delta | Tested large/mid/small (2014-2025) | Thin: large n=27, 2.25 names/yr, exc -0.13, t -0.02, worst -28.73, beat 40.7%, CAGR 9.6 vs 11.8; mid n=2; small n=0. **Fail.** |
| G02 | Short-interest capitulation | Stand-in tested large (2018-2025); mid/small not testable | **0 names** in large. Under the shares-outstanding stand-in, only 15 of 3,605 large-panel rows with SI data had `short_shares/shares_as_filed >= 0.15`; none also had `change_pct <= -20`. No test of the original %-of-float rule. |
| G03 | Cash-flow yield spread | Labelled stand-in tested: FCF/assets vs trailing 12m T-bill + 3% (not FCF/market cap vs 10Y + 3%) | Large: n=614, 38.4 names/yr, exc +1.78, t 0.99, h1/h2 +2.86/+0.70, worst -12.04, beat 49.0%, CAGR 15.8 vs 14.3, shuffle p 0.07, Bonf p 1.00. **E (large only), not good.** Mid +0.30 (h1 -0.56), small +0.56 (worst -22.7). |
| G04 | Insider cluster buying | Labelled stand-in tested: 3-month sum of monthly `n_buyers` >= 3 and `buy_dollars` > 0 | Large: n=15, 1.5 names/yr, exc -0.81, h1/h2 +9.28/-10.91, worst -35.73; mid: -25.79, worst -55.4; small: -5.52. Thin/negative. **Fail.** |
| G05 | Operating margin expansion vs price | **Not testable** | No historical quarterly operating-margin series or YTD return in saved panels (10-Q text is snapshot-only); see section 4. |
| G06 | Accruals quality reversal | Annual proxy tested (prior-year accruals > 0.05, current <= 0.03) | Large: n=10, 7 active yrs, exc -10.27, worst -59.93; mid: n=13, exc +13.62, t 1.44, worst -22.07, beat 61.5%; small: n=18, exc -27.52, worst -58.14. Thin/unstable. **Fail.** |
| G07 | Sector-neutral fundamentals | Tested with current `sectors.csv` map (partial coverage) | Large: n=4 in 4 yrs, exc -10.69, worst -50.01; mid: n=2, exc -18.71; small: n=0. Too thin. **Fail.** |
| G08 | Debt-service floor | **Not testable** | No EBITDA, interest expense or Debt/Equity history in saved panels; see section 4. |
| G09 | Institutional cost-basis cushion | Tested large/mid/small (2014-2025) using estimated 13F cost | Large: n=46, 3.8 names/yr, exc +3.50, t 0.39, h1/h2 -6.11/+13.10, worst -38.37, beat 47.8%; mid: -10.81; small: n=2. Thin, fails half/risk/beat. **Fail.** |
| G10 | Recovery momentum | Monthly approximation tested (50-DMA reclaim at last month-end with 50-DMA rising) | Large: n=42, exc +3.18, t 0.41, worst -33.32, beat 50.0%, CAGR 10.9 vs 14.3; mid: -11.50, worst -59.0; small: +15.18 but h1 -7.51 and worst -29.46. **Fail.** |

### Full results table (all 22 comparisons)

| Universe | Idea | Window | n | names/yr | exc pp | t | h1 | h2 | worst | beat % | CAGR % | bench % | shuffle p | Bonf p | E | S |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|:---:|:---:|
| large | G01 | 2014-2025 | 27 | 2.25 | -0.13 | -0.02 | -0.19 | -0.07 | -28.73 | 40.74 | 9.55 | 11.83 | 0.48 | 1.00 | no | no |
| large | G02 | 2018-2025 | 0 | 0.00 | — | — | — | — | — | — | 0.00 | — | — | — | no | no |
| large | G03 | 2010-2025 | 614 | 38.38 | +1.78 | 0.99 | +2.86 | +0.70 | -12.04 | 49.02 | 15.83 | 14.33 | 0.07 | 1.00 | yes | no |
| large | G04 | 2010-2025 | 15 | 1.50 | -0.81 | -0.09 | +9.28 | -10.91 | -35.73 | 46.67 | 6.87 | 14.33 | 0.50 | 1.00 | no | no |
| large | G06 | 2010-2025 | 10 | 1.43 | -10.27 | -0.74 | +16.21 | -20.87 | -59.93 | 30.00 | 1.38 | 14.33 | 0.84 | 1.00 | no | no |
| large | G07 | 2010-2025 | 4 | 1.00 | -10.69 | -0.71 | -10.69 | — | -50.01 | 50.00 | 2.16 | 14.33 | 0.82 | 1.00 | no | no |
| large | G09 | 2014-2025 | 46 | 3.83 | +3.50 | 0.39 | -6.11 | +13.10 | -38.37 | 47.83 | 12.10 | 11.83 | 0.22 | 1.00 | no | no |
| large | G10 | 2010-2025 | 42 | 3.23 | +3.18 | 0.41 | +3.01 | +3.29 | -33.32 | 50.00 | 10.94 | 14.33 | 0.27 | 1.00 | no | no |
| mid | G01 | 2014-2025 | 2 | 1.00 | +41.86 | 1.17 | — | +41.86 | +5.96 | 100.00 | 6.88 | 10.61 | 0.03 | 1.00 | no | no |
| mid | G03 | 2012-2025 | 290 | 20.71 | +0.30 | 0.13 | -0.56 | +1.17 | -10.87 | 42.41 | 12.62 | 12.88 | 0.40 | 1.00 | no | no |
| mid | G04 | 2012-2025 | 7 | 1.75 | -25.79 | -2.57 | -18.21 | -28.32 | -55.39 | 28.57 | -6.97 | 12.88 | 0.99 | 1.00 | no | no |
| mid | G06 | 2012-2025 | 13 | 1.62 | +13.62 | 1.44 | +23.05 | +4.18 | -22.07 | 61.54 | 11.76 | 12.88 | 0.06 | 1.00 | no | no |
| mid | G07 | 2012-2025 | 2 | 1.00 | -18.71 | -2.58 | -11.47 | -25.96 | -25.96 | 0.00 | -2.25 | 12.88 | 0.88 | 1.00 | no | no |
| mid | G09 | 2014-2025 | 10 | 1.25 | -10.81 | -1.05 | -14.50 | -7.13 | -48.16 | 40.00 | -4.00 | 10.61 | 0.86 | 1.00 | no | no |
| mid | G10 | 2012-2025 | 19 | 1.90 | -11.50 | -1.66 | -13.48 | -9.51 | -58.99 | 36.84 | -0.23 | 12.88 | 0.90 | 1.00 | no | no |
| small | G01 | 2014-2025 | 0 | 0.00 | — | — | — | — | — | — | 0.00 | — | — | — | no | no |
| small | G03 | 2011-2025 | 276 | 18.40 | +0.56 | 0.18 | +0.09 | +1.11 | -22.71 | 45.65 | 16.76 | 16.67 | 0.44 | 1.00 | no | no |
| small | G04 | 2011-2025 | 6 | 1.00 | -5.52 | -0.51 | -2.52 | -20.54 | -40.55 | 33.33 | 5.62 | 16.67 | 0.60 | 1.00 | no | no |
| small | G06 | 2011-2025 | 18 | 2.25 | -27.52 | -3.26 | -32.07 | -22.97 | -58.14 | 5.56 | -8.61 | 16.67 | 1.00 | 1.00 | no | no |
| small | G07 | 2011-2025 | 0 | 0.00 | — | — | — | — | — | — | 0.00 | — | — | — | no | no |
| small | G09 | 2014-2025 | 2 | 1.00 | -1.61 | -0.05 | -34.84 | +31.62 | -34.84 | 50.00 | 0.96 | 16.05 | 0.55 | 1.00 | no | no |
| small | G10 | 2011-2025 | 23 | 2.56 | +15.18 | 1.17 | -7.51 | +33.32 | -29.46 | 43.48 | 14.01 | 16.67 | 0.08 | 1.00 | no | no |

"Promising" (positive excess, both halves positive, beat >50%, >=5 names/yr
and worst year >= -15 pp in both large and mid) is **false for every idea**.
The mid G01 and small G10 numbers look large but are 2 and 23 rows across a
few years; they fail the thin/worst-year/beat tests and are not evidence.

## 4. Ideas not testable as written and missing data

- **G05 — Operating margin expansion for 3 consecutive quarters while price is
  down >5% YTD.** Saved panels hold only annual data (`gp_margin` etc.), not a
  quarterly operating-margin history. The `10-Q Inflection` text in the scan is
  one current snapshot, not history. YTD price return is also not in the annual
  panels. Needed: quarterly income statements (revenue, operating income) with
  filing dates and daily or monthly prices to compute YTD returns. No stand-in
  was tested.
- **G08 — EBITDA / interest expense > 8 and Debt/Equity < 0.5.** The annual
  panels have no EBITDA, no interest expense and no Debt/Equity field (they only
  hold summary factors such as Altman Z and accruals). Needed: historical
  EBITDA, interest expense, total debt and equity, preferably from SEC XBRL
  facts with filing dates.
- **G02 mid/small** — no share-count field in `panel_mid`/`panel_sp600`.
  Needed: historical shares outstanding and float (short % of float), not just
  short shares and days-to-cover. Even in large, `shares_as_filed` is total
  shares, not float, so the >=15% threshold is much harder to meet than the
  Gemini rule intended (only 15 of 3,605 rows in 2018-2025).
- **G03 as written** — needs market capitalization (to turn FCF into a yield)
  and a 10-year Treasury yield series; saved data has neither (only 1-month
  T-bill RF in `data/factors.csv`). The result in section 3 is only the labelled
  stand-in.
- **G04 as written** — needs person-level insider transactions with a flag for
  open-market buys; `data/insider_monthly.csv.gz` has only monthly buyer counts
  and dollar totals per company.
- **G07** — needs point-in-time sector classification. `data/sectors.csv` is a
  current map covering 83.6% of large, 21.2% of mid and 4.8% of small panel
  tickers; sector history may differ from today.
- **G01/G09** — long 13F history covers 22 funds only and partial ticker
  mapping; 536 of the large-panel tickers appear in the 13F data; early years
  have lower mapping coverage. That limits sample size (G01 27 large rows,
  G09 46 large rows over 2014-2025).
- **G06** is an annual proxy; **G10** is a month-end approximation (exact
  30-day reclaim would need daily closes and daily 50-DMA).

## 5. Files and checks

All under `scratch/worker_round5_gemini_zone/`:

- `PRE_REGISTRATION.md` — exact rules, thresholds and verdicts written before
  results (includes the G02 data-availability note).
- `analyze.py` — reproducible script; all inputs read-only from `data/` and
  other workers' scratch outputs.
- `results_all.csv` — all 22 comparison rows with full harness metrics.
- `coverage.csv` — rows in window and selected rows per idea/universe.
- `idea_summary.csv`, `run_summary.json` — strict/exploratory/promising flags.
- `ideas_status.csv` — plain status for all 10 ideas (including not testable).
- `run.log` — output log.

Checks: `tools/safe_buy_eval.py --check` PASS; `analyze.py` exit 0; no network
calls; no production or frozen file was modified; nothing was committed.
