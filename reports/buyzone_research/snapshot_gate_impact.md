# Current-snapshot gate impact and delisted/CIK coverage audit

Date: 2026-12-17. Research only. No scan, panel, frozen signal, weight, score,
rank, buy-zone test, report or app file was changed.

Files:
- `scratch/buyzone_snapshot_gates.py`
- `reports/buyzone_research/snapshot_gate_impact.md`

## Part 1: What the research gates would do to the saved scan

### Scan counts and definitions

`data/whole_market_scan.csv.gz` has **6,536 rows** and **131 columns**.
The exact buy-zone set is `Status == "IN BUY ZONE"`: **24 rows**.
The broader safe-buy set is `Safe Buy / Stop` non-null: **337 rows**.
All 24 buy-zone rows are inside the 337 safe-buy rows.

Both sets already pass the app's own gates:
- `Gates == PASS`: **24/24** buy-zone rows and **337/337** safe-buy rows.
- `Quality Gate == PASS`: **24/24** buy-zone rows and **319/337** safe-buy rows.

The table below counts observed failures only. A missing value is shown in its
own column and is **not** treated as a fail here. Missing values are treated as
fails in the strict combined-gate check later.

| Gate | Buy fails | Buy missing | Buy-zone tickers hit | Safe-buy fails | Safe-buy missing |
|---|---|---|---|---|---|
| Altman Z < 1.8 | 0 | 3 | — | 2 | 163 |
| Altman Z < 3.0 (sensitivity) | 5 | 3 | EZPW, UNH, ALV, MAT, BMY | 34 | 163 |
| Beneish M-Score > -1.78 | 0 | 15 | — | 0 | 255 |
| Beneish Flag Red Flag | 0 | 15 | — | 0 | 255 |
| Beneish Flag Watch or Red Flag | 0 | 15 | — | 5 | 255 |
| Interest Cov < 3 | 0 | 15 | — | 9 | 239 |
| Current Ratio < 1 | 4 | 0 | HRB, ADBE, MCY, UNH | 63 | 75 |
| Debt / Equity > 2 | 1 | 0 | HRB | 28 | 0 |
| Debt / Equity > 5 | 1 | 0 | HRB | 2 | 0 |
| Debt / Equity > 10 | 1 | 0 | HRB | 2 | 0 |
| Risk: Debt Danger true | 0 | 0 | — | 15 | 0 |
| Risk: Acc Flag Red Flag | 0 | 0 | — | 32 | 1 |
| Risk: Acc Flag Watch | 6 | 0 | ALV, MAT, BMY, UHS, GOOG, GOOGL | 33 | 1 |
| Risk: Acc Flag Red or Watch | 6 | 0 | ALV, MAT, BMY, UHS, GOOG, GOOGL | 65 | 1 |
| ROIC Spread % < 0 | 0 | 0 | — | 39 | 4 |
| FCF/EV % < 0 | 2 | 0 | GOOG, GOOGL | 9 | 1 |
| SEC SBC % > 20 | 1 | 2 | EVR | 18 | 49 |
| SEC SBC % > 10 (sensitivity) | 7 | 2 | ADBE, ACN, SAIC, MAT, EVR, GOOG, GOOGL | 40 | 49 |
| 12-1M Mom % < -20 | 3 | 0 | ADBE, LOPE, MAT | 23 | 0 |
| Price < 70% of 200-DMA | 1 | 0 | ENS | 2 | 0 |

Financial-gate notes:
- `Risk: Acc Flag` has four values: Clean, Watch, Red Flag, Insufficient Data. Among the 24 buy-zone rows, 18 are Clean and 6 are Watch; none are Red Flag. The 6 Watch names are ALV, MAT, BMY, UHS, GOOG and GOOGL.
- `Beneish M-Score > -1.78` and `Beneish Flag Red Flag` hit zero buy-zone names among the 9 rows with Beneish data. The other 15 buy-zone names have no Beneish value. All 9 available M-Scores are Clean (-2.88 to -2.44).
- `Interest Cov < 3` hits zero buy-zone names among the 9 rows with data. The other 15 buy-zone names have no interest-coverage value.
- `Altman Z < 1.8` hits zero buy-zone names among the 21 rows with data. Three buy-zone names have no Altman Z: MCY, HAL and ENS. The five names below the 3.0 sensitivity are EZPW (2.92), UNH (2.87), ALV (2.86), MAT (2.76) and BMY (2.21).
- `SEC SBC %` is stock-based pay divided by operating cash flow, in percent (`tools/formula.py`). The >20% test is therefore in the right units. It hits EVR (53.7%) among the 22 buy-zone rows with data; ALV and HAL are missing this field. The >10% sensitivity hits 7 buy-zone rows: ADBE, ACN, SAIC, MAT, EVR, GOOG and GOOGL.
- `Price < 70% of 200-DMA` is computed from the saved `Price / 200-DMA` columns because the scan has no single price/200-DMA ratio field. ENS is the only buy-zone name below the line: 129.69 / 185.81 = 0.698, or -30.2% against the 200-day average. The next lowest are LOPE (-28.0%) and MCY (-24.3%).
- **Share issuance / dilution is not testable as a historical gate from this scan.** There is no shares-change or dilution column. The only dilution-related field is the current-snapshot `Quality Gate` category `SHARES UP >2%`: 13 of 337 safe-buy rows carry it, but 0 of the 24 buy-zone rows do (all 24 are `PASS`). That is a current flag, not a usable threshold history.

SEC SBC distribution for context:

| Group | n non-null | Min | Median | P75 | P90 | Max |
|---|---|---|---|---|---|---|
| All scan rows | 3092 | -4.10 | 7.70 | 20.50 | 56.37 | 28036.90 |
| Safe-buy rows | 288 | 0.00 | 4.55 | 7.10 | 12.79 | 53.70 |
| IN BUY ZONE | 22 | 1.30 | 7.05 | 12.68 | 16.81 | 53.70 |

The 24-row buy-zone distribution is narrow except EVR: median 7.05%, P90
16.81%, maximum 53.7%. Only EVR is above 20% and seven are above 10%.
The 337-row safe-buy set has median 4.55%, P90 12.79% and maximum 53.7%.

### Financial-sector gate exposure

The scan's own `Sector` field labels **5 of the 24** buy-zone rows as
`Financial Services`: **EZPW, MCY, SEIC, FCFS and EVR**. Their data:

| Ticker | Altman Z | Interest Cov | Current Ratio | Debt / Equity | Beneish Flag | SBC % | 12-1M Mom % | FCF/EV % | ROIC Spread % | Debt Danger |
|---|---|---|---|---|---|---|---|---|---|---|
| EVR | 4.41 | 33.7 | 1.61 | 0.53 | — | 53.7 | -13.3 | 6.70 | 28.5 | False |
| EZPW | 2.92 | — | 4.54 | 0.69 | — | 9.0 | 32.5 | 8.75 | 3.8 | False |
| FCFS | 3.22 | — | 4.81 | 1.24 | — | 3.5 | 9.0 | 5.26 | 8.7 | False |
| MCY | — | — | 0.86 | 0.21 | — | 1.3 | -8.8 | 15.77 | 15.9 | False |
| SEIC | 18.43 | — | 4.31 | 0.02 | — | 9.4 | 28.9 | 5.93 | 17.8 | False |

What would hit those five:
- **Debt / Equity > 2 / 5 / 10:** none. The highest is FCFS at 1.24. The one
  buy-zone name above every D/E threshold is HRB (17.83), which the scan labels
  Consumer Cyclical.
- **Current Ratio < 1:** MCY (0.86). A financial-sector exemption would remove
  this hit.
- **Altman Z < 3.0:** EZPW (2.92). MCY has no Altman Z. A financial-sector
  exemption would remove both concerns; Altman Z < 1.8 hits none.
- **Interest Cov < 3:** none observed; four of the five (EZPW, MCY, SEIC, FCFS)
  are missing interest coverage. In a strict missing-is-fail rule those four
  would be blocked. EVR has 33.7.
- **Beneish:** all five are missing. A strict missing-is-fail rule would block
  all five; no observed Red Flag.
- **SEC SBC > 20%:** EVR (53.7%). This is stock pay / operating cash flow for a
  people-heavy financial firm; a sector exemption may be appropriate, but it is
  not tested here.
- **FCF/EV < 0, 12-1M Mom < -20, ROIC Spread < 0, Debt Danger:** none hit the
  five financial names.
- **Risk: Acc Flag:** all five are Clean.

`data/sectors.csv` is **not** a reliable sector map for this snapshot. It
matches only **12/24** buy-zone tickers and **124/337**
safe-buy tickers. None of the 12 matched buy-zone rows is mapped
to Financials, because the five Financial Services names are among the missing
12. Among the matched safe-buy rows, 27 are Financials. This audit
therefore uses the scan's `Sector` column for the financial check, and reports
the stale sector file as a coverage gap.

### Combined hard-gate check

Core gate: `Altman Z < 1.8`, `Interest Cov < 3`, `Current Ratio < 1`,
`FCF/EV < 0`, `12-1M Mom < -20`, `Beneish Flag Red Flag`.
Broader gate adds `Debt / Equity > 2`, `Risk: Debt Danger`, `ROIC Spread < 0`,
`SEC SBC > 20%` and `Price < 70% of 200-DMA`.

| Combined gate | Buy-zone observed | Buy-zone strict (missing = fail) | Safe-buy result | Missingness |
|---|---|---|---|---|
| Core 6: Altman<1.8, Interest Cov<3, Current Ratio<1, FCF/EV<0, Mom<-20, Beneish Red Flag | Observed: 8/24 fail; 16/24 pass observed | Strict all present and pass: 4/24 (BBY, ACN, ALV, BRC) | Observed fail 95/337; strict pass 19/337 | Any missing core field: 18/24 buy; 308/337 safe |
| Broader observed: Core 6 + D/E>2, Debt Danger, ROIC<0, SBC>20, Price<70% of 200-DMA | Observed: 10/24 fail; 14/24 pass observed | Strict all present and pass: 3/24 (BBY, ACN, BRC) | Observed fail 140/337 | Any missing field: 19/24 buy; 312/337 safe |

Details on the 24 buy-zone names:
- **Observed core failures (8):** HRB (Current Ratio 0.72; also D/E 17.83),
  ADBE (Current Ratio 0.80; Mom -32.3%), LOPE (Mom -30.3%), MCY (Current Ratio
  0.86), UNH (Current Ratio 0.74), MAT (Mom -28.1%), GOOG and GOOGL (FCF/EV
  -0.04% each). GOOG and GOOGL are two share classes of one issuer, so this is
  7 issuers, not 8.
- **Observed core survivors (16):** BBY, AYI, EZPW, PRDO, SEIC, ACN, ALV, FCFS, SAIC, BMY, EVR, BRC, HAL, UHS, BR, ENS.
- **Observed broader failures (10):** the eight above plus EVR (SBC 53.7%) and
  ENS (Price/200-DMA 0.698). Broader observed survivors (14):
  BBY, AYI, EZPW, PRDO, SEIC, ACN, ALV, FCFS, SAIC, BMY, BRC, HAL, UHS, BR.
- **Strict all-evidence core pass (missing = fail): only 4 of 24:** BBY, ACN, ALV, BRC.
  The other 20 are either observed failures or have at least one missing core
  field. **18 of 24** have at least one missing core field:
  AYI, EZPW, ADBE, LOPE, MCY, PRDO, SEIC, FCFS, SAIC, MAT, BMY, EVR, HAL, UHS, GOOG, GOOGL, BR, ENS.
- On the 337 safe-buy rows, the core observed gate fails **95**;
  **308** have a missing core field; only
  **19** pass strictly
  with all fields present. The broader observed gate fails **140/337**.
- If `Risk: Acc Flag == Watch` is additionally treated as a warning gate, the
  six buy-zone names are ALV, MAT, BMY, UHS, GOOG and GOOGL. Three of them (MAT,
  GOOG, GOOGL) are already core failures, so the rule would add ALV, BMY and UHS.

### Part 1 conclusion

The current 24 buy-zone names are clean on the app's existing `Gates` and
`Quality Gate` columns, but every new research gate has a measurable cost or a
missing-data cost:
- **Zero observed hits** among the 24: Altman Z < 1.8, Beneish M-Score > -1.78,
  Beneish Red Flag, Interest Cov < 3, Debt Danger, ROIC Spread < 0. The
  Debt/Equity > 2 gate also hits none of the five financial names (it hits HRB,
  a Consumer Cyclical name).
- **Highest observed impact:** Current Ratio < 1 (4 names), 12-1M Mom < -20
  (3 names), FCF/EV < 0 (2 share classes of GOOG), Debt/Equity > 2 (HRB),
  SEC SBC > 20% (EVR), Price < 70% of 200-DMA (ENS).
- **Sensitivity impact:** Altman Z < 3.0 (5), SEC SBC > 10% (7), Acc Flag Watch
  (6), Beneish missing (15), Interest Cov missing (15).
- **Strict fail-closed would leave only 4 of 24** because 18 names lack at
  least one of Altman Z, Beneish or interest coverage. That is a data coverage
  limit, not evidence that 20 companies are unsafe.
- **Financial-sector relief matters for MCY (Current Ratio < 1) and EZPW
  (Altman < 3.0 sensitivity), and for EVR's SBC > 20% if that gate is applied.**
  The D/E gate does not hit the five financial names; it hits HRB, which is
  classified Consumer Cyclical. The existing `data/sectors.csv` cannot be used
  as the sole financial filter because it misses 12 of the 24 buy-zone tickers.

## Part 2: Saved delisted, membership and CIK coverage

### What is saved

- Saved price files: **1,766 unique tickers** across
  `cache/daily_*.csv` and `cache/tiingo2_*.csv`.
- Saved SEC companyfacts files: **1,813 CIK keyed files**
  (`cache/facts_*.json`, excluding `facts_manifest.json`). They are keyed by CIK,
  not ticker.
- `data/membership_changes.csv`: **8,378 rows**, 4,192
  adds and 4,186 removes across S&P 500/400/600.
  It has only `index, date, ticker, company, action` — **no reason code**, so it
  cannot separate bankruptcy from takeover, index reshuffle or ticker change.
- Six membership snapshot files were checked: `sp500_membership.csv`,
  `sp500_membership_since2019.csv`, `data/sp500_membership_before_snapshot.csv`,
  `data/sp400_membership.csv`, `data/sp600_membership.csv` and
  `data/sp600_membership_pit.csv`.

### Membership snapshot coverage (2010-2025 overlap)

| Membership file | Rows | Unique tickers | Ended rows | Overlap 2010-25 tickers | Ended tickers in overlap | Ended with price | Ended with CIK | Ended with cached SEC facts |
|---|---|---|---|---|---|---|---|---|
| sp500_membership.csv | 861 | 861 | 358 | 802 | 320 | 296 (92.5%) | 314 (98.1%) | 275 (85.9%) |
| sp500_membership_since2019.csv | 654 | 654 | 151 | 630 | 148 | 144 (97.3%) | 145 (98.0%) | 132 (89.2%) |
| data/sp500_membership_before_snapshot.csv | 881 | 881 | 378 | 824 | 342 | 311 (90.9%) | 336 (98.2%) | 291 (85.1%) |
| data/sp400_membership.csv | 988 | 950 | 589 | 919 | 578 | 365 (63.1%) | 494 (85.5%) | 248 (42.9%) |
| data/sp600_membership.csv | 603 | 603 | 0 | 603 | 0 | 0 (n/a) | 0 (n/a) | 0 (n/a) |
| data/sp600_membership_pit.csv | 1685 | 1625 | 1126 | 1227 | 691 | 183 (26.5%) | 264 (38.2%) | 105 (15.2%) |

Read this table by row:
- **S&P 500 coverage is relatively good but incomplete.** The root
  `sp500_membership.csv` has 320 ended tickers in the 2010-2025 overlap; 296 (92.5%) have a saved price file and 275 (85.9%) have cached SEC facts. The
  `before_snapshot` file is slightly larger and shows 311/342 (90.9%) with price
  and 291/342 (85.1%) with facts.
- **S&P 400 ended names are weaker:** 365/578 (63.1%) have a saved price file and
  248/578 (42.9%) have cached facts.
- **S&P 600 point-in-time coverage is the biggest gap:** 183/691 (26.5%) of
  ended tickers in the overlap have a saved price file and 105/691 (15.2%) have
  cached facts. The current `sp600_membership.csv` has zero ended rows because it
  is a current snapshot.
- CIK coverage is higher than facts coverage in every file, so missing facts are
  not only missing identifiers; many CIKs have no matching local facts JSON.

### Removal log coverage

| Removal set | Removal events | Unique removed tickers | Has saved price | Price missing | Has cached SEC facts | Facts missing | CIK known |
|---|---|---|---|---|---|---|---|
| All removals (any date) | 4186 | 3321 | 795 (23.9%) | 2526 | 590 (17.8%) | 2731 | 997 (30.0%) |
| Removals 2010-2025 | 1614 | 1341 | 555 (41.4%) | 786 | 403 (30.1%) | 938 | 721 (53.8%) |
| S&P 500 removals 2010-2025 | 264 | 264 | 217 (82.2%) | 47 | 206 (78.0%) | 58 | 233 (88.3%) |
| S&P 400 removals 2010-2025 | 576 | 566 | 304 (53.7%) | 262 | 222 (39.2%) | 344 | 410 (72.4%) |
| S&P 600 removals 2010-2025 | 774 | 764 | 199 (26.0%) | 565 | 112 (14.7%) | 652 | 280 (36.6%) |

The removal log is all-index and does not identify the reason. Even inside
2010-2025, only **41.4%** of the 1,341 unique removed tickers have a
saved price file, and only **30.1%** have cached SEC facts. The
S&P 500 subset is much better covered than S&P 600, but still misses 47 of 264
S&P 500 removal tickers for price (17.8%) and 58 for facts (22.0%).

### The pasted claim about an 89-company bankruptcy / CIK list

No 89-company verified bankruptcy or CIK list was found in the saved files.

Evidence checked:
- A targeted text search for `89` next to `companies`, `CIK` or `bankrupt` across
  saved reports, scratch markdown/JSON and data files returned **0 hits**.
- No saved file has `bankrupt` in its name.
- `data/membership_changes.csv` has no removal-reason column; it cannot support
  a bankruptcy list.
- `reports/missing_names_classified.md` documents **73 missing scan tickers**
  (39 unique CIKs: 22 operating OTC/foreign corporations and 17 non-operating
  lines), not 89 bankruptcies.
- `android_scanner_app.py` has a local `run_failed_company_audit()` table with
  **15 hardcoded CIKs** and a `bankrupt_cases` variable. That is a small audit
  table, not an 89-company verified list.
- `reports/survivorship.md` already reports the panel-level limit: **273 missing
  member-years**, of which **258 have a saved price file** and **15 have none**.
  It shows the answer depends heavily on the missing-return assumption: the
  frozen mix spread is +2.5 points with no assumption, +5.5 points at -30% for
  missing names, and +10.1 points at -100%, with years beaten moving from 9/16
  to 11/16 and 14/16.

So the 89-company claim should not be cited as verified evidence in this repo.
It is not present in the saved data, and the saved removal log cannot tell a
bankruptcy from a takeover or index deletion.

### Part 2 conclusion

The saved data is usable for a carefully caveated S&P 500 study but not for a
survivorship-free 2010-2025 or 20-year study. Coverage of ended names is strong
enough to test S&P 500 ideas, weaker for S&P 400, and very weak for S&P 600
point-in-time history and all-index removals. Any backtest result on mid/small
caps or delisted names is biased toward survivors and toward companies with a
cached filing. The missing 15-18% of S&P 500 ended names and the 85% missing
small-cap facts are the main limits to fix before promoting any sell or survival
gate.
