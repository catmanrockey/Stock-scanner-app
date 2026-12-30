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
