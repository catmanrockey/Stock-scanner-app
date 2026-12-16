# Local paper-trading ledger

Generated 2026-12-16 from `cache/paper/`. This is a free local simulator, not a broker record. It places no real orders and does not change any score, rank, bucket or buy zone.

## Status

- **Too early.** No forward orders recorded yet; the clock has not started. Earliest possible day 30 is 2027-01-15 if the first forward order is recorded today.
- Orders: **10** (10 replay, 0 forward). Filled: **5** (50.0% of all orders; 50.0% of 10 attempted).
- Status counts: filled: 5, no_fill: 5.
- Slippage vs signal price on filled orders: average 1.83 bps, median -17.19 bps. Positive means worse than the signal price.

## Fill model

Simulated fill at the first daily open after the signal timestamp, using `system_metrics.next_open_fill` with 0.05% slippage. Daily opens come from the free Yahoo daily OHLCV cache (`tools/ohlcv.py`). No live NBBO, queue position, market impact or partial fills are modeled. `signal_at_estimated=true` marks date-only signals; those use end-of-day UTC and their latency is not a true signal-to-fill clock.

## Latency

- Exact signal timestamps: n=3, median=123409.0 s (p95=123409.0 s); median=1.0 bars (p95=1.0 bars).
- Estimated signal timestamps: n=2, median=138601.0 s (p95=138601.0 s); median=1.0 bars (p95=1.0 bars).
- Estimated signal times are date-only and use end-of-day UTC; their latency is not a true signal-to-fill clock.

## Files and commands

- `cache/paper/orders.csv`: one row per simulated order.
- `cache/paper/fills.csv`: one row per filled order.
- `cache/paper/runs.csv`: update log.
- Seed or add alerts: `.venv/bin/python tools/paper_ledger.py --record`
- Fill open orders: `.venv/bin/python tools/paper_ledger.py --update` (add `--limit 2` to test on two orders)
- Refresh this report: `.venv/bin/python tools/paper_ledger.py --report`
- Offline tests: `.venv/bin/python tools/paper_ledger.py --check`
