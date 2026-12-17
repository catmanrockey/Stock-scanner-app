# Follow-up fixes for the refined buy-zone work

Date: 2026-12-17. This note records the fixes made after
`final_formula_audit.md`. No frozen signal, weight, score, rank, buy-zone rule,
panel or saved scan was changed.

## What changed

1. **Added a strict, non-scoring detail view.**
   - New pure helper `tools/refined_buyzone.py`.
   - `android_scanner_app.py` has `REFINED_BUYZONE_RESEARCH_VIEW = True` and a
     new section `🧪 Refined buy zone (research)` in saved detail and live lookup.
   - The section never changes the frozen status, score, rank, bucket, action,
     alerts, ledgers or downloads.
   - The section shows the research label, confidence, refined safe buy,
     required margin of safety, highest saved close with its date and history
     start/row count, the comparison with the frozen safe buy, and the reasons
     table inside an expander.

2. **Made the probe and the view use one rule set.**
   - `scratch/buyzone_recommended_probe.py` now calls the helper.
   - The helper and the probe use the scan price for the decision.
   - Hard gates fail closed on missing or malformed evidence, including blank
     debt danger, blank accounting flag, missing momentum and non-positive
     prices.
   - The 45% margin-of-safety cap is active.
   - Missing numeric confidence fields take the worst penalty for that check.
     Examples in the current scan: HAL's missing 5-year valuation percentile
     costs 5 points; GOOG's missing short interest costs 10 points.

3. **Added the 52-week-high cross-source check.**
   - A scan 52-week high that differs from the saved-history 52-week high by
     more than 5% costs 5 confidence points.
   - A gap above 10% gives `Research: data conflict (52W high)`.
   - Current cases: UNH (7.1%) and HRB (6.9%) each lose 5 points; no current
     name crosses the 10% conflict threshold.

4. **Fixed wording and documentation.**
   - The detail view uses **highest saved close**, not "all-time high", and
     shows the history start date and row count in the price-history warning.
   - `implementation_plan.md` now matches the implemented code and uses
     `highest_saved_close` terminology.
   - `recommended_formula.md` now includes the corrected 70/45 sensitivity
     tables and the 52-week-high reconciliation rule.
   - `formula_backtest.md` and `market_regimes.md` now say "high since data
     start" or "high since 2000" where the old labels claimed an all-time high.

## Current 24-row snapshot

| Research label | Count | Names |
|---|---:|---|
| `Research: clean` | 12 | BBY, ADBE, LOPE, MCY, SEIC, UNH, FCFS, EVR, BRC, UHS, BR, ENS |
| `Research: wait (above refined safe)` | 6 | AYI, MAT, BMY, GOOG, GOOGL, HAL |
| `Research: watch (valuation confidence)` | 3 | HRB, EZPW, PRDO |
| `Research: data conflict (price)` | 3 | ACN, ALV, SAIC |
| `Research: low confidence` | 0 | none |

- Zero non-buy rows pass the hard gates.
- JLL, CI and CVS are blocked because they are not in the frozen buy zone and
  carry a risk-watch action.
- All 24 refined safe buys are at or below the frozen safe buy.
- EZPW: confidence 30, frozen safe $34.44, refined safe $28.56, highest saved
  close $38.07 on 2011-07-07 (history starts 2011-01-03, 4,011 rows), label
  `Research: watch (valuation confidence)`.

## Audit gap status after the follow-up

| Gap | Status | Notes |
|---:|---|---|
| 1. Not a strict overlay | Closed | Exact frozen status is a hard gate. Non-buy rows fail closed. |
| 2. Price-source mismatch | Closed for this snapshot | Scan price is the decision price. Price gap over 5% is a conflict; 52-week-high gap over 5% costs confidence and over 10% is a conflict. The two sources are still different feeds, but the mismatch is now visible. |
| 3. "All-time high" wording | Closed | Helper, view, plan and formula report use "highest saved close"; the warning shows start date and row count. |
| 4. Blank debt danger, unreachable row, 45% cap | Closed | Blank debt fails closed; the unreachable -20 accounting row is gone; the 45% cap can bind. |
| 5. Sensitivity table | Closed | Corrected clean-floor and low-floor sensitivity tables are in `recommended_formula.md`. |
| 6. Single snapshot cannot promote a rule | Disclosed | The view is non-scoring and says it is not validated. |
| 7. Analyst data limits | Partly closed | Method count and live method spread are handled. Contributor count, dispersion and a historical analyst factor still need a paid data feed. |
| 8. Price-history wording and bases | Closed | `price_history.md` states the sub-$1 benchmark and full-sample winsorisation basis; other reports were aligned. |
| 9. Duplicate ticker count | Closed | Corrected in `data_inventory.md`. |
| 10. External evidence not re-verified | Disclosed | Still disclosed in the source reports; no paid feed was added. |

## Checks run

- `.venv/bin/python tools/refined_buyzone.py --check`
- `.venv/bin/python scratch/buyzone_recommended_probe.py`
- `.venv/bin/python tools/render_check.py`
- `.venv/bin/python tools/stock_changes.py --check`
- `.venv/bin/python tools/data_check.py`
- `.venv/bin/python -m py_compile android_scanner_app.py tools/refined_buyzone.py scratch/buyzone_recommended_probe.py`
- `git diff --check`

## What is still not fixed

- No true 20-year survivorship-free stock history or point-in-time fair value,
  safe buy or analyst target history exists in the saved data.
- The free analyst keys cannot support a universe-wide analyst factor.
- The confidence weights and 70/45 cutoffs are still judgment calls.
- The research label cannot be promoted to a frozen buy rule without a new
  out-of-sample test that clears the bar in `recommended_formula.md`.
