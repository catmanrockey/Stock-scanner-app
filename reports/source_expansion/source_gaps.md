# Source inventory and gaps

Read-only audit, 2026-12-29. Checked saved files, workflow schedules, and code
references in this workspace. No production file, report, workflow, or frozen
rule was changed.

Inventory data: `scratch/src_gap/inventory.csv` and
`scratch/src_gap/inventory.json` (from `scratch/src_gap/build_inventory.py`).

## 1. Bottom line

- The repo has a strong core of saved data: **1,472 Yahoo price files, 475 Tiingo
  files, 491 Nasdaq files, 504 Twelve Data files, 603 old WIKI files, 2,010 SEC
  company-fact files, 1,849,900 FINRA short rows, 320,250 insider rows, 6,824
  S&P 500 panel rows, 2,700 mid-cap panel rows, 33,873 13F overlap rows, and a
  6,540-name whole-market scan**. Most of it refreshes through GitHub Actions.
- The main problems are **visibility and gaps**, not missing core files:
  1. `reports/sources.md` lists only **10 sources**. It omits 13F, whole-market,
     wide screen/prices, membership, snapshots, investor summaries, news,
     Tavily, Gemini, FRED/macro, segments, and alerts/paper records.
  2. `reports/sources.md` prints **file mtime as "Newest"**, not the newest data
     date. The real newest price dates are 2026-12-23 (Yahoo), 2026-12-11
     (Tiingo), 2026-12-15 (Nasdaq), and 2026-12-24 (Twelve Data), while the
     report shows 2026-12-28, 2026-12-14, 2026-12-16, and 2026-12-28.
  3. The **13F Overlap** column in `whole_market_scan.csv.gz` is empty for every
     row: 3,266 rows say `Not checked (SEC 13F list unavailable)` and 3,274 are
     blank. The saved 13F overlap file now has 33,873 rows, so a rebuild can fill
     this.
  4. Several files have **no refresh path**: `panel_sp600.csv`, `panel_frames.csv`,
     `wide_facts_extra.csv`, the three new `investor_*.csv` summaries, the 33
     CIK submission files, and all on-demand probe caches (news, Tavily, Gemini,
     segments, OHLCV, intraday, quote, Wisesheets, Figurewell, EODHD).
  5. The SEC company-fact cache is **not refreshed by any workflow**:
     `refresh_sources.py cache` / `warm_cache.py` is never called in
     `.github/workflows`, and `cache/facts_*.json` is ignored by git (2,010
     files, about 5.37 GB).
- A biweekly job should run one ordered refresh: membership -> prices -> SEC
  facts/panels -> wide screen -> 13F -> whole-market -> scheduled scan ->
  investor summaries -> reports -> checks. Details are in section 5.

## 2. Verified source inventory

File mtimes are workspace mtimes; on a fresh Git checkout they become the
checkout date, so only "newest in file" is reliable for freshness.

| Source | Path | Rows or files | Newest in file | Workspace mtime | Refresh path | Used by app / gap |
|---|---|---:|---|---|---|---|
| Yahoo daily prices | `cache/daily_*.csv` | 1,472 files | 2026-12-23 | 2026-12-28 | `update-prices.yml` (Wed) via `refresh_sources.py prices` | Primary price history; also `stock_changes.load_price_history` |
| Tiingo prices | `cache/tiingo2_*.csv` | 475 files | 2026-12-11 | 2026-12-14 | `backfill-prices.yml` days 1-10 (480 symbols/month cap) | Secondary price history; no daily refresh |
| Nasdaq prices | `cache/nasdaq_*.csv` | 491 files | 2026-12-15 | 2026-12-16 | `update-nasdaq.yml` first Wednesday monthly | Cross-check only; not primary history |
| Twelve Data prices | `cache/td_*.csv` | 504 files | 2026-12-24 | 2026-12-28 | `update-twelvedata.yml` Mon/Wed/Fri (150 names/run) | Cross-check only |
| WIKI old prices | `cache/wiki_*.csv` | 603 files | 2018-03-27 | 2026-12-15 | One-time import; no workflow | Archive/backfill reference; not live scan history |
| SEC company facts | `cache/facts_*.json` | 2,010 numbered files | no date field; newest mtime 2026-12-28 | 2026-12-28 | `refresh_sources.py cache` exists, **not called by any workflow** | Ignored by git; live lookups warm some; fresh runner starts empty |
| SEC submissions | `cache/CIK*-submissions-*.json` | 33 files | old | 2026-12-14 | None found | Static sample/cache; no refresh |
| Segment cache | `cache/segments_*.json` | 7 files | saved dates 2026-12-15 to 2026-12-21 | 2026-12-21 | On-demand single-stock lookup | Ignored, tiny coverage |
| News RSS cache | `cache/news_*.json` | 9 files | read_at 2026-12-28T17:52Z | 2026-12-28 | On-demand lookup; `tools/news_links.py`; no cron | Ignored; 9 tickers only |
| Tavily cache | `cache/tavily_*.json` | 9 files | on-demand | 2026-12-28 | App single-stock lookup; budget guard 950 credits/month | Ignored; not a bulk source |
| OHLCV cache | `cache/ohlcv_*.csv` | 22 files | on-demand | 2026-12-28 | App/paper lookup via `tools/ohlcv.py` | Ignored; 22 tickers only |
| Intraday cache | `cache/intraday_*.csv` | 6 files | on-demand | 2026-12-15 | On-demand | Ignored |
| Quote cache | `cache/quote_*.json` | 3 files | on-demand | 2026-12-15 | On-demand | Ignored |
| Gemini brief cache | `cache/gemini_brief/*` | 5 files | on-demand | 2026-12-21 | App button; `tools/gemini_brief.py`; no cron | Ignored; on-demand only |
| Wisesheets probe cache | `cache/wisesheets/*` | 13 files | 2026-12-15 | 2026-12-15 | Probe only; no workflow/app use | Key exists; cache ignored; not production |
| Figurewell probe cache | `cache/figurewell/*` | 10 files | 2026-12-15 | 2026-12-15 | Probe only; no workflow/app use | No key; not production |
| EODHD probe cache | `cache/eodhd/*` | 4 files | 2026-12-15 | 2026-12-15 | Probe only; 18-call/day guard; no workflow | Key exists; not production |
| FINRA short interest | `data/short_interest.csv.gz` | 1,849,900 rows | settlement 2026-11-30 | 2026-12-15 | `update-data.yml` daily via `refresh_sources.py filings` | Used by scan and app |
| Insider Form 4 monthly | `data/insider_monthly.csv.gz` | 320,250 rows | month 2026-09 | 2026-12-14 | `update-data.yml` daily via `refresh_sources.py filings` | Used by scan and app; normal SEC lag |
| Fama-French factors | `data/factors.csv` | 1,198 rows | 2026-10 | 2026-12-14 | `update-data.yml` daily via `refresh_sources.py filings` | Used for benchmarks; normal lag |
| S&P 500 panel | `data/panel.csv` | 6,824 rows, 664 tickers, 2010-2025 | 2025-07-01 | 2026-12-16 | `refresh_research.yml` weekly | Backtest/record; point-in-time limits known |
| S&P 400 panel | `data/panel_mid.csv` | 2,700 rows, 472 tickers, 2012-2025 | 2025-07-01 | 2026-12-15 | `refresh_research.yml` weekly | Backtest |
| S&P 600 panel | `data/panel_sp600.csv` | 3,265 rows, 414 tickers, 2011-2025 | 2025-07-01 | 2026-12-14 | **No workflow rebuild found** | Read by `tools/safe_buy_eval.py` and `cross_universe.py`; stale |
| Legacy partial panel | `data/panel_frames.csv` | 4,700 rows, 518 tickers, 2010-2025 | 2025-07-01 | 2026-12-14 | None | No code references found; legacy/archive |
| 13F manager summary | `data/smart_money.json` | 30 managers | generated 2026-12-28T17:48Z | 2026-12-28 | `update-data.yml` daily `smart_money.py --auto` (14-day age rule) | App Big investor cards; 29 at 2026-09-30, Scion stale 2025-09-30 |
| 13F overlap | `data/smart_money_overlap.csv.gz` | 33,873 rows, 4,734 tickers | Q3 2026 (33,866 rows) + 7 stale Q3 2025 | 2026-12-28 | Built by `smart_money.py --fetch/--overlap` | App overlap tables; only one current quarter, no history |
| Smart-money raw cache | `cache/smart_money/*` | 62 files: 30 filings, 30 portfolios, 1 CUSIP map, 1 ticker map | 2026-12-28 | 2026-12-28 | Same as above | Ignored by git; worker's 170 historical filings live only in `scratch/` |
| Whole-market scan | `data/whole_market_scan.csv.gz` | 6,540 rows, 131 cols | built 2026-12-26T08:08:44Z | 2026-12-28 | `whole_market_scan.yml` first Saturday monthly (12 slices) | App Whole Market section; see coverage gaps below |
| Whole-market parts/status | `data/whole_market/parts/*`, `status.json` | 12 parts + 12 meta + status | saved 2026-12-26 | 2026-12-28 | Same workflow | Source of merged scan; report matches built timestamp |
| Wide screen | `data/wide_screen.csv` | 6,611 rows (6,610 unique tickers), 19 cols | as_of max 2026-12-24 | 2026-12-28 | `refresh-wide-prices.yml` first Friday monthly | Universe for whole-market scan; 595 rows lack as_of/price |
| Wide price summary | `data/wide_prices_summary.csv` | 6,023 rows, 8 cols | as_of max 2026-12-28 | 2026-12-28 | `refresh-wide-prices.yml`; also weekly scan commit | 534 whole-market tickers are not in this file |
| Wide prices parquet | `data/wide_prices.parquet` | 6.1 MB local | n/a | 2026-12-15 | `.gitignore` line 77; **ignored/not tracked** | `wide_screen.py` can fall back to cache price files; fresh clone has no parquet |
| Wide facts extra | `data/wide_facts_extra.csv` | 10,243 rows, 7 cols | no date | 2026-12-15 | **No workflow refresh found** (`facts_fallback.py` exists) | Blank-fill input to `wide_screen.py`; may be stale |
| Snapshot ledger | `data/snapshot_ledger.csv.gz` | 1,035 rows | known_at 2026-12-28T23:19Z | 2026-12-28 | `scheduled_scan.yml` weekly (`snapshot_ledger.py --from-latest`) | Point-in-time ledger; only 3 scan dates |
| Investor forward | `data/investor_forward.csv` | 230 rows, 6 cols | Date 2026-12-28 | 2026-12-28 | `scheduled_scan.yml` weekly | Only 2 dates (2026-12-15, 2026-12-28) so far |
| Investor outcomes | `data/investor_action_outcomes.csv` | 8 rows | 3m/6m horizons | 2026-12-29 | **No refresh path** | New research panel; static worker output |
| Investor scorecard | `data/investor_manager_scorecard.csv` | 30 managers | 6m window | 2026-12-29 | **No refresh path** | New research panel; static worker output |
| Investor examples | `data/investor_trade_examples.csv` | 48 rows | period 2025-09-30 to 2026-03-31 | 2026-12-29 | **No refresh path** | New research panel; static worker output |
| S&P 500 membership | `sp500_membership.csv` | 863 rows | updated file | 2026-12-28 | `update-membership.yml` weekly | XOM CIK fixed to 34088 |
| S&P 400 membership | `data/sp400_membership.csv` | 988 rows | no date | 2026-12-15 | **No scheduled builder found** | Static |
| S&P 600 membership | `data/sp600_membership.csv` | 603 rows | no date | 2026-12-14 | **No scheduled builder found** | Static; `sp600_membership_pit.csv` also static |
| Scans/paper/alerts | `cache/scans/*`, `cache/paper/*`, `reports/alerts.*` | 3 saved scans; 10 paper orders; 5 fills | 2026-12-28 | 2026-12-28 | `scheduled_scan.yml` weekly | Active; 6 degraded scans in `cache/scans_degraded/` are local-only |
| Macro/FRED | live URLs in app/`market_signals.py` | not saved in data | live | n/a | Live fetch when page runs | No saved freshness check in `source_coverage` |

## 3. Empty, stale, duplicate, or underused data

### 3.1 Whole-market scan gaps

- **13F Overlap is 0% populated.** Value counts: `NaN` 3,274; `Not checked (SEC
  13F list unavailable)` 3,266. Those 3,266 are exactly the eligible corporate
  rows in the report. The saved overlap file has 33,873 rows / 4,734 tickers, so
  this looks like a stale build-time lookup, not missing data.
- Field fills in `whole_market_scan.csv.gz` (6,540 rows):
  - `Analyst Target`: 2,524 (38.6%)
  - `Fair Value`: 3,180 (48.6%)
  - `Safe Buy / Stop`: 356 (5.4%); only 18 rows are in buy zone
  - `P/E`: 3,702 (56.6%)
  - `Next Earnings`: 3,747 (57.3%)
  - `52W High`: 6,540 (100%); `200-DMA`: 5,992 (91.6%); `ROIC Spread %`: 6,056
    (92.6%); `Days to Cover`: 5,213 (79.7%)
- Whole-market coverage is 6,540 of 6,611 wide names; 71 missing. `wide_screen`
  has 6,611 rows but only 6,610 unique tickers (one duplicate). 595 wide rows
  have no `as_of`/price. `wide_prices_summary` has 6,023 tickers; 534 whole-market
  tickers are not in it.
- XOM is still wrong in the wide/whole-market files: membership files hold CIK
  34088, but `wide_screen.csv` and `whole_market_scan.csv.gz` hold CIK 2115436
  (`ExxonMobil Holdings Corp`). XOM's row is rank 6,534, `Low Data (8/16 tests)`,
  with no Fair Value/Safe Buy and a 10-Q for the wrong CIK. `reports/status_2026-12-28.md`
  already notes this; the next wide/whole rebuild should fix it.
- `reports/whole_market.md` says built 2026-12-26 and matches `status.json`;
  file mtimes are 2026-12-28 (checkout/merge touch), so mtime is misleading.

### 3.2 Sources with no scheduled refresh

- `cache/facts_*.json` (2,010 numbered, 5.37 GB) is ignored by git and only
  refreshed by the app's live warm path; `refresh_sources.py cache` /
  `warm_cache.py --fill --limit 120` exists but **no workflow calls it**.
  `update-data.yml` calls only `filings`, `prune`, `smart_money.py --auto`, and
  `stamp`.
- `panel_sp600.csv` has no rebuild job; `panel_frames.csv` has no code refs at
  all. `refresh_research.yml` rebuilds `panel.csv` and `panel_mid.csv` only.
- `wide_facts_extra.csv` is read by `wide_screen.py` but no workflow rebuilds it.
- Membership: only S&P 500 updates weekly. S&P 400 and S&P 600 files are static
  from 2026-12-14/15; no scheduled builder.
- New `investor_*.csv` summaries are static worker outputs; no workflow and no
  data-check entry. 13F history in the repo is only the latest overlap quarter
  (plus 7 stale Scion rows); the worker's six-quarter 170-filing audit lives in
  ignored `scratch/worker_investor_trades/`.
- On-demand caches are not refreshed in bulk and are not in git: news (9
  tickers), Tavily (9), Gemini brief (5), segments (7), OHLCV (22), intraday
  (6), quotes (3), Wisesheets (13), Figurewell (10), EODHD (4). These are
  lookup/probe caches, not universe data.
- `data/wide_prices.parquet` is ignored/not tracked; `wide_prices_summary.csv`
  is tracked and monthly refreshed.
- `data/snapshot_ledger.csv.gz` is only 3 scan dates; `investor_forward.csv`
  only 2 dates. Both are early but active.

### 3.3 Duplicate price coverage (diagnostic vs primary)

- Files: `daily` 1,472; `tiingo2` 475; `nasdaq` 491; `td` 504; `wiki` 603.
- Union = 2,370 tickers; 537 tickers exist in more than one source.
- Overlaps: daily∩tiingo2 181; daily∩nasdaq 483; daily∩td 495; nasdaq∩td 491;
  nasdaq∩tiingo2 152; td∩tiingo2 155. WIKI has no ticker overlap with the
  others in this checkout.
- `stock_changes.load_price_history` reads **daily then tiingo2 only**. Nasdaq
  and Twelve Data are cross-checks; WIKI is archival through 2018-03. Keep them
  for checks, but do not count them as independent primary histories.

### 3.4 Stale or contradictory reports

- `reports/sources.md` is generated by `tools/source_coverage.py`; it lists only
  10 sources and uses **mtime** as "Newest" (`_newest`). It has no mention of
  13F, whole-market, wide screen/summary, membership, snapshots, investor
  summaries, news, Tavily, Gemini, FRED/macro, segments, or alerts/paper.
- `reports/source_coverage.md`, `reports/news_links.md`, and
  `reports/data_inventory.md` are referenced in earlier notes but do not exist in
  this checkout.
- `reports/compete_sources.md` (2026-12-15) says 6,537/6,609 names, 5,438
  corporations, 986 secondary lines, and 7 superinvestors. Current data is
  6,540/6,611, 5,440 corporations, 987 preferred/secondary, and 30 managers.
- `reports/framework_check.md` (2026-12-16/19) says whole-market scan has 6,536
  rows; current file has 6,540.
- `reports/data_sources_hunt.md` says EODHD free was "not tested (no key)", while
  `reports/free_data_guide.md` says the token is saved and tested 2026-12-15.
  The key exists in this environment; the two reports disagree.
- `reports/update_plan.md` / `jobs_off.md` (2026-12-16) predate the 30-manager
  13F list, the new investor summary CSVs, `tools/safe_buy_eval.py`, and the
  current whole-market file; their "no jobs off" timetable is otherwise still
  accurate.
- `reports/status_2026-12-28.md` says the full weekly scan has not yet run on
  GitHub after the CIK fallback fix. That check is still open; a local manual
  scan exists at `cache/scans/2026-12-28_231934_slot1.csv.gz`.

## 4. What to drop, keep, or fix

### Keep as core, with a refresh

1. Price history: `daily_*`, `tiingo2_*`, `nasdaq_*`, `td_*` (cross-checks),
   `wide_prices_summary.csv`, `wide_screen.csv`; keep WIKI as archive only.
2. Fundamentals and panels: SEC `facts_*.json` cache (do not commit the 5 GB
   cache; warm it in the job), `panel.csv`, `panel_mid.csv`.
3. Filings/market: short interest, insider monthly, Fama-French factors.
4. 13F: `smart_money.json`, `smart_money_overlap.csv.gz`; add persisted
   quarterly history before trying to prove any investor signal.
5. Whole-market: parts + status + merged scan; rebuild after wide screen and 13F
   overlap, and fill the `13F Overlap` column.
6. Scan outputs: scans, scan log, alerts, paper ledger, snapshot ledger,
   investor forward, figures/record.
7. Membership: S&P 500, 400, 600 files and CIK maps; fix XOM from saved
   membership CIK.

### Retire or keep reference-only

- `data/panel_frames.csv`: no code references; legacy partial panel. Do not
  rebuild; keep as archive or delete later.
- `cache/wiki_*`: old prices only through 2018-03; keep for backfill/reference,
  not in the live refresh.
- `cache/eodhd/*`, `cache/wisesheets/*`, `cache/figurewell/*`: probe caches;
  keep on demand only unless a source is promoted with tests.
- `cache/CIK*-submissions-*.json` (33), `sectors.csv`, `ticker_changes.csv`,
  `split_overrides.csv`, `multiclass_shares.csv`, `cik_history.csv`: reference
  data; refresh only when membership or tickers change.
- `data/wide_prices.parquet`: local/ignored; not a source of truth. Either
  remove the dependency or track a reproducible rebuild.

### Fix first

1. **`source_coverage.py`**: add all real sources, use newest **data date**
   (not mtime), warn on stale/missing, and include whole-market fields, 13F
   overlap, XOM CIK mismatch, investor summaries, news/Tavily/Gemini, FRED.
2. **13F Overlap in whole-market**: compute it from the saved overlap file after
   `smart_money` refresh, or rebuild the scan after overlap; verify >0 tickers
   have a label.
3. **XOM / wide_screen CIK**: rebuild wide screen using the saved membership CIK
   preference; confirm XOM has annual facts and no longer shows Low Data.
4. **Refresh the missing files**: add SEC cache warming, `wide_facts_extra`,
   S&P 400/600 membership, and `panel_sp600` (or remove `panel_sp600` from
   evaluation if not maintained).
5. **Investor summaries**: replace static worker CSVs with a script that rebuilds
   from saved 13F data, or label them clearly as a one-time date-stamped study.
6. **Data freshness in reports**: stop using file mtime in reports; store the
   data date in each file or metadata.

## 5. Recommended single source-of-truth refresh order

Run in this order so later files read the new inputs. One writer at a time;
existing workflows use the shared `repo-write` concurrency group.

1. **Reference lists**
   - `python tools/refresh_sources.py membership` (S&P 500)
   - Rebuild S&P 400/600 membership files if their scripts are approved.
   - Fix/verify XOM and CIK map; update `sectors.csv` if needed.
2. **Prices**
   - `python tools/refresh_sources.py prices` (Yahoo)
   - `python tools/tiingo_worker.py --once` (stays inside the monthly 480-symbol
     cap)
   - `python tools/fetch_nasdaq.py refresh` (monthly) and
     `python tools/fetch_twelvedata.py refresh 150` (rotation)
   - `python tools/prices_online.py --build` then
     `python tools/wide_screen.py --build` (verified this writes wide summary;
     refresh `wide_facts_extra.csv` first if kept)
3. **SEC facts and panels**
   - Warm cache: `python tools/warm_cache.py --fill --limit 120` or
     `python tools/refresh_sources.py cache` (note the 1,500 s timeout; fresh
     runner starts with no cache)
   - `python tools/build_panel.py --facts hf`, `python tools/build_panel.py
     --reasons`, `python tools/build_panel_mid.py`
   - Rebuild `panel_sp600.csv` with its builder if kept
4. **Filings and market data**
   - `python tools/refresh_sources.py filings` (insider, short interest, factors)
   - `python tools/refresh_sources.py prune`
   - `python tools/smart_money.py --fetch` (or `--auto` on the 14-day rule);
     rebuild overlap; update investor summaries if a refresh script exists
   - `python tools/refresh_sources.py stamp`
5. **Whole-market scan**
   - `python android_scanner_app.py --whole-market` for slices 1-12
   - `python tools/whole_market.py --merge` and `--status`
   - Populate `13F Overlap` from `data/smart_money_overlap.csv.gz` (not done by
     the current merge)
6. **Scan outputs**
   - `python android_scanner_app.py --scheduled`
   - `python tools/refresh_small_prices.py`
   - `python tools/investor_forward.py --record --score`
   - `python tools/score_alerts.py`
   - `python tools/paper_ledger.py --record`, `--update`, `--report`
   - `python tools/build_figures.py`, `tools/record_report.py`,
     `tools/scan_archive.py`, `tools/snapshot_ledger.py --from-latest`,
     `tools/source_coverage.py`
7. **Research and checks**
   - `python tools/factor_lab.py --force`, `tools/joint_test.py`,
     `tools/robustness.py`, `tools/sector_test.py`, `tools/factor_check.py`,
     `tools/sell_rules.py`, `tools/preset_methods.py`, `tools/pit_check.py`,
     `tools/record_report.py`, `tools/sensitivity.py`, `tools/cross_universe.py`
   - `python tools/build_figures.py`, `tools/source_coverage.py`
   - `python tools/data_check.py`; `python tools/safe_buy_eval.py --check`;
     `python tools/smart_money.py --check`

A single biweekly workflow (for example the 1st and 15th at a quiet UTC hour,
plus `workflow_dispatch`) can run these steps in order, pass only the secrets
that exist, continue when an optional key is missing, and commit the tracked
outputs once. Note: most current jobs already run daily or weekly; the two-week
requirement mainly affects the monthly whole-market/wide/Nasdaq jobs and the
unscheduled files above.

## 6. Rate limits and licence constraints recorded in the repo

- Tiingo Starter: 500 symbols/month, 50/hour, 1,000/day, 1 GB/month; personal/
  internal use; do not exceed the monthly counter.
- Twelve Data Basic: 800 calls/day, 8/minute; personal/internal use; cross-check
  table only.
- Alpha Vantage free: 25 calls/day, about 5/minute, 100 bars; personal use.
- Wisesheets free: 5,000 requests/month, 5-year history (2023-2025 usable for
  as-reported); no market cap/EV/forward EPS.
- EODHD free: 20 calls/day, 1 year history; token exists; probe capped at 18/day.
- FMP Basic: 250 calls/day, 5 years, no point-in-time history; OTC blocked;
  public display needs a licence.
- Massive/Polygon Basic: 5 calls/minute, about 2 years, personal use.
- Tavily: 1,000 credits/month, resets on the 1st UTC; app guard caps at 950;
  basic search 1 credit, advanced 2; not on cron.
- Figurewell: no key; 100 calls/day, 10/minute; cache 12 hours.
- SEC EDGAR: fair access about 10 requests/second with a contact User-Agent.
- FINRA short interest: free file, about 8 business-day lag; SEC Form 4 monthly
  file has about 3-month lag in this checkout.
- FRED CSV: no key; macro is live context, not a saved table.
- GitHub Actions: 2,000 minutes/month on private Free plan (public repos free);
  current heavy job is whole-market 12 slices; verify minutes before adding
  more jobs.

## 7. Top gaps to close first

1. Fix `whole_market_scan` `13F Overlap` (currently 0% real labels) and XOM CIK.
2. Fix `source_coverage.py` and `reports/sources.md` so every source and its real
   data date is visible; add stale checks.
3. Add SEC cache warm, wide facts extra, S&P 400/600 membership, and panel_sp600
   (or retire panel_sp600) to a biweekly refresh.
4. Give investor summaries a rebuild path and persist more 13F quarters; right
   now they are static and one-quarter based.
5. Decide whether to keep or retire `panel_frames.csv` and the ignored
   `wide_prices.parquet` dependency; remove dead paths.
6. Keep Tavily/Gemini/news/OHLCV/segments as explicit on-demand tools with
   caps; do not schedule a paid/credit-heavy universe sweep without owner
   approval.
