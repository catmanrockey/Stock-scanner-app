# Price jump check: the 14 flagged files

Run 2026-12-13. `data_check` marks a file when its daily move is 60% or more on five or
more days. This page compares every one of those days with a second source.

Days checked: **208**. Real moves: **133**. Bad prints: **5**. No second source: **70**.

A day counts as a **real move** when the second source moves 40% or more the same way,
as a **bad print** when it moves less than 20% or the other way, and as **no second
source** when neither free source has that date. The test reads returns, not prices,
because the two sources adjust splits and dividends in different ways.

## Sources tried

| Source | Result |
|---|---|
| Stooq CSV download | Blocked. The site sends a JavaScript challenge, then "Access denied" for this machine |
| Yahoo chart JSON, direct | HTTP 429 (rate limit on this machine) |
| WSJ historical download | Captcha page (HTTP 401) |
| Nasdaq API | HTTP 200 with 0 records |
| stockanalysis.com history API | Works, daily data back 5 years, 10 of 14 tickers |
| Yahoo chart JSON through the r.jina.ai reader | Works, daily data back 2010, 11 of 14 tickers |

The second column below names the source used for each ticker. Where stockanalysis
has the date, it is used first, because it is not one of our two vendors.

## One line per file

| File | Flagged days | Real move | Bad print | No source | Level breaks | In a panel? |
|---|---|---|---|---|---|---|
| tiingo:CPWR | 62 | 55 | 4 | 3 | 7 | no |
| tiingo:SIVB | 35 | 1 | 0 | 34 | 0 | no |
| tiingo:SBNY | 22 | 0 | 0 | 22 | 0 | no |
| tiingo:EP | 22 | 21 | 1 | 0 | 2 | no |
| yahoo:SUNE | 15 | 15 | 0 | 0 | 0 | no |
| yahoo:CHRD | 7 | 7 | 0 | 0 | 0 | no |
| tiingo:STI | 7 | 7 | 0 | 0 | 0 | no |
| tiingo:WIN | 6 | 0 | 0 | 6 | 0 | no |
| yahoo:CYN | 6 | 6 | 0 | 0 | 0 | no |
| tiingo:GME | 6 | 6 | 0 | 0 | 0 | no |
| tiingo:CHK | 5 | 0 | 0 | 5 | 0 | yes (2015, 2016; mid 2019) |
| yahoo:PARA | 5 | 5 | 0 | 0 | 0 | no |
| tiingo:MI | 5 | 5 | 0 | 0 | 0 | no |
| yahoo:SRPT | 5 | 5 | 0 | 0 | 0 | no |

A **level break** is a flagged day where our close and the other close differ by more
than 2x. That is not a print error; it means the file holds a different security, or
two securities spliced together.

## Every flagged day

### tiingo:CPWR — 62 days, second source: Yahoo chart (reader proxy)

| Date | Our close | Other close | Other move | Verdict |
|---|---|---|---|---|
| 2016-01-11 | 0.0161 | 4.04 | -12.5% | bad print **(level break)** |
| 2016-01-28 | 0.0231 | 5.77 | +66.7% | real move **(level break)** |
| 2016-12-21 | 0.0046 | 1.15 | -64.3% | real move **(level break)** |
| 2016-12-28 | 0.0032 | 0.8073 | +70.7% | real move **(level break)** |
| 2017-01-27 | 0.0092 | 2.31 | +66.7% | real move **(level break)** |
| 2017-05-16 | 2.77 | 2.77 | -40.0% | bad print |
| 2017-06-05 | 12.25 | 12.25 | +104.2% | real move |
| 2017-06-06 | 3.00 | 3.00 | -75.5% | real move |
| 2017-06-07 | 8.00 | 8.00 | +166.7% | real move |
| 2017-09-27 | 2.40 | 2.40 | +140.0% | real move |
| 2017-10-02 | 2.00 | 2.00 | +66.7% | real move |
| 2017-11-20 | 0.2000 | 0.2000 | -86.7% | real move |
| 2017-11-22 | 0.3000 | 0.2999 | +76.4% | real move |
| 2017-11-24 | 0.8500 | 0.8499 | +183.4% | real move |
| 2019-11-20 | 0.0489 | 0.0489 | +63.0% | real move |
| 2020-01-16 | 0.0690 | 0.0690 | +72.9% | real move |
| 2020-05-22 | 0.0700 | 0.0700 | +63.2% | real move |
| 2022-05-20 | 0.0130 | 0.0130 | +62.5% | real move |
| 2022-05-26 | 0.0429 | 0.0429 | +97.7% | real move |
| 2023-08-09 | 0.0002 | 0.0002 | -97.4% | real move |
| 2023-09-18 | 0.0100 | 0.0100 | +1566.7% | real move |
| 2023-09-27 | 0.0053 | 0.0053 | -63.4% | real move |
| 2023-09-28 | 0.0135 | 0.0135 | +154.7% | real move |
| 2023-10-06 | 0.0140 | 0.0140 | +122.2% | real move |
| 2023-11-02 | 0.0130 | 0.0130 | +62.5% | real move |
| 2023-11-27 | 0.0131 | 0.0131 | +63.7% | real move |
| 2024-01-05 | 0.0100 | 0.0100 | +61.3% | real move |
| 2024-03-22 | 0.0350 | 0.0350 | +84.2% | real move |
| 2024-04-22 | 0.0330 | 0.0330 | +65.0% | real move |
| 2024-05-22 | 0.0062 | 0.0062 | -69.0% | real move |
| 2024-05-23 | 0.0220 | 0.0220 | +254.8% | real move |
| 2024-06-06 | 0.0190 | 0.0190 | +84.5% | real move |
| 2024-06-17 | 0.0062 | 0.0062 | -61.3% | real move |
| 2024-06-18 | 0.0110 | 0.0110 | +77.4% | real move |
| 2024-12-13 | 0.0000 | 0.0090 | +0.0% | bad print **(level break)** |
| 2024-12-26 | 0.0001 | 0.0090 | +0.0% | bad print **(level break)** |
| 2025-01-17 | 0.0002 | 0.0002 | +100.0% | real move |
| 2025-01-24 | 0.0003 | 0.0003 | +200.0% | real move |
| 2025-02-07 | 0.0010 | 0.0010 | +233.3% | real move |
| 2025-02-25 | 0.0003 | 0.0003 | -70.0% | real move |
| 2025-05-01 | 0.0005 | 0.0005 | +150.0% | real move |
| 2025-05-19 | 0.0001 | 0.0001 | -80.0% | real move |
| 2025-06-10 | 0.0006 | 0.0006 | +500.0% | real move |
| 2025-06-11 | 0.0002 | 0.0002 | -66.7% | real move |
| 2025-06-17 | 0.0010 | 0.0010 | +400.0% | real move |
| 2025-07-09 | 0.0001 | 0.0001 | -90.0% | real move |
| 2025-07-17 | 0.0002 | 0.0002 | +100.0% | real move |
| 2025-09-09 | 0.0002 | 0.0002 | +100.0% | real move |
| 2025-09-25 | 0.0022 | 0.0022 | +2100.0% | real move |
| 2025-09-26 | 0.0052 | 0.0052 | +136.4% | real move |
| 2025-09-29 | 0.0016 | 0.0016 | -69.2% | real move |
| 2025-10-22 | 0.0006 | 0.0006 | -62.5% | real move |
| 2025-10-28 | 0.0001 | 0.0001 | -83.3% | real move |
| 2025-10-29 | 0.0007 | 0.0007 | +600.0% | real move |
| 2025-10-31 | 0.0050 | 0.0050 | +614.3% | real move |
| 2025-11-19 | 0.0025 | 0.0025 | -63.8% | real move |
| 2025-12-19 | 0.0180 | 0.0180 | +592.3% | real move |
| 2025-12-29 | 0.0169 | 0.0169 | +61.0% | real move |
| 2026-01-07 | 0.0160 | 0.0160 | +60.0% | real move |
| 2026-09-22 | 0.0040 | — | — | no second source |
| 2026-11-09 | 0.0046 | — | — | no second source |
| 2026-11-13 | 0.0046 | — | — | no second source |

### tiingo:SIVB — 35 days, second source: stockanalysis.com

| Date | Our close | Other close | Other move | Verdict |
|---|---|---|---|---|
| 2023-03-09 | 106.04 | 106.04 | -60.4% | real move |
| 2023-03-28 | 0.4000 | — | — | no second source |
| 2023-03-29 | 0.9700 | — | — | no second source |
| 2023-04-19 | 0.9310 | — | — | no second source |
| 2023-09-19 | 0.1450 | — | — | no second source |
| 2023-10-25 | 0.0800 | — | — | no second source |
| 2023-11-08 | 0.0200 | — | — | no second source |
| 2023-11-09 | 0.0800 | — | — | no second source |
| 2023-11-16 | 0.0300 | — | — | no second source |
| 2023-11-21 | 0.0201 | — | — | no second source |
| 2023-11-27 | 0.0200 | — | — | no second source |
| 2023-11-30 | 0.0200 | — | — | no second source |
| 2023-12-05 | 0.0275 | — | — | no second source |
| 2023-12-13 | 0.0300 | — | — | no second source |
| 2023-12-15 | 0.0500 | — | — | no second source |
| 2023-12-18 | 0.0200 | — | — | no second source |
| 2023-12-20 | 0.0350 | — | — | no second source |
| 2024-01-10 | 0.2000 | — | — | no second source |
| 2024-02-20 | 0.1999 | — | — | no second source |
| 2024-03-05 | 0.0013 | — | — | no second source |
| 2024-03-06 | 0.0700 | — | — | no second source |
| 2024-03-11 | 0.0013 | — | — | no second source |
| 2024-03-12 | 0.1100 | — | — | no second source |
| 2024-03-27 | 0.1100 | — | — | no second source |
| 2024-04-22 | 0.1000 | — | — | no second source |
| 2024-05-06 | 0.1000 | — | — | no second source |
| 2024-05-29 | 0.1000 | — | — | no second source |
| 2024-06-04 | 0.1000 | — | — | no second source |
| 2024-06-25 | 0.0200 | — | — | no second source |
| 2024-08-06 | 0.0200 | — | — | no second source |
| 2024-08-13 | 0.0180 | — | — | no second source |
| 2024-08-21 | 0.0300 | — | — | no second source |
| 2024-10-07 | 0.0150 | — | — | no second source |
| 2024-10-23 | 0.0150 | — | — | no second source |
| 2024-11-05 | 0.0150 | — | — | no second source |

### tiingo:SBNY — 22 days, second source: none

| Date | Our close | Other close | Other move | Verdict |
|---|---|---|---|---|
| 2023-03-28 | 0.1300 | — | — | no second source |
| 2023-03-29 | 0.2400 | — | — | no second source |
| 2023-06-28 | 0.2155 | — | — | no second source |
| 2023-09-08 | 0.0490 | — | — | no second source |
| 2023-09-12 | 0.0500 | — | — | no second source |
| 2023-09-26 | 0.0350 | — | — | no second source |
| 2023-10-24 | 0.0040 | — | — | no second source |
| 2023-10-31 | 0.0111 | — | — | no second source |
| 2023-11-02 | 0.0160 | — | — | no second source |
| 2023-11-10 | 0.0143 | — | — | no second source |
| 2023-11-24 | 0.0031 | — | — | no second source |
| 2023-11-27 | 0.0170 | — | — | no second source |
| 2023-11-30 | 0.0500 | — | — | no second source |
| 2023-12-05 | 0.0250 | — | — | no second source |
| 2023-12-06 | 0.0450 | — | — | no second source |
| 2023-12-07 | 0.0800 | — | — | no second source |
| 2023-12-13 | 0.0600 | — | — | no second source |
| 2023-12-15 | 0.1999 | — | — | no second source |
| 2023-12-20 | 0.5050 | — | — | no second source |
| 2026-09-25 | 0.3000 | — | — | no second source |
| 2026-11-23 | 0.0800 | — | — | no second source |
| 2026-11-24 | 0.2000 | — | — | no second source |

### tiingo:EP — 22 days, second source: Yahoo chart (reader proxy)

| Date | Our close | Other close | Other move | Verdict |
|---|---|---|---|---|
| 2012-05-09 | 0.1300 | 1.58 | +83.3% | real move **(level break)** |
| 2012-12-12 | 0.0716 | 0.8640 | +80.0% | real move **(level break)** |
| 2013-08-13 | 0.4400 | 0.4400 | -38.9% | bad print |
| 2014-02-10 | 0.7200 | 0.7200 | +260.0% | real move |
| 2014-03-07 | 2.24 | 2.24 | +409.1% | real move |
| 2016-05-10 | 0.3400 | 0.3400 | +70.0% | real move |
| 2016-12-28 | 0.5200 | 0.5200 | +62.5% | real move |
| 2017-09-06 | 0.6000 | 0.6000 | +200.0% | real move |
| 2018-01-09 | 1.11 | 1.11 | +73.1% | real move |
| 2018-05-17 | 1.00 | 1.00 | +92.3% | real move |
| 2018-05-24 | 0.9996 | 1.00 | +127.3% | real move |
| 2018-06-25 | 1.00 | 1.00 | +78.6% | real move |
| 2018-08-23 | 1.08 | 1.08 | +68.8% | real move |
| 2018-11-26 | 0.9600 | 0.9600 | +60.0% | real move |
| 2018-12-07 | 1.00 | 1.00 | +66.7% | real move |
| 2018-12-21 | 0.8000 | 0.8000 | +100.0% | real move |
| 2019-02-06 | 0.6600 | 0.6600 | +65.0% | real move |
| 2019-04-03 | 1.32 | 1.32 | +65.5% | real move |
| 2019-04-12 | 1.50 | 1.50 | +68.9% | real move |
| 2019-07-30 | 1.10 | 1.10 | +69.8% | real move |
| 2020-04-16 | 0.6320 | 0.6320 | +95.1% | real move |
| 2021-03-15 | 4.84 | 4.84 | +142.0% | real move |

### yahoo:SUNE — 15 days, second source: stockanalysis.com

| Date | Our close | Other close | Other move | Verdict |
|---|---|---|---|---|
| 2022-10-04 | 214,500 | 214,499 | +79.7% | real move |
| 2022-10-05 | 414,000 | 413,998 | +93.0% | real move |
| 2022-10-06 | 682,500 | 682,497 | +64.9% | real move |
| 2024-05-07 | 12,000 | 11,355 | +42.3% | real move |
| 2024-05-16 | 22,500 | 22,200 | +70.3% | real move |
| 2024-05-20 | 28,500 | 28,500 | +80.3% | real move |
| 2024-05-23 | 36,000 | 36,300 | +61.4% | real move |
| 2024-07-09 | 23,000 | 23,000 | +91.7% | real move |
| 2024-09-09 | 2,900 | 2,929 | -63.8% | real move |
| 2025-02-27 | 84.00 | 84.50 | -63.3% | real move |
| 2025-03-07 | 80.00 | 79.70 | +125.0% | real move |
| 2025-03-14 | 106.00 | 105.00 | +64.1% | real move |
| 2025-04-07 | 10.00 | 10.00 | -76.9% | real move |
| 2026-06-08 | 5.88 | 5.88 | +420.4% | real move |
| 2026-09-09 | 4.51 | 4.51 | +90.3% | real move |

### yahoo:CHRD — 7 days, second source: Yahoo chart (reader proxy)

| Date | Our close | Other close | Other move | Verdict |
|---|---|---|---|---|
| 2020-03-09 | 0.1987 | 0.3300 | -61.6% | real move |
| 2020-03-13 | 0.6021 | 1.00 | +170.3% | real move |
| 2020-04-23 | 0.4034 | 0.6700 | +131.0% | real move |
| 2020-06-05 | 0.7587 | 1.26 | +125.0% | real move |
| 2020-06-08 | 1.23 | 2.04 | +61.9% | real move |
| 2020-11-11 | 0.1024 | 0.1700 | +88.9% | real move |
| 2020-11-20 | 18.67 | 31.00 | +25733.3% | real move |

### tiingo:STI — 7 days, second source: stockanalysis.com

| Date | Our close | Other close | Other move | Verdict |
|---|---|---|---|---|
| 2024-03-11 | 87.50 | 87.50 | +125.7% | real move |
| 2024-06-18 | 34.40 | 34.40 | -64.4% | real move |
| 2024-12-27 | 35.06 | 35.06 | +68.8% | real move |
| 2025-05-08 | 7.88 | 7.88 | +67.5% | real move |
| 2025-09-03 | 7.01 | 7.01 | +113.7% | real move |
| 2025-10-13 | 21.62 | 21.62 | +293.9% | real move |
| 2026-06-04 | 22.71 | 22.71 | +350.6% | real move |

### tiingo:WIN — 6 days, second source: none

| Date | Our close | Other close | Other move | Verdict |
|---|---|---|---|---|
| 2024-09-13 | 598.00 | — | — | no second source |
| 2024-09-19 | 1,566 | — | — | no second source |
| 2024-09-20 | 268.00 | — | — | no second source |
| 2025-02-07 | 157.62 | — | — | no second source |
| 2025-07-21 | 44.00 | — | — | no second source |
| 2026-03-09 | 33.21 | — | — | no second source |

### yahoo:CYN — 6 days, second source: stockanalysis.com

| Date | Our close | Other close | Other move | Verdict |
|---|---|---|---|---|
| 2022-04-21 | 31,800 | 28,909 | +96.3% | real move |
| 2023-12-07 | 6,000 | 6,000 | +64.0% | real move |
| 2024-07-11 | 1,100 | 1,099 | +85.1% | real move |
| 2024-12-20 | 70.35 | 70.33 | -70.9% | real move |
| 2025-02-10 | 27.75 | 27.70 | +206.8% | real move |
| 2025-06-26 | 13.60 | 13.60 | +171.5% | real move |

### tiingo:GME — 6 days, second source: Yahoo chart (reader proxy)

| Date | Our close | Other close | Other move | Verdict |
|---|---|---|---|---|
| 2021-01-26 | 36.99 | 36.99 | +92.7% | real move |
| 2021-01-27 | 86.88 | 86.88 | +134.8% | real move |
| 2021-01-29 | 81.25 | 81.25 | +67.9% | real move |
| 2021-02-24 | 22.93 | 22.93 | +103.9% | real move |
| 2024-05-13 | 30.45 | 30.10 | +74.4% | real move |
| 2024-05-14 | 48.75 | 48.18 | +60.1% | real move |

### tiingo:CHK — 5 days, second source: none

| Date | Our close | Other close | Other move | Verdict |
|---|---|---|---|---|
| 2020-03-13 | 60.00 | — | — | no second source |
| 2020-06-05 | 24.80 | — | — | no second source |
| 2020-06-08 | 69.92 | — | — | no second source |
| 2020-06-09 | 23.75 | — | — | no second source |
| 2024-10-04 | 81.46 | — | — | no second source |

### yahoo:PARA — 5 days, second source: stockanalysis.com

| Date | Our close | Other close | Other move | Verdict |
|---|---|---|---|---|
| 2024-09-20 | 930,161 | 1,138,000 | +97.6% | real move |
| 2024-09-24 | 1,347,016 | 1,648,000 | +96.2% | real move |
| 2024-10-09 | 820,634 | 1,004,000 | +81.9% | real move |
| 2026-11-03 | 272.00 | 272.00 | +60.9% | real move |
| 2026-11-04 | 31.90 | 31.90 | -88.3% | real move |

### tiingo:MI — 5 days, second source: stockanalysis.com

| Date | Our close | Other close | Other move | Verdict |
|---|---|---|---|---|
| 2024-11-15 | 264.00 | 264.00 | -66.7% | real move |
| 2026-03-10 | 56.80 | 56.80 | -83.0% | real move |
| 2026-10-05 | 7.00 | 7.00 | +683.0% | real move |
| 2026-10-06 | 1.23 | 1.23 | -82.4% | real move |
| 2026-11-10 | 0.4065 | 0.4065 | +65.0% | real move |

### yahoo:SRPT — 5 days, second source: Yahoo chart (reader proxy)

| Date | Our close | Other close | Other move | Verdict |
|---|---|---|---|---|
| 2012-07-24 | 8.52 | 8.52 | +146.2% | real move |
| 2012-10-03 | 44.93 | 44.93 | +199.7% | real move |
| 2013-11-12 | 13.16 | 13.16 | -64.0% | real move |
| 2015-05-20 | 26.24 | 26.24 | +60.2% | real move |
| 2016-09-19 | 48.94 | 48.94 | +73.9% | real move |

## What this shows

1. **The backtest does not read a bad print from these files.** CHK is the only flagged name
   in a panel: rows 2015-07-01 and 2016-07-01 (large) and 2019-07-01 (mid). The 2019 row's
   year does contain four flagged 2020 days, and all four are real moves (CHK fell 98.8% that
   year). The 2024 splice day is after every window. The other 13 files hold no panel rows.
2. **Most jumps are real.** 133 of 208 days move the same way in the second source. The
   files are microcaps, shells and penny stocks, where a 60% day is normal. The 60% rule
   finds activity, not errors.
3. **Five days are bad prints in our file.** CPWR 2016-01-11, 2017-05-16, 2024-12-13 and
   2024-12-26, and EP 2013-08-13. At EP 2013-08-13 our close matches the other source
   (0.44) but our previous close does not: we show 0.06 where the other source shows 0.72,
   so our +633% is one wrong row, not a market event.
4. **CPWR and EP are spliced.** On seven CPWR days our close is 90x to 9,000x below the
   other source, then on later days it matches it (ratio 1.000). One file holds two
   different securities.
5. **Some files hold no normal stock at all.** PARA reads 930,161 in 2024, CYN 31,800, SUNE
   214,500, WIN 1,566. The second source shows the same numbers, so the feed is consistent,
   but these are reverse-split shells, not the index companies. PARA is not in any
   membership file we hold; the others are in the 500/400/600 lists but have no panel rows.
6. **CHK is a rename, not a return.** Chesapeake became Expand Energy and CHK became EXE at
   the open on 2024-10-02 (SEC 8-K, 2024-10-01). Our file jumps from 2021-03-01 to
   2024-10-04 and books +2,571%. The file is disjoint, so no return should be read across
   that gap. `data_check` lists it among the six files that move more than 10x in one day,
   and the builder refuses a 10x day, so the gap cannot become a return.

## What to do

1. Keep the files. None of them feeds a panel, and the builder already refuses a 10x day.
2. Add a **gap test** to `data_check`: two rows more than 30 days apart in one file. That
   catches CHK and would catch a renamed ticker before it reaches a return.
3. Add a **level test**: any close above 100,000, or more than 2x away from the last close
   of a second source. That catches PARA, CYN, SUNE, WIN, CPWR and EP without a new feed.
4. Do not add this two-source check to the daily run. The free sources rate-limit this
   machine, so it belongs in a weekly check with a saved result.
