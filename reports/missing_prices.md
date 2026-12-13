# S&P 500 members with no panel row

Measured 2026-12-13 from `sp500_membership.csv`, `cache/` and `data/panel.csv`. **150** members have no row; **31** of them have no price file at all.

150 could hold a row.

A renamed company is not listed when its price history is under the new
symbol; `data/ticker_changes.csv` records each change.

| Reason | Names |
|---|---|
| price window ends early | 42 |
| no price file | 31 |
| filing has no annual assets, net income and shares | 28 |
| no cached filing to test | 24 |
| other: price and filing look usable | 14 |
| no CIK | 6 |
| filing has fewer than 3 usable years | 5 |

| Ticker | In the index | Reason | Renamed to | Can hold a row |
|---|---|---|---|---|
| AYE | 2000-12-11 to 2011-02-25 | filing has fewer than 3 usable years |  | yes |
| GENZ | 2001-12-14 to 2011-04-01 | filing has fewer than 3 usable years |  | yes |
| KFT | 2007-03-30 to 2012-10-02 | filing has fewer than 3 usable years | MDLZ | yes |
| NSM | 1976-12-09 to 2011-09-23 | filing has fewer than 3 usable years |  | yes |
| NVLS | 2000-06-19 to 2012-06-05 | filing has fewer than 3 usable years |  | yes |
| ANF | 2007-03-29 to 2013-12-23 | filing has no annual assets, net income and shares |  | yes |
| ANR | 2011-06-01 to 2012-10-02 | filing has no annual assets, net income and shares |  | yes |
| BUD | 1976-07-01 to 2026-12-12 | filing has no annual assets, net income and shares |  | yes |
| BXLT | 2015-07-01 to 2016-06-03 | filing has no annual assets, net income and shares |  | yes |
| CCR | 1997-06-17 to 2026-12-12 | filing has no annual assets, net income and shares |  | yes |
| DELL | 2024-09-23 to 2026-12-13 | filing has no annual assets, net income and shares |  | yes |
| EP | 1999-10-26 to 2012-05-17 | filing has no annual assets, net income and shares |  | yes |
| ERIE | 2024-09-23 to 2026-12-13 | filing has no annual assets, net income and shares |  | yes |
| EVHC | 2016-12-02 to 2018-10-11 | filing has no annual assets, net income and shares |  | yes |
| JEC | 2007-10-26 to 2026-12-12 | filing has no annual assets, net income and shares |  | yes |
| LEN | 2005-10-04 to 2026-12-13 | filing has no annual assets, net income and shares |  | yes |
| MIL | 1988-07-14 to 2010-07-14 | filing has no annual assets, net income and shares |  | yes |
| MKC | 2003-03-21 to 2026-12-13 | filing has no annual assets, net income and shares |  | yes |
| MNK | 2014-08-19 to 2017-07-26 | filing has no annual assets, net income and shares |  | yes |
| MTCH | 2021-09-20 to 2026-03-23 | filing has no annual assets, net income and shares |  | yes |
| NWS | 2015-09-21 to 2026-12-13 | filing has no annual assets, net income and shares |  | yes |
| NWSA | 2013-07-01 to 2026-12-13 | filing has no annual assets, net income and shares |  | yes |
| NYT | 1984-11-23 to 2010-12-17 | filing has no annual assets, net income and shares |  | yes |
| POOL | 2020-10-07 to 2026-06-22 | filing has no annual assets, net income and shares |  | yes |
| SEDG | 2021-12-20 to 2023-12-18 | filing has no annual assets, net income and shares |  | yes |
| SEE | 1998-04-01 to 2023-12-18 | filing has no annual assets, net income and shares |  | yes |
| SKYD | 1994-09-30 to 2026-12-13 | filing has no annual assets, net income and shares |  | yes |
| SPG | 2002-06-26 to 2026-12-13 | filing has no annual assets, net income and shares |  | yes |
| STZ | 2005-07-05 to 2026-12-13 | filing has no annual assets, net income and shares |  | yes |
| SUN | 1970-01-02 to 2012-10-10 | filing has no annual assets, net income and shares |  | yes |
| TAP | 1976-07-01 to 2026-09-21 | filing has no annual assets, net income and shares |  | yes |
| TSN | 2005-08-11 to 2026-12-13 | filing has no annual assets, net income and shares |  | yes |
| UA | 2016-04-08 to 2022-06-21 | filing has no annual assets, net income and shares | UAA | yes |
| CVC | 2010-12-20 to 2016-06-22 | no CIK |  | yes |
| DWDP | 2017-09-01 to 2019-06-03 | no CIK |  | yes |
| FII | 2003-04-16 to 2013-01-02 | no CIK |  | yes |
| HAR | 2006-02-01 to 2017-03-16 | no CIK |  | yes |
| TFCF | 2000-01-01 to 2019-03-20 | no CIK |  | yes |
| TFCFA | 2000-01-01 to 2019-03-20 | no CIK |  | yes |
| AET | 1976-07-01 to 2018-12-03 | no cached filing to test |  | yes |
| AKS | 2008-07-01 to 2011-12-16 | no cached filing to test |  | yes |
| COV | 2011-03-01 to 2015-01-27 | no cached filing to test |  | yes |
| CXO | 2016-02-22 to 2021-01-21 | no cached filing to test |  | yes |
| DAY | 2021-09-20 to 2026-02-09 | no cached filing to test |  | yes |
| DISCK | 2014-08-07 to 2022-04-11 | no cached filing to test |  | yes |
| ESV | 2012-07-31 to 2016-03-30 | no cached filing to test |  | yes |
| FDO | 2001-08-06 to 2015-07-08 | no cached filing to test |  | yes |
| FRC | 2019-01-02 to 2023-05-04 | no cached filing to test |  | yes |
| FRX | 2000-11-22 to 2014-07-01 | no cached filing to test |  | yes |
| GGP | 2013-12-10 to 2018-08-28 | no cached filing to test |  | yes |
| GPS | 2000-01-01 to 2022-02-03 | no cached filing to test | GAP | yes |
| HRS | 2008-09-16 to 2026-12-12 | no cached filing to test |  | yes |
| JDSU | 2000-07-27 to 2013-12-23 | no cached filing to test |  | yes |
| JNS | 2000-07-13 to 2011-11-18 | no cached filing to test |  | yes |
| LO | 2008-06-11 to 2015-06-11 | no cached filing to test |  | yes |
| MJN | 2009-12-21 to 2017-06-19 | no cached filing to test |  | yes |
| MRO | 1970-01-02 to 2024-11-26 | no cached filing to test |  | yes |
| NAVI | 2014-05-01 to 2018-06-05 | no cached filing to test |  | yes |
| NLSN | 2013-07-09 to 2022-10-12 | no cached filing to test |  | yes |
| RTN | 1970-01-02 to 2020-04-06 | no cached filing to test |  | yes |
| TWX | 1999-01-04 to 2018-06-20 | no cached filing to test |  | yes |
| WBA | 1979-10-11 to 2025-08-28 | no cached filing to test |  | yes |
| WFM | 2006-01-03 to 2017-08-29 | no cached filing to test |  | yes |
| ACE | 2000-01-01 to 2016-01-19 | no price file |  | yes |
| ANSS | 2017-06-19 to 2025-07-18 | no price file |  | yes |
| BMC | 1998-10-01 to 2013-09-10 | no price file |  | yes |
| BRCM | 2000-07-03 to 2016-02-01 | no price file |  | yes |
| CBE | 2011-11-23 to 2012-12-03 | no price file |  | yes |
| CDAY | 2021-09-20 to 2026-12-12 | no price file |  | yes |
| CEPH | 2008-11-17 to 2011-10-14 | no price file |  | yes |
| CHK | 2006-03-03 to 2018-03-19 | no price file |  | yes |
| CPWR | 1999-01-04 to 2011-12-31 | no price file |  | yes |
| DF | 2006-04-03 to 2013-05-23 | no price file |  | yes |
| DISCA | 2000-01-01 to 2022-04-11 | no price file |  | yes |
| EK | 2000-01-01 to 2010-12-17 | no price file |  | yes |
| FSR | 1998-12-11 to 2026-12-12 | no price file |  | yes |
| GR | 1970-01-02 to 2012-07-31 | no price file |  | yes |
| IGT | 2001-09-04 to 2014-06-20 | no price file |  | yes |
| JOYG | 2011-02-25 to 2026-12-12 | no price file |  | yes |
| MEE | 2008-06-23 to 2011-06-01 | no price file |  | yes |
| MOLX | 1999-12-01 to 2013-12-10 | no price file |  | yes |
| NCC | 1994-09-30 to 2026-12-12 | no price file |  | yes |
| NOVL | 1991-11-01 to 2011-04-27 | no price file |  | yes |
| NYX | 2007-10-25 to 2013-11-13 | no price file |  | yes |
| PCL | 2002-01-17 to 2016-02-22 | no price file |  | yes |
| PCP | 2007-06-01 to 2016-02-01 | no price file |  | yes |
| POM | 2007-11-09 to 2016-03-30 | no price file |  | yes |
| PTV | 1999-11-05 to 2010-11-17 | no price file |  | yes |
| SIVB | 2018-03-19 to 2023-03-15 | no price file |  | yes |
| SLE | 2000-01-01 to 2012-06-29 | no price file |  | yes |
| TLAB | 1995-07-03 to 2011-12-20 | no price file |  | yes |
| TYC | 2010-08-26 to 2016-09-06 | no price file |  | yes |
| WFR | 2000-01-01 to 2011-12-16 | no price file |  | yes |
| WLP | 1999-06-09 to 2026-12-12 | no price file |  | yes |
| AA | 2000-01-01 to 2016-11-01 | other: price and filing look usable |  | yes |
| ACT | 1999-04-12 to 2026-12-12 | other: price and filing look usable |  | yes |
| AIV | 2003-03-14 to 2020-12-21 | other: price and filing look usable |  | yes |
| BHF | 2017-08-07 to 2019-04-02 | other: price and filing look usable |  | yes |
| BHI | 2000-01-01 to 2017-07-07 | other: price and filing look usable |  | yes |
| CZR | 2021-03-22 to 2025-09-22 | other: price and filing look usable |  | yes |
| FTI | 2017-01-17 to 2021-02-12 | other: price and filing look usable |  | yes |
| HOT | 2000-11-17 to 2016-09-22 | other: price and filing look usable |  | yes |
| ITT | 1970-01-02 to 2011-10-31 | other: price and filing look usable |  | yes |
| LLTC | 2000-04-03 to 2017-03-13 | other: price and filing look usable |  | yes |
| MWW | 2001-06-04 to 2011-12-16 | other: price and filing look usable |  | yes |
| ODP | 1999-06-24 to 2010-12-17 | other: price and filing look usable |  | yes |
| PCLN | 2009-11-03 to 2026-12-12 | other: price and filing look usable |  | yes |
| RSH | 2000-01-01 to 2011-06-30 | other: price and filing look usable |  | yes |
| ADT | 2012-10-01 to 2016-05-03 | price window ends early |  | yes |
| ALTR | 2000-04-18 to 2015-12-29 | price window ends early |  | yes |
| APC | 1997-07-28 to 2019-08-09 | price window ends early |  | yes |
| APOL | 2002-05-15 to 2013-07-01 | price window ends early |  | yes |
| BBBY | 1999-10-01 to 2017-07-26 | price window ends early |  | yes |
| BEAM | 1970-01-02 to 2014-05-01 | price window ends early |  | yes |
| BTU | 2000-01-01 to 2014-09-20 | price window ends early |  | yes |
| CA | 1987-07-09 to 2018-11-06 | price window ends early |  | yes |
| CAM | 2008-01-29 to 2016-04-04 | price window ends early |  | yes |
| CPGX | 2015-07-02 to 2016-07-05 | price window ends early |  | yes |
| CSRA | 2015-11-30 to 2018-04-04 | price window ends early |  | yes |
| DNB | 2008-12-02 to 2017-04-05 | price window ends early |  | yes |
| DO | 2009-02-26 to 2016-09-30 | price window ends early |  | yes |
| DTV | 2006-12-04 to 2015-07-29 | price window ends early |  | yes |
| DV | 2000-01-01 to 2012-10-01 | price window ends early |  | yes |
| EMC | 1996-03-28 to 2016-09-08 | price window ends early |  | yes |
| FTR | 2001-02-27 to 2017-03-20 | price window ends early |  | yes |
| INFO | 2017-06-02 to 2022-03-02 | price window ends early |  | yes |
| KG | 2000-10-03 to 2010-12-17 | price window ends early |  | yes |
| LIFE | 2008-11-24 to 2014-01-24 | price window ends early |  | yes |
| LXK | 1999-08-13 to 2012-10-01 | price window ends early |  | yes |
| MDP | 1970-01-02 to 2011-01-03 | price window ends early |  | yes |
| MFE | 2008-12-23 to 2011-02-28 | price window ends early |  | yes |
| MI | 2002-02-11 to 2011-07-05 | price window ends early |  | yes |
| MMI | 2011-01-04 to 2012-05-21 | price window ends early |  | yes |
| MON | 2002-08-14 to 2018-06-07 | price window ends early |  | yes |
| NE | 2011-01-18 to 2015-07-20 | price window ends early |  | yes |
| NFX | 2010-12-20 to 2019-02-15 | price window ends early |  | yes |
| PCS | 2009-06-29 to 2013-04-30 | price window ends early |  | yes |
| PGN | 1989-08-24 to 2012-07-02 | price window ends early |  | yes |
| PLL | 1987-12-31 to 2015-08-28 | price window ends early |  | yes |
| S | 1989-07-27 to 2013-07-08 | price window ends early |  | yes |
| SBNY | 2021-12-20 to 2023-03-15 | price window ends early |  | yes |
| SE | 2007-01-03 to 2017-02-28 | price window ends early |  | yes |
| SHLD | 2005-03-28 to 2012-09-05 | price window ends early |  | yes |
| SII | 2006-10-02 to 2010-08-26 | price window ends early |  | yes |
| SPLS | 1998-10-07 to 2017-09-18 | price window ends early |  | yes |
| STI | 1988-05-05 to 2019-12-09 | price window ends early |  | yes |
| TE | 2001-10-10 to 2016-07-01 | price window ends early |  | yes |
| UA-C | 2016-04-08 to 2026-12-12 | price window ends early |  | yes |
| WCG | 2018-09-17 to 2020-01-28 | price window ends early |  | yes |
| WIN | 2006-07-18 to 2015-04-07 | price window ends early |  | yes |

Regenerate with `python tools/missing_prices.py`.
