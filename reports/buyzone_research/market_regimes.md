# Market regimes and the buy zone, 2000-2025

Research only, 2026-12-16. No frozen signal, weight, score, rank, buy-zone
test, panel, report or app file was changed.

Files:
- `scratch/buyzone_regimes.py`
- `reports/buyzone_research/market_regimes.md`

## Bottom line

The 20-year record does **not** support a simple “buy the dip” rule. It supports
a **deep-drawdown plus recovery** condition as a candidate filter, not as a
proven rule.

- The best simple price condition is **drawdown of at least 30% and price back
  above the 200-day average**. It has positive winsorised mean excess return in
  all six price periods from 2010-2025, 12 of 16 positive November years, and it
  survives dropping sub-$1 names. But it has small samples, a negative median in
  most periods, one very large 2015-2019 result, and a t-stat near 2.0. That is
  below the `t > 3.0` hurdle for a new factor.
- Plain drawdown of 20% or 30% is mixed. It is negative in 2021 and 2023-2025,
  and the median is negative in every period.
- Being below the 200-day average alone, being above it alone, positive 12-1
  momentum, RSI below 40, and drawdown plus momentum are not reliable 1-year
  buy signals in this data.
- Market regimes rotate hard. Value, size, profitability, investment and momentum
  each had large positive and large negative stretches from 2000 to 2025. A
  buy-zone formula should not depend on one style or on a fixed 20-year cycle.

The important data limit: the broad individual-stock price panel starts in
2010. The years 2000-2009 are covered by the Fama-French market and factor
returns, not by a broad stock-by-stock price study.

## 1. Data and method

### Market and factors

`data/factors.csv` holds monthly Fama-French factors from 1927-01 to 2026-10.
The study uses 2000-01 to 2025-12 (313 months once 1999-12 is added to seed the
index).

- **Market total return** = `mkt_rf + rf`, in percent. This is the Fama-French
  US market factor plus the risk-free rate, not the S&P 500 index.
- **Drawdown episode**: peak month, trough month, and recovery month when the
  monthly total-return index first regains its prior peak. Episodes at -10% and
  -15% thresholds are listed.
- **Period maximum drawdown**: computed inside each period, not against the
  peak from 2000.
- **Factor returns** (`SMB`, `HML`, `RMW`, `CMA`, `UMD`) are long-short monthly
  percent returns compounded within each period.

### Individual stock price study

The price panel comes from `cache/daily_*.csv` and `cache/tiingo2_*.csv`, using
the same loader as `scratch/buyzone_price.py`:

- 1,738 tickers with at least 260 daily rows.
- 265,260 month-end rows with a 1-year forward return.
- 2010-01-29 to 2025-11-28, 191 months.
- 16 non-overlapping November cohorts, 2010-2025.
- 149 tickers end before 2026, so some delisted and acquired names are present,
  but coverage is incomplete and grows from 648 tickers in 2010 to 1,604 in 2025.

For each month-end, features use only data up to that date: drawdown from the
52-week high, distance from the high since 2000, price against the 200-day
average, 12-1 momentum, volatility and RSI(14). The forward return is the close
12 months later divided by the month-end close, minus 1.

The main tables use the **November cohort**: one observation per ticker per
year, so the 1-year windows do not overlap. “Mean excess (w)” is the mean
forward return minus the equal-weight panel average in the same month, winsorised
at the pooled 1st and 99th percentiles. “Median excess” is the raw median minus
the same-month average.

Read the **All observations** row as the baseline in each period. Its winsorised
mean excess is negative because the equal-weight mean is pulled up by the right
tail. A rule is useful only if it is above that baseline in the same period.

## 2. Major drawdowns and recoveries, 2000-2025

| # | Peak | Trough | Recovery | Drawdown | Months to trough | Months to recover |
|---:|---|---|---|---:|---:|---:|
| 1 | 2000-08 | 2002-09 | 2006-09 | -45.0% | 25 | 48 |
| 2 | 2007-10 | 2009-02 | 2012-02 | -50.3% | 16 | 36 |
| 3 | 2018-09 | 2018-12 | 2019-04 | -14.5% | 3 | 4 |
| 4 | 2020-01 | 2020-03 | 2020-07 | -20.2% | 2 | 4 |
| 5 | 2021-12 | 2022-09 | 2023-12 | -24.8% | 9 | 15 |

Episodes at or below -15% are the same as the four largest rows: 2000-2002,
2007-2009, 2020 and 2022. The 2018 decline was -14.5% and does not enter the
-15% list.

Two corrections sit inside larger recovery episodes:

- The 2011 correction ran from **2011-04 to 2011-09**, a local drawdown of
  **-17.6%**. It is inside the 2007-2012 recovery episode because the market had
  not regained its 2007 peak.
- The 2015-2019 period had a local maximum drawdown of **-14.5%** from
  **2018-09 to 2018-12**.

The 2022 episode has two useful measures: the global peak-to-trough decline was
**-24.8%** from **2021-12 to 2022-09**, while the local 2022 peak-to-trough
decline was **-20.5%** from **2022-03 to 2022-09**.

## 3. Annual market total returns, 2000-2025

| Year | Return | Year | Return |
|---:|---:|---:|---:|
| 2000 | -11.6% | 2013 | +35.2% |
| 2001 | -11.2% | 2014 | +11.7% |
| 2002 | -21.1% | 2015 | +0.2% |
| 2003 | +31.7% | 2016 | +13.6% |
| 2004 | +11.9% | 2017 | +22.3% |
| 2005 | +6.1% | 2018 | -5.0% |
| 2006 | +15.4% | 2019 | +30.6% |
| 2007 | +5.7% | 2020 | +24.1% |
| 2008 | -36.6% | 2021 | +24.0% |
| 2009 | +28.5% | 2022 | -19.8% |
| 2010 | +17.4% | 2023 | +26.7% |
| 2011 | +0.5% | 2024 | +25.1% |
| 2012 | +16.3% | 2025 | +17.6% |

Five calendar years were negative: 2000, 2001, 2002, 2008 and 2022. The worst
year was 2008 at **-36.6%**. The best year was 2013 at **+35.2%**.

## 4. Regime returns and factor rotation

Market total return is compounded inside each period. Factor columns are
long-short cumulative returns. The local peak and trough define the period
maximum drawdown.

| Period | Name | Months | Market total | Market annual | Local peak | Local trough | Local max DD | SMB | HML | RMW | CMA | UMD |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2000-2002 | Dot-com bust | 36 | -38.1% | -14.8% | 2000-08 | 2002-09 | -45.0% | +38.4% | +85.0% | +69.1% | +81.3% | +34.0% |
| 2003-2007 | Recovery and bull | 60 | +90.9% | +13.8% | 2007-10 | 2007-12 | -5.0% | +18.8% | +11.9% | -1.8% | +0.3% | +8.7% |
| 2008-2009 | Global financial crisis | 24 | -18.6% | -9.8% | 2008-05 | 2009-02 | -45.9% | +13.7% | -1.5% | +25.9% | +3.2% | -43.9% |
| 2010-2014 | Post-GFC recovery | 60 | +107.4% | +15.7% | 2011-04 | 2011-09 | -17.6% | +6.3% | -4.0% | +4.0% | +15.6% | +20.5% |
| 2015-2019 | Expansion, two corrections | 60 | +72.7% | +11.5% | 2018-09 | 2018-12 | -14.5% | -12.0% | -20.2% | +8.7% | -13.0% | +7.5% |
| 2020 | COVID crash and recovery | 12 | +24.1% | +24.1% | 2020-01 | 2020-03 | -20.2% | +5.6% | -30.6% | -2.3% | -8.7% | -1.0% |
| 2021 | Post-COVID bull | 12 | +24.0% | +24.0% | 2021-08 | 2021-09 | -4.4% | -1.5% | +22.3% | +24.3% | +10.1% | -2.8% |
| 2022 | Inflation bear | 12 | -19.8% | -19.8% | 2022-03 | 2022-09 | -20.5% | -1.1% | +31.6% | +7.6% | +28.9% | +19.8% |
| 2023-2025 | AI/recovery bull | 36 | +86.5% | +23.1% | 2023-07 | 2023-10 | -9.1% | -20.9% | -10.3% | -6.0% | -27.2% | -9.7% |

Read the factor columns as a rotation, not a ranking:

- **2000-2002:** value (`HML +85.0%`), investment (`CMA +81.3%`), profitability
  (`RMW +69.1%`), size (`SMB +38.4%`) and momentum (`UMD +34.0%`) all rose while
  the market fell `-38.1%`.
- **2008-2009:** momentum crashed (`UMD -43.9%`), while profitability
  (`RMW +25.9%`) and size (`SMB +13.7%`) were positive. Value was roughly flat
  (`HML -1.5%`).
- **2015-2019:** value (`HML -20.2%`), size (`SMB -12.0%`) and investment
  (`CMA -13.0%`) lagged, while profitability (`RMW +8.7%`) and momentum
  (`UMD +7.5%`) were positive.
- **2020:** value fell `-30.6%` while the market rose `+24.1%`. Growth beat value.
- **2022:** value (`HML +31.6%`), investment (`CMA +28.9%`), momentum
  (`UMD +19.8%`) and profitability (`RMW +7.6%`) were positive while the market
  fell `-19.8%`.
- **2023-2025:** size (`SMB -20.9%`), investment (`CMA -27.2%`), value
  (`HML -10.3%`), profitability (`RMW -6.0%`) and momentum (`UMD -9.7%`) were
  all negative while the market rose `+86.5%`. Mega-cap growth led.

No single style worked across the whole 20 years. A formula that only rewards
cheapness, only rewards momentum, or only rewards quality would have had long
periods of underperformance.

## 5. Buy-zone rules by price-history period, 2010-2025

Values are winsorised mean excess return in the November cohort. In parentheses
is the number of positive years in that period. There are 5 years in 2010-2014,
5 in 2015-2019, 1 each in 2020, 2021 and 2022, and 3 in 2023-2025.

| Rule | 2010-2014 | 2015-2019 | 2020 | 2021 | 2022 | 2023-2025 | Positive years |
|---|---:|---:|---:|---:|---:|---:|---:|
| All observations (baseline) | -0.7% (1/5) | -1.4% (0/5) | -3.7% (0/1) | -0.3% (0/1) | -0.3% (0/1) | -2.7% (0/3) | 1/16 |
| Drawdown >= 20% | +0.2% (3/5) | +1.1% (3/5) | +2.1% (1/1) | -0.2% (0/1) | +2.6% (1/1) | -2.8% (1/3) | 9/16 |
| Drawdown >= 30% | +1.1% (3/5) | +4.2% (4/5) | +10.0% (1/1) | -2.9% (0/1) | +4.4% (1/1) | -0.7% (1/3) | 10/16 |
| Drawdown >= 20% and above 200-day | -1.6% (2/5) | +10.9% (5/5) | +4.9% (1/1) | +2.5% (1/1) | +5.6% (1/1) | -2.2% (1/3) | 11/16 |
| **Drawdown >= 30% and above 200-day** | **+4.2% (3/5)** | **+27.3% (4/5)** | **+11.8% (1/1)** | **+12.5% (1/1)** | **+10.3% (1/1)** | **+0.8% (2/3)** | **12/16** |
| Drawdown >= 20% and momentum > 0 | +2.0% (2/5) | +6.7% (2/5) | +11.7% (1/1) | +1.6% (1/1) | -2.5% (0/1) | -2.4% (1/3) | 7/16 |
| Drawdown >= 20% and RSI < 40 | +2.9% (3/5) | -1.2% (3/5) | -20.0% (0/1) | +2.1% (1/1) | +9.4% (1/1) | -0.7% (1/3) | 9/16 |
| At/below 200-day average | -0.6% (3/5) | -1.5% (2/5) | -11.1% (0/1) | +2.5% (1/1) | +0.7% (1/1) | -4.7% (1/3) | 8/16 |
| Above 200-day average | -0.8% (2/5) | -1.4% (1/5) | -2.7% (0/1) | -2.1% (0/1) | -1.0% (0/1) | -1.5% (0/3) | 3/16 |
| 12-1 momentum > 0 | -0.5% (2/5) | -1.6% (2/5) | -3.0% (0/1) | +0.6% (1/1) | -4.1% (0/1) | -1.7% (1/3) | 6/16 |
| 12-1 momentum top 20% | +0.5% (2/5) | +1.9% (4/5) | +1.1% (1/1) | +0.9% (1/1) | -3.7% (0/1) | +1.9% (2/3) | 10/16 |

Key readings:

- **Drawdown >= 30% and above 200-day** is the only rule positive in all six
  periods. Its 2015-2019 result (`+27.3%`) is much larger than the others and
  drives the headline. Its median excess was still negative in four of six
  periods (`-6.7%`, `-3.1%`, `-4.5%`, `-7.6%`, `+1.8%`, `-2.3%`). The sample is
  small: 27, 47, 144, 12, 64 and 91 November observations by period.
- **Drawdown >= 20% and above 200-day** is positive from 2015 to 2022 but
  negative in 2010-2014 (`-1.6%`) and 2023-2025 (`-2.2%`). It is not a
  universal rule.
- **Drawdown >= 20% alone** is around zero to weakly positive in most periods
  and negative in 2021 and 2023-2025. The median is negative in every period.
- **Drawdown >= 30% alone** is stronger than 20%, but negative in 2021 and
  2023-2025.
- **Momentum, trend and RSI** do not work as standalone 1-year buy signals.
  Above the 200-day average is positive in only 3 of 16 years; 12-1 momentum > 0
  is positive in 6 of 16. RSI < 40 had a `-20.0%` mean excess in 2020.

### Sub-$1 robustness

Dropping observations with a close below $1 leaves the main conclusion intact:

- **Drawdown >= 30% and above 200-day** stays positive in every period:
  `+3.4%`, `+26.5%`, `+11.8%`, `+12.5%`, `+10.3%`, `+1.0%`.
- **Drawdown >= 20%** becomes slightly negative in 2010-2014 (`-0.3%`) and
  stays negative in 2023-2025 (`-3.0%`).
- **Drawdown >= 20% and above 200-day** stays negative in 2010-2014 (`-2.2%`)
  and 2023-2025 (`-2.1%`).

So the deep-drawdown-plus-recovery result is not just sub-$1 microcaps, but it
is still based on a small number of observations and a right-skewed return
distribution.

## 6. Rules in different market drawdown states

Each cell is winsorised mean excess return for November cohort observations,
with the number of observations in brackets. Market state comes from the
Fama-French total-return index at that month-end:

- **Near high:** market is less than 5% below its prior peak.
- **Correction:** market is 5% to 15% below its peak.
- **Bear:** market is 15% to 25% below its peak.
- No November observation had the market 25% or more below its peak.

| Rule | Near high (>-5%) | Correction (-5% to -15%) | Bear (-15% to -25%) |
|---|---:|---:|---:|
| All observations | -1.8% (17,473) | -0.6% (4,266) | +0.0% (642) |
| Drawdown >= 20% | -0.4% (4,024) | +0.3% (1,787) | -7.5% (107) |
| Drawdown >= 30% | +2.2% (2,081) | +1.7% (992) | -12.2% (37) |
| Drawdown >= 20% and above 200-day | +2.6% (814) | +6.0% (245) | +7.3% (14) |
| Drawdown >= 30% and above 200-day | +8.9% (303) | +10.9% (79) | -3.7% (3) |
| Drawdown >= 20% and momentum > 0 | +3.2% (1,024) | -2.7% (260) | -4.3% (18) |
| Drawdown >= 20% and RSI < 40 | -0.2% (1,030) | -5.2% (197) | -11.6% (36) |
| At/below 200-day average | -2.3% (5,242) | -0.4% (2,070) | -4.5% (172) |
| Above 200-day average | -1.7% (11,945) | -0.8% (2,164) | +1.9% (463) |
| 12-1 momentum > 0 | -1.4% (11,194) | -1.6% (1,643) | +2.7% (345) |
| 12-1 momentum top 20% | +1.5% (3,414) | -1.4% (721) | +3.1% (85) |

Key readings:

- **In a market bear, drawdown-only rules did badly.** Drawdown >= 30% averaged
  `-12.2%` excess in bear months; drawdown >= 20% averaged `-7.5%`.
- **The 200-day recovery filter helped in corrections.** Drawdown >= 20% and
  above 200-day averaged `+6.0%` in corrections and `+2.6%` near highs, versus
  `-0.4%` and `+0.3%` for drawdown alone. In bear months it was `+7.3%`, but
  only 14 observations.
- **Drawdown >= 30% and above 200-day** had `+8.9%` near highs, `+10.9%` in
  corrections and `-3.7%` in bears. The bear cell has only 3 observations, so it
  is an anecdote, not evidence.
- **Momentum and 200-day trend alone** were not defensive. At/below 200-day
  averaged `-4.5%` in bears; above 200-day averaged `+1.9%` in bears but was
  negative near highs and in corrections.

## 7. What the 20-year record supports

1. **A deep-drawdown recovery filter is a reasonable candidate.** The combination
   of a 30% drawdown and price back above the 200-day average has the best record
   in the 2010-2025 price panel: positive in all six periods, 12 of 16 positive
   November years, and robust to dropping sub-$1 names. It is a confirmation
   filter, not a standalone buy signal.
2. **A 20% drawdown alone is not enough.** It is mixed, median-negative, and
   negative in the 2021 and 2023-2025 periods. A 30% drawdown alone is better but
   still negative in two periods.
3. **Trend confirmation helps after a deep fall.** Requiring the price to recover
   above the 200-day average improved results in 2015-2022 and in market
   corrections. It did not help in 2010-2014 or 2023-2025, so it should be one
   gate among several, not the only gate.
4. **Style factors rotate sharply.** The 2000-2002 bust rewarded value, size,
   profitability and investment. The 2008-2009 crisis hurt momentum badly. The
   2015-2019 expansion rewarded profitability and momentum, not value or size.
   2020 crushed value. 2022 rewarded value, investment and momentum. 2023-2025
   rewarded mega-cap growth and hurt size, value, profitability and investment.
   A buy-zone formula should be multi-factor and should not assume one style
   will always lead.
5. **Market drawdowns are not short or uniform.** The 2000-2002 and 2008-2009
   declines took 48 and 36 months to recover. The 2020 decline took 4 months;
   the 2022 decline took 15 months. A rule that waits for deep drawdowns can sit
   through long recovery periods. Staged entry and a recovery condition are more
   defensible than an all-in trigger at one drawdown level.
6. **The factor record is long enough to show regime change, not to time it.**
   From 2000 to 2025 the market had two long bear/recovery cycles, a decade-long
   expansion with two corrections, a two-month crash, and a sharp inflation
   bear. A fixed “20-year cycle” would have missed the timing of all of them.

## 8. What the 20-year record does not support

1. **It does not support “buy any 20% or 30% drawdown.”** The median excess is
   negative in every period for both rules, and both are negative in 2021 and
   2023-2025.
2. **It does not support below-200-day or above-200-day alone.** Below the
   200-day average is negative in four of six periods; above it is negative in
   five of six.
3. **It does not support 12-1 momentum as a 1-year buy signal.** Positive
   momentum is negative in five of six periods; the top quintile is mixed and
   had `-3.7%` in 2022.
4. **It does not support RSI < 40 or drawdown-plus-momentum as robust rules.**
   RSI < 40 had `-20.0%` in 2020; drawdown >= 20% plus momentum > 0 was negative
   in 2022 and 2023-2025.
5. **It does not support a fixed 20-year market cycle.** Factor leadership
   changed repeatedly, and the major drawdowns and recoveries do not fit a
   regular 20-year clock.
6. **It does not prove the candidate buy-zone formula.** The deep-drawdown
   recovery rule has a t-stat near 2.0, small samples, a right-skewed return
   distribution, and one dominant 2015-2019 period. It needs a new sample or a
   forward record before it can replace a frozen rule.
7. **It does not cover 2000-2009 stock-by-stock price rules.** The broad price
   panel starts in 2010; only 10 tickers have data before 2009. The 2008-2009
   crash is covered by market factors and by a few names, not by the 1,738-stock
   panel.

## 9. Caveats

- **Factor data vs S&P 500:** the market series is the Fama-French US market
  total return (`mkt_rf + rf`), not the S&P 500 index. The drawdown dates and
  magnitudes can differ slightly from S&P 500 figures.
- **Monthly data:** intra-month drawdowns are not measured. A monthly -20%
  drawdown can hide a larger intra-month low. The 2020 COVID crash and the 2022
  bear market may look shorter than daily data would show.
- **Price panel coverage:** 1,738 tickers, but coverage grows from 648 in 2010
  to 1,604 in 2025. Early years are narrower and more large-cap-heavy. 149
  tickers end before 2026, so the panel includes some delisted names but not all.
- **Survivorship:** names with no saved file are missing. The 2000-2009 price
  history is not broad enough for a stock-level study.
- **Overlapping windows:** the main tables use the November cohort to avoid
  overlapping 1-year windows, but stocks within a year are correlated and the
  t-statistics are not independent. The pooled monthly results in
  `price_history.md` overlap even more and are descriptive only.
- **Outliers:** forward returns are right-skewed. Winsorising and dropping
  sub-$1 names reduce the problem but also remove some real speculative winners.
  The deep-drawdown result is sensitive to the right tail; the median is often
  negative.
- **No costs or taxes:** returns are before transaction costs and taxes. A rule
  that trades often would do worse after costs.
- **No volume or liquidity filter:** saved daily and Tiingo files are close-only,
  with no volume, open, high or low. The study cannot test whether a drawdown
  recovery was tradable or whether volume confirmed it.
- **No analyst targets or fair values:** this study only sees prices and market
  factors. It cannot test whether a stock was cheap relative to its own fair
  value, or whether an analyst target was reliable. That is covered by the
  candidate-formula and analyst-source reports.
- **Multiple testing:** this study looks at a small, pre-written list of simple
  rules, but the broader project has tried many signals. A `t` near 2.0 is not
  enough after that search history; the `t > 3.0` hurdle is the relevant bar.

## 10. Implications for the refined buy-zone formula

The candidate formula in `reports/buyzone_research/formula_candidate.md` uses a
confidence-adjusted safe buy, a historical ceiling penalty and a trend/falling
knife gate. This regime study supports three parts of that design:

1. **Keep a trend/recovery gate.** Do not buy only because the price is far
   below fair value or far below its high. Requiring recovery above the 200-day
   average after a deep drawdown had the best record in the 2010-2025 price
   panel.
2. **Penalise deep drawdowns that are still falling.** In market bears,
   drawdown-only rules were negative. The falling-knife gate is supported by the
   data, even though the exact threshold is judgment.
3. **Do not rely on one style factor.** Value, quality, size and momentum each
   had long losing stretches. The formula should use quality and valuation as
   separate gates, not as a single “cheap” or “good” score.

The study does **not** support:

- a fixed 20% or 30% safe-buy discount applied to every stock regardless of
  trend or market state;
- a rule that buys any stock below its 200-day average;
- a rule that uses 12-1 momentum alone;
- a rule that assumes the next 20 years will look like 2000-2025 or like any one
  regime in that period.

The practical next step is to test the candidate formula on a point-in-time
sample that includes the 2000-2009 period and delisted names, not to tune the
thresholds on the same 2010-2025 data.

## 11. Reproduce

```bash
.venv/bin/python scratch/buyzone_regimes.py
```

The script reads `data/factors.csv` and the saved price files, prints all tables
in this report, and writes no data.
