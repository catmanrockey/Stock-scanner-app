# Long 13F history

File: `data/investor_13f_history_long.csv.gz`

Source: SEC EDGAR 13F-HR XML, fetched on 2026-12-29 for round-five research.
Free data, no key. Raw XML is in ignored `cache/smart_money/history_raw/`.

## Coverage

- **22 investors**, including Berkshire (Buffett), Daily Journal (Munger),
  Baupost, Himalaya, Dalal Street, Akre, Fundsmith, Fairfax, Harris/Oakmark,
  Dodge & Cox, Pershing, Appaloosa, Third Point, Icahn, Duquesne, Scion,
  Tiger Global, Soros, Coatue, Baillie Gifford, ARK and Thiel.
- **54 quarter-ends**, 2013-06-30 to 2026-09-30.
- **56,800 stock holding rows**. Option rows (puts and calls) are removed.
  The worker coverage table counts 57,772 mapped rows when options are
  included.
- Six Thiel filings failed to fetch. Stocks with no mapped ticker are left
  out; on average 17.5% of reported value did not map to a saved ticker.

## Columns

| Column | Meaning |
| --- | --- |
| `fund_id` | Short manager id (for example `berkshire`, `dailyjournal`). |
| `name` | Manager label. |
| `style` | Worker style group (`Value`, `Hedge`, `Growth`, and so on). |
| `period` | Quarter-end date of the 13F holding report. |
| `filed` | Date the filing was filed. |
| `form` | Filing form (`13F-HR` or amendment). |
| `ticker` | Ticker mapped from the reported CUSIP. |
| `issuer` | Issuer name as reported. |
| `shares` | Reported share count. Check splits before comparing with later periods. |
| `value` | Reported value in USD. |
| `weight_pct` | Share of the filer's reported stock holdings, in percent. |

## Limits

- A 13F shows quarter-end holdings only. It has no trade date, cost basis,
  short position or intra-quarter trade. A new holding may have been bought
  any time in the quarter.
- The data is not adjusted for splits or restatements. The research code
  uses reported value per share for entry prices and split-adjusted price
  series for later returns.
- Only the worker's 22 long-history investors are here. The shorter
  `data/investor_13f_history.csv.gz` has 30 managers for 10 quarters
  (2024-06-30 to 2026-09-30) and keeps `put_call`, `accession` and
  `reported_price_per_share`.

## Used in

Round-five worker report: `reports/buyzone_research/worker_round5_investors.md`.
Summary: `reports/buyzone_research/round5_summary.md`.
