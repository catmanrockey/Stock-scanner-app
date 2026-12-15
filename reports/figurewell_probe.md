# Figurewell free point-in-time probe

Run 2026-12-15. Source: Figurewell API (CyberMax), free tier: 100 calls/day per IP, 10 calls/minute, no API key and no credit card. The helper caches replies for 12 hours in `cache/figurewell/`.

## 1. What was known on 2025-10-30 (AAPL)
- Company: Apple Inc. (CIK 320193).
- Cached: False. Rule: Point-in-time: rows are filings EDGAR had accepted on or before as_of (accepted_utc; a bare date means 23:59:59 New York time that day). Values are as that filing reported them, ne...

| Form | Filed | Accepted UTC | Period | Revenue | Net income |
|---|---|---|---|---:|---:|
| 10-Q | 2025-08-01 | 2025-08-01T10:00:42Z | 2025 Q3 | 94.0B | 23.4B |
| 10-Q | 2025-05-02 | 2025-05-02T10:00:46Z | 2025 Q2 | 95.4B | 24.8B |

## 2. First-reported versus restated revenue (quarterly)

| Ticker | Periods | Restated periods | Biggest change |
|---|---:|---:|---|
| AAPL | 12 | 0 | none |
| MGM | 12 | 0 | none |
| IRM | 12 | 0 | none |

## What this means

- The endpoint is live and works without a key or card.
- Every row carries the EDGAR acceptance time and the filing date.
- This is a candidate point-in-time source for the freeze. It is not wired into any score or panel yet. Check coverage and restatement handling on more companies before using it to lift the freeze.
