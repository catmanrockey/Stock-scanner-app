# Backtests of fair-value methods on saved panels

Date: 2026-12-18. Research only. This file does not change any frozen signal,
weight, score, rank, buy-zone rule, panel or report. See `reports/decisions.md`.

Script: `scratch/fv_backtest.py`.
Data outputs:
`reports/fair_value_research/backtest_panel_methods.csv`,
`backtest_panel_conditional.csv`, `backtest_pit_methods.csv`,
`backtest_pit_levels.csv`, `backtest_pit_screens.csv`,
`backtest_pit_rows.csv`, `backtest_pit_validation.json`.

## Bottom line

- **No fair-value method passed the multiple-testing bar on the saved panels.**
  I tested 43 variants on each of the large-cap, mid-cap and small-cap panels
  (129 panel tests). The smallest uncorrected p value was **0.0356** (the 5y
  EPV proxy on large caps, t 1.80). After 43 tests it is **1.000**. No other
  method had t above 1.80.
- **The strongest broad idea is "median of several cheapness measures", not one
  measure.** A median of 8 methods (at least 6 available) was positive in all
  three panels: **+0.75** points a year in large caps, **+1.09** in mid-caps and
  **+2.19** in small caps (after costs, mean yearly spread). Its t values were
  0.56, 0.41 and 1.26; every 90% bootstrap interval includes zero.
- **Value plus quality was mildly positive across sizes.** Low accruals, book/
  market and value + Altman were positive in all three panels. None had a
  t-stat above 1.6. These are known factors and may be weakened after
  publication.
- **Cheapness alone was weak, and simple overlays did not reliably fix it.**
  Cheapest-fifth book/market earned +1.38/+1.60/+3.58 points (large/mid/small).
  Adding momentum or nearness to the 52-week high made results worse in this
  panel: value + near-52-week-high was negative in all three sizes
  (-3.48/-1.96/-4.93). A high F-score helped cheap large caps in one diagnostic,
  but failed in mid and small caps and rested on very small baskets.
- **The direct point-in-time pilot found no reliable edge either.** On 148
  names, 1,532 company-year rows (2014-2025), the best method was Greenwald EPV
  using the 5-year average EBIT margin: **+1.84** points mean yearly spread
  (t 0.82, 9 of 12 years; 90% bootstrap interval -1.69 to +5.40). The trough
  margin version earned +1.08 points (t 0.36). The 5y average version lost
  -1.07 points a year in 2014-2019 and won +3.84 in 2020-2025. The median of
  five fair-value ratios was **-1.91** points (t -0.71).
- **The saved panel cannot test exact Graham or exact Greenwald EPV.** Its
  `ey` field is **EBIT/EV**, not EPS/price. I therefore built a Graham-style
  proxy and EPV proxies for the panel, and tested true Graham Number and a
  simplified EPV in the point-in-time pilot. The direct fields were validated:
  direct EBIT/EV and book/market matched the panel values exactly in the pilot.
- **Practical read:** these tests do not support replacing the frozen score with
  a new fair-value method. They support using a conservative range of methods
  and quality checks as an input to research and forward testing, not as a
  proven return predictor.

## 1. Panel samples and test rule

| Panel | Rows | Names | Years | Test rule |
|---|---:|---:|---|---|
| Large cap (`data/panel.csv`) | 6,824 | 664 | 2010-2025 | Best fifth, equal weight, 1-year hold; 10 bp a side on names that change |
| Mid cap (`data/panel_mid.csv`) | 2,700 | 472 | 2012-2025 | Same |
| Small cap (`data/panel_sp600.csv`) | 3,265 | 414 | 2011-2025 | Same |

- The engine is the same one used by `tools/method_search.py` and
  `tools/factor_lab.py`: percentile ranks, best fifth, equal weight, yearly
  rebalance, name turnover cost of 20 bp round trip. A row missing any component
  is dropped, except the "broad" composites which need at least 6 of 8.
- Composite ranks are computed inside each year. A pooled rank across all years
  would let future cross-sections affect a current year's score. Single-signal
  tests are unchanged by this choice.
- "Spread" is the basket's yearly return minus the average member's return.
  The tables show the **mean yearly spread after costs** in points, plus the
  compounded spread where useful. A point is one percentage point.
- Uncertainty: 3,000 bootstrap draws of the yearly net spreads per method. The
  90% interval and probability that the mean is above zero are in the CSV.
- Multiple testing: 43 variants were tested per panel. `p_bonferroni` multiplies
  the one-sided normal p by 43. The minimum is 1.000.
- The existing frozen mix reproduces `reports/factor_lab.md`: large caps
  +3.04 mean / +2.52 compounded points, t 1.38, p 0.084. That confirms the new
  script uses the same arithmetic. The frozen mix is negative in mid-caps
  (-0.34 mean) and small caps (-0.44 mean) in this test.

**Do not treat these 43 variants as an independent search that can promote a
new rule.** Most are recombinations of the same 23 panel fields. The search in
`reports/decisions.md` is frozen, and any new test on the same panel is
exploratory. The forward paper record is the only allowed test for a new screen.

## 2. What the panel fields actually mean

The formulas below are from `tools/build_panel.py`. This matters because some
names used in the wider research do not match the saved field:

| Field | Exact panel definition | What it is not |
|---|---|---|
| `bm` | Stockholders' equity / market cap (book/market) | Not EV/IC |
| `ey` | **EBIT / enterprise value × 100** | **Not EPS/price**; not net earnings yield |
| `fcf_a` | (Operating cash flow − capex) / total assets | Not FCF yield; no enterprise value |
| `sy` | (Buybacks + common dividends) / market cap × 100 | Not dividend yield alone |
| `peg` | (Market cap / net income) / (net-income growth % × 100) | Missing when net income ≤0 or growth ≤2% |
| `gpa` | Gross profit / total assets | Not gross margin |
| `roa` | Net income / total assets | Not ROE |
| `roic` | EBIT / (equity + debt − cash) | No tax adjustment; not NOPAT/IC |
| `accruals` | (Net income − operating cash flow) / total assets | Lower is better |
| `fscore` | Piotroski F-score, 0-9 | Scaled to 9 when 6-8 checks exist |
| `altman` | Altman Z-score | Higher is safer |
| `ohlson` | Ohlson O-score | Lower is safer |
| `prox` | Price / highest close in prior 52 weeks | Higher is nearer the high |
| `noa` | (Assets − cash − liabilities + debt) / prior assets | Lower net operating assets is better |
| `asset_growth` | Year-over-year asset growth | Lower is better |

### The Graham condition check

Graham's Number is `sqrt(22.5 × EPS × BVPS)`. The buy test
`price <= Graham Number` is the same as `P/E × P/B <= 22.5`.

If `e` is **EPS/price as a fraction** and `b` is **book/market**, then
`P/E × P/B = 1/(e × b)`. So the condition is:

`1/(e × b) <= 22.5`  ⇔  `22.5 × e × b >= 1`.

Hand-check: 10% EPS yield (`e = 0.10`) and `b = 0.50` give
`22.5 × 0.10 × 0.50 = 1.125` (passes). A 5% EPS yield gives 0.5625 (fails).
This algebra is checked in `scratch/fv_backtest.py --check`.

**The saved panel's `ey` is not `e`.** It is EBIT/EV × 100. If you plug panel
`ey/100` into the formula, you test an EV/EBIT and P/B blend, not Graham's
Number. The panel also lacks current ratio, 10-year earnings and 20-year
dividend checks. I therefore did not label a panel test as "Graham Number".
The panel test named **"Graham-style proxy (B/M + EBIT/EV; NOT exact Graham
Number)"** is an equal-weight rank of those two fields. The exact Graham Number
is tested in the point-in-time pilot in section 4.

## 3. Panel test results

### 3.1 Large-cap top methods (after costs)

Sorted by mean yearly net spread. Full results for all 43 methods and all three
panels are in `backtest_panel_methods.csv`.

| Method | Coverage | Years | Mean net spread (pts) | Compounded (pts) | Years beaten | t | p one side | p ×43 | 2010-17 gross | 2018-25 gross |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Benchmark: App four-signal frozen mix | 57.8% | 16 | **+3.04** | +2.52 | 9/16 | +1.38 | 0.084 | 1.000 | +3.09 | +2.15 |
| Low net operating assets | 90.7% | 16 | +2.49 | +1.93 | 8/16 | +1.39 | 0.083 | 1.000 | +2.64 | +1.33 |
| 5y EPV proxy (5y EBIT/EV + 5y FCF/assets) | 60.1% | 14 | **+2.47** | +2.21 | 9/14 | **+1.80** | **0.036** | 1.000 | +2.33 | +2.22 |
| Graham-style proxy (B/M + EBIT/EV; NOT exact Graham Number) | 80.1% | 16 | +1.87 | +0.56 | 10/16 | +0.69 | 0.246 | 1.000 | +2.61 | -1.23 |
| 5y value + quality (5y EBIT/EV + 5y FCF/A + ROIC + F-score) | 58.9% | 14 | +1.84 | +1.78 | 8/14 | +1.41 | 0.079 | 1.000 | -0.25 | +3.48 |
| Quality value (B/M + ROIC + low accruals) | 79.8% | 16 | +1.71 | +1.04 | 8/16 | +0.86 | 0.194 | 1.000 | -0.70 | +2.98 |
| Low accruals | 99.9% | 16 | +1.69 | +1.25 | 10/16 | +0.97 | 0.167 | 1.000 | -0.24 | +2.94 |
| EBIT/EV yield (EPV-like) | 84.4% | 16 | +1.62 | +0.61 | 9/16 | +0.69 | 0.245 | 1.000 | +0.96 | +0.45 |
| Median composite: 4 fair-value methods (BM, EBIT/EV, FCF/A, SY) | 67.0% | 16 | +1.59 | +0.98 | 9/16 | +0.78 | 0.217 | 1.000 | +0.86 | +1.31 |
| Mean composite: value + quality (6 methods) | 66.7% | 16 | +1.56 | +1.22 | 12/16 | +1.07 | 0.142 | 1.000 | +0.57 | +2.05 |
| ROIC | 83.8% | 16 | +1.43 | +1.57 | 9/16 | +1.03 | 0.152 | 1.000 | +0.16 | +3.10 |

The 5y EPV proxy is the only large-cap method with p below 5% before correction.
It lost in mid-caps (-1.42 mean, t -0.48) and was only mildly positive in small
caps (+0.81, t +0.35). Its 90% bootstrap interval in large caps is +0.22 to
+4.56. That is not a robust result across sizes, and it does not survive the
43-test correction.

### 3.2 Same methods across all three panels

Mean net spread after costs, points a year. `cov` is coverage of panel rows.
`+ panels` counts how many of the three panels had a positive mean spread.

| Method | Large | Mid | Small | t (L/M/S) | cov L/M/S | + panels |
|---|---:|---:|---:|---:|---:|---:|
| Benchmark: App four-signal frozen mix | +3.04 | -0.34 | -0.44 | +1.38/-0.14/-0.21 | 58/62/54% | 1 |
| 5y EPV proxy (5y EBIT/EV + 5y FCF/assets) | +2.47 | -1.42 | +0.81 | +1.80/-0.48/+0.35 | 60/56/63% | 2 |
| Low accruals | +1.69 | +2.24 | +3.97 | +0.97/+0.83/+1.57 | 100/100/100% | **3** |
| Book/market (asset value) | +1.38 | +1.60 | +3.58 | +0.52/+0.66/+1.13 | 95/97/96% | **3** |
| Value + safety (B/M + Altman Z) | +1.10 | +1.05 | +3.12 | +0.58/+0.56/+1.33 | 74/73/64% | **3** |
| Broad median of 8 methods, at least 6 available | +0.75 | +1.09 | +2.19 | +0.56/+0.41/+1.26 | 89/95/94% | **3** |
| Mean composite: value + quality (6 methods) | +1.56 | +1.05 | +1.42 | +1.07/+0.56/+0.90 | 67/75/68% | **3** |
| 5y avg FCF/assets | +1.19 | +1.60 | +1.03 | +0.63/+0.64/+0.66 | 70/57/66% | **3** |
| Graham-style proxy (B/M + EBIT/EV) | +1.87 | +3.04 | +0.98 | +0.69/+1.26/+0.50 | 80/92/92% | **3** |
| Shareholder yield (cash returned) | +1.41 | +4.45 | -1.62 | +0.75/+1.59/-0.96 | 93/94/84% | 2 |
| Low PEG | -1.17 | +1.08 | +2.76 | -0.71/+0.37/+1.16 | 53/50/48% | 2 |
| Value + momentum (B/M + 12-1 momentum) | -1.75 | -2.09 | -2.91 | -1.25/-1.29/-1.58 | 94/96/93% | 0 |
| Value + near 52w high (B/M + prox) | -3.48 | -1.96 | -4.93 | -1.83/-1.02/-2.14 | 95/97/96% | 0 |
| Median composite: 4 fair-value methods | +1.59 | -0.21 | +0.38 | +0.78/-0.09/+0.18 | 67/76/69% | 2 |
| Mean composite: 4 fair-value methods | +1.15 | +0.13 | +0.26 | +0.54/+0.06/+0.14 | 67/76/69% | **3** |
| Broad mean of 8 methods, at least 6 available | +0.74 | +1.11 | +1.14 | +0.53/+0.47/+0.81 | 89/95/94% | **3** |

Read this table with care:

- Only 5 of 129 tests had a 90% bootstrap interval entirely above zero:
  large-cap 5y EPV proxy (+2.47, interval +0.22 to +4.56), mid-cap
  shareholder yield (+4.45, +0.52 to +9.38), mid-cap value + cash return
  (+3.70, +0.25 to +7.80), small-cap low accruals (+3.97, +0.05 to +8.00) and
  small-cap low asset growth (+3.94, +0.24 to +8.40). All five have uncorrected
  p of 0.036-0.067, which is 1.000 after 43 tests. They are also correlated
  with each other and with already-tested value/quality fields. Do not read
  them as proven.
- Low accruals and book/market were positive in all three universes, but the
  size of the edge moves with the universe. Low accruals earns +3.97 in small
  caps and +1.69 in large caps. Book/market earns +3.58 in small caps and +1.38
  in large caps. Cheapness in small caps is a different bet from large caps.
- Shareholder yield is the best mid-cap result (+4.45, t 1.59), but it is
  negative in small caps (-1.62). It does not carry over cleanly.
- Low PEG has poor coverage (48-53%) and a mixed record. It is positive in mid
  and small caps, negative in large caps. A method that cannot score half the
  list is hard to use as the main rule.
- Adding 12-1 momentum or 52-week-high proximity to book/market made results
  worse on these panels. This is a warning about rank composites: the overlay
  pulls the basket toward expensive winners, not toward safer cheap firms.
  A separate "avoid falling knives" rule could still help; this composite does
  not test that separately.
- **Mean vs median of several methods: no clear winner.**
  - 4 fair-value methods (B/M, EBIT/EV, FCF/assets, shareholder yield):
    median is better in large (+1.59 vs +1.15) and small (+0.38 vs +0.26),
    worse in mid (-0.21 vs +0.13).
  - 6 value + quality methods: mean is better in large (+1.56 vs +1.08), while
    median is better in mid (+1.83 vs +1.05) and small (+1.58 vs +1.42). The
    differences are small and neither version is statistically reliable.
  - Broad 8-method version with at least 6 available: median is better in
    large (+0.75 vs +0.74) and small (+2.19 vs +1.14), while mean is slightly
    better in mid (+1.11 vs +1.09). The earlier pooled-rank version made the
    median look stronger than it is. None of these rows is statistically
    significant after correction.

### 3.3 Value-trap diagnostics inside the cheapest fifth

Diagnostic only: gross 1-year returns, equal weight, no trading costs. "Cheap"
is the top fifth of the year by book/market or EBIT/EV. "High" and "low" split
the cheap names by F-score (>=7 vs <=4), positive vs non-positive 12-1 momentum,
or top vs bottom third of 52-week-high proximity. This is a small-sample
diagnostic, not a tradable strategy.

| Panel | Cheap by | Split | Years | High CAGR | Low CAGR | All cheap | Universe | High − low (pts/yr) | t | High beats low |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Large | B/M | F-score | 15 | 13.67% | 9.63% | 15.59% | 15.04% | +4.65 | +0.94 | 8/15 |
| Large | EBIT/EV | F-score | 12 | 19.90% | 10.65% | 19.50% | 16.71% | +7.89 | +1.06 | 9/12 |
| Large | B/M | 12-1 momentum | 16 | 11.67% | 12.23% | 14.90% | 14.70% | -2.66 | -0.64 | 9/16 |
| Large | B/M | near 52w high | 16 | 12.61% | 16.69% | 14.90% | 14.70% | -6.49 | -1.28 | 5/16 |
| Large | EBIT/EV | 12-1 momentum | 16 | 12.13% | 14.27% | 15.54% | 14.70% | -3.55 | -0.97 | 8/16 |
| Mid | B/M | F-score | 14 | 12.53% | 7.66% | 14.09% | 13.30% | +3.45 | +0.54 | 7/14 |
| Mid | EBIT/EV | F-score | 11 | 11.98% | 16.98% | 16.77% | 15.48% | -5.40 | -1.11 | 4/11 |
| Mid | B/M | 12-1 momentum | 14 | 14.32% | 12.16% | 14.09% | 13.30% | +1.02 | +0.33 | 6/14 |
| Mid | B/M | near 52w high | 14 | 14.43% | 12.11% | 14.09% | 13.30% | -0.28 | -0.05 | 8/14 |
| Mid | EBIT/EV | 12-1 momentum | 14 | 13.59% | 13.33% | 14.65% | 13.30% | -2.01 | -0.36 | 8/14 |
| Small | B/M | F-score | 14 | 20.85% | 24.51% | 20.69% | 18.01% | -5.04 | -0.57 | 5/14 |
| Small | EBIT/EV | F-score | 15 | 18.83% | 18.00% | 17.07% | 17.01% | -0.32 | -0.06 | 8/15 |
| Small | B/M | 12-1 momentum | 14 | 20.22% | 20.08% | 20.69% | 18.01% | -2.28 | -0.51 | 7/14 |
| Small | B/M | near 52w high | 15 | 14.32% | 26.23% | 19.32% | 17.01% | -16.24 | -1.68 | 7/15 |
| Small | EBIT/EV | 12-1 momentum | 13 | 16.17% | 17.57% | 17.13% | 17.45% | -2.71 | -0.66 | 5/13 |

What this says:

- **F-score helped cheap large caps in this diagnostic, not cheap small caps.**
  Large cheap B/M with F-score >=7 earned 13.67% vs 15.59% for all cheap B/M
  and 9.63% for low F-score. Note that 13.67 is **below** all-cheap 15.59: the
  high-F group beat the low-F group, but did not beat the average cheap stock
  or the 15.04% universe. The high-F basket beat the universe in 7 of 15 years.
  For cheap EBIT/EV it was 19.90% vs 19.50% all-cheap, and the high-F group beat
  the universe in 8 of 12 years. Samples were 28 high-F names a year in large
  B/M but only 4.9 in small B/M.
- **Momentum inside cheap was mixed or negative.** High 12-1 momentum did not
  beat low momentum in large or small caps. Near-52w-high high names did worse
  than low names in large and small caps.
- **Small-cap F-score result is noisy.** The high-F basket averaged only about
  5 names a year. Do not build a rule on it.

### 3.4 Limitations of the panel tests

1. **Not point-in-time.** The saved panel comes from company facts and HF
   facts. Restatements can leak into prior years. The project's own
   `reports/lookahead.md` says the current panel can mix periods for some
   companies. The freeze forbids rebuilding the panel for a new signal search.
2. **Proxies, not exact formulas.** The panel has no D&A, maintenance capex,
   revenue level, normalized margin, tax rate, WACC, beta, sector median or
   analyst dispersion. Exact Greenwald EPV, exact DCF, sector-relative P/E,
   REIT FFO/AFFO/NAV and bank residual income cannot be built from it.
3. **Only 16 years (14-15 years for mid/small).** Yearly t-stats have low power.
   One or two extreme years (2020 rebound, 2022 drawdown) move the mean.
4. **Repeated combinations.** Many of the 43 methods are correlated transforms
   of the same 23 signals. A 43-test correction is already generous; the true
   number of effectively independent tries is much lower than 43 but still
   above one. No result survives.
5. **Costs are thin.** Ten basis points a side is a large-cap spread. Small-cap
   and mid-cap trading costs, market impact and taxes are higher. The small-cap
   numbers are therefore optimistic.
6. **Survivorship is only partly fixed.** The panel includes delisted members
   where prices exist, but gaps remain. Reports on the same data warn that
   missing delisted names can flatter results.
7. **The mean spread and compounded spread can differ.** A few big years can
   lift the mean while compounded return is smaller. Both are in the CSV.
8. **A positive result in one universe is not a rule.** The freeze requires a
   new point-in-time sample or two years of forward record before promoting a
   new signal. These results do not meet either condition.

## 4. Direct point-in-time pilot

### 4.1 Design

- **Sample:** 150 tickers chosen at random from S&P 500 panel tickers with at
  least 6 panel rows in 2014-2025, with a saved price series. 1,547 company-year
  rows were prepared; 15 had no usable share count and were dropped. Final:
  **1,532 rows, 148 tickers, 2014-2025**.
- **Point-in-time facts:** `tools/facts_sources.annual_facts(cik, fiscal_year,
  asof=1 July of panel year)` returns values from HF facts and SEC companyfacts
  filed on or before the cutoff. Panel row Y uses fiscal year Y-1. I fetched
  fiscal years Y-1 through Y-5 for each row to compute 5-year averages.
- **Price:** split-adjusted daily close on the first trading day on or before
  1 July, from the saved `cache/daily_*` / `tiingo2_*` / `wiki_*` files, with
  the membership end date used to cut off a reused ticker.
- **Shares:** the latest filed share count, adjusted to today's split basis with
  `tools/shares_basis.adjusted_shares` so per-share values match the
  split-adjusted price.
- **Validation:** direct book/market and direct EBIT/EV matched the panel's
  `bm` and `ey` fields with median absolute difference **0.0000** and
  correlation **1.000** on 1,443 and 1,320 overlapping rows. The forward returns
  matched the panel exactly (correlation 1.000, median absolute difference 0).
  So the extraction reproduces the saved panel. This is a check on data, not a
  claim that the fundamentals are free of restatement bias.
- **Return test:** top fifth by signal, equal weight, 1-year hold, 10 bp a side
  on names that change, versus the average member of the pilot rows that year.
  Minimum 5 holdings per year; all 12 years passed. Bootstrap 3,000 draws.
  First half is 2014-2019, second half is 2020-2025 (6 and 6 years).
- **Coverage:** 1,532 rows have book/market; 86% have EBIT/EV; 88% have Graham
  Number; 69% have 5y EPV; 58% have trough-margin EPV; 78-80% have DCF; 85%
  have residual income; 78% have 12× EBIT; 85.5% have at least 3 of the 5
  methods for the composites. The average row has 3.98 usable methods.

### 4.2 The formulas tested

| Method | Formula and fixed inputs | Limits of this test |
|---|---|---|
| Graham Number | `sqrt(22.5 × EPS × BVPS)`; EPS = net income / adjusted shares; BVPS = equity / adjusted shares. Signal = fair value / price. | Uses current EPS, not 10-year average; no current ratio/20-year dividend tests here. Separate defensive pass adds P/E<=15, P/B<=1.5, P/E×P/B<=22.5, current ratio>=2 (and misses the 10-year/20-year rules). |
| Graham defensive pass | All four numeric checks above. | Only 2.9 names a year passed; not enough for a robust test. |
| Net-net (NCAV) | `(current assets − total liabilities) / shares`; signal = NCAV per share / price. Pass if price <= 2/3 of NCAV per share. | Only 1 name a year passed on average; strict Graham NCAV uses current liabilities and preferred stock adjustments that this test does not make. |
| Greenwald EPV, base | Normalized EBIT = 5-year average EBIT/revenue margin × current revenue. NOPAT = normalized EBIT × (1 − 5-year average tax rate). Equity EPV = NOPAT / r + cash − debt. r = 9.5%. Per share / adjusted shares. | **Simplified:** D&A is not in the facts layer, so maintenance capex is assumed equal to D&A. No growth-capex method. Fixed r, not CAPM/WACC. No operating leases or minority interest adjustments. All sectors mixed, including banks/REITs where EBIT/EV and EPV need different definitions. |
| Greenwald EPV, trough | Same as base, but use the lowest EBIT margin in the 5-year window instead of the average. | Same limits. A trough margin can be negative, so many rows get no usable positive value. |
| DCF, current FCF | FCF = operating cash flow − capex. Growth = revenue CAGR over the available 5-year window, capped at -5% to +15%. 5 explicit years, then terminal growth 2.5%; discount rate 9.5%. FCF<=0 gets no value. | Fixed discount rate and terminal growth; single growth path; no Monte Carlo; capex is total capex, not maintenance capex; ignores working-capital swings. |
| DCF, 5y average FCF | Same as above using the 5-year average FCF (at least 3 annual values). | Smooths cyclical FCF; still fixed r/g and same limits. |
| Residual income | `BVPS + (ROE_avg − r) × BVPS / (r − g)`. ROE_avg = 5-year average net income/equity. r = 9.5%, g = 2.5%. | Single-stage; assumes ROE persists; not bank-specific; needs positive equity. |
| 12× EBIT fair value | `(12 × current EBIT − debt + cash) / adjusted shares`; signal = fair value / price. | Fixed 12× multiple, not sector-relative; EV/EBIT is weak for financials. Carlisle's Acquirer's Multiple uses operating earnings and a 30-stock portfolio; this is a simple stand-in. |
| Ensemble of 5 methods | For each row, take the median, mean or 25th percentile of the five fair-value/price ratios (Graham, EPV, DCF current, residual income, 12× EBIT), requiring at least 3 positive usable ratios. | The "app median" idea in a cleaner form; no analyst target, no sector P/E, no Graham floor. |

All ratios are set to missing when fair value/price is <=0 or >20. That drops
extreme data errors. It does not change the top-fifth idea because ranks only
care about order, but it does remove absurd tail values from the median.

### 4.3 Results

Mean net spread after costs, points a year. All 12 methods and all columns are
in `backtest_pit_methods.csv`.

| Method | Coverage | Obs | Mean net spread (pts) | Compounded (pts) | Years beaten | t | p one side | 90% bootstrap CI | 2014-19 gross | 2020-25 gross |
|---|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|
| Greenwald EPV (5y avg margin, simplified) / price | 68.9% | 1,055 | **+1.84** | +1.56 | 9/12 | +0.82 | 0.207 | -1.69 to +5.40 | -1.07 | +3.84 |
| Greenwald EPV (trough margin) / price | 58.3% | 893 | +1.08 | +0.59 | 8/12 | +0.36 | 0.358 | -3.51 to +5.68 | -2.05 | +3.06 |
| Direct book/market | 100.0% | 1,532 | +0.94 | +0.46 | 5/12 | +0.32 | 0.376 | -3.65 to +5.53 | -4.52 | +4.86 |
| 12× EBIT fair value / price | 78.1% | 1,197 | +0.75 | +0.29 | 6/12 | +0.26 | 0.398 | -3.73 to +5.37 | -3.09 | +3.25 |
| Direct EBIT/EV yield | 86.2% | 1,321 | +0.10 | -0.27 | 6/12 | +0.04 | 0.485 | -3.93 to +4.23 | -2.56 | +1.68 |
| Graham Number / price | 88.0% | 1,348 | -0.34 | -0.90 | 5/12 | -0.11 | 0.543 | -5.33 to +4.54 | -4.76 | +2.39 |
| DCF (5y avg FCF) / price | 80.5% | 1,233 | -0.61 | -0.89 | 6/12 | -0.27 | 0.606 | -4.05 to +3.19 | -3.45 | +1.41 |
| Mean of 5 fair-value ratios | 85.5% | 1,310 | -0.96 | -1.34 | 6/12 | -0.36 | 0.641 | -5.17 to +3.25 | -5.12 | +2.34 |
| 25th percentile of 5 fair-value ratios | 85.5% | 1,310 | -0.97 | -1.30 | 6/12 | -0.39 | 0.654 | -4.72 to +2.91 | -4.42 | +1.41 |
| DCF (current FCF) / price | 78.3% | 1,200 | -1.37 | -1.84 | 6/12 | -0.46 | 0.678 | -5.75 to +3.49 | -6.42 | +2.27 |
| Median of 5 fair-value ratios | 85.5% | 1,310 | **-1.91** | -2.32 | 4/12 | -0.71 | 0.761 | -6.12 to +2.49 | -4.58 | -0.31 |
| Residual income (5y avg ROE) / price | 84.9% | 1,301 | -2.05 | -2.47 | 4/12 | -0.72 | 0.765 | -6.14 to +2.67 | -5.42 | +0.07 |

Key reads:

- **No method is statistically significant.** Every 90% bootstrap interval
  includes zero. All p values are above 0.20. With 12 methods, none would
  survive a correction even before the extra variant choices.
- **The period split is the main pattern.** Nearly every method lost in
  2014-2019 and earned positive spreads in 2020-2025. That is one regime shift,
  not a stable edge. The 2014-2019 stretch was a strong large-growth market
  where cheap stocks lagged; 2020-2025 included value rebounds.
- **The median of methods did not work in this pilot.** The app's median idea
  produced a negative top-fifth spread (-1.91 points, t -0.71). The 25th
  percentile (more conservative) was also negative (-0.97). This pilot does not
  prove the median idea is wrong: the sample is 148 names, the methods are
  simplified, and many rows have only 3-4 usable methods. It does show that
  "median of fair value estimates" is not a magic return signal by itself.
- **EPV did best, using the 5-year average margin** (+1.84 points, t 0.82), and
  its coverage is 69%. Its result is driven by the 2020-2025 half.
- **What methods say about price levels:** median fair value/price ratios were
  below 1 for every method. Among rows with a usable value, the share saying
  fair value was above price was: EPV 13.6% (median ratio 0.43), trough EPV
  6.3% (0.31), Graham 26.5% (0.63), DCF current 46.4% (0.93), DCF 5y avg 38.0%
  (0.82), residual income 23.1% (0.60), 12× EBIT 32.2% (0.68), median of 5
  24.3% (0.63), 25th percentile 15.1% (0.50). These are conservative
  fixed-assumption estimates over a period when many S&P 500 stocks traded
  above simple fair-value math. Do not read the low medians as proof that every
  stock was overvalued; they show the methods are strict, especially no-growth
  EPV and fixed 9.5% DCF.

### 4.4 Pass screens (not top-fifth)

| Screen | Years with names | Avg names a year | Mean spread vs pilot average (pts) | t | Years beaten |
|---|---:|---:|---:|---:|---:|
| Graham defensive numeric screen | 9 | 2.9 | +14.46 | +1.78 | 7/9 |
| Net-net (price <= 2/3 NCAV) | 6 | 1.0 | +4.77 | +0.54 | 4/6 |
| EPV above price | 12 | 12.0 | -1.61 | -0.49 | 7/12 |
| Median of 5 methods above price | 12 | 26.5 | -1.61 | -0.67 | 4/12 |

The Graham defensive screen has a big point estimate because it held only about
3 names a year for 9 years. That is far too small to trust, and it has no
costs. The net-net screen averaged 1 name a year. The two "above fair value"
screens were negative.

### 4.5 Limitations of the point-in-time pilot

1. **Small sample.** 148 tickers and 1,532 rows is about 22% of the large-cap
   panel. The top fifth holds 15-25 names a year. The standard errors are wide.
2. **Still not pure as-first-reported.** `annual_facts` uses facts filed before
   the cutoff, but an amended or restated prior year filed before the cutoff is
   allowed. It does not reconstruct the exact first 10-K as filed. A 10-year
   prior average can use later restatements filed before the current cutoff.
3. **The sample is not sector-balanced and has no bank/REIT models.** It is a
   random sample of S&P 500 names from 2014-2025. Financials and REITs get the
   same EPV/DCF/EV/EBIT rules as everyone else. Those rules fit them poorly.
   Asset-class-specific methods (FFO/AFFO/NAV for REITs, residual income/TBV
   for banks) are in the sibling research, not in this pilot.
4. **Simplified EPV.** D&A is missing from the facts layer used here, so
   maintenance capex is assumed equal to D&A. Greenwald's growth-capex method
   can change value materially. The BBY example earlier showed a range of about
   $60-$81 a share depending on WACC and maintenance capex. This pilot fixes
   r = 9.5% and has no WACC estimate.
5. **No analyst target or sector-relative multiple.** The pilot cannot test the
   analyst target method or live sector median P/E. It tests fixed 12× EBIT
   instead. The original 5-method ensemble is therefore not the app's full
   method list.
6. **Selection condition.** Tickers needed at least 6 panel rows in 2014-2025
   and a saved price series. That excludes some delisted names and can flatter
   results relative to a truly investable universe.
7. **Costs only in the top-fifth tests.** The pass-screen and value-trap tables
   are gross. Ten bp a side is already low for smaller names.
8. **One period split.** The 2014-2019 vs 2020-2025 split is a simple balanced
   6/6 split fixed before the run. It was not pre-registered as a hypothesis
   test. It is descriptive.

## 5. What I recommend for the next step

1. **Do not change the frozen score or buy-zone rule from these results.**
   None of the methods clears the statistical bar, and the panel is not
   point-in-time.
2. **Keep the median/range idea, but label it as a valuation range.** The
   evidence supports showing several methods and a conservative end
   (25th percentile) as context. It does not support using a point fair value
   as a buy trigger without quality and expectation checks.
3. **For forward paper testing only, log candidate valuation overlays:**
   broad median of 8 methods, EPV with normalized/trough margin, and
   book/market + low accruals + safety. Record them beside the frozen mix, not
   in place of it. After two years, compare them on the same forward dates.
4. **Build a true sector-specific test next:** REIT FFO/AFFO/NAV and bank
   residual income/ROTCE on the current facts cache, with sector medians. The
   one-size-fits-all panel cannot answer those asset classes.
5. **Use the direct pilot as a data pipeline, not a verdict.** The extraction
   matched panel book/market and EBIT/EV exactly, so it can be extended to more
   tickers, all 664 names, sector splits, and proper 5-year normalized EPV once
   D&A tags are added.

## 6. Reproduce

```bash
.venv/bin/python scratch/fv_backtest.py --check
.venv/bin/python scratch/fv_backtest.py --panels
.venv/bin/python scratch/fv_backtest.py --pit --pit-tickers 150 --pit-years 2014 2025 --pit-workers 2
```

Note: `--pit-workers 4` broke the worker pool in this sandbox (process
terminated); 2 workers completed in about 2-3 minutes. Results are deterministic
given the seed. The full run log is `backtest_pit_run.log`.
