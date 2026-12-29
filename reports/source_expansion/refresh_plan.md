# Every-two-weeks automatic refresh plan

Date: 2026-12-29. Worker: refresh implementation. New files only; no existing
workflow, report, app file, score or frozen rule was edited. Nothing was
committed.

Files created:

- `tools/biweekly_refresh.py` — safe step orchestrator with `--check`,
  `--list`, `--dry-run`, `--run`, phases, per-step timeouts and a status file.
- `.github/workflows/biweekly_refresh.yml` — scheduled full refresh on the 1st
  and 15th at 10:00 UTC (~every 14-16 days), plus `workflow_dispatch`.
- `data/biweekly_refresh_steps.json` — empty list, ready for new source tools
  from other workers.
- `reports/source_expansion/refresh_plan.md` — this plan.

## 1. Schedule and jobs

| Job | When / needs | Timeout | What it does | Writes |
|---|---|---:|---|---|
| `refresh-data` | Cron `0 10 1,15 * *`; workflow_dispatch | 330 min | Runs every current data source fetch, 13F refresh, wide prices/screen, small prices, free archive, cache prune and stamp | Commits `data/`, `cache/`, `reports/`, membership files; `data/source_refresh_status.json` |
| `refresh-research` | Needs `refresh-data` | 180 min | Rebuilds panels, research reports, scan archive, forward records, paper ledger, figures, source coverage and `data_check.py` with `--strict` | Commits refreshed `data/`, `reports/`, `cache/` and membership files |
| `dispatch-heavy` | Needs `refresh-research` | 10 min | Starts two existing workflows: `whole_market_scan.yml` and `backfill-prices.yml` | No checkout or commit; uses `actions: write` to call `gh workflow run` |

The workflow uses the same repository-wide `concurrency: group: repo-write`
and `cancel-in-progress: false` as the other writers, so it waits behind or in
front of them instead of pushing over another job. It checks out `ref: main`
in the second job so it receives the data job's commit. `workflow_dispatch`
inputs `skip_whole_market` and `skip_backfill` can turn off the two dispatched
jobs for a test run.

Why 10:00 UTC on the 1st and 15th: the daily data job is at 06:20 UTC and the
Twelve Data job is at 08:00 UTC on Mon/Wed/Fri. This start avoids those. The
1st falls in the Tiingo backfill window (05:05 UTC, days 1-10), which finishes
before 10:00. Existing daily/weekly/monthly workflows stay in place; this job is
the full sweep. The heavy whole-market scan (12 slices, 120 min each) is not
run inside this job, so it cannot silently hit the job timeout; `gh` starts the
existing workflow with its own 120-minute slice timeout and merge job.

## 2. Source-to-command table (data phase)

Steps run in this order. A missing required key marks the step `SKIP`; no key
value is printed or written. `optional` means a failure does not fail strict
mode.

| Step id | Source | Command | Timeout | Needs key | Outputs (main) |
|---|---|---|---:|---|---|
| `membership` | Wikipedia S&P 500 list | `python tools/fetch_membership.py` | 15 min | — | `sp500_membership.csv`, `sp500_membership_since2019.csv` |
| `insider` | SEC Form 4 insider trades | `python tools/fetch_insider.py 2010` | 25 min | — | `data/insider_monthly.csv.gz` |
| `short_interest` | FINRA short interest | `python tools/fetch_short_interest.py 2017` | 25 min | — | `data/short_interest.csv.gz` |
| `factors` | Ken French factors | `python tools/fetch_factors.py` | 5 min | — | `data/factors.csv` |
| `sec_cache` | SEC company facts cache | `python tools/warm_cache.py --fill --limit 120` | 15 min | — | `cache/facts_*.json` (ignored, warm cache only) |
| `13f` | SEC 13F portfolios and overlap | `python tools/smart_money.py --auto --force` | 30 min | — | `data/smart_money.json`, `data/smart_money_overlap.csv.gz` |
| `prices` | Yahoo daily price files | `python tools/fetch_prices.py refresh` | 40 min | — | `cache/daily_*.csv` |
| `twelvedata` | Twelve Data recent prices | `python tools/fetch_twelvedata.py refresh 150` | 30 min | `TWELVEDATA_API_KEY` (optional) | `cache/td_*.csv` |
| `nasdaq` | Nasdaq quote cross-check | `python tools/fetch_nasdaq.py refresh` | 45 min | — | `cache/nasdaq_*.csv` |
| `wide_prices` | Yahoo batch wide prices | `python tools/prices_online.py --build` | 20 min | — | `data/wide_prices_summary.csv`, `reports/prices_online.md` |
| `wide_screen` | SEC frames wide screen | `python tools/wide_screen.py --build` | 10 min | — | `data/wide_screen.csv`, `reports/wide_screen.md` |
| `small_prices` | Saved holdings/watchlist prices | `python tools/refresh_small_prices.py` | 10 min | `MY_HOLDINGS_JSON`, `MY_WATCHLIST_JSON` (optional defaults) | `data/wide_prices_summary.csv` |
| `free_archive` | Public GitHub S&P 500 price archive | custom download + `python tools/sp500data_check.py --fill --report` | 15 min | — (optional step) | `cache/daily_*.csv` fills, `reports/price_crosscheck.md` |
| `prune` | Old cache cleanup | `python tools/refresh_sources.py prune` | 5 min | — | removes old ignored cache files |
| `stamp` | Last update stamp | `python tools/refresh_sources.py stamp` | 2 min | — | `data/last_update.txt` |

## 3. Research-and-record phase

Steps: `build_panel.py --facts hf`, `build_panel.py --reasons`,
`build_panel_mid.py`, `membership_bias.py`, `survivorship.py`,
`factor_lab.py --force`, `factor_lab.py --force --panel data/panel_mid.csv
--tag mid`, `joint_test.py`, `robustness.py`, `sector_test.py`,
`factor_check.py`, `sell_rules.py`, `preset_methods.py`, `pit_check.py`,
`sensitivity.py`, `cross_universe.py`, `scan_archive.py`,
`investor_forward.py --record --score`, `snapshot_ledger.py --from-latest`,
`score_alerts.py`, `paper_ledger.py --record` / `--update` / `--report`,
`record_report.py`, `build_figures.py`, `source_coverage.py`, and
`data_check.py`. Every step has its own timeout (5-30 minutes; `data_check` is
30 minutes). The workflow runs this phase with `--strict`: a required step
failure stops the commit, matching the existing `refresh_research.yml` rule.
After the script, the workflow fails if `reports/data_check.md` contains
`| FAIL |`.

## 4. Heavy jobs started separately (not inside a job timeout)

| Workflow | Why separate | Trigger | Notes |
|---|---|---|---|
| `whole_market_scan.yml` | 12 matrix slices at up to 120 min each + 20 min merge | `gh workflow run whole_market_scan.yml --ref main` after research commits | Existing workflow handles slices, artifacts, merge and its own `repo-write` lock. Needs no API key. |
| `backfill-prices.yml` | `tools/tiingo_worker.py --once` commits and pushes its own batch inside its workflow; monthly symbol cap 480 | `gh workflow run backfill-prices.yml --ref main` only when `TIINGO_API_KEY` repository secret is non-empty | One batch of 48 symbols; worker enforces the monthly 480 cap and stops cleanly on 429 or cap. |

The weekly `scheduled_scan.yml` is not dispatched here. It already runs three
Monday slices (14:30, 17:00, 19:30 UTC), which is more often than every two
weeks, and a manual dispatch runs only one third of the list. It stays as the
source of new saved scans and alerts.

## 5. Runtime and failure handling

- Data job timeout is 330 minutes (GitHub hosted runner maximum is 360
  minutes). The sum of step timeouts is higher than the job timeout on a very
  slow day; the job timeout is the hard stop. Typical time is expected to be
  much shorter because most fetchers finish well inside their existing
  workflow timeouts. These timings are estimates from the existing workflow
  limits, not measured in this session.
- Research job timeout is 180 minutes; existing `refresh_research.yml` uses
  120 minutes for most of this chain.
- Data phase runs non-strict (like `tools/refresh_sources.py`): one failed
  source is logged as `FAIL` and the other sources still run; exit code is 1
  only when every attempted step failed. Research phase runs `--strict` and
  gates on the data check before committing.
- Status is written after every step to `data/source_refresh_status.json` with
  step id, source, status, seconds, detail, and true/false key-presence flags
  (names only). No secret value is read into the status payload.
- Missing optional keys (`TWELVEDATA_API_KEY`, and any future step with
  `requires`) produce `SKIP`, not `FAIL`.

## 6. Secrets mapping

The workflow passes these repository secret names as environment variables to
both refresh jobs; missing secrets become empty strings and never fail the
workflow by themselves:

`SEC_CONTACT_EMAIL`, `MY_HOLDINGS_JSON`, `MY_WATCHLIST_JSON`,
`TIINGO_API_KEY`, `TWELVEDATA_API_KEY`, `ALPHAVANTAGE_API_KEY`,
`TAVILY_API_KEY`, `GEMINI_API_KEY`, `FMP_API_KEY`, `EODHD_API_TOKEN`,
`WISESHEETS_API_KEY`, `BUSINESSQUANT_API_KEY`, `MASSIVE_API_KEY`,
`KAGGLE_KEY`, `KAGGLE_USERNAME`, `FINNHUB_API_KEY`.

Keys currently present in this sandbox environment (names only): the first 12
above plus `TAVILY_API_KEY`, `GEMINI_API_KEY`, `FMP_API_KEY`,
`EODHD_API_TOKEN`, `WISESHEETS_API_KEY`, `BUSINESSQUANT_API_KEY`,
`MASSIVE_API_KEY`, `KAGGLE_KEY`, `KAGGLE_USERNAME`; `SEC_CONTACT_EMAIL`,
`MY_HOLDINGS_JSON`, `MY_WATCHLIST_JSON`, and `FINNHUB_API_KEY` are not set
here. GitHub Actions needs the same names saved as repository secrets before a
keyed step can use them. We cannot read GitHub repository secrets from this
sandbox.

## 7. Wiring new sources from the other workers

The orchestrator is ready for new fetch tools without editing it:

1. Add the new tool under `tools/` (for example `tools/fetch_fmp.py`).
2. Add a step to `data/biweekly_refresh_steps.json`:
   ```json
   [
     {"id": "fmp_daily", "source": "FMP", "phase": "data",
      "script": "tools/fetch_fmp.py", "args": ["--refresh"],
      "timeout": 900, "requires": ["FMP_API_KEY"], "optional": true}
   ]
   ```
   Valid phases: `data` or `research`. `requires` is a list of environment key
   names. `optional: true` means failure does not fail strict mode. Scripts
   must stay inside the repo and end in `.py`.
3. If the tool needs a new secret, add its name to both `env:` blocks in
   `.github/workflows/biweekly_refresh.yml` (and to `KNOWN_ENV_KEYS` in
   `tools/biweekly_refresh.py` if it should show in the key-presence list).
4. Put outputs in `data/`, `cache/`, or `reports/`; the workflow commits those
   paths. Check that the new step fits inside the job's 330-minute or
   180-minute timeout; move very long work to a separately dispatched workflow
   like the whole-market scan.

## 8. In-app caching and freshness (review only; app not edited)

Observed in `android_scanner_app.py`:

- Saved scan list reads `cache/scans/index.csv` directly each draw; the saved
  scan frame is loaded into session state when opened. No long cache on open.
- `whole_market_scan_frame`, whole-market status and leaders: `st.cache_data`
  TTL 600 seconds (10 minutes).
- `wide_screen_frame`: TTL 3600 seconds (1 hour).
- `app_figures`: TTL 600 seconds; `leader_measurements`: TTL 600 seconds.
- `_saved_date_index` (price/short/insider dates): TTL 1800 seconds (30 min).
- `_data_freshness_line`: TTL 3600 seconds (1 hour).
- `load_superinvestor_13f_overlap`: TTL 86400 seconds (24 hours).
- SEC helpers (`tools/sec_helpers.py`): `st.cache_data` TTL 3600 seconds; app
  cached SEC CIK map TTL 86400 seconds.
- The app marks prices, saved scan and 13F as `⚠ old` after 14 days; short
  interest after 45 days; insider after 2 months. A 1st/15th schedule can be
  14-16 days apart, so if the existing daily/weekly jobs stop, old warnings
  could show for 1-3 days before the next biweekly run. Existing weekly scan,
  weekly prices and daily jobs keep these fresh today.

Small recommendations for the parent (not done here, app is not edited):

- If the app is hosted on Streamlit Cloud, keep GitHub auto-redeploy on, or
  restart it after a data push; otherwise open tabs may cache 13F overlap for
  up to 24 hours and freshness line for 1 hour.
- If the biweekly job becomes the only update path, raise `_DATA_OLD_DAYS`
  values from 14 to at least 18 days, or use dates 1 and 16, and clear stale
  cache when the data stamp changes (for example, cache the saved-data reads on
  the `data/last_update.txt` content instead of a fixed TTL).

## 9. Checks done

- `python -m py_compile tools/biweekly_refresh.py` passed.
- `python tools/biweekly_refresh.py --check` passed (built-in and extra step
  validation, missing-key SKIP logic, no secret values in status flags).
- `--dry-run --phase data` listed 15 steps and key presence names only.
- Injected a temporary sample step in `data/biweekly_refresh_steps.json`; it
  was picked up by `--check` and `--dry-run`, then restored to `[]`.
- Workflow shape check (indentation, tabs, key job/phase strings) passed.
  No YAML parser (`PyYAML`, Ruby) is installed in this environment, so a full
  YAML parse was not done; the parent should open the workflow in GitHub or
  validate with `python -c "import yaml; yaml.safe_load(open(...))"` if
  available.
- No workflow was run, no live network fetch was run, and nothing was pushed.

## 10. What is not covered yet

- New paid/alternative/news/AI source fetchers from the other workers are not
  written yet; they need the `data/biweekly_refresh_steps.json` entries and
  possibly new secret names in the workflow.
- The heavy whole-market scan and Tiingo backfill are dispatched rather than
  run inline; their completion is not awaited by the biweekly job. Check those
  two workflow runs in GitHub Actions after the first biweekly run.
- GitHub repository secrets for keys present in this sandbox still need to be
  verified/saved in GitHub Settings → Secrets and variables → Actions. Without
  them, keyed steps will be SKIP (for example Twelve Data).
- Existing workflows remain scheduled; on days 1, 15 and nearby dates some
  jobs will queue behind the biweekly `repo-write` lock. Watch the first run
  for queue delays and consider disabling overlapping schedules after the
  first successful biweekly run if desired.
