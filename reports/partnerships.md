# Partnerships: what the tests do, and the safe way to add them

Checked 2026-12-15. Evidence: `scratch/partnership_probe.md`,
`scratch/partnership_test_map.md`, `scratch/partnership_frozen_method.md`,
`scratch/massive_test.md`.

> **Status note:** the first sections are the probe taken before the gate was
> built (41 skipped names, 6,496-row scan). The current built state and current
> counts are in **Decision and what is built** near the end.

## Short answer

- **41 names are skipped by the partnership name filter, not by a failed test.**
  The filter is a name check at `android_scanner_app.py:2050`. It returns no row,
  so the name is never scored.
- **8 of the 41 are not normal company lines and must stay out.** They are an
  ETN that uses JPMorgan's bank facts (AMJB), a commodity fund (UGA), four
  preferred series (ET-PI, DLNG-PA, NGL-PB, NGL-PC), and two extra share classes
  of one partnership (FISK, OGCP). **33 unique partnership lines remain.**
- **The tests do not crash on partnerships. Many read corporate numbers as if
  they were corporate numbers.** Accruals passes 41 of 41 names. Low SBC passes
  27 of 27. Cash Conv passes 26 of 27. Those tests cannot separate partnerships.
- **Some readings are wrong or unfair.** ROE reaches 1,233% (CQP). Debt/equity
  is at or above 9.9 for 10 names. Payout is over 100% for 20 names. 17 names
  hit the corporate `DEBT>4x` gate. Only one name gets a Beneish value and one
  gets an Altman Z value.
- **If added as they are, they enter results where they do not belong.**
  Multi-test winners go from 5,489 to 5,529. WLKP (#50) and ARLP (#56) enter the
  top 100. VPRB enters 3 top-25 lists and the overlap board. AB, GLP and NMM
  show IN BUY ZONE.
- **Only 9 usable names have all four inputs of the frozen method** (10 with
  ET-PI, which has 1 day of history). The frozen mix drops a name that misses
  any input. So partnerships cannot be scored on the frozen mix.
- **The safe way is a gate, not a switch.** One primary line per company, a
  per-test "applies / does not apply" mask, partnership tags, a coverage floor,
  a separate partnership board, no buy zone, and no frozen mix or forward
  record. Do not add the names before that gate is built.

## The freeze, in plain words

The app's method is frozen. A method is the rule that picks stocks. The team
tried 3,325 methods on the 2010-2025 data. The best one, after the correction
for 3,325 tries, still had a p of 0.311. That is far from 0.05. The chosen
four-signal mix made +2.5 points a year on the S&P 500, but it failed its own
bootstrap and walk-forward tests. More tries on the same data would find a
bigger number, not a better method.

So the search is closed. Allowed work is the forward record, data quality, bug
fixes and clear words. The freeze lifts in only two cases: a point-in-time
fundamentals source, or two full years of forward record. `reports/decisions.md`
holds the full record.

Partnerships are not a freeze question. They are a data-quality and display
question. Adding them does not need a new method search. It needs the gate
below so their numbers are read correctly.

## Why partnerships were left out

The filter is not a test result. It is a name check. It matches `L.P.`, `LP`,
`MLP`, `LIMITED PARTNERSHIP` and `ROYALTY TRUST` in the Yahoo short name or the
industry text. A match returns no row.

The filter is also not exact. 11 wide-list names match the same pattern but are
already in the saved scan, because Yahoo drops or truncates "LP":

| Names already in the scan | What they are |
| --- | --- |
| EPD, PAA, KRP, RSTRF, GHI, NEN | Partnerships scored on the corporate tests |
| BNO, USO, UNL, USL, UNG | Commodity funds |

USO, USL and BNO show **2 of 16 tests, composite 75.0**, and are counted in
multi-test winners today. The caption "Excludes K-1 Partnerships" (line 6927)
is false in both directions. That is a bug whatever partnership policy is
chosen.

## What the probe did

The probe ran the app's own audit for all 41 skipped names with the name filter
turned off **in memory only**. The repo code did not change. It used Yahoo and
SEC only, with no Tiingo or Twelve Data calls. All 41 returned an audit in about
90 seconds. The probe then merged the 41 rows with the saved 6,496-row scan in
memory and ran the app's own leader tables and investor methods.

## Which tests work for a partnership

`pass` means 1 or 2 points, the same rule the multi-test winners use.

| Test | Scored | Pass | Read for partnerships |
| --- | ---: | ---: | --- |
| Momentum | 40 | 27 | **Works.** Price only. ET-PI has 1 day and is excluded. |
| Margin Stab | 35 | 24 | **Works.** Operating margin from SEC facts. |
| Low SBC | 27 | 27 | **Works, but trivial.** Partnerships grant little share-based pay. |
| Accruals | 41 | 41 | **Real number, no separation.** Heavy depreciation makes cash flow far above net income. |
| Cash Conv | 27 | 26 | **Real number, saturated.** Same depreciation effect. |
| Low Disrupt | 34 | 31 | **Partial pass only.** Full pass needs debt/equity under 0.6, which is rare for an MLP. |
| Balance Sheet | 37 | 10 | **Corporate leverage bar.** Missing Altman Z counts as a pass, so a blank is easier than a low Z. |
| Piotroski | 37 | 33 | **Partial score.** The app does not rescale the F-score to 9, so a partnership that passes 6 of 6 checks gets 6, never 7. |
| Buffett Moat | 35 | 23 | **ROE and leverage distort it.** Gross margin is missing for 26 of 41, so the moat count is capped. |
| Quant Factor | 24 | 17 | **ROE distortion.** Small or negative partners' capital gives false high ROE. |
| GARP | 21 | 9 | **Missing PEG counts as OK.** EPS growth is not distribution growth. |
| Ben Graham | 24 | 8 | **Current ratio under 1.5 is normal for an MLP.** A missing current ratio is ignored; a real low one fails. |
| Value + Quality | 38 | 31 | **Mixed.** Needs only 3 of 6 bands. GP/assets is missing for 21 and Ohlson O for 17, so the score can speak for the frozen mix without its inputs. |
| ROIC Spread | 10 | 4 | **Mostly blank.** The app reads only stockholders' equity, not partners' capital. |
| Beneish | 1 | 1 | **Not usable.** 40 of 41 blank. |
| Frozen four-signal mix | 10 | - | **Only 9 names after ET-PI is removed.** The mix drops a name with any missing input. |

## Wrong or risky readings found

- **ROE over 100%:** CQP 1,233%, VPRB 207%, DKL 199%, USAC 175%, HESM 163%.
  **ROE under -50%:** NGL and its two preferred lines, -67%.
- **Debt/equity at or above 9.9 for 10 names.** 7 names have negative book
  value. The 9.99 is a sentinel, not a measured ratio. It must not be shown as
  a number.
- **Payout over 100% for 20 names.** MLPs distribute cash that includes
  depreciation, so distributions can exceed GAAP earnings. IEP shows a 65%
  dividend yield and a 57x payout. Check the price and the rate before display.
- **17 names hit the `DEBT>4x` gate** and lose 30% of the composite score.
  A 4.0x net debt/EBITDA line is normal for a midstream MLP.
- **Unit issuance is normal MLP financing.** The corporate dilution gate hits
  IEP, MNR (+17.7%) and TXO (+25.8%).
- **Only 1 name gets an Altman Z.** XIFR gets 0.05 and the `Z<1.8` gate. The
  other 40 get no gate at all, because a missing Altman Z counts as a pass.
- **VPRB** (VPR Brands, LP): price $0.105, market cap $9.6M, P/E 0.48, ROE
  207%, gross margin 93%. It ranks in 3 top-25 lists on those values.
- **AB** (AllianceBernstein Holding L.P.) goes down the financial branch. It
  shows IN BUY ZONE. It needs its own decision, not the ordinary mask.

## Where the 41 would land if added as they are

| Table | Result |
| --- | --- |
| Multi-test winners | 5,489 to 5,529 names; 40 partnership rows counted |
| Multi-test winners, top 25 | 0 partnership names |
| Multi-test winners, top 100 | WLKP #50 (14 of 14 scored), ARLP #56 (14 of 14) |
| Leader tests, top 25 | SGU, WLKP, VPRB |
| Investor methods, top 25 | ARLP, NRP, DLNG, VPRB |
| Names in more than one top list | VPRB (3 lists) |
| Buy zone | AB, GLP, NMM |

WLKP and ARLP pass 14 of 14 scored tests. That count rests on tests that are
nearly automatic for an MLP (Accruals, Low SBC, Cash Conv, Low Disrupt, Value +
Quality) and a partial Piotroski. It is not proof that they are better than the
15-of-16 companies above them.

## The safe way to add them

1. **Entity gate.** Keep one primary common line per CIK. Exclude ETFs, ETNs,
   funds, preferred series and extra share classes. This removes AMJB, UGA,
   ET-PI, DLNG-PA, NGL-PB, NGL-PC, FISK and OGCP. AMJB stays out because its CIK
   is JPMorgan (19617), not because its name contains "MLP". 33 lines remain.
2. **Read partnership tags.** Add `PartnersCapital` (present for 38 of 41),
   `MembersEquity`, the unit counts and the distribution tags to the SEC reader.
   This fixes ROIC Spread, P/B, GP/assets and Ohlson O coverage. It is a data
   fix, not a new method.
3. **Per-test applicability mask.** Each test gets "applies" or "does not
   apply" for the entity. Not applicable is not 0 and not a plain blank. Save
   `Entity Type`, `Applicable Tests` and `Test Applicable: <name>` columns, so
   the saved CSV can tell "no data" from "not applicable".
4. **Coverage floor.** A name enters multi-test winners only when it has at
   least 9 applicable tests scored (or the same 56% share). Show "passed N of M
   applicable", not "of 16". This also removes the 1,656 low-data names that sit
   in the list today.
5. **Separate partnership board.** Put the 33 lines in their own list. Keep
   them out of the corporate 16-test winners, leader tests and investor methods
   until each test is checked. No Safe Buy or IN BUY ZONE until the fair-value
   model is checked with distributions, leverage and cost of capital.
6. **Keep them out of the frozen mix and the forward record.** Only 9 names
   have all four inputs, and the mix drops incomplete names. The index scan and
   the alert log already skip partnerships at lines 1501, 1534 and 1583, so the
   forward record is safe today. Do not change that.
7. **Fix the caption and the 11 names already in the scan.** USO, USL, BNO, UNG
   and UNL are funds, not companies. EPD, PAA, KRP, RSTRF, GHI and NEN are
   partnerships scored on corporate tests. Remove them or label them, and make
   the caption match the real rule.

## Decision and what is built (2026-12-15)

The owner chose **Option A**. The first gate step is built and run:

- **Entity classifier:** `tools/entity_type.py` classifies each line as
  Corporation, Partnership, Royalty Trust, Fund, Preferred/Secondary or
  Uncertain. It uses the full wide-list name, the LLC 10-K tax sentence (kept
  as ticker overrides with the reason) and the partnership tags. Self-test:
  21 entity cases and 34 frame cases pass.
- **Saved flags:** `data/whole_market_scan.csv.gz` now has `Entity Type`,
  `Is Partnership`,   `Entity Reasons` and `Entity Confidence` columns. Current counts:
  5,438 Corporation, 44 Partnership, 0 Royalty Trust, 67 Fund, 986
  Preferred/Secondary, 2 Uncertain.
- **The 41 skipped names were added** from the saved audit
  (`scratch/partnership_raw.json`). Coverage is now **6,537 of 6,609** names;
  **72** names still have no quote. The 8 non-company lines (AMJB, UGA, ET-PI,
  DLNG-PA, NGL-PB, NGL-PC, FISK, OGCP) are flagged as Fund or
  Preferred/Secondary and stay out of the partnership board.
- **44 operating partnerships** are flagged: 11 that already got by (6 LP and
  5 LLC) plus the 33 skipped lines. The expanded classifier also catches funds,
  preferred, note, warrant, right and unit lines that the old name check
  missed; they are now out of the corporate tables too (986 secondary lines in
  the current merge).
- **The app keeps them separate:** the corporate winners, score tests, leader
  tests, investor methods and overlap list use corporations only, and names
  marked Low Data are left out. A new **🤝 Partnerships** tab shows the 44
  lines. It hides Status and Safe Buy, so no partnership shows a buy zone. The
  top caption no longer says "Excludes K-1 Partnerships".
- **Counts after the quality fixes:** 23 corporations show IN BUY ZONE, after the
  merge reapplied the quality and action guard (the earlier 133 included rows
  that failed the quality guard). No partnership shows one; each partnership row
  is set to "Partnership (reference only)". Corporate tables: 3,570 corporations
  with enough data; 3,520
  multi-test winners; median composite 34.7 (down from 5,489 before the Low
  Data and entity filters). The first 137 / 3,704 / 3,651 figures were from the
  first merge before the expanded entity gate and audit fixes.
- **Reports:** `tools/whole_market.py` classifies and masks at merge,
  `tools/data_check.py` checks the flags and the mask, and
  `reports/whole_market.md` lists the entity counts and the 4 partnership tests.

The index scan and the forward record have **no partnership leak** today. The
audit row and `log_scan` now carry `Entity Type` for future index logs; the
older saved `cache/scan_log.csv` rows have no entity column.

What the gate now does:

1. **Per-test applicability mask — done.** A partnership keeps only the 4 tests
   that are valid for it: Momentum, Margin Stab, Low SBC and ROIC Spread. The
   other 12 are marked not applicable and blank. `Test Applicable: <name>` and
   `Applicable Tests` are saved; a fund, preferred line or uncertain line keeps
   no test.
2. **Partnership tags — done.** The SEC reader now reads `PartnersCapital`,
   `MembersEquity`, partnership unit counts and distribution tags. After a
   re-audit of the 44 lines, ROIC Spread is scored for **41 of 44** (was 10 of
   41). Momentum is scored for 44, Margin Stab 37, Low SBC 28.
3. **Coverage floor — done.** Names marked Low Data are left out of the
   corporate tables. `whole_market_leaders` also keeps the partnership board
   separate.
4. **Buy zone — suppressed.** Partnership rows have no Composite Score, no Safe
   Buy, no Fair Value and no buy zone. No partnership valuation model exists
   yet.
5. **Frozen mix and forward record — kept out.** The index scan and alert log
   still skip partnerships, and only 9 usable partnerships have all four frozen
   inputs, so the mix drops the rest.

Still to build: partnership-specific tests (EV/EBITDA, distribution coverage,
leverage, FCF yield) and a partnership buy/sell model. Those are new tests, so
they need the owner's decision and a test plan before they are shown.

Options B and C were not chosen. Option B was: keep partnerships out and fix
only the caption and the 11 names. Option C was: add only the 9 names with all
four frozen inputs.

## Keys and sources

- `MASSIVE_API_KEY` is saved and works. It behaves like Stocks Basic: grouped
  daily with OTC, about 2 years of history, no snapshot. It adds almost nothing
  for the missing names: 0 of the 39 unique no-quote names appear on 7 sampled
  days. The 6 that appear are OTC warrants already in the scan. It does hold
  `ETpI` (the ET preferred line) with 488 daily rows.
- `TIINGO_API_KEY` and `TWELVEDATA_API_KEY` are saved. Tiingo gave usable rows
  for 5 of the 39 unique names.
- `FMP_API_KEY`, `ALPHAVANTAGE_API_KEY`, `BUSINESSQUANT_API_KEY` and
  `TAVILY_API_KEY` were saved and checked live on 2026-12-15. FMP and Alpha
  Vantage work for the single-stock lookup panels (FMP free plan blocks OTC
  symbols; Alpha Vantage gives 25 calls a day and 5 a minute). Business Quant
  free plan returns only an AAPL preview. The new Tavily key has credits, and
  the local December count was reset to 1 of 950. Gemini works but the app does
  not use it.
- No new source is needed for the partnership decision. Yahoo already gives 40
  of the 41 a price and 3 years of history.
