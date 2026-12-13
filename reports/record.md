# The whole record

Written 2026-12-13 21:23 UTC by `tools/record_report.py`.

We tested 3,325 ways to rank stocks on 6,844 company-years. One method is frozen for the forward record: the four-signal mix. After costs it beat the average member of the index by a few points a year. It is not a proven edge. The deflated Sharpe fails, the walk-forward test passed in 1 of 2 windows, and the alpha against a simple factor mix is +3.0% a year with t +1.18, which is inside the noise. The point of this page is that you can see all of that, not just the good part.

## The frozen method, year by year

App four-signal mix: book/market + gross profit/assets + accruals + Ohlson O, equal weight. Best fifth, held one year, 10 basis points a side on the names that change.

Each year's spread below is after costs: the basket return minus 10 basis points a side on the names that changed that year. The all-years line under the table uses the same charge.

| Year | Basket | Average member | Spread (after costs) | Beat the average? |
|---|---|---|---|---|
| 2010 | +45.5% | +40.1% | +5.2 pts | yes |
| 2011 | +5.8% | -1.1% | +6.9 pts | yes |
| 2012 | +29.5% | +27.4% | +2.0 pts | yes |
| 2013 | +24.3% | +28.2% | -4.0 pts | no |
| 2014 | +8.3% | +9.8% | -1.5 pts | no |
| 2015 | +1.1% | +2.3% | -1.2 pts | no |
| 2016 | +23.9% | +18.3% | +5.5 pts | yes |
| 2017 | +28.7% | +14.8% | +13.8 pts | yes |
| 2018 | -0.4% | +9.1% | -9.6 pts | no |
| 2019 | -1.3% | +0.3% | -1.6 pts | no |
| 2020 | +63.2% | +51.7% | +11.4 pts | yes |
| 2021 | -4.1% | -9.3% | +5.1 pts | yes |
| 2022 | +14.8% | +16.4% | -1.8 pts | no |
| 2023 | +10.4% | +11.2% | -0.9 pts | no |
| 2024 | +4.2% | +11.3% | -7.2 pts | no |
| 2025 | +52.0% | +25.1% | +26.8 pts | yes |

All years together: **+2.5 points a year** after costs, 8/16 years beaten. On mid-caps the same mix gives **+0.2 points**.

Each row is one year's return, so the rows do not add up. The all-years figure compounds the yearly returns, which is why it is smaller than the average row.

## The checks

| Check | Result | What it found |
|---|---|---|
| Bootstrap of the yearly spread, 2,000 draws | fail | 93% of resamples keep the winner above zero, and the range is -0.3 to +5.3 points a year. |
| Walk-forward, weights frozen on old years | fail | passed in 0 of 2 windows. With pooled ranks (2017-2020 -1.4 points, 2/4 years; 2021-2025 +3.5 points, 2/5 years). Ranking each year on its own gives 0 of 2 (2017-2020 -2.6 points, 2/4 years; 2021-2025 -3.2 points, 3/5 years). One of the two windows fails either way, so the out-of-sample test is not passed. |
| Deflated Sharpe, after every method tried | fail | With 3,325 methods counted, the bar is a Sharpe of 0.68. The winner reaches 0.39, so the deflated score is 17%, below the 95% bar. |
| Sector-neutral ranking | pass | the sector rank scored +1.73 points a year against +0.06 for the whole-index rank (11/16 against 8/16 years beaten), so ranking inside sectors won by 1.67 points. The app ranks across the whole index, which this test does not ask it to change. |
| Survivorship: the names that left the index | pass | with the missing names left out the spread is +2.5 points a year, 8/16 years. With every missing name counted as a total loss it is +7.9 points, 14/16 years. Counting the failures makes the result larger, not smaller. |

2 of 5 checks pass. That is why this is sold as a research tool with a visible record, not as a signal service.

## Tests that did not work

Each of these is a well-known idea. Each one failed to earn a spread of half a point or more in at least one of our two test universes. They stay on the page because a record that only keeps the winners is a brochure.

| Test | Large caps | Mid-caps | Read |
|---|---|---|---|
| App six-signal mix | -0.1 | -2.7 | flat in at least one universe, so no edge |
| 52-week high momentum (George-Hwang) | -2.7 | -2.6 | fails in both universes |
| Low volatility (Baker-Bradley-Wurgler) | -2.7 | -2.3 | fails in both universes |
| Magic Formula (Greenblatt): EBIT/EV + ROC | -0.8 | -2.6 | fails in both universes |
| Piotroski F-score value | -1.4 | -2.2 | fails in both universes |
| Fama-French momentum (UMD) | -1.9 | -0.0 | flat in at least one universe, so no edge |
| Fama-French profitability (RMW) | -1.4 | +0.6 | works in mid-caps only |
| Quality minus Junk (AQR): profit, safety | +1.2 | -1.0 | works in large caps only |
| Quality (ROA + gross profit) | +0.3 | -0.1 | flat in at least one universe, so no edge |
| Barra-style value (B/P, E/P, S/Y) | -0.0 | +0.9 | works in mid-caps only |
| Fama-French value (B/M) | +0.2 | +0.6 | works in mid-caps only |

## The forward record

61 buy alerts and 2 sell alerts are logged over 2 scan day(s). 0 of them have a finished 12-month result. Verdict so far: **Too early. The bar needs 30 finished buy alerts at 12 months; there are 0. No verdict yet**.

The bar was fixed before the answers arrived: 30 finished buy alerts at 12 months, an average spread above zero, and at least 55% beating the same day's scan.

## What would change our mind

1. **30 finished buy alerts** that clear the bar above. Real money, real dates.
2. **Point-in-time fundamentals.** A check of 2,213 company-years found 3.3% of filed numbers changed later, so the backtest carries a small optimism. A paid feed would remove it.
3. **A better test of the same four signals.** More years, or a market outside the United States. Not another search on this panel.

## What this page is not

- The panel is a subset of the index: its S&P 500 names returned +4.9 points a year more than the members it left out, over 16 years; its S&P 400 names returned -1.1 points a year less than the members it left out, over 14 years. The record describes the names the panel kept.
- It is not investment advice.
- It is not a forecast. The past spreads are small and the correction for 3,325 tries leaves nothing significant.
- It is not a promise that the app's top of the list will beat the index next year.
