# Full test summary: pasted Stock Genie research ideas

Date: 2026-12-17. Research only.

No frozen signal, weight, score, rank, buy-zone test, panel, scan, existing
report, tool or app file was changed. All new files are under
`reports/buyzone_research/` and `scratch/buyzone_*`. Nothing was committed
or pushed.

## Bottom line

Every research idea that the saved data can test was tested on the saved
2010-2025 panels, saved price history, saved SEC facts, Fama-French factors
and the current scan.

**No new hard gate is supported as a buy-zone rule.** The frozen four-signal
mix and the frozen buy-zone rule stay unchanged. The non-scoring research
label also stays a research label. The evidence supports keeping the existing
app behavior: Beneish and similar checks stay warnings, not hard blocks.

The strongest warning is about data coverage, not about a missing edge:

- On the current 24 **IN BUY ZONE** rows, a strict fail-closed version of the
  pasted core gates leaves only **4/24** (`BBY`, `ACN`, `ALV`, `BRC`) because
  18 of 24 lack at least one of Altman Z, Beneish or interest coverage.
- On the 337 safe-buy rows, the same strict rule leaves only **19/337**.
- A hard gate that turns missing evidence into a block would mostly filter
  data-poor companies, not unsafe companies.

## Reports and tests

| Area | Report | Tested? |
|---|---|---|
| Panel survival, accrual, cash-burn, dilution and ROIC gates | `survival_gates_panel.md` | Yes |
| Bank/insurer survival proxies and reconstructed equity/assets | `financial_survival_gates.md` | Yes, with data gaps |
| Debt, liquidity and refinancing gates | `debt_refinancing_gates.md` | Yes |
| SBC and Beneish gates | `sbc_beneish_gates.md` | Yes |
| Falling-knife, momentum and trend gates | `trend_falling_knife_gates.md` | Yes, with proxy limits |
| Quarterly margin, net-income and combined falling-knife tests | `quarterly_deterioration_gates.md` | Yes, with proxy limits |
| Macro-adjusted margin-of-safety and timing overlays | `macro_adjusted_mos.md` | Proxies only |
| Extended sell, stop, target and trim rules | `sell_rules_extended.md` | Yes |
| Current-snapshot gate impact and delisted/CIK coverage | `snapshot_gate_impact.md` | Yes |

All nine scripts compile and run with exit code 0.

## Method used

- **Fundamental panels:** `data/panel.csv` (6,824 rows, 664 names), `panel_mid.csv`
  (2,700 rows, 472 names), `panel_sp600.csv` (3,265 rows, 414 names).
- **Baseline:** frozen four-signal mix (book/market + gross profit/assets +
  accruals + Ohlson O), equal weight, yearly cross-sectional ranks, top fifth,
  one-year hold, 10 bp a side, 8-name floor, 2010-2025.
- **Gate rule:** each gate is applied **before** the yearly top-fifth ranking.
  The primary versions fail closed when a required field is missing. Separate
  missing-allowed sensitivities show how much of each result is a data filter.
- **Price and regime data:** saved daily/Tiingo prices (2010-2025; 265,260
  month-end rows with a one-year forward return) and `data/factors.csv`
  (2000-2025 regimes).
- **Historical fundamentals beyond the panels:** saved SEC facts in
  `cache/hf_slim.parquet`, `cache/hf_wide.parquet` and
  `cache/facts_<CIK>.json`, using only facts filed on or before each panel date.
- **Current scan:** `data/whole_market_scan.csv.gz`, 6,536 rows, 24 exact
  `IN BUY ZONE` rows, 337 safe-buy rows.

## Results by idea

### 1. Bank and insurer survival

Reports: `financial_survival_gates.md`, `snapshot_gate_impact.md`.

Tested:

- `roa > 0` and `cfo_a < 0` (positive accounting profit, negative operating
  cash flow).
- `cfo_a < 0` alone and `roa > 0` and `fcf_a < 0`.
- Reconstructed point-in-time `equity/assets < 7%` and `< 5%`, with saved
  companyfacts and HF facts. Validation compared 90 sample rows and found
  0 mismatches.

Results:

- The bank-run proxy blocked 43 large, 9 mid and 41 small financial rows, but
  **zero** baseline top-fifth holdings in all three panels. Global basket
  results are essentially the baseline.
- The all-financial equal-weight diagnostic was slightly negative after the
  bank-run block: `-0.25` large, `-0.07` mid and `-0.30` small points a year.
- `equity/assets < 7%` blocked 103 large, 7 mid and 20 small financial rows
  (plus 3/5/7 missing rows), but **zero** baseline top-fifth holdings.
- Financial-only frozen top-fifth baskets are untestable: only 0-9 financial
  names a year have a complete frozen score, below the 8-name floor.
- Five of the 24 current buys are financials: `EZPW`, `MCY`, `SEIC`, `FCFS`
  and `EVR`. None has `Risk: Debt Danger`; `MCY` has no Altman Z; interest
  coverage is missing for four of the five.

Not testable from saved data: insurer combined ratio > 102%, statutory capital,
tangible common equity, and historical financial debt/equity.

Verdict: **not supported**; the available proxy does not help the frozen mix
and the key bank/insurer metrics are missing from saved history.

### 2. Debt and refinancing gates

Report: `debt_refinancing_gates.md`.

Tested point-in-time from saved facts:

- Current ratio < 1.0.
- Interest coverage < 3.0 (EBIT / interest expense; financials exempt).
- Net debt/EBITDA > 3.5 (financials exempt).
- Debt/equity > 2.0.
- Combined strict gate, missing-allowed version, and fixed threshold
  sensitivities.

Results:

- **Large caps:** interest coverage < 3.0 gave mean `+3.67` / compounded
  `+3.30` against baseline `+2.95` / `+2.40` (p 0.060), but worst year worsened
  to `-6.03%` and down capture rose to `0.66`. Debt/equity > 2.0 gave
  `+3.53` / `+3.00` (p 0.056). Debt/equity > 3.0 had an uncorrected p 0.048.
- **Mid caps:** interest coverage, net debt/EBITDA and debt/equity all turned
  negative. Current ratio < 1.0 gave `+0.89` mean / `+0.30` compounded
  (p 0.376), with a worse worst year `-17.42%`.
- **Small caps:** every primary gate had negative mean and compounded spread.
- **Net debt/EBITDA > 3.5** was below baseline in all three universes
  (large `+2.27` / `+2.10`).
- **Combined strict gate** passed only 28.4% large, 28.1% mid and 21.8% small
  of rows. Large mean fell to `+1.84` / `+1.40`, worst year `-14.85%`, holdings
  `18.3` against `48.9`, and small caps were testable in only 9 years.
- Missing data drives much of the result. For example, current ratio < 1.0
  blocked 831 large financial rows, but 789 of those were missing inputs, not
  observed breaches. Metric coverage is only 58-79% depending on universe and
  metric.

Current scan impact: Current Ratio < 1 hits `HRB`, `ADBE`, `MCY` and `UNH`;
Debt/Equity > 2 hits `HRB` (17.83x); interest coverage is missing for 15 of 24
buy rows. Altman Z, Beneish, Debt Danger and ROIC Spread have data but no
observed failures among the 24.

Verdict: **not supported**; no debt gate is consistent across universes and
the strict versions mostly remove missing-data names.

### 3. Dilution and stock-based compensation

Reports: `survival_gates_panel.md`, `sbc_beneish_gates.md`.

Tested:

- Share-count change > 3% (and > 2% sensitivity).
- SBC / operating cash flow > 20% (and > 10% sensitivity).
- Combined accounting gates.

Results:

- **Dilution > 3%:** large caps near baseline (`+3.00` / `+2.50`, worst
  `-2.2%`). Mid caps looked better (`+1.85` / `+1.00`, p 0.238), but allowing
  missing `shares_chg` to pass cut it to `+0.74` / `+0.10`. Small caps flat.
- **SBC/OCF > 20%:** large caps `+3.63` / `+3.10` (p 0.061, worst `-3.9%`), but
  mid caps were `-0.35` / `-1.30` and small caps `+0.42` / `-0.50` with worst
  `-10.6%`.
- **SBC/OCF > 10%** was worse in large and mid caps.
- The combined Beneish + SBC gates were not consistent and had severe
  drawdowns in mid caps.

Verdict: **not supported**; mid-cap dilution and large-cap SBC are only
candidates for an out-of-sample test, not rules.

### 4. Accounting risk: Sloan accruals and Beneish

Reports: `survival_gates_panel.md`, `sbc_beneish_gates.md`.

Tested:

- Sloan accruals > 10% (plus 6% and 15% sensitivities).
- Beneish M-Score > -1.78 red flag (plus > -2.22 watch sensitivity).
- Combined Beneish + SBC.

Results:

- **Sloan accruals > 0.10** triggers rarely (only 1-2% of scored rows) and
  leaves results near baseline with no consistent gain. Large `+3.04` / `+2.50`.
- **Beneish reconstruction validation:** companyfacts matched the current scan
  on **325/325** overlapping rows; the `hf_wide` fallback matched 129/182
  because it lacks some tag fallbacks. Companyfacts was used first.
- **Beneish strict block:** large `+3.37` / `+2.80`, but worst year worsened
  from `-3.8%` to `-10.0%`, down capture `+0.99`, and **181** baseline holdings
  were blocked. Missing-allowed Beneish was only `+3.10` / `+2.60` (p 0.065).
  Mid and small caps were negative under missing-allowed.
- Beneish is missing for 15/24 current buy rows; all 9 available buy-row
  M-Scores are clean (-2.88 to -2.44). No observed red flag among the 24.

Verdict: **not supported as a hard gate**; keep Beneish as a warning, which
matches the existing app rule.

### 5. Falling-knife rules

Reports: `trend_falling_knife_gates.md`,
`quarterly_deterioration_gates.md`.

Tested:

- Panel `12-1 momentum < -20%` block, alone and with accrual, FCF, ROIC and
  earnings proxies.
- Price-history momentum, drawdown recovery, knife exclusions and sub-$1
  robustness.
- Quarterly gross-margin contraction for two reported quarters, year-over-year
  and sequential.
- Quarterly net-income contraction for two reported quarters as an EPS proxy.
- Combined falling-knife proxy: momentum < -20% and (gross-margin or
  net-income contraction).

Results:

- Simple `momentum < -20%` block was harmful in large caps: mean `-0.32` vs
  `+2.95`, compounded `-0.40` vs `+2.40`, second half `-2.18` vs `+1.94`.
  Mid caps `-0.86`; small caps `-0.41` with worst year `-11.39%`.
- Adding fundamental proxies did not rescue it. The large-cap
  `momentum < -20% AND accruals > 10%` row was `+3.14` / `+2.70`, but it
  blocked only about 1.5% of rows and was worse in mid and small caps.
- Price-history recovery rule (`drawdown >= 30%` and above 200-day average)
  remained the only positive price condition: `+12.1%` winsorised excess
  (t 2.12), 12/16 positive years, `+11.7%` after dropping sub-$1 names. Adding
  `momentum >= -20%` raised the mean to `+21.9%`, but had only 66 observations,
  t 1.83, and period swings (`-10.1%` in 2010-2014, `+56.4%` in 2015-2019).
  That is too small and unreliable to promote.
- Quarterly gross-margin coverage is only 30.0% large, 40.4% mid and 35.8%
  small (nonfinancial). Strict gross-margin contraction large caps gave
  `+1.13` / `+0.20` vs baseline `+2.95` / `+2.40`, blocked 4,622 rows and 540
  baseline holdings, and worst year `-8.65%`. Missing-allowed was `+2.83` /
  `+2.30` (p 0.109). Mid and small caps had thin coverage and worse worst
  years.
- Combined falling-knife proxy was below baseline in large and mid caps
  (large strict `+2.35` / `+1.40`; missing-allowed `+2.05` / `+1.70`; mid
  strict `-2.72` / `-2.60`). Small caps were mixed with 9-13 testable years.

Not testable: analyst EPS revisions and exact two-quarter gross-margin data
for all names; net income and quarterly gross margin were used as proxies.

Verdict: **not supported**; the momentum and margin gates mostly hurt or rely
on thin data.

### 6. Macro-adjusted margin of safety

Report: `macro_adjusted_mos.md`.

Tested with saved data:

- Frozen-mix returns by Fama-French market state: drawdown, trailing 12-month
  return, realized volatility, risk-free rate and 10-month moving-average
  proxy.
- Half-cash and all-cash timing overlays, 2010-2025 and 2000-2025.
- Price-panel interaction of macro state with stricter drawdown thresholds
  (>=40%, >=50%) for the deep-drawdown recovery rule.

Results:

- In 2010-2025, high-risk macro states did **not** hurt the frozen mix. Frozen
  mean returns were higher in high drawdown (`+29.8%` vs `+17.7%`), high
  volatility (`+34.3%` vs `+17.0%`) and high risk-free rate (`+23.1%` vs
  `+18.3%`). The only negative year, 2021, was in a normal state.
- Every cash/timing overlay reduced compounded return from `+1270.7%` to
  between `+726.2%` and `+1214.7%` and did not reduce the worst year `-3.8%`.
- On the longer 2000-2025 market factor, results were mixed: drawdown and
  high-volatility overlays hurt; negative trailing 12-month return and
  10-month moving average helped. Not consistent.
- Price-panel macro-MOS cells had only 1-4 years. High drawdown had one
  November year with 1-3 observations. High volatility had two years. In the
  high-rate state, base >=30% was mildly positive (`+3.1%`), while >=40% was
  `-5.0%` and >=50% was `-16.0%`.

Not testable from saved data: Shiller CAPE, market valuation, credit spreads,
yield curve, VIX, inflation, real rates, daily market index, and per-stock
historical fair value / safe-buy / margin-of-safety levels. The pasted
CAPE/credit-spread add-on cannot be tested directly.

Verdict: **not supported**; macro remains context/display only.

### 7. Sell, trim and trailing-stop rules

Report: `sell_rules_extended.md`.

Tested 19 rules on the frozen-mix trades: hold 12 months; fixed stops
-7.5% to -30%; trailing stops -10% to -30%; targets +20% to +50%; trim half at
+25%; trim plus -20% stop on the remainder; and a reference -20%/+30% rule.
Large panel matched the saved 777 trades; mid panel had 300 trades and small
panel 347.

Results:

- **Large panel:** hold 12 months `+18.0%` was best. Best stop or trailing stop
  was -30% at `+17.1%` (`-1.0` point). Tight stops cost more: -7.5% gave
  `+13.4%` (`-4.6`), trailing -15% gave `+13.7%` (`-4.4`). Targets cut
  winners: +25% gave `+11.3%` (`-6.7`), +50% gave `+14.8%` (`-3.3`). Trim half
  at +25% gave `+14.8%` (`-3.2`); trim plus -20% stop gave `+13.4%` (`-4.6`).
- **Mid panel:** hold `+14.8%`; best -30% stop `+13.8%` (`-1.0`).
- **Small panel:** hold `+18.3%`; best -30% stop `+16.3%` (`-1.9`).
- All 19 rules were below hold in all three panels.
- Tight stops did cut the worst trade (large worst from -63% to -35%), but at a
  clear return cost and with many more exits.

Limits: monthly-close stops, not intraday; early exits hold cash at 0%; the
sample uses complete 12-month panel rows, so delisted-exit count is 0 and the
survivorship bias from `reports/survivorship.md` remains. Fair-value exits,
trim at +25% over fair value, and fundamental exits on ROIC/Altman/filing
events are not testable because there is no intra-year fair value or
fundamental path.

Verdict: **not supported**; hold discipline remains better than the tested
price exits.

### 8. Current-snapshot gate impact and coverage

Report: `snapshot_gate_impact.md`.

Current scan: 6,536 rows; exact `IN BUY ZONE` = 24; safe-buy = 337; all 24 pass
the existing `Gates` and `Quality Gate`.

Observed failures among the 24:

| Gate | Count | Tickers |
|---|---:|---|
| Current Ratio < 1 | 4 | HRB, ADBE, MCY, UNH |
| 12-1M Mom < -20% | 3 | ADBE, LOPE, MAT |
| FCF/EV < 0 | 2 | GOOG, GOOGL |
| Debt/Equity > 2 | 1 | HRB (17.83x) |
| SEC SBC > 20% | 1 | EVR (53.7%) |
| Price < 70% of 200-DMA | 1 | ENS (0.698) |
| Altman Z < 1.8 | 0 observed | 3 missing |
| Beneish > -1.78 / Red Flag | 0 observed | 15 missing |
| Interest Cov < 3 | 0 observed | 15 missing |
| Debt Danger / ROIC Spread < 0 | 0 | — |

- Altman Z < 3.0 sensitivity hits 5 (`EZPW`, `UNH`, `ALV`, `MAT`, `BMY`).
- Acc Flag Watch hits 6 (`ALV`, `MAT`, `BMY`, `UHS`, `GOOG`, `GOOGL`).
- SEC SBC > 10% sensitivity hits 7.
- Financials: 5 of 24 (`EZPW`, `MCY`, `SEIC`, `FCFS`, `EVR`). `MCY` is the only
  Current Ratio < 1 financial. `data/sectors.csv` matches only 12/24 buy rows
  and misses all five financials; the scan's own `Sector` field is better.
- Core six observed gate failures: 8/24 (7 issuers because GOOG/GOOGL are two
  share classes). Strict missing-is-fail leaves **4/24** (`BBY`, `ACN`, `ALV`,
  `BRC`). Broader observed gate fails 10/24 and strict passes 3/24 (`BBY`,
  `ACN`, `BRC`). On 337 safe-buy rows, core observed fails 95 and strict passes
  only 19.
- Shares issuance/dilution is not testable from the snapshot; no shares-change
  column exists.

### 9. Delisted, membership and CIK coverage

Report: `snapshot_gate_impact.md`.

- Saved price files: 1,766 unique tickers. Saved SEC companyfacts: 1,813
  CIK-keyed files.
- S&P 500 ended tickers in the 2010-2025 overlap: 296/320 have price (92.5%),
  275/320 have cached facts (85.9%).
- S&P 400 ended tickers: 365/578 price (63.1%), 248/578 facts (42.9%).
- S&P 600 point-in-time ended tickers: 183/691 price (26.5%), 105/691 facts
  (15.2%).
- All-index removals 2010-2025: 555/1,341 have price (41.4%), 403/1,341 have
  facts (30.1%).
- `data/membership_changes.csv` has 8,378 rows and **no reason code**. It
  cannot separate bankruptcy from takeover, index deletion or ticker change.
- No saved 89-company verified bankruptcy/CIK list exists. A targeted search
  returned 0 hits. `reports/survivorship.md` already records 273 missing
  member-years, of which 15 have no saved price file; the frozen spread ranges
  from +2.5 points with no assumption to +5.5 at -30% and +10.1 at -100% for
  missing names. The pasted 89-company claim should not be cited as verified.

## What could not be tested

1. **Bank/insurer combined ratio > 102%**, statutory/risk-based capital and
   tangible common equity: not in saved data.
2. **Refinancing maturity wall / covenant schedule**: no saved debt-maturity
   or covenant detail.
3. **Exact analyst EPS revisions**: no saved analyst-estimate history. Quarterly
   net income was used as a proxy.
4. **Exact two-quarter gross-margin history for every company**: quarterly
   facts cover only 30-40% of nonfinancial panel rows.
5. **Filing-event exits**: 8-K distress, Form 25, going-concern warning and
   late-filing history are not saved with reason codes.
6. **Actual macro-adjusted MOS**: no saved CAPE, credit-spread, yield-curve,
   VIX, inflation, real-rate, daily market-index or per-stock fair-value /
   safe-buy history.
7. **Fair-value sell/trim and fundamental exit rules**: no intra-year fair
   value, ROIC or Altman path.
8. **True 20-year survivorship-free data**: broad sample is 2010-2025 and
   delisted coverage is incomplete, especially S&P 600.
9. **Current-snapshot share issuance, ROA/CFO, financial equity/assets and bank
   survival metrics**: need a fresh saved-facts pass.

## Recommendation

- Keep the frozen four-signal mix and exact `IN BUY ZONE` rule unchanged.
- Keep the refined formula as a non-scoring research label only.
- Keep Beneish as a warning, not a hard block.
- Do not add Altman, accrual, cash-burn, dilution, SBC, debt, momentum,
  quarterly-margin, falling-knife, macro-timing or price-stop hard gates from
  this evidence.
- If one candidate is taken forward, pre-register it and test on a new sample
  or forward record, not on more threshold tuning of the same 2010-2025 panel.
  The narrow exploratory candidates are: large-cap SBC/OCF > 20%,
  mid-cap dilution > 3% (with missing data handled separately), and the
  deep-drawdown recovery price condition. None is proven.
- Fix data coverage before promoting any survival gate: S&P 600 facts/price
  coverage, historical financial and insurer capital/combined-ratio data,
  filing-event reasons, point-in-time sectors, and a real macro/fair-value
  history.

## Reproduce

Each report lists its script. The fast checks are:

```bash
.venv/bin/python -m py_compile scratch/buyzone_*.py
.venv/bin/python scratch/buyzone_snapshot_gates.py
.venv/bin/python scratch/buyzone_survival_panel.py
```

The historical SEC-fact scripts take longer because they read saved
companyfacts and HF fact files. All scripts were run to exit code 0 on
2026-12-17.
