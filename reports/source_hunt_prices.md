# Free and unconventional sources for prices, delisted names and spreads

Run 2026-12-15. This page records what was tested for 2010-2025 daily OHLCV,
historical bid-ask spreads and delisted US stock prices. It does not change any
score, rank, panel, buy zone or frozen result. No key or token is printed.

## Short answer

No free source covers every delisted US stock from 2010 to 2025 with daily
OHLCV and bid-ask spreads. The gap is now smaller.

1. **Yahoo chart API with `period1=2010` gives full OHLCV for current tickers.**
   AAPL, MSFT, XOM, JPM and CVX each returned **4,013 daily bars** from 2010-01
   to 2026-12 with open, high, low and volume all filled. `tools/ohlcv.py`
   defaults to `period="2y"`, so the repo has not been using the full history.
   This covers most panel names that still trade, but not old delisted names
   and no bid-ask quotes.
2. **The Kaggle Quandl WIKI mirror is the best free source for old and delisted
   names.** It has **15,389,314 rows**, **3,199 tickers** and dates from
   1962-01-02 to **2018-03-27**. It covers **94 of the 131** S&P 500 names in
   `reports/missing_prices.md`, **127 of 215** S&P membership tickers with no
   panel row, and **590 of 666** panel names. It gives OHLCV plus adjusted OHLC.
   It covers full 12-month panel windows for **2,586 of 2,719 rows in 2010-2016**.
   It is not a 2018-2025 source.
3. **FMP free stable EOD works for current tickers back to 2010.** AAPL from
   2010-01-01 to 2010-12-31 returned **252 rows** with OHLCV and VWAP. Delisted
   SIVB and FRC return HTTP 402 (`Premium`). The free limit is 250 calls a day.
   A separate free endpoint lists delisted companies with delist dates.
4. **No free full source covers delisted stocks for 2018-2025.** Best free lead:
   **Mostly Right**, which has 15,600,518 delisted price rows since 2010 and
   19,275 delisted securities. Its preview is public, but querying or
   downloading needs a free account key and a monthly row allowance (25,000
   rows a month on a free workspace); its licence field is blank. Lowest-cost
   complete archives: **MarketParquet $79 once** and **StockDataArchive $99 once**.
5. **No free historical NBBO quote file for 2010-2025.** Free practical route:
   use the MIT `bidask` EDGE estimator on OHLCV to estimate effective spreads
   (Ardia, Guidotti and Kroencke, JFE 2024), or use the CC BY 4.0 monthly CRSP
   estimates (1993-2021). Both are estimates, not actual bid-ask quotes.
   The open CRSP file hashes the CRSP permno, so it has no ticker to join on.
6. **The Internet Archive Google Finance file is a useful secondary source.**
   It has **4,974 tickers**, **17,726,722 rows**, OHLCV up to 2016-12-19 (the
   earliest sampled row is 1991-12-16), and covers 57 of 131 missing names. It
   has no licence statement and no adjusted close, so use it for cross-checks
   only.

## Live tests and sources

| Source | URL or endpoint | Fields | History window | Free limit | Licence | Live test | Covers delisted 2010-2025 OHLCV? | Historical spreads? | Recommended action |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Yahoo chart API (direct) | `GET https://query1.finance.yahoo.com/v8/finance/chart/{ticker}?period1=1262304000&period2=1765843200&interval=1d` | timestamp, open, high, low, close, volume, adjusted close | Full available history. Tested 2010-01 to 2026-12 | No key, no card. Unofficial endpoint; keep volume low | Yahoo terms; internal research only | **5/5 current names** returned 4,013 bars with all OHLCV filled. Delisted EK, CBE, CFC, LEH, WLP, TYC, KFT, SIVB and FRC gave 404. BBBY and APC gave 400. EMC gave 200 but only 2023-2026 (reused ticker) | No for old delisted names. Yes for current listed names | No | Use for current panel names. Add a full-history fetch path or pass `period="max"`; check ticker reuse first |
| FMP stable EOD | `GET https://financialmodelingprep.com/stable/historical-price-eod/full?symbol=AAPL&from=2010-01-01&to=2010-12-31&apikey=...` | symbol, date, open, high, low, close, volume, change, changePercent, vwap | Tested 2010; full history for listed symbols | 250 calls a day on free key | FMP free: personal/internal use; public display needs licence | AAPL 2010 gave **252 rows** (split-adjusted: 2010-01-04 close 7.62). SIVB and FRC gave HTTP 402 Premium | No. Blocks delisted/special symbols | No (only current quote has bid/ask) | Cross-check current panel names; 546 of 666 panel names are in today's wide screen; about 3 days at 250 calls a day |
| FMP delisted list | `GET https://financialmodelingprep.com/stable/delisted-companies?limit=...` | symbol, companyName, exchange, ipoDate, delistedDate | Current list | Same 250 calls a day | FMP free | HTTP 200; returns rows (100 with `limit=1000`) | Metadata only, no prices | No | Use to label delist dates and find ticker reuse; not a price source |
| Kaggle Quandl WIKI mirror | `https://www.kaggle.com/api/v1/datasets/download/marketneutral/quandl-wiki-prices-us-equites` | ticker, date, open, high, low, close, volume, ex-dividend, split_ratio, adj_open, adj_high, adj_low, adj_close, adj_volume | **1962-01-02 to 2018-03-27** | Existing Kaggle credentials work. 463 MB zip; 1.8 GB CSV | Kaggle says `Unknown`; Quandl called the source public domain. Verify before public display | Downloaded and scanned all **15,389,314 rows**. **94/131** missing report names; **590/666** panel names; **2,586/2,719** panel rows for 2010-2016; 407/429 rows in 2017 have the ticker but the window is not complete after 2018-03-27 | Partial (delisted and old names through 2018-03; not 2018-2025) | No | Best free backfill for 2010-2016 OHLCV and delisted names. Map ticker changes, verify CIK/name, store outside git |
| Internet Archive Google Finance EOD | `https://archive.org/download/academictorrents_c5a49e46249fef6a3219919fef96fd0265da4d3a/endofday.tar.gz` | `surf_eod`: ticker, date, close, high, low, open, volume | Up to **2016-12-19**; earliest sampled row 1991-12-16 | No key; 250 MB download | No licence field (`licenseurl` and `rights` empty). From Google Finance public pages. Treat as internal research only | Downloaded 250 MB tar; **4,974 tickers, 17,726,722 rows**. **57/131** missing report names; **90/215** membership missing names. AAPL 2010-01-04 open/high/low/close 30.57/30.64/30.34/30.49, volume 123,432,050 | Partial (through 2016-12 only) | No | Secondary cross-check for 2010-2016; no adjusted close; check zero opens before use |
| Mostly Right delisted prices | `GET https://mostlyright.md/api/v2/public/tables/f78dc9a3-7452-455a-8e44-f6949db88a94/preview`; dataset page `https://mostlyright.md/datasets/us-stocks-and-etfs-prices-and-sec-fundamentals-since-2010` | 48 columns: symbol, eodhd_code, security_name, exchange, date, OHLC, adjusted_close, volume, dollar_volume, returns, moving averages | Since 2010; table updated 2026-12-13 | First 500 rows of each table free; preview 100 rows free. Query/download needs free account key. Free workspace 25,000 rows/month | Blank (`null`) in preview; terms not checked | Preview HTTP 200. Delisted price table **15,600,518 rows**; delisted securities **19,275 rows**. Source appears to be EODHD (`eodhd_code`) | Likely yes for 2010-2025; full access not free in bulk | No (OHLCV only) | Best free-account test for 2018-2025 delisted names. Ask owner to make a free key and test ~20 missing tickers within the 25k row/month cap |
| Harvard Dataverse CRSP spread estimates | `https://doi.org/10.7910/DVN/YAY4H6`; file `https://dataverse.harvard.edu/api/access/datafile/10372527` | MD5KYPERMNO, YYYYMM, SPREAD, EDGEMS, EDGES, EDGE, CHL, HJ, QM, QW | Paper sample May 1993 to Dec 2021; monthly | No key; 575 MB CSV + README PDF | CC BY 4.0 | Metadata and CSV head/tail read. File starts 199303; sample rows show monthly estimates | Price source separate; not ticker-joinable directly | **Estimated** monthly effective spreads. Not NBBO. Hashed permno; needs CRSP mapping | Not directly usable without a CRSP permno link. Use estimator on our OHLCV instead |
| `bidask` EDGE estimator | `https://github.com/eguidotti/bidask` (Python package `bidask`) | Inputs open, high, low, close; `edge`, `edge_rolling`, `spread` (EDGE, OHL, OHLC, CHL, CHLO, AR, AR2, CS, CS2, Roll) | Any OHLCV period | No key; MIT licence; pandas and numpy only | MIT | Code and docs read; not run on panel `data/panel.csv` | Works with any OHLCV, including free WIKI/Yahoo/FMP history | **Estimated** effective spread, not actual quotes. Needs at least 3 bars; use a month or longer for stability | Good freeze-safe context metric to estimate historical spreads from OHLCV. Label as an estimate |
| Hugging Face AmirTrader YahooFinance | `https://huggingface.co/datasets/AmirTrader/YahooFinance` | date, open, high, low, close, adj_close, volume; one Parquet per ticker | Sampled files: **2019-12-12 to 2026-12-11** | No key; 6,883 ticker files | MIT metadata; Yahoo-derived data terms apply | **44 of 131** missing report names have a file; 92 of 215 membership missing names. Sampled AA, APC, DELL, BUD, SATS, STI, WCG: **1759 rows** each for AA/DELL/BUD; APC only 210 rows from 2026-02; STI only 1,159 rows from 2022-05 | No for 2010-2018. Partial for 2020-2025; some files are reused tickers | No | Useful free OHLCV for 2020-2025 current names and cross-check only after name/CIK check. APC and STI prove ticker reuse risk |
| Hugging Face DeepStock processed | `2084Collective/deepstock-stock-historical-prices-dataset-processed` | stock, date, open, close only | 13,915,318 rows; date range not scanned | No key | Licence field empty | Metadata and README read; no high/low/volume | Cannot fill OHLCV or spread needs | No | Skip unless only open/close is enough |
| Hugging Face HexQuant Stocks-Daily-Price | `HexQuant/Stocks-Daily-Price` | symbol, date, OHLC, volume, adj_close; 7,000+ US stocks | Not tested | Gated: README says subscription to Papers With Backtest is required | `license: other` | Metadata and README read | Not free | No | Skip: gated behind paid subscription |
| Kaggle Arandkei delisted archive | `rodas86/arandkei-historical-delisted-assets-archive` | TICKER, DATE, OHLC, ADJ_CLOSE, VOLUME, indicators | 21 tickers (plus a bad `0` ticker); dates vary; 67,645 rows | Existing Kaggle credentials work; 6.3 MB download | CC BY 4.0 | Downloaded and scanned. **None** of EK, CBE, CFC, LEH, WLP, SIVB, FRC, BBBY, MON, APC or EMC is in it | No for our missing names | No | Skip: small hobby archive with no S&P names tested |
| Kaggle Huge Stock Market Dataset | `borismarjanovic/price-volume-data-for-all-us-stocks-etfs` | Date, Open, High, Low, Close, Volume, OpenInt | To Nov 2017 | Existing Kaggle credentials | CC0 | Metadata only (809 MB; not downloaded) | Older than WIKI; same type of US stock/ETF archive | No | Use only if WIKI has a gap; WIKI is newer and already tested |
| Stooq via Wayback Machine | `https://web.archive.org/cdx/search/cdx` | Stooq CSV endpoints | n/a | No key | n/a | CDX had no snapshot for EK, CBE or KFT quotes. One SIVB snapshot (2026-05-10) existed, but the fetch was refused | No | No | Do not depend on archive snapshots |
| Twelve Data Basic | `GET https://api.twelvedata.com/time_series?symbol=SIVB...` | OHLCV | Delisted query | Existing key; Basic plan | Personal use | SIVB, FRC and EK all returned 404 | No | No | Do not use for delisted names |
| Alpaca free IEX feed | `https://docs.alpaca.markets/us/docs/historical-stock-data-1` | Bars, quotes, trades (IEX feed only without paid SIP) | IEX history, recent years only | Free account needed; IEX feed only | Alpaca terms; IEX only about 2.5% of volume | Docs read; no key in env; not tested live | Partial and not consolidated NBBO | No for 2010-2025; only partial IEX quotes after about 2016-2017 | Low priority; not a 2010-2025 spread fix |
| Databento | `https://databento.com/equities` | Trades, quotes (BBO), OHLCV | 2018+ for equities; 8+ years | $125 free credit, then pay as you go | Commercial terms | Page read; not tested live | No for 2010-2017 | Paid after credit; could sample 2018+ quotes | Not a free fix |
| MarketParquet | `https://marketparquet.com/pricing` | Daily and intraday OHLCV + delisted; 16,000+ stocks, 8,500 delisted | 2000-2026 | Free sample: last 1 year daily; 1-week intraday sample. Complete archive **$79 once** | Personal/research/internal business use; no raw redistribution | Pricing page read; free sample earlier known to be last 365 days | **Yes with $79 once** | No (OHLCV only) | Best low-cost full archive if owner will pay $79 once |
| StockDataArchive | `https://stockdataarchive.com/pricing` | Bars and tick/quotes; 23k+ delisted; 2003-2026 | 2003-2026 | **$49** S&P current bars; **$99** full universe bars; tick data $19 per ticker; full tick $599 | Internal/commercial use; no raw resale | Pricing page read; not purchased | Yes with $99 once (bars); quotes with $19 per ticker | Yes with paid tick data ($19 per ticker) | Best low-cost way to validate an estimated spread on one or two names |

## What the new tests change

- **Full OHLCV for current names is already free.** The earlier note said free
  Yahoo OHLCV covered only recent bars. The old `tools/ohlcv.py` call uses
  `period="2y"`; the direct chart endpoint gives 4,013 daily bars from 2010 with
  all OHLCV columns. For 546 of 666 panel names in today's wide screen, this can
  fill 2010-2025 open, high, low, close and volume at no cost. FMP free stable
  EOD gives the same window plus VWAP on a 250-call daily quota.
- **The Quandl WIKI archive is larger and better than the earlier hunt
  suggested.** Earlier tests checked only 47 missing names and found 2. This
  run scanned the full 15.4M-row archive: **94 of 131** names in
  `reports/missing_prices.md` are present. WIKI has OHLCV and adjusted OHLC for
  2010-2018-03. For 2010-2016 panel windows, 2,586 of 2,719 rows have a full
  12-month price window. This can improve the 2010-2016 panel without new
  scores or weights.
- **The Internet Archive Google Finance file adds another 2010-2016 source.**
  It covers 57 of 131 missing names and 4,974 tickers, but has no adjusted
  close and no stated licence.
- **No free source closes 2018-2025 delisted names.** WIKI stops in March 2018;
  IA stops in December 2016; HF AmirTrader starts in December 2019 and has
  reused tickers; Tiingo, FMP and Twelve Data block or do not serve the old
  delisted names; EODHD free has one year. Free account lead: Mostly Right.
  Paid low-cost fallbacks: MarketParquet $79 once; StockDataArchive $99 once.
- **No free historical bid-ask quote file exists for 2010-2025.** The best
  practical route is the MIT `bidask` EDGE estimator on saved OHLCV, with the
  Harvard Dataverse CC BY 4.0 CRSP monthly estimates as a reference. The CRSP
  file has hashed permnos and ends in 2021. Actual NBBO quotes need a paid feed
  (Polygon Advanced, Databento, Tiingo IEX, StockDataArchive tick).

## Integrity checks before using any new price file

- **Ticker reuse is real.** Yahoo returned 2023-2026 data for EMC (old EMC left
  in 2016); HF AmirTrader `APC` starts 2026-02 and `STI` starts 2022 with a
  different price scale; `tiingo2_SIVB.csv` already in cache runs to 2026 even
  though SVB failed in 2023. Always join by company/CIK or delist date, and cut
  each series at its delist date. Do not join a new ticker's prices to an old
  membership row.
- **Map ticker changes.** WIKI has no KFT file because the company is under a
  later ticker; check `data/ticker_changes.csv` before calling a name missing.
- **Use the right price columns.** WIKI raw `open/high/low/close` are
  unadjusted; `adj_open/adj_high/adj_low/adj_close` are adjusted. FMP stable EOD
  is split-adjusted (AAPL 2010 close 7.62 vs raw 214.01), not dividend-adjusted
  unless the dividend-adjusted endpoint is used. IA Google Finance has raw OHLCV
  and no adjusted close; sampled pre-2000 rows show zero opens, while tested
  2010 AAPL opens were valid. Check for zero or negative values.
- **Licence limits.** WIKI's Kaggle page says `Unknown` although Quandl called
  the source public domain. IA has no licence field. FMP free bans public
  display without a licence. Yahoo and HF AmirTrader are free for research but
  carry vendor terms. Check before showing any new data publicly.

## Recommended next actions

1. **Use full-history Yahoo chart fetches for current listed panel names.**
   Add a full-history option to the OHLCV cache (for example `period="max"` or
   explicit `period1`/`period2`) and fetch the 546 panel names that are still in
   the wide list. Cross-check a sample against existing adjusted closes and FMP.
   Do not change scores or weights; this is data quality and context only.
2. **Load the WIKI mirror for 2010-2016 delisted names.** Keep it in ignored
   cache, map ticker changes, verify company identity and compare overlapping
   closes with existing price files. Use it to fill old panel price windows,
   T+1 open fills and OHLCV for spread estimates. Use IA Google Finance only as
   a secondary cross-check and verify its licence first.
3. **Use FMP free stable EOD as a second current-name source.** Its 250 calls a
   day can pull the 546 current panel names in about 3 days and add VWAP and a
   second split-adjusted OHLCV cross-check. Use `/stable/delisted-companies` to
   label delist dates and reused tickers.
4. **Test Mostly Right for 2018-2025 delisted names.** It is the only source
   found with daily delisted OHLCV since 2010 (15.6M rows) and a free entry
   path. The owner must create a free account and key; the free workspace allows
   25,000 rows a month. Start with 10-20 missing names and compare against WIKI
   overlap before paying for more. If it is not enough, MarketParquet ($79
   once) or StockDataArchive ($99 once) is cheaper than a data subscription.
5. **Estimate historical spreads, do not call them quotes.** Use the MIT
   `bidask` EDGE estimator on WIKI/Yahoo/FMP OHLCV for monthly or yearly
   context. Label it "estimated effective spread" and state the window. The
   Harvard Dataverse CRSP file cannot be joined to tickers without a CRSP
   permno map and ends in 2021. If a real quote check is needed, $19 buys one
   ticker's full tick/quote history from StockDataArchive; use that to check
   the estimator error, not to buy the full universe.
6. **Keep Alpaca and other partial IEX routes out of the main path.** The free
   Alpaca IEX feed is not consolidated NBBO and does not cover 2010-2015. Do not
   use it as a substitute for 2010-2025 historical spreads.
