# What is left to do, and how it compares with a large institution

Measured 2026-12-16. The comparison uses what the firms publish: AQR papers,
WorldQuant's 101 formulaic alphas, the QuantConnect LEAN documents, Zipline's
documents, and Man Group's and Point72's open-source code. Firms do not publish
their research code, so this is a comparison of method, not of private systems.

## Part 1: what is left

| # | Item | Size | Why it matters |
|---|---|---|---|
| 1 | Names with no price file | 22 | Their rows are missing from the panel, which flatters delisted names |
| 2 | Members with no panel row, any reason | 114 | 42 have a price series that stops early; 12 have no annual assets, net income and shares in the filing |
| 3 | Undated membership ends | **Fixed 2026-12-16** | 20 duplicate old-ticker rows removed and 3 stale end dates fixed; July 2019 is now 505 members, not 524 |
| 4 | Second membership spells | AA, ALK, AIV and others | The file holds the first spell only, so a name that rejoined looks gone |
| 5 | Delisting returns | all 114 | A row is dropped instead of charged a delisting loss. CRSP work uses -30% (NYSE/Amex) and -55% (Nasdaq) when the true return is missing |
| 6 | Restatement vintages | whole facts layer | We keep one value per tag with its filing date. A vendor keeps initial, final and restated values |
| 7 | Liquidity filter | none | No market-cap, dollar-volume or price floor before a name enters the fifth |
| 8 | Cost model | fixed 20 bp a side | AQR's live momentum cost 6.4 bp for US large cap and 18.3 bp for US small cap; costs also grow with order size |
| 9 | Short side and borrow | none | The app is long-only, so borrow fees and recalls do not apply yet |
| 10 | S&P 600 panel | built, thin (3,265 rows, 414 names) | The mix loses 0.9 pts there, so the S&P 500 edge does not carry over. 629 of 1,685 spells have a CIK |
| 11 | Live scan | 2 saved scans | The newest saved scan has an Accruals column; the older manual scan is smaller |

Items 1, 2 and 3 are data. Items 5 to 9 are method choices that change the
answer. Nothing here is hidden: each one appears in `reports/data_check.md`, the
record, or the panel reasons.

Three of them are measured now, in `reports/sensitivity.md`:

- **Cost (item 8).** The gap runs from +2.6 pts at no cost to +2.1 pts at 60 bp
a side. It stays positive. At AQR's measured large-cap rate it barely moves.
- **Size (item 7, partly).** A $500m floor keeps +2.5 pts, a $2bn floor keeps
+2.4 pts against +2.5 for all names. The result is not built on small names.
A dollar-volume floor cannot be tested: the Yahoo files hold no volume.
- **Delisting (item 5).** Put the names that left back into the member average at
0% and the gap is +3.5 pts; at -30% it is +5.5 pts. So the published +2.5 pts is
the low end, not the high end. The range is the honest answer until a paid
archive supplies the real delisting returns.

## Part 2: how we compare, area by area

| Area | What an institution does | What we do | Rating |
|---|---|---|---|
| **Universe** | Rebuild the index as it stood each day, with removals and failures (LEAN's dynamic universes, Zipline asset lifetimes) | Dated S&P 500 spells, 861 rows, 2010-2025 | **At par in method, under in data**: duplicate tickers removed, missing rejoin spells |
| **Point-in-time facts** | Timestamped vintages down to the filing, kept when restated | Every field carries its filing date and a row uses only facts filed by the cut date | **At par on the rule, under on depth**: one vintage, no restated copy |
| **Delisting treatment** | Terminal return applied, not a dropped row | Row is dropped when the price window stops short | **Under par** |
| **Overfitting control** | Disclose every trial, deflate the Sharpe, test out of sample | Ledger of 3,325 trials, deflated Sharpe with the count, walk-forward, bootstrap | **At par**: AQR asks for exactly this, and we publish the failed windows (0 of 2) |
| **Multiple testing** | Harvey-Liu-Zhu t > 3 rule | p after correction is reported for every signal and is 1.000 for the winner | **At par in reporting**; the honest result is that the edge is not proven |
| **Costs** | Calibrated from own fills, size dependent | Fixed 20 bp a side, disclosed | **Under par**, and it is the conservative side |
| **Liquidity and capacity** | Dollar-volume floor, participation limit, stress case | None | **Under par** |
| **Shorting** | Dated borrow, fees, quantity | Not modelled, long-only | **Not applicable yet** |
| **Code and tests** | Production pipelines, CI, monitoring | One `data_check` with 86 pass, 1 warn and 0 fail; the app draws headless in it; every panel row records its sources | **At par for a small shop**: a check that cannot pass blind, and a build that stops on a bad balance sheet |
| **Data scale** | Millions of securities, decades, many fields | 1,814 cached filings, 1,947 price files, 6,824 rows | **Far under par**, by cost, not by choice |

## Part 3: the verdict

- **Superior to most public backtests** in one way: it says what it cannot
  measure. The trial count, the failed walk-forward windows, the empty gross
  margin and the 114 missing members are all in print.
- **At par with a small professional research shop** on research hygiene:
  point-in-time joins, dated universe, cost sensitivity, deflated statistics.
- **Under par on the things that cost money**: delisting returns, restatement
  vintages, liquidity, and a cost model from real fills. A paid archive
  (Sharadar, MarketParquet) closes 1, 2, 5 and 6 at once, which is why it stays
  on the list.

The standard to hold is not "look like a hedge fund". It is: make every
timestamp, universe decision, delisting choice, trial and cost assumption
visible, then show how much the answer moves when they get worse. Items 5, 7 and
8 are the next three tests to run, because each moves the +2.5 points figure.
