# App audit, 2026-12-13

Four reviewers read the app in parallel: scoring, valuation, data flow, screens,
and the scheduled jobs. Every finding below was checked against the code, and
most were checked against live output. All numbers in this file were re-run on
2026-12-13 on a 4,731 company-year panel (522 names) and a 2,576 company-year
mid-cap panel (429 names). Fixes are in the same commit.

## What was wrong and is now fixed

| # | Severity | Problem | Effect | Fix |
|---|---|---|---|---|
| 1 | Critical | `apply_quality_status` opened a buy zone for any price up to 1.5x fair value | 48 of 124 flagged names traded above their own fair value; the email said "buy MSFT at $439.91" when fair value was $404.56 | Quality now opens a buy only at or below the safe buy price; saved rows above it are relabelled "Wait (above safe buy)" |
| 2 | Critical | Every asset-light financial (MA, V, AXP, COF) was valued on a 13x earnings table | Mastercard fair value $50.33 (-92%), so the app said trim | New "Payments & Card Networks" row at 26x with a wide P/B cap; MA fair value is now $640.55 |
| 3 | High | "Inst Pts (/18)" could reach 20 | A perfect non-financial showed 20/18 | Column and label are now /20 |
| 4 | High | One flag was enough for "Review / Exit Risk", and Beneish alone flags about 17% of honest firms | MSFT read "Review / Exit Risk" on an accruals flag alone | Two independent flags now needed; one flag reads "Hold (Watch Risk)" with the reason |
| 5 | High | Manual scan capped at 250 names | The screen could never cover the S&P 500 | Slider now goes to 1,600 and defaults to 1,500, the size of the S&P 1500 |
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
| 16 | Low | Captions quoted 1,760 rows, 7.2% and 10.9 points | The screen claimed three times the measured edge | Captions now quote 4,731 company-years and the measured +4.8 after costs / +4.0 all-years results, and the leader page reads its numbers from the reports at run time |

## New tests run after the audit (re-run 2026-12-13)

| Test | Result | Read |
|---|---|---|
| Costs and turnover, 10 bp a side | best of the search +4.8 points after costs on all 16 years; 2,062 methods in the grid, 3,325 tries in all | cost is not the problem. Turnover is the number to watch |
| Bootstrap of the yearly spread, 2,000 draws, recompounded | +4.8 points a year, 5-95% range +1.2 to +8.7, 99% of draws above zero | not one lucky year |
| Walk-forward, weights frozen | 2017-2020: -5.0 points, 1 of 4 years beaten. 2021-2025: +2.5 points, 4 of 5 years beaten | passes in 1 of 2 windows, so it does not pass |
| Deflated Sharpe after 3,325 tries | the winner's Sharpe is 0.54 against a 3,325-trial bar of 1.05, so the chance it clears that bar is **2%**. The bar is measured on the spread of Sharpes across the whole 2,062-method grid, not only the mixes that survived their two halves (that narrower spread gives a 0.63 bar and 36%) | under the 95% bar |
| Six methods chosen in advance | best is +4.8 points a year after costs (+4.0 all years), t 1.76, p 0.039 one-sided by the normal curve (**0.050 by exact t**), which is **p 0.24 after six tests** | not significant, but the bar is reachable |
| The app's equal-weight six-signal mix | **+0.0 points a year**, 7 of 16 years | no edge. Do not present it as one |
| Sector-neutral ranking | +0.15 points for the whole index, +1.00 points for ranking inside sectors at the same basket size | ranking inside sectors **wins by 0.85 points**. Not proven: 7 of 16 years |
| Alpha against market, size, value, profitability, investment, momentum | **+3.0% a year, t +1.21** on the frozen four-signal mix (this row used to test a Piotroski mix instead) | the alpha is positive but inside the noise, so it is not proof of skill |

What this means: with all six signals on 2,693 of 4,731 rows, the biggest
large-cap spread in the search is +4.6 points a year, the configuration that holds in both universes
is shareholder yield at +2.4 and +3.6, and the app's own six-signal mix earns
nothing. The
honest claim is "this screen ranks companies sensibly", not "this method beats
the market". The 2025 semiconductor rows (+839% WDC, +756% MU) are real market
moves: the data check compares 80 sampled rows against the price files and they
match.

## Still open, with the fix I recommend

1. **Stop looking for more signals on the same data.** Every extra test lowers
the bar. Pick the current four-signal mix, then measure it forward, not backward.
2. **Paper-trade the live alerts.** Buy alerts are logged; a report that scores
   them at 3, 6 and 12 months is the only test the real signal cannot cheat.
3. **Point-in-time data.** Our fundamentals come from the latest filing. Compustat
   and FactSet keep every restatement. Our backtest uses first filed values
   through `annual_facts(filed<=date)`, which is the right idea, but restated
   figures still creep in through the frames API.
4. **Costs and turnover.** The reports use no cost or a flat 20 bps. Add per-name
   spread and a turnover limit.
5. **Cash cushion is a rule of thumb.** Institutions size risk with volatility
   and correlation. Ours is a fixed percentage per regime.
6. **Quality score missing on some names.** HIG can be Core Quality with no
   quality score. Require a finite score for the Core label.
7. **Two price paths.** The in-app backtest reads live Yahoo prices; the reports
   read the saved files. Unify them, or say so on the screen.

## How institutions do it, and where we stand

| Method | Who uses it | Ours |
|---|---|---|
| Book/market, earnings yield, gross profit/assets | Fama-French, AQR, every value shop | Yes, in the panel and the score |
| Piotroski F-score | Piotroski (2000), used widely in quant value | Yes, 1 of 16 tests |
| Sloan accruals | Sloan (1996), standard in quality screens | Yes |
| Beneish M-score | Beneish (1999), forensic accounting desks | Yes, now a warning not an exit |
| Altman Z, Ohlson O | Credit and distress desks | Yes |
| Sector-neutral ranking | All large quant funds | Tested: +0.85 points, not used in the app |
| Multi-factor risk model | Barra, Axioma, Northfield | No |
| Point-in-time fundamentals | Compustat, FactSet, Bloomberg | Partly |
| Consensus estimates (IBES) | Most sell-side and buy-side | Analyst target only, from Yahoo |
| Transaction cost model | Every live book | Flat bps only |
| Out-of-sample and deflated Sharpe | Standard for any published factor | Yes: bootstrap, frozen-weight walk-forward, deflated Sharpe after 3,325 tries |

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

## Second round: 11 new equations, a 2,062-method grid

The panel gained eleven signals that the app did not have: net operating assets,
asset growth, share issuance, cash flow to assets, free cash flow to assets,
ROIC, gross margin, Altman Z, momentum 12-1, one-month reversal and Bali MAX.
Each one comes from a published study, and each is built from the same filings.

| Question | Answer |
|---|---|
| Did any single new signal beat book/market (+3.5)? | No. Best new one is low net operating assets, +2.0 points, t 1.30 |
| Did any new signal improve a pair? | Not in both universes. Book/market + cash flow/assets reached +3.3 in large caps but -1.8 in mid-caps |
| Best triple that held in both halves | Piotroski + shareholder yield + low PEG, +4.4, t 3.18, p 1.000 after correction |
| Which five looked best on 2010-17? | Three of the five lost money in 2018-25: -0.9, -2.1, -1.1. The other two gave +0.6 and +0.8 |
| Did the best chosen combination hold in both halves? | Yes: the Piotroski trio +5.2 then +4.0; book/market + accruals +3.0 then +3.9 |

The holdout lines matter more than the full-sample score. A method that is
strong in the first half and negative in the second is a fitted result. Both
methods above are worth a forward test. Neither is proven: after 2,062 tries,
the correction takes the best p to 1.000.
