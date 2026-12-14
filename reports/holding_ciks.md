# Holding-company CIKs

A row whose CIK belongs to a shell created for an acquisition can never
get a fundamental. This page lists the rows that were repaired, and the
ones that were left, with the reason.

Rows repaired by the fixer: **0**. Rows it left: **40**. Since then **24** of
the 40 have a verified replacement in `data/holding_cik_map.csv`, and 19 of
those 24 names now build a panel row.


## Left alone

> **Read this table with the date in mind.** It is the list the fixer left
> after its first pass. Since then 24 of these rows were matched (the table is
> in `data/holding_cik_map.csv`) and `tools/build_panel.py` reads that map, so
> 19 of the 24 names now build a panel row: AET, AKS, COV, CXO, DAY, DISCK, FDO,
> FRX, GGP, GPS, JDSU, MJN, MRO, NAVI, NLSN, RTN, TWX, WBA, WFM. Five still do
> not: CBE, DISCA, JNY, SLE, TYC. A reason below names the first pass, not
> tonight's state.

| Ticker | CIK | Name | Why |
|---|---|---|---|
| ABS | 1284719 | ALBERTSONS INC | not a holding company |
| AET | 1022658 | AETNA HOLDINGS INC | no matching filer with facts |
| AKS | 918192 | AK STEEL CORP | not a holding company |
| CBE | 1584296 | Cooper Industries Unlimited Co | not a holding company |
| COV | 1494396 | Covidien Ltd | not a holding company |
| CSRA | 1412943 | CSRA Holdings, LLC | no matching filer with facts |
| CXO | 1364389 | Concho Resources Inc | not a holding company |
| DAY | 1496678 | Dayforce Corp | not a holding company |
| DISCA | 1383884 | DISCOVERY GROUP HOLDING COMPANY, LLC | no matching filer with facts |
| DISCK | 1422852 | Discovery Communications Holding, LLC | no matching filer with facts |
| ESV | 1866293 | ENSCO HOLDING Co | no matching filer with facts |
| FDO | 1672099 | Family Dollar Holdings, Inc. | no matching filer with facts |
| FRC | 1132979 | FIRST REPUBLIC BANK | not a holding company |
| FRX | 1591352 | Forest Laboratories Holdings Ltd | no matching filer with facts |
| FSR | 1074023 | FIRSTAR CORP /NEW/ | not a holding company |
| GGP | 40626 | GENERAL GROWTH PROPERTIES | not a holding company |
| GPS | 1493635 | GAP Holdings, LLC | no matching filer with facts |
| HRS | 1068983 | HARRIS CO | not a holding company |
| JDSU | 1257179 | JDS UNIPHASE CORP | not a holding company |
| JNS | 812295 | JANUS HENDERSON INVESTORS US LLC | not a holding company |
| JNY | 1131759 | JONES APPAREL GROUP HOLDINGS INC | no matching filer with facts |
| KSE | 1062379 | KEYSPAN CORP | not a holding company |
| LEH | 1382976 | Lehman Brothers Holdings | no matching filer with facts |
| LO | 862178 | LORILLARD TOBACCO COMPANY, LLC | not a holding company |
| MJN | 1444904 | Mead Johnson Nutrition CO | not a holding company |
| MRO | 357293 | MARATHON OIL CO/NEW | not a holding company |
| NAVI | 1297086 | Navient Corp | not a holding company |
| NLSN | 864640 | Nielsen CO | not a holding company |
| PCS | 1121026 | METROPCS INC | not a holding company |
| QTRN | 919623 | QUINTILES TRANSNATIONAL CORP | not a holding company |
| RTN | 82267 | RAYTHEON CO | not a holding company |
| SBL | 278352 | SYMBOL TECHNOLOGIES INC | not a holding company |
| SBNY | 1288784 | Signature Bank Corp | not a holding company |
| SLE | 1080839 | SARA LEE CORP | not a holding company |
| SLR | 835541 | SOLECTRON CORP | not a holding company |
| TMC | 98349 | TIMES MIRROR CO | not a holding company |
| TWX | 736157 | TIME WARNER COMPANIES INC | not a holding company |
| TYC | 100441 | TYCO INTERNATIONAL LTD | not a holding company |
| WBA | 1669077 | Walgreens Boots Alliance Holdings LLC | no matching filer with facts |
| WFM | 1681416 | Whole Foods Market Group, Inc. | not a holding company |
