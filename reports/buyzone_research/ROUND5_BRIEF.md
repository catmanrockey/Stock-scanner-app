# Round-five buy-zone research brief — 2026-12-29

Read `WHAT_WE_TRIED.md` in full first. It lists every method family already
tested and the limits of the saved data. Also read this brief: it describes the
app and the exact new direction.

## The user's request for round five (verbatim intent)

- "swk spok and ecpg all seem near highs" — study whether near-high names can
  be bought safely.
- "study warren buffet Charlie hunger and any other good investers trades what
  price did they buy what was that stocks prices for the year before and the
  year after. study as many as you can. use workers and ask Gemini to use
  workers and do the same. explained everything we have already done and show
  them the app so we can continue from where we are not look at stuff we
  already tryed."
- "we can refine the buy zone even if we come up with a working buy zone that
  doesnt use the passing tests thats fine if it works."
- "lets find a buy zone that works. research until each worker has 10 ideas
  then collectively go over all the ideas until we have a good one. if its not
  good go back and repeat the entier process until we have something."

So: no requirement to keep the 13 "passing tests" count. A new buy-zone rule
may be purely about price, investor behaviour, fundamentals or structure, as
long as it is honest and tested. Keep the frozen score, weights, ranks, bucket,
buy-zone rule, alerts, `reports/decisions.md` and existing reports unchanged.
Research outputs only.

## Show them the app — what exists today

- The app is a Streamlit scanner in `android_scanner_app.py` (about 12,500
  lines; not edited by research rounds). Run it with `.venv/bin/streamlit run
  android_scanner_app.py` if needed, but do not edit it.
- Main scan tabs: Top 10 picks, Core Quality, Tactical, International, Top 10
  by industry, Top 3 per test, Scan history, Test leaders, Track record &
  proof, New filings, Investor methods.
- The **frozen method** (from `reports/decisions.md`, frozen 2026-12-13):
  four-signal mix = book/market + gross profit/assets + accruals + Ohlson O,
  equal weight, hold the best fifth for one year, rebalance in June. The
  3,325-method search is closed. Only forward record, data quality, bug fixes
  and clearer words are allowed in production. Do not promote a new scored
  method from this research. **We are researching a buy-zone/timing rule, not
  reopening the frozen score.** Any new rule is research-only and must be
  labelled as such.
- `Status` and `Safe Buy / Stop` are frozen fields. `IN BUY ZONE` needs Core
  Quality bucket, price at or below the safe buy, Quality Score 50+ (65+ to
  open from another status), PASS Quality Gate, complete risk evidence, and no
  blocking risk or missing-evidence flag. `Safe Buy / Stop` = fair value times
  a safety margin. The frozen fields are shown as-is and must not be changed.
- The app also has two research-only safe-buy columns (not frozen):
  `Refined safe buy` (`tools/refined_buyzone.py`) and `Strict safe buy`
  (`_strict_safe_buy` in `android_scanner_app.py`, lines ~300-350). The strict
  check caps at 85% of the 52W high and the analyst-target safe, and returns
  WAIT below the 200-DMA, on negative 12-1 momentum, on P/E > 12.5 (earnings
  yield < 8%) or on non-positive ROE. It can say NO SAFE BUY or WAIT.
- Investor methods tab (`tools/investor_methods_ui.py`, `tools/investor_methods.py`)
  shows famous-investor checklists, a 13F smart-money view and a trade-history
  lessons table. Big-investor data: `data/smart_money.json`,
  `data/smart_money_overlap.csv.gz`, `data/investor_13f_history.csv.gz`,
  `tools/smart_money.py`, `tools/fetch_13f_history.py`.
- Current snapshot `data/whole_market_scan.csv.gz` (2026-12-28): 6,540 rows,
  18 `IN BUY ZONE`. A 39-name whole-market research watchlist is in
  `reports/buyzone_research/scorecard_watchlist.csv` (dip 15-45% off high,
  good data >=5/6, >=10/13 checks, no hard bad-news flag; not a buy signal).
- **SWK, SPOK, ECPG** are the three clean-news, above-200-DMA names on that
  research watchlist. Facts from the scan:
  - SWK: $102.17, 52W high $122.68 (16.7% off), 200-DMA $88.74, status
    "Tactical (no buy zone)", 10/13 checks, 5/6 good data.
  - SPOK: $10.90, 52W high $13.97 (22.0% off), 200-DMA $10.35, status
    "Cheap, but not Core Quality", 10/13 checks, 5/6 good data.
  - ECPG: $97.82, 52W high $126.74 (22.8% off), 200-DMA $91.39, status
    "Cheap, but not Core Quality", 10/13 checks, 5/6 good data.
  They are above their 200-DMA but **16.7-22.8% below their 52W high**, so they
  are "near the high" only in the loose sense; they are pullbacks in a trend,
  not new-high breakouts. None has a frozen safe buy. They are examples to
  study, not buy signals.
- Current example of the original complaint: BBY $92.65, frozen safe $95.10,
  fair value $121.92, analyst target $99.95, 52W high $107.54 (13.8% off),
  only a shallow dip and above the analyst-target ceiling.

## Already tried — do not repeat (read WHAT_WE_TRIED.md for details)

Rounds 1-4 tested over 300 rule-universe comparisons with 0 strict passes:
simple EY/book/FCF/Graham/PEG value floors; 52W-high / 200DMA / RSI /
vol-scaled caps and their AND-combinations; pass-count scorecards (round 4:
pass count has near-zero rank correlation with next-year return); "dip + good
data" interactions (good data did not work better in dips); news/short/insider
single gates; path/drawdown/mean-reversion/vol/seasonality; rank ensembles,
voting, walk-forward ridge/logistic; market-regime overlays; stop/target/trim
and sizing rules; single-quarter 13F signals (6 quarters only, 0 robust).
The only repeatable-looking directions are exploratory: `off-high >=15%` plus
`above 200-DMA` (round 3: +4.63 pp, t 2.79, 46.5% beat universe, Bonferroni
p 0.06) and the near-high veto. **Do not just re-run these.** A new design
must add genuinely new data (for example 10+ years of 13F trade history) or a
new rule structure (price band/ladder, investor-entry-relative zone, etc.).

## New angle for round five: learn from great investors' actual entries

Saved 13F data is only 6 quarters (2025-06-30 to 2026-09-30, 30 managers).
Cached SEC filing metadata (`cache/smart_money/filings_*.json`) covers many
years for many managers (Harris from 1999, Baupost 1999, Akre 2000, Fairfax
2010, Dodge 2006, Third Point 1999, Berkshire 2017 in recent plus an older
submissions page back to 1998, Daily Journal/Munger CIK 0000783412 has 54 13F
filings from 2013). SEC EDGAR is free and reachable from this VM. A worker can
fetch a long history (target 2010-06-30 to 2026-09-30 or all available) for
active/value investors and Munger's Daily Journal (CIK 783412; ticker DJCO),
using `tools/fetch_13f_history.py` helpers and `tools/smart_money.py`
(`_filings_13f`, `_fetch_filing`) with `--output-history`/`--output-trades`
pointed into the worker's own scratch folder. Do not overwrite production
`data/investor_*` files. Raw cache may go under
`cache/smart_money/history_raw/` (ignored). Keep SEC calls polite (<=10/s,
User-Agent set).

Crucial 13F limit: **13F shows quarter-end holdings, not trade date or price
paid.** "What price did they buy" can only be answered with the reported
quarter-end price per share (value / shares) and the quarter-end close, then
compare with the stock price 1 year before and 1 year after the first reported
quarter. State this limit every time. Do not call it the actual purchase price.

Useful price data: `scratch/worker_price/price_panel.parquet` (month-end
2010-01 to 2025-11, 1,738 tickers, close, 52W high, 200DMA, RSI, 12-1 mom,
forward 3/6/12m returns), `cache/daily_*.csv` / `cache/tiingo2_*.csv` (long
daily adjusted closes, 1,766 tickers, many from 2009-2010), and
`data/factors.csv` (Fama-French market returns 1927-2026) for excess returns.
Annual panels (`data/panel.csv`, `panel_mid.csv`, `panel_sp600.csv`) and
`tools/safe_buy_eval.py` are the shared test harness (use `evaluate_mask`).
`scratch/worker_composite/common_panel.csv.gz` has 12,789 annual rows with
price features.

## How to judge "works"

- **Strict (proven) bar** — the existing protocol in `tools/safe_buy_eval.py`:
  >=5 names in an active year on average, active in >=60% of years, positive
  winsorised yearly excess vs the same-year universe, positive in both
  halves, shuffle p<=0.10, Bonferroni p<=0.05 counting every rule and universe
  tried, worst year not worse than -15 pp, beat-universe >50%; plus a
  pre-registered forward test for real promotion. No production rule changes
  in this round.
- **Promising (exploratory) candidate** — positive mean excess in both
  halves, in large **and** mid caps (small-only does not count), positive
  average active-year excess in at least 60% of years, >=5 names per active
  year, worst year >= -15 pp, beat-universe >50%, and a clear economic reason.
  Label it exploratory, never proven.
- A rule must be allowed to return zero names / NO SAFE BUY / WAIT. Missing
  data fails closed. Never tune thresholds on the test period. Count every
  idea tried (Bonferroni denominator), even the failed 10.
- A "good" new buy-zone rule can be price-only, investor-based, fundamental,
  a price band or a staged rule, and does not need to use the 13-test count.
  It must beat the same-year universe and not be driven by one year, one
  universe or a handful of names.

## Round-five cycle 1 workers (each owns only its own folder and report)

Every worker must produce **exactly 10 pre-registered ideas** in a table
(name, rule in words, exact formula, data, date range, n, excess, t, halves,
worst year, beat-universe %, pass/fail, failure reason), test them all, and
write a plain-English report under `reports/buyzone_research/`. Pre-register
the 10 before looking at results where possible; report every test.

1. **investors** — `scratch/worker_round5_investors/`,
   `reports/buyzone_research/worker_round5_investors.md`.
   Fetch long 13F history (2010 or all available to 2026-09-30) for Buffett/
   Berkshire, Munger/Daily Journal, and as many other value/active investors as
   data allows (Baupost, Himalaya/Li Lu, Dalal/Pabrai, Akre, Fundsmith, Fairfax,
   Harris/Oakmark, Dodge & Cox, Pershing/Ackman, Appaloosa/Tepper, Third
   Point/Loeb, Icahn, Duquesne/Druckenmiller, Scion/Burry, etc.). Build one
   trade/entry table: first-reported buy quarter, reported price/share,
   quarter-end close, price 1 year before, 1 year after, 2 years after, 1y
   forward excess vs market, dip state at entry (% off 52W high, above/below
   200-DMA, 12-1 momentum, RSI), position weight/value. Show at least 25
   concrete examples (Buffett, Munger and others) in a table. Answer: did great
   investors buy in dips or near highs? Above or below 200-DMA? What happened
   the year before and the year after? Then list 10 investor-based buy-zone
   ideas (for example: buy when price is within X% of the reported investor
   entry price; invest alongside new cluster buys; copy a value manager's new
   position only after a dip; entry-to-now drawdown zones; time since entry)
   and test what the data allows. Clearly separate the descriptive history
   from any tested rule. Do not overwrite `data/investor_*`.
2. **path** — `scratch/worker_round5_path/`,
   `reports/buyzone_research/worker_round5_path.md`.
   10 new **price-path** buy-zone ideas that do not use the pass-count. Focus
   on the SWK/SPOK/ECPG profile (pullback of 10-25% off high while above
   200-DMA) and genuinely new structures: pullback depth+speed, base/consol-
   idation, higher lows, distance to 52W high bands, moving-average slope,
   recovery off the low, volatility contraction, drawdown age, trend re-entry
   (cross back above 200DMA), 10-25% off-high bands, etc. Test on the month-end
   price panel and/or annual panels with price features. 10 pre-registered
   ideas; strict + exploratory results; say if none works.
3. **fundamentals** — `scratch/worker_round5_fundamentals/`,
   `reports/buyzone_research/worker_round5_fundamentals.md`.
   10 new **fundamental/valuation** buy-zone ideas that do not use the
   pass-count. New angle: not more thresholds on EY/fscore/pass counts, but
   e.g. "quality at 10-25% off high", valuation percentile bands, ROIC
   persistence, capital allocation/shareholder yield, balance-sheet safety in
   pullbacks, earnings stability, owner earnings, margins vs history, growth
   at a fair price, FCF yield vs bond (equity risk premium), etc. Include a
   direct study of SWK/SPOK/ECPG-style names: among names 10-25% off high and
   above 200DMA, which fundamentals predict next-year excess? 10 pre-registered
   ideas, tested on annual panels. No headline rule is assumed.
4. **structure** — `scratch/worker_round5_structure/`,
   `reports/buyzone_research/worker_round5_structure.md`.
   10 new **buy-zone structure** ideas (how a buy zone is defined, not a new
   test count): price bands/ladders based on 52W high, 200DMA, ATR or
   volatility; staged entries (e.g. buy 85%/75%/65% of high in thirds);
   "wait for the dip to the safe buy" vs "buy quality at fair price"; time
   in zone; re-entry after loss; use of intra-year lows from daily prices
   (not just annual snapshots); combining a dip-trigger with a limit price;
   zone durability / avoiding falling knives. Test on saved daily/Tiingo
   closes and annual panels, with turnover/cost sanity. 10 pre-registered
   ideas; strict + exploratory results.

## Lead work and iteration

- Gemini is asked for the same worker plan and 10 ideas per worker (saved in
  `gemini_round5_ideas.md`). Workers should read it if present but are not
  bound by it; their own 10 ideas are the main deliverable.
- Lead reviews all ideas from all workers in one table, checks for duplicates
  and data errors, picks the best candidate(s), and records the decision in
  `round5_summary.md`. If no idea is good (strict or promising), the lead
  starts a second cycle with fresh workers and new designs, using the round-5
  failures as the new "do not repeat" list. That loop repeats until a good
  buy zone is found or the data limit is clear. Never lower the bar to make an
  idea look good, and never change frozen files.
- Update `WHAT_WE_TRIED.md` at the end of each cycle.
