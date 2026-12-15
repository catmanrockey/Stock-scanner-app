# How to get the old price file, step by step

For no-card setup of the new free sources (Figurewell, Wisesheets, EODHD Free,
Tiingo DOW 30) see `reports/free_data_guide.md`.

Checked 2026-12-15. This is a personal research tool, so a free account is
enough. No card is needed for anything on this page. Do the steps on your phone.

You have two routes. Try route A first. If the email never arrives, use route B.

## Route A: the Nasdaq Data Link key

1. Open <https://data.nasdaq.com/sign-up>.
2. Fill the form: name, email, password. Choose **Individual** or **Personal** as
   the purpose. No company details, no card.
3. Open your email and confirm the address. If no mail comes, look in the spam
   folder. If it is still missing after 10 minutes, go to route B.
4. Open <https://data.nasdaq.com/account/api>. The page shows your **API key**, a
   long string of letters and numbers.
5. Copy the key. Do **not** paste it in this chat, in a file, or in a command.
6. In Freebuff, open **Settings → Project settings → Secrets**. Add a secret:
   - Name: `NASDAQ_DATA_LINK_KEY`
   - Value: the key you copied.
7. Tell me that the secret is saved. I test it with one request, then run the
   import.

The secret reaches my commands from the next message onward. I never write the
value to a file.

### What happens if the key does not open the table

The WIKI price table stopped updating in March 2018, and Nasdaq has removed some
free data since. One test request shows which case we are in:

- **It returns rows:** I download the whole table (about 650 MB), save one price
  file a ticker, fill the old names, and rebuild. Nothing else is needed.
- **It answers 403 or "not entitled":** the key works but the table is closed to
  the free plan. Then use route B with the same account work already done.

## Route B: the Kaggle copy, with a token

The same WIKI table is on Kaggle, 1.8 GB, one CSV, free. Kaggle holds the file,
so a Kaggle token is all I need. I download it in my workspace, not on your phone.

1. Open <https://www.kaggle.com/account/login> and make a free account. Sign in
   with Google or with an email and a password.
2. Open <https://www.kaggle.com/settings>. Find the **API** section.
3. Press **Create New Token**. The site downloads a file called `kaggle.json` to
   your phone.
4. Open that file in any text viewer. It holds two values:
   - `username`
   - `key`
5. In Freebuff, open **Settings → Project settings → Secrets**. Add two secrets:
   - Name: `KAGGLE_USERNAME`, value: the `username` value.
   - Name: `KAGGLE_KEY`, value: the `key` value.
6. Tell me that both secrets are saved. I download the file and run the import.

Some Kaggle datasets ask for phone verification before a download. If my first
request is refused, the message will say so, and the fix is one step on your
Kaggle account page.

## What the import will do, once a key is saved

1. Read the whole table in one pass.
2. Keep the split-adjusted close a day for every ticker the screen or the
   research panel needs and has no price for.
3. Write those closes to `data/wide_prices.parquet` with source `nasdaq_wiki` or
   `kaggle_wiki`, then rebuild `data/wide_prices_summary.csv`.
4. Rebuild the screen and the panel, and run the checks. The new counts go in
   `reports/wide_screen.md` and `reports/missing_prices.md`.

A price file that already exists is never overwritten, and a close that is newer
than the saved one wins.

## What is already saved

Checked live on 2026-12-15. All keys below are saved as project secrets; the
value is never written to a file or shown.

| Secret | State | Used for |
|---|---|---|
| `TIINGO_API_KEY` | saved, works | Delisted prices; 396 of 873 names still to fetch |
| `WISESHEETS_API_KEY` | **saved, works 2026-12-15** | Free plan 5,000 calls/month, 200/min, 5 years history. Raw as-reported facts include filingDate, accession and isSuperseded. Probe: `tools/wisesheets_pit.py`; report `reports/wisesheets_probe.md` |
| `EODHD_API_TOKEN` | **saved, works 2026-12-15** | Free plan 20 calls/day, 1 year history. 14 missing names tested: 2 gave 1-2 rows. Probe: `tools/eodhd_probe.py`; report `reports/eodhd_probe.md` |
| `TWELVEDATA_API_KEY` | saved, works | Fourth price source |
| `MASSIVE_API_KEY` | saved, works | OTC grouped daily; adds little for the missing names |
| `KAGGLE_USERNAME`, `KAGGLE_KEY` | saved, works | The old price archive; the import wrote 603 price files |
| `FMP_API_KEY` | **saved, works 2026-12-15** | App analyst panel: quotes, estimates, targets, ratings for listed stocks. Free plan blocks OTC/special symbols (HTTP 402) and the old `/api/v3` endpoints |
| `ALPHAVANTAGE_API_KEY` | **saved, works 2026-12-15** | App Market Tools: Earnings surprise test. `GLOBAL_QUOTE` gives a price for listed and some OTC names. Limit is 25 calls a day and 5 a minute |
| `BUSINESSQUANT_API_KEY` | **saved, works 2026-12-15** | App analyst panel. Free plan returns only an AAPL preview; other tickers answer `plan_required` |
| `TAVILY_API_KEY` | saved, new key works 2026-12-15 | App single-stock missing-data research. Tavily reports 1 of 1,000 credits used; the local count is reset to 1 |
| `GEMINI_API_KEY` | saved, works 2026-12-15 | Used by the app's optional **AI filing brief** in single-stock lookup: facts-only summary of the latest SEC filing, cached 24 hours, labelled AI text, not a score. Model `gemini-3.1-flash-lite`; `gemini-flash-lite-latest` is the fallback. The older 2.5 flash name answers 404 |
| `NASDAQ_DATA_LINK_KEY` | not saved | The 1962-2018 price archive. Not needed: the Kaggle copy already wrote 603 price files |

No other key is needed to finish the free work. The SEC needs no account; it
only asks for a name and an email in the request header, which the tools send.

For the hosted Streamlit app, save the keys it should use in **Streamlit Cloud
Secrets** with the same names: `FMP_API_KEY`, `ALPHAVANTAGE_API_KEY`,
`BUSINESSQUANT_API_KEY`, `TAVILY_API_KEY`, `TIINGO_API_KEY` and
`GEMINI_API_KEY`. Project secrets reach my commands here, but they do not reach
the Streamlit Cloud app by themselves. FRED, SEC, FINRA and the saved insider
file need no key.

### What the new keys can and cannot do for the 72 missing names

- **FMP free plan:** listed symbols work (AAPL, MSFT), but OTC/special symbols
  such as ROSS answer HTTP 402. It does not close the 72-name gap.
- **Alpha Vantage free plan:** a quote works for ROSS (a missing name), but the
  free daily history is short (100 bars) and the limit is 25 calls a day. It
  cannot supply the 3-year history the audit needs.
- **Business Quant free plan:** AAPL only.
- **Gemini:** works for the AI filing brief (live-tested on the Apple 8-K and
  exhibit 99.1 on 2026-12-15). No score uses it, and the brief is off unless
  the user presses the button.

## What a key cannot buy

- **Delisting returns.** No retail vendor sells them.
- **Borrow and short availability.** Same.
- **Pre-2009 XBRL.** The SEC data sets start at 2009 Q2.
