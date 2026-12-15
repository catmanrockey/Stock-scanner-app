# Partnership leak sweep: who is getting through the name filter

Checked 2026-12-15. Files read: `data/whole_market_scan.csv.gz` (6,496 rows),
`data/wide_screen.csv` (6,609 rows), `cache/company_tickers.json` (current SEC
title for every scan ticker), `cache/cik-lookup-data.txt`, `cache/facts_*.json`
(1,319 files), and the latest 10-K text for the LLC rows. No tracked file was
changed.

## Short answer

- The scan has **11 LP/MLP names**. They are **6 operating partnerships** and
  **5 commodity funds**. The old filter missed all 11 because it reads Yahoo's
  short name, which drops or truncates "LP".
- The scan also has **9 LLC rows that the 10-K says are taxed as partnerships**:
  5 operating partnerships, 1 fund, and 3 preferred lines.
- **4 LLC rows are corporations** (SUNC, KANP, WBI, FPH). **3 LLC rows are
  unknown** (SEAL-PA, SEAL-PB, AHMA) because no 10-K or 20-F was found.
- **0 royalty trusts** are in the scan.
- **9 of the 11 LP rows and all 9 LLC partnership rows are counted in
  multi-test winners today.** None is in the top 100. EPD is highest at #312 of
  5,489.
- The 41 skipped names are the other group: **33 operating partnerships,
  4 preferred lines, 2 extra share classes, 1 fund, 1 ETN**. With the 11
  existing operating partnerships, the partnership board would hold **44
  operating lines**.

## The 11 LP rows in the scan

`pass` means 1 or 2 points. `rank` is the place in the multi-test winners list
(passed 2 or more tests), out of 5,489.

| Ticker | Current SEC title | Class | Pass | Scored | Composite | Rank | Status |
| --- | --- | --- | ---: | ---: | ---: | ---: | --- |
| EPD | ENTERPRISE PRODUCTS PARTNERS L.P. | Operating partnership | 12 | 14 | 70.1 | 312 | Wait (20% dip still needed) |
| RSTRF | Restaurant Brands International Limited Partnership | Operating partnership | 11 | 15 | 31.4 | 808 | Cheap, but not Core Quality |
| KRP | Kimbell Royalty Partners, LP | Operating partnership | 8 | 14 | 53.0 | 1,640 | Tactical (no buy zone) |
| PAA | PLAINS ALL AMERICAN PIPELINE LP | Operating partnership | 8 | 14 | 52.7 | 1,644 | Tactical (no buy zone) |
| NEN | NEW ENGLAND REALTY ASSOCIATES LIMITED PARTNERSHIP | Operating partnership | 3 | 7 | 16.3 | 4,275 | Low Data (7/16 tests) |
| GHI | Greystone Housing Impact Investors LP | Operating partnership | 2 | 10 | 8.8 | 5,389 | Cheap, but not Core Quality |
| USO | United States Oil Fund, LP | Commodity fund | 2 | 2 | 75.0 | 4,623 | Low Data (2/16 tests) |
| USL | United States 12 Month Oil Fund, LP | Commodity fund | 2 | 2 | 75.0 | 4,623 | Low Data (2/16 tests) |
| BNO | United States Brent Oil Fund, LP | Commodity fund | 2 | 2 | 75.0 | 4,623 | Low Data (2/16 tests) |
| UNL | United States 12 Month Natural Gas Fund, LP | Commodity fund | 1 | 2 | 33.3 | 5,514 | Low Data (2/16 tests) |
| UNG | United States Natural Gas Fund, LP | Commodity fund | 1 | 2 | 33.3 | 5,514 | Low Data (2/16 tests) |

Why the filter missed them: the scan `Company` column holds the Yahoo short
name. It reads "Enterprise Products Partners L." (no P.), "Plains All American
Pipeline, L", "Kimbell Royalty Partners", "Restaurant Brands International",
"New England Realty Associates L", "Greystone Housing Impact Invest", "United
States Oil Fund", "United States Brent Oil Fund, L", "United States 12 Month
Oil", "United States 12 Month Natural", and "United States Natural Gas Fund".
None matches the LP pattern. The current SEC title matches all 11.

The 5 funds are the worst readings. They show 2 of 16 tests (or 1 of 16) and a
composite of 75.0 (or 33.3). USO, USL and BNO are counted in multi-test winners;
UNL and UNG are not, because they have only 1 pass. They are not operating
companies.

## The 9 LLC partnership rows

The current SEC title only says "LLC". The tax status comes from the latest
10-K. These rows are taxed as partnerships:

| Ticker | Current SEC title | Class | Pass | Scored | Composite | Rank | 10-K evidence |
| --- | --- | --- | ---: | ---: | ---: | ---: | --- |
| SDSYA | SOUTH DAKOTA SOYBEAN PROCESSORS LLC | Operating partnership | 6 | 14 | 12.2 | 2,817 | "As a limited liability company, we are taxed as a partnership for U.S. tax purposes." |
| GBLI | Global Indemnity Group, LLC | Operating partnership | 3 | 13 | 15.6 | 4,303 | "Global Indemnity Group, LLC is a publicly traded partnership for U.S. federal income tax purposes." |
| LBRA | 1847 Holdings LLC | Operating partnership | 3 | 9 | 9.1 | 4,601 | "Our company is classified as a partnership for U.S. federal income tax purposes." |
| MDBH | MDB Capital Holdings, LLC | Operating partnership | 2 | 5 | 18.8 | 4,816 | "We should be treated ... as a partnership and not as a corporation." |
| OZ | Belpointe PREP, LLC | Operating partnership | 2 | 5 | 17.3 | 4,861 | "We have been treated as a partnership ... since our tax year ended December 31, 2020." |
| TRLC | TriLinc Global Impact Fund LLC | Partnership fund | 3 | 5 | 32.3 | 3,898 | "We intend to be treated as a partnership (other than a publicly traded partnership)." |
| PHXE-P | Phoenix Energy One, LLC | Partnership preferred line | 7 | 10 | 36.4 | 2,128 | "The Company is a limited liability company and has elected to be treated as a partnership for income tax purposes." |
| OAK-PA | Brookfield Oaktree Holdings, LLC | Partnership preferred line | 4 | 6 | 33.4 | 3,329 | "The Company is a publicly traded partnership ... it is taxed as a partnership." |
| OAK-PB | Brookfield Oaktree Holdings, LLC | Partnership preferred line | 4 | 6 | 33.4 | 3,329 | Same 10-K as OAK-PA. |

The 5 operating LLC partnerships are the new finding. The name filter cannot
see them. The 10-K tax sentence can.

## The 4 LLC corporations and the 3 unknown LLCs

| Ticker | Current SEC title | Class | 10-K evidence |
| --- | --- | --- | --- |
| SUNC | SunocoCorp LLC | Corporation | "SunocoCorp became a publicly traded entity classified as a corporation for U.S. federal income tax purposes." |
| KANP | KAANAPALI LAND LLC | Corporation | "The Company has elected to be treated as a corporation for federal and state income tax purposes." |
| WBI | WaterBridge Infrastructure LLC | Corporation | "The Company has elected to be treated as a corporation for U.S. federal income tax purposes." |
| FPH | Five Point Holdings, LLC | Corporation | "We have elected to be treated as a corporation for U.S. federal income tax purposes." |
| SEAL-PA | Seapeak LLC | Unknown | No 10-K or 20-F in the recent filings. |
| SEAL-PB | Seapeak LLC | Unknown | Same CIK as SEAL-PA. |
| AHMA | AMBITIONS ENTERPRISE MANAGEMENT CO. L.L.C | Unknown | No 10-K in the recent filings. |

SUNC is the trap. Its facts carry partners' capital, distributions and units,
but its 10-K says it is taxed as a corporation. Tag presence alone is not
evidence.

## The 41 skipped names

| Class | Count | Names |
| --- | ---: | --- |
| Operating partnership | 33 | AB, ARLP, BSM, CAPL, CQP, DKL, DLNG, DMLP, ESBA, ET, FGPR, GEL, GLP, HESM, IEP, KNOP, MMLP, MNR, MPLX, NGL, NMM, NRP, PAGP, SGU, SPH, SUN, TXO, UAN, USAC, VPRB, WES, WLKP, XIFR |
| Preferred/secondary line | 4 | ET-PI, DLNG-PA, NGL-PB, NGL-PC |
| Extra share class | 2 | FISK, OGCP (both Empire State Realty OP, L.P.) |
| Fund/ETF | 1 | UGA (United States Gasoline Fund, LP) |
| ETN (JPMorgan) | 1 | AMJB (Alerian MLP Index ETN, CIK 19617 = JPMorgan) |

FGPR is "FERRELLGAS PARTNERS L P" with a space, not "L.P." The LP pattern must
allow the spaced form, or FGPR is missed.

After the 8 non-company lines are removed, the 33 operating partnerships join
the 11 existing operating partnerships (6 LP + 5 LLC) for **44 operating
partnership lines**.

## Other non-corporate rows

| Class | Count | Note |
| --- | ---: | --- |
| Fund/ETF/ETN by title | 116 | Includes the 5 LP commodity funds. Most are non-operating funds. |
| Trust titles | 199 | 106 are REITs (corporations). 93 are non-REIT: funds, banks, and trust-like companies. |
| Rows sharing a CIK | 1,891 | 684 CIKs. Includes preferred lines, warrants, units, and multiple common classes. |
| Preferred ticker suffix | 332 | Tickers like `-PA`, `-PB`, `-PC`. 327 of them also share a CIK. |
| Royalty trusts | 0 | No "ROYALTY TRUST" title in the scan. |

The 1,891 duplicate-CIK rows are not all partnerships. Many are preferred lines
of banks, REITs and insurers. They are a separate "secondary line" problem.

## Where they land today

- **Multi-test winners:** 9 LP rows and 9 LLC partnership rows are counted.
  The 5 LP funds add 3 more (USO, USL, BNO); UNL and UNG have only 1 pass.
- **Top 100:** none. EPD is highest at #312.
- **Per-test top 25:** none of the 11 LP rows or the 9 LLC partnership rows
  appears in a top-25 list with the app's sort (points, composite, institutional
  points, ROIC spread).
- **The 5 LP funds** show 2/16 or 1/16 tests and a composite of 75.0 or 33.3.
  They are the clearest wrong reading in the corporate tables.

## Proposed flag rule

1. **Use the current SEC title** from `cache/company_tickers.json`. Do not use
   the Yahoo short name and do not use the old `cik-lookup` name. The old name
   still says "KKR & Co. L.P." and "Carlyle Group L.P."; the current title says
   "KKR & Co. Inc." and "Carlyle Group Inc.".
2. **Partnership by name:** title matches `L.P.`, `LP`, `MLP`, `LIMITED
   PARTNERSHIP`, or the spaced `L P`. This catches the 11 LP rows and 40 of the
   41 skipped names.
3. **Partnership by filing:** for an LLC title, read the latest 10-K or 20-F tax
   sentence. Partnership if it says treated, classified or taxed as a
   partnership, or publicly traded partnership. Corporation if it says elected
   to be treated as a corporation. Unknown if no filing. This catches the 9 LLC
   partnership rows and clears SUNC, KANP, WBI and FPH.
4. **Fund/ETF/ETN is a separate class.** Do not put a commodity fund on the
   partnership board.
5. **Preferred, warrant, unit, rights and extra share classes are secondary
   lines.** Do not put them on the partnership board.
6. **Royalty trust is a separate class.**
7. **Keep corporations with "Partners" in the name** (Virtus Investment
   Partners, Green Brick Partners, PJT Partners, Artisan Partners, and so on).
   Their titles end in Inc. or Corp.
8. **Keep REITs as corporations.** "Vornado Realty Trust" and "Camden Property
   Trust" are REITs, not royalty trusts.
9. **Save the flag.** Add `Entity Type` and `Partnership Flag` columns to the
   scan CSV. The app filters corporate tables to `Entity Type == Corporation`
   and shows the partnership and fund boards separately.

## What this means for the gate

- **Flag now:** 11 LP rows + 9 LLC partnership rows = 20 rows.
- **Move to the partnership board:** 6 LP + 5 LLC operating partnerships = 11
  existing lines. Add the 33 skipped operating partnerships for 44 lines.
- **Move to the fund board:** 5 LP commodity funds + TRLC. The fund-like count
  is 116 rows in total, including these 6.
- **Keep out as secondary lines:** PHXE-P, OAK-PA, OAK-PB, ET-PI, DLNG-PA,
  NGL-PB, NGL-PC, FISK, OGCP.
- **Keep in the corporate tables:** SUNC, KANP, WBI, FPH, and the 3 unknown LLC
  rows until they are checked. That is 7 of the 16 LLC rows.
- **Check before deciding:** SEAL-PA, SEAL-PB, AHMA (no 10-K or 20-F found).

## Files

- `scratch/partnership_leaks.json`: the full list, with the 11 LP rows, the 16
  LLC rows, the 41 skipped names, and the counts.
- `reports/partnerships.md`: the earlier test-by-test partnership report.
