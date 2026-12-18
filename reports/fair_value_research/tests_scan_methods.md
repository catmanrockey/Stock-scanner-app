# Scan-wide fair-value method tests

Date: 2026-12-18. Research only. This file does not change the app, the scanner
score, any weight, rank, buy-zone rule, frozen report, or the 2010-2025 panels.
See `reports/decisions.md`.

Script: `scratch/fv_scan_methods.py`. Self-check: `.venv/bin/python
scratch/fv_scan_methods.py --check`.

## Bottom line

- **22 fair-value methods** were tested on **5,439 common corporations** in
  `data/whole_market_scan.csv.gz` (6,536 rows), plus a **3,754-name liquid
  subset**. EV/EBITDA cannot be built from the scan columns: the scan has no
  D&A or EBITDA.
- **Generic fair-value methods do not give one answer.** The median fair/price
  ratio ranges from 0.45 (rough EBIT EPV) to 1.35 (one-stage residual income).
  The core median ensemble is **0.845x price** (39.9% of names have fair value
  above price). The conservative 25th-percentile ensemble is **0.590x price**.
  The scan's own `Fair Value` is **1.177x price** (median premium 17.7%; 63.4%
  of names above price). Analyst target is **1.301x price** (median premium
  30.1%; 96.2% above price). These are benchmarks, not truth.
- **The intrinsic ensemble and analyst targets disagree on direction.** Core
  median vs scan Fair Value has Spearman **0.763**, agrees on side of price
  **70.1%** of the time, and is within ±25% for **39.4%**. Core median vs
  analyst target has Spearman **0.252** and agrees on direction **36.4%**.
  Scan Fair Value vs analyst target is **0.443** Spearman and **58.2%** within
  ±25%.
- **Coverage is the first problem.** Sector P/E covers 56.8% of common
  corporations; sector P/B 76.6%; simple EPV 57.1%; Graham Number 52.3%;
  EV/EBIT methods 25-30%; DDM 27.6%.
- **Asset type changes the result.** Equity REITs get low generic EPV, Graham
  and DDM values because the scan uses GAAP EPS. Mortgage REITs go the other
  way: generic sector P/E, P/B and Graham values are 2.1-2.7x price because
  they are lenders. One-stage residual income explodes for banks and insurers.
- **The 5Y EPS Growth Est % column is unusable.** It is the constant 12.2 for
  all 6,065 filled rows. It was not used. Growth methods use one-year EPS
  growth, 3-year revenue growth, or payout-based sustainable growth.
- **This is not an accuracy test.** Price is not fair value. Forward returns
  are tested in `tests_backtest.md`.

## Scope, data and guards

`data/whole_market_scan.csv.gz` has 6,536 rows. Kept `Entity Type` =
`Corporation` and `Price > 0`: **5,439 rows**. The liquid subset is
`Price >= $1` and `Avg $ Vol 20D >= $100,000`: **3,754 rows**.

Input definitions and guards:

| Input | Definition | Guard |
|---|---|---|
| EPS | `Price / P/E` | `0 < P/E <= 200` |
| BVPS | `Price / P/B` | `0 < P/B <= 100` |
| EV per share | `Price - Net Cash / Sh` | net cash within ±10x price; EV > 0 |
| EBIT per share | `EV per share / (EV / EBIT)` | `0 < EV/EBIT <= 100` |
| FCF per share | `(FCF/EV % / 100) x EV per share` | `0 < FCF/EV % <= 50` |
| Ke | `RF% + beta x 5%` | RF 4.84% in scan; beta clipped 0.2-3.0, else 1.0; median Ke 9.84% |
| Dividend yield | scan `Div Yield % / 100` | `0 < yield <= 30%` |
| Payout | scan `Payout % / 100` | 0-300%; above 100% means zero retention; missing uses 40% payout |
| Sustainable growth | `ROE x (1 - payout)` | clipped 0-8%; Gordon DDM capped 5%; two-stage first 5 years capped 10% |

- **Sector medians** are medians of the cleaned multiple among common
  corporations in the same sector; a sector needs at least 5 valid names. All
  12 sectors passed for P/E; Financial Services has no EV/EBIT median.
- **Fair-value guard:** a method is kept only when fair value is positive and
  `0.05 <= fair value / price <= 20`. Excluded counts range from 5 (sector
  dividend yield) to 393 (faded residual income); see `scan_meta.json`.
- **Analyst Target and scan Fair Value are benchmarks only.**
- **No 5Y growth estimate:** `5Y EPS Growth Est %` is constant 12.2.

## The 22 methods

| Method | Formula |
|---|---|
| `sector_pe` | EPS x sector median P/E |
| `fixed_pe_15` | EPS x 15 |
| `peg_1` | EPS x growth% (PEG = 1); EPS growth else 3Y revenue growth |
| `graham_number` | `sqrt(22.5 x EPS x BVPS)` |
| `graham_formula` | `EPS x (8.5 + 2g) x 4.4 / Y`; g 0-15%, Y = RF + 1 pp, floor 4.4 |
| `sector_pb` | BVPS x sector median P/B |
| `sector_ev_ebit` | EBIT/share x sector median EV/EBIT + net cash/share |
| `ev_ebit_10/12/15` | EBIT/share x 10, 12 or 15 + net cash/share |
| `fcf_yield_sector` | FCF/share / sector median FCF/EV yield + net cash/share |
| `fcf_yield_ke` | FCF/share / (Ke - 2.5%) + net cash/share |
| `epv_95` | EPS / 9.5% |
| `epv_ke` | EPS / Ke |
| `epv_ebit_ke` | EBIT/share x (1 - 21%) / Ke + net cash/share |
| `ddm_gordon` | DPS x (1 + g) / (Ke - g); g capped 5%; needs Ke - g >= 1 pp |
| `ddm_two_stage` | 5 explicit years at g1 (capped 10%), then 2.5% forever |
| `div_yield_sector` | DPS / sector median dividend yield |
| `residual_income_1stage` | BVPS x (ROE - g) / (Ke - g); g capped at min(8%, Ke - 1.5 pp) |
| `residual_income_faded` | BVPS + PV of 10 years of residual income; ROE fades to Ke by year 10 |
| `shareholder_yield_sector` | Price x shareholder yield / sector median shareholder yield |
| `shareholder_yield_cap` | Price x shareholder yield / (Ke - 2.5%) |

**Not available from the scan:** exact Greenwald EPV, owner earnings, FCF DCF,
EV/EBITDA, FFO/AFFO/NAV, NCAV, R&D capitalisation, sum-of-parts, reserve NAV
and embedded value.

## Headline results: coverage and fair/price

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
| ddm_gordon | 1,502 | 27.6% | 0.564 | 0.294 | 1.026 | 26.0% |
| ddm_two_stage | 1,507 | 27.7% | 0.516 | 0.252 | 0.832 | 17.0% |
| div_yield_sector | 1,564 | 28.8% | 1.000 | 0.631 | 1.613 | 49.9% |
| residual_income_1stage | 2,046 | 37.6% | 1.354 | 0.590 | 2.840 | 59.5% |
| residual_income_faded | 3,219 | 59.2% | 0.570 | 0.302 | 1.000 | 25.0% |
| shareholder_yield_sector | 2,360 | 43.4% | 1.019 | 0.559 | 1.932 | 50.7% |
| shareholder_yield_cap | 2,280 | 41.9% | 0.616 | 0.306 | 1.105 | 28.2% |

Relative multiples centre near 1.0 by construction. Absolute no-growth methods
centre well below price because they leave out growth or use strict
assumptions. One-stage residual income is the clearest outlier: it assumes
today's ROE lasts forever.

## Ensemble and agreement with benchmarks

The **core ensemble** takes the median and 25th percentile of 12 methods:
sector P/E, sector P/B, sector EV/EBIT, EPV 9.5%, Graham Number, Graham
formula, Gordon DDM, sector FCF yield, 12x EV/EBIT, faded residual income,
sector shareholder yield and PEG 1.0. It needs at least 4 usable values. The
all-method ensemble uses all 22 methods and needs at least 5.

| Series | n | Median fair/price | 25th | 75th | % above price |
|---|---:|---:|---:|---:|---:|
| Core median ensemble | 3,128 | 0.845 | 0.508 | 1.276 | 39.9% |
| Core 25th percentile | 3,128 | 0.590 | 0.343 | 0.950 | 22.6% |
| All-method median | 3,214 | 0.792 | 0.470 | 1.247 | 37.9% |
| Scan Fair Value / price (benchmark) | 2,980 | 1.177 | 0.833 | 1.533 | 63.4% |
| Analyst target / price (benchmark) | 2,352 | 1.301 | 1.158 | 1.496 | 96.2% |

| Pair | n | Spearman | Within ±25% | Same side of price | Median a/b |
|---|---:|---:|---:|---:|---:|
| core median vs scan Fair Value | 2,780 | 0.763 | 39.4% | 70.1% | 0.730 |
| core median vs analyst target | 2,237 | 0.252 | 27.0% | 36.4% | 0.602 |
| core p25 vs scan Fair Value | 2,780 | 0.722 | 18.6% | 56.4% | 0.517 |
| all median vs scan Fair Value | 2,797 | 0.751 | 36.8% | 68.5% | 0.695 |
| scan Fair Value vs analyst target | 2,347 | 0.443 | 58.2% | 67.1% | 0.921 |

By asset class, one-stage residual income is far above price for banks and
insurers. Mortgage REITs have high generic multiples because the models treat
a lender like an operating company. Equity REITs and utilities have low
coverage for FCF and EPV methods.

## What failed and was fixed

- The payout guard originally let payout above 100% create negative retention.
  Payout >= 300% now means zero retention; payout 0-300% is allowed and
  clipped for sustainable growth. The core ensemble ratio changed slightly
  after this fix; all current numbers are in the table above.
- The ticker column dropped a literal `NA` ticker; it is restored.
- `--check` verifies hand calculations for DDM, EPV, residual income, Graham,
  payout and ensemble agreement, plus the constant 5Y growth field.

## Limits

- One current cross-section; no forward returns and no point-in-time inputs.
- Scan inputs are rounded and some fields are missing. The scan has no D&A,
  capex, leases or segment data.
- Sector medians are relative benchmarks and depend on the sector sample.
- Full per-row results are in `scan_methods.csv`; metadata in `scan_meta.json`.
