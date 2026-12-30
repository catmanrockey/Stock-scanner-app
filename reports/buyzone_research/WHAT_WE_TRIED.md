# What we already tried — read this before any new buy-zone work

Last updated: 2026-12-29. This file is the shared memory for round-three
workers. Read it fully. Do not repeat a test that is already here unless you
have a clearly new test design, new data, or a new combination.

## Hard constraints (unchanged)

- Do **not** change the frozen score, weights, ranks, bucket, buy-zone rule,
  alerts, `reports/decisions.md`, or the frozen record.
- Research only. New outputs go under `scratch/worker_round3_*` and
  `reports/buyzone_research/worker_round3_*.md`.
- Do not edit production code or another worker's files. The one exception is
  the worker assigned to data fixes.
- A safe-buy rule must be allowed to output **NO SAFE BUY** or **WAIT**. Do not
  lower a threshold just to fill a table. Never raise the frozen safe buy.
- Missing data must fail closed. Never use future data (lookahead). Label
  in-sample / exploratory results as such.
- Never print or save API keys. Use saved local data by default; avoid paid
  APIs and keep any SEC network calls small and polite.
- Plain English in reports. State what was tested, sample sizes, dates,
  results, failure reasons, and limits.

## Current example (the user's main complaint)

Best Buy (BBY): price $92.65, frozen safe $95.10, fair value $121.92,
analyst target $99.95, 52W high $107.54. Frozen safe is only 11.6% below the
52W high. 85% of high = $91.41; analyst-target ceiling = $77.96. BBY should
show **NO SAFE BUY** under a stricter check. Eight example names used in prior
reports: BBY, HRB, PRDO, SAIC, BRC, UNH, EVR, MLI.

## Data we have (saved, offline)

- `data/panel.csv`: large-cap annual July rows, 6,824 rows, 664 tickers,
  2010-2025, 1-year forward return `fwd`, fundamentals and quality fields.
  **Not strict point-in-time**; restatements can leak.
- `data/panel_mid.csv`: 2,700 rows, 472 tickers, 2012-2025.
- `data/panel_sp600.csv`: 3,246 rows, 420 tickers, 2011-2025 (rebuilt 2026-12-29).
- Panel fields: fwd, fscore, accruals, gpa, ey, bm, ohlson, sy, peg, mom,
  prox (price/52W high proxy), vol, roa, mom12_1, rev1m, max_ret,
  asset_growth, noa, shares_chg, cfo_a, fcf_a, roic, gp_margin, altman.
- Saved daily adjusted closes: `cache/daily_*.csv` and `cache/tiingo2_*.csv`
  (close only, no volume/open/high/low), 1,738 tickers with >=260 rows.
- `scratch/worker_price/price_panel.parquet`: month-end panel 2010-01 to
  2025-11, 267,296 rows, 1,738 tickers, with close, 52W high, 200DMA, 50DMA,
  RSI14, 1Y vol, 12-1 momentum, 3/6/12-month forward returns.
- `scratch/worker_validation/panel_price_features.csv.gz`: daily price
  features merged to each annual panel row (off_high_52, px_vs_200, vol_1y,
  px_mom12_1, rsi14, ret_1m, ret_3m, fwd_3m/6m/12m).
- `data/short_interest.csv.gz`: 1.85M rows, 2017-12-29 to 2026-11-30.
- `data/insider_monthly.csv.gz`: 320k rows, 2006-01 to 2026-09.
- `data/whole_market_scan.csv.gz`: current snapshot (merged 2026-12-29 from
  a wide list of 6,629), 6,540 rows, 356 safe-buy rows, 18 `IN BUY ZONE`.
  One date, no forward return.
- `data/wide_screen.csv`: 6,629 rows rebuilt 2026-12-29 with current facts.
- `data/wide_prices.parquet`: 2024-11-19 to 2026-12-15, too short for a cycle
  test but usable for a recent cross-check.
- `data/smart_money.json`, `data/smart_money_overlap.csv.gz`: Q3 2026 13F
  overlap for 30 managers; only one quarter in production data.
- `data/investor_13f_history_long.csv.gz` (added 2026-12-29): long 13F stock
  history, 22 investors, 54 quarter-ends 2013-06-30 to 2026-09-30, 56,800
  rows (option rows removed; 57,772 mapped rows with options). See
  `data/investor_13f_history_long_README.md` for columns and limits.
- `data/news_archive.csv.gz`: 3,880 rows for 60 tickers (2-week archive, no
  long history).
- `data/insider_forward.csv`, `data/investor_forward.csv`: short forward
  records, zero finished picks at last check.
- `scratch/worker_composite/common_panel.csv.gz`: 12,789 annual rows,
  1,327 tickers, 2010-2025, merged fundamentals + price features + short
  interest + insider features.
- Shared harness: `tools/safe_buy_eval.py` with `evaluate_mask`, `--check`,
  `--run`. Strict protocol requires >=5 names/active year, active >=60% of
  years, positive winsorised yearly excess, positive halves, shuffle
  p<=0.10, Bonferroni p<=0.05, worst year not worse than -15 pp, and
  beat-universe >50%.

## Research already done (reports under `reports/buyzone_research/`)

### Wave 1 — fundamental (`worker_fundamental.md`, 18 candidates)

Tested: EY floor 8/10/12%, EY 12% + quality, book yield >=0.50, FCF/assets
>=6%, shareholder yield >=4%, Graham margin of safety, ROIC-adjusted EY,
risk-adjusted value (Altman/Ohlson/accruals/F-Score), 3-year normalized EY,
3-year normalized FCF, PEG <=0.80, EY + 15-20% off 52W high, Graham + off-high,
quality-defensive EY8, EY8 cap 20 + quality + off-high.

Result: **no proven rule.** Best broad candidate `ey10_below_high15` (EY>=10%,
ROA>0, price >=15% below high): raw pooled edge +13.8/+13.1/+9.3 pp, but
after fair year adjustment only about +3.5/+2.2/+1.0 pp yearly spread, t
1.2/0.8/0.5. FCF, shareholder yield, normalized earnings/FCF, PEG, Graham,
quality-defensive and ROIC-adjusted variants failed or were unstable. The one
consistent idea is the **near-high veto** (15-20% below 52W high).
`ey8_below_high20` had the highest pooled edge but mid second half negative.
Verdict: exploratory only. `Price*EY/10` is a max-price-at-10%-yield test,
not a lower limit; never show a number beside NO SAFE BUY.

### Wave 1 — price/technical (`worker_price.md`, 24 methods)

Month-end price panel, 2010-2025, close only. Tested: 90/85/80/75/70% of 52W
high, 90/85% of 200DMA, 80/70% of highest saved close, volatility-scaled cap,
vol-scaled + above 200DMA, 15/20% off high + above 200DMA, off-high + positive
12-1 momentum, off-high + RSI40, golden cross (50DMA>200DMA), low rebound
(110% of 52W low), market 10-month average filter, min(85% high, 95% 200DMA),
low-vol + above 200DMA, and 52W-low distance check.

Result: price cap alone is weak. Best-looking `high85_trend200_mom` (15% off
high + above 200DMA + positive 12-1 mom) raw 12m excess +6.1 pp, November
cohort +4.3 pp, t 1.2; `high80_trend200` +5.2 pp, t 1.65; `vol_scaled_trend`
+6.9 pp, t 1.78 but only ~11 signals/month. All 24 are candidates, not proven.
The `high85_trend200_mom` snapshot has mixed dates (prices mostly 2026-12-11
vs scan 2026-12-28) — stale, not lookahead. Cap must always be
`min(frozen safe, cap, ...)`, never raise frozen safe.

### Wave 1 — events/news/investor/insider/short (`worker_news.md`, 15 signals)

Historical signals tested: high days-to-cover (large -2.82 pp yearly,
t -2.96; mid -1.68; small -1.39), short-interest drop >=20% (large +5.91 pp,
t 2.79; mid +4.82; small +7.14), low DTC (positive all), cluster insider buy
(6m, $250k+: +3.7/+3.1/+6.5 pp, t<2), buyback proxy (shares bottom fifth:
+1.9/+3.7/+1.1 pp). Simple insider buy/sell signals were weak/inconsistent.
Short data only starts 2018, so no pre-2018 half.

Snapshot-only fields: analyst-target ceiling (BBY $77.96), fresh 10-Q warning
(<=365 days; 2 buy-zone rows: UHS, MLI), high-severity 8-K items (0 buy-zone
rows), 8-K Item 5.02 too common, earnings within 7/14/21 days (UNH 18 days).
No historical news archive or labelled sentiment; cannot backtest news/AI
text as a rule. 10-Q Inflection dates are missing/stale for many rows.

### Wave 1 — investor/13F (`worker_investor_trades.md`, `worker_investor_signal.md`, `worker_investor_deep.md`)

30 managers/firms, 170 filings, six quarter-ends 2025-06-30 to 2026-09-30,
five trade periods, 109,932 stock trades (82,874 >= $1M), 44,327 options.
Six-month buys did not beat sells or the market (buy-minus-sell -0.4% vs FF
market; manager mean -1.04%, t -1.31, median +0.11%; no persistence). Report
price = quarter-end value/shares, not cost basis; for sells it is prior-quarter
price; 4 late 13F-HR/A amendments; 3 rows no ticker. 22 investor signals on
Q3 2026 only: best descriptive `active_buy_clean` +16.0 pts quarter-end to
2026-12-15, but one quarter, sector-concentrated, top 5 names = 72% of
excess, fires on 0 of 18 buy-zone rows. High-conviction/consensus buying did
worse. Verdict: optional confirmation/veto note with default NO SIGNAL; not a
price setter. Data bug fixed? Check `action_stats` filing-date raw columns and
SELL reported price label; these are research-table caveats, not production.

### Wave 2 — validation harness (`worker_validation.md`, `tools/safe_buy_eval.py`)

15 calibration candidates, 300-shuffle within-year test, Bonferroni, halves,
worst year, drawdown, 3/6/12m horizons. **0 strict passes, 6 exploratory
passes.** Snapshot proxy fields are misnamed: FCF/EV used as EY proxy, ROIC
spread as ROIC proxy. Do not call snapshot results EY-based.

### Wave 2 — composites (`worker_composite.md`, 18 candidates on common panel)

Reference rules + 14 composites: EY10 + off15 + above200 (+mom), EY10 + off20
+ above200 (+mom), EY8 + quality (F>=5, accruals<=0.03, Altman>=1.8) + off15
+ above200, quality-value off15/off20 + trend + mom, EY10/off15/trend + low
DTC / short drop / not-high DTC / buyback / insider cluster, vol-scaled
variants. **0 strict passes.** Best exploratory `ey10_below15`; best selective
`C05_ey8_off15_quality_trend` positive both halves in all universes but only
1.4-2.7 names/year and Bonferroni p 0.66-1.00. Adding short/insider/buyback
made samples too thin or inconsistent. 72 threshold variants also tested; no
stable threshold across universes. Analyst ceiling is snapshot-only.

### Wave 2 — second search (`worker_round2.md`, 25 new candidates)

Tested: quality_trend_off20 (F>=6, ROIC>=8%, <=80% high, >200DMA),
short_drop_value_off15, ey10_off20_stable (3m return>0), ey8_off15_trend200,
ey8_off15_mom_pos, insider_net_buy_value_off15, book_fcf_off15_trend,
buyback_ey_off15, insider_cluster_value_off15, book_quality_off15_trend
(only strict pass, small caps only: +14.99 pp, n=96, t=3.47, worst -9.42;
negative mid -12.42, +2.40 large; fragile), ey8_off15_rsi40,
no_heavy_sell_ey_off15, altman_value_off15, value_low_dtc, ey_top_quintile,
low_accrual_ey_off15, roic_ey_off15, fcf_quality_off15, ey8_off15_fscore6,
staged_recovery_85_75 (first tranche at 85% high, add at 75%, only after 3m
gain and RSI>=45), graham_quality_off15, vol_scaled_cap_trend,
double_value_quality_off15, low_vol_ey_off15, deep_pullback_trend_value.
Result: one fragile pass in 81 candidate-universe tests; not proven. FCF,
Graham, low-vol, double-value, deep-pullback, low-DTC and most insider rules
did not beat the universe consistently. Staged recovery was only approximate
on snapshot.

### Wave 2 — robustness and audit (`worker_robustness.md`, `worker_audit.md`)

- Independent stress test: price leaders lose their edge after fair monthly
  winsorisation (+1.78%/+0.45%/+0.03%/-0.47% mean excess; median negative;
  40-44% beat universe). `ey10_below_high15` same-year edge +6.9/+5.8/+1.5 pp,
  yearly spread +3.5/+2.2/+1.0 pp, t 1.2/0.8/0.5; median below universe in
  mid/small. Short/insider signals only 2018+, fail correction.
- Audit fixes required before showing any candidate: cap must not raise frozen
  safe; fundamental price formula is not a lower limit and must be blank on
  rejection; composite metric labels mismatched; validation proxy names wrong;
  round-two Bonferroni count should include all searched rules/universes;
  investor median wording; mixed price dates.
- Evidence bar to change frozen rule: point-in-time fundamentals, delisted
  names, costs/turnover, two independent halves and more than one universe,
  >=8 names in most years, worst year >= -15 pp, multiple-testing p<=0.05
  counting every searched rule, safe buy never above frozen safe, and a
  pre-registered forward test.

### Other prior research files (read before duplicating)

- `reports/fair_value_research/` (247 files, incl. asset-class, REIT and
  financial backtests, method catalogs, ridge/ensemble experiments). Read
  `00_MASTER_REPORT.md` and `test_summary.md` before proposing another
  valuation model.
- `reports/institutional_scanners_2026.md`, `reports/accuracy_review.md`,
  `reports/gemini_improvement_ideas.md`.
- `scratch/buyzone_*.py`: earlier buy-zone probes (regimes, macro gates,
  debt/financial/survival gates, quarterly deterioration, formula backtests,
  trend gates, sell tests, SBC/Beneish, panel/snapshot results). Round-three
  workers must inspect `scratch/buyzone_*` headers/results before testing a
  similar idea.

## Clear gaps that are still open (fair game for round three)

1. **Path dependence / how stocks actually move up and down.** Prior tests
   use one-year snapshots or monthly signals. Nobody has studied:
   - drawdown and recovery base rates by depth, speed and trend;
   - time-series (absolute) momentum and moving-average slope vs only
     cross-sectional 12-1 momentum;
   - short-term mean reversion / overbought-oversold after a trend filter;
   - volatility clustering, vol-managed sizing and regime persistence;
   - return decomposition: how much cross-sectional return is explained by
     market beta, size, sector, value, quality, momentum, vol?
   - conditional behaviour after large up/down moves, gap/earnings drift
     (if dates exist), seasonality (month-of-year, turn-of-month).
2. **Algorithms that work together (ensemble architecture).** Prior "composites"
   are hard AND-gates. Nobody has tested:
   - rank-based multi-signal ensembles (z-score/percentile average or
     scorecard) with walk-forward train/test splits;
   - regularised models (ridge/logistic) trained only on past years and
     tested on later years, with costs;
   - signal agreement/voting layers (e.g. value + trend + risk + confirmation
     each vote, require k of n);
   - using value/frozen safe-buy for **what** to buy and separate
     trend/regime/risk algorithms for **when** and **how much**;
   - failure diagnosis: which signals work in which regimes and why.
3. **Regime context.** Market trend/volatility, sector strength, credit or
   rate proxies from saved data. Does the near-high/trend rule only work in
   certain markets? Walk-forward only.
4. **Risk/position layer.** Position sizing by volatility or conviction,
   staged entries, stop/trailing rules, rebalancing and turnover costs. The
   frozen rule is a buy zone, not a portfolio; prior workers did not test a
   complete buy/size/hold/sell algorithm.
5. **Out-of-sample honesty.** Prior tests are mostly in-sample on the same
   2010-2025 panels. New work should use pre-registered train/test splits
   (e.g. train <=2017, test >=2018, or rolling walk-forward) and count all
   tests tried.

## Do not repeat without a genuinely new angle

- Simple EY floor, book yield, FCF yield, Graham, PEG, normalized EY/FCF,
  shareholder yield on the annual panel.
- Simple 52W-high / 200DMA / RSI / vol-scaled caps alone or the same
  AND-combinations already in rounds 1-2.
- More 13F single-quarter signals; more single insider/short-interest gates.
- Snapshot-only analyst-target ceiling (known idea, no history to test).
- Any threshold tuned only to make a list look fuller.

## Round three — added 2026-12-29

Read these reports before doing round four:

- `worker_round3_path.md`: drawdown/recovery base rates, time-series
  momentum, relative strength, trend quality, short-term mean reversion,
  volatility clustering, seasonality, drawdown velocity. 0 strict passes in
  68 tests. Best timing filter remains `off-high >=15% and above 200DMA`
  (+4.63 pp, t 2.79, exploratory, 46.5% beat universe, Bonferroni p 0.06).
  Absolute momentum, low-vol, RSI, trend quality and velocity failed or were
  unstable. Relative strength looked strong (+8.30 pp) but thin.
- `worker_round3_ensemble.md`: rank scorecards, 3/3-4/4 voting, role
  separation, walk-forward ridge/logistic. 0 strict passes in 69 main tests.
  Top-decile equal-weight scorecard + off-high guard lost in large caps
  (net -4.51 pp). Ridge in small caps only: +23.5 gross / +22.8 net pp in
  2018-2025, dominated by 2020/2025, negative large/mid. 15%-off-high guard
  alone is not enough; costs 0.6-0.9 pp/year.
- `worker_round3_regime.md`: causal market context (factor trend/vol/drawdown,
  breadth, dispersion, sector dispersion). 0 strict passes in 27 tests.
  Regime overlays did not reliably improve value rule; `vol_normal` helped
  monthly price rule but failed annual value rule out of sample. Risk-off
  months had higher later returns (+28.8% vs +15.2%), so not a no-buy gate.
  Current snapshot: weak breadth (32.3% above 200DMA), 30.6% median off-high.
- `worker_round3_risk.md`: inverse-vol sizing (large CAGR 16.9->15.6%, vol
  19.5->16.0%, return/vol 0.87->0.97), 12% vol target risk control (10.3%
  CAGR/9.3% vol), staged entry mostly cash, hard 200DMA exit and 20% drawdown
  stop hurt, no rule beats large-cap baseline return. Mid/small differences
  <=0.5 pp are noise.
- `worker_round3_audit.md`: independent verification and corrections.
- `tools/buyzone_lab.py`: research-only layered stack combining frozen anchor,
  value/quality (EY>=8, ROE>0, F-score>=5), cap min(frozen, 85% high, analyst
  target x frozen margin), above 200DMA, inverse-vol weights capped 10%, and
  market note. It was run on the 18 buy-zone rows: 0 PASS, 10 WAIT below
  200DMA, 7 NO SAFE BUY above analyst-target safe, 1 near-high (BBY).
- `fixes_round3.md`: membership CIKs and biweekly refresh steps fixed.

Do not repeat these round-three tests without new data or a new design.

## Round four — added 2026-12-29

User question: stocks that pass a lot of tests, are in a dip, have good data
showing they are doing well, and have no bad news. Read these reports before
round five:

- `gemini_round4_ideas.md`: suggested independent checks (solvency, capital
  allocation, consensus), quality-dip, volatility-spike proxy for bad news,
  and a gate/forward-test log. Treat as ideas only.
- `worker_round4_passcount.md`: 15-check pass-count scorecard on 12,620 annual
  rows; 0 strict in 40 tests (19 exploratory). Pass count has near-zero rank
  correlation with next-year return; checks are too easy (11 of 15 pass >40% of
  rows). Best pooled exploratory `pc_top_decile_dip` +2.74 gross / +1.84 net
  pp (Bonferroni p 1.0); large caps flat/negative. Do not repeat pass-count
  thresholds on the same annual panel.
- `worker_round4_dip.md`: 10 'dip + good data' rules, 60 comparisons, 0 strict
  (7 exploratory, mid/small only). Good data does not work better in dips than
  near highs (negative interaction in all three sizes). `off15 + above200`
  remains as good as or better; R08 mid +12.67 pp full but +4.88 holdout.
- `worker_round4_news.md`: no saved news history with labels/forward returns;
  news archive (3,880 rows, 60 tickers, Jul-Dec 2026) is reading material only,
  not sentiment. Snapshot hard/caution flag rules defined; 0 strict in 39
  historical bad-news tests (4 exploratory rows: 3 combined small-cap clean
  variants plus 1 single-flag context row; Bonferroni p 1.0). Current buy zone: MCY clean, UHS/MLI hard WAIT.
- `tools/buyzone_scorecard.py`: research scorecard (13 snapshot checks, dip
  15-45%, good data >=5/6, hard/caution/clean news, price ceiling note) with
  `--check` and `--run`; writes `scorecard_buyzone.csv` and
  `scorecard_watchlist.csv`. No app change.
- `round4_summary.md`: snapshot results and open gaps. No new rule is proven;
  frozen rule stayed unchanged.

Do not repeat these round-four tests without new data or a new design.

## Round five — added 2026-12-29

User ask: study Buffett, Munger and other good investors' trades (what price
they bought; the stock price the year before and the year after), explain the
app and all prior work, use workers + Gemini, allow a buy zone that does not
use the pass-count, and repeat cycles until a good rule is found. Reports:
`worker_round5_*.md`, summary `round5_summary.md`, all ideas in
`round5_all_ideas.csv` (90 ideas).

- **Long 13F history (new data):** fetched 22 investors, 1,041 filings, 54
  quarter-ends 2013-06-30..2026-09-30, 57,772 mapped stock rows (Berkshire,
  Daily Journal/Munger, Baupost, Himalaya, Dalal, Akre, Fundsmith, Fairfax,
  Harris/Oakmark, Dodge, Pershing, Appaloosa, Third Point, Icahn, Duquesne,
  Scion, Tiger, Soros, Coatue, Baillie, ARK, Thiel). Outputs are in
  `scratch/worker_round5_investors/` (`holdings_long.csv.gz`, `entries.csv.gz`,
  `examples_table.csv` with 63 concrete trades and price 1y before/after); raw
  XML in ignored `cache/smart_money/history_raw/`. 13F has NO cost basis or
  trade date; 17.5% of value unmapped on average. Do not overwrite
  `data/investor_*` from this scratch data without a decision.
- **What great investors did (descriptive):** 3,258 priced NEW buys: median
  9.9% off 52W high, 38.6% >=15% off high, 64.9% above 200-DMA, median prior
  year +14.5%, next year median +14.3%, median excess -1.9 pp, 47.4% beat
  market. Buffett 61 NEW: median 9.0% off high, 62.3% above 200-DMA, median
  excess -1.0 pp, 47.5% beat. Munger: only one NEW buy (BABA 2021 Q1 at
  reported $226.73, 28.5% off high, below 200-DMA; one year later about $102,
  -52%, -62.6 pp vs market). Near-high buys had the best beat rate (49.7%).
  Copying them did not beat the market.
- **90 ideas over 3 cycles, 0 promising, no working rule.** Only one
  single-universe strict pass appeared (investor R02: Value fund NEW/ADD +
  above 200-DMA, large panel only +4.1 pp, t 3.14) and it failed the broad
  price universe, current large tier, mid caps and price-derived returns.
- **Cycle 1 (40 ideas):** investor rules R01-R10, path rules R01-R10 (best
  R10 recent-high pullback +2.64 pp all, beat 45.5%), fundamental rules
  F01-F10 on the 10-25% off-high band (only F06 small exploratory), structure
  rules S01-S10 (limit/staged entries lose to cash drag; S04 outlier-driven).
- **Cycle 2 (30 ideas):** investor cost-basis rules E01-E10 (best E05
  >=3 active funds hold + price 5% below estimated cost + above 200-DMA:
  annual all +6.73 pp but mid -20 pp n=2, worst -15.1, beat 44.7%; Berkshire
  cost zone negative); investor playbooks P01-P10 (Buffett, Munger, Lynch,
  Greenblatt, Schloss, Neff, Minervini, O'Neil, Klarman, Marks; none good,
  P10 small-only exploratory, P05 thin); frozen-mix timing R01-R10: **R09
  frozen top quintile + >=10% off 52W high**, large +6.17 pp, t 2.07, halves
  +7.95/+4.40, worst -8.49, beat 51.2%, CAGR 19.3% vs frozen 17.0% and
  universe 14.3%; but mid +1.95 (half1 -1.70, beat 43.9%), small fail,
  Bonferroni 0.57. Adding above-200-DMA to frozen mix hurt all universes.
- **Cycle 3 (20 ideas):** frozen refinements F01-F10: best **F02 frozen top
  quintile + >=12% off high**, large +5.83 pp, t 2.27, halves +7.91/+3.75,
  worst -8.49, beat 51.7%, CAGR 19.1% vs frozen 17.0% and universe 14.3%;
  exploratory only, mid fails (+3.04, half1 -1.08, beat 44.2%). F10 monthly
  cohorts negative large/mid. Gemini's 10 fresh ideas G01-G10: G05 quarterly
  operating margin and G08 debt-service floor not testable with saved data;
  G02 short capitulation 0 names under stand-in; G03 cash-flow yield
  exploratory large only (labelled stand-in); others thin/mixed.
- **Best exploratory directions still standing:** round 3 `off-high >=15% &
  above 200-DMA` (+4.63 pp, t 2.79, worst -6.31, Bonferroni 0.06, beat 46.5%)
  and, new, frozen top quintile + >=10-12% off 52W high in **large caps only**
  (CAGR ~19.1-19.3% vs frozen 17.0%, fails mid/small and Bonferroni). Neither
  is proven. No app or frozen change; any use needs a pre-registered forward
  test.
- **Tracked long 13F history saved:** `data/investor_13f_history_long.csv.gz`
  now holds the 56,800 stock rows. The 63 study examples stay in
  `scratch/worker_round5_investors/examples_table.csv`.
- **Dated forward test started 2026-12-29:** `tools/buyzone_forward_test.py`,
  with the report in `reports/buyzone_research/buyzone_forward_test.md`. Rule
  fixed before any result: S&P 500 members active on the date (the same
  large-panel universe as the research), frozen four-signal mix top quintile,
  price at least 12% below the 52W high, equal weight. First cohort has 37
  picks from 252 scored names (503 active members, 502 in scan, 51 in top
  quintile). No horizon is finished: first 3-month read 2027-03-29, 12-month
  2027-12-29. Twelve-month verdict needs at least 6 finished dated cohorts
  (earliest 2028-05 if one cohort per month). Not proven; no app change.
- **Do not repeat without a new sample/data:** the 90 round-five rules, the
  long 13F follower/cost-basis rules, the 10 investor playbooks, the frozen
  top-quintile timing overlays, and the Gemini cycle-3 ideas. Also do not
  re-run pass-count or 10-25% off-high fundamental rules.
