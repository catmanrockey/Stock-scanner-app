# API token audit — live check

Checked 2026-12-21 UTC with one to three small requests per provider. Every key was
read from an environment variable only. No key value was printed, logged or saved.
The checks used `AAPL` as the sample ticker. The app continues to use only saved
files and SEC data for its 16-test score; none of these feeds changes a score,
rank, bucket or buy zone.

## Status table

| Token (env name) | Live result | Plan / limit seen | Data it can supply | How the app uses it / could use it |
| --- | --- | --- | --- | --- |
| `GEMINI_API_KEY` | HTTP 200. Model `gemini-3.1-flash-lite` answered with finish reason `STOP`. Usage: 37 input + 105 output = 142 tokens. | Standard tier; no daily limit shown in the reply. Small, on-demand calls keep use low. | Plain-English text from supplied facts; no price data. | Already used for the optional facts-only **AI filing brief** in single-stock lookup (cached 24 h, labelled AI text, not a score). Could also write an optional plain-English audit summary from the computed fields. |
| `TAVILY_API_KEY` | HTTP 200. Basic search returned 3 results. | Basic search depth; credit use is tracked by `tools/tavily_budget.py`. | Web search results and snippets (news, filers, company pages). Not a structured market-data feed. | Already used for **missing-data research** on one-stock lookup. Keep it on demand and inside the monthly budget. |
| `FMP_API_KEY` | HTTP 200. `stable/quote` returned Apple fields: price 337.76, market cap, exchange, day range, 50/200-day averages, volume. | Free plan. Earlier probe: 250 calls/day, listed symbols only, OTC blocked (HTTP 402). | Current quote, analyst estimates, price-target consensus, ratings (panel endpoints already in app). No point-in-time history on free plan. | Already used in the **analyst snapshot panel** as context only. Could add a second quote cross-check when a saved price is missing, within the 250/day limit. |
| `ALPHAVANTAGE_API_KEY` | HTTP 200. `GLOBAL_QUOTE` returned price 337.76. | Free plan: 25 calls/day, 5 calls/minute. | Current quote, earnings surprise test; other functions are quota-limited. | Already used in **Market Tools: Earnings surprise test**. Keep for a small cross-check, not bulk downloads. |
| `EODHD_API_TOKEN` | HTTP 200 for `/user` and one EOD call. EOD returned 5 daily rows from 2026-12-12; last row 2026-12-18 close 337.76. | Free plan: `dailyRateLimit` 20; 1 year history. | End-of-day prices for recent dates; limited fundamentals on paid plans. | Probe only (`tools/eodhd_probe.py`). Free history is too short for the 3-year audit; do not use for bulk backfill. |
| `TIINGO_API_KEY` | HTTP 200. Daily prices returned 7 rows from 2026-12-10; last close 337.76 on 2026-12-18. | Existing key works for daily prices. Fundamentals are a separate paid add-on. | Cleaned daily and intraday price history, delisted names where covered. | Already used for **delisted price backfill**. Keep as the first fallback for missing/delisted prices. |
| `TWELVEDATA_API_KEY` | HTTP 200. `quote` returned close 337.76, currency, exchange, 52-week range. | Basic plan: 8 credits/minute, 800 credits/day. | Recent daily closes and quotes. Delisted names returned 404 in the earlier test. | Already used as the **fourth price source** (`update-twelvedata` job). Respect the 8/min spacing. |
| `MASSIVE_API_KEY` | HTTP 200. Ticker reference returned name "Apple Inc.", market "stocks", CIK, FIGI, market cap, description. | Basic plan. | Ticker reference metadata and grouped daily bars; little for the 72 missing OTC names. | Earlier probe only. Useful for identifier checks (CIK/FIGI), not for the 3-year price panel. |
| `BUSINESSQUANT_API_KEY` | HTTP 200 for AAPL. Reply note says the free plan limits analyst estimates to AAPL as a preview. | Free preview only; other tickers return `plan_required`. | EPS estimate preview for AAPL only. | Already wired into the analyst panel and skips itself when it returns nothing. Keep optional; do not rely on it. |
| `WISESHEETS_API_KEY` | HTTP 200 for `/v1/me/`. Account active; `plan.planCode` is `free`. User identity and key prefix were intentionally not copied into this report. | Free plan: 5,000 requests/month, 200/minute, 5 years history; as-reported window accepted 2023–2025 in the earlier probe. | As-reported XBRL facts with filing date, accession and superseded flag. | Used by `tools/wisesheets_pit.py` for point-in-time restatement tests. Too short a window for the 2010–2025 panel; freeze stays in force. |
| `KAGGLE_USERNAME` + `KAGGLE_KEY` | HTTP 200. Kernels list returned 20 items. | Free account. | Dataset downloads, including the old WIKI price archive. | The archive was already imported (603 price files). No new data need right now. |

Cross-source check: FMP, Alpha Vantage, EODHD, Tiingo and Twelve Data all returned
the same latest Apple close, **337.76 on 2026-12-18** (or the same quote value).
That agreement is a good sign for the price cross-check.

## Gemini answer (saved verbatim as requested)

Prompt: "Answer in simple English. First line: OK. Then list 5 concrete ways to
make a free Streamlit stock scanner easier to use and more accurate. Use 5 short
bullets." Model `gemini-3.1-flash-lite`.

> OK.
>
> * Add a "preset" button to automatically load popular filters like "high volume" or "new highs".
> * Include a clear "last updated" timestamp so users know if the data is current.
> * Use a simple slider for price and volume ranges instead of requiring manual text input.
> * Add a "download CSV" button so users can save their results for further analysis.
> * Include a "tool-tip" or small question mark icon next to technical terms to explain what they mean.

These are suggestions, not verified requirements. The app already has a visible
market-session clock, saved-data captions, CSV downloads on major tables and a
glossary. The gaps worth checking are a single "data last updated" line near the
top and whether every score term has a tooltip on the same screen.

## What to use now

1. **Keep Gemini on demand.** It works and costs few tokens per brief. Use it for
   the existing filing brief and, if useful, one plain-English audit explainer
   built only from the app's computed fields. Never let AI text change a score.
2. **Use Tavily sparingly.** It works, but it has a monthly credit budget. Keep it
   for single-stock missing-data research and show the budget line.
3. **Use FMP, Alpha Vantage and Twelve Data as context or cross-checks.** They all
   returned the same AAPL price. Stay inside the free limits (FMP 250/day, Alpha
   Vantage 25/day, Twelve Data 8/min).
4. **Keep Tiingo for price history.** It works for listed and delisted names and is
   the best free fallback already connected.
5. **Do not spend calls on EODHD, Massive or Business Quant for bulk work.**
   EODHD free has 20 calls/day and 1 year of history; Massive is reference-only;
   Business Quant free gives only an AAPL preview.
6. **Wisesheets and Kaggle remain research/archive tools.** Wisesheets helps with
   as-reported checks for 2023–2025; Kaggle supplied the old price archive. Neither
   closes the point-in-time gap for 2010–2025.
7. **For the hosted app,** set the keys the app should use in Streamlit Cloud
   Secrets with the same names. Project secrets reach command-line tools, not the
   hosted app automatically. Never put a key in a file, a commit or chat.
