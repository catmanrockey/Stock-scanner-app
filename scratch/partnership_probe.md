# Partnership probe: what the 16 tests give the 41 skipped names

Measured 2026-12-15. No app, tool, data, report or workflow file was changed.
Only `scratch/partnership_probe.py`, `scratch/partnership_raw.json`,
`scratch/sim_add_partnerships.py`, `scratch/partnership_sim.json`,
`scratch/partnership_probe.json` and this file were written.

## What I did

- Ran the app's own audit (`_cached_audit_ticker`) for the 41 names that
  `is_partnership_entity()` drops at `android_scanner_app.py:2050`. The filter
  was turned off **in memory only** for the scratch run; the repo code is
  unchanged.
- The audit loaded only the function part of the app (no Streamlit page), used
  the same `cik_map` / `meta_map` as `run_whole_market_headless`, and paced
  names 0.15 s apart. It used Yahoo/yfinance and SEC EDGAR only. **No Tiingo or
  Twelve Data call was made.**
- All 41 names returned an audit (0 failed) in about 90 seconds.
- Then I flattened the 41 rows with `tools/whole_market.flatten()` and merged
  them with the saved 6,496-row scan **in memory** to see where they would land
  in the app's tables. Source: `scratch/partnership_probe.json` and
  `scratch/partnership_sim.json`.

## Bottom line

1. **All 41 names get scores and pass counts under the current code, but 8 of
   them are not normal company lines and must stay out.** They are an ETN that
   uses JPMorgan's bank facts, an ETF commodity fund, four preferred series
   (ET-PI, DLNG-PA, NGL-PB, NGL-PC), and two extra share classes (FISK, OGCP) of
   the same partnership. That leaves **33 unique operating partnership lines**
   (I keep ESBA as one of the three Empire State Realty OP classes).
2. **The tests do not crash for partnerships, but many read corporate
   accounting as if it were a corporation.** The biggest wrong or unfair
   readings are: ROE on tiny or negative equity (up to 1,233%), debt/equity
   capped at 9.99 for negative book value, distributions bigger than GAAP
   earnings (payout ratio over 100% for 20 names), corporate leverage gates
   (`DEBT>4x`) that catch 17 names (19 names get at least one gate), and Altman Z
   / Beneish available for only 1 name each.
3. **If added as-is, they would enter results where they do not belong.**
   - Multi-test winners count would go from 5,489 to 5,529 (+40, of which 8 are
     the excluded duplicates/ETF/ETN; 32 remain).
   - At the default list size of 25: none enter the multi-test winners, but
     **SGU, WLKP and VPRB enter 4 leader-test top-25 lists**, and **ARLP, NRP,
     DLNG and VPRB enter 3 investor-method top-25 lists**. VPRB (price $0.105,
     market cap $9.6M) appears in 3 lists and would enter "names in more than
     one top list".
   - At list size 100: WLKP (#50) and ARLP (#56) enter the multi-test winners,
     and partnership names take 11 leader-test top-100 places (with repeats
     across blocks).
   - Three names show **IN BUY ZONE** (AB, GLP, NMM) and 8 get a Safe Buy price.
   - The existing scan already has this problem: USO, USL and BNO (funds that
     slip through the name filter) each show **2/16 tests and a composite score
     of 75.0**, and are counted in multi-test winners.
4. **Only 10 of 41 names (9 after ET-PI is excluded) have all four signals of
   the frozen method** (book/market, gross profit/assets, accruals, Ohlson O).
   Gross profit/assets exists for only 20 of 41 names, Ohlson O for 24. The
   freeze decision does not depend on this probe, but a partnership must not be
   scored on the frozen mix unless all four inputs exist.

## Per-test results on the 41 names

`pass` means points 1 or 2 (`pts >= 1`), the same rule the multi-test winners
use. The scan base rate is from the saved 6,496-row scan and is shown for
comparison.

| Test | Scored | Blank | Pass (>=1) | Full (2) | Old scan pass rate | Read for partnerships |
|---|---:|---:|---:|---:|---:|---|
| Piotroski | 37 | 4 | 33 | 3 | 3,446 / 5,619 (61%) | Arithmetic works. F-score from filings; 30 of 33 are partial (F>=4). Corporate 9-check score, not MLP-specific. |
| Momentum | 40 | 1 | 27 | 20 | 2,659 / 5,909 (45%) | **Works.** Price history only. ET-PI has 1 day (excluded). |
| Accruals | 41 | 0 | **41** | 37 | 5,663 / 6,346 (89%) | **Works, but passes almost automatically.** 37 full (ratio <= 0), 4 partial (0 to 0.05). It is a real number, but separates almost nothing. |
| Beneish | 1 | 40 | 1 | 1 | 1,245 / 1,450 (86%) | **Not usable.** Only WLKP gets a value; 40 blank. |
| Ben Graham | 24 | 17 | 8 | 5 | 1,179 / 2,786 (42%) | **Works where EPS and book value are positive.** Blank for negative book value (correct). |
| CAN SLIM | 25 | 16 | 12 | 2 | 1,826 / 2,774 (66%) | **Partial.** EPS growth missing for 16 of 41; quarterly growth is noisy for MLPs. |
| ROIC Spread | 10 | 31 | 4 | 2 | 1,305 / 5,219 (25%) | **Weak coverage.** 31 blank; invested capital breaks with negative equity. |
| Cash Conv | 27 | 14 | **26** | 24 | 2,309 / 3,246 (71%) | **Works, but saturated.** 26 of 27 available pass. CFO/NI is high because of D&A; distributions are not in the ratio. |
| Margin Stab | 35 | 6 | 24 | 11 | 1,630 / 4,135 (39%) | **Works.** Operating margin from SEC facts; commodity MLPs move a lot. |
| Low SBC | 27 | 14 | **27** | 23 | 2,418 / 3,290 (73%) | **Works, but trivial pass.** 27 of 27 pass; partnerships grant little share-based comp. |
| Quant Factor | 24 | 17 | 17 | 14 | 876 / 2,598 (34%) | **Needs a ROE sanity cap.** Uses ROE relative to sector and P/E. Negative/tiny equity gives false passes. |
| GARP | 21 | 20 | 9 | 7 | 1,032 / 2,337 (44%) | **Needs a ROE/EPS sanity cap.** Also needs P/E and EPS growth; many blanks. |
| Buffett Moat | 35 | 6 | 23 | 5 | 1,260 / 5,448 (23%) | **Needs a ROE sanity cap and leverage rule.** Pass rate is 66% here vs 23% in the scan. |
| Low Disrupt | 34 | 7 | **31** | 0 | 2,853 / 3,731 (76%) | **Never full pass** because full needs debt/equity < 0.6; partial passes on margin stability alone. Leverage threshold is corporate. |
| Balance Sheet | 37 | 4 | 10 | 3 | 2,138 / 3,804 (56%) | **Corporate leverage bar.** Net debt/EBITDA > 4.0 is normal for many MLPs; this drives the `DEBT>4x` gate. |
| Value + Quality | 38 | 3 | **31** | 9 | 3,373 / 5,594 (60%) | **Mixed.** Needs only 3 of 6 checks, so accruals plus two others pass it. GP/assets missing for 21 and Ohlson O for 17 of 41. |
| **Frozen 4-signal mix** | **10** | **31** | - | - | - | Only ET, CQP, ET-PI, GLP, NMM, SPH, SUN, VPRB, WES, WLKP have all four (9 after ET-PI is excluded). |

## The 8 names that must stay out (or be deduplicated)

| Ticker | Why |
|---|---|
| **AMJB** | Alerian MLP Index ETN. Its CIK is 19617, **JPMorgan Chase**, which is already in the scan as JPM. The audit used JPM's bank cash flow (`cfo` -$147.8B) as if it were a non-financial company and gave it 3 passes in 4 scored tests (Momentum 2, ROIC Spread 2, Accruals 1). It would enter multi-test winners. |
| **UGA** | United States Gasoline Fund LP. `quoteType = ETF`, commodity fund. Only 2 of 16 tests scored (Momentum 2, Accruals 2), but composite **75.0** and 2 passes put it in multi-test winners. |
| **ET-PI** | ET preferred series. Same CIK as ET, price $10.50, no market cap, **1 day** of history. Uses ET's common financials. |
| **DLNG-PA** | DLNG preferred series. Same CIK as DLNG, no market cap; only 7 tests scored. |
| **NGL-PB** | NGL preferred series. Same CIK as NGL. |
| **NGL-PC** | NGL preferred series. Same CIK as NGL. |
| **FISK** | One of three classes of Empire State Realty OP, L.P. (same CIK as ESBA and OGCP). |
| **OGCP** | One of three classes of Empire State Realty OP, L.P. (same CIK as ESBA and FISK). |

Keep **ESBA** as the single Empire State Realty OP line if that company is
included. After these 8 removals: **33 unique partnership lines**, 30 of which
meet the app's normal minimum test count (`>= 9` non-financial, `>= 8`
financial). **FGPR (8 tests), MMLP (8) and IEP (6)** are Low Data. 32 of the 33
still have 2 or more passes (IEP has 1), so all 32 would still be counted in
multi-test winners under the current `>= 2 passed` rule, including FGPR and
MMLP although their own status says "Low Data".

## Risky readings found

### 1. ROE on negative or tiny book equity

- **ROE > 100%:** CQP **1233%**, VPRB **207%**, DKL **199%**, USAC **175%**,
  HESM **163%**.
- **ROE < -50%:** NGL, NGL-PB, NGL-PC **-67%**.
- ROE is missing for 6 names (AMJB, CAPL, DLNG-PA, FGPR, MMLP, UGA).
- These feed Buffett Moat, Quant Factor, GARP, Value+Quality (through EPS/book)
  and the financial branch. Example: CQP has 9.99+ debt/equity, P/B 7.33 and
  ROE 1233%; that is a small-equity artifact, not a 1,233% return business.

### 2. Debt/equity and leverage

- **Debt/equity >= 9.9 for 10 names:** CAPL, CQP (16.39), DKL (15.47), DLNG-PA
  (9.99), FGPR (9.99), MMLP (9.99), NGL/NGL-PB/NGL-PC (9.99), USAC (11.7).
- **Negative book value (P/B <= 0) for 7 names:** CAPL, FGPR, GEL, MMLP, NGL,
  NGL-PB, NGL-PC. The value shown as "Debt / Equity" (9.99) is a cap/sentinel
  for several of them, not a measured ratio. It must not be shown as a number.
- **17 names hit the `DEBT>4x` gate** (CAPL, DKL, ESBA, FGPR, FISK, GEL, IEP,
  KNOP, MMLP, MPLX, NGL, NGL-PB, NGL-PC, OGCP, SPH, USAC, XIFR), and **19 names
  get at least one gate** (add MNR and TXO): their composite score is cut by
  30% and Core Quality is blocked. A 4.0x net debt/EBITDA line is a corporate
  threshold and is normal for midstream MLPs.
- **Dilution gate > 3.5%** hits IEP, MNR (+17.7%) and TXO (+25.8%). Unit
  issuance is normal MLP financing; the corporate dilution rule flags it.
- **XIFR** gets the only Altman Z (0.05) and the `Z<1.8` gate; 40 of 41 have no
  Altman Z at all, so missing Altman Z means no gate while XIFR gets penalised.
  Altman Z is built for manufacturers, not partnerships (or banks).
- `MMLP` and `TXO` get the `CASH_BURN` gate.

### 3. Payout, dividend yield and distributions

- **Payout ratio > 100% for 20 names:** AB, BSM, CAPL, DKL, DMLP, ESBA, FISK,
  GEL, HESM, IEP (57x), MNR, MPLX, NGL, OGCP, PAGP, TXO, UAN, USAC, WES, WLKP.
  MLPs pay out cash that includes depreciation, so distributions exceed GAAP
  earnings. The payout percentage is not a payout ratio in the corporate sense.
- **IEP shows a 65.0% dividend yield** (price $3.08) and payout 57x. Check the
  dividend rate and the price before this value is shown anywhere.
- The sustainable-growth input `ROE x (1 - payout)` is already skipped when
  payout > 1 (code guard `0 <= payout <= 1`), so that part is safe.
- The fair-value DCF and sector P/E use corporate growth and cost-of-equity
  assumptions. Three names show **IN BUY ZONE**: AB (financial branch, $30.48
  vs $30.32), GLP ($43.50 vs $41.13), NMM ($161.17 vs $82.15, fair value
  $206.63). These buy zones were not designed or checked for MLPs.

### 4. Gross profit / assets, Ohlson O, and the frozen mix

- **GP/assets present for only 20 of 41 names**; missing for 21 (AB, AMJB, ARLP,
  BSM, DLNG, DLNG-PA, DMLP, ESBA, FGPR, FISK, GEL, HESM, KNOP, MNR, MPLX, NRP,
  OGCP, TXO, UGA, USAC, XIFR). Values include negatives and extremes: IEP
  -37.6%, MMLP 76.1%, VPRB 65.1%.
- **Ohlson O present for 24 of 41**; missing for 17. Values range from -60.32
  (DMLP) to 8.94 (VPRB); 6 are above 0 (CAPL, GEL, GLP, HESM, MMLP, VPRB).
- **Frozen method inputs all four present for only 10 names** (ET, CQP, ET-PI,
  GLP, NMM, SPH, SUN, VPRB, WES, WLKP; 9 without ET-PI). The other 31 cannot be
  scored on the frozen mix without substituting for a missing signal, which the
  method does not allow.

### 5. Other odd values to check before display

- **WLKP** has the only Beneish value (1 of 41).
- **VPRB** (VPR Brands, LP): price $0.105, market cap $9.6M, P/E 0.48, ROE
  207%, gross margin 93%, margin sigma 23.2, GP/assets 65.1%, Ohlson 8.94.
  It ranks top-25 in two leader tests and one investor method on these values.
- **DLNG** margin sigma 205.8; **DMLP** Ohlson -60.3 and current ratio 10.6;
  **CQP** ROE 1233%, margin sigma 10.9; **MNR** margin sigma 12.3, unit
  dilution 17.7%; **TXO** unit dilution 25.8%, margin sigma 16.6.
- **AB** (AllianceBernstein Holding L.P.) is the only name the app sends down
  the **financial branch** (`is_financial=True`, Asset & Wealth Management). It
  has gross margin 0.0, no F-score, no Altman/Ohlson, payout 1.03, dividend
  yield 11.5%, 10 tests scored, 7 passed and **IN BUY ZONE**. It needs its own
  decision, not the ordinary partnership mask.

### 6. Arithmetic spot check

ET: net income $5.229B, CFO $10.149B, latest assets $141.286B gives accruals
ratio -4.3%, matching the saved value. The negative accrual is real arithmetic
(high D&A). The issue is not the sum; it is that almost every partnership
passes this corporate test (41 of 41), so it cannot separate them.

## Where the 41 would land if added as-is (in-memory simulation)

Simulation: old 6,496-row scan + the 41 scratch rows, using the app's own
`flatten`, `get_top_passers_for_test`-equivalent sort, `leader_tables` and
`investor_methods.EVALUATORS`. Default list size in the app is 25 (maximum
100).

### Multi-test winners (passed >= 1, at least 2)

| Item | Before | After adding all 41 |
|---|---:|---:|
| Names counted | 5,489 | 5,529 |
| Top of list | URBN 16/16, then 15/16 | unchanged |
| Partnership names in top 25 | - | **0** |
| Partnership names in top 100 | - | **2: WLKP #50 (14/14), ARLP #56 (14/14)** |
| Partnership names counted at all | - | 40 (32 after the 8 exclusions) |

WLKP and ARLP pass 14 of 14 scored tests with `Gates = PASS`; their status is
"Cheap, but not Core Quality". Their pass counts rely on tests that are nearly
automatic for MLPs (Accruals 2, Low SBC 2 or blank, Cash Conv 2, Low Disrupt
1, Value + Quality 2) and partial Piotroski (F=4). Rank 50/56 at list size 100
is not proof that they are better than the 15/16 companies above them, nor
that the same tests mean the same thing for an MLP.

### Per-test top lists (default top 25; top 100 in brackets)

All 16 tests show large partner entries in the top 100; none in top 25 except:

| Test | Partner names in top 25 | Partner names in top 100 |
|---|---:|---:|
| Ben Graham | 1 (VPRB, first at #24) | 2 |
| Buffett Moat | 0 | 3 |
| GARP | 0 | 2 |
| Quant Factor | 0 | 3 |
| Cash Conv | 0 | 3 |
| Momentum | 0 | 4 |
| Accruals | 0 | 3 |
| Value + Quality | 0 | 2 |
| Balance Sheet / Low SBC / Beneish | 0 | 1 each |
| Piotroski / CAN SLIM / ROIC Spread / Margin Stab / Low Disrupt | 0 | 0 |

### Leader tests (`leader_tables`, default top 25)

- **SGU** — Value + quality trio
- **WLKP** — Cash machine
- **VPRB** — Cheap and profitable; Magic Formula

At top 100: SGU, UAN, DLNG (Value + quality trio); WLKP (Cash machine, Quality
minus junk); GEL (Low accruals); VPRB, SGU (Cheap and profitable; Magic
Formula); VPRB (Fama-French momentum).

### Investor methods (default top 25)

- **ARLP** — Jim Cramer
- **NRP, DLNG** — Geraldine Weiss (dividend yield)
- **VPRB** — Fama-French five factors

Partner rows also change the passed counts in methods even when they do not
enter the top 25: e.g. Mohnish Pabrai +10 passed, Peter Lynch +9, Vanguard +9,
BlackRock +8, Fama-French five factors +5, Tobias Carlisle +4.

### Names in more than one top list (top 25)

**VPRB** appears in 3 top-25 lists (Cheap and profitable, Magic Formula,
Fama-French five factors). It would be the only partnership name in the
overlap board at the default size. A $0.105 / $9.6M OTC name on P/E 0.48 and
ROE 207% should not be presented as a multi-list winner without a microcap /
OTC / data check.

### Already in the scan (existing inconsistency)

The saved scan already contains 11 LP-pattern names that skipped the filter.
Among them, **USO, USL and BNO** (commodity funds) have 2/16 tests, both
Momentum and Accruals = 2, composite **75.0**, status "Low Data (2/16 tests)".
They are counted in the 5,489 multi-test winners. UNG and UNL have 2/16 too.
EPD (12 passed), KRP (8), PAA (8), RSTRF (11) are partnerships scored on the
same corporate tests and appear in the saved scan now. So fixing the caption is
needed whatever partnership policy is chosen.

## Suggested gate to build before adding partnerships (not built)

1. **Entity gate first.** Only one primary common line per CIK. Exclude ETFs,
   ETNs, commodity funds, preferred series and secondary share classes. This
   removes AMJB, UGA, ET-PI, DLNG-PA, NGL-PB, NGL-PC, FISK, OGCP (and would
   remove existing USO/USL/BNO/UNG/UNL from the company tests). Check CIK
   against the existing scan so AMJB cannot borrow JPM's facts.
2. **Per-test applicability mask** (like the existing financial-sector `N/A`
   for Beneish). For partnerships:
   - **Not applicable unless fixed:** Altman Z and its gate; Beneish; ROIC
     Spread when equity <= 0 or invested capital is not positive; any test that
     uses ROE when book equity <= 0 or |ROE| > 100% (Buffett Moat, Quant
     Factor, GARP, financial branch ROE); Balance Sheet / `DEBT>4x` gate until
     an MLP leverage threshold is chosen; dilution gate until unit issuance is
     treated as MLP financing.
   - **Usable with caps:** Momentum (price history), Ben Graham (positive EPS
     and book value), Piotroski (label as corporate F-score), Margin Stab, Low
     Disrupt (drop or adjust debt rule), Cash Conv, Low SBC, Accruals (usable
     but non-discriminating: 41/41 pass), CAN SLIM and GARP only with sane EPS
     growth and ROE.
   - **Never compute with substitutes:** the frozen 4-signal mix if any of
     book/market, GP/assets, accruals or Ohlson O is missing. Only 9 clean
     names have all four.
3. **Sanity bounds.** Treat a test as `N/A` (not 0, not pass) when an input is
   outside a sane range: ROE > 100% or < -50%; debt/equity at the 9.99 cap;
   negative book value for debt/equity display; payout > 1 for payout display;
   dividend yield > 20% (check IEP 65%); margin sigma > 10; GP/assets < 0 or
   > 100; extreme Ohlson values outside a documented range. Show blank and
   "not applicable" instead of the raw number on the screen.
4. **Multi-test winners gate.** Require a minimum number of scored applicable
   tests (e.g. 9) and do not count a name whose status is "Low Data". Count
   passed tests out of applicable tests, not out of 16. This removes UGA, AMJB,
   FGPR, MMLP, IEP and any duplicate lines from multi-test winners. A separate
   partnership section is safer than mixing them into the corporate top 25.
5. **Leader tests and investor methods.** Skip partnership rows for any block
   whose parts rely on a masked input (P/E, P/B, GP/assets, ROE, FCF, etc.) or
   run a separate partnership leader board. At minimum, block VPRB-like
   microcap OTC rows and any name whose rank comes from a masked field.
6. **Buy/sell zone.** Suppress Safe Buy / IN BUY ZONE for partnerships until
   the fair-value model is checked with MLP distributions, leverage and cost of
   capital. Today GLP, NMM and AB show IN BUY ZONE.
7. **Caption.** "Excludes K-1 Partnerships" is already not true in either
   direction. Replace it with the exact rule chosen and apply that rule to the
   wide list before scoring.

## Limits of this probe

- Values are as of 2026-12-15 from Yahoo/yfinance and SEC companyfacts (the
  normal audit path). No Tiingo, Twelve Data or other quote source was tested.
- I did not verify each distribution, K-1, IDR or noncontrolling-interest
  figure against the filing text; the point is which tests read those figures
  as corporate numbers.
- No repo code is changed, so no app checks or tests were run for a code
  change. The scratch probe scripts ran cleanly; `scratch/partnership_probe.py`
  re-runs the audit and `scratch/sim_add_partnerships.py` re-runs the
  simulation.
