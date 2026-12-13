# Why a member has no panel row

## S&P 500 (data/panel.csv)

Run 2026-12-13 14:24. Sources: `sp500_membership.csv` and `panel.csv`. No network.

518 of 801 names have at least one panel row. 283 have none. Each name appears once, under the first test it fails.

| Reason | Names |
|---|---|
| has a panel row | 518 |
| no CIK | 20 |
| no price file | 31 |
| price window ends early | 37 |
| no cached filing to test | 111 |
| filing cache unreadable | 0 |
| filing has no annual assets, net income and shares | 31 |
| filing has fewer than 3 usable years | 7 |
| other: price and filing look usable | 46 |

**no CIK** (20): BCR, CA, CELG, CVC, DFS, DWDP, FII, HAR, HNZ, HOT, IPG, JCP, LLTC, LXK, NFX, RRD, TFCF, TFCFA, TSS, WIN

**no price file** (31): ACE, ANSS, BBBY, BMC, BRCM, CBE, CDAY, CEPH, CPWR, DF, DISCA, EK, FSR, GR, IGT, JOYG, MEE, MOLX, NCC, NOVL ...

**price window ends early** (37): ADT, ALTR, APC, APOL, BEAM, BTU, CAM, CPGX, CSRA, DNB, DO, DTV, DV, EMC, FTR, INFO, KG, LIFE, MDP, MFE ...

**no cached filing to test** (111): AA, ACT, ADS, AES, AET, AIV, AKS, AMG, AN, ANDV, ANF, ANR, ARNC, ATVI, BHF, BIO, BLDR, BUD, BXLT, CCR ...

**filing has no annual assets, net income and shares** (31): ABNB, ACN, AOS, BF-B, COIN, CRWD, DASH, DELL, EL, ERIE, EXPE, FB, FOX, FOXA, GOOG, GOOGL, HRL, LEN, META, MKC ...

**filing has fewer than 3 usable years** (7): BG, BRK-B, CME, REGN, SOLV, SW, UPS

**other: price and filing look usable** (46): ACGL, AKAM, ALGN, APO, AXON, BAC, BHI, BX, CDW, CHTR, DLR, EIX, ESS, EVRG, EXE, EXPD, EXR, FSLR, FTV, HST ...

### How to read this

The panel is built from the SEC frames file. The reasons that name a cached filing use `cache/facts_*.json`, which covers fewer names than the frames did, so "no cached filing to test" means this machine cannot test it, not that the company has no filing. A name under "other" has a price, a filing and three or more usable years, so a rebuild should pick it up; if it does not, that is a bug in the build, not a data gap.

The 46 names under "other" are the ones to look at first. They have every file a row needs, yet they have no row, and several entered the index long ago (EIX, KO, PFE, WMB, BAC). So the gap is not only data availability: the name list in the panel is narrower than the membership file. A rebuild should add them. Until then, the row count is a floor, not the size of the index.

## S&P 400 (data/panel_mid.csv)

Run 2026-12-13 14:24. Sources: `sp400_membership.csv` and `panel_mid.csv`. No network.

428 of 889 names have at least one panel row. 461 have none. Each name appears once, under the first test it fails.

| Reason | Names |
|---|---|
| has a panel row | 428 |
| no CIK | 205 |
| no price file | 12 |
| price window ends early | 29 |
| no cached filing to test | 190 |
| filing cache unreadable | 0 |
| filing has no annual assets, net income and shares | 5 |
| filing has fewer than 3 usable years | 1 |
| other: price and filing look usable | 19 |

**no CIK** (205): ACC, AGP, AHL, AINV, AIRC, ALE, ALEX, ALTM, AMED, AOL, ASGN, ASNA, ATGE, ATML, ATW, AVNS, AZPN, BBG, BEAV, BERY ...

**no price file** (12): ANSS, BBBY, BID, CDAY, CHRD, CPWR, DF, SATS, SIVB, SPWR, TLAB, VAL

**price window ends early** (29): ALTR, BMR, CMA, CNL, CRC, CSC, CYN, DBD, DNB, ENDP, ESI, FTR, GPOR, GPRO, LTM, MDP, MRX, NE, PAY, SAIL ...

**no cached filing to test** (190): AA, AAON, ACHC, ACIW, ADS, AMCX, AMH, AN, ANF, ANR, APG, APOL, APPF, BCO, BFH, BGC, BHF, BIO, BLDR, BMRN ...

**filing has no annual assets, net income and shares** (5): AOS, ERIE, OKTA, TKO, UHS

**filing has fewer than 3 usable years** (1): IBKR

**other: price and filing look usable** (19): ALGN, BRO, CHD, EME, ESS, EXE, EXR, FTNT, GNRC, LYV, MPWR, MSCI, ODFL, REG, STE, TDY, TER, TRMB, UDR

### How to read this

The panel is built from the SEC frames file. The reasons that name a cached filing use `cache/facts_*.json`, which covers fewer names than the frames did, so "no cached filing to test" means this machine cannot test it, not that the company has no filing. A name under "other" has a price, a filing and three or more usable years, so a rebuild should pick it up; if it does not, that is a bug in the build, not a data gap.

The 19 names under "other" are the ones to look at first. They have every file a row needs, yet they have no row, and several entered the index long ago (BRO, CHD, ESS, EXE, MSCI). So the gap is not only data availability: the name list in the panel is narrower than the membership file. A rebuild should add them. Until then, the row count is a floor, not the size of the index.

