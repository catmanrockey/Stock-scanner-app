# Existing data-source API keys: live check 2026-12-29

Owner: API audit worker. Scope: saved market/data keys only. Gemini and Tavily
are covered by another worker; their presence is noted for workflow planning.

Every key was read from an environment variable inside
`scratch/src_api_existing/probe_keys.py`. No key value, Authorization header,
or token fragment is printed, logged, written to this report, or stored in the
JSON result. Low-cost probes were used: one request per provider, plus one
second request for FMP news and one extra Business Quant ticker check.

Raw sanitized output: `scratch/src_api_existing/api_probe.json`.

## 1. Summary table

| Env key | Fresh result | Plan / limits seen | What it gives us that we do not already have | Recommendation | Passed to GitHub Actions? |
|---|---|---|---|---|---|
| `FMP_API_KEY` | HTTP 200. `stable/quote` works: AAPL $343.76, market cap $4.996T, NASDAQ. `stable/news/stock` returned HTTP 402 (paid feature). | Free plan. Repo audit: 250 calls/day, listed symbols only, OTC 402. | No new bulk history. Free already supports quote, analyst estimates, price-target consensus and ratings (used in the analyst panel). News needs a paid plan. | Keep as optional analyst snapshot and price cross-check. Add only if a paid plan is approved. | No |
| `EODHD_API_TOKEN` | HTTP 200. `/user` works: `subscriptionType=free`, `dailyRateLimit=20`, `apiRequests=0` on 2026-12-21, `paymentMethod=Not Available`. | Free: 20 calls/day, 1 year history. | Recent EOD prices only; not enough for 2010-2025. Fundamentals/news need paid plans. | Keep as probe/backup, not a bulk source. | No |
| `ALPHAVANTAGE_API_KEY` | HTTP 200. `GLOBAL_QUOTE` works: AAPL $343.76, latest day 2026-12-28. | Free: 25 calls/day, 5 calls/min (repo audit). | Current quote and earnings surprise test; free daily history is only 100 bars. No bulk fundamentals/news history. | Keep for small quote cross-check/earnings test, not bulk refresh. | Yes (scheduled scan) |
| `TIINGO_API_KEY` | HTTP 200. Daily prices returned 5 rows; last close $343.76 on 2026-12-28. | Existing price plan; repo notes free Starter is limited (500 symbols/month, 50/hour, 1,000/day, 1 GB). | Clean prices and delisted-name backfill already used. Repo guide says free Starter includes DOW 30 fundamentals (3 years), but broader fundamentals are paid; delisted free coverage is limited. | Keep as first fallback for missing/delisted prices. Run a separate DOW 30 fundamentals probe only if needed. | Yes (backfill-prices) |
| `TWELVEDATA_API_KEY` | HTTP 200. `quote` works: Apple, NASDAQ, close $343.76001 on 2026-12-28. | Basic: 8 credits/min, 800 credits/day (repo audit). | Quote/recent daily closes; already used as fourth price source. Delisted names return 404. Fundamentals/news need paid plan. | Keep as fourth price cross-check. | Yes (update-twelvedata) |
| `WISESHEETS_API_KEY` | HTTP 200. `/v1/me/` works: plan `free`, 5,000 requests/month, 200/min, 5 years history; 4,968 monthly requests remaining; enabled features include fundamentals, dividends, EOD/live prices, key metrics. | Free: 5,000/month, 200/min, 5 years history; as-reported window accepted 2023-2025 in the earlier probe. | As-reported XBRL facts with filing date, accession and superseded flag. Best free point-in-time source already tested, but too short for 2010-2025 and lacks market cap/EV/forward EPS growth. | Keep for recent point-in-time/restatement checks and optional latest-filing refresh; not a full panel replacement. | No |
| `BUSINESSQUANT_API_KEY` | HTTP 200. `/estimates` returns data for AAPL; metadata says free plan preview is limited to AAPL. A MSFT request returned the AAPL preview with `reason=plan_required`, `current_plan=Free`, required plans Pro/Max. | Free preview only (AAPL). | AAPL EPS estimate preview and reported/estimate rows; all other tickers need Pro/Max. Already wired into the analyst panel and skipped when empty. | Keep optional; do not rely on it for universe coverage. Paid plan only if multi-ticker estimates are needed. | No |
| `MASSIVE_API_KEY` | HTTP 200. `v3/reference/tickers/AAPL` works: Apple Inc., stocks, active, CIK 0000320193, US locale. | Basic plan; repo test says about 2 years history and 5 calls/min. | Ticker reference/identifier checks (CIK, FIGI, market, description); recent grouped daily bars. No long history; 403 for 2023/2024 timeframes in earlier test. | Use for identifier checks and recent OTC sweeps only. | No |
| `KAGGLE_USERNAME` + `KAGGLE_KEY` | Both present. Basic-auth `kernels/list` returned HTTP 200, 20 items. | Free Kaggle account. | Dataset downloads, including the old WIKI price archive already imported (603 files through 2018-03); no new data need now. | Keep as archive backup only. | No |

Cross-source price check on 2026-12-28: FMP, Alpha Vantage, Tiingo and Twelve
Data all returned **$343.76** for AAPL. EODHD was not called for a price on this
run to save its 20-call daily limit; its `/user` endpoint answered.

Out-of-scope keys present in this environment: `GEMINI_API_KEY` (AI text) and
`TAVILY_API_KEY` (web search). They are handled by the AI/worker task.

## 2. What is already used by the app and repo

- **FMP / Business Quant / Finnhub (missing key)**: `android_scanner_app.py`
  (`analyst_snapshot`, around line 7516) builds an analyst and insider panel for
  one stock. FMP supplies estimates, targets and ratings; Business Quant supplies
  an AAPL-only preview; Finnhub would supply recommendations, insider trades
  and earnings surprises if `FINNHUB_API_KEY` is added.
- **Alpha Vantage**: one-stock earnings-surprise test and a quote check.
- **Tiingo**: `tools/tiingo_worker.py` and `tools/prefetch_tiingo.py` for
  delisted/missing prices, with a monthly symbol cap.
- **Twelve Data**: `tools/fetch_twelvedata.py` fourth price source.
- **Wisesheets**: `tools/wisesheets_pit.py` for as-reported point-in-time
  facts/restatement tests; used by `data_check.py` as a math/self-check source.
- **EODHD**: `tools/eodhd_probe.py` only (free 20/day limit; no bulk).
- **Massive**: earlier probe only; not wired into the app.
- **Kaggle**: old WIKI archive already imported; not used at runtime.

## 3. Gaps: what these keys do NOT give us

1. **Point-in-time fundamentals for 2010-2025 at universe scale.** Wisesheets
   free is recent-years only; FMP/BQ free are single-stock/preview only; EODHD
   free is 1 year. Existing saved panels still rely on local company facts and
   the HF facts dataset.
2. **Historical analyst targets, revisions and dispersion.** FMP free gives
   current targets/estimates for one ticker at a time; Business Quant free is
   AAPL-only; EODHD/Twelve Data fundamentals need paid plans. No history for
   a backtest of the analyst-target ceiling.
3. **News and sentiment history.** FMP `stable/news/stock` was HTTP 402 on the
   free plan. Alpha Vantage and Tiingo free do not provide a usable historical
   news archive. Tavily is search-on-demand with a monthly budget.
4. **Institutional/13F history and 13F trade history.** None of these free
   market-data keys provide multi-quarter point-in-time 13F holdings; the repo
   currently fetches SEC filings directly with a 14-day refresh and a worker
   fetched six quarters for research.
5. **Full historical prices for delisted names.** Tiingo free misses most
   delisted names; Massive Basic has about 2 years; EODHD free has 1 year;
   Twelve Data returns 404 for delisted symbols. The 47-name historical gap
   remains.
6. **Options, ETF holdings, macro and alternative data.** Not supplied by these
   keys on the tested plans. FRED/FINRA/SEC are already free sources in the repo.
7. **Missing optional key:** `FINNHUB_API_KEY` is not present in this
   environment, even though the app already has a Finnhub code path.

## 4. GitHub Actions secret visibility

The repository uses one write group (`repo-write`) and every workflow reads only
the secrets explicitly passed in its `env:` block. Secret names currently passed
anywhere in `.github/workflows/*.yml`:

- `ALERT_CARRIER`, `ALERT_DAILY_SUMMARY`, `ALERT_MIN_SCORE`, `ALERT_PHONE`,
  `ALERT_RECIPIENT_EMAIL`
- `ALPHAVANTAGE_API_KEY`
- `GMAIL_APP_PASSWORD`, `SENDER_GMAIL`
- `MY_HOLDINGS_JSON`, `MY_WATCHLIST_JSON`
- `NTFY_TOPIC`
- `SEC_CONTACT_EMAIL`, `STOP_LOSS_PCT`
- `TAVILY_API_KEY`
- `TIINGO_API_KEY`, `TWELVEDATA_API_KEY`

Not passed anywhere today: `FMP_API_KEY`, `BUSINESSQUANT_API_KEY`,
`EODHD_API_TOKEN`, `MASSIVE_API_KEY`, `WISESHEETS_API_KEY`,
`KAGGLE_USERNAME`, `KAGGLE_KEY`, `GEMINI_API_KEY`, `FINNHUB_API_KEY`.
If the two-week refresh should use those keys inside GitHub Actions, each must
be saved as a repository secret with the exact name and added to the workflow
`env:` block. Never put a key in a workflow file or commit it.

## 5. Best integration candidates (in order)

1. **Wisesheets recent point-in-time refresh** — free 5,000 calls/month and
   as-reported facts; useful to refresh the latest 2-3 years and test
   restatements, not to rebuild the 2010-2025 panel. Cache responses.
2. **FMP/Business Quant analyst snapshot** — already useful for one-stock
   checks. Add FMP_API_KEY and BUSINESSQUANT_API_KEY to the refresh workflow
   only if the workflow has a call budget; keep values labelled and as-of.
3. **Tiingo/Twelve Data/Alpha Vantage price cross-checks** — use small
   one-ticker or missing-name probes, not bulk universe pulls, to stay inside
   free limits.
4. **Massive identifier checks** — optional CIK/FIGI/market metadata check for
   names with missing identifiers; no long-history backfill.
5. **Kaggle archive datasets** — only if a specific old-price dataset is needed
   and its licence is checked before public display.

## 6. Reuse commands

```bash
# Sanitized live probe of all market/data keys (1 request each; writes JSON only)
/tmp/venv/bin/python scratch/src_api_existing/probe_keys.py

# Existing repo helpers
/tmp/venv/bin/python tools/eodhd_probe.py --status
/tmp/venv/bin/python tools/wisesheets_pit.py --status
/tmp/venv/bin/python tools/wisesheets_pit.py --check
```

## 7. User actions

- Nothing is required to keep the app working; all keys above already exist in
  this workspace.
- To use these sources inside GitHub Actions on the two-week schedule, add the
  missing repository secrets in GitHub: **Settings → Secrets and variables →
  Actions**. Use the exact names in section 4. No secret values were changed or
  exposed by this audit.
- Paid plans are not needed for the current research-only use. If the user wants
  multi-ticker analyst history, news history, or full historical fundamentals,
  a paid FMP/EODHD/Tiingo/Wisesheets/Business Quant plan is needed; no purchase
  was made.
