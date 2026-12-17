# Final audit of the corrected buy-zone formula

Date: 2026-12-16. Read-only audit of `recommended_formula.md` and
`scratch/buyzone_recommended_probe.py`. No app, frozen file, panel, existing
report, or formula/script was changed.

## Verdict

**Pass for the corrected snapshot and strict-overlay checks.** The corrected
formula no longer opens new names, never raises the old safe buy, blocks the
three risk-watch names that the first draft opened, and reproduces the reported
24-row counts and EZPW arithmetic.

**Pass with remaining gaps for the research claims.** The formula is still a
single-snapshot research label, not a return-tested replacement for the frozen
buy-zone rule. Several supporting-report gaps remain, mainly around using more
than one price source and the old “all-time high” wording in the price-history
and implementation-plan files.

## Checks run

| Check | Result | Detail |
|---|---|---|
| Corrected probe runs | **Pass** | `.venv/bin/python scratch/buyzone_recommended_probe.py` exits 0. |
| Strict overlay | **Pass** | Hard gate requires `Status == "IN BUY ZONE"`. Independent check: **0 of 6,512** non-buy rows pass the hard gates. |
| JLL / CI / CVS blocked | **Pass** | All three return `Research: blocked (not a frozen IN BUY ZONE; risk watch action)`. |
| All 24 refined safe buys <= old safe buy | **Pass** | Independent check: 0 violations. The code also enforces `min(refined_safe, old_safe)`. |
| Reported label counts | **Pass** | 12 clean, 5 wait, 3 watch, 3 data conflict, 1 low confidence. Matches `recommended_formula.md`. |
| EZPW arithmetic | **Pass** | Confidence 30; required MOS 32.0% (18% base + 14% uncertainty); refined safe $28.56 = $42.00 × (1 - 0.32); old safe $34.44; label `Research: watch (valuation confidence)`. |
| Current scan unchanged | **Pass** | Probe is read-only. It does not write a scan or panel. |
| No frozen file changed by this audit | **Pass** | This audit wrote only this report. All research files are untracked under `reports/buyzone_research/` and `scratch/buyzone_*`. Tracked working-tree changes shown by `git status` are pre-existing from earlier app/data work, not from this audit. |

## Audit gap status

| # | Audit gap | Status | Notes |
|---:|---|---|---|
| 1 | First candidate was not a strict overlay and opened `Wait (risk watch)` names | **Addressed** | Hard gates now require exact `IN BUY ZONE`, block `Watch Risk` / `Exit Risk` actions, and block negative ROIC spread. Non-buy rows pass 0 hard gates. |
| 2 | Scan price, scan 52-week high and saved-history price disagree | **Partial / disclosed** | Decision price is scan `Price`; history is used only for highest saved close and latest-close reconciliation. Gap >5% becomes `Research: data conflict (price)`; 2-5% costs confidence. EVR no longer flips. **Remaining:** scan `52W High` and saved-history high can still differ, and the 52-week cap uses scan `52W High` while the ceiling uses saved history. The mismatch is not reconciled or quantified in the formula report. |
| 3 | “All-time high” was only the highest saved close | **Addressed in formula; minor plan gap** | Formula uses “highest saved close”, shows date/start/rows, and disables the ceiling cap below 10 years of history. **Remaining:** `implementation_plan.md` still uses `ath` / “all-time high” wording in its field names and risk section. |
| 4 | Blank debt danger failed open; unreachable accounting row; 45% cap never bound; “first reason” text | **Mostly addressed** | Debt danger requires explicit false. The unreachable -20 accounting row is removed. The 45% cap is active (25% base + 20% extra). **Minor remaining:** report says “first reason” but the probe joins the first two blocked reasons. |
| 5 | 70/45 cutoffs are arbitrary and sensitivity was missing | **Disclosed** | Report calls the cutoffs provisional and names the 65/40 flip cases. **Remaining:** the full sensitivity table is in `formula_audit.md`, not repeated in the final formula. |
| 6 | Single snapshot cannot support a promoted rule | **Addressed / disclosed** | Bottom line and limitations say the exact formula cannot be backtested without historical fair value, safe buy, analyst targets and point-in-time highs. Proxy tests do not justify replacing the frozen mix. |
| 7 | Analyst-target handling is a proxy and may double-penalize | **Partial / disclosed** | Penalty is tiered by method count (1 method -35, 2 -25, 3+ -15), labelled a median proxy, and the report says to use the live `Fair Value Methods` spread when available. **Remaining:** no contributor count or dispersion in the saved scan; no historical analyst factor can be built from the free FMP key. |
| 8 | Price-history report had a winsorised t label error, mixed pre/post-filter numbers, and unreported sub-$1 benchmark basis | **Partial** | `Nov t` is corrected to `Nov t (winsor)`, and the mixed numbers now use the post-filter +11.7%, t 2.02, 3,040 observations. **Remaining:** `price_history.md` still calls the expanding high “all-time high” in labels, and does not state that the sub-$1 table keeps a benchmark that includes the dropped names, or that winsorisation limits use the full sample. |
| 9 | Data inventory had a wrong duplicate ticker count | **Addressed** | `data_inventory.md` now says 6,536 rows, 6,536 unique tickers, 0 duplicate tickers; 688 duplicate CIK groups noted separately. |
| 10 | External evidence was not independently verified | **Disclosed** | `academic_evidence.md` and `analyst_sources.md` include “What I could not verify”; `analyst_data_probe.md` is a live FMP probe. The academic papers were not re-opened in this audit. |

## Remaining gaps and recommended fixes

1. **Unify the price inputs or label the cross-source risk.** The decision price
   is correctly scan `Price`, but the 52-week cap uses scan `52W High` while the
   historical ceiling uses saved-history closes. Either recompute `52W High` and
   `200-DMA` from the same saved series used for the ceiling, or add a clear
   reconciliation note and a mismatch test for `52W High`.
2. **Update `implementation_plan.md` wording** from `ath` / “all-time high” to
   “highest saved close” and include the history start date and row count.
3. **Repeat the full 70/45 sensitivity table** in the final formula, or point to
   the table in `formula_audit.md` from the cutoff paragraph.
4. **Clarify the supporting price-history report** on the sub-$1 benchmark,
   full-sample winsorisation limits, and “highest close since data start”
   wording.
5. **Keep the formula research-only.** Do not integrate it as a replacement
   buy-zone rule. Use it only as a non-scoring detail label after the wording
   and price-source gaps are fixed, and test it on a new point-in-time sample
   before any frozen rule change.
