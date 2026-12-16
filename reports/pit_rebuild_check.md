# Point-in-time rebuild check: corrected panel applied

Checked 2026-12-16. This is a data-quality and bug-fix pass. The freeze stays in
force: no new signal, weight, score, rank, bucket or buy-zone test was run. The
same 2,062-method grid and the same frozen four-signal mix were recomputed on
the corrected panel, and the frozen record and dependent reports were refreshed.

## What was applied

`data/panel.csv` is the corrected panel rebuilt with the local HF facts layer
and cached companyfacts, with no SEC frames, after a cleanup of duplicate
membership rows and a weighted-share fallback:

```bash
.venv/bin/python tools/build_panel.py --facts hf --out /tmp/panel_hf_final.csv
```

The build had **0 rows** whose `facts_source` contains `frames`. The output was
copied to `data/panel.csv`; the previous panels are kept in git.

## Membership cleanup

`sp500_membership.csv` carried 20 old-ticker rows for the same company spell as
a current or successor ticker row. That double-counted the company and gave
524 members on 2019-07-01. The old rows were removed: ACT, BHI, CCR, CDAY, COG,
DLPH, FB, FLT, HRS, JEC, JOYG, KORS, LUK, PCLN, RE, SATS, TSO, UA-C, WLP and
WLTW. Three stale end dates stamped at build time were set to the real end:
BUD 2008-11-18, FSR 2001-02-26 and NCC 2008-12-31. `sp500_membership.csv` now
has 861 rows and 778 names in 2010-2025. The July member counts for 2010-2025
are 484, 488, 490, 490, 494, 499, 501, 500, 503, 505, 504, 504, 501, 501, 502
and 503. The 2019 count is **505**, not 524. No row ends on 2026-12-12, and
within 2010-2025 no two non-class share rows overlap on the same company CIK
(pre-2010 MRK/SGP and KFT/KRFT boundary exceptions remain).

## Coverage

| Item | Old `data/panel.csv` | Corrected `data/panel.csv` |
| --- | ---: | ---: |
| Rows | 6,840 | **6,824** |
| Tickers | 666 | **664** |
| Years | 2010-2025 | 2010-2025 |
| Duplicate (ticker, year) rows | 0 | 0 |
| Rows with `frames` in `facts_source` | 4,247 | **0** |
| Rows with `companyfacts` in source | 5,440 | 6,740 |
| Rows with `hf` in source | 6,582 | 6,558 |
| Pure `hf` rows | 8 | 7 |
| `dera(unverified)` rows | 0 | 0 |

The corrected panel has **6,692 rows in common** with the old 6,840-row panel,
**148 rows are lost** and **132 rows are new**. The lost rows are OI 2011-2015
(5 rows; its cached cover, outstanding and weighted tags all hold 100 or a
placeholder, so the share guard drops the rows instead of saving 100 shares),
39 duplicate company-years removed with the 8 duplicate tickers (COG, DLPH, FB,
FLT, KORS, LUK, TSO and WLTW), and 104 other rows spread across 2010-2025. The
new rows include TAP, MKC, NWS, NWSA, LEN and SPG histories.

The earlier rebuild reached **6,741 rows and 659 names**. The weighted-share
fallback described below adds **83 rows and 5 names** (TAP, MKC, LEN, NWS and
NWSA) with no old rows lost. Against the old 6,840-row panel, the new names are
DELL, LEN, MKC, NWS, NWSA, SPG and TAP; the lost tickers are COG, DLPH, FB,
FLT, KORS, LUK, OI, TSO and WLTW. Eighteen names still have a missing year inside
their span; EW, SYY, CTRA, TGT and WAT are the worst. Forward returns did not
change: `fwd` is identical in all 6,692 common rows.

## Share-count fixes

1. The share unit guard rejects raw values of 1,000 or less as placeholders
   instead of scaling them to 1 billion shares.
2. The cover count stays the default. The basic weighted count is used only
   when it is newer and on the same scale, or much larger, or agrees with the
   wide table. Merger cover counts for IFF 2021 (248,919,878), QRVO 2015
   (149,433,822) and IR 2020 (416,592,698) are kept.
3. Placeholder covers fall back to the nearest quarterly weighted count:
   FOX/FOXA now hold 621,000,000 in 2020 down to 482,000,000 in 2025.
4. **New:** when the cover count is absent or zero and no wide count exists, the
   basic weighted count from companyfacts is used instead of dropping the row.
   This adds 83 rows: TAP 16, MKC 15, NWSA 11, NWS 10, LEN 9, SPG 9, BF-B 7,
   UAA 3, HRL 2 and ZTS 1. The share date is the filing date for a weighted
   count, so split adjustment is still correct.
5. BRK-B 2010-2025 uses the official SEC 10-K cover total across classes from
   `data/multiclass_shares.csv` (16 filings, FY2009-FY2024): **2,469,995,921**
   in 2010, **2,472,771,685** in 2011, **2,465,195,859** in 2016,
   **2,436,588,959** in 2020 and **2,157,335,139** in 2025.
6. Split adjustment uses the share count's own date: period end for cover and
   outstanding counts, filing date for weighted, wide and multiclass counts.
7. CSX 2011 is **381,108,000** and TRIP 2012-2018 is **133,461,000** to
   **145,443,000**. OI is dropped.

Result: minimum **2,923,831** (NVR 2025), maximum **29,206,440,560** (C 2011),
**0** rows outside 2 million-50 billion, **0** above 1e12, **0** below 2
million, **0** empty share counts and **0** rows at exactly 1 billion.

Against the old panel, 1,356 common rows differ by more than 1% and 343 by more
than 10%; the new rows are inside the valid range.

## Split-factor fixes

`data/split_overrides.csv` holds checked spans with reasons, and
`tools/fetch_splits.py` applies them when it rebuilds
`cache/split_factors.parquet`:

- **CRM:** only split is 4-for-1 on 2013-04-18. The duplicate 7:2 and
  low-confidence 1:3 entries are removed.
- **NABL:** no stock split; the low-confidence 5:4 entry is removed.
- **MAT:** no split after 1996; the low-confidence 4:3 entry is removed.
- **NBR:** only reverse split is 1-for-50 on 2020-04-23; the 1:1000 entry is
  false.
- **TAP:** no split after 2007; the 5:4 entry is removed.
- **JCP:** no 2017-2018 split; the low-confidence 4:3 entry is removed.
- **CMCSK:** reclassified into CMCSA in December 2015; the 2017 2:1 entry does
  not apply.

`tools/shares_basis.py` matches a ticker's spans on the company CIK when one is
given. The refreshed table also applies real splits that were missed before:
GME 4-for-1 (2022), VFC 4-for-1 (2013), CELG 2-for-1 (2014) and RRD 1-for-3
reverse (2016). Of 6,824 rows, **6,821 are split-adjusted**; the 3 NAVI rows
stay `as_filed(no factor)` because their membership CIK is not the factor
table's CIK, and both NAVI entries in the table are 1.0, so no split is missed.

**IVT:** the 1-for-10 reverse split on 2021-08-05 is real. The cached OTC quotes
before the NYSE listing on 2021-10-12 were not split-adjusted and had several
10x jumps, so those 1,920 rows were removed from `cache/daily_IVT.csv`. The file
now starts 2021-10-12 and has 1,298 rows.

`tools/shares_basis.py --check` passes with **0** price jumps across split
boundaries and **7 of 7** hand-checked span cases.

## What changed in the numbers

Common rows only, old 6,840-row `data/panel.csv` against the final panel:

| Field | Common rows with a value | Changed | Mean absolute change | Largest change |
| --- | ---: | ---: | ---: | ---: |
| `fscore` | 6,656 | 1,748 | 0.29896 | 5.625 |
| `roa` | 6,692 | 225 | 0.00062 | 0.7031 |
| `bm` | 6,313 | 3,719 | 0.02382 | 5.8508 |
| `accruals` | 6,683 | 303 | 0.00069 | 0.7056 |
| `cfo_a` | 6,683 | 237 | 0.00046 | 0.1745 |
| `fcf_a` | 5,810 | 226 | 0.00051 | 0.1723 |
| `roic` | 5,612 | 402 | 0.00218 | 1.0683 |
| `gp_margin` | 4,165 | 228 | 0.00406 | 1.2602 |
| `altman` | 5,234 | 3,043 | 0.23114 | 47.4268 |
| `ey` | 5,642 | 3,414 | 0.80064 | 196.0944 |
| `sy` | 6,196 | 3,623 | 0.34253 | 37.0221 |
| `peg` | 3,538 | 2,080 | 0.07111 | 14.0436 |
| `shares_chg` | 6,659 | 4,631 | 0.04288 | 12.3073 |
| `fwd` | 6,692 | 0 | 0 | 0 |

## Frozen record on the corrected panel

The same frozen method was recomputed. `tools/factor_lab.py --force` rebuilt the
existing grid, `tools/record_report.py` recomputed the frozen mix, and its
recomputed net spread (2.5232) is the frozen row in `reports/factor_lab.csv`.

| Panel | Net spread, points a year | Years beaten (of 16) | Turnover % |
| --- | ---: | ---: | ---: |
| Old `data/panel.csv` | 2.4012 | 9 | 45.0481 |
| Corrected `data/panel.csv` | **2.5232** | **9** | **44.6017** |

Mean yearly gap is **3.036 points**. The corrected record still fails the main
checks: the deflated Sharpe is 0.35 against a bar of 0.75 (3%), walk-forward
passes 0 of 2 windows (pooled 2017-20 -4.1 with 1/4 years, 2021-25 +3.3 with
2/5), and the bootstrap keeps the frozen mix's own yearly gaps above zero in
92% of resamples (-0.4 to +6.1; the best-of-table robustness recompute gives
92%, -0.4 to +6.2). `t` is +1.38, p 0.084 normal /
0.094 exact, and p after six tests 0.503. Factor alpha is +7.1% a year with
t +2.05, two-sided p 0.071 with 9 degrees of freedom (excluding 2025: +3.6%,
t +1.26, p 0.244); it does not clear 5%. One of six record checks passes.
Mid-caps are -0.8 points. The frozen record and all dependent reports
were refreshed; `reports/decisions.md`, `reports/record.md` and
`data/record.json` hold the current numbers.

## Checks run

All regular checks pass:

- `tools/data_check.py`: **86 pass, 1 warn, 0 fail**. The new list check confirms
  no same-CIK ordinary share overlap on 1 July of 2010-2025 (4 dual-class pairs
  are expected). The one warning is coverage: 6,824 of 7,969 member-years (86%).
  The price-jump warning now checks whether a jump falls inside a panel row's
  window; GME's jumps are in 2021 and 2024, while its panel rows are 2010-2014,
  so no published return reads across them.
- `py_compile` on all tracked Python files and the new tools: pass.
- `tools/shares_basis.py --check`: pass, 0 boundary jumps, 7 of 7 span cases.
- `tools/fetch_splits.py --check`, `fetch_multiclass_shares.py --check`: pass.
- `tools/facts_sources.py --selfcheck`: pass, 16 share cases and 4 multiclass cases.
- `framework_check.py --check`, `paper_ledger.py --check`,
  `missing_names_classify.py --check`, `ohlcv.py --check`: pass.
- `build_panel.py --check` (18 of 18), `build_panel_mid.py --check` (16 of 16):
  pass. `git diff --check`: pass.
- `method_search.py` and `factor_lab.py` without `--force` still stop with exit
  code 2. The freeze is still in force.

## Limits and remaining risks

1. **Companyfacts is a snapshot.** 6,740 of 6,824 rows use companyfacts and only
   7 rows are pure HF. This is not strict first-filed point-in-time data. The
   freeze stays until the owner accepts a point-in-time source.
2. **Coverage:** 6,824 of 7,969 member-years (86%). **114 names** have no panel
   row: 42 have a price window that ends early, 22 have no price file, 15 have no
   cached filing to test, 12 have no annual assets/net income/shares, 12 are
   under "other" in the older cache, 6 have no CIK and 5 have fewer than 3
   usable years. Reaching 90% needs about 349 more rows; the free price files do
   not cover them.
3. **Membership:** 20 duplicate old-ticker rows were removed and 3 stale end
   dates fixed. Second membership spells and years below 500 in 2010-2013
   remain incomplete.
4. **NAVI:** 3 rows remain `as_filed(no factor)`; both split-table entries for
   NAVI are 1.0, so no split is missed.
5. **IVT:** the cache starts at the NYSE listing date 2021-10-12. Earlier OTC
   quotes were removed.
6. **Still not available free:** 2018-2025 delisted OHLCV, historical NBBO
   quotes, and 2010-2025 point-in-time forward EPS consensus.
7. **No UI was changed or opened.** The app reads `data/record.json` and
   `data/figures.json`, which were regenerated.
