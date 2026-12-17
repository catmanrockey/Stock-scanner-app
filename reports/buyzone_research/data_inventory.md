# Data inventory for a 20-year buy-zone study

Read-only audit, 2026-12-16. Source: `scratch/buyzone_inventory.py`.

## Bottom line

- **A true 20-year price study is not possible with the saved data.** No ticker has a full 2005-2025 daily or Tiingo series. Only 4 daily files have a 20-year span, and only 10 daily files start before 2005.
- **A 15-year study is possible for a subset.** 517 tickers have full 2010-2025 daily/Tiingo history. 1,263 have full 2015-2025 history.
- **The saved 2010-2025 panel cannot backtest the app's buy-zone rule directly.** It has annual factor signals and 1-year forward returns, but no price, fair value, safe buy, analyst target, quality score or buy-zone status.
- **The current scan has only one snapshot.** It has 24 `IN BUY ZONE` rows and 337 rows with a safe buy. The snapshot ledger has only 2 dates.
- **The 2-year wide price file covers many names, not 20 years.** `wide_prices.parquet` has 6,269 tickers from 2024-11-19 to 2026-12-15.
- **Delisted names are only partly covered.** Closed S&P 500 names with long price history: 331 of 378 (before-snapshot list; 318 of 358 on the shorter list). Closed S&P 400: 366 of 580. Closed S&P 600: 242 of 1,099.

## Price history

| Data | Files | Rows | Tickers | Date range | Verdict |
|---|---:|---:|---:|---|---|
| `cache/daily_*.csv` | 1,472 | 5,372,018 | 1,472 | 1968-10-07 to 2026-12-11 | Long history for some names, but not 20 years for most |
| `cache/tiingo2_*.csv` | 475 | 1,496,716 | 475 | 2010-01-04 to 2026-12-11 | About 16 years at most; no 20-year series |
| `data/wide_prices.parquet` | 1 | 2,254,577 | 6,269 | 2024-11-19 to 2026-12-15 | About 2 years; current cross-section only |

### Daily files (`cache/daily_*.csv`)

- 971 files have `date,close,adjClose`. 501 files have `date,adjClose` only.
- **No open, high, low or volume.** This limits intraday, volume and high-low studies, but close-based returns, drawdowns, moving averages and volatility are possible.
- No missing cells, no duplicate dates, no out-of-order dates.
- Rows per file: min 51, median 4,010, max 12,468. 1,042 files have at least 4,000 rows; 1,169 have at least 3,000.
- Start before 2005: 10 files. Start before 2010: 432. Start before 2015: 1,216.
- End at or after 2025-12-31: 1,453 files.
- Span of at least 15 years: 1,056 files. Span of at least 20 years: 4 files: RAD, WBA, XLNX, VAR.

### Tiingo files (`cache/tiingo2_*.csv`)

- All 475 files have `date,adjClose,close,splitFactor`. **No volume, open, high or low.**
- No missing cells, no duplicate dates, no out-of-order dates.
- Rows per file: min 3, median 4,262, max 4,262. 256 files have at least 4,000 rows.
- Starts in 2010, so no 20-year series. End at or after 2025-12-31: 326 files.
- Span of at least 15 years: 270 files. Span of at least 20 years: 0 files.

### Coverage and overlap

- Daily plus Tiingo: **1,766 distinct tickers** (181 overlap).
- Full 2010-2025 history: **517 tickers** (411 daily, 254 Tiingo, 148 overlap).
- Full 2015-2025 history: **1,263 tickers**.
- Full 2005-2025 history: **0 tickers**.
- `wide_prices.parquet` has 6,269 tickers; 1,563 also have long daily/Tiingo history, and 4,706 have only the 2-year window.
- `whole_market_scan.csv.gz` has 6,536 rows; 1,566 have long daily/Tiingo history and 6,269 have wide prices.

### Wide prices (`data/wide_prices.parquet`)

- 2,254,577 rows, 6,269 tickers, 2024-11-19 to 2026-12-15.
- Sources: Yahoo 2,249,008 rows, Stooq zip 5,348, Nasdaq 221.
- Rows per ticker: min 1, median 400, max 400. No ticker has 5,000 rows.
- No missing values in `ticker`, `date`, `adjClose`, `source`.
- Useful for a recent 1-2 year cross-check, not a 20-year study.

## Fundamental panels

| Panel | Rows | Tickers | Years | Date range | Forward return (`fwd`) |
|---|---:|---:|---|---|---|
| `data/panel.csv` | 6,824 | 664 | 2010-2025 | 2010-07-01 to 2025-07-01 | mean 15.21%, median 12.22%, min -79.01%, max 839.84% |
| `data/panel_mid.csv` | 2,700 | 472 | 2012-2025 | 2012-07-01 to 2025-07-01 | mean 15.18%, median 10.68%, min -80.58%, max 775.68% |
| `data/panel_sp600.csv` | 3,265 | 414 | 2011-2025 | 2011-07-01 to 2025-07-01 | mean 19.83%, median 12.07%, min -90.69%, max 691.48% |
| `data/panel_frames.csv` | 4,700 | 518 | 2010-2025 | 2010-07-01 to 2025-07-01 | mean 15.91%, median 13.20%, min -75.29%, max 839.84% |

- No duplicate ticker-year rows in any panel.
- `panel_frames.csv` is an older/partial build; use `panel.csv` for the frozen S&P 500 panel.
- `panel.csv` is **not point-in-time fundamentals**. It is built from local company facts and HF facts; restatements can leak. See `reports/decisions.md`.

### `panel.csv` missingness (share of rows)

| Signal | Missing | Signal | Missing |
|---|---:|---|---:|
| `gpa` | 37.0% | `gp_margin` | 37.4% |
| `peg` | 47.0% | `altman` | 22.0% |
| `ohlson` | 17.2% | `roic` | 16.2% |
| `ey` | 15.6% | `fcf_a` | 13.0% |
| `noa` | 9.3% | `sy` | 7.0% |
| `bm` | 5.0% | `fscore` | 0.5% |

Near-complete signals: `fwd` 0%, `accruals` 0.1%, `cfo_a` 0.1%, `roa` 0%, `mom` 1.3%, `mom12_1` 1.3%, `prox` 0%, `rev1m` 0%, `vol` 0.1%, `max_ret` 0.1%, `asset_growth` 0%, `shares_chg` 0%.

`panel_mid.csv` and `panel_sp600.csv` have similar gaps; `peg` is missing for 50.4% and 52.5%, `gpa` for 32.4% and 38.9%, `ohlson` for 20.6% and 31.5%, and `altman` for 24.3% and 31.8%.

### Panel coverage and survivorship

- `panel.csv` tickers: 664. 657 have daily/Tiingo history; 550 have wide prices.
- 482 panel tickers have full 2010-2025 price history. 513 have a price span of at least 15 years.
- `panel.csv` has 198 closed S&P 500 names and 466 open names. 191 of the 198 closed names have long price history; all 466 open names do.
- 217 of the 881 S&P 500 membership tickers in `data/sp500_membership_before_snapshot.csv` do not appear in `panel.csv`.
- `panel.csv` has no `price`, `fair_value`, `safe_buy`, `analyst_target`, `quality_score`, `status` or `bucket` columns. It cannot recreate the app's current fair-value and safe-buy tests without external data.

## Current scan and snapshots

### `data/whole_market_scan.csv.gz`

- 6,536 rows, 6,536 unique tickers, 131 columns. No duplicate ticker; 688 CIKs appear in duplicate groups.
- `last_update.txt`: last data check 2026-12-16 07:11 UTC (factors 2026-10, insider 2026-09, short interest 2026-11-30, prices 2026-12-11).
- Status: 24 `IN BUY ZONE`; 91 `Buy Zone (quality not scored)`; 4 `Buy Zone (weak quality)`; 1,517 `Tactical (no buy zone)`; 1,208 `Cheap, but not Core Quality`; 983 `Not a corporation (Preferred/Secondary)`; the rest are mostly `Low Data` rows.
- Field coverage: Price 6,535; Fair Value 3,062; Analyst Target 2,352; Safe Buy / Stop 337; Quality Score 2,434; 52W High 6,533; 52W Low 6,532; 200-DMA 6,009; 52W Pos % 6,328; 12-1M Mom % 5,947; 3Y Vol % 6,093; FCF/EV % 5,482; Debt / Equity 5,496; P/E 3,646; P/B 5,051.
- `data/whole_market/parts/` has 12 part files with the same 6,536 rows.

### Snapshots

- `data/snapshot_ledger.csv.gz`: 530 rows, 521 tickers, 2 dates (2026-12-13 to 2026-12-15).
- `data/investor_forward.csv`: 115 rows, 67 tickers, 23 screens, 1 date (2026-12-15).
- `data/wide_prices_summary.csv`: 6,269 tickers, 14 dates (2026-10-22 to 2026-12-15).
- `data/wide_screen.csv`: 6,609 rows, 6,608 tickers, 27 dates (2014-04-01 to 2026-12-15), but it is not a history panel: 6,119 rows are on 2026-12-11/14/15, 113 rows are on 2018-03-27, and most other dates have 1 row.
- `data/wide_facts_extra.csv`: 10,243 rows, 1,742 tickers, 180 dates (2024-12-11 to 2026-05-15).

## Other time series and membership

| Data | Rows | Tickers | Date range | Notes |
|---|---:|---:|---|---|
| `data/factors.csv` | 1,198 | — | 1927-01 to 2026-10 | Fama-French factors populated 1963-07 to 2026-10; `umd` 1927-01 to 2026-10 |
| `data/insider_monthly.csv.gz` | 320,250 | 13,204 | 2006-01 to 2026-09 | Monthly buy/sell dollars and counts; no prices |
| `data/short_interest.csv.gz` | 1,849,900 | 29,700 | 2017-12-29 to 2026-11-30 | About 9 years; `change_pct` missing 0.4% |
| `data/membership_changes.csv` | 8,378 | 4,079 | 1970-03-05 to 2023-01-04 | Index add/remove actions; ends in 2023 |
| `data/sp500_membership.csv` | 861 | 861 | start 1970-01-02; end 2000-06-07 to 9999-12-31 | 358 closed, 503 open |
| `data/sp500_membership_before_snapshot.csv` | 881 | 881 | start 1957-03-04; end 2000-06-07 to 9999-12-31 | 378 closed, 503 open |
| `data/sp400_membership.csv` | 988 | 950 | 2012-01-13 to 2026-12-02 | 580 closed, 399 open |
| `data/sp600_membership_pit.csv` | 1,685 | 1,625 | 1997-12-01 to 2022-12-20 | 1,099 closed, 559 open |
| `data/sp600_membership.csv` | 603 | 603 | start blank; end 9999-12-31 | Current names only |
| `data/cik_history.csv` | 398 | — | — | Ticker/CIK history |
| `data/ticker_changes.csv` | 11 | — | — | Renames |
| `data/index_names.csv` | 119 | — | — | Index name map |
| `data/sectors.csv` | 602 | — | — | Sector map |
| `data/multiclass_shares.csv` | 16 | — | — | Share-class adjustments |
| `data/split_overrides.csv` | 9 | — | — | Split overrides |
| `data/holding_cik_map.csv` | 24 | — | — | Holding CIK map |
| `data/missing_names_classified.csv` | 73 | 73 | — | 34 duplicate CIK, 22 OTC/foreign, 6 thin, 5 REIT, 3 fund, 3 SPAC/warrant |

Closed membership tickers with long daily/Tiingo price history:

- S&P 500 (`sp500_membership_before_snapshot.csv`): 331 of 378.
- S&P 400: 366 of 580.
- S&P 600 PIT: 242 of 1,099.

Closed tickers with wide prices (2-year window): S&P 500 132 of 378; S&P 400 314 of 580; S&P 600 300 of 1,099.

## What can support a 20-year buy-zone study

1. **A 15-year price study (2010-2025)** on 517 tickers with full daily/Tiingo history. This can test drawdown, 52-week high, moving-average, volatility and momentum rules with close prices.
2. **A 10-year price study (2015-2025)** on 1,263 tickers. Better breadth, shorter window.
3. **A 2010-2025 annual factor study** on `panel.csv` (664 S&P 500 names, 6,824 rows). It can test quality, value, accrual, momentum and risk signals against 1-year forward returns, but not the app's fair-value/safe-buy formula.
4. **A 20-year insider study** from `insider_monthly.csv.gz` (2006-2026) and a 1963-2026 factor study from `factors.csv`.
5. **A current cross-section** from `whole_market_scan.csv.gz` (6,536 rows, 337 with a safe buy, 24 `IN BUY ZONE`) and a recent 2-year cross-check from `wide_prices.parquet` (6,269 tickers).
6. **A short interest study** from 2017-12-29 onward (about 9 years), not 20 years.

## Key gaps

1. **No 20-year price history.** No ticker has a full 2005-2025 series. Most daily files start in 2010-2015. A true 20-year study needs a paid or archived daily price source with delisted names.
2. **No OHLCV.** Daily and Tiingo files are close-only. There is no volume, high, low or open. ATR, high-low range, volume and intraday studies cannot be run from saved data.
3. **No historical buy-zone inputs.** The saved panels lack price, fair value, safe buy, analyst target, quality score and status. The current scan has those fields for one date only. A historical test of the actual buy-zone formula needs point-in-time fundamentals and analyst targets.
4. **No point-in-time fundamentals.** `panel.csv` uses local company facts and HF facts; it is not a restatement-free, as-first-reported set. Look-ahead bias is possible.
5. **No historical analyst estimates or consensus.** Analyst Target exists for 2,352 rows in the current scan only. `wide_facts_extra.csv` is recent (2024-12 to 2026-05). There is no saved 20-year analyst target, rating or estimate-revision history.
6. **Incomplete delisted coverage.** S&P 600 closed names have long price history for 242 of 1,099. S&P 500 closed names: 331 of 378. 217 S&P 500 membership tickers are absent from `panel.csv`.
7. **Short interest is only 2017-2026.** About 9 years, not 20. `membership_changes.csv` ends in 2023. `sp600_membership.csv` has no start dates.
8. **Forward returns have extreme outliers.** `panel.csv` max `fwd` is 839.84%; `panel_sp600.csv` min is -90.69%. Use robust statistics and inspect outliers before drawing conclusions.
9. **No raw 13F history.** `whole_market_scan.csv.gz` has a `13F Overlap` column, but no saved 13F time series was found in `data/` or `cache/`.

## What to acquire for a real 20-year buy-zone study

- 20-year daily OHLCV with delisted tickers and corporate actions. Tiingo already covers 475 names; a broader archive is needed.
- Point-in-time fundamentals (as first reported, with filing dates) to rebuild fair value and safe buy historically.
- Historical analyst targets, ratings and estimate revisions, with the date each estimate was known.
- Point-in-time index membership for S&P 500, 400 and 600 through 2026, including closed names.
- 13F/insider history if "real agent info" includes institutional positioning; insider monthly is already 2006-2026, but raw 13F history is missing.

## Reproduce

```bash
.venv/bin/python scratch/buyzone_inventory.py
```

The script is read-only. It writes no data and changes no frozen files.
