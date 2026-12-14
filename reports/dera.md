# The SEC financial statement data sets: what they fix, and what they do not

Tested 2026-12-13. Tool: `tools/dera_import.py`. Data: SEC Division of Economic
and Risk Analysis (DERA) quarterly XBRL data sets, public domain, no account.

## The address and the sizes

Pattern: `https://www.sec.gov/files/dera/data/financial-statement-data-sets/<quarter>.zip`

| Quarter | HTTP | Size |
|---|---|---|
| 2008q1 | 404 (an HTML page, not a ZIP) | 53 KB |
| 2009q2 (first quarter that exists) | 200 | 0.14 MB |
| 2010q1 | 200 | 5.3 MB |
| 2011q1 | 200 | 19.6 MB |
| 2011q4 | 200 | 64.3 MB |
| 2012q1 | 200 | 85.5 MB |
| 2020q1 | 200 | 96.6 MB |
| 2026q2 | 200 | 60.4 MB |
| 2026q3 | 200 | 65.1 MB |

Each ZIP holds `sub.txt` (one row per submission: CIK, name, EIN, form, period,
fiscal year, filed date, accession number), `num.txt` (every tagged number with
its date, duration and unit), `pre.txt` (the presentation: which statement and
line each tag sits on), `tag.txt` and a readme.

**The series starts at 2009q2.** There is no 2008 quarter, so a filing made in
2008 is not in any data set. That is the limit that matters most.

## The three test cases

| Case | Quarter | Result |
|---|---|---|
| Apple, FY2011 | 2011q4 | Exactly the 10-K: assets 116,371,000,000; revenue 108,249,000,000; net income 25,922,000,000; shares 929,277,000; filed 2011-10-26 |
| Eastman Kodak, FY2010 (left the S&P 500 in 2010) | 2011q1 | Exactly the 10-K: assets 6,239,000,000; revenue 7,187,000,000; net income -687,000,000; shares 268,898,978; filed 2011-02-25 |
| Lehman Brothers, FY2007 | 2008q1 | **Not available.** The data set starts at 2009q2, so Lehman's last 10-K is outside it |

So the data sets do what the screenshots claim, with one correction: they do not
reach back before mid-2009, so "pre-2013" is true only for 2009 to 2012.

## The trap that cost the first reading

`num.txt` does not keep the XBRL context. The same tag appears once per segment
for the same date. Apple's FY2011 `Assets` appears **eight times** for
2011-09-30, from 804 million to 116,371 million. A naive read returns 3.8 bn for
total assets and 2.95 bn for revenue.

`dera_import.py` takes the largest absolute value for the period and keeps its
sign. That is a heuristic, and it is not always right.

## How right the heuristic is

I compared the tool against the SEC `companyfacts` file for 30 companies in
2011q4 (the facts file is the same company's own submission, so it is a fair
check):

- 57 values compared, **45 exact (79%)**. Read this with the later section, which
  measures the same reader against the first 10-K and finds 44 of 46 exact: the
  79% understates it, because the value of record includes later restatements.
- Failures fall into three kinds: a segment picked instead of the total
  (CIK 866706: revenue 693.7 M against 450.8 M in the facts file), a sign flipped
  by a segment with a larger absolute value (CIK 40570: net income -358,000
  against +358,000), and rounding (2,498,761,000 against 2,499,000,000).

**Conclusion: this cannot replace `companyfacts` where that file exists.** It is
useful only where the file is missing, and any value it supplies must be marked
unverified.

## How long a full 2009q2 to 2026q3 import takes

- 70 quarters exist. Sizes rise from 0.14 MB to about 100 MB; the total is
  roughly **4 to 5 GB**.
- This machine downloads at 235 MB/s, so the bytes are about 20 seconds. SEC rate
  rules allow 10 requests a second; 70 files is not a problem.
- Parsing one quarter's `num.txt` (2.2 M rows) takes **3.7 seconds**; `sub.txt` is
  under a second. A straight pass over 70 quarters is **about 5 minutes of
  parsing**, or 20 to 40 minutes if each quarter is rewritten to per-CIK files.

Storage: about 30 GB if every quarter is kept unzipped. Process a quarter, save
the rows you need, delete it. `cache/dera/` is gitignored and the ZIPs are not
committed.

## How right the reader is, measured again (2026-12-14)

The first test compared the reader against `companyfacts` and counted 45 of 57
exact. That comparison used the *value of record*, which includes a later
restatement, so it understated the reader. The second test uses the value in the
**first** 10-K for each period.

Ten large filers (Apple, Microsoft, Coca-Cola, Exxon, Johnson & Johnson, Ford,
Gap, Family Dollar, Marathon, Tyco), 46 company-years, 2012 to 2016:

| Field | Paired | Within 0.1% | Within 1% | Worst |
|---|---|---|---|---|
| Assets | 46 | 40 | 44 | 2.99 (one row) |
| Net income | 46 | 43 | 43 | one sign flip |

Two other faults stay:

- **The `period` field is a month end.** Apple's 2012 10-K covers the year to
  2012-09-29, and the data set writes 2012-09-30. A reader must allow a few days;
  `facts_sources.py` already allows five.
- **A date read as a number becomes 1970.** The data set writes 20120930, and
  `pandas.to_datetime` on that integer reads it as seconds. The first version of
  `dera_build.py` wrote the raw number to CSV and every row was lost. It now
  writes ISO dates, and the reader asks for the format.

## The bulk build and the fallback (added 2026-12-14)

`tools/dera_build.py` reads many quarters at once and writes one table,
`cache/dera_annual.csv` (one row per company-year, with the filing date).
`tools/facts_sources.py` reads that table as its last source: only for a
company-year that the Hugging Face extract, `companyfacts` and the frames cache
all miss. Every value from it carries the marker `dera(unverified)`.

The build downloads one quarter, keeps only the wanted CIKs, and deletes the ZIP
unless `--keep-zip` is given. `--missing-facts` takes every member CIK of the
three indices that has no `cache/facts_*.json`.

First full run, 2026-12-14: **4,217 company-years, 361 CIKs, 2009-12-31 to
2026-07-31**, about 15 minutes over 66 quarters. Every one of the 361 is an S&P
400 member, and the Hugging Face extract holds none of them: the mid-cap panel
reads the SEC frames endpoint for those names, so this table is a spare source,
not a replacement. None of the 24 resolved holding-company shells has an annual
report in the data sets, so the fallback does not fire for them either.

The fallback cannot fire for a company whose year has no anchor at all in the
other three sources *and* no 10-K in the data sets. That is the 16 unresolved
shell CIKs: they hold only acquisition paperwork, so no quarterly set has an
annual report for them either.

## Verdict

- **Closes:** fundamentals for filers whose `companyfacts` file is missing, from
  2009 onward, with the filing date and the accession number.
- **Does not close:** anything filed before mid-2009 (Lehman, Countrywide, pre-2009
  S&P 600 history), and it is not accurate enough to stand alone.
- **Best use:** a fallback for the 40 holding-company shell CIKs and any old filer
  that answers 404, with a flag on every value it supplies.
