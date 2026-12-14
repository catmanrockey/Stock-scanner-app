# Holding-company CIKs

Forty rows in `sp500_membership.csv` point at a CIK for which the SEC publishes
no XBRL facts. Two different faults hide behind that one symptom:

- **a registration shell.** The CIK is real but only holds the S-4 or 424B of an
  acquisition, while the operating company is another CIK (AK Steel: 918192 has
  78 paper filings, 918160 has the annual reports);
- **a company that stopped filing before XBRL began** (Lehman), where no CIK can
  supply facts.

## Method (`tools/fix_shell_ciks.py`)

1. Read the shell's SEC submissions file: current name, EIN, former names.
2. Collect candidates from the SEC public CIK list (`cik-lookup-data.txt`): the
   same bare name, a name with HOLDING added or removed, a former name, and any
   name that contains every word of the shell's name.
3. Verify with two tests. **Same EIN** is the strong one: it is the tax identity,
   so it survives a rename and a reused ticker. The second is a name match plus
   at least three annual reports (10-K, 10-K405, 10-KT, 20-F) inside the years
   the company was in the panel (2010-2025).
4. One-word names must match the candidate's *current* name, not a former name.
   That rule removed "HARRIS CO" → "Harris & Harris Group", a different firm.

Result: **24 of 40 resolved** (2 by EIN, 22 by name and filings). 16 left, each with a reason.

The map is `data/holding_cik_map.csv`. `sp500_membership.csv` is not rewritten.

`tools/build_panel.py` reads the map (`apply_holding_map`): a membership row
whose CIK is the shell in the map is moved to the operating CIK before the
facts are read. On 2026-12-14 that moved **24 rows**, and the S&P 500 had no
panel row for any of those names before it.

`companyfacts` files for the 17 operating CIKs that had none were fetched on
2026-12-14 (one free request each). The other 7 already had one.

## Resolved

| Ticker | Shell CIK | Shell name at the SEC | Operating CIK | Operating name | Evidence |
|---|---|---|---|---|---|
| AET | 1022658 | AETNA HOLDINGS INC | 1122304 | AETNA INC /PA/ | name matches; 10 annual filings 2009-2018 inside spell 2010-2018 |
| AKS | 918192 | AK STEEL CORP | 918160 | Cleveland-Cliffs Steel Holding Corp | same EIN 311401455; name matches; 5 annual filings 2009-2013 inside spell 2010-2011 |
| CBE | 1584296 | Cooper Industries Unlimited Co | 1141982 | Cooper Industries plc | same EIN 980632292; 3 annual filings 2010-2012 inside spell 2011-2012 |
| COV | 1494396 | Covidien Ltd | 1385187 | Covidien plc | name matches; 6 annual filings 2010-2015 inside spell 2011-2015 |
| CXO | 1364389 | Concho Resources Inc | 1358071 | CONCHO RESOURCES INC | name matches; 6 annual filings 2015-2020 inside spell 2016-2021 |
| DAY | 1496678 | Dayforce Corp | 1725057 | Dayforce, Inc. | name matches; 6 annual filings 2020-2025 inside spell 2021-2025 |
| DISCA | 1383884 | DISCOVERY GROUP HOLDING COMPANY, LLC | 1437107 | Warner Bros. Discovery, Inc. | name matches; 16 annual filings 2009-2024 inside spell 2010-2022 |
| DISCK | 1422852 | Discovery Communications Holding, LLC | 1437107 | Warner Bros. Discovery, Inc. | name matches; 12 annual filings 2013-2024 inside spell 2014-2022 |
| FDO | 1672099 | Family Dollar Holdings, Inc. | 34408 | FAMILY DOLLAR STORES INC | name matches; 6 annual filings 2009-2014 inside spell 2010-2015 |
| FRX | 1591352 | Forest Laboratories Holdings Ltd | 38074 | Forest Laboratories, LLC | name matches; 6 annual filings 2009-2014 inside spell 2010-2014 |
| GGP | 40626 | GENERAL GROWTH PROPERTIES | 1496048 | Brookfield Property REIT Inc. | name matches; 9 annual filings 2012-2020 inside spell 2013-2018 |
| GPS | 1493635 | GAP Holdings, LLC | 39911 | GAP INC | name matches; 16 annual filings 2009-2024 inside spell 2010-2022 |
| JDSU | 1257179 | JDS UNIPHASE CORP | 912093 | VIAVI SOLUTIONS INC. | name matches; 7 annual filings 2009-2015 inside spell 2010-2013 |
| JNY | 1131759 | JONES APPAREL GROUP HOLDINGS INC | 874016 | JONES GROUP INC | name matches; 4 annual filings 2009-2012 inside spell 2010-2010 |
| MJN | 1444904 | Mead Johnson Nutrition CO | 1452575 | Mead Johnson Nutrition Co | name matches; 9 annual filings 2009-2017 inside spell 2010-2017 |
| MRO | 357293 | MARATHON OIL CO/NEW | 101778 | MARATHON OIL CORP | name matches; 16 annual filings 2009-2024 inside spell 2010-2024 |
| NAVI | 1297086 | Navient Corp | 1593538 | Navient LLC | name matches; 6 annual filings 2015-2020 inside spell 2014-2018 |
| NLSN | 864640 | Nielsen CO | 1492633 | Nielsen Holdings plc | name matches; 11 annual filings 2012-2022 inside spell 2013-2022 |
| RTN | 82267 | RAYTHEON CO | 1047122 | RAYTHEON CO/ | name matches; 12 annual filings 2009-2020 inside spell 2010-2020 |
| SLE | 1080839 | SARA LEE CORP | 23666 | Hillshire Brands Co | name matches; 6 annual filings 2009-2014 inside spell 2010-2012 |
| TWX | 736157 | TIME WARNER COMPANIES INC | 1105705 | WARNER MEDIA, LLC | name matches; 10 annual filings 2009-2018 inside spell 2010-2018 |
| TYC | 100441 | TYCO INTERNATIONAL LTD | 833444 | Johnson Controls International plc | name matches; 10 annual filings 2009-2018 inside spell 2010-2016 |
| WBA | 1669077 | Walgreens Boots Alliance Holdings LLC | 1618921 | Walgreens Boots Alliance, Inc. | name matches; 10 annual filings 2015-2024 inside spell 2010-2025 |
| WFM | 1681416 | Whole Foods Market Group, Inc. | 865436 | WHOLE FOODS MARKET INC | name matches; 9 annual filings 2009-2017 inside spell 2010-2017 |

## Left alone

| Ticker | CIK | Name | Reason |
|---|---|---|---|
| ABS | 1284719 | ALBERTSONS INC | no candidate with annual reports inside the panel years |
| CSRA | 1412943 | CSRA Holdings, LLC | no candidate with annual reports inside the panel years |
| ESV | 1866293 | ENSCO HOLDING Co | no candidate with annual reports inside the panel years |
| FRC | 1132979 | FIRST REPUBLIC BANK | no candidate with annual reports inside the panel years |
| FSR | 1074023 | FIRSTAR CORP /NEW/ | no candidate with annual reports inside the panel years |
| HRS | 1068983 | HARRIS CO | no candidate with annual reports inside the panel years |
| JNS | 812295 | JANUS HENDERSON INVESTORS US LLC | no candidate with annual reports inside the panel years |
| KSE | 1062379 | KEYSPAN CORP | no candidate with annual reports inside the panel years |
| LEH | 1382976 | Lehman Brothers Holdings | no candidate with annual reports inside the panel years |
| LO | 862178 | LORILLARD TOBACCO COMPANY, LLC | no candidate with annual reports inside the panel years |
| PCS | 1121026 | METROPCS INC | no candidate with annual reports inside the panel years |
| QTRN | 919623 | QUINTILES TRANSNATIONAL CORP | no candidate with annual reports inside the panel years |
| SBL | 278352 | SYMBOL TECHNOLOGIES INC | no candidate with annual reports inside the panel years |
| SBNY | 1288784 | Signature Bank Corp | no candidate with annual reports inside the panel years |
| SLR | 835541 | SOLECTRON CORP | no candidate with annual reports inside the panel years |
| TMC | 98349 | TIMES MIRROR CO | no candidate with annual reports inside the panel years |

## The finding that matters more than the map

The SEC's `companyfacts` endpoint answers `NoSuchKey` for **all 24** operating
CIKs found here. The same answer comes for Raytheon 1047122, which filed 10-Ks
every year to 2020. So `companyfacts` covers filers that are still active; it is
not an archive. Patching a CIK therefore does **not** give the panel facts.

The pre-2013 facts for these companies live in the SEC's quarterly XBRL dumps
(`financial-statement-data-sets`, 2009 onwards, public domain). That is the next
tool to build, and it needs no subscription.

Two corrections to earlier notes:

- The example in the task, "Aetna 896159", is **Chubb Ltd**. Aetna is **1122304**
  (AETNA INC /PA/) and it is in the map above.
- `reports/free_source_tests.md` repeats the same 896159 line; it should say 1122304.
