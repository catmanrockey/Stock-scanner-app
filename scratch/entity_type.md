# Entity classifier: what it does and what it found

Built 2026-12-15. New file `tools/entity_type.py`. No tracked file was edited.
The saved scan was read only. Output: `scratch/entity_classify.json`.

## What it does

`tools/entity_type.py` is a small, read-only classifier for the partnership
gate. It uses the full name from `data/wide_screen.csv` (the scan's `Company`
column is cut at 30 characters), the SEC `entityName` from
`cache/facts_<CIK>.json` when that file exists, and the us-gaap tag names in
that file. It never uses the network and never imports Streamlit.

Classes: `Corporation`, `Partnership`, `Royalty Trust`, `Fund`,
`Preferred/Secondary`, `Uncertain`.

Rules, in order:

1. A ticker with a preferred or unit suffix (`-P`, `-PA`, `-PB`, `-PI`, `-U`,
   `-W`, `-R`) is `Preferred/Secondary`. The ticker check is in
   `classify_frame`, because `classify_entity` has no ticker argument.
2. A name with `ROYALTY TRUST` is `Royalty Trust`.
3. A name with `FUND`, `ETF`, `ETN`, `GRANTOR TRUST`, `UNIT INVESTMENT TRUST`
   or `COMMODITY TRUST`, or a quote type of ETF, is `Fund`.
4. A name with `L.P.`, `LP`, `MLP`, `LIMITED PARTNERSHIP` or
   `PARTNERS, L.P.` is `Partnership`.
5. A name with a corporate suffix (`Inc`, `Corp`, `Company`, `Ltd`, `PLC`,
   `REIT`) is `Corporation`. This rule stops a wrong SEC name from winning:
   the SEC facts for Bank of America's CIK say "BofA Finance LLC", a
   subsidiary, but the listed name says CORP.
6. An `LLC` is `Partnership` only when the SEC facts hold partners' capital or
   members' equity. It is `Corporation` when the facts hold stockholders'
   equity. Otherwise it is `Uncertain`.
7. SEC facts with partners' capital make a name `Partnership` even when the
   name is cut short.
8. `Partners` with no LP and no corporate suffix is `Uncertain`, not a
   partnership. This catches a cut name such as "Enterprise Products
   Partners L." when the full name is missing.
9. Everything else is `Corporation`.

`is_partnership` is true for `Partnership` and `Royalty Trust`. A royalty
trust is not a legal partnership, but it is a K-1 pass-through entity and
belongs with the partnerships in the gate. A fund is not a partnership.

`classify_frame(df)` adds `Entity Type`, `Is Partnership`, `Entity Reasons`
and `Entity Confidence`. It also marks extra lines that share a CIK with a
partnership as `Preferred/Secondary` (for example FISK and OGCP next to ESBA).
It does not demote a corporation's common line because it shares a CIK with a
preferred line (ASB/ASBA, BAC/BAC-PA). It does not deduplicate funds: several
ETFs can share one trust CIK and are separate funds.

## Self-test

`python tools/entity_type.py --self-test` passes 21 hand cases and 7 frame
cases. The cases include EPD, ET, MPLX, KRP, BSM, EPDU, USO, BNO, AMJB, UGA,
ET-PI, FISK, OGCP, JPM, VNO, Virtus Investment Partners, Green Brick Partners,
AAPL, SunocoCorp LLC, Kaanapali Land LLC and a cut "Partners L." name.

## Counts on the saved scan

`python tools/entity_type.py --scan data/whole_market_scan.csv.gz --out scratch/entity_classify.json`

| Class | Rows |
| --- | ---: |
| Corporation | 6,113 |
| Partnership | 6 |
| Royalty Trust | 0 |
| Fund | 60 |
| Preferred/Secondary | 307 |
| Uncertain | 10 |
| **Total** | **6,496** |

Non-corporation lines: 383. Partnership lines: 6.

## The 6 partnerships in the scan

EPD, KRP, PAA, RSTRF, NEN, GHI.

These are the six partnership names that already got through the old name
filter. All six are `high` confidence: the full wide name has LP or limited
partnership.

## The 11 known leaks are all caught

The old filter admits 11 wide-list names. The classifier puts them in two
groups:

| Group | Names |
| --- | --- |
| Partnership (6) | EPD, KRP, PAA, RSTRF, NEN, GHI |
| Fund (5) | USO, BNO, UNG, UNL, USL |

So the caption "Excludes K-1 Partnerships" is false for all 11. The five funds
are not partnerships, but they are not operating companies either. They belong
on the same non-corporate board.

## New leaks found

- **55 more funds.** The scan holds 60 fund/ETF/ETN lines in total. Examples:
  DBC, DBO, DBE, DBA, UUP, UDN, CANE, CORN, WEAT, SOYB, TAGS, GBTC, IBIT,
  FBTC, BITB, ETHE, ETHA, SGOL, SIVR, PPLT, PALL, GLTR, OUNZ, BXSL, MSDL,
  MSIF, SVVC, TRLC. They are not operating companies and should not sit in the
  corporate 16-test tables.
- **10 uncertain lines.** SUNC, KANP, WBI, FPH, MDBH, OZ, GBLI, SDSYA, LBRA
  (all LLCs) and PWP (Perella Weinberg Partners). The name alone cannot show
  their tax status, and their CIK has no cached facts file. They need a review,
  not an automatic partnership label.
- **307 preferred or unit lines.** These are secondary lines of corporations
  or funds (for example SF-PB, SYF-PA, USB-PR, GSL-PB, ALUB-WT). They are not
  new companies. The gate should keep them out of the company tables.

## Cases I am unsure about

- **LLCs.** SUNC (SunocoCorp), FPH (Five Point Holdings), GBLI (Global
  Indemnity), LBRA (1847 Holdings), MDBH, OZ, WBI, KANP, SDSYA. Some are
  C-corporations that use LLC in the name; some may be partnerships. The
  classifier says `Uncertain` because the cached facts are missing. A facts
  fetch or a filing check would settle each one.
- **PWP.** Perella Weinberg Partners is a corporation, but the name has
  "Partners" and no corporate suffix. The classifier says `Uncertain` rather
  than guess.
- **BDCs and closed-end funds.** MSDL, MSIF, BXSL, SVVC and TRLC are funds in
  the legal sense but are listed operating companies. The classifier puts them
  in `Fund`. The gate should decide whether they belong with funds or with
  financial corporations.
- **SEC entityName can be a subsidiary.** The Bank of America CIK file says
  "BofA Finance LLC". The corporate-suffix rule keeps BAC as a corporation.
  Other CIKs may have the same problem; the full wide name is the first
  source, and the SEC name is only support.

## Limits

- Only 1,320 of the 6,496 scan rows have a `cache/facts_<CIK>.json` file. The
  classifier uses the full wide name for the rest. A name that is cut short
  and has no facts file can stay `Uncertain`.
- The 41 partnership names that the audit skips are not in the saved scan, so
  they are not in these counts. They will be classified when the gate adds
  them.
- The classifier does not read SEC SIC codes or filing forms. `forms` is
  accepted for a future caller but is not used today.
- No network call was made. The CLI reads saved files only.

## Files

- `tools/entity_type.py`: new module and CLI.
- `scratch/entity_classify.json`: full output (counts and every non-corporation
  row with its reasons).
- `scratch/entity_type.md`: this report.
