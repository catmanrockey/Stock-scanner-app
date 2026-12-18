# Next steps and forward-test plan

Date: 2026-12-18. Research only. The freeze in `reports/decisions.md` remains.

## 1. What not to do

- Do not replace the frozen four-signal mix with any method from this research.
  None passed the multiple-testing bar.
- Do not add bank residual income, REIT FFO/NAV, or a new fair-value score to
  the live app before the freeze is lifted.
- Do not reuse the 2010-2025 panels for a new search. The search is closed.
- Do not treat a single fair value as a buy trigger. Use a range and a margin of
  safety.
- Do not apply industrial EPV, Graham Number or DDM to banks, REITs, utilities
  or biotech.
- Do not trust analyst targets as intrinsic value. They are sentiment inputs
  with an optimism bias.

## 2. Immediate data fixes (allowed under the freeze)

1. **Preferred stock tags.** Include all common carrying and liquidation tags
   in every common-equity calculation. Confirm common BVPS, TBVPS, ROE and
   ROTCE for a sample of banks and REITs.
2. **Payout units.** Store payout in one unit (fraction or percent) and test
   the range. Add a check for values above 100% in REITs and below 0.
3. **Diluted shares and split basis.** Use one share basis across price,
   market cap and per-share values. Check recent splits and share classes.
4. **D&A, capex and maintenance capex.** Add consistent tags for D&A and
   recurring capex. Separate maintenance capex from growth capex.
5. **Debt and leases.** Include finance leases, preferred stock, minority
   interest and JV debt in EV. Do not mix net debt definitions.
6. **Segment and asset-class data.** Add industry-specific tags for REITs
   (FFO/AFFO/NOI), banks (NII, CET1, reserves) and insurers (combined ratio,
   reserves).
7. **Point-in-time fundamentals.** Build or buy an as-first-reported dataset
   with filing dates and restatement history. This is the main path to lifting
   the freeze.
8. **Delisted names.** Add historical constituents and delisted prices to fix
   survivorship in asset-class tests.

## 3. Forward paper-test list

These are candidates to log beside the frozen mix, not replace it. Record the
same dates and the same rules for at least two years.

| Candidate | Rule | Why | Kill criterion |
|---|---|---|---|
| Bank earnings yield / composite | Top fifth of banks by E/P or four-method composite, equal weight, 1-year hold, costs | Exploratory only: E/P +3.10 pts (t 1.83); RI +2.60 (t 1.25); no multiple-testing pass | Not validated. Kill if no edge after costs or no out-of-sample confirmation |
| REIT NAV / implied cap rate | Top fifth of equity REITs by NAV/price or implied cap rate vs property type | Better fit than GAAP models | No positive spread after costs in first 2 years |
| Broad fair-value median | Median of 8 independent methods, at least 6 available | Positive in all three panels; no single method dominates | Fails to beat frozen mix after 2 years |
| EPV + quality | EPV/price plus F-score or ROIC | Literature and PIT suggest quality helps | No improvement over frozen mix or high turnover |
| Reverse DCF expectation check | Flag names requiring >20% growth vs realised growth | Useful information, not a return signal | Not a buy/sell rule; measure whether flags predict disappointments |

## 4. Research agenda by asset type

### Banks

- Test residual income with a bank-specific cost of equity (beta, country,
  rate cycle) instead of fixed 9.5%.
- Use ROTCE, CET1, loan-loss reserves and AOCI.
- Test small vs large banks separately and include delisted banks.
- Build a proper stress case for credit losses.

### Insurers

- Separate P&C, life, reinsurance and mortgage insurers.
- Add combined ratio, reserve development and embedded value where available.
- Test with a longer history that includes catastrophe years.

### REITs

- Build true NOI from segment data instead of EBITDA proxy.
- Use property-type cap rates that vary over time, not fixed rules.
- Add same-store NOI, occupancy, lease duration and development pipeline.
- Separate equity, mortgage and specialized REITs. Add VICI to the real-estate
  classification if the scan label is fixed later.

### Cyclicals and resources

- Test mid-cycle EPV with 10-year average margins and trough margins.
- Add reserve-based NAV for energy and mining.
- Use commodity price decks and sensitivity tables.

### Utilities

- Build rate-base models with allowed ROE and capex.
- Test dividend DCF with regulated growth.
- Do not use generic FCF DCF for heavy-capex utilities.

### Biotech and high-growth

- Build rNPV with trial phase probabilities and patent life.
- Use cash runway and dilution scenarios.
- Treat reverse DCF as an expectations check, not a valuation for negative-FCF
  firms.

### Funds, holdcos and special situations

- Test NAV discounts, fee drag and look-through earnings.
- Build recovery waterfalls for distressed firms.
- Separate private marks from public market values.

## 5. Measurement protocol for any new signal

1. **Pre-register the rule** before looking at returns: universe, signal,
   holding period, weighting, costs and sample.
2. **Use point-in-time data** and include delisted names.
3. **Test out of sample** by time and by asset class/size.
4. **Use a high hurdle:** t > 3.0 for a new factor, or a deflated Sharpe that
   accounts for all tries.
5. **Include costs:** commissions, spread, market impact, borrow and taxes.
6. **Report bootstrap intervals** and the number of tests.
7. **Check economic sense:** why would this edge exist? Who is on the other
   side? Why does it persist?
8. **Forward paper trade** for two years before changing live scoring.

## 6. App changes for later (after freeze lifts)

- Show a **fair-value range** with low/base/high and the methods used.
- Add an **asset-class label** and switch the model set by label (REIT, bank,
  insurer, utility, etc.).
- Add a **reverse DCF** line: implied growth vs realised growth.
- Add an **input quality** badge: preferred stock, leases, negative FCF,
  missing tags, dilution.
- Keep the **margin of safety** separate from the fair value. Scale it by
  uncertainty.
- Never show a single fair value without the assumptions and uncertainty.

## 7. What would change the conclusion

- A point-in-time dataset with full history and delisted firms.
- A bank residual-income test that survives in large banks, cap-weighted
  baskets and out-of-sample periods.
- A fair-value range that beats simple equal-weight value+quality after costs
  in a forward record.
- A new asset-class model (REIT NAV or utility rate base) that is tested with
  true industry data, not proxies.

Until then, the honest summary is: **use asset-specific methods, show a range,
check expectations and quality, and do not claim a proven edge.**
