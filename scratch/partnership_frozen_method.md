# Partnerships: frozen method, forward record, and test results

Checked 2026-12-15. Evidence only; no tracked file was changed.

## 1. The research panel never included partnerships

- `tools/build_panel.py:2` builds `data/panel.csv` for **S&P 500 members**.
  `data/panel_mid.csv` is S&P 400 and `data/panel_sp600.csv` is S&P 600.
  There is no partnership name filter in `build_panel.py`. The index
  membership itself removes them.
- `sp500_membership.csv` (881 tickers), `data/sp400_membership.csv` (988 rows)
  and `data/sp600_membership.csv` (603 rows) contain **no** EPD, ET, PAA, MPLX,
  HESM or PAGP. KMI, WMB and OKE are present because they are C-corporations.
- S&P U.S. Indices methodology makes limited partnerships, MLPs, LLCs, unit
  trusts and royalty trusts ineligible; corporations and REITs are eligible
  (S&P U.S. Indices methodology, checked 2026-12-15,
  https://www.spglobal.com/spdji/en/documents/methodologies/methodology-sp-us-indices.pdf).
- Result: `data/panel.csv` (6,840 rows, 666 tickers), `data/panel_mid.csv`
  (2,700 rows, 472 tickers) and `data/panel_sp600.csv` (3,265 rows, 414 tickers)
  hold **no** ticker whose `wide_screen.csv` name matches LP, MLP, limited
  partnership or royalty trust. The only "Partners" matches are
  **Virtus Investment Partners, Inc.** and **Green Brick Partners, Inc.**,
  both corporations.
- Financials were **not** excluded. JPM, BAC, WFC, GS, MS, V, MA, BRK-B and
  VNO all have panel rows. `tools/scoring.py:786-810` has a separate financial
  branch (Beneish dropped; 15 applicable tests).
- So there is no "partnership accounting rule" in the backtest to undo: the
  sample is corporate by construction.

## 2. What the frozen four-signal mix does with a missing or odd name

- `tools/signals.py:46-51` fixes the mix: book/market, gross profit/assets,
  accruals, Ohlson O, weight 1.0 each.
- `tools/method_search.py:86-107` (`score_frame`): each signal is a percentile
  rank; `complete = pd.concat(parts, axis=1).notna().all(axis=1)` and the
  score is `.where(complete)`. **A name missing any of the four signals gets no
  score at all.** It is dropped, not zero-filled and not scored on the other
  three.
- `tools/method_search.py:110-144` (`yearly`): `g = g[g["_s"].notna()]`. The
  basket is the top fifth of scored names, and the **member average is also
  only the scored names** for that year. So adding a partnership with all four
  values would move both the basket and the benchmark; adding one missing a
  signal would remove it from both for that year.
- The live "today" score of a custom mix, `tools/custom_backtest.py:201-230`
  (`score_today`), also requires every mapped signal (`complete =
  table.notna().all(axis=1)`) and drops P/E or P/B that is zero or negative.
- `reports/decisions.md` says the search is closed on the 2010-2025 panel, and
  the freeze lifts only with a point-in-time fundamentals source or two full
  forward years. Adding partnership names to that panel would change the
  sample, not make a point-in-time sample.

## 3. The forward record is not scored by the frozen four-signal mix today

This is a mismatch worth telling the owner plainly.

- `tools/score_alerts.py:104-130`: a **buy alert** is
  `Status` starting with `IN BUY ZONE` **and** `Bucket == "Core Quality"` in
  `cache/scan_log.csv`. Sells come from `cache/sell_log.csv`.
  `universe_returns` (`tools/score_alerts.py:132-149`) is the equal-weight
  return of **every name in that day's `cache/scan_log.csv`**.
- `cache/scan_log.csv` is written by `log_scan` (`android_scanner_app.py:674-690`)
  from the live index scan: `run_scheduled_headless` line 6671, manual scan
  line 7625, line 8097. The live scan runs the full 16-test composite score and
  filters partnerships in `discover_market_candidates` (`android_scanner_app.py:1501`,
  `:1583`) and `_cached_audit_ticker` (`:2050`).
- The whole-market job (`run_whole_market_headless`, `android_scanner_app.py:6824-6906`)
  calls `analyze_single_ticker` and saves slice parts only. It does **not**
  call `log_scan`, does not save to `cache/scans`, and sends no alerts. The
  whole-market scan therefore never enters the alert log or the forward
  record.
- Current saved artefacts confirm this. `cache/scan_log.csv` has 1,124 rows on
  3 days (2026-12-12, 13, 15) with no EPD, ET, PAA, MPLX, USO or UNG rows. Both
  saved archive scans (`2026-12-13_041311_manual.csv.gz`, 25 rows;
  `2026-12-15_034413_slot1.csv.gz`, 505 rows) have no LP/MLP name match.
- `reports/record.md` and `tools/record_report.py:295-308` (`forward_block`,
  reads `reports/alerts.md`) call this the forward record of the frozen mix.
  **No code scores each day's saved scan with the four-signal mix and stores
  that score.** `tools/custom_backtest.py:201-230` can score today's scan on
  demand, and `tools/method_ui.py:278` uses it only for the "Today" table on
  the My Method page (the current index scan frame, `android_scanner_app.py:7856`).
  `tools/data_check.py:508-541` only checks that the four columns exist in the
  newest saved scan (`2026-12-15_034413_slot1.csv.gz` holds P/B, GP/Assets %,
  Accruals % and Ohlson O: PASS).
- `tools/investor_forward.py:43-120` is a separate paper record: top 5 picks
  per investor screen from the newest saved index scan, scored against the
  equal-weight average of all tickers in that saved scan. Partnerships in the
  index scan would enter both the picks and that benchmark.

**Implication:** adding partnerships to the live index scan would put them into
`cache/scan_log.csv` (the benchmark and the alert pool), into `alerts.md` and
therefore into the "frozen method forward record", and into
`data/investor_forward.csv`, even though the frozen four-signal mix is not
what those records score.

## 4. The 16-test results and leader page today

- The Whole Market Deep Scan reads **only** `data/whole_market_scan.csv.gz`
  (`whole_market_scan_frame`, `android_scanner_app.py:3097-3111`).
- Multi-test winners (`whole_market_leaders`, `android_scanner_app.py:3152-3194`):
  `passed_mask = pts_all.ge(1)`; `_passed` counts tests with 1 or 2 points;
  `_scored` counts non-blank test cells; `keep = n_pass >= 2`. **There is no
  minimum `_scored`.** The table shows "Tests passed (of 16)" and "Tests
  scored (of 16)" side by side.
- Per-test top passers (`get_top_passers_for_test`, `android_scanner_app.py:3812-3839`):
  whole-market columns are read as `Test: <name>`; missing cells are filled
  with 0 **only for the sort**, passers are still `Test Pts >= 1`.
- Leader tests and overlap (`leader_tables`, `android_scanner_app.py:3996-4105`;
  overlap at `:3245-3300`): a name needs every input for that test
  (`skipna=False`) and an 8-name floor; top 5 per test and the top-10 board
  feed the overlap count.
- `tools/scoring.py:997-1006`: fewer than 9 scored tests (8 for financials)
  sets status `Low Data (n/16 tests)`, removes the safe buy price, and blocks
  `Core Quality`. `tools/scoring.py:936-946`: the composite score is the mean
  over scored tests with at most a 30% haircut for missing weight, so a sparse
  name still gets a comparable-looking score.
- `tools/scoring.py:814-850` (`_value_quality_test`): the "Value + Quality"
  test needs only **3 of its 6** checks to be computable; a partnership missing
  Ohlson O, F-score and earnings yield can still earn 1 or 2 points on the
  other three. That is a test point a thin-data partnership should not receive.

### Already in the whole-market file (the filter is leaky)

11 partnership names pass the Yahoo name filter because the short name is
truncated or drops "LP" (`is_partnership_entity`, `android_scanner_app.py:220-227`;
skip at `:2050`; caption at `:6927` says "Excludes K-1 Partnerships"):

| Ticker | Name in `whole_market_scan.csv.gz` | Passed / scored | Composite | Bucket / Status |
|---|---|---|---|---:|---|
| EPD | Enterprise Products Partners L. | 12 / 14 | 70.1 | Core Quality / Wait (20% dip still needed) |
| PAA | Plains All American Pipeline, L | 8 / 14 | 52.7 | Tactical / Cyclical / Tactical (no buy zone) |
| KRP | Kimbell Royalty Partners | 8 / 14 | 53.0 | Tactical / Cyclical / Tactical (no buy zone) |
| RSTRF | Restaurant Brands International | 11 / 15 | 31.4 | Tactical / Cyclical / Cheap, but not Core Quality |
| GHI | Greystone Housing Impact Invest | 2 / 10 | 8.8 | Tactical / Cyclical / Cheap, but not Core Quality |
| NEN | New England Realty Associates L | 3 / 7 | 16.3 | Tactical / Cyclical / Low Data (7/16 tests) |
| BNO | United States Brent Oil Fund, L | 2 / 2 | 75.0 | Tactical / Cyclical / Low Data (2/16 tests) |
| USO | United States Oil Fund | 2 / 2 | 75.0 | Tactical / Cyclical / Low Data (2/16 tests) |
| USL | United States 12 Month Oil | 2 / 2 | 75.0 | Tactical / Cyclical / Low Data (2/16 tests) |
| UNG | United States Natural Gas Fund | 1 / 2 | 33.3 | Tactical / Cyclical / Low Data (2/16 tests) |
| UNL | United States 12 Month Natural | 1 / 2 | 33.3 | Tactical / Cyclical / Low Data (2/16 tests) |

- EPD ranks **313 of 5,489** multi-test winners; RSTRF 808, KRP 1,642, PAA
  1,644. BNO, USO and USL rank about 4,624 with only **2 of 16 tests scored**
  and a composite of 75.0.
- EPD has blank Ohlson O and Altman Z, but scored 14 tests and is labelled
  `Core Quality`. If the same row were in the index scan it would pass the
  low-data gate and could enter the alert pool.
- `reports/whole_market.md:7` and `tools/whole_market.py:352-354` still say a
  missing name is "a partnership the scan skips"; after this, that sentence is
  not true in either direction.

## 5. What must be true before partnerships are added (rule for the owner)

1. **Keep them out of the frozen mix and its forward record.** They are not in
   the research panel, and the frozen mix needs all four signals. Do not add
   partnership names to `panel*.csv`, and do not score partnerships into the
   frozen-mix forward record. A partnership version would be a new method on a
   new universe, with its own record and a clear label. The freeze in
   `reports/decisions.md` also says no new search on this 2010-2025 panel.
2. **Keep the alert forward record separate.** Until a partnership rule is
   approved and its record is set up, partnerships must not enter
   `cache/scan_log.csv`, `reports/alerts.md`, the same-day benchmark, or
   `data/investor_forward.csv`. If they are later allowed in the scan, tag them
   with `entity_type` (corporation / partnership / fund-trust) and keep a
   separate log and benchmark, or exclude them from `Core Quality` and buy
   alerts.
3. **Tag every name and gate every test by applicability, not by 16.** Add an
   entity-type field. For each test, define its required inputs and whether
   they are meaningful for a partnership. A not-applicable or missing input
   must be **blank** (null), not 0 and not 1: excluded from both the numerator
   and the denominator. Report "passed N of M applicable tests" and never
   "of 16" for a partnership. Require the same minimum evidence (9 scored
   tests, 8 for financials) for multi-test winners and leader lists, so a
   2-of-2 fund cannot be a "multi-test winner".
4. **No corporate tests on partnership inputs that do not exist or mean
   something else.** Example: "Value + Quality" can score on 3 of 6 checks
   (`scoring.py:814-850`); either require all inputs that matter or mark the
   test not applicable. Partnership-specific measures (distribution cover,
   leverage, etc.) are new tests with new names; do not add them to the 16
   corporate tests or to the frozen four-signal mix.
5. **Fix the leak before any addition decision.** EPD, PAA, KRP, RSTRF, GHI,
   NEN, BNO, USO, USL, UNG and UNL are already in the saved whole-market scan
   and the "Excludes K-1 Partnerships" caption is wrong. Either remove them
   from the file (keep the current filter) or tag them and apply the
   applicability gate above. Also fix the truncation blind spot in
   `is_partnership_entity`: Yahoo short names like "Enterprise Products
   Partners L." and "United States Oil Fund" do not match the LP pattern.
6. **Captions and reports must change with the rule.** `android_scanner_app.py:6927`
   (header caption), `:7598` (progress text), `:7064` (error text),
   `reports/whole_market.md:7` (`tools/whole_market.py:352-354`), and
   `reports/record.md` / `reports/alerts.md` wording about what the forward
   record scores. Right now `record.md` says the forward record is the frozen
   four-signal mix, but `score_alerts.py` records the 16-test Core Quality buy
   alerts. Fix that sentence or build the missing frozen-mix log before
   quoting it as the frozen method's forward record.
7. **Licence and scope check** before any public display of partnership rows
   (the same personal-use limit noted in `reports/data_sources_hunt.md`).

## Files read (no edits)

- `reports/decisions.md`, `reports/preset_methods.md`, `reports/robustness.md`,
  `reports/record.md`, `reports/alerts.md`, `reports/investor_forward.md`,
  `reports/out_of_universe.md`, `reports/missing_reasons.md`,
  `reports/whole_market.md`, `reports/data_check.md`
- `tools/build_panel.py`, `tools/method_search.py`, `tools/factor_lab.py`,
  `tools/signals.py`, `tools/custom_backtest.py`, `tools/score_alerts.py`,
  `tools/scoring.py`, `tools/whole_market.py`, `tools/scan_archive.py`,
  `tools/record_report.py`, `tools/investor_forward.py`, `tools/method_ui.py`,
  `tools/data_check.py`
- `android_scanner_app.py`, `.github/workflows/scheduled_scan.yml`,
  `.github/workflows/whole_market_scan.yml`
- `data/panel.csv`, `data/panel_mid.csv`, `data/panel_sp600.csv`,
  `data/whole_market_scan.csv.gz`, `data/wide_screen.csv`, `data/sectors.csv`,
  `sp500_membership.csv`, `data/sp400_membership.csv`,
  `data/sp600_membership.csv`, `cache/scan_log.csv`, `cache/scans/*.csv.gz`,
  `data/figures.json`, `reports/factor_lab.csv`
