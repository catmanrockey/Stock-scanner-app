# Big investors and firms: 13F trade outcome audit

Date: 2026-12-29. Research only. This report does not change the frozen score,
buy-zone rule, alerts, ranks, or `reports/decisions.md`.

## 1. Bottom line

- The audit covers **30 managers/firms, 170 manager-quarter 13F filings, six
  quarter-end dates (2025-06-30 to 2026-09-30), and five quarter-to-quarter
  trade periods**. It found **109,932 stock trades** and **44,327 option
  positions**; **82,874 stock trades** were at least $1 million.
- **There is no reliable evidence that these investors' buys beat their sells
  or beat the market over the next 3, 6, or 12 months.** On the 6-month
  report-date test versus the Fama-French US market:
  - New positions: **+0.5%** average excess return (n = 3,509).
  - Added positions: **-1.1%** (n = 18,769).
  - Trimmed positions: **-0.1%** (n = 15,552).
  - Sold-out positions: **-2.6%** (n = 2,694; negative means the stock
    underperformed after the manager sold, so the sell avoided some loss).
  - Pooled buys **-0.8%** versus pooled sells **-0.5%**; buy-minus-sell spread
    **-0.4%**, essentially zero.
- **After the filing becomes public, the signal is also near zero.** Against
  the equal-weight average stock benchmark, the buy-minus-sell 6-month spread
  from the filing date is **-0.4%** (1-month +0.2%, 3-month +0.0%).
- **Across the 23 managers with at least 20 trades and a 6-month result, 14
  had a positive average signed excess and 9 were negative.** The average
  across managers is **-1.0%**, median **-0.2%**, with a manager-level
  t-statistic of **-1.3**. That is consistent with luck, not proven skill.
- A few managers look good in this short window (David Tepper +4.4%, Stanley
  Druckenmiller +3.7%, Daniel Loeb +3.5%), but the usable 6-month sample is
  only three trade periods (2025-09, 2025-12, 2026-03) and results are not
  statistically strong. Small-sample high scores (Li Lu +12.5% on 7 trades,
  Carl Icahn +9.3% on 18, Peter Thiel +4.1% on 5) are too thin to trust.
- A large share of the extreme winners and losers is concentrated in the same
  few ticker events repeated across many managers (for example SNDK, MXL,
  GOSS, VRRB/VRRM, CAPR). They are listed in section 6, but they are not
  independent evidence.

## 2. What was available and what was fetched

Saved 13F data in the repo:

- `data/smart_money.json`: 30 managers, latest filing period 2026-09-30 for
  29 managers; Scion is stale at 2025-09-30.
- `data/smart_money_overlap.csv.gz`: 33,873 matched positions across 4,734
  tickers for the latest period (plus 7 stale Scion rows from 2025-09-30).
- `cache/smart_money/filings_*.json`: SEC 13F filing metadata for each manager.
- `cache/smart_money/portfolio_*.json`: latest and prior holdings with
  `prior_shares`; only one quarter of share change is saved there.

To see full sells/exits (which are absent from a latest-holdings file) and to
get more than one quarter, the audit read the saved filing metadata and fetched
the six quarter-end 13F information tables from SEC EDGAR into
`scratch/worker_investor_trades/raw/` (170 files). No production file or cache
was edited. Network use was limited to SEC public filing XML.

Latest saved snapshot for each of the 30 managers (`data/smart_money.json`):

| Fund id | Latest period | Filed | Reported holdings |
|---|---|---|---:|
| berkshire | 2026-09-30 | 2026-11-16 | 30 |
| pershing | 2026-09-30 | 2026-11-16 | 16 |
| baupost | 2026-09-30 | 2026-11-13 | 21 |
| akre | 2026-09-30 | 2026-11-13 | 21 |
| fundsmith | 2026-09-30 | 2026-11-16 | 42 |
| himalaya | 2026-09-30 | 2026-11-16 | 8 |
| dalal | 2026-09-30 | 2026-11-13 | 4 |
| harris | 2026-09-30 | 2026-11-16 | 176 |
| fairfax | 2026-09-30 | 2026-11-16 | 34 |
| dodge | 2026-09-30 | 2026-11-13 | 225 |
| scion | 2025-09-30 | 2025-11-03 | 8 (stale) |
| appaloosa | 2026-09-30 | 2026-11-16 | 24 |
| thirdpoint | 2026-09-30 | 2026-11-16 | 39 |
| icahn | 2026-09-30 | 2026-11-13 | 10 |
| soros | 2026-09-30 | 2026-11-13 | 263 |
| bridgewater | 2026-09-30 | 2026-11-16 | 974 |
| citadel | 2026-09-30 | 2026-11-16 | 13,843 |
| millennium | 2026-09-30 | 2026-11-16 | 6,103 |
| point72 | 2026-09-30 | 2026-11-16 | 3,856 |
| renaissance | 2026-09-30 | 2026-11-12 | 3,151 |
| duquesne | 2026-09-30 | 2026-11-16 | 65 |
| tiger | 2026-09-30 | 2026-11-16 | 45 |
| ark | 2026-09-30 | 2026-11-13 | 182 |
| thiel | 2026-09-30 | 2026-11-16 | 5 |
| coatue | 2026-09-30 | 2026-11-16 | 73 |
| baillie | 2026-09-30 | 2026-11-09 | 278 |
| blackrock | 2026-09-30 | 2026-11-13 | 5,803 |
| statestreet | 2026-09-30 | 2026-11-12 | 4,310 |
| fidelity | 2026-09-30 | 2026-11-10 | 5,773 |
| alphabet | 2026-09-30 | 2026-11-06 | 29 |

Saved trade history: the overlap file has only the latest quarter; the cached
portfolios include `prior_shares` for one prior quarter (and Scion's stale
period). The six-quarter history below was fetched from the SEC using those
cached filing lists.

Coverage:

- 170 manager-quarter filings, 472,012 raw holding rows.
- 178,366 mapped holding rows after combining lots and matching US tickers.
- **Unmapped share of reported value: 3.9%** (mainly ETFs/trusts, preferred or
  debt-like lines, foreign-only lines, and short issuer names not matched to a
  ticker). **Non-common-stock value excluded: 0.2%**.
- Period availability: 28 managers for 2025-06-30, 28 for 2025-09-30, 28 for
  2025-12-31, 28 for 2026-03-31, 29 for 2026-06-30, 29 for 2026-09-30.
  BlackRock and Fidelity have 4 of 6 periods in the saved filing metadata;
  Thiel has 4 (two SEC XML filings failed to parse); Scion has 2 (latest
  2025-09-30). All 30 managers appear in the trade tables where data permits.

Trade construction:

- Compare consecutive quarter-end holdings by ticker and option type.
- `NEW`: prior shares 0 or absent, current shares > 0.
- `SELL`: prior shares > 0, current shares 0 or absent.
- `ADD`: current shares at least 0.5% above prior.
- `TRIM`: current shares at least 0.5% below prior.
- `HOLD` (change within ±0.5%): 8,531 rows, excluded from trade tests.
- Options (`CALL` and `PUT`) are kept separate. Stock trade tables exclude
  options.
- **The 13F reports quarter-end holdings, not actual trade dates or purchase
  prices.** A 13F also has no cost basis, no short positions, and is filed up to
  45 days after quarter end. `Reported price` in the tables is quarter-end
  reported value divided by shares, not what the manager paid.

## 3. Price and benchmark method

- Prices: saved `data/wide_prices.parquet` and the longest saved
  `cache/daily_*.csv` / `cache/tiingo2_*.csv` files. Returns use adjusted
  closes.
- Return windows: close at the report date (quarter end) to the first close at
  or after the 1, 3, 6, and 12 month target (14-day lookup tolerance).
  Filing-date returns start at the first close on or after the 13F filing date.
- Data availability limits the horizons:
  - 1 month: all five trade periods.
  - 3 months: periods 2025-09-30 through 2026-06-30.
  - 6 months: 2025-09-30, 2025-12-31, 2026-03-31.
  - 12 months: only the 2025-09-30 period.
- Primary market benchmark: Fama-French US market total return (`mkt_rf + rf`
  from `data/factors.csv`) for report-date windows. This is available through
  2026-10, so it is used for the 6-month rows below.
- Secondary/date-matched benchmark: equal-weight average return of the saved
  wide-price universe, with daily returns clipped at ±25% to limit bad ticks.
  This is used for filing-date windows. The two benchmarks differ a lot in this
  sample (the cap-weighted market was strong while the average stock was
  weaker), so the **buy-minus-sell spread is the cleaner test** because the
  benchmark cancels on both sides.
- Price data fix: **384 upward one-day jumps above 4x** in the wide-price file
  were rebased as reverse-split-like breaks so returns do not show a fake
  +4,700% (for example NFE on 2026-01-02). Large one-day **drops** were not
  rebased because genuine losses exist (EYPT fell 85% on 2026-10-19).
- Value units were checked fund by fund against report-date share prices.
  Baupost and Duquesne report raw values in dollars while their cover total is
  in thousands; the audit uses per-file price validation, not the saved
  `_value_scale` helper, to pick the unit. This fixed 1000x errors in early
  draft tables.
- Reported price versus split-rebased close can differ when a later split
  happened (for example SNDK reports $237.38 at 2025-12-31 while the
  split-adjusted close is $29.67). Returns use the split-adjusted series;
  reported price is shown separately.

## 4. Aggregate results

### 4.1 Report-date forward returns vs Fama-French market (>= $1m trades)

`mean raw` and `median raw` are stock returns in percent. `mean excess` is
stock return minus Fama-French market total return; for SELL/TRIM a negative
excess is a good sell (the stock fell after the manager sold). `signed hit %`
is the share of trades with a positive call: positive excess for NEW/ADD,
negative excess for TRIM/SELL.

| Action | Months | n | Mean raw % | Median raw % | Mean excess % | Median excess % | Signed hit % |
|---|---:|---:|---:|---:|---:|---:|---:|
| NEW | 1 | 5,851 | 2.0 | 1.9 | -0.1 | -0.6 | 48.0 |
| NEW | 3 | 4,633 | 3.1 | -0.9 | -0.2 | -4.1 | 41.5 |
| NEW | 6 | 3,509 | 8.4 | 0.8 | 0.5 | -6.6 | 40.4 |
| NEW | 12 | 1,259 | 8.3 | -1.7 | -6.2 | -16.2 | 31.5 |
| ADD | 1 | 36,288 | 2.3 | 2.0 | -0.0 | -0.7 | 47.8 |
| ADD | 3 | 28,109 | 3.9 | -0.5 | -0.7 | -4.7 | 40.1 |
| ADD | 6 | 18,769 | 8.9 | 1.5 | -1.1 | -8.2 | 38.8 |
| ADD | 12 | 5,067 | 13.1 | 1.3 | -1.4 | -13.3 | 36.9 |
| TRIM | 1 | 27,741 | 3.0 | 2.5 | 0.5 | -0.2 | 50.6 |
| TRIM | 3 | 21,261 | 4.6 | 0.3 | 0.2 | -3.7 | 58.4 |
| TRIM | 6 | 15,552 | 9.4 | 2.8 | -0.1 | -6.7 | 59.6 |
| TRIM | 12 | 4,488 | 12.1 | 1.6 | -2.5 | -12.9 | 64.1 |
| SELL | 1 | 4,751 | 2.3 | 1.8 | -0.3 | -1.0 | 52.6 |
| SELL | 3 | 3,805 | 3.3 | -0.9 | -1.4 | -5.0 | 60.4 |
| SELL | 6 | 2,694 | 7.3 | 0.8 | -2.6 | -9.3 | 61.7 |
| SELL | 12 | 728 | 12.5 | -0.5 | -2.0 | -15.0 | 65.0 |

Reading the table:

- Buys and adds do not beat the US market on average: NEW +0.5% and ADD
  -1.1% at 6 months, both negative at 12 months.
- Sells mildly avoid later weakness: -2.6% mean excess at 6 months and -2.0%
  at 12 months. In the 12-month column SELL is the only positive signed call
  (+2.0% avoided loss), while NEW is the worst (-6.2%).
- Median raw returns are much lower than mean raw returns (for example ADD at
  6 months: mean +8.9%, median +1.5%). A small number of huge winners pulls the
  mean up. A handful of extreme names (SNDK, MXL, PRAX, GOSS) dominate.

### 4.2 Pooled buys versus sells

| Horizon | Buys n | Buy mean excess % | Sells n | Sell mean excess % | Buy minus sell % |
|---|---:|---:|---:|---:|---:|
| 1 month | 42,139 | -0.1 | 32,492 | +0.4 | -0.4 |
| 3 months | 32,742 | -0.7 | 25,066 | -0.1 | -0.6 |
| 6 months | 22,278 | -0.8 | 18,246 | -0.5 | -0.4 |

From the **filing date**, with the equal-weight average-stock benchmark:

| Horizon | Buy mean excess % | Sell mean excess % | Buy minus sell % |
|---|---:|---:|---:|
| 1 month | +2.3 | +2.1 | +0.2 |
| 3 months | +9.1 | +9.0 | +0.0 |
| 6 months | +17.1 | +17.5 | -0.4 |

Following the disclosed buys after the filing date had **no advantage over the
stocks these managers sold**. This is expected because the 13F is stale by up
to 45 days and shows no trade date.

### 4.3 Manager-level results (>= 20 trades with a 6-month result)

`Signed` = average of (excess return for buys, minus excess return for sells);
positive means good calls on both sides. `Buy-sell` = mean buy excess minus
mean sell excess.

| Manager | Style | Trades (6m) | Buy / Sell | Mean buy excess % | Mean sell excess % | Buy-sell % | Signed % | Signed hit % |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| David Tepper | Hedge fund | 107 | 32 / 75 | +15.9 | +0.5 | +15.4 | +4.4 | 57.0 |
| Stanley Druckenmiller | Hedge fund | 212 | 107 / 105 | +22.8 | +15.7 | +7.1 | +3.7 | 50.0 |
| Daniel Loeb | Hedge fund | 120 | 46 / 74 | -8.8 | -11.1 | +2.3 | +3.5 | 60.0 |
| Baillie Gifford | Growth | 612 | 163 / 449 | -10.1 | -5.6 | -4.5 | +1.4 | 57.8 |
| Ray Dalio / Bridgewater | Hedge fund | 2,465 | 1,453 / 1,012 | +0.6 | -2.6 | +3.2 | +1.4 | 50.1 |
| Warren Buffett / Berkshire | Value | 50 | 18 / 32 | -3.7 | -4.1 | +0.4 | +1.3 | 64.0 |
| Fidelity Investments | Large firm | 1,765 | 1,032 / 733 | -3.8 | -7.6 | +3.8 | +0.9 | 49.3 |
| Steve Cohen / Point72 | Hedge fund | 3,762 | 2,211 / 1,551 | +1.2 | -0.6 | +1.8 | +0.9 | 49.3 |
| Philippe Laffont / Coatue | Growth | 180 | 73 / 107 | -2.9 | -3.5 | +0.6 | +0.9 | 51.1 |
| Bill Nygren / Oakmark | Value | 330 | 129 / 201 | -8.1 | -6.3 | -1.8 | +0.7 | 52.7 |
| State Street | Large firm | 7,143 | 4,530 / 2,613 | +0.6 | +0.5 | +0.1 | +0.1 | 46.4 |
| Ken Griffin / Citadel | Hedge fund | 6,788 | 3,755 / 3,033 | -0.4 | -0.8 | +0.4 | +0.2 | 48.8 |
| Seth Klarman / Baupost | Value | 52 | 28 / 24 | -7.8 | -9.2 | +1.5 | +0.1 | 55.8 |
| Renaissance Technologies | Hedge fund | 5,732 | 2,694 / 3,038 | +1.3 | +1.2 | +0.2 | 0.0 | 49.5 |
| Israel Englander / Millennium | Hedge fund | 7,046 | 3,752 / 3,294 | -1.2 | +0.9 | -2.1 | -1.1 | 48.6 |
| Chuck Akre | Value | 45 | 16 / 29 | -30.4 | -14.8 | -15.7 | -1.3 | 62.2 |
| BlackRock | Large firm | 2,641 | 1,542 / 1,099 | -7.3 | -2.3 | -5.0 | -3.3 | 44.8 |
| Dodge & Cox | Value | 320 | 93 / 227 | -8.2 | +2.4 | -10.5 | -4.0 | 48.1 |
| George Soros | Hedge fund | 445 | 249 / 196 | -8.5 | -1.4 | -7.1 | -4.1 | 42.9 |
| Terry Smith / Fundsmith | Value | 80 | 13 / 67 | -39.7 | -1.9 | -37.8 | -4.9 | 52.5 |
| Cathie Wood / ARK | Growth | 459 | 256 / 203 | -4.6 | +8.1 | -12.8 | -6.2 | 41.2 |
| Chase Coleman / Tiger | Hedge fund | 74 | 35 / 39 | -17.6 | -2.0 | -15.6 | -7.2 | 44.6 |
| Prem Watsa / Fairfax | Value | 27 | 17 / 10 | -8.3 | +16.8 | -25.1 | -11.4 | 40.7 |

The table is abbreviated to top 10 and bottom 10 of the 23 managers with at
least 20 trades. Full manager results are in `scratch/worker_investor_trades/manager_stats.csv`.

Style summary (manager-equal-weight averages, >= 20 trades):

| Style | Managers | Trades (6m) | Buy excess % | Sell excess % | Buy-sell % | Signed % |
|---|---:|---:|---:|---:|---:|---:|
| Hedge fund | 10 | 26,751 | +0.5 | -0.0 | +0.6 | +0.2 |
| Large firm | 3 | 11,549 | -3.5 | -3.1 | -0.4 | -0.7 |
| Growth | 3 | 1,251 | -5.9 | -0.3 | -5.5 | -1.3 |
| Value | 7 | 904 | -15.2 | -2.4 | -12.7 | -2.8 |

Small samples (fewer than 20 trades with a 6-month result; not enough to judge
skill):

| Manager | Trades (6m) | Signed excess % | Signed hit % |
|---|---:|---:|---:|
| Li Lu / Himalaya | 7 | +12.5 | 57.1 |
| Carl Icahn | 18 | +9.3 | 55.6 |
| Peter Thiel | 5 | +4.1 | 60.0 |
| Michael Burry / Scion | 8 | -5.0 | 37.5 |
| Mohnish Pabrai | 13 | -6.1 | 46.2 |
| Alphabet | 18 | -14.1 | 38.9 |
| Bill Ackman / Pershing | 0 | — | — |

### 4.4 Results by period and filing-date basis

Fama-French 6-month buy-minus-sell spread by report period:

| Period | Trades | Buy excess % | Sell excess % | Buy-sell % |
|---|---:|---:|---:|---:|
| 2025-09-30 | 12,675 | -0.7 | -0.6 | -0.1 |
| 2025-12-31 | 13,408 | +5.7 | +5.3 | +0.4 |
| 2026-03-31 | 18,583 | -5.6 | -4.7 | -0.9 |
| 2026-06-30 | 19,271 | no 6m data yet | no 6m data yet | — |
| 2026-09-30 | 18,937 | no 6m data yet | no 6m data yet | — |

On the filing-date basis, manager-equal-weight signed excess is also negative
(-3.7% across the 23 managers with >= 20 trades) and buy-minus-sell spread is
-6.5%. The level depends on the benchmark, but the direction and near-zero
spread do not support a follow-the-13F edge.

### 4.5 Options (separate from stock trades)

The latest saved overlap has 25,079 stock rows, 4,650 call rows and 4,144 put
rows. The fetched six-quarter audit has 44,327 option trade rows: CALL 2,930
NEW, 9,541 ADD, 8,900 TRIM, 2,088 SELL; PUT 2,540 NEW, 8,362 ADD, 8,130 TRIM,
1,836 SELL. Meaningful (>= $1m) option trades: 17,663.

The table below shows the **underlying stock's** 6-month return, not option
profit or loss. A 13F does not report strike, expiry, premium, or whether a
call/put is long or short, so option P&L cannot be computed from this data.

| Option | Action | n | Mean underlying 6m return % | Median % | Positive % |
|---|---|---:|---:|---:|---:|
| CALL | NEW | 1,575 | +9.9 | 0.0 | 49.9 |
| CALL | ADD | 4,711 | +6.8 | -0.9 | 48.7 |
| CALL | TRIM | 4,745 | +8.6 | +0.6 | 50.6 |
| CALL | SELL | 1,151 | +7.7 | -1.6 | 48.7 |
| PUT | NEW | 1,316 | +9.6 | -1.1 | 48.2 |
| PUT | ADD | 3,969 | +6.9 | -1.5 | 47.8 |
| PUT | TRIM | 4,556 | +8.0 | +0.3 | 50.3 |
| PUT | SELL | 1,011 | +8.6 | -0.2 | 49.8 |

## 5. Manager/firm coverage and what could not be tested

- **30 managers/firms**: Berkshire, Pershing, Baupost, Akre, Fundsmith,
  Himalaya, Dalal Street (Pabrai), Harris/Oakmark, Fairfax, Dodge & Cox,
  Scion, Appaloosa, Third Point, Icahn, Soros, Bridgewater, Citadel,
  Millennium, Point72, Renaissance, Duquesne, Tiger Global, ARK, Thiel,
  Coatue, Baillie Gifford, BlackRock, State Street, Fidelity, Alphabet.
- **All 13F stock positions with a matched US ticker** are in
  `scratch/worker_investor_trades/trades_stock.csv.gz`; all option positions
  are in `trades_options.csv.gz`.
- **Not testable from 13F data**:
  - Actual transaction date and price. A buy or sell between quarter ends is
    only visible as a share change at the next report; intra-quarter timing is
    unknown and prices paid are unknown.
  - Short positions (not in 13F except put/call lines), bonds and other
    non-common lines, non-US-only issuers, and ETFs/trusts not matched to a
    ticker (about 3.9% of reported value).
  - True option returns (strike/expiry/premium/long-short missing).
  - Positions under 0.5% share change are treated as holds; a manager could
    have traded within that band.
  - The sample has at most **three usable 6-month cohorts** and **one usable
    12-month cohort**. The market was very volatile and cross-sectional
    disperson was large; outliers dominate means, so medians and
    manager-equal-weight figures are shown beside means.
  - Only US-listed positions match tickers; foreign listings and funds are
    under-covered. 13F lag and stale filings (Scion) reduce comparability.

## 6. Best and worst individual stock trades

Tables below group by **ticker and period** so the same event is not counted as
independent when many managers traded it. `Reported px` is the 13F quarter-end
value per share; `Close` is the split-rebased close on the report date (for
SNDK $237.38 became $29.67 after an 8-for-1 split; returns use adjusted
prices). `Value` is the sum of reported positions in that ticker-period, $m.
Individual manager rows, including exact manager names and action, are in
`best_buys.csv`, `worst_buys.csv`, `best_sells.csv`, `worst_sells.csv`.

### Best buys (6-month excess vs US market, >= $10m positions)

| Ticker | Managers (example) | Period | Value $m | Reported px | Close | 6m return % | Market % | Excess % |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| SNDK | Englander, Griffin, Renaissance + | 2025-12-31 | 2,130 | 237.38 | 29.67 | +857.8 | +10.5 | +847.3 |
| ICHR | State Street | 2025-12-31 | 24 | 18.43 | 18.43 | +509.2 | +10.5 | +498.7 |
| UCTT | Englander, State Street | 2025-12-31 | 61 | 25.33 | 25.33 | +462.9 | +10.5 | +452.4 |
| PRAX | Cohen, State Street | 2025-09-30 | 127 | 53.00 | 53.00 | +421.6 | -2.0 | +423.6 |
| SNDK | Druckenmiller, Englander, Renaissance + | 2025-09-30 | 731 | 112.20 | 14.02 | +410.3 | -2.0 | +412.3 |
| MXL | State Street | 2026-03-31 | 88 | 17.39 | 17.39 | +419.3 | +16.9 | +402.4 |
| ERAS | State Street | 2025-12-31 | 23 | 3.72 | 3.72 | +392.5 | +10.5 | +382.0 |
| AEHR | State Street | 2025-12-31 | 13 | 20.19 | 20.19 | +375.8 | +10.5 | +365.3 |
| IBRX | State Street | 2025-12-31 | 33 | 1.98 | 1.98 | +342.2 | +10.5 | +331.7 |
| AXTI | Griffin, Cohen | 2025-12-31 | 37 | 16.35 | 16.35 | +340.9 | +10.5 | +330.4 |

### Worst buys

| Ticker | Managers (example) | Period | Value $m | Reported px | Close | 6m return % | Market % | Excess % |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| GOSS | State Street | 2025-12-31 | 29 | 3.10 | 248.00 | -94.7 | +10.5 | -105.2 |
| SION | Griffin, State Street | 2026-03-31 | 77 | 40.09 | 40.09 | -86.9 | +16.9 | -103.8 |
| MVIS | BlackRock | 2026-03-31 | 13 | 0.64 | 9.60 | -84.4 | +16.9 | -101.3 |
| CMPX | BlackRock, State Street | 2026-03-31 | 86 | 5.29 | 5.29 | -80.3 | +16.9 | -97.3 |
| SOC | BlackRock, State Street | 2026-03-31 | 231 | 16.52 | 16.52 | -79.1 | +16.9 | -96.0 |
| VRRM | BlackRock, Englander, State Street | 2026-03-31 | 446 | 14.29 | 14.29 | -78.3 | +16.9 | -95.2 |
| EYPT | BlackRock, Griffin, State Street | 2026-03-31 | 144 | 12.89 | 12.89 | -74.6 | +16.9 | -91.6 |
| SSTK | BlackRock, State Street | 2026-03-31 | 94 | 16.61 | 16.61 | -74.6 | +16.9 | -91.5 |
| MRLN | Baillie Gifford | 2026-03-31 | 15 | 7.35 | 7.35 | -74.4 | +16.9 | -91.4 |
| ZEPP | Cohen | 2025-12-31 | 16 | 26.94 | 26.94 | -80.7 | +10.5 | -91.2 |

### Best sells (stock fell after the sale; saved loss)

| Ticker | Managers (example) | Period | Value $m | Reported px | Close | 6m return % | Market % | Excess % |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| GOSS | Englander | 2025-12-31 | 11 | 3.10 | 248.00 | -94.7 | +10.5 | -105.2 |
| CABO | BlackRock, State Street | 2026-03-31 | 82 | 91.21 | 91.21 | -87.9 | +16.9 | -104.9 |
| SOC | Englander, Griffin | 2026-03-31 | 44 | 16.52 | 16.52 | -79.1 | +16.9 | -96.0 |
| ACCH | BlackRock | 2026-03-31 | 12 | 2.28 | 2.28 | -75.4 | +16.9 | -92.4 |
| VRRM | State Street | 2025-12-31 | 133 | 22.41 | 22.41 | -81.0 | +10.5 | -91.5 |
| CAPR | Fidelity, Englander, Griffin + | 2026-03-31 | 76 | 30.40 | 30.40 | -68.9 | +16.9 | -85.8 |
| ADCT | Cohen | 2026-03-31 | 13 | 3.75 | 3.75 | -67.5 | +16.9 | -84.4 |
| UWMC | Griffin, Renaissance | 2026-03-31 | 28 | 3.62 | 3.62 | -67.4 | +16.9 | -84.3 |
| VISN | Fidelity, Englander, Renaissance | 2026-03-31 | 84 | 18.20 | 18.20 | -67.1 | +16.9 | -84.1 |
| ALMS | Englander | 2026-03-31 | 13 | 22.03 | 22.03 | -66.5 | +16.9 | -83.4 |

### Worst sells (stock rose after the sale; sold too early)

| Ticker | Managers (example) | Period | Value $m | Reported px | Close | 6m return % | Market % | Excess % |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| SNDK | Druckenmiller | 2025-12-31 | 19 | 112.20 | 29.67 | +857.8 | +10.5 | +847.3 |
| SNDK | Soros, Griffin | 2025-09-30 | 60 | 78.78 | 14.02 | +410.3 | -2.0 | +412.3 |
| MXL | BlackRock, Fidelity | 2026-03-31 | 325 | 17.39 | 17.39 | +419.3 | +16.9 | +402.4 |
| AEHR | Baillie Gifford | 2025-12-31 | 26 | 20.19 | 20.19 | +375.8 | +10.5 | +365.3 |
| AAOI | Griffin, Cohen | 2025-12-31 | 45 | 30.39 | 34.86 | +325.0 | +10.5 | +314.5 |
| TXG | Wood, Renaissance | 2026-03-31 | 270 | 21.23 | 21.23 | +325.6 | +16.9 | +308.7 |
| IOVA | State Street | 2026-03-31 | 61 | 3.51 | 3.51 | +322.2 | +16.9 | +305.3 |
| LITE | Englander, State Street, Cohen | 2025-09-30 | 486 | 162.71 | 162.71 | +302.4 | -2.0 | +304.5 |
| TWST | Baillie Gifford, BlackRock, Wood + | 2026-03-31 | 640 | 47.52 | 47.52 | +306.7 | +16.9 | +289.7 |
| BLZE | BlackRock | 2026-03-31 | 13 | 3.45 | 3.45 | +305.5 | +16.9 | +288.6 |

### What these examples mean and do not mean

- These are **reported quarter-end positions**, not purchases or sales at a
  known date. A "NEW" or "ADD" row could include several intra-quarter trades;
  a "SELL" row may be an exit at any point between the two quarter ends.
- The extreme winners and losers are often the same ticker repeated across
  managers (SNDK appears repeatedly at the top of both the best-buy and
  worst-sell lists). Treat them as one event, not multiple independent
  successes or failures.
- Several worst buys are small, speculative biotech or microcap names bought by
  index-like firms (BlackRock, State Street, Fidelity) across thousands of
  positions; those are not concentrated conviction bets.
- Reported prices can differ from the split-rebased close used for returns
  (SNDK, GOSS, MVIS). The return columns are split-adjusted; `Reported px` is
  the raw 13F quarter-end value per share.

## 7. Files and how to reproduce

All under `scratch/worker_investor_trades/`:

- `fetch_history.py` - fetched 6 quarters of 13F filings from SEC EDGAR into
  `raw/` (170 JSON files), using saved filing metadata and no production cache
  writes.
- `analyze.py` - builds holdings, trades, returns, benchmarks, and all tables.
- `trades_stock.csv.gz` - 109,932 stock trade rows with all columns.
- `trades_options.csv.gz` - 44,327 option rows.
- `manager_stats.csv` - manager results vs Fama-French market, 6-month report
  date; `manager_stats_file.csv` - filing-date basis; `manager_stats_ew.csv` -
  equal-weight stock benchmark.
- `action_stats.csv` - aggregate action tables for all three benchmark bases.
- `coverage.csv` - mapped/unmapped coverage by manager-quarter.
- `options_stats.csv` - option summary by type/action/horizon.
- `best_buys.csv`, `worst_buys.csv`, `best_sells.csv`, `worst_sells.csv`,
  `best_trades.csv`, `worst_trades.csv` - individual trade lists (>= $10m
  entries; see CSV for exact columns).
- `extreme_events.csv` - ticker-period grouped extreme events.
- `analysis.log` - run log.

Run:

```bash
/tmp/venv/bin/python scratch/worker_investor_trades/fetch_history.py
/tmp/venv/bin/python scratch/worker_investor_trades/analyze.py
```

The fetch script reuses existing `raw/` files when present; `analyze.py` is
offline and does not touch production code, scoring, or `reports/decisions.md`.
