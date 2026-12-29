# Round-five, cycle 2 — brief

Date: 2026-12-29. Read `WHAT_WE_TRIED.md`, `ROUND5_BRIEF.md`, and
`gemini_round5_ideas.md` first. This adds the cycle-1 results and the new
worker assignments. Research only: do not change the frozen score, weights,
ranks, bucket, buy-zone rule, alerts, `reports/decisions.md`, app files,
production data or another worker's files. Use `/tmp/venv/bin/python`.

## Cycle 1 result (40 ideas, 4 workers, 0 good)

All reports are in `reports/buyzone_research/worker_round5_*.md`.

- **investors** (`worker_round5_investors.md`): fetched long 13F history for
  22 investors: 1,041 filings, 54 quarter-ends 2013-06-30..2026-09-30, 57,772
  mapped stock rows. Data and shared scripts are in
  `scratch/worker_round5_investors/` (`holdings_long.csv.gz`, `entries.csv.gz`,
  `new_entries.csv.gz`, `new_ticker_period_events.csv.gz`,
  `entries` have fund, ticker, period, filed, action, value, weight,
  reported_price_share; `examples_table.csv` has 63 examples).
  - Great investors mostly buy **near highs in an uptrend**: 3,258 priced NEW
    positions, median **9.9% off the 52W high**, 38.6% >=15% off high, 64.9%
    above the 200-DMA; median prior year +14.5%; next year median +14.3%,
    median excess vs market -1.9 pp, 47.4% beat market. Near-high (0-10% off
    high) buys had the best beat rate, 49.7%.
  - Buffett: 61 priced NEW buys, median 9.0% off high, 62.3% above 200-DMA,
    median next-year excess -1.0 pp, 47.5% beat. First Apple buy 2016 Q1:
    reported $109.00, 16.6% off high, below 200-DMA, next year +34.6%
    (+15.3 pp vs market).
  - Munger / Daily Journal: only one NEW buy in the window, Alibaba 2021 Q1 at
    reported $226.73 (28.5% off high, below 200-DMA), one year later about
    $102 (-52%).
  - 10 investor rules R01-R10 tested (annual July decision, signal only from
    filings filed by decision date). None is good. R02 (Value fund NEW/ADD +
    above 200DMA) was strict only in the large panel, then failed the broad
    price universe, current large-cap tier, mid caps and price-derived
    returns. R03 (within 10% of entry + above 200DMA) was +0.5 pp primary,
    large +3.3, mid +10.8, small +34.3, t~0.3. R04 (price 5% below entry) was
    thin and negative. Copying Buffett/Munger (R08) was negative. Rules
    R01-R10 are now "already tried" and must not be repeated.
- **path** (`worker_round5_path.md`): 10 price-path rules R01-R10, 40 tests,
  0 strict, 8 exploratory, 0 promising. Best: R10 `recent_high_pullback`
  (10-25% off high + above 200DMA + 52W high set within 126 days): all +2.64
  pp (t 1.56), halves +0.82/+4.45, worst -8.61 pp, large +1.52, mid +2.87,
  beat-universe 45.5%, Bonferroni 1.00. R07 `higher_low_pullback` +1.45 pp.
  R09 tight 5-15% base near high was negative in every universe.
- **fundamentals** (`worker_round5_fundamentals.md`): 10 rules F01-F10 on the
  10-25% off-high + above-200DMA pullback band, 30 comparisons, 0 strict,
  1 small-only exploratory (F06, worst -25.6 pp). No rule positive in both
  large and mid. The pullback band alone was weak (large -1.42, mid +0.68,
  small +0.69 pp).
- **structure** (`worker_round5_structure.md`): 10 structure rules S01-S10,
  30 tests, 0 strict, 3 exploratory core-only, 0 promising. Limit/staged
  entries lost to immediate purchase because of cash drag (-6.9 to -12.8 pp);
  S04 zone hold was one outlier year; S10 upper-half 52W range band +1.26 pp
  core but beat-universe 44.8% and weaker than off15+above200.
- **Gemini** (`gemini_round5_ideas.md`): 40 idea sketches, mostly repeats of
  prior work; useful new ones are "Price-to-Report" (tested as R04), "frozen
  4-signal mix as the universe then apply timing filters", and using the
  filing date rather than quarter end.

**Best exploratory direction still standing (round 3):** `off-high >=15%`
plus `above 200-DMA` (+4.63 pp, t 2.79, worst -6.31 pp, both halves positive,
bonferroni p 0.06, beat-universe 46.5%). It is not proven.

## Cycle-2 judging bar (same as cycle 1)

Strict = `tools/safe_buy_eval.py` passes_strict (with Bonferroni counting every
rule and universe you test). Promising = positive mean excess in both halves,
in large AND mid caps, >=60% positive active years, >=5 names per active year,
worst year >= -15 pp, beat-universe >50%, clear economic reason. Label
exploratory only. Missing data fails closed; a rule may return zero names.
Pre-register exactly 10 ideas before looking at results and report all of them
(including failures). No lookahead. Use a decision date at which the data was
actually public (filed date for 13F).

## Cycle-2 workers (each owns only its folder and report)

1. **entry_zone** — `scratch/worker_round5_entry_zone/`,
   `reports/buyzone_research/worker_round5_entry_zone.md`.
   Use the cycle-1 long investor history (read-only from
   `scratch/worker_round5_investors/`) to test 10 NEW **investor cost-basis /
   entry-price zone** ideas. Idea: a "smart-money cost basis" is estimated
   from the reported prices of a fund's NEW/ADD filings while it holds the
   stock (weighted by shares added, or a simpler last-reported-entry price).
   Only use filings **filed on or before** the decision date (13F is up to 45
   days late; use the filed date, not the quarter end). Test monthly or
   quarterly entry dates after the filing is public, not just annual July.
   Possible rules (define exactly 10): price at or below a value fund's
   estimated cost basis while the fund still holds; price within 0-10% /
   0-15% above cost; price >=15% below cost with above-200DMA; price near the
   average cost of >=2 value funds; cost-basis zone for all active funds;
   price below Buffett/Berkshire cost basis; fund adding while price is below
   its cost; only when no tracked fund is selling; price below cost and 10-25%
   off high; exit when price rises 30% above cost. Cite prior R03/R04/R10 and
   do not simply repeat them: the new part is estimated multi-quarter cost
   basis + filing-date actionability + monthly/quarterly cohorts, and
   holding-aware zones. Report strict/exploratory/promising in the broad
   price universe (large, mid, all) with same-year winsorised excess, halves
   (train<=2017/test>=2018), worst year, beat-universe, Bonferroni.
2. **playbooks** — `scratch/worker_round5_playbooks/`,
   `reports/buyzone_research/worker_round5_playbooks.md`.
   10 NEW rules that translate famous investor playbooks into exact buy-zone
   rules, tested on the saved annual panels with `tools/safe_buy_eval.py`.
   Examples (define exact 10, use only available fields): Buffett quality at a
   fair price (ROIC>=12%/ROE positive/FCF positive, 10-25% off high, above
   200DMA); Munger quality (ROIC>=15%, low debt, stable ROA); Lynch GARP
   (PEG<=1.0 + above 200DMA + 0-20% off high); Greenblatt magic formula
   (EBIT/EV and ROIIC ranks top 20-30% + above 200DMA); Schloss deep value
   (P/B<1, positive earnings, low debt, 15-35% off high); Neff (P/E below
   market/industry + EPS growth + trend); Minervini trend template (price
   above 50/200DMA, 200DMA rising, within 25% of 52W high, 30% above 52W low,
   RS rank); O'Neil CAN SLIM-like (earnings growth + relative strength +
   above 200DMA, 0-15% off high); Klarman margin of safety (EY/FCF yield high
   + asset value + above 200DMA); Marks distressed/credit (high yield/FCF +
   low leverage). Check WHAT_WE_TRIED.md and avoid repeating old rules; if a
   playbook overlaps an old test, state the exact difference. 10 pre-registered
   ideas, 3 universes, strict/exploratory/promising, failure reasons.
3. **frozen_timing** — `scratch/worker_round5_frozen_timing/`,
   `reports/buyzone_research/worker_round5_frozen_timing.md`.
   10 NEW rules that use the **frozen four-signal mix** (book/market +
   gross profit/assets + accruals + Ohlson O, equal weight, top quintile) as
   the quality universe and test whether a **buy-zone timing overlay**
   improves it. Compare each timing rule on top of the frozen top-quintile
   with (a) the frozen top quintile held each year and (b) the same-year
   universe. Rules (define exactly 10): frozen mix + 10-25% off high + above
   200DMA; frozen mix + 15% off high only; frozen mix + above 200DMA only;
   frozen mix + recent-high pullback; frozen mix + staged entry (buy half at
   15% off high, half at 25% off high, cash otherwise); frozen mix + buy only
   when market breadth/regime is weak (e.g., <40% of universe above 200DMA);
   frozen mix + volatility-scaled zone; frozen mix + 50DMA>200DMA; frozen mix
   + 10% drawdown from its own 52W high; frozen mix + buy every month in zone
   vs annually. Use only data known at the decision date. Report the frozen
   mix baseline yearly spread, the overlay spread, both halves, worst year,
   beat-universe, turnover/cost sanity, and strict/exploratory/promising.
   Check WHAT_WE_TRIED.md (round 3 ensemble/risk) and state clearly what is
   new. A zero-name / cash year is allowed; missing data fails closed.

## Lead review after cycle 2

The lead will put all cycle-1 and cycle-2 ideas in one comparison table,
check duplicates and errors, pick any good candidate, and write
`round5_summary.md`. If none is good, a cycle 3 starts with fresh designs
informed by the failures; never lower the bar or change frozen files.
