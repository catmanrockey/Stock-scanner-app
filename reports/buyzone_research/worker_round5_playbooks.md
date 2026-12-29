# Round-five, cycle-2 worker: famous-investor playbooks as buy-zone rules

Date: 2026-12-29. Research only. No production code, app file, frozen score,
weights, ranks, buy-zone rule, alert, `reports/decisions.md` or production data
was changed. All outputs are under `scratch/worker_round5_playbooks/`.

## 1. Bottom line

- I pre-registered and tested **10 new buy-zone rules, one for each famous
  investor playbook**: Buffett, Munger, Lynch, Greenblatt, Schloss, Neff,
  Minervini, O'Neil, Klarman and Marks. Each was tested on the saved large,
  mid and small annual panels: **30 rule tests plus 6 reference-baseline tests
  = 36 comparisons**, with Bonferroni `n_tested = 36`.
- **0 of the 10 rules is good.** **0 strict passes, 0 promising rules. One
  exploratory pass: P10 (Marks, high shareholder yield + cash + safety +
  trend) in small caps only** (+9.04 pp mean yearly excess, t 1.72, worst year
  -9.40 pp, beat-universe 54.6%). It is **negative in large caps (-1.30 pp)**
  and only +2.68 pp in mid caps (beat-universe 48.7%), and its small-cap
  result leans on 2020 (2 names, +70.1 pp). It is not usable.
- **Schloss (P05) is a small-sample illusion.** It shows +32.3 pp large and
  +31.9 pp mid, but it picks only **1-1.7 names per active year** (5 rows in
  the whole large panel, 5 in mid, active in 3/16 and 5/14 years). It fails
  the thin-sample gate and is not evidence of an edge.
- The **reference baseline** `off-high >=15% + above 200-DMA` (B1) again
  looks best: large +0.04 pp (t 0.01), mid **+4.63 pp** (t 0.93, exploratory),
  small **+6.66 pp** (t 2.39, exploratory, Bonferroni p 0.31). It still fails
  the strict bar, fails beat-universe >50% in all three panels, and has a
  -25.9 pp worst year in mid caps. The 10-25% off-high band alone (B2) is
  weak: large -1.42, mid +0.68, small +0.69 pp.
- So none of these playbooks gives a working buy zone on this data. Do not
  promote any of them. The only repeatable positive direction remains the
  exploratory `off-high >=15% + above 200-DMA` guard from round three.

## 2. What was tested and how

- **Data:** `data/panel.csv` (large, 2010-2025, 6,824 rows, 664 tickers),
  `data/panel_mid.csv` (mid, 2012-2025, 2,700 rows, 472 tickers),
  `data/panel_sp600.csv` (small, 2011-2025, 3,265 rows, 414 tickers), merged
  to saved price features at the annual July date from
  `scratch/worker_validation/panel_price_features.csv.gz`. Price coverage is
  98.5% large, 94.8% mid, 97.7% small; a missing input fails closed.
- **Limits:** the panels are **not strict point-in-time**; restatements can
  leak. The small/mid panels are shorter (mid starts 2012, small 2011). The
  panels do not hold quarterly EPS growth/acceleration, dividend history,
  industry medians, 50/150-day averages, 200-DMA slope, 52-week low, or a
  true EBIT/EV. Where a playbook needs one of those, the rule uses the stated
  saved stand-in or omits that part; this is listed below. The scan's
  `FCF/EV %`, `ROE %` and `ROIC Spread %` are not the same as the panel's
  `fcf_a`, `roa` and `roic`.
- **Harness:** `tools/safe_buy_eval.py:evaluate_mask` (`--check` passed).
  Same-year winsorised (1%/99%) mean excess vs the equal-weight universe,
  300 shuffles, 300 bootstraps, seed 20261229, `n_tested = 36`. Halves use
  the panel midpoint (train 2010-2017 vs test 2018-2025 for large; shorter
  panels split at their own midpoint). **Strict** = harness `passes_strict`
  (>=5 names per active year on average, active in >=60% of years, positive
  mean and event excess, both halves positive, shuffle p <=0.10, Bonferroni
  p <=0.05, beat-universe >50%, worst year >= -15 pp). **Exploratory** =
  harness `passes_exploratory`. **Promising** (pre-registered) = mean >0, both
  halves >0, >=5 names/active year, active >=60% of years, worst year
  >= -15 pp and beat-universe >50% in **both** large and mid panels.
- Pre-registration: `scratch/worker_round5_playbooks/PREREGISTRATION.md`
  (written before results). Every comparison is in `results_all.csv`; no
  threshold was tuned after results.

## 3. The 10 pre-registered playbook rules

`off = off_high_52` (decimal); `above200 = px_vs_200 > 0`; `ey` is in percent;
`roic`, `roa`, `bm`, `fcf_a`, `accruals`, `gpa` are decimals; `sy` is percent.

| ID | Playbook | Exact rule | What is new vs prior work / stand-in |
|---|---|---|---|
| P01 | Buffett | `roic >= 0.12` & `roa > 0` & `fcf_a > 0.02` & `altman >= 1.8` & `0.10 <= off <= 0.25` & `above200` | Adds owner cash, Altman safety and the pullback band; no F-Score/EY floor. Differs from `quality_trend_off20` and `ey8_off15_trend200`. |
| P02 | Munger | `roic >= 0.15` & `roa > 0` & `ey > 0` & `accruals <= 0.03` & `altman >= 2.5` & `off <= 0.25` & `above200` | High-return, clean-accrual, low-distress business near its high and in an uptrend. |
| P03 | Lynch (GARP) | `peg > 0` & `peg <= 1.0` & `roa > 0` & `ey > 0` & `off <= 0.20` & `above200` | PEG + profitability + trend + 0-20% pullback band (PEG was previously used only as a stand-alone floor). |
| P04 | Greenblatt (Magic Formula) | `ey > 0` & `roic > 0` & average of same-year positive percentile ranks of `ey` and `roic` `>= 0.80` & `off <= 0.30` & `above200` | Rank-based combined score + trend + dip guard; no fixed EY/ROIC cut. |
| P05 | Schloss (deep value) | `bm >= 1.0` (P/B <= 1) & `roa > 0` & `altman >= 1.8` & `0.15 <= off <= 0.35` & `above200` | P/B<1 + positive earnings + safety + dip + trend; differs from `book_quality_off15_trend`. |
| P06 | Neff | `ey > 0` & same-year EY percentile (positive EY only) `>= 0.60` & `sy >= 2.0` & `roa > 0` & `off <= 0.20` & `above200` | Cheap vs same-year market (EY percentile) + shareholder yield + trend + dip band. |
| P07 | Minervini (trend template) | `above200` & `px_mom12_1 > 0` & same-year momentum rank `>= 0.70` & `0.04 <= off <= 0.25` | Saved parts of the template only; 50/150-DMA, 200-DMA slope and 52-week low are not in the merged features (omitted). |
| P08 | O'Neil (CAN SLIM-like) | same-year momentum rank `>= 0.80` & `roa > 0.05` & `0 <= off <= 0.15` & `above200` & `ey > 0` | Relative strength top 20% + profitability + 0-15% off-high + trend; ROA is the profitability stand-in (no quarterly EPS growth in panels). |
| P09 | Klarman (margin of safety) | `fcf_a >= 0.06` & `ey >= 8.0` & `roa > 0` & `0.10 <= off <= 0.30` & `above200` | Adds FCF/assets floor and 10-30% band to value+trend; differs from `ey8_off15_trend200`. |
| P10 | Marks (credit / distress) | `sy >= 4.0` & `fcf_a > 0` & `altman >= 1.8` & `ey > 0` & `off <= 0.25` & `above200` | High shareholder yield + cash + safety + trend + dip band (shareholder yield was previously tested alone). |

Reference baselines (not one of the 10 ideas, counted in `n_tested = 36`):
**B1** `off >= 0.15` & `above200`; **B2** `0.10 <= off <= 0.25` & `above200`.

## 4. Results — all 36 comparisons

`mean exc` = average yearly winsorised excess vs same-year universe (pp);
`h1/h2` = first/second half mean excess (pp); `beat` = share of selected rows
beating the raw same-year universe mean; `Bonf p` uses `n_tested = 36`.

### Large caps (2010-2025, 16 years)

| Rule | n | names/yr | active yrs | mean exc pp | t | half1 | half2 | worst yr | beat % | shuffle p | Bonf p | verdict |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| P01_buffett_quality_dip | 243 | 15.2 | 16/16 | -0.89 | -0.37 | -0.91 | -0.87 | -12.05 | 44.4 | 0.654 | 1.00 | fail |
| P02_munger_quality | 1494 | 93.4 | 16/16 | -0.60 | -0.47 | +0.20 | -1.40 | -11.27 | 45.6 | 0.811 | 1.00 | fail |
| P03_lynch_garp_trend | 1083 | 67.7 | 16/16 | -2.88 | -1.86 | -2.81 | -2.95 | -16.07 | 44.9 | 1.000 | 1.00 | fail |
| P04_greenblatt_rank | 321 | 20.1 | 16/16 | -0.13 | -0.07 | -0.43 | +0.18 | -15.64 | 49.2 | 0.439 | 1.00 | fail |
| P05_schloss_deep_value | 5 | 1.7 | 3/16 | +32.32 | +1.89 | +38.99 | +18.96 | +11.77 | 60.0 | 0.023 | 1.00 | fail (thin) |
| P06_neff_low_pe | 1046 | 65.4 | 16/16 | -1.37 | -0.98 | -1.31 | -1.43 | -12.43 | 46.0 | 0.894 | 1.00 | fail |
| P07_minervini_trend | 817 | 51.1 | 16/16 | -2.36 | -1.27 | -1.24 | -3.49 | -14.66 | 42.0 | 0.990 | 1.00 | fail |
| P08_oneil_canslim | 562 | 35.1 | 16/16 | -0.61 | -0.25 | +1.34 | -2.56 | -14.32 | 46.1 | 0.628 | 1.00 | fail |
| P09_klarman_mos | 103 | 6.4 | 16/16 | +4.09 | +0.71 | -0.12 | +8.30 | -20.79 | 44.7 | 0.100 | 1.00 | fail |
| P10_marks_credit | 1025 | 64.1 | 16/16 | -1.30 | -0.85 | -0.64 | -1.96 | -14.26 | 44.3 | 0.880 | 1.00 | fail |
| B1_off15_above200 (ref) | 263 | 16.4 | 16/16 | +0.04 | +0.01 | -2.84 | +2.93 | -17.66 | 42.6 | 0.482 | 1.00 | fail |
| B2_band10_25_above200 (ref) | 704 | 44.0 | 16/16 | -1.42 | -0.71 | -1.86 | -0.97 | -13.01 | 42.8 | 0.924 | 1.00 | fail |

### Mid caps (2012-2025, 14 years)

| Rule | n | names/yr | active yrs | mean exc pp | t | half1 | half2 | worst yr | beat % | shuffle p | Bonf p | verdict |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| P01_buffett_quality_dip | 105 | 7.5 | 14/14 | -1.11 | -0.24 | +2.37 | -4.59 | -27.66 | 44.8 | 0.561 | 1.00 | fail |
| P02_munger_quality | 473 | 33.8 | 14/14 | -1.29 | -0.42 | +3.56 | -6.13 | -32.11 | 44.2 | 0.774 | 1.00 | fail |
| P03_lynch_garp_trend | 454 | 32.4 | 14/14 | -3.00 | -2.01 | -3.26 | -2.75 | -18.02 | 38.3 | 0.963 | 1.00 | fail |
| P04_greenblatt_rank | 150 | 10.7 | 14/14 | +1.20 | +0.37 | -0.22 | +2.62 | -20.96 | 55.3 | 0.312 | 1.00 | fail |
| P05_schloss_deep_value | 5 | 1.0 | 5/14 | +31.92 | +2.83 | +20.13 | +49.59 | -3.11 | 80.0 | 0.070 | 0.08 | fail (thin) |
| P06_neff_low_pe | 383 | 27.4 | 14/14 | -1.41 | -0.82 | -2.33 | -0.50 | -19.15 | 46.7 | 0.744 | 1.00 | fail |
| P07_minervini_trend | 354 | 25.3 | 14/14 | -0.81 | -0.31 | +3.64 | -5.26 | -26.57 | 43.5 | 0.631 | 1.00 | fail |
| P08_oneil_canslim | 215 | 15.4 | 14/14 | +0.12 | +0.04 | +0.64 | -0.41 | -23.63 | 47.9 | 0.462 | 1.00 | fail |
| P09_klarman_mos | 48 | 4.4 | 11/14 | +0.34 | +0.04 | -0.46 | +1.00 | -40.99 | 47.9 | 0.382 | 1.00 | fail |
| P10_marks_credit | 308 | 22.0 | 14/14 | +2.68 | +1.71 | +0.66 | +4.70 | -5.82 | 48.7 | 0.116 | 1.00 | fail |
| B1_off15_above200 (ref) | 162 | 11.6 | 14/14 | +4.63 | +0.93 | +6.10 | +3.15 | -25.89 | 48.1 | 0.066 | 1.00 | exploratory |
| B2_band10_25_above200 (ref) | 324 | 23.1 | 14/14 | +0.68 | +0.24 | +5.12 | -3.76 | -27.08 | 46.0 | 0.336 | 1.00 | fail |

### Small caps (2011-2025, 15 years)

| Rule | n | names/yr | active yrs | mean exc pp | t | half1 | half2 | worst yr | beat % | shuffle p | Bonf p | verdict |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| P01_buffett_quality_dip | 143 | 10.2 | 14/15 | +0.37 | +0.11 | +1.48 | -0.74 | -24.86 | 41.3 | 0.475 | 1.00 | fail |
| P02_munger_quality | 434 | 28.9 | 15/15 | -2.11 | -0.63 | +1.69 | -6.44 | -37.40 | 43.3 | 0.841 | 1.00 | fail |
| P03_lynch_garp_trend | 539 | 35.9 | 15/15 | +0.64 | +0.24 | +2.61 | -1.61 | -15.75 | 41.9 | 0.379 | 1.00 | fail |
| P04_greenblatt_rank | 171 | 12.2 | 14/15 | -3.02 | -0.74 | +0.89 | -6.94 | -40.85 | 48.5 | 0.741 | 1.00 | fail |
| P05_schloss_deep_value | 8 | 1.3 | 6/15 | +14.52 | +0.69 | -11.33 | +27.44 | -19.37 | 50.0 | 0.166 | 1.00 | fail (thin) |
| P06_neff_low_pe | 364 | 26.0 | 14/15 | +0.81 | +0.25 | -1.43 | +3.06 | -15.51 | 43.7 | 0.412 | 1.00 | fail |
| P07_minervini_trend | 464 | 30.9 | 15/15 | +1.14 | +0.43 | +5.21 | -3.51 | -21.11 | 41.4 | 0.259 | 1.00 | fail |
| P08_oneil_canslim | 202 | 13.5 | 15/15 | -2.96 | -0.63 | +4.14 | -11.07 | -40.86 | 38.6 | 0.804 | 1.00 | fail |
| P09_klarman_mos | 60 | 4.3 | 14/15 | +8.92 | +1.34 | +10.73 | +7.11 | -36.26 | 45.0 | 0.113 | 1.00 | fail |
| P10_marks_credit | 152 | 10.9 | 14/15 | +9.04 | +1.72 | +4.12 | +13.95 | -9.40 | 54.6 | 0.027 | 1.00 | exploratory |
| B1_off15_above200 (ref) | 301 | 20.1 | 15/15 | +6.66 | +2.39 | +9.10 | +3.88 | -5.99 | 47.2 | 0.007 | 0.31 | exploratory |
| B2_band10_25_above200 (ref) | 526 | 35.1 | 15/15 | +0.69 | +0.55 | +1.88 | -0.67 | -6.83 | 42.4 | 0.362 | 1.00 | fail |

## 5. Rule notes and failure reasons

- **P01 Buffett:** negative in large (-0.89 pp) and mid (-1.11 pp); its
  quality + cash + safety filters did not help the pullback band. Fails both
  halves in large and mid.
- **P02 Munger:** large sample (93 names/yr) but flat to negative in all
  three panels (-0.60 / -1.29 / -2.11 pp); second half is negative everywhere
  and mid/small worst years are worse than -30 pp. Fails.
- **P03 Lynch:** the worst of the broad rules (-2.88 / -3.00 / +0.64 pp);
  mid t -2.01, large worst -16.07 pp, mid worst -18.02 pp. PEG <=1 with a
  0-20% pullback band did not work. Fails all gates.
- **P04 Greenblatt:** large is flat (-0.13 pp, beat 49.2%), mid is slightly
  positive (+1.20 pp, beat 55.3%) but first half is negative and worst year
  -20.96 pp; small is negative (-3.02 pp). Fails.
- **P05 Schloss:** huge means (+32.3 large, +31.9 mid) on **5 selected rows
  in each panel**, 1-1.7 names per active year and only 3/16 (large) or 5/14
  (mid) active years. Mid Bonferroni p is 0.08, but thin sample and missing
  years fail the gate. Not usable; one or two lucky names drive it.
- **P06 Neff:** negative in large and mid (-1.37 / -1.41 pp); mid worst
  -19.15 pp. Fails.
- **P07 Minervini:** negative in large and mid (-2.36 / -0.81 pp), small
  slightly positive (+1.14 pp, t 0.43) with a -21.11 pp worst year and only
  41.4% beat universe. The missing 50/150-DMA and 52W-low parts are a limit,
  but on the saved parts the trend template does not work.
- **P08 O'Neil:** flat in large (-0.61 pp) and mid (+0.12 pp), negative in
  small (-2.96 pp); second half is negative in all three panels and worst
  years are -14.3 / -23.6 / -40.9 pp. Fails.
- **P09 Klarman:** large +4.09 pp (t 0.71) but first half is -0.12 pp and
  worst year -20.79 pp; mid +0.34 pp, 4.4 names/yr, worst -40.99 pp; small
  +8.92 pp (t 1.34) but only 4.3 names/yr, halves +10.73/+7.11 pp, worst
  -36.26 pp. Fails half/worst/thin/beat gates.
- **P10 Marks:** large -1.30 pp, mid +2.68 pp (t 1.71, beat 48.7%), small
  +9.04 pp (t 1.72, beat 54.6%, shuffle p 0.027, exploratory). Small halves
  +4.12/+13.95 pp, worst -9.40 pp; 2020 contributes +70.1 pp from 2 names,
  2014 +17.8 pp (8 names), 2019 +16.5 pp (16 names). It is not positive in
  large caps and not promising. Do not promote it.
- **Reference baselines:** B1 `off15 + above200` remains the best-looking row
  (mid +4.63 pp, small +6.66 pp, both exploratory; large flat), but it fails
  beat-universe >50% in all panels, has a -25.9 pp mid worst year, and
  Bonferroni p is 0.31 at best. B2 (10-25% band only) is weak everywhere.

## 6. Current snapshot check — 9 names (descriptive only, not a buy signal)

`scratch/worker_round5_playbooks/snapshot_9_names.csv` has the raw scan fields;
`snapshot_rule_reads.csv` has the rule reads. **The scan does not hold panel
ROIC level, ROA level or PEG**, so rules that need them are "not checked"
(fail closed). Snapshot `FCF/EV %` is used as a stand-in for `fcf_a` and
`ROE %` as a stand-in for `roa` where noted; these are proxies, not the same
measures.

| Ticker | Status | Off high % | Above 200DMA | EY % (proxy) | EY rank | P/B | FCF/EV % | ROE % | Accruals % | Altman Z | Sh. yield % | Mom 12-1 % | Mom rank |
|---|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| SWK | Tactical (no buy zone) | 16.72 | yes | 5.46 | 0.48 | 1.72 | 9.90 | 9.4 | -2.7 | 2.19 | 4.29 | 50.4 | 0.91 |
| SPOK | Cheap, but not Core Quality | 21.98 | yes | 8.06 | 0.64 | 1.58 | 16.35 | 12.8 | -6.3 | 3.61 | 11.47 | -9.0 | 0.49 |
| ECPG | Cheap, but not Core Quality | 22.82 | yes | 16.13 | 0.88 | 1.90 | 16.05 | 34.5 | 1.9 | missing | 3.38 | 84.6 | 0.96 |
| BBY | IN BUY ZONE | 13.85 | yes | 7.58 | 0.62 | 5.99 | 9.63 | 50.5 | -6.1 | 4.46 | 6.18 | 52.9 | 0.91 |
| HRB | IN BUY ZONE | 17.83 | yes | 11.36 | 0.80 | missing | 9.74 | 687.9 | -3.2 | 3.34 | 10.24 | 12.5 | 0.71 |
| MCY | IN BUY ZONE | 35.22 | no | 15.87 | 0.88 | 1.45 | 15.85 | 25.5 | -5.7 | missing | 1.73 | -12.0 | 0.47 |
| SAIC | IN BUY ZONE | 16.26 | yes | 6.17 | 0.54 | 4.06 | 6.63 | 26.2 | -4.7 | 3.08 | 6.92 | 46.3 | 0.89 |
| PRDO | IN BUY ZONE | 27.87 | no | 10.42 | 0.76 | 1.64 | 20.99 | 17.8 | -5.2 | 6.29 | 3.86 | -4.0 | 0.53 |
| EZPW | IN BUY ZONE | 38.81 | no | 9.09 | 0.70 | 1.17 | 9.11 | 15.0 | -0.9 | 2.89 | 0.00 | 20.3 | 0.77 |

What this means for the three names the user asked about (SWK, SPOK, ECPG):

- All three are above their 200-DMA and 16.7-22.8% below their 52W high.
  None has a frozen safe buy; their statuses are Tactical / Cheap, but not
  Core Quality. They are **not** near their 52W highs in the strict sense.
- **P05 Schloss** fails on P/B for all three (P/B 1.58-1.90, not below 1).
- **P06 Neff** fails all three on proxies: SWK EY rank 0.48 (<0.60); SPOK
  and ECPG are 22%+ off high (limit is 20%).
- **P07 Minervini** reads PASS (proxy) for SWK and ECPG (above 200DMA,
  positive and strong 12-1 momentum, 16.7/22.8% off high within 25%); SPOK
  fails because its 12-1 momentum is -9.0%.
- **P09 Klarman** reads PASS (proxy) for SPOK and ECPG (FCF/EV >=6%, EY >=8%,
  ROE>0, 10-30% off high, above 200DMA); SWK fails on EY 5.46% (<8%).
- **P10 Marks** reads PASS (proxy) for SWK and SPOK (shareholder yield >=4%,
  cash, Altman >=1.8, EY>0, <=25% off high, above 200DMA); ECPG is "not
  checked" because Altman Z is missing and its shareholder yield 3.38% is
  below 4% anyway.
- **P01 Buffett, P02 Munger, P03 Lynch and P04 Greenblatt cannot be checked**
  on the snapshot because ROIC level, ROA level and/or PEG are missing from
  the scan.
- None of these reads is evidence that a rule works. They only show whether
  the current scan fields meet the rule conditions.

## 7. Bottom line and what cycle 3 should try

**No, none of the 10 playbook rules is a good buy-zone rule.** They all fail
the strict bar; the only exploratory pass (P10 small caps) is not positive in
large caps and rests partly on 2020. The thin Schloss result (1 name per year)
is not usable.

Based on this cycle: do not spend cycle 3 on more fixed fundamental thresholds
or single-quality combos on the same annual panels — they are not producing a
positive, broad, both-halves edge. The only robust-looking lead remains the
simple `off-high >=15% + above 200-DMA` guard (exploratory). A better cycle 3
would use a genuinely new sample or structure: the new long 13F cost-basis
data (entry_zone worker), a portfolio-level test of the existing guard with
realistic entry prices and exits, or market/timing conditions that could turn
the best exploratory guard into something that clears the beat-universe and
worst-year gates. If no new sample appears, the honest answer stays: the data
does not prove a better buy zone than the frozen rule, and "NO SAFE BUY / WAIT"
remains a normal result.

## 8. Files and reproduce

All under `scratch/worker_round5_playbooks/` unless noted:

- `PREREGISTRATION.md` — the 10 rules and baselines, fixed before results.
- `run_playbooks.py` — loads panels, merges saved price features, evaluates
  all 36 comparisons with `safe_buy_eval.evaluate_mask` (300 shuffles, 300
  bootstraps, seed 20261229, `n_tested=36`), writes outputs and snapshot.
- `snapshot_reads.py` — builds the proxy rule reads for the 9 current names.
- `run.log` — full run output.
- `results_all.csv` — all 36 comparisons with every harness field.
- `results_summary.csv` — compact metrics used in the tables above.
- `rule_verdicts.csv` — per-rule verdict across large/mid/small.
- `results_by_year.csv` — selected vs universe by year for each rule/universe.
- `snapshot_9_names.csv`, `snapshot_rule_reads.csv` — current scan inputs and
  proxy rule reads for the 9 names.
- Report: `reports/buyzone_research/worker_round5_playbooks.md` (this file).

Checks: `tools/safe_buy_eval.py --check` passed; `run_playbooks.py` exited 0
with 36 comparison rows; `snapshot_reads.py` exited 0. No production or frozen
file was changed. Nothing was committed.
