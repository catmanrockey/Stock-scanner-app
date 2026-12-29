# Deep review: big-investor trades and selective safe-buy rules

Date: 2026-12-29. Research only. No production code, frozen rule,
`reports/decisions.md`, score, rank, alert, or existing report was changed.

## 1. Bottom line

- The saved evidence covers **30 managers/firms, 170 13F filings, six
  quarter-end dates (2025-06-30 to 2026-09-30), and five quarter-to-quarter
  trade periods**. It has **109,932 stock trades** and **44,327 option rows**.
  **82,874 stock trades** are at least $1 million.
- **There is no reliable evidence of persistent manager skill.** Among the
  **23 managers with at least 20 trades and a 6-month result**, **14 were
  positive and 9 negative**; the manager-equal-weight mean signed excess return
  vs the US market is **-1.04%**, median **+0.11%**, manager t-stat **-1.31**.
  Short-window leaders do not tend to stay leaders: 6-month manager signed
  excess correlations between periods are **+0.14, +0.05, and -0.21**.
- **Buys did not beat sells.** At 6 months vs the Fama-French US market:
  pooled buy excess **-0.84%**, sell excess **-0.47%**, buy-minus-sell excess
  **-0.37 points** (ticker-period cluster bootstrap 95% CI **-1.34 to +0.59**).
  In signed-skill terms (buys positive, sells negative when the stock falls),
  the buy-minus-sell spread is **-1.31 points** (CI **-3.27 to +0.31**).
  Both intervals include or sit below zero.
- **Some selling did avoid later losses, but the sample is short.** At 6 months
  SELL signed excess is **+2.57%** (n=2,694, t=2.94) and TRIM **+0.11%**
  (n=15,552, t=0.29); NEW is **+0.48%** (n=3,509, t=0.57) and ADD **-1.09%**
  (n=18,769, t=-3.03). Only three usable 6-month cohorts exist, so this is a
  warning note, not a proven rule.
- **Investor buying is a weak safe-buy filter, not a price setter.** Of the
  18 current whole-market `IN BUY ZONE` names, the clean active-buy rule fires
  on **0**. A simple price guard alone (at least 15% below the available high
  and above the 200-day average) fires on **4**: ACN, HRB, SAIC, UHS. **BBY is
  not in that group**: it is only **13.8%** below its 52-week high.
- **No investor-informed rule survived robustness in more than a tiny slice.**
  The best looking rule, `clean_buy_offhigh15_trend`, has 27 observations at
  3 months (**+14.38 points**, t=2.16) across only two periods, and 15 at
  6 months in one period. That is too thin to trust after testing many rules.
- **Audit found three reporting/data quirks that must be fixed before showing
  this in the app.** They are in section 2. The main conclusion above does not
  change after fixing them.

## 2. Audit of the trade outcome tables

Source tables audited: `scratch/worker_investor_trades/trades_stock.csv.gz`,
`trades_options.csv.gz`, `manager_stats.csv`, `action_stats.csv`, `raw/*.json`,
`coverage.csv`, and the sibling reports `worker_investor_trades.md` and
`worker_investor_signal.md`. Script: `scratch/worker_investor_deep/analyze_deep.py`.

### 2.1 What checked out

| Check | Result |
|---|---|
| Manager count / periods / actions | 30 / 5 trade periods / NEW, ADD, TRIM, SELL; no duplicate `(fund, ticker, period)` rows |
| Raw filing files | 170 JSON files; 472,012 raw rows; 178,366 mapped rows |
| Weighted unmapped value | **3.88%** (ETFs/trusts, foreign lines, unmatched names); non-common-stock value **0.19%** |
| Raw holding value vs table (6 samples: MTSI, CR, BEAM, VERA, IRM, RSG) | **6 of 6 exact** value and reported price matches |
| Independent split-adjusted returns vs table (MTSI, SNDK, GOSS, BEAM, RSG) | **5 of 5 exact** (difference 0.00 pp) |
| SNDK / GOSS anomalies | Real split-adjusted returns: SNDK +857.8% after an 8-for-1 split; GOSS -94.7% after a reverse split. Reported quarter-end prices are raw filing prices; return uses split-adjusted close |
| Manager >=20 trades, 6m | 23 managers, 14 positive / 9 negative, mean -1.04%, median +0.11%, t -1.31 (matches the saved manager table) |

### 2.2 Quirks and errors found

1. **`action_stats.csv` has wrong raw-return columns for the filing-date sample.**
   `action_stats()` always reads `ret_report_*` for `mean_raw_pct` and
   `median_raw_pct`, even for the `>= $1m filing` sample. The `excess` columns
   use the filing-date return correctly. For example, NEW 6-month filing raw
   mean should be **9.32%** (median **2.72%**), but the saved file shows
   **8.39%** (median **0.82%**). The report's filing-date conclusion uses the
   excess columns (+15.4% / +17.4% / +17.9%) and is unaffected. Fix:
   `ret_col = f"ret_report_{h}m" if base != "file" else f"ret_file_{h}m"`.
2. **For SELL rows, `reported_price_per_share` is the prior-quarter price.**
   The current filing has no shares left, so the code falls back to the prior
   value/shares. **3,774 of 5,322 SELL rows** differ by more than 5% from the
   report-date close (for example BBIO: $51.94 reported vs $76.49 close). Only
   **101 of 6,980 NEW rows** differ by more than 5%. In a UI, label the field
   **"Reported price / share (prior quarter for sells)"** or show a dash for
   SELL and TRIM entries with no current shares. The return is still measured
   from the current quarter-end close, which is correct for testing what
   happened after the manager sold.
3. **Four late amendment filings change the "filing date" window.**
   Pershing 2026-06-30 (+139 days), Coatue 2025-12-31 (+135), State Street
   2026-06-30 (+84), and Citadel 2026-06-30 (+64) are `13F-HR/A` amendments.
   Their filing-date returns start at the amendment date, not the original
   filing date. Four other 48-day lags are normal weekend/holiday deadlines
   (2025-12-31 due date fell on a Saturday and Presidents Day). Treat late
   amendment windows separately.
4. **Three stock rows have no ticker** (`NANO LABS LTD`: Citadel 2025-09-30,
   Citadel 2026-09-30, Renaissance 2026-09-30). They were excluded from ticker
   tests, not counted as zero.
5. **Sibling report typo:** `worker_investor_trades.md` says the median across
   the 23 managers is -0.2%; its own saved table gives **+0.11%**. The mean,
   positive count, and t-stat in the report are correct.
6. **13F limits still hold:** quarter-end snapshot, up to 45-day lag, no trade
   date, no cost basis, no shorts, no option strike/expiry/premium, and no
   option P&L. "Reported price" is value divided by shares, not purchase price.

## 3. Extended evidence and good/bad trades

### 3.1 Action outcomes (6 months, report date, >= $1m trades)

| Action | n | Mean excess vs FF market | Median excess | 10% trimmed signed mean | Winsorized signed mean | Signed hit % | t (signed) |
|---|---:|---:|---:|---:|---:|---:|---:|
| NEW (buy) | 3,509 | +0.48 | -6.56 | -5.81 | -0.42 | 40.4 | +0.57 |
| ADD (buy) | 18,769 | -1.09 | -8.23 | -6.91 | -2.05 | 38.8 | -3.03 |
| TRIM (sell) | 15,552 | -0.11 | -6.69 | +5.50 | +0.90 | 59.6 | +0.29 |
| SELL (sell) | 2,694 | -2.57 | -9.31 | +7.32 | +3.52 | 61.7 | +2.94 |

Reading: buys are not positive after removing skew; the median buy underperformed
the market. Sells modestly avoided later weakness, mostly in SELL. At 3 months,
ADD signed mean is **-0.72%** (t=-3.69), SELL signed **+1.38%** (t=2.76). At
12 months there is only one cohort (2025-09-30); NEW signed mean is **-6.21%**
(n=1,259) and SELL **+2.02%** (n=728), so that row is descriptive only.

### 3.2 Manager scorecard (23 managers with >=20 trades and a 6m result)

| Manager | Style | 6m trades | Mean signed excess % | Median % | Hit % | t |
|---|---|---:|---:|---:|---:|---:|
| David Tepper | Hedge fund | 107 | +4.41 | +4.07 | 57.0 | 0.81 |
| Stanley Druckenmiller | Hedge fund | 212 | +3.73 | +0.19 | 50.0 | 0.61 |
| Daniel Loeb | Hedge fund | 120 | +3.47 | +7.02 | 60.0 | 1.14 |
| ... middle omitted ... | | | | | | |
| George Soros | Hedge fund | 445 | -4.14 | -4.46 | 42.9 | -2.02 |
| Dodge & Cox | Value | 320 | -4.04 | -1.40 | 48.1 | -2.00 |
| BlackRock | Large firm | 2,641 | -3.29 | -4.77 | 44.8 | -3.40 |
| Chuck Akre | Value | 45 | -1.31 | +9.38 | 62.2 | -0.32 |
| Terry Smith | Value | 80 | -4.87 | +3.32 | 52.5 | -1.16 |
| Chase Coleman | Hedge fund | 74 | -7.25 | -7.50 | 44.6 | -1.35 |
| Prem Watsa | Value | 27 | -11.44 | -12.17 | 40.7 | -1.08 |

- **Average across managers -1.04%, median +0.11%, t -1.31.** The top handful
  are not statistically strong; small samples (Li Lu 7 trades, Icahn 18,
  Thiel 5) are not verdicts.
- **No persistence:** 6m signed-excess correlation between 2025-09-30 and
  2025-12-31 is +0.14; 2025-09-30 and 2026-03-31 is +0.05; 2025-12-31 and
  2026-03-31 is -0.21 (Spearman -0.37). Top-3 managers from the prior period
  average +27.4 / +16.9 / +16.9 points in the next period, but the full
  manager ranking does not hold and the sample is three periods.
- Full table: `scratch/worker_investor_deep/manager_scorecard.csv` and
  `manager_stats_extended.csv`. Best/worst trade per manager:
  `manager_best_worst_trades.csv`.

### 3.3 Good and bad trades (deduplicated by ticker-period)

The extremes are concentrated in a few events repeated across managers, so
they are not independent evidence.

- **Best buys (6m return):** SNDK +857.8% at 2025-12-31 (5 managers, $2.13B),
  AXTI +1,074% at 2025-09-30 (Citadel, $1.8m), MXL +634.5% at 2025-12-31,
  ICHR +509.2% at 2025-12-31 (State Street), UCTT +462.9% (3 managers).
- **Worst buys:** BTAIQ -96.3% at 2026-03-31 (Millennium), GETYQ -89.2%,
  GOSS -94.7% at 2025-12-31 (State Street, $28.9m), TENX -88.2%, CABO -87.9%,
  SION -86.9% (5 managers, $91.5m), MVIS -84.4%.
- **Best sells (stock fell after the sale):** GETYQ -89.2%, GOSS -94.7%
  (3 managers at 2025-12-31), CABO -87.9% (BlackRock/State Street), SOC -79.1%.
- **Worst sells (stock rose after the sale):** AGL +906.2% at 2026-03-31
  (BlackRock, Renaissance, State Street), SNDK +857.8% at 2025-12-31
  (Druckenmiller sold), MXL +634.5% at 2025-12-31 (Englander, Cohen).

## 4. Investor-informed selective safe-buy rules

### 4.1 Test design

- **Periods:** 2025-09-30, 2025-12-31, 2026-03-31, 2026-06-30, 2026-09-30.
- **Universe:** current whole-market corporations with saved prices, about
  5,058 to 5,170 per period. Returns use `data/wide_prices.parquet`, adjusted
  closes with obvious reverse-split jumps rebased; returns are winsorised at
  1%/99% per period and shown as **tier-adjusted excess** (Large/Mid/Small/
  Unknown, using the current whole-market Cap Tier as a static label).
- **Signal source:** `>= $1m` trades; active managers are Value, Hedge fund,
  and Growth styles excluding Citadel, Millennium, Point72, Renaissance, and
  Bridgewater (multi-strategy). Clean buy = at least one active buy, zero active
  sells, and zero tracked put buys. "Price guard" = at least **15%** below the
  available trailing 252-day high and above the 200-day average (wide prices
  start 2024-11-19, so the earliest period has about 10.5 months of history;
  call it the "available high", not a full 52-week high).
- **Horizons:** report-date 1, 3, 6 months and availability-date (period end +
  45 days) 3 and 6 months. Only 3–4 periods have 3m data and 2–3 periods have
  6m data; 6m has only 3 periods.
- Every rule can return **zero names**. There are 10 investor rules plus a
  price-guard-only control, tested at five horizons; read t-stats with that
  multiple-testing burden in mind.

### 4.2 Results (report-date returns, tier-adjusted excess in points)

| Rule | 3m n | 3m active periods | 3m excess | 3m t | 6m n | 6m active periods | 6m excess | 6m t |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `investor_clean_buy` | 399 | 4 | +0.53 | 0.38 | 307 | 3 | +3.65 | 1.40 |
| `clean_buy_offhigh15` | 159 | 3 | +1.98 | 0.74 | 121 | 2 | +8.14 | 1.55 |
| `clean_buy_offhigh15_trend` | 27 | 2 | +14.38 | 2.16 | 15 | 1 | +29.50 | 1.78 |
| `clean_buy_offhigh20_trend` | 20 | 2 | +16.49 | 2.16 | 10 | 1 | +17.50 | 1.75 |
| `value_buy_clean_offhigh15_trend` | 5 | 2 | +3.07 | 0.40 | 3 | 1 | -7.41 | -0.81 |
| `value_buy_any_offhigh15` | 212 | 3 | -1.80 | -0.97 | 135 | 2 | -9.57 | -3.24 |
| `clean_buy_after_weakness_offhigh15` | 105 | 3 | +0.82 | 0.23 | 92 | 2 | +5.46 | 0.98 |
| `clean_buy_lowvol_offhigh15` | 9 | 2 | +5.60 | 0.69 | 4 | 1 | +11.66 | 0.72 |
| `successful_manager_buy_offhigh15_trend` | 21 | 2 | -0.31 | -0.04 | 10 | 1 | +11.20 | 0.50 |
| `call_buy_no_put_offhigh15_trend` | 126 | 2 | +3.40 | 1.00 | 52 | 1 | +1.64 | 0.23 |
| `price_guard_only_offhigh15_trend` (control) | 1,413 | 4 | +2.36 | 2.24 | 698 | 3 | +2.20 | 1.06 |

- **The clean-trend rule is too thin.** It has only 27 three-month observations
  across two periods, with 22.5 of the 14.38 point mean coming from 2026-03-31
  alone (15 signals, +22.5), and only 15 six-month observations in one period.
  Its availability-date 3-month result is +1.86 (n=27), not +14.38. Do not
  promote it.
- **The broad price guard does as well or better with a real sample:** +2.36
  points at 3m (1,413 observations, 4 periods, t=2.24) but +2.20 at 6m (698,
  t=1.06) and negative at availability-date 6m (-4.56, n=699). That is also not
  a proven rule. Investor clean-buy adds no robust improvement over it.
- **Value-manager buying did not help:** `value_buy_any_offhigh15` is -9.57
  points at 6m (t=-3.24), with the 2025-12-31 period at -26.3 points.
- **No rule produces a reliable edge after multiple testing.** The table is
  useful as a screening idea, not as a validated replacement for the frozen
  rule. Full output: `rule_results.csv` and `rule_results_by_period.csv`.

### 4.3 Current snapshot: 18 whole-market `IN BUY ZONE` names

Using Q3 2026 13F overlap and current whole-market fields:

| Ticker | Price | 52W high | Off high | Above 200DMA | Clean active buy? | Price guard | Read |
|---|---:|---:|---:|:---:|:---:|:---:|---|
| BBY | 92.65 | 107.54 | 13.8% | Yes | No (all large/multi; a put bought) | No | User's example: frozen safe $95.10 is only 11.6% below high; stricter 15% guard says wait |
| HRB | 48.21 | 58.67 | 17.8% | Yes | No holder | Yes | Price guard only |
| PRDO | 27.77 | 38.50 | 27.9% | No | No clean | No | Below 200DMA |
| UNH | 350.35 | 461.62 | 24.1% | No | No (active sells, puts) | No | Active selling caution |
| SAIC | 147.86 | 176.57 | 16.3% | Yes | No clean (active sell, large sells) | Yes | Price guard only |
| EVR | 279.25 | 388.71 | 28.2% | No | No clean | No | Below 200DMA |
| BRC | 78.22 | 99.29 | 21.2% | No | No (sells and a put) | No | Below 200DMA / caution |
| MLI | 52.67 | 71.12 | 25.9% | No | No clean (put bought) | No | Below 200DMA |

- **Current clean-investor rule fires on 0 of 18 buy-zone names.** No tracked
  holder: HRB, MCY. Active sells: ADBE, UNH. Only ACN has an active buy but it
  also has an active sell and 3 puts bought, so it fails the clean version.
- **Whole current universe (5,440 corporations):** clean active buy 75;
  clean + 15% off high 42; clean + 15% off high + above 200DMA 11; value clean
  + 15% off high + trend 3; price guard only 659. This confirms that a selective
  rule can return zero or very few names. It does not prove returns.

## 5. Practical recommendation

1. **Keep 13F data as an optional, lagged confirmation/veto note, not a
   safe-buy price setter and not a hard requirement.** The evidence does not
   support "follow the big buyers" or "sell when they sell" as a standalone
   signal. The cleanest default is **NO SIGNAL** when there is no clean active
   buy or when there is active selling/a put purchase.
2. **If a safe-buy overlay is shown, make it explicitly research-only and
   selective.** A defensible current wording is:
   - *"Investor evidence: Clean active buy / Mixed or no clean signal / Active
     selling / No tracked holder."*
   - *"13F data is quarter-end, filed up to 45 days later, and shows no
     purchase price, cost basis, or shorts."*
   - Allow the result to say **NO SAFE BUY** or **WAIT**. Do not lower the bar
     to fill the table.
3. **Do not change the frozen score, status, ranks, alerts, or
   `reports/decisions.md` from this work.** There is not enough proven evidence.
4. **Fix the source tables before building a UI on them:** the filing-date raw
   columns in `action_stats.csv`; the SELL `reported_price_per_share` prior-
   quarter fallback; and the late-amendment filing-date windows. Add a
   `form`/`amendment` flag and `filed` date to any trade view.
5. **Keep collecting 13F quarters.** The saved analysis has only five trade
   periods and three usable 6-month cohorts. To judge skill or build a safe-buy
   rule later, store at least 8–12 quarters of point-in-time 13F holdings and
   keep delisted prices. The current `data/investor_forward.csv` has 230 picks
   from two scan days and **zero finished** 3/6/12-month picks.

## 6. Proposed user-facing display (no app edit made here)

**A. Investor scorecard** (Big Investor tab or a report):

| Field | Label / note |
|---|---|
| Manager / Firm | Name and style (Value, Hedge fund, Growth, Large firm) |
| Quarter range | e.g. "Q3 2025–Q3 2026 (5 trade periods)" |
| 6m trades | Count; show "Too few trades" under 20 |
| Buy / Sell calls | Signed hit rate: buys with positive excess + sells that avoided losses |
| Mean / median signed excess % | Versus S&P 500/Fama-French market; show median beside mean |
| Short-window label | "Positive in this 6m window (not proven)" / "Negative ..." / "Too few trades for a verdict" |
| Caveat | "13F quarter-end data; reported price is value ÷ shares, not purchase price; 3 usable 6m cohorts" |

**B. Good and bad trades** (deduplicated by ticker-period, with individual rows):

| Field | Label / note |
|---|---|
| Manager, firm, style | Plus action: New / Add / Trim / Sell |
| Ticker / Company | Only US-listed matched names; "unmatched" note for others |
| Period / Filed | Quarter end and actual filing date; badge "13F-HR/A" for amendments |
| Reported price / share | "Quarter-end value ÷ shares. Not purchase price. For sells, prior-quarter price." |
| Value $m | Current reported position (prior value for full sells) |
| 6m return / Market return / Excess | Split-adjusted; show sample size; do not call this profit |
| Good/bad badge | "Good call" or "Bad call" based on signed excess, with a note that extremes repeat across managers |

Show a separate **"Best and worst events"** table with `ticker`, `period`,
`managers`, `value $m`, `6m return`, and `excess`; keep the warning that SNDK,
GOSS, AGL, MXL and similar events repeat across many managers.

**C. On a safe-buy row** (research note only):

- `Investor evidence`: "Clean active buy" / "No clean signal" / "Active
  selling" / "No tracked holder".
- `Investor check`: "PASS" only when clean active buy; otherwise **"NO SIGNAL"**
  or **"CAUTION — ACTIVE SELLING"**. Show report quarter and "13F lag: up to
  45 days".
- `Reported price / share` for fund holdings: label as **"Reported price /
  share (quarter-end value ÷ shares, not what they paid)"**; for sells show
  "prior-quarter" or a dash.

## 7. Files written

All under `scratch/worker_investor_deep/` unless noted:

- `analyze_deep.py` — reproducible audit, extensions, rule tests, snapshot.
- `run.log`, `summary.json` — run output and key counts.
- Audit tables: `filing_lag.csv`, `late_filings.csv`,
  `raw_verification_sample.csv`, `return_verification_sample.csv`,
  `reported_price_vs_close_by_action.csv`, `audit_filing_action_stats.csv`.
- Extended tables: `manager_stats_extended.csv`, `manager_scorecard.csv`,
  `manager_best_worst_trades.csv`, `action_stats_extended.csv`,
  `buy_sell_spread_bootstrap.csv`, `manager_persistence.csv`,
  `manager_period_signed_3m.csv`, `manager_period_signed_6m.csv`.
- Good/bad events: `top_bad_buy_events.csv`, `top_good_buy_events.csv`,
  `top_bad_sell_events.csv`, `top_good_sell_events.csv`.
- Rule tests: `rule_results.csv`, `rule_results_by_period.csv`,
  `current_buy_zone_overlay.csv`, `current_examples_overlay.csv`,
  `current_universe_overlay.csv`.
- Report: `reports/buyzone_research/worker_investor_deep.md`.

No network calls were made for this deep review; all inputs were saved files.
The sibling worker's `scratch/worker_investor_trades/raw/` SEC filings and
`data/` files were read only. Nothing was committed.
