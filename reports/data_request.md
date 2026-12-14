# A data request anyone can answer

This page is written so it can be copied into an AI chat, a forum or an email.
It says what the project holds, what it still needs, and what would count as an
answer. Every number was measured on 2026-12-14 from the files named beside it.

## The project in one line

A free S&P 500 and S&P 400 ranking tool with an honest backtest record. It needs
point-in-time fundamentals and prices for companies that have left the index.

## What we have

- **Fundamentals.** 2,320 cached SEC companyfacts files - 3,920 files when the
  `.date` sidecars are counted (`reports/data_inventory.md`),
  a 5.0M-row facts extract from the public ZipLime dataset, and an annual
  statements table. Every fact carries the date it was filed, and a row uses
  only facts filed by its cut date.
- **Panel.** 6,776 company-years for 669 S&P 500 names, 2010-2025, in
  `data/panel.csv`. Each row records which source supplied each field. A second
  panel holds 2,571 rows for 427 S&P 400 names.
- **Prices.** 834 of 881 S&P 500 tickers have a daily price file in `cache/`.
  Two sources are compared name by name over 2.8M days.
- **Membership.** S&P 500 spells with dates, and 1,685 S&P 600 spells replayed
  from a dated change log.
- **Checks.** 0 fail and 4 warnings in `reports/data_check.md`.

## What we still need, in order of value

1. **Daily prices for the 38 S&P 500 names with no price file that also have no
   row (37 after the KFT to MDLZ rename).** 47 of the 881 members have no price
   file at all, and 212 members have no panel row in total (131 of those could
   hold one).
   `reports/missing_prices.md` gives each one with its reason. Any free source,
   any format.
2. **A correct SEC CIK for 50 membership rows.** 40 point at a CIK the SEC holds
   no file for, and 10 carry no CIK at all. A name match is needed, not a ticker
   match, because a ticker can be reused. `cache/cik_fill_new.csv` lists the 10
   that were solved by hand.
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
| SEC companyfacts API and bulk ZIPs | Used. 2,320 companyfacts JSON files are cached; the CIKs that answer 404 are listed in `reports/free_source_tests.md` (4 in its table) |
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
