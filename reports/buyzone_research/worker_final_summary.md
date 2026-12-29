# Safe-buy and big-investor worker summary

Date: 2026-12-29. Research only. The frozen score, weights, ranks, buy-zone
rule, alerts and `reports/decisions.md` were not changed.

## 1. What the workers did

Two waves of workers read the saved data and prior research, built tests, and
searched for methods. Wave one searched method families and audited investor
trades. Wave two compared the best ideas, stress-tested them, searched 25 new
candidates, and ran an independent audit.

Reports written:

- `worker_fundamental.md` — 18 fundamental/accounting candidates.
- `worker_price.md` — 24 price/technical candidates.
- `worker_news.md` — 15 historical positioning/insider signals and 18
  snapshot-only event/analyst candidates.
- `worker_round2.md` — 25 new candidates after reading wave one.
- `worker_composite.md` — 18 combined candidates on one common panel.
- `worker_validation.md` — common evaluation harness (`tools/safe_buy_eval.py`)
  and 15 calibration candidates.
- `worker_investor_trades.md` — 13F trade outcome audit for 30 managers/firms.
- `worker_investor_signal.md` — 22 investor-signal tests.
- `worker_investor_deep.md` — deep audit of investor outcomes and overlay.
- `worker_robustness.md` — independent stress tests.
- `worker_audit.md` — adversarial audit of all the above.

## 2. Main findings

- **No safe-buy rule is proven.** The shared harness found 0 strict passes.
  Composite tests found 0 strict passes. Round two found 1 strict pass in 81
  tests, only in small caps (`book_quality_off15_trend`); it was negative in
  large and mid caps and is fragile.
- **The clearest practical finding is a near-high veto.** Requiring a price at
  least 15-20% below the 52-week high removes the Best Buy problem and makes
  `NO SAFE BUY`/`WAIT` a normal result. The historical return edge of any
  specific dollar formula is weak and not robust across universes and halves.
- **Best Buy example verified:** price $92.65, frozen safe $95.10, fair value
  $121.92, analyst target $99.95, 52W high $107.54. Analyst-target ceiling
  $77.96; 85% of 52W high $91.41. The frozen safe buy is only 11.6% below the
  52-week high.
- **Big investors and firms:** 30 managers/firms, 170 filings, six quarter-ends
  (2025-06-30 to 2026-09-30), 109,932 stock trades (82,874 at or above $1M),
  and 44,327 option positions. 13F data is quarter-end, filed up to 45 days
  later, and has no cost basis or shorts. Six-month buys did not beat sells or
  the market (buy-minus-sell spread about -0.4%); manager skill is not
  statistically reliable (mean -1.04%, t -1.31). Best and worst trades are in
  the investor reports and in the new app section.
- **Analyst-target ceiling and news signals:** days-to-cover top fifth is an
  avoid signal in 2018-2025 (large-cap yearly excess -2.82 pp, t -2.96) but
  does not survive multiple-testing correction. Short-interest drops, insider
  clusters and analyst-target caps are snapshot or exploratory evidence only.
- **Audit corrections applied in the app:** the strict overlay never raises the
  frozen safe buy (it uses `min`), shows a dollar only when price and all checks
  pass, and returns blank with `NO SAFE BUY`/`WAIT` reasons otherwise.

## 3. What was added to the app

- **Strict safe buy (research)** and **Strict check** columns in the saved-scan
  tables and the whole-market table.
  - Strict limit = lower of frozen safe buy, 85% of 52W high, and analyst target
    times the frozen margin of safety (when present).
  - A dollar limit is shown only when price is at or below the limit, price is
    above the 200-day average, 12-1 momentum is positive, P/E is at or below
    12.5 (earnings yield 8% or more), and ROE is positive.
  - Result can be `NO SAFE BUY - near 52W high`, `NO SAFE BUY - above
    analyst-target safe`, `NO SAFE BUY - above frozen safe`, `WAIT - below
    200-DMA`, `WAIT - negative 12-1 momentum`, `WAIT - earnings yield below
    8%`, `WAIT - ROE not positive`, or `PASS (research)`.
  - On the current whole-market snapshot: 4 names pass strict in the full
    universe; 0 of the 18 frozen `IN BUY ZONE` names pass. All eight example
    names (BBY, HRB, PRDO, SAIC, BRC, UNH, EVR, MLI) show `NO SAFE BUY` or
    `WAIT`. This is exploratory guidance, not a proven rule.
- **Big investor trade outcomes — research** section in the Big Investor area:
  manager scorecard, buy/sell action outcome table, and best/worst trades.
  Data files:
  - `data/investor_manager_scorecard.csv`
  - `data/investor_action_outcomes.csv`
  - `data/investor_trade_examples.csv`
- **Reusable validation harness:** `tools/safe_buy_eval.py` with `--check` and
  `--run`.

## 4. What still needs to be done

- **Nothing is required to keep using the app.** The frozen rule stays in
  place; the new columns and investor outcomes are research displays.
- The strict overlay is unproven. Forward-test it on future saved scans before
  treating it as a rule or changing frozen status, ranks or alerts.
- To test safe-buy prices properly, we still need point-in-time historical
  fundamentals, historical fair value/safe-buy/analyst targets, dated historical
  news/filings, more 13F quarters (8-12+), and better delisted-price coverage.
  Free saved data cannot settle the dollar safe-buy question.
- Keep `NO SAFE BUY` as an acceptable result. Do not lower thresholds just to
  fill the list.

## 5. Files

Worker scripts and raw working tables are under `scratch/worker_*` and are not
committed (some are large). The committed outputs are the reports, the
validation harness, the three investor summary CSVs, the app changes, and
`data_check.md`.
