# Scan-wide fair-value method tests

Date: 2026-12-18. Research only. This file does not change the app, the scanner
score, any weight, rank, buy-zone rule, frozen report, or the 2010-2025 panels.
See `reports/decisions.md`.

Script: `scratch/fv_scan_methods.py`.

## Bottom line

- **I tested 22 fair-value methods that the saved scan columns can support**
  on 5,439 common corporations in `data/whole_market_scan.csv.gz` (plus a
  3,754-name liquid subset). EV/EBITDA could not be built: the scan holds no
  D&A or EBITDA. The facts-cache test in the sibling report covers deeper
  DCF/EPV/FFO/residual-income models.
- **Generic fair-value methods do not give one answer.** The median fair/price
  ratio ranges from 0.45 (rough EBIT EPV) to 1.36 (one-stage residual income).
  The core median ensemble is **0.845** of price (39.9% of names have a positive
  gap). The conservative 25th-percentile ensemble is **0.590**. In contrast,
  the scan's `Fair Value` is **1.177x price** (median premium 17.7%; 63.4% of
  names are above price), and the analyst target is **1.301x price** (median
  premium 30.1%; 96.2% of names are above price). Those are benchmarks, not
  truth.
- **The intrinsic ensemble and analyst targets disagree on direction.** Core
  median vs scan Fair Value has Spearman rank correlation **0.763**, agrees on
  which side of price 70.1% of names are on, and is within ±25% for 39.5%.
  Core median vs analyst target has Spearman **0.252** and agrees on direction
  only 36.4% of the time. Scan Fair Value vs analyst target is **0.443**
  Spearman and 58.2% within ±25%.
- **Coverage is the first problem.** Sector P/E works for 56.8% of common
  corporations. Sector P/B works for 76.6%. Simple EPV works for 57.1%.
  Graham Number works for 52.3%. EV/EBIT methods work for 27-30%. DDM works
  for 27.6%. The liquid subset improves coverage but not the main pattern.
- **Asset type changes the result a lot.** Equity REITs get low generic EPV,
  Graham and DDM values because the scan uses GAAP EPS. Mortgage REITs go the
  other way: their generic sector P/E, P/B and Graham values are 2.1-2.7x
  price because they are lenders, not property owners. One-stage residual
  income explodes for banks and insurers (median 2.5-3.8x price). Regulated
  utilities have almost no FCF/EV coverage because capex is heavy.
- **The 5Y EPS Growth Est % column is unusable.** It is the constant 12.2 for
  all 6,065 filled rows. It was not used. Growth methods use one-year EPS
  growth, 3-year revenue growth, or payout-based sustainable growth.
- **Do not read this as an accuracy test.** Price is not fair value. This test
  checks what each method can cover, how the methods agree, how they differ by
  asset type, and where the inputs break. Forward returns are tested in
  `tests_backtest.md`.

## Scope, data and guards

`data/whole_market_scan.csv.gz` has 6,536 rows. I kept `Entity Type` =
`Corporation` and `Price > 0`: **5,439 rows**. That drops 983 preferred/secondary
rows, 67 funds, 44 partnerships, 2 uncertain rows and 1 non-positive price.
The liquid subset is `Price >= $1` and `Avg $ Vol 20D >= $100,000`: **3,754
rows**.

Input definitions and guards:

| Input | Definition | Guard |
|---|---|---|
| EPS | `Price / P/E` | `0 < P/E <= 200` |
| BVPS | `Price / P/B` | `0 < P/B <= 100` |
| EV per share | `Price - Net Cash / Sh` | net cash within ±10x price; EV > 0 |
| EBIT per share | `EV per share / (EV / EBIT)` | `0 < EV/EBIT <= 100` |
| FCF per share | `(FCF/EV % / 100) x EV per share` | `0 < FCF/EV % <= 50` |
| Ke | `RF% + beta x 5%` | RF 4.84% (constant in scan); beta clipped 0.2-3.0, else 1.0; median Ke 9.84% |
| Dividend yield | scan `Div Yield % / 100` | `0 < yield <= 30%` |
| Payout | scan `Payout % / 100` | 0-300%; above 100% means zero retention; missing uses 40% payout |
| Growth (PEG, Graham) | `EPS Growth %`; if missing, `3Y Revenue Growth %` | PEG growth clipped 0-25%; Graham g clipped 0-15% |
| Sustainable growth | `ROE x (1 - payout)` | clipped 0-8%; Gordon DDM capped at 5%; two-stage first 5 years capped at 10% |

- **Sector medians** are the median of the cleaned multiple among all common
  corporations in the same sector. A sector needs at least 5 valid names. All
  12 sectors passed for P/E; Financial Services has no EV/EBIT median because
  those rows have no EV/EBIT.
- **Fair-value guard:** a method is kept only when fair value is positive and
  `0.05 <= fair value / price <= 20`. Raw values outside that band are
  treated as extreme and kept out of summaries. Counts excluded range from 5
  (sector dividend yield) to 393 (faded residual income); see `scan_meta.json`.
- **Analyst Target and scan Fair Value are benchmarks only.** They are not
  inputs to any method or to the ensemble.
- **No 5Y growth estimate:** `5Y EPS Growth Est %` is constant 12.2, so it is
  ignored.

## The 22 methods

| Short name | Formula and fixed assumptions |
|---|---|
| `sector_pe` | EPS x sector median P/E. Relative benchmark; near 1 by construction. |
| `fixed_pe_15` | EPS x 15. Graham's defensive P/E cap. |
| `peg_1` | EPS x growth% (P/E = growth rate; PEG = 1). Uses one-year EPS growth, else 3Y revenue growth. |
| `graham_number` | `sqrt(22.5 x EPS x BVPS)`. |
| `graham_formula` | `EPS x (8.5 + 2g) x 4.4 / Y`. g is growth in percent (0-15). Y = RF + 1.0 pp (AAA proxy), floor 4.4. |
| `sector_pb` | BVPS x sector median P/B. Relative benchmark. |
| `sector_ev_ebit` | EBIT/share x sector median EV/EBIT + net cash/share. |
| `ev_ebit_10/12/15` | EBIT/share x 10, 12 or 15 + net cash/share. |
| `fcf_yield_sector` | FCF/share / sector median FCF/EV yield + net cash/share. |
| `fcf_yield_ke` | FCF/share / (Ke - 2.5%) + net cash/share. Rough: unlevered FCF discounted at equity Ke. |
| `epv_95` | EPS / 9.5%. App-style simple no-growth earnings power value. |
| `epv_ke` | EPS / Ke. |
| `epv_ebit_ke` | EBIT/share x (1 - 21%) / Ke + net cash/share. Rough Greenwald-style EPV without a maintenance-capex adjustment. |
| `ddm_gordon` | DPS x (1+g) / (Ke - g). g = sustainable growth, capped 5%. Needs `Ke - g >= 1 pp`. |
| `ddm_two_stage` | 5 explicit years at g1 (capped 10%), then 2.5% forever. |
| `div_yield_sector` | DPS / sector median dividend yield. Relative benchmark. |
| `residual_income_1stage` | BVPS x (ROE - g) / (Ke - g). Assumes current ROE lasts forever. g = sustainable growth capped at min(8%, Ke - 1.5 pp). |
| `residual_income_faded` | BVPS + PV of 10 years of residual income, with ROE fading linearly to Ke by year 10. |
| `shareholder_yield_sector` | Price x shareholder yield / sector median shareholder yield. Relative cash-return benchmark. |
| `shareholder_yield_cap` | Price x shareholder yield / (Ke - 2.5%). Rough capitalized cash-return value. |

**Not available from the scan:** exact Greenwald EPV (needs D&A and maintenance
capex), owner earnings, DCF from FCF (no clean FCF per share or capex; FCF/EV
is the only FCF field), EV/EBITDA, FFO/AFFO/NAV, NCAV/liquidation value (no
current assets/liabilities), R&D capitalization, sum-of-parts, reserve NAV, and
embedded value. These need the facts cache or filing notes; the sibling
reports cover the first group.

## Headline results: coverage and fair/price

`fair/price` above 1 means the method puts fair value above the current price.
This is not proof the stock is cheap. Relative methods (`sector_pe`,
`sector_pb`, `sector_ev_ebit`, `div_yield_sector`, `shareholder_yield_sector`)
are near 1 by construction because the company sits inside its own sector
median.

| Method | Usable n | Coverage | Median fair/price | 25th | 75th | % above price |
|---|---:|---:|---:|---:|---:|---:|
| sector_pe | 3,089 | 56.8% | 0.982 | 0.586 | 1.493 | 48.5% |
| fixed_pe_15 | 3,093 | 56.9% | 0.888 | 0.497 | 1.515 | 44.8% |
| peg_1 | 1,748 | 32.1% | 0.916 | 0.434 | 1.773 | 46.1% |
| graham_number | 2,843 | 52.3% | 0.846 | 0.465 | 1.438 | 43.0% |
| graham_formula | 2,789 | 51.3% | 0.880 | 0.419 | 1.802 | 45.7% |
| sector_pb | 4,168 | 76.6% | 0.976 | 0.496 | 1.881 | 48.8% |
| sector_ev_ebit | 1,641 | 30.2% | 1.016 | 0.650 | 1.670 | 51.6% |
| ev_ebit_10 | 1,479 | 27.2% | 0.526 | 0.302 | 0.902 | 21.4% |
| ev_ebit_12 | 1,546 | 28.4% | 0.648 | 0.381 | 1.072 | 28.3% |
| ev_ebit_15 | 1,615 | 29.7% | 0.840 | 0.494 | 1.391 | 39.9% |
| fcf_yield_sector | 2,579 | 47.4% | 1.042 | 0.593 | 1.767 | 52.8% |
| fcf_yield_ke | 2,455 | 45.1% | 0.832 | 0.402 | 1.617 | 44.1% |
| epv_95 | 3,104 | 57.1% | 0.627 | 0.350 | 1.074 | 29.0% |
| epv_ke | 3,097 | 56.9% | 0.629 | 0.335 | 1.150 | 31.2% |
| epv_ebit_ke | 1,383 | 25.4% | 0.451 | 0.258 | 0.767 | 17.1% |
| ddm_gordon | 1,502 | 27.6% | 0.569 | 0.296 | 1.030 | 26.2% |
| ddm_two_stage | 1,507 | 27.7% | 0.517 | 0.252 | 0.833 | 17.1% |
| div_yield_sector | 1,564 | 28.8% | 1.000 | 0.631 | 1.613 | 49.9% |
| residual_income_1stage | 2,037 | 37.5% | 1.364 | 0.590 | 2.857 | 59.7% |
| residual_income_faded | 3,227 | 59.3% | 0.570 | 0.302 | 1.000 | 25.0% |
| shareholder_yield_sector | 2,360 | 43.4% | 1.019 | 0.559 | 1.932 | 50.7% |
| shareholder_yield_cap | 2,280 | 41.9% | 0.616 | 0.306 | 1.105 | 28.2% |

Read this table in groups:

- **Relative multiples** (sector P/E, P/B, EV/EBIT, dividend yield, shareholder
  yield) centre near 1.0. They tell where a stock sits against peers, not what
  the whole sector is worth.
- **Absolute no-growth methods** (EPV at 9.5% or Ke, Graham Number, FCF yield
  capitalization, DDM, faded residual income) centre well below price: 0.52 to
  0.85. They leave out growth or use conservative assumptions. A low median
  does not prove the market is overvalued; it shows the assumption is strict.
- **One-stage residual income** centres at 1.36 and is the clearest outlier.
  It assumes today's ROE lasts forever. That explodes for high-ROE firms.
- **12x EBIT** centres at 0.65; 10x at 0.53; 15x at 0.84. Fixed multiples swing
  value by about 50% with no change in the business.

## Ensemble and agreement with benchmarks

The **core ensemble** takes the median and 25th percentile of 12 distinct
methods: sector P/E, sector P/B, sector EV/EBIT, EPV 9.5%, Graham Number,
Graham formula, Gordon DDM, sector FCF yield, 12x EV/EBIT, faded residual
income, sector shareholder yield and PEG 1.0. It needs at least 4 usable
values. The all-method ensemble uses all 22 methods and needs at least 5.

| Series | n | Median fair/price | 25th | 75th | % above price |
|---|---:|---:|---:|---:|---:|
| Core median ensemble | 3,129 | 0.845 | 0.508 | 1.276 | 39.9% |
| Core 25th percentile | 3,129 | 0.590 | 0.343 | 0.950 | 22.6% |
| All-method median | 3,215 | 0.793 | 0.471 | 1.247 | 37.9% |
| Scan Fair Value / price (benchmark) | 2,980 | 1.177 | 0.833 | 1.533 | 63.4% |
| Analyst target / price (benchmark) | 2,352 | 1.301 | 1.158 | 1.496 | 96.2% |

The core 25th percentile is about 28% below the core median at the median name
(median `p25 / median = 0.724`). So even inside one row, the conservative case
is far below the central case.

| Pair | n | Spearman | Within ±25% | Same side of price | Median A/B |
|---|---:|---:|---:|---:|---:|
| Core median vs scan Fair Value | 2,780 | 0.763 | 39.5% | 70.1% | 0.730 |
| Core median vs analyst target | 2,237 | 0.252 | 27.0% | 36.4% | 0.602 |
| Core 25th percentile vs scan Fair Value | 2,780 | 0.721 | 18.6% | 56.4% | 0.516 |
| All-method median vs scan Fair Value | 2,797 | 0.751 | 36.7% | 68.5% | 0.695 |
| Scan Fair Value vs analyst target | 2,347 | 0.443 | 58.2% | 67.1% | 0.921 |

Interpretation:

- Rank correlation between intrinsic methods and scan Fair Value is fairly
  high (0.76). They rank names similarly.
- The **level** is very different: the intrinsic ensemble is about 27% lower
  than scan Fair Value at the median. Only 39.5% agree within ±25%.
- Analyst targets and intrinsic methods barely agree on direction (36.4%).
  Analyst targets are above price for 96.2% of covered names; intrinsic
  methods are above price for 40% of names. The median analyst target is 30.1%
  above price. That is a known optimism gap, not evidence that either side is
  right.
- **Methods are not independent.** Spearman correlations show:
  - `epv_95` vs `fixed_pe_15` 1.00 (both are monotonic transforms of P/E);
  - `ev_ebit_10/12/15` 0.98-0.93 with each other;
  - `epv_95` vs `epv_ke` 0.97;
  - `ddm_gordon` vs `ddm_two_stage` 0.94;
  - `epv_95` vs `sector_pe` 0.90 with core median;
  - `graham_number` and `sector_pb` correlate 0.65 with core median.
  A 12-method median is less diversified than the count suggests.

## By sector

Percentages below use only rows where that series has a valid value. `core`
means the 12-method median ensemble. `scan FV` is the app's saved Fair Value.

| Sector | n | Core cov. | Core median | Core above price | Scan FV cov. | Scan FV median | Scan FV above price | Analyst median | Analyst above price |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Healthcare | 994 | 31.5% | 0.73 | 33.5% | 30.7% | 1.05 | 53.8% | 1.22 | 92.9% |
| Financial Services | 849 | 78.9% | 1.05 | 54.6% | 81.2% | 1.25 | 72.3% | 1.31 | 99.0% |
| Technology | 761 | 59.1% | 0.65 | 28.7% | 55.7% | 1.20 | 62.7% | 1.39 | 92.8% |
| Industrials | 660 | 64.7% | 0.68 | 30.9% | 62.0% | 1.03 | 53.3% | 1.30 | 97.2% |
| Consumer Cyclical | 499 | 70.7% | 0.87 | 41.1% | 71.3% | 1.25 | 72.8% | 1.30 | 98.6% |
| Other | 494 | 28.7% | 0.86 | 42.3% | 14.6% | 1.17 | 58.3% | 1.40 | 100.0% (n=1) |
| Communication Services | 245 | 52.7% | 0.91 | 43.4% | 51.4% | 1.43 | 71.4% | 1.27 | 91.9% |
| Consumer Defensive | 242 | 62.0% | 0.86 | 40.7% | 64.0% | 1.21 | 65.8% | 1.20 | 92.1% |
| Real Estate | 232 | 80.2% | 0.81 | 37.1% | 66.4% | 1.01 | 50.6% | 1.18 | 99.3% |
| Basic Materials | 208 | 56.7% | 0.89 | 43.2% | 50.0% | 1.03 | 52.9% | 1.38 | 100.0% |
| Energy | 170 | 72.4% | 0.98 | 47.2% | 71.2% | 1.29 | 72.7% | 1.48 | 98.1% |
| Utilities | 85 | 80.0% | 0.86 | 26.5% | 76.5% | 0.99 | 46.2% | 1.14 | 91.9% |

The gap between core median and scan Fair Value is largest in Technology
(0.65 vs 1.20), Communication Services (0.91 vs 1.43) and Consumer Cyclical
(0.87 vs 1.25). Intrinsic methods are lowest there because they do not capture
growth. Financial Services is the only sector where the core median is above
price; its method set leans on multiples and dividend/residual models.

## By cap tier

| Cap tier | n common corps | Core valid | Core coverage | Core median | Core % above price | Core 25th median | Core 25th % above price |
|---|---:|---:|---:|---:|---:|---:|---:|
| Large-Cap | 763 | 728 | 95.4% | 0.60 | 16.3% | 0.40 | 5.5% |
| Mid-Cap | 923 | 812 | 88.0% | 0.74 | 31.0% | 0.50 | 14.4% |
| Small-Cap | 3,553 | 1,582 | 44.5% | 1.06 | 55.2% | 0.77 | 34.6% |
| Unknown | 200 | 7 | 3.5% | 1.48 | 85.7% | 0.74 | 42.9% |

Large caps get low absolute values because they are the most expensive group
on cash earnings and because coverage is nearly complete. Small caps look
cheaper on these formulas, but 55.5% of small caps lack enough methods. The
"Unknown" cap tier has very low coverage (only 7 names with a core ensemble)
and extreme ratios (EPV median 3.01, Graham 6.71 in the industry/cap tables).
It is mostly tiny or data-poor names and should not be treated as a cheap list.

## Property, industry and business-model diagnostics

### Equity REITs

The generic scan methods read low for equity REITs:

| Industry | Sector P/E median ratio | Sector P/B median ratio | EPV 9.5% median ratio | Graham median ratio | Faded RI median ratio | DDM median ratio |
|---|---:|---:|---:|---:|---:|---:|
| REIT - Industrial | 0.79 | 0.56 | 0.38 | 0.62 | 0.42 | 0.46 |
| REIT - Retail | 0.91 | 0.62 | 0.44 | 0.65 | 0.58 | 0.60 |
| REIT - Residential | 1.08 | 0.60 | 0.52 | 0.69 | 0.52 | 0.62 |
| REIT - Specialty | 0.82 | 0.66 | 0.40 | 0.60 | 0.60 | 0.58 |
| REIT - Healthcare Facilities | 0.85 | 0.63 | 0.41 | 0.60 | 0.48 | 0.78 |
| REIT - Office | 1.04 | 1.39 | 0.50 | 0.69 | 0.68 | 0.54 |

Why: GAAP net income subtracts large depreciation and includes property sale
gains or losses. EPS is not the right earnings measure for a REIT. Raw book
equity is cost-based and far below property values. A REIT should use
FFO/AFFO multiples, implied cap rate and a cap-rate NAV. The sibling report
`tests_reits_financials.md` tests those methods (57 equity REITs, 7 mortgage
REITs). For example, Realty Income (O) gets a scan-wide core median fair value
of $36.74, while the REIT-specific median of five methods in the sibling report
is $60.61 on the same $58.26 price. Neither is truth; the method set changes
the answer.

### Mortgage REITs: clear systematic oddity

Mortgage REITs are lenders. They hold MBS and credit assets, use leverage, and
pay high dividends. Generic sector multiples from equity REITs are the wrong
benchmark.

| Metric (37 mortgage REITs) | Median ratio |
|---|---:|
| Core median ensemble | 1.79 (93.8% of valid names above price) |
| Sector median P/E | 2.68 |
| Sector median P/B | 2.12 |
| Graham Number | 2.08 |
| EPV 9.5% | 1.30 |
| Gordon DDM | 1.81 |
| Faded residual income | 1.49 |

Example: AGNC at $7.67 has P/E 383.5 (excluded by the 200x guard), P/B 1.01,
ROE 0.9% and dividend yield 18.8%. Generic DDM says $12.93; the core median
says $10.53. The better anchor is tangible book value and dividend coverage,
not sector P/E or DDM. This is a method-suitability failure, not 37 buys.

### Banks

Regional banks (297 rows) show:

| Method | Coverage | Median ratio |
|---|---:|---:|
| Sector P/E | 97.0% | 1.07 |
| Sector P/B | 99.3% | 1.04 |
| Faded residual income | 98.7% | 1.03 |
| One-stage residual income | 89.3% | 2.51 |
| Gordon DDM | 83.5% | 0.91 |
| Graham Number | 97.0% | 1.40 |
| Sector EV/EBIT | 0% | not available |

The one-stage model is far too high for banks with high ROE. The faded model
and P/B are close to price. EV/EBIT has no coverage for Financial Services.
Use P/TBV, ROTCE and a fading residual-income model; the sibling report does
that on 45 banks and finds different levels (for JPM, its faded residual
income is $169.60 vs $252.65 here for the 12-method core median; DDM is
$79.37 vs $139.16 here because of different growth assumptions).

### Insurers

One-stage residual income explodes: Life 3.36x, P&C 3.83x, Specialty 3.48x
median fair/price. Faded residual income is much lower: Life 1.03x, P&C 0.85x,
Specialty 1.16x. Insurance brokers get low sector P/B (0.29x) and sector P/E
(0.50x) because the median is pulled by insurers, not brokers. Combined ratio
is not a scan field. For insurers, use P/B against normalized ROE, excess-return
models, and reserve/combined-ratio data from filings.

### Utilities

Regulated electric utilities (34 rows):

- DDM median 1.13x price; EPV 9.5% 0.56x; Graham 0.78x; faded RI 0.59x.
- FCF/EV coverage is only 6% because utility capex makes FCF negative or
  missing for most names.
- Utilities should be valued from rate base, allowed ROE, rate-case lag and
  dividends. P/E and DDM can be cross-checks; FCF yield is often unusable.
- Renewable utilities have only 13 names and wild coverage (EPV 4.52x, sector
  P/E 8.05x, DDM coverage 15%). Do not use these medians as a group result.

### Energy: cyclical peak distortion

Oil & Gas Refining & Marketing (12 names) has sector P/E median ratio 2.24x,
EPV 2.02x, and one-stage RI 8.27x. Refiners' earnings swing with crack spreads;
trailing EPS at a cyclical peak or trough makes P/E and EPV misleading. Use
mid-cycle margins, normalized EBITDA/EV and replacement/reserve value.

### Technology, software and semiconductors

Software and semiconductors get very low absolute values:

- Software - Application: EPV 0.48x, Graham 0.50x, DDM 0.30x (DDM coverage
  8.4%). Software - Infrastructure: EPV 0.31x, Graham 0.42x.
- Semiconductors: EPV 0.28x, Graham 0.38x, faded RI 0.22x, sector P/E 0.61x.
- These are growth and intangible-heavy businesses. No-growth EPV and Graham
  formulas cannot capture growth; R&D capitalization and DCF with growth are
  needed. Conversely, sector P/E is near 1 by construction.

### Biotechnology and pre-revenue healthcare

Biotechnology (521 rows) has almost no usable earnings-based coverage:
sector P/E 15.4%, EPV 15.9%, Graham 12.9%, DDM 1.2%; only P/B (76.8%) covers
most names. Core median needs at least 4 methods and covers only 14.4% (75
names). For this group use cash runway, pipeline rNPV and probability of
success, not trailing EPS.

### Shell companies and "Other"

Shell Companies (156 rows) have core median ratio 0.232 and only 41% coverage;
these are shells and blank-check firms with tiny or negative earnings. "Other"
sector (494 rows) has only 14.6% scan Fair Value coverage and 0.2% analyst
coverage; it includes misclassified real estate (VICI is `Other / General`).
Do not pool these with operating companies.

## Liquid subset check

The liquid subset (`Price >= $1`, 20-day dollar volume >= $100k; 3,754 rows)
gives nearly the same medians as the whole common-corporation set:

| Method | All median | Liquid median |
|---|---:|---:|
| sector_pe | 0.982 | 0.958 |
| sector_pb | 0.976 | 0.882 |
| graham_number | 0.846 | 0.798 |
| epv_95 | 0.627 | 0.605 |
| ddm_gordon | 0.569 | 0.557 |
| residual_income_faded | 0.570 | 0.548 |
| residual_income_1stage | 1.364 | 1.296 |
| fcf_yield_sector | 1.042 | 1.030 |
| Core median ensemble | 0.845 | 0.818 |
| Scan Fair Value / price | 1.177 | 1.164 |

So penny and illiquid rows are not driving the main picture, though they
inflate coverage gaps and extreme ratios.

## Hand-worked arithmetic

All inputs are from the saved scan. Ke = 4.84% + beta x 5.0%.

### Microsoft (MSFT), Technology, price $424.21, beta 1.06, Ke 10.14%

- EPS = 424.21 / 22.1 = **$19.195**
- BVPS = 424.21 / 6.70 = **$63.315**
- EPV at 9.5% = 19.195 / 0.095 = **$202.05**
- Graham Number = sqrt(22.5 x 19.195 x 63.315) = **$165.36**
- Sector median P/E (Technology) = 23.1 -> 19.195 x 23.1 = **$443.41**
- Sector median P/B (Technology) = 2.55 -> 63.315 x 2.55 = **$161.45**
- DPS = 424.21 x 0.92% = $3.9027; sustainable growth capped at 5% ->
  3.9027 x 1.05 / (0.1014 - 0.05) = **$79.73**
- Core median of 11 usable methods = **$202.05** (0.476x price). Scan Fair
  Value = $404.56 (0.954x price). Analyst target = $634.70 (1.496x price).

The wide range ($80 to $635) is the point: growth and multiple choice dominate
the output.

### Realty Income (O), Real Estate / REIT - Retail, price $58.26, beta 0.62, Ke 7.94%

- EPS = 58.26 / 39.9 = **$1.460**
- BVPS = 58.26 / 1.40 = **$41.614**
- EPV at 9.5% = 1.460 / 0.095 = **$15.37**
- Graham Number = sqrt(22.5 x 1.460 x 41.614) = **$36.98**
- Sector median P/E (Real Estate) = 21.75 -> **$31.76**
- Sector median P/B (Real Estate) = 1.07 -> **$44.53**
- DPS = 58.26 x 5.65% = $3.2917; payout 222% -> retention 0 -> g = 0 ->
  3.2917 / 0.0794 = **$41.46**
- Core median of 10 usable methods = **$36.74** (0.631x price). Scan Fair
  Value = $33.63 (0.577x price). Analyst target = $63.82 (1.095x price).
  Sibling REIT-specific median = $60.61. Generic methods and REIT methods
  disagree sharply.

### JPMorgan Chase (JPM), Financial Services / Banks - Diversified, price $290.07, beta 1.03, Ke 9.99%

- EPS = 290.07 / 12.3 = **$23.583**
- BVPS = 290.07 / 2.19 = **$132.452**
- EPV at 9.5% = 23.583 / 0.095 = **$248.24**
- Graham Number = sqrt(22.5 x 23.583 x 132.452) = **$265.11**
- Sector median P/E (Financial Services) = 10.9 -> **$257.05**
- Sector median P/B (Financial Services) = 1.11 -> **$147.02**
- DPS = 290.07 x 2.28% = $6.614; g = 5% -> 6.614 x 1.05 / (0.0999 - 0.05)
  = **$139.16**
- Core median of 10 usable methods = **$252.65** (0.871x price). Scan Fair
  Value = $325.33 (1.122x price). Analyst target = $372.92 (1.286x price).

EV/EBIT is blank for JPM. A bank needs equity-based models; P/B and earnings
multiples are rough cross-checks.

## What this test does not show

1. **It is not an accuracy test.** It compares methods with price, not with
   realized value or future returns. Price can be wrong. No method is proven
   right by being close to price.
2. **It is one cross-section.** The scan is one saved snapshot. It cannot show
   whether a method predicts returns. That is `tests_backtest.md` (panel and
   point-in-time pilot), which found no method that cleared multiple-testing.
3. **Inputs are TTM or latest saved values.** Growth, payout, ROE and beta are
   stale or noisy. `5Y EPS Growth Est %` is a constant and is not used.
4. **Many methods are correlated clones.** EPV at 9.5%, fixed 15x EPS and
   sector P/E are monotonic transforms of earnings yield. Fixed EV/EBIT
   multiples are scaled versions of the same EBIT number. The ensemble is not
   12 independent votes.
5. **Guards change the sample.** Ratios below 0.05 or above 20 are excluded.
   This drops between 5 and 393 rows per method depending on the method. The
   excluded names are mostly near-zero denominators or extreme losses.
6. **No sector-appropriate models.** The scan has no FFO/AFFO/NAV, no
   maintenance capex, no D&A, no reserve data, no embedded value, no NCAV, and
   no segment data. Those are tested in `tests_reits_financials.md` and the
   other research reports.
7. **Scan labels have gaps.** VICI is in `Other / General`; Real Estate
   includes both equity and mortgage REITs; Financial Services includes
   shell-like and non-bank firms. Industry-level tables have small groups
   (e.g. 12 refiners, 13 renewable utilities).

## Files

- `scratch/fv_scan_methods.py` — script; supports `--check`.
- `reports/fair_value_research/scan_methods.csv` — per-company inputs,
  method fair values, ratios and ensemble.
- `scan_summary.csv` — all 22 methods, coverage and fair/price distribution.
- `scan_summary_liquid.csv` — same on the liquid subset.
- `scan_by_sector.csv`, `scan_by_industry.csv`, `scan_by_cap.csv` — group
  coverage and ratios.
- `scan_correlation.csv` — Spearman rank correlation matrix.
- `scan_ensemble.csv`, `scan_ensemble_agreement.csv`,
  `scan_liquid_ensemble.csv` — ensemble and benchmark agreement.
- `scan_hand_checks.csv` — MSFT, O and JPM arithmetic.
- `scan_meta.json` — counts, guards and assumptions.

Reproduce:

```bash
.venv/bin/python scratch/fv_scan_methods.py --check
.venv/bin/python scratch/fv_scan_methods.py
```
