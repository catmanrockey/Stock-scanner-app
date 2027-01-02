# Data check

Run 2027-01-02 03:59. 116 pass, 4 warn, 0 fail.

| Check | Level | Detail |
|---|---|---|
| prices | PASS | 2000 files read, 0 with duplicate dates |
| prices | PASS | 0 files hold a zero or negative price |
| prices | PASS | wide price file: 0 closes at or below zero (the screen drops them, the file keeps them) |
| prices | PASS | 17 files jump 60% or more on five days or more: yahoo:ASTH(15), yahoo:CHRD(7), yahoo:CLSK(6), yahoo:CYN(6), yahoo:MARA(10), yahoo:PARA(5); none of those jumps is inside a research panel row window |
| prices | PASS | 7 files move more than 10x in one day, which is a split or a reused ticker, not a return: yahoo:ASTH 18x on 2013-11-07, yahoo:CHRD 257x on 2020-11-20, yahoo:SPWR 42x on 2026-11-18, tiingo:CHK 26x on 2024-10-04; none of them is in the research panel |
| prices | PASS | 6 files where the adjusted close is a clean reverse split (BRK-B 50x, CHK 200x, MI 4000x, NBR 50x, STI 50x, WIN 200x); the ratio ends at 1.0 in each, so the adjustment is right |
| prices | PASS | no file has a split factor that is not a clean step |
| prices | PASS | 0 live names have no price for 45+ days |
| prices x2 | PASS | 229 of 231 doubled names compared year by year; 223 agree within 5 points every year; one year apart: DHR 63 pts, XRX 27 pts, FMC 22 pts, VTR 22 pts |
| prices x2 | PASS | largest total gap DHR +576.7 pts over 203 months, but its worst single year is 62.7 pts: the gap builds from dividends or a spin-off, not from one broken year |
| prices x2 | PASS | monthly returns match on 229 names: worst correlation 0.992; 4 month(s) skipped on 4 name(s) for a one-day gap over 20%, which is a spin-off or a special dividend: DELL, DHR, VTR, XRX |
| prices x3 | PASS | Nasdaq close against Tiingo adjusted close: 200 names; HON is the only one under 0.99 (0.880) and the gap is one month, 2026-06 43 pts, its spin-off; the other 197 agree at 0.99 or better |
| short | PASS | 1,860,449 reports, 0 duplicate (ticker, date) rows, 29777 tickers |
| short | PASS | reports per year: 2017:1, 2018:22, 2019:24, 2020:24, 2021:22, 2022:23, 2023:24, 2024:22, 2025:24, 2026:23 (the first year, 2017, holds one report because the test starts in Dec 2017) |
| short | PASS | 327,942 rows hold 999.99, FINRA's no-volume placeholder; the one report that ranks days to cover drops them first, so the real range is 1.00 to 998.98 |
| insider | PASS | 320,250 rows, 0 duplicate (ticker, month), 13204 tickers, 2006-01 to 2026-09 |
| insider | PASS | 0 negative dollar amounts |
| insider | PASS | quarters marked done: 67, last 2026q3 |
| factors | PASS | 1198 rows, 0 missing months, 192701 to 202610 |
| factors | PASS | 0 months since 2010 with a missing main factor; rf present in 202 of 202 |
| factors | PASS | largest monthly market move 13.6% |
| factors | PASS | newest factor month 2026-10, 2 month(s) behind 2026-12 |
| list | PASS | 0 rows without a valid date |
| list | PASS | 0 repeated tickers (), 9 rows without a CIK |
| list | PASS | 503 names are marked as current members; the index holds 500 |
| list | PASS | members per July: 477 in 2010 to 504 in 2019 |
| list | PASS | no same-CIK ordinary share overlap on 1 July of 2010-2025 (4 dual-class pairs are expected) |
| splits | PASS | known split and spin factors match (CMG 50, VFC 4.248, AAPL 28, KO 2, MCHP 2, COP 1.312, IVT 0.1, SUPN 1.289, SCOR 0.05) |
| shares | PASS | no share count is 10x, 100x or 1,000x away from the company's own other years (split-adjusted) |
| prices | PASS | SUPN daily file: 3,006 rows, largest daily adjusted move 31.6% |
| panel x2 | PASS | 4,123 mid-cap rows, 639 names, 0 duplicate (ticker, year) |
| panel x2 | PASS | every banded signal is inside its band |
| panel x2 | PASS | every row has its share date on or before the panel date |
| panel x2 | PASS | shares_chg equals zero on 3% of rows |
| panel x3 | PASS | 3,265 S&P 600 rows, 423 names, 0 duplicate (ticker, year) |
| panel x3 | PASS | every share count is inside 2 million-50 billion |
| panel x3 | PASS | signals inside their stated units |
| panel x3 | PASS | every banded signal is inside its band |
| panel x3 | PASS | every row covers its 12-month window |
| panel x3 | PASS | every row's window can be recomputed |
| panel x3 | PASS | 3,265 forward returns, -90.7% to +691.5% |
| panel x3 | WARN | thin signal: peg 48% |
| panel x3 | PASS | dates 2011-07-01 to 2025-07-01, 0 unreadable or in the future |
| panel x3 | PASS | every row has its share date on or before the panel date |
| panel x3 | PASS | shares_chg equals zero on 2% of rows |
| panel x3 | PASS | 79 sampled forward returns recomputed from the price files, 0 differ |
| panel | PASS | 6,772 rows, 663 names, 0 duplicate (ticker, year) |
| panel | PASS | every share count is inside 2 million-50 billion |
| panel | PASS | every row has its share date on or before the panel date |
| panel | PASS | shares_chg equals zero on 0% of rows |
| panel | WARN | covers 6,772 of 7,923 member-years (85%): the rest have no usable price window, CIK or filing tag |
| panel | PASS | 6,772 forward returns, -79.0% to +839.8% |
| panel | PASS | signals inside their stated units |
| panel | PASS | every banded signal is inside its band |
| panel | PASS | every row covers its 12-month window |
| panel | PASS | every row's window can be recomputed |
| panel | PASS | every signal is filled on at least half the rows |
| panel | PASS | dates 2010-07-01 to 2025-07-01, 0 unreadable or in the future |
| panel | PASS | 80 sampled forward returns recomputed from the price files, 0 differ |
| sec | WARN | no cached companyfacts file, so the filings were not checked |
| app | WARN | only 0 cached filing, so the metrics cannot be cross-checked |
| app | PASS | synthetic fiscal-year alignment |
| app | PASS | synthetic ROIIC period alignment |
| live scan | PASS | live audit uses the fresh path by default |
| weights | PASS | 14 signals, and one frozen four-signal mix the same in 3 files |
| sources | PASS | 1474 Yahoo names, 0 SEC files, 6772 panel rows |
| scans | PASS | 3 scans, all readable, row counts match |
| buy guards | PASS | alerts 11 guarded buys; archive risk evidence is fail-closed and synthetic saved-risk rows are blocked |
| scan cols | PASS | 2026-12-15_034413_slot1.csv.gz holds all 4 frozen columns |
| whole market | PASS | 6,558 names audited of 6,635 in the wide list (99%), one row a ticker, all 16 test columns in 0/1/2, score in 0-100 |
| fscore | PASS | 3 hand-worked companies: all nine passes each rule, and the ROA and gross-margin traps each cost one point |
| math | PASS | scoring: scoring_check: PASS |
| math | PASS | backtest: selftest: 11/11 pass |
| math | PASS | robustness: robustness_check: PASS (0 failed) |
| math | PASS | sell rules: sell_rules_check: PASS (7 cases) |
| math | PASS | panel: panel_check: PASS (18 of 18) |
| math | PASS | mid panel: panel_mid_check: PASS (16 of 16) |
| math | PASS | shares basis: KO 2023: shares_outstanding 7,040,000,000 vs basic weighted 4,323,000,000 (1.63x). The source marks the first `ok`; take |
| math | PASS | search: method_search_check: PASS (0 failed) |
| math | PASS | factor lab: factor_lab_check: PASS |
| math | PASS | investor methods: investor_methods --check: PASS (23 screens, 26 methods) |
| math | PASS | investor forward: investor_forward: PASS (spread math, too-few rule, dedupe key, pick cap, all screens) |
| math | PASS | watchlist: watchlist: PASS (parse, JSON round trip, hit rules, gap math) |
| math | PASS | watchlist alerts: watchlist_alerts: PASS (target hits, buy-zone entries, 8-K flags, missing prices, data date) |
| math | PASS | formula screen: formula: all hand-worked cases pass |
| math | PASS | dcf scenarios: dcf_scenarios: PASS (value math, bull/base/bear order, sensitivity grid) |
| math | PASS | candidate track: candidate_track: PASS (rule filter, separate log, dedupe, bad rule rejected) |
| math | PASS | price refresh: refresh_small_prices: PASS (row replace, old rows kept, zero and NaN dropped) |
| math | PASS | prices online: prices_online: all offline cases pass |
| math | PASS | stock changes: stock_changes: all offline cases pass |
| math | PASS | big investors: smart_money check: PASS |
| math | PASS | snapshot ledger: snapshot_ledger: all offline cases pass |
| math | PASS | tavily budget: tavily_budget --check: PASS (month keys, reset dates, record, cap guard, mark_exhausted, rollover, damaged file, status  |
| math | PASS | market signals: market_signals: all hand-worked cases pass |
| math | PASS | gemini brief: gemini_brief: all offline cases pass |
| math | PASS | whole market: whole_market --check: PASS (slices, flatten, dedupe merge, status, empty merge keeps old) |
| math | PASS | wide screen: [PASS] header, tickers and every filled cell agree with the rules |
| math | PASS | position sizing: position_sizing: all hand-worked cases pass |
| math | PASS | qvmt check: qvmt_check: all hand-worked cases pass |
| math | PASS | pair analysis: pair_analysis: all hand-worked cases pass |
| math | PASS | figurewell pit: figurewell_pit: all offline cases pass |
| math | PASS | technical context: technical_context: all hand-worked cases pass |
| math | PASS | ohlcv cache: ohlcv: all offline cases pass |
| math | PASS | zone analysis: zone_analysis: all hand-worked cases pass |
| math | PASS | garch: garch: all hand-worked and simulated cases pass |
| math | PASS | system metrics: system_metrics: all hand-worked cases pass |
| math | PASS | tax rules: tax_rules: all hand-worked cases pass |
| math | PASS | wisesheets pit: wisesheets_pit: all offline cases pass |
| math | PASS | eodhd probe: eodhd_probe: all offline cases pass |
| math | PASS | portfolio rebalance: portfolio_rebalance: all hand-worked cases pass |
| math | PASS | facts layer: wrote reports/facts_sources.md |
| math | PASS | CIK fill names: fill_ciks --selfcheck: PASS (4 name cases, match, holding and date cases) |
| math | PASS | multiclass cover: multiclass check: PASS (16 rows, 1 companies) |
| math | PASS | entity type: self-test OK: 21 entity cases and 34 frame cases |
| math | PASS | framework check: framework_check: 54 items; Have 11, Partial 42, Missing 0, Blocked 1 |
| live scan | PASS | live scan refresh bypasses the SEC cache and keeps a timed copy |
| page | PASS | cold page and a saved scan both draw; 1980 draws, 57 tabs |
| segments | PASS | 13 rules hold on a document built to trap them (double tag, subtotal, bookkeeping member, country code) |
| figures | PASS | 40 headline numbers match their sources, from 11 files (figure file rebuilt, hashes refreshed) |
| figures doc | PASS | 40 keys in both the JSON and figures.md |
