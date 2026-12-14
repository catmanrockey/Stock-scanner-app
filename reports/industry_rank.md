# Industry percentiles

Run 2026-12-14. `tools/industry_rank.py` puts each number in its place inside the name's own industry, so the app can say *better than 82% of Semiconductors* instead of a bare 18%.

## How it works

1. Group the scan by industry. If the industry holds fewer than 8 usable values for a number, rank the name inside its sector instead and say "(sector)" in the label.
2. Percentile is 0-100 inside the group. For a number where lower is better (P/E, P/B, volatility, beta, asset growth, Ohlson O, Beneish M-score) the scale is reversed, so a low value scores high.
3. Ties share the average rank. A missing value, or a negative P/E from a loss, is dropped. It is never filled with a middle value.
4. A group that is too thin returns nothing at all. The app then shows the bare number.

## Worked example

Name SEMI6 on the self-test frame:

| Number | What it means | Value | Percentile | Group | Names |
|---|---|---|---|---|---|
| P/E | price against earnings | 20.10 | 100 | Semiconductors | 10 |
| Altman Z | Altman safety score | 3.12 | 100 | Semiconductors | 10 |
| FCF/EV % | free cash flow against price | 4.72 | 89 | Semiconductors | 10 |
| 3Y Vol % | 3-year volatility | 26.15 | 67 | Semiconductors | 10 |
| Composite Score | composite score | 50.76 | 44 | Semiconductors | 10 |
| P/B | price against book value | 4.36 | 11 | Semiconductors | 10 |
| ROE % | return on equity | 4.26 | 0 | Semiconductors | 10 |

> Its best rank is price against earnings: the highest of Semiconductors (10 names). Its weakest is return on equity: the lowest (the bottom fifth).

## Limits

- The industry label comes from the app's company data (Yahoo and SEC names). Some names have no industry, so they fall back to the sector.
- `data/sectors.csv` holds the 11 GICS sectors, not industries. It is used for the sector fallback, not for the industry name.
- A group of 8 is a low bar. A percentile from 8 names moves easily; the app shows N so the user can see how thin the group is.
- This is a relative score. A cheap name in an expensive industry can still be expensive in absolute terms.

## Self-test

| Check | Result | Detail |
|---|---|---|
| low P/E scored above high P/E | PASS | 100.0 > 0.0 |
| 5-name industry returns no rows | PASS | 0 rows (min_names=8, no sector fallback available) |
| missing value is skipped | PASS | 0 rows for that number |
| a loss-making P/E is dropped | PASS | 0 rows |
| percentiles inside 0-100, N >= 8 | PASS | range 0-100 |
| sentence names the industry | PASS | Its best rank is price against earnings: the highest of Semiconductors (10 names). Its weakest is return on eq |

6 of 6 checks pass.
