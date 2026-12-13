# The whole record

Written 2026-12-13 21:53 UTC by `tools/record_report.py`.

We tested 3,325 ways to rank stocks on 6,766 company-years. One method is frozen for the forward record: the four-signal mix. After costs it beat the average member of the index by a few points a year. It is not a proven edge. The deflated Sharpe fails, the walk-forward test passed in 1 of 2 windows, and the alpha against a simple factor mix is +4.0% a year with t +1.43, which is inside the noise. The point of this page is that you can see all of that, not just the good part.

## The frozen method, year by year

App four-signal mix: book/market + gross profit/assets + accruals + Ohlson O, equal weight. Best fifth, held one year, 10 basis points a side on the names that change.

Each year's spread below is after costs: the basket return minus 10 basis points a side on the names that changed that year. The all-years line under the table uses the same charge.

| Year | Basket | Average member | Spread (after costs) | Beat the average? |
|---|---|---|---|---|
| 2010 | +44.1% | +38.8% | +5.1 pts | yes |
| 2011 | +5.8% | -1.1% | +6.8 pts | yes |
| 2012 | +30.5% | +27.3% | +3.1 pts | yes |
| 2013 | +25.1% | +28.5% | -3.5 pts | no |
| 2014 | +8.2% | +10.1% | -1.9 pts | no |
| 2015 | +1.9% | +3.1% | -1.3 pts | no |
| 2016 | +25.1% | +18.9% | +6.1 pts | yes |
| 2017 | +28.1% | +15.0% | +13.0 pts | yes |
| 2018 | -0.1% | +9.4% | -9.6 pts | no |
| 2019 | +1.3% | +0.8% | +0.4 pts | yes |
| 2020 | +60.6% | +51.0% | +9.6 pts | yes |
| 2021 | -4.0% | -9.2% | +5.1 pts | yes |
| 2022 | +16.1% | +16.6% | -0.6 pts | no |
| 2023 | +11.5% | +12.0% | -0.6 pts | no |
| 2024 | +4.6% | +12.1% | -7.5 pts | no |
| 2025 | +52.8% | +26.2% | +26.4 pts | yes |

All years together: **+2.7 points a year** after costs, 9/16 years beaten. On mid-caps the same mix gives **+0.2 points**.

Each row is one year's return, so the rows do not add up. The all-years figure compounds the yearly returns, which is why it is smaller than the average row.

## The checks

| Check | Result | What it found |
|---|---|---|
| Bootstrap of the yearly spread, 2,000 draws | fail | 94% of resamples keep the winner above zero, and the range is -0.2 to +6.2 points a year. |
| Walk-forward, weights frozen on old years | partly | passed in 1 of 2 windows. With pooled ranks (2017-2020 -3.1 points, 1/4 years; 2021-2025 +4.0 points, 3/5 years). Ranking each year on its own gives 0 of 2 (2017-2020 -3.2 points, 2/4 years; 2021-2025 -0.8 points, 2/5 years). One of the two windows fails either way, so the out-of-sample test is not passed. |
| Deflated Sharpe, after every method tried | fail | With 3,325 methods counted, the bar is a Sharpe of 0.71. The winner reaches 0.38, so the deflated score is 6%, below the 95% bar. |
| Sector-neutral ranking | partly | the sector rank scored +0.85 points a year against +0.52 for the whole-index rank (11/16 against 9/16 years beaten), so ranking inside sectors won by 0.33 points. The app ranks across the whole index, which this test does not ask it to change. |
| Survivorship: the names that left the index | pass | with the missing names left out the spread is +2.7 points a year, 9/16 years. With every missing name counted as a total loss it is +10.4 points, 14/16 years. Counting the failures makes the result larger, not smaller. |

1 of 5 checks pass. That is why this is sold as a research tool with a visible record, not as a signal service.

## Tests that did not work

Each of these is a well-known idea. Each one failed to earn a spread of half a point or more in at least one of our two test universes. They stay on the page because a record that only keeps the winners is a brochure.

| Test | Large caps | Mid-caps | Read |
|---|---|---|---|
| 52-week high momentum (George-Hwang) | -3.0 | -2.6 | fails in both universes |
| Low volatility (Baker-Bradley-Wurgler) | -2.9 | -2.3 | fails in both universes |
| App six-signal mix | +0.4 | -2.7 | flat in at least one universe, so no edge |
| Magic Formula (Greenblatt): EBIT/EV + ROC | -0.6 | -2.6 | fails in both universes |
| Piotroski F-score value | -1.3 | -2.2 | fails in both universes |
| Fama-French momentum (UMD) | -2.1 | -0.0 | flat in at least one universe, so no edge |
| Quality minus Junk (AQR): profit, safety | +0.5 | -1.0 | works in large caps only |
| Fama-French profitability (RMW) | -1.0 | +0.6 | works in mid-caps only |
| Quality (ROA + gross profit) | +0.6 | -0.1 | works in large caps only |
| Fama-French value (B/M) | +0.4 | +0.6 | works in mid-caps only |
| Barra-style value (B/P, E/P, S/Y) | +0.4 | +0.9 | works in mid-caps only |

## The forward record

61 buy alerts and 2 sell alerts are logged over 2 scan day(s). 0 of them have a finished 12-month result. Verdict so far: **Too early. The bar needs 30 finished buy alerts at 12 months; there are 0. No verdict yet**.

The bar was fixed before the answers arrived: 30 finished buy alerts at 12 months, an average spread above zero, and at least 55% beating the same day's scan.

## What would change our mind

1. **30 finished buy alerts** that clear the bar above. Real money, real dates.
2. **Point-in-time fundamentals.** A check of 2,213 company-years found 3.3% of filed numbers changed later, so the backtest carries a small optimism. A paid feed would remove it.
3. **A better test of the same four signals.** More years, or a market outside the United States. Not another search on this panel.

## What this page is not

- The panel is a subset of the index: its S&P 500 names returned +5.1 points a year more than the members it left out, over 16 years; its S&P 400 names returned -1.1 points a year less than the members it left out, over 14 years. The record describes the names the panel kept.
- It is not investment advice.
- It is not a forecast. The past spreads are small and the correction for 3,325 tries leaves nothing significant.
- It is not a promise that the app's top of the list will beat the index next year.
