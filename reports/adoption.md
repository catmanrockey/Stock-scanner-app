# Adopting the merged-source panel

Written 2026-12-13 by the data rebuild. This page says what changed, what the
numbers are now, and what is still missing. Every number below comes from the
files named beside it.

## What was adopted

`data/panel.csv` is now the panel built from the three filed-facts sources, with
the SEC frames used only as the last fallback (`--facts hf`). The previous
panel, built from SEC frames alone, is kept as `data/panel_frames.csv` so the
two can be compared. The method is unchanged: `FROZEN_MIX` in `tools/signals.py`
is still the method that was frozen on 2026-12-13.

| | Frames panel | Adopted panel |
|---|---|---|
| Rows | 4,700 | **6,776** |
| Names | 518 | **669** |
| `gp_margin` empty | 38.3% | **35.9%** |
| Rows with a mixed-period field | not labelled | **4.5%** |
| App four-signal mix, after costs | +4.30 pts a year, 11 of 16 years | **+3.2 pts, 10 of 16** |
| Mid-cap four-signal mix | not measured | -1.2 pts |

Later passes moved these numbers: the first two are from 2026-12-13 and the last
two from 2026-12-14.

- **Facts layer.** Every field now records the filing date it came from, a year
  anchor comes from all three sources, and the weighted basic share count
  replaces shares issued when a statements table reports that (KO was about 30%
  too high). Three rows with an unusable balance sheet were dropped. That pass
  read 6,844 rows, 655 names and +2.5 pts, 8 of 16.
- **Reused tickers.** A scheduled worker saved price files for delisted names,
  and every series is now cut at the day the member left, because a ticker is
  reused later. 78 rows and 5 names that had been built from a later company's
  prices went. That pass read 6,766 rows and 650 names at +2.7 pts, 9 of 16.
- **Holding-company CIKs (2026-12-14).** 24 S&P 500 rows pointed at a
  registration shell, so the SEC had no facts for them and no name of the 24 had
  a panel row at all. `tools/build_panel.py` now reads
  `data/holding_cik_map.csv` and points each of those rows at the operating CIK.
  19 of the 24 names built at that pass; today 18 build (6 still fail: CBE,
  DISCA, DISCK, JNY, SLE, TYC). That
  pass read 6,880 rows, 669 names and +2.5 pts, 8 of 16.
- **The share count behind market cap (2026-12-14).** A cover share count is
  dated at the cover date, about two months after the fiscal year end. When no
  exact match existed, the layer took the latest count before the cut, which was
  the same number for two fiscal years: Home Depot 2015 and 2014 both read
  1,244,007,307 shares filed 2016-05-24. Three faults came from that one rule.
  Year-over-year share change was exactly 0 in 2,994 rows. Market cap, and with
  it book/market and the earnings yield, was priced on another year's count. A
  balance sheet could also come from a year up to four years away (AAL 2016 used
  current debt dated 2013-09-30). The layer now takes the count filed with that
  year's 10-K and refuses a balance sheet more than 400 days from the year end.
  The panel is **6,776 rows and 669 names**, mixed-period rows fell from 1,212
  to 305, year-over-year share change is 0 in 138 rows, and the frozen mix reads
  **+3.2 pts, 10 of 16**.

The method still did not change; only how it is measured. The last move went
the other way from the one before it: 106 rows that only existed on a stale
balance sheet went and 2 arrived, so the panel is 6,776 rows, and the frozen mix
**rose** by 0.7 points, because book and
market cap are now priced from the same year. A number that moves when a bug is
fixed is a number that was wrong before, whichever way it moves.

Part of the drop is the price of the two rules, and part is the wider universe:
the frames panel paired a balance sheet with the nearest calendar-year income
statement for 31% of its rows, and it used the value of record rather than the
value filed by the cut date. The adopted panel fixes the pairing. It still reads
the frames endpoint last, for a field that the filed sources miss, so 4,226 rows
take at least one field that way, and that field is the value of record (see
`reports/rebuild_check.md`, section 4). This page does not
separate the two causes; `reports/lookahead.md` measured the pairing gap at 1.54
points a year before the change, which is an upper bound on that part.

## What this round fixed

1. **A source that has the year end beats one that has only a quarter end.**
   The Hugging Face extract dropped some year-end balance sheets, so `debt` or
   `cash` fell back to a quarter end and made the row `mixed`. The merge layer
   now asks the next source for that same tag when the first has no row at the
   year end. This is the field-by-field rule already used for gaps.
2. **Five days of tolerance.** A 52/53-week year can put the balance sheet a
   few days from the income statement. Five days covers that and cannot reach
   the next quarter, about 90 days away.
3. **The statements table is the fourth source.** `cache/hf_wide.parquet` holds
   revenue, cost of revenue and gross profit per company-year. It fills those
   three fields only, and only when the tag extract and companyfacts have
   nothing, so a filed tag always wins.
4. **More revenue and cost tags.** Revenue now also comes from
   `RegulatedAndUnregulatedOperatingRevenue`, `RevenuesNetOfInterestExpense`,
   `SalesRevenueGoodsNet`, `RealEstateRevenueNet` and
   `InterestAndDividendIncomeOperating`. Cost now also comes from
   `CostOfServices` and `CostOfGoodsAndServicesSoldExcludingDepreciation…`.
5. **Revenue is filled from gross profit plus cost.** Many companies tag gross
   profit and cost but never tag revenue. Gross profit plus cost is revenue by
   definition, so the row no longer loses its margin for that reason alone.
6. **A bigger companyfacts cache.** 400 companies became 1,500, so a 659-name
   rebuild does not re-read the same 3.8 MB file every year.
7. **No rank may beat a period.** A higher-ranked tag with a quarter-end value
   used to replace a lower-ranked tag's year-end value. Seagate's 2017 debt was
   a 2012 figure for that reason. The year-end value now wins.
8. **More filings on disk.** 325 panel names had no cached companyfacts file.
   268 were downloaded, one free request each. The other 57 answer 404: their
   CIK numbers do not exist at the SEC.

9. **The share count obeys the cut date.** 38 of 146 rows took their count from
   a 10-K filed after the row date (BF-B 2011 used a 2013 filing). The table read
   had no cut date and no sort by filing date. It now drops a later filing and
   takes the last one before the cut.
10. **Membership start dates from a dated archive.** 435 rows carried an
   approximate start, mostly `2000-01-01` for a name that joined much earlier.
   They are replaced by the dated spell in the free S&P 500 archive; 256 moved by
   more than a year. The old file is `data/sp500_membership_before_snapshot.csv`
   and the change list is `reports/membership_dates.md`.

Effect of items 1 to 10 on the panel: `gp_margin` empty went from 44.9% to
35.9%, and rows with a mixed-period field went from 42.0% to 4.5%.

## Why the rest of the gross margin is still empty

The missing rows are companies that file no cost of revenue and no gross
profit. That is a fact about the filing, not a gap in the merge, so the value
stays blank. By sector, from `data/sectors.csv`:

| Sector | Rows | `gp_margin` empty |
|---|---|---|
| Financials | 994 | 84.6% |
| Utilities | 408 | 77.9% |
| Real Estate | 337 | 60.5% |
| All other sectors | 5,037 | 21.2% |

A bank has no cost of goods. A railroad such as CSX tags `OperatingIncomeLoss`
and `Revenues` but no cost line at all. Setting gross profit equal to revenue
for these names would give them a 100% margin and put them at the top of a
gross-profit rank, which is worse than a blank.

## CIK repair for the membership list

`tools/fill_ciks.py` reads SEC's full CIK list and today's ticker file, matches
on the company name of the era, and keeps a CIK only when a filing by that
company covers the years it was in the index.

- 23 membership rows had no CIK. **13 now have one, checked against filings**:
  BCR 9892, CA 356028, CELG 816284, CMCSK 1166691, HNZ 46640, HOT 316206,
  IPG 51644, JCP 1166126, LLTC 791907, LXK 1001288, NFX 912750, RRD 29669,
  WIN 1282266.
- 10 are still blank: BS, CVC, DWDP, FII, FNM, FRE, GRA, HAR, TFCF, TFCFA. No
  name match, or no filing that covers the index years.
- A holding company formed after the fact is rejected: HNZ first matched
  "H. J. Heinz Corp II" (CIK 1600508, facts start 2010) and the name rule now
  prefers "HEINZ H J CO" (CIK 46640, facts 2007-2013).
- **No panel row was added by these 13 CIKs.** None of those names has a price
  file in `cache/`, so the row cannot be built. Prices are the limit, not CIKs.

A second pass fixed **17 more membership CIKs** that pointed at numbers the SEC
does not know. Each new CIK has filings from 2002-2009 onward and a matching
name: AN, BLDR, CCK, CPRI, GME, LUMN, MAT, MKTX, NBR, NOV, RIG, TAP, TRIP, UNM,
VFC, WHR, ZION. These did add panel rows: the panel grew from 6,639 (commit
`dbba931`) to 6,824 rows and from 638 to 659 names. Three candidate fixes were rejected: Navient
(facts start 2024), Sara Lee (the ticker now maps to Superplanet) and TMC (dates
after 2033). The old and new numbers are in `data/cik_history.csv`.

## S&P 600 history

`tools/sp600_history.py` replays the 3,373 dated add and remove events in
`data/membership_changes.csv` into 1,685 spells for 1,625 tickers, from
1997-12-01. It writes `data/sp600_membership_pit.csv`. Limits:

- only 559 spells are open, against 603 rows in today's list, because the
  change log does not cover every name that was in the index before 1997 or
  was missed;
- 21% of the spells have a CIK, which is copied from today's list only when the
  ticker is still there;
- a seven-day spell exists (an add and a remove six days apart). It is kept as
  the log records it.

This file is not used by a panel yet. The S&P 600 panel needs prices and facts
for the names that left, which is the same gap as above.

## What is still missing

1. **Prices for delisted names.** 1,461 company-years are skipped in the
   rebuild; some because the price file stops more than two months before the
   member left, the rest because no price file exists at all. CIKs for those
   names are now known, but a CIK is not a price.
2. **57 membership CIKs with no facts in any source.** 17 of the 20 that map to
   a live ticker were fixed above. The rest need a name match, not a ticker
   match.
3. **The frames path is still untested** on this machine: the frames cache is
   empty, so `--facts auto` never reached it.
4. **Four warnings** in `reports/data_check.md`: 0 fail, 4 warn.
