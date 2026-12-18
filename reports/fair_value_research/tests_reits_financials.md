# REIT and financial fair-value tests

Date: 2026-12-18. Research only. No app, score, weight, buy-zone rule, frozen
report or panel was changed.

## Bottom line

- **Equity REITs:** use FFO and AFFO multiples, implied cap rate, and a NAV range
  from EBITDA or NOI divided by an explicit cap rate. Do not use raw accounting
  book value as NAV: it is cost-based and sat far below market prices. DDM is a
  useful cross-check for steady payers, but it is very sensitive to the discount
  rate and to the dividend growth assumption.
- **Mortgage REITs:** use tangible book value per share, P/B, dividend
  coverage, and net interest income / common equity. They are lenders, not
  owners of operating property. A constant-growth DDM is a poor anchor because
  high payouts and book-value erosion can make the formula produce a value far
  above book.
- **Banks:** P/TBV and a fading excess-return (residual income) model are the
  most useful tests in SEC XBRL data. A one-stage constant-ROE model is too
  optimistic for high-ROE banks. DDM is weak when the payout ratio is low.
  Graham's square-root formula is not a bank model and reads high for this group.
- **Insurers:** P/B against ROE and a faded excess-return model are useful
  first cuts. A one-stage model explodes for high-ROE insurers such as
  Progressive. A combined-ratio proxy exists for only 16 names, and it is not
  the same as the reported combined ratio.
- **Asset managers and capital markets firms:** P/E and residual income fit the
  economics better than P/TBV, because goodwill and intangibles make tangible
  book small or negative. Dividend models read very low because payouts are low.
- **Do not read this as an accuracy test.** Price is not truth. This study
  measures coverage, method agreement, dispersion and sanity checks on one
  cross-section. It does not show which method predicts future returns.

## Scope and data

Saved scan: `data/whole_market_scan.csv.gz` (6,536 rows). Saved SEC company facts:
`cache/facts_<CIK>.json`. The scan's price, shares, beta, risk-free rate and
reported `Fair Value` column are used as the current market snapshot.

After dropping preferred/secondary tickers and keeping one common row per CIK:

| Group | Common rows in scan | Matched to facts cache | What is tested |
|---|---:|---:|---|
| Real estate / REIT | 232 | 76 | 57 equity REITs, 7 mortgage REITs, 12 other real estate |
| Financial services | 849 | 191 | 45 banks, 41 insurers, 31 capital markets, 23 asset managers, 17 consumer/mortgage finance, 34 other financial (192 candidates; 1 lacked usable annual facts) |

Most facts are from fiscal year 2025 10-K filings. A few companies have an
older or newer fiscal year. Missing tags are left blank; they are not filled
with invented values.

Note: the scan labels VICI as `Other / General`, so VICI is not in the real
estate filter here. This is a scan classification gap, not a REIT result.

## Formulas and assumptions

Common inputs:

- **Price and shares:** scan `Price` and `Shares Out`.
- **Risk-free rate:** scan `Risk: RF %` (4.84% for most names).
- **Cost of equity:** `Ke = RF + Beta x 5.0%`. Missing beta defaults to 1.0.
- **Growth:** 2.5% long-run growth for DDM terminal and residual-income
  assumptions. Two-stage DDM uses 4.0% for five years, then 2.5%.
- **Balance sheet:** latest annual instant value within 60 days of the annual
  income-statement date.
- **Preferred stock:** common equity excludes preferred stock. Preferred uses
  `PreferredStockIncludingAdditionalPaidInCapitalNetOfDiscount`, then
  `PreferredStockValue`, then `PreferredStockValueOutstanding`, then
  `PreferredStockLiquidationPreferenceValue`. A missing tag is treated as zero.
- **Net income:** `NetIncomeLossAvailableToCommonStockholdersBasic`, then
  diluted/other common tags, then `NetIncomeLoss`. If only total net income is
  available, it can include noncontrolling interests.

Equity REITs:

- **FFO proxy:** `net income to common + D&A + real estate impairments - gains
  on property sales`. D&A uses the first fresh annual tag among
  `DepreciationDepletionAndAmortization`, `DepreciationAndAmortization`,
  `DepreciationAmortizationAndAccretionNet`, `Depreciation`. Impairment uses
  `ImpairmentOfRealEstate`, then `AssetImpairmentCharges`. Gains use
  `GainLossOnSaleOfProperties`, then `GainLossOnSaleOfPropertyPlantEquipment`.
- **AFFO proxy:** `FFO - recurring capital improvements`. Recurring capex uses
  `PaymentsForCapitalImprovements`, then `PaymentsToAcquireProductiveAssets`,
  then `PaymentsToAcquirePropertyPlantAndEquipment`. Property acquisitions and
  development spending are not subtracted because they are growth investment.
- **P/FFO and P/AFFO:** price divided by FFO or AFFO per share.
- **Implied cap rate:** `EBITDA proxy / enterprise value`. EBITDA proxy is
  `OperatingIncomeLoss + D&A` when available; else `pretax income + interest +
  D&A + impairment - property gains`; else `FFO + interest + tax`. Enterprise
  value is market cap plus net debt from `-Net Cash / Sh x shares`, plus
  preferred stock. This is an EBITDA proxy, not a reported NOI.
- **EBITDA-cap-rate NAV per share:** `(EBITDA proxy / cap rate - net debt -
  preferred) / shares`. Cap-rate assumptions (illustrative, not appraisals):
  Retail 6.5%, Industrial 5.5%, Residential 5.5%, Office 7.5%, Hotel 8.0%,
  Healthcare 6.5%, Specialty 6.0%, Diversified 6.5%.
- **Book NAV per share:** common accounting equity per share. It is a reference
  only, not an appraisal.
- **DDM:** Gordon `DPS x (1+g) / (Ke - g)` and the two-stage model above. DPS
  comes from cash dividends per share, then declared dividends, then total
  common dividends paid / shares. A DPS whose implied yield exceeded 50% was
  rejected as a bad tag and replaced by scan yield when possible.
- **Fair-value median:** median of available FFO-multiple value, AFFO-multiple
  value, Gordon DDM, two-stage DDM, and EBITDA-cap-rate NAV. Book NAV is not in
  the median.

Mortgage REITs:

- **Book/tangible NAV:** common equity and tangible common equity per share.
- **P/B and P/TBV:** price divided by book and tangible book per share.
- **Net interest income / common equity:** net interest income
  (`InterestIncomeExpenseNet` when tagged, else interest income minus interest
  expense) divided by average common equity. This is an equity-return proxy,
  not a lending spread. It does not include hedge gains/losses or credit
  provisions.
- **DDM:** same assumptions as above; shown for comparison only.

Banks, insurers and other financials:

- **Tangible book:** common equity minus goodwill and intangibles (using
  `IntangibleAssetsNetExcludingGoodwill`, else `FiniteLivedIntangibleAssetsNet`).
- **ROE and ROTCE:** current-year net income to common divided by average common
  equity and average tangible common equity.
- **Simple residual income / justified P/B:**
  `BVPS x (ROE - g) / (Ke - g)`.
- **Faded residual income:** ten years of residual income, with ROE fading
  linearly to `Ke` by year 10. Payout comes from scan `Payout %` when it is
  between 0 and 100 percent; otherwise 40%.
- **P/E, P/B and P/TBV median values:** class median multiple times the
  company's EPS, BVPS or TBVPS. Because the company is inside its own class
  median, the median fair/price ratio of this method is 1.00 by construction.
- **Graham number:** `sqrt(22.5 x EPS x BVPS)`.
- **Combined-ratio proxy (P&C only):** `BenefitsLossesAndExpenses /
  PremiumsEarnedNet`. This is not the reported combined ratio.

## Equity REIT results (57 names)

### Coverage and fair value vs price

`n` is names with a usable value. Fair/price above 1 means the method says the
stock is worth more than the current price.

| Method | n | Coverage | Median fair/price | 25th | 75th | % above price | % below half price |
|---|---:|---:|---:|---:|---:|---:|---:|
| FFO median multiple | 55 | 96.5% | 1.000 | 0.662 | 1.214 | 49.1% | 14.5% |
| AFFO median multiple | 26 | 45.6% | 1.004 | 0.582 | 1.194 | 50.0% | 19.2% |
| Gordon DDM | 54 | 94.7% | 0.655 | 0.532 | 0.988 | 24.1% | 24.1% |
| Two-stage DDM | 54 | 94.7% | 0.699 | 0.567 | 1.054 | 29.6% | 24.1% |
| EBITDA/cap-rate NAV | 52 | 91.2% | 0.894 | 0.641 | 1.243 | 42.3% | 13.5% |
| Book NAV per share | 52 | 91.2% | 0.504 | 0.353 | 0.713 | 11.5% | 48.1% |
| Median of five methods | 56 | 98.2% | 0.827 | 0.604 | 1.076 | 35.7% | 16.1% |
| Scan `Fair Value` | 52 | 91.2% | 0.809 | 0.689 | 1.087 | 26.9% | 5.8% |

Rows count only positive fair values, so a name with negative FFO or negative
NAV drops out of that method. The FFO median row has median 1.00 because it is
a class-median multiple. It is a relative-value benchmark, not an independent
estimate of worth. The AFFO method has much lower coverage because recent
recurring-capex tags are missing for many REITs.

### Multiples and cap rates

| Metric | n | Median | 25th | 75th |
|---|---:|---:|---:|---:|
| P/FFO | 55 | 13.61x | 11.21x | 20.56x |
| P/AFFO | 26 | 16.43x | 13.75x | 28.22x |
| Implied cap rate (EBITDA/EV) | 57 | 5.69% | 4.18% | 7.26% |
| Price / EBITDA-cap-rate NAV | 52 | 1.12x | 0.81x | 1.56x |
| Price / book value | 52 | 1.99x | 1.40x | 2.83x |

### By property type

`NAV premium` is the median price divided by EBITDA-cap-rate NAV. `Scan FV`
is the median scan Fair Value divided by price.

| Property type | n | P/FFO | P/AFFO | Implied cap | Assumed cap | NAV premium | Scan FV/price |
|---|---:|---:|---:|---:|---:|---:|---:|
| Diversified | 2 | 10.4x | 15.7x | 7.9% | 6.5% | 1.53x | 0.73x |
| Healthcare | 6 | 13.5x | 73.3x | 6.3% | 6.5% | 0.78x | 0.79x |
| Hotel & Motel | 3 | 21.5x | 137.9x | 7.6% | 8.0% | 0.93x | 0.96x |
| Industrial | 8 | 19.5x | 26.8x | 4.6% | 5.5% | 0.77x | 0.74x |
| Office | 5 | 7.7x | 9.4x | 7.8% | 7.5% | 1.09x | 1.13x |
| Residential | 10 | 10.3x | 14.4x | 5.7% | 5.5% | 1.05x | 0.84x |
| Retail | 14 | 13.9x | 14.3x | 5.7% | 6.5% | 0.83x | 0.78x |
| Specialty | 9 | 19.3x | 38.4x | 4.6% | 6.0% | 0.63x | 0.72x |

Read this with care: the assumed cap rate is a fixed rule of thumb. Where the
market's implied cap rate is below the rule (Industrial 4.6% vs 5.5%, Specialty
4.6% vs 6.0%), the NAV rule says the market is expensive. That can mean the
market expects growth or a lower cap rate, or that the rule is wrong for that
property type. It is not proof of overvaluation. Hotel and healthcare also have
low AFFO coverage, so their P/AFFO medians rest on very few names.

### Method agreement (Spearman rank correlation)

| Pair | Correlation |
|---|---:|
| FFO value vs DDM | 0.87 |
| FFO value vs NAV | 0.79 |
| DDM vs NAV | 0.83 |
| Scan Fair Value vs DDM | 0.90 |
| Scan Fair Value vs NAV | 0.88 |
| Scan Fair Value vs FFO value | 0.80 |
| AFFO value vs NAV | 0.30 |
| Book NAV vs DDM | 0.53 |

FFO, DDM and NAV tend to rank REITs in a similar order. AFFO disagrees more
because only about half the names have a usable recurring-capex tag. Book value
disagrees with all market-based methods.

### Extreme examples

| Ticker | Price | FFO/share | P/FFO | NAV/share | Median fair | Fair/price | Why to inspect |
|---|---:|---:|---:|---:|---:|---:|---|
| AHT | $1.90 | -$13.27 | n/a | $196.35 | -$180.58 | -95.0x | Negative equity/FFO; tiny cap; not a normal REIT result |
| WELL | $252.86 | $4.28 | 59.0x | $53.66 | $49.83 | 0.20x | Very low implied cap rate and high FFO multiple; high-growth healthcare REIT; model says far below price |
| MAC | $22.88 | $1.13 | 20.2x | -$2.77 | $5.59 | 0.24x | Negative EBITDA-cap-rate NAV; office/mall distress |
| EQIX | $1,017.03 | $35.03 | 29.0x | $413.36 | $287.09 | 0.28x | Data-center REIT at a very low implied cap rate (3.1%) |
| AIV | $1.24 | $3.58 | 0.35x | -$1.73 | $47.64 | 38.4x | Small price and gain-distorted FFO; scan classification/data need a check |
| UNIT | $3.65 | $7.89 | 0.46x | $19.13 | $63.23 | 17.3x | Small-cap fiber REIT with unusual income/gain mix |

We do not treat these outliers as valid calls. They show where raw XBRL inputs
or a fixed cap-rate rule break down.

## Mortgage REIT results (7 names)

| Ticker | Price | Book/share | Tangible book/share | P/B | DPS | Dividend yield | NII / common equity | Gordon DDM | Book NAV anchor |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| AGNC | $7.67 | $8.18 | $7.77 | 0.94x | $1.44 | 18.8% | 7.3% | $15.97 | $8.18 |
| BXMT | $10.27 | $21.08 | $21.08 | 0.49x | $1.88 | 18.3% | n/a | $27.77 | $21.08 |
| ARR | $11.36 | $15.23 | $15.23 | 0.75x | $2.88 | 25.4% | 8.8% | $30.94 | $15.23 |
| ADAM | $4.50 | $9.82 | $9.38 | 0.46x | $0.84 | 18.6% | 16.9% | $9.33 | $9.82 |
| ACRE | $3.52 | $9.18 | $9.18 | 0.38x | $0.60 | 17.1% | 6.1% | $7.29 | $9.18 |
| AOMR | $4.68 | $11.43 | $11.43 | 0.41x | $1.32 | 28.2% | 16.1% | $15.78 | $11.43 |
| ACR | $7.51 | $31.28 | $30.82 | 0.24x | n/a | n/a | 8.1% | n/a | $31.28 |

Medians for the seven names: P/B 0.46x, P/TBV 0.48x, net interest income /
common equity 8.2% (6 names), dividend yield 18.7% (6 names). The scan has no Fair Value for six
of the seven; only ACRE has a scan value ($4.88 vs price $3.52).

Key points:

- Most of these names trade far below accounting book value. That may reflect
  credit losses, leverage, prepayment risk, hedge losses, or a market view that
  book is stale. Book value in XBRL is not a mark-to-market appraisal.
- The constant-growth DDM is not credible here. For AGNC it yields $15.97 on an
  $8.18 book value because it assumes a $1.44 dividend grows at 2.5% forever.
  A mortgage REIT's dividend and book value can fall when spreads widen.
- Net interest income / common equity is meaningful (6 names have it) but
  leaves out credit provisions, realized gains/losses and hedging. It is not
  a lending spread; it is net interest income divided by common equity. BXMT
  lacks a fresh `InterestIncomeExpenseNet` tag in the cache.

## Bank results (45 names)

### Method coverage and fair value vs price

| Method | n | Coverage | Median fair/price | 25th | 75th | % above price |
|---|---:|---:|---:|---:|---:|---:|
| Class median P/E value | 43 | 95.6% | 1.000 | 0.857 | 1.116 | 48.8% |
| Class median P/TBV value | 45 | 100% | 1.000 | 0.870 | 1.177 | 48.9% |
| Class median P/B value | 45 | 100% | 1.000 | 0.818 | 1.193 | 48.9% |
| Simple residual income | 43 | 95.6% | 1.076 | 0.835 | 1.286 | 65.1% |
| Faded residual income | 45 | 100% | 0.943 | 0.821 | 1.080 | 40.0% |
| Gordon DDM | 45 | 100% | 0.496 | 0.343 | 0.592 | 4.4% |
| Two-stage DDM | 45 | 100% | 0.529 | 0.366 | 0.632 | 4.4% |
| Graham number | 43 | 95.6% | 1.309 | 1.163 | 1.443 | 83.7% |
| Median of methods | 45 | 100% | 0.957 | 0.853 | 1.079 | 37.8% |
| Scan `Fair Value` | 44 | 97.8% | 1.329 | 1.167 | 1.422 | 90.9% |

Class medians: P/B 1.09x, P/TBV 1.44x, P/E 11.4x, ROE 10.5%, ROTCE 13.7%,
Ke 9.1%. For this slice, the scan's Fair Value is above price for 91% of banks
(median 1.33x), while the median of the five bank methods is just below price
(0.96x). That is a difference in model output, not proof that either is right.

Why the spread:

- Simple residual income assumes today's ROE persists forever. It reads 7.6%
  above price at the median.
- The faded model moves ROE to Ke over ten years. It reads 5.7% below price at
  the median. The gap between the two (about 13% of price) is the value the
  simple model puts on a permanent excess return.
- DDM reads about half of price because banks retain most earnings; DDM ignores
  the retained capital that supports future dividends and book growth.
- Graham reads 31% above price; the square-root formula was designed for
  industrial companies, not leveraged banks.

Extreme faded-model ratios: EGBN 0.46x (ROE -12%), BNY 0.51x, BFC 0.52x,
PNFP 0.54x, FITB 0.55x on the low side; ASRV 1.35x, TFC 1.26x, FNB 1.26x,
PFS 1.26x, WAL 1.21x on the high side. These are model outputs, not ratings.

## Insurance results (41 names)

| Method | n | Coverage | Median fair/price | 25th | 75th | % above price |
|---|---:|---:|---:|---:|---:|---:|
| Class median P/E value | 37 | 90.2% | 1.000 | 0.769 | 1.387 | 48.6% |
| Class median P/TBV value | 32 | 78.0% | 1.000 | 0.587 | 1.589 | 50.0% |
| Class median P/B value | 38 | 92.7% | 1.001 | 0.693 | 1.717 | 50.0% |
| Simple residual income | 36 | 87.8% | 1.575 | 1.131 | 2.191 | 83.3% |
| Faded residual income | 38 | 92.7% | 0.978 | 0.631 | 1.331 | 44.7% |
| Gordon DDM | 34 | 82.9% | 0.472 | 0.299 | 0.756 | 17.6% |
| Two-stage DDM | 34 | 82.9% | 0.503 | 0.320 | 0.809 | 17.6% |
| Graham number | 36 | 87.8% | 1.154 | 0.718 | 1.540 | 58.3% |
| Median of methods | 38 | 92.7% | 1.006 | 0.669 | 1.399 | 52.6% |
| Scan `Fair Value` | 39 | 95.1% | 1.142 | 0.929 | 1.307 | 71.8% |

Class medians: P/B 1.61x, P/TBV 1.17x, P/E 12.3x, ROE 13.7%, ROTCE 16.8%,
Ke 7.3%. Simple residual income is clearly too high for this group: median
1.58x price, with 33% of names above 2x price. It assumes high current ROE
lasts forever. The faded model brings the median to 0.98x price.

Combined-ratio proxy (16 names, **not** the reported combined ratio):
MTG 0.30, ACT 0.38, AII 0.66, RLI 0.85, CB 0.87, PGR 0.90, AMSF 0.91,
ALL 0.91, TRV 0.93, CINF 0.97, EG 1.00, AFG 1.01, AIZ 1.12, AGO 1.45,
L 1.48, OSG 5.24. Some of these are mortgage insurers, guarantors or
conglomerates, so cross-company comparison is weak. `BenefitsLossesAndExpenses`
mixes policyholder benefits, losses and expenses for different insurance types.

## Asset managers, capital markets and other financials

| Class | n | P/B | P/TBV | P/E | ROE | Faded RI/price | Scan FV/price |
|---|---:|---:|---:|---:|---:|---:|---:|
| Asset managers | 23 | 2.48x | 3.88x | 16.2x | 13.6% | 0.60x | 1.19x |
| Capital markets | 31 | 4.02x | 5.88x | 20.5x | 15.6% | 0.37x | 1.09x |
| Consumer/mortgage finance | 17 | 2.04x | 3.35x | 14.1x | 25.7% | 0.74x | 1.38x |
| Other financial | 34 | 167.9x | 167.9x | 49.9x | 525.3% | not meaningful | 0.19x |

Asset managers and capital markets firms often carry large goodwill and
intangibles, so P/TBV is not a clean anchor. Their low payout ratios make DDM
read far below price (median 0.36x and 0.21x of price). The 34 "other financial"
rows include shells, holding companies and firms with near-zero or negative
equity; their ratios are extreme and should not be used for conclusions.

## Method agreement (financials, Spearman rank correlation)

| Pair | Correlation |
|---|---:|
| Class median P/E value vs simple RI | 0.92 |
| Class median P/E value vs faded RI | 0.87 |
| Class median P/E value vs Graham | 0.90 |
| Simple RI vs faded RI | 0.87 |
| Faded RI vs Graham | 0.87 |
| Faded RI vs DDM | 0.67 |
| Scan Fair Value vs P/E value | 0.90 |
| Scan Fair Value vs DDM | 0.64 |
| P/TBV value vs DDM | 0.29 |

Earnings- and book-based methods rank financials in a similar order. DDM and
P/TBV rank them differently. Again, agreement is not accuracy; all methods use
current price indirectly or share the same accounting inputs.

## Hand-worked checks (FY2025 facts)

### Realty Income (O), equity REIT, price $58.26

- Net income to common $1,058.6M; D&A $2,524.2M; real estate impairment
  $471.3M; gain on property sales $177.6M.
- FFO = 1,058.6 + 2,524.2 + 471.3 - 177.6 = **$3,876.5M**.
- Shares 951.0M -> FFO/share = **$4.08**; P/FFO = 58.26 / 4.08 = **14.29x**.
- Recurring capex (`PaymentsForCapitalImprovements`) $131.8M ->
  AFFO = $3,744.7M; AFFO/share $3.94; P/AFFO **14.80x**.
- DPS $3.217; beta 0.62; Ke = 4.84% + 0.62 x 5.0% = **7.94%**.
  Gordon DDM = 3.217 x 1.025 / (0.0794 - 0.025) = **$60.61**.
  Two-stage DDM = **$64.74**.
- EBITDA proxy = pretax $1,155.1M + interest $1,134.9M + D&A $2,524.2M +
  impairment $471.3M - gain $177.6M = **$5,107.9M**.
- Net debt = -(-$33.34 net cash per share) x 951.0M = **$31,706.2M**.
  Market cap $55,405.1M; EV **$87,111.3M**.
  Implied cap rate = 5,107.9 / 87,111.3 = **5.86%**.
- At the 6.5% retail cap-rate assumption:
  NAV/share = (5,107.9 / 0.065 - 31,706.2) / 951.0 = **$49.29**.
- Class median FFO multiple 13.61x x $4.076 = **$55.47**; class median AFFO
  multiple 16.43x x $3.938 = **$64.68**.
- Median of five fair values = **$60.61** vs price $58.26. Scan Fair Value:
  **$33.63**.

Sensitivity: O's NAV/share is about $64.3 at a 5.5% cap rate, $49.3 at 6.5%,
and $38.3 at 7.5%. The cap-rate assumption moves the NAV by about $13-26/share.

### Simon Property Group (SPG), equity REIT, price $218.16

- Net income to common $4,624.3M; D&A $1,426.4M; selected impairment $0;
  selected property gain tag $0.
- FFO proxy = 4,624.3 + 1,426.4 = **$6,050.7M**; shares 322.5M ->
  **$18.76/share**; P/FFO **11.63x**.
- Capex (`PaymentsToAcquireProductiveAssets`) $934.3M -> AFFO $5,116.4M;
  **$15.87/share**; P/AFFO **13.75x**.
- DPS $8.55; beta 1.27; Ke = **11.19%**; Gordon DDM **$100.85**;
  two-stage **$107.33**.
- EBITDA proxy = operating income $3,175.4M + D&A $1,426.4M = **$4,601.8M**;
  net debt $28,644.3M; EV $99,033.1M; implied cap rate **4.65%**.
- At 6.5% retail cap rate, NAV = (4,601.8 / 0.065 - 28,644.3) / 322.5 =
  **$130.60**.
- Median of methods = **$130.60** vs price $218.16. Scan Fair Value **$194.33**.
- Warning: SPG's 2025 net income jumped from $2,368M to $4,624M, and the cache
  has no fresh property-gain tag for 2025. The FFO proxy likely overstates
  recurring FFO. Treat this hand check as an arithmetic example, not a clean
  SPG FFO estimate.

### JPMorgan Chase (JPM), bank, price $290.07

- Net income to common $55,681M; common book equity $128.93/share; tangible
  common equity $108.59/share (after $20.045B preferred).
- ROE 16.69%; ROTCE 19.93%; beta 1.03; Ke = 4.84% + 1.03 x 5.0% = **9.99%**.
- Simple residual income = 128.93 x (0.1669 - 0.025) / (0.0999 - 0.025) =
  **$244.32**.
- Faded residual income = **$169.60** (payout 25.8%).
- DPS $5.80; Gordon DDM = **$79.37**; two-stage = **$84.58**.
- Class median P/E value = **$232.36**; class median P/TBV value = **$156.89**;
  Graham number = **$240.99**.
- Median of available methods = **$163.25** vs price $290.07. Scan Fair Value:
  **$325.33**.

### AGNC Investment (AGNC), mortgage REIT, price $7.67

- Book value/share $8.18; tangible book/share $7.77; P/B **0.94x**;
  P/TBV **0.99x**.
- DPS $1.44; dividend yield **18.77%**; beta 1.38; Ke **11.74%**.
- Net interest income $675M; average common equity implies a net interest
  spread of **7.28%**.
- Constant-growth DDM = **$15.97** (above book value). This shows the DDM is
  misleading for a high-payout mortgage REIT; use book value as the anchor.
- Book NAV anchor **$8.18** vs price $7.67. Scan Fair Value is blank.

## Limits and data quality

1. **Facts cache coverage is partial.** Only 76 of 232 common real-estate rows
   and 191 of 849 common financial rows had usable annual facts (one more
   financial row had a cached file but no usable annual anchor). Results do
   not represent the whole scan.
2. **Annual data, not trailing twelve months.** Most tests use the latest 10-K
   fiscal year. FFO, AFFO, ROE and residual income can be stale by up to a year
   and do not capture the latest 10-Q.
3. **XBRL tags are not standardized for REIT FFO.** Many REITs do not tag gains
   or impairments consistently. AFFO coverage is only 46% of equity REITs
   (26 of 57 have a positive AFFO value) because recurring capital-improvement
   tags are missing or stale. Our FFO is
   a proxy, not the company-reported NAREIT FFO.
4. **NAV uses an EBITDA proxy, not NOI.** REITs that report no operating income
   tag fall back to pretax plus interest, or FFO plus interest and tax. Joint
   ventures, development pipelines and lease straight-lining are not modeled.
   NAV is very sensitive to the cap rate: a 100 bp change moves O's NAV by
   roughly $13/share.
5. **Net debt comes from scan `Net Cash / Sh`.** It can differ from the sum of
   balance-sheet debt lines and may not capture joint-venture debt or finance
   leases consistently. Preferred stock is added separately for EV and NAV.
6. **DPS guard.** A few facts DPS tags were clearly wrong (implied yields above
   50%). These were rejected or replaced by the scan yield. Some rows still
   have no usable DPS.
7. **Residual-income assumptions are strong.** The simple model assumes a
   permanent ROE. The faded model assumes a linear ten-year fade to Ke, a
   constant payout (actual scan payout or 40%), and no terminal excess return.
   Those choices move the output a lot, especially for high-ROE insurers.
8. **Class median multiples are relative.** Their median fair/price ratio is
   1.00 by construction because each company is inside its own class median.
   They test relative position, not intrinsic value.
9. **Combined ratio is a proxy.** Only 16 insurance names have both tags, and
   `BenefitsLossesAndExpenses / PremiumsEarnedNet` mixes different insurance
   business models. It is not the reported P&C combined ratio.
10. **Outliers are real data limits.** AHT, AIV, UNIT, CLPR, MAC, CCI, WELL and
    other names show negative book, negative FFO, gain-distorted income or tiny
    cap sizes. The medians are robust to them; individual rows need a manual
    filing review.
11. **No accuracy or return test.** This is a current cross-section. We did not
    test future returns or compare against a realized sale value. A high
    fair/price ratio from a model is not proof that the stock will rise.

## Recommendations for method choice (from this test)

| Asset type | Primary fair-value anchor | Cross-checks | Do not use as the main anchor |
|---|---|---|---|
| Equity REIT | FFO/AFFO multiple and cap-rate NAV | DDM for steady payers, implied cap rate vs peers and property type | Raw book value, EPS-based P/E, Graham number |
| Mortgage REIT | Tangible book value and P/B | Dividend coverage, net interest income / equity, credit marks | Constant-growth DDM, FFO multiple, EBITDA cap-rate NAV |
| Bank | P/TBV with ROTCE and faded residual income | P/E, peer P/TBV, stress-test capital ratios | One-stage perpetual-ROE model, low-payout DDM, Graham number |
| Insurer | P/B against normalized ROE and faded excess return | Combined ratio, reserve development, peer P/B | One-stage high-ROE model, low-payout DDM |
| Asset manager / capital markets | P/E and faded residual income | Free cash flow, net new flows/AUM | P/TBV when goodwill is large, DDM with low payout |
| Other real estate / small financial | Manual filing review | Cash flow, asset sales, debt maturities | Any single ratio; data are too noisy and often negative |

## Files

Script: `scratch/fv_reits_financials.py`

Run:

```bash
.venv/bin/python scratch/fv_reits_financials.py
.venv/bin/python scratch/fv_reits_financials.py --check
```

Outputs:

- `reports/fair_value_research/reits_methods.csv`
- `reports/fair_value_research/reits_summary.csv`
- `reports/fair_value_research/reits_fv_summary.csv`
- `reports/fair_value_research/reits_ratios_summary.csv`
- `reports/fair_value_research/reits_correlation.csv`
- `reports/fair_value_research/financials_methods.csv`
- `reports/fair_value_research/financials_fv_summary.csv`
- `reports/fair_value_research/financials_correlation.csv`
- `reports/fair_value_research/reits_financials_summary.json`
