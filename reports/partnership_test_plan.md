# Partnership tests: written plan for owner approval

Date: 2026-12-15. Status: **not approved, not built, not shown as scores.**
This is the written test plan required before any partnership-specific test is
added. The corporate 16-test method and the 2010-2025 panel are not touched.

## Why partnerships need their own tests

The 44 partnership rows on the 🤝 Partnerships tab keep only Momentum, Margin
Stab, Low SBC and ROIC Spread. The corporate tests fail or mislead on
partnerships: depreciation makes accruals and cash conversion look saturated,
debt/equity around 4x is normal for midstream MLPs, unit issuance is normal
financing, and a missing Altman Z currently counts as a pass. Those tests are
masked out on purpose.

Four context tests are already valid and displayed: Momentum (44 of 44),
Margin Stab (37), Low SBC (28), ROIC Spread (41). The tab has no Score, no
Safe Buy, no Fair Value and no buy zone.

## Proposed tests (for approval only)

Each test would be a pass/fail or a displayed ratio, drawn from saved SEC tags
and saved prices. No weights, no composite and no ranking until the owner
approves the tests themselves.

| Test | Formula (plain words) | SEC tags / data | Why it fits a partnership | Pass bar (proposal) |
| --- | --- | --- | --- | --- |
| Distribution coverage | Cash from operations minus maintenance capex, divided by cash distributions paid | `NetCashProvidedByUsedInOperatingActivities`, capex tags, `PaymentsOfDistributions` / `DistributionMadeToLimitedPartner` | Shows whether distributions are funded by cash, not accounting earnings | Coverage at or above 1.1x in the latest year |
| Leverage | Net debt divided by EBITDA, using partnership debt and cash | Debt tags, `CashAndCashEquivalentsAtCarryingValue`, `OperatingIncomeLoss`, `DepreciationDepletionAndAmortization` | Replaces the corporate 4x net debt/EBITDA gate with a level relevant to MLPs | At or below 4.0x, and show the number even when it fails |
| EV / EBITDA | Enterprise value divided by EBITDA; partners' capital and units included | Price, units outstanding, debt, cash, EBITDA | Valuation comparison for capital-intensive pass-through businesses | Show the ratio; cheap bar proposed at EV/EBITDA at or below 9x, subject to sector check |
| Distribution yield | Cash distributions per unit over the last year divided by price | Distribution tags, units outstanding, saved close | Owner cash return; avoids the GAAP dividend-yield distortion | Show the yield; do not call it a buy signal |
| FCF yield | Free cash flow divided by enterprise value | Operating cash flow minus capex, debt, cash, market value | Cross-check on distribution coverage and valuation | Show the ratio; pass bar not set until data coverage is measured |
| Payout vs cash flow | Distributions divided by free cash flow | Distribution tags, operating cash flow, capex | Flags distributions funded by debt or asset sales | Show the ratio; caution above 100% |

## Data we already have

The SEC reader already reads `PartnersCapital`, `MembersEquity`, partnership
unit counts and distribution tags (`reports/partnerships.md`). ROIC Spread is
scored for 41 of 44 after that data fix. The 44 rows are saved in
`data/whole_market_scan.csv.gz` with `Entity Type` and applicability flags.

First build step after approval: a data-coverage report showing which of the
above tags exist for each of the 44 lines. No test is scored until coverage is
measured and shown as "N of 44".

## Test protocol (to protect the freeze)

1. **No test on the 2010-2025 panel.** The corporate freeze rule says no new
   searches or weight tests on that panel. Partnership tests would start as
   display-only columns on the 44-row partnership board.
2. **Forward-only evaluation.** Save each monthly snapshot with the raw inputs
   and the pass/fail values before returns are known. After 12 months, measure
   whether passing names differed from the partnership average. No peeking and
   changing thresholds on the 2010-2025 data.
3. **Written acceptance bar before any buy/sell model:** 12 months of forward
   snapshots, at least 30 partnerships with coverage, and a partnership-specific
   valuation model reviewed separately. Until then, no Safe Buy and no buy zone.
4. **No new composite score** until the owner approves the test set. Display
   each ratio with its source date and N of 44 coverage.

## Decisions needed from the owner

- Approve or reject each proposed test above.
- Choose the start date for the forward partnership snapshot.
- Confirm the partnership board stays reference-only (no buy zone) until the
  forward test completes.

Until the owner answers, no partnership scoring code is added.
