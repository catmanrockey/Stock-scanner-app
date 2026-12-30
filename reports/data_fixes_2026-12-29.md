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

These are real data issues in older saved research files. They were left as they
are because `data/panel.csv` and `data/panel_mid.csv` feed the frozen record
(`reports/record.md`, `reports/factor_lab.csv`, `data/figures.json`); correcting
them needs a rebuild and a decision to regenerate those published numbers.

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
