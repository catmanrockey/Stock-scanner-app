# Round-three audit — independent verification

Date: 2026-12-29. Auditor: adversarial review of `worker_round3_path.md`,
`worker_round3_ensemble.md`, `worker_round3_risk.md`,
`worker_round3_regime.md`, `fixes_round3.md`, their CSV/script outputs, and
the membership/tool diffs. This audit changed no research or production file.
It created only this report. One audit-process note is in section 6.

## 1. Bottom line

The round-three work is mostly honest and reproducible. All four research
workers report **0 strict passes** in their own protocols, and the main
path, ensemble, risk and regime numbers I rechecked match the saved CSVs.
I found **four reporting corrections** and **two fix-worker verification
gaps** that should be fixed before the results are quoted as final:

1. **Fix worker overstates the S&P 600 CIK check.** The saved SEC ticker map
   matches **595 of 603** active S&P 600 rows, not all 603. Eight active
   tickers are absent from the map: `ACA, HLX, INDV, ITGR, LXP, PCRX, QRVO,
   RAMP`. SEC submissions confirm six; `HLX` and `INDV` need current-membership
   review after 2026 corporate actions (details in section 3).
2. **Regime report wording is wrong on `not_risk_off`.** It says this overlay
   selected the same rows as the base for large caps (428 signals). The base
   has **558** signals; the overlay has 428 and is identical to the
   `trend_up` overlay, not the base. It removes 130 large signals.
3. **Risk report overstates "no rule beats baseline return".** In large caps
   that is true. In mid/small caps, `R3_conviction_tilt_hold` and
   `C4_conviction_invvol_hold` beat baseline CAGR by about 0.1-0.5 pp (within
   noise). The report's own table shows C4 mid 14.2% vs baseline 13.7%.
   Also, the full-combo volatility is **7.2% / 5.2%**, not 72% / 52%.
4. **Ensemble report has a mislabelled vote rule and mixed gross/net numbers.**
   There is no "2 of 4 votes" candidate in the results. The -5.8 pp large
   figure is `vote_3of4_no_guard` (gross -5.84, net -6.74). The bottom line
   also quotes gross for two rules where the table quotes net.
5. **Path report claims are verified**, including 68 tests, 0 strict, 19
   exploratory, the key means and the train/test splits. No lookahead was
   found. One caveat: `off15_above200_base` has `beat_universe_pct` 46.5% and
   Bonferroni p 0.06, so the headline +4.63 pp is still exploratory.
6. **Frozen rule/ranks/score/alerts/decisions are untouched.** No round-three
   worker edited them. Files modified outside the round-three expected set
   are pre-existing uncommitted changes from the earlier usability round.

## 2. Verification table

| Claim | Result | Evidence / correction |
|---|---|---|
| Regime: state definitions causal; 191 months; counts | Verified | `build_context.py` uses only data at or before month end; counts match `context_summary.json`. |
| Regime: 27 harness tests, 0 strict, 4 exploratory; exploratory = large `ey10` base + `trend_up`, `not_deep_dd`, `not_risk_off` | Verified | `harness_results.csv`: 27 rows, `passes_strict` sum 0, `passes_exploratory` sum 4, exactly those rules. |
| Regime: all numeric table values in report | Verified except one sentence | Harness, annual overlay, monthly base/overlay and snapshot numbers checked against CSVs. The exception is `not_risk_off` "same rows as base" below. |
| Regime: "not_risk_off overlay ... selected the same rows as the base for large (428 signals)" | **Wrong** | Base large `ey10` has n=558; `O_ey10_not_risk_off` has n=428, same as `O_ey10_trend_up` (428). It removes 130 large signals. Base test 2018-25 +2.67 pp (t 0.53); trend_up test +3.60 pp (t 0.62). Mid/small trend_up test are worse than base test (+0.57 vs +1.73; +0.29 vs +0.71). |
| Regime: `c05` small is thin and fails worst-year/Bonferroni checks | Partly worded | Numbers match (40 signals, 13 years, +17.43 pp, t 2.04, worst -17.90, p_bonf 0.18). Fail reason also includes `beats universe <= 50%` (50.0%). |
| Regime: snapshot mixed/cautious (wide breadth 26.2%, scan breadth 32.3%, regime Risk-off due breadth) | Verified | `snapshot_context.json`; factor context latest 2026-10, wide prices end 2026-12-14. |
| Path: 68 tests (23 all, 22 large, 23 core), 0 strict, 19 exploratory | Verified | `harness_results.csv`: 68 rows, 23 rules, 0 strict, 19 exploratory; rule counts confirm one rule has only 2 checks (`off15_fast_above200`). |
| Path: all 19 exploratory fail beat-universe >50% and Bonferroni; 5 fail worst-year | Verified | Computed from `harness_results.csv`: 19/19 beat <=50%, 19/19 p_bonf >0.05, 5/19 worst <-15 pp. |
| Path: `off15_above200_base` +4.63 pp, t 2.79, halves +4.32/+4.94, worst -6.31, 16 years, 116.3 names/yr | Verified | `candidate_results.csv` and `harness_results.csv`; large +2.77, core +3.17 also verified. |
| Path: relative strength +8.30 pp n=519, 32.4 names/yr, halves +3.28/+13.33, worst -16.10 | Verified | Both candidate and harness rows match; it is exploratory/thin. |
| Path: `rsi14_oversold_above200` 12m +10.64 n=115 worst -75.37; `rsi2` next-month +0.57 t2.01 but 12m -6.85 worst -74.70 | Verified | `candidate_results.csv`; report correctly rejects both as 12m rules. |
| Path: base rates and velocity tables; path panel 267,296 rows / 1,738 tickers / 191 months / 22,558 November rows | Verified | Parquet count and CSV tables match; features use trailing/rolling values only. |
| Ensemble: 126 all rows, 69 main rows, 0 strict; every p_bonferroni = 1.0 | Verified | `results_all.csv` (126), `results_main.csv` (69), `passes_strict` sum 0, `p_bonferroni` min=max=1.0. |
| Ensemble: no new scorecard, voting or role-separated rule passes exploratory | Verified | All 16 exploratory rows in `results_all.csv` are baselines or walk-forward models. |
| Ensemble: 3-of-4 votes fires on 6 large rows, gross 17.14 / net 16.30, t 1.90; 4-of-4 fires 0 large/mid, 1 small -68.52 | Verified | `results_all.csv`; bottom-line 17.1 is gross while the table gives net 16.30. |
| Ensemble: "2 of 4 votes is too loose (large -5.8 pp)" | **Wrong label** | No 2-of-4 candidate exists. The row is `vote_3of4_no_guard` large gross -5.84 / net -6.74. |
| Ensemble: top-decile no-guard score large -2.9 pp | Mislabelled | Gross -2.88, net -3.58; table says net. Say gross or net explicitly. |
| Ensemble: ridge small +23.53 gross / +22.80 net, n=194, 24.25 names/yr, t 1.64, shuffle p 0.005, Bonferroni 1.00, worst -14.83, halves 26.25/20.81, turnover 73.9%, cost 0.74 | Verified | `results_all.csv` row 124; yearly 2020 +103.3 and 2025 +67.7 are arithmetically consistent with halves and mean (remaining six average ~+2.9 pp). |
| Ensemble: walk-forward train/test has no leakage | Verified | `run_ensemble.py` trains only on years < test year, standardises on train only, predicts test year from features; target uses same-year outcomes only for training years whose 12m return is known by the test date. Fundamentals remain non-PIT as disclosed. |
| Risk: baseline large CAGR 16.89%, vol 19.50%, max DD -34.68%, worst -6.23%; R1 15.58%, 16.02%, -34.38%, -4.19%, R/V 0.9728; R2 10.17%, 10.07%, -26.37%; C1 10.30%, 9.27%, -27.57%, R/V 1.1103 | Verified | `portfolio_results.csv` exact values. |
| Risk: "No risk algorithm tested here beats equal-weight baseline return" | **Overstated** | Large caps: none beats baseline CAGR (correct). Mid: R1 13.73 vs 13.70 (+0.03), R3 14.17 vs 13.70 (+0.47), C4 14.21 vs 13.70 (+0.51). Small: R3 18.43 vs 18.32 (+0.11). These are small/noisy, but the sentence is literally false. |
| Risk: "full combos ... 72% or 52% volatility" | **Wrong value** | C2 CAGR 4.48%, vol **7.20%**, max DD -16.21%, 39.96% invested; C3 CAGR 3.93%, vol **5.23%**, max DD -9.21%, 28.17% invested. The 72/52 figures are off by 10x. |
| Risk: staged R4 vs blind control; R6/R7/R9; trim winners; costs 0.5%/side, baseline 16.9% vs 18.1% zero cost | Verified | `portfolio_results.csv` and `sensitivity.csv`; execution is next close for signals after entry. |
| Fix: sp400 988 rows, 21 CIK cells changed (14 active + 7 historical), tickers/dates/non-CIK unchanged; active rows match saved SEC map | Verified | Diff vs HEAD and saved `cache/company_tickers.json`: 399 active sp400 rows, 0 mismatches; all non-CIK columns unchanged. |
| Fix: sp600 603 rows, 1 CIK cell changed (SUPN 1356576 -> 1625297), non-CIK unchanged | Verified | Diff vs HEAD; after restoring audit side effect (section 6), file differs from HEAD by only the SUPN line. |
| Fix: "sp600_membership.csv ... all 603 rows ... match the SEC ticker map"; "0 active SEC mismatches" | **Overstated** | 595 of 603 active rows match saved SEC map. Eight active tickers are absent from the map; see section 3. |
| Fix: biweekly refresh adds sp400, sp600, wide_facts_extra; 21 data steps; `--check` passes | Verified | `biweekly_refresh.py --check` PASS; `--dry-run --phase data` plans 21 data steps including the three new optional steps. `references` exist and CLI args match. |
| Fix: XOM scan row and status.json left unchanged; panel_sp600 left unscheduled | Verified | `data/whole_market_scan.csv.gz` and `status.json` are unchanged by round three; reasons are documented and consistent. |
| Path/risk/ensemble/regime outputs vs frozen rule | Verified untouched | `reports/decisions.md`, `tools/scoring.py`, `tools/formula.py` not in `git status`; no research worker touched production files. |

## 3. Exact corrections needed

### 3.1 `fixes_round3.md` (S&P 600 verification)

- Line claiming "**all 603 rows are current members and match the SEC ticker
  map**" and the "0 active SEC mismatches" claim are not correct as written.
  Against `cache/company_tickers.json`, **595** active sp600 rows match ticker
  and CIK; **8** active tickers have no entry: `ACA, HLX, INDV, ITGR, LXP,
  PCRX, QRVO, RAMP`.
- Verified with SEC submissions:
  - `ACA` 1739445 = Arcosa, Inc.; `ITGR` 1114483 = Integer Holdings Corp;
    `LXP` 910108 = LXP Industrial Trust; `PCRX` 1396814 = Pacira BioSciences;
    `QRVO` 1604778 = Qorvo, Inc.; `RAMP` 733269 = LiveRamp Holdings. These
    six are valid despite being absent from the saved map.
  - `HLX` 866829: SEC shows CIK 866829 is now **HORNBECK OFFSHORE SERVICES,
    INC.**, ticker `HOS`, formerly `HELIX ENERGY SOLUTIONS GROUP INC`
    (formerly ticker `HLX`). The CIK is the same registrant, but ticker/name
    changed in 2026; the membership row should be reviewed/updated.
  - `INDV` 1625297 and `SUPN` 1625297 are **the same CIK**. SEC shows CIK
    1625297 as the Indivior/Supernus merged entity (current saved map maps
    `SUPN` to 1625297; EDGAR name is Supernus, Inc. after the merger). Active
    S&P 600 rows cannot treat `INDV` and `SUPN` as two separate registrants
    with the same CIK without review.
- The other duplicate active CIKs in sp600 are legitimate share classes:
  `CENT/CENTA`, `RUSHA/RUSHB`, `UAA/UA`.
- Recommended wording: "595 of 603 active sp600 rows match the saved SEC
  ticker map. Eight tickers are absent from the map; six were verified by SEC
  submissions. `HLX` and `INDV` need current-membership review after 2026
  corporate actions; `INDV` and `SUPN` share CIK 1625297."

### 3.2 `worker_round3_regime.md` (regime wording)

- Section 1 says the `not_risk_off` overlay is "almost identical to the base
  on the July annual rows"; section 3.2 says it "selected the same rows as the
  base for large (428 signals)". Change to: "In this sample the
  `not_risk_off` overlay selected the same rows as `trend_up` (428 large
  signals vs 558 for the base), removing 130 signals; it is not identical to
  the base."
- Add the base test values for comparison: large base test +2.67 pp (t 0.53)
  vs trend_up +3.60 pp (t 0.62); mid base +1.73 vs trend_up +0.57; small base
  +0.71 vs trend_up +0.29.
- In the `c05` small note, add `beats universe <= 50%` (it is exactly 50.0%)
  and `p_bonferroni = 0.18` to the listed failure reasons.

### 3.3 `worker_round3_risk.md` (two overstatements)

- Section 1 item 1: replace "No risk algorithm tested here beats the
  equal-weight baseline return" with "No risk algorithm beats the equal-weight
  baseline return in large caps; mid and small caps differ by at most about
  0.5 pp (`R3` mid 14.17 vs 13.70, `C4` mid 14.21 vs 13.70, `R3` small 18.43
  vs 18.32), which is noise, not a reliable return gain."
- Section 1 item 6: replace "with 72% or 52% volatility" with "with **7.2% or
  5.2% annual volatility**" (C2 vol 0.0720, C3 vol 0.0523; CAGR 4.48% / 3.93%).
- The rest of the risk table (costs, staged entry, exits, sensitivity) matches
  the CSVs. Note that `avg_turnover` in the table is gross buy+sell notional
  divided by starting equity, so a 12-month buy-and-hold shows ~2.19, and
  `avg_cost_pct` uses 0.5% per side on both legs. That definition is stated in
  the report; keep the wording.

### 3.4 `worker_round3_ensemble.md` (vote label and gross/net labels)

- Replace "2 of 4 votes is too loose (large -5.8 pp)" with "3 of 4 votes
  without the guard is too loose (`vote_3of4_no_guard`, large gross -5.84 pp
  / net -6.74 pp)". There is no 2-of-4 candidate in `results_all.csv`.
- In the bottom line, label the two mixed figures: `vote_3of4_guard` is
  **gross** +17.14 pp (net +16.30 pp); `score_eq_top10_no_guard` large is
  **gross** -2.88 pp (net -3.58 pp). The table already gives net.

### 3.5 `worker_round3_path.md` (no correction required)

All main claims match. Keep the caveat visible that `off15_above200_base`
beats the universe on only 46.5% of selected rows and has Bonferroni p 0.06;
the +4.63 pp mean is winsorised and exploratory.

## 4. Fix worker and tool robustness

- `tools/fetch_sp600.py` has no argument guard. Running
  `python tools/fetch_sp600.py --help` does **not** print help; it runs the
  live Wikipedia/SEC rebuild and writes `data/sp600_membership.csv`. The
  scheduled step (`tools/fetch_sp600.py`, no args) works, but a user or test
  passing `--help` will overwrite the file. Add an `--help`/unknown-arg guard
  before the live fetch.
- `tools/fetch_midcap.py` has a real usage/argparse-like interface and
  `membership` mode. `tools/facts_fallback.py --limit 200` exists and matches
  the new step.
- `data/biweekly_refresh_steps.json` contains only the three extra optional
  source-expansion steps (Wisesheets, 13F history, news archive); the 21-step
  data plan comes from `DATA_STEPS` in `tools/biweekly_refresh.py`. That is
  consistent with the dry-run; no JSON update is required.

## 5. Ownership, frozen rule, and unexpected changes

- Round-three research workers (`path`, `ensemble`, `risk`, `regime`) wrote
  only under `scratch/worker_round3_*` and their reports. No production file
  was edited by them.
- The `fix` worker edited only the expected files:
  `data/sp400_membership.csv`, `data/sp600_membership.csv`,
  `tools/fetch_midcap.py`, `tools/fetch_sp600.py`, `tools/biweekly_refresh.py`.
  It did not edit the app, frozen rule, score, ranks, alerts,
  `reports/decisions.md`, or the saved whole-market scan/status.
- Other modified tracked files in `git status` (`android_scanner_app.py`,
  `data/whole_market_scan.csv.gz`, `data/wide_screen.csv`,
  `reports/data_check.md`, `reports/sources.md`, `tools/whole_market.py`,
  `tools/wide_screen.py`, etc.) are **pre-existing uncommitted changes from
  the earlier usability round**, not round-three worker edits. No new file
  change from round three was found outside the expected set and the
  lead-written `gemini_research.py` / `WHAT_WE_TRIED.md` / `ROUND3_BRIEF.md` /
  `gemini_round3_ideas.md`.
- `reports/decisions.md`, `tools/scoring.py`, and `tools/formula.py` are
  unchanged. No rank or status change was introduced by round three.

## 6. Audit process note (restored)

While checking CLI behavior, this auditor ran
`/tmp/venv/bin/python tools/fetch_sp600.py --help`. Because that script has
no argument guard, it performed a live rebuild and rewrote
`data/sp600_membership.csv` with LF line endings and a changed SUPN display
name (`Supernus, Inc.` without the period). I restored the file byte-for-byte
to its pre-audit state: HEAD content with only the intended SUPN CIK change
`1356576 -> 1625297`, preserving CRLF line endings. Verified with
`git diff --stat`: 1 line changed, matching the state before the audit. No
other production file was touched by this audit.

## 7. Checks I ran

- `tools/safe_buy_eval.py --check` — PASS.
- `tools/biweekly_refresh.py --check` — PASS; `--dry-run --phase data` —
  PASS, 21 data steps (0 research).
- `tools/wide_screen.py --check` — PASS (6,629 rows, 6,629 tickers).
- `tools/source_coverage.py --check` — PASS.
- `scratch/worker_round3_risk/run_risk.py --check` — PASS.
- `tools/gemini_research.py --check` — PASS.
- `py_compile` for `fetch_midcap.py`, `fetch_sp600.py`,
  `biweekly_refresh.py`, `gemini_research.py` — PASS.
- Read-only membership verification against `cache/company_tickers.json`,
  HEAD diffs and selected SEC submissions — see section 3.
- Did not rerun `tools/data_check.py` (heavy; fix worker reported 0 fail,
  2 known warnings, 93 passes) and did not rerun the full research scripts
  (read their saved outputs and audited their code paths instead).

## 8. Minimum evidence bar still unmet

- No round-three candidate passes the strict evidence bar in more than one
  universe. Path has 0 strict; ensemble 0 strict; regime 0 strict; risk has
  no reliable return gain. All positive results are exploratory and
  in-sample (annual July panels, not point-in-time fundamentals).
- The saved data still lacks point-in-time fundamentals, historical fair
  value / safe-buy / analyst targets, full delisted coverage, costs/taxes for
  every rule, and a pre-registered forward record. The safe-buy dollar limit
  remains unproven. Keep `NO SAFE BUY` / `WAIT` as normal outcomes and do not
  change the frozen rule from this round.
