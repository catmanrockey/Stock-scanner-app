# What is left to do, and how it compares with a large institution

Measured 2026-12-13, numbers refreshed 2026-12-14 from `data/panel.csv`,
`sp500_membership.csv`, `reports/missing_prices.md`, `reports/sensitivity.md`
and `reports/data_check.md`. The comparison uses what the firms publish: AQR
papers, WorldQuant's 101 formulaic alphas, the QuantConnect LEAN documents,
Zipline's documents, and Man Group's and Point72's open-source code. Firms do
not publish their research code, so this is a comparison of method, not of
private systems.

## Part 1: what is left

| # | Item | Size | Why it matters |
|---|---|---|---|
| 1 | Members with no row because they have no price file | 20 in `reports/missing_prices.md`; 38 across all 212 members with no row (37 after the KFT to MDLZ rename); 47 of the 881 members have no price file at all | Their rows are missing from the panel, which flatters delisted names |
| 2 | Members with no panel row, any reason | 212 | 42 are still on the list today. `reports/missing_prices.md` gives the reason for 131 of the 212: 42 price window ends early, 27 no annual assets/net income/shares, 20 no price file, 14 usable-looking, 11 a price file that exists but is unusable, 6 no CIK, 6 no cached filing, 5 under 3 years. The two pages count different sets, so the table does not add to 212. |
| 3 | Undated membership ends | 18 rows carry the build-day date | The list keeps one company twice and counts 524 members in 2019 |
| 4 | Second membership spells | AA, ALK, AIV and others | The file holds the first spell only, so a name that rejoined looks gone |
| 5 | Delisting returns | all 212 | A row is dropped instead of charged a delisting loss. CRSP work uses -30% (NYSE/Amex) and -55% (Nasdaq) when the true return is missing |
| 6 | Restatement vintages | whole facts layer | We keep one value per tag with its filing date. A vendor keeps initial, final and restated values |
| 7 | Liquidity filter | none | No market-cap, dollar-volume or price floor before a name enters the fifth |
| 8 | Cost model | fixed 10 bp a side | AQR's live momentum cost 6.4 bp for US large cap and 18.3 bp for US small cap; costs also grow with order size |
| 9 | Short side and borrow | none | The app is long-only, so borrow fees and recalls do not apply yet |
| 10 | S&P 600 panel | built, thin (3,227 rows, 414 names) | The mix loses 1.1 pts there, so the S&P 500 edge does not carry over. 629 of 1,685 spells have a CIK |
| 11 | Live scan | 1 old saved scan | The frozen method is scored on one file with no Accruals column |

Items 1, 2 and 3 are data. Items 5 to 9 are method choices that change the
answer. Nothing here is hidden: each one appears in `reports/data_check.md`, the
record, or the panel reasons.

Three of them are measured now, in `reports/sensitivity.md`:

- **Cost (item 8).** The gap runs from +3.3 pts at no cost to +2.8 pts at 60 bp
a side. It stays positive. At AQR's measured large-cap rate it barely moves.
- **Size (item 7, partly).** A $500m floor keeps +2.9 pts, a $2bn floor keeps
+2.9 pts against +3.2 for all names. The result is not built on small names.
A dollar-volume floor cannot be tested: the Yahoo files hold no volume.
- **Delisting (item 5).** Put the names that left back into the member average at
0% and the gap is +3.8 pts; at -30% it is +5.0 pts. So the published +3.2 pts is
the low end, not the high end. The range is the honest answer until a paid
archive supplies the real delisting returns.

## Part 2: how we compare, area by area

| Area | What an institution does | What we do | Rating |
|---|---|---|---|
| **Universe** | Rebuild the index as it stood each day, with removals and failures (LEAN's dynamic universes, Zipline asset lifetimes) | Dated S&P 500 spells, 881 tickers, 2010-2025 | **At par in method, under in data**: 18 undated ends, missing rejoin spells |
| **Point-in-time facts** | Timestamped vintages down to the filing, kept when restated | Every field carries its filing date and a row uses only facts filed by the cut date | **At par on the rule, under on depth**: one vintage, no restated copy |
| **Delisting treatment** | Terminal return applied, not a dropped row | Row is dropped when the price window stops short | **Under par** |
| **Overfitting control** | Disclose every trial, deflate the Sharpe, test out of sample | Ledger of 3,325 trials, deflated Sharpe with the count, walk-forward, bootstrap | **At par**: AQR asks for exactly this, and we publish the failed windows (0 of 2) |
| **Multiple testing** | Harvey-Liu-Zhu t > 3 rule | p after correction is reported for every signal: 1.000 for 2,054 of the 2,062 grid rows, 0.859 for the frozen mix, 0.169 for the highest-spread mix, 0.131 at the smallest | **At par in reporting**; the honest result is that the edge is not proven |
| **Costs** | Calibrated from own fills, size dependent | Fixed 10 bp a side, disclosed | **Under par**, and it is the conservative side |
| **Liquidity and capacity** | Dollar-volume floor, participation limit, stress case | None | **Under par** |
| **Shorting** | Dated borrow, fees, quantity | Not modelled, long-only | **Not applicable yet** |
| **Code and tests** | Production pipelines, CI, monitoring | One `data_check` with 51 pass, 4 warn and 0 fail; the app draws headless in it; every panel row records its sources | **At par for a small shop**: a check that cannot pass blind, and a build that stops on a bad balance sheet |
| **Data scale** | Millions of securities, decades, many fields | 2,320 cached filings (3,920 files with their date sidecars), 2,619 price files, 6,776 rows | **Far under par**, by cost, not by choice |

## Part 3: the verdict

- **Superior to most public backtests** in one way: it says what it cannot
  measure. The trial count, the failed walk-forward windows, the empty gross
  margin and the 212 missing members are all in print.
- **At par with a small professional research shop** on research hygiene:
  point-in-time joins, dated universe, cost sensitivity, deflated statistics.
- **Under par on the things that cost money**: delisting returns, restatement
  vintages, liquidity, and a cost model from real fills. A paid archive
  (Sharadar, MarketParquet) closes 1, 2, 5 and 6 at once, which is why it stays
  on the list.

The standard to hold is not "look like a hedge fund". It is: make every
timestamp, universe decision, delisting choice, trial and cost assumption
visible, then show how much the answer moves when they get worse. Items 5, 7 and
8 are the next three tests to run, because each moves the +3.2 points figure.
