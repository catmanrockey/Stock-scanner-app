# The wide screen

`data/wide_screen.csv` holds **6,609 tickers** on one row each. It is built once from
free sources: the SEC XBRL frames endpoint (one request a tag, every filer in the
period), the price files already in `cache/`, and `data/wide_prices.parquet` when a
Stooq archive has been imported. No key is used.

| Column | Rows with a value | Share |
| --- | --- | --- |
| last close (`price`) | 5,949 | 90.0% |
| 12-1 momentum (`mom12_1`) | 5,590 | 84.6% |
| annual revenue (`revenue`) | 5,147 | 77.9% |
| net margin (`net_margin`) | 4,995 | 75.6% |
| return on equity (`roe`) | 5,166 | 78.2% |
| P/E (`pe`) | 2,561 | 38.8% |
| market cap (`mkt_cap`) | 4,831 | 73.1% |

The app's **Whole Market Deep Scan** runs the 16-test audit over every ticker in
this file and saves it for the app. Its coverage is in `reports/whole_market.md`.

## What was asked for and when

- Duration tags, `CY2025` and `CY2024`: revenue, net income, operating cash flow.
- Instant tags, `CY2025Q1I`, `CY2025Q2I`, `CY2025Q3I`, `CY2025Q4I`: assets, liabilities,
  equity and share count. Each balance is matched to the company's own year end,
  within 45 days, so a June year end does not borrow a December balance.
- 15 tag names were tried in order for the 7 fields.
- 0 frames were downloaded this run; an empty cache needs 36. Every reply
  is kept in `/tmp/wide_frames`, so a rebuild reads the disk.
- The last price date in the file is 2026-12-14, and the newest annual period is CY2025.
- The build took 17 seconds.

## The limits, in plain words

- **The frames endpoint serves the value of record today.** A restatement shows the
  new number, not what a reader saw when it was filed.
- **225 tickers take at least one figure from the per-company SEC
  file.** The frames endpoint groups filers by calendar period, so a company with an
  odd year end, or a tag the frames pass does not ask for, comes back blank there.
  `tools/facts_fallback.py` reads that company's own file and saves the annual value
  in `data/wide_facts_extra.csv`. It fills a blank cell only, never a filled one, and
  it does not use a bank's interest income as revenue.
- **Most of the blank revenue cells cannot be filled by any free filing source.**
  Of the companies with a blank revenue, 1,356 report no annual revenue tag at all:
  they are funds, trusts, shell companies, or banks that report interest income
  instead. 86 filed only a 2024 year, and this screen does not use that year, because
  the row would then mix a 2024 revenue with a 2025 balance and give a wrong margin.
- **A price file exists for 5,949 of the 6,609 tickers: 0 from Stooq closes, 4,008 from the online fetch, 226 from the Nasdaq list, and 0 from the saved summary.** The rest have facts but no price, so they have no P/E and no momentum. `tools/prices_online.py` fills `data/wide_prices.parquet` from a public endpoint, 20 tickers a call, with no key and no file. The Stooq archive is the other source: it holds one ZIP of the whole US market but blocks a server download, so it needs a person to save `d_us_txt.zip` in a browser and run `tools/import_stooq_bulk.py <zip> --wide`.
- **The small summary file keeps the prices, because the parquet does not.** The import writes both files. The parquet holds every close and stays out of git: it is large, and the disk of a hosted app is cleared when the app reboots. The summary holds the last close, the 12-1 momentum, the 52-week range, the 200-day line and the yearly volatility of each ticker, and it is in git. Add it to the repo once, and every later build reads the prices without a new upload.
- **A ratio is blank, never zero, when an input is missing or a denominator is
  negative.** A negative equity leaves return on equity blank, because the sign of the
  ratio would then say the opposite of the filing.
- **A ticker whose price file stops early keeps its last close.** `as_of` shows the
  date, so a stale line is visible and is not read as today's price.
- **No liquidity column.** The price files hold no share volume, so dollar volume
  cannot be computed from them. A screen that needs it needs a price feed that
  carries volume.
- **For a bank or an insurer, operating cash flow is not a business cash flow.** The
  `ocf` columns hold the number the filing reports, and a reader should not read them
  as free cash: JPMorgan's year shows a large negative operating cash flow.
- **21 tickers have a price and no annual facts.** The SEC map gives the
  ticker to CIK link, and a company that moved into a new holding company points at a
  CIK with no annual frame yet: XOM is one, and its row shows `daily` as its only
  source. The row is kept so the gap is visible, not dropped.
