# Fair-value methods for nonfinancial, non-REIT stocks

Date: 2026-12-18. Research only. No app, score, weight, rank, buy-zone rule,
frozen report or 2010-2025 panel was changed.

Script: `scratch/fv_stock_methods.py`. Self-check: `.venv/bin/python
scratch/fv_stock_methods.py --check`.

## Bottom line

- **No single fair-value method covers the market.** Best coverage is sector
  EV/EBITDA (63.3%), residual income 10y fade (61.8%), DCF current FCF (59.7%),
  sector P/E on current EPS (58.7%) and Greenwald EPV growth-capex (58.2%).
  Graham Number covers 50.9%; DDM 40.9%; R&D-adjusted DCF 31.9%; NCAV 16.8%.
- **The methods disagree widely.** For the **754** companies with at least five
  usable methods, the median value/price ratio is **0.652**, only **28.1%**
  have a median value above price, and the median high/low range is **1.82x**
  the central value. A single point fair value hides large model risk.
- **Conservative no-growth models sit far below price.** Median value/price is
  0.263 for DDM, 0.366 for faded residual income, 0.420 for EPV with D&A as
  maintenance capex, 0.493 for Graham Number and 0.555 for Greenwald EPV.
  DCF methods centre around 0.95-1.08; sector EV/EBITDA is 1.026. This shows
  how much of price depends on growth, multiple or discount-rate assumptions.
- **The app's Fair Value is more generous than this facts-based ensemble.** On
  728 common rows, the median ratio of ensemble to scan Fair Value is
  **0.633**, only **25.5%** agree within ±25%, and rank correlation is
  **0.848**. The scan Fair Value is above price for **57.0%** of those rows;
  the ensemble says **27.5%**.
- **Do not treat “close to price” as accuracy.** Price is not truth. This is a
  coverage, agreement and sanity-check test on one cross-section.

## Sample and data

| Item | Value |
|---|---:|
| Common nonfinancial, non-REIT rows in scan | 4,359 |
| After one row per CIK (largest market cap kept) | 4,200 |
| Companies with usable facts history and clean sector | **1,243** |
| Share of common nonfinancial rows | 28.5% |

Sector mix: Technology 235, Healthcare 233, Industrials 200, Consumer Cyclical
177, Consumer Defensive 94, Communication Services 79, Basic Materials 66,
Other 61, Energy 54, Utilities 44.

Inputs: scan price, shares, beta, risk-free rate, sector, scan Fair Value and
multiples; annual SEC XBRL facts from `cache/facts_<CIK>.json` (latest fiscal
year, mostly FY2025/FY2026; up to 5 years for averages). REITs and financials
are excluded. **19 tickers** that were misclassified as nonfinancial by the
scan (finance, REIT, preferred) were removed using `fv_sic_map.csv` (SIC
codes) plus Yahoo split history. See `stock_excluded_tickers.csv`.

## Inputs and formulas

Let `S` = shares, `P` = price, `RF` = scan risk-free rate, `ERP` = 5.0%,
`Ke = RF + beta x ERP`, terminal growth 2.5%.

- **WACC:** `E/V x Ke + D/V x Kd x (1 - tax)`, debt from XBRL tags, `Kd` =
  interest / debt clipped 0-25% (5% fallback), WACC clipped 5.5-18%. Operating
  leases are not added to debt. Net debt includes preferred stock.
- **Tax:** 5-year average tax / pretax income, clipped 0-50% (21% fallback).
- **Growth:** 5-year revenue CAGR clipped -5% to +15%, scan 3Y revenue growth
  fallback. The scan `5Y EPS Growth Est %` is 12.2 for all rows and was not
  used.

Methods tested (24):

1. **Greenwald EPV:** 5-year average EBIT margin x latest revenue; NOPAT =
   EBIT x (1 - tax); adjusted earnings = NOPAT + 5y average D&A - maintenance
   capex; maintenance capex = 5y average capex x (1 - clipped revenue/asset
   growth); equity value = adjusted earnings / WACC - net debt per share.
   Variants: all capex as maintenance; D&A as maintenance; fixed 9.5%; trough
   EBIT margin.
2. **DCF:** operating cash flow - capex plus after-tax interest (FCFF proxy),
   five-year forecast and 2.5% perpetuity at WACC, minus net debt. Variants:
   current FCFF, 5y average FCFF, 10-year fade. The sector FCF yield check
   uses raw operating cash flow - capex.
3. **Owner-earnings DCF:** `OE = net income + D&A - maintenance capex - working
   capital change`, discounted at Ke for five years, no net-debt subtraction.
4. **Reverse DCF:** solve 10-year fade growth so DCF value equals current EV.
5. **Residual income:** single-stage on 5y average ROE; 10-year fade to Ke,
   payout from scan (40% fallback), book grows with retained earnings. ROE is
   clipped to ±50% (`roe_capped`) to stop tiny-equity outliers.
6. **R&D DCF:** amortisation proxy = average R&D over up to 5 years; adjusted
   FCFF = FCFF + (current R&D - amortisation) x (1 - tax); rerun 5y DCF.
7. **Graham Number:** `sqrt(22.5 x EPS x BVPS)`.
8. **Graham formula:** `EPS x (8.5 + 2g) x 4.4 / Y`, g 0-15%, Y = RF + 1 pp.
9. **NCAV per share:** current assets - total liabilities - preferred.
10. **Sector P/E:** sector median P/E x current EPS or 5y average EPS.
11. **Sector EV/EBIT:** sector median EV/EBIT x EBIT, minus net debt.
12. **Sector EV/EBITDA:** sample median EV/EBITDA x EBITDA, minus net debt.
13. **Sector FCF yield:** sector median FCF/EV capitalises 5y average FCF,
    minus net debt.
14. **PEG = 1:** 5y average EPS x growth% when growth > 2%.
15. **Acquirer proxy:** 12 x EBIT minus net debt.
16. **DDM:** Gordon and H-model; DPS from XBRL, scan yield x price fallback.
17. **Ensemble:** median of 11 usable methods (EPV growth-capex, EPV all-capex,
    DCF 5y avg FCF, faded RI, Graham Number, sector P/E avg EPS, sector EV/EBIT,
    sector EV/EBITDA, sector FCF yield, H-model DDM, R&D DCF). Needs at least
    3 methods; the “at least 5” subset has 754 firms.

## Coverage and value/price results

| Method | n | Coverage | Median FV/price | 25th | 75th | % above price | % below half price |
|---|---:|---:|---:|---:|---:|---:|---:|
| Greenwald EPV (growth-capex, WACC) | 723 | 58.2% | 0.555 | 0.313 | 1.100 | 27.4 | 45.9 |
| Greenwald EPV (capex all maintenance, WACC) | 681 | 54.8% | 0.451 | 0.258 | 0.936 | 22.9 | 54.0 |
| Greenwald EPV (D&A = maintenance capex, WACC) | 691 | 55.6% | 0.420 | 0.240 | 0.827 | 19.1 | 58.2 |
| EPV (capex all maintenance, fixed 9.5%) | 656 | 52.8% | 0.381 | 0.228 | 0.656 | 14.9 | 64.9 |
| Greenwald EPV (5y trough margin) | 516 | 41.5% | 0.337 | 0.182 | 0.622 | 13.6 | 67.2 |
| DCF 5y + terminal (current FCF) | 742 | 59.7% | 1.079 | 0.514 | 2.398 | 53.1 | 24.1 |
| DCF 5y + terminal (5y avg FCF) | 733 | 59.0% | 0.949 | 0.446 | 1.995 | 47.6 | 29.7 |
| DCF 10y fade + terminal | 742 | 59.7% | 1.075 | 0.514 | 2.386 | 53.2 | 24.3 |
| Owner-earnings DCF 5y | 701 | 56.4% | 1.002 | 0.482 | 2.078 | 50.1 | 26.0 |
| Residual income (single stage) | 759 | 61.1% | 0.653 | 0.306 | 1.406 | 33.6 | 40.8 |
| Residual income (10y fade) | 768 | 61.8% | 0.366 | 0.188 | 0.640 | 11.7 | 65.9 |
| Graham Number | 633 | 50.9% | 0.493 | 0.312 | 0.796 | 16.0 | 50.9 |
| Graham formula (8.5+2g) | 730 | 58.7% | 0.655 | 0.284 | 1.211 | 31.0 | 40.3 |
| Net-net / NCAV per share | 209 | 16.8% | 0.098 | 0.034 | 0.249 | 7.2 | 86.1 |
| Sector median P/E x 5y avg EPS | 720 | 57.9% | 0.703 | 0.395 | 1.163 | 31.4 | 33.3 |
| Sector median P/E x current EPS | 730 | 58.7% | 0.755 | 0.485 | 1.147 | 31.6 | 27.3 |
| Sector median EV/EBIT x EBIT | 721 | 58.0% | 0.909 | 0.555 | 1.373 | 42.6 | 22.3 |
| Sector median EV/EBITDA x EBITDA | 787 | 63.3% | 1.026 | 0.642 | 1.693 | 51.8 | 16.1 |
| Sector median FCF yield value | 676 | 54.4% | 0.840 | 0.480 | 1.385 | 41.3 | 26.3 |
| PEG=1 value | 516 | 41.5% | 0.241 | 0.140 | 0.429 | 6.2 | 80.6 |
| 12x EBIT (Acquirer proxy) | 700 | 56.3% | 0.552 | 0.338 | 0.926 | 21.3 | 44.4 |
| Gordon DDM | 509 | 40.9% | 0.263 | 0.123 | 0.614 | 10.4 | 68.0 |
| H-model / two-stage DDM | 509 | 40.9% | 0.263 | 0.131 | 0.636 | 11.4 | 68.2 |
| DCF with R&D capitalised | 396 | 31.9% | 1.006 | 0.475 | 1.880 | 50.3 | 27.3 |

Note: NOPAT + D&A - maintenance capex must be positive for EPV; capex-heavy
firms drop out. Sector EV/EBITDA is built from the same sample, so its median
is 1.0 by construction. Negative or tiny book values drop out of Graham and
NCAV.

## Ensemble and hand checks

- 1,243 firms; 754 have at least 5 usable methods; maximum is 11.
- Median ensemble value/price **0.652**; 28.1% above price; 27.5% on the scan
  comparison set; median range width **1.82x**.
- Ensemble vs scan: n 728, median ratio **0.633**, Spearman **0.848**, within
  ±25% **25.5%**, scan above price **57.0%**.
- BBY: EPV $66.79, 5y FCF DCF $61.91, owner DCF $24.28, scan $120.83, price
  $92.92.
- AAPL: EPV $89.40, 5y FCF DCF $142.13, R&D DCF $152.50, scan $225.08, price
  $324.67.
- CAT: EPV $145.76, owner DCF $211.24, ensemble median $204.78, scan $434.72,
  price $539.50.

## What failed and was fixed

- **Preferred stock** was left inside common equity. Now common equity excludes
  preferred using carrying value, else liquidation preference; net debt adds
  preferred where the XBRL tags allow. JPM common BVPS is $128.93.
- **Share scaling bug** in a preferred helper was removed.
- **FCFF DCF** now adds back after-tax interest; missing interest tags stay
  zero, which understates value for those levered firms (disclosed limit).
- **Owner earnings** use maintenance capex and consecutive-year working capital
  changes, discount at Ke and do not subtract net debt.
- **Residual income** caps ROE at ±50%; payout is clipped.
- **R&D amortisation** uses the sum/5 proxy, not a mis-scaled add-back.
- **Misclassification:** 19 finance/REIT/preferred tickers removed with the SIC
  map and split history; `NA` ticker is kept.
- Self-check covers payout, fade endpoint, maintenance capex, preferred
  fallback, ROE cap and saved hand values.

## Limits

- Latest annual facts, not trailing twelve months; up to one year stale.
- Not point-in-time: restatements can leak into prior years.
- No sum-of-parts, rate base, embedded value, pipeline rNPV or replacement cost.
- Operating leases not in debt; minority interest and preferred tags are
  incomplete for some firms.
- One cross-section; no forward-return test here.
- Full results: `stock_methods.csv`; stats: `stock_summary.csv` and
  `stock_key_stats.json`.
