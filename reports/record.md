# The whole record

Written 2026-12-14 05:35 UTC by `tools/record_report.py`.

We tested 3,325 ways to rank stocks on 6,776 company-years. One method is frozen for the forward record: the four-signal mix. After costs it beat the average member of the index by a few points a year. It is not a proven edge. The deflated Sharpe fails, the walk-forward test passed in 1 of 2 windows with pooled ranks and 0 of 2 when each year is ranked on its own, and the alpha against a simple factor mix is +3.5% a year with t +1.12, which is inside the noise. The point of this page is that you can see all of that, not just the good part.

## The frozen method, year by year

App four-signal mix: book/market + gross profit/assets + accruals + Ohlson O, equal weight. Best fifth, held one year, 10 basis points a side on the names that change.

Each year's spread below is after costs: the basket return minus 10 basis points a side on the names that changed that year. The all-years line under the table uses the same charge.

| Year | Basket | Average member | Spread (after costs) | Beat the average? |
|---|---|---|---|---|
| 2010 | +46.2% | +38.9% | +7.1 pts | yes |
| 2011 | +8.6% | -0.7% | +9.2 pts | yes |
| 2012 | +29.6% | +27.2% | +2.4 pts | yes |
| 2013 | +26.6% | +28.6% | -2.0 pts | no |
| 2014 | +6.9% | +10.1% | -3.4 pts | no |
| 2015 | +0.4% | +3.5% | -3.2 pts | no |
| 2016 | +25.1% | +18.6% | +6.4 pts | yes |
| 2017 | +28.5% | +14.9% | +13.5 pts | yes |
| 2018 | -1.0% | +9.2% | -10.3 pts | no |
| 2019 | +0.3% | +0.6% | -0.4 pts | no |
| 2020 | +59.4% | +50.9% | +8.4 pts | yes |
| 2021 | -2.2% | -9.1% | +6.8 pts | yes |
| 2022 | +18.6% | +16.5% | +1.9 pts | yes |
| 2023 | +11.8% | +11.7% | +0.0 pts | yes |
| 2024 | +4.6% | +12.0% | -7.5 pts | no |
| 2025 | +58.8% | +26.0% | +32.6 pts | yes |

All years together: **+3.2 points a year** after costs, 10/16 years beaten. On mid-caps the same mix gives **-1.2 points**.

Each row is one year's return, so the rows do not add up. The all-years figure compounds the yearly returns, which is why it is smaller than the average row.

## The checks

The first two rows test the winner of the search, which is not always the frozen mix; the row name says so. The walk-forward rows refit the four signals, so they test a refit, not the frozen mix.

| Check | Result | What it found |
|---|---|---|
| Bootstrap of the yearly spread (search winner), 2,000 draws | pass | 95% of resamples keep the winner above zero, and the range is +0.0 to +7.3 points a year. |
| Walk-forward, weights frozen on old years | partly | passed in 1 of 2 windows. With pooled ranks (2017-2020 +1.0 points, 2/4 years; 2021-2025 +4.8 points, 3/5 years). Ranking each year on its own gives 0 of 2 (2017-2020 -3.5 points, 2/4 years; 2021-2025 -1.8 points, 2/5 years). One of the two windows fails either way, so the out-of-sample test is not passed. |
| Deflated Sharpe of the search winner, after every method tried | fail | With 3,325 methods counted, the bar is a Sharpe of 0.77. The winner reaches 0.39, so the deflated score is 3%, below the 95% bar. |
| Sector-neutral ranking | pass | the sector rank scored +0.08 points a year against -0.76 for the whole-index rank (8/16 against 7/16 years beaten), so ranking inside sectors won by 0.84 points. The app ranks across the whole index, which this test does not ask it to change. |
| Survivorship: the names that left the index | pass | with the missing names left out the spread is +3.2 points a year, 10/16 years. With every missing name counted as a total loss it is +10.8 points, 14/16 years. Counting the failures makes the result larger, not smaller. |

3 of 5 checks pass. That is why this is sold as a research tool with a visible record, not as a signal service.

## Tests that did not work

Each of these is a well-known idea. Each one failed to earn a spread of half a point or more in at least one of our two test universes. They stay on the page because a record that only keeps the winners is a brochure.

| Test | Large caps | Mid-caps | Read |
|---|---|---|---|
| Piotroski F-score value | -0.5 | -4.8 | flat in at least one universe, so no edge |
| App six-signal mix | -0.9 | -4.3 | fails in both universes |
| Magic Formula (Greenblatt): EBIT/EV + ROC | -0.3 | -3.1 | flat in at least one universe, so no edge |
| Low volatility (Baker-Bradley-Wurgler) | -3.0 | -2.4 | fails in both universes |
| 52-week high momentum (George-Hwang) | -2.8 | -2.6 | fails in both universes |
| Fama-French momentum (UMD) | -2.2 | -0.0 | flat in at least one universe, so no edge |
| Fama-French profitability (RMW) | -1.3 | +0.7 | works in mid-caps only |
| Quality minus Junk (AQR): profit, safety | +0.8 | -1.2 | works in large caps only |
| Barra-style value (B/P, E/P, S/Y) | +0.4 | -0.5 | flat in at least one universe, so no edge |
| Quality (ROA + gross profit) | +0.6 | -0.2 | works in large caps only |
| Graham value (B/M + E/P) | +0.7 | -0.1 | works in large caps only |
| Fama-French value (B/M) | +0.4 | -0.0 | flat in at least one universe, so no edge |

## The forward record

61 buy alerts and 2 sell alerts are logged over 2 scan day(s). 0 of them have a finished 12-month result. Verdict so far: **Too early. The bar needs 30 finished buy alerts at 12 months; there are 0. No verdict yet**.

The bar was fixed before the answers arrived: 30 finished buy alerts at 12 months, an average spread above zero, and at least 55% beating the same day's scan.

## What would change our mind

1. **30 finished buy alerts** that clear the bar above. Real money, real dates.
2. **Point-in-time fundamentals.** A check of 2,213 company-years found 3.3% of filed numbers changed later, so the backtest carries a small optimism. A paid feed would remove it.
3. **A better test of the same four signals.** More years, or a market outside the United States. Not another search on this panel.

## What this page is not

- The panel is a subset of the index: its S&P 500 names returned +6.7 points a year more than the members it left out, over 6 years; its S&P 400 names returned -1.1 points a year less than the members it left out, over 14 years. The record describes the names the panel kept.
- It is not investment advice.
- It is not a forecast. The past spreads are small and the correction for 3,325 tries leaves nothing significant.
- It is not a promise that the app's top of the list will beat the index next year.
