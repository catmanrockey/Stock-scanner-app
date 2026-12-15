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

## 2. Wisesheets API — free plan, email sign-up, no card

The API docs list a free plan at $0 with 5,000 requests a month, 5 years of
history, 200 requests a minute and an individual licence. No card is listed.

1. Open <https://wisesheets.io/api/signup> on your phone or computer.
2. Sign up with your email and a password. Use the free plan; do not enter card
   details.
3. Confirm your email if a message arrives. Look in spam if it is missing.
4. Sign in and open your API key or profile page. Copy the key.
5. In Freebuff, open **Settings → Project settings → Secrets** and add:
   - Name: `WISESHEETS_API_KEY`
   - Value: the key you copied
6. Tell me the secret is saved. I test one request to `/v1/me/` and one to
   `/v1/statements/AAPL`, then stop. I never print the key.

- API docs: <https://wisesheets.io/api/docs>
- Base URL: `https://api.wisesheets.io/v1/`
- Plan limits are from the docs checked on 2026-12-15. The sign-up itself was
  not completed here, so I cannot promise what the form asks for. If it asks
  for a card, close it and tell me; do not enter card details.

## 3. EODHD Free — 20 calls a day, email sign-up, no card

EODHD's free plan lists 20 API calls a day and one year of history. This can
help test some of the 72 names with no saved quote, mostly OTC lines. One year
is too short for the 3-year audit.

1. Open <https://eodhd.com/register>.
2. Make a free account with your email and a password. Choose the free plan.
   No card is listed for the free plan.
3. Confirm your email.
4. Open your dashboard, then **Settings → API** (or the API token box on the
   main page). Copy the token.
5. In Freebuff, open **Settings → Project settings → Secrets** and add:
   - Name: `EODHD_API_TOKEN`
   - Value: the token you copied
6. Tell me the secret is saved. I spend one call on a known ticker to check it,
   then tell you how many of the 72 missing names it can serve.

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

## What I will do after you save a secret

1. Read it from Secrets, never from chat.
2. Send one test request for Wisesheets or EODHD.
3. If it works, write what it returns and what it does not cover.
4. Add a probe tool only if the source is useful; no score, rank or buy zone
   changes without owner approval and the freeze rule in `reports/decisions.md`.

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
  true 5-year EPS forecast. Single-stock values work with Yahoo LTG as a proxy.
- The frozen 2010-2025 panel cannot take new score or weight tests. The QVMT
  composite rank and Top-20% list wait for point-in-time data or the owner's
  decision. See `reports/framework_check.md` for every partial item and why.
