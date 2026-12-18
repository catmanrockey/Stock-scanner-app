# Asset-class fair-value signal backtest: REITs, banks, insurers

Date: 2026-12-18. Research only. No app, score, weight, buy-zone rule, frozen
report, panel, or existing file was changed.

## Bottom line

- **Banks:** a residual-income value/price signal and a four-method composite
  showed a positive one-year spread in this sample. The residual-income signal
  earned **+5.80 points a year after costs** (t 3.66, 13 of 16 years, 90%
  bootstrap interval +3.41 to +8.40). The four-method composite earned **+4.85
  points** (t 2.83, 12 of 16 years). See the caveats below: the universe is
  today's names only, and the result is weaker in large banks.
- **Insurers:** the composite was positive (**+3.56 points**, t 1.07) but not
  statistically reliable. Book/market alone was near zero.
- **REITs:** none of the simple signals had a reliable edge. Book/market (an
  accounting-value proxy, not a true NAV), FFO yield, dividend yield and their
  composite all had confidence intervals that include zero.
- **Do not treat this as a new rule.** These are exploratory tests on a
  survivorship-biased, current-name sample. They are evidence for a
  forward-test list, not proof that any method should replace the frozen mix.

## Data and method

- Universe: `data/whole_market_scan.csv.gz`, common rows only (preferred and
  secondary tickers dropped), matched to `cache/facts_<CIK>.json` and to a
  saved split-adjusted price file (`cache/daily_*.csv` or
  `cache/tiingo2_*.csv`).
- Sample: **129 tickers** and **1,773 company-year rows**, cut-off 1 July for
  2010-2025. Forward return: adjusted close at cut-off to the same date one year
  later.
- Groups: 66 REIT, 45 bank and 42 insurer tickers had facts and price history.
  After requiring usable annual rows, the final sample has **59 REIT, 34 bank
  and 36 insurer tickers** (129 total). Not all have an observation every year.
- The REIT group includes 4 mortgage REITs (ADAM, ARR, AGNC, BXMT) and one other
  real-estate name (JOE). It is not a pure equity-REIT group. Common equity
  excludes preferred stock in all groups.

| Year | REITs | Banks | Insurers |
|---|---:|---:|---:|
| 2010 | 8 | 10 | 17 |
| 2011 | 32 | 20 | 30 |
| 2012 | 43 | 33 | 31 |
| 2013 | 47 | 33 | 31 |
| 2014 | 49 | 33 | 32 |
| 2015 | 49 | 34 | 32 |
| 2016 | 51 | 34 | 32 |
| 2017 | 53 | 34 | 31 |
| 2018 | 53 | 34 | 32 |
| 2019 | 54 | 34 | 33 |
| 2020 | 54 | 34 | 32 |
| 2021 | 55 | 34 | 32 |
| 2022 | 57 | 33 | 32 |
| 2023 | 57 | 33 | 33 |
| 2024 | 57 | 34 | 33 |
| 2025 | 56 | 34 | 34 |

### Point-in-time rules

- Fundamentals come from annual 10-K facts with a **`filed` date on or before
  1 July**. A later restatement filed before the cut-off can still be used, so
  this is not pure as-first-reported.
- The latest annual period ending on or before the cut-off is used (usually the
  prior fiscal year).
- Prices are split-adjusted. Share counts are adjusted to today's split basis
  with `tools/shares_basis.py` before market value and per-share ratios.
- Test rule: rank the signal each year, buy the **cheapest fifth** (at least two
  names, since a year needs 8 names to be tested), hold one year, equal weight. Compare with the average member that year.
  Subtract **10 bp a side** on names that change. Spreads are in percentage
  points a year. Bootstrap uses 3,000 draws (seed 7).

### Formulas

**Equity REITs**

- FFO proxy = common net income + D&A + real-estate impairment − gains on
  property sales. FFO yield = FFO / market value of equity. Higher = cheaper.
- Book/market = common equity / market value. Used as an accounting-value proxy
  for NAV (a low bar; true NAV needs property NOI and cap rates).
- Dividend yield = common dividends paid / market value.
- Composite = average percentile rank of FFO yield, book/market and dividend
  yield (at least two available).

**Banks and insurers**

- Book/market = common equity / market value.
- Tangible book/market = (common equity − goodwill − intangibles) / market
  value.
- Earnings yield = common net income / market value.
- Residual-income value: 10-year faded model.
  - Start with book value per share `B0`. ROE fades linearly to the 9.5% cost
    of equity over ten years.
  - Each year adds `(ROE_t − 9.5%) × B_{t−1} / 1.095^t` to value.
  - Book value grows at `ROE_t × (1 − payout)`. Payout = dividends / net income
    (clipped 0-95%), else 40%.
  - Signal = value / price. Higher = cheaper.
- Composite = average percentile rank of B/M, TB/M, residual-income value/price
  and E/P (at least two available).

The 9.5% cost of equity, 2.5% long-run growth/fade and payout rule are fixed
assumptions. They are not a bank-specific or insurer-specific cost of capital.

## Results

### Main table

| Group | Method (higher = cheaper) | Years | Mean net spread (pts/yr) | Compounded (pts) | Years beaten | t | 90% bootstrap interval | 2010-17? (first half) | Second half | Turnover |
|---|---|---:|---:|---:|---:|---:|---|---:|---:|---:|
| Bank | Residual-income value/price | 16 | **+5.80** | +139.9 | 13/16 | **3.66** | +3.41 to +8.40 | +4.76 | +6.84 | 46% |
| Bank | Composite: B/M + TB/M + RI + E/P | 16 | **+4.85** | +106.7 | 12/16 | **2.83** | +2.22 to +7.74 | +5.48 | +4.21 | 45% |
| Bank | Book/market | 16 | +4.19 | +84.8 | 10/16 | 2.12 | +1.15 to +7.41 | +3.93 | +4.45 | 36% |
| Bank | Tangible book/market | 16 | +3.22 | +60.9 | 11/16 | 1.94 | +0.64 to +5.94 | +2.94 | +3.49 | 38% |
| Bank | Earnings yield | 16 | +3.20 | +62.6 | 10/16 | 2.55 | +1.29 to +5.31 | +3.88 | +2.51 | 62% |
| Insurer | Composite: B/M + RI + E/P | 16 | +3.56 | +55.8 | 8/16 | 1.07 | -1.33 to +9.30 | +2.66 | +4.46 | 42% |
| Insurer | Residual-income value/price | 16 | +2.91 | +37.7 | 8/16 | 0.81 | -2.41 to +8.97 | +3.69 | +2.13 | 40% |
| Insurer | Earnings yield | 16 | +1.86 | +20.8 | 6/16 | 0.58 | -2.75 to +7.40 | +1.19 | +2.54 | 51% |
| Insurer | Book/market | 16 | +0.46 | -5.5 | 7/16 | 0.14 | -4.53 to +6.36 | +1.70 | -0.77 | 28% |
| REIT | Composite: FFO + B/M + dividend | 16 | +0.76 | +8.6 | 7/16 | 0.42 | -2.03 to +3.70 | +1.84 | -0.32 | 33% |
| REIT | Book/market (accounting NAV proxy) | 16 | +0.70 | +6.7 | 8/16 | 0.35 | -2.37 to +4.00 | +0.74 | +0.67 | 29% |
| REIT | FFO yield | 16 | +0.39 | +1.6 | 8/16 | 0.20 | -2.65 to +3.65 | -0.04 | +0.82 | 48% |
| REIT | Dividend yield | 15 | +0.02 | -3.2 | 8/15 | 0.01 | -2.83 to +2.86 | -1.35 | +1.22 | 31% |

The halves in the table are 2010-2017 and 2018-2025 (8 years each, except the
dividend-yield row with 15 years). The first-half/second-half numbers are mean
net spreads in points.

### Bank robustness

| Variant | Method | Years | Mean net spread (pts) | t | Years beaten |
|---|---|---:|---:|---:|---:|
| Base | Residual-income value/price | 16 | +5.80 | 3.66 | 13/16 |
| Exclude 2020 | Residual-income value/price | 15 | +5.04 | 3.38 | 12/15 |
| Winsorize forward returns at ±100% | Residual-income value/price | 16 | +5.42 | 3.76 | 13/16 |
| Winsorize forward returns at ±50% | Residual-income value/price | 16 | +3.00 | 3.17 | 13/16 |
| Market cap >= $300m | Residual-income value/price | 16 | +4.52 | 1.80 | 10/16 |
| Market cap >= $1b | Residual-income value/price | 16 | +4.03 | 1.28 | 10/16 |
| Minimum 15 names (2011+) | Residual-income value/price | 15 | +5.89 | 3.48 | 12/15 |
| Cap-weighted basket | Residual-income value/price | 16 | +3.18 | 0.68 | 11/16 |
| Base | Composite (4 methods) | 16 | +4.85 | 2.83 | 12/16 |
| Market cap >= $300m | Composite (4 methods) | 16 | +3.91 | 1.52 | 10/16 |
| Market cap >= $1b | Composite (4 methods) | 16 | +3.37 | 1.25 | 10/16 |
| Cap-weighted basket | Composite (4 methods) | 16 | +2.57 | 0.58 | 11/16 |

What the robustness says:

- The bank result is **not only one year**. Removing 2020 leaves +5.04 points
  and t 3.38.
- It does **not survive well in large banks or cap-weighted baskets**. Requiring
  market value >= $1b cuts the t-stat to 1.28; a cap-weighted basket cuts it to
  0.68. The equal-weight edge is concentrated in smaller banks that the current
  scan includes. That could be a real small-bank value effect, or a
  survivorship/liquidity artifact. This sample cannot tell.
- Winsorizing at ±50% still leaves +3.00 points (t 3.17), so a few huge
  rebounds are not the whole result.

### Hand checks

Rows below are the observation used for the 1 July 2025 cut-off (usually
fiscal 2024, filed before July 2025):

| Ticker | Price on cut-off | Equity/share | FFO/share (proxy) | P/FFO | Residual-income value/share |
|---|---:|---:|---:|---:|---:|
| O (Realty Income) | $53.53 | $43.57 | $3.98 | 13.4x | n/a for REIT |
| SPG (Simon Property) | $153.61 | $8.90 | $11.14 | 13.8x | n/a for REIT |
| JPM (JPMorgan) | $282.18 | $116.13 | n/a | n/a | $156.11 |
| CB (Chubb) | $286.17 | $159.89 | n/a | n/a | $193.91 |

The O and SPG FFO proxies are close to the FY2024/2025 numbers in the sibling
cross-section report (for example, O's current FFO proxy is $4.08/share in that
report). JPM and CB show that the fixed 9.5% cost of equity and ten-year ROE
fade produce values well below their July 2025 prices. That is a model output,
not a claim that the market price is wrong.

## Limitations

1. **Survivorship bias.** The universe is today's scan names with saved facts
   and prices. Banks or REITs that failed or left the market are missing. This
   flatters a cheapness strategy if losers are excluded.
2. **Small samples.** 34 banks, 36 insurers, 59 REITs, and only 8-10 names in
   2010. Top-fifth baskets hold 2-7 names a year. Standard errors are wide even
   when the t-stat looks high.
3. **Multiple testing.** 13 group-method rows were tested here, plus variants.
   The bank residual-income p-value (0.00013) is still small after multiplying
   by 13 (about 0.0017), but the search was not pre-registered and the robustness
   variants add more tries. Treat it as a candidate for forward testing, not a
   proven factor. The earlier panel search
   in `reports/decisions.md` already warns that repeated searches overfit.
4. **Facts are not pure as-first-reported.** A fact is used only if filed on or
   before the cut-off, but a prior-year restatement filed before the cut-off can
   enter the calculation.
5. **REIT FFO is a proxy, not Nareit FFO or company AFFO.** We add back D&A and
   real-estate impairments and subtract property gains. Joint ventures,
   straight-line rent, recurring capex and company-specific adjustments are
   missing. The book/market signal uses accounting equity, which is cost-based
   and far below a property-market NAV. The REIT test therefore does **not**
   test a true NAV or AFFO yield; the sibling cross-section report tests those
   on current data.
6. **Bank/insurer residual income is simplified.** Fixed 9.5% cost of equity,
   linear ten-year fade, actual payout clipped at 95%, no AOCI or credit-cycle
   adjustment, no tangible-book variant in the residual-income formula (that is
   tested separately as TB/M). It is not a regulatory-capital or stress-test
   model.
7. **Costs are thin.** Ten basis points a side is optimistic for small banks and
   REITs. Taxes, bid-ask spreads and market impact are not modeled.
8. **No sector-neutral or quality filter.** Cheap banks can be cheap because of
   credit risk. This test does not control for asset quality, loan-loss reserves,
   capital ratios or profitability trends.

## Files

- Script: `scratch/fv_assetclass_backtest.py`
- Rows: `reports/fair_value_research/acbt_rows.csv`
- Method summary: `reports/fair_value_research/acbt_methods.csv`
- Yearly results: `reports/fair_value_research/acbt_yearly.csv`
- Bank robustness: `reports/fair_value_research/acbt_robustness.csv`

## Reproduce

```bash
.venv/bin/python scratch/fv_assetclass_backtest.py --check
.venv/bin/python scratch/fv_assetclass_backtest.py
```
