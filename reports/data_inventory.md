# What we hold, and who wrote it

Written 2026-12-14 06:12 UTC by `tools/source_inventory.py`. Offline: it reads the folders and downloads nothing.

`cache/` holds 8,119 files, 6.7 GB. `data/` holds 22 files, 33.8 MB.

A group is named by a file pattern, so a new file lands in a known place. "Stale after" is the age at which the tool that reads it asks for a fresh copy; `never` means the file is a finished history that cannot change.

| Source | Files | Size | Oldest file | Newest file | Stale after |
|---|---|---|---|---|---|
| companyfacts | 3,920 | 5.8 GB | 2026-12-12 | 2026-12-14 | 7 day(s) |
| sec submissions | 1,485 | 69.8 MB | 2026-12-13 | 2026-12-13 | 7 day(s) |
| yahoo prices | 1,472 | 213.8 MB | 2026-12-13 | 2026-12-13 | never |
| nasdaq prices | 492 | 32.7 MB | 2026-12-13 | 2026-12-14 | never |
| tiingo prices | 479 | 71.8 MB | 2026-12-13 | 2026-12-14 | never |
| twelve data prices | 176 | 14.7 MB | 2026-12-13 | 2026-12-14 | never |
| orphan date stamp | 40 | 400 B | 2026-12-13 | 2026-12-13 | never |
| sec full text search | 22 | 39.3 KB | 2026-12-14 | 2026-12-14 | never |
| sec data sets | 8 | 421.5 MB | 2026-12-13 | 2026-12-14 | never |
| fetch state | 6 | 1.1 KB | 2026-12-13 | 2026-12-14 | never |
| sec cik list | 4 | 42.0 MB | 2026-12-13 | 2026-12-13 | 1 day(s) |
| cik candidates | 4 | 48.9 KB | 2026-12-13 | 2026-12-14 | never |
| scan logs | 3 | 72.4 KB | 2026-12-13 | 2026-12-13 | never |
| news links | 3 | 5.0 KB | 2026-12-13 | 2026-12-14 | 1 day(s) |
| hugging face facts | 2 | 47.4 MB | 2026-12-13 | 2026-12-13 | never |
| sell log | 1 | 106 B | 2026-12-13 | 2026-12-13 | never |
| split factors | 1 | 46.9 KB | 2026-12-13 | 2026-12-13 | never |
| wayback test | 1 | 4.4 KB | 2026-12-13 | 2026-12-13 | never |

## `data/`: the files a build reads

| Source | Files | Size | Oldest file | Newest file | Stale after |
|---|---|---|---|---|---|
| data: membership | 6 | 682.8 KB | 2026-12-13 | 2026-12-14 | 1 day(s) |
| data: record | 3 | 10.2 KB | 2026-12-14 | 2026-12-14 | never |
| data: panel | 3 | 6.1 MB | 2026-12-14 | 2026-12-14 | never |
| data: state | 2 | 588 B | 2026-12-12 | 2026-12-12 | never |
| data: factors | 2 | 60.9 KB | 2026-12-12 | 2026-12-14 | never |
| data: index names | 1 | 8.9 KB | 2026-12-13 | 2026-12-13 | never |
| data: insider | 1 | 3.0 MB | 2026-12-13 | 2026-12-13 | never |
| data: frames panel | 1 | 2.1 MB | 2026-12-13 | 2026-12-13 | never |
| cik candidates | 1 | 38.3 KB | 2026-12-13 | 2026-12-13 | never |
| data: short interest | 1 | 21.8 MB | 2026-12-13 | 2026-12-13 | never |
| holding map | 1 | 2.1 KB | 2026-12-13 | 2026-12-13 | never |

## What each source holds

- **companyfacts** (`^facts_\d+\.json(\.date)?$`): Every XBRL fact the SEC holds for one company: one JSON per CIK, plus a .date sidecar that records when it was fetched. The count is files, so it is about twice the number of companies. Written by tools/fetch_companyfacts.py (through sec_get).
- **sec submissions** (`^(CIK\d+-submissions-\d+|sub(_sic)?_\d+)\.json(\.date)?$`): The SEC submissions history for one filer: every form, its date and accession. `sub_sic_<cik>` is the same file with the SIC code list in it. Written by tools/filing_events.py, fix_shell_ciks.py, match_sp600_ciks.py (through sec_get).
- **yahoo prices** (`^daily_.+\.csv$`): Daily split- and dividend-adjusted close for one ticker, from Yahoo. Written by tools/fetch_prices.py, fetch_delisted.py, fetch_index_prices.py, fetch_midcap.py, fetch_sp500data.py.
- **nasdaq prices** (`^nasdaq_.+\.csv$`): Daily split-adjusted close with no dividend adjustment, from Nasdaq. Written by tools/fetch_nasdaq.py.
- **tiingo prices** (`^tiingo2_.+\.csv$`): Daily adjusted close for a delisted ticker, from Tiingo. Written by tools/tiingo_worker.py, tools/prefetch_tiingo.py.
- **twelve data prices** (`^td_.+\.csv$`): Recent daily close, from Twelve Data. A check on the other sources. Written by tools/fetch_twelvedata.py.
- **orphan date stamp** (`^sub(_sic)?_\d+\.date$`): A freshness stamp whose JSON is gone. sec_get refetches when the file is missing, so these can be deleted. Written by tools/filing_events.py, fix_shell_ciks.py, match_sp600_ciks.py.
- **sec full text search** (`^companysearch_.*\.xml(\.date)?$`): Saved EDGAR full-text search pages, used to find an old company name. Written by tools/fix_shell_ciks.py, tools/fix_holding_ciks.py.
- **sec data sets** (`^dera(/.*|_annual\.csv)$`): SEC quarterly XBRL data sets, and the annual table read from them. Written by tools/dera_build.py.
- **fetch state** (`^(nasdaq_bad|tiingo_bad|missing_prices)\.(txt|csv)$|^(TIINGO_PROGRESS|tiingo_requests(_\d+-\d+-\d+)?|tiingo_calls(_\d+-\d+)?)\.(txt|json|log)$|^tiingo_status\.\w+$`): What is blocked, what was used this hour and this day, and which names still have no price. Not data: logs of the fetchers. Written by tools/fetch_nasdaq.py, tools/tiingo_worker.py, tools/missing_prices.py.
- **sec cik list** (`^(cik-lookup-data\.txt|company_tickers.*\.json(\.date)?)$`): Every CIK with its name, and the ticker-to-CIK map. Written by tools/fix_shell_ciks.py, tools/fetch_membership.py.
- **cik candidates** (`^(sp600_cik_candidates|shell_cik_candidates|shell_cik_map|cik_fill.*|missing_ciks|cik_history)\.csv$`): Candidate CIK matches with the evidence for each one, the shell-to-operating map, and the names with no membership CIK at all. Written by tools/match_sp600_ciks.py, fix_shell_ciks.py, fix_cik_history.py, missing_prices.py.
- **scan logs** (`^(scans/.*|scans?|scan_archive|scan_diff)(_.*)?\.(csv|json)?(\.gz)?$`): One saved scan, plus `scans/index.csv`, for the day-to-day change report. Written by tools/scan_archive.py, tools/scan_diff.py.
- **news links** (`^news_.*\.json$`): Headline links for one symbol. Rebuilt in a day. Written by tools/news_links.py.
- **hugging face facts** (`^hf_(slim|wide)\.parquet$`): Raw facts and annual statements with filed dates, from the ZipLime dataset. Written by tools/hf_facts.py.
- **sell log** (`^sell_log\.csv$`): The sell rule output: date, ticker, price and the action it named. Written by tools/sell_rules.py.
- **split factors** (`^split_factors\.parquet$`): Cumulative split factor per CIK and date span, so an as-filed share count meets a split-adjusted price. Written by tools/fetch_splits.py.
- **wayback test** (`^wayback_test\.json$`): The snapshot log of a Wayback price test: which copies were read and how many days each one held. Written by tools/fetch_wayback_prices.py.
- **data: membership** (`data/`): Who was in an index, from the day they joined to the day they left. Written by tools/fetch_membership.py, fetch_midcap.py, fetch_sp600.py, fetch_membership_changes.py.
- **data: record** (`data/`): The frozen record and the headline numbers, with the file each came from. Written by tools/record_report.py, tools/build_figures.py.
- **data: panel** (`data/`): One row per company-year, after every signal is computed. The build output. Written by tools/build_panel.py, build_panel_mid.py, build_panel.py --members.
- **data: state** (`data/`): Which quarter a download reached, and the date of the last refresh. Written by tools/fetch_insider.py, tools/refresh_sources.py.
- **data: factors** (`data/`): Fama/French monthly factors, and the sector of each ticker. Written by tools/fetch_factors.py, tools/fetch_membership.py.
- **data: index names** (`data/`): The index name of each ticker, so a screen can group by index. Written by tools/fetch_membership_changes.py.
- **data: insider** (`data/`): Open-market insider buys and sells per ticker and month. Written by tools/fetch_insider.py.
- **data: frames panel** (`data/`): The older panel, built from the SEC frames endpoint, kept so the two can be compared. Written by an older run of tools/build_panel.py.
- **data: short interest** (`data/`): Shares sold short, days to cover and the change, per settlement date. Written by tools/fetch_short_interest.py.
- **holding map** (`data/`): A registration shell's CIK and the operating CIK that filed the annual reports, with the evidence for each pairing. Written by tools/fix_shell_ciks.py, tools/fix_holding_ciks.py.

## Empty on purpose

`cache/*.part` is a write that a kill cut short. A tool overwrites it on the next run, and it must never be committed.

