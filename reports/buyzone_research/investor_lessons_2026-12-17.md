# Investor lessons, trade history and app changes

Date: 2026-12-17. Research and non-scoring app screens only.

## Scope and rule

The user asked for a broad search of what successful investors said and did, then
to implement what the evidence supports in the app. The research freeze in
`reports/decisions.md` stays in force:

- No frozen signal, weight, score, rank, buy-zone rule, panel or frozen report
  was changed.
- New investor cards and screens filter today's scan only. They are not part of
  the frozen four-signal mix or the exact `IN BUY ZONE` rule.
- A missing number fails its check and is never filled in.
- Every new screen has hand-worked test cases (`tools/investor_methods.py --check`).

## Research briefs

Six parallel web researchers covered:

1. Warren Buffett, Charlie Munger and Berkshire Hathaway letters, meetings and
   13F history.
2. Benjamin Graham, Walter Schloss, John Templeton, Seth Klarman, Howard Marks
   and Mohnish Pabrai.
3. Peter Lynch, Philip Fisher, John Neff, Martin Zweig, James O'Shaughnessy and
   David Dreman.
4. Joel Greenblatt, Tobias Carlisle, Guy Spier, David Einhorn, Carl Icahn,
   Michael Burry, Bill Ackman, David Tepper and Li Lu.
5. Academic and industry factor evidence, with out-of-sample and post-publication
   decay.
6. Sell rules, stop-losses, take-profit targets, position sizing, Kelly and tax.

## What the evidence says

### Rules that are exact and reusable

- **Graham defensive:** current assets at least 2x current liabilities; long-term
  debt no more than working capital; 10 years of positive earnings; 20 years of
  dividends; earnings up at least one third over 10 years; P/E at most 15 and
  P/B at most 1.5, with P/E x P/B at most 22.5. Net-nets: buy at two thirds of
  net current asset value or less, in a basket of 30-100 names.
- **Lynch:** P/E around the growth rate is fair; half the growth rate is
  attractive. Dividend-adjusted test: (growth % + dividend yield %) / P/E of 2
  or more is desirable, under 1 is poor. Sell when the story plays out or breaks.
- **Neff:** P/E 40-60% below the market; total-return ratio near twice the market;
  EPS growth about 7-20%.
- **Zweig:** four quarters of positive EPS growth, positive and accelerating
  sales, three-year EPS and sales growth of at least 15%, P/E above 5 and below
  1.5x the universe median, positive 26-week relative strength.
- **Greenblatt:** rank EBIT/EV and EBIT/(net working capital + net fixed assets),
  buy the best combined ranks, 20-30 equal-weight names, hold one year.
- **Carlisle:** EV/operating earnings, 30 lowest nonfinancial names, 30 equal
  positions, annual re-rank.
- **Pabrai:** buy at 50 cents or less per dollar of intrinsic value; sell near 90%
  of intrinsic value or when a much better idea appears.
- **O'Neil:** stop at 7-8% below entry; take most profit at +20-25%.
- **Minervini:** eight-part trend template (price above the 50-, 150- and
  200-day averages, 150 above 200, 200-day rising at least a month, 50 above
  150 and 200, at least 30% above the 52-week low, within 25% of the 52-week
  high, relative strength rank 70+).
- **Buffett:** no universal ROE, P/E, debt or margin threshold in the letters.
  The repeated requirements are understandable business, durable advantage,
  honest and able management, good returns on capital with little debt, and a
  price below a conservative estimate of value.
- **Fisher:** 15 qualitative points and scuttlebutt research. No numeric screen.
- **Marks, Klarman, Templeton:** process and judgment, no single fixed margin
  percentage. Klarman explicitly says there is no one margin-of-safety number.

### Trade history: what it teaches

- **13F filings are a weak signal.** They are quarter-end long positions filed up
  to 45 days later. They have no cost basis, no shorts and no reason for a trade.
  Berkshire's 2020 Apple sale still raised its ownership share from 5.2% to 5.4%
  because Apple bought back stock.
- **Even the best sell.** Berkshire sold US Airways after calling the purchase
  "sloppy analysis" (1994-1996 letters) and sold all four airline holdings in
  2020 when the outlook changed.
- **Concentration can lag for a decade.** Pabrai's funds returned 6.9%, 8.9% and
  4.0% a year over the 10 years to 2025 against 13.1% for the S&P 500 (Pabrai
  Funds 2025 annual report).
- **Failing to trim at value is a repeated mistake.** Ackman named not trimming or
  selling positions near his estimate of intrinsic value as a 2015 lesson after
  the Valeant loss. Einhorn called MDC Holdings "bad analysis" after a roughly
  40% loss over nearly five years.
- **Sizing differs widely.** Greenblatt 20-30 equal positions; Carlisle 30;
  Burry 12-18; Spier 5-7% initial; Ackman 8-12 core; Klarman reported 20-25
  positions; O'Neil small concentrated books. There is no single correct number.

### Academic and tested evidence

- **F-score:** Piotroski (2000) found high-F-score cheap firms added at least 7.5%
  a year; it works best as a secondary filter inside cheap stocks.
- **Quality minus junk:** AQR (2019) found 0.29% a month in the US (t 3.62),
  positive in 23 of 24 countries; much of it is profitability.
- **Gross profitability and profitability factor:** positive long-run evidence;
  value alone became redundant in Fama-French's 2015 five-factor model.
- **Momentum:** long-run evidence, but high turnover, US evidence weaker after
  2000, and momentum crashes in rebounds.
- **Low volatility / betting against beta:** mainly a risk-control tilt for a
  long-only investor; the arbitrage version is hard to implement after costs.
- **Accruals:** strong original result, weak after publication and after modern
  value-weighting tests, and the wrong direction in some recent US samples.
- **Net share issuance:** one of the more durable "avoid heavy issuers" signals.
- **Publication decay:** McLean and Pontiff (2016) found 26% lower returns
  out-of-sample and 58% lower after publication across 97 predictors.
- **Data mining:** Harvey, Liu and Zhu argue a t near 3.0 is needed for a new
  factor, not t 2.
- **Sell rules:** stops and profit targets generally lower expected return unless
  returns trend; trailing stops cut risk but also mean return; take-profit
  targets cut the few big winners that pay for the rest.
- **This repo's own tests agree:** on the saved 2010-2025 panels, holding 12
  months beat all 19 tested stop, trailing-stop, target and trim rules in all
  three size groups. A +25% target cut large-cap average return by 6.7 points.
  Every macro cash overlay cut compounded return.

## What changed in the app

All changes are non-scoring. No frozen rule, score, rank, panel or buy-zone test
was touched.

### New investor screens (`tools/investor_methods.py`)

1. **Walter Schloss — deep value.** Checks P/B under 1, positive earnings,
   Debt/Equity below the scan median, and a 52-week range position in the bottom
   third of today's scan. The near-low test is an app stand-in; his published
   profiles give no fixed threshold.
2. **Mark Minervini — trend template.** Checks the four parts the scan can
   compute: price above the 200-DMA, at least 30% above the 52-week low, within
   25% of the 52-week high, and 12-1 momentum percentile of 70 or more. The card
   states that the 50- and 150-day averages, the 200-day slope and the IBD RS
   rating are missing.
3. **AQR — Quality minus Junk.** Ranks profitability (ROE %, GP/Assets %, low
   accruals), growth (EPS growth, 3-year revenue growth), safety (low
   Debt/Equity, low volatility, low beta) and payout (Shareholder Yield %).
   Top third passes. Stand-ins are labelled.

### New judgment cards

- **Philip Fisher — 15 points** (condensed, with scuttlebutt and the sell rule).
- **Guy Spier — mistake checklist** (debt and expansion, roll-ups, promotional
  management, 5-7% initial size, holdings review).
- **Howard Marks, Seth Klarman, John Templeton** updated with their stated
  process and sell views. None is given an invented formula.

### New evidence panel

- Added a "What trade history and the evidence teach" table to the Investor
  Methods tab, with ten sourced lessons (13F limits, Buffett's airline exit,
  Pabrai's 10-year lag, Ackman's trimming lesson, Einhorn's MDC loss, our sell-rule
  test result, publication decay, factor-timing evidence).
- The position and risk panel now says that holding 12 months beat all 19 tested
  stop, target and trim rules in this repo's panels, and that a stop should be
  treated as a sizing limit, not a return rule.

### Code and math fixes from the audit

Six audit workers checked the math and code across the app and tools. Verified
bugs fixed:

- `tools/position_sizing.py`: `macro_circuit_breaker(nan)` returned `known: True`.
- `tools/refined_buyzone.py`: the text `"False"` was read as a true flag.
- `tools/qvmt_check.py`: the text `"False"` was read as a financial company.
- `tools/zone_analysis.py`: ATR used an EMA seed instead of Wilder's simple
  average seed (12.6% error at bar 15 on a short series).
- `tools/ohlcv.py`: impossible OHLC bars (close above high, etc.) were accepted;
  a real 0% growth estimate was treated as missing.
- `tools/data_check.py`: a hung math subprocess was reported as WARN instead of
  FAIL.
- `tools/snapshot_ledger.py`: an empty `saved_utc` was saved as the text `"nan"`.
- `tools/stock_changes.py`: a non-numeric CIK crashed filing links.
- `android_scanner_app.py`: a NaN sector crashed the portfolio diversity header;
  missing weights were shown as name counts; percentile math for lower-is-better
  metrics was asymmetric; a rounding caption overclaimed.

All 57 tool self-checks and the full data check pass after the fixes. Details of
the three consecutive clean runs are in `reports/buyzone_research/audit_runs.md`.

### Fresh-eyes review and full integration (2026-12-17)

A second pass reviewed the three new screens, the lessons table and the audit
fixes. Changes made:

- **AQR QMJ top-third rule.** The percentile threshold passed 2 of 3 names in a
  3-name check (rank 2 of 3 scored 66.7 and cleared 66.7). It now passes the top
  `max(1, n // 3)` by rank, so a 3-name list passes 1. Added a check case.
- **Minervini zero 52-week range.** A saved low or high of 0 could pass the
  30%-above-low and within-25%-of-high checks. Both now need a positive range
  and reject a zero. Added a check case.
- **Forward record bug.** Recording the same scan date twice added extra picks
  to Berkshire (9) and BlackRock (8) when the ranking tied differently. The
  record now keeps one set of 5 picks per screen per date. Restored the file and
  recorded the 3 new screens cleanly: 115 rows, 23 screens, 5 picks each.
- **Zones and summaries.** Added Schloss, Minervini and AQR QMJ to the stock
  buy/sell zones (the app's zones panel reads this table). The new screens were
  already picked up by the report, the UI, the leader tables and the forward
  recorder because each reads `METHODS`; this pass verified that and added a
  forward check that every numeric screen has picks.
- **Clearer, smaller text.** Removed a duplicate UI caption, removed a repeated
  repo-test row from the Minervini card (the sell rule and lessons table keep
  it), replaced the stale saved-scan note in the generated report, simplified
  the zone row lookups, and shortened the OHLCV growth fallback.
- **Docs.** Updated `reports/compete_sources.md`, `reports/next_steps_brainstorm.md`
  and the data inventory from 20 to 23 screens where they describe the count.
- **Unchecked tool flag.** `tools/fill_ciks.py --selfcheck` was named in its
  docstring but the script ignored it and tried to read a missing `/tmp` file.
  Added an offline self-check for name cleaning, a valid match, a holding
  company and a filing-date mismatch. It now runs in `tools/data_check.py`.

Checks after this pass are recorded in `reports/buyzone_research/audit_runs.md`.

## What was considered and not added

- No new **scoring** signal, weight, rank or buy-zone rule. The frozen four-signal
  mix and exact `IN BUY ZONE` stay as they are.
- No hard stop-loss, take-profit, or trailing-stop rule. The repo's own 2010-2025
  tests and the wider evidence do not support one.
- No factor-timing or macro overlay. The repo's macro tests cut compounded return.
- No net-net screen (needs current assets, all liabilities and preferred stock),
  no EV/EBITDA screen (not in the scan), no share-issuance check (not in the
  scan), no quarterly growth persistence (not in the scan), and no MACD/RSI
  "buy" rules from the research.
- No claim that a famous investor's record is reproduced by a screen. Records are
  shown as reported history, with their dates and limits.

## Limits

- Web research sources are public letters, books, SEC filings, AAII summaries and
  academic papers. Fund records are mostly self-reported and not audited.
- 13F data cannot show cost basis, short positions, timing or reasons.
- Several new screens use stand-ins for missing data; each card names them.
- The new screens are filters on today's list. Only the forward paper record
  (`tools/investor_forward.py`) can show whether they help after the fact.

## Reproduce

```bash
.venv/bin/python tools/investor_methods.py --check
.venv/bin/python tools/investor_methods.py --report
.venv/bin/python tools/render_check.py
```
