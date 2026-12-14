# Decisions: the method is frozen

Frozen on 2026-12-13. This file is the record of what we will do next, and what
we will stop doing.

## The frozen method

> **Read the next two sections as the 2026-12-13 record.** Their spreads (+4.6,
> +4.4, +1.4) are from that day's frames panel. Today's values are in the dated
> blockquote under "What it measured" and in `reports/record.md`.

**App four-signal mix:** book/market + gross profit/assets + accruals + Ohlson O.
Equal weight. Hold the best fifth of the scan for one year. Rebalance in June.

Why this one:

- The app can compute all four parts today, from the filings it already reads.
- It was tested before it was chosen. It sits on a list of six methods written
  down in advance, not on the top of a search.
- It keeps the most usable history. The biggest large-cap spread in the grid,
  book/market + accruals + low net operating assets at +4.6 points, falls to
  0.0 in mid-caps. Piotroski + shareholder yield + low PEG holds better (+4.4
  and +1.4), but a PEG is filled for only 53% of the panel, so half the names
  cannot be scored. A method that cannot score half the list is not a method.

## What it measured

> **Decision log of 2026-12-13.** Every number in this file is from that day's
> short-list run, on the frames panel of 4,700 rows. It is kept as the record of
> why a method was frozen, not as a current result. Today's numbers: the frozen
> mix is +3.2 points a year, 10 of 16 years, on 6,776 rows and 669 names
> (`reports/record.md`). The walk-forward test passes 1 of 2 windows on pooled
> ranks and 0 of 2 when each year is ranked on its own, so it is not passed.
> The deflated Sharpe in the table below is that day's 0.63 against a bar of
> 0.90; on today's panel it is 0.39 against 0.77, so 3% (`reports/robustness.md`).

| Test | Result | Read |
|---|---|---|
| Spread over the average member, after 10 bp a side | **+4.3 points a year**, 11 of 16 years (2010-25) | real in the sample, small |
| After costs on the six-method short list | **+5.1 points a year** (mean; +4.3 all years compounded), 11 of 16 years | costs are not the problem |
| 2010-17 and 2018-25, after costs | **+3.1 and +5.5** | both halves positive |
| t and p on the short list | t 1.84, p 0.033 one-sided by the normal curve, 0.043 by exact t | sits between 3% and 5%, not under 1% |
| p after six chosen tests | **0.197** | does **not** clear the bar |
| Bootstrap, 2,000 draws, compounded | **passes**: 100% above zero, range +2.2 to +9.0 | not one lucky year |
| Walk-forward, weights frozen | **passes in 1 of 2 windows**: 2017-20 -4.8 (1/4 years), 2021-25 +2.5 (4/5) | fails |
| Deflated Sharpe after 3,325 tries | **fails**: 0.63 against a bar of 0.90, so 14% | fails |

Source: `reports/factor_lab.csv`, `reports/preset_methods.md`,
`reports/robustness.md`.

## The search is closed

3,325 methods were tried on this panel: 2,062 in the published grid (23 singles,
253 pairs, 1,771 triples, the all-in mix, 14 presets), 63 subset mixes, and 1,200
random weight mixes. The grid corrects each family by its own size (23, 253,
1,771, 1, 14), so a "corrected p" from the one-row all-in family is not corrected
at all. Corrected within its family, the smallest p is **0.131** (low net
operating assets + low share issuance + free cash flow/assets, raw p 7.4e-5 in
the 1,771-row triple family). Corrected across all 2,062 grid rows it is
**0.153**. Either way it is far above 0.05. A larger search finds a bigger
number, not a better method.

> **Correction, 2026-12-14.** This paragraph said 0.311 for "earnings yield +
> low net operating assets + free cash flow/assets". 0.311 is the raw p of
> "Quality minus Junk (AQR): profit, safety", a published preset, and the named
> method was not the smallest. The two figures above come from
> `reports/factor_lab.csv`.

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
| Best by the rule (14 configurations written first) | Shareholder yield | +2.7 | +3.7 |
| Biggest large-cap spread in the whole grid | book/market + accruals + low net operating assets | +4.6 | 0.0 |
| Best of the whole grid by its weaker spread | book/market + accruals + free cash flow/assets | +4.2 | 0.1 |

Read it this way: the biggest large-cap number does not carry over (+4.6 to
0.0). The method with the best weaker spread in the whole grid scores +4.2 and
+0.1, but it was not one of the 14 written down in advance, so it is a finding,
not the rule. The rule still lands on the simplest idea: cash paid to owners.
