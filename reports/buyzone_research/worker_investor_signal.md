# Worker: can big-investor buying and selling improve safe-buy timing?

Date: 2026-12-29. Research only. No production code, score, rank, frozen status,
or `reports/decisions.md` was changed.

## 1. Bottom line

- The saved 13F data is **one quarter** (Q3 2026, report date 2026-09-30) for
  29 active filers in the test (30 in the file; Scion is stale Q3 2025 and is
  excluded). There is no multi-quarter 13F history on disk, so this is a
  **single-period description**, not a proven backtest.
- I invented and tested **22 investor-signal candidates**. Every one can return
  **NO SIGNAL** when the condition is absent. Results do not show a strong,
  reliable way to use 13F buying/selling to time safe buys.
- The best descriptive candidate is **`active_buy_clean`**: an active
  non-multi-strategy manager buys (new or adds), no active non-multi manager
  sells, and no tracked fund buys puts. It had 74 signals and beat its size tier
  by **+16.0 points** from 2026-09-30 to 2026-12-15 (median +6.7 points above
  the tier median; 66% beat the tier average), and **+9.0 points** after the
  13F filing date (2026-11-16 to 2026-12-15). It stayed positive after removing
  the two biggest winners and after sector-tier adjustment (+15.4, t = 2.58).
  **But** it is one quarter, only 74 names, concentrated in Healthcare and
  Technology, and one of 22 trials. It is a candidate to keep testing, not a
  rule to trust yet.
- **13F data is a poor stand-alone safe-buy trigger.** Most signals are weak,
  inconsistent between the two windows, or negative. In particular,
  "high conviction" and multiple active managers buying together did **worse**
  than their size tiers in this period (see table).
- **Current snapshot:** among the 18 whole-market `IN BUY ZONE` names, the clean
  active-buy rule fires on **0 names**; `value_buy_any` fires on only **ACN**
  (and ACN also has an active seller and 3 puts bought, so the clean version is
  still NO SIGNAL). HRB and MCY have no tracked 13F holder at all.
- Recommendation: keep investor data as an **optional confirmation/veto note**
  that defaults to **NO SIGNAL**, not as a required condition or a price setter.
  Use the 45-day lag and quarter-end nature as warnings. A safe-buy screen is
  allowed to return zero names; this test supports that rule.

## 2. What is in the saved data

| Item | Finding |
|---|---|
| 13F rows | 33,873 total: 33,866 Q3 2026 and 7 stale Scion Q3 2025 rows |
| Managers | 30 tracked; 29 with Q3 2026 data |
| Overlap tickers | 4,734 (2 rows without a ticker) |
| Position changes | Q3 2026 vs Q2 2026 is stored as `share_change`, `share_change_pct`, `new_position` |
| Equity rows (no option) | 25,077 rows; 4,716 tickers |
| Current scan | `cache/scans/2026-12-28_231934_slot1.csv.gz` has 13F overlap text on all 505 rows, 4 `IN BUY ZONE` names: UNH, EVR, BRC, MLI |
| Whole-market scan | 18 `IN BUY ZONE` names. Its `13F Overlap` column says "Not checked" (stale), so this report joined `data/smart_money_overlap.csv.gz` directly |
| Manager prior record | `reports/investor_forward.md`: 230 picks from 2 scan days, **0 finished** 3/6/12-month picks; no manager skill history |
| Price data | `data/wide_prices.parquet`: 2024-11-19 to 2026-12-15; 5,251 whole-market corporations with a valid 2026-09-30 price and a price on or after 2026-12-08 |

**Limits that matter:**

- 13F reports have a **45-day filing lag** and hold only long US-listed positions.
  They show no short positions, no cost basis, and no real-time trades.
- Large index managers (BlackRock, State Street, Fidelity) and multi-strategy
  firms (Citadel, Millennium, Point72, Renaissance, Bridgewater) dominate the
  row counts. Their changes can be index flows, hedges, or many small positions.
  The report separates them from active non-multi managers.
- The test window was a broad selloff: size-tier equal-weight means from
  2026-09-30 to 2026-12-15 were Large-Cap +1.85%, Mid-Cap +0.26%,
  Small-Cap -23.39%. So raw returns are misleading; the main metric is
  **size-tier adjusted excess**.

## 3. Test design

- Universe: 5,251 whole-market `Corporation` names in `whole_market_scan.csv.gz`
  with saved prices at 2026-09-30 and at least 2026-12-08 (latest price date
  2026-12-15).
- Returns: `q` = 2026-09-30 to 2026-12-15; `f` = 2026-11-16 (last common filing
  date; filings were 2026-11-06 to 2026-11-16) to 2026-12-15. Returns are
  winsorised at the universe 1st/99th percentile for the means because a few
  near-zero/reused-ticker outliers show moves over +1,000%.
- Main metric: mean return minus the equal-weight mean of the same market-cap
  tier (Large / Mid / Small / Unknown), in percentage points. Also shown:
  median, % positive, % beating the tier mean, within-tier percentile rank,
  approximate t-statistic, and the filing-date-window excess.
- Market backdrop: q median -11.96%, winsorised mean -15.10%; filing-window
  median -6.45%, winsorised mean -8.96%.
- Manager groups:
  - **Value**: Berkshire, Pershing, Baupost, Akre, Fundsmith, Himalaya, Dalal,
    Harris, Fairfax, Dodge & Cox.
  - **Active non-multi**: Value + Growth + Hedge fund managers except Citadel,
    Millennium, Point72, Renaissance, Bridgewater.
  - **Large firm**: BlackRock, State Street, Fidelity (plus Alphabet in the
    manager table).
- All scripts and output files are in `scratch/worker_investor_signal/`:
  `analyze.py`, `candidate_results.csv`, `candidate_matrix.csv.gz`,
  `manager_outcomes.csv`, `current_snapshot_signals.csv`, `buyzone_overlay.csv`,
  `cap_tier_baseline.csv`, `summary.json`, `run.log`.

## 4. All 22 candidate signals and results

Excess is size-tier adjusted, points. `q` = quarter-end to 2026-12-15;
`f` = filing date to 2026-12-15. No signal means the rule returns an empty set.

| Signal | n | Mean q % | Excess q | Median q % | Positive q % | Beat tier % | Rank | t(q) | Excess f | Positive f % | Verdict |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `active_buy_clean` | 74 | 8.1 | **+16.0** | 1.3 | 56.8 | 66.2 | 59.1 | 2.7 | +9.0 | 43.2 | Best descriptive; unproven, 1 quarter |
| `call_buy_no_put` | 541 | -8.0 | +4.9 | -8.7 | 38.1 | 56.9 | 54.9 | 3.5 | +2.6 | 30.3 | Slight edge, broad/option-driven |
| `value_buy_any` | 106 | 3.9 | +3.6 | 3.6 | 55.7 | 55.7 | 55.0 | 1.8 | -1.6 | 28.3 | Positive q; negative after filing |
| `high_overlap_5` | 2,888 | -7.0 | +3.3 | -6.8 | 37.9 | 55.9 | 53.6 | 6.2 | +1.9 | 28.8 | Broad, not selective; 55% of universe |
| `top_value_buy` | 38 | 2.4 | +2.1 | 3.1 | 52.6 | 52.6 | 52.3 | 0.6 | -1.5 | 36.8 | Weak; driven by 2 names |
| `multi_strat_buy` | 3,218 | -10.6 | +1.6 | -9.0 | 34.4 | 52.8 | 52.0 | 2.8 | +1.9 | 28.8 | Broad flow, not conviction |
| `large_firm_buy` | 2,987 | -10.4 | +1.6 | -8.7 | 34.9 | 52.9 | 52.0 | 2.8 | +2.0 | 28.9 | Index-like flow |
| `buy_no_sell_active` | 234 | -2.8 | +1.5 | -3.6 | 44.9 | 49.1 | 49.0 | 0.6 | +3.1 | 36.8 | Noise |
| `active_new` | 144 | -1.2 | +1.2 | -2.1 | 47.2 | 49.3 | 47.5 | 0.4 | +3.9 | 33.3 | Noise |
| `net_buy_2_all` | 1,469 | -11.0 | +1.2 | -9.5 | 34.5 | 52.1 | 51.7 | 1.4 | +2.9 | 31.2 | Weak |
| `active_buy_weak` | 140 | -3.6 | 0.0 | -2.2 | 45.7 | 50.0 | 47.8 | 0.0 | +3.9 | 37.1 | No edge |
| `any_new_all` | 1,736 | -13.0 | 0.0 | -10.3 | 32.3 | 50.7 | 50.7 | 0.0 | +1.6 | 28.9 | No edge |
| `active_sell_only` | 325 | -1.8 | -0.1 | -0.6 | 48.6 | 52.0 | 49.7 | -0.1 | +0.2 | 30.5 | No usable veto |
| `put_buy_all` | 1,601 | -7.7 | -0.5 | -5.8 | 39.4 | 49.2 | 49.9 | -0.7 | +1.1 | 29.7 | No usable veto |
| `active_buy_any` | 333 | -3.2 | -0.5 | -2.5 | 44.7 | 46.8 | 47.4 | -0.3 | +1.7 | 33.0 | No edge |
| `value_buy_2` | 13 | -0.3 | -2.0 | -4.0 | 46.2 | 38.5 | 45.7 | -0.5 | +0.1 | 30.8 | Too few, negative |
| `active_buy_strong` | 64 | -7.0 | -4.5 | -7.8 | 39.1 | 39.1 | 43.5 | -1.7 | -0.3 | 37.5 | Buying strength did not help |
| `meaningful_add` | 84 | -6.7 | -8.0 | -6.8 | 40.5 | 39.3 | 40.7 | -3.1 | -1.8 | 33.3 | Negative |
| `high_conv_buy` | 24 | -8.4 | -10.1 | -6.6 | 37.5 | 33.3 | 37.0 | -2.6 | -3.8 | 29.2 | High-conviction buys lagged |
| `active_buy_2` | 57 | -13.3 | -14.4 | -12.9 | 31.6 | 26.3 | 32.4 | -4.6 | -1.7 | 31.6 | Multiple active buys lagged |
| `active_buy_3` | 18 | -16.6 | -18.4 | -15.6 | 27.8 | 16.7 | 28.1 | -3.3 | -1.6 | 33.3 | Consensus buys lagged |
| `value_buy_clean` | 0 | — | — | — | — | — | — | — | — | — | Never fired; always NO SIGNAL |

Read the `t(q)` column with care: these are 22 trials in one overlapping price
window, not independent tests. Even the top row is not significant after
multiple-testing correction, and the filing-window result is weaker.

### Robustness of the best candidate (`active_buy_clean`)

- Definition: at least one active non-multi manager is new/increased, no active
  non-multi manager reports a decrease, and no tracked fund (including large or
  multi-strategy) buys puts.
- 74 tickers: 22 Large-Cap, 25 Mid-Cap, 27 Small-Cap; sectors: Healthcare 18,
  Technology 16, Consumer Cyclical 13, Industrials 9, Financial Services 9.
- Size-tier adjusted excess q = +15.97 points, t = 2.68; sector+size-tier
  adjusted excess = +15.38, t = 2.58.
- Median q return +1.31% vs the q median for its tiers; 66.2% beat the tier mean.
- Filing-window excess = +8.98 points; median filing return -1.41% vs tier
  median, 43.2% positive (market median was -6.45%).
- Top 2 contributors were OGN (+335%) and PAYO (+258%); after removing both,
  size-adjusted excess is still +9.73 points. Top 5 contributors and worst 5
  are in `candidate_matrix.csv.gz`.
- Still not proven: only one quarter, small n, sector concentrations, and 22
  candidates tested. It is a **watch-list item for the next quarter**.

### What the failure of the other signals means

- Adding "more managers" did not help: `active_buy_3` (-18.4) and `active_buy_2`
  (-14.4) were among the worst. High-conviction buys (`high_conv_buy`, -10.1)
  and >=20% adds (`meaningful_add`, -8.0) also lagged their size tiers.
- Selling by active managers (`active_sell_only`, -0.1) and put buying
  (`put_buy_all`, -0.5) did not predict weak returns over this window. They are
  not reliable vetoes from one quarter.
- Buying after weakness (`active_buy_weak`, 0.0) was no better than buying after
  strength (`active_buy_strong`, -4.5); both were weak.
- `value_buy_any` was the only simple value signal positive in the quarter
  window (+3.6) and it was driven by large caps (89 of 106 signals); after the
  filing date it was slightly negative (-1.6). `top_value_buy` had only 38
  signals and +2.1 q / -1.5 f, so it is not reliable either.
- `value_buy_clean` never fired: among all 106 value-manager buy names, at least
  one tracked holder reported a decrease or a put purchase. A rule that demands
  both "value buying" and "zero selling/put buying anywhere" can return zero
  names, which is allowed if the goal is selectivity.

## 5. Manager outcomes for Q3 2026 (descriptive only)

From `manager_outcomes.csv`. `buy_excess_q` = size-tier adjusted return of the
manager's new/increased equity positions from 2026-09-30 to 2026-12-15;
`buy_excess_f` = from 2026-11-16 to 2026-12-15. These are **one-quarter**
outcomes, not skill estimates. There is no multi-quarter manager track record in
the saved data.

| Manager | Style | Equity holdings | Buys | Buy mean q % | Buy excess q | Buy excess f | Sells | Sell mean q % | Sell excess q |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Baupost | Value | 21 | 8 | 12.1 | +13.8 | +3.6 | 4 | 1.2 | -0.7 |
| Akre | Value | 19 | 3 | 15.6 | +13.8 | -1.9 | 13 | 11.6 | +12.0 |
| Himalaya | Value | 8 | 2 | 10.4 | +8.6 | +12.3 | 0 | — | — |
| Point72 | Hedge fund | 1,716 | 1,152 | -5.5 | +4.7 | +1.8 | 552 | -5.0 | +4.0 |
| Renaissance | Hedge fund | 2,611 | 1,414 | -8.0 | +3.1 | +1.9 | 1,190 | -10.8 | +4.6 |
| Harris | Value | 157 | 47 | 3.6 | +3.1 | -2.2 | 86 | 1.3 | -0.3 |
| Dodge & Cox | Value | 216 | 48 | 4.7 | +3.0 | 0.0 | 133 | -1.9 | -3.6 |
| Millennium | Hedge fund | 3,334 | 1,799 | -7.9 | +2.5 | +2.5 | 1,458 | -7.0 | +3.0 |
| Berkshire | Value | 30 | 5 | -10.9 | -12.3 | -11.3 | 6 | -0.3 | -2.1 |
| Dalal (Pabrai) | Value | 4 | 3 | -13.4 | -14.5 | -6.1 | 1 | -21.1 | +2.3 |
| Coatue | Growth | 71 | 28 | -15.9 | -17.8 | -2.4 | 11 | -15.8 | -17.6 |
| Thiel | Growth | 5 | 3 | -16.5 | -18.4 | -15.3 | 0 | — | — |
| Tiger | Hedge fund | 44 | 8 | -29.9 | -31.7 | -6.1 | 16 | -19.6 | -21.3 |
| Appaloosa | Hedge fund | 22 | 9 | -32.9 | -34.7 | -9.7 | 13 | 12.9 | +11.2 |

- Some buy baskets did well (Baupost, Akre, Himalaya, Point72, Renaissance),
  while others did badly (Appaloosa, Tiger, Thiel, Coatue, Dalal) in the same
  quarter. Their sell baskets were often also weak, but not always: Appaloosa
  and Akre sold holdings that then outperformed. There is no consistent
  "buy the buy basket, avoid the sell basket" spread in this one quarter.
- Full per-manager rows are in `scratch/worker_investor_signal/manager_outcomes.csv`.
  Every disclosed equity holding's outcome and every manager trade are in the
  other worker's investor-trade outcome report; this worker only tests whether
  investor signals improve safe-buy timing.

## 6. Current snapshot: examples and current buy-zone names

Current snapshot table is in `scratch/worker_investor_signal/current_snapshot_signals.csv`
and the overlay table in `buyzone_overlay.csv`. Signals on the eight example
names:

| Ticker | Buy zone? | Price | Safe buy | 13F holders | Active (non-multi) buys | Active sells | Value buys | New positions | Calls bought | Puts bought | Investor read |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| BBY | Yes | 92.65 | 95.10 | 6 | 0 | 0 | 0 | 0 | 1 | 1 | NO SIGNAL. All holders are large/index or multi-strat. Renaissance -43%, Millennium -89%, Citadel -13%, State Street -1%; only BlackRock/Fidelity add tiny amounts. |
| HRB | Yes | 48.21 | 71.42 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | NO DATA / NO SIGNAL. No tracked 13F holder. |
| PRDO | Yes | 27.77 | 42.07 | 6 | 0 | 0 | 0 | 0 | 0 | 0 | NO SIGNAL. Millennium/Citadel add, but Renaissance -4.7% and Fidelity -0.7%; only large/multi holders. |
| SAIC | Yes | 147.86 | 180.41 | 8 | 0 | 0 | 0 | 2 | 1 | 0 | NO CLEAN SIGNAL. Point72/Citadel new and Bridgewater +8%, but Renaissance -37%, Fidelity -90%, Millennium -85%. |
| BRC | Yes | 78.22 | 91.73 | 6 | 0 | 0 | 0 | 1 | 1 | 1 | NO SIGNAL. Millennium new tiny; Renaissance, Fidelity, BlackRock, State Street all sell; a put was bought. |
| UNH | Yes | 350.35 | 365.81 | 11 | 0 | 2 | 0 | 0 | 2 | 2 | NO SIGNAL / AVOID TILT. Dodge & Cox (Value) -12.6%; Millennium, Point72, Soros sell; `active_sell_only`. Renaissance +507% is a multi-strat add. |
| EVR | Yes | 279.25 | 295.54 | 8 | 0 | 0 | 0 | 1 | 1 | 0 | WEAK/NO CLEAN SIGNAL. Point72 +15%, Millennium +92%, Bridgewater +91%, Citadel new — but all multi-strat/hedge, no Value buyer; call bought and no put. |
| MLI | Yes | 52.67 | 53.94 | 7 | 0 | 0 | 0 | 1 | 1 | 1 | BROAD FLOW, NOT CONVICTION. Bridgewater +174%, Millennium +1493%, BlackRock +96%, Fidelity +20%, State Street +96%, Renaissance +32%; no active non-multi/value buyer; put bought. |

Whole-market `IN BUY ZONE` overlay (18 names):

- `active_buy_clean`: **0 names**.
- `value_buy_clean`: **0 names**.
- `active_buy_any`: only **ACN** (which also has one active seller and 3 puts
  bought, so it fails the clean version).
- `active_sell_only`: ADBE, UNH.
- `call_buy_no_put`: LOPE, SAIC, EVR.
- `any_new_all`: FCFS, SAIC, EVR, BRC, MLI.
- No tracked holders at all: HRB, MCY.
- Latest saved scan's 4 buy-zone names (UNH, EVR, BRC, MLI): `active_buy_clean`
  0, `value_buy_any` 0, `call_buy_no_put` EVR only, `any_new_all` EVR/BRC/MLI.

This is the practical result for the user: a selective investor-confirmation
layer would have said **NO SAFE BUY** for every current buy-zone name under the
cleanest test. That is not proof those names are bad; it means 13F data gives
little support at today's prices and the rule is allowed to stay empty.

## 7. Suggested use in a safe-buy method (research suggestion only)

1. Do **not** make 13F buying a hard requirement for a safe buy. Do not change
   the frozen score, status, rank, or decisions file from this work.
2. If an investor overlay is added later, make its default **NO SIGNAL** and
   show:
   - **Clean investor buy**: `active_buy_clean` only (active non-multi buy, no
     active non-multi sell, no tracked puts bought).
   - **Mixed / no signal**: large/index or multi-strategy flow only, or active
     sellers present, or no tracked holder.
   - **Caution**: active sells only; never treat large-firm or multi-strat
     buying alone as conviction.
3. Show the **45-day filing lag** and "Q3 2026 report date" next to it. A 13F
   buy is not a live trade signal.
4. Require the rule to return **NO SAFE BUY / NO SIGNAL** when there is no clean
   evidence. Do not lower the bar just to fill a table.
5. Best use today: a small confidence note beside the refined safe buy, not a
   price adjustment. If a name is already in a refined safe-buy zone, clean
   investor support can raise confidence; absence of it is not a sell signal.

## 8. What is still missing before trusting any investor signal

- Historical 13F snapshots for at least 8-12 quarters are needed. The cache holds
  only the current portfolio file per manager; SEC filing metadata lists older
  filings but they are not downloaded. Fetch and store them in future quarters
  before testing again.
- Manager skill needs multi-year forward returns after filing dates, with the
  45-day lag and delisting returns; `data/investor_forward.csv` has only 2 scan
  days and zero finished picks.
- This test used one broad market decline (median stock -12% qend to latest);
  results could reverse in a rally. Test across up and down markets.
- 13F data cannot see shorts, intra-quarter trades, cost basis, or fund flows.
  Treat it as a low-frequency, lagged hint only.

## 9. Files written

- `reports/buyzone_research/worker_investor_signal.md` (this report)
- `scratch/worker_investor_signal/analyze.py` (reproducible analysis)
- `scratch/worker_investor_signal/candidate_results.csv` (all 22 signals)
- `scratch/worker_investor_signal/candidate_matrix.csv.gz` (per-ticker features/returns)
- `scratch/worker_investor_signal/manager_outcomes.csv`
- `scratch/worker_investor_signal/current_snapshot_signals.csv`
- `scratch/worker_investor_signal/buyzone_overlay.csv`
- `scratch/worker_investor_signal/cap_tier_baseline.csv`
- `scratch/worker_investor_signal/summary.json`
- `scratch/worker_investor_signal/run.log`
