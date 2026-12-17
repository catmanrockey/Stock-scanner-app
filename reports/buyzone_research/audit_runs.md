# Full audit runs

Date: 2026-12-17.

Runner: `scratch/buyzone_full_check.sh <run>`. It does five things in each pass:

1. Compiles every Python file under `tools/` and `scratch/` and `android_scanner_app.py`.
2. Runs every tool that supports `--check` (57 files, including the full
   `tools/data_check.py` and `tools/investor_methods.py`), four at a time.
3. Runs `tools/framework_check.py --check`.
4. Runs `tools/render_check.py` (draws the cold page and the page with a saved
   scan, every tab).
5. Prints `RESULT=CLEAN` only if all of the above exit 0.

Logs are under `scratch/audit_logs/run1/`, `run2/` and `run3/`.

## Result: three consecutive clean runs

| Run | Compile | Tool checks | Failed | Framework check | Render check | Result |
|---|---|---|---:|---|---|---|
| run1 | PASS | 57 | 0 | PASS | PASS | CLEAN |
| run2 | PASS | 57 | 0 | PASS | PASS | CLEAN |
| run3 | PASS | 57 | 0 | PASS | PASS | CLEAN |

- `run1` time: 2m00s. `run2` and `run3` ran back-to-back and both printed
  `RESULT=CLEAN`.
- Each run's `checks.txt` has 57 lines; no line starts with a non-zero exit code.
- `tools/data_check.py` result in each run: **91 PASS, 1 WARN, 0 FAIL**.
  The single WARN is the known coverage limit: the frozen panel covers 6,824 of
  7,969 member-years (86%); the rest lack a usable price window, CIK or filing
  tag.
- `tools/framework_check.py --check`: 54 items; Have 11, Partial 42, Missing 0,
  Blocked 1.
- `tools/investor_methods.py --check`: PASS (23 screens, 26 methods).
- `tools/render_check.py`: cold page 481 draws / 10 tabs; saved scan 1,280 draws
  / 21 tabs; PASS.

## Live app check

- Started the app with Streamlit on port 3002; health check returned HTTP 200.
- Opened the preview URL in the browser. After disabling Streamlit's origin
  check for the local preview host, the app loaded as "Stock Genie" and showed
  the saved scan (6,536 names, 24 in the buy zone).
- Clicked the "26 investor methods" tab. The page text contained the new cards
  (Walter Schloss, Mark Minervini, AQR Quality minus Junk) and no page error.
- The browser console had no errors after the reload and tab click.
- The preview stays shown in the Browser panel for review.

## Bugs fixed by the audit workers

| File | Bug | Fix |
|---|---|---|
| `tools/position_sizing.py` | `macro_circuit_breaker(nan)` returned `known: True` | NaN/non-numeric now returns `known: False`; added a check case |
| `tools/refined_buyzone.py` | Text `"False"` was read as a true saved flag | Strict `_true_flag` parsing; added a check case |
| `tools/qvmt_check.py` | Text `"False"` was read as a financial company | Strict `_flag` parsing; added check cases |
| `tools/zone_analysis.py` | ATR used an EMA seed, not Wilder's simple-average seed (12.6% error at bar 15 on a short series) | Exact Wilder seeding and recursion; added a hand-worked check |
| `tools/ohlcv.py` | Impossible OHLC bars accepted; a real 0% growth estimate treated as missing | Added OHLC containment filter and finite-value check fallback |
| `tools/data_check.py` | A hung math subprocess was reported as WARN with exit 0 | Now reports FAIL on timeout; WARN only when a check cannot start |
| `tools/snapshot_ledger.py` | Empty `saved_utc` saved as the text `"nan"` | `_known_at()` returns `None` for missing values; added a check |
| `tools/stock_changes.py` | Non-numeric CIK crashed filing links | Blank link when CIK is not all digits; added a check |
| `android_scanner_app.py` | NaN sector crashed portfolio diversity header | Blank sectors cleaned to "Unknown" and grouped |
| `android_scanner_app.py` | Missing weights printed name counts as percentages | Equal percent weights used when weights are missing |
| `android_scanner_app.py` | Lower-is-better percentile was asymmetric (`100 - rank`) | `rank(ascending=higher, pct=True) * 100`, matching investor methods |
| `android_scanner_app.py` | "Each row adds up" overclaimed at displayed precision | Changed to "Each row adds up after rounding" |

Files with no verified bug found: `tools/formula.py`, `tools/scoring.py`,
`tools/sell_rules.py`, `tools/custom_backtest.py`,
`tools/portfolio_rebalance.py`, `tools/tax_rules.py`,
`tools/system_metrics.py`, `tools/robustness.py`,
`tools/technical_context.py`, `tools/garch.py`, `tools/pair_analysis.py`,
`tools/score_alerts.py`, `tools/market_signals.py`, `tools/paper_ledger.py`,
`tools/prices_online.py`, `tools/eodhd_probe.py`.

## Fresh-eyes review and integration run

Date: 2026-12-17. This pass reviewed the new screens, the lessons table and the
audit fixes, simplified repeated text and lookups, and added the new screens to
the remaining outputs. Details of the fixes are in
`reports/buyzone_research/investor_lessons_2026-12-17.md`.

Runner: `scratch/buyzone_full_check.sh final3`; logs are in
`scratch/audit_logs/final3/`. An earlier pass (`review`) gave the same result
before the optional self-tests were checked.

| Check | Result |
|---|---|
| Compile all Python files | PASS |
| Tool `--check` runs | 57 run, 0 failed |
| Extra self-tests (`facts_sources --selfcheck`, `fill_ciks --selfcheck`, `scan_diff --selftest`) | PASS |
| Framework check | PASS |
| Render check | PASS: cold page 481 draws / 10 tabs; saved scan 1,280 draws / 21 tabs |
| Full data check | 92 PASS, 1 WARN, 0 FAIL |
| Investor methods check | PASS (23 screens, 26 methods) |
| Investor forward check | PASS (spread math, too-few rule, dedupe key, pick cap, all screens) |
| Result | RESULT=CLEAN |

The one WARN is the same known coverage limit: the frozen panel covers 6,824 of
7,969 member-years (86%). The forward paper record now holds **115 pick rows**
for **23 screens**, 5 picks per screen, on the one saved scan date (2026-12-15).
The new checks cover the QMJ top-third boundary, a zero 52-week range in the
Minervini screen, the three new zone rows, and one set of picks per screen and
date. The extra pass also found that `tools/fill_ciks.py --selfcheck` was
named in its docstring but ignored; it now has an offline self-check and runs
inside `tools/data_check.py`.

## Remaining risks and limits

- The research briefs are public-source summaries, not a 12-hour live search
  session. Fund records are mostly self-reported.
- Several new investor cards use stand-ins for data the scan lacks; the cards
  name them.
- `position_sizing.gap_adjusted_risk` expects a dollar gap while
  `ohlcv.max_overnight_gap` returns a percent; it has no caller today.
- `robustness.bootstrap` and `custom_backtest._growth` can return NaN if a yearly
  value is at or below -100%; frozen results are unaffected.
- The app was checked through its saved scan path, not a fresh live network
  scan.
- Nothing was committed or pushed.
