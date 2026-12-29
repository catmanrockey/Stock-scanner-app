# Worker report: round-three ensemble research (value + quality + trend + risk)

Date: 2026-12-29. Research only. No production code, frozen score, weights,
ranks, buy-zone rule, alerts, `reports/decisions.md` or another worker's files
were changed. Scripts and tables are under `scratch/worker_round3_ensemble/`.

## 1. Bottom line

- **No ensemble rule or walk-forward model meets the strict evidence bar.**
  In the main comparison there are **0 strict passes out of 69**
  candidate-universe rows. With all 126 tested rule-universe-period
  comparisons counted, every Bonferroni p is 1.0.
- **No new scorecard, voting or role-separated rule even passes the weaker
  exploratory gate in any universe.** They either lose to the universe on
  average, fail one half, have a very bad year, or select too few names.
- **The one interesting result is a small-cap-only walk-forward model.**
  A ridge model trained only on past years and picking the top decile plus the
  15%-off-high guard earned **+23.5 pp gross / +22.8 pp net yearly excess** in
  small caps over 2018-2025 (24 names/year, all 8 years active, both 4-year
  halves positive, worst year -14.8 pp, t = 1.64, shuffle p = 0.005). But
  **two years dominate it**: 2020 +103.3 pp and 2025 +67.7 pp. Without those
  two years the remaining six years average about +2.9 pp. The same model is
  **negative in large caps (-2.7 gross / -3.5 net) and mid caps (-3.6 / -4.4)**.
  It is an exploratory small-cap watchlist idea, not a proven rule.
- **The 15%-off-high guard is necessary but not enough.** The top-decile
  equal-weight scorecard without the guard is also negative in large caps
  (gross -2.88 pp / net -3.58 pp, 42.6 names/year). The scorecard with the
  guard loses in large caps and is thin and unstable in mid/small caps.
- **More gates did not help.** Requiring 3 of 4 family votes with the guard
  fires on only **6 large-cap rows in 16 years** (gross +17.14 pp / net
  +16.30 pp, t 1.90, only 3 active years); 3 of 4 votes without the guard is
  too loose (`vote_3of4_no_guard`, large gross -5.84 pp / net -6.74 pp); 4 of
  4 almost never fires (0 large/mid, 1 small at -68 pp).
- **Costs make the weak rules weaker.** Ensemble one-way turnover is usually
  **60-90% per year**. At 0.5% per side (1.0% per unit of one-way turnover),
  the estimated cost is **0.6-0.9 pp per active year**. Net excess is shown
  next to gross excess in every table. Costs do not rescue any rule and do not
  overturn the small-cap model's gross result, but they reduce its edge by
  about 0.7 pp per year.
- **Do not change the frozen rule.** No result here is strong or stable enough
  across universes, halves, cost and multiple-testing checks.

## 2. Data and pre-registered test design

Data: `scratch/worker_composite/common_panel.csv.gz` (12,789 annual rows,
1,327 tickers, 2010-2025; large 6,824, mid 2,700, small 3,265) merged with
`gpa` from `data/panel.csv`, `panel_mid.csv`, `panel_sp600.csv` only for the
prior frozen-mix baseline. Price features were already attached by the prior
worker (`off_high_52`, `px_vs_200`, `vol_1y`, `px_mom12_1`, etc.). Missing
inputs fail closed. The panels are **not strict point-in-time**; restatements
can leak. Periods: full panel (2010/2011/2012-2025) and holdout **2018-2025**.
All ranks are computed inside the same decision date.

### Family scores (equal-weight percentile ranks, 0-1, higher = better)

| Family | Inputs (higher better unless marked) | Minimum fields |
|---|---|---:|
| `f_value` | `ey`, `bm`, `fcf_a`, `sy` | 2 of 4 |
| `f_quality` | `fscore`, `roa`, `roic`, `altman`; `accruals`, `ohlson` (lower better) | 3 of 6 |
| `f_trend` | `px_vs_200`, `px_mom12_1` | 2 of 2 |
| `f_risk` | `vol_1y`, `vol` (lower better) | 2 of 2 |

`score_eq` = mean of the available families when at least 3 of 4 exist;
`score_eq_pct` = percentile rank of `score_eq` inside the date. The weighted
score uses value 0.35, quality 0.30, trend 0.20, risk 0.15. The near-high guard
is `off_high_52 >= 0.15` (price at least 15% below the 52-week high). A family
vote is `family score >= 0.70` (top 30%).

### Pre-registered candidates (23 rules, 19 non-model + 4 models)

- **Baselines (5):** frozen four-signal mix top 20% (`_rule_frozen_mix`);
  `ey>=10 & roa>0 & off_high>=0.15`; `off_high>=0.15 & above 200DMA & positive
  12-1 mom`; value-rank top 20% + guard; `off_high>=0.15 & above 200DMA`.
- **Rank scorecards (7):** equal-weight score top 10% / top 20% / top 15% +
  guard; equal-weight top 10% no guard; all-4-family top 10% / top 20% + guard;
  weighted score top 15% + guard.
- **Voting (4):** 3 of 4 votes + guard; 3 of 4 no guard; value vote plus one
  other vote + guard; all 4 votes + guard.
- **Role separation (3):** value>=0.70 & quality>=0.50 & trend>=0.50 &
  price>200DMA + guard; value>=0.70 & quality>=0.40 & trend>=0.50 &
  risk>=0.30 + guard; value>=0.70 & price>200DMA & overall score top 30% + guard.
- **Walk-forward models (4):** logistic and ridge, each top decile and top
  quintile + guard. Features: 4 family scores + off-high percentile. Expanding
  window trains only on years before the test year, starting test in 2018;
  features standardised on training years only. Logistic target = next-year
  return above the same-year median; ridge target = winsorised same-year
  excess. Model rows need all 4 family scores and off-high rank.

Evaluation: `tools/safe_buy_eval.py:evaluate_mask` (`--check` passed) with
winsorised yearly excess vs same-year universe, first/second half, worst year,
max drawdown, 200 within-year shuffles and 500-bootstrap interval, 3/6/12m
horizons. **126 rule-universe-period comparisons were run**, and every
Bonferroni p uses `n_tested = 126` (5 baselines + 14 new non-model rules) x 3
universes x 2 periods + 4 models x 3 universes. The strict gates are the shared
ones: >=5 names/active year, active in >=60% of years, positive yearly and row
excess, both halves positive, shuffle p<=0.10, Bonferroni p<=0.05, worst year
>= -15 pp, beat universe >50%.

Cost model: one-way turnover = 0.5 x sum |weight change| per year (initial
entry from cash = 0.5); cost = one-way turnover x 1.0% (0.5% per side). This is
an approximation; no taxes, bid-ask spread or market impact.

## 3. Results — rank scorecards and voting (full panel, 2010-2025)

Values are yearly mean excess **net of estimated cost** in percentage points;
`n` is total selected rows; `names/yr` is average per active year. None passes
exploratory.

| Rule | Large: net pp / n / names/yr | Mid: net pp / n / names/yr | Small: net pp / n / names/yr |
|---|---:|---:|---:|
| `score_eq_top10_guard` | -4.51 / 14 / 2.8 | +1.69 / 18 / 3.6 | +2.41 / 36 / 4.0 |
| `score_eq_top20_guard` | -5.11 / 59 / 5.9 | -2.24 / 47 / 5.2 | -8.21 / 95 / 7.3 |
| `score_eq_top15_guard` | -4.99 / 35 / 5.0 | -3.29 / 36 / 4.0 | -1.49 / 57 / 5.2 |
| `score_eq_top10_no_guard` | -3.58 / 682 / 42.6 | -1.24 / 264 / 18.9 | -4.22 / 327 / 21.8 |
| `score_all4_top10_guard` | -4.51 / 14 / 2.8 | +1.69 / 18 / 3.6 | +8.35 / 33 / 4.1 |
| `score_all4_top20_guard` | -5.60 / 57 / 5.7 | -2.24 / 47 / 5.2 | -6.58 / 91 / 7.0 |
| `score_weighted_top15_guard` | -1.36 / 87 / 6.2 | -13.31 / 60 / 4.6 | -3.90 / 95 / 7.3 |
| `vote_3of4_guard` | +16.30 / 6 / 2.0 | -6.22 / 4 / 1.3 | -8.28 / 18 / 2.3 |
| `vote_3of4_no_guard` | -6.74 / 123 / 7.7 | +2.08 / 68 / 4.9 | -5.11 / 90 / 6.4 |
| `vote_value_plus_one_guard` | -0.26 / 98 / 7.0 | -9.03 / 55 / 4.2 | -3.37 / 86 / 6.1 |
| `vote_all4_guard` | no picks | no picks | -68.52 / 1 / 1.0 |

Details behind the failures:

- `score_eq_top10_guard`: large worst year **-41.0 pp**, mid -32.0, small
  -35.9; t is -0.4 to 0.2; selected names/year are only 2.8-4.0.
- `score_all4_top10_guard`: small +8.35 net looks better, but only 33 picks
  over 15 years (~4/year), worst year -33.7 pp, t 0.52, shuffle p 0.17; it
  fails the sample and worst-year gates.
- `vote_3of4_guard`: the +16.3 large result is **6 picks in 3 years**, all
  positive only because one or two names; it fails the sample gate, has no
  first half, and fails shuffle/Bonferroni. It is not usable.
- `vote_all4_guard`: four simultaneous family votes almost never happen; the
  one small-cap pick lost 68 pp. This is a clear NO SIGNAL / WAIT outcome.
- In holdout 2018-2025, no scorecard or voting rule passed exploratory either.
  The least-bad large holdout rows were `vote_value_plus_one_guard` (0.0 gross
  / -0.8 net, n=63, 7 active years) and `vote_3of4_guard` (same 6 thin picks).

## 4. Results — role separation (full panel)

Value/quality are used for "what", trend/risk for "when". All are too thin or
unstable to pass; they are useful only as a screening pattern.

| Rule | Large | Mid | Small | Limit |
|---|---:|---:|---:|---|
| `role_value_quality_then_trend` | +2.84 net, n=8 (1.6/yr), worst -15.2 | +15.66 net, n=7 (1.4/yr), worst -6.4 | +10.10 net, n=13 (1.9/yr), worst -39.4 | 7-13 picks in 14-16 years; large/mid fail thin; small fails worst-year and thin |
| `role_value_then_confirm` | -3.38 net, n=17 (2.8/yr) | +9.43 net, n=12 (2.0/yr) | -16.22 net, n=20 (3.3/yr) | few picks; small negative |
| `role_value_hedge_rank` | -8.78 net, n=8 (2.0/yr) | +11.50 net, n=6 (1.2/yr) | +4.67 net, n=15 (1.9/yr) | few picks; halves mixed |

`role_value_quality_then_trend` is the closest to the proposed architecture,
but it selects only 1.4-1.9 names per active year and loses 39 pp in its worst
small-cap year. It cannot be called a rule.

## 5. Results — walk-forward models (holdout 2018-2025 only)

All predictions come from models refit each year using only earlier years.
Every model requires the 15%-off-high guard and all 4 family scores. Values
are gross / net yearly excess in pp.

| Model | Large | Mid | Small |
|---|---:|---:|---:|
| `wf_logit_top10_guard` | -3.16 / -4.01 (n=296, 37/yr) | -2.81 / -3.67 (n=128, 16/yr) | **+16.02 / +15.28** (n=211, 26/yr) |
| `wf_logit_top20_guard` | -1.49 / -2.30 (n=541, 68/yr) | -5.21 / -6.03 (n=237, 30/yr) | **+14.74 / +14.07** (n=408, 51/yr) |
| `wf_ridge_top10_guard` | -2.69 / -3.54 (n=309, 39/yr) | -3.57 / -4.36 (n=132, 17/yr) | **+23.53 / +22.80** (n=194, 24/yr) |
| `wf_ridge_top20_guard` | -1.66 / -2.47 (n=561, 70/yr) | -5.23 / -6.02 (n=256, 32/yr) | **+15.31 / +14.66** (n=374, 47/yr) |

Small-cap `wf_ridge_top10_guard` details: 8 of 8 active years, 24.25 names per
year, t = 1.64, shuffle p = 0.005, **Bonferroni p = 1.00** (126 tests),
first half +26.25 pp, second half +20.81 pp, worst year **-14.83 pp**, beat
universe 58.2%, max drawdown -10.8%, one-way turnover 73.9%, estimated cost
0.74 pp. Yearly excess:

| Year | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Excess pp | -14.8 | +15.2 | **+103.3** | +1.4 | +16.7 | -2.2 | +1.1 | **+67.7** |

Removing 2020 and 2025 leaves six years averaging about **+2.9 pp**. The
logistic top-decile small model has the same pattern: 2020 +81.1 pp and 2025
+37.3 pp, while 2018, 2021, 2023 are slightly negative. The model weights are
not stable over time: in small caps the trend and risk weights turn negative
after 2021, while value and off-high stay mostly positive; in large caps the
weights are tiny and flip sign. The model is fitting changing small-cap
conditions, not a stable law.

## 6. Comparison baselines (same common panel)

For reference, the prior rules behave as earlier reports found:

- Frozen factor mix top 20%: large +3.05 gross / +2.59 net (16 years, 45.6
  names/yr, exploratory only; fails beat-universe and Bonferroni), small
  +2.02 gross but fails one half.
- `ey10_below15`: large +3.32 gross / +2.53 net (15 years, 35.7 names/yr,
  exploratory only; fails Bonferroni), mid +3.58 gross / +2.72 net
  (exploratory only; fails beat-universe and Bonferroni), small +1.85 gross /
  +1.03 net (fails exploratory).
- `high85_trend200_mom`: large +7.33 gross / +6.40 net but only 6.9 names/yr
  and worst year -20.4 pp; mid +18.33 gross / +17.44 net but only 5.3 names/yr,
  worst year -46.3 pp; small +8.61 gross / +7.69 net but worst year -16.1 pp.
  Not strict (fails worst-year, thin-sample and Bonferroni gates).
- `off_high>=0.15 & above 200DMA` (no value/quality): small +6.66 gross /
  +5.77 net (exploratory only), mid +4.63 gross but worst year -25.9 pp.

These baselines confirm that the near-high + trend effect is real in the
middle/small slices but weak, fragile and not proven.

## 7. Current snapshot — descriptive proxy check only

Whole-market snapshot 2026-12-28, 5,440 corporation rows, 356 with a safe-buy
price, 18 `IN BUY ZONE`. Snapshot proxies differ from the panel fields:
value = 100/P/E, 1/P/B, FCF/EV; quality = F-Score, ROE, ROIC spread, Altman,
accruals; trend = price/200DMA, 12-1 momentum; risk = 3Y volatility. These are
**not historical tests** and do not change any frozen label.

| Rule (proxy snapshot) | All corporations | Safe-buy rows (356) | Buy-zone rows (18) |
|---|---:|---:|---:|
| `score_eq_top10_guard` | 247 (4.54%) | 74 | 3 |
| `score_eq_top20_guard` | 515 (9.47%) | 121 | 8 |
| `score_all4_top20_guard` | 492 (9.04%) | 119 | 8 |
| `vote_3of4_guard` | 82 (1.51%) | 34 | 3 |
| `vote_value_plus_one_guard` | 356 (6.54%) | 59 | 4 |
| `role_value_quality_then_trend` | 50 (0.92%) | 4 | 1 |
| `role_value_hedge_rank` | 54 (0.99%) | 4 | 1 |

The eight example names (proxy score percentile and guard):

| Ticker | Price | Frozen safe | 52W high | Off high | Guard | Score pct | Votes | Top10+guard | Top20+guard | Vote3of4 | Role rule | Price > 85% high? | Price > analyst ceiling? |
|---|---:|---:|---:|---:|:---:|---:|---:|:---:|:---:|:---:|:---:|:---:|:---:|
| BBY | 92.65 | 95.10 | 107.54 | 13.8% | No | 0.98 | 2 | No | No | No | No | Yes (91.41) | Yes (77.96) |
| HRB | 48.21 | 71.42 | 58.67 | 17.8% | Yes | 1.00 | 4 | Yes | Yes | Yes | Yes | No (49.87) | Yes (42.64) |
| PRDO | 27.77 | 42.07 | 38.50 | 27.9% | Yes | 0.85 | 2 | No | Yes | No | No | No (32.73) | No (33.00) |
| SAIC | 147.86 | 180.41 | 176.57 | 16.3% | Yes | 0.96 | 3 | Yes | Yes | Yes | No | No (150.08) | Yes (132.52) |
| BRC | 78.22 | 91.73 | 99.29 | 21.2% | Yes | 0.88 | 2 | No | Yes | No | No | No (84.40) | No (85.79) |
| UNH | 350.35 | 365.81 | 461.62 | 24.1% | Yes | 0.73 | 2 | No | No | No | No | No (392.38) | No (362.47) |
| EVR | 279.25 | 295.54 | 388.71 | 28.2% | Yes | 0.70 | 1 | No | No | No | No | No (330.40) | No (295.54) |
| MLI | 52.67 | 53.94 | 71.12 | 25.9% | Yes | 0.72 | 2 | No | No | No | No | No (60.45) | No (60.83) |

Reading:

- **BBY is NO SAFE BUY** under every score/vote/role rule because it is only
  13.8% below its 52-week high (guard fails), even though its proxy score is
  high (0.98). This matches the user's complaint and the prior finding.
- **HRB and SAIC pass the top-decile score, 3-of-4 votes and 85%-of-high cap**
  (HRB also passes the role rule). But both are **above the analyst-target
  ceiling** (HRB $42.64 vs $48.21; SAIC $132.52 vs $147.86). So a strict
  research overlay that also caps at analyst target still says NO SAFE BUY or
  WAIT for them. The scorecard alone is not enough.
- Snapshot counts are small and proxy-based; do not compare them directly with
  panel pass rates. They show the rules can return very few names or zero.

## 8. Proposed ensemble architecture (research only, not proven)

If the app or the next research wave uses separate algorithms together, use
three layers with explicit NO SAFE BUY / WAIT:

1. **What (value + quality + frozen rule):** frozen `Status == IN BUY ZONE`
   and frozen safe buy; research value score >= 0.70 and quality >= 0.50.
   Missing or failed -> **NO SAFE BUY**. The research cap is always
   `min(frozen safe, 0.85 x 52W high, analyst target x frozen margin)`; never
   raise the frozen safe and never show a dollar on a rejected row.
2. **When (trend + risk):** require off-high >=15%, trend score >=0.50, price
   above 200DMA and risk score >=0.30 (not in the highest-volatility 30%).
   Price above cap or trend fail -> **NO SAFE BUY** or **WAIT**; missing data
   -> **WAIT**.
3. **Confidence (optional):** 13F clean active buy, short-interest/DTC and
   insider signals as a note only, default **NO SIGNAL**. Prior rounds found
   they do not set prices or reliably predict returns.

Use the walk-forward small-cap model only as a **watchlist research flag**
(not a rank, alert or automatic buy) until it passes point-in-time and forward
tests. It is the only ensemble result with a non-trivial gross edge, and it is
concentrated in two years and negative in large/mid caps.

## 9. Limits, what would prove it, and what would prove it wrong

Limits:

- Annual July observations, not monthly; fundamentals are not strict
  point-in-time; restatements can leak.
- Panel membership is a current-membership proxy; delisted names are
  incomplete (survivorship can inflate small-cap results). Price files are
  close-only.
- Only 8 holdout years (2018-2025); small-cap model result is dominated by
  2020 and 2025.
- 126 comparisons; multiple testing is heavy. No taxes, slippage or market
  impact; cost is a simple 0.5% per-side estimate.
- Short-interest and insider features were not in the 4-family score (they
  start in 2018 and were weak in prior tests); adding them made samples thin
  before.
- Snapshot is one date with proxy fields and has no forward returns.

Would prove it: strict pass on point-in-time fundamentals, delisted names,
costs and turnover, in more than one size universe, on independent time
periods, with >=8 names in most years, worst year >= -15 pp, Bonferroni
p <= 0.05 counting every tested rule, followed by a pre-registered forward test
on future saved scans. Would prove it wrong: large/mid remain negative, the
small-cap edge disappears when 2020/2025 are removed, turnover or survivorship
removes the net edge, or the rule returns too few names to mean anything.

## 10. Files and reproduce

All files are under `scratch/worker_round3_ensemble/`:

- `run_ensemble.py` — full reproducible script (scores, masks, walk-forward
  models, costs, snapshot check).
- `results_all.csv` — all 126 evaluated rows with every metric.
- `results_main.csv` / `results_main_compact.csv` — full-period rules plus
  walk-forward models on holdout.
- `results_holdout.csv` / `results_holdout_compact.csv` — 2018-2025 rows for
  every rule including non-models.
- `model_walkforward_large.csv`, `model_walkforward_mid.csv`,
  `model_walkforward_small.csv` — yearly training/test counts and weights.
- `snapshot_examples.csv`, `snapshot_counts.csv`, `snapshot_summary.json`.
- `summary.json`, `run.log`.

Reproduce:

```bash
/tmp/venv/bin/python tools/safe_buy_eval.py --check
/tmp/venv/bin/python scratch/worker_round3_ensemble/run_ensemble.py
```
