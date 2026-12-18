# Big firms and successful investors: how they find fair value

Date: 2026-12-18. Research only.

This file summarizes public descriptions of valuation methods. It is not an
audit of private performance. Reported returns and methods can be selective,
and many firms do not publish full models.

## 1. Valuation and research firms

### Morningstar

Morningstar publishes an equity research methodology built around a
**discounted cash flow** fair value, an **economic moat** rating and a
**star rating**. Its DCF discount rate is a weighted average cost of capital
from the cost of equity and after-tax cost of debt. It uses a three-stage
model: explicit forecast, fade, and terminal. It separates "fair value
uncertainty" from the star rating and applies a margin of safety through the
star rating, not by changing the fair value.

- Useful idea: a fair value plus a separate uncertainty rating. The same fair
  value should not imply the same buy price for a stable staple and a risky
  small cap.
- Weak point: terminal value and moat assumptions drive most of the answer.
- Source: [Morningstar Equity Research Methodology](https://s25.q4cdn.com/634000362/files/doc_downloads/1/Morningstar-Equity-Research-Methodology-2023-06-14.pdf).

### Damodaran (NYU Stern)

Aswath Damodaran publishes detailed, free valuation tools and papers. His
standard approach is:

- value the operating assets from FCFF discounted at WACC;
- add cash and non-operating assets;
- subtract debt and other claims;
- divide by diluted shares;
- test the result with relative valuation and real options;
- use implied cost of capital or reverse DCF to check expectations.

He stresses that **the story and the numbers must match**, and that multiples
are a "sanity check", not a valuation by themselves.

- Useful idea: reverse DCF and implied growth; cost-of-capital transparency.
- Weak point: inputs are sensitive; his own estimates change with inputs.
- Source: [Damodaran Online](https://pages.stern.nyu.edu/~adamodar/).

### McKinsey / Koller

McKinsey's *Valuation* framework values the enterprise from **free cash flow**
and **return on invested capital (ROIC)** versus WACC. It separates value into
invested capital and the present value of economic profit. It gives strong
attention to **reinvestment**, **capital structure**, **non-operating assets**
and **real options**.

- Useful idea: value creation depends on ROIC above WACC, not growth alone.
- Weak point: same terminal-value and WACC sensitivity as any DCF.
- Source: McKinsey, *Valuation: Measuring and Managing the Value of Companies*.

### Kroll (cost of capital)

Kroll publishes recommended U.S. equity risk premium and cost-of-capital
inputs. Its materials are used by valuation professionals for cost of equity,
size premiums and country risk.

- Useful idea: cost of capital should be documented and updated, not hard-coded.
- Weak point: any single ERP is an estimate. The correct answer is a range.
- Source: [Kroll recommended U.S. equity risk premium and risk-free rates](https://www.kroll.com/en/reports/cost-of-capital/recommended-us-equity-risk-premium-and-corresponding-risk-free-rates).

### Green Street (REITs)

Green Street is a REIT research firm. Its public valuation methodology uses
**net asset value (NAV)** based on property cash flow and cap rates, adjusted
for leverage, development and other items. It also publishes implied cap rates
and P/FFO and P/AFFO comparisons.

- Useful idea: REITs are property portfolios first; NAV and cap rate are the
  primary anchors.
- Weak point: cap rates and private property values are estimates; NAV can be
  stale or smooth.
- Source: [Green Street valuation methodology](https://greenstreet.com/insights/valuation-methodology).

### Nareit (REIT accounting)

Nareit defines **Funds From Operations (FFO)** as net income plus depreciation
and amortization (mainly real estate) and losses on property sales, minus
gains on property sales. It also discusses **adjusted FFO (AFFO)** as a
company-specific cash-flow measure. FFO is not a substitute for GAAP net
income and not a cash-flow measure by itself.

- Useful idea: use FFO/AFFO, not GAAP EPS, for REITs.
- Weak point: companies define AFFO differently; recurring capex and SBC
  adjustments vary.
- Source: Nareit, "Funds From Operations" white paper.

### S&P Global and index providers

S&P Dow Jones Indices publishes research on REITs, dividends and factor
indices. Its REIT studies use FFO, dividend yield, leverage and property type.
Index providers (S&P, MSCI, FTSE Russell) define factor indices such as value,
quality, momentum and low volatility.

- Useful idea: transparent, rules-based definitions.
- Weak point: index inclusion and rebalancing can create flows; factor
  definitions differ by provider.
- Sources: S&P Dow Jones Indices research; MSCI factor index methodology.

### BlackRock (Aladdin) and Vanguard

BlackRock's Aladdin uses multi-factor risk models: value, quality, momentum,
low volatility, size and many risk factors, with covariance and stress tests.
Vanguard's factor funds use value, quality, momentum and low volatility, often
with size buckets and a multifactor blend.

- Useful idea: factor exposures and risk models are useful for portfolio
  construction and risk control.
- Weak point: factors are not intrinsic fair value. Crowding and drawdowns are
  real.
- Sources: BlackRock factor exposure materials; Vanguard factor fund
  fact sheets; FTSE Global Factor Index Ground Rules.

### AQR

AQR publishes research on value, momentum, quality, betting-against-beta and
crisis alpha. Its **Quality Minus Junk (QMJ)** work defines quality as
profitability, growth and safety. AQR also warned that value has had long
drawdowns and that published factors can weaken after publication.

- Useful idea: quality is multidimensional; factors should be tested out of
  sample and across countries.
- Weak point: crowding and factor timing.
- Sources: Asness, Frazzini and Pedersen, "Quality Minus Junk"; AQR research
  library.

### Blackstone and private markets

Blackstone's public materials describe private equity and real estate
valuation using **IRR on dated cash flows**, **multiple of invested capital
(MOIC)**, underwriting cash-flow yields, leverage and exit assumptions.
Private credit funds report **interest coverage** and loan-to-value at
underwriting.

- Useful idea: cash-flow yield, leverage and exit value matter more than
  quarterly mark-to-market.
- Weak point: private marks are stale; reported IRRs are gross or net depending
  on the vehicle; selection and survivorship bias.
- Sources: Blackstone 10-K; BREIT and BCRED reports.

### Quant funds (Renaissance, Two Sigma, Citadel, etc.)

Public information is limited. Common reported tools include:

- large-scale statistical arbitrage and factor models;
- alternative data and NLP;
- risk models and portfolio optimization;
- constant out-of-sample testing and strict risk limits.

- Useful idea: test many ideas, control costs and risk, and avoid overfitting.
- Weak point: public descriptions do not reveal live signals; their success
  does not mean a simple public factor works for retail investors.

## 2. Successful investors and their methods

### Benjamin Graham

Graham is the father of security analysis. His methods:

- **Graham Number:** `sqrt(22.5 x EPS x BVPS)`.
- **Defensive investor rules:** P/E <= 15, P/B <= 1.5, current ratio >= 2,
  10 years of earnings, 20 years of dividends.
- **Net-net / NCAV:** buy below two-thirds of net current asset value.
- **Margin of safety:** buy well below intrinsic value.

- Useful idea: downside protection and a margin of safety.
- Weak point: modern asset-light firms have low book value; his rules mostly
  miss them. Graham Number is not a bank or REIT model.
- Sources: Graham and Dodd, *Security Analysis*; Graham, *The Intelligent
  Investor*.

### Warren Buffett and Charlie Munger

Berkshire's public letters describe:

- **Owner earnings:** reported earnings + non-cash charges - maintenance capex.
- **Return on equity** and low debt.
- **Economic moat** and management quality.
- **Margin of safety**; "wonderful company at a fair price".
- **Acquisition-style** thinking: buy a business, not a ticker.

- Useful idea: owner earnings and business quality; focus on the few things
  that matter.
- Weak point: maintenance capex is not reported; Buffett's scale and access
  differ from a public screen. He does not publish a formula or discount rate.
- Sources: Berkshire Hathaway shareholder letters (1986, 1987, 1989, 1992,
  2014); Owner's Manual.

### Bruce Greenwald

Greenwald's *Value Investing: From Graham to Buffett and Beyond* gives the
**Earnings Power Value (EPV)** method:

- normalize EBIT using a 5-year average margin;
- subtract tax to get NOPAT;
- add back D&A and subtract maintenance capex;
- capitalize at a cost of capital;
- add cash and subtract debt;
- compare with price and with reproduction cost.

- Useful idea: a no-growth anchor that separates franchise value from growth
  expectations.
- Weak point: maintenance capex and WACC estimates; EPV is too low for genuine
  high-growth firms.
- Source: [Greenwald EPV lecture slides](https://csinvesting.net/wp-content/uploads/2013/06/Greenwald-Earnings-Power-Value-EPV-lecture-slides.pdf).

### Walter Schloss

Schloss was a deep-value investor who looked for cheap stocks on assets,
low P/E, low debt and often small, obscure companies. He kept a diversified
basket and avoided leverage.

- Useful idea: asset value and a basket approach.
- Weak point: requires many names and patience; not a single-name model.

### Seth Klarman

Klarman's *Margin of Safety* stresses absolute return, cash, special situations,
distressed debt, liquidations, spin-offs and risk aversion.

- Useful idea: value can come from corporate events, not just earnings.
- Weak point: private, judgment-heavy; hard to screen at scale.

### Howard Marks

Oaktree's Marks focuses on **second-level thinking**, market cycles, risk
control and expected value. He treats price versus value as the core question,
but warns that "cheap" can be cheap for a reason.

- Useful idea: cycle awareness and risk control.
- Weak point: qualitative; not a formula.

### Peter Lynch

Lynch's *One Up on Wall Street* popularized **PEG** (P/E vs growth), "invest in
what you know", and separating slow growers, stalwarts, fast growers, cyclicals,
turnarounds and asset plays.

- Useful idea: growth-adjusted multiples and categorizing the business.
- Weak point: growth estimates are noisy; PEG fails for cyclicals and low
  growth firms.

### Joel Greenblatt

Greenblatt's **Magic Formula** ranks firms by **EBIT/EV** (cheapness) and
**return on capital** (quality) and buys a diversified basket for one year.

- Useful idea: combine cheapness with capital efficiency.
- Weak point: one-year holding and ranking; results weaken after publication
  and in some size groups.

### Joseph Piotroski

Piotroski's **F-score** uses 9 accounting checks to separate improving from
deteriorating cheap stocks. The original paper found large improvements in
value-stock returns.

- Useful idea: cheap plus improving fundamentals.
- Weak point: backward-looking; effects are strongest in small, cheap stocks.

### Other well-known investors

- **John Neff:** low P/E, high dividend yield, earnings growth and low
  expectations.
- **David Dreman:** low P/E, low P/B, high yield, contrarian.
- **Mohnish Pabrai:** "heads I win, tails I don't lose much", low downside,
  clones, simple businesses.
- **Philip Fisher:** qualitative growth, management, R&D and "scuttlebutt".
- **Terry Smith / Fundsmith:** buy good companies, hold, do little; quality,
  high returns on capital, low leverage.
- **Tobias Carlisle:** Acquirer's Multiple (EV/EBIT or EV/EBITDA), deep value
  with diversification.
- **Michael Burry:** deep-value and special situations; forensic accounting.
- **Bill Ackman / Pershing Square:** concentrated quality/value with activism;
  sum-of-the-parts and free cash flow.
- **Li Lu / Himalaya:** quality value with a long horizon; owner earnings and
  moat.
- **Nick Sleep / Nomad:** long-horizon scale economies shared; low turnover.

- Useful idea: most successful value investors combine cheapness with quality,
  a margin of safety and a catalyst.
- Weak point: reported records are not audited and may reflect survivorship,
  leverage, small size or market regime.

## 3. What the big firms and investors agree on

1. **Cash flow and returns on capital matter.** A fair value must connect to
   the cash the business can produce.
2. **Cost of capital matters.** A low WACC can make almost anything look cheap.
3. **Quality and moat matter.** Cheap alone can be a value trap.
4. **Use a margin of safety.** Never pay the central estimate.
5. **Expectations matter.** What does the price already assume?
6. **Asset type matters.** Banks, REITs and biotech are not valued like
   industrial companies.
7. **Simple, transparent models beat complex black boxes** in most public
   disclosures.

## 4. Where they disagree

- **DCF vs multiples:** fundamental investors focus on intrinsic cash flow;
  relative-value desks focus on what peers pay.
- **Market efficiency:** indexers and many academics say prices are hard to
  beat; value investors say that is exactly why mispricing exists.
- **Diversification:** Graham/Schloss use baskets; Buffett/Munger and many
  modern quality investors concentrate.
- **Growth:** Graham avoided it; growth investors treat it as the main value
  driver.
- **Timing:** most value investors say "time in the market" and ignore macro;
  macro and quant funds use cycles and risk models.

## 5. How this maps to our tests

- **Owner earnings / EPV / DCF:** tested on 1,243 firms. Wide range; no
  proven return edge.
- **Bank residual income:** tested on 43 banks. Corrected spread +2.60 points
  (t 1.25); no reliable edge after multiple testing.
- **REIT FFO/AFFO/NAV:** tested on 56 equity REITs. Better fit than generic
  models; no reliable return edge.
- **Magic Formula / quality / value:** tested as panel factors. Known factors,
  but no new method cleared multiple testing.
- **Morningstar-style fair value + uncertainty:** not directly tested because
  the data lacks forward analyst estimates and moat scores. The idea of a
  separate uncertainty rating is adopted in our recommendation to use ranges.
- **Private market IRR / MOIC:** not tested; no cash-flow history for private
  funds in the saved data.

## 6. Caveats

- Public methodology documents describe the method, not the live assumptions.
- Investor letters are a selected sample of successes and failures.
- Reported records can include survivorship, leverage, fee differences and
  backfilled data.
- No firm's fair value is an oracle. They are estimates with errors and
  conflicts of interest.
