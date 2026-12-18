# Fair-value methods for nonfinancial, non-REIT stocks

Date: 2026-12-18. Research only. No app, score, weight, rank, buy-zone rule,
frozen report or 2010-2025 panel was changed.

## Bottom line

- **No single fair-value method covers the market.** In this cross-section the
  best coverage is sector EV/EBITDA (63.6%), then residual income (10y fade,
  62.1%), sector P/E on current EPS (59.2%), DCF (59.0%) and Greenwald EPV
  (58.6%). Graham Number covers 51.4%; DDM 41.6%; R&D-adjusted DCF 31.7%;
  net-net/NCAV 16.6%.
- **The methods disagree widely.** For the 769 companies with at least five
  usable methods, the median value / price ratio is **0.657**, only **28.6%**
  of companies have a median value above price, and the median range width
  between the highest and lowest method is **1.80 times the median value**.
  The spread is the message: a single point “fair value” hides large model
  risk.
- **Conservative no-growth models sit far below market prices.** Median
  value / price is 0.28 for DDM, 0.37 for faded residual income, 0.43 for
  EPV with D&A as maintenance capex, 0.51 for Graham Number and 0.57 for
  Greenwald EPV (growth-capex method). DCF (0.95–1.05) and sector EV/EBITDA
  (1.03) are closer to price. This is not proof the market is wrong; it shows
  how much of today’s price depends on growth, multiple, or discount-rate
  assumptions.
- **The app’s Fair Value is more generous than this facts-based ensemble.**
  On 732 common rows, the median ratio of the facts ensemble to the scan Fair
  Value is **0.634**; only **25.3%** agree within ±25%, though the rank
  correlation is **0.848**. The scan says Fair Value is above price for 57.0%
  of those rows; the facts ensemble says 27.3%. The main reasons are the app’s
  forward-looking DCF growth inputs and its inclusion of the analyst target;
  this test uses realised revenue growth, no analyst target, and CAPM WACC.
- **Do not treat “close to price” as accuracy.** Price is not truth. This is a
  coverage, agreement and sanity-check test on one cross-section, not a
  forward-return test. The historical return tests are in
  `tests_backtest.md`; REIT and bank tests are in `tests_reits_financials.md`.

## Sample and data

| Item | Value |
|---|---:|
| Common nonfinancial, non-REIT rows in scan | 4,359 |
| After one row per CIK (largest market cap kept) | 4,200 |
| Companies with usable facts history | **1,262** |
| Share of common nonfinancial rows | 29.0% |

Sector mix of the 1,262: Technology 235, Healthcare 233, Industrials 200,
Consumer Cyclical 177, Consumer Defensive 94, Other 80, Communication Services
79, Basic Materials 66, Energy 54, Utilities 44.

Inputs:

- Current price, shares, beta, risk-free rate, sector, scan Fair Value and
  scan multiples from `data/whole_market_scan.csv.gz`.
- Annual facts from `cache/facts_<CIK>.json` (SEC company facts). Latest
  fiscal year is used (mostly FY2025 or FY2026; the date range is in
  `stock_methods.csv` column `latest_end`). Five annual periods are used for
  averages where available.
- No preferred/secondary tickers, funds or partnerships. REITs and financial
  companies are excluded because the sibling report covers them.
- Values are computed from the latest annual report, **not** trailing twelve
  months. That can be up to a year stale and is a real limit for fast-changing
  companies.

## Formulas tested

Let `S` = current shares, `P` = current price, `RF` = scan risk-free rate,
`ERP` = 5.0%, `Ke = RF + beta x ERP`, `g_terminal = 2.5%`.

### Discount rate and balance sheet

- **WACC:** `E/V x Ke + D/V x Kd x (1 - tax)`, with `D` = total debt, `E` =
  price x shares, `Kd = interest expense / total debt` (0–25% clip; 5% fallback),
  WACC clipped to 5.5–18%. Debt prefers a total-debt XBRL tag, else noncurrent
  + current maturities + short-term borrowings/commercial paper. Cash uses
  cash and short-term investments. Operating leases are not added to debt.
  If no debt tags exist, scan net cash per share is the fallback.
- **Tax rate:** 5-year average `income tax / pre-tax income`, clipped 0–50%;
  21% fallback.
- **Growth:** 5-year revenue CAGR from facts, clipped −5% to +15%, with scan
  3-year revenue growth as fallback. The scan field `5Y EPS Growth Est %` is
  **12.2% for all 6,065 rows**, so it is a broken/default field and was not used.

### Earnings power and cash-flow methods

1. **Greenwald EPV (growth-capex maintenance, primary):**
   - Normalised EBIT = 5-year average EBIT margin x latest revenue.
   - `NOPAT = normalised EBIT x (1 - tax)`.
   - `Adjusted earnings = NOPAT + 5y average D&A - maintenance capex`.
   - `Maintenance capex = 5y average capex x (1 - clip(revenue growth / asset growth, 0, 0.8))`.
   - `Equity value = adjusted earnings / WACC - net debt / shares`. Net debt
     includes preferred stock (carrying value, else liquidation preference).
   - **EPV variants:** all capex treated as maintenance; D&A treated as
     maintenance capex; fixed 9.5% discount rate; 5-year **trough** EBIT margin.
2. **DCF:** operating cash flow − capex is an equity cash flow (after
   interest). Add back after-tax interest to approximate free cash flow to the
   firm (FCFF). Five-year explicit forecast, then growing perpetuity at 2.5%,
   discounted at WACC; variants use current FCFF, 5-year average FCFF, and a
   10-year growth fade from `g` to 2.5%. Equity value = enterprise PV − net
   debt, divided by shares. The sector FCF yield check still uses raw
   operating cash flow − capex to match the scan's after-interest FCF/EV field.
   If the XBRL interest tag is missing, the add-back is zero, so the DCF is
   still understated for that levered firm.
3. **Owner-earnings DCF:** `OE = net income + D&A - maintenance capex - change
   in working capital` (working capital = current assets − current liabilities,
   change clipped by available data). This is an equity cash flow, so it is
   discounted at cost of equity for five years and net debt is not subtracted
   again. This is Buffett’s idea, but maintenance capex and working capital are
   estimates.
4. **Reverse DCF:** solve for the 10-year fade growth rate that makes the
   DCF value equal to today’s enterprise value at the WACC.
5. **Residual income:** `BVPS + (ROE - Ke) x BVPS / (Ke - g_terminal)` using
   5-year average ROE, clipped at −50% to +50%; and a 10-year faded model
   where ROE fades linearly to Ke, payout = scan payout (40% fallback), and
   book value grows with retained earnings. No terminal excess return.
6. **R&D capitalisation (proxy):** amortisation is proxied by average R&D
   over up to 5 years, not a vintage-by-vintage straight-line schedule.
   Adjusted FCFF = FCFF + (current R&D − R&D amortisation) x (1 - tax);
   re-run the 5-year FCFF DCF. Only for companies with positive R&D.

### Asset, earnings and multiple methods

7. **Graham Number:** `sqrt(22.5 x EPS x BVPS)`, EPS = latest net income /
   shares, BVPS = latest common equity / shares.
8. **Graham formula:** `EPS x (8.5 + 2g) x 4.4 / Y`, where `Y` = RF + 1.0%
   (AAA yield proxy, in percent) and `g` = 5-year historical EPS CAGR clipped
   0–15% (revenue growth fallback).
9. **Net-net / NCAV per share:** `current assets - total liabilities -
   preferred`, divided by shares. Positive values only.
10. **Sector P/E:** sector median trailing P/E from the scan (clipped 5–50x)
    x latest EPS; variant x 5-year average EPS.
11. **Sector EV/EBIT:** sector median EV/EBIT from the scan (clipped 5–40x)
    x latest EBIT, minus net debt, / shares.
12. **Sector EV/EBITDA:** sector median EV/EBITDA computed from this sample
    (clipped 4–35x) x EBITDA, minus net debt, / shares. Because the median is
    built from the same sample, its median value/price is 1.00 by construction.
13. **Sector FCF yield:** sector median `FCF/EV` from the scan (clipped 1.5–15%)
    capitalises 5-year average FCF, minus net debt, / shares.
14. **PEG = 1:** `5-year average EPS x (growth x 100)` when growth > 2%.
15. **Acquirer proxy:** `(12 x EBIT - net debt) / shares`.
16. **DDM:** Gordon `DPS x (1 + 2.5%) / (Ke - 2.5%)`; H-model with five-year
    growth (clipped 0–8%) fading to 2.5%. DPS from XBRL, fallback scan yield x price.
17. **Ensemble:** median, mean, 25th percentile, min and max of 11 usable
    methods (EPV growth-capex, EPV all-capex, DCF 5y avg FCF, faded residual
    income, Graham Number, sector P/E on average EPS, sector EV/EBIT, sector
    EV/EBITDA, sector FCF yield, H-model DDM, R&D-adjusted DCF). Needs at
    least 3 methods for a per-stock median; the “at least 5” subset has 762
    companies.

Not tested here because the inputs are not in the saved facts: sum-of-parts /
holding-company NAV, utility rate base and allowed ROE, insurer embedded
value, biotech pipeline rNPV, replacement cost/Tobin’s q, and Monte Carlo
distribution (sensitivity is shown by the method variants instead).

## Coverage and value / price results

`n` is companies with a positive fair value and positive price. “Above price”
means fair value > price. Full statistics are in `stock_summary.csv`.

| Method | n | Coverage | Median FV/price | 25th | 75th | % above price | % below half price | % ratio > 5x |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Sector EV/EBITDA | 803 | 63.6% | 1.032 | 0.641 | 1.696 | 52.1 | 16.4 | 6.1 |
| Residual income, 10y fade | 784 | 62.1% | 0.370 | 0.195 | 0.682 | 13.0 | 64.9 | 1.5 |
| Residual income, single stage | 776 | 61.5% | 0.656 | 0.310 | 1.429 | 33.8 | 40.5 | 11.1 |
| Graham formula | 747 | 59.2% | 0.660 | 0.288 | 1.222 | 31.5 | 39.8 | 4.6 |
| Sector P/E x current EPS | 747 | 59.2% | 0.756 | 0.487 | 1.164 | 32.4 | 27.0 | 4.4 |
| DCF 5y, current FCF | 745 | 59.0% | 1.052 | 0.522 | 2.392 | 52.5 | 23.9 | 9.7 |
| DCF 10y fade | 745 | 59.0% | 1.045 | 0.521 | 2.376 | 52.6 | 24.0 | 9.5 |
| Greenwald EPV, growth-capex | 739 | 58.6% | 0.570 | 0.318 | 1.113 | 28.1 | 44.9 | 3.7 |
| DCF 5y, 5y avg FCF | 738 | 58.5% | 0.951 | 0.448 | 1.984 | 47.8 | 29.3 | 8.7 |
| Sector EV/EBIT | 737 | 58.4% | 0.915 | 0.555 | 1.411 | 43.1 | 22.4 | 4.2 |
| Sector P/E x 5y avg EPS | 736 | 58.3% | 0.708 | 0.402 | 1.168 | 31.8 | 32.9 | 3.0 |
| 12x EBIT (Acquirer proxy) | 717 | 56.8% | 0.556 | 0.340 | 0.939 | 22.3 | 44.1 | 2.6 |
| EPV, D&A as maintenance capex | 707 | 56.0% | 0.426 | 0.241 | 0.842 | 19.8 | 57.3 | 2.0 |
| EPV, all capex maintenance | 697 | 55.2% | 0.459 | 0.262 | 0.958 | 23.8 | 52.9 | 3.2 |
| Owner-earnings DCF | 684 | 54.2% | 0.871 | 0.406 | 1.758 | 45.8 | 30.0 | 10.2 |
| Sector FCF yield | 684 | 54.2% | 0.840 | 0.485 | 1.392 | 41.4 | 26.0 | 4.2 |
| EPV, fixed 9.5% | 672 | 53.2% | 0.394 | 0.235 | 0.710 | 16.2 | 63.8 | 2.7 |
| Graham Number | 649 | 51.4% | 0.508 | 0.317 | 0.813 | 17.3 | 49.6 | 1.5 |
| EPV, trough margin | 528 | 41.8% | 0.346 | 0.186 | 0.628 | 14.4 | 66.3 | 1.3 |
| PEG = 1 | 527 | 41.8% | 0.243 | 0.142 | 0.439 | 6.8 | 79.7 | 1.3 |
| Gordon DDM | 525 | 41.6% | 0.275 | 0.126 | 0.627 | 11.0 | 66.5 | 1.9 |
| H-model DDM | 525 | 41.6% | 0.277 | 0.134 | 0.644 | 12.0 | 66.7 | 1.9 |
| DCF with R&D capitalised | 400 | 31.7% | 0.972 | 0.475 | 1.882 | 49.0 | 27.0 | 6.8 |
| Net-net / NCAV | 209 | 16.6% | 0.098 | 0.034 | 0.249 | 7.2 | 86.1 | 3.3 |

### Coverage lessons

- EPV needs `NOPAT + D&A - maintenance capex > 0`. Companies with capex above
  operating cash generation get no EPV, which explains its 58.6% coverage.
- DCF has the same issue: 59.0% coverage because negative FCFF gets no value.
- Graham Number and P/E need positive EPS; DDM needs a positive dividend and
  `Ke > terminal growth`. That is why payout-light technology and healthcare
  firms drop out.
- R&D capitalisation applies to only 400 companies, mostly technology and
  healthcare; its coverage is 31.7%.
- Net-net is rare in a large, modern US cross-section: only 209 positive NCAV
  values, and most are far below price.

### Sector medians of value / price

Selected methods; full table in `stock_sector_summary.csv`. Values above 1
mean the median company in that sector looks worth more than its price on
that method.

| Sector | n | EPV growth-capex | DCF 5y avg FCF | Residual fade | Graham Number | Sector P/E avg EPS | Sector EV/EBIT | H-model DDM |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Basic Materials | 66 | 0.47 | 0.55 | 0.48 | 0.52 | 0.80 | 0.64 | 0.23 |
| Communication Services | 79 | 0.68 | 1.60 | 0.43 | 0.90 | 0.63 | 1.22 | 0.37 |
| Consumer Cyclical | 177 | 0.73 | 1.21 | 0.48 | 0.54 | 0.81 | 0.99 | 0.28 |
| Consumer Defensive | 94 | 0.82 | 1.52 | 0.57 | 0.59 | 0.75 | 0.90 | 0.82 |
| Energy | 54 | 1.35 | 2.05 | 0.71 | 0.76 | 0.74 | 0.92 | 0.52 |
| Healthcare | 233 | 0.57 | 1.09 | 0.26 | 0.44 | 0.62 | 0.88 | 0.23 |
| Industrials | 200 | 0.45 | 0.64 | 0.33 | 0.40 | 0.74 | 0.97 | 0.18 |
| Other | 80 | 0.80 | 1.08 | 0.54 | 0.70 | 0.71 | 0.90 | 0.32 |
| Technology | 235 | 0.35 | 0.62 | 0.22 | 0.37 | 0.61 | 0.83 | 0.14 |
| Utilities | 44 | 0.75 | 3.12 | 0.50 | 0.70 | 0.70 | 0.91 | 0.72 |

Read this as a map of assumption sensitivity, not a sector ranking. Energy
has high EPV/DCF because current cash flow is strong relative to price and
recent revenue growth is high; technology and industrials need high growth or
high multiples to justify price under these conservative models. Utility
results are not a regulatory rate-base valuation.

## Method agreement

Spearman rank correlation of value / price ratios across companies
(`stock_correlation.csv`):

- EPV growth-capex vs EPV all-capex: **0.94**; vs EPV D&A: **0.87**; vs EPV
  fixed 9.5%: **0.84** (for all-capex). The EPV family largely agrees on rank.
- DCF current FCF vs DCF 10y fade: **1.00**; DCF current vs R&D-adjusted DCF:
  **0.99** (on the smaller R&D subset).
- DCF 5y avg FCF vs EPV growth-capex: **0.80**; EPV vs residual fade: **0.71**;
  EPV vs Graham Number: **0.67**; EPV vs DDM: **0.51**; DCF vs DDM: **0.59**.
- Residual fade vs sector P/E on average EPS: **0.76**; Graham Number vs P/E:
  **0.65**; DDM vs P/E: **0.34**.
- Graham formula is only weakly related to the rest: **0.22** with EPV,
  **0.05–0.51** with DDM, DCF and EV/EBIT methods. Its 1962-style multiplier
  formula uses EPS growth and an AAA yield, so it behaves like a different model.
- Scan Fair Value / price has correlation **0.59–0.62** with DCF, **0.59** with
  EV/EBITDA, **0.56–0.57** with EPV/EV/EBIT/Graham Number. The same rank order
  is broadly shared, but the levels differ sharply.

### Ensemble and agreement with the app

- 769 companies have at least 5 usable methods. Median ensemble value / price
  = **0.657**; 28.6% above price; median ensemble range width = **1.80x** the
  median value. Average usable methods per company = 5.9 (median 7).
- On 732 rows with both an ensemble and a scan Fair Value:
  - median facts ensemble / scan Fair Value = **0.634**
  - Spearman rank correlation = **0.848**
  - within ±25% of scan Fair Value = **25.3%**
  - scan Fair Value above price = **57.0%**; ensemble above price = **27.3%**.
- The scan Fair Value normally uses a median of DCF, sector P/E, EPV and
  analyst target. This test has no analyst target and uses realised revenue
  growth and CAPM WACC. The difference is a model-choice gap, not proof that
  either number is right.

## Hand checks

All inputs are the latest annual facts in the cache. Dollar amounts are
millions except per-share values.

### Best Buy (BBY), price $92.92, latest FY ending 2026-01-31

- Revenue $41,691M; 5-year average EBIT margin 3.95%; normalised EBIT
  **$1,646M**; 5-year average tax **23.18%**; NOPAT **$1,265M**.
- D&A $881M; average capex $774M. Revenue declined over the five-year window,
  so the growth-capex haircut gives maintenance capex = $774M.
- `Adjusted earnings = 1,265 + 881 - 774 = $1,372M`.
- Beta 1.17; RF 4.84%; `Ke = 10.69%`; after-tax debt cost ~3.1%; WACC
  **10.25%**; net cash **$562M**.
- EPV = `(1,372 / 0.1025 + 562) / 208.67M` = **$66.79/share**.
- DCF 5-year average FCFF = **$65.79**; faded residual income = **$43.45**;
  owner-earnings DCF = **$24.28**; Graham Number = **$40.46**; sector P/E on
  5y average EPS = **$100.85**; sector EV/EBIT = **$101.87**; H-model DDM =
  **$44.66**.
- Scan Fair Value = **$120.83**.
- Note: earlier work with trailing-twelve-month revenue ($42,765M) and 10-Q
  net cash ($831M) gave Greenwald EPV about **$71.39**. Annual data here give
  $66.79. The gap is timing and cash, not a formula change.

### Apple (AAPL), price $324.67, latest FY ending 2026-09-26

- Revenue $478,834M; normalised EBIT $149,972M; tax 17.52%; NOPAT $123.7B;
  D&A $11,838M; growth-capex maintenance capex $2,115M; net debt $23,389M;
  WACC 10.09%; shares 14.532B.
- EPV = **$89.40**; EPV with all capex maintenance = **$83.63**; DCF 5y avg
  FCFF = **$114.02**; owner-earnings DCF = **$113.82**; Graham Number =
  **$39.73**; residual fade = **$34.98**; H-model DDM = **$14.98**; R&D-adjusted
  DCF = **$149.16**; sector P/E on 5y avg EPS = **$160.43**; EV/EBITDA =
  **$230.04**.
- Scan Fair Value = **$225.08**.
- Apple shows why one method is dangerous: book-value and dividend models are
  almost meaningless after massive buybacks and low payout; DCF and multiple
  methods are far higher, and even they disagree by more than 2x. The R&D
  adjustment adds about $35/share because capitalising R&D raises current FCF.

### Coca-Cola (KO), price $93.38, latest FY ending 2025-12-31

- Revenue $47,941M; normalised EBIT $12,148M; tax 18.61%; NOPAT $9,887M;
  D&A $1,193M; growth-capex maintenance capex $355M; WACC 5.82% (beta 0.26);
  owner-earnings DCF = **$26.33**; net debt $31,564M.
- EPV = **$35.52**; EPV with all capex maintenance = **$29.84**; DCF 5y avg
  FCFF = **$69.33**; residual fade = **$22.27**; Graham Number = **$22.64**;
  sector P/E on 5y avg EPS = **$38.12**; H-model DDM = **$61.69**; Graham
  formula = **$54.49**.
- Scan Fair Value = **$56.14**.
- KO is a low-beta, high-payout, brand-heavy company. CAPM gives a low WACC
  (5.8%), which raises EPV and DCF. The growth-capex rule treats only ~20% of
  capex as maintenance because revenue growth is small relative to asset
  growth; that is aggressive for a company that also buys brands. The all-capex
  and D&A variants are the safer bounds.

### Caterpillar (CAT), price $539.50, latest FY ending 2025-12-31

- Revenue $67,589M; normalised EBIT $11,192M; tax 21.96%; NOPAT $8,733M;
  D&A $2,226M; growth-capex maintenance capex $352M; WACC 11.42%; net debt
  $26,230M.
- EPV = **$145.76**; EPV all-capex = **$118.83**; EPV fixed 9.5% = **$154.35**;
  DCF 5y avg FCFF = **$204.78**; owner-earnings DCF = **$175.17**; residual
  fade = **$149.54**; Graham Number = **$142.66**; sector P/E on 5y avg EPS =
  **$396.55**; EV/EBITDA = **$395.74**; H-model DDM = **$64.24**.
- Scan Fair Value = **$434.72**.
- CAT is cyclical. Normalised EPV says the current price requires a large
  recovery/growth assumption; multiple methods say CAT is cheaper because
  current earnings and sector multiples are high. This is the classic
  “normalise the cycle or capitalise the peak” disagreement.

## Data limits and failure modes

1. **Partial facts coverage:** only 1,262 of 4,359 common nonfinancial rows
   have a usable cached facts file. This is not the whole market and may be
   biased toward larger, older filers.
2. **Annual, not trailing twelve months:** values can be stale by up to a year.
   BBY is a clear example: FY2026 annual EPV $66.79 vs earlier 10-Q/TTM
   $71.39.
3. **XBRL tag gaps:** debt, cash and D&A tags differ by company. We prefer
   total-debt tags, else add noncurrent + current maturities + short-term
   borrowings; cash uses cash+short-term investments. Operating leases are
   excluded. Some firms have stale or missing tags; the scan net-cash fallback
   can differ materially because it may include leases.
4. **WACC is a model:** CAPM with one beta, a constant 5% ERP and a simple
   after-tax cost of debt. Beta can be noisy; low-beta companies such as KO
   get low WACC, high-beta names get clipped at 18%. No size, country or
   distress premium.
5. **Growth input is backward-looking:** 5-year revenue CAGR clipped −5% to
   +15%. This punishes mature or post-bubble companies even if forward
   estimates are higher. The scan’s 5-year EPS estimate field is broken
   (constant 12.2% for every row), so it cannot be used.
6. **Maintenance capex is a guess:** the growth-capex rule assumes capex
   scales with asset growth. It can understate maintenance capex for
   acquisition-heavy companies and for firms with negative asset growth.
   The all-capex and D&A variants bracket it.
7. **Negative earnings and capex:** EPV/DCF return no value when adjusted
   earnings or FCF are negative. That is honest but excludes many cyclicals,
   biotech and highly levered companies.
8. **Residual income and DDM assumptions:** single-stage residual income
   assumes permanent ROE and can explode when book equity is tiny; ROE is
   clipped. Faded residual income fades to Ke in 10 years with no terminal
   excess return. Averages use up to five annual facts; margins use a one-year
   fallback for 27 companies, and D&A/capex averages use the latest value when
   fewer than two years exist. DDM only works for steady dividend payers and is
   extremely sensitive to `Ke - g`.
9. **Relative multiples are not independent:** sector EV/EBITDA is built from
   the same sample, so its median value/price is 1.00 by construction. Sector
   P/E and EV/EBIT come from the wider scan and still inherit sector
   composition and accounting distortions.
10. **Not tested:** forward-return accuracy, holding-company NAV, utility
    rate base, insurer embedded value, biotech rNPV, replacement cost/Tobin’s
    q, and Monte Carlo distributions. Accuracy tests require a point-in-time
    panel and are in the sibling reports.
11. **Outliers are real:** 1–11% of usable ratios exceed 5x price for some
    methods (owner-earnings DCF 10.2%, simple residual income 11.1%, DCF
    8.7–9.7%, sector EV/EBITDA 6.1%). These come from tiny earnings/FCF bases,
    low WACC, negative net debt or broken tags. The report uses medians and
    quartiles; do not read any single outlier as a valuation call.

## Files and reproduce

Script: `scratch/fv_stock_methods.py`

```bash
.venv/bin/python scratch/fv_stock_methods.py --check
.venv/bin/python scratch/fv_stock_methods.py --extract --analyze --hand
```

Outputs:

- `reports/fair_value_research/stock_inputs.csv` — compact facts per company
- `reports/fair_value_research/stock_methods.csv` — every method value and input
- `reports/fair_value_research/stock_summary.csv` — coverage and ratio stats
- `reports/fair_value_research/stock_sector_summary.csv` — sector medians
- `reports/fair_value_research/stock_correlation.csv` — Spearman rank matrix
- `reports/fair_value_research/stock_outliers.csv` — largest disagreements with scan Fair Value
- `reports/fair_value_research/stock_key_stats.json` — compact report statistics
- `reports/fair_value_research/stock_run.log` — run log
