# Wisesheets as-reported fundamentals refresh tool

Date: 2026-12-29. Worker: Wisesheets refresh build. New files only; no app code,
score, rank, buy zone, existing report or frozen rule was changed. Nothing was
committed. The `WISESHEETS_API_KEY` value was read from the environment only and
was never printed, logged, written to a report or saved to any output file.

## Files created

- `tools/wisesheets_refresh.py` — compact as-reported fundamentals refresh tool.
- `data/wisesheets_recent_facts.csv.gz` — initial compact file for 25 current
  S&P 500 members (12,581 rows, 105 KB gzipped). The first biweekly run with
  `--limit 500` fills the rest of the current S&P 500.
- `scratch/src_wisesheets/test_facts.csv.gz` — live 3-ticker test output
  (`AAPL,MSFT,TKO`, 1,668 rows) used for verification.
- `reports/source_expansion/wisesheets_tool.md` — this report.

## 1. Endpoint, fields and rate limits

Uses the existing helper `tools/wisesheets_pit.py` and its Wisesheets endpoint:

```text
GET https://api.wisesheets.io/v1/financials/
  ?tickers=AAPL
  &metrics=revenue,net_income,...
  &period=2023..2026
  &frequency=annual
  &asReported=true
```

- Plan seen live: **Free**. Limits: 5,000 requests/month, 200/minute, 5 years
  history.
- `/v1/me/` does not use a billable request. The tool reads it fresh (cache
  disabled for the quota check) and keeps a 10-request buffer. If the quota
  check fails, it caps the run to 25 tickers instead of spending unbounded.
- `asReported=true` gives XBRL source rows with `filingDate`, `accession`, `tag`,
  `isSuperseded` and `isAmendment`. The helper caches HTTP replies for 12 hours
  in `cache/wisesheets/` (ignored by git).
- Request is sequential, one ticker at a time, with a 0.35 s default sleep
  between uncached calls. One 429/rate-limit reply waits 61 s and retries once.
  Auth/plan errors (401/402/403) stop the run and keep existing rows. A missing
  key returns a SKIP-style result and exit 0.

## 2. Metrics selected (20)

The API marks some calculated metrics as **not available as reported**. The
first draft used calculated `operating_cash_flow`, `free_cash_flow` and
`total_debt`; live meta showed `unavailableAsReported` for all three. The tool
uses raw or available metrics instead:

| Group | Metrics |
|---|---|
| Income statement | `revenue`, `net_income`, `eps_basic`, `eps_diluted`, `gross_profit`, `operating_income`, `interest_expense` |
| Cash flow | `net_cash_from_operating_activities`, `capital_expenditures` |
| Balance sheet | `total_assets`, `total_liabilities`, `total_equity`, `total_stockholders_equity`, `shares_outstanding`, `long_term_debt`, `debt_current`, `long_term_debt_current`, `cash_and_cash_equivalents`, `total_current_assets`, `total_current_liabilities` |

Notes from the live sample:

- `debt_current` returned no rows for the three test tickers; it stays in the
  list because other filers may report it.
- `total_equity` returned rows for MSFT/TKO but not AAPL; `total_stockholders_equity`
  returned the AAPL rows. Both are kept rather than guessing one replacement.
- Free cash flow, total debt and operating cash flow can be derived later from
  raw rows (`net_cash_from_operating_activities` minus `capital_expenditures`,
  and the raw debt lines), but the file does not invent a derived formula.
- The `frequency=annual` selector still returned **quarterly and annual period
  ends** in the live payload (for example AAPL had 2026-09-26, 2026-06-27, ...).
  `fiscalYear` and `fiscalPeriod` were null in the as-reported payload. Analysis
  must use `period_end` and `filing_date`; do not assume every row is an annual
  figure. This is recorded so no one treats a quarter as a full year.
- A quarterly request with an annual period was rejected by the API; the tool
  keeps one annual-selector request per ticker.

## 3. Output schema

Gzipped CSV with one row per filing version for a ticker/metric/period:

```text
ticker, metric, period_end, fiscal_year, fiscal_period, value, unit,
filing_date, available_date, accession, is_superseded, is_amendment,
source_tag, fetched_utc
```

- `available_date` is `filing_date` plus one weekday (the existing helper's
  one-trading-day rule; exchange holidays are not included). Use `filing_date`
  and `available_date` to avoid lookahead.
- All filing versions are kept (`is_superseded=true` and amendments included),
  so a point-in-time filter can reconstruct the value known on a past date.
- Rows are deduplicated on ticker/metric/period/filing/accession/superseded/
  amendment/value. A refresh replaces only the selected tickers and keeps old
  rows for tickers that fail or are not selected, so a partial run does not wipe
  saved data.

## 4. Tests run (2026-12-29)

| Check | Result |
|---|---|
| `python tools/wisesheets_refresh.py --check` | PASS (parse, filing date + weekday, dedupe, merge, ticker cleanup, period selector) |
| `--dry-run --limit 5` | 503 current S&P 500 members found; 5 selected; 20 metrics; period `2023..2026`; `WISESHEETS_API_KEY` present; quota 4,968 before live tests |
| Live 3-ticker test to `scratch/src_wisesheets/test_facts.csv.gz` | `AAPL,MSFT,TKO`, 3 of 3 fetched, 1,668 rows, 0 failed; rerun was idempotent (same 1,668 rows) |
| Live final small file `--refresh --limit 25` | 25 of 25 fetched, 12,581 rows, 105 KB gzipped, 0 failed; 6,347 rows marked superseded; newest filing date 2026-12-21 |
| Quota after tests | 4,933 of 5,000 requests remaining (35 requests used across all checks and the 25-name file) |
| Key leakage check | Key value is not present in `tools/wisesheets_refresh.py` or `data/wisesheets_recent_facts.csv.gz` (byte search, not printed) |

No workflow or live full 500-ticker run was executed.

## 5. Size, runtime and quota estimate

- Observed: 25 tickers → 12,581 rows → 105 KB gzipped (~500 rows/ticker).
- Projected full current S&P 500 (about 500 tickers): about 250,000 rows and
  about 2–3 MB gzipped.
- Requests: 1 per ticker per run. Two runs a month on the 1st and 15th =
  about 1,000 requests/month for 500 tickers, under the 5,000 monthly limit.
  The quota guard leaves a 10-request buffer and never exceeds remaining quota.
- Runtime: 25 tickers completed well inside the test timeout; the 12-hour cache
  makes a repeat run in the same window free. Estimate for 500 tickers at
  0.35 s spacing plus normal network time is about 3–8 minutes (use a 15-minute
  timeout).

## 6. What it adds versus SEC company facts

- SEC `companyfacts` (already in `cache/facts_*.json` and `data/panel.csv`) has
  raw XBRL tags, but mapping tags to clean statement lines and preserving every
  filing version is work. Wisesheets returns clean metric names plus source
  tag, accession, filing date and superseded/amendment flags in one compact
  stream.
- Wisesheets is a recent 5-year window only (the free plan rejected ranges
  starting in 2021/2022), so it cannot rebuild the 2010–2025 panel or prove a
  long history. It is a **forward collection and recent point-in-time
  cross-check**, not a replacement for the frozen panel or SEC facts.
- It does not include market cap, enterprise value, forward EPS growth,
  analyst targets or news. Those gaps remain for the paid/data-source decisions
  in the other source-expansion reports.

## 7. Recommendation for the biweekly job

Add it to the **data phase** after `membership` (the tool reads the refreshed
`sp500_membership.csv`). Exact extra step for
`data/biweekly_refresh_steps.json`:

```json
{
  "id": "wisesheets",
  "source": "Wisesheets as-reported fundamentals",
  "phase": "data",
  "script": "tools/wisesheets_refresh.py",
  "args": ["--refresh", "--limit", "500"],
  "timeout": 900,
  "requires": ["WISESHEETS_API_KEY"],
  "optional": true
}
```

- Workflow already passes `WISESHEETS_API_KEY` in both `env:` blocks and
  `KNOWN_ENV_KEYS` in `tools/biweekly_refresh.py` already includes it.
- Keep `optional: true`: a missing GitHub repository secret must SKIP, not fail
  the whole data refresh. To actually run it in GitHub Actions, the owner must
  save `WISESHEETS_API_KEY` as a repository secret in GitHub Settings → Secrets
  and variables → Actions; a Freebuff secret does not reach GitHub Actions.
- Output path is under `data/`, which the workflow commits. The cache under
  `cache/wisesheets/` remains ignored.
- Do not use this file to change scores, ranks, buy zones or `reports/decisions.md`
  now. It is research data and a forward archive; a later point-in-time study
  can use `available_date` and `is_superseded` to test restatement-safe inputs.
