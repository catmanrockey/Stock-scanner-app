# One view of the fundamentals

`annual_facts(cik, fiscal_year, asof)` returns the fields build_panel needs,
plus the source of each field. Sources, in order: Hugging Face ZipLime facts,
SEC companyfacts, SEC frames. A field is taken from the first source that has
it, so the three are used together and nothing is switched off.

A company-year that no source covers at all is then read from the SEC
quarterly data sets (`cache/dera_annual.csv`, built by `tools/dera_build.py`).
Those values carry the marker `dera(unverified)`: that reader is right on 79%
of values only, because the data sets lose the XBRL context.

Two rules: a fact is used only when it was filed on or before `asof`, and the
balance sheet and the income statement must share one period end.

## Traps found while testing

- **A ticker is not a company.** SEC's current ticker file maps XOM to CIK
  2115436, ExxonMobil Holdings Corp, a 2026 reorganisation. Exxon's history is
  under CIK 34088. A CIK taken from today's ticker file can have no history at
  all, so a membership row must keep the CIK of its own era.
- **Shares are not a balance sheet item.** The share count is dated at the
  filing's cover date, not the fiscal year end, so it is never called a mixed
  period.

## What the pairing rule changes

Each test company is read at its own year end: Apple at 30 September, Microsoft
at 30 June, Coca-Cola at 31 December. The current panel pairs a December
balance sheet with the nearest calendar-year income statement, which is the
1.54-point gap measured in reports/lookahead.md. This layer cannot produce that
mix: a fact whose period end differs from the year end is either dropped or
labelled `:mixed`, so the count of mixed fields is visible instead of assumed.

hf_slim.parquet: found
frames cache: found

| Company | Year | Source of assets | Source of revenue | Period end | Fields filled |
|---|---|---|---|---|---|
| KO | 2023 | hf | hf | 2023-12-31 | 22 of 22 |
| XOM | 2023 | hf | hf | 2023-12-31 | 20 of 22 |
| AAPL | 2023 | hf | hf | 2023-09-30 | 22 of 22 |
| MSFT (June year end) | 2023 | hf | hf | 2023-06-30 | 22 of 22 |
