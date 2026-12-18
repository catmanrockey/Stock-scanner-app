# Unconventional, mathematical and forensic sources

Date: 2026-12-18. Research only.

This file covers methods and information sources that sit outside the standard
"read the 10-K and run a DCF" approach. Some are useful. Some are hype. The
test evidence is included where we ran it.

## 1. Unconventional information sources

| Source | What it can add | How to use it | Main risks |
|---|---|---|---|
| Base rates and reference classes | Outside view: how often do similar firms grow, fail, or re-rate? | Build a class of comparable firms and events; start with the base rate, then adjust | Wrong reference class; selection bias |
| Prediction markets | Market-implied probability of macro, regulatory or election outcomes | Treat as a probability input, not a fair value | Thin liquidity; manipulation; contract design |
| Credit spreads and CDS | Market view of default risk and leverage | Compare equity story with credit market; divergence is a warning | Liquidity; basis; cycle |
| Bond and loan prices | Recovery and refinancing risk | Check debt trading level, covenant headroom, maturity wall | Stale marks; illiquidity |
| Option prices | Implied volatility, skew, event risk | Use as uncertainty input; ask what move the market expects | Model assumptions; illiquid options |
| Short interest and borrow cost | Skepticism and crowded shorts | Use as a warning, not proof; high borrow cost can be a squeeze | Crowding; short data lag |
| Insider filings (Form 4) | Management and director buying/selling | Look for cluster buys, open-market purchases; distinguish option exercises | Diversification sales; pre-planned sales |
| 13F and ownership data | What large investors hold and change | Watch for concentrated conviction and turnover | 45-day lag; long-only and index holdings |
| Activist letters and proxy fights | Specific thesis and catalysts | Read the primary documents; check assumptions | Selective disclosure; self-interest |
| Customer reviews and complaints | Product quality and demand | Look for trends, not one review; compare with peers | Fake reviews; selection bias |
| Job postings | Expansion, segments, technology direction | Track hiring by role and location | Hiring can lag demand; automation |
| Web traffic and app downloads | Revenue proxy for digital firms | Use relative trend vs peers and seasonality | Bots; privacy changes; ad blockers |
| Credit/debit card data | Consumer spending trend | Compare with reported same-store sales | Sample bias; short history |
| Satellite and geospatial data | Parking lots, rooftops, construction, shipping | Use for capacity, occupancy and production nowcasts | Cost; cloud cover; short history |
| Shipping and port data | Trade and inventory | Cross-check revenue and management commentary | Timing; transshipment |
| Electricity and water use | Industrial production and data centers | Use for output and capacity utilization | Joint production; efficiency changes |
| Regulatory filings beyond 10-K | Rate cases, permits, environmental, court dockets | Event risk and capex needs | Volume; legal uncertainty |
| Litigation dockets | Contingent liabilities | Read complaints and rulings; estimate probability and damages | Legal complexity; settlement noise |
| Local news and trade press | Early signs of store closures, management, competition | Use as a prompt for primary research | Rumor; bias |
| Patent and clinical trial databases | Pipeline, competition, patent life | Count assets and read trial status; do not double count | Patent quality; trial phase |
| Industry conferences and channel checks | Supply-chain and demand conditions | Primary, low-cost, fast | Anecdotal; selective |
| Employee reviews | Culture and restructuring risk | Look for persistent negative trends, not individual anger | Grudges; fake reviews |
| Search trends | Demand, brand, distress | Compare relative trend and seasonality | Search interest is not sales |
| Social media and forums | Retail sentiment and early stories | Treat as noise or a prompt; never as proof | Manipulation; bots; herd behavior |
| Auctions and used-equipment prices | Residual and replacement value | Build an asset-price index | Thin markets; condition |
| Real estate comps and cap rates | Property NAV | Use local transaction comps and rent rolls | Illiquidity; stale comps |
| On-chain data | Crypto flows, supply, fees | Use fees and active users, not price-only narratives | Reflexivity; manipulation |
| Weather and commodity data | Crop, energy, utility demand | Scenario analysis and hedge exposure | Forecast error |
| Shipping manifest and customs data | Trade flows and supplier exposure | Cross-check revenue and inventory | Lag; partial coverage |
| National statistics | Macro and industry cycles | Use as a backdrop, not a stock model | Revisions; correlation |

### How to read these sources

1. **Ask what decision the data changes.** If it does not change a cash-flow
   assumption or a probability, it is entertainment.
2. **Check the base rate.** A rare event can matter, but the probability must be
   honest.
3. **Use at least two independent sources.** Satellite data and management
   commentary are not independent if management uses the same data.
4. **Beware short histories and backtest overfitting.** Alternative data often
   has 2-5 years of history and many false signals.
5. **Keep primary sources.** Read the filing, court docket, trial result or
   original dataset, not just a summary.

## 2. Math methods that actually help

### 2.1 Reverse DCF / expectations

Instead of asking "what is fair value?", ask "what growth or margin must be
true to justify today's price?". This is one of the most useful math tools
because it turns an argument into a falsifiable expectation.

Our test: 770 of 1,262 firms had solvable positive unlevered FCF. The median
implied 10-year fade growth was 5.2%; 34.7% required more than 15%; 28.3%
required more than 20%. Realized 5-year revenue growth had a median of 5.7%,
and correlation with implied growth was only 0.16. The method is a good
expectations check, not a return signal.

### 2.2 Monte Carlo and scenario analysis

Run DCF or EPV under many combinations of growth, margin, WACC and terminal
value. Report a distribution, not one number. This is valuable for high
uncertainty assets (biotech, litigation, cyclicals, commodity firms). The risk
is false precision: a simulation with bad distributions produces confident
garbage.

### 2.3 Bayesian updating

Start with a prior (base rate, peer valuation, historical multiple). Update
with new evidence (earnings, trial result, guidance, litigation). The value is
in forcing you to separate the prior from the evidence and to update in small
steps. It is not a formula for a stock price.

### 2.4 Expected value and Kelly sizing

For discrete outcomes:

`Expected value = sum(probability_i x value_i)`

For position sizing, the Kelly fraction is `f* = edge / odds`. Most
practitioners use a fraction (for example 1/4 Kelly) because estimates are
uncertain and losses can be large. Fair value tells you what an asset is worth;
position sizing tells you how much risk to take. They are different questions.

### 2.5 Probabilistic scenarios and decision trees

For biotech, litigation, M&A and regulation, build a tree of outcomes with
probabilities. The value is the probability-weighted value. The hard part is
the probabilities, not the math.

### 2.6 Regression and factor models

Cross-sectional regressions and factor models explain returns and risk. They
are useful for:

- checking whether a signal is just size, value, profitability or momentum;
- estimating expected returns and factor exposures;
- building diversified portfolios.

They are not intrinsic value. A regression can predict returns without any
economic model of fair value.

### 2.7 Machine learning and AI

We tested a 23-signal ridge regression on the large-cap panel, with a fixed
train/test split and a walk-forward retrain. Results:

- Fixed train (2010-2017 to 2018-2025): **+2.26 points** a year after costs
  (t 0.66), versus **+3.04 points** for an equal-weight value+quality rank.
- Walk-forward: **-1.68 points** (t -0.60).
- Turnover rose from 55% to 68-69%.

Simple equal weight beat the more complex models. The lesson is not "AI is
useless". It is that a small, noisy, non-stationary panel is easy to overfit.
Machine learning needs large clean datasets, careful validation and economic
sense.

### 2.8 Ensembles and model averaging

Averaging several methods reduces the error of any one model if the errors are
not perfectly correlated. In practice, value methods are highly correlated
(EPV, DCF, P/E), so the benefit is smaller than the count suggests.

Our tests: equal-weight rank of 8 value+quality signals earned +3.04 points,
versus +1.95 for precision weights and +1.57 for expanding precision weights.
Method disagreement did not reliably predict lower future returns or higher
volatility (dispersion rank IC +0.003 with next-year return).

### 2.9 Implied cost of capital

Solve for the discount rate that equates price to the present value of expected
cash flows or earnings. This gives an expected-return estimate and a check on
whether your assumed Ke is reasonable. It depends heavily on forecasts.

### 2.10 Network and graph analysis

Map supply chains, customer concentration, ownership links and bank exposures.
Contagion and related-party risk can be invisible in a single firm's DCF. Graph
methods can flag:

- a customer or supplier that is a large share of revenue;
- shared directors or cross-holdings;
- banks with common exposures;
- holding-company pyramids.

The risk is data gaps and spurious links.

### 2.11 Forensic accounting and fraud detection

- **Benford's law** tests the distribution of leading digits. It can flag
  anomalies, not prove fraud.
- **Beneish M-score** uses 8 financial variables to detect earnings
  manipulation.
- **Accrual and cash-conversion checks** compare reported earnings with cash.
- **Revenue quality checks:** receivables growth vs revenue growth, days sales
  outstanding, related-party transactions, channel stuffing.
- **Balance-sheet checks:** off-balance-sheet debt, leases, factoring,
  inventory build, capitalized costs.
- **Text checks:** risk-factor changes, auditor changes, late filings, legal
  reserves, management turnover.

These are essential for value traps. They do not give a fair value by
themselves; they tell you when to discount the inputs.

## 3. "Math genius" and quant approaches

| Approach | How it works | Best use | Limits |
|---|---|---|---|
| Statistical arbitrage | Short-horizon mean reversion and relative pricing | Liquid, high-turnover trading | Costs, crowding, speed |
| Factor investing | Long high-value/quality/momentum, short low | Diversified portfolios | Drawdowns, crowding, publication decay |
| Risk parity | Weight assets by risk contribution | Multi-asset allocation | Leverage, correlation shifts |
| Kelly / optimal growth | Maximize long-run log wealth | Position sizing | Estimation error; fat tails |
| Bayesian networks | Probabilistic relationships among variables | Event and scenario analysis | Structure and priors are subjective |
| Stochastic calculus / option pricing | Black-Scholes, jump models, local vol | Converts, options, real options | Assumptions; volatility smile |
| Time series / econometrics | Regressions, ARIMA, cointegration | Macro, pairs, risk | Non-stationarity; spurious correlation |
| Network science | Centrality, contagion, supply chains | Banks, holding companies, supply chains | Data; causality |
| Natural language processing | Sentiment, topic, textual risk | Filings, calls, news | Language drift; overfitting; bias |
| Topological data analysis | Shape of return/asset relationships | Exploratory regime detection | Hard to interpret; not proven |
| Genetic algorithms / AutoML | Search many models/formulas | Research generation | Severe overfitting risk |
| Quantum computing | Optimization and simulation | Future possibility | Not useful for everyday valuation today |

### What we tested and what we did not

- Tested: linear ridge ML, equal-weight vs precision-weighted ensembles,
  method-dispersion signals, reverse DCF, scenario/uncertainty statistics.
- Not tested: statistical arbitrage, risk parity, option pricing, network
  analysis, NLP on filings, genetic algorithms. These need different data
  (intraday prices, options, text, ownership networks).

## 4. Unconventional places to find value

- **Spin-offs and rights offerings:** forced selling and small size create
  mispricing. Value comes from the new entity's economics, not a screen.
- **Bankruptcies and post-reorg equities:** recovery waterfall and fresh start.
- **Rights, warrants and converts:** option-like claims with complexity.
- **Closed-end funds and holding companies:** discount to NAV, governance and
  fee drag.
- **Illiquid small caps and micro caps:** less coverage, higher costs.
- **Auction and collectible markets:** comparable sales, provenance, condition.
- **Real assets:** farmland, timber, water rights, infrastructure, royalties.
- **Insurance-linked securities:** cat bonds and reinsurance.
- **Private credit and BDCs:** floating spreads, covenants, credit selection.
- **Crypto:** on-chain fees and network effects, but highly speculative.
- **Distressed supply chains and litigation claims:** legal/event value.
- **Geographic and regulatory arbitrage:** country risk, tax, permits.

Most of these are hard to test with the saved data. They require specialized
data and legal/credit expertise. Do not mix them with a generic P/E screen.

## 5. What is genuinely useful from unconventional research

1. **Expectations over point estimates.** Reverse DCF and implied probabilities
   are more useful than one target price.
2. **Base rates and outside view.** Start with how similar situations resolved.
3. **Quality and forensics.** Accounting checks and cash conversion catch
   value traps.
4. **Alternative data as a prompt.** Use it to ask better questions and to
   cross-check management, not as a standalone signal.
5. **Portfolio and risk thinking.** Kelly, scenario analysis and stress tests
   are useful for sizing, not for proving a fair value.
6. **Humility.** The more complex the model, the more room for overfitting.

## 6. What is mostly hype or dangerous

- A single "magic" formula that claims to work for all assets.
- AI or machine learning that is never tested out of sample.
- Alternative data with a 2-year history and no economic rationale.
- Social media sentiment as a substitute for fundamentals.
- "Risk-free" high dividend yields or private marks.
- Value traps that are cheap for a reason (falling margins, leverage,
  governance, dilution).
- Any backtest with survivorship bias, look-ahead or no costs.

## 7. Sources

See `sources.md`. Key references: Graham; Buffett letters; Greenwald;
Damodaran; McKinsey; Penman; Nareit; Green Street; Morningstar; Kroll;
Harvey, Liu and Zhu; McLean and Pontiff; Tetlock; George and Hwang; and the
2026 falling-knives and drawdown studies cited in `academic_evidence.md`.
