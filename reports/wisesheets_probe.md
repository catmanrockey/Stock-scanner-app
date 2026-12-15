# Wisesheets API probe

Run 2026-12-15. Key read from `WISESHEETS_API_KEY` only; never printed or saved.

## Plan and quota

- Plan: **Free** (`free`).
- Limits: monthly requests **5000**, per minute **200**, history **5 years**.
- Features enabled: dividends_data, fundamentals, history_years, key_metrics, price_data_eod, price_data_live.
- Month quota: **4978** of **5000** requests left at run time.
- Minute quota: 200 left.
- `/v1/me/` does not use a request.

## Live sample

Tickers: MGM, IRM, VZ, MSI, VRSN, DXCM. Metrics: revenue, net_income. Period requested: `2023..2025`, `asReported=true`.

- Rows: **258** across **129** ticker/metric/period keys.
- Keys with more than one filing row: **119**.
- Rows marked `isSuperseded=true`: **129**.
- Keys with a different value across filing dates: **0**.
- Each row carries `source.filingDate`, `source.accession`, `source.tag`, `source.isSuperseded` and `source.isAmendment`.
- `point_in_time(rows, as_of)` keeps only rows filed on or before `as_of` and picks the latest known filing for each period.

No value change appeared in this sample: both versions of each period had the same value. The probe shows that superseded filings and filing dates are returned, but it has not yet caught a restatement in the free 3-year window. A known restatement inside 2023-2025 is the next test.

## Limits seen

- The key works on the free plan: 5,000 requests a month, 200 a minute, 5 years of history, no card.
- `asReported=true` rejects rolling selectors such as `last5y`; use a fixed range or `latest`.
- A range starting in 2021 or 2022 is refused (`history_window_exceeded`). `2023..2025` was accepted on 2026-12-15. History is recent-years only.
- The free plan does not list `bulk_access`; batch POST endpoints were not tested.
- No metric for market cap, enterprise value or forward EPS growth appeared in the 326-metric catalog. EY, FCFY and PEGY still need price, shares and growth inputs.
- Freeze stays in force: no new score, weight, rank or buy-zone test was run. See `reports/decisions.md` and `reports/framework_check.md`.

## Use

```
.venv/bin/python tools/wisesheets_pit.py --check
.venv/bin/python tools/wisesheets_pit.py --status
.venv/bin/python tools/wisesheets_pit.py --probe AAPL --metrics revenue,net_income --period 2024..2025
.venv/bin/python tools/wisesheets_pit.py --report
```
