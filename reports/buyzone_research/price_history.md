# Price-history study for a refined buy zone

Research only. This study does not change the frozen signals, weights, scores,
ranks, buy-zone tests, reports or the 2010-2025 panel.

Script: `scratch/buyzone_price.py`  
Run: `.venv/bin/python scratch/buyzone_price.py`

## 1. Data and coverage

Sources used:

- `cache/daily_*.csv`: 1,472 files.
- `cache/tiingo2_*.csv`: 475 files.
- `data/wide_prices.parquet`: 2,254,577 rows, 6,269 tickers, 2024-11-19 to
  2026-12-15. Median ticker starts 2025-05-12 and has about 400 rows. It is too
  short for a broad 1-year forward study with 200-day and 12-month history, so
  it is reported as a recent coverage check only.

Daily and Tiingo files overlap on 181 tickers. After removing duplicates there
are 1,766 unique tickers. The panel keeps 1,738 tickers with at least 260 daily
rows; 28 are excluded as too short. On shared dates the daily and Tiingo
adjusted closes agree closely (checked on AAPL, JPM and KO; median ratio about
1.000). Where both exist, daily data is used before Tiingo starts and Tiingo is
used after.

Panel:

- 267,296 month-end rows before the forward-return filter.
- 265,260 rows with a 1-year forward return.
- 1,737 tickers with at least one forward return.
- 191 months: 2010-01-29 to 2025-11-28.
- 16 non-overlapping November cohorts: 2010-2025.
- Rows by year grow from 648 tickers in 2010 to 1,604 in 2025 because more
  saved price files start later. 1,104 loaded tickers start after 2010-01-04.
- 149 loaded tickers end before 2026 (delisted or acquired). The sample is not
  only current survivors, but it is still incomplete: names with no saved file
  are missing.

Only 10 tickers have data before 2009. A broad 20-year study from 2005 is not
possible with these files. The useful broad sample is 2010-2025: 16 forward
years, not 20.

## 2. Method

At each month-end, using only data up to that date:

| Feature | Definition |
|---|---|
| Drawdown from 52-week high | close / rolling 252-day high - 1 |
| Distance from highest close since data start | close / expanding high - 1 |
| Price vs 200-day average | close / 200-day average - 1 |
| 12-1 momentum | close 21 trading days ago / close 252 trading days ago - 1 |
| Volatility | 252-day standard deviation of daily returns, annualised |
| RSI(14) | Wilder RSI on daily closes |
| 1-month return | close / close 21 trading days ago - 1 |

The expanding high starts at each ticker's first saved date, not at a verified
all-time high. The sub-$1 robustness table keeps the benchmark computed on the
full panel, including the dropped sub-$1 names. Winsorisation limits are also
computed on the full sample. Both are descriptive choices, not tradable rules.

Forward return is the close 12 months later divided by the month-end close,
minus 1. The first trading day on or after the anniversary is used within 10
calendar days. Excess return is the forward return minus the equal-weight
average forward return of all panel stocks in the same calendar month.

The main annual check uses November observations: one non-overlapping 1-year
observation per ticker per year, 2010-2025. The pooled monthly table is also
shown, but its 12-month windows overlap, so its t-statistics are only
descriptive. November yearly t-statistics are across 16 yearly means. They are
a rough check, not a formal test: stocks within a year are correlated.

Returns are right-skewed. The pooled mean forward return is +19.8% but the
median is +11.8%. The 1st and 99th percentiles are -62.8% and +185.6%; the
maximum is +118,137%. There are 337 rows above +500% and 138 below -95%.
Examples include CHRD in 2020, CPWR, SBNY/SIVB in 2023, GME and MARA. Some are
real speculative or distressed moves; some are reverse-split or data problems.
For that reason the tables show both raw mean and a winsorised mean (capped at
the pooled 1st/99th percentiles), plus median. A raw mean alone is not a safe
guide.

## 3. Results: single timing rules

`Mean excess (winsor)` is the winsorised mean of excess return. `Nov mean
excess (winsor)` is the average of the 16 November yearly average excess
returns. `Nov t (winsor)` is across those 16 yearly means. `Nov years +` is the number
of positive years out of 16.

| Rule | N | Mean fwd | Median fwd | Mean excess | Mean excess (winsor) | Median excess | Hit >0 | Beat month mean | Nov mean excess (winsor) | Nov t (winsor) | Nov years + |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| All observations | 265,260 | +19.8% | +11.8% | +0.0% | -3.3% | -5.9% | 66.1% | 41.5% | -1.4% | -3.12 | 11/16 |
| Drawdown >= 10% | 130,221 | +25.2% | +13.1% | +2.3% | -3.7% | -7.3% | 64.9% | 40.9% | -0.9% | -0.99 | 13/16 |
| Drawdown >= 20% | 71,131 | +33.4% | +14.9% | +7.7% | -3.0% | -8.3% | 64.2% | 41.1% | +0.2% | 0.15 | 12/16 |
| Drawdown >= 30% | 38,089 | +46.4% | +17.4% | +18.4% | -0.8% | -8.3% | 63.5% | 42.3% | +2.3% | 1.26 | 12/16 |
| Drawdown 5-15% | 79,067 | +14.5% | +11.3% | -3.7% | -4.0% | -5.6% | 66.6% | 41.3% | -1.9% | -2.74 | 5/16 |
| Drawdown 15-30% | 58,258 | +17.4% | +12.4% | -4.6% | -5.3% | -7.7% | 65.1% | 39.9% | -2.2% | -1.82 | 7/16 |
| Below highest close since data start >= 20% | 106,966 | +28.0% | +13.0% | +4.4% | -3.3% | -8.4% | 63.1% | 40.6% | -1.2% | -1.12 | 12/16 |
| Below highest close since data start >= 30% | 72,656 | +33.1% | +13.2% | +8.7% | -2.5% | -9.2% | 61.6% | 40.9% | -0.5% | -0.37 | 11/16 |
| At/below 200-day average | 94,754 | +26.7% | +13.3% | +3.3% | -4.2% | -7.2% | 65.5% | 40.8% | -2.0% | -1.64 | 10/16 |
| Within 5% of 200-day average | 66,624 | +14.5% | +11.5% | -4.3% | -4.7% | -5.8% | 67.2% | 40.8% | -2.3% | -1.65 | 8/16 |
| Above 200-day average | 161,264 | +15.8% | +11.3% | -2.3% | -3.0% | -5.5% | 66.6% | 41.6% | -1.3% | -2.72 | 4/16 |
| 12-1 momentum > 0 | 165,012 | +15.6% | +11.2% | -2.4% | -3.1% | -5.3% | 66.4% | 41.8% | -1.4% | -2.71 | 8/16 |
| 12-1 momentum top 20% | 50,017 | +20.2% | +12.8% | +0.1% | -1.4% | -5.6% | 65.5% | 43.1% | +1.0% | 1.01 | 10/16 |
| 12-1 momentum bottom 20% | 49,714 | +31.1% | +11.0% | +11.1% | -1.7% | -6.2% | 62.2% | 42.6% | -0.8% | -0.77 | 10/16 |
| RSI(14) < 30 | 9,351 | +57.9% | +11.2% | +35.3% | -5.4% | -8.8% | 63.3% | 39.4% | +7.7% | 1.44 | 9/16 |
| RSI(14) < 40 | 43,256 | +29.0% | +12.1% | +7.9% | -3.5% | -6.5% | 64.9% | 41.6% | -0.7% | -0.27 | 11/16 |
| RSI(14) > 50 | 151,039 | +17.0% | +11.4% | -2.0% | -3.1% | -5.7% | 66.3% | 41.4% | -2.2% | -2.58 | 5/16 |
| 1-month return <= -5% | 59,910 | +30.2% | +13.9% | +6.8% | -3.2% | -6.8% | 65.7% | 41.6% | -0.3% | -0.18 | 11/16 |
| 1-month return <= -10% | 27,072 | +45.1% | +15.6% | +18.4% | -2.3% | -7.6% | 64.9% | 41.7% | +0.3% | 0.09 | 11/16 |

Read the `All observations` line with care: its raw mean excess is zero by
construction. Its winsorised mean excess is -3.3% and median excess is -5.9%
because the equal-weight mean is pulled up by the right tail. A rule that
beats the raw mean can still trail the typical stock.

## 4. Results: combinations

| Rule | N | Mean fwd | Median fwd | Mean excess | Mean excess (winsor) | Median excess | Hit >0 | Beat month mean | Nov mean excess (winsor) | Nov t (winsor) | Nov years + |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Drawdown >= 20% and above 200-day | 9,840 | +29.7% | +14.7% | +5.2% | -0.3% | -8.7% | 62.7% | 42.6% | +3.3% | 1.65 | 11/16 |
| Drawdown >= 20% and below 200-day | 61,291 | +34.0% | +14.9% | +8.1% | -3.4% | -8.2% | 64.5% | 40.9% | -0.6% | -0.40 | 11/16 |
| Drawdown >= 20% and momentum > 0 | 17,974 | +25.7% | +13.7% | +2.1% | -1.8% | -7.6% | 63.1% | 41.9% | +2.9% | 1.17 | 8/16 |
| Drawdown >= 20% and RSI < 40 | 21,833 | +43.2% | +13.5% | +19.4% | -2.6% | -7.7% | 63.2% | 42.1% | -0.1% | -0.04 | 9/16 |
| Drawdown >= 10% and above 200-day | 40,834 | +20.7% | +12.4% | -0.7% | -2.6% | -7.1% | 64.2% | 41.4% | +0.8% | 0.84 | 10/16 |
| Drawdown >= 10% and momentum > 0 | 55,952 | +19.0% | +12.0% | -1.7% | -3.2% | -6.4% | 64.5% | 41.5% | +0.2% | 0.16 | 11/16 |
| Drawdown >= 30% and above 200-day | 3,090 | +37.6% | +14.3% | +11.9% | +1.3% | -11.4% | 60.3% | 42.2% | +12.1% | 2.12 | 12/16 |
| Drawdown >= 20% and low volatility | 3,270 | +15.3% | +14.0% | -20.3% | -19.2% | -15.7% | 71.9% | 28.8% | -11.5% | -2.33 | 5/15 |

## 5. Robustness: drop sub-$1 names

Sub-$1 penny stocks carry many of the 500%+ forward returns. The table below
drops observations with close below $1 at the month-end. It keeps 264,726
rows and 1,737 tickers.

| Rule | N | Mean fwd | Median fwd | Mean excess | Mean excess (winsor) | Median excess | Beat month mean | Nov mean excess (winsor) | Nov t (winsor) | Nov years + |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| All observations | 264,726 | +17.7% | +11.8% | -2.1% | -3.4% | -5.9% | 41.4% | -1.5% | -3.25 | 5/16 |
| Drawdown >= 10% | 129,800 | +20.9% | +13.1% | -2.0% | -3.9% | -7.4% | 40.8% | -1.0% | -1.11 | 12/16 |
| Drawdown >= 20% | 70,750 | +25.5% | +14.8% | -0.2% | -3.2% | -8.3% | 41.0% | -0.0% | -0.04 | 12/16 |
| Drawdown >= 30% | 37,738 | +31.8% | +17.3% | +3.8% | -1.2% | -8.5% | 42.2% | +1.9% | 1.03 | 11/16 |
| At/below 200-day average | 94,422 | +20.8% | +13.3% | -2.6% | -4.3% | -7.2% | 40.7% | -2.1% | -1.73 | 9/16 |
| Above 200-day average | 161,093 | +15.8% | +11.3% | -2.3% | -3.0% | -5.5% | 41.6% | -1.4% | -2.78 | 5/16 |
| 12-1 momentum > 0 | 164,829 | +15.6% | +11.2% | -2.4% | -3.2% | -5.3% | 41.7% | -1.4% | -2.78 | 8/16 |
| 12-1 momentum top 20% | 49,931 | +20.1% | +12.8% | +0.0% | -1.5% | -5.6% | 43.1% | +0.9% | 0.91 | 10/16 |
| 12-1 momentum bottom 20% | 49,449 | +20.7% | +11.0% | +0.7% | -2.0% | -6.3% | 42.5% | -1.0% | -0.92 | 9/16 |
| Drawdown >= 20% and above 200-day | 9,770 | +29.7% | +14.7% | +5.1% | -0.3% | -8.7% | 42.6% | +3.1% | 1.50 | 11/16 |
| Drawdown >= 30% and above 200-day | 3,040 | +37.6% | +14.5% | +11.8% | +1.3% | -11.4% | 42.2% | +11.7% | 2.02 | 12/16 |
| Drawdown >= 20% and momentum > 0 | 17,877 | +25.5% | +13.7% | +1.9% | -1.9% | -7.6% | 41.8% | +2.7% | 1.06 | 9/16 |
| Drawdown >= 20% and RSI < 40 | 21,696 | +23.3% | +13.4% | -0.5% | -3.0% | -7.8% | 41.9% | -0.8% | -0.30 | 9/16 |
| Drawdown >= 20% and low volatility | 3,270 | +15.3% | +14.0% | -20.3% | -19.2% | -15.7% | 28.8% | -11.5% | -2.33 | 5/15 |
| RSI(14) < 30 | 9,292 | +18.9% | +11.1% | -3.6% | -6.0% | -8.9% | 39.2% | +6.8% | 1.25 | 9/16 |
| 1-month return <= -10% | 26,879 | +27.5% | +15.5% | +0.8% | -2.7% | -7.8% | 41.5% | -0.2% | -0.05 | 11/16 |

Dropping sub-$1 names removes most of the positive mean excess from the
drawdown rules. Drawdown >= 20% goes from +7.7% raw mean excess to -0.2%;
drawdown >= 30% goes from +18.4% to +3.8%. The exception is deep drawdown with
price above the 200-day average: it keeps +11.8% raw and +1.3% winsorised mean
excess, but its median excess is still -11.4%.

## 6. Yearly pattern

Selected November yearly average excess returns, 2010-2025:

| Rule | 2010 | 2011 | 2012 | 2013 | 2014 | 2015 | 2016 | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Drawdown >= 10% | -5.2% | +0.6% | +6.6% | +5.3% | -4.5% | +1.5% | +3.4% | +4.6% | +0.3% | +5.3% | +2.0% | +2.9% | +2.0% | -4.2% | +0.1% | +0.8% |
| Drawdown >= 20% | -7.5% | +2.1% | +14.6% | +11.9% | -5.6% | +3.1% | +5.7% | +12.4% | -1.4% | +11.3% | +10.5% | +0.9% | +3.2% | -1.3% | +4.4% | +0.9% |
| Drawdown >= 30% | -12.2% | +5.2% | +25.2% | +18.6% | -4.0% | +7.5% | +15.3% | +16.3% | -2.7% | +22.2% | +23.6% | -1.1% | +5.3% | +7.0% | +11.5% | +0.9% |
| At/below 200-day average | -4.5% | +1.7% | +4.2% | +7.8% | -4.8% | -0.2% | +1.9% | +5.2% | -1.6% | +0.6% | -7.1% | +2.8% | +1.2% | -7.2% | +1.0% | +1.4% |
| 12-1 momentum > 0 | +2.7% | -1.4% | -2.7% | -0.4% | +0.9% | -3.6% | +0.1% | -1.1% | +1.1% | -1.7% | +1.9% | +1.0% | -3.9% | +1.5% | +0.6% | -3.2% |
| Drawdown >= 20% and above 200-day | +7.3% | -6.3% | +20.6% | -5.9% | -8.6% | +24.8% | +2.4% | +14.9% | +28.4% | +39.0% | +14.5% | +9.0% | +6.2% | +8.3% | -4.0% | -2.3% |
| Drawdown >= 20% and low volatility | -10.7% | +0.2% | -50.5% | +19.7% | — | +4.5% | -22.3% | -33.3% | +3.4% | -25.4% | -19.7% | +17.4% | -10.8% | -28.4% | -11.4% | -5.0% |

The drawdown rules were positive in 12 of 16 years. Their worst years were
2010 (-7.5% for >= 20%, -12.2% for >= 30%) and their best was 2012 (+14.6% and
+25.2%). Momentum > 0 was positive in only 8 of 16 years. "Drawdown >= 20% and
low volatility" was positive in 5 of 15 years and fell 50.5% relative to the
average stock in 2012. The "drawdown >= 20% and above 200-day" rule was
positive in 11 of 16 years, but its 2019 and 2020 gains were very large.

## 7. What this means for a refined buy zone

1. **A 10% or 20% drawdown alone is not a good 1-year buy signal.** It raises
   the raw mean because it captures right-tail winners, but the typical stock
   still trails the average stock. Mild and moderate drawdowns (5-30%) are
   negative on median excess and winsorised mean excess.

2. **Deep drawdowns are different, but risky.** Drawdown >= 30% has the best
   raw mean and a positive November winsorised mean (+2.3% before the sub-$1
   filter, +1.9% after). After dropping sub-$1 names its winsorised mean excess
   is -1.2% and its median excess is -8.5%. It is a tail-driven bounce, not a
   reliable broad edge.

3. **The best price-only candidate is "deep drawdown, then recovery above the
   200-day average."** Drawdown >= 30% and price above the 200-day average has
   +11.8% raw mean excess after dropping sub-$1 names, +1.3% winsorised mean
   excess, +11.7% November winsorised mean excess, t 2.02, and 12/16 positive
   years. But it has only 3,040 observations, 817 tickers, and a median excess
   of -11.4%. Treat it as a candidate for a separate test, not a proven rule.
   (The pre-filter row has +12.1% and 3,090 observations; the sentence here uses
   the sub-$1 filter.)

4. **Do not combine a drawdown buy signal with low volatility.** "Drawdown >=
   20% and low volatility" is strongly negative: -20.3% raw mean excess, -19.2%
   winsorised, -15.7% median, and only 28.8% beat the month mean. Low-volatility
   stocks in a drawdown look more like value traps than bargains in this data.

5. **Near or below the 200-day average is not a broad edge.** At/below the
   200-day average has -4.2% winsorised mean excess and -7.2% median excess.
   "Within 5% of the 200-day average" is also negative. Above the 200-day
   average is slightly negative. The 200-day line is more useful as a recovery
   condition after a deep drawdown than as a buy signal by itself.

6. **12-1 momentum does not help the 1-year forward return here.** Positive
   momentum has -3.1% winsorised mean excess and -5.3% median excess. The top
   quintile is about flat; the bottom quintile has a higher raw mean but also a
   negative median. Momentum may still be useful as a risk or confirmation
   filter, but this data does not support it as a 1-year buy-zone rule.

7. **RSI < 30 and 1-month drops are outlier-driven.** RSI < 30 has a +57.9% raw
   mean but -5.4% winsorised mean excess and -8.8% median excess. After dropping
   sub-$1 names it is -3.6% raw mean excess and -8.9% median excess. A 1-month
   drop of 10% or more is similar: +18.4% raw mean excess, -2.3% winsorised,
   -7.6% median. Do not use these alone as a buy trigger.

8. **A cheap price is not the same as a good buy zone.** This study only sees
   price. It cannot tell whether a drawdown is caused by a temporary problem or
   a broken business. A refined buy zone should combine a price condition
   (deep drawdown plus recovery, or a fundamental margin of safety) with
   quality, balance-sheet and cash-flow checks. The price data alone should not
   promote a new formula.

## 8. Caveats

- **Survivorship:** 149 loaded tickers end before 2026, so the sample includes
  some delisted and acquired names. But names with no saved file are missing.
  Coverage also grows from 648 tickers in 2010 to 1,604 in 2025, so early years
  are much narrower and more large-cap-heavy than later years.
- **Overlapping windows:** monthly observations use 12-month forward returns
  and overlap. Pooled counts overstate independent evidence. The November cohort
  is the cleaner check, but it still has only 16 years and correlated stocks.
- **Outliers and data quality:** a few microcap, distressed or reverse-split
  rows have extreme returns. Winsorising and the $1 filter reduce this, but they
  also remove some real speculative winners. Results are sensitive to that
  choice.
- **No costs or taxes:** returns are before transaction costs and taxes. A
  timing rule that trades often would do worse after costs.
- **No volume or liquidity filter:** the files have no volume, so the study
  cannot test whether a drawdown was tradable or whether volume confirmed the
  recovery.
- **Adjusted close only:** the study uses adjusted close, not intraday or
  total-return accounting beyond the data provider's adjustment.
- **Not a full 20 years:** broad data starts in 2010; only 10 tickers have
  pre-2009 data. The useful broad record is 2010-2025.
- **Wide price file:** only about 2 years of history and a median start in
  2025-05. It is not used for the 1-year forward tests.

## 9. Files

- `scratch/buyzone_price.py`: loads the price files, builds the panel and prints
  every table in this report.
- `reports/buyzone_research/price_history.md`: this report.
