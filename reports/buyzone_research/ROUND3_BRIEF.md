# Round-three buy-zone research brief — 2026-12-29

Read `WHAT_WE_TRIED.md` in full first. It lists every method family already
tested and the limits of the saved data. Then read `gemini_round3_ideas.md`
(ideas from Gemini 3.1 Flash-Lite). Inspect `scratch/buyzone_*` and
`reports/fair_value_research/00_MASTER_REPORT.md` before testing a similar
idea.

## Shared rules

- Research only. Do not change the frozen score, weights, ranks, bucket,
  buy-zone rule, alerts, `reports/decisions.md`, app files, or existing
  reports. Only the assigned fix worker may edit production data/tools.
- Each worker owns only its own `scratch/worker_round3_<name>/` folder and
  `reports/buyzone_research/worker_round3_<name>.md`. Do not touch another
  worker's files.
- Use `/tmp/venv/bin/python` (pandas, numpy, pyarrow, requests installed).
- No paid APIs. Avoid network unless the task needs it; keep SEC calls small.
- Use only data known at the decision date. Missing data fails closed.
- Rules may return NO SAFE BUY / WAIT / zero names. Never raise the frozen
  safe buy; any cap uses `min(frozen safe, ...)`.
- Pre-register the main tests before looking at results. Use a train/test
  split (for example train <= 2017, test >= 2018) and report every test tried.
  Do not tune thresholds on the test period.
- Use the shared harness `tools/safe_buy_eval.py:evaluate_mask` where it fits
  (run `--check` first). It uses winsorised yearly excess vs the same-year
  universe, halves, worst year, drawdown, shuffle and Bonferroni p.
- Reports must be plain English with: bottom line, exact rules/formulas, data
  and dates, sample sizes, result tables, failure reasons, limits, what would
  be needed to prove it, and file paths. Label all findings exploratory unless
  they meet the strict evidence bar in `WHAT_WE_TRIED.md`.
- Do not call anything proven or give investment advice.

## Workers and ownership

1. **path** — `scratch/worker_round3_path/`,
   `reports/buyzone_research/worker_round3_path.md`.
   How stocks move up and down: drawdown/recovery base rates and velocity,
   time-series momentum, relative strength vs universe, trend quality
   (momentum vs volatility), short-term mean reversion, volatility clustering,
   seasonality. New angles only.

2. **ensemble** — `scratch/worker_round3_ensemble/`,
   `reports/buyzone_research/worker_round3_ensemble.md`.
   Rank/score ensembles and walk-forward models that combine separate
   algorithms (value, quality, trend, risk, confirmation) without collapsing
   into one thin AND-gate. Compare to best single rules and frozen-mix
   baseline. Include turnover/cost sanity check.

3. **regime** — `scratch/worker_round3_regime/`,
   `reports/buyzone_research/worker_round3_regime.md`.
   Market context: trend/vol regimes, % above 200DMA, dispersion, drawdown,
   sector strength. Does each leading rule work only in some regimes? Test
   regime-gated versions walk-forward. Design a research-only market-context
   indicator for the app.

4. **risk** — `scratch/worker_round3_risk/`,
   `reports/buyzone_research/worker_round3_risk.md`.
   Complete buy/size/hold/sell layer that works with the frozen buy zone:
   volatility/conviction position sizing, staged entry, trailing stops, exit
   and rebalance rules, turnover and costs. Portfolio-level outcomes on saved
   data with clear proxy labels.

5. **fix** — data/tool fixes only. Owns the allowed files named in its task:
   S&P 400/600 membership CIKs, scheduled refresh gaps, XOM scan row/universe
   count check. Report: `reports/buyzone_research/fixes_round3.md`.
