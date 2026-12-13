# Data check

Run 2026-12-13 05:44. 33 pass, 8 warn, 0 fail.

| Check | Level | Detail |
|---|---|---|
| prices | PASS | 1425 files read, 0 with duplicate dates |
| prices | PASS | 0 files hold a zero or negative price |
| prices | WARN | 14 files jump 60% or more on five days or more: yahoo:CHRD(7), yahoo:CYN(6), yahoo:PARA(5), yahoo:SRPT(5), yahoo:SUNE(15), tiingo:CHK(5) |
| prices | WARN | 5 files where adjusted and raw close disagree by more than 50x (['CHK', 'MI', 'NBR', 'STI', 'WIN']) |
| prices | PASS | 0 live names have no price for 45+ days |
| prices x2 | WARN | 83 of 85 doubled names compared, 24 disagree on total return by 2+ points (worst T +78.5%) |
| prices x2 | PASS | monthly returns match on 83 names: worst correlation 0.992 |
| prices x3 | WARN | Nasdaq close and Tiingo adjusted close: 56 names, worst monthly correlation 0.955 (DD), 1 below 0.99 |
| short | PASS | 1,839,379 reports, 0 duplicate (ticker, date) rows, 29613 tickers |
| short | WARN | reports per year: 2017:1, 2018:22, 2019:24, 2020:24, 2021:22, 2022:23, 2023:24, 2024:22, 2025:24, 2026:21 |
| short | WARN | 324,180 rows hold 999.99, FINRA's no-volume placeholder; the real days-to-cover range is 1.00 to 998.98 |
| insider | PASS | 324,538 rows, 0 duplicate (ticker, month), 14003 tickers, 2006-01 to 2026-09 |
| insider | PASS | 0 negative dollar amounts |
| insider | PASS | quarters marked done: 67, last 2026q3 |
| factors | PASS | 1198 rows, 0 missing months, 192701 to 202610 |
| factors | PASS | 0 months since 2010 with a missing main factor; rf present in 202 of 202 |
| factors | PASS | largest monthly market move 13.6% |
| factors | PASS | newest factor month 2026-10, 1 month(s) behind 2026-11 |
| list | PASS | 0 rows without a valid date |
| list | PASS | 0 repeated tickers (), 25 rows without a CIK |
| list | PASS | 503 names are marked as current members; the index holds 500 |
| list | WARN | members per July: 495 to 525 |
| panel x2 | PASS | 2,576 mid-cap rows, 429 names, 0 duplicate (ticker, year) |
| panel | PASS | 4,731 rows, 522 names, 0 duplicate (ticker, year) |
| panel | PASS | 4,731 forward returns, -77.1% to +839.8% |
| panel | PASS | signals inside their stated units |
| panel | PASS | every signal is filled on at least half the rows |
| panel | PASS | dates 2010-07-01 to 2025-07-01, 0 unreadable or in the future |
| panel | PASS | 80 sampled forward returns recomputed from the price files, 0 differ |
| sec | PASS | 516 cached filings, 3 of the first 5 parsed a balance sheet |
| app | PASS | filing metrics on 3 cached names: altman_z 3/3, ohlson_o 3/3, gp_assets_pct 3/3 |
| weights | PASS | 14 signals, and one frozen four-signal mix the same in 3 files |
| sources | PASS | 1046 Yahoo names, 516 SEC files, 4731 panel rows |
| scans | PASS | 1 scan, all readable, row counts match |
| scan cols | WARN | 2026-12-13_041311_manual.csv.gz has no Accruals %; the frozen method cannot be scored from it. A new scan will carry the column. |
| fscore | PASS | 3 hand-worked companies: all nine passes each rule, and the ROA and gross-margin traps each cost one point |
| math | PASS | scoring: scoring_check: PASS |
| math | PASS | backtest: selftest: 11/11 pass |
| page | PASS | cold page and a saved scan both draw; 419 draws, 11 tabs |
| figures | PASS | 40 headline numbers match their sources, from 11 files (figure file rebuilt, hashes refreshed) |
| figures doc | PASS | 40 keys in both the JSON and figures.md |
