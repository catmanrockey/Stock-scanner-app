# App audit, 2026-12-12

Five reviewers read the app in parallel: scoring, valuation, data flow, screens,
and the scheduled jobs. Every finding below was checked against the code, and
most were checked against live output. Fixes are in the same commit.

## What was wrong and is now fixed

| # | Severity | Problem | Effect | Fix |
|---|---|---|---|---|
| 1 | Critical | `apply_quality_status` opened a buy zone for any price up to 1.5x fair value | 48 of 124 flagged names traded above their own fair value; the email said "buy MSFT at $439.91" when fair value was $404.56 | Quality now opens a buy only at or below the safe buy price; saved rows above it are relabelled "Wait (above safe buy)" |
| 2 | Critical | Every asset-light financial (MA, V, AXP, COF) was valued on a 13x earnings table | Mastercard fair value $50.33 (-92%), so the app said trim | New "Payments & Card Networks" row at 26x with a wide P/B cap; MA fair value is now $640.55 |
| 3 | High | "Inst Pts (/18)" could reach 20 | A perfect non-financial showed 20/18 | Column and label are now /20 |
| 4 | High | One flag was enough for "Review / Exit Risk", and Beneish alone flags about 17% of honest firms | MSFT read "Review / Exit Risk" on an accruals flag alone | Two independent flags now needed; one flag reads "Hold (Watch Risk)" with the reason |
| 5 | High | Manual scan capped at 250 names | The screen could never cover the S&P 500 | Slider now goes to 520 and defaults to 520 |
| 6 | High | Scheduled scan got only three secrets | Phone push and holdings alerts could never fire from GitHub | All settings the run reads are passed in the workflow |
| 7 | High | Slice chosen by clock hour | A 53-minute late start skipped one third of the index | The slice now comes from the cron string, with the hour only as a fallback |
| 8 | Medium | Holdings were read from the secret only, three times a day | Holdings saved in the app produced no alert; three repeats | The run reads `holdings.json`, once a day, in the first slice |
| 9 | Medium | Scan log kept one row per day and version | The second and third slices were thrown away | Key is now day, version and ticker; rank is renumbered for the day |
| 10 | Medium | A short candidate list finished green | A 13-name run looked like a full scan | The run now fails when it has fewer than 450 candidates |
| 11 | Medium | Margin stability paired different fiscal years | Wrong "Margin Stab" test for filers with a missing tag | Revenue and operating income are now joined on the fiscal year end |
| 12 | Medium | Unknown macro regime fell to 5% cash | A feed outage advised almost no cash | Unknown regime now 20% |
| 13 | Medium | A corrupt SEC cache file was served for 7 days | One company scored with no filings | `sec_get` validates the JSON, deletes a bad file and refetches |
| 14 | Medium | Price-jump guard existed in the panel builder only | Reports included series the panel had rejected | Same guard in sell rules, factor check and insider test |
| 15 | Low | Six screen crashes on NaN price or score, a name with " - " in it, a text share count, an empty holding row | A page or a tab could die, or a 25-minute scan be lost at the end | Guards added in each place |
| 16 | Low | Captions quoted 1,760 rows, 7.2% and 10.9 points | The screen claimed three times the measured edge | Captions and docstrings now quote 4,553 company-years and the measured 8.2 / 5.0 point results |

## New tests run after the audit (same day)

| Test | Result | Read |
|---|---|---|
| Costs and turnover, 10 bp a side | best method +10.8% before, +10.7% after on the years it holds; +8.2 / +8.1 on all 16 years; 54% turnover, 81 trades | cost is not our problem. Turnover is the number to watch |
| Bootstrap of the yearly spread, 2,000 draws | +8.2% a year, 5-95% range +3.5 to +18.1, 99% of draws above zero | the edge is not a single lucky year |
| Walk-forward, refit then test | +8.3% a year over 2017-2020, +14.7% over 2021-2025 | it holds in two unseen windows |
| Deflated Sharpe after 469 methods tried | probability the true Sharpe is above zero is **46%** | it does **not** clear the bar for a search this wide. Do not sell it as established |
| Sector-neutral ranking | +3.2% whole index against -2.7% best sector version | sector neutrality **loses** by 5.8 points. Keep the whole-index rank |

What this means: the signals beat the average member in most years and in both
holdout windows, but a search of 469 combinations is wide enough that an 8-point
result can appear by chance. The honest claim is "these signals have beaten the
average member in this sample", not "this method is superior to the market".

Only 813 of 4,553 rows hold all six signals, so every test above rests on a
smaller pool than the panel suggests. Raising that coverage is worth more than
another method search.

## Still open, with the fix I recommend

1. **Signal coverage.** Only 813 rows carry all six signals. Widen the fallback
   tags in the panel builder before adding new signals; every test gets stronger.
2. **Fewer tried methods.** Search a short list chosen in advance, not 469. A
   narrow search keeps the deflated Sharpe test winnable.
3. **Paper-trade the live alerts.** Buy alerts are logged; a report that scores
   them at 3, 6 and 12 months is the only test the real signal cannot cheat.
2. **Point-in-time data.** Our fundamentals come from the latest filing. Compustat
   and FactSet keep every restatement. Our backtest uses first filed values
   through `annual_facts(filed<=date)`, which is the right idea, but restated
   figures still creep in through the frames API.
3. **Costs and turnover.** The reports use no cost or a flat 20 bps. Add per-name
   spread and a turnover limit.
4. **Cash cushion is a rule of thumb.** Institutions size risk with volatility
   and correlation. Ours is a fixed percentage per regime.
5. **Quality score missing on some names.** HIG can be Core Quality with no
   quality score. Require a finite score for the Core label.
6. **Two price paths.** The in-app backtest reads live Yahoo prices; the reports
   read the saved files. Unify them, or say so on the screen.

## How institutions do it, and where we stand

| Method | Who uses it | Ours |
|---|---|---|
| Book/market, earnings yield, gross profit/assets | Fama-French, AQR, every value shop | Yes, in the panel and the score |
| Piotroski F-score | Piotroski (2000), used widely in quant value | Yes, 1 of 16 tests |
| Sloan accruals | Sloan (1996), standard in quality screens | Yes |
| Beneish M-score | Beneish (1999), forensic accounting desks | Yes, now a warning not an exit |
| Altman Z, Ohlson O | Credit and distress desks | Yes |
| Sector-neutral ranking | All large quant funds | No |
| Multi-factor risk model | Barra, Axioma, Northfield | No |
| Point-in-time fundamentals | Compustat, FactSet, Bloomberg | Partly |
| Consensus estimates (IBES) | Most sell-side and buy-side | Analyst target only, from Yahoo |
| Transaction cost model | Every live book | Flat bps only |
| Out-of-sample and deflated Sharpe | Standard for any published factor | Shuffle test only, 200 runs |

The honest read: the signals are mainstream and defensible. The gaps are in
portfolio construction and data quality, not in the ideas.

## How to test it more

1. **Freeze a sample.** Take 20 names and record today's price, fair value,
   status and action. Re-run in a week and diff. Any unexplained change is a bug.
2. **Replay a past day.** Re-run the scan with the saved files and check the top
   ten match the log. This catches look-ahead.
3. **Paper trade for a quarter.** Log every buy alert with the price and date,
   then measure 3, 6 and 12 month returns against the index. The app already
   writes `cache/scan_log.csv`; add a small report that scores it.
4. **Add a nightly check.** Run `python3 tools/data_check.py` on a schedule and
   fail the run on any FAIL line.
5. **Test the edge out of sample.** Split 2010-2017 from 2018-2025 (the reports
   already do this) and require both halves to work before a method is promoted.
