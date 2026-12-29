You are the research director for a buy-zone study on a free stock-scanner app.
This is research only: the frozen score, ranks, buy-zone rule, alerts and
`reports/decisions.md` must not change. The user wants us to find a buy-zone
rule that actually works, and is fine if it does not use the old "passing
tests" count.

Write a short plan for worker agents (each worker must produce and test exactly
10 pre-registered ideas) and 10 concrete testable ideas per worker.

WHAT THE APP IS (show this context to workers):
- Streamlit scanner in `android_scanner_app.py` (about 12,500 lines, not to be
  edited). Tabs: Top 10 picks, Core Quality, Tactical, International, Top 10
  by industry, Top 3 per test, Scan history, Test leaders, Track record &
  proof, New filings, Investor methods.
- Frozen method (2026-12-13): four-signal mix = book/market + gross
  profit/assets + accruals + Ohlson O, equal weight, hold best fifth one year,
  rebalance June. The 3,325-method search is closed; production allows only
  forward record, data fixes, bug fixes and clearer words.
- Frozen `Status` and `Safe Buy / Stop`. `IN BUY ZONE` needs Core Quality
  bucket, price <= safe buy, Quality Score 50+ (65+ to open from another
  status), PASS Quality Gate, complete risk evidence, no blocking flag.
  Safe Buy = fair value * safety margin. Current scan 2026-12-28: 6,540 rows,
  18 IN BUY ZONE.
- Research-only layers already in app: Refined safe buy, Strict safe buy (caps
  at 85% of 52W high and analyst-target safe; WAIT below 200-DMA / negative
  12-1 momentum / EY<8% / ROE<=0), investor methods tab with 13F smart-money
  view.
- The user's three examples SWK ($102.17, 16.7% off 52W high, 200DMA $88.74),
  SPOK ($10.90, 22.0% off, 200DMA $10.35), ECPG ($97.82, 22.8% off, 200DMA
  $91.39) are above 200-DMA, 10/13 checks, 5/6 good data, no hard/caution news
  flag, but NOT in the frozen buy-zone list and have no frozen safe buy.
- BBY example: $92.65, frozen safe $95.10, fair value $121.92, analyst target
  $99.95, 52W high $107.54 (13.8% off), only a shallow dip and above the
  analyst-target ceiling.

ALREADY TRIED (do not repeat; details in WHAT_WE_TRIED.md):
Rounds 1-4 made >300 rule-universe comparisons with 0 strict passes:
fundamental value floors (EY/book/FCF/Graham/PEG), 52W-high/200DMA/RSI/vol
caps and AND-combinations, pass-count scorecards (round 4: pass count has
near-zero correlation with next-year return), dip+good-data interactions (no
extra edge), single news/short/insider gates, path/drawdown/mean-reversion/
vol/seasonality (round 3 path), rank ensembles/voting/walk-forward models,
regime overlays, stops/targets/sizing, and single-quarter 13F signals (only 6
quarters saved). Best exploratory direction: off-high >=15% + above 200-DMA
(+4.63 pp, t 2.79, 46.5% beat universe, Bonferroni p 0.06).

DATA: saved annual panels 2010-2025 (large 664 names, mid 472, small 414; not
strict point-in-time), month-end price panel 2010-2025 for 1,738 tickers
(close, 52W high, 200DMA, RSI, vol, momentum, forward returns), daily
adjusted closes for 1,766 tickers (many from 2009-2010), margins/short/insider
history, current snapshot. 13F history can be fetched free from SEC EDGAR:
cached metadata goes back years for many managers (Berkshire from 2017 plus an
older submissions page to 1998; Munger's Daily Journal CIK 783412 has 54 13F
filings from 2013; many others 1999-2026). 13F has NO trade date and NO cost
basis; only quarter-end holdings; reported price = value/shares at quarter end.

USER ASK FOR THIS ROUND:
"study Warren Buffett, Charlie Munger and any other good investors' trades:
what price did they buy, what was that stock's price the year before and the
year after; study as many as you can; use workers and ask Gemini to use
workers and do the same; explain everything we have already done and show
them the app so we continue from where we are; we can refine the buy zone even
if the working buy zone does not use the passing tests; research until each
worker has 10 ideas, then collectively go over all ideas until we have a good
one; if it is not good go back and repeat the entire process until we have
something."

Judge "works" by the strict protocol in `tools/safe_buy_eval.py` (>=5 names/
active year, active >=60% of years, positive winsorised yearly excess vs
same-year universe, positive halves, shuffle p<=0.10, Bonferroni p<=0.05 over
every rule/universe tried, worst year >= -15 pp, beat-universe >50%) plus a
forward test for production. "Promising" = positive in both halves, large AND
mid caps, >=60% positive years, >=5 names/active year, worst year >= -15 pp,
beat-universe >50%, clear economic reason, labelled exploratory. Rules may
return zero names / NO SAFE BUY / WAIT; missing data fails closed.

Your reply must contain:
1. A short critique of this plan and the main way it could fool us.
2. A worker plan: 4-5 workers max, each owning a distinct area and 10 ideas
   (suggest: investor-trade history, price-path/near-high pullback,
   fundamentals/valuation, buy-zone structure/staging; maybe a fifth).
3. Exactly 10 concrete, testable ideas per worker with exact formulas,
   thresholds, data fields, and what result would make each one fail.
4. How the lead should compare all ideas fairly (one table, pre-registered
   rules, Bonferroni denominator, no cherry-picking, iteration rule).
Keep it practical and under 1,500 words.
