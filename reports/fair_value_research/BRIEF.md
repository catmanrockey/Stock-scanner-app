# Fair-value research brief (started 2026-12-18)

## User request

Research the best ways to find fair value for each type of investment
(common stock, REIT, bank, insurer, utility, cyclical, growth/intangibles,
holding company, fund, distressed, etc.). Look at every big firm, successful
investor, relevant college study, and math/quant source, including
unconventional places. Then test all the fair-value methods found. Keep going
until the user messages in the morning.

## Freeze and safety rules

- Do NOT change frozen signals, weights, scores, ranks, buy-zone tests, frozen
  reports, or the 2010-2025 panels. See `reports/decisions.md`.
- This is research only. Do not edit the app, scanner score engine, or existing
  reports. Write only inside `reports/fair_value_research/` and
  `scratch/fv_*`.
- Use saved data (SEC XBRL facts cache, `data/whole_market_scan.csv.gz`,
  `data/panel.csv`, price caches) and public web sources.
- Do not put API keys or secrets in files or chat.
- Use `.venv/bin/python`. Never run `pip install` or change dependencies.
- Check results. Say when a method could not be tested and why.

## Data available

- `data/whole_market_scan.csv.gz`: 6,536 current rows, 131 columns. Has Price,
  Fair Value, Safe Buy, Analyst Target, P/E, P/B, EV/EBIT, FCF/EV%, ROE%, ROIC
  Spread%, GP/Assets%, Accruals%, Altman Z, Debt/Equity, 52W range, sector,
  industry, cap tier, risk-free rate, gates, data-quality columns. 2,049 rows
  have a matching SEC facts cache file.
- `cache/facts_<CIK>.json`: 1,814 SEC XBRL company-facts files (5.1 GB cache
  includes prices). Each has `facts.us-gaap` and `facts.dei` with annual and
  quarterly values, accession numbers, `filed` dates, form types.
- `data/panel.csv`: 6,824 S&P 500 company-years, 664 tickers, 2010-2025, with
  `fwd` (1-year forward return) and factor fields (bm, ey, fscore, accruals,
  gpa, peg, sy, roic, fcf_a, cfo_a, ohlson, altman, etc.).
- `data/panel_mid.csv` (2,700 rows, 472 mid-caps) and
  `data/panel_sp600.csv` (3,265 rows, 414 small-caps) have the same core fields.
- `cache/daily_*.csv` and `cache/tiingo2_*.csv`: daily close histories for
  ~1,766 tickers. `data/wide_prices.parquet`: ~2 years of daily prices for
  6,269 tickers.
- Existing reports to read first: `reports/decisions.md`,
  `reports/buyzone_research/academic_evidence.md`,
  `reports/investor_methods.md`, `reports/factor_lab.md`,
  `reports/buyzone_research/data_inventory.md`.

## Output rules

- Simple English. Short active sentences. Explain jargon.
- Every method: name, origin/source, exact formula, best asset types, data
  needed, strengths, known failure modes, and evidence.
- Every test: sample, period, exact rule, result with numbers, limitations.
- Cite URLs for web claims. Mark unverified claims.
- Separate what is proven by data from what is opinion or a reported record.
