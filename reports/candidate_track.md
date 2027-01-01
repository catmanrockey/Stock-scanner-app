# Shadow / candidate track — data without touching the freeze

This track exists so a new idea can collect forward data while the frozen method
keeps its own clean forward record. It is separate on purpose.

## What stays frozen

`reports/decisions.md` stays as written:

- Frozen method: **App four-signal mix** — book/market + gross profit/assets +
  accruals + Ohlson O, equal weight, hold the best fifth one year, rebalance June.
- Frozen on 2026-12-13.
- Frozen alerts stay in `reports/alerts.csv`, built from the frozen score, buy
  zone and alert rules. Do not edit those rules while this record runs.
- The lift conditions stay the same: a point-in-time fundamentals source, or two
  full years of forward record on the frozen method.

## What can change now without lifting the freeze

Data quality fixes, bug fixes, clearer words, and context-only displays do not
touch the frozen score, weights, ranks, buckets, buy-zone rule or alert rule.
The changes made on 2027-01-01 fit here:

- forward-record progress bar and countdown;
- data-gap disclosure (shown, not guessed);
- analyst rating-change context (display only);
- Gemini plain-word rule builder that validates and shows the exact rule first;
- watchlist end-of-day saved-data check with data dates;
- price chart reference lines (Safe buy, 200-day average, 52-week high/low);
- DCF bull/base/bear and sensitivity tables (reader scenarios only);
- Gemini cited comparison of two SEC filings (AI text, context only);
- CSV exports for watchlist, holdings and method sheet.

## How to collect a new idea separately

Use `tools/candidate_track.py`. It reads the latest saved scan, applies one rule
written in the same safe screen language as the custom screen, and writes the
matching names to `data/candidate_forward_log.csv`. It never writes to the
frozen alert log, scan log, score or report.

Example:

```bash
python3 tools/candidate_track.py --log "Quality value" \
  --rule "[P/B] < 1.5 and [F-Score (0-9)] >= 7"
python3 tools/candidate_track.py --show
```

Rules for a fair shadow test, written before you look at results:

1. Write the candidate rule and the bar it must clear in advance (for example
   "30 finished 12-month picks, average spread above zero, at least 55% beat the
   scan"). Do not change the rule after results start.
2. Log the candidate from every new saved scan. Each log line retains the scan
   date, rule and saved price, so entries stay dated and duplicate rows for the
   same scan are skipped.
3. Keep the candidate separate from the frozen record until it clears its bar.
   If it does clear, that is a decision for a new freeze, not an edit to this one.
4. Do not test candidate rules on the same 2010–2025 panel and call the result
   new evidence. That panel was already used for 3,325 methods; only new
   point-in-time data or new forward data counts.

## Current state (2027-01-01)

No shadow candidates have been logged yet. The log is created on first use.
