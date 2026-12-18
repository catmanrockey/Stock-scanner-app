# Asset-class valuation playbook

Date: 2026-12-18. Research only. The tests are evidence from saved data, not
live trading rules. See `00_MASTER_REPORT.md` and the `tests_*.md` files.

## 1. Common stock: mature, predictable business

**Primary methods**

1. **Owner earnings or FCFF DCF.** `OE = net income + D&A - maintenance capex -
   working capital change`; discount at cost of equity and do not subtract net
   debt. Or use FCFF with WACC and subtract net debt. Use 5-10 years and a fade
   to long-run growth.
2. **Greenwald EPV.** Normalized EBIT x (1 - tax) + D&A - maintenance capex,
   divided by WACC, minus net debt. This is the no-growth anchor.
3. **Normalized earnings multiple.** Mid-cycle EPS x a justified P/E based on
   growth, payout and cost of equity.

**Cross-checks**

- Reverse DCF: what growth does the price require?
- EV/EBIT and FCF yield vs peers and own history.
- Graham Number only as a floor reference, not a target.

**What tests showed**

- In 1,243 nonfinancial firms, the 11-method median was **0.652x price** and
  only **28.1%** looked cheap. The methods disagree widely.
- EPV was the best point-in-time method (+1.84 points, t 0.82), but not
  statistically significant.
- Maintenance capex and WACC moved values more than small formula changes.

**Red flags**

- Capex above D&A for several years; maintenance capex assumed equal to D&A.
- Falling margins, rising leverage, working capital absorbing cash.
- Serial acquisitions; goodwill and intangibles hide returns.
- Low WACC from a low beta on a cyclical or levered firm.

## 2. Cyclical stock (industrial, materials, energy, autos)

**Primary methods**

1. **Mid-cycle EPV.** Use 5-10 year average EBIT margin and tax, not current
   peak or trough. Compute EPV with all capex as maintenance and with the
   growth-capex split.
2. **Trough-margin EPV** as a downside bound. If the trough is negative, the
   result is not usable.
3. **Mid-cycle EV/EBIT or P/E.** Use average EBIT or EPS, not one year.

**Cross-checks**

- Replacement cost or capacity cost per unit.
- FCF through the cycle; debt maturity wall.
- Inventory, commodity spread, utilization and order book.
- Reverse DCF at current price; peak margins usually need high growth to justify.

**What tests showed**

- Cyclical sectors have low EPV coverage because current or average margins can
  be negative. CAT EPV was $145.76 vs scan value $434.72 and 5y FCF DCF
  $215.57.
- Trough EPV has much lower coverage and wider spread than base EPV.

**Red flags**

- Valuing on peak EPS x peak multiple.
- Ignoring working-capital swings and inventory build.
- Assuming the last 5 years are "normal" after a commodity boom.

## 3. High-growth, technology and intangibles

**Primary methods**

1. **Scenario DCF.** Separate base, upside and downside; vary growth, margin
   and terminal share. Use R&D capitalisation when R&D is a real investment.
2. **Unit economics.** Revenue per user/customer, gross margin, payback,
   churn, lifetime value, contribution margin.
3. **Reverse DCF.** What growth and margin does the price require? This is often
   more useful than a point fair value.

**Cross-checks**

- EV/Sales, EV/EBITDA, PEG, FCF yield; compare with growth-adjusted peers.
- Stock-based compensation: expense it or use diluted shares, not both.
- Check dilution, acquisitions and capitalized software.

**What tests showed**

- AAPL: EPV $89.40, R&D-capitalized DCF $152.50, scan value $225.08. Book and
  DDM values were much lower and not useful.
- Reverse DCF: Technology median implied growth 14.1%; **47.9%** of solved
  tech names required more than 15% growth.
- R&D capitalization applies to 413 of 1,243 firms (33.2%).

**Red flags**

- Using book value for an asset-light firm.
- Dividend models for low-payout firms.
- Growth > 20% forever; ignoring terminal margin compression.
- Huge SBC and dilutive grants hidden in adjusted EPS.

## 4. Banks

**Primary methods**

1. **P/TBV vs ROTCE.** Compare price/tangible book with sustainable return on
   tangible common equity.
2. **Faded residual income.** Start with common BVPS. Fade ROE or ROTCE to Ke
   over 10 years. Grow book by retained earnings. Use actual payout, clipped.
3. **Justified P/B.** `P/B = (ROE - g)/(Ke - g)` only as a cross-check.

**Cross-checks**

- Earnings yield, peer P/TBV, dividend yield.
- CET1 capital, loan-loss reserves, nonperforming loans, charge-offs.
- AOCI and unrealized securities losses.
- Deposit beta and net interest margin through the rate cycle.

**What tests showed**

- 43 banks: class median methods 0.949x price; scan value 1.329x price.
- Simple RI 1.072x; faded RI 0.943x. One-stage perpetual ROE is too high.
- Asset-class backtest: residual income **+2.60 points a year**, t 1.25,
  9/16 years. Composite +3.11, t 1.34; earnings yield +3.10, t 1.83, p 0.034.
  Large banks (mcap >= $1b) RI +4.64, t 1.71; cap-weighted +4.35, t 1.06.
  These are not reliable after multiple testing.

**Red flags**

- Preferred stock left inside common equity (JPM $20.045B).
- Graham Number on a leveraged bank; it reads high.
- DDM when the bank retains most earnings.
- Using a fixed 9.5% Ke for all banks across all rate regimes.
- Cheap banks with rising bad loans or weak capital.

## 5. Insurers

**Primary methods**

1. **P/B vs normalized ROE.**
2. **Faded residual income.** Same structure as banks, using common BVPS,
   ROE/ROTCE, payout and Ke.
3. **P&C combined ratio** and reserve development; life embedded value.

**Cross-checks**

- Book value growth, investment yield, catastrophe exposure.
- Reserve development and prior-year reserve releases.
- Solvency/capital ratios; reinsurance recoverables.

**What tests showed**

- 32 insurers: median methods 1.036x price; scan value 1.242x price.
- Simple RI 1.820x; faded RI 1.018x. One-stage is too high.
- Asset-class composite +0.57 points (t 0.18), not reliable. Book/market alone
  +1.91 (t 0.48).

**Red flags**

- Using a single combined-ratio proxy for all insurance types.
- Ignoring reserve cycles and catastrophe years.
- Simple RI on a high-ROE insurer such as Progressive.
- Low-payout insurers valued with DDM.

## 6. Equity REITs

**Primary methods**

1. **P/FFO and P/AFFO.** FFO = net income + D&A + real-estate impairment -
   property gains. AFFO subtracts recurring capex.
2. **NAV at a cap rate.** `NAV = NOI / cap rate - net debt - preferred`.
3. **Implied cap rate.** `NOI / EV` (EV includes debt and preferred).

**Cross-checks**

- Dividend coverage from AFFO; payout ratio.
- Same-store NOI growth, occupancy, lease duration and rent spreads.
- Development pipeline, JV debt, cap-rate assumptions by property type.
- P/B as a reference only; accounting book is not appraisal NAV.

**What tests showed**

- 56 equity REITs: median of all methods **0.819x price**; scan value 0.813x.
- FFO median multiple 1.000 by construction (52 names); AFFO 1.000 with only
  24 names.
- Book NAV 0.504x; Gordon DDM 0.631x; two-stage DDM 0.672x; NAV 0.933x.
- Asset-class backtest: no reliable REIT signal. FFO yield -2.66 (t -1.17);
  book/market -0.57 (t -0.23); composite -0.74 (t -0.26).
- Equal-weight FFO/AFFO yields are not enough; cap-rate and asset quality matter.

**Red flags**

- Using GAAP EPS or generic EPV on a REIT.
- Using raw book value as NAV.
- Using a single cap rate for all property types.
- High growth/development REITs where EBITDA is far below price-implied NOI.
- Mortgage REITs counted as equity REITs.

## 7. Mortgage REITs

**Primary methods**

1. **Tangible book value and P/TBV.**
2. **Net interest spread** (net interest income / average common equity).
3. **Dividend coverage** and leverage.

**Cross-checks**

- Prepayment and credit marks; agency vs non-agency exposure.
- Repo funding, margin calls, hedge gains/losses.
- Distribution yield vs return of capital.

**What tests showed**

- 7 names: median P/B **0.458x**, P/TBV 0.480x, dividend yield 21.2%.
- Constant-growth DDM gave $15.97 for AGNC on $8.18 book value. That is not
  credible; use book value as the anchor.
- The market often prices these below book; check credit and book marks, not
  just the discount.

**Red flags**

- Using equity-REIT FFO or cap-rate NAV.
- Treating a 15-20% dividend yield as free income.
- Ignoring prepayments, spread duration and financing rollover.

## 8. Utilities

**Primary methods**

1. **Rate-base valuation.** Regulated rate base x allowed ROE, plus PV of
   rate-base growth from capex.
2. **Dividend DCF.** Stable payout and allowed-ROE growth.
3. **DCF of regulated cash flow** with capex and rate-case timing, not generic
   FCF.

**Cross-checks**

- Rate cases, allowed ROE, equity ratio, regulatory lag.
- Capex plan, affordability, wildfire/storm liability.
- P/E and dividend yield vs allowed ROE.

**What tests showed**

- Utilities had only 14 of 44 firms with solvable reverse DCF because 29 had
  non-positive FCFF and one had invalid enterprise value. Their median implied
  growth (20.0%) is not a sector average.
- KO is a low-beta example; CAPM gave a 5.8% WACC and a high EPV. A low
  discount rate on a utility-like business raises value a lot.

**Red flags**

- Generic FCF DCF on a heavy-capex utility.
- Ignoring rate-case risk and regulatory lag.
- Using a utility's dividend yield without checking payout and capex.

## 9. Energy and mining

**Primary methods**

1. **NAV per reserve.** PV of reserve cash flows at a price deck minus net
   debt; value per barrel, MCF or ounce.
2. **Cycle-normalized EPV / EV/EBITDAX.**
3. **Replacement cost / cost curve.**

**Cross-checks**

- Reserve life, finding and development cost, depletion.
- Commodity price sensitivity; hedge book.
- Debt maturity and covenant headroom.
- Jurisdiction, permit, and partner risk.

**What tests showed**

- Energy median implied growth -1.5% in reverse DCF; 14.7% required >15%.
- Basic materials had high implied growth (19.1% median); 57.6% had solved
  values. Read sector medians with care.

**Red flags**

- Valuing on spot commodity prices or one-year earnings.
- Reserve estimates without price deck and decline assumptions.
- Ignoring asset retirement obligations and JV debt.

## 10. Holding companies

**Primary methods**

1. **Sum-of-the-parts NAV.** Market or DCF value of stakes, minus parent debt
   and tax leakage.
2. **Look-through earnings and cash flow.**
3. **Holdco discount history.**

**Cross-checks**

- Control premium or discount; liquidity of stakes.
- Double leverage at the parent.
- Tax basis and potential capital gains.

**What tests showed**

- Not tested directly on saved data. This is a literature and practice review.

**Red flags**

- Using consolidated P/E for a holding company with listed stakes.
- Ignoring parent debt and tax.
- Assuming the historical discount will close on a fixed schedule.

## 11. Funds, BDCs and closed-end funds

**Primary methods**

1. **NAV and discount/premium to NAV.**
2. **NII and distribution coverage** for BDCs and credit funds.
3. **Fee drag and leverage.**

**Cross-checks**

- Portfolio credit quality, floating-rate exposure, non-accruals.
- Distribution composition (income vs return of capital).
- Liquidity of the fund and premium/discount history.

**What tests showed**

- Not tested directly. Literature and industry practice only.

**Red flags**

- Paying a premium to NAV for an illiquid portfolio.
- Treating a high distribution as total return.
- Ignoring leverage and fee compounding.

## 12. Distressed and special situations

**Primary methods**

1. **Liquidation/recovery waterfall.** Enterprise value distributed by claim
   priority.
2. **Going-concern DCF** only if the business can be fixed.
3. **Cash runway and covenant analysis.**

**Cross-checks**

- Secured vs unsecured claims; liens; guarantees.
- Restructuring plan, judge, timeline and legal costs.
- Asset sale values and debtor-in-possession financing.

**What tests showed**

- Not tested on saved data. Literature and practice review only.

**Red flags**

- Using an equity DCF when debt is impaired.
- Assuming assets sell at book.
- Ignoring legal priority, taxes and time.

## 13. Biotech

**Primary methods**

1. **rNPV by pipeline asset.** Probability of success x PV of future cash flow
   minus development cost, summed across assets.
2. **Cash runway.**
3. **Scenario/decision tree** for trial outcomes.

**Cross-checks**

- Trial phase, endpoint, patient population, competition.
- Patent life and exclusivity; pricing and reimbursement.
- Partner terms, royalties and milestone obligations.
- Dilution and financing needs.

**What tests showed**

- Not tested with saved data. Reverse DCF cannot solve for 456 firms with
  non-positive FCFF, many of them biotech.

**Red flags**

- Using current EPS, book or Graham Number.
- Using a single probability for all pipeline assets.
- Ignoring dilution before the drug is approved.

## 14. Preferred stock and credit

**Primary methods**

1. **Yield and spread** to Treasury or credit benchmark.
2. **Call-adjusted yield** and dividend coverage.
3. **Credit metrics** and recovery analysis.

**Cross-checks**

- Deferral terms, covenants, change-of-control.
- Bank regulatory treatment (additional Tier 1, etc.).
- Duration and rate sensitivity.

**What tests showed**

- Not tested directly. Preferred stock was fixed as an input in equity tests;
  it must be removed from common equity and added to EV.

**Red flags**

- Treating preferred yield as an equity dividend yield.
- Ignoring call risk or deferral.
- Using common P/E for a preferred claim.

## 15. Commodities, gold and other real assets

**Primary methods**

- **Cost curve** and marginal production cost for industrial commodities.
- **Futures/forward curve** for storage and roll.
- **Real rates and reserve demand** for gold.
- **Cap rate and replacement cost** for real estate, farmland and infrastructure.

**What tests showed**

- Not tested. The scan and facts cache are equity-focused.

**Red flags**

- Applying earnings multiples to the commodity itself.
- Assuming spot prices persist.
- Ignoring roll yield, storage cost and carry.

## 16. Crypto, art, collectibles and cat bonds

**Methods**

- Crypto: network fees, active users, token supply, on-chain flows, cost of
  production, relative to larger networks. Treat as speculative; no stable
  cash-flow anchor.
- Art/collectibles: auction comparables, provenance, condition, scarcity,
  carrying costs.
- Cat bonds: spread vs expected loss and risk load; trigger and attachment.

**What tests showed**

- Not tested. Do not mix these with equity fair-value rules.

## 17. Summary table

| Asset type | Best primary | Best cross-check | Worst method |
|---|---|---|---|
| Mature stock | Owner-earnings/FCFF DCF, EPV | Reverse DCF, EV/EBIT | DDM for low payers |
| Cyclical | Mid-cycle EPV | Trough EPV, replacement cost | Peak EPS x peak P/E |
| Growth/tech | Scenario DCF, R&D DCF | Reverse DCF, EV/Sales | Book value, DDM |
| Bank | P/TBV vs ROTCE, faded RI | Earnings yield, stress capital | One-stage RI, Graham |
| Insurer | P/B vs ROE, faded RI | Combined ratio, embedded value | One-stage RI |
| Equity REIT | P/FFO, P/AFFO, NAV | Implied cap rate, dividend cover | GAAP EPS, raw book |
| Mortgage REIT | P/TBV, NII spread | Dividend cover, credit marks | Constant-growth DDM |
| Utility | Rate-base value, dividend DCF | Capex plan, peer P/E | Generic FCF DCF |
| Energy/mining | NAV per reserve | Cost curve, EV/EBITDAX | Spot P/E |
| Holding company | Sum-of-parts NAV | Look-through earnings | Consolidated P/E |
| Fund/BDC/CEF | NAV and discount | NII/distribution cover | DDM on unstable payout |
| Distressed | Recovery waterfall | Cash runway, claims | Equity DCF |
| Biotech | rNPV, cash runway | Trial scenarios | EPS, book |
| Preferred/credit | Spread, call-adjusted yield | Coverage, covenants | Equity P/E |
| Commodities/real assets | Cost curve, cap rate | Futures curve, comps | Earnings multiple |
