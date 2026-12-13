# The whole record

Written 2026-12-13 12:49 UTC by `tools/record_report.py`.

We tested 2,062 ways to rank stocks on 4,731 company-years. One method is frozen for the forward record: the four-signal mix. After costs it beat the average member of the index by a few points a year. It is not a proven edge. The deflated Sharpe fails, the walk-forward test passed in 1 of 2 windows, and the alpha against a simple factor mix is +3.0% a year with t +1.21, which is inside the noise. The point of this page is that you can see all of that, not just the good part.

## The frozen method, year by year

App four-signal mix: book/market + gross profit/assets + accruals + Ohlson O, equal weight. Best fifth, held one year, 10 basis points a side on the names that change.

Each year's spread below is before costs; the all-years line after the table is after costs.

| Year | Basket | Average member | Spread (before costs) | Beat the average? |
|---|---|---|---|---|
| 2010 | +47.2% | +41.4% | +5.6 pts | yes |
| 2011 | +8.7% | +1.4% | +7.1 pts | yes |
| 2012 | +23.4% | +26.6% | -3.3 pts | no |
| 2013 | +27.7% | +27.2% | +0.3 pts | yes |
| 2014 | +9.5% | +11.1% | -1.7 pts | no |
| 2015 | +2.5% | +2.9% | -0.5 pts | no |
| 2016 | +28.5% | +22.0% | +6.4 pts | yes |
| 2017 | +26.7% | +15.8% | +10.8 pts | yes |
| 2018 | -1.8% | +8.5% | -10.4 pts | no |
| 2019 | +0.4% | +1.0% | -0.7 pts | no |
| 2020 | +59.7% | +49.9% | +9.7 pts | yes |
| 2021 | -4.8% | -8.2% | +3.3 pts | yes |
| 2022 | +23.6% | +18.4% | +5.1 pts | yes |
| 2023 | +18.6% | +10.9% | +7.6 pts | yes |
| 2024 | +7.0% | +9.7% | -2.8 pts | no |
| 2025 | +68.7% | +28.9% | +39.6 pts | yes |

All years together: **+4.0 points a year** after costs, 10/16 years beaten. On mid-caps the same mix gives **+0.3 points**.

Each row is one year's return, so the rows do not add up. The all-years figure compounds the yearly returns, which is why it is smaller than the average row.

## The checks

| Check | Result | What it found |
|---|---|---|
| Bootstrap of the yearly spread, 2,000 draws | pass | 99% of resamples keep the winner above zero, and the range is +1.2 to +8.7 points a year. |
| Walk-forward, weights frozen on old years | partly | passed in 1 of 2 windows. With pooled ranks (2017-2020 -5.0 points, 1/4 years; 2021-2025 +2.5 points, 4/5 years). Ranking each year on its own gives 1 of 2 (2017-2020 +0.9 points, 2/4 years; 2021-2025 +2.7 points, 4/5 years). One of the two windows fails either way, so the out-of-sample test is not passed. |
| Deflated Sharpe, after every method tried | fail | With 3,325 methods counted, the bar is a Sharpe of 1.05. The winner reaches 0.54, so the deflated score is 2%, below the 95% bar. |
| Sector-neutral ranking | pass | ranking inside sectors beat the whole-index rank by 0.8 points a year. The whole-index pick beat the average member in 8 of 16 years and the sector pick in 7 of 16. The app still ranks across the whole index, so this is not used yet. |
| Survivorship: the names that left the index | pass | with the missing names left out the spread is +4.0 points a year, 10/16 years. With every missing name counted as a total loss it is +12.2 points, 15/16 years. Counting the failures makes the result larger, not smaller. |

3 of 5 checks pass. That is why this is sold as a research tool with a visible record, not as a signal service.

## Tests that did not work

Each of these is a well-known idea. Each one lost money in at least one of our two test universes. They stay on the page because a record that only keeps the winners is a brochure.

| Test | Large caps | Mid-caps | Read |
|---|---|---|---|
| Low volatility (Baker-Bradley-Wurgler) | -3.3 | -2.4 | fails in both universes |
| Fama-French profitability (RMW) | -2.8 | +0.6 | works in mid-caps only |
| Magic Formula (Greenblatt): EBIT/EV + ROC | +1.6 | -2.7 | works in large caps only |
| App six-signal mix | +0.0 | -2.7 | works in large caps only |
| 52-week high momentum (George-Hwang) | -2.7 | -2.6 | fails in both universes |
| Fama-French momentum (UMD) | -2.3 | +0.0 | works in mid-caps only |
| Piotroski F-score value | +2.0 | -2.2 | works in large caps only |
| Quality minus Junk (AQR): profit, safety | -0.5 | -1.0 | fails in both universes |
| Quality (ROA + gross profit) | +0.1 | -0.1 | works in large caps only |

## The forward record

61 buy alerts and 2 sell alerts are logged over 2 scan day(s). 0 of them have a finished 12-month result. Verdict so far: **Too early. The bar needs 30 finished buy alerts at 12 months; there are 0. No verdict yet**.

The bar was fixed before the answers arrived: 30 finished buy alerts at 12 months, an average spread above zero, and at least 55% beating the same day's scan.

## What would change our mind

1. **30 finished buy alerts** that clear the bar above. Real money, real dates.
2. **Point-in-time fundamentals.** A check of 2,213 company-years found 3.3% of filed numbers changed later, so the backtest carries a small optimism. A paid feed would remove it.
3. **A better test of the same four signals.** More years, or a market outside the United States. Not another search on this panel.

## What this page is not

- It is not investment advice.
- It is not a forecast. The past spreads are small and the correction for 2,062 tries leaves nothing significant.
- It is not a promise that the app's top of the list will beat the index next year.
