# A data request anyone can answer

This page is written so it can be copied into an AI chat, a forum or an email.
It says what the project holds, what it still needs, and what would count as an
answer. Headline counts were measured on 2026-12-16 from the files named beside it; the source-probe rows below keep the date of their test.

## The project in one line

A free S&P 500 and S&P 400 ranking tool with an honest backtest record. It needs
point-in-time fundamentals and prices for companies that have left the index.

## What we have

- **Fundamentals.** 1,814 cached SEC companyfacts files, a 5.0M-row facts extract
  from the public ZipLime dataset, and an annual statements table. Every fact
  carries the date it was filed, and a row uses only facts filed by its cut date.
- **Panel.** 6,824 company-years for 664 S&P 500 names, 2010-2025, in
  `data/panel.csv`. Each row records which source supplied each field. A second
  panel holds 2,700 rows for 472 S&P 400 names.
- **Prices.** 829 of 861 S&P 500 tickers have a split-adjusted daily file in
  `cache/`. Two sources are compared name by name over 2.8M days.
- **Membership.** S&P 500 spells with dates, and 1,685 S&P 600 spells replayed
  from a dated change log.
- **Checks.** 86 pass, 1 warn and 0 fail in `reports/data_check.md`. The warning is 86% member-year coverage.

## What we still need, in order of value

1. **Daily prices for the 32 S&P 500 tickers with no price file at all.** 114
   members have no panel row in total; `reports/missing_prices.md` gives each one
   with its reason. Any free source, any format.
2. **A correct SEC CIK for the 9 membership rows with no CIK, and for any row
   whose CIK has no usable facts.** A name match is needed, not a ticker match,
   because a ticker can be reused.
3. **Price and fundamental history for S&P 600 names that left before 2013.**
   The change log gives the dates; the prices are the gap.
4. **A free, legal, survivorship-free daily price archive older than 2007.** We
   found that free sources start to fail before 2007.

## What would be a useful answer

- A URL that opens without an account, plus the licence.
- The date range and the number of tickers it covers.
- One sample row so the columns can be checked.
- If it is a paid source, the price and whether it allows research use.

## What we already tried, so the same ground is not covered twice

| Source | Result |
|---|---|
| SEC companyfacts API and bulk ZIPs | Used. Earlier probe: 57 CIKs answered 404; the current membership file has 9 rows with no CIK |
| SEC frames API | Works, not needed now: the facts layer covers these tags |
| Hugging Face ZipLime facts | Used, as the first source for every field |
| `github.com/Johnbrick123/sp500-data` | Used. 719 tickers compared over 2.8M days; one ticker disagrees on more than 1% of days |
| Stooq bulk files | The 632 MB US archive holds only live symbols: 2 of our 47 names, both reused tickers with recent rows only |
| Papers With Backtest HF datasets | Gated: needs a paid subscription to download |
| MarketParquet | Free sample is the last 365 days only; the archive is paid |
| Kaggle Arandkei delisted archive | CC BY 4.0, but a Kaggle account is needed to download |
| Wayback Machine Yahoo CSVs | Measured: EK has 0 archived CSVs, ACE has 873 usable days of 2010-2013 only. Too thin to build a 12-month row |
| Tiingo free plan | Used, 500 symbols a month. It answers 404 for all 47 delisted names, so it cannot fill them |
| Massive (Polygon) free key | Recent dates only: 2023 and 2024 answer 403, 2026 returns data. No use for 2010-2025 |
| SEC companyfacts for 40 membership CIKs | The filer exists, the fact set does not: submissions 200, companyfacts 404 |

Details and request counts: `reports/free_source_tests.md`.

## What not to send

- A file with no licence.
- A price series with no split adjustment, unless it says so.
- Anything that cannot be checked against a second source.
