# Decisions: the method is frozen

Frozen on 2026-12-13. This file is the record of what we will do next, and what
we will stop doing.

## The frozen method

**App four-signal mix:** book/market + gross profit/assets + accruals + Ohlson O.
Equal weight. Hold the best fifth of the scan for one year. Rebalance in June.

Why this one:

- The app can compute all four parts today, from the filings it already reads.
- It was tested before it was chosen. It sits on a list of six methods written
  down in advance, not on the top of a search.
- It keeps the most usable history. The biggest large-cap spread in the grid,
  shareholder yield + free cash flow/assets + gross margin at +3.8 points,
  falls to -0.8 in mid-caps. Piotroski + shareholder yield + low PEG scores
  +1.3 in large caps and +1.4 in mid-caps, but a PEG is filled for only 53% of
  the panel, so half the names cannot be scored. A method that cannot score
  half the list is not a method.

## What it measured

Measured 2026-12-14 on the rebuilt panel (6,880 company-years, 669 names).
The bootstrap is recomputed on this mix's own yearly spread (2,000 draws, seed
7). The walk-forward freezes this mix's own weights. The deflated Sharpe is the
bar for the whole 3,325-method search, scored on the table winner.

| Test | Result | Read |
|---|---|---|
| Spread over the average member, after 10 bp a side | **+2.5 points a year** compounded (**+3.1** mean of the 16 yearly gaps), **8 of 16** years (2010-25) | small, and positive |
| Turnover | 45% of the basket changes a year; the cost is already inside the +2.5 | costs are not the problem |
| t and p on the six-method short list | t +1.40, p 0.080 one-sided by the normal curve, 0.090 by exact t | not under 5% |
| p after six chosen tests | **0.482** | does **not** clear the bar |
| Bootstrap of this mix's own yearly spread, 2,000 draws | **fails**: 93% of resamples keep it above zero, range -0.5 to +6.2 | not one lucky year, but not proven |
| Walk-forward, weights frozen | **passes in 0 of 2 windows**: 2017-20 +0.8 (2/4 years), 2021-25 +3.8 (2/5) | fails |
| Deflated Sharpe after 3,325 tries | **fails**: 0.38 against a bar of 0.71, so 13% | fails |

Source: `reports/factor_lab.csv`, `reports/preset_methods.md`,
`reports/robustness.md`, `data/record.json`.

## The search is closed

3,325 methods were tried on this panel: 2,062 in the published grid (23 singles,
253 pairs, 1,771 triples, the all-in mix, 14 presets), 63 subset mixes, and 1,200
random weight mixes. The grid corrects each family by its own size (23, 253,
1,771, 1, 14), so a "corrected p" from the one-row all-in family is not corrected
at all. Corrected across the whole grid, the smallest p is **0.311** (earnings
yield + low net operating assets + free cash flow/assets). That is far
above 0.05. A larger search finds a bigger number, not a better method.

`tools/method_search.py` and `tools/factor_lab.py` now stop and exit with code 2
while this file exists. Use `--force` only to re-check a result, not to hunt.

## Allowed now

1. **Forward record.** Every alert is logged. Score it at 3, 6 and 12 months
   against the same day's scan. `tools/score_alerts.py` does this.
2. **Data quality.** Fill the missing names, fix renames, keep the data check at
   zero failures.
3. **Bug fixes.** Anything that makes a shown number wrong.
4. **Clear words.** Explain every number on the screen in plain English.

## Not allowed now

1. New signals or new weight searches on the same 2010-2025 panel.
2. A new method promoted because it scored well in one half.
3. A caption that quotes a number the reports do not hold.

## What lifts the freeze

One of these two, and only these:

1. **A point-in-time fundamentals source.** Data that holds each figure as it was
   first reported, with no later restatement. That is a new sample, so a new
   search on it is honest work.
2. **Two full years of forward record** on the frozen method, scored against the
   same day's scan.

Until then, the answer to "is there a better mix?" is: we cannot tell from this
data, and more tries will only fool us.

## Which configuration holds in both universes

The app does not pick a "best" by eye. The rule is fixed: among the 14
configurations chosen in advance, take the one with the higher of its two
weaker spreads.

Measured 2026-12-14 from `reports/factor_lab.csv` and
`reports/factor_lab_mid.csv`.

| What | Method | Large caps | Mid-caps |
|---|---|---|---|
| Best by the rule (14 configurations written first) | Shareholder yield | +1.3 | +3.7 |
| Biggest large-cap spread in the whole grid | shareholder yield + free cash flow/assets + gross margin | +3.8 | -0.8 |
| Best of the whole grid by its weaker spread | low PEG + one-month reversal + ROIC | +2.4 | +2.9 |

Read it this way: the biggest large-cap number does not carry over (+3.8 to
-0.8). The method with the best weaker spread in the whole grid scores +2.4 and
+2.9, but it was not one of the 14 written down in advance, so it is a finding,
not the rule. It also needs a PEG, and the panel fills that for only 53% of its
rows. The rule still lands on the simplest idea: cash paid to owners.
