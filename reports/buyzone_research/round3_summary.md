# Round-three buy-zone research and fixes — summary

Date: 2026-12-29. Frozen score, weights, ranks, bucket, buy-zone rule, alerts
and `reports/decisions.md` were not changed. All new rules are research only.

## 1. What was done

- Read all prior buy-zone work and wrote one shared memory file,
  `WHAT_WE_TRIED.md`, so new workers would not repeat old tests.
- Used Gemini (`tools/gemini_research.py`, model `gemini-3.1-flash-lite`) to
  propose new angles after reading the shared memory. Saved in
  `gemini_round3_ideas.md`.
- Hired five workers in parallel (path, ensemble, regime, risk, fix) and one
  independent auditor. Reports are under `reports/buyzone_research/`.
- Fixed the open membership data issues and two refresh gaps listed in the
  earlier usability review. Full details in `fixes_round3.md`.
- Built one small research prototype, `tools/buyzone_lab.py`, that combines
  the separate layers into one readable result without changing production.

## 2. Data and tool fixes

- `data/sp400_membership.csv`: fixed **14 active** wrong CIKs and **7 historical**
  wrong CIKs. Tickers, dates, row count and non-CIK columns are unchanged.
- `data/sp600_membership.csv`: fixed the **SUPN** CIK
  (`1356576 -> 1625297`). **595 of 603** active rows match the saved SEC ticker
  map. Eight tickers are absent from that map; six were verified by SEC
  submissions. `HLX` and `INDV` need current-membership review after 2026
  corporate actions (`HLX` now maps to Hornbeck/HOS; `INDV` and `SUPN` share
  CIK 1625297). These two rows were left unchanged rather than guessed.
- `tools/fetch_midcap.py` and `tools/fetch_sp600.py`: future rebuilds prefer the
  current SEC CIK for open members, preserve historical CIKs, strip Wikipedia
  footnote tickers, and refuse abnormal membership page sizes.
  `fetch_sp600.py` now also has a `--help`/unknown-argument guard so a test
  cannot accidentally start a live rebuild.
- `tools/biweekly_refresh.py`: added three safe optional data steps:
  `sp400_membership`, `sp600_membership`, and `wide_facts_extra`. The data
  phase now plans **21 steps** (was 18). No paid API is used.
- **Left unchanged on purpose:** the old XOM row in
  `data/whole_market_scan.csv.gz` and `data/whole_market/status.json` (a safe
  patch would leave contradictory data; the next normal whole-market scan
  will read the fixed wide screen). `panel_sp600.csv` has no scheduled rebuild
  because no safe point-in-time builder exists yet.
- An independent audit found report-only wording errors, which were corrected:
  S&P 600 verification count, regime `not_risk_off` wording, risk return wording
  and volatility units, and one ensemble vote label/mixed gross-net figure.
  The audit is in `worker_round3_audit.md`.

## 3. Main research results

**No new rule or ensemble passes the strict evidence bar.** Across path,
ensemble, regime and risk work, the strict protocol found **0 proven rules**.
All positive results are exploratory and in-sample on annual July panels that
are not strict point-in-time.

| Area | Report | Main result |
|---|---|---|
| Path / how stocks move | `worker_round3_path.md` | 0 strict passes in 68 tests. Best repeatable timing filter is still `off-high >=15% and above 200DMA`: 12-month +4.63 pp (t 2.79, both halves positive, worst -6.31 pp), but only 46.5% beat the universe and Bonferroni p 0.06. Absolute momentum, trend quality, low-vol, RSI and drawdown velocity were weak or negative. Relative strength added +8.30 pp but on a thin 519-signal sample with worst -16.10 pp. |
| Ensemble / algorithms together | `worker_round3_ensemble.md` | 0 strict passes in 69 main tests (126 comparisons counted). Equal-weight value/quality/trend/risk scorecards lose in large caps (net -4.51 pp top decile with guard). Voting collapses to a few names. A walk-forward ridge model in small caps only gave +23.5 pp gross / +22.8 pp net in 2018-2025, but 2020 and 2025 dominate it and it is negative in large and mid caps. Costs are about 0.6-0.9 pp/year. |
| Regime / market context | `worker_round3_regime.md` | 0 strict passes in 27 tests. Regime overlays do not reliably improve `ey10_below_high15`. A `vol_normal` overlay looked good for the monthly price rule but failed out of sample for the annual value rule. Risk-off months historically had higher later returns (+28.8% vs +15.2% Risk-on), so Risk-off must not be an automatic no-buy. Current snapshot is mixed/cautious (32.3% of scan names above 200DMA; median 30.6% below 52W high). |
| Risk / size / exit | `worker_round3_risk.md` | No risk rule beats equal-weight return in large caps; mid/small differences are noise (<=0.5 pp). Inverse-volatility sizing is the clearest risk-adjusted gain: large CAGR 16.9% -> 15.6%, volatility 19.5% -> 16.0%, return/vol 0.87 -> 0.97, worst year -6.2% -> -4.2%. A 12% vol target cuts risk but also return (10.3% CAGR, 9.3% vol, return/vol 1.11). Staged entry mostly holds cash; a blind 50/50 stagger matches or beats trend-staged. Hard 200DMA exits and a 20% drawdown stop hurt returns. |
| Fixes | `fixes_round3.md` | Membership CIKs and refresh steps fixed as above. |
| Audit | `worker_round3_audit.md` | Main numbers and frozen-rule isolation verified; report corrections applied. |

### What works together (proposed research architecture)

Prior work used hard AND-gates that became too thin. Round three supports a
layered design instead, where separate jobs do separate work:

1. **Frozen anchor (what not to touch):** frozen `Status`, `Safe Buy / Stop`,
   score and ranks stay as they are.
2. **Value and quality eligibility (what to consider):** earnings yield >= 8%,
   ROE > 0, F-Score >= 5. Missing inputs fail closed. This is the least-bad
   value family, not a proven edge.
3. **Price ceiling (how high is still safe):** research cap = lower of the
   frozen safe buy, 85% of the 52W high, and the analyst target times the
   frozen margin of safety. It never raises the frozen safe buy. BBY fails here
   (only 13.8% below its high; analyst-target ceiling $77.96 vs price $92.65).
4. **Timing (when):** price must be above the 200-day average. This is the
   path worker's best exploratory timing filter. Relative strength and market
   regime are **notes**, not hard gates.
5. **Risk (how much):** inverse-volatility relative weights capped at 10% per
   name among names that pass all layers, with the rest in cash. This is a
   risk control, not a return booster.
6. **Normal empty result:** the stack can say `NO SAFE BUY` or `WAIT` for every
   name. That is the expected outcome in a weak-breadth market.

This stack is implemented as a standalone research tool:
`tools/buyzone_lab.py` (`--check` and `--run`, output
`reports/buyzone_research/lab_readings.csv`). It is not wired into the app and
changes no frozen field.

### Current snapshot reading (2026-12-28 scan, descriptive only)

The stack was run on the 18 `IN BUY ZONE` rows:

- **10 WAIT - below 200-DMA**
- **7 NO SAFE BUY - above analyst-target safe**
- **1 NO SAFE BUY - near 52W high** (BBY)
- **0 research PASS names**

Market note: 32.3% of scan names are above their 200-DMA and the median stock
is 30.6% below its 52W high. This is a weak-breadth caution note, not a block.

So the current buy-zone list has no name that passes even the research stack.
The frozen rule still shows its 18 names; the app is not changed by this
research.

## 4. What still needs to happen before changing the frozen rule

- Collect point-in-time fundamentals, historical fair value/safe-buy/analyst
  targets, delisted prices, and 8-12+ quarters of 13F history.
- Forward-test the layered stack on saved future scans for a pre-registered
  period, with costs and a comparison to simply waiting for the frozen rule.
- Keep `NO SAFE BUY` and `WAIT` as normal outcomes. Do not lower a threshold
  just to fill a table. Do not turn a regime note into a hard market-timing
  signal from this sample.
- The frozen rule still stays in force. Nothing in round three proves a new
  dollar safe-buy rule, an ensemble, a regime gate or a risk algorithm that
  replaces it.

## 5. Files written

Reports:
`WHAT_WE_TRIED.md`, `ROUND3_BRIEF.md`, `gemini_round3_ideas.md`,
`round3_summary.md`, `worker_round3_path.md`, `worker_round3_ensemble.md`,
`worker_round3_regime.md`, `worker_round3_risk.md`, `worker_round3_audit.md`,
`fixes_round3.md`, `lab_readings.csv`.

Scripts and tables:
`scratch/worker_round3_path/`, `scratch/worker_round3_ensemble/`,
`scratch/worker_round3_regime/`, `scratch/worker_round3_risk/`,
`scratch/worker_round3_audit/`, `tools/gemini_research.py`,
`tools/buyzone_lab.py`.

Checks are reported in the final chat reply. Full biweekly network refresh and
paid APIs were not run.
