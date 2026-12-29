# Source expansion and two-week refresh summary

Date: 2026-12-29. Research and automation only. The frozen score, weights,
ranks, buy-zone rule, alerts and `reports/decisions.md` were not changed.

## 1. What the workers did

Three waves of workers checked the existing keys, searched the web for new free
and paid sources, tested unconventional data, used Gemini to compare findings,
and built the refresh tools. Reports:

- `api_existing.md` — live test of the saved market-data keys.
- `new_sources.md` — 25 ranked new free and paid sources.
- `unconventional.md` — live tests of Tavily, Google News RSS, SEC full text,
  FINRA Reg SHO, ClinicalTrials.gov, openFDA and others.
- `ai_keys.md` — AI key check and Gemini comparison.
- `refresh_plan.md` — source-to-command refresh plan.
- `source_gaps.md` — inventory of saved data, freshness and gaps.
- `comparison_round2.md` — comparison matrix, conflicts, Gemini review and
  A/B/C/D action list.
- `news_archive_tool.md`, `wisesheets_tool.md`,
  `investor_13f_history_tool.md` — new fetch tools and tests.
- `final_summary.md` — this page.

## 2. Main findings

- **Existing keys that work:** FMP (free quote/estimates/targets/ratings; news
  HTTP 402), EODHD (free 20 calls/day), Alpha Vantage (free 25/day), Tiingo,
  Twelve Data, Wisesheets (free 5,000/month, 5 years, as-reported), Business
  Quant (current key is AAPL-only preview), Massive (reference/Basic), Kaggle,
  Tavily and Gemini. Only **GEMINI_API_KEY** is present as an AI key; no
  OpenAI, Anthropic, Groq or Mistral key name exists in this environment.
- **Best free additions:** SEC Form 13F Data Sets (all-manager history from
  2013; large quarterly ZIPs, not downloaded), SEC EDGAR full-text search since
  2001, Google News RSS, FINRA Reg SHO daily short volume, and healthcare-only
  ClinicalTrials.gov/openFDA. These build a forward archive; they do not supply
  2010-2025 point-in-time fundamentals or analyst targets.
- **Best paid value:** Sharadar SF1 (~$39/month full history, personal licence)
  for as-reported fundamentals and delisted names. Cheaper existing-key
  upgrades: Tiingo fundamentals add-on, FMP Ultimate (~$99/month annual), or
  Business Quant Max (~$69/month annual). No purchase was made.
- **Gaps still open:** universe-scale point-in-time fundamentals 2010-2025,
  historical analyst targets before late 2026, historical news/sentiment,
  complete delisted price coverage, and all-manager 13F history inside git.
  The app can combine many sources for current and forward dates, but it
  cannot rebuild 2010-2025 point-in-time analyst/news truth from free data.
- **Safe-buy rule:** still no proven replacement. The near-high veto is useful
  research guidance, not a proven rule. Keep the frozen rule until a candidate
  passes the evidence bar.

## 3. What was built

- **Two-week GitHub Actions workflow:** `.github/workflows/biweekly_refresh.yml`
  runs on the 1st and 15th at 10:00 UTC (about every 14-16 days), and can be
  started by hand. It has three jobs:
  1. Refresh all data sources, commit data, cache and reports.
  2. Rebuild panels, reports, records and run `data_check.py` with strict
     failure on a FAIL row.
  3. Start the existing whole-market deep scan and Tiingo backfill as separate
     workflows so they keep their own long timeouts and write lock.
- **Safe orchestrator:** `tools/biweekly_refresh.py` uses existing refresh
  scripts, per-step timeouts, missing-key SKIP behavior and a status file
  `data/source_refresh_status.json` that records only key names and true/false
  presence, never values. Extra steps live in
  `data/biweekly_refresh_steps.json`.
- **New sources wired into the biweekly data phase:**
  - `tools/wisesheets_refresh.py` — recent as-reported facts, capped at 500
    S&P 500 names per run (about 1,000 of 5,000 monthly calls), optional key.
  - `tools/fetch_13f_history.py` — compact 30-manager 13F holdings and trade
    outcomes history; saved `data/investor_13f_history.csv.gz` (184,690 rows,
    10 periods) and `data/investor_trade_outcomes.csv.gz` (115,395 trades at or
    above $1M).
  - `tools/fetch_news_archive.py` — Google News RSS archive, optional SEC
    full-text risk search and a small Tavily budget; saved
    `data/news_archive.csv.gz` (3,880 rows, 60 tickers) for forward testing.
- **Existing sources covered by the biweekly sweep:** S&P membership, SEC Form
  4 insider trades, FINRA short interest, Ken French factors, SEC company facts
  cache, 30-manager 13F latest overlap, Yahoo prices, Twelve Data prices,
  Nasdaq cross-check, wide prices, wide screen, small holdings/watchlist
  prices, public S&P 500 price archive, cache prune/stamp, fundamental panels,
  research reports, scan archive, investor forward record, snapshot ledger,
  paper ledger, figures, source coverage and data check.
- **Current data written:** `data/news_archive.csv.gz`,
  `data/wisesheets_recent_facts.csv.gz` (initial 25 names; the first biweekly
  run fills up to 500), `data/investor_13f_history.csv.gz`,
  `data/investor_trade_outcomes.csv.gz`, and
  `data/biweekly_refresh_steps.json`.

## 4. What the user must do

1. **Add repository secrets in GitHub** at Settings -> Secrets and variables ->
   Actions. Freebuff secrets do not copy to GitHub automatically. Add the
   names used by the biweekly job:
   `SEC_CONTACT_EMAIL`, `MY_HOLDINGS_JSON`, `MY_WATCHLIST_JSON`,
   `TIINGO_API_KEY`, `TWELVEDATA_API_KEY`, `ALPHAVANTAGE_API_KEY`,
   `TAVILY_API_KEY`, `GEMINI_API_KEY`, `FMP_API_KEY`, `EODHD_API_TOKEN`,
   `WISESHEETS_API_KEY`, `BUSINESSQUANT_API_KEY`, `MASSIVE_API_KEY`,
   `KAGGLE_KEY`, `KAGGLE_USERNAME`, optional `FINNHUB_API_KEY`.
   Missing keys are skipped safely; core free sources still run.
2. **Keep Streamlit Cloud auto-redeploy on** for the repository, or restart
   the app after a biweekly commit, so the live app reads the new saved files.
3. **Approve any paid plan before purchase.** Best first paid buy is Sharadar
   SF1 (~$39/month). Nothing was bought.
4. If you have other AI keys, save them in Freebuff project secrets. Only
   `GEMINI_API_KEY` is present today.

## 5. Checks

- YAML parse of `.github/workflows/biweekly_refresh.yml`: OK.
- `tools/biweekly_refresh.py --check`: passed.
- `--dry-run --phase data`: 18 data steps listed, including the 3 new source
  steps; optional missing keys SKIP.
- `tools/fetch_news_archive.py --check`: passed; live refresh returned 3,880
  rows for 60 tickers with 1 SEC error skipped.
- `tools/wisesheets_refresh.py --check`: passed; live 25-name file created.
- `tools/fetch_13f_history.py --check`: passed; 30 managers, 10 periods,
  184,690 history rows.
- `tools/smart_money.py --check`: passed.
- Did not run the full biweekly workflow or the full 500-name Wisesheets run
  here. Both are ready for the first scheduled or manual GitHub Actions run.
