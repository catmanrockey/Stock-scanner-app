# Round-four buy-zone research brief — 2026-12-29

The user's exact question for round four: find **stocks that pass a lot of
tests**, are **in a dip**, have **good evidence in the data that they are doing
good**, and have **no bad news**.

Read `WHAT_WE_TRIED.md` in full first. It lists every method family already
tested and the limits of the saved data. Round three reports are listed at the
bottom of that file. Do not repeat round-three tests without new data or a new
design.

## Shared rules (same as round three)

- Research only. Do not change the frozen score, weights, ranks, bucket,
  buy-zone rule, alerts, `reports/decisions.md`, app files, or existing
  reports. No production data or tool edits in round four.
- Each worker owns only its own `scratch/worker_round4_<name>/` folder and
  `reports/buyzone_research/worker_round4_<name>.md`. Do not touch another
  worker's files.
- Use `/tmp/venv/bin/python` (pandas, numpy, pyarrow, requests installed).
- No paid APIs. Use saved data; avoid network unless the task needs it.
- Use only data known at the decision date. Missing data fails closed.
- Never raise the frozen safe buy; any cap uses `min(frozen safe, ...)`.
- Pre-register the main tests before looking at results. Use a train/test
  split (train <= 2017, test >= 2018) and report every test tried.
- Use the shared harness `tools/safe_buy_eval.py:evaluate_mask` where it fits
  (run `--check` first). Count every rule and universe in Bonferroni.
- Reports must be plain English: bottom line, exact rules, data and dates,
  sample sizes, result tables, failure reasons, limits, what would prove it,
  and file paths. Label findings exploratory unless they meet the strict bar.
- Do not call anything proven or give investment advice.

## Workers and ownership

1. **passcount** — `scratch/worker_round4_passcount/`,
   `reports/buyzone_research/worker_round4_passcount.md`.
   Test a "many checks" research scorecard: count how many independent checks
   a stock passes across value, quality, financial strength, dip/timing,
   confirmation and news-safety. Does a higher pass count predict higher
   12-month excess among dipped names? Is the count better than any single
   check? Use panels + price features (and short/insider where available).
   Include a pre-registered test of "pass >= N of M" with a neutral baseline.

2. **dip** — `scratch/worker_round4_dip/`,
   `reports/buyzone_research/worker_round4_dip.md`.
   Test "in a dip with good evidence they are doing good": combine dip depth
   and stability with fundamental improvement (growth, ROIC, F-score, accruals,
   investment) and confirmation. Test the exact interplay: does "good data"
   work better for dipped names than for near-high names? Find a dip definition
   that is more useful than the simple 15%-off-high guard. Report all tests and
   the honest result; empty / zero-name outcomes are allowed.

3. **news** — `scratch/worker_round4_news/`,
   `reports/buyzone_research/worker_round4_news.md`.
   Design and test a "no bad news" research check from saved data: 8-K red
   flags, 10-Q inflection, fresh filing warning, insider selling, short
   interest / days-to-cover spikes, accounting / Beneish flags, earnings date
   proximity, news archive. Test what can be tested historically (short,
   insider, accounting) and list what has no history (8-K flags, 10-Q, news).
   Produce a snapshot bad-news screen for current scan rows and check the 18
   `IN BUY ZONE` names and the 8 example names.

## Lead-owned work

- Gemini research call using `tools/gemini_research.py` (read `WHAT_WE_TRIED.md`
  first).
- Combine the worker results into one research scorecard tool
  (`tools/buyzone_scorecard.py`, research only, not wired into the app).
- Write `reports/buyzone_research/round4_summary.md` and update
  `WHAT_WE_TRIED.md`.
