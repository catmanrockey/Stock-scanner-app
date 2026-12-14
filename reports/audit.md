> **Superseded on 2026-12-14.** The panel this audit used (4,700 rows, 518 names)
> has since been replaced by `data/panel.csv` with 6,880 rows and 669 names, and
> many of the faults below are fixed. For the current state read
> `reports/data_check.md` (0 fail, 4 warn) and `reports/record.md`.

# App audit, 2026-12-13

Four reviewers read the app in parallel: scoring, valuation, data flow, screens,
and the scheduled jobs. Every finding below was checked against the code, and
most were checked against live output. All panel and backtest numbers in this
file were re-run on 2026-12-13 on a 4,700 company-year panel (518 names) and a
2,572 company-year mid-cap panel (428 names); the app valuations in the first
table come from the saved 2026-12-13 scan, not from the panel. The fixes below
are in this file's commit. The deflated-Sharpe and alpha rows were corrected in
commit 4fae592, and the panel repair of 2026-12-13 13:13 then changed every row
of the new-test table: all values here are the post-repair ones.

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
| 14 | Medium | Price-jump guard existed in the panel builder only | Reports included series the panel had rejected | The same rule in sell rules and factor check: one move of 10x in a single session refuses the series. `insider_test` builds its own monthly panel, so it has no such guard yet |
| 15 | Low | Six screen crashes on NaN price or score, a name with " - " in it, a text share count, an empty holding row | A page or a tab could die, or a 25-minute scan be lost at the end | Guards added in each place |
| 16 | Low | Captions quoted 1,760 rows, 7.2% and 10.9 points | The screen claimed three times the measured edge | Captions now quote 4,700 company-years and the measured +5.1 after costs / +4.3 all-years results, and the leader page reads its numbers from the reports at run time |

## New tests run after the audit (re-run 2026-12-13)

| Test | Result | Read |
|---|---|---|
| Costs and turnover, 10 bp a side | best of the 473-row search table +4.9 points after costs on all 16 years; 2,062 methods in the grid, 3,325 tries in all | cost is not the problem. Turnover is the number to watch |
| Bootstrap of the yearly spread, 2,000 draws, recompounded | +4.9 points a year, 5-95% range +2.2 to +9.0, 100% of draws above zero | not one lucky year |
| Walk-forward, weights frozen | 2017-2020: -4.8 points, 1 of 4 years beaten. 2021-2025: +2.5 points, 4 of 5 years beaten | passed in 1 of 2 windows, so it does not pass |
| Deflated Sharpe after 3,325 tries | the winner's Sharpe is 0.63 against a 3,325-trial bar of 0.90, so the chance it clears that bar is **14%**. The bar is measured on the spread of Sharpes across the whole grid (sd 0.25), not only the 468 mixes that survived their two halves (sd 0.17, which gives a lower bar) | under the 95% bar |
| Six methods chosen in advance | best is +5.1 points a year after costs (+4.3 all years), t 1.84, p 0.033 one-sided by the normal curve (**0.043 by exact t**), which is **p 0.20 after six tests** | not significant, but the bar is reachable |
| The app's equal-weight six-signal mix | **+1.0 points a year**, 7 of 16 years | no edge yet. Do not present it as one |
| Sector-neutral ranking | +1.11 points for the whole index, +0.89 points for ranking inside sectors at the same basket size | ranking inside sectors **loses by 0.22 points** after the panel repair. The earlier +0.85 win came from an extra clip and 31 part-year rows. Neither result is proven: 8 of 16 years against 7 |
| Alpha against market, size, value, profitability, investment, momentum | **+2.7% a year, t +1.19** on the frozen four-signal mix (this row used to test a Piotroski mix instead) | the alpha is positive but inside the noise, so it is not proof of skill |

What this means: with all six signals on 2,669 of 4,700 rows, the biggest
large-cap spread in the search is +4.6 points a year, the configuration that holds in both universes
is shareholder yield at +2.7 and +3.7, and the app's own six-signal mix earns
nothing in mid-caps (+1.0 large, -2.7 mid). The
honest claim is "this screen ranks companies sensibly", not "this method beats
the market". The 2025 semiconductor rows (+839% WDC, +756% MU) are real market
moves: the data check compares 80 sampled rows against the price files and they
match.

## What this round found in the panel itself

Two faults sit in the data, not in the app:

- **Fiscal periods can mix.** The builder takes the balance sheet from the
  calendar year-end frame and the income statement from the calendar-year frame.
  For a company whose fiscal year does not end in December, those two can be up
  to 300 days apart. Of the 1,337 panel rows whose two dates could be resolved
  from the cached filings, **415 (31%)** pair a balance sheet with an income
  period 60 to 300 days away; the median gap is 182 days. The mix reaches roa,
  gpa, accruals, altman, ohlson and noa. It is **not fixed**: the fix is a
  rebuild that takes both from the company's own fiscal period.
- **Part-year rows were found and dropped.** 31 rows in the S&P 500 panel and 4
  in the mid-cap panel (0.66% of all rows) held a return over less than 12
  months: their price file stops before the 12-month mark, and the builder's own
  rule would skip them. `tools/build_panel.py --repair` drops them, and
  `tools/data_check.py` now tests the rule on every run. The repair also moved
  the frozen mix from +4.0 to +4.3 points a year, 10 to 11 years beaten.

## Still open, with the fix I recommend

1. **Stop looking for more signals on the same data.** Every extra test lowers
the bar. Pick the current four-signal mix, then measure it forward, not backward.
2. **Paper-trade the live alerts.** Buy alerts are logged; a report that scores
   them at 3, 6 and 12 months is the only test the real signal cannot cheat.
3. **Point-in-time data.** Our fundamentals come from the latest filing. Compustat
   and FactSet keep every restatement. Our backtest uses first filed values
   through `annual_facts(filed<=date)`, which is the right idea, but restated
   figures still creep in through the frames API.
4. **Costs and turnover.** The reports charge a flat 10 bp a side on turnover,
   and `robustness.md` charges nothing. Neither is a per-name spread, and there
   is no turnover limit. Add both.
5. **Cash cushion is a rule of thumb.** Institutions size risk with volatility
   and correlation. Ours is a fixed percentage per regime.
6. **Quality score missing on some names.** HIG can be Core Quality with no
   quality score. Require a finite score for the Core label.
7. **Two price paths.** The in-app backtest reads live Yahoo prices; the reports
   read the saved files. Unify them, or say so on the screen.
8. **Panel coverage is 57%.** The panel holds 4,700 of the 8,234 live member-years
   on 1 July of each year (2010-2025), and the mid-cap panel 2,572 of 5,821. A
   name is missing when its price window or a filing tag is not there. The data
   check now prints this share as a warning, so nobody reads "4,700 company-years"
   as the whole index. Closing the gap needs a rebuild with a skip counter and a
   companyfacts fallback for the share count.

## How institutions do it, and where we stand

| Method | Who uses it | Ours |
|---|---|---|
| Book/market, earnings yield, gross profit/assets | Fama-French, AQR, every value shop | Yes, in the panel and the score |
| Piotroski F-score | Piotroski (2000), used widely in quant value | Yes, 1 of 16 tests |
| Sloan accruals | Sloan (1996), standard in quality screens | Yes |
| Beneish M-score | Beneish (1999), forensic accounting desks | Yes, now a warning not an exit |
| Altman Z, Ohlson O | Credit and distress desks | Yes |
| Sector-neutral ranking | All large quant funds | Tested: the whole-index rank won by 0.22 points, so the app keeps it |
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
   **Still open.**
2. **Replay a past day.** Re-run the scan with the saved files and check the top
   ten match the log. This catches look-ahead. **Done:** `tools/replay_scan.py`,
   with the result in `reports/replay.md`.
3. **Paper trade for a quarter.** Log every buy alert with the price and date,
   then measure 3, 6 and 12 month returns against the index. **Done in part:**
   `tools/score_alerts.py` scores the alert log; no 12-month window has finished
   yet, so `reports/alerts.md` has no verdict.
4. **A nightly check.** **Done, except the schedule:**
   `python3 tools/data_check.py` exits 1 on any FAIL line, and
   `.github/workflows/data-check.yml` gates the job on it. The schedule is off
   until the data limits allow it.
5. **Test the edge out of sample.** Split 2010-2017 from 2018-2025 and require
   both halves to work before a method is promoted. **Done:** every table shows
   both halves, and `tools/robustness.py` walks the weights forward.

## Second round: 11 new equations, a 2,062-method grid

The panel gained eleven signals that the app did not have: net operating assets,
asset growth, share issuance, cash flow to assets, free cash flow to assets,
ROIC, gross margin, Altman Z, momentum 12-1, one-month reversal and Bali MAX.
Each one comes from a published study, and each is built from the same filings.

| Question | Answer |
|---|---|
| Did any single new signal beat book/market (+3.5)? | No. Best new one is low net operating assets, +2.1 points, t 1.31 |
| Did any new signal improve a pair? | Not in both universes. Book/market + cash flow/assets reached +3.5 in large caps but -1.7 in mid-caps |
| Best triple that held in both halves | Piotroski + shareholder yield + low PEG, +4.4, t 3.13, p 1.000 after its 1,771-test triple family |
| Which five looked best on 2010-17? | Three of the five lost money in 2018-25: -0.5, -1.9, -0.9. The other two gave +0.6 and +0.2 |
| Did the best chosen combination hold in both halves? | Yes: the Piotroski trio +5.3 then +3.9; book/market + accruals +3.0 then +4.3 |

The holdout lines matter more than the full-sample score. A method that is
strong in the first half and negative in the second is a fitted result. Both
methods above are worth a forward test. Neither is proven: the best triple's p
after its 1,771 tests is 1.000. Across the whole grid the smallest corrected p
is 0.311, on earnings yield + low net operating assets + free cash flow/assets;
on the one-row all-in family it is 0.460, which is not corrected at all.
