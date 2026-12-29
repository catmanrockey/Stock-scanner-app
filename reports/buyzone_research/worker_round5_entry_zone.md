# Round-five cycle 2 — investor cost-basis / entry-price buy-zone rules

Date: 2026-12-29. Research only. No production code, app file, frozen score,
weights, ranks, bucket, buy-zone rule, alert, `reports/decisions.md`,
production data, `data/investor_*`, or another worker's files were changed.
The only new file outside my scratch folder is this report.

## 1. Bottom line

- I pre-registered and tested **10 new investor cost-basis / entry-price
  buy-zone ideas** (E01–E10) on **3 universes × 2 decision schedules = 60
  idea tests**. **0 strict passes, 0 promising rules, 5 exploratory rows**
  (E01 annual large; E05 annual all and large, quarterly all and large).
- **No rule is a working buy zone.** The closest, E05, still fails on mid caps
  (negative, only 2–3 names/yr), worst year, and beat-universe.
- **E05 `active_holder_below_cost`** (at least 3 of the 22 tracked active funds
  hold; price at least 5% below their share-weighted estimated cost; above
  200DMA):
  - annual all: **+6.73 pp** (t 1.27, halves +5.22 / +8.55, worst year
    **-15.12 pp**, beat-universe 44.7%, 15.5 names/yr);
  - annual large: **+8.58 pp** (t 1.73, worst -14.12 pp, beat-universe 50.0%);
  - annual mid: **-20.01 pp** (only 2 names in 1 year);
  - quarterly all: **+8.85 pp** (t 3.28, Bonferroni p 0.032) but worst year
    **-16.49 pp**, beat-universe 47.1%, mid -13.30 pp (n=3), halves
    +0.35 / +17.76, and almost all of the gain is in 2023–2024.
  It fails the fixed "promising" bar (mid caps negative, worst year below
  -15 pp, beat-universe <50%).
- **E01 `value_holder_below_cost`** (at least 2 Value funds hold; price at
  least 5% below their aggregate estimated cost; above 200DMA):
  - annual all: **+3.34 pp** (t 1.18, halves **-0.87 / +8.39**, worst -6.16 pp,
    beat-universe 45.6%); annual large +4.93 pp (t 1.86, beat 50.3%);
    annual mid -10.72 pp (n=7); quarterly all +1.15 pp; Bonferroni 1.00.
  It fails the half test, beat-universe and Bonferroni.
- **E06 Berkshire cost zone** (price at or below 5% above Berkshire's estimated
  cost for a stock he still holds) is **negative** (-5.54 pp annual all;
  -35.38 pp worst year). Following Buffett relative to his estimated cost did
  not work in this sample.
- **Snapshot 2026-12-28:** none of SWK, SPOK, ECPG, BBY, HRB, MCY, SAIC, PRDO
  or EZPW fires any of E01–E10. None has a tracked holder among the 22 funds
  in the long history at 2026-09-30 (only index/multi-strategy funds hold them
  in the 30-manager saved data). None of the 18 `IN BUY ZONE` names fires any
  rule either. This is **not a buy signal**; it is a normal empty result.
- **13F limit:** a 13F has no cost basis, trade date or trade price. The cost
  basis here is an **estimate** from the reported quarter-end prices of buys
  since 2013. It is not what the investor paid.

## 2. Data, method and limits

- **Investor data:** read-only
  `scratch/worker_round5_investors/holdings_long.csv.gz` from cycle 1:
  **22 funds, 56,800 holding rows, 2,168 tickers, quarter-ends 2013-06-30 to
  2026-09-30**, filed dates 2013-11-07 to 2026-11-16. Value funds = Berkshire,
  Daily Journal, Baupost, Akre, Fundsmith, Himalaya, Dalal, Harris, Fairfax,
  Dodge, Pershing (11). Active = all 22 funds (11 Value, 7 hedge fund,
  4 growth).
- **Estimated cost basis** (a proxy): for each fund and ticker, walk its
  filings in period order.
  - First filing that shows the ticker: cost = reported value (shares ×
    reported price/share), action `INIT` (not a buy signal).
  - `NEW`: cost = reported value. `ADD` (> +0.5% shares): add
    (new shares − old shares) × new reported price. `TRIM` (< -0.5%): keep
    cost/share and reduce cost total to cost/share × new shares. `HOLD`:
    unchanged. `SELL`: drop.
  - Estimated cost/share = cost total / shares while shares > 0. This is a
    share-weighted average of the reported quarter-end prices of buys since
    2013; it is **not** the true price paid.
- **No lookahead:** at decision date D, each fund uses only its filing with
  the greatest period among filings with **`filed` <= D** (filed date, not
  quarter end). This is implemented in `build_signals.py` (lines 204–209) and
  scored on the month-end date of the decision cohort.
- **Price data:** `scratch/worker_round3_path/path_panel.parquet` (month-end
  2010-01 to 2025-11, 1,738 tickers; close, 252-day high, 200-DMA, 12-month
  forward return `fwd_12m`). Static universe labels `all`, `large`, `mid`.
- **Schedules:**
  - primary **annual July** month-end, 2014–2024 (11 cohorts; Q1 13F is
    public by end-July, Q2 is not);
  - secondary **quarterly filing-deadline months** Feb, May, Aug, Nov,
    2014–2024 (44 cohorts; the previous quarter's 13F deadline has passed).
- **Harness:** `tools/safe_buy_eval.py:evaluate_mask`, same-cohort winsorised
  1%/99% excess vs the equal-weight cohort universe, 300 shuffles, 300
  bootstraps, seed 20261229, **Bonferroni n_tested = 60**. Missing inputs fail
  closed; a rule may select zero names. Every idea was written in
  `PRE_REGISTRATION.md` before results; no threshold was changed.
- **Limits:**
  - 13F has no cost basis, trade date, reason, or shorts; the cost estimate is
    a proxy, and filer quirks/splits add noise.
  - Stale/missing data: Scion has no 2026-09-30 filing in the long history (21
    of 22 funds have one). Old holdings are less well mapped (cycle 1: 17.5%
    of reported value unmapped on average; early years worse).
  - Static universe labels, not point-in-time index membership. Only large,
    mid and all are tested; small caps are not tested here.
  - Annual July has 11 cohorts (2014–2024); the quarterly schedule has 44
    overlapping 12-month forward windows, so its t-stat is not independent
    across dates.
  - Results are in-sample on 2013–2024 data. No rule here is proven or advice.

## 3. The 10 pre-registered rules

Full text is in `scratch/worker_round5_entry_zone/PRE_REGISTRATION.md`.

| ID | Name | Exact condition (all require finite price data and above 200DMA) |
|---|---|---|
| E01 | value_holder_below_cost | v_n >= 2 Value holders; v_cost finite; price <= 0.95 × v_cost |
| E02 | value_cost_band_0_10 | v_n >= 2; v_cost finite; price 0 to +10% above v_cost |
| E03 | value_cost_band_0_15_no_sell | v_n >= 2; v_cost finite; price 0 to +15% above v_cost; no Value TRIM/SELL latest |
| E04 | value_add_below_own_cost | a Value fund's latest action is NEW/ADD and price <= that fund's cost/share; no Value TRIM/SELL |
| E05 | active_holder_below_cost | a_n >= 3 of all 22 funds; a_cost finite; price <= 0.95 × a_cost |
| E06 | berkshire_cost_zone | Berkshire holds; price <= 1.05 × Berkshire cost/share |
| E07 | value_cost_dip_band | v_n >= 2; v_cost finite; price 0 to +15% above v_cost; 15% <= off-high <= 35% |
| E08 | value_cost_deep_discount | v_n >= 2; v_cost finite; price <= 0.85 × v_cost |
| E09 | value_buy_cost_band_0_15 | a Value fund's latest action is NEW/ADD; v_n >= 1; price 0 to +15% above v_cost |
| E10 | value_longheld_cost_zone | l_n >= 2 Value holders held >= 4 quarters; price from -10% to +5% around l_cost |

Cost variables: v_cost = Value holders' sum(cost)/sum(shares); a_cost = all 22
holders' sum(cost)/sum(shares); l_cost = same over Value holders with
`held_quarters >= 4`. These differ from prior R03/R04/R10 (latest single entry
price, no multi-quarter cost, no holding-aware filters, no filing-date monthly
or quarterly schedule).

## 4. Results

### 4.1 Annual July (11 cohorts, 2014–2024) — all universe

`exc` = mean yearly winsorised excess vs same-year universe (pp); `h1/h2` =
2014–2019 / 2020–2024; `worst` = worst year; `beat` = share of selected rows
beating the raw same-year universe mean; `n/yr` = names per active year.

| Rule | n | n/yr | exc | t | h1 / h2 | worst | beat | verdict |
|---|---:|---:|---:|---:|---|---:|---:|---|
| E01 value_holder_below_cost | 160 | 14.5 | +3.34 | 1.18 | -0.87 / +8.39 | -6.16 | 45.6% | exploratory (large only); fails all |
| E02 value_cost_band_0_10 | 59 | 5.9 | -1.62 | -0.58 | -2.64 / -0.10 | -17.51 | 40.7% | fail |
| E03 value_cost_band_0_15_no_sell | 24 | 2.4 | +4.46 | 1.37 | +4.80 / +3.96 | -15.75 | 45.8% | fail (thin, worst year, beat <50%) |
| E04 value_add_below_own_cost | 110 | 10.0 | +0.61 | 0.24 | -4.63 / +6.91 | -9.94 | 43.6% | fail |
| E05 active_holder_below_cost | 170 | 15.5 | +6.73 | 1.27 | +5.22 / +8.55 | -15.12 | 44.7% | exploratory (all & large); fail |
| E06 berkshire_cost_zone | 108 | 9.8 | -5.54 | -1.50 | -5.79 / -5.23 | -35.38 | 29.6% | fail (negative) |
| E07 value_cost_dip_band | 5 | 1.3 | -22.89 | -2.73 | — / -22.89 | -37.78 | 0.0% | fail (thin, negative) |
| E08 value_cost_deep_discount | 120 | 12.0 | +3.38 | 1.33 | +1.10 / +6.80 | -7.42 | 45.0% | fail |
| E09 value_buy_cost_band_0_15 | 89 | 8.1 | -5.66 | -1.62 | -0.99 / -11.27 | -36.23 | 40.4% | fail (negative) |
| E10 value_longheld_cost_zone | 66 | 6.6 | -1.11 | -0.39 | -2.16 / +0.45 | -15.46 | 43.9% | fail |

Baselines on the same annual frame: `above200` alone -0.84 pp (t -0.70, beat
42.6%); `off15 + above200` +2.18 pp (t 1.54, h1/h2 +1.05/+3.55, worst -4.88,
beat 43.0%, exploratory).

### 4.2 Annual July — large and mid universes (mean excess pp, n)

| Rule | large exc (n) | mid exc (n) |
|---|---:|---:|
| E01 | +4.93 (153) | -10.72 (7) |
| E02 | -1.35 (58) | -14.54 (1) |
| E03 | +4.56 (24) | n=0 |
| E04 | +3.87 (85) | +8.83 (16) |
| E05 | +8.58 (162) | -20.01 (2) |
| E06 | -4.73 (102) | -9.33 (6) |
| E07 | -23.29 (5) | n=0 |
| E08 | +4.00 (119) | -33.53 (1) |
| E09 | -4.08 (80) | -66.32 (1) |
| E10 | -1.07 (62) | -4.17 (4) |

`off15 + above200` baseline: large +1.73 pp (n=349), mid +3.87 pp (n=265).

### 4.3 Quarterly filing-deadline months (44 cohorts, 2014–2024) — all universe

| Rule | n | exc | t | h1 / h2 | worst | beat | exploratory |
|---|---:|---:|---:|---|---:|---:|---|
| E01 | 631 | +1.15 | 0.59 | -2.34 / +4.63 | -32.70 | 44.7% | no |
| E02 | 220 | -3.04 | -1.45 | -3.24 / -2.84 | -28.05 | 36.4% | no |
| E03 | 106 | -3.70 | -1.26 | -4.77 / -2.69 | -62.45 | 39.6% | no |
| E04 | 459 | +0.14 | 0.08 | -0.85 / +1.14 | -19.45 | 44.2% | no |
| E05 | 681 | +8.85 | 3.28 | +0.35 / +17.76 | -16.49 | 47.1% | **yes** (Bonferroni 0.032) |
| E06 | 426 | -4.74 | -2.88 | -5.57 / -3.91 | -42.27 | 36.2% | no |
| E07 | 28 | -5.61 | -1.14 | -6.40 / -5.28 | -46.30 | 39.3% | no |
| E08 | 452 | +1.65 | 0.71 | -2.81 / +6.10 | -32.70 | 43.4% | no |
| E09 | 333 | -1.38 | -0.71 | +2.81 / -5.57 | -28.81 | 43.5% | no |
| E10 | 243 | -0.57 | -0.30 | -2.57 / +1.53 | -24.51 | 41.2% | no |

Large/mid quarterly mean excess (n): E05 large +10.90 (655), mid -13.30 (3);
E01 large +2.20 (616), mid -2.75 (14); E04 large +2.20 (377), mid +0.52 (48);
E08 large +2.40 (449), mid -5.79 (3). Quarterly `off15 + above200` baseline:
all +2.75 (t 2.23, worst -12.83, beat 43.5%, exploratory), large +0.91, mid
+2.46.

### 4.4 Detail on the two exploratory ideas

- **E01 — value holders below estimated cost.** Positive all-universe gain
  (+3.34 pp) hides a negative first half (-0.87 pp; 2014 -3.4, 2015 -0.7,
  2016 -3.5, 2017 -6.0) and a positive second half (+8.39 pp) driven by 2021
  (+19.1), 2023 (+18.4) and 2024 (+13.0). Large caps are mildly positive
  (+4.93 pp, t 1.86, beat 50.3%) but mid caps are negative (-10.72 pp, 7
  names) and the quarterly schedule gives only +1.15 pp. Bonferroni p = 1.00.
- **E05 — active holders below estimated cost.** The strongest row: annual
  all +6.73 pp (large +8.58, t 1.73, beat 50.0%, worst -14.1 pp), but annual
  mid is -20.0 pp on **2** names; worst year is -15.12 pp (2022), beat-universe
  is 44.7%, and the yearly gains are concentrated (2019 +38.8, 2023 +17.7,
  2024 +37.1; 2016 -10.5, 2022 -15.1). The quarterly schedule has a stronger
  t (3.28) and Bonferroni p 0.032 (large: t 3.48, p 0.0148), but its halves
  are +0.35 / +17.76 (almost all after 2019), worst year -16.49 pp, beat
  -universe 47.1%, and mid -13.30 pp (3 names). It fails the fixed
  "promising" bar and needs a fresh sample before any promotion. Even if it
  held up, it can only be exploratory and cannot change the frozen rule.

## 5. Current snapshot (2026-12-28 scan) — descriptive only

Latest 13F available by 2026-12-28 is period 2026-09-30 (filed 2026-11-16;
Scion is stale). Estimated cost uses the 22-fund long history. Prices and
200-DMA are from `data/whole_market_scan.csv.gz`.

| Ticker | Status | Price | Off high | Above 200-DMA | Value / active holders (22 funds) | Rules fired |
|---|---:|---:|---:|:---:|---|---|
| SWK | Tactical (no buy zone) | 102.17 | 16.7% | yes | 0 / 0 | none |
| SPOK | Cheap, not Core Quality | 10.90 | 22.0% | yes | 0 / 0 | none |
| ECPG | Cheap, not Core Quality | 97.82 | 22.8% | yes | 0 / 0 | none |
| BBY | IN BUY ZONE | 92.65 | 13.8% | yes | 0 / 0 | none |
| HRB | IN BUY ZONE | 48.21 | 17.8% | yes | 0 / 0 | none |
| MCY | IN BUY ZONE | 73.24 | 35.2% | no | 0 / 0 | none |
| SAIC | IN BUY ZONE | 147.86 | 16.3% | yes | 0 / 0 | none |
| PRDO | IN BUY ZONE | 27.77 | 27.9% | no | 0 / 0 | none |
| EZPW | IN BUY ZONE | 22.72 | 38.8% | no | 0 / 0 | none |

- **None of these nine names has a holder among the 22 long-history funds** at
  2026-09-30, so every holder/cost rule (E01–E10) fails closed. The 30-manager
  saved data shows only index or multi-strategy holders (BlackRock, State
  Street, Fidelity, Citadel, Millennium, Point72, Renaissance, Bridgewater) at
  tiny weights. This is neutral for the investor-cost idea.
- Also checked all 18 `IN BUY ZONE` names: **no E-rule fires on any of them**.
  Only ACN, ADBE and UNH have tracked holders: ACN (Harris Value ADD, price
  17.7% above Value cost), ADBE (below 200-DMA, price 24.0% below Value cost),
  UNH (below 200-DMA, 40.2% above Value cost). All fail the rule conditions.
- Full table: `scratch/worker_round5_entry_zone/snapshot_current.csv`.

## 6. Verification and files

Checks run after resuming:

- `rule_results.csv` has **72 rows**: 60 idea tests (10 rules × 3 universes ×
  2 schedules) and 12 baseline rows; all 10 ideas are present with both
  schedules and all 3 universes. `idea_summary.csv` matches the same results.
- `build_signals.py` lines 204–209 select each fund's latest period among
  filings with `filed <= decision date`; no later filing is used. The 10
  masks in `evaluate_rules.py` match the pre-registered definitions in
  `PRE_REGISTRATION.md`.
- `tools/safe_buy_eval.py --check`: PASS (exit 0).
- `snapshot_current.csv` was rebuilt from `cost_history.parquet` (period
  2026-09-30, filed <= 2026-12-28) and the 2026-12-28 scan; none of the 18
  buy-zone names or 9 example names fires any rule.

Files under `scratch/worker_round5_entry_zone/`:

- `PRE_REGISTRATION.md` — pre-registered data method and 10 exact rules.
- `build_signals.py`, `build_diag.csv`, `build_summary.json`,
  `action_history.parquet`, `cost_history.parquet`, `signals.parquet`,
  `signals_masked.parquet`, `cohort_dates.csv`.
- `evaluate_rules.py`, `evaluate.log`, `rule_results.csv`,
  `rule_year_detail.csv`, `idea_summary.csv`.
- `snapshot_current.csv` — current 18 buy-zone + 9 example snapshot.

No production, app, frozen or `data/investor_*` file was changed. Nothing was
committed. No network call was made in this resumed step; the cycle-1 long
history was read only. Short caps, small caps and why the cost approximation
does or does not match true cost remain open. I do not call any rule proven
and give no investment advice.
