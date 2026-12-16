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

Tickers tested: MGM, IRM, VZ, MSI, VRSN, DXCM, TKO, WDC, GE, DD. Metrics: revenue, net_income. Period requested: `2023..2025`, `asReported=true`.

- Rows: **520** across **221** ticker/metric/period keys.
- Keys with more than one filing row: **203**.
- Rows marked `isSuperseded=true`: **282**.
- Keys with a different value across filing dates: **40** in **4** ticker(s): DD, GE, TKO, WDC.
- Each row carries `source.filingDate`, `source.accession`, `source.tag`, `source.isSuperseded` and `source.isAmendment`.
- `point_in_time(rows, as_of)` keeps rows whose filing date plus one trading day is on or before `as_of`, then picks the latest known filing for each period. Weekend fallback; pass a trading calendar to include exchange holidays.

## Restatement proof

The free window holds real restated values, not just repeated rows. The table shows the first filed value and the later filed value for the same fiscal period. A spin-off, merger or tag change can cause the move; for point-in-time use, the first filed value is the one to read before the later filing.

| Ticker | Metric | Period | First filed | First value | Latest filed | Latest value |
|---|---|---|---|---|---|---|
| TKO | revenue | 2024-12-31 | 2025-02-26 | 2804341000 | 2026-02-25 | 4884241000 |
| TKO | net_income | 2024-09-30 | 2024-11-06 | -21597000 | 2026-02-25 | 23136000 |
| TKO | revenue | 2024-09-30 | 2024-11-06 | 2162145000 | 2026-02-25 | 1540683000 |
| TKO | net_income | 2024-06-30 | 2024-08-08 | -44733000 | 2026-02-25 | 59107000 |
| TKO | revenue | 2024-06-30 | 2024-08-08 | 1480872000 | 2026-02-25 | 1193191000 |
| TKO | revenue | 2024-03-31 | 2024-05-08 | 629711000 | 2026-02-25 | 1222448000 |
| TKO | revenue | 2023-12-31 | 2024-02-27 | 1674968000 | 2026-02-25 | 3224796000 |
| WDC | net_income | 2024-12-27 | 2025-01-31 | 1087000000 | 2026-05-01 | 594000000 |
| WDC | revenue | 2024-12-27 | 2025-01-31 | 8380000000 | 2026-01-30 | 4621000000 |
| WDC | revenue | 2024-09-27 | 2024-10-31 | 4095000000 | 2025-10-31 | 2212000000 |
| WDC | revenue | 2024-06-28 | 2024-08-20 | 13003000000 | 2026-08-14 | 6317000000 |
| WDC | net_income | 2024-03-29 | 2024-04-30 | -837000000 | 2025-08-14 | 135000000 |

Point-in-time check for TKO revenue, fiscal year ending 2024-12-31:

- As of 2025-03-01: value **2804341000**, filed 2025-02-26 (usable 2025-02-27).
- As of 2025-06-30: value **4884241000**, filed 2025-05-08 (usable 2025-05-09).
- As of 2026-03-01: value **4884241000**, filed 2026-02-25 (usable 2026-02-26).
- The filter returns the original number before the later filing and the restated number after it.

## What this proves and what it does not

- The key works on the free plan: 5,000 requests a month, 200 a minute, 5 years of history, no card.
- `asReported=true` rejects rolling selectors such as `last5y`; use a fixed range or `latest`.
- A range starting in 2021 or 2022 is refused (`history_window_exceeded`). `2023..2025` was accepted on 2026-12-15. History is recent-years only.
- Restatement rows carry both values and filing dates, and the +1 trading-day point-in-time filter returns the earlier value before the later filing.
- The free plan does not list `bulk_access`; batch POST endpoints were not tested.
- No metric for market cap, enterprise value or forward EPS growth appeared in the 326-metric catalog. EY, FCFY and PEGY still need price, shares and growth inputs.
- The free window is too short for the 2010-2025 panel and lacks the whole-market inputs, so the freeze stays in force: no new score, weight, rank or buy-zone test was run. See `reports/decisions.md` and `reports/framework_check.md`.

## Use

```
.venv/bin/python tools/wisesheets_pit.py --check
.venv/bin/python tools/wisesheets_pit.py --status
.venv/bin/python tools/wisesheets_pit.py --probe AAPL --metrics revenue,net_income --period 2024..2025
.venv/bin/python tools/wisesheets_pit.py --report
```
