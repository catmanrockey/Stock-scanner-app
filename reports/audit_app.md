> **Historical record.** This file describes the build on 2026-12-12 and the faults found in the app then. Most of them are fixed now. Read reports/audit.md and reports/record.md for the current state.

# App audit: correctness, honesty, clarity

Run 2026-12-13. Scope: `android_scanner_app.py`. No file was changed.

Checks that were run:

- `py_compile` passes.
- `analyze_single_ticker` on AAPL, JPM, XOM, KO, T, WMT, NEE, AMT.
- `leader_tables`, `_leader_pio`, `_name_profile`, `_lean`, `_fmt_value`.
- Every `proof` string compared with `reports/factor_lab.csv` and `reports/factor_lab_mid.csv`.

## Findings

| # | Severity | What is wrong | Line | Fix |
|---|---|---|---|---|
| 1 | critical | The page's "Piotroski" is not the F-score. `Test Breakdown` holds an opinion band 0/1/2, and `_leader_pio` multiplies it by 4.5, so the page prints 9.00 for a company whose only known value is "2/2". The real 9-check score is computed in the same run (`out["f_score"]`), passed to the dataclass, and never put in the row. | 4205-4218, 2390, 3435 | Add `"F-Score (/9)": sec.get("f_score")` to the row dict and rank that column. Keep the band as a clearly named fallback, "Piotroski band". |
| 2 | critical | Several mid-cap numbers in the proofs are no longer true. Trio says "+4.9 in mid-caps", the file says **+1.3**. Momentum says "-5.7 mid-caps", the file says **-0.2**. Piotroski F-score value is **-2.4** in mid-caps and the proof does not say so. | 4123-4202 | Rebuild every `proof` from the two CSV files at build time, or copy the numbers again after each lab run. |
| 3 | major | Proof values have drifted from the current run: FF value +3.2→**+3.5**, Graham +3.0→**+2.9**, Shareholder +2.8→**+2.7**, Barra +2.1→**+2.2**, Piotroski value +2.3→**+2.1**, QMJ +0.2→**-0.4**, RMW -2.6→**-2.8**, low vol -3.5→**-3.3**, Magic Formula +1.7→**+1.4**, trio +4.7→**+4.3**. | 4123-4202 | Same fix as #2. |
| 4 | major | Caption says the four-signal mix earned **20.5%** against 14.1%. The current lab says **19.7%** (4,702 rows, 518 names). | 4343 | Use 19.7%, and say "4,700 company-years". |
| 5 | major | Caption says "**Nine** tests" and the page lists 18. | 4332 | Say 18, or count from `LEADER_TESTS`. |
| 6 | major | Heading "**12 tests that held up**" includes Quality-minus-Junk at **-0.4** (and -1.4 mid). Nothing about it held up. | 4366 | Group by verdict: held up / did not help (mixed) / failed. |
| 7 | major | Three proofs describe a different test from the one shown. "Cash machine +3.5 with book value" is book/cash-flow (+3.3 large, **-1.5 mid**) but the test shown is FCF + cash conversion. "Good business +2.2" is book/ROIC (+2.1 / +1.8). "Cheap growth +3.4" is earnings yield + low NOA + FCF, which is **-0.4** in mid-caps. | 4150, 4157, 4168 | Quote the test actually displayed, or name the pair that earned the number and show that pair. |
| 8 | major | Row counts in the text are stale. Four places say 4,553 company-years; the panel is **4,702** with **2,680** rows holding all six signals. | 989, 4441, 5008, 6742 | Update, or read the count from `data/panel.csv` once and reuse it. |
| 9 | minor | `_fmt_value(9.0, "")` returns "9.00", so the table shows "Piotroski 9.00" and "Altman Z 5.42" with two decimals. The Piotroski number has no such precision. | 4550 | Format "" with one decimal, or show the band as "2/2". |
| 10 | minor | A scan with fewer than 8 complete rows silently hides a test. The reader cannot tell a hidden test from a broken one. | 4246 | Print "N tests hidden: too few names with the needed numbers." |
| 11 | minor | The row detail lists Altman Z but not Ohlson O or gross profit/assets, though the page ranks on all three. | 4589 | Add both to `KEY_NUMBER_FIELDS`. |
| 12 | minor | Jargon without a gloss: "equal-weight", "smaller-company tilt", "Barra-style", "Quality minus junk (AQR)", "Fama-French", "corrected chance". | 4332-4380 | One short glossary line under the page title. |
| 13 | minor | Normal filers come back blank, not wrong: JPM and XOM have no Altman Z, Ohlson O, gross profit/assets; NEE has no gross profit/assets; JPM and XOM have no EV/EBIT. Banks and oil majors do not split current assets. | row dict | Show "not available for this filer" in the table instead of an empty cell. |
| 14 | minor | 55 bare `except Exception` handlers. The one at 2396 blanks the F-score, and the one at 2442 once blanked twelve metrics without a trace. | 2391, 2396, 2442 | Count and print how many rows came back empty per metric. |

## Checks that passed

- `py_compile` passes.
- All 18 `LEADER_TESTS` part names exist as row keys: P/B, P/E, EV / EBIT, Shareholder Yield %, FCF/EV %, Cash Conv %, ROIC Spread %, ROE %, 3Y Revenue Growth %, Altman Z, Ohlson O, GP/Assets %, 12-1M Mom %, 3Y Vol %, 52W Pos %, Asset Gr %, plus `_pio`.
- No divide-by-zero path found: `_leader_pct` handles a constant or empty column, and the 8-row floor stops a one-name rank.
- The failed-test section is reachable and renders the same table format.
- "No test has a corrected chance under 5%" is true: the best corrected p in the preset family is 0.517.
- The trio's "held in both halves" claim is true: +5.3 then +4.3 on the current panel.

## What I did not check

- The page as rendered in a browser. Tabs need a finished scan.
- Anything behind a paid feed or a network call I could not reach.
