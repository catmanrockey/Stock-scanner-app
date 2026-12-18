# Method catalog

Date: 2026-12-18. Research only.

This catalog lists the fair-value methods found in the source review. Each row
gives the idea, a formula sketch, the best asset types, what data is needed and
the main failure modes. "Tested" means the method was run in one of the saved
data tests in this folder. Formulas are simplified; see the test reports for
exact code.

## A. Intrinsic cash-flow methods

| Method | Origin / common users | Formula sketch | Best for | Data needed | Main failure modes |
|---|---|---|---|---|---|
| FCFF DCF | McKinsey, Damodaran, Morningstar, almost all banks | `EV = sum FCFF_t/(1+WACC)^t + TV/(1+WACC)^n`; `equity = EV - net debt` | Mature firms with positive, forecastable FCF | Revenue, EBIT, tax, D&A, capex, working capital, WACC | Terminal value is most of value; WACC errors; growth forecasts; ignores optionality |
| FCFE DCF | Damodaran, Penman | Discount `FCFE = CFO - capex + net borrowing` at cost of equity; no net-debt subtraction | Levered firms with stable debt policy | Cash flow, debt schedule, Ke | Debt policy changes; equity cash flow can be negative; double-counting debt if done wrong |
| Owner-earnings DCF (Buffett) | Buffett, Munger, many value investors | `OE = net income + D&A - maintenance capex - working capital change`; discount at Ke | Mature, asset-light, predictable firms | Maintenance capex estimate, D&A, working capital | Maintenance capex is a guess; owner earnings are equity cash flow, so do not use WACC and subtract debt again |
| FCFE / owner-earnings + WACC (common error) | Common spreadsheet mistake | Use equity cash flow with WACC and subtract net debt | Never in this form | - | Double-counts debt and uses the wrong discount rate; fixed in this research |
| Dividend discount model (Gordon) | Graham-Dodd, Gordon, utilities, banks | `P = D1/(Ke-g)` | Stable, high-payout dividend payers | DPS, Ke, growth | Very sensitive to `Ke-g`; low-payout firms look cheap; assumes perpetual dividends |
| Two-stage / H-model DDM | Damodaran, industry practice | High growth for N years, then fade or constant growth | Mature dividend payers with a transition | DPS, Ke, short and long growth | Assumes dividends are the right cash flow; ignores retained capital |
| Residual income / EVA | Penman, Stern Stewart, bank analysts | `V = B0 + sum (ROE_t - Ke) B_{t-1}/(1+Ke)^t`; fade to Ke | Banks, insurers, capital-intensive firms | Book equity, ROE/ROTCE, payout, Ke | One-stage perpetual ROE explodes for high-ROE firms; book value distortions; AOCI |
| Adjusted present value (APV) | Damodaran, M&A practice | `APV = unlevered value + tax shield value - distress cost` | Leveraged transactions, LBOs, capital-structure changes | Debt schedule, tax rate, cost of distress | Tax shield and distress cost are hard to estimate |
| Excess-return (economic profit) model | McKinsey, Koller | `V = invested capital + PV of (ROIC - WACC) x invested capital` | Firms where reinvestment drives value | ROIC, reinvestment, WACC | Same terminal-value issues; hides poor capital allocation |
| Greenwald EPV | Bruce Greenwald | `EPV = (normalized EBIT x (1-tax) + D&A - maintenance capex)/WACC - net debt` | Mature, cyclical, no-growth or average-cycle firms | Normalized EBIT margin, D&A, maintenance capex, WACC | Assumes zero growth; maintenance capex and normalized margin are estimates; poor for high-growth firms |
| Trough-margin EPV | Conservative value practice | Same as EPV but use a trough EBIT margin | Cyclicals, commodity firms | 5-10 year margins | Can produce negative values; too harsh for structural growers |
| Reverse DCF | Expectations investing; Mauboussin, Rappaport | Solve for growth or margin that makes DCF equal current EV | Any firm with positive FCF; expectation checks | Current price, EV, FCF, WACC | Not a value verdict; low FCF can make implied growth huge; depends on WACC |
| R&D-capitalized DCF | Damodaran, tech analysts | Capitalize R&D over its useful life; add back amortisation; adjust FCF and tax | Tech, pharma, R&D-heavy firms | R&D history, amortisation life, tax | R&D life is uncertain; does not fix acquisition accounting or stock compensation |
| Stock-based-compensation-adjusted DCF | Tech valuation practice | Treat SBC as a cash cost or dilute share count | Tech and high-SBC firms | SBC, diluted shares | Double counting if both expensed and diluted; future SBC unknown |
| League-of-Nations / unequal-life DCF | Old valuation practice | Compare projects with different lives via equivalent annual annuity | Project finance, capital budgeting | Cash flows, life, discount rate | Not a firm-level equity method |
| Monte Carlo / scenario DCF | Damodaran, quant analysts | Simulate distributions for growth, margins, WACC; report value distribution | High-uncertainty firms, biotech, cyclicals | Distributions and correlations | False precision; bad distributions; garbage in, garbage out |
| Real-options valuation | Corporate finance, natural resources, pharma | Option value of delay, expansion, abandonment, or pipeline | Mining, oil, biotech, real estate development | Volatility, asset value, exercise cost, time | Hard to estimate; easy to overvalue; not useful for most public stocks |

## B. Earnings-power, asset and accounting methods

| Method | Origin / common users | Formula sketch | Best for | Data needed | Main failure modes |
|---|---|---|---|---|---|
| Graham Number | Benjamin Graham | `sqrt(22.5 x EPS x BVPS)` | Defensive value screens for industrial firms | EPS, BVPS | Not for banks, REITs, asset-light firms; uses current EPS; ignores growth and quality |
| Graham defensive screen | Benjamin Graham | P/E <= 15, P/B <= 1.5, P/E x P/B <= 22.5, current ratio >= 2, earnings stability, dividends | Deep value / defensive | 10-year EPS, current assets/liabilities, dividends | Rare in modern samples; penalises good firms; accounting book distortions |
| Net-net / NCAV | Benjamin Graham | `NCAV = current assets - total liabilities - preferred`; buy at <= 2/3 NCAV | Broken small caps, distressed, asset-heavy | Current assets, liabilities, preferred | Rare; assets may be worth less than book; management may burn cash |
| Liquidation value | Graham, Klarman, distressed funds | Asset recovery value minus liabilities and costs | Distressed, liquidations, asset plays | Asset-by-asset recoveries, claims | Recovery rates are estimates; legal and time costs |
| Reproduction cost / replacement cost | Tobin's q, Greenwald, resource investors | Cost to rebuild the asset base vs market value | Utilities, REITs, capital-intensive, natural resources | Asset base, replacement cost, obsolescence | Intangibles and brand often missing; old assets may be obsolete |
| Book value / P/B | Classic value; financials | `P/B = price / common BVPS` | Banks, insurers, asset-heavy firms | Common equity, shares | Accounting cost; ignores ROE; preferred stock must be removed |
| Tangible book / P/TBV | Bank and insurer analysts | `(common equity - goodwill - intangibles)/shares` | Banks, insurers, lenders | Common equity, goodwill, intangibles | Ignores franchise value; tangible book can be stale |
| Replacement book / adjusted book | Asset value investors | Restate assets/liabilities to market or replacement value | REITs, holdcos, natural resources | Asset marks, debt marks | Mark-to-market estimates; tax liabilities |
| Normalized earnings / average EPS | Graham, cyclical analysts | Average EPS through the cycle x fair multiple | Cyclicals, commodity, industrial | 5-10 year EPS history | The cycle may differ from history; structural changes |
| Earnings power value (EPV) + growth | Greenwald; value investors | `EPV + PV of growth opportunities` | Mature firms with identifiable growth | EPV, reinvestment, growth returns | Growth part is as uncertain as DCF |
| Reproduction / replacement cost of customers | Subscription/telecom analysts | Cost to acquire the subscriber base or network | Telecom, cable, subscription businesses | Subscriber acquisition cost, churn | Intangible value may not be transferable |
| Sum-of-the-parts NAV | Holding-company analysts, conglomerates | Add market or DCF value of each segment, subtract parent debt and tax | Conglomerates, holding companies, REITs | Segment financials, ownership stakes, debt | Segment data gaps; holdco discount; tax leakage |
| Dividend capacity / free cash flow to equity | Income investors | `FCFE - preferred dividends - maintenance capex` available to common | Banks, utilities, REITs, mature payers | FCFE, preferred dividends, capex | Capex and working capital can swing; not the same as dividends |
| Capitalized cash flow (rent, royalty, NII) | Real estate, royalty trusts, lenders | `Cash flow / required yield` | REITs, royalties, mortgage REITs | Cash flow, required yield | Yield assumption drives value; growth ignored |

## C. Relative and multiple methods

| Method | Origin / common users | Formula sketch | Best for | Data needed | Main failure modes |
|---|---|---|---|---|---|
| P/E | Everyone | `Price / EPS`; compare with peers/history | Mature, profitable firms | EPS, peer group | EPS can be negative or cyclical; accounting differences |
| Normalized P/E | Graham, value investors | Price / average or mid-cycle EPS | Cyclicals, mature firms | EPS history | Normalization choice changes the answer |
| Forward P/E | Street, growth investors | Price / next-year EPS estimate | Stable forecastable firms | Analyst estimates | Estimates are biased and revised; not intrinsic |
| PEG | Peter Lynch | `P/E / expected EPS growth rate` | Growth at a reasonable price | Growth estimate | Growth estimate is noisy; misleading for cyclicals and low-growth firms |
| EV/EBIT | Greenblatt, Acquirer's multiple | `EV / EBIT` | Capital-intensive, cross-capital-structure comparisons | EV, EBIT | Ignores tax, D&A, capex; financials need different definitions |
| EV/EBITDA | Private equity, credit, media | `EV / EBITDA` | Mature capital-intensive firms; M&A | EV, EBITDA | Ignores capex, working capital, tax; overvalues capex-heavy firms |
| EV/EBITDAX | Energy / mining | EV / EBITDA before exploration expense | E&P companies | EBITDAX, reserves | Exploration success and depletion not captured |
| EV/Sales | Software, early-stage | `EV / Revenue` | High-growth, low-margin firms | Revenue, EV | Ignores profitability; only a sanity check |
| EV/FCF | Value, quality investors | `EV / free cash flow` | Mature firms with positive FCF | FCF, EV | Cyclical FCF; capex volatility |
| P/B | Banks, insurers, asset managers | Price / book value per share | Financials, asset-heavy | BVPS | Book is cost; ROE and risk matter |
| P/TBV | Banks, insurers | Price / tangible book per share | Financials | TBVPS | Ignores franchise; goodwill adjustments |
| P/FFO | REIT analysts, Nareit | Price / funds from operations per share | Equity REITs | FFO | FFO proxy vs Nareit FFO; ignores capex and gains |
| P/AFFO | REIT analysts | Price / adjusted FFO per share | Equity REITs | AFFO / recurring capex | AFFO definitions differ; data often missing |
| P/NAV | REITs, holdcos, resource firms | Price / net asset value per share | REITs, resource, holding companies | NAV estimate | NAV depends on cap rate/reserve assumptions |
| Dividend yield | Income funds, utilities, REITs | DPS / price | Mature dividend payers | DPS | High yield can signal risk or value trap; payout sustainability |
| Sector median multiple | Relative value desks, Morningstar | Peer median multiple x company metric | Most industries | Peer set, metric | Peer set selection; entire sector can be mispriced |
| Historical multiple | Technical / relative value | Company's own median multiple x metric | Stable firms | Long history | Past regime may not repeat; structural change |
| Acquirer's Multiple | Tobias Carlisle | `EV / operating earnings` (EBIT or EBITDA) | Small/mid caps, acquisition targets | EV, operating earnings | Fixed multiple ignores growth and quality; sector differences |
| Magic Formula | Joel Greenblatt | Rank EBIT/EV and return on capital; buy top combined ranks | Broad market, one-year holding | EBIT, EV, capital | Crowded; one-year holding; ignores taxes and quality changes |
| Sum-of-the-parts multiple | Conglomerate analysts | Segment EBITDA x peer multiple, minus debt/tax | Conglomerates, holdcos | Segment EBITDA, peers | Segment disclosure; double counting; holdco discount |
| Relative value vs sector | Sell-side, quant | `(firm metric - peer median)/peer dispersion` | Cross-sectional ranking | Peer metrics | Sector regime; accounting comparability |

## D. Asset-class specialized methods

| Method | Origin / common users | Formula sketch | Best for | Data needed | Main failure modes |
|---|---|---|---|---|---|
| FFO | Nareit, REIT industry | `net income + real-estate D&A - gains on property sales` (Nareit FFO; no impairment add-back). This research uses a proxy that adds real-estate impairment. | Equity REITs | REIT income, D&A, gains/impairments | Company definitions differ; proxy differs from Nareit FFO; ignores recurring capex; not cash flow |
| AFFO | REIT analysts | FFO - recurring maintenance capex - other adjustments | Equity REITs | FFO, recurring capex, SBC | Definitions vary; data missing; still not true cash flow |
| REIT NAV at cap rate | Green Street, buy-side REIT analysts | `NOI / cap rate - net debt - preferred` | Equity REITs | NOI, cap rate, debt, preferred, JV | Cap-rate choice; EBITDA proxy vs NOI; development/JV values |
| Implied cap rate | REIT analysts | `NOI / EV` | Equity REITs | NOI, EV | Depends on EBITDA/NOI proxy; EV includes preferred and debt |
| Same-store NOI growth | REIT analysts | Year-over-year NOI on stable properties | Equity REITs | Property-level data | Occupancy/rent mix; development pipeline |
| P/B and P/TBV for mREITs | Mortgage REIT analysts | Price / book or tangible book | Mortgage REITs | Book, TBV, preferred | Book is not mark-to-market; prepayment/credit risk |
| Net interest spread | Mortgage REITs, banks | `(interest income - interest expense)/avg assets or equity` | Lenders | NII, average earnings assets/equity | Hedging and credit losses excluded |
| Dividend coverage (REIT/BDC) | REIT/BDC analysts | AFFO or NII / dividends paid | REITs, BDCs | AFFO, NII, dividends | Definitions; distributions can include return of capital |
| Bank residual income / ROTCE | Bank analysts, Penman | `V = BV + PV of (ROTCE - Ke) x BV`; fade to Ke | Banks | Common BV, ROTCE, payout, Ke | One-stage model too high; AOCI; credit cycle; cost of equity |
| Justified P/B | Bank analysts | `P/B = (ROE - g)/(Ke - g)` | Banks, insurers, financials | ROE, Ke, g | Permanent ROE assumption; book distort |
| Deposit franchise / excess capital | Bank analysts | Value deposits + fee businesses + excess capital - bad loans | Banks | Deposit base, loan marks, capital | Requires loan-level data; rate regime |
| Insurer P/B vs ROE | Insurance analysts | `P/B = (ROE - g)/(Ke - g)`; reserves and combined ratio | Insurers | BV, ROE, combined ratio, reserves | Reserve cycles; catastrophe risk; investment leverage |
| Embedded value / VNB | Life insurers | `EV = adjusted net worth + PV of future profit from in-force book` | Life insurers | Actuarial assumptions, in-force book | Actuarial assumptions; discount rate; opaque data |
| Combined ratio | P&C insurers | `losses + expenses / premiums` | P&C insurers | Underwriting results | One-year noise; reserve development; mix |
| Utility rate-base value | Utility analysts, regulators | `rate base x allowed ROE + PV of rate-base growth` | Regulated utilities | Rate base, allowed ROE, capex, regulatory lag | Regulatory risk; rate cases; capex overruns |
| Utility dividend DCF | Income investors | DDM with regulated growth | Utilities | DPS, allowed ROE, payout | Rate increases; interest rates |
| NAV per reserve (energy/mining) | E&P, mining analysts | `PV of reserve cash flows - net debt` | Oil/gas, mining | Reserves, prices, costs, declines | Commodity price; reserve estimates; depletion |
| NAV per BOE / per ounce | Resource analysts | Value per barrel or ounce vs peers | E&P, gold miners | Reserves, production, costs | Price deck; reserve quality; jurisdiction |
| rNPV (biotech) | Biotech analysts, VCs | `probability of success x PV of future cash flow - development cost`, summed by asset | Biotech, pharma pipelines | Trial phase, probability, patent life, market size, costs | Probability estimates; binary outcomes; financing risk |
| Cash runway | Biotech/tech analysts | `cash / monthly burn` | Pre-profit firms | Cash, burn rate | Financing terms; milestone payments |
| Holdco NAV and discount | Holdco analysts | Sum of listed stakes and private values - parent debt; apply discount | Holding companies | Stakes, debt, tax | Holdco discount changes; double leverage; tax |
| Look-through earnings | Buffett-style holdcos | Share of investee earnings and cash flow | Holdcos, conglomerates | Investee financials | Accounting vs cash; control premium |
| Fund NAV / discount to NAV | Closed-end funds, BDCs, REITs | `price / NAV - 1` | CEFs, BDCs, closed-end funds | NAV, leverage, fees | NAV stale; fee drag; leverage |
| BDC NII and NAV | BDC analysts | `NII / share`, NII / price, price / NAV | BDCs | Interest income, expenses, leverage, NAV | Credit losses; floating-rate risk; illiquid marks |
| Preferred stock yield / spread | Preferred investors | `dividend yield`, `spread to Treasury`, call-adjusted yield | Preferreds, hybrids | Dividend, call date, credit spread | Rate risk; call risk; deferral; bank regulatory treatment |
| Convertible bond valuation | Convertible analysts | Bond floor + call option value; parity and premium | Converts, hybrids | Coupon, conversion ratio, volatility, credit spread | Volatility; dilution; covenant complexity |
| Credit spread / yield-to-maturity | Credit investors | `YTM - risk-free`, default probability x loss given default | Bonds, loans, preferreds | Price, coupon, maturity, recovery | Liquidity; credit cycle; covenants |
| Distressed recovery waterfall | Distressed funds | Enterprise value distributed by claim priority | Distressed, bankruptcies | Debt claims, liens, cash, EV | Legal priority; restructuring; valuation uncertainty |
| Liquidation / breakup value | Klarman, asset investors | Recovery value by asset class - liabilities - costs | Distressed, conglomerates | Asset marks, claims, costs | Recovery assumptions; time and legal costs |
| Real estate direct cap | Real estate investors | `value = NOI / cap rate` | Direct property, REITs | NOI, cap rate | Cap rate; rent growth; capex |
| Real estate DCF / developer residual | Real estate funds | `PV of NOI - land - construction + residual` | Development, property | Rent roll, costs, lease-up | Development risk; exit cap rate |
| Farmland valuation | Farm investors | `cash rent / cap rate` or `price per acre` vs crop returns | Farmland | Rent, acreage, crop prices | Weather; commodity cycles; illiquidity |
| Commodity cost curve | Resource investors | Marginal cost of production anchors long-run price | Oil, gas, mining, chemicals | Cost curve, reserves | Cost inflation; substitution; demand shocks |
| Futures / forward curve | Commodity desks | Futures price reflects storage, convenience yield and expectations | Commodities | Futures curve, inventories | Contango/backwardation; roll cost |
| Gold / real asset store of value | Macro investors | Real rates, inflation expectations, reserve demand | Gold, silver, some real assets | Real yields, central-bank demand | No cash flow; narrative-driven |
| Crypto / on-chain valuation | Digital-asset analysts | Network value / fees, active addresses, stock-to-flow, reserves | Crypto protocols | On-chain data, fees, token supply | Speculation; reflexivity; regime changes; poor comparables |
| Art / collectibles | Auction houses, collectors | Recent comparables, provenance, condition, scarcity | Art, collectibles | Auction records, provenance | Illiquidity; subjectivity; forgery; no cash flow |
| Catastrophe bond valuation | ILS funds | Spread vs expected loss + risk load; scenario loss | Cat bonds, insurance-linked securities | Trigger, attachment, expected loss, spread | Model risk; correlation; trapped capital |

## E. Quality, forensic and expectation overlays

| Method | Origin / common users | Formula sketch | Best for | Data needed | Main failure modes |
|---|---|---|---|---|---|
| Piotroski F-score | Joseph Piotroski | 9 accounting checks: profitability, leverage/liquidity, operating efficiency | Cheap stocks, value-trap screen | Two years of statements | Backward-looking; small-cap value focus; accounting distortions |
| Altman Z-score | Edward Altman | Weighted profitability, leverage, liquidity, retention, turnover | Distress risk, industrials | Financial statements | Not for banks; uses market cap; older coefficients |
| Ohlson O-score | James Ohlson | Logit model of bankruptcy risk | Distress screen | Size, leverage, liquidity, profitability | Statistical model; not a fair value |
| Beneish M-score | Messod Beneish | 8-variable earnings-manipulation detector | Forensic screen | Detailed financials | Low power alone; triggers false positives |
| Accruals | Sloan; quality factor research | `(net income - operating cash flow)/assets`; lower is better | Quality screen | Net income, cash flow, assets | Accounting changes; timing |
| Gross profit / assets | Novy-Marx; quality investing | Gross profit / total assets | Quality cross-section | Revenue, COGS, assets | Asset-light firms; industry differences |
| ROIC / ROE / ROTCE | Quality and bank analysts | `NOPAT / invested capital`, net income / equity, net income / tangible equity | Quality, banks, insurers | Financial statements, adjustments | Cost of capital not subtracted; book and tangible book distort |
| Quality minus Junk (QMJ) | Asness, Frazzini, Pedersen / AQR | Long quality (profitability, growth, safety) vs short junk | Multi-factor portfolios | Profitability, leverage, volatility, growth | Crowding; overlaps with profitability; drawdowns |
| Shareholder yield | Dividends + buybacks research | `(dividends + buybacks)/market cap` | Mature cash generators | Dividends, buybacks | Buybacks can overpay; debt-funded |
| Earnings quality / cash conversion | Forensic analysts | `FCF / net income`, accrual ratio | All, especially value traps | Cash flow, net income | One-year noise; capex cycle |
| Analyst target / consensus | Sell-side | Mean or median target price | Sentiment/expectations only | Analyst targets | Optimism bias; high dispersion; not intrinsic value |
| Target dispersion | Behavioral finance | Standard deviation / mean of targets | Expectations check | Analyst targets | Sparse coverage; manipulation |
| Reverse DCF / implied expectations | Mauboussin, Rappaport | Solve for growth or margin at current price | All with positive FCF | Price, FCF, WACC | Not a verdict; WACC sensitivity |
| 52-week-high proximity | George and Hwang; momentum | `price / 52-week high` | Momentum/quality overlay | Price history | Momentum crashes; not value |
| Insider buying / Form 4 | Disclosure research | Net insider purchases, cluster buys | Small caps, event-driven | SEC Form 4 | Pre-planned sales; portfolio diversification |
| Short interest / borrow fee | Hedge funds, forensic | `short interest / float`, days to cover, borrow cost | Overvalued/high-risk names | Exchange/short data | Crowding; squeeze risk; data lag |
| Credit spreads / CDS | Credit and equity analysts | Bond spread or CDS vs risk-free | Levered firms, banks | Bond/CDS prices | Liquidity; basis; cycle |
| Option-implied volatility/skew | Derivatives analysts | Implied vol, put skew, risk-neutral distribution | Event risk, high uncertainty | Option prices | Model assumptions; illiquid options |

## F. Quantitative, math and decision methods

| Method | Origin / common users | Formula sketch | Best for | Data needed | Main failure modes |
|---|---|---|---|---|---|
| Cross-sectional factor ranking | Fama-French, AQR, Vanguard, BlackRock, quant funds | Rank value, quality, momentum, low vol; long top, short bottom or long-only top | Broad diversified stock lists | Clean factor panel | Crowding; decay after publication; sector/region biases |
| Fama-French 3/5-factor model | Fama and French | Market, size, value, profitability, investment | Explaining returns, risk | Factor returns | Not a fair-value model; omits intangibles |
| Multi-factor composite | AQR, MSCI, Research Affiliates | Weighted percentile ranks of value, quality, momentum, low vol | Diversified portfolios | Factor scores | Weight choice; overfitting; factor drawdowns |
| Regression / ridge / lasso | Quant funds, academics | Predict returns or fair value from signals with shrinkage | Large datasets, return forecasting | Many features, out-of-sample split | Overfitting; collinearity; look-ahead; non-stationarity |
| Machine learning (trees, boosting, neural nets) | Hedge funds, tech firms | Nonlinear mapping from features to returns | Large alternative data sets | Big clean data, compute | Black box; regime shifts; overfitting; hard to explain |
| Ensemble / model averaging | Forecasting, quant | Average ranks or values across methods | Where models are roughly independent | Multiple model outputs | Correlated models add little; equal weight often wins |
| Bayesian updating | Decision theory, superforecasters | Prior + likelihood -> posterior; update with evidence | Event-driven, uncertain outcomes | Base rates, evidence | Prior choice; overconfidence; correlated evidence |
| Superforecasting / base rates | Tetlock, intelligence analysis | Reference class, base rate, outside view, update | Macro, events, litigation, deal outcomes | Historical base rates | Not firm-level valuation; base-rate selection |
| Scenario / decision tree | Consulting, corporate finance | Probability-weighted values across discrete scenarios | Biotech, litigation, M&A, regulation | Scenario probabilities and values | Probability estimates; missing scenarios |
| Kelly / fractional Kelly sizing | Ed Thorp, quant funds, Buffett-Munger | `f* = edge / odds`; use fraction for uncertainty | Position sizing, not valuation | Edge and odds | Overbetting; estimation error; fat tails |
| Margin of safety | Graham, Buffett, Klarman | `Buy price <= conservative FV x (1 - MOS)` | All equity research | Conservative FV, uncertainty | False precision; MOS too small for risky firms |
| Expected value / probability-weighted | Decision theory | Sum probability x payoff | Distressed, biotech, litigation | Scenario probabilities | Rare events; dependence |
| Implied cost of capital | Penman, Easton | Solve for `r` that equates price to PV of expected earnings/cash flows | Cross-sectional expected returns | Forecasts, price | Forecast error; model choice |
| Value at risk / stress test | Risk management | Loss at a confidence level under stress | Banks, portfolios | Return distribution, correlations | Fat tails; correlations break; not a valuation |
| Monte Carlo DCF | Damodaran, quant analysts | Simulate value distribution from inputs | High-uncertainty assets | Distributions and correlations | False precision; model risk |
| Real options / decision analysis | Corporate finance | Option value of delay, expansion, abandonment | Resources, pharma, development | Volatility, cost, time | Hard to estimate; overvaluation |
| Graph / network analysis | Quant, supply-chain research | Customer-supplier links, ownership networks, contagion | Banks, supply chains, holding companies | Relationship data | Data gaps; spurious links |
| NLP on filings / calls | Quant funds, academics | Tone, risk-factor change, guidance, linguistic complexity | Event detection, forensics | Text corpus, labelled outcomes | Language models change; overfitting; media bias |
| Alternative data | Hedge funds, private equity | Card transactions, web traffic, job posts, satellite, app data | Consumer, retail, tech, industrials | Proprietary data, clean history | Short history; survivorship; privacy; cost |
| Prediction markets / polls | Superforecasters, event traders | Market-implied probability of event | Macro, elections, regulation | Contract prices | Thin markets; manipulation; not intrinsic value |

## G. What the tests showed

| Method group | Test result |
|---|---|
| Generic DCF, EPV, residual income, Graham, multiples on nonfinancial firms | Wide range; 11-method median 0.652x price; only 28.1% above price; no return edge proven |
| Greenwald EPV variations | Useful as conservative anchor; sensitive to WACC and maintenance capex; best PIT result +1.84 pts but not significant |
| REIT FFO/AFFO/NAV/DDM | Fit better than GAAP EPS; no reliable return signal; NAV sensitive to cap rate |
| Bank and insurer residual income | Right shape for financials; one-stage too high; faded model more sensible; corrected backtest shows no reliable edge (bank RI +2.60 pts, t 1.25) |
| Relative multiples | Useful as cross-checks; sector median by construction centers at 1.00; not independent |
| Machine learning / ridge | Did not beat equal-weight value+quality out of sample |
| Reverse DCF | Useful expectation check; not a return predictor |
| Method disagreement | Not reliably predictive of lower returns or higher volatility |
| Quality overlays | Supported by literature; positive in all size panels in tests but not statistically strong |

## H. Sources

See `sources.md` for URLs. Key origins: Graham and Dodd, *Security
Analysis*; Graham, *The Intelligent Investor*; Greenwald, *Value Investing*;
Buffett's letters; Damodaran's valuation materials; McKinsey *Valuation*;
Koller; Penman; Nareit FFO materials; Green Street valuation methodology;
Morningstar equity research methodology; Kroll cost of capital; NBER and
peer-reviewed studies listed in `academic_evidence.md`.
