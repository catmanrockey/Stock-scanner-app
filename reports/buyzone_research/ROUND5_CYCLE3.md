# Round-five, cycle 3 — brief

Date: 2026-12-29. Research only. Read `ROUND5_BRIEF.md`, `ROUND5_CYCLE2.md`,
`WHAT_WE_TRIED.md`, the cycle-1/2 worker reports and `gemini_round5_ideas.md`
first. Do not change frozen score, ranks, buy-zone rule, alerts,
`reports/decisions.md`, app files, production data or another worker's files.

## Where we are after 70 ideas (cycles 1-2)

- Cycle 1 (4 workers, 40 ideas): 0 strict, 0 promising. Long 13F history was
  fetched for 22 investors (2013-06-30..2026-09-30); Buffett/Munger examples
  and trade stats are in `worker_round5_investors.md`.
- Cycle 2 (3 workers, 30 ideas): 0 strict, 0 promising.
  - `worker_round5_entry_zone.md`: 0 good. E05 `active_holder_below_cost`
    annual all +6.73 pp (t 1.27, halves +5.22/+8.55, worst -15.12, beat
    44.7%) but mid -20.01 pp (n=2) and quarterly result is driven by
    2023-2024. E01 +3.34 pp all with half1 negative. No buy-zone rule.
  - `worker_round5_playbooks.md`: 0 good. 10 famous investor playbooks
    (Buffett, Munger, Lynch, Greenblatt, Schloss, Neff, Minervini, O'Neil,
    Klarman, Marks) failed in large and mid; P10 Marks was exploratory in
    small only (negative large).
  - `worker_round5_frozen_timing.md`: 0 good but one new lead.
    **R09 `frozen_off10`** = frozen top quintile (bm + gpa + accruals +
    Ohlson O, equal weight, top 20% within date) + price at least **10% below
    its 52-week high** (no 200-DMA filter), large caps 2010-2025:
    +6.17 pp/year mean winsorised excess vs universe, t 2.07, halves
    +7.95 / +4.40, worst year -8.49 pp, beat-universe 51.2%, 10/16 positive
    years, 23.8 names/yr, CAGR 19.3% vs frozen 17.0% and universe 14.3%,
    turnover 77%/yr, cost ~0.15 pp/yr at 10 bp/side. **Fails** mid caps
    (+1.95, half1 -1.70, beat 43.9%, CAGR 13.3 vs frozen 13.1) and small
    (+2.98, half1 +0.42, beat 46.7%), Bonferroni p 0.57 across 30 tests, and
    every strict condition. R02 `frozen_off15` large +6.36 pp (t 1.95, halves
    +8.57/+4.15, worst -15.84, beat 52.0%) also fails mid/small and
    Bonferroni. Adding above 200-DMA to the frozen mix hurt everywhere
    (R01 -0.27 / -3.23 / -2.65). Staged entry R05 large +9.26 pp but worst
    -20.9 and mid fails. Weak-breadth gate only fired 2/16 years (cash drag).
- Best broad exploratory rule remains round 3's `off-high >=15% & above
  200DMA`: +4.63 pp all-universe monthly Nov cohort, t 2.79, worst -6.31,
  Bonferroni p 0.06, beat-universe 46.5%. Not proven.

## Cycle-3 goal

Try to turn the frozen-mix + off-high lead into a rule that works in both
large and mid caps, or find a new buy-zone rule on top of the frozen quality
universe. Pre-register exactly 10 ideas before looking at results. Use the
same strict/promising bar as cycles 1-2; state all failures. Count every test
in Bonferroni. No lookahead; missing data fails closed; zero names allowed.
Do not repeat the 10 cycle-2 frozen rules (R01-R10) as the same rules; the
new worker must state the exact difference. Use `/tmp/venv/bin/python`.

## Worker: frozen_refine

Owns `scratch/worker_round5_frozen_refine/` and
`reports/buyzone_research/worker_round5_frozen_refine.md`.

Pre-register 10 refinements of the cycle-2 lead on the frozen top quintile
within the large, mid and small annual panels (`data/panel.csv`,
`panel_mid.csv`, `panel_sp600.csv`, merged with price features from
`scratch/worker_validation/panel_price_features.csv.gz`; `tools/safe_buy_eval.py`
`evaluate_mask`, run `--check` first). Suggested exact 10 (fix thresholds
before results):
1. frozen + off >= 8%
2. frozen + off >= 12%
3. frozen + off >= 10% AND positive 12-1 momentum (`px_mom12_1 > 0`)
4. frozen + off >= 10% AND low volatility (`vol_1y` <= same-year median or
   <= 40%, state one)
5. frozen + off >= 10% AND price above 200-DMA
6. frozen + off >= 10% AND 50DMA > 200DMA
7. frozen + off >= 10% AND price at least 5% above 200-DMA? or within 10% of
   the 200-DMA from above (choose one, state exact)
8. frozen + off >= 10% AND valuation support (`bm` same-year percentile >= 0.50
   or `ey > 0`, state one)
9. frozen + off >= 10% AND `off <= 30%` (cap very deep dips; or deep dip
   excluded)
10. frozen + off >= 10% with a monthly overlapping 12-month cohort schedule
    (month-end decisions, test with cohort-level t / Newey-West; if too
    complex, use quarterly cohorts and state it).

For every idea report: n, names/active year, active years, mean winsorised
yearly excess vs same-year universe, t, train <=2017 vs test >=2018 halves,
worst year, beat-universe %, CAGR vs frozen baseline vs universe, turnover and
10-20 bp cost drag, strict pass / exploratory / promising / fail and failure
reasons. Check price-derived 12m returns as a robustness check for any rule
that looks good. Report any rule that works in both large and mid; otherwise
say clearly none is good and give the next best thing. Snapshot note optional:
which of SWK/SPOK/ECPG/BBY/18 IN BUY ZONE names would enter under the surviving
rule (descriptive only, not a buy signal; note frozen mix inputs may be missing
in scan fields).
