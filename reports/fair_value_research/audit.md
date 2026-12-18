# Audit of the fair-value research

Date: 2026-12-18. Read-only review of every file in `reports/fair_value_research/` and
the six `scratch/fv_*.py` scripts. I changed only this file.

## Overall verdict

The research is broad, honest about limits, and consistent on the main conclusion:
none of the tested methods clears a multiple-testing bar, and price is not truth.
All six `--check` commands return exit code 0. No app, score, weight, rank, frozen
report or 2010-2025 panel was changed by this research.

Several concrete bugs remain in the test scripts. The most important are a missing
preferred-stock adjustment in the REIT/financial tests and the bank backtest, a
payout-ratio units bug in the financial residual-income test, an equity/enterprise
cash-flow mismatch in the owner-earnings DCF, and a benchmark-definition mismatch
in the point-in-time pilot. They change some reported levels and one composite
result, but not the broad "no proven method" finding. Details below.

## 1. Freeze and file integrity

- `git status` shows new untracked research files only under
  `reports/fair_value_research/` and `scratch/fv_*.py`.
- Tracked files with modifications (`android_scanner_app.py`, `tools/filing_events.py`,
  `reports/events.md`, `reports/data_check.md`, `data/whole_market_scan.csv.gz`,
  `data/whole_market/parts/part_00..11.csv.gz`) have mtimes of 2026-12-17
  23:46-23:50, before this research started at 00:35 on 2026-12-18. They match
  the earlier BBY bug-fix work, not this research.
- Two untracked cache files predate the research. No frozen scoring file,
  panel, or frozen report was touched by these scripts.

## 2. Checks run

Every script returned exit code 0 in `--check` mode:

| Script | Result | What the check actually proves |
|---|---|---|
| `scratch/fv_scan_methods.py --check` | PASS | Hand checks for MSFT/O/JPM, identities, ratio guards, ensemble minimum. |
| `scratch/fv_stock_methods.py --check` | PASS | Arithmetic identities for PV, Graham, and rule helpers. |
| `scratch/fv_reits_financials.py --check` | exit 0 | Prints hand values only; it has no assertions, so "exit 0" is not a pass test. |
| `scratch/fv_backtest.py --check` | PASS | Rank-composite match with `method_search`, missing data, Graham algebra. |
| `scratch/fv_assetclass_backtest.py --check` | exit 0 | Only asserts `0.10 / 0.05 = 2.0`. The hand-check printer is not run. |
| `scratch/fv_advanced.py --check` | PASS | Ridge, reverse DCF solver, dispersion and saved BBY checks. |

## 3. Independently verified numbers

I recomputed these from raw inputs or result rows.

1. **BBY Greenwald EPV:** 5-year average EBIT margin 3.9482%; average tax 23.1815%;
   normalised EBIT $1,646.06M; NOPAT $1,264.48M; D&A $881.40M; average capex $774.40M;
   adjusted earnings $1,371.48M; WACC 10.2543%; net debt -$562M; shares 208.672M.
   EPV = (1,371.48 / 0.102543 + 562) / 208.672 = **$66.79**. Matches the report
   (`$66.79`); the earlier TTM version near $71.39 is a timing/cash difference, as stated.
2. **Realty Income (O) FFO/AFFO/NAV:** NI $1,058.59M + D&A $2,524.20M + impairment
   $471.34M - property gain $177.64M = FFO **$3,876.49M** ($4.076/share; P/FFO 14.29x).
   AFFO after $131.80M recurring capex = $3,744.69M ($3.938/share; P/AFFO 14.80x).
   EBITDA proxy $5,107.90M; net debt $31.706B; EV $87.111B; implied cap rate 5.86%;
   NAV at 6.5% = $49.29/share. All match.
3. **Microsoft (MSFT):** EPS $19.195, BVPS $63.315, EPV at 9.5% $202.05,
   Graham Number $165.36, CAPM Ke 10.14%. Matches the scan-wide hand check.
4. **Bank backtest aggregate:** recomputed from `acbt_rows.csv`: 16 years, mean net
   spread **+5.934 points**, t **3.447**, cumulative +143.66 points, 12/16 years.
   Matches `acbt_methods.csv` and the report.
5. **Point-in-time arithmetic:** for AAL 2015/2016/2017 rows, direct book/market,
   EPS, BVPS and Graham Number recompute exactly from stored inputs. Forward returns
   match the panel exactly (`max abs diff 0.0`). Validation JSON medians are 0.0.
   (Small non-median differences exist: max `ey` diff 0.43, max `bm` diff 0.015.)
6. **O and SPG historical FFO hand checks** match the latest rows in `acbt_rows.csv`
   (O $3.98/share at 13.4x; SPG $11.14 at 13.8x).

## 4. Findings, ranked by severity

### A. High: preferred stock is omitted in financial and REIT tests

`scratch/fv_reits_financials.py` reads only `PreferredStockValue` and
`PreferredStockValueOutstanding`. It misses the common XBRL tags
`PreferredStockIncludingAdditionalPaidInCapitalNetOfDiscount` and
`PreferredStockLiquidationPreferenceValue`. It treats a missing tag as 0.

Confirmed misses in `financials_methods.csv` (10 rows):
JPM, USB, TFC, COF, MET, ALL, BHF, RILY, BFH, EQH. One REIT also missed
(REXR, $161.25M preferred).

Concrete impact on JPM:
- Report says common book equity **$136.48/share** and tangible common equity
  **$116.13/share**. Those use total stockholders' equity, including $20.045B
  preferred stock. Correct common BVPS is **$128.93** and tangible common BVPS is
  **$108.59**.
- Reported ROE 15.75% becomes 16.69%; ROTCE 18.59% becomes 19.93%.
- P/TBV fair value falls from $167.80 to about $156.89; Graham Number falls from
  $247.95 to about $240.99. The reported `fv_median` $169.49 also changes.
- The "common book equity" label in the JPM hand check is therefore wrong.

`scratch/fv_assetclass_backtest.py` also uses total equity with no preferred
subtraction. Among the 34 bank tickers in `acbt_rows.csv`, 21 have a positive
recent preferred-stock tag; 7 of 36 insurers and 15 of 59 REITs do too. I tested a
quick correction using carrying preferred tags: bank residual-income became
**+5.83 points, t 3.70** (was +5.93, t 3.45), so the headline bank result survives
this correction. That must still be fixed and rerun in the script.

`scratch/fv_stock_methods.py` uses the same narrow two-tag list. 737 of 1,262
nonfinancial rows have missing preferred and are treated as zero, so some
preferred-stock issuers are likely understated too.

### B. High: financial residual-income payout uses the wrong units

In `scratch/fv_reits_financials.py`, `scan_payout_pct` is in percent (JPM = 25.8),
but the code does:
`payout = payout / 100.0 if (0 <= payout <= 1) else 0.40`.
That condition is false for almost every payer, so actual scan payout is ignored
and 40% is used. The report repeats the same wrong condition at line 117 and
claims in limitation 7 that the model uses "actual scan payout or 40%".

JPM check: reported faded residual income **$171.17** uses 40% payout. With its
actual 25.8% payout, the same formula gives **$172.95** before the preferred fix.
Correct the condition to `0 <= payout_pct <= 100` (or divide first, then range-check).

### C. Medium-High: owner-earnings DCF mixes equity cash flow with WACC

In `scratch/fv_stock_methods.py`:
`oe = NI + D&A - maintenance capex - change in working capital` is an **equity**
cash flow (after interest and tax). It is passed to `dcf_value(...)`, which discounts
at **WACC** and then subtracts net debt. That double-counts debt and uses the wrong
discount rate. Either:
- use FCFF = NOPAT + D&A - capex - change in working capital with WACC and subtract
  net debt, or
- discount owner earnings at cost of equity and do not subtract net debt.

The owner-earnings DCF row in `stock_summary.csv` and the AAPL hand value
($113.77) are therefore not reliable. The 11-method facts ensemble does not include
this method, so the main ensemble statistics are unaffected.

### D. Medium: point-in-time benchmark is not the stated "pilot average"

`pit_method_stats` in `scratch/fv_backtest.py` filters to rows where the method
is non-missing, then computes `g["fwd"].mean()` inside that filtered group. The
report says the spread is versus "the average member of the pilot rows that year".
Recomputing against the full-year pilot average changes several spreads:

| Method | Reported mean net spread (eligible avg) | vs full pilot average |
|---|---:|---:|
| Greenwald EPV (trough margin) | +1.85 | +1.08 |
| Greenwald EPV (5y avg margin) | +1.10 | +1.84 |
| Graham Number / price | +0.43 | -0.34 |
| DCF (5y avg FCF) | +0.37 | -0.61 |
| Median of 5 fair-value ratios | -1.71 | -1.91 |

No method becomes significant under either benchmark, so the main read holds.
Fix the wording or use the full pilot average consistently.

### E. Medium: rank composites use pooled (all-year) percentiles

`composite_score` in `scratch/fv_backtest.py` and `composite` in
`scratch/fv_assetclass_backtest.py` rank each signal across all years together
before the yearly tests. This lets future years affect a current year's rank and
does not match a per-year cross-section test. Single-signal tests are unaffected
because a monotone global rank is equivalent to a within-year rank.

Tested effect:
- Bank 4-method composite in `tests_assetclass_backtest.md`: **+5.35 points,
  t 3.36** pooled → **+4.99 points, t 2.99** with within-year ranks (12/16 years).
- Large-cap broad 8-method median in `tests_backtest.md`: **+1.04 points,
  t 0.75** pooled → **+0.75 points, t 0.56** with within-year ranks.

For bank single-signal RI the result is still +5.93/t 3.45. Fix both composite
builders to rank within each panel year.

### F. Medium: sample counts in the asset-class backtest report do not match the final rows

`tests_assetclass_backtest.md` says "66 REIT rows, 45 bank rows, 42 insurer rows"
(lines 32-33 and 176). `acbt_rows.csv` has **59 REIT tickers, 34 bank tickers,
36 insurer tickers** (129 total, matching the "129 tickers" line). The yearly
counts in the report tables come from the final rows, so those are right; the
universe description conflates matched tickers with usable tickers. The REIT group
also includes 4 mortgage REITs (ADAM, ARR, AGNC, BXMT) and one other real-estate
name (JOE), despite the text saying "operating REITs". Clarify or filter.

### G. Medium: scan-wide report wording overstates "above price"

`tests_scan_methods.md` lines 20-21 say:
"scan Fair Value is 1.177x price (63.4% above price), and analyst target is
1.301x price (96.2% above price)."
The first numbers are medians; the second numbers are the **share of names**
whose fair value or target is above price. The median premium is 17.7% and 30.1%.
The table underneath is correct; fix the prose.

### H. Low-Medium: hand-check/validation gaps

- `fv_assetclass_backtest.py --check` checks only `0.10/0.05 = 2.0`; the report's
  hand checks are printed only in non-check mode.
- `fv_reits_financials.py --check` prints values with no assertions.
- `fv_stock_methods.py` uses 5-year averages when available, but allows 1-year
  margins for `margin_avg`/`margin_min`; the report calls these 5-year averages
  without noting the one-year fallback.
- Cross-report bank levels differ (scan-wide regional bank one-stage RI median
  2.51x price vs facts-based 45-bank simple RI median 1.072x) because inputs,
  costs of equity and samples differ. Not a contradiction, but a reconciliation
  note would prevent misreading.

## 5. Consistency and overclaiming

- The cross-section reports explicitly say price is not truth and agreement is
  not accuracy. The return tests say results are exploratory and not proven.
  `tests_assetclass_backtest.md` says its model output is not a claim the market
  price is wrong, and notes survivorship; that caveat should not be removed.
- Key tables match their CSV files: panel method counts (43 × 3), bank method
  table, O hand check, MSFT/O/JPM scan hand checks, and the main ensemble rows.
- The reported bank `p` value (~0.00028) multiplied by 13 tests is ~0.004, but
  this ignores the eight robustness variants and the many possible signal
  constructions. The report already warns it is not pre-registered; keep the
  "candidate for forward testing" status.
- The bank result in `tests_assetclass_backtest.md` remains the only headline
  positive return test. Its single-signal RI result is not caused by the
  preferred-stock bug or the composite-rank bug; its composite row is modestly
  inflated by the latter.

## 6. Recommended fixes, in order

1. Add all preferred-stock carrying/liquidation tags and subtract preferred from
   common equity in `fv_reits_financials.py`, `fv_stock_methods.py`, and
   `fv_assetclass_backtest.py`; rerun tables and the JPM hand check.
2. Fix the payout percent range in `fv_reits_financials.py`; rerun.
3. Fix owner-earnings DCF discounting (equity at Ke, or FCFF at WACC); recompute or
   drop its rows.
4. Make `pit_method_stats` use the full annual pilot average (or correct the report
   wording); rerun the PIT summary.
5. Replace pooled rank composites with within-year ranks in both backtest scripts;
   rerun composite rows.
6. Correct sample counts, REIT composition, JPM hand check, and the scan-wide
   "above price" wording.
7. Add real assertion-based checks for the asset-class and REIT/financial scripts.

## 7. Resolution (after this audit)

All seven fixes were applied on 2026-12-18 and the affected tests were rebuilt:

- Preferred tags were added to `fv_reits_financials.py`, `fv_stock_methods.py`
  and `fv_assetclass_backtest.py`. JPM common BVPS is now **$128.93** and
  tangible common BVPS **$108.59**. The asset-class script also rebuilds
  `acbt_rows.csv` from the facts cache (the earlier run reused the old rows).
- The payout range check in `fv_reits_financials.py` now accepts percent units.
  JPM faded residual income is **$169.60**.
- Owner earnings in `fv_stock_methods.py` are discounted at cost of equity with
  no net-debt subtraction. The 11-method ensemble is unchanged in membership.
- The PIT benchmark now uses the full pilot average for each year. The corrected
  PIT table is in `tests_backtest.md` and `backtest_pit_methods.csv`.
- Both composite builders rank inside each year. The bank four-method composite
  is **+4.85 points, t 2.83**; the broad 8-method median on large caps is
  **+0.75 points, t 0.56**. The 5y EPV proxy on large caps is now the smallest
  uncorrected p (**0.0356**, t 1.80), still 1.000 after the 43-test correction.
- Sample counts, REIT composition, scan-wide wording and JPM hand checks were
  corrected in the test reports.
- `--check` in the REIT/financial and asset-class scripts now asserts saved-row
  values and the within-year rank rule instead of just printing or checking
  arithmetic. All six `--check` commands exit 0.

The corrected results do not change the main conclusion: no tested method
clears a multiple-testing bar, and bank residual income remains an exploratory
candidate only.


## 8. Second-pass audit (later on 2026-12-18)

A second line-by-line review found and fixed these remaining issues:

- **Stock DCF cash-flow mismatch.** `scratch/fv_stock_methods.py` built FCF as
  operating cash flow − capex (an after-interest equity cash flow) but
  discounted it at WACC and subtracted net debt. It now adds back after-tax
  interest to get an FCFF proxy before the enterprise DCF. The sector FCF/EV
  yield check still uses the raw after-interest FCF to match the scan field.
- **Stock residual-income fade did not reach Ke.** The 10-year fade used
  `(t-1)/10`, so year 10 still kept 10% of the initial excess return. It now
  uses `(t-1)/9`, reaching Ke in year 10 and matching the sibling scripts and
  the report.
- **Latent preferred-stock double subtraction.** The asset-class backtest put
  `CommonStockholdersEquity` in the same tag list as total stockholders'
  equity and then always subtracted preferred stock. It now uses
  `CommonStockholdersEquity` directly when present and subtracts preferred only
  from the broader total-equity tags. No saved row changed because the sample
  rows used the broader tags, but the path is now correct.
- **Misnamed REIT metric.** The "net interest spread" column was net interest
  income divided by average common equity. It is renamed `nii_to_equity` and
  labelled NII / common equity in the report.
- **Report wording.** The asset-class report now says the cheapest fifth holds
  at least two names (not one) and the REIT/financial check no longer writes
  its ratio table in `--check` mode. The stock report now discloses the
  one-year margin and latest-value D&A/capex fallbacks, describes the R&D
  amortisation as an average-R&D proxy, and updates all numbers after the DCF
  and fade fixes.
- **Script list.** README, master report and checks now list all six scripts,
  including `fv_advanced.py`.

All six `--check` modes pass after these changes, the stock and advanced outputs
were rebuilt, and the asset-class rows were rebuilt with the same 1,773 rows and
headline results.
