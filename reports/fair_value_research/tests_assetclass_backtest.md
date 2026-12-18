# Asset-class fair-value signal backtest: REITs, banks, insurers

Date: 2026-12-18. Research only. No app, score, weight, buy-zone rule, frozen
report or panel was changed.

Script: `scratch/fv_assetclass_backtest.py`. Self-check: `.venv/bin/python
scratch/fv_assetclass_backtest.py --check`.

## Bottom line

- **No asset-class signal is reliable after the data fixes.** In this
  survivorship-biased sample, bank residual income earned **+2.60 points a year
  after costs** (t 1.25, p 0.105, 9 of 16 years, 90% bootstrap interval -0.66
  to +5.96). The bank four-method composite earned **+3.11 points** (t 1.34,
  p 0.091, 10 of 16 years).
- **Bank earnings yield is the only raw p value below 0.05:** +3.10 points,
  t 1.83, p 0.034, 12 of 16 years, CI +0.43 to +5.92. It does not clear a
  multiple-testing correction across three groups and four methods.
- **Insurers:** earnings yield +2.40 points (t 0.90); composite +0.57
  (t 0.18). Not reliable.
- **REITs:** none reliable. FFO yield **-2.66 points** (t -1.17); book/market
  -0.57 (t -0.23); composite -0.74 (t -0.26); dividend yield +0.34 (t 0.11).
- **Do not treat this as a new rule.** These are exploratory tests on a
  current-name sample. They are not proof that any method should replace the
  frozen mix.

## Data and method

- Universe: `data/whole_market_scan.csv.gz`, common rows only, matched to SEC
  facts in `cache/facts_<CIK>.json`. Prices come from
  `acbt_prices.csv` (2,135 rows): Yahoo split-adjusted closes, no dividends.
- Sample: **130 tickers** and **1,654 company-year rows**, cut-off 1 July for
  2010-2025. Forward return: split-adjusted close at cut-off to the same date
  one year later. Returns exclude dividends.
- Groups: **55 equity REITs, 43 banks, 32 insurers**. Mortgage REITs and mixed
  financial/real-estate names are excluded by the SIC sector map. Not all names
  have an observation every year.

| Year | REITs | Banks | Insurers |
|---|---:|---:|---:|
| 2010 | 8 | 10 | 11 |
| 2011 | 28 | 19 | 21 |
| 2012 | 34 | 32 | 22 |
| 2013 | 38 | 33 | 24 |
| 2014 | 42 | 34 | 26 |
| 2015 | 43 | 33 | 26 |
| 2016 | 45 | 36 | 27 |
| 2017 | 45 | 37 | 28 |
| 2018 | 44 | 38 | 29 |
| 2019 | 45 | 39 | 29 |
| 2020 | 48 | 39 | 29 |
| 2021 | 49 | 41 | 30 |
| 2022 | 50 | 40 | 30 |
| 2023 | 51 | 40 | 31 |
| 2024 | 51 | 43 | 31 |
| 2025 | 51 | 43 | 31 |

### Point-in-time and data rules

- Fundamentals come from annual 10-K facts with a `filed` date on or before
  1 July. A restatement filed before the cut-off can still be used; this is not
  pure as-first-reported.
- Latest annual period ending on or before the cut-off is used. Statistical
  rows more than **547 days** old are dropped (`max age 550` rule).
- Share counts are today's split-adjusted shares for market value and per-share
  ratios. A sanity check drops share counts that moved unreasonably against the
  prior year; BRK-B uses its multiclass share total.
- Guards: positive market cap (minimum about $40m after filters), B/M <= 10,
  dividend yield <= 100%, price > 0, shares between 100k and 50b, and positive
  common equity where needed.
- Test rule: rank the signal each year, buy the **cheapest fifth** (at least two
  names; a year needs at least 8 names), hold one year, equal weight. Compare
  with the average member that year. Subtract **10 bp a side** on names that
  change. Spreads are in percentage points a year. Bootstrap uses 3,000 draws
  (seed 7).

### Formulas

**Equity REITs**

- FFO proxy = common net income + D&A + real-estate impairment - gains on
  property sales. FFO yield = FFO / market value of equity. Higher = cheaper.
- Book/market = common equity / market value. This is an accounting-value
  proxy for NAV, a low bar. True NAV needs property NOI and cap rates.
- Dividend yield = **common dividends paid** / market value. Preferred
  dividends are excluded.
- Composite = average percentile rank of FFO yield, book/market and dividend
  yield (at least two available).

**Banks and insurers**

- Book/market = common equity / market value. Tangible book/market = (common
  equity - goodwill - intangibles) / market value.
- Earnings yield = common net income / market value.
- Residual-income value: 10-year fade.
  - Start with book value per share `B0`. ROE fades linearly to the 9.5% cost
    of equity over ten years.
  - Each year adds `(ROE_t - 9.5%) x B_{t-1} / 1.095^t` to value.
  - Book value grows at `ROE_t x (1 - payout)`. Payout = common dividends /
    common net income (clipped 0-95%), else 40%. ROE is not capped in this
    backtest; extreme tiny-book ROEs are controlled by the market-cap,
    share-count and positive-equity guards.
  - Signal = value / price. Higher = cheaper.
- Composite = average percentile rank of B/M, TB/M, RI value/price and E/P (at
  least two available). Preferred stock is excluded from common equity; NCI is
  removed when tagged.

The 9.5% cost of equity, 2.5% long-run growth/fade and payout rule are fixed
assumptions, not bank-specific or insurer-specific costs of capital.

## Results

### Main table

| Group | Method (higher = cheaper) | Years | Mean net spread (pts/yr) | Compounded (pts) | Years beaten | t | p one side | 90% bootstrap interval | First half (2010-17) | Second half (2018-25) | Turnover |
|---|---|---:|---:|---:|---:|---:|---:|---|---:|---:|---:|
| Bank | Earnings yield | 16 | **+3.10** | +57.84 | 12/16 | **1.83** | **0.034** | +0.43 to +5.92 | +3.05 | +3.16 | 62% |
| Bank | Composite: B/M + TB/M + RI + E/P | 16 | **+3.11** | +53.51 | 10/16 | 1.34 | 0.091 | -0.61 to +6.85 | +1.90 | +4.32 | 43% |
| Bank | Residual-income value/price | 16 | **+2.60** | +43.48 | 9/16 | 1.25 | 0.105 | -0.66 to +5.96 | +1.86 | +3.35 | 39% |
| Bank | Book/market | 16 | +2.55 | +40.36 | 10/16 | 1.08 | 0.140 | -1.18 to +6.37 | +1.63 | +3.46 | 35% |
| Bank | Tangible book/market | 16 | +1.41 | +19.60 | 7/16 | 0.71 | 0.240 | -1.62 to +4.64 | -0.15 | +2.97 | 37% |
| Insurer | Earnings yield | 16 | +2.40 | +35.31 | 9/16 | 0.90 | 0.180 | -1.52 to +6.97 | +3.52 | +1.27 | 64% |
| Insurer | Book/market | 16 | +1.91 | +15.04 | 5/16 | 0.48 | 0.320 | -4.00 to +8.83 | +5.16 | -1.33 | 39% |
| Insurer | Composite: B/M + RI + E/P | 16 | +0.57 | -2.53 | 6/16 | 0.18 | 0.430 | -4.39 to +6.03 | +1.82 | -0.68 | 53% |
| Insurer | Residual-income value/price | 16 | -0.31 | -16.74 | 6/16 | -0.09 | 0.540 | -5.53 to +5.64 | +1.27 | -1.89 | 43% |
| REIT | Dividend yield | 15 | +0.34 | -4.33 | 3/15 | 0.11 | 0.460 | -4.24 to +5.60 | +1.36 | -0.56 | 42% |
| REIT | Book/market (NAV proxy) | 16 | -0.57 | -14.79 | 7/16 | -0.23 | 0.590 | -4.12 to +3.65 | -1.67 | +0.53 | 39% |
| REIT | Composite: FFO + B/M + dividend | 16 | -0.74 | -19.65 | 8/16 | -0.26 | 0.600 | -5.23 to +3.99 | +1.22 | -2.71 | 49% |
| REIT | FFO yield | 16 | -2.66 | -38.95 | 6/16 | -1.17 | 0.880 | -6.01 to +1.15 | -3.85 | -1.46 | 53% |

The first/second half numbers are mean net spreads in points. The dividend
yield row has 15 years because the 2010 basket had too few names.

### Bank robustness

| Variant | Method | Years | Mean net spread (pts) | t | p one side | Years beaten | 90% CI |
|---|---|---:|---:|---:|---:|---:|---|
| Base | Residual-income value/price | 16 | +2.60 | 1.25 | 0.105 | 9/16 | -0.66 to +5.96 |
| Exclude 2020 | Residual-income value/price | 15 | +2.09 | 0.97 | 0.170 | 8/15 | -1.43 to +5.53 |
| Winsorize forward returns ±100% | Residual-income value/price | 16 | +2.48 | 1.21 | 0.110 | 9/16 | -0.76 to +5.78 |
| Winsorize forward returns ±50% | Residual-income value/price | 16 | +1.01 | 0.59 | 0.278 | 9/16 | -1.84 to +3.73 |
| Market cap >= $300m | Residual-income value/price | 16 | +4.24 | 1.79 | 0.037 | 11/16 | +0.58 to +8.06 |
| Market cap >= $1b | Residual-income value/price | 16 | +4.64 | 1.71 | 0.044 | 10/16 | +0.43 to +9.09 |
| Minimum 15 names (2011+) | Residual-income value/price | 15 | +2.19 | 1.00 | 0.158 | 8/15 | -1.30 to +5.78 |
| Cap-weighted basket | Residual-income value/price | 16 | +4.35 | 1.06 | 0.145 | 11/16 | -2.26 to +11.03 |
| Base | Composite (4 methods) | 16 | +3.11 | 1.34 | 0.091 | 10/16 | -0.61 to +6.85 |
| Market cap >= $300m | Composite (4 methods) | 16 | +4.02 | 1.69 | 0.045 | 12/16 | +0.35 to +7.86 |
| Market cap >= $1b | Composite (4 methods) | 16 | +4.80 | 1.91 | 0.028 | 11/16 | +0.94 to +8.97 |
| Cap-weighted basket | Composite (4 methods) | 16 | +4.82 | 1.22 | 0.110 | 11/16 | -1.38 to +11.20 |

The residual-income and composite results are inconsistent: smaller-bank
filters, winsorizing and cap weighting move the estimate widely, and every
base-case interval includes zero. The earlier large bank result was an artifact
of the old data build and did not survive the fixes. The E/P row is the only
raw p value below 0.05, and it is not robust to multiple testing.

### Hand checks (2025 cut-off rows)

| Ticker | Price | Book/share | FFO/share | P/FFO | RI value/share |
|---|---:|---:|---:|---:|---:|
| O (Realty Income) | $57.80 | $43.57 | $3.98 | 14.5x | n/a for REIT |
| SPG (Simon Property) | $164.27 | $8.90 | $11.14 | 14.8x | n/a for REIT |
| JPM (JPMorgan) | $290.41 | $116.13 | n/a | n/a | $154.09 |
| CB (Chubb) | $289.59 | $159.89 | n/a | n/a | $193.91 |

JPM and CB show that a fixed 9.5% cost of equity and ten-year ROE fade produce
values well below their 2025 prices. That is a model output, not a claim that
the price is wrong.

## What failed and was fixed

- The old build had 1,773 rows and 129 tickers with a large bank RI result.
  The rebuilt test uses 130 tickers and 1,654 rows. It fixes:
  - REIT group now pure equity REITs (55); mortgage REITs and mixed names
    removed using the SIC map.
  - Preferred stock excluded from common equity; NCI removed where tagged;
    insurers no longer include insurance brokers.
  - Price series rebuilt from Yahoo split-adjusted closes (`acbt_prices.csv`);
    adjustments for splits only, not dividends. Returns therefore exclude
    dividends, a disclosed bias for high-payout banks and REITs.
  - Old share-basis scaling removed. Share sanity check drops 29 rows with
    implausible year-over-year share jumps.
  - Common dividends only for payout and REIT dividend yield; total-dividend
    fallback removed.
  - Row age capped at 547 days (550-day rule). Market cap, share, B/M and yield
    guards applied. BRK-B multiclass shares fixed.
  - The old pooled/stale signals were replaced; `--check` verifies price
    source, split adjustment, preferred/NCI handling, guards and hand rows.

## Limitations

1. **Survivorship bias.** The universe is today's scan names with saved facts
   and prices. Failed banks and REITs are missing. This flatters a cheapness
   strategy.
2. **Small samples.** 55 REITs, 43 banks and 32 insurers; few names in 2010.
   Top-fifth baskets hold a small number of names each year.
3. **Price returns exclude dividends.** This is not a total-return test.
4. **Fixed assumptions.** 9.5% cost of equity, 2.5% fade/growth, 40% fallback
   payout and 10 bp a side costs. No taxes, borrow costs or capacity limits.
5. **Not pure point-in-time.** Restatements filed before the cut-off can leak
   into prior years.
6. **Accounting proxies.** REIT book/market is not NAV. Residual income uses
   XBRL tags that can mix consolidated and common figures.

Outputs: `acbt_rows.csv`, `acbt_methods.csv`, `acbt_robustness.csv`,
`acbt_yearly.csv`, `acbt_prices.csv`.
