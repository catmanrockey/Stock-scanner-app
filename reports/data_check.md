# Data check

Run 2026-12-13 04:57. 21 pass, 9 warn, 2 fail.

| Check | Level | Detail |
|---|---|---|
| prices | PASS | 1425 files read, 0 with duplicate dates |
| prices | PASS | 0 files hold a zero or negative price |
| prices | WARN | 14 files jump 60% or more on five days or more: yahoo:CHRD(7), yahoo:CYN(6), yahoo:PARA(5), yahoo:SRPT(5), yahoo:SUNE(15), tiingo:CHK(5) |
| prices | WARN | 5 files where adjusted and raw close disagree by more than 50x (['CHK', 'MI', 'NBR', 'STI', 'WIN']) |
| prices | PASS | 0 live names have no price for 45+ days |
| prices x2 | WARN | 85 names in both sources, 24 disagree on total return by 2+ points (worst T +78.5%) |
| prices x2 | PASS | monthly returns match: worst correlation 0.992 |
| prices x3 | WARN | Nasdaq and Tiingo raw close: 56 names, worst monthly correlation 0.145 (DD), 12 below 0.99 |
| short | PASS | 1,839,379 reports, 0 duplicate (ticker, date) rows, 29613 tickers |
| short | WARN | reports per year: 2017:1, 2018:22, 2019:24, 2020:24, 2021:22, 2022:23, 2023:24, 2024:22, 2025:24, 2026:21 |
| short | WARN | 324,180 rows hold 999.99, FINRA's no-volume placeholder; the real days-to-cover range is 1.00 to 998.98 |
| insider | PASS | 324,538 rows, 0 duplicate (ticker, month), 14003 tickers, 2006-01 to 2026-09 |
| insider | PASS | 0 negative dollar amounts |
| insider | PASS | quarters marked done: 67, last 2026q3 |
| factors | PASS | 1198 rows, 0 missing months, 192701 to 202610 |
| factors | PASS | 0 months since 2010 with a missing main factor; rf present in 202 of 202 |
| factors | PASS | largest monthly market move 13.6% |
| list | PASS | 0 rows without a valid date |
| list | PASS | 0 repeated tickers (), 25 rows without a CIK |
| list | PASS | 503 names are marked as current members; the index holds 500 |
| list | WARN | members per July: 495 to 525 |
| panel x2 | PASS | 2,576 mid-cap rows, 429 names, 0 duplicate (ticker, year) |
| panel | PASS | 4,731 rows, 522 names, 0 duplicate (ticker, year) |
| panel | PASS | forward return -77.1% to +839.8% |
| panel | PASS | signals inside their stated units |
| panel | PASS | 0 of 80 sampled forward returns differ from the price files |
| sec | WARN | 0 cached companyfacts files, 0 parsed for the balance sheet |
| app | WARN | filing metrics check did not run: ModuleNotFoundError |
| weights | PASS | 14 signals, and one frozen four-signal mix the same in 3 files |
| sources | FAIL | SEC company facts: 0, expected at least 50 |
| scans | PASS | 1 scan, all readable, row counts match |
| figures | FAIL | factor_lab.csv is newer; factor_lab_mid.csv is newer; robustness.md is newer |
