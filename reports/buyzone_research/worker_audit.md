# Worker audit: safe-buy and investor research

Date: 2026-12-29. Independent adversarial audit. No production code, frozen
score, weights, ranks, buy-zone rule, alerts, `reports/decisions.md`, or existing
worker report was edited. Script and raw output:
- `scratch/worker_audit/audit_checks.py`
- `scratch/worker_audit/audit_checks_output.txt`

Reports audited: `worker_fundamental.md`, `worker_price.md`, `worker_news.md`,
`worker_investor_trades.md`, `worker_investor_signal.md`,
`worker_validation.md`, `worker_composite.md`, `worker_round2.md`. Two later
reports (`worker_robustness2.md`, `worker_investor_deep.md`) were still being
written while this audit ran and were not fully audited; their lead files were
checked only where noted.

## 1. Bottom line

- **No safe-buy candidate is proven.** The shared harness reports **0 strict
  passes** among its 15 candidates. The composite worker reports **0 strict
  passes**. The round-two worker has **1 strict pass in 1 universe only**
  (`book_quality_off15_trend`, small caps, 96 picks, +14.99 pp, worst year
  -9.42 pp), but it is negative in large (+2.40 pp) and mid (-12.42 pp) caps
  and is 1 pass in 81 candidate-universe tests. Treat every candidate as
  exploratory research, not a replacement for the frozen rule.
- **The best-supported practical finding is a near-high veto, not a new magic
  intrinsic value.** Requiring the price to be at least 15-20% below the 52-week
  high removes the Best Buy problem and makes `NO SAFE BUY`/`WAIT` normal. The
  historical return advantage of any specific dollar formula is weak, in-sample,
  and not robust across universes and halves.
- **Two implementation bugs must be fixed before any candidate is shown as a
  safe-buy price:**
  1. `worker_price` tests `safe = 0.85 x 52W high` without capping it at the
     frozen safe buy. On the current scan that cap is **higher than the frozen
     safe buy on 258 of 356 safe-buy rows** (MSFT: frozen $315.55, cap $475.28;
     WEYS: frozen $32.68, cap $58.13). That would raise safe buys, not lower
     them. Any overlay must use `min(frozen safe, cap, fair-value cap)`.
  2. `worker_fundamental` defines `safe buy = Price x EY / 10` when EY >= 10%.
     When the gate passes that value is **at or above the current price**
     (HRB: price $48.21, formula $54.78; PRDO: price $27.77, formula $28.93).
     It is a maximum-price-at-10%-yield test, not a lower buy limit. Label it
     that way or cap it with the frozen safe buy (the composite worker gives
     HRB $49.87 by capping at 85% of high). Also, rejected rows still print a
     dollar "safe buy" in `current_examples.csv` (BBY: $70.19 with verdict
     NO SAFE BUY); return blank/NaN for rejected rows so a number is never shown
     next to NO SAFE BUY.
- **No production files were changed by any worker.** `git status --short`
  shows only untracked worker reports, `scratch/worker_*` outputs, and the new
  untracked `tools/safe_buy_eval.py`. `reports/decisions.md`, scoring, weights,
  ranks, and existing reports are untouched.

## 2. Independent verification of headline numbers

All checks below reproduce the worker numbers from raw saved data unless noted.

| Claim | Independent result | Status |
|---|---|---|
| `ey10_below_high15` large: n 558, edge +13.82 pp, hit 75.09%, t 1.14 | n 558, edge +13.82 pp, hit 75.09%, yearly spread +3.44 pp, t 1.14, worst year -11.57 pp | Verified |
| `ey10_below_high15` current scan: 585 rows (8.94%); `ey10_below_high20`: 460 (7.03%) | 585 (8.94%); 460 (7.03%) after excluding P/E <= 0 | Verified |
| BBY: price $92.65, frozen safe $95.10, fair value $121.92, target $99.95, 52W high $107.54 | Same; analyst-target ceiling = $99.9524 x 0.78002 = **$77.96**; 85% high = **$91.41** | Verified |
| Analyst-target cap cuts 14/18 buy-zone safes; 8/18 prices above cap (BBY, HRB, ADBE, MCY, ACN, SAIC, MAT, UHS) | 14 cuts, 8 above cap, same names | Verified |
| High days-to-cover top fifth: large n 730, yearly -2.82 pp, t -2.96 | Same | Verified |
| Short interest drop >=20%: large n 140, yearly +5.91 pp, t 2.79 | Same | Verified |
| Price `high85_trend200_mom`: 8,781 12m obs, raw excess +6.12 pp, median fwd +11.47%, hit 60.4%, Nov cohort +4.33 pp, t 1.20 | Same using worker panel; Nov pooled row mean is +3.84 pp and the report's +4.33 is the equal-weight average of yearly means. Label which one is used. | Verified with label caveat |
| `high85_trend200_mom` examples: HRB $49.87, SAIC $150.08, BBY NO SAFE BUY | Same; BBY 85% high $91.41 < price $92.65. Trend/momentum fields in `snapshot.py` come from saved history ending mostly 2026-12-11, while the scan is dated 2026-12-28 (stale by 17 days, not lookahead). | Verified |
| Price trend-only baseline is weak | Independent check: above-200DMA + positive 12-1 momentum **without** the high cap: raw excess -2.14 pp, Nov yearly mean -1.45 pp, t -2.51. `high85` alone: raw +4.46 pp, Nov yearly mean -0.40 pp. The combination, not the cap alone, drives the result. | New finding |
| Investor signal `active_buy_clean`: n 74, quarter-end-to-latest tier-adjusted +16.0 pts, filing-to-latest +9.0 pts, t 2.68 | Same (97 clean tickers before universe/price filter, 74 in the test universe). Top names OGN (+335%), PAYO (+258%), SLGL (+186%) are extreme outliers; one quarter only. | Verified, descriptive only |
| Investor trades: 30 managers, 170 filings, 109,932 stock trades, 82,874 >= $1M; 6m NEW +0.5%, ADD -1.1%, TRIM -0.1%, SELL -2.6%, buy-minus-sell -0.4% | Same; exact values: NEW +0.48%, ADD -1.09%, TRIM -0.11%, SELL -2.57%, pooled buys -0.84% vs sells -0.47%, spread -0.37%. Filing-date 6m spread -0.44%. | Verified |
| 23 managers with >=20 trades: 14 positive, 9 negative, mean -1.0%, median -0.2%, t -1.3 | 14/9 verified; mean -1.04%, t -1.31 verified. **Median is +0.11%** for manager mean signed excess; **-0.22%** is the median of per-manager median signed excess. The report's "median -0.2%" is ambiguous and must be reworded. | Partly wrong wording |
| Unmapped value 3.9% of reported value | Weighted 3.88% | Verified |
| SNDK extreme return (e.g. +857.8% 6m) | Adjusted close 2025-12-31 = $29.67, 2026-06-30 = $284.22, return +857.8%; 13F reported price $237.38 is raw pre-split price. Returns are split-adjusted; reported price is not. | Verified; label loudly |
| Validation: 0 strict passes, 6 exploratory passes (15 candidates) | Same; `--check` passes | Verified |
| Composite: 0 strict passes; `ref_ey10_below15` large "mean excess +4.80" | CSV `mean_excess_w_pp` is +4.80 (pooled row-level mean winsorised excess); `yearly_spread_pp` is **+3.43**. Report calls it "winsorised yearly excess" — wrong label. For `ref_high85_trend200_mom`, large `mean_excess_w_pp` is **-5.88** while `yearly_spread_pp` is **+7.75** (sign flip). | Label/metric must be fixed |
| Round two: 25 new candidates; small-cap `book_quality_off15_trend` strict pass (n 96, +14.99 pp, t 3.47, worst -9.42 pp) | Same. But Bonferroni uses 27 tests per universe, not 81 candidate-universe tests; report itself calls it fragile and negative in large/mid. No cross-universe proof. | Verified; fragile |
| Current snapshot strict composites keep 0-9 of 356 frozen safe-buy rows (0-2 of 18 buy-zone) | Matches `current_snapshot_counts.csv` (9 max among C01/C09, 0-2 buy-zone; C05 keeps 2 safe rows/2 buy-zone) | Verified |

## 3. What is safe to show as research (with labels)

- **Best Buy and near-high facts:** frozen safe $95.10 vs price $92.65, only
  13.8% below the $107.54 high; the 85% high cap is $91.41 and the snapshot
  analyst-target ceiling is $77.96. These numbers are verified and directly
  answer the user's complaint.
- **"No safe buy" is a valid output:** strict composite screens keep only 0-9
  of 356 safe-buy rows and 0-2 of 18 current buy-zone rows. This is verified and
  matches the user's request that the safe-buy list can be empty.
- **Near-high veto concept:** 15-20% below the 52-week high plus a quality/value
  gate removes near-high buys. This is the most consistent finding across the
  fundamental, price, validation, composite, and round-two workers.
- **Short interest / days-to-cover as a confidence warning, not a hard gate:**
  large-cap high-DTC avoid signal is verified (-2.82 pp yearly, t -2.96);
  short-interest drop is verified (+5.91 pp, t 2.79). Data starts in 2018, so
  there is no first-half check; use as a warning/confidence adjustment only.
- **Big-investor outcome audit as descriptive history:** 30 managers, 170
  filings, six quarter-end dates (2025-06-30 to 2026-09-30), buy/sell returns
  versus Fama-French market and equal-weight benchmark. The conclusion that
  disclosed 13F buys did **not** beat sells or the market at 6 months is
  verified. Keep the 13F lag, quarter-end, no-cost-basis, no-shorts, and
  small-sample warnings attached.
- **Investor signal as one-quarter descriptive only:** `active_buy_clean` +16.0
  pts quarter-end-to-2026-12-15 is verified, but it is one quarter, 74 names,
  outlier-driven, 22 trials, and fires on 0 of 18 current buy-zone names and 0
  of the 8 examples. Do not use it as a hard rule or safe-buy adjustment.

## 4. What must be labelled exploratory or unproven

- Every dollar safe-buy candidate (`ey10_below_high15`, `ey10_below_high20`,
  `ey8_below_high20`, `high85_trend200_mom`, `high80_trend200`,
  `high85_golden`, `vol_scaled_trend`, all composite/round-two rules).
- The annual panels are **not point-in-time**; restatements can leak. There is no
  historical Fair Value, Safe Buy, analyst target, quality score, or status
  path. The panels cannot backtest a dollar safe-buy limit; they only test a
  selection rule. The current snapshot is one date with no forward return.
- Snapshot-only rules: analyst-target ceiling (BBY $77.96), fresh 10-Q warning,
  8-K items, earnings proximity, insider signals, short-interest snapshot
  counts. They have no historical event test (except short interest/DTC from
  2018).
- Price worker edge is confounded: trend-only is negative; the high cap alone
  is weak; only the combination looks positive, with Nov t = 1.20 and
  +3.84 pp pooled (+4.33 pp year-mean). The 2-year wide-price check did not
  confirm the proxy caps (median 6m returns negative for all proxy caps), and
  the report itself says inconclusive.
- `vol_scaled_trend` has the highest Nov yearly mean (+8.88 pp in independent
  recompute; worker report +7.9 pp) but only 242 Nov signals, 2,020 total, and
  t 1.78; do not promote it.
- Investor trade manager "skill": no reliable evidence; 23 managers with >=20
  trades, mean signed excess -1.0%, t -1.3; only 3 usable 6-month cohorts and
  1 usable 12-month cohort. Individual best/worst trade lists are not realized
  P&L and are often the same ticker event repeated across managers (SNDK etc.).
- Investor signal one-quarter result: one overlapping window; t 2.68 before any
  multiple-testing correction; top returns are a few micro/small-cap outliers;
  no historical quarter-by-quarter 13F archive exists in the repo.

## 5. Errors / issues to fix before use

1. **Price cap must not raise frozen safe (high severity).** `worker_price`'s
   `high85_trend200_mom` and other cap methods set `safe = 0.85 x high` without
   a min against frozen safe. On the current scan, that cap is above the frozen
   safe on **258 of 356** safe-buy rows. Round two/composite use
   `min(frozen safe, cap)`, which is correct. Fix `worker_price` snapshot and
   implementation, or label it as a standalone price target that can raise
   safe buys (not an overlay).
2. **Fundamental "safe buy" formula is not a lower limit (high severity).**
   `safe = Price x EY / 10` is always >= Price when the EY >= 10% gate passes
   (HRB $54.78 vs price $48.21; PRDO $28.93 vs price $27.77). It also shows a
   numeric safe buy for rejected rows (BBY $70.19, NO SAFE BUY). Return
   blank/NaN on rejection, label the formula "max price at 10% earnings yield"
   or cap it at the frozen safe/off-high cap, and make HRB's displayed value
   consistent between workers ($54.78 vs $49.87).
3. **Composite metric mislabelled (medium).** `worker_composite.md` calls
   `mean_excess_w_pp` (pooled row-level winsorised excess) "winsorised yearly
   excess". The actual yearly spread column is `yearly_spread_pp` and differs
   materially: `ref_ey10_below15` large +4.80 vs +3.43; `ref_high85_trend200_mom`
   large -5.88 vs +7.75 (sign flip). Correct the heading/table or recompute the
   headline on yearly spreads. Also the composite's Bonferroni count is 18, but
   72 sensitivity variants were also tested; include all searched rules in the
   multiple-testing count before calling anything a pass.
4. **Validation snapshot proxies are misleadingly named (medium).**
   `tools/safe_buy_eval.py` sets `ey_proxy = FCF/EV %`, `fcf_a_proxy = FCF/EV %`,
   and `roic_proxy = ROIC Spread %`. Those are free-cash-flow yield and ROIC
   spread, not earnings yield or ROIC ratio; `E_consensus_selective` uses
   FCF/EV for both the `ey >= 5` and `ey > 2` components in the snapshot. The
   report does label them "proxies", but rename them and do not call snapshot
   results EY-based. No strict pass is affected.
5. **Round-two Bonferroni count (medium).** `book_quality_off15_trend` passes
   strict in small caps using `n_tested = 27` (rules per universe), not 81
   candidate-universe tests. The report honestly calls it fragile and negative
   in large/mid, but the strict-pass count should not be read as cross-universe
   evidence. Its dollar formula is also only a selection mask in the panel; the
   price level was not tested.
6. **Investor trade median wording (low).** Report says manager median -0.2%;
   the median of managers' mean signed excess is +0.11%; -0.22% is the median
   of per-manager median signed excess. Reword. Also the count says "384
   split-like jumps" in the report while a direct wide-price `>4x` scan finds
   372 rows; confirm whether the difference is long-file events or duplicates
   and state the exact definition. The 30 managers / six quarters sample is not
   every big firm; state the coverage limit clearly.
7. **Price snapshot mixed dates (low).** `snapshot.py` uses saved price history
   ending mostly 2026-12-11 for trend/momentum while the scan fields are dated
   2026-12-28. This is stale data, not lookahead; label the mixed date or
   refresh the price history to the scan date before making live decisions.
8. **Short-interest publication lag (low).** Historical tests use settlement at
   least 12 calendar days before the panel date. FINRA publication is around
   8 business days after settlement; verify exact publication dates if this
   becomes a live rule. The report already labels the short history as 2018+
   and weak in mid/small.

## 6. Frozen-rule constraint check

- `git status --short` shows no modified tracked files. Only new untracked files:
  worker reports, `scratch/worker_*`, `scratch/worker_audit/`, and
  `tools/safe_buy_eval.py`.
- `reports/decisions.md`, `tools/scoring.py`, `tools/formula.py`, and app scoring
  logic were not edited by the workers. The audit made no edits to existing
  files.
- `tools/safe_buy_eval.py` is a new research-only harness behind `--check` /
  `--run`; it changes no production behavior. `--check` passes.

## 7. Scorecard

| Item | Scorecard |
|---|---|
| Frozen rule and existing reports unchanged | PASS — no tracked changes |
| Best Buy / analyst-cap / 85% high arithmetic | PASS — verified |
| Short-interest / DTC historical arithmetic | PASS — verified for large caps; no pre-2018 half |
| Investor trade aggregate arithmetic | PASS — verified; manager median wording needs fix |
| Price cap used safely as overlay | FAIL — cap is above frozen safe on 258/356 rows; must use `min(frozen safe, ...)` |
| Fundamental candidate shown as a real lower safe-buy price | FAIL — formula is >= current price on passing rows and prints a number on NO SAFE BUY rows |
| Composite headline metric labels | FAIL — row-level winsorised excess labelled as yearly excess; sign flip for price leader |
| Validation harness mechanics | PASS with proxy-label caveat; 0 strict passes verified |
| Evidence for replacing frozen buy rule | NOT MET — 0 strict cross-universe passes; all in-sample/exploratory |
| Independent investor-skill claim | NOT MET — near-zero 6m spread, t -1.3 across managers, short sample |

## 8. Minimum evidence bar before changing the frozen buy rule

A candidate must, at minimum:

1. Be tested on **point-in-time** fundamentals and historical prices, with
   delisted names, costs and turnover; restatements must not leak.
2. Beat the universe and the frozen rule on **both halves** of at least two
   independent periods and in **more than one** size universe (large and mid,
   plus small if used for small caps).
3. Have sufficient breadth (at least 8 names in most active years) and a
   worst-year excess no worse than -15 pp, with a multiple-testing-corrected
   p <= 0.05 (count every searched rule and sensitivity variant, including
   across universes).
4. Have a safe-buy price that is never above the frozen safe buy unless the
   frozen rule is consciously replaced, and return blank/`NO SAFE BUY`/`WAIT`
   when inputs are missing or gates fail.
5. Be forward-tested on saved future scans for a pre-registered period before
   changing any frozen status, rank, alert, or `reports/decisions.md`.

Nothing in the current worker results meets that bar. The current best action
is to keep the frozen rule and show any new filter only as a clearly labelled
research overlay with explicit NO SAFE BUY/WAIT reasons.

## 9. What the user should do

- **Nothing is required to keep the current app safe.** The frozen rule stays
  in place and none of the research changed it.
- Decide whether you want a **research-only strict-buy column** in the app that
  uses the safe overlay `min(frozen safe, 85% of 52W high, analyst-target
  ceiling when present)` and shows `NO SAFE BUY`/`WAIT` with reasons. That
  would directly fix Best Buy and make empty safe-buy lists normal, but it is
  unproven until forward-tested; do not call it a proven rule.
- If you want faster proof, provide or approve paid point-in-time data:
  historical fundamentals, historical fair value/safe-buy/analyst targets,
  dated historical news/filings, and more 13F quarters. Free saved data cannot
  settle the dollar safe-buy question.
- Keep `NO SAFE BUY` as an acceptable result. Do not lower thresholds just to
  fill the list.

## 10. Files written by this audit

- `scratch/worker_audit/audit_checks.py` — independent read-only checks.
- `scratch/worker_audit/audit_checks_output.txt` — raw output.
- `reports/buyzone_research/worker_audit.md` — this report.
