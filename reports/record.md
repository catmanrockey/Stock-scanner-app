# The whole record

Written 2026-12-15 03:45 UTC by `tools/record_report.py`.

We tested 3,325 ways to rank stocks on 6,840 company-years. One method is frozen for the forward record: the four-signal mix. After costs it beat the average member of the index by a few points a year. It is not a proven edge. The deflated Sharpe fails, the walk-forward test passed in 0 of 2 windows, and the alpha against a simple factor mix is +3.4% a year with t +1.41, which is inside the noise. The point of this page is that you can see all of that, not just the good part.

## The frozen method, year by year

App four-signal mix: book/market + gross profit/assets + accruals + Ohlson O, equal weight. Best fifth, held one year, 10 basis points a side on the names that change.

Each year's spread below is after costs: the basket return minus 10 basis points a side on the names that changed that year. The all-years line under the table uses the same charge.

| Year | Basket | Average member | Spread (after costs) | Beat the average? |
|---|---|---|---|---|
| 2010 | +42.8% | +38.7% | +3.9 pts | yes |
| 2011 | +7.9% | -0.7% | +8.4 pts | yes |
| 2012 | +29.0% | +27.1% | +1.8 pts | yes |
| 2013 | +23.3% | +28.5% | -5.3 pts | no |
| 2014 | +7.5% | +9.8% | -2.4 pts | no |
| 2015 | +1.1% | +3.0% | -1.9 pts | no |
| 2016 | +24.7% | +18.5% | +6.1 pts | yes |
| 2017 | +27.1% | +14.9% | +12.1 pts | yes |
| 2018 | -0.6% | +9.5% | -10.1 pts | no |
| 2019 | +1.2% | +0.8% | +0.3 pts | yes |
| 2020 | +63.0% | +51.0% | +11.9 pts | yes |
| 2021 | -4.3% | -9.1% | +4.7 pts | yes |
| 2022 | +15.3% | +16.5% | -1.3 pts | no |
| 2023 | +11.3% | +11.8% | -0.6 pts | no |
| 2024 | +4.9% | +12.0% | -7.2 pts | no |
| 2025 | +52.8% | +26.2% | +26.4 pts | yes |

All years together: **+2.4 points a year** after costs, 9/16 years beaten. On mid-caps the same mix gives **-0.8 points**.

Each row is one year's return, so the rows do not add up. The all-years figure compounds the yearly returns, which is why it is smaller than the average row.

## The checks

| Check | Result | What it found |
|---|---|---|
| Bootstrap of the yearly spread, 2,000 draws | fail | 91% of resamples keep the frozen mix above zero, and the range is -0.6 to +6.0 points a year. |
| Walk-forward, weights frozen on old years | fail | passed in 0 of 2 windows. With pooled ranks (2017-2020 -3.4 points, 2/4 years; 2021-2025 +3.8 points, 2/5 years). Ranking each year on its own gives 0 of 2 (2017-2020 -3.3 points, 2/4 years; 2021-2025 -0.4 points, 2/5 years). One of the two windows fails either way, so the out-of-sample test is not passed. |
| Deflated Sharpe, after every method tried | fail | With 3,325 methods counted, the bar is a Sharpe of 0.70. The winner reaches 0.45, so the deflated score is 15%, below the 95% bar. |
| Sector-neutral ranking | partly | the sector rank scored +0.35 points a year against +0.05 for the whole-index rank (9/16 against 7/16 years beaten), so ranking inside sectors won by 0.30 points. The app ranks across the whole index, which this test does not ask it to change. |
| Survivorship: the names that left the index | pass | with the missing names left out the spread is +2.4 points a year, 9/16 years. With every missing name counted as a total loss it is +9.9 points, 14/16 years. Counting the failures makes the result larger, not smaller. |

Which portfolio each check is measured on: the bootstrap resamples the frozen mix's own yearly spread, and the walk-forward freezes the frozen mix's own weights. The deflated Sharpe covers the whole search that chose the method, so its bar is the bar for the search, not for one row; this page does not report a Sharpe for the frozen mix alone.

1 of 5 checks pass. That is why this is sold as a research tool with a visible record, not as a signal service.

## Tests that did not work

Each of these is a well-known idea. Each one failed to earn a spread of half a point or more in at least one of our two test universes. They stay on the page because a record that only keeps the winners is a brochure.

| Test | Large caps | Mid-caps | Read |
|---|---|---|---|
| App six-signal mix | -0.1 | -3.7 | flat in at least one universe, so no edge |
| 52-week high momentum (George-Hwang) | -2.9 | -2.4 | fails in both universes |
| Low volatility (Baker-Bradley-Wurgler) | -2.9 | -2.0 | fails in both universes |
| Magic Formula (Greenblatt): EBIT/EV + ROC | -0.6 | -2.8 | fails in both universes |
| Fama-French momentum (UMD) | -2.0 | -0.1 | flat in at least one universe, so no edge |
| Quality minus Junk (AQR): profit, safety | +0.4 | -1.7 | flat in at least one universe, so no edge |
| Piotroski F-score value | -0.7 | -1.4 | fails in both universes |
| Fama-French profitability (RMW) | -1.2 | -0.2 | flat in at least one universe, so no edge |
| Quality (ROA + gross profit) | +0.3 | +0.0 | flat in at least one universe, so no edge |
| Fama-French value (B/M) | +0.1 | +0.7 | works in mid-caps only |
| Barra-style value (B/P, E/P, S/Y) | +0.4 | +0.9 | works in mid-caps only |

## The forward record

69 buy alerts and 3 sell alerts are logged over 3 scan day(s). 0 of them have a finished 12-month result. Verdict so far: **Too early. The bar needs 30 finished buy alerts at 12 months; there are 0. No verdict yet**.

The bar was fixed before the answers arrived: 30 finished buy alerts at 12 months, an average spread above zero, and at least 55% beating the same day's scan.

## What would change our mind

1. **30 finished buy alerts** that clear the bar above. Real money, real dates.
2. **Point-in-time fundamentals.** A check of 2,213 company-years found 3.3% of filed numbers changed later, so the backtest carries a small optimism. A paid feed would remove it.
3. **A better test of the same four signals.** More years, or a market outside the United States. Not another search on this panel.

## What this page is not

- The panel is a subset of the index: its S&P 500 names returned +7.7 points a year more than the members it left out, over 8 years; its S&P 400 names returned -1.1 points a year less than the members it left out, over 14 years. The record describes the names the panel kept.
- It is not investment advice.
- It is not a forecast. The past spreads are small and the correction for 3,325 tries leaves nothing significant.
- It is not a promise that the app's top of the list will beat the index next year.
