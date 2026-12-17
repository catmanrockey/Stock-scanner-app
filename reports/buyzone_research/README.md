# Buy-zone refinement research

Started 2026-12-16 at the user's request. Updated 2026-12-17 with the
non-scoring detail view, follow-up fixes and the full research stress test.

## Scope

Find a better buy-zone formula using:
- the saved 2010-2025 panels and 20-year price history we already have;
- public research on margin of safety, valuation, drawdowns and analyst targets;
- real analyst, insider and institutional data sources we can access.

## Freeze rules

- Do not change frozen signals, weights, scores, ranks, buy-zone tests, reports or the 2010-2025 panel.
- Do not promote a new method from this research. Treat every result as a candidate for review.
- Do not put keys or secrets in files or chat.
- Use existing libraries and `.venv/bin/python`.
- Write only inside `reports/buyzone_research/` and `scratch/buyzone_*`.

## Output

Each worker writes one report in this folder and reports the path and key findings.

## Reports

- `recommended_formula.md` — corrected final formula and current-scan result
- `followup_fixes.md` — audit-gap fixes, checks and remaining limits
- `formula_audit.md` — independent audit of the first candidate
- `formula_candidate.md` — first draft, kept for history
- `panel_analysis.md` — 2010-2025 fundamental panel study
- `price_history.md` — 2010-2025 price-history study
- `market_regimes.md` — 2000-2025 market regimes
- `academic_evidence.md` — academic and industry evidence
- `analyst_sources.md` — analyst, insider, institutional and 20-year data sources
- `analyst_data_probe.md` — live FMP analyst-data probe
- `data_inventory.md` — data coverage and gaps
- `formula_backtest.md` — proxy backtest of candidate gates
- `implementation_plan.md` — freeze-safe integration note (now implemented as a non-scoring detail view)
- `full_test_summary.md` — consolidated results of all nine new test areas
- `survival_gates_panel.md` — Altman, accrual, cash-burn, dilution and ROIC panel gates
- `financial_survival_gates.md` — bank/insurer proxy and reconstructed equity/assets gates
- `debt_refinancing_gates.md` — current ratio, interest coverage, net debt/EBITDA and debt/equity gates
- `sbc_beneish_gates.md` — SBC/OCF and Beneish gates with validation
- `trend_falling_knife_gates.md` — momentum, drawdown recovery and knife filters
- `quarterly_deterioration_gates.md` — quarterly gross-margin and net-income deterioration proxies
- `macro_adjusted_mos.md` — macro-regime proxies, cash overlays and data gaps
- `sell_rules_extended.md` — stops, trailing stops, targets and partial trims on three panels
- `snapshot_gate_impact.md` — current 24-buy gate impact and delisted/CIK coverage audit
- `investor_lessons_2026-12-17.md` — investor research, trade-history lessons, new non-scoring screens and code audit fixes
- `audit_runs.md` — full check-suite runs and results
