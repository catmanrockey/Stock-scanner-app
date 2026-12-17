# Macro-adjusted margin of safety: saved-data proxy tests

Date: 2026-12-17. Research only. No frozen signal, weight, score, rank,
buy-zone test, report, panel or app file was changed.

Files:
- `scratch/buyzone_macro_gates.py`
- `reports/buyzone_research/macro_adjusted_mos.md`

## Bottom line

The pasted macro-adjusted margin-of-safety rule **cannot be tested directly**
on the saved data. There is no saved historical Shiller CAPE, market valuation,
credit-spread, yield-curve, VIX, inflation, real-rate or stock-level fair-value /
safe-buy history. Only `data/factors.csv` gives a saved monthly market series
and a short-rate (`rf`) proxy.

The available proxy tests give **no support** for adding a macro-timing or
macro-adjusted-MOS overlay to the frozen buy zone:

1. In 2010-2025, the frozen mix did **better**, not worse, in the high-risk
   macro states defined below. The only negative frozen-mix year, 2021, was in
   a normal state.
2. Every half-cash or all-cash overlay on the frozen mix lowered compounded
   return, from **+1270.7%** to between **+726.2%** and **+1214.7%**, and did not
   reduce the worst year (`-3.8%`, 2021). Down capture stayed at `1.00` because
   the single down year was not triggered.
3. On the longer 2000-2025 Fama-French market factor, timing results were
   mixed: drawdown and high-volatility rules hurt, while negative trailing
   12-month return and the 10-month moving-average proxy helped. This is a
   small, inconsistent sample, not evidence for a rule.
4. In the price panel, stricter drawdown thresholds (`>=40%`, `>=50%`) in
   high-risk macro states are mostly **untestable**: the November market
   drawdown state has one year and 3 observations, and the high-volatility
   state has two years. In the high-rate state (four years), stricter thresholds
   had negative mean excess while the base `>=30%` rule was mildly positive.

Keep the macro regime as context or display only. Do not promote a
macro-adjusted MOS overlay from this evidence.

## 1. What saved macro data exists

Inventory of `data/` and `cache/` on 2026-12-17:

| Item | What is saved | Can test macro MOS? |
|---|---|---|
| `data/factors.csv` | Monthly Fama-French factors, 1963-07 to 2026-10: `mkt_rf`, `smb`, `hml`, `rmw`, `cma`, `rf`, `umd` | Partial only: market drawdown, trailing return, realized volatility, short-rate proxy |
| `cache/wiki_FRED.csv` | Stock-price file for ticker **FRED** (1992-2018) | No |
| `cache/wiki_RATE.csv` | Stock-price file for ticker **RATE** (2011-2017) | No |
| `data/wide_prices.parquet`, saved daily/Tiingo files | Individual stock prices; no SPY, QQQ, `^GSPC` or other saved index | No daily market-index series |
| `data/panel*.csv` | Annual fundamentals and forward returns; no fair value, safe buy or MOS level history | No |
| `data/wide_facts_extra.csv` | Current-ish SEC facts, 2024-2026 only | No historical macro series |

No saved Shiller CAPE, market P/E, credit spread (HY/IG OAS, Baa-Aaa), yield
curve (10Y-2Y or 10Y-3M), VIX, inflation, real interest rate or Fed-policy
series was found. The `FRED` and `RATE` files are **stock tickers**, not
macroeconomic data. There is also no saved daily market index, so the
200-day moving average is not directly available; a 10-month moving average of
the monthly factor index is used as a clearly labelled proxy.

## 2. Data and method

### Frozen-mix annual returns

`data/panel.csv` has 6,824 company-years, 664 names, 2010-2025. The frozen
four-signal mix is book/market + gross profit/assets + accruals + Ohlson O,
equal weight, yearly percentile ranks, top fifth, 10 bp a side, 8-name floor.
The baseline summary matches `panel_analysis.md`: mean spread **+2.95 points**,
compounded spread **+2.40 points**, worst year **-3.77% (2021)**, p 0.086.
The baseline has 16 testable years (2010-2025).

### Macro states

States use the Fama-French market total return (`mkt_rf + rf`) through the
formation month-end. The panel forms on 1 July, so the state is read at
**30 June** of the formation year. Price-panel tests use the **November
cohort** and the macro state at that November month-end.

Five states were fixed in advance:

| State | Fixed threshold |
|---|---|
| Market drawdown | Index at or below **-15%** from its prior peak |
| Trailing 12-month market return | Below **-10%** |
| Realized volatility | Annualized standard deviation of the last 12 monthly returns above **20%** |
| Risk-free rate | Annualized `rf` (`rf * 12`) above **3%** |
| Market trend | Index below its **10-month moving average** (monthly proxy for the 200-day average) |

The factor index uses all valid factor months from 1963-07 forward. It is the
Fama-French US market total return, not the S&P 500. No daily market index is
saved.

### Timing overlays

For a triggered state at the June-end before a holding year, the overlay
replaces 50% or 100% of the next July-June frozen-mix return with cash. Cash is
the compounded monthly T-bill `rf` from `data/factors.csv` over the same
period. No extra switching cost or tax is charged. These are overlays, not a
new stock score. With 16 frozen-mix years and ten overlay variants, every
result is exploratory.

### Price-panel proxy

The price panel is built with `scratch/buyzone_price.py`: 1,738 loaded tickers,
267,296 month-end rows from 2010-01-29 to 2025-11-28, and 22,381 November
cohort rows with a forward return (1,731 tickers, 16 cohorts). Excess return is
against the same-month mean, winsorised at pooled 1st/99th percentiles. The
base recovery rule is `drawdown from 52-week high >= 30%` and `price > 200-day
average`. Stricter tests use `>= 40%` and `>= 50%`. For each November
observation, the macro state is read at that November month-end. `t` is
computed across yearly winsorised mean excesses; where a cell has fewer than
three years, `t` is not defined. Sub-$1 robustness drops observations with a
close below $1. This is a **drawdown/MOS-threshold proxy**, not the actual
fair-value margin of safety, because saved data has no historical fair value or
safe-buy series.

## 3. Results A: returns by macro state

### A1. Frozen mix and market factor, 2010-2025

`High` means the pre-specified state is true at 30 June. Frozen returns are net
of 10 bp a side. `Member` is the average eligible name in the same year.

| Macro state | Group | Years | Frozen mean | Frozen worst (year) | Member mean | Spread mean | Market mean | Market worst | Market negative years |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Drawdown <= -15% | High | 2 | +29.8% | +12.7% (2022) | +28.3% | +1.5% | +25.8% | +19.7% | 0 |
| Drawdown <= -15% | Normal/rest | 14 | +17.7% | -3.8% (2021) | +14.5% | +3.2% | +14.6% | -15.3% | 1 |
| Trailing 12m return < -10% | High | 1 | +12.7% | +12.7% (2022) | +16.6% | -3.9% | +19.7% | +19.7% | 0 |
| Trailing 12m return < -10% | Normal/rest | 15 | +19.6% | -3.8% (2021) | +16.2% | +3.4% | +15.8% | -15.3% | 1 |
| Realized vol > 20% | High | 2 | +34.3% | +11.1% (2023) | +30.7% | +3.6% | +34.4% | +23.9% | 0 |
| Realized vol > 20% | Normal/rest | 14 | +17.0% | -3.8% (2021) | +14.2% | +2.9% | +13.4% | -15.3% | 1 |
| Risk-free annualized > 3% | High | 3 | +23.1% | +4.8% (2024) | +16.4% | +6.6% | +20.9% | +16.0% | 0 |
| Risk-free annualized > 3% | Normal/rest | 13 | +18.3% | -3.8% (2021) | +16.2% | +2.1% | +14.9% | -15.3% | 1 |
| Below 10-month MA (200-day proxy) | High | 2 | +29.8% | +12.7% (2022) | +28.3% | +1.5% | +25.8% | +19.7% | 0 |
| Below 10-month MA (200-day proxy) | Normal/rest | 14 | +17.7% | -3.8% (2021) | +14.5% | +3.2% | +14.6% | -15.3% | 1 |

High-state years:

| State | High years | Count |
|---|---|---:|
| Drawdown <= -15% | 2010, 2022 | 2 |
| Trailing 12m return < -10% | 2022 | 1 |
| Realized vol > 20% | 2020, 2023 | 2 |
| Risk-free annualized > 3% | 2023, 2024, 2025 | 3 |
| Below 10-month MA | 2010, 2022 | 2 |

Year-by-year detail:

| Year | Frozen net | Member | Spread | Market | June drawdown | June 12m | June vol | June rf ann |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2010 | +46.9% | +39.9% | +6.9% | +31.9% | -27.2% | +15.5% | +17.2% | 0.12% |
| 2011 | +7.4% | -0.2% | +7.5% | +3.8% | -3.9% | +31.9% | +14.2% | 0.00% |
| 2012 | +30.0% | +27.4% | +2.6% | +22.1% | -3.3% | +3.8% | +19.1% | 0.00% |
| 2013 | +27.1% | +28.5% | -1.4% | +25.1% | -1.2% | +22.1% | +7.1% | 0.00% |
| 2014 | +6.8% | +10.4% | -3.7% | +7.5% | +0.0% | +25.1% | +9.8% | 0.00% |
| 2015 | -0.0% | +3.2% | -3.2% | +1.6% | -1.5% | +7.5% | +9.7% | 0.00% |
| 2016 | +24.2% | +18.7% | +5.5% | +19.7% | -0.0% | +1.6% | +14.7% | 0.24% |
| 2017 | +25.3% | +14.5% | +10.8% | +16.0% | +0.0% | +19.7% | +6.5% | 0.72% |
| 2018 | +1.5% | +9.7% | -8.2% | +8.9% | -2.0% | +16.0% | +8.5% | 1.68% |
| 2019 | +2.3% | +0.8% | +1.5% | +7.9% | -0.0% | +8.9% | +19.9% | 2.16% |
| 2020 | +57.6% | +49.9% | +7.6% | +45.0% | -1.9% | +7.9% | +23.2% | 0.12% |
| 2021 | -3.8% | -8.9% | +5.1% | -15.3% | +0.0% | +45.0% | +15.2% | 0.00% |
| 2022 | +12.7% | +16.6% | -3.9% | +19.7% | -21.7% | -15.3% | +17.4% | 0.72% |
| 2023 | +11.1% | +11.5% | -0.4% | +23.9% | -6.3% | +19.7% | +20.7% | 4.80% |
| 2024 | +4.8% | +12.0% | -7.2% | +16.0% | +0.0% | +23.9% | +15.2% | 4.92% |
| 2025 | +53.3% | +25.8% | +27.5% | +22.7% | +0.0% | +16.0% | +13.6% | 4.08% |

Reading:
- High drawdown (2010, 2022) and high realized volatility (2020, 2023) were
  followed by **above-average** frozen-mix returns in this sample.
- High risk-free rate (2023-2025) also had a higher frozen mean than normal.
- The only high-trailing-return state has one year (2022), so its comparison is
  an anecdote.
- The frozen mix had only one negative year in 2010-2025: 2021, when the market
  factor also fell `-15.3%` but none of the five risk rules triggered at June
  2021.

### A2. Market factor by macro state, 2000-2025 and 2010-2025

July-June holding-period returns, compounded within each group.

| Macro state | Group | Years 2000-25 | Mean 2000-25 | Worst 2000-25 | Neg years 2000-25 | Years 2010-25 | Mean 2010-25 | Worst 2010-25 | Neg years 2010-25 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Drawdown <= -15% | High | 8 | +6.9% | -25.1% | 2 | 2 | +25.8% | +19.7% | 0 |
| Drawdown <= -15% | Normal/rest | 18 | +11.5% | -15.9% | 3 | 14 | +14.6% | -15.3% | 1 |
| Trailing 12m < -10% | High | 5 | -1.1% | -25.1% | 2 | 1 | +19.7% | +19.7% | 0 |
| Trailing 12m < -10% | Normal/rest | 21 | +12.7% | -15.9% | 3 | 15 | +15.8% | -15.3% | 1 |
| Realized vol > 20% | High | 5 | +17.7% | -17.0% | 1 | 2 | +34.4% | +23.9% | 0 |
| Realized vol > 20% | Normal/rest | 21 | +8.2% | -25.1% | 4 | 14 | +13.4% | -15.3% | 1 |
| Risk-free ann > 3% | High | 7 | +5.3% | -17.0% | 3 | 3 | +20.9% | +16.0% | 0 |
| Risk-free ann > 3% | Normal/rest | 19 | +11.8% | -25.1% | 2 | 13 | +14.9% | -15.3% | 1 |
| Below 10-month MA | High | 5 | +2.2% | -25.1% | 2 | 2 | +25.8% | +19.7% | 0 |
| Below 10-month MA | Normal/rest | 21 | +11.9% | -15.9% | 3 | 14 | +14.6% | -15.3% | 1 |

Over 2000-2025, the high trailing-negative-return state was the only one with
a negative mean market return (`-1.1%`). High drawdown, high rate and below-MA
states also had lower mean returns than normal. But the 2010-2025 subset is
different: every high-risk state had a positive and generally stronger market
return than normal. That is the central instability in this small sample.

## 4. Results B: cash/timing overlays

`Triggered` is the number of holding years in which the state was true. `Avg
cash` is the average share of the portfolio held in cash over the sample.
`Down capture` is the overlay's average return in base-negative years divided
by the base's average return in those years; `1.00` means no downside cushion
in the years that actually lost money. `vs hold` is the change in compounded
return.

### Frozen mix, 2010-2025

| Rule | Triggered years | Avg cash | Compounded | vs hold | Mean | Worst | Down capture |
|---|---:|---:|---:|---:|---:|---:|---:|
| Hold (no overlay) | 0 | 0.0% | +1270.7% | +0.0% | +19.2% | -3.8% | 1.00 |
| Drawdown <= -15% -> Half cash | 2 (2010, 2022) | 6.2% | +1005.3% | -265.3% | +17.4% | -3.8% | 1.00 |
| Drawdown <= -15% -> All cash | 2 (2010, 2022) | 12.5% | +757.8% | -512.8% | +15.7% | -3.8% | 1.00 |
| Trailing 12m < -10% -> Half cash | 1 (2022) | 3.1% | +1214.7% | -56.0% | +18.9% | -3.8% | 1.00 |
| Trailing 12m < -10% -> All cash | 1 (2022) | 6.2% | +1158.7% | -112.0% | +18.6% | -3.8% | 1.00 |
| Realized vol > 20% -> Half cash | 2 (2020, 2023) | 6.2% | +992.0% | -278.6% | +17.2% | -3.8% | 1.00 |
| Realized vol > 20% -> All cash | 2 (2020, 2023) | 12.5% | +726.2% | -544.5% | +15.2% | -3.8% | 1.00 |
| Risk-free > 3% -> Half cash | 3 (2023, 2024, 2025) | 9.4% | +1020.1% | -250.6% | +17.5% | -3.8% | 1.00 |
| Risk-free > 3% -> All cash | 3 (2023, 2024, 2025) | 18.8% | +780.9% | -489.8% | +15.7% | -3.8% | 1.00 |
| Below 10-month MA -> Half cash | 2 (2010, 2022) | 6.2% | +1005.3% | -265.3% | +17.4% | -3.8% | 1.00 |
| Below 10-month MA -> All cash | 2 (2010, 2022) | 12.5% | +757.8% | -512.8% | +15.7% | -3.8% | 1.00 |

All ten overlays reduced the compounded result. None reduced the worst year,
because the only down year (2021) was not triggered. The smallest loss was the
half-cash rule after a trailing 12-month decline below -10%, which still gave
up 56.0 points of compounded return.

### Market factor, 2000-2025

| Rule | Triggered years | Avg cash | Compounded | vs hold | Mean | Worst | Down capture |
|---|---:|---:|---:|---:|---:|---:|---:|
| Hold (no overlay) | 0 | 0.0% | +786.6% | +0.0% | +10.0% | -25.1% | 1.00 |
| Drawdown <= -15% -> Half cash | 8 | 15.4% | +692.0% | -94.7% | +9.2% | -15.9% | 0.74 |
| Drawdown <= -15% -> All cash | 8 | 30.8% | +559.0% | -227.6% | +8.3% | -15.9% | 0.48 |
| Trailing 12m < -10% -> Half cash | 5 | 9.6% | +908.4% | +121.8% | +10.3% | -15.9% | 0.74 |
| Trailing 12m < -10% -> All cash | 5 | 19.2% | +998.6% | +212.0% | +10.6% | -15.9% | 0.48 |
| Realized vol > 20% -> Half cash | 5 | 9.6% | +562.6% | -224.1% | +8.5% | -25.1% | 0.89 |
| Realized vol > 20% -> All cash | 5 | 19.2% | +364.0% | -422.7% | +7.0% | -25.1% | 0.78 |
| Risk-free > 3% -> Half cash | 7 | 13.5% | +827.6% | +41.0% | +9.9% | -25.1% | 0.67 |
| Risk-free > 3% -> All cash | 7 | 26.9% | +821.9% | +35.3% | +9.8% | -25.1% | 0.34 |
| Below 10-month MA -> Half cash | 5 | 9.6% | +850.4% | +63.7% | +10.0% | -15.9% | 0.74 |
| Below 10-month MA -> All cash | 5 | 19.2% | +862.4% | +75.8% | +9.9% | -15.9% | 0.48 |

Triggered years for the 2000-2025 market sample were: drawdown `2001, 2002,
2003, 2004, 2008, 2009, 2010, 2022`; trailing 12m `2001, 2002, 2008, 2009,
2022`; realized vol `2001, 2003, 2009, 2020, 2023`; risk-free `2000, 2001,
2006, 2007, 2023, 2024, 2025`; below 10-month MA `2001, 2002, 2008, 2010,
2022`.

On the longer market factor series, rules based on negative trailing 12-month
returns or the 10-month MA reduced the worst year and raised compounded return.
Drawdown and high-volatility rules raised worst-year return in some cases but
cost a large amount of compounded return. The high-rate rule was close to
flat. None of the variants is consistent with the frozen-mix 2010-2025 result,
where every overlay hurt.

### Market factor, 2010-2025

| Rule | Triggered years | Avg cash | Compounded | vs hold | Mean | Worst | Down capture |
|---|---:|---:|---:|---:|---:|---:|---:|
| Hold (no overlay) | 0 | 0.0% | +866.1% | +0.0% | +16.0% | -15.3% | 1.00 |
| Drawdown <= -15% -> Half cash | 2 | 6.2% | +692.4% | -173.7% | +14.5% | -15.3% | 1.00 |
| Drawdown <= -15% -> All cash | 2 | 12.5% | +534.4% | -331.8% | +13.0% | -15.3% | 1.00 |
| Trailing 12m < -10% -> Half cash | 1 | 3.1% | +801.0% | -65.2% | +15.5% | -15.3% | 1.00 |
| Trailing 12m < -10% -> All cash | 1 | 6.2% | +735.8% | -130.4% | +15.0% | -15.3% | 1.00 |
| Realized vol > 20% -> Half cash | 2 | 6.2% | +655.7% | -210.4% | +14.1% | -15.3% | 1.00 |
| Realized vol > 20% -> All cash | 2 | 12.5% | +467.5% | -398.6% | +12.1% | -15.3% | 1.00 |
| Risk-free > 3% -> Half cash | 3 | 9.4% | +685.5% | -180.7% | +14.5% | -15.3% | 1.00 |
| Risk-free > 3% -> All cash | 3 | 18.8% | +528.4% | -337.7% | +13.0% | -15.3% | 1.00 |
| Below 10-month MA -> Half cash | 2 | 6.2% | +692.4% | -173.7% | +14.5% | -15.3% | 1.00 |
| Below 10-month MA -> All cash | 2 | 12.5% | +534.4% | -331.8% | +13.0% | -15.3% | 1.00 |

The trigger years are the same as in the frozen table: drawdown/10-month MA
`2010, 2022`; trailing 12m `2022`; realized vol `2020, 2023`; risk-free
`2023, 2024, 2025`. The 2010-2025 market layer shows the same pattern as the
frozen mix: all overlays lose, because the triggered years were rebound years
or strong bull years.

## 5. Results C: price-panel macro-MOS proxy

The base recovery rule is `52-week drawdown >= 30%` and `price > 200-day
average`. Stricter thresholds are `>=40%` and `>=50%`, always with `price >
200-day average`. Macro states are read at the November month-end.

November state years in 2010-2025:
- Market drawdown <= -15%: **2010 only** (November drawdown `-15.06%`).
- Realized volatility > 20%: **2020, 2022**.
- Risk-free annualized > 3%: **2022, 2023, 2024, 2025**.

### Full November cohort

| Macro state | Drawdown rule | Group | Obs | Tickers | Years | Mean excess (w) | Median excess | Positive years | t (yearly w) |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| Drawdown <= -15% | >=30% (base) | High | 3 | 3 | 1 | -3.7% | -17.4% | 0/1 | — |
| Drawdown <= -15% | >=30% (base) | Normal/rest | 382 | 328 | 15 | +13.2% | -2.9% | 12/15 | 2.19 |
| Drawdown <= -15% | >=40% | High | 2 | 2 | 1 | +3.2% | +3.2% | 1/1 | — |
| Drawdown <= -15% | >=40% | Normal/rest | 145 | 131 | 13 | +18.8% | +1.1% | 11/13 | 2.76 |
| Drawdown <= -15% | >=50% | High | 1 | 1 | 1 | -25.8% | -25.8% | 0/1 | — |
| Drawdown <= -15% | >=50% | Normal/rest | 56 | 53 | 11 | +1.3% | +20.8% | 7/11 | 0.07 |
| Realized vol > 20% | >=30% (base) | High | 208 | 204 | 2 | +11.0% | -2.9% | 2/2 | — |
| Realized vol > 20% | >=30% (base) | Normal/rest | 177 | 148 | 14 | +12.3% | -3.1% | 10/14 | 1.87 |
| Realized vol > 20% | >=40% | High | 89 | 88 | 2 | +16.8% | -0.3% | 2/2 | — |
| Realized vol > 20% | >=40% | Normal/rest | 58 | 49 | 12 | +17.8% | +3.8% | 10/12 | 2.37 |
| Realized vol > 20% | >=50% | High | 37 | 36 | 2 | +31.3% | +29.9% | 2/2 | — |
| Realized vol > 20% | >=50% | Normal/rest | 20 | 19 | 10 | -7.4% | -0.1% | 5/10 | -0.39 |
| Risk-free > 3% | >=30% (base) | High | 155 | 145 | 4 | +3.1% | -0.6% | 3/4 | 1.17 |
| Risk-free > 3% | >=30% (base) | Normal/rest | 230 | 208 | 12 | +15.1% | -4.5% | 9/12 | 2.03 |
| Risk-free > 3% | >=40% | High | 46 | 44 | 4 | -5.0% | -5.2% | 2/4 | -0.54 |
| Risk-free > 3% | >=40% | Normal/rest | 101 | 93 | 10 | +26.7% | +5.3% | 10/10 | 4.23 |
| Risk-free > 3% | >=50% | High | 14 | 14 | 4 | -16.0% | -0.1% | 2/4 | -0.69 |
| Risk-free > 3% | >=50% | Normal/rest | 43 | 41 | 8 | +6.5% | +21.9% | 5/8 | 0.29 |

### Sub-$1 robustness (close >= $1)

| Macro state | Drawdown rule | Group | Obs | Tickers | Years | Mean excess (w) | Median excess | Positive years | t (yearly w) |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| Drawdown <= -15% | >=30% (base) | High | 3 | 3 | 1 | -3.7% | -17.4% | 0/1 | — |
| Drawdown <= -15% | >=30% (base) | Normal/rest | 379 | 327 | 15 | +12.7% | -3.0% | 12/15 | 2.09 |
| Drawdown <= -15% | >=40% | High | 2 | 2 | 1 | +3.2% | +3.2% | 1/1 | — |
| Drawdown <= -15% | >=40% | Normal/rest | 142 | 130 | 13 | +18.5% | +1.1% | 11/13 | 2.68 |
| Drawdown <= -15% | >=50% | High | 1 | 1 | 1 | -25.8% | -25.8% | 0/1 | — |
| Drawdown <= -15% | >=50% | Normal/rest | 54 | 51 | 11 | -0.2% | +20.8% | 6/11 | -0.01 |
| Realized vol > 20% | >=30% (base) | High | 208 | 204 | 2 | +11.0% | -2.9% | 2/2 | — |
| Realized vol > 20% | >=30% (base) | Normal/rest | 174 | 147 | 14 | +11.8% | -4.6% | 10/14 | 1.78 |
| Realized vol > 20% | >=40% | High | 89 | 88 | 2 | +16.8% | -0.3% | 2/2 | — |
| Realized vol > 20% | >=40% | Normal/rest | 55 | 48 | 12 | +17.5% | +1.3% | 10/12 | 2.30 |
| Realized vol > 20% | >=50% | High | 37 | 36 | 2 | +31.3% | +29.9% | 2/2 | — |
| Realized vol > 20% | >=50% | Normal/rest | 18 | 17 | 10 | -9.0% | -0.1% | 4/10 | -0.47 |
| Risk-free > 3% | >=30% (base) | High | 154 | 144 | 4 | +3.3% | -0.6% | 3/4 | 1.26 |
| Risk-free > 3% | >=30% (base) | Normal/rest | 228 | 208 | 12 | +14.5% | -4.6% | 9/12 | 1.91 |
| Risk-free > 3% | >=40% | High | 45 | 43 | 4 | -5.0% | -1.5% | 2/4 | -0.54 |
| Risk-free > 3% | >=40% | Normal/rest | 99 | 92 | 10 | +26.4% | +5.3% | 10/10 | 4.05 |
| Risk-free > 3% | >=50% | High | 13 | 13 | 4 | -17.5% | +1.3% | 2/4 | -0.74 |
| Risk-free > 3% | >=50% | Normal/rest | 42 | 40 | 8 | +5.3% | +20.8% | 4/8 | 0.24 |

Reading:
- **Market drawdown state is untestable for stocks.** There is one November
  year (2010) and only 1-3 qualifying observations per threshold. No
  inference is possible.
- **High-volatility state has two years.** The base rule had `+11.0%` mean
  excess (208 observations) and the stricter rules had higher means (`+16.8%`,
  `+31.3%`), but both years were positive, `t` is undefined, and the medians
  are near zero or negative. Two years cannot establish a rule.
- **High-rate state has four years.** The base rule was only mildly positive
  (`+3.1%`, 3/4 years), and the stricter thresholds were negative (`-5.0%`,
  `-16.0%`). Requiring a deeper drawdown in a high-rate regime did not help in
  this sample.
- In normal states, the base rule and the 40% rule are positive in most years,
  but the 50% rule is much weaker or negative. This mirrors the caution in
  `market_regimes.md`: deep-drawdown rules are sensitive to small samples and
  the right tail.
- Sub-$1 filtering changes little. The main high-risk cells stay the same or
  slightly weaker, and the normal-state 50% rule turns negative.

## 6. What cannot be tested with saved data

The pasted formula's macro add-on uses a valuation/credit-spread regime to
change the margin-of-safety discount (for example 0% in risk-on, +3% balanced,
+5% late-cycle, +8% bubble). The saved data cannot test that rule because it
lacks:

1. **Historical Shiller CAPE or market P/E series** (no saved long monthly
   valuation series in `data/` or `cache/`).
2. **Historical credit spreads** (high-yield OAS, investment-grade OAS,
   Baa-Aaa spread) and **yield-curve** series (10Y-2Y, 10Y-3M).
3. **VIX, inflation, real interest rate, Fed funds / policy-rate path** or
   saved macro regime labels.
4. **Daily market index history** for a true 200-day moving average; only
   monthly Fama-French returns are saved, so a 10-month MA proxy was used.
5. **Per-stock historical fair value, safe buy and margin-of-safety levels.**
   The panels have annual fundamentals, forward returns and prices, not the
   candidate's fair-value methods. A macro-adjusted MOS rule could only be
   tested after reconstructing those values under the frozen method on a
   point-in-time basis.

No external data was downloaded for this test, by design.

## 7. Caveats

- 2010-2025 gives 16 annual observations; the price panel has 16 November
  cohorts. High-risk macro state cells have 1-4 years. This is too small for
  statistical proof, especially with ten overlay variants.
- The 2000-2025 market factor has 26 years, still a small sample, and is the
  Fama-French US market, not the S&P 500.
- Macro states are correlated. For example, the 2022 high-rate year is also a
  high-volatility year, and 2010 is both high drawdown and below the 10-month
  MA.
- Overlays use the actual compounded T-bill return (`rf`) for cash and impose no
  switching cost or tax. A 0% cash assumption would make the 2023-2025
  risk-free overlay results slightly worse, not better.
- The price-panel tests use monthly observations and Novembers to avoid
  overlapping 1-year windows. The 52-week drawdown and 200-day average are
  computed from saved close-only data. No volume, liquidity or transaction cost
  is modelled.
- Winsorising at 1st/99th percentiles and dropping sub-$1 names reduce extreme
  returns but also remove some real speculative winners. The medians are often
  negative even where the winsorised mean is positive.
- Multiple comparisons: three macro states × three drawdown thresholds × two
  groups plus ten overlays were examined. No result clears a multiple-testing
  bar; none is promoted.

## 8. Conclusion

The saved evidence does not justify adding a macro-timing overlay or a
macro-adjusted margin-of-safety gate to the frozen buy zone. In 2010-2025 the
frozen mix did well in the high-risk states that would have triggered cash,
and every overlay reduced compounded return while leaving the worst year
unchanged. The longer market factor gives mixed timing results. The
price-panel interaction between macro risk and a stricter drawdown threshold
has very few years and gives no consistent positive result.

What would make this test meaningful:
- a saved historical monthly series for CAPE, credit spreads, yield curve, VIX
  and inflation/real rates, with clear release dates to avoid look-ahead;
- a point-in-time reconstruction of fair value and safe-buy history for the
  same stock universe;
- out-of-sample testing on a separate period or forward record.

Until then, macro state belongs in the **display/context** layer, not as a hard
gate or cash-timing rule.

## 9. Reproduce

```bash
.venv/bin/python scratch/buyzone_macro_gates.py
```

The script reads `data/factors.csv`, `data/panel.csv` and the saved daily /
Tiingo price files, prints the tables above, and writes no data.
