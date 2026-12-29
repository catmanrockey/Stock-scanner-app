# 13F history refresh tool

Date: 2026-12-29. New files only; no app, score, frozen rule, existing report,
or `tools/smart_money.py` was edited. Nothing was committed.

## Files written

- `tools/fetch_13f_history.py` — reusable SEC 13F history fetcher and compact
  output builder.
- `data/investor_13f_history.csv.gz` — compact mapped holdings history.
- `data/investor_trade_outcomes.csv.gz` — compact quarterly trade outcomes.
- `scratch/src_13f_history/` — test outputs (`test_*`, `live_test*`,
  `merge_*`, `qa_output.txt`).
- `cache/smart_money/history_raw/` (ignored by git) — raw slim filing JSON
  fetched by the tool. The tool also reuses the legacy audit raw files in
  `scratch/worker_investor_trades/raw/` without copying them.

## What the tool does

`tools/fetch_13f_history.py` uses the 30 managers in `tools/smart_money.py`
and SEC EDGAR Form 13F-HR filings. It fetches the latest N report periods per
manager (default 8; final data uses 6), maps CUSIP/issuer names with the same
smart-money helpers plus the wider whole-market name map, and writes compact
gzip CSVs. It never reads, prints, or writes an API key; SEC needs only a
User-Agent.

Commands:

```bash
python tools/fetch_13f_history.py --check
python tools/fetch_13f_history.py --dry-run --quarters 8
python tools/fetch_13f_history.py --refresh --quarters 6
python tools/fetch_13f_history.py --refresh --quarters 8 --limit-managers 2
python tools/fetch_13f_history.py --no-fetch --raw-dir scratch/worker_investor_trades/raw
```

Options: `--quarters`, `--limit-managers`, `--managers`, `--raw-dir`,
`--no-fetch`, `--min-trade-value` (default $1,000,000), `--output-history`,
`--output-trades`, `--no-merge`. New output is merged with existing rows by
key so older quarters are preserved when new quarters are added; blank and NaN
text keys are treated the same, and duplicate keys are removed. Files are
written atomically and set to mode 644.

## Output coverage

Final run: `python tools/fetch_13f_history.py --refresh --quarters 6 --no-merge`
on 2026-12-29.

- **History:** 184,690 rows, **2.92 MB** gzip. 30 managers. 10 distinct report
  periods from 2024-06-30 to 2026-09-30. 28 managers have 6 periods; BlackRock
  and Thiel have 4 (limited by available SEC filings/raw for this pull).
- **Trades:** 115,395 rows at or above $1M, **2.54 MB** gzip. Actions: ADD
  56,245; TRIM 43,589; NEW 9,046; SELL 6,515. Options: 86,737 stock, 15,273
  CALL, 13,385 PUT. All 30 managers appear.
- **Total compact size:** about **5.46 MB** (slightly above the 5 MB target;
  fields were kept useful and rounded).
- **Coverage:** 4.17% of reported value is unmapped and omitted (mainly
  non-common lines, foreign-only lines, ETFs/trusts). No duplicate
  `(fund_id, period, ticker, put_call)` history rows or
  `(fund_id, prior_period, period, ticker, option_type)` trade rows.
- **Value units:** all loaded records resolved to scale 1.0. Legacy raw files
  already had smart-money scaling; the tool detects those and does not scale
  twice. New filings use a price-vs-close check and cover-total fallback
  (Baupost/Duquesne-style unit differences are handled).

### Schema

`data/investor_13f_history.csv.gz`:
`fund_id, period, filed, form, accession, ticker, put_call, shares, value_usd,
weight_pct, reported_price_per_share`

- `put_call` is blank for common stock, `CALL` or `PUT` for options.
- `reported_price_per_share` is quarter-end reported value divided by shares,
  not a purchase price. A 13F has no cost basis.

`data/investor_trade_outcomes.csv.gz`:
`fund_id, ticker, option_type, action, prior_period, period, filed, cur_shares,
share_change_pct, value_usd, reported_price_per_share, excess_ff_report_3m,
excess_ff_report_6m, excess_ff_report_12m`

- Actions compare consecutive reported quarters: NEW, ADD (>= +0.5% shares),
  TRIM (<= -0.5%), SELL. HOLD rows are omitted.
- `reported_price_per_share` is blank for SELL (cur_shares is zero); the
  matching prior-quarter price is in the prior period's history row. The
  earlier audit's prior-quarter fallback bug is avoided.
- Forward excess returns are **report-date** (quarter-end) returns minus the
  Fama-French US market total return (`mkt_rf + rf`), percent. They are not
  filing-date returns. 3m/6m/12m finite counts: 81,020 / 58,432 / 17,369.
- The trades file keeps trades >= $1M by default for size; use
  `--min-trade-value 0` to include all. All mapped holdings (including smaller
  positions) are in the history file, so all trades can be derived.

## Data handling and known limits

- **Partial amendments:** `13F-HR/A` filings often restate only a few lines.
  The tool prefers the latest full `13F-HR` for a period and uses a
  `13F-HR/A` only when no `13F-HR` exists. This fixed the Berkshire
  `2025-03-31` amendment (4 rows) falling back to the full 13F-HR (31 mapped
  tickers). Full restatement amendments with thousands of rows are kept when
  they are the only filing for that period (for example Fidelity 2024-12-31
  and 2025-03-31).
- **Fetch failures:** Thiel's 2026-03-31 and 2025-12-31 13F-HR filings returned
  no parseable holdings from SEC on this run; they were skipped and reported.
  The tool does not fail the whole run.
- **Fidelity periods:** the cached SEC filing list for Fidelity has full
  13F-HR filings for 2025-12-31..2026-09-30 and full 13F-HR/A restatements for
  older periods; 2025-06-30 and 2025-09-30 were not in the cached metadata.
  Check the SEC filing list if a full continuous quarter series is needed.
- **Scion:** its latest filing is stale (2025-09-30), so its six periods are
  older than the other managers; the output keeps the real periods and does
  not pretend they are current.
- **13F limits:** quarter-end snapshot, filed up to 45 days later, long
  US-listed positions only, no shorts, no cost basis, options separate and
  not P&L.
- Forward returns use `data/wide_prices.parquet` when present, otherwise the
  saved `cache/daily_*.csv` and `cache/tiingo2_*.csv` histories; 12-month
  coverage is limited by the available price history.

## Tests run

- `py_compile` and `--check` PASS (includes classify cases, schema checks, and
  an offline blank-vs-NaN merge test).
- `--dry-run --quarters 6 --limit-managers 5` PASS.
- No-fetch build for 2 managers PASS (220 history rows, 93 trades).
- Live refresh for Berkshire with 8 quarters fetched 2 older filings and
  produced 263 history rows / 104 trades; confirmed the full 2025-03-31
  13F-HR (31 tickers) is used, not the 4-row amendment.
- Full refresh for 30 managers with 6 quarters took **98.6 s**, fetched 11
  missing/amended filings, and skipped 2 Thiel filings.
- Merge test on copies: merging 2 rebuilt Berkshire quarters preserved all
  30 managers, stayed at 184,690 history rows and 115,395 trade rows, and had
  0 duplicate keys.
- Independent sample check: 6 of 6 worker raw-verification rows match when the
  correct stock/option row is compared (the earlier single mismatch was the
  PUT row versus the stock row for Millennium IRM; history has all three
  separate rows).

## Recommended biweekly step

Add to `data/biweekly_refresh_steps.json` (the biweekly workflow already passes
`SEC_CONTACT_EMAIL`; this tool needs no API key):

```json
[
  {
    "id": "13f_history",
    "source": "SEC Form 13F history for 30 tracked managers",
    "phase": "data",
    "script": "tools/fetch_13f_history.py",
    "args": ["--refresh", "--quarters", "8"],
    "timeout": 1800,
    "optional": false
  }
]
```

The default `--quarters 8` adds two older quarters on the first run if SEC has
them, then later runs fetch only new quarters. The run uses `--refresh` and
merges with the saved files by key, so history grows without losing old rows.
Keep `cache/smart_money/history_raw/` ignored by git.

## What it adds

- Gives the app and research a refreshable multi-quarter 13F history instead of
  one-quarter overlap only.
- Stores every mapped position compactly, plus trade actions and report-date
  outcome returns for trades at or above $1M.
- Provides a clean input for a future investor-history view or forward test of
  investor signals. No score, rank, status, or frozen rule was changed.
