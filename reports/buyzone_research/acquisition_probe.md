# Tiingo 20-year price-history acquisition probe

Research only, 2026-12-16. No app, score, rank, bucket, buy-zone test, panel or existing report changed. No key was printed or written.

Script: `scratch/buyzone_acquisition_probe.py`

## Question

Can the existing `TIINGO_API_KEY` fetch daily adjusted-close history back to at
least 2005 for a small sample of old, acquired and delisted tickers?

## Method

- One request per ticker to `https://api.tiingo.com/tiingo/daily/{ticker}/prices`
  with `startDate=2005-01-01`.
- Five tickers: AAPL, GE, WBA, RAD, XLNX.
- The key was read from the environment and sent in the `Authorization` header.
  It was not printed or saved.
- No raw price rows were saved. The script only reports row counts and date
  ranges. It does not bulk-download.
- This probe did not update the app's Tiingo request counters in `cache/`; it
  used five calls outside those counters.

## Results

| Ticker | API status | Rows | First date | Last date | Span (years) | Has adjClose | Saved `tiingo2_*.csv` |
|---|---|---:|---|---|---:|---|---|
| AAPL | OK | 5,524 | 2005-01-03 | 2026-12-16 | 21.95 | Yes | 2010-01-04 to 2026-12-11, 4,262 rows |
| GE | OK | 5,524 | 2005-01-03 | 2026-12-16 | 21.95 | Yes | 2010-01-04 to 2026-12-11, 4,262 rows |
| WBA | OK | 5,197 | 2005-01-03 | 2025-08-28 | 20.65 | Yes | 2010-01-04 to 2025-08-28, 3,938 rows |
| RAD | Empty or error payload | 0 | — | — | 0.00 | No | No saved file |
| XLNX | OK | 4,310 | 2005-01-03 | 2022-02-14 | 17.11 | Yes | 2010-01-04 to 2022-02-14, 3,051 rows |

## What this shows

1. **The existing Tiingo key can return history before 2010.** AAPL, GE, WBA and
   XLNX all returned data starting 2005-01-03. The saved `tiingo2_*.csv` files
   start in 2010 because the existing prefetch used `--start 2010-01-01`, not
   because Tiingo lacks older data.
2. **Acquired names can still return history.** XLNX ends 2022-02-14 and WBA
   ends 2025-08-28, consistent with their acquisition dates. Tiingo returned
   their older history.
3. **Not every delisted ticker works.** RAD returned an empty/error payload.
   The probe did not test alternate ticker mappings or permanent identifiers.
   A 20-year study still needs a delisted-name mapping and a coverage check.
4. **The sample is small.** Five tickers cannot prove coverage for the full
   universe. They do show that the saved 2010 start is a fetch setting, not a
   vendor limit for these names.

## Limits and cost

- Tiingo free plan limits, from the existing project notes and code:
  **50 requests an hour, 1,000 a day, and 500 different symbols a month**.
- This probe used **5 requests** and no bulk download.
- The app's saved `tiingo2_*.csv` files cover 475 tickers. Refetching those from
  2005 would be about 475 requests, which is close to the monthly symbol cap and
  would take several hours under the hourly cap. It would still cover only those
  475 names, not the full 20-year universe.
- The API returned `adjClose` for all four successful names. The probe did not
  check `close`, `splitFactor`, volume or corporate actions in detail.
- RAD's failure may be a ticker-mapping issue, a vendor coverage gap, or a
  delisted-symbol restriction. It needs a separate check before relying on
  Tiingo for bankrupt/delisted names.

## Recommendation

- Use the existing Tiingo key to extend the 475 saved names back to 2005 if a
  2010-2025 study is not enough. Do it in small batches and respect the hourly,
  daily and monthly caps.
- Do not treat that as a full 20-year survivorship-free dataset. For a broad
  20-year study, use a vendor with delisted coverage and delisting returns
  (Sharadar, Norgate, CRSP, or similar) and verify ticker mapping.
- Keep the current 2010-2025 results as the main evidence until the wider
  history is fetched and checked.
