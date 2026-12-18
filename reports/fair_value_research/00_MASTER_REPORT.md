# Fair-value research: master report

Date: 2026-12-18. Research only. No change to the frozen score, weights, ranks,
buy-zone tests, frozen reports or 2010-2025 panels.

## 1. What was asked and what was done

The request was to research the best ways to find fair value for each type of
investment, look at big firms, successful investors, academic studies and
unusual or mathematical sources, then test every method that could be tested
with saved data.

The work had four parts:

1. **Method discovery** by asset class: common stocks, REITs, banks, insurers,
   utilities, energy and mining, cyclicals, technology and intangibles, holding
   companies, funds, distressed firms, biotech, preferred stock, credit,
   commodities, real estate, private markets and others.
2. **Source review**: investor letters and books, asset-manager and index
   methodologies, valuation consultancies, accounting and finance research,
   and unconventional or quantitative methods.
3. **Empirical tests** on saved data: the current scan, SEC XBRL facts,
   2010-2025 panels, and an asset-class return test.
4. **Audit and correction** of the test scripts and reports before synthesis.

The detailed work is in the sibling files. This report ties it together.

## 2. The main answer

**There is no universal fair-value formula.** The right method depends on what
generates the cash flow, what assets back the claim, and how uncertain the
future is.

A second answer is just as important: **a fair value is a range, not a point.**
Across 1,262 nonfinancial companies with usable SEC facts, the median of 11
methods was **0.657x price**, and only **28.6%** of firms looked cheap by that
median. The median method range was **1.80x** the central estimate. In the
scan-wide test, the core median fair value was **0.845x price**, while the
scan's own `Fair Value` was **1.177x price**. The models do not agree on the
level, even when they rank names in a similar order.

A third answer is about evidence: **none of the tested methods beat the
multiple-testing bar as a return signal.** The one strong exploratory result is
**bank residual income**, which earned **+5.80 points a year after costs**
(t 3.66, 13 of 16 years) in a survivorship-biased test of 34 banks. That is a
candidate for forward testing, not a new rule.

## 3. Eight findings that matter

### 3.1 Asset type changes the method, not just the inputs

The same formula gives very different answers by asset class.

- **Equity REITs:** generic EPV, Graham and DDM models read low because they
  use GAAP EPS. FFO, AFFO, dividend coverage and cap-rate NAV are the right
  tools. In the facts test, the median five-method REIT value was **0.827x
  price**; the scan value was **0.809x price**. Raw book value was only
  **0.504x price**, so accounting book is a poor NAV proxy.
- **Mortgage REITs:** they are lenders. Use tangible book value, P/B, dividend
  coverage and net interest spread. Book value was the anchor; DDM was
  misleading. The median P/B was **0.46x**, so the book value was more than 2x
  the market price for many names. That may reflect credit or prepayment risk,
  not free money.
- **Banks:** use P/TBV, ROTCE and a fading residual-income model. A one-stage
  permanent-ROE model reads too high (**1.076x price**); a ten-year fade reads
  **0.943x price**. The scan's Fair Value read **1.329x price**.
- **Insurers:** P/B against normalized ROE, plus a faded residual-income model.
  Simple residual income was much too high (**1.575x price**); the faded model
  read **0.978x price**.
- **Cyclicals:** normalize the cycle. EPV on average margins and EPV on trough
  margins can differ by more than 2x. Multiples on peak earnings are dangerous.
- **Technology and intangibles:** R&D capitalisation, unit economics and
  scenario DCF fit better than book value or dividends. Apple is the example:
  EPV $89, DCF with R&D capitalised $149, scan Fair Value $225.
- **Utilities:** rate base, allowed ROE and regulated capex matter. Standard
  FCF DCF often fails because utilities invest heavily and have negative or
  low free cash flow. Only 14 of 44 utilities in the facts sample had a solvable
  reverse DCF (29 had non-positive FCFF and one had invalid enterprise value).
- **Biotech:** probability-weighted pipeline value (rNPV) and cash runway.
  Standard DCF on current earnings is close to useless.

### 3.2 Price is not truth, and agreement is not accuracy

The tests measure whether methods agree with each other and with price. They
do not prove that price is right. In the scan test:

- Core median fair value vs scan Fair Value had a rank correlation of **0.763**,
  agreed on which side of price **70.1%** of names were on, and was within
  ±25% for **39.5%** of names.
- Core median vs analyst target had a rank correlation of **0.252** and agreed
  on direction only **36.4%** of the time.
- Analyst targets were above price for **96.2%** of covered names. That is an
  optimism gap, not proof that the market is wrong.

### 3.3 No method cleared the multiple-testing bar

On the saved 2010-2025 panels, 43 variants were tested on each of three
panels (129 tests). The smallest uncorrected p value was **0.0356** for the 5y
EPV proxy on large caps (t 1.80). After the 43-test correction it is **1.000**.
No other method had t above 1.80.

The point-in-time pilot on 148 tickers, 1,532 company-years (2014-2025), also
found no reliable edge. The best method was Greenwald EPV with the 5-year
average EBIT margin: **+1.84 points** a year (t 0.82, 9 of 12 years; 90%
bootstrap interval **-1.69 to +5.40**). The trough-margin version earned
+1.08. The median of five fair-value ratios lost **-1.91 points** (t -0.71).

### 3.4 Bank residual income is the only strong exploratory result

In the asset-class backtest (129 tickers, 1,773 company-year rows, 2010-2025):

- Bank residual-income value/price: **+5.80 points a year after costs**
  (t 3.66, 13 of 16 years, 90% bootstrap interval **+3.41 to +8.40**).
- Bank four-method composite: **+4.85 points** (t 2.83, 12 of 16 years).
- Insurer composite: +3.56 points (t 1.07), not reliable.
- REIT signals: none reliable. The best was book/market at +0.70 points
  (t 0.35), and FFO yield was +0.39 (t 0.20).

The bank result is weaker in large banks (market cap >= $1b: +4.03, t 1.28),
weak in cap-weighted baskets (+3.18, t 0.68), and still positive after
excluding 2020 (+5.04, t 3.38) or winsorizing at ±50% (+3.00, t 3.17). The
sample has only 34 banks and uses today's tickers only. Treat it as a
forward-test candidate.

### 3.5 Input quality beats model complexity

Several audit fixes changed the answers:

- Leaving out preferred stock overstated JPM's common book value as $136.48
  instead of **$128.93**. It also changed bank and insurer medians.
- A payout-units bug ignored the scan payout for most banks. JPM's faded
  residual income was $171.17 before preferred and payout fixes; it is
  **$169.60** after both.
- A pooled rank across all years let future years affect current scores.
  Within-year ranks reduced the bank composite from +5.35 to **+4.85** and the
  broad 8-method large-cap median from +1.04 to **+0.75**.
- A point-in-time benchmark used only method-eligible rows. Using the full
  pilot average changed EPV results by about 0.7-0.8 points.
- Owner earnings were discounted at WACC and had net debt subtracted, even
  though they are an equity cash flow. Correcting this changed some hand
  values, such as Caterpillar from $151.80 to **$175.17**.

### 3.6 Simple often beats complex

- A 23-signal ridge machine-learning model earned **+2.26 points** in the
  fixed 2018-2025 test, versus **+3.04** for an equal-weight value+quality
  rank. Year-by-year retraining turned it negative (**-1.68**).
- Precision-weighted ensembles earned +1.95 or +1.57, versus +3.04 for equal
  weight.
- Method disagreement did not reliably predict lower returns or higher
  volatility. The dispersion rank IC was +0.003 with next-year return.
- Reverse DCF worked as an expectations check, not a return signal. Of 1,262
  firms, 770 had solvable positive unlevered free cash flow (FCFF). The median
  implied 10-year fade growth was **5.2%**; **34.7%** required more than 15%
  growth. Realized 5-year revenue growth had a median of 5.7%, and the
  correlation with implied growth was only **0.16**.

### 3.7 Quality and expectation checks improve a cheap screen

Cheapness alone is weak and can be a value trap. The literature and the tests
support adding:

- quality: positive and stable ROE, ROIC, gross profit/assets, low accruals,
  low leverage, no serial share issuance;
- improvement: rising margins, cash flow and F-score;
- expectations: what growth the price already requires (reverse DCF), analyst
  dispersion, and whether the story is deteriorating;
- price behavior: avoid catching a falling knife without stabilization.

In the panel tests, low accruals, book/market and value + safety were positive
in all three size panels, but none was statistically strong. The market-wide
"broad median of 8" method was positive in all three panels (+0.75, +1.09,
+2.19), with t values of 0.56, 0.41 and 1.26. That is a research input, not a
proven rule.

### 3.8 The honest answer is a disciplined process

A sound fair-value process is:

1. Classify the asset type first.
2. Pick two or three methods that fit that asset type.
3. Use conservative and base assumptions, and show a range.
4. Check the inputs: common equity, preferred stock, dilution, leases,
   one-offs, maintenance capex, payout, tax and cost of capital.
5. Compare the result with what the price assumes (reverse DCF or implied
   multiple).
6. Add a margin of safety that grows with uncertainty.
7. Require quality, improving fundamentals and no obvious value-trap signal.
8. Forward-test any rule before changing live scoring.

## 4. Playbook by asset class (short form)

| Asset type | Primary methods | Cross-checks | Do not rely on |
|---|---|---|---|
| Mature nonfinancial stock | Owners earnings or FCFF DCF; EPV; normalized P/E | Reverse DCF; EV/EBIT; sector multiples | One-stage RI on tiny book; DDM for low payers |
| High-growth / tech | Scenario DCF; R&D-capitalized DCF; unit economics | EV/Sales, EV/EBITDA, PEG, reverse DCF | Book value; dividend models; fixed 5-year growth |
| Cyclical | Normalized EPV; trough-margin EPV; mid-cycle multiples | FCF yield through cycle; replacement cost | Peak EPS x peak multiple; single-year P/E |
| Bank | P/TBV vs ROTCE; faded residual income | Earnings yield; peer P/TBV; stress capital | One-stage perpetual ROE; DDM; Graham Number |
| Insurer | P/B vs ROE; faded residual income; embedded value | Combined ratio; reserve development; peer P/B | One-stage RI; Graham Number; low-payout DDM |
| Equity REIT | FFO/AFFO multiple; NAV at cap rate; implied cap rate | Dividend coverage; same-store NOI; P/FFO | GAAP EPS; raw book value; generic EPV |
| Mortgage REIT | Tangible book; P/B; net interest spread; dividend coverage | Prepayment/credit marks; leverage | Constant-growth DDM; FFO |
| Utility | Rate-base DCF; regulated allowed ROE; dividend DCF | Capex plan; rate cases; peer P/E | Unadjusted FCF DCF; book value |
| Energy / mining | NAV per reserve; cycle-normalized EPV; EV/EBITDAX | Reserve life; finding cost; debt maturity | Single-year earnings; DDM |
| Holding company | Sum-of-the-parts NAV; look-through earnings | Holdco discount history; debt at parent | Consolidated P/E; consolidated DCF |
| Fund / BDC / CEF | NAV and discount/premium; NII and coverage | Fee drag; leverage; distribution quality | DDM on unstable distributions |
| Distressed | Liquidation/recovery waterfall; going-concern DCF | Secured claims; cash runway; covenants | Equity DCF when debt is impaired |
| Biotech | rNPV by pipeline asset; cash runway | Trial phases; patent life; partner terms | Current EPS; book value; Graham Number |
| Preferred / credit | Spread vs yield; call/protection; coverage | Credit metrics; duration | Equity P/E; DDM |
| Commodities / real assets | Cost curve; replacement cost; cap rate; scarcity | Inventory; futures curve; comps | Earnings multiples for the asset itself |

The full detail is in `asset_class_playbook.md`.

## 5. Test scorecard

| Test | Sample | Best / headline result | Verdict |
|---|---|---|---|
| Scan-wide methods | 5,439 common corporations | Core median 0.845x price; scan FV 1.177x price | Methods disagree on level; coverage is low for many |
| Facts-matched nonfinancials | 1,262 firms | Median 11-method value 0.657x price; 28.6% above price | Generic models are conservative; range is wide |
| REITs and financials | 57 equity REITs, 7 mortgage REITs, 45 banks, 41 insurers | Equity REIT median 0.827x; bank faded RI 0.943x; insurer faded RI 0.978x | Asset-specific methods fit better |
| Panel backtest | 43 variants x 3 panels, 129 tests | 5y EPV proxy large +2.47 pts, t 1.80, p 0.036 | No method survives correction |
| PIT pilot | 148 tickers, 1,532 rows, 2014-2025 | 5y EPV +1.84 pts, t 0.82, CI -1.69 to +5.40 | No reliable edge |
| Asset-class backtest | 129 tickers, 1,773 rows, 2010-2025 | Bank RI +5.80 pts, t 3.66, 13/16 years | Exploratory candidate only |
| Advanced / ML | Panels and PIT pilot | Ridge +2.26 vs EW +3.04; walk-forward -1.68 | No gain from complexity |
| Reverse DCF | 1,262 firms | 770 solved; median implied growth 5.2%; 34.7% >15% | Useful expectations check |

## 6. Recommendations for this app (research only)

The freeze in `reports/decisions.md` is still in force. These are
recommendations for later, not changes made now.

1. **Do not replace the frozen score** with any method tested here. None
   clears the statistical bar.
2. **Show a fair-value range, not one number.** Use at least two independent
   methods and a conservative lower bound. Label it as an estimate.
3. **Use asset-class models.** Add REIT FFO/AFFO/NAV and bank residual-income
   views as context when the freeze lifts. Do not apply industrial EPV or
   Graham to banks and REITs.
4. **Add an expectations check.** Reverse DCF or implied growth is more useful
   than another point fair value. It shows what the price already assumes.
5. **Keep a margin of safety that scales with uncertainty.** A stable consumer
   staple and a levered cyclical should not use the same discount.
6. **Track the bank residual-income result forward.** Record it beside the
   frozen mix on the same dates for at least two years. Do not promote it from
   a backtest.
7. **Fix data gaps first:** preferred stock tags, payout units, diluted share
   count, debt/leases, D&A, maintenance capex, segment data and point-in-time
   fundamentals.

## 7. What could not be verified or tested

- **No live trading record.** All return tests are historical and use saved
  data.
- **No full point-in-time fundamental history.** Restatements can leak into
  prior years. A true as-first-reported test remains the main gap.
- **Not all asset types were tested with real data.** Utilities, biotech,
  distressed, holding companies, preferred stock, credit, commodities and
  private markets were reviewed from literature and examples, not tested on
  the saved panels.
- **Survivorship bias** in the asset-class test. Today's tickers exclude failed
  banks and REITs.
- **Small samples.** 34 banks, 36 insurers and 59 REITs, with 8-10 names in
  2010. Top-fifth baskets hold 2-7 names a year.
- **Fixed assumptions.** The bank/insurer residual-income tests use a 9.5% cost
  of equity and a 2.5% growth/fade. The panel tests use fixed 9.5% DCF.
- **Web claims are reported methods, not audits.** Firm methodologies and
  investor records are taken from public documents and research. We did not
  verify private performance.
- **Some 2026 working papers are not peer-reviewed.** They are marked as recent
  work in `academic_evidence.md`.

## 8. Files and checks

The test details and exact numbers are in the `tests_*.md` files and their CSV
outputs. `audit.md` lists the independent review findings and the fixes. All
six `--check` commands exit 0.

```bash
.venv/bin/python scratch/fv_scan_methods.py --check
.venv/bin/python scratch/fv_stock_methods.py --check
.venv/bin/python scratch/fv_reits_financials.py --check
.venv/bin/python scratch/fv_backtest.py --check
.venv/bin/python scratch/fv_assetclass_backtest.py --check
.venv/bin/python scratch/fv_advanced.py --check
```
