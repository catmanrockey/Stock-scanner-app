# Free data sources: clear steps, no credit card

Checked 2026-12-15. This page lists only sources that can be opened without a
credit card. No step here asks for card details. Where a sign-up needs your
email, I cannot do that part for you; you create the account, save the key in
Freebuff Secrets, and I test it.

**Never paste a key in this chat, in a file, or in a command.** Save it in
Freebuff under **Settings → Project settings → Secrets**. Secrets reach my
commands from the next message onward.

## 1. Figurewell (CyberMax) SEC facts — ready now, no account, no key, no card

This is the best free point-in-time source found so far. It gives SEC XBRL
facts by filing acceptance time, with the first-reported value beside the
latest value. The helper is already built and live-tested.

- Nothing for you to sign up for. No secret to add.
- Free limits: 100 calls a day per IP, 10 calls a minute. Calls are cached for
  12 hours in `cache/figurewell/`.
- Docs: <https://figurewell-api.cybermaxtools.com/docs>
- Test a ticker yourself in a browser:
  <https://figurewell-api.cybermaxtools.com/api/financials?ticker=AAPL&as_of=2025-10-30&form=all&limit=2>
- In the repo: `.venv/bin/python tools/figurewell_pit.py --probe AAPL --as-of 2025-10-30`
- To run the saved probe again: `.venv/bin/python tools/figurewell_pit.py --report`

What the live probe showed: HTTP 200 with no key and no card, Apple Inc. (CIK
320193), the 10-Q filed 2025-08-01 with acceptance time 2025-08-01T10:00:42Z,
and only filings accepted on or before `as_of=2025-10-30`. See
`reports/figurewell_probe.md`.

Limit: it is a free third-party API with a daily cap. It is not wired into any
score or panel. It must pass a bigger coverage and restatement test before it
can be used to lift the freeze.

## 2. Wisesheets API — saved, works on the free plan (live 2026-12-15)

`WISESHEETS_API_KEY` is saved and works. The live `/v1/me/` check shows the
free plan: 5,000 requests a month, 200 a minute, 5 years of history, no card.
No sign-up step is needed now.

- Tool: `.venv/bin/python tools/wisesheets_pit.py --status`
- Report: `reports/wisesheets_probe.md`
- Raw as-reported facts: `.venv/bin/python tools/wisesheets_pit.py --probe AAPL --metrics revenue,net_income --period 2024..2025`
- Key facts: `asReported=true` returns `filingDate`, `accession`, `tag`,
  `isSuperseded` and both old and new filing rows. A range starting in 2021 or
  2022 is refused; `2023..2025` is accepted. Rolling selectors such as `last5y`
  are refused with `asReported=true`. The 326-metric catalog has no market cap,
  enterprise value or forward EPS growth metric.
- Six known restatement names were tested for 2023-2025: 258 rows, 119 keys
  with more than one filing, 129 superseded rows, but 0 value changes. The
  probe can filter by filing date; a real restatement inside the free window is
  still needed before this counts as a proven point-in-time source. The freeze
  stays in force.
- API docs: <https://wisesheets.io/api/docs>
- Base URL: `https://api.wisesheets.io/v1/`

## 3. EODHD Free — saved, works on the free plan (live 2026-12-15)

`EODHD_API_TOKEN` is saved and works. The live `/api/user` check shows the free
plan: 20 API calls a day, 1 year of history, no payment method on file.

- Tool: `.venv/bin/python tools/eodhd_probe.py --status`
- Report: `reports/eodhd_probe.md`
- Probe saved names: `.venv/bin/python tools/eodhd_probe.py --probe FSTWF,ICRL --limit 5`
- Live test: AAPL.US returned 251 daily bars ending 2026-12-14. Of 14 missing
  names tested, 2 returned rows (FSTWF 2 rows, ICRL 1 row) and 12 returned no
  rows or 404. The tool used 15 of the 20 daily calls and now caps new calls at
  18 a day.
- One year of history is too short for the 3-year audit. The 72-name gap is
  not closed.
- Pricing page: <https://eodhd.com/pricing>
- Do not paste the token in chat or in a file.

## 4. Tiingo — existing key, free Starter covers DOW 30 fundamentals

Your `TIINGO_API_KEY` is already saved and works for prices. Tiingo's free
Starter plan includes fundamentals for the 30 DOW companies with 3 years of
history, so no new account and no card are needed to test that.

- You do nothing. Tell me to run the DOW 30 point-in-time test and I will use
  the saved key with one request at a time.
- Wider fundamentals and longer history are paid and need a card. I am not
  asking you to buy them.

## 5. Already free, no account, no key, no card

| Source | What it gives | State |
|---|---|---|
| Yahoo Finance via existing `yfinance` | Daily OHLCV, 60 days of 15m/1h bars, current bid/ask quote, long-term growth estimate | Free, no key, no account. Cache with `tools/ohlcv.py --ticker TICKER --fetch --intraday 60m` |
| SEC EDGAR (`data.sec.gov`, `www.sec.gov`) | Company facts, filings, 8-K and 10-Q text | Used live; no sign-up. Keep a contact User-Agent; the repo does |
| FRED (St. Louis Fed CSV) | Treasury yields, high-yield OAS, VIX fallback | Used live; no sign-up or key |
| FINRA short interest | Short interest file with settlement dates | Saved and used; no sign-up |
| Nasdaq Trader / SEC ticker and CIK files | Ticker lists and CIK map | Used; no sign-up |

## 6. Not free without a card — do not sign up for a trial

| Source | Why it is on the stop list |
|---|---|
| Sharadar SF1 (Nasdaq Data Link) | Free sample only. Full 5-year or full-history data needs a paid plan and card |
| Tiingo Fundamentals paid tier | Above the free DOW 30 Starter tier; needs a card |
| Fiscal.ai | Trial requires card details |
| ORTEX | Paid only |
| Koyfin, TIKR | Free accounts exist, but APIs are not open and data is not point-in-time; not a fit here |

## What I do when you save a new secret

1. Read it from Secrets, never from chat.
2. Send one low-cost test request.
3. If it works, write what it returns and what it does not cover.
4. Add a probe tool only if the source is useful; no score, rank or buy zone
   changes without owner approval and the freeze rule in `reports/decisions.md`.

Wisesheets and EODHD are now saved and tested. See `reports/wisesheets_probe.md`
and `reports/eodhd_probe.md`.

## Free Yahoo OHLCV and quotes — no account, no key, no card

This uses the `yfinance` package the app already has. It covers current
tickers, not the 2010-2025 history for delisted names.

1. Cache daily bars for a ticker:
   `.venv/bin/python tools/ohlcv.py --ticker XOM --fetch`
2. Add 60 days of hourly bars (and repeat with `--intraday 15m` for 15-minute bars):
   `.venv/bin/python tools/ohlcv.py --ticker XOM --fetch --intraday 60m`
3. Run zone research on saved bars:
   `.venv/bin/python tools/zone_analysis.py --ticker XOM`
4. Run a pair with liquidity:
   `.venv/bin/python tools/pair_analysis.py --a XOM --b CVX --fetch`

The cache files are ignored in git. Live tests on 2026-12-15 fetched XOM, CVX
and AAPL. XOM and CVX passed the ADV and spread screen. AAPL passed ADV but its
saved quote snapshot showed a wide 2.7% bid-ask spread, so it failed that
snapshot test. The quote is one moment, not a historical spread.

## What is still missing no matter which free key you add

- The long-history panel price files still hold only date and adjusted close.
  Free Yahoo bars cover current tickers and recent bars only; they cannot fill
  historical open/high/low/volume or delisted 2010-2025 prices.
- Historical bid-ask spreads and true bid/ask cumulative volume delta are not
  saved. The intraday CVD in `zone_analysis.py` is a bar-direction proxy.
- The whole 6,537-row scan still lacks Net Debt / EBITDA, dollar volume and a
  true 5-year EPS forecast. Wisesheets has no market cap, enterprise value or
  forward EPS growth metric in its catalog, and its free history is 2023-2025.
- The frozen 2010-2025 panel cannot take new score or weight tests. The QVMT
  composite rank and Top-20% list wait for point-in-time data or the owner's
  decision. See `reports/framework_check.md` for every partial item and why.
