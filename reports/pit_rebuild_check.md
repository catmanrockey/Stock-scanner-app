# Point-in-time rebuild check: corrected panel applied

Checked 2026-12-16. This is a data-quality and bug-fix pass. The freeze stays in
force: no new signal, weight, score, rank, bucket or buy-zone test was run. The
same 2,062-method grid and the same frozen four-signal mix were recomputed on
the corrected panel, and the frozen record and dependent reports were refreshed.

## What was applied

`data/panel.csv` is the corrected panel rebuilt with the local HF facts layer
and cached companyfacts, with no SEC frames, after a cleanup of duplicate
membership rows:

```bash
.venv/bin/python tools/build_panel.py --facts hf --out /tmp/panel_hf_final4.csv
```

The build had **0 rows** whose `facts_source` contains `frames`. The output was
copied to `data/panel.csv`; the previous 6,840-row panel is kept in git.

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
within 2010-2025 no two non-class share rows overlap on the same company CIK.
(Pre-2010 history still has the MRK/SGP merger overlap and the KFT/KRFT boundary
date.)

## Coverage

| Item | Old `data/panel.csv` | Corrected `data/panel.csv` |
| --- | ---: | ---: |
| Rows | 6,840 | **6,741** |
| Tickers | 666 | **659** |
| Years | 2010-2025 | 2010-2025 |
| Duplicate (ticker, year) rows | 0 | 0 |
| Rows with `frames` in `facts_source` | 4,247 | **0** |
| Rows with `companyfacts` in source | 5,440 | 6,657 |
| Rows with `hf` in source | 6,582 | 6,493 |
| Pure `hf` rows | 8 | 7 |
| `dera(unverified)` rows | 0 | 0 |

The corrected panel has **6,692 rows in common** with the old one, **148 old
rows are lost** and **49 rows are new**. The lost rows are OI 2011-2015 (5
rows; its cached cover, outstanding and weighted tags all hold 100 or a
placeholder, so the share guard drops the rows instead of saving 100 shares),
39 duplicate company-years removed with the 8 duplicate tickers (COG, DLPH, FB,
FLT, KORS, LUK, TSO and WLTW), and 104 other rows spread across 2010-2025. The
49 new rows fill gaps in names such as HRL, RL, MRO, TWX, MJN, RTN, DELL, BALL,
DOV, LUV, MDT, OXY, SPG, T and WFM. Twenty names still have a missing year
inside their span; EW, SYY, CTRA, TGT and WAT are the worst. Forward returns did
not change: `fwd` is identical in all 6,692 common rows.

## Share-count fixes

1. The share unit guard rejects raw values of 1,000 or less as placeholders
   instead of scaling them to 1 billion shares.
2. The cover count stays the default. The basic weighted count is used only
   when it is newer and on the same scale, or much larger, or agrees with the
   wide table. Merger cover counts for IFF 2021 (248,919,878), QRVO 2015
   (149,433,822) and IR 2020 (416,592,698) are kept.
3. Placeholder covers fall back to the nearest quarterly weighted count:
   FOX/FOXA now hold 621,000,000 in 2020 down to 482,000,000 in 2025.
4. BRK-B 2010-2025 uses the official SEC 10-K cover total across classes from
   `data/multiclass_shares.csv` (16 filings, FY2009-FY2024): **2,469,995,921**
   in 2010, **2,472,771,685** in 2011, **2,465,195,859** in 2016,
   **2,436,588,959** in 2020 and **2,157,335,139** in 2025.
5. Split adjustment uses the share count's own date: period end for cover and
   outstanding counts, filing date for weighted, wide and multiclass counts.
6. CSX 2011 is **381,108,000** and TRIP 2012-2018 is **133,461,000** to
   **145,443,000**. OI is dropped.

Result: minimum **2,923,831** (NVR 2025), maximum **29,206,440,560** (C 2011),
**0** rows outside 2 million-50 billion, **0** above 1e12, **0** below 2
million, **0** empty share counts and **0** rows at exactly 1 billion.

Against the old panel, 1,356 common rows differ by more than 1% and 343 by more
than 10%. There are 39 rows where the new count is above 10x the old count and
14 below 0.1x. Every one of those 53 rows had an old value below 2 million,
above 50 billion or above 1e12. The new values are inside the valid range.

## Split-factor fixes

The split-factor table came from inferred restated per-share figures, and it had
false splits. `data/split_overrides.csv` now holds checked spans with reasons,
and `tools/fetch_splits.py` applies them when it rebuilds
`cache/split_factors.parquet`:

- **CRM:** only split is 4-for-1 on 2013-04-18 (Tiingo `splitFactor` confirms
  it). The duplicate 7:2 and low-confidence 1:3 entries are removed. The spans
  are now 4.0 before 2013-05-24 and 1.0 after. CRM 2014-2019 adjusted shares
  were 3x too low before; they are now right.
- **NABL:** no stock split. The low-confidence 5:4 entry is removed. The
  2026-08-10 price drop is not a split.
- **MAT:** no split after 1996. The low-confidence 4:3 entry is removed.
- **NBR:** only reverse split is 1-for-50 on 2020-04-23. The 1:1000 entry is
  false. The factor is 0.02 before 2020-05-08 and 1.0 after.
- **TAP:** no split after 2007. The 5:4 entry is removed.
- **JCP:** no 2017-2018 split. The low-confidence 4:3 entry is removed.
- **CMCSK:** reclassified into CMCSA in December 2015; the 2017 2:1 entry does
  not apply.

`tools/shares_basis.py` now matches a ticker's spans on the company CIK when one
is given, so a symbol mapped to two CIKs is not treated as ambiguous. This also
lets the refreshed table apply real splits that were missed before: GME 4-for-1
(2022), VFC 4-for-1 (2013), CELG 2-for-1 (2014) and RRD 1-for-3 reverse (2016).
Of 6,741 rows, **6,738 are split-adjusted**; the 3 NAVI rows stay
`as_filed(no factor)` because their membership CIK is not the factor table's
CIK, and both NAVI entries in the table are 1.0, so no split is missed.

**IVT:** the 1-for-10 reverse split on 2021-08-05 is real. The cached OTC quotes
before the NYSE listing on 2021-10-12 were not split-adjusted and had several
10x jumps, so those 1,920 rows were removed from `cache/daily_IVT.csv`. The file
now starts 2021-10-12 and has 1,298 rows.

`tools/shares_basis.py --check` passes with **0** price jumps across split
boundaries and **7 of 7** hand-checked span cases (including CRM, NABL, IVT,
VFC, MAT and NBR).

## What changed in the numbers

Common rows only, old `data/panel.csv` against the corrected panel:

| Field | Common rows with a value | Changed | Mean absolute change | Largest change |
| --- | ---: | ---: | ---: | ---: |
| `fscore` | 6,656 | 1,759 | 0.29889 | 5.625 |
| `roa` | 6,692 | 225 | 0.00062 | 0.7031 |
| `bm` | 6,313 | 3,753 | 0.02382 | 5.851 |
| `accruals` | 6,683 | 309 | 0.00069 | 0.7056 |
| `cfo_a` | 6,683 | 243 | 0.00046 | 0.1745 |
| `fcf_a` | 5,810 | 280 | 0.00051 | 0.1723 |
| `roic` | 5,612 | 546 | 0.00218 | 1.068 |
| `gp_margin` | 4,165 | 347 | 0.00406 | 1.26 |
| `altman` | 5,234 | 3,081 | 0.23114 | 47.43 |
| `ey` | 5,642 | 3,539 | 0.80064 | 196.1 |
| `sy` | 6,196 | 3,744 | 0.34253 | 37.02 |
| `peg` | 3,538 | 2,112 | 0.07111 | 14.04 |
| `shares_chg` | 6,659 | 4,662 | 0.04288 | 12.31 |
| `fwd` | 6,692 | 0 | 0 | 0 |

## Frozen record on the corrected panel

The same frozen method was recomputed. `tools/factor_lab.py --force` rebuilt the
existing grid, `tools/record_report.py` recomputed the frozen mix, and its
recomputed net spread (2.4634) is within 0.01 points of the 2.4622 row in
`reports/factor_lab.csv`.

| Panel | Net spread, points a year | Years beaten (of 16) | CAGR % | Turnover % |
| --- | ---: | ---: | ---: | ---: |
| Old `data/panel.csv` | 2.4012 | 9 | 17.6388 | 45.0481 |
| Corrected `data/panel.csv` | **2.4634** | **10** | **17.8951** | **44.4747** |

The corrected record still fails the main checks: the deflated Sharpe is 0.35
against a bar of 0.75 (3%), walk-forward passes 0 of 2 windows, and the
bootstrap keeps the mix's own yearly gaps above zero in 91% of resamples
(the best-of-table robustness recompute gives 92%). `reports/record.md` and
`data/record.json` hold the year-by-year record. `reports/decisions.md`,
`reports/factor_lab.md`, `reports/factor_lab_mid.md`, `reports/robustness.md`,
`reports/joint_test.md`, `reports/sector_test.md`, `reports/factor_check.md`,
`reports/sell_rules.md`, `reports/preset_methods.md`, `reports/sensitivity.md`,
`reports/cross_universe.md`, `reports/figures.md`, `reports/sources.md`,
`reports/framework_check.md` and `reports/data_check.md` were regenerated on
the corrected panel.

## Checks run

All regular checks pass:

- `tools/data_check.py`: **83 pass, 1 warn, 0 fail** (was 80 pass, 3 warn, 0
  fail). The new list check confirms no same-CIK ordinary share overlap on 1 July
  of 2010-2025 (4 dual-class pairs are expected). The one warning is coverage:
  6,741 of 7,969 member-years (85%). The
  price-jump warning now checks whether a jump falls inside a panel row's
  window; GME's jumps are in 2021 and 2024, while its panel rows are 2010-2014,
  so no published return reads across them. The membership count now passes at
  505 in 2019; the stamped end-date warning is gone.
- `py_compile` on all tracked Python files and the new tools: pass.
- `tools/shares_basis.py --check`: pass, 0 boundary jumps, 7 of 7 span cases.
- `tools/fetch_splits.py --check`, `fetch_multiclass_shares.py --check`: pass.
- `framework_check.py --check`, `paper_ledger.py --check`,
  `missing_names_classify.py --check`, `ohlcv.py --check`: pass.
- `build_panel.py --check` (18 of 18), `build_panel_mid.py --check` (16 of 16):
  pass. `git diff --check`: pass.
- `method_search.py` and `factor_lab.py` without `--force` still stop with exit
  code 2. The freeze is still in force.

## Limits and remaining risks

1. **Companyfacts is a snapshot.** 6,657 of 6,741 rows use companyfacts and only
   7 rows are pure HF. This is not strict first-filed point-in-time data. The
   freeze stays until the owner accepts a point-in-time source.
2. **Coverage:** 6,741 of 7,969 member-years (85%). The rest have no price
   window or no usable facts. 148 old rows are lost (OI, duplicate tickers and
   104 other rows) and 49 are new. Twenty names still have a missing year
   inside their span.
3. **Membership:** 20 duplicate old-ticker rows were removed and 3 stale end
   dates fixed. Second membership spells (rejoinings) and years below 500 in
   2010-2013 remain incomplete.
4. **NAVI:** 3 rows remain `as_filed(no factor)`; both split-table entries for
   NAVI are 1.0, so no split is missed.
5. **IVT:** the cache starts at the NYSE listing date 2021-10-12. Earlier OTC
   quotes were removed.
6. **Still not available free:** 2018-2025 delisted OHLCV, historical NBBO
   quotes, and 2010-2025 point-in-time forward EPS consensus.
7. **No UI was changed or opened.** The app reads `data/record.json` and
   `data/figures.json`, which were regenerated.
