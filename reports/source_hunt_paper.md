# Free ways to run a 30-day forward paper-trading test

Date: 2026-12-15. Research only. This page does not change any score, rank,
bucket, buy zone or frozen panel. No real money, account, key or order was
created or used.

## Short answer

1. **Build the local simulator first.** The repo already has the signal record
   (`cache/scan_log.csv`), the fill formula (`tools/system_metrics.next_open_fill`)
   and free OHLCV access (`tools/ohlcv.py`). A small timestamped paper ledger can
   start today, with no account and no new library.
2. **Alpaca Paper Trading API is the best free broker simulator if the owner
   wants real order-routing timestamps.** A paper-only account needs an email,
   email confirmation, MFA and a paper API key. There is no card and no live KYC
   for paper only. Paper fills are simulated against NBBO. Fill latency can be
   read from `submitted_at` / `filled_at`, but the simulator is not a live order.
3. **No free source gives historical NBBO or full order-book data for US stocks.**
   Free data gives bars, not bid/ask history. IEX Cloud closed in August 2024.
   Cboe and NYSE quote/order-book history is paid.
4. **The 30-day forward clock cannot be shortened.** A true 30-day forward test
   needs 30 calendar days of new alerts. The repo has only 3 scan days and 7
   guarded buy alerts so far (143 raw rows fail the current quality, risk and safe-buy guard). A local replay can test the code now, but it is a replay, not
   30-day forward evidence.

## What each source offers

| Source | Signup / key | Free limits | License / terms | What it can give the 30-day test |
|---|---|---|---|---|
| **Alpaca Paper Trading API** (`paper-api.alpaca.markets`) | Paper-only account with email; confirm email and MFA; generate separate paper key ID and secret in dashboard | Free. Paper balance $100,000 default. Trading API 200 requests/min. Free Basic market data: IEX only, history since 2016, latest 15 minutes excluded, 30 websocket symbols, 200 calls/min. Paid SIP data is $99/month | Alpaca terms; personal paper use. Paper account gets IEX data only | Real-time **simulated** order routing. Order record has `submitted_at`, `created_at`, `filled_at`, `updated_at`, `filled_avg_price`, `filled_qty` and status. Gives measured API latency and simulated fill/partial-fill latency over 30 days. Not live market impact or real queue position |
| **Tradier Sandbox** (`sandbox.tradier.com/v1`) | Tradier Brokerage account holder; get sandbox account ID and token from dashboard | API included with account. Sandbox uses delayed 15-minute data; no streaming in sandbox; Level 1 only; personal use | Tradier terms; account required | Delayed paper orders with fill timestamps. Worse than Alpaca for a free account-only start because a brokerage account is needed first |
| **QuantConnect Paper** | QuantConnect account needed. Docs say paper brokerage needs no real brokerage account; pricing page does not show it on the free column | Included with a QuantConnect subscription according to v1 docs; free-plan table marks paper trading as not included (check current pricing) | QuantConnect terms; closed platform | Paper fills with live/cloud data, but adds a platform account and likely a paid plan. No reason to add it to this repo now |
| **IBKR, Webull, TradeStation, Schwab paper** | Account holder only (IBKR requires a funded live account; others require their own user account) | Not free for a no-account test | Broker terms; API access restricted | Not suitable for a free, no-account start |
| **Yahoo Finance via existing `yfinance`** | No key, no account | Unofficial public endpoint. 1m about 7-30 days; 2m-90m about 60 days; 1h about 730 days; daily long history. No published rate limit; throttle/cache | Yahoo terms; unofficial API, personal research, no SLA, commercial use restricted | Daily and 15m/1h OHLCV bars for **next-open / next-bar fill simulation**. No bid/ask, no order book, no real fill status. Live test: HIG and MSFT daily and 15m fetched; local 15m cache covers 60 days |
| **Tiingo IEX historical intraday** (existing `TIINGO_API_KEY`) | No new account; existing key | Starter: 500 unique symbols/month, 50 requests/hour, 1,000 requests/day, 1 GB/month. IEX historical intraday included in test. Full TOPS bid/ask needs an IEX Exchange agreement; without it Tiingo serves derived reference data | Internal use only on Starter | 15-min/5-min OHLC bars from IEX, good as a second local bar source. Historical bar endpoint returned OHLC only, no bid/ask. Live test below |
| **Stooq** | Bulk database no key shown; CSV endpoint now requires a CAPTCHA-gated API key (as of early 2026) | Free bulk archives: US hourly about 635 MB, US 5-minute about 735 MB; personal use only, no commercial use, no redistribution | Narrow personal-use license; no redistribution | Historical hourly/5-minute bars for replay only. Not a real-time forward feed. CSV test hit a CAPTCHA page; do not bypass it |
| **IEX Exchange HIST** | No key for some exchange files | IEX-only TOPS/DEEP pcap files, T+1; multi-GB per day | IEX terms | Not practical: IEX-only, huge files, no consolidated NBBO, no daily bars. IEX Cloud shut down 2024-08-31 |
| **Nasdaq public API / Nasdaq Data Link** | Nasdaq Data Link premium datasets need key/subscription. Public Nasdaq quote API is daily-only in existing `tools/fetch_nasdaq.py` | Free public daily history; intraday history is a premium Data Link product | Nasdaq terms | No free historical intraday order data found. Existing daily Nasdaq source is useful as a price cross-check, not for fills |
| **Cboe DataShop Equity & ETF Quotes** | Paid subscription; sample file only | 1-minute to EOD quotes with bid/ask from 2010, historical ordering | Paid license | Best fit for historical bid/ask and quote data, but not free. Free sample is not a 30-day test |
| **NYSE TAQ** | Paid license; free sample data | NBBO, trades, depth of book, from 1993; documented price starts at $3,800/month | Paid license | Gold standard for historical fill replay, but not a free option |
| **Alpha Vantage / Twelve Data / Massive** | Existing keys may exist; free tiers today | Alpha Vantage 25 requests/day (intraday/history limits cut in 2026); Twelve Data Basic 8 credits/min, 800/day, intraday history limited; Massive free 5 calls/min, about 2 years EOD | Personal/internal use limits; vendor terms | Do not solve historical NBBO. Not recommended for a 30-day fill-latency test |
| **SEC EDGAR / FRED** | No key | Public | Public data terms | No quotes, no orders, no fills. Useful for events/macro context only, not fill latency |
| **Open-source local simulators** | No account | NautilusTrader (LGPL, sandbox adapter); `hftbacktest` (needs L2/L3 ticks); `paper-trader-mcp` (Apache-2.0, needs Alpaca SIP quotes); `Spoots48/paper-trader` (30-day local design example) | Depends on repo; Nautilus LGPL | Nautilus and hftbacktest are too heavy for this small repo and need data not available free. Existing project plus a small pandas/numpy ledger is a better fit. Use the 30-day repo only as a design reference, not as a dependency |

Sources checked:
- Alpaca paper: <https://alpaca.markets/docs/trading/paper-trading/> and <https://docs.alpaca.markets/docs/about-market-data-api>
- Alpaca order timestamps: <https://docs.alpaca.markets/docs/working-with-orders>
- Tradier sandbox: <https://docs.tradier.com/docs/sandbox>
- QuantConnect paper: <https://www.quantconnect.com/docs/v2/cloud-platform/live-trading/brokerages/quantconnect-paper-trading>
- Tiingo IEX: <https://www.tiingo.com/documentation/iex>
- Stooq bulk data and license: <https://stooq.com/db/h>
- IEX Cloud closure: <https://databento.com/blog/migrating-from-iex-cloud-to-databento>
- Cboe DataShop: <https://datashop.cboe.com/equity-etf-quotes>
- NYSE TAQ: <https://www.nyse.com/market-data/historical>
- NautilusTrader sandbox: <https://github.com/nautechsystems/nautilus_trader/blob/develop/crates/adapters/sandbox/README.md>

## Tests run on 2026-12-15

- **Alpaca paper API, unauthenticated:** `GET https://paper-api.alpaca.markets/v2/clock` returned HTTP 401. Same for `data.alpaca.markets/v2/stocks/AAPL/bars/latest?feed=iex` (HTTP 401). A paper-only account and paper key are needed; I did not create one.
- **Yahoo chart API, no key:** `AAPL range=5d interval=1h` returned HTTP 200 JSON.
- **Yahoo via yfinance:** `HIG` and `MSFT` daily and 15m bars fetched for a raw 2026-12-12 row used as a fill-model example (the current guard gives 0 buy alerts on 2026-12-12). HIG 15m bars on 2026-12-14: 46 rows, first bar 09:30 open 126.55. MSFT 15m first bar 09:30 open 440.18, while the yfinance daily bar open was 441.00. **Daily and intraday opens can differ slightly. Pick one source and record it.**
- **Local bar cache:** `cache/ohlcv_AAPL.csv`, `XOM`, `CVX` have 501 daily rows (2024-12-16 to 2026-12-15). Their 15m files have 1,536 rows (2026-09-22 to 2026-12-15, 60 days). The guarded buy alert list has 7 unique tickers over 2 scan days (2026-12-13 and 2026-12-15), so the cache covers only a few names; the local job must fetch bars for alert names as they arrive.
- **Saved alert record:** `cache/scan_log.csv` has 1,124 rows over 3 dates (2026-12-12, 2026-12-13, 2026-12-15). After the shared quality, risk and safe-buy guard with evidence from the complete saved scans, it holds **7 Core Quality buy alerts** across 7 tickers (0 on 2026-12-12, 2 on 2026-12-13, 5 on 2026-12-15) and 3 sell alerts. The raw count of 150 includes 143 rows that fail the current guard. A row with no archived scan row and no saved action/reason evidence is left out (BR on 2026-12-13 is one). There is no time column in `scan_log.csv`.
- **Local next-open test with existing `system_metrics.next_open_fill`:**

| Raw row example (not a guarded alert) | Alert price | Next session | Next daily open | Simulated buy fill (+0.05%) |
|---|---:|---|---:|---:|
| HIG 2026-12-12 | 126.02 | 2026-12-14 | 126.55 | 126.6133 |
| MSFT 2026-12-12 | 439.91 | 2026-12-14 | 441.00 | 441.2205 |

  These are raw 2026-12-12 rows, not current guarded buy alerts (the guard gives 0 buys on that date). The HIG price 126.02 matches the 2026-12-11 close. The next open is Monday 2026-12-14 09:30 ET, about 65.5 hours later. This is a simulated fill, not a broker fill.
- **Tiingo IEX, existing key:** `GET https://api.tiingo.com/iex/AAPL/prices?startDate=2026-12-14&resampleFreq=15min` returned HTTP 200 with 46 rows. Fields returned: `date`, `open`, `high`, `low`, `close`. No bid/ask fields in the historical bars response. Key was read from the environment and not printed.
- **Stooq CSV:** `GET https://stooq.com/q/d/l/?s=aapl.us&i=5` returned HTTP 200 HTML challenge page, not CSV. I did not try to solve the CAPTCHA.
- **Nasdaq public chart endpoint:** timed out after 15 seconds in this test. Existing daily Nasdaq history is still the known working path in `tools/fetch_nasdaq.py`.

## What counts as 30-day evidence

| Approach | Evidence it can produce | Limit |
|---|---|---|
| **Local simulator on saved alerts** | Timestamped simulated orders from real saved signals; fill at next daily open or next 15m/1h bar open; fill rate, simulated latency from signal to bar, slippage vs alert price, partial/unfilled flags if a bar is missing; a 30-day forward ledger after 30 calendar days have passed | The fill price is a modeled price, not a real quote. Latency is a simulation assumption. A replay of past alerts is not forward evidence |
| **Alpaca paper account** | Real-time paper orders with submitted/filled timestamps, simulated fill prices, partial fills, unfilled/canceled status; latency `filled_at - submitted_at`; fill quality vs reference quote; 30-day forward paper record | Needs owner signup and paper key. Paper simulator ignores market impact, latency slippage, queue position and liquidity size; random partial fills are artificial (10% of eligible fills). It proves software and routing behavior, not live fill quality |
| **Paid Cboe/NYSE historical quotes** | Historical NBBO/order-book replay, queue position, realistic fill study | Not free. Do not buy for this step |
| **Yahoo/Tiingo/Stooq intraday bars** | Bar-based fill replay and cross-check of local simulator; 60 days of 15m history from Yahoo, 730 days of 1h | No bid/ask or order book; no real elapsed-time forward evidence |

**Do not claim a 30-day forward result today.** The first real forward day can be
recorded now; day 30 is at least 30 calendar days later. The honest report today
is "0 of 30 days elapsed" plus a replay self-test.

## Recommended local build plan (no account, no new library)

### 1. Add a small paper ledger tool (freeze-safe, context only)

Suggested file: `tools/paper_ledger.py`. Use only `numpy`, `pandas`, `requests`
and the repo's existing helpers. Do not touch the score, rank, bucket, buy zone
or frozen panel.

Suggested files under `cache/paper/` (ignored in git):
- `orders.csv` — one row per simulated order.
- `fills.csv` — one row per fill or partial fill.
- `runs.csv` — each ledger update with timestamp, source and counts.
- `report.md` or a report under `reports/` once it has enough real days.

Suggested order columns:
`alert_id, signal_date, signal_at_utc, scan_slot, ticker, side, qty, notional, signal_price, order_type, submitted_at_utc, fill_at_utc, fill_price, slippage_bps, latency_seconds, latency_trading_bars, status, data_source, is_replay, note`.

### 2. Capture exact signal time first

`cache/scan_log.csv` has only `Date`. For new alerts, save `signal_at_utc` from
the scan run (the scan file name already carries UTC time, e.g.
`2026-12-15_034413_slot1.csv.gz`, and `cache/scans/index.csv` has `saved_utc`).
Scheduled scans run Monday 14:30, 17:00 and 19:30 UTC, so signals can occur
during the US session. Without the time, fill latency cannot be measured
honestly. Backfilled rows from the 3 existing days must be marked
`is_replay=true` and `signal_at_estimated=true`.

### 3. Use two fill rules

- **Baseline T+1 open:** use `system_metrics.next_open_fill(signal_close,
  next_open, side, 0.05)`. The next daily open is the first bar after the signal
  date. This already passes its hand test and needs no new code. Latency is
  `next_open_timestamp - signal_at_utc` in seconds and trading days.
- **Next bar (15m or 1h):** fetch bars for alert names with `tools/ohlcv.py` or
  yfinance. Take the open of the first bar after `signal_at_utc`, add 0.05%
  slippage, and record the bar timestamp and source. If the signal is after the
  close, the next bar is the next session's 09:30 ET bar. If the signal is
  intraday, the next 15m bar is a reasonable conservative delay. If no bar
  exists, leave `status=no_fill`; never use zero or a guessed price.
- **Optional Tiingo bar cross-check:** if the existing key is set, use 15-min
  IEX bars from Tiingo as a second source. Keep the source name in every row;
  do not mix Yahoo and Tiingo opens in one series without a flag.

### 4. Cost and status fields

Use the same written cost rule as the existing tools: 0.05% slippage per fill
(already in `next_open_fill`) and optional 10 bp a side if the parent wants the
frozen backtest comparison. Record commission/fee inputs separately. Do not
invent exact regulatory fees; make them configurable and label them.

### 5. Run the clock, then report only what is true

Run after each saved scan. On each run:
1. read new buy/sell alerts from `cache/scan_log.csv` and `cache/sell_log.csv`;
2. create orders with exact timestamp and source;
3. fill only when a bar timestamp after submission exists;
4. update fills with bar open + slippage and latency;
5. write counts and a "days elapsed" line.

The first honest 30-day check is at least 30 calendar days after the first
recorded order (on current date, not before 2027-01-14). Report: signals,
filled, unfilled, partial, median and 95th percentile latency (seconds and
trading days), fill rate, average slippage vs signal price, and spread vs the
same-day scan. Until day 30 or enough alerts, write **"Too early"**.

### 6. Optional Alpaca paper adapter, only after owner action

If the owner wants broker-simulator routing timestamps:
- Owner creates an **Alpaca Paper Only Account** with email, confirms email,
  enables MFA, and generates a paper API key.
- Save only in Freebuff project secrets as, for example,
  `ALPACA_PAPER_KEY_ID` and `ALPACA_PAPER_SECRET_KEY`. Never put a key in a
  file, chat or command.
- Use `requests` against `https://paper-api.alpaca.markets` only. Never use the
  live host. Submit small paper orders (for example 1 share or $100 notional
  where supported), poll `GET /v2/orders/{id}`, and save `submitted_at`,
  `filled_at`, `filled_avg_price`, `filled_qty`, status and `data_source`.
- Do not use `/v2/orders` against any live endpoint. Treat paper as a simulator;
  it ignores market impact, latency slippage and queue position, and its random
  partial fills inflate fill time.
- This needs no new library in the project; raw `requests` is enough.

## What local simulation cannot prove

- It cannot measure real quote-to-fill latency without real NBBO/order-book
  data. The free sources here have no historical bid/ask.
- It cannot prove live execution quality or market impact.
- It cannot create 30 elapsed days. A replay of the existing 3 scan days is only
  a code check.
- Daily and intraday opens from different vendors can differ (MSFT showed
  441.00 daily vs 440.18 on the first 15m bar), so the ledger must record the
  source and use one rule per report.
- Free Yahoo, Tiingo Starter and Stooq terms are personal/internal use with no
  redistribution. Check the terms before showing any derived paper results in
  a public product.

## Next practical step

Parent agent: add the local paper ledger with `--record`, `--update`, `--report`
and `--check`, seeded from the existing 7 guarded buy and 3 sell alerts as replay, then
start a fresh forward ledger. This needs no account, no key and no new library.
Separately, ask the owner only if they want an Alpaca Paper Only account and
paper key for measured broker-simulator timestamps. Until 30 calendar days pass,
the report must say **too early**.
