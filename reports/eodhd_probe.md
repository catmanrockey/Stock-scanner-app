# EODHD Free API probe

Run 2026-12-15. Token read from `EODHD_API_TOKEN` only; never printed or saved.

## Plan

- Subscription: **free**; payment method: Not Available.
- Daily call limit: **20**; extra limit: 500.
- API calls recorded by EODHD on 2026-12-15: **15**.

## Missing-name probe

Live test on 2026-12-15 covered **14** of the 72 missing whole-market names. Each call asked for EOD bars with `limit=5`.

- Returned rows: **2** names: FSTWF (2 row(s), last 2026-03-25 close 0.0003), ICRL (1 row(s), last 2026-03-20 close 8.05).
- No rows or not found: BBAAY, BSTT, CORE, CPLX, CWLXF, GCGJ, GLEI, GOTV, HGIT, ROSS, TEGO, ZHIHF.
- Tested symbol: AAPL.US returned 251 daily bars ending 2026-12-14, close 332.67 (first single test call).
- The free plan allows only 20 calls a day and about 1 year of history. A 1-2 row result is too short for the 3-year audit. The 72-name gap is not closed, and no score, rank, bucket or buy zone changed.

| Ticker | Rows | Last date | Last close | Result |
|---|---:|---|---:|---|
| BBAAY | 0 |  |  | no rows / not found |
| BSTT | 0 |  |  | no rows / not found |
| CORE | 0 |  |  | no rows / not found |
| CPLX | 0 |  |  | no rows / not found |
| CWLXF | 0 |  |  | no rows / not found |
| FSTWF | 2 | 2026-03-25 | 0.0003 | OK |
| GCGJ | 0 |  |  | no rows / not found |
| GLEI | 0 |  |  | no rows / not found |
| GOTV | 0 |  |  | no rows / not found |
| HGIT | 0 |  |  | no rows / not found |
| ICRL | 1 | 2026-03-20 | 8.05 | OK |
| ROSS | 0 |  |  | no rows / not found |
| TEGO | 0 |  |  | no rows / not found |
| ZHIHF | 0 |  |  | no rows / not found |

## Use

```
.venv/bin/python tools/eodhd_probe.py --check
.venv/bin/python tools/eodhd_probe.py --status
.venv/bin/python tools/eodhd_probe.py --probe FSTWF,ICRL --limit 5
.venv/bin/python tools/eodhd_probe.py --report
```

The tool caches replies for 24 hours and stops after 18 new calls in a UTC day.
