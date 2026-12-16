# Why a member has no panel row

## S&P 500 (data/panel.csv)

Run 2026-12-16 03:04. Sources: `sp500_membership.csv` and `panel.csv`. No network.

664 of 778 names have at least one panel row. 114 have none. Each name appears once, under the first test it fails in the older facts cache.

| Reason | Names |
|---|---|
| has a panel row | 664 |
| no CIK | 6 |
| no price file | 22 |
| price window ends early | 42 |
| no cached filing to test | 15 |
| filing cache unreadable | 0 |
| filing has no annual assets, net income and shares | 12 |
| filing has fewer than 3 usable years | 5 |
| other: price and filing look usable | 12 |

**no CIK** (6): CVC, DWDP, FII, HAR, TFCF, TFCFA

**no price file** (22): ANSS, BMC, BRCM, CBE, CEPH, CHK, CPWR, DF, DISCA, EK, GR, MEE, MOLX, NOVL, NYX, PCP, POM, PTV, SIVB, SLE ...

**price window ends early** (42): ADT, ALTR, APC, APOL, BBBY, BEAM, BTU, CA, CAM, CPGX, CSRA, DNB, DO, DTV, DV, EMC, FTR, HFC, INFO, KG ...

**no cached filing to test** (15): AKS, ANF, CXO, DAY, EP, ESV, FRC, GGP, JNS, LO, MIL, MNK, POOL, SEE, SUN

**filing has no annual assets, net income and shares** (12): ANR, BXLT, ERIE, EVHC, MTCH, NYT, PCL, SEDG, SKYD, STZ, TSN, UA

**filing has fewer than 3 usable years** (5): AYE, GENZ, KFT, NSM, NVLS

**other: price and filing look usable** (12): AA, AIV, BHF, CZR, FTI, HOT, ITT, LLTC, MWW, ODP, OI, RSH

### How to read this

The panel is built from the HF facts layer and cached companyfacts. The reasons that name a cached filing use the older `cache/facts_*.json` cache, so "no cached filing to test" means that cache cannot test it, not that the company has no filing. A name under "other" has a price, a filing and three or more usable years in that older cache; the current panel source may still lack assets, net income or a usable share count, so "other" is a name to check, not proof of a build bug.

The 12 names under "other" are worth checking first. They have every file a row needs in the older cache, but the current HF facts layer or price window may still block a row. Several entered the index long ago (ITT, ODP, AA, RSH, LLTC). The row count is a floor against the full membership list, not a statement that every other name can be built.

## S&P 400 (data/panel_mid.csv)

Run 2026-12-16 03:04. Sources: `sp400_membership.csv` and `panel_mid.csv`. No network.

472 of 889 names have at least one panel row. 417 have none. Each name appears once, under the first test it fails in the older facts cache.

| Reason | Names |
|---|---|
| has a panel row | 472 |
| no CIK | 86 |
| no price file | 42 |
| price window ends early | 45 |
| no cached filing to test | 141 |
| filing cache unreadable | 0 |
| filing has no annual assets, net income and shares | 22 |
| filing has fewer than 3 usable years | 8 |
| other: price and filing look usable | 73 |

**no CIK** (86): ALE, ALTM, AOL, ATW, AVNS, AZPN, BERY, CAA, CAB, CDK, CEB, CHFC, CHX, CIT, CLC, CMD, CONE, CPE, CST, CYT ...

**no price file** (42): AGP, AIRC, ANSS, ATGE, BIVV, BLD, BRE, CADE, CCP, CDAY, CHK, CHRD, CIVI, CPWR, CVET, DF, FYBR, HTSI, IAA, KATE ...

**price window ends early** (45): ALTR, AMED, ASGN, BBBY, BMR, CCMP, CMA, CNL, CRC, CSC, CTB, CYN, DBD, DNB, ENDP, ENH, ESI, FTR, GPOR, GPRO ...

**no cached filing to test** (141): AAON, ACHC, AINV, ALEX, AMCX, AN, ANF, APG, BID, BLDR, BRCD, BRKR, BWXT, CABO, CARS, CAVA, CCK, CLB, CLGX, CMP ...

**filing has no annual assets, net income and shares** (22): AMH, ANR, AOS, APOL, APPF, BGC, BIO, CHWY, CNM, DBX, ERIE, EVR, NYT, OKTA, PBF, PLNT, SEDG, TKO, UAA, UHS ...

**filing has fewer than 3 usable years** (8): CART, COKE, IBKR, LM, PNFP, SCHL, VSH, WLY

**other: price and filing look usable** (73): AA, ACIW, ADS, ALGN, BCO, BFH, BHF, BMRN, BMS, BRO, BURL, BYD, CAKE, CG, CHD, CUBE, CYTK, DAR, DRE, DRQ ...

### How to read this

The panel is built from the HF facts layer and cached companyfacts. The reasons that name a cached filing use the older `cache/facts_*.json` cache, so "no cached filing to test" means that cache cannot test it, not that the company has no filing. A name under "other" has a price, a filing and three or more usable years in that older cache; the current panel source may still lack assets, net income or a usable share count, so "other" is a name to check, not proof of a build bug.

The 73 names under "other" are worth checking first. They have every file a row needs in the older cache, but the current HF facts layer or price window may still block a row. Several entered the index long ago (ACIW, ADS, BCO, BFH, BRO). The row count is a floor against the full membership list, not a statement that every other name can be built.

