# Why a member has no panel row

> **This run is from 2026-12-13 and its counts are old.** It lists 801 names of
> the file as it stood then; today's panel holds 669 names of 881. Run
> `python tools/build_panel.py --reasons` to regenerate it against the current
> panel. Until then, read the 212 names with no row from
> `reports/missing_prices.md` (measured 2026-12-14).

## S&P 500 (data/panel.csv)

Run 2026-12-13 17:43. Sources: `sp500_membership.csv` and `panel.csv`. No network.

638 of 801 names have at least one panel row. 163 have none. Each name appears once, under the first test it fails.

| Reason | Names |
|---|---|
| has a panel row | 638 |
| no CIK | 6 |
| no price file | 32 |
| price window ends early | 41 |
| no cached filing to test | 73 |
| filing cache unreadable | 0 |
| filing has no annual assets, net income and shares | 9 |
| filing has fewer than 3 usable years | 0 |
| other: price and filing look usable | 2 |

**no CIK** (6): CVC, DWDP, FII, HAR, TFCF, TFCFA

**no price file** (32): ACE, ANSS, BBBY, BMC, BRCM, CBE, CDAY, CEPH, CHK, CPWR, DF, DISCA, EK, FSR, GR, IGT, JOYG, MEE, MOLX, NCC ...

**price window ends early** (41): ADT, ALTR, APC, APOL, BEAM, BTU, CA, CAM, CPGX, CSRA, DNB, DO, DTV, DV, EMC, FTR, INFO, KG, LIFE, LXK ...

**no cached filing to test** (73): AA, AET, AIV, AKS, AN, ANF, ANR, ARNC, BCR, BLDR, BUD, BXLT, CCR, CELG, COV, CPRI, CXO, DAY, DISCK, EP ...

**filing has no annual assets, net income and shares** (9): ERIE, LEN, MKC, NWS, NWSA, SKYD, SPG, STZ, TSN

**other: price and filing look usable** (2): BHI, PCLN

### How to read this

The panel is built from the SEC frames file. The reasons that name a cached filing use `cache/facts_*.json`, which covers fewer names than the frames did, so "no cached filing to test" means this machine cannot test it, not that the company has no filing. A name under "other" has a price, a filing and three or more usable years, so a rebuild should pick it up; if it does not, that is a bug in the build, not a data gap.

The 2 names under "other" are the ones to look at first. They have every file a row needs, yet they have no row, and several entered the index long ago (BHI, PCLN). So the gap is not only data availability: the name list in the panel is narrower than the membership file. A rebuild should add them. Until then, the row count is a floor, not the size of the index.

## S&P 400 (data/panel_mid.csv)

Run 2026-12-13 17:43. Sources: `sp400_membership.csv` and `panel_mid.csv`. No network.

428 of 889 names have at least one panel row. 461 have none. Each name appears once, under the first test it fails.

| Reason | Names |
|---|---|
| has a panel row | 428 |
| no CIK | 105 |
| no price file | 112 |
| price window ends early | 29 |
| no cached filing to test | 190 |
| filing cache unreadable | 0 |
| filing has no annual assets, net income and shares | 5 |
| filing has fewer than 3 usable years | 1 |
| other: price and filing look usable | 19 |

**no CIK** (105): AINV, ALE, ALTM, AOL, ATW, AVNS, AZPN, BERY, BIVV, BRCD, BRE, CAA, CAB, CADE, CDK, CEB, CHFC, CHX, CIT, CLC ...

**no price file** (112): ACC, AGP, AHL, AIRC, ALEX, AMED, ANSS, ASGN, ASNA, ATGE, ATML, BBBY, BBG, BEAV, BID, BKS, BLD, BOBE, BWLD, BYI ...

**price window ends early** (29): ALTR, BMR, CMA, CNL, CRC, CSC, CYN, DBD, DNB, ENDP, ESI, FTR, GPOR, GPRO, LTM, MDP, MRX, NE, PAY, SAIL ...

**no cached filing to test** (190): AA, AAON, ACHC, ACIW, ADS, AMCX, AMH, AN, ANF, ANR, APG, APOL, APPF, BCO, BFH, BGC, BHF, BIO, BLDR, BMRN ...

**filing has no annual assets, net income and shares** (5): AOS, ERIE, OKTA, TKO, UHS

**filing has fewer than 3 usable years** (1): IBKR

**other: price and filing look usable** (19): ALGN, BRO, CHD, EME, ESS, EXE, EXR, FTNT, GNRC, LYV, MPWR, MSCI, ODFL, REG, STE, TDY, TER, TRMB, UDR

### How to read this

The panel is built from the SEC frames file. The reasons that name a cached filing use `cache/facts_*.json`, which covers fewer names than the frames did, so "no cached filing to test" means this machine cannot test it, not that the company has no filing. A name under "other" has a price, a filing and three or more usable years, so a rebuild should pick it up; if it does not, that is a bug in the build, not a data gap.

The 19 names under "other" are the ones to look at first. They have every file a row needs, yet they have no row, and several entered the index long ago (BRO, CHD, ESS, EXE, MSCI). So the gap is not only data availability: the name list in the panel is narrower than the membership file. A rebuild should add them. Until then, the row count is a floor, not the size of the index.

