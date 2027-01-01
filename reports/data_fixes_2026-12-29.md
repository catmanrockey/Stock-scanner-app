# Data fixes — 2026-12-29

No frozen score, weight, rank, bucket, buy-zone rule, alert, `reports/decisions.md`
or app rule changed. Research data and tools only.

## 1. Forward-test prices

All 37 picks in the 2026-12-29 cohort now use the saved daily close on
2026-12-29. The 9 files that ended 2026-12-11 were refreshed earlier. The other
28 files ended 2026-12-23; 3 new rows (12-24, 12-28, 12-29) were appended to
each from Yahoo Finance adjusted closes. Old rows were kept unchanged.

`reports/buyzone_research/buyzone_forward_test.md` has 37 pick rows, each with
scan price, daily close used and close date (all 2026-12-29). No horizon is
finished; the first 3-month read is 2027-03-29.

## 2. Whole-market scan: XOM row and universe count

- Re-audited XOM under CIK 34088 (the operating company), using the fixed
  `data/wide_screen.csv` CIK. The new row has price $162.84, composite score
  67.3, status `Wait (23% dip still needed)`, latest filing 2026-08-03.
- The old XOM row lived in slice part 11 and was re-added to part 5 because
  the wide list grew. `tools/whole_market.py` now removes a re-added ticker
  from all other slice parts, so a stale copy cannot override it in a merge.
- Merged the parts with `tools/whole_market.py --merge`: 6,540 names audited
  from a wide list of 6,629 (89 missing), 3,267 corporations with enough data,
  18 in the buy zone. `data/whole_market/status.json` and
  `reports/whole_market.md` were rebuilt.

## 3. S&P 600 rows: HLX and INDV

- **HLX to HOS.** SEC submissions for CIK 866829 show the former name Helix
  Energy Solutions Group, Inc. (to 2026-08-31) and current name Hornbeck
  Offshore Services, Inc., ticker HOS. Yahoo has no HLX data and HOS trades.
  The active row in `data/sp600_membership.csv` now says `HOS`, name `Hornbeck
  Offshore Services, Inc.`, CIK 866829. `data/ticker_changes.csv` records
  HLX to HOS on 2026-08-31, and `cache/daily_HOS.csv` holds the saved Yahoo
  history (2009-01-02 to 2026-12-29, 4,525 rows).
- **INDV removed.** SEC submissions for CIK 1625297 show the former names
  INDIVIOR PLC and Indivior Pharmaceuticals, Inc., and current name Supernus,
  Inc., ticker SUPN. The current Wikipedia S&P 600 list has SUPN and no INDV.
  Two active rows cannot share one CIK, so the `INDV` row was removed. The
  saved membership file now has 602 rows.
- `tools/fetch_sp600.py` now uses the SEC current ticker and title when the
  page keeps an old ticker but the CIK matches a current SEC ticker. A test
  write to a temporary file gave 603 rows, HOS present, HLX and INDV absent.
- `data/sp600_membership_pit.csv` was left unchanged: its SUPN spell keeps
  CIK 1356576 for Supernus history, and its open HLX spell keeps CIK 866829.
  The HLX price lookup uses the new ticker map only for the series; panel
  years 2011-2025 are before the 2026 rename.

## 4. `panel_sp600.csv` rebuild

Rebuilt with `python tools/build_panel.py --members data/sp600_membership_pit.csv
--out /tmp/panel_sp600_new.csv --facts hf`, then compared and copied to
`data/panel_sp600.csv`.

| Item | Old | New |
| --- | ---: | ---: |
| Rows | 3,265 | 3,246 |
| Tickers | 414 | 420 |
| Years | 2011-2025 | 2011-2025 |

- Added tickers: ELY, HLX (1 row, 2016), HZO, LXP, MPW, RRGB, TISI, UCBI.
- Dropped tickers: HOMB, TRUP.
- 3,185 common ticker-year rows have the same 12-month forward return (no
  change above 0.005); 0 duplicate ticker-year rows.
- HLX now has one row; SUPN keeps 11 rows. The build dropped 2 rows with an
  unusable balance sheet (NOG 2016, SHEN 2022).
- Ey values are filled for 2,322 rows, down from 3,106, because the offline
  `--facts hf` layer fills fewer earnings-yield inputs than the old frames
  fallback. Other fields are close; `shares_as_filed` is on every row.
- Existing backtest reports that quoted the old 3,265-row panel are
  historical and were not rewritten.

## 5. Checks

| Check | Result |
| --- | --- |
| `tools/whole_market.py --check` | PASS |
| `tools/whole_market.py --merge` | 6,540 of 6,629; XOM CIK 34088 |
| `tools/buyzone_forward_test.py --check` | PASS |
| `tools/buyzone_forward_test.py --score` | 1 cohort, 0 finished horizons; 37 pick rows with close date |
| `tools/fetch_sp600.py` test write | 603 rows; HOS present; no HLX or INDV |
| `tools/source_coverage.py --check` | PASS before panel copy; 1,475 Yahoo names |
| `tools/data_check.py` | PASS: 0 fail, 2 known warnings |

## 6. Not changed / limits

- No frozen score, weight, rank, bucket, buy-zone rule, alert or decision changed.
- The saved S&P 600 current list still differs from the live Wikipedia list on
  9 other names (not the HLX/INDV review). They were left as they were.
- `data/whole_market/parts` still holds slices saved 2026-12-26 except the
  re-audited XOM row and updated counts; the next normal whole-market scan
  will refresh all parts.

## 7. Audit pass (same day)

Every tool self-check, the full data check and independent recomputations were
run. These bugs were fixed:

- **Forward cohort scores.** The 2026-12-29 cohort was rebuilt from the corrected
  whole-market scan after the XOM re-audit. Same 503 active members, 502 in scan,
  252 scored, 51 top quintile and 37 picks; scores moved by 0.1 or less. The log,
  benchmarks and report now match a fresh recompute from the saved scan.
- **Whole-market slice counts.** `tools/whole_market.py` now keeps a slice's
  `total` and `done` in step when a name is added or moves between slices. The XOM
  move left `meta_05` at 552/552 (audited 550 + failed 2) and `meta_11` at
  549/549 (audited 544 + failed 5). Status and `reports/whole_market.md` now split
  the 89 missing names into 71 failed and 18 not yet tried (added to the wide list
  after the slices ran). `tools/data_check.py` now checks those counts add up.
- **SUPN price spike and S&P 600 panel.** `cache/daily_SUPN.csv` held two bad rows
  (2022-11-23 and 2022-11-25, close $3.13 against ~$20 neighbours). They were
  removed and `data/panel_sp600.csv` was rebuilt. It still has 3,246 rows and 420
  names, with 0 duplicate rows. Only SUPN 2023 changed: vol 5.82 to 0.45 and
  max_ret 1.24 to 0.11; fwd and every other row are identical.
- **S&P 600 panel checks added.** `tools/data_check.py` now checks duplicate rows,
  share range, signal ranges/bands, 12-month windows, forward returns and a sampled
  recompute from the price files (`panel x3` rows). It also runs the entity-type
  self-test. The new check shows PEG filled on 47% of S&P 600 rows (a WARN; the
  offline facts layer is thinner for small caps).
- **Ticker "NA" (Nano Labs).** The saved scan keeps the real Nasdaq ticker NA, but
  several readers turned it into NaN: app scan/sell logs, saved-scan open and log
  restore, price/short/insider date index, score-alert logs, archived-scan evidence
  merge, buy-zone forward/scorecard/lab/eval readers, framework_check,
  fetch_news_archive, fetch_13f_history, market_signals, investor_forward,
  refresh_small_prices and wide_screen. These now read with
  `keep_default_na=False, na_values=[""]` where a ticker column can hold "NA".
- **Buy label and bucket.** `tools/quality_status.py` now downgrades an old
  IN BUY ZONE row in a valid non-Core bucket to `Wait (not Core Quality)`. New buys
  already needed Core Quality; saved rows now get the same guard. Current 18 buys
  are all Core Quality, so no saved status changed.
- **Score-alert version order.** Versions are sorted by their numbers, so
  16T-2026.10 sorts after 16T-2026.5 (was text order).
- **Bad saved dates.** The app's data-as-of line now marks an unreadable saved date
  or month as old/unknown instead of treating it as 0 days/months old.
- **Missing dividend data.** `calculate_shareholder_yield` keeps its numeric scan
  value (buybacks only) but no longer calls it a full total or a rating when
  dividend data is missing; the summary says "before dividends".
- **Dip group above the 52-week high.** `tools/buyzone_scorecard.py` now puts such
  a row in `not a dip (<15%)` instead of `missing price data`.
- **Flat-price RSI.** `tools/safe_buy_eval.py` returns 50 for a flat series (was 0,
  which read as maximally oversold) and ranks its snapshot proxies only inside
  corporation rows, as the panel rules do. This changes the snapshot counts if
  `--run` is executed again (the old report `worker_validation.md` used all rows).
- **Smaller guards.** `tools/fetch_sp600.py` normalises a float CIK before lookup;
  `tools/wide_screen.py` rejects `nan`/`inf` in numeric cells and keeps ticker NA.
- **App checks.** `tools/render_check.py` draws the cold page (913 draws, 22 tabs)
  and a saved scan (2,097 draws, 57 tabs); the full data check includes it.

## 8. Open data risks found but not changed

These were the open risks after the first pass; all five were fixed in the
second pass (section 10), and the panels, record and figures were regenerated
from the corrected data.

- `cache/split_factors.parquet` is missing the CMG 50-for-1 split (June 2024), so
  CMG 2011-2024 rows in `data/panel.csv` have a market cap about 50x too small
  (ey 112-146%, bm 2-9). About 129 split spans across 115 tickers also hold
  0.001-type factors from corporate actions that are not splits (for example DOV,
  GPC, HBAN, FLIR, COP); a few early-year rows show ey 169-200%.
- `data/panel.csv` share counts repeat across adjacent years on 4,585 of 6,823 rows
  (`shares_chg == 0`), so low-share-issuance and the Piotroski share check are
  mostly constant. Source: `tools/facts_sources.py` annual share selection.
- `tools/build_panel_mid.py` adjusts share counts at the panel date (1 July)
  instead of the share-count period end (36 mid-cap rows differ);
  `tools/sensitivity.py` does the same for its size floors (65 large-cap rows
  differ) and uses the first price on/after 1 July instead of on/before.
- `cache/daily_SUPN.csv` still has many repeated closes from the vendor (26% of
  days). Only the corrupt $3.13 spike was removed; the panel keeps SUPN with the
  remaining stale closes.

## 9. Final check loop

The full `tools/data_check.py` plus the tool self-checks, the independent
forward-test recompute and the whole-market count reconciliation were run five
times in a row (2026-12-29 23:42 UTC to 2026-12-30 00:05 UTC). All five runs passed
with 0 fail. The 3 warnings in every run are the same known ones: prices x2 (181 of
183 doubled names compared), panel coverage 86%, and the new S&P 600 PEG fill
rate 47%.

The live app was opened in the preview browser on 2026-12-29 after starting
Streamlit with `--server.enableCORS false --server.enableXsrfProtection false`
(needed for the preview host WebSocket). The page loaded fully: title "Stock
Genie", sidebar and main sections, saved scan data dates, and "Saved scans"
present, with no browser console errors.

## 10. Second pass (2026-12-30): split factors, shares, mid panel, sensitivity, SUPN

No frozen score, weight, rank, bucket, buy-zone rule, alert, `reports/decisions.md`
or app rule changed. The panels, research reports, record and figures were
rebuilt from the corrected data.

### 10.1 Split factors

`tools/fetch_splits.py` now builds each span from price-source evidence instead of
the old ZipLime inference. The sources are:

| Source | Rows | What it reads |
| --- | ---: | --- |
| daily close/adjClose step | 1,239 | daily files with both columns; the file's own ratio step |
| Yahoo chart splits | 794 | `cache/yahoo_splits.json`, checked against the file |
| Tiingo splitFactor | 348 | Tiingo `splitFactor != 1` |
| Wiki close/adjClose step | 226 | wiki files; ratio steps only |
| override | 9 | `data/split_overrides.csv` |
| unknown | 116 | no price evidence; factor left NaN |

The table has 2,506 rows for 2,053 tickers and 2,028 CIKs: 315 tickers with a
real factor after 2009, 1,622 unchanged, 116 unknown. Spans are contiguous and
end at 1.0. Known checks: CMG 50 before 2024-06-26; VFC 4.248 before 2013-12-23
and 1.062 before 2019-05-23; AAPL 28 / 4; KO 2; MCHP 2; COP 1.311791; IVT 0.1;
CHK 0.005 (its 2020 reverse split); SUPN 1.28881 before 2026-11-03.

Events are dropped when the daily file covers the date and is not adjusted for
them (CYN, SAFE, SPWR, VTOL, EXPE, and the DHR 2016 event); the old 0.001-type
noise factors are gone. `tools/shares_basis.py --check` passes 14 of 14 cases,
1,955 span tables are well formed with 0 malformed, and 270 split boundaries
checked against the price files show 0 jumps of 1.5x or more.

### 10.2 Share counts and share changes

- The 10-K cover row is chosen for its own fiscal year (cover date from 10 days
  before to 100 days after the year end), with a one-year typo repair when the
  filing date is in the normal 10-K window (CMG FY2016 stored its cover date as
  2016-01-31 but filed 2017-02-07). This removes the adjacent-year repeat.
- `_fiscal_end` now takes the later of the qualifying year ends. A January year
  end no longer makes VFC FY2015 read FY2014's restated weighted count
  (VFC 2014-2016 shares are now 427.9m, 432.6m and 424.5m, not a repeated count).
- `build_panel.py` adjusts both current and prior share counts at each row's
  share date before `shares_chg` and the F-score share test, keeps the raw count
  in `shares_as_filed` on a `split_adjusted` basis, and writes `shares_date`.
- `shares_chg == 0` fell from 4,585 of 6,823 rows (67%) to 0.37% of the S&P 500
  panel, 2.55% of the mid panel and 1.57% of the S&P 600 panel. Every row has a
  share date on or before its panel date.
- CMG 2011-2024 book/market is now 0.04-0.18 (was 1.8-9.2) and earnings yield is
  0.7-2.5% where filled (was 112-146%), from the 50-for-1 factor. CMG 2017
  shares are 28,772,830, not the 35,833,000 wide-table fallback.

The S&P 500 panel has 6,772 rows and 663 names (old 6,824 / 664); the S&P 600 has
3,240 rows and 420 names (old 3,246 / 420); 0 duplicate ticker-year rows in all
three panels. The 58 removed S&P 500 rows are old rows that no longer pass: V's
15 rows repeated one 2010 stale count of 469,280,842; TROW, D, SRE, MDLZ and HUM
rows before their membership start dates are gone; PRU has 3 years with no
current share count; DISCK's old shell CIK no longer supplies a count. The 6
removed S&P 600 rows are BANC 2021-2023 and UNF 2015-2017. Six 2010 rows for RRC,
SLM, UNM, WU, XRAY and XRX now enter the large panel.

### 10.3 Mid panel and sensitivity

`tools/build_panel_mid.py` is now a thin wrapper over
`tools/build_panel.py --facts hf --members data/sp400_membership.csv --out
data/panel_mid.csv` (its `--check` passes 16 of 16). `data/panel_mid.csv` has
4,125 rows and 639 names over 2012-2025 (old 2,700 / 472), with `facts_source`,
`shares_as_filed`, `shares_basis` and `shares_date` on every row, 0 duplicate
rows and 3% zero `shares_chg`.

`tools/sensitivity.py` now takes the last price on or before the cut date and
uses each row's `shares_date` for the split factor. 0 rows have no market cap,
so the $500m floor keeps all 6,772 rows and the $2bn floor keeps 6,755 rows.

### 10.4 SUPN clean price file

`cache/daily_SUPN.csv` was rebuilt from TwelveData clean prices plus EODHD cash
dividends (2015-09-17, 2016-06-16, and the 2026-11-03 special dividend of 8.13).
It has 3,006 rows from 2014-12-29 to 2026-12-10, 26 normal repeated closes, and
a largest daily adjusted move of 31.6% (2019-11-06); no stale repeats remain.
The 2026-11-03 special dividend gives a 1.28881 price factor before that date.

### 10.5 Checks

The report chain ran in the workflow order (panel reasons, membership bias,
survivorship, three factor-lab panels, joint test, robustness, sector test,
factor check, sell rules, preset methods, PIT check, record report, sensitivity,
cross-universe, figures, source coverage, data check) with every step exit 0.
`data_check.py` reports 0 fail and 3 known warnings: `prices x2` (181 of 183
doubled names compared), `panel` coverage 85% (6,772 of 7,923 member-years),
and `panel x3` thin PEG 48%. New checks pass: split spot cases, SUPN daily file,
share dates and zero `shares_chg` rates for all three panels, and the shares
basis self-test. The three universes have 3 of 14 published configurations
positive everywhere; the record now covers 6,772 company-years.

## 11. Final check loop (second pass)

The full `tools/data_check.py` plus the tool self-checks, the independent
forward-test recompute and the whole-market count reconciliation were run five
times in a row (2026-12-30 01:43 UTC to 02:02 UTC). One run was cut short by a
runner restart and was run again from the start. All five complete runs ended
`result=PASS`:

- `tools/data_check.py`: 0 fail, 3 warn (the same known warnings in each run:
  `prices x2` 181 of 183 names compared, `panel x3` thin PEG 48%, `panel`
  coverage 85%).
- 11 extra tool self-checks: all exit 0.
- `/tmp/audit_forward.py`: `ERRORS: 0` (503 active members, 502 in scan, 252
  scored, 51 top quintile, 37 picks).
- Whole-market reconciliation: PASS (audited 6,540, failed 71, unattempted 18,
  universe 6,629).

No FAIL line is in `reports/data_check.md`.

## 12. Third pass (2026-12-30)

No frozen score, weight, rank, bucket, buy-zone rule, alert, `reports/decisions.md`
or app rule changed. Research data, tools and reports only.

### 12.1 Split table

- `tools/fetch_splits.py`: in daily Yahoo files that hold both `close` and
  `adjClose`, the ratio has no step at a split, so the old table missed forward
  splits inside the file. Yahoo split events inside the file range are now
  added only when the factor is 0.01 to 100, no adjusted move of 50% or more
  lies within 5 trading days of the date (`_drop_local_jumps`; this drops the
  TGTX event after a halt and the ALLY 310:1 event at its IPO), and no existing
  price step is within 5 days.
- Rebuilt `cache/split_factors.parquet`: 2,803 rows, 502 tickers with a split
  after 2009, 1,437 with none, 114 unknown; 2,027 CIKs; sources price_step
  1,534, yahoo_splits 794, tiingo_splitFactor 352, overrides 9. 209 tickers
  changed against the old table. SCOR's 1:20 reverse split on 2023-12-20 (factor
  0.05 before that date) turns its 2012-2014 book/market from 0.017/0.011/0.008
  to 0.34/0.22/0.15. The only factor outside 0.001-200 is MI 0.00025 (Tiingo,
  already there before this pass).
- `shares_basis.py --check` passes 14 of 14 cases; `data_check.py` now also
  checks SCOR before 2023 (factor 0.05).

### 12.2 Share counts

- `tools/facts_sources.py`: `_power_scale` rescales by 10/100/1000 only when
  the ratio to the reference is within 25% of that power. `_share_choice` keeps
  the cover count when the weighted count is 50x or more away (HAFC 2012/2013,
  AX FY2013-15), and rescales a cover count far above the weighted count only
  when the wide table has a usable weighted count (DIOD 2012-14, NSP 2013).
- New `data/share_overrides.csv`, applied in `annual_facts` only when the
  row's date is on or before the cut: CBSH FY2018 110,901,627 (cover
  2019-02-14), FOUR FY2024 67,777,180 Class A (cover 2025-02-12), HQY FY2014
  55,065,470 (cover 2015-03-10), HMN FY2016 40,339,323 (cover 2017-02-15).
  Every value comes from the SEC filing cover tag and has a note in the file.
- Removed the automatic median power-of-ten rescale in `_wide_shares`. It was
  not safe: OPCH's share count truly grew about 9x after its 2019 merger, and
  the median rule divided its 2022-2024 counts by 10 (17,985,500 instead of
  179,925,915). The split-adjusted comparison is kept, so MA's 125M pre-split
  count stays 125M. `facts_sources.py --selfcheck` passes.
- `data_check.py` has a new `shares` check: no share count is within 10% of
  10x, 100x or 1,000x the company's own split-adjusted median with three or
  more years. A company that really grew 10x in a merger is not flagged (XPO).
  The check passes with 0 outliers.

### 12.3 Prices and membership

- SUNE in `data/sp400_membership.csv` had CIK 22701 (SUNation), and
  `cache/daily_SUNE.csv` was SUNation's price history on a reused Yahoo symbol.
  CIK is now 945436 (SunEdison, formerly MEMC), and the price file is removed.
  SUNE 2012-2014 rows leave `panel_mid.csv`.
- Added Tiingo price files `cache/tiingo2_ACA.csv` (2,006 rows),
  `cache/tiingo2_ITGR.csv` (4,244 rows) and `cache/tiingo2_RAMP.csv` (2,074
  rows); the Yahoo chart endpoint returned an empty history for all three.

### 12.4 Panels

All three panels were rebuilt with `--facts hf` after the split, share and price
changes:

| Panel | Rows | Names | Duplicate rows | Change against the old panel |
|---|---|---|---|---|
| S&P 500 (`data/panel.csv`) | 6,772 | 663 | 0 | 2 cells: `shares_chg` AIG 2010, CMG 2025 |
| S&P 400 (`data/panel_mid.csv`) | 4,123 | 639 | 0 | 66 tickers, +1 row (RAMP 2021), -3 (SUNE 2012-14) |
| S&P 600 (`data/panel_sp600.csv`) | 3,265 | 423 | 0 | 74 tickers, +25 rows (ACA 2019-25, ITGR 2012-24, RAMP 2021-25), 0 dropped |

Spot values after the rebuild: DIOD 2012-14 45.46M/46.02M/46.70M (were
45.46B/46.02B/46.70B), HAFC 2013 31,584,193 (was 31.48B), NSP 2013 25,679,598
(was 25.68B), AX 2014-16 13,785,062/14,494,443/15,640,845 (were 12.76B/14.04B/
14.98B), CBSH 2019 110,901,627, FOUR 2025 67,777,180, HQY 2015 55,065,470,
HMN 2017 40,339,323, SCOR 2012 book/market 0.34, OPCH 2022-24 shares
179.9M/182.0M/174.6M. The minimum book/market rose from 1.7e-6 to 1.8e-3 in
the S&P 400 and from 5.1e-4 to 3.3e-3 in the S&P 600.
`build_panel.py --check` passes 18 of 18 cases and `build_panel_mid.py --check`
passes 16 of 16.

### 12.5 Code and reports

- App: an unreadable scan or 13F date shows as old (not fresh), `_days_since`
  catches a bad date type, and the Historical Scan Snapshot shows parseable
  dates and says "unknown" when the age is unknown.
- Ticker "NA" (Nano Labs) stays a ticker, not NaN, in `facts_fallback.py`,
  `wide_screen.py`, `scan_diff.py`, `replay_scan.py`, `investor_forward.py`,
  `buyzone_forward_test.py`, `scan_archive.py` and `paper_ledger.py` (reads use
  `keep_default_na=False, na_values=[""]`).
- Scoring versions compare as numbers in `scan_diff.py` and `paper_ledger.py`,
  so 2026.10 sorts after 2026.5.
- `tools/sensitivity.py` and `tools/survivorship.py` count a delisted name by
  company: the member must be in the index on 1 July, its spell must end before
  the next 1 July and not be open, and it counts as missing only when neither
  its ticker nor any ticker with the same CIK has a panel row for that year
  (UA/UAA; TYC/JCI after the 2016 merger). Result: 271 missing exit-years
  across 271 names; sensitivity's no-row count is 110 names, 4 of them never
  left a sample window (ERIE, SKYD, STZ, TSN). The two reports agree.
- `tools/factor_lab.py` uses the right panel name (S&P MidCap 400, S&P 600)
  and year labels (2012-17/2018-25 for the 400, 2011-17/2018-25 for the 600);
  `sector_test.py` prints the 0.34-point gap that its rounded table shows;
  `factor_check.py` says the yearly mean is arithmetic.
- Stale report banners: `out_of_universe.md` (6,772/663 and 4,123/639),
  `adoption.md` (points to `record.md` for current counts), `membership_check.md`
  (602 names in `data/sp600_membership.csv`).

### 12.6 Report chain

The chain ran in the workflow order (panel reasons, membership bias,
survivorship, three factor-lab panels, joint test, robustness, sector test,
factor check, sell rules, preset methods, PIT check, record report, sensitivity,
cross-universe, figures, source coverage, data check); every step exited 0.
`data_check.py` reports 0 fail and the same 3 known warnings (`prices x2` 181 of
183 compared, `panel x3` thin PEG 48%, `panel` coverage 85% = 6,772 of 7,923
member-years). New checks pass: SCOR split factor, share scale outlier scan,
share dates and zero `shares_chg` rates for all three panels. The record now
covers 6,772 company-years: the frozen mix spreads +2.1 pts a year on the S&P
500 (7/16 years), -0.8 pts on the S&P 400 and +1.3 pts on the S&P 600;
cross-universe has 0 of 14 published configurations positive on all three
universes.

### 12.7 Final check loop (third pass)

The full `tools/data_check.py` plus 11 extra tool self-checks, the independent
forward-test recompute and the whole-market count reconciliation ran five times
in a row (2026-12-30 21:54 UTC to 22:11 UTC). All five runs ended `result=PASS`:

- `tools/data_check.py`: 0 fail, 3 warn (the same known warnings in each run:
  `prices x2` 181 of 183 names compared, `panel x3` thin PEG 48%, `panel`
  coverage 85% = 6,772 of 7,923 member-years). The new `shares` check and the
  SCOR split spot case pass.
- 11 extra tool self-checks: all exit 0 in each run (`scan_diff --selftest`,
  `paper_ledger --check`, `scan_archive --check`, `buyzone_scorecard --check`,
  `buyzone_lab --check`, `safe_buy_eval --check`, `buyzone_forward_test --check`,
  `facts_fallback --plan`, `fetch_splits --check`, `industry_rank --check`,
  `short_interest_test --check`).
- Independent forward recompute: `ERRORS: 0` (503 active members, 502 in scan,
  252 scored, 51 top quintile, 37 picks).
- Whole-market reconciliation: PASS (slices, flatten, dedupe merge, status,
  empty merge keeps old).

No FAIL line is in `reports/data_check.md`.

## 13. Fourth pass (2027-01-01): sync with main, RTX spin-off and clean runs

No frozen score, weight, rank, bucket, buy-zone rule, alert, `reports/decisions.md`
or app rule changed. The nightly bot commits on `main` (Twelve Data prices,
Tiingo prices, market data, the whole-market deep scan and the nightly check)
were merged into the chat branch.

### 13.1 RTX price history

Yahoo records the 2020-04-03 Otis/Carrier spin-off as a 1.589 "stock split" and
its adjusted close falls 7.8% that day. The official closing prices (UTX on
2020-04-02 $86.01; RTX $49.93, CARR $16.92 and OTIS $47.32 on 2020-04-03, with
1 CARR and 0.5 OTIS per UTX share) give a +5.2% total return; Tiingo's adjusted
close gives the same +5.2%. `cache/daily_RTX.csv` was rescaled before
2020-04-03 by 0.8766932 so the daily return matches that total return. Other
daily returns are unchanged.

- RTX monthly return correlation against Tiingo rose from 0.987 to 0.99996.
- `data/panel.csv` was rebuilt: 6,772 rows and 663 names, 0 duplicate rows.
- RTX 2019 forward return changed from -23.6% to -12.9% (Tiingo gives -12.9%).
  RTX 2010-2019 book/market and earnings yield moved with the adjusted price.
- Other panel rows moved by at most 0.0002% in forward return because the
  merged nightly commits refreshed the daily price files. AIG 2010
  `shares_chg` now follows the committed facts layer (-8.5%).
- The report chain was rerun in workflow order after the rebuild (19 steps, all
exit 0). `reports/record.md` still covers 6,772 company-years; the frozen mix
spreads +2.1 pts a year on the S&P 500 (-0.8 on the S&P 400).

### 13.2 Checks and stale reports

- **False FAIL in the nightly GitHub check.** `data_check.py` imports the app,
  whose cold-cache guard started a background `warm_cache.py --fill`. On a
  fresh GitHub checkout that added one filing mid-check, so the source check
  failed with "SEC company facts: 1, expected at least 50". The app now skips
  the background fill when `SEC_CACHE_NO_FILL=1`, and `data_check.py` sets that
  variable before it imports the app. Locally the 2,011 cached filings are
  checked as before.
- **Factor month warning.** The live Kenneth French file dated 2026-12-08 ends
  at 2026-10 (a two-month publication lag), so `data/factors.csv` holds the
  newest published month. `data_check.py` now warns only when the file is more
  than two months behind the last finished month.
- **Missing-name classification.** The new whole-market scan closed 18 of the
  89 missing names, leaving 71. The classification CSV and report were rebuilt
  from the current scan (71 tickers: 33 secondary lines, 21 operating,
  6 pending, 5 REITs, 3 funds, 3 SPAC/warrant lines). The self-check no longer
  requires 73 fixed rows; it requires a non-empty, internally consistent list.
- **Known warnings (3).** `prices x2` 229 of 231 doubled names compared (172
  agree within 5 points every year), `panel x3` thin PEG 48%, and `panel`
  coverage 85% (6,772 of 7,923 member-years). No FAIL line is in
  `reports/data_check.md`.

### 13.3 Three clean runs

The full check suite ran three times in a row (2027-01-01 16:27 to 16:46 UTC).
Each run did: compileall for tools, scratch and the app; every tool `--check`
(67 tools); five extra checks (`scan_diff --selftest`, `facts_sources
--selfcheck`, `fill_ciks --selfcheck`, `facts_fallback --plan`, `entity_type
--self-test`); `framework_check --check`; `render_check.py` (cold page and saved
scan); and `tools/data_check.py`.

All three runs ended `RESULT=CLEAN`: compile PASS, 67 of 67 tool checks exit 0,
all five extra checks exit 0, framework PASS, render PASS, and `data_check`
113 pass, 3 warn, 0 fail. The app was not opened in a browser.
