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
- It keeps the most usable history. The best-scoring method, Piotroski +
  shareholder yield + low PEG at +4.4 points, needs a PEG the app does not
  compute. A method the app cannot run is not a method.

## What it measured

| Test | Result | Read |
|---|---|---|
| Spread over the average member, after 10 bp a side | **+4.0 points a year**, 10 of 16 years (2010-25) | real in the sample, small |
| After costs on the six-method short list | **+4.8 points a year**, 10 of 16 years | costs are not the problem |
| 2010-17 and 2018-25 | **+3.0 and +5.0** | both halves positive |
| t and p on the short list | t 1.73, p 0.042 | clears one test |
| p after six chosen tests | **0.251** | does **not** clear the bar |
| Bootstrap, 2,000 draws | **passes**: 100% above zero, range +2.4 to +9.1 | not one lucky year |
| Walk-forward, weights frozen | **passes in 1 of 2 windows**: 2017-20 -4.8 (1/4 years), 2021-25 +2.6 (4/5) | fails |
| Deflated Sharpe after 2,062 methods | **fails**: 0.63, 55% | fails |

Source: `reports/factor_lab.csv`, `reports/preset_methods.md`,
`reports/robustness.md`.

## The search is closed

2,062 methods were tried on this panel. The best corrected p in the grid is
**0.404**. That is far above 0.05. A larger search finds a bigger number, not a
better method.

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

| What | Method | Large caps | Mid-caps |
|---|---|---|---|
| Best by the rule | Shareholder yield | +2.4 | +3.6 |
| Best of the whole search | Piotroski + shareholder yield + low PEG | +4.4 | +1.6 |
| Biggest large-cap spread | book/market + accruals + low net operating assets | +4.6 | 0.0 |

Read it this way: the search's favourite is strong in large caps and weak in
mid-caps. The only configuration that is strong in both is the simplest one:
cash paid to owners. That is also the one signal that was positive in both
universes.
