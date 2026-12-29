# Worker round five: great-investor trades and 10 investor-based buy-zone ideas

Date: 2026-12-29. Research only. I did not change the frozen score, weights,
ranks, bucket, buy-zone rule, alerts, `reports/decisions.md`, production code,
`data/investor_*` or another worker's files. Files written are listed at the
end.

## 1. Bottom line

- I fetched **long SEC 13F history for 22 investors**: **1,041 filings**,
  **54 quarter-ends** from **2013-06-30 to 2026-09-30**, **57,772 mapped stock
  rows**. This includes **Warren Buffett (Berkshire)**, **Charlie Munger
  (Daily Journal)**, and 20 other value, hedge-fund and growth investors (see
  section 2).
- **What they bought was mostly not a deep dip.** Across **3,258 NEW positions**
  with one-year price data, the median buy was only **9.9% below its 52-week
  high**. **38.6%** were at least 15% off the high; **64.9%** were above the
  200-day average. The median prior-year return was **+14.5%**. Over the next
  year the median return was **+14.3%**, but the median excess return versus
  the US market was **-1.9 points** and only **47.4% beat the market**.
- **Value-style funds bought more dips than hedge/growth funds** (median
  **15.6%** off high; **51.1%** were 15%+ off high; only **48.9%** above the
  200-day average). Their one-year median excess was **-3.4 points** and
  **45.6%** beat the market. So "they bought a dip" did not make the average
  value-fund buy a market-beating buy.
- **Buffett (61 NEW positions with prices):** median **9.0%** off high,
  **36.1%** at least 15% off high, **62.3%** above the 200-day average, median
  prior year **+6.6%**, median next year **+11.9%**, median excess **-1.0
  point**, **47.5%** beat the market. His first reported Apple buy (2016 Q1)
  was **16.6% off high and below the 200-day average**; the next year was
  **+34.6%** and **+15.3 points** over the market. Many other buys did worse
  than the market over the next year.
- **Munger / Daily Journal:** the 2013-2026 filings show only **one NEW buy**:
  **Alibaba (BABA) in 2021 Q1** at a reported **$226.73** per share (adjusted
  close **$213.36**), **28.5% off its high and below the 200-day average**.
  He added in 2021 Q3 and Q4. One year after the first buy BABA was about
  **$102** (adjusted); that is **-52%** and **-62.6 points** versus the
  market. One year later it was about **$96**. Daily Journal's Wells Fargo,
  Bank of America and US Bancorp positions were already held at the first
  saved filing (2013), so they are not "new buys" in this window.
- **63 concrete examples** for 21 investors are in section 3 (including
  Buffett, Munger and 19 others).
- **All 10 pre-registered investor buy-zone ideas failed to be a good rule**
  (section 5). One row, **R02** ("Value fund NEW/ADD in the latest known
  quarter + above 200-day average"), met the harness strict test **in the
  large-cap panel only** (+4.1 points, t 3.14, shuffle p 0.003, Bonferroni
  p 0.033, 34 names/year, strict pass).
  But it **failed in the broad long-price universe** (-0.2 points), in current
  large caps (-1.3 points), in mid caps (thin, 3.3 names/year), and even on
  the same large-panel rows when I switched from the panel return column to
  price-derived one-year returns (+2.8 points, t 2.37, second half +0.8,
  not strict). So it is **not robust** and I do not call it a working rule.
  The best other near-miss, **R05** (two or more Value funds buying the same
  name in the latest quarter), was +11.1 points and t 2.99 in large caps, but
  Bonferroni p was 0.056 (misses strict) and the broad universe gave +3.5
  points with a negative first half. Copying Buffett/Munger buys (R08) was
  **negative** in the tests.
- **Current snapshot:** none of SWK, SPOK or ECPG has a tracked active or
  value-fund holder in the Q3 2026 13F data. They are held only by large index
  or multi-strategy firms (BlackRock, State Street, Fidelity, Citadel,
  Millennium and so on) at tiny weights (0.00-0.02%). HRB and MCY have no
  tracked holder at all among the 30 saved managers. This is **not** investor
  confirmation for the three names.

## 2. Data fetched, method and limits

### What I fetched

I used SEC EDGAR submissions pages (recent plus older pages; free, no key)
and the saved 13F XML parser in `tools/smart_money.py`. Raw filings are in the
shared ignored cache `cache/smart_money/history_raw/`; outputs are in
`scratch/worker_round5_investors/`.

- **22 investors:** Berkshire (Buffett), Daily Journal (Munger), Baupost
  (Klarman), Himalaya (Li Lu), Dalal Street (Pabrai), Akre, Fundsmith (Terry
  Smith), Fairfax (Watsa), Harris/Oakmark (Nygren), Dodge & Cox, Pershing
  (Ackman), Appaloosa (Tepper), Third Point (Loeb), Icahn, Duquesne
  (Druckenmiller), Scion (Burry), Tiger Global, Soros, Coatue, Baillie
  Gifford, ARK and Thiel.
- **Window:** 2013-06-30 to 2026-09-30 (54 quarters). 13F XML starts in 2013;
  Berkshire's older text filings for 2010-2013 could not be parsed, so I
  stopped at the XML era. Berkshire's older submissions page was used, so its
  history starts in 2013, not 2017.
- **Coverage:** **1,041 filings ok; 6 failed** (all Thiel: 2019-12, 2020 Q1,
  Q2, Q3, 2025-12, 2026-03). Start dates vary: Pershing only 2025-06 onward;
  Himalaya 2016-12; Scion 2015-12; Thiel partial; most others 2013-06.
  **57,772 mapped stock rows**.
- **Unmapped value:** on average **17.5%** of reported value did not map to a
  ticker. It is 0% for Daily Journal, 3% for Berkshire, 7-8% for Fundsmith,
  Himalaya and Akre, but 37-44% for Fairfax, Dalal, Thiel and Baupost. Early
  years are worse (30-38% in 2013-2017, about 1-4% by 2025-2026) because
  delisted or renamed old holdings are not in the current ticker/CUSIP maps.
  That is a survivorship bias in **which names are measured**; major holdings
  are mostly mapped. Treat the history as good coverage, not a complete
  census.
- **Data fixes I made inside my scratch analysis only:**
  - Daily Journal's Q3 2025 filing shows 19,500 BABA shares, but the value
    ($34.85m) and the $178.73 quarter-end price imply **195,000**, which is
    also the count before and after. I set the Q3 2025 count to 195,000 so it
    does not create a fake sell and re-buy.
  - BABA is not in the saved long price cache. I saved daily BABA prices from
    Yahoo's chart API into `extra_prices/BABA.csv` (free; used only for the
    Munger example).
  - I did **not** overwrite `data/investor_*`. I noted, but did not fully
    clean, a few bad filer rows (for example Duquesne 2013 rows where value
    equals shares, and occasional CUSIP/name mix-ups). These add noise to the
    long history. The 63 examples were checked against current company names.
- **What a 13F cannot show:** no trade date, no cost basis, no reason, no
  shorts, and no intra-quarter timing. **"What price did they buy" can only be
  answered as reported price per share at quarter end (reported value divided
  by shares) and the quarter-end close.** It is not the price paid. The
  reported price is unadjusted; the close used for returns is split- and
  dividend-adjusted. This is stated beside every example.

### Method

- NEW/ADD/TRIM/SELL is a comparison of two **adjacent** quarter-end filings.
  A missing quarter in between is not treated as NEW. Only stock lines
  (no options) with trade value >= $1 million are kept as events.
- Price data: `fetch_13f_history.PriceBook` (saved `wide_prices.parquet` plus
  long daily/Tiingo closes, with obvious >4x upward jumps rebased). One-year
  before and one-year/two-year after are matched within 14 days of the target
  date. Excess is versus the Fama-French US market total return
  (`data/factors.csv`, next 12 monthly returns from the report month).
- **Descriptive history is measured from quarter end** (that is what "the
  year after the buy" can show). It is **not** an investable return, because
  the 13F was not public until up to 45 days later.
- **Tested rules are actionable**: each year's decision is in July, and the
  signal uses only 13F filings actually **filed on or before** the decision
  date (normally Q1, filed by May 15; Q2 is not public until August). No
  lookahead is used. Entry is the July price, return is the next 12 months.
- Priced NEW events: **3,258 of 5,773 (56%)** have both one-year-after price
  and off-high data. Missing prices are mostly delisted, renamed or small
  names outside the saved 1,766-ticker price cache. 2,987 unique ticker-period
  NEW events are available after grouping managers.

## 3. What the trades show (descriptive, not a tested rule)

### All NEW positions with prices

| Group | n | Median prior 1y % | Median off-high % | >=15% off high % | Above 200DMA % | Median next 1y % | Mean next 1y % | Next 1y positive % | Median excess vs mkt pp | Beat market % |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ALL NEW events (priced) | 3258 | 14.5 | 9.9 | 38.6 | 64.9 | 14.3 | 21.3 | 67.6 | -1.9 | 47.4 |
| Value-style funds | 513 | 1.0 | 15.6 | 51.1 | 48.9 | 13.1 | 19.7 | 68.0 | -3.4 | 45.6 |
| Hedge/Growth funds | 2745 | 17.3 | 9.1 | 36.3 | 67.9 | 14.6 | 21.6 | 67.6 | -1.6 | 47.7 |
| off-high 0-10% off high | 1644 | 31.3 | 3.3 | 0.0 | 97.6 | 13.3 | 19.6 | 69.5 | -0.2 | 49.7 |
| off-high 10-20% | 646 | 7.1 | 14.6 | 44.9 | 57.3 | 12.7 | 15.5 | 65.8 | -5.4 | 42.6 |
| off-high 20-30% | 408 | -9.1 | 24.7 | 100.0 | 22.1 | 16.0 | 19.1 | 69.1 | -3.5 | 45.1 |
| off-high 30%+ | 560 | -31.3 | 41.3 | 100.0 | 9.1 | 19.2 | 34.8 | 63.4 | -2.6 | 47.7 |
| above 200DMA | 2115 | 28.8 | 4.9 | 12.5 | 100.0 | 13.8 | 20.9 | 68.7 | -0.6 | 49.3 |
| below 200DMA | 1143 | -12.3 | 28.2 | 86.9 | 0.0 | 15.2 | 22.2 | 65.8 | -4.7 | 43.8 |

Reading:

- The typical great-investor NEW buy was **near its high and in an uptrend**,
  not in a deep dip: median 9.9% off the 52-week high, 65% above the 200-day
  average, median prior year +14.5%.
- **Near-high buys had the best beat rate** (49.7% for 0-10% off high). The
  10-20% off-high group was the weakest (median excess -5.4 points, 42.6%
  beat). Deep dips (30%+) had the highest mean next-year return (+34.8%) but
  the median was only +19.2% and 47.7% beat the market; a few huge winners
  pull the mean up. The data do **not** say "the deeper the dip, the better".
- **Below the 200-day average buys** had a median excess of -4.7 points and
  43.8% beat the market, versus -0.6 points and 49.3% for above-200DMA buys.
- Individual buyers differ a lot. Buffett's buys look like the average
  (median 9.0% off high, 47.5% beat). Baupost and Scion bought deeper dips
  (median 21.8% and 25.2% off high) and below 200DMA. Duquesne bought
  momentum (77.8% above 200DMA). The small samples (Dalal 6, Himalaya 7,
  Thiel 4, Himalaya 9, Daily Journal 1) cannot show skill.

### By fund (priced NEW positions)

| Fund | Priced NEW | Median prior 1y % | Median off-high % | >=15% off high % | Above 200DMA % | Median next 1y % | Median excess pp | Beat market % |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| soros | 958 | 16.0 | 9.1 | 34.2 | 67.1 | 12.6 | -3.9 | 44.3 |
| duquesne | 541 | 25.5 | 6.7 | 27.5 | 77.8 | 17.2 | 1.0 | 51.6 |
| coatue | 347 | 15.2 | 13.5 | 47.8 | 61.7 | 12.1 | -2.8 | 48.4 |
| thirdpoint | 279 | 19.1 | 6.8 | 28.3 | 74.2 | 15.1 | -0.3 | 49.5 |
| harris | 179 | -0.2 | 16.2 | 51.4 | 48.6 | 9.8 | -6.0 | 39.7 |
| baillie | 177 | 18.3 | 8.5 | 37.9 | 66.7 | 14.0 | -4.8 | 41.2 |
| appaloosa | 171 | 9.6 | 12.7 | 45.0 | 60.8 | 21.2 | -0.1 | 49.7 |
| scion | 94 | -4.6 | 25.2 | 66.0 | 37.2 | 18.9 | -1.1 | 48.9 |
| tiger | 83 | 21.9 | 7.5 | 36.1 | 69.9 | 22.6 | 6.8 | 62.7 |
| baupost | 77 | -9.7 | 21.8 | 67.5 | 33.8 | 14.4 | -0.0 | 49.4 |
| ark | 69 | 31.3 | 7.6 | 33.3 | 75.4 | 14.3 | 2.4 | 53.6 |
| dodge | 63 | -1.5 | 16.0 | 50.8 | 44.4 | 10.9 | -2.8 | 49.2 |
| berkshire | 61 | 6.5 | 9.0 | 36.1 | 62.3 | 11.9 | -1.0 | 47.5 |
| fundsmith | 57 | 11.2 | 12.3 | 43.9 | 49.1 | 20.3 | -0.6 | 49.1 |
| fairfax | 40 | -0.6 | 21.3 | 55.0 | 52.5 | 12.2 | -6.1 | 47.5 |
| icahn | 22 | -10.1 | 21.7 | 59.1 | 45.5 | 4.3 | -12.2 | 22.7 |
| akre | 20 | 21.1 | 12.3 | 45.0 | 65.0 | 9.7 | -2.1 | 40.0 |
| himalaya | 9 | 8.6 | 8.7 | 44.4 | 66.7 | 34.6 | 10.7 | 66.7 |
| dalal | 6 | 13.9 | 15.3 | 50.0 | 66.7 | 56.6 | 39.4 | 66.7 |
| thiel | 4 | 16.4 | 11.3 | 50.0 | 50.0 | 14.5 | -2.5 | 50.0 |
| dailyjournal | 1 | 16.6 | 28.5 | 100.0 | 0.0 | -52.0 | -62.6 | 0.0 |

Pershing has 16 NEW positions (>= $1m) in its six saved quarters
(2025-06 onward), but none has price data for a one-year forward check.
Munger/Daily Journal has only the one Alibaba NEW.

### 63 concrete examples: what price, the year before, the year after

Selection rule (not based on outcome): all Berkshire NEW positions in the
largest-value cut plus its largest ADDs, the first reported Berkshire Apple
buy, every Daily Journal NEW/ADD, and the largest one or two NEW positions for
each other fund. Full rows with the **low and high of the year before and the
year after** are in `scratch/worker_round5_investors/examples_table.csv`.
Columns: `reported_price_share` = 13F value/shares at quarter end (raw);
`px_close_entry` = split/dividend-adjusted close at quarter end;
`px_1y_before` / `px_1y_after` / `px_2y_after` = adjusted close about 1/2
years later; `prior_1y_pct` and `next_1y_pct` = raw price moves;
`excess_ff_1y` = next-year move minus US market, in points; `off_high_pct` =
distance from the 52-week high at the quarter end; `trend` = above/below the
200-day average. Prices adjusted for later splits explain rows where
reported price is many times the entry close (for example Apple, Amazon,
Alphabet, Paccar).

| fund_label | ticker | issuer_short | period | action | value_m | reported_price_share | px_close_entry | px_1y_before | px_1y_after | px_2y_after | prior_1y_pct | next_1y_pct | excess_ff_1y | off_high_pct | trend |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Berkshire (Buffett) | XOM | Exxon Mobil | 2013-09 | NEW | 3449.3 | 86.0 | 50.5 | 52.3 | 56.8 | 46.3 | -3.4 | 12.4 | -5.1 | 9.0 | <200DMA |
| Berkshire (Buffett) | GS | Goldman Sachs Group | 2013-12 | NEW | 2239.1 | 177.3 | 137.9 | 98.0 | 152.8 | 143.9 | 40.8 | 10.8 | -1.0 | 0.0 | >200DMA |
| Berkshire (Buffett) | PSX | Phillips 66 | 2015-09 | NEW | 4724.7 | 76.8 | 51.1 | 52.6 | 55.2 | 65.4 | -2.9 | 8.0 | -7.1 | 8.3 | >200DMA |
| Berkshire (Buffett) | WFC | Wells Fargo & Co New | 2015-12 | ADD | 26076.7 | 54.4 | 40.1 | 39.4 | 42.6 | 47.8 | 1.8 | 6.3 | -7.2 | 5.9 | <200DMA |
| Berkshire (Buffett) | AAPL | Apple | 2016-03 | NEW | 1069.4 | 109.0 | 24.6 | 27.6 | 33.1 | 39.1 | -10.8 | 34.6 | 15.3 | 16.6 | <200DMA |
| Berkshire (Buffett) | LUV | Southwest Airls | 2016-12 | NEW | 2153.3 | 49.8 | 43.9 | 37.6 | 58.9 | 41.8 | 16.8 | 34.1 | 11.8 | 2.1 | >200DMA |
| Berkshire (Buffett) | BAC | Bank Amer | 2017-09 | NEW | 17205.9 | 25.3 | 20.4 | 12.4 | 24.3 | 24.5 | 64.3 | 19.0 | 0.3 | 0.4 | >200DMA |
| Berkshire (Buffett) | AAPL | Apple | 2017-12 | ADD | 27979.5 | 169.2 | 39.5 | 26.6 | 37.4 | 70.6 | 48.5 | -5.4 | -0.4 | 4.1 | >200DMA |
| Berkshire (Buffett) | AAPL | Apple | 2018-03 | ADD | 40194.7 | 167.8 | 39.3 | 33.1 | 45.5 | 61.3 | 18.6 | 15.7 | 7.2 | 7.7 | >200DMA |
| Berkshire (Buffett) | AAPL | Apple | 2018-06 | ADD | 46639.6 | 185.1 | 43.5 | 33.4 | 48.1 | 88.2 | 30.5 | 10.5 | 1.7 | 4.6 | >200DMA |
| Berkshire (Buffett) | JPM | Jpmorgan Chase & | 2018-09 | NEW | 4024.4 | 112.8 | 90.3 | 74.8 | 97.0 | 82.2 | 20.7 | 7.4 | 5.4 | 4.9 | >200DMA |
| Berkshire (Buffett) | ORCL | Oracle | 2018-09 | NEW | 2134.8 | 51.6 | 45.7 | 42.2 | 49.6 | 54.7 | 8.3 | 8.5 | 6.5 | 1.9 | >200DMA |
| Berkshire (Buffett) | BAC | Bank Amer | 2019-06 | ADD | 26890.2 | 29.0 | 24.2 | 23.0 | 20.3 | 36.0 | 5.1 | -16.0 | -23.9 | 6.9 | >200DMA |
| Berkshire (Buffett) | AAPL | Apple | 2020-09 | ADD | 109358.9 | 115.8 | 112.2 | 53.7 | 137.9 | 135.5 | 108.9 | 23.0 | -8.8 | 13.7 | >200DMA |
| Berkshire (Buffett) | VZ | Verizon Communications | 2020-12 | NEW | 8619.6 | 58.7 | 40.8 | 40.9 | 37.7 | 30.7 | -0.1 | -7.5 | -31.5 | 4.8 | >200DMA |
| Berkshire (Buffett) | CVX | Chevron Corp New | 2020-12 | NEW | 4095.7 | 84.5 | 65.8 | 88.9 | 96.3 | 148.0 | -26.0 | 46.3 | 22.3 | 26.5 | >200DMA |
| Berkshire (Buffett) | OXY | Occidental Pete | 2022-03 | NEW | 7737.8 | 56.7 | 52.7 | 24.6 | 58.4 | 62.9 | 113.9 | 11.0 | 19.8 | 6.9 | >200DMA |
| Berkshire (Buffett) | HPQ | Hp | 2022-03 | NEW | 3792.5 | 36.3 | 30.2 | 25.7 | 25.2 | 27.1 | 17.4 | -16.3 | -7.6 | 8.9 | >200DMA |
| Berkshire (Buffett) | C | Citigroup | 2022-03 | NEW | 2945.3 | 53.4 | 45.5 | 60.1 | 41.6 | 58.9 | -24.4 | -8.5 | 0.3 | 31.6 | <200DMA |
| Berkshire (Buffett) | AAPL | Apple | 2023-03 | ADD | 150975.9 | 164.9 | 162.1 | 170.7 | 168.1 | 220.6 | -5.0 | 3.7 | -26.2 | 7.0 | >200DMA |
| Berkshire (Buffett) | BAC | Bank Amer | 2023-03 | ADD | 29539.6 | 28.6 | 26.0 | 36.6 | 35.2 | 40.1 | -28.9 | 35.3 | 5.4 | 28.9 | <200DMA |
| Berkshire (Buffett) | CB | Chubb Limited | 2024-03 | NEW | 6717.6 | 259.1 | 251.9 | 185.8 | 297.4 | 325.9 | 35.6 | 18.1 | 10.4 | 0.1 | >200DMA |
| Berkshire (Buffett) | DHI | D R Horton | 2025-06 | NEW | 191.5 | 128.9 | 128.9 | 137.0 | 162.9 |  | -5.9 | 26.3 | 3.6 | 32.8 | <200DMA |
| Berkshire (Buffett) | LAMR | Lamar Advertising Co New | 2025-06 | NEW | 141.9 | 121.4 | 121.4 | 106.9 | 156.0 |  | 13.5 | 28.5 | 5.8 | 2.8 | >200DMA |
| Berkshire (Buffett) | LEN | Lennar | 2025-06 | NEW | 779.7 | 110.6 | 110.6 | 138.7 | 90.5 |  | -20.2 | -18.2 | -40.9 | 38.1 | <200DMA |
| Berkshire (Buffett) | NUE | Nucor | 2025-06 | NEW | 856.8 | 129.5 | 129.5 | 153.0 | 222.8 |  | -15.3 | 72.0 | 49.3 | 20.5 | >200DMA |
| Berkshire (Buffett) | UNH | Unitedhealth Group | 2025-06 | NEW | 1572.2 | 312.0 | 312.0 | 480.7 | 415.6 |  | -35.1 | 33.2 | 10.5 | 47.3 | <200DMA |
| Berkshire (Buffett) | GOOGL | Alphabet | 2025-09 | NEW | 4338.4 | 243.1 | 243.1 | 164.6 | 344.1 |  | 47.7 | 41.5 | 27.0 | 4.6 | >200DMA |
| Daily Journal (Munger) | BABA | Alibaba Group Holding Ltd | 2021-03 | NEW | 37.5 | 226.7 | 213.4 | 183.0 | 102.4 | 96.2 | 16.6 | -52.0 | -62.6 | 28.5 | <200DMA |
| Daily Journal (Munger) | BABA | Alibaba Group Holding Ltd | 2021-09 | ADD | 44.7 | 148.1 | 139.3 | 276.7 | 75.3 | 81.4 | -49.6 | -46.0 | -27.5 | 53.3 | <200DMA |
| Daily Journal (Munger) | BABA | Alibaba Group Holding Ltd | 2021-12 | ADD | 71.5 | 118.8 | 111.8 | 219.0 | 86.6 | 71.3 | -49.0 | -22.6 | -2.8 | 56.1 | <200DMA |
| Akre Capital | ADBE | Adobe | 2020-03 | NEW | 362.8 | 318.2 | 318.2 | 266.5 | 475.4 | 455.6 | 19.4 | 49.4 | -15.3 | 17.0 | >200DMA |
| Akre Capital | CRM | Salesforce Com | 2021-06 | NEW | 684.0 | 244.3 | 239.6 | 183.8 | 161.9 | 207.2 | 30.4 | -32.4 | -17.1 | 13.1 | >200DMA |
| Appaloosa (Tepper) | BABA | Alibaba Group Hldg Ltd | 2017-06 | NEW | 520.5 | 140.9 | 132.6 | 74.8 | 175.4 | 164.7 | 77.2 | 32.3 | 16.3 | 2.1 | >200DMA |
| Appaloosa (Tepper) | AMZN | Amazon Com | 2019-03 | NEW | 293.8 | 1780.8 | 89.0 | 72.4 | 97.5 | 154.7 | 23.0 | 9.5 | 18.0 | 12.7 | >200DMA |
| ARK (Wood) | PCAR | Paccar | 2021-03 | NEW | 293.4 | 92.9 | 50.1 | 32.2 | 49.1 | 63.8 | 55.6 | -2.1 | -12.7 | 6.7 | >200DMA |
| Baillie Gifford | GOOG | Google Inc Class C | 2015-09 | NEW | 1913.7 | 607.8 | 30.1 | 28.5 | 38.5 | 47.2 | 5.7 | 27.8 | 12.7 | 9.6 | >200DMA |
| Baupost (Klarman) | EBAY | Ebay | 2018-12 | NEW | 589.5 | 28.1 | 24.7 | 33.2 | 32.2 | 45.5 | -25.6 | 30.6 | 0.0 | 39.2 | <200DMA |
| Baupost (Klarman) | INTC | Intel | 2020-12 | NEW | 906.0 | 49.8 | 45.0 | 52.8 | 47.7 | 25.8 | -14.7 | 6.0 | -18.0 | 25.4 | <200DMA |
| Coatue (Laffont) | RDDT | Reddit | 2024-12 | NEW | 1067.3 | 163.4 | 163.4 |  | 229.9 |  |  | 40.6 | 23.1 | 8.2 | >200DMA |
| Dalal Street (Pabrai) | AMR | Alpha Metallurgical Resour I | 2023-06 | NEW | 59.6 | 164.4 | 163.7 | 122.9 | 328.5 | 112.5 | 33.2 | 100.7 | 76.8 | 9.6 | >200DMA |
| Dalal Street (Pabrai) | RIG | Transocean Ltd | 2025-09 | NEW | 76.3 | 3.1 | 3.1 | 4.2 | 5.2 |  | -26.6 | 67.9 | 53.4 | 33.2 | >200DMA |
| Dodge & Cox | GOOG | Alphabet | 2015-12 | NEW | 2488.3 | 758.9 | 37.6 | 26.0 | 38.9 | 52.7 | 44.6 | 3.6 | -10.0 | 2.3 | >200DMA |
| Dodge & Cox | CHTR | Charter Communications | 2016-06 | NEW | 2594.5 | 228.6 | 228.6 | 171.2 | 336.9 | 293.9 | 33.5 | 47.3 | 27.6 | 1.9 | >200DMA |
| Duquesne (Druckenmiller) | JPM | Jpmorgan Chase & | 2019-12 | NEW | 179.4 | 139.4 | 115.8 | 78.7 | 109.5 | 139.8 | 47.3 | -5.5 | -29.6 | 0.0 | >200DMA |
| Duquesne (Druckenmiller) | MSFT | Microsoft | 2023-03 | NEW | 210.2 | 288.3 | 280.0 | 296.5 | 415.7 | 370.3 | -5.6 | 48.5 | 18.6 | 7.6 | >200DMA |
| Fairfax (Watsa) | BAC | Bank Of America | 2022-06 | NEW | 80.1 | 31.2 | 27.8 | 36.0 | 26.3 | 37.8 | -22.9 | -5.3 | -25.0 | 36.3 | <200DMA |
| Fairfax (Watsa) | CVS | Cvs Health | 2024-12 | NEW | 121.7 | 44.9 | 41.8 | 70.6 | 79.4 |  | -40.8 | 89.8 | 72.2 | 42.5 | <200DMA |
| Fundsmith (Smith) | MSFT | Microsoft | 2018-09 | NEW | 1380.9 | 114.4 | 105.7 | 67.6 | 130.5 | 199.6 | 56.3 | 23.5 | 21.4 | 0.3 | >200DMA |
| Fundsmith (Smith) | GOOGL | Alphabet | 2021-12 | NEW | 1214.1 | 2897.0 | 143.4 | 86.7 | 88.2 | 136.8 | 65.3 | -38.5 | -18.7 | 3.3 | >200DMA |
| Harris/Oakmark (Nygren) | GOOG | Alphabet | 2015-12 | NEW | 1647.7 | 758.9 | 37.6 | 26.0 | 38.9 | 52.7 | 44.6 | 3.6 | -10.0 | 2.3 | >200DMA |
| Harris/Oakmark (Nygren) | CNH | Cnh Indl N V | 2020-12 | NEW | 2526.8 | 12.6 | 9.9 | 8.5 | 15.1 | 14.6 | 16.7 | 52.6 | 28.6 | 0.8 | >200DMA |
| Himalaya (Li Lu) | BAC | Bk Of America | 2020-03 | NEW | 262.4 | 21.2 | 18.0 | 22.9 | 33.7 | 36.6 | -21.2 | 86.8 | 22.1 | 40.0 | <200DMA |
| Himalaya (Li Lu) | BRK-B | Berkshire Hathaway | 2021-09 | NEW | 245.0 | 272.9 | 272.9 | 212.9 | 267.0 | 348.1 | 28.2 | -2.2 | 16.3 | 6.7 | >200DMA |
| Icahn | AAPL | Apple | 2013-09 | NEW | 1847.4 | 476.7 | 14.7 | 20.0 | 22.2 | 24.6 | -26.8 | 51.3 | 33.8 | 27.3 | >200DMA |
| Icahn | OXY | Occidental Pete | 2019-06 | NEW | 1671.5 | 50.3 | 43.3 | 68.6 | 16.9 | 28.9 | -36.9 | -61.0 | -69.0 | 38.3 | <200DMA |
| Scion (Burry) | OVV | Ovintiv | 2021-06 | NEW | 18.9 | 31.5 | 27.7 | 8.2 | 39.6 | 34.9 | 237.4 | 42.9 | 58.2 | 4.3 | >200DMA |
| Scion (Burry) | MOH | Molina Healthcare | 2025-09 | NEW | 23.9 | 191.4 | 191.4 | 344.6 | 189.1 |  | -44.5 | -1.2 | -15.7 | 45.8 | <200DMA |
| Soros | MSFT | Microsoft | 2013-09 | NEW | 419.1 | 33.3 | 27.2 | 23.6 | 38.9 | 38.2 | 15.3 | 43.3 | 25.8 | 7.6 | >200DMA |
| Thiel | MSFT | Microsoft | 2025-03 | NEW | 29.6 | 375.4 | 370.3 | 411.9 | 370.2 |  | -10.1 | -0.0 | -18.6 | 19.2 | <200DMA |
| Third Point (Loeb) | NXPI | Nxp Semiconductors N V | 2018-06 | NEW | 1174.7 | 109.3 | 95.5 | 95.6 | 88.3 | 102.2 | -0.2 | -7.5 | -16.4 | 13.1 | <200DMA |
| Third Point (Loeb) | PYPL | Paypal Hldgs | 2018-06 | NEW | 832.7 | 83.3 | 82.2 | 53.0 | 113.5 | 171.9 | 55.2 | 38.1 | 29.2 | 3.1 | >200DMA |
| Tiger Global (Coleman) | BKNG | Booking Hldgs | 2018-03 | NEW | 1367.1 | 2080.4 | 81.1 | 69.4 | 68.5 | 52.4 | 16.9 | -15.4 | -24.0 | 5.7 | >200DMA |

Notes on specific rows:

- **Berkshire's first Apple buy (2016 Q1)**: reported $109.00 per share; the
  adjusted close was $24.62. The stock had fallen 10.8% in the prior year and
  was 16.6% off its high, below the 200-day average. One year later it was
  +34.6% (+15.3 points vs market); two years later it was $39.10 adjusted.
  Berkshire then added in 2017-2018 at higher prices. One of those later adds
  (2017-12) had a -5.4% next year (the 2018 drawdown), then recovered.
- **Berkshire's 2022 oil and bank buys**: Occidental (2022 Q1) was bought
  after a +113.9% prior year and was 6.9% off its high, above 200DMA; next
  year +11.0% (+19.8 points). Citigroup (2022 Q1) was 31.6% off its high,
  below 200DMA; next year -8.5% but +0.3 points vs market. Both show that a
  dip is not required and a dip is not a guarantee.
- **Buffett's 2025 buys** include UnitedHealth at 47.3% off its high and
  below 200DMA (next year +33.2%, +10.5 points), and Lennar at 38.1% off
  (next year -18.2%, -40.9 points). One worked, one did not; do not copy one
  name and call it a rule.
- **Munger's Alibaba**: reported $226.73 at 2021 Q1 (28.5% off high, below
  200DMA). It fell to $102.39 one year later (-52.0%, -62.6 points vs market)
  and $96.16 two years later. His two adds at $148.05 and $118.79 also fell.
- **Klarman / Baupost**: eBay (2018 Q4) 39.2% off high, below 200DMA, next
  year +30.6% (0.0 points vs market); Intel (2020 Q4) 25.4% off high, below
  200DMA, next year +6.0% (-18.0 points). Dips with famous holders can be
  market performers or losers.
- **Pabrai**: Alpha Metallurgical (2023 Q2) bought 9.6% off high, above
  200DMA, next year +100.7% (+76.8 points). Transocean (2025 Q3) 33.2% off
  high, above 200DMA, next year +67.9% (+53.4 points). Both are small
  positions and the sample is tiny.

## 4. Limits of the trade study

- 13F filings show **quarter-end long positions only**. A "NEW" line can be a
  buy made on any day in the quarter, and often includes several trades. The
  reported price is not what was paid.
- **Manager selection is not random.** These 22 are famous or tracked names;
  they were not chosen by a rule, and many have style drift. Index/multi-
  strategy firms were left out of the long history on purpose because their
  flows are index-like.
- **Unmapped and delisted names**: 17.5% of value on average is not matched
  to a ticker, and 44% of NEW events lack one-year price data. The measured
  sample is skewed towards larger, surviving, US-listed names.
- **No cost, tax or size check**: a 13F position of $2m in a $50bn fund is not
  the same as a concentrated bet. I show value and weight so the reader can
  judge, and I did not treat small stakes as equal conviction.
- **Prices are adjusted closes** from saved caches; a few filer errors remain
  in the early years (for example Duquesne 2013 rows where value equals
  shares). Those are not cleaned in the full history; they are not used in the
  tested price rules, and examples were checked.
- This is descriptive history, not proof of skill. The prior round's
  investor worker found the same weak skill result on six recent quarters.

## 5. The 10 pre-registered investor buy-zone ideas

Pre-registration is in `scratch/worker_round5_investors/ideas_preregister.json`
(written before tests). Decision dates: each July 2014-2024 (first usable
year is 2014 because the 13F history starts mid-2013). The latest known 13F
is normally Q1 of that year. Value-style funds = Berkshire, Daily Journal,
Baupost, Akre, Fundsmith, Himalaya, Dalal, Harris, Fairfax, Dodge, Pershing.
"Above 200DMA" and "off-high" use saved price data at the decision date.

Universes:

- **Primary, pre-registered:** broad long-price universe built from
  `scratch/worker_price/price_panel.parquet` July rows: **16,353 rows, 1,703
  tickers, 2014-2024**, 12-month forward return, equal-weight same-year
  universe benchmark. 795 rows (4.9%) had a Value-fund buy in the latest
  known quarter.
- **Secondary:** the three standard annual panels (`data/panel.csv` large,
  4,907 rows; `panel_mid.csv` mid, 2,108; `panel_sp600.csv` small, 2,573),
  using the panel `fwd` return and the same-year equal-weight universe mean.
- Harness: `tools/safe_buy_eval.py:evaluate_mask`, winsorised 1%/99% per
  year, 300 shuffles, **n_tested = 40** (10 rules x 4 universes) for
  Bonferroni, halves split 2014-2017 / 2018-2024. Strict and promising labels
  follow `ROUND5_BRIEF.md`. A rule can return zero names; missing data fails
  closed. Train/test split is in `rule_results.csv` (`train_excess_pp` <=2017,
  `test_excess_pp` >=2018).

| Rule | Rule in words | Primary n | Primary names/yr | Primary excess pp | t | Half 1 pp | Half 2 pp | Worst yr pp | Beat univ % | Large pp | Mid pp | Small pp | Strict? | Exploratory? | Read |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| R01_value_new | Any Value fund NEW latest quarter | 179 | 16.3 | 1.5 | 0.5 | -1.0 | 4.6 | -20.2 | 42.5 | 4.7 | 18.5 | -32.4 | no | yes | Exploratory in large only; fails primary and is thin in mid. |
| R02_value_buy_above200 | Value NEW/ADD latest quarter + above 200DMA | 513 | 46.6 | -0.2 | -0.2 | 1.2 | -2.0 | -11.2 | 40.2 | 4.1 | 13.4 | 3.6 | yes | yes | Strict pass in large panel only; fails primary, mid (thin), and robustness checks. Not good. |
| R03_value_buy_within10_entry | Value NEW/ADD latest + price within 10% of entry + above 200DMA | 235 | 23.5 | 0.5 | 0.3 | 0.7 | 0.3 | -11.0 | 42.6 | 3.3 | 10.8 | 34.3 | no | yes | Exploratory in large only; primary ~0; thin in mid. |
| R04_value_buy_below_entry | Value bought last 4 qtrs + price >=5% below entry + above 200DMA | 39 | 3.9 | -1.8 | -0.2 | 2.0 | -5.5 | -33.5 | 30.8 | 1.7 | 22.7 |  | no | no | Fails all; worst year -33.5pp in primary; thin. |
| R05_cluster_value_buy | >=2 Value funds NEW/ADD same ticker latest quarter | 93 | 8.5 | 3.5 | 1.3 | -0.7 | 8.4 | -12.7 | 45.2 | 11.1 |  |  | no | yes | Exploratory in large only; Bonferroni p 0.056; fails primary half 1; zero in mid. |
| R06_value_hold_no_sell_dip | Value holder, no active sell latest, 15-35% off high, above 200DMA | 56 | 5.6 | 4.9 | 1.1 | 4.4 | 5.4 | -15.1 | 42.9 | -1.7 | 54.8 | 22.5 | no | no | Primary positive both halves (+4.9pp, t 1.1) but beat 42.9%, worst -15.1pp; large negative; thin mid. |
| R07_top_weight_value | >=5% Value fund position, >=10% off high, above 200DMA | 31 | 3.4 | -15.6 | -2.2 | -22.4 | -10.1 | -54.1 | 35.5 | -9.6 | -5.6 |  | no | no | Negative in primary (-15.6pp) and large (-9.6pp). |
| R08_buffett_munger_buy12 | Berkshire/Daily Journal bought last 4 qtrs, 0-20% off high, above 200DMA | 98 | 8.9 | -2.9 | -1.5 | -5.1 | -0.2 | -10.1 | 35.7 | -0.7 | 16.2 |  | no | no | Negative in primary and large. |
| R09_value_buy_15_35_trend | Value bought last 4 qtrs, 15-35% off high, above 200DMA | 106 | 10.6 | -0.4 | -0.1 | -5.2 | 4.5 | -14.5 | 37.7 | -6.0 | 35.2 | 22.5 | no | no | Negative in large and primary; mixed halves. |
| R10_value_entry_discount15 | Value holder, price >=15% below latest Value buy price, above 200DMA | 6 | 1.2 | -12.0 | -1.0 | -17.6 | -3.5 | -37.6 | 33.3 | -14.6 | 55.7 |  | no | no | Too thin (6 rows primary; 2 large) and negative. |

What each result means:

- **0 ideas** are good by the pre-registered "promising" bar (primary universe
  positive in both halves, large and mid positive, >=5 names/year, active in
  >=60% of years, worst year >= -15pp, beat universe >50%) or a clean strict
  pass that survives checks.
- **R02** is the only strict pass in the harness output, and only on the large
  panel. It fails the primary universe, has far too few names in mid caps
  (3.3/year), and is fragile to the return series. Robustness checks:

| Check | Universe / change | n | Excess pp | t | Half 1 pp | Half 2 pp | Strict? | Note |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| R02 original harness | panel_large_fwd | 374 | 4.11 | 3.14 | 5.3 | 2.67 | yes | single strict pass on large panel with panel fwd |
| R02 price-derived return same panel rows | panel_large_fwd_12m | 374 | 2.8 | 2.37 | 4.5 | 0.77 | no | same panel rows but price-derived 12m returns; strict pass disappears |
| R02 broad long-price universe | price_universe_all | 513 | -0.24 | -0.16 | 1.25 | -2.03 | no | primary pre-registered universe |
| R02 current Large-Cap tier | price_universe_LargeTier | 432 | -1.34 | -1.55 | -0.62 | -2.2 | no | current Cap Tier label; does not replicate |
| R02 price universe restricted to panel tickers | price_universe_in_panel | 417 | 1.3 | 1.27 | 2.23 | 0.19 | no | same tickers as large panel |
| R02 excluding 2020 & 2023 | panel_large_fwd | 299 | 4.34 |  |  |  |  | mean of 9 active years remains positive (8 of 9 years) |
| R05 original harness | panel_large_fwd | 81 | 11.12 | 2.99 | 4.98 | 18.48 | no | p_bonferroni 0.056 (just misses strict); exploratory pass |
| R05 current Large-Cap tier | price_universe_LargeTier | 89 | 1.52 | 0.4 | -2.28 | 6.08 | no | does not replicate outside large panel |

- R02 is also close to the already-known `above 200DMA` price filter with an
  investor buying signal. In the broad universe it performs like the average
  stock (and in current large caps it loses). With 40 comparisons, Bonferroni
  p 0.03 on one panel row is the kind of result that can appear from one
  universe's benchmark and sector mix. It needs an independent sample and a
  forward test before any use.
- **R05** (cluster buying by two or more Value funds in the latest quarter) is
  the only other eye-catching large-panel row (+11.1 points, t 2.99,
  Bonferroni p 0.056 just misses strict; worst year -0.75pp). It has zero
  names in the mid panel and its primary-universe first half is negative
  (-0.7pp; second half +8.4pp). On current large-cap tickers in the broad
  price universe it is +1.5pp, t 0.40. Not a good rule yet.
- **R06** (Value holder, no active selling, 15-35% off high, above 200DMA) is
  positive in both halves on the primary universe (+4.4/+5.4 points, 5.6
  names/year, 60% positive years), but only 42.9% of picks beat the universe
  and the worst year is -15.1pp (just past the -15pp limit); large caps are
  -1.7pp. Close, not good.
- **R03** and **R01** are exploratory only in large caps; R07, R08, R09 and
  R10 fail or are negative. In particular, **copying Buffett/Munger (R08) is
  negative** in primary (-2.9pp, t -1.52) and large (-0.7pp).

### What I would need to prove a survivor

1. Re-run R02/R05/R06 on an independent large-cap universe with complete
   point-in-time index membership and delisted names, and with a pre-specified
   return series (not chosen after seeing the panel).
2. Count the signals in a forward log from now on: every July, record the
   names, the investor signals, and the later 12-month return. Do not tune
   thresholds on that log.
3. Add more 13F history and fix the unfetched Thiel years; include option
   positions separately; map historical CUSIPs better so early years do not
   have 30-40% unmapped value.
4. Add transaction costs and quarterly rebalancing; our tests are annual July
   decisions with no costs.
5. Test whether the signal is just "large-cap value tilt": compare R02 to the
   same large-cap universe without the investor filter, and compare R05 to
   the same base rule without the two-fund requirement.

## 6. Current snapshot: SWK, SPOK, ECPG and the 18 buy-zone names

Using the saved 30-manager Q3 2026 13F data (`data/investor_13f_history.csv.gz`,
period 2026-09-30) and my 22-fund fetch for the latest action:

- **SWK**: holders are BlackRock (weight 0.01%), State Street (0.02%),
  Fidelity (0.00%), Citadel (0.00%), Millennium (0.02%) and Bridgewater
  (0.01%). No active or value fund among the 22. Reported Q3 price $88.59;
  current scan price $102.17 (+15.3% since quarter end).
- **SPOK**: holders are BlackRock (0.00%), State Street (0.00%), Fidelity
  (0.00%), Citadel (0.00%), Millennium (0.00%), Point72 (0.00%) and
  Renaissance (0.02%). No active or value fund. Reported Q3 price $10.49;
  current $10.90 (+3.9%).
- **ECPG**: holders are BlackRock (0.01%), State Street (0.00%), Fidelity
  (0.00%), Citadel (0.00%) and Millennium (0.01%). No active or value fund.
  Reported Q3 price $94.44; current $97.82 (+3.6%).
- **HRB and MCY**: no tracked holder at all among the 30 saved managers in Q3
  2026.
- **BBY**: only index/multi-strategy holders (BlackRock, State Street,
  Fidelity, Citadel, Millennium, Renaissance). Reported Q3 price $88.24;
  current $92.65 (+5.0%).
- Among the 18 `IN BUY ZONE` names, only **ACN, ADBE and UNH** have a tracked
  active/value fund holder in Q3 2026. The full latest actions from my 22
  funds:

| Ticker | Fund | Style | Latest action | Value $m | Weight % | Q3 reported px | Period | Filed |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ADBE | Harris/Oakmark | Value | TRIM | 637.7 | 0.83 | 239.94 | 2026-09-30 | 2026-11-16 |
| ACN | Harris/Oakmark | Value | ADD | 893.6 | 1.16 | 183.37 | 2026-09-30 | 2026-11-16 |
| ADBE | Dodge & Cox | Value | HOLD | 747.4 | 0.4 | 239.94 | 2026-09-30 | 2026-11-13 |
| UNH | Dodge & Cox | Value | TRIM | 2912.2 | 1.56 | 367.08 | 2026-09-30 | 2026-11-13 |
| UNH | Scion | Hedge fund | SELL |  |  |  | 2025-09-30 | 2025-11-03 |
| UNH | Tiger Global | Hedge fund | HOLD | 109.2 | 0.54 | 367.08 | 2026-09-30 | 2026-11-16 |
| ADBE | Soros | Hedge fund | TRIM | 1.2 | 0.01 | 239.94 | 2026-09-30 | 2026-11-13 |
| UNH | Soros | Hedge fund | TRIM | 0.7 | 0.01 | 367.08 | 2026-09-30 | 2026-11-13 |
| ADBE | Baillie Gifford | Growth | SELL |  |  |  | 2026-09-30 | 2026-11-09 |
| ACN | Baillie Gifford | Growth | TRIM | 57.8 | 0.05 | 183.37 | 2026-09-30 | 2026-11-09 |

Reading: **SWK, SPOK and ECPG have no tracked value/active investor buying
confirmation**; they are held only in tiny amounts by index-like or
multi-strategy firms. This is neutral-to-negative for the "follow great
investors" story, and it also means the investor data gives no buy signal for
them. ACN is the only one of the 18 with a recent Value-fund ADD (Harris,
1.16% weight) but another Growth fund trimmed it. ADBE has a Value holder
(Harris) trimming and another (Dodge) holding. UNH has Value holders
(Dodge) trimming and a hedge fund (Tiger) holding; Scion sold earlier.
None of this is a buy signal; it is context only.

## 7. Files and reproduce

Scripts (all in `scratch/worker_round5_investors/`):

- `fetch_long.py` - downloads/organises 13F filing metadata and raw XML for
  the 22 funds into `meta/`, `records_meta.json`, `fetch.log`; raw XML in the
  shared ignored `cache/smart_money/history_raw/`.
- `build_events.py` - builds `holdings_long.csv.gz`, `entries.csv.gz`,
  `new_entries.csv.gz`, `new_entry_summary.csv`,
  `new_ticker_period_events.csv.gz`, `snaps_by_fund.pkl`, `coverage.csv`,
  `coverage_summary.json`; includes the Daily Journal share-typo fix and the
  BABA extra price series.
- `build_examples.py` - builds `examples_table.csv`, `examples_table.md`.
- `test_rules.py` - runs the 10 pre-registered rules on the four universes and
  writes `universe_price_signals.parquet`, `rule_results.csv`,
  `rule_results_by_year.csv`, `idea_summary.csv`, `snapshot_overlay.csv`,
  `snapshot_overlay_pivot.csv` (log: `test_rules.log`).
- `inspect_r02.py` - shows the R02 large-panel names and top contributors.
- `robustness_checks.csv` - the R02/R05 checks quoted above.
- `ideas_preregister.json` - the 10 rules written before testing.
- `extra_prices/BABA.csv` - free daily BABA prices from Yahoo chart API for the
  Munger example.
- Logs: `fetch.log`, `build_events.log`, `build_examples.log`, `test_rules.log`.

Report: `reports/buyzone_research/worker_round5_investors.md` (this file).

I did not commit or push; I did not change production files or frozen data.
Another worker or the lead should decide whether any of R02/R05/R06 deserves
more testing in a fresh sample.
