# Round-five buy-zone research — summary

Date: 2026-12-29. Research only. The frozen score, weights, ranks, bucket,
buy-zone rule, alerts, `reports/decisions.md`, app files and production data
were not changed. Every rule here is research reading, not a buy signal.

## 1. What the user asked and what was done

The user asked to:

- study Warren Buffett, Charlie Munger and other good investors' trades: what
  price they bought, and what the stock price was the year before and the year
  after, using workers and Gemini, with everything already tried and the app
  explained to them;
- refine the buy zone, even if the new zone does not use the old "passing
  tests" count;
- research until each worker has 10 ideas, review all ideas together, and
  repeat if no idea is good.

What was done:

- Wrote `ROUND5_BRIEF.md`: it explains the app (Streamlit scanner, frozen
  four-signal method, frozen `IN BUY ZONE` / `Safe Buy`, research-only safe-buy
  layers, investor methods tab, the 18 buy-zone names, SWK/SPOK/ECPG and BBY),
  all prior work, the data and the new direction.
- Asked Gemini twice through `tools/gemini_research.py` (model
  `gemini-3.1-flash-lite`): once for the round-five worker plan and 10 ideas
  per worker, once after cycle 2 for 10 fresh cycle-3 ideas. Saved in
  `gemini_round5_ideas.md` and `gemini_round5_c3_ideas.md`. Gemini text is
  research input only, not evidence.
- Ran **9 workers in 3 cycles**, each producing exactly 10 pre-registered
  ideas: 4 in cycle 1 (investors, path, fundamentals, structure), 3 in cycle 2
  (entry_zone, playbooks, frozen_timing), 2 in cycle 3 (frozen_refine,
  gemini_zone). The Google runner restarted in the middle of cycle 2; the
  entry_zone worker was resumed and finished its report without redoing the
  tests.
- **90 pre-registered ideas in total** (about 320 rule-universe comparisons).
  All ideas and result rows are collected in `round5_all_ideas.csv` (110 rows:
  idea × main universe). **0 ideas meet the "promising" bar; only one
  single-universe strict pass appeared and it failed every robustness check.**

## 2. Great-investor trade study (new data this round)

Cycle 1 fetched long SEC 13F history (free, no key) for **22 investors**:
**1,041 filings, 54 quarter-ends from 2013-06-30 to 2026-09-30, 57,772 mapped
rows including option rows**. The **56,800 stock-only rows** are saved in
 tracked data as `data/investor_13f_history_long.csv.gz` (columns, limits and
provenance: `data/investor_13f_history_long_README.md`). Funds: Berkshire
(Buffett), Daily Journal (Munger), Baupost
(Klarman), Himalaya (Li Lu), Dalal Street (Pabrai), Akre, Fundsmith, Fairfax
(Watsa), Harris/Oakmark (Nygren), Dodge & Cox, Pershing (Ackman), Appaloosa
(Teeper), Third Point (Loeb), Icahn, Duquesne (Druckenmiller), Scion (Burry),
Tiger Global, Soros, Coatue, Baillie Gifford, ARK and Thiel. Limits: 6 Thiel
filings failed to parse; 17.5% of reported value on average did not map to a
ticker (worse in early years and for some funds), so this is good coverage,
not a complete census. Full method and the 63-example table are in
`worker_round5_investors.md` and
`scratch/worker_round5_investors/examples_table.csv`.

**Important 13F limit:** a 13F shows quarter-end holdings. It has **no trade
date and no cost basis**. "What price did they buy" can only be shown as the
reported price per share at quarter end (reported value / shares) and the
quarter-end close, compared with the split-adjusted price 1 year before and
1 year after the first reported quarter. It is not the price paid.

### What the trades show (descriptive)

| Group (priced NEW positions) | n | Median off 52W high | >=15% off high | Above 200-DMA | Median prior 1y | Median next 1y | Median excess vs market | Beat market |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| All investors | 3,258 | 9.9% | 38.6% | 64.9% | +14.5% | +14.3% | -1.9 pp | 47.4% |
| Value-style funds | 513 | 15.6% | 51.1% | 48.9% | +1.0% | +13.1% | -3.4 pp | 45.6% |
| Hedge/Growth funds | 2,745 | 9.1% | 36.3% | 67.9% | +17.3% | +14.6% | -1.6 pp | 47.7% |
| Buffett / Berkshire | 61 | 9.0% | 36.1% | 62.3% | +6.6% | +11.9% | -1.0 pp | 47.5% |

- Great investors mostly bought **near highs in an uptrend**, not deep dips:
  median NEW buy was only 9.9% off its 52-week high, 65% were above the
  200-day average, and the median prior year was +14.5%.
- Near-high buys (0-10% off high) had the best beat rate, 49.7%. The 10-20%
  off-high group was the weakest (42.6% beat). Deep dips (30%+ off high) had a
  higher mean next-year return but almost the same median and 47.7% beat.
- Below-200-DMA buys had a median excess of -4.7 pp and 43.8% beat, versus
  -0.6 pp and 49.3% for above-200-DMA buys.
- **Copying their buys did not beat the market in this sample.** The 10
  investor-based rules (value fund NEW/ADD, within 10% of entry, below entry,
  cluster buys, Buffett/Munger, top weight, hold-no-sell dip) were all rejected
  (see section 3).

### Selected concrete examples (reported price vs prices before and after)

All prices below are split-adjusted closes except `Reported price`, which is
the raw 13F quarter-end value per share. `1y before` and `1y after` are the
adjusted closes about one year earlier / later. Full 63 rows are in the CSV
and report.

| Investor | Stock | First reported | Reported price | Close at entry | 1y before | 1y after | Return 1y | Excess vs market | Off 52W high at entry | Trend |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| Buffett / Berkshire | Apple (AAPL) | 2016-03-31 | $108.99 | $24.62 | $27.60 | $33.14 | +34.6% | +15.3 pp | 16.6% | Below 200DMA |
| Buffett / Berkshire | Bank of America (BAC) | 2017-09-30 | $25.34 | $20.44 | $12.44 | $24.32 | +19.0% | +0.3 pp | 0.0% | Above 200DMA |
| Buffett / Berkshire | Occidental (OXY) | 2022-03-31 | $56.74 | $52.66 | $24.62 | $58.45 | +11.0% | +19.8 pp | 6.7% | Above 200DMA |
| Buffett / Berkshire | Exxon (XOM) | 2013-09-30 | $86.04 | $50.51 | $52.29 | $56.75 | +12.4% | -5.1 pp | 9.0% | Below 200DMA |
| Munger / Daily Journal | Alibaba (BABA) | 2021-03-31 | $226.73 | $213.36 | $183.02 | $102.39 | -52.0% | -62.6 pp | 28.5% | Below 200DMA |
| Li Lu / Himalaya | Bank of America (BAC) | 2020-03-31 | $21.23 | $18.03 | $22.88 | $33.68 | +86.8% | +22.1 pp | 40.0% | Below 200DMA |
| Klarman / Baupost | eBay (EBAY) | 2018-12-31 | $28.07 | $24.69 | $33.20 | $32.24 | +30.6% | +0.0 pp | 39.0% | Below 200DMA |
| Burry / Scion | Ovintiv (OVV) | 2021-06-30 | $31.47 | $27.69 | $8.21 | $39.58 | +42.9% | +58.2 pp | 4.0% | Above 200DMA |
| Watsa / Fairfax | CVS Health (CVS) | 2024-12-31 | $44.89 | $41.81 | $70.58 | $79.36 | +89.8% | +72.2 pp | 42.8% | Below 200DMA |
| Druckenmiller / Duquesne | Microsoft (MSFT) | 2023-03-31 | $288.30 | $279.95 | $296.48 | $415.66 | +48.5% | +18.6 pp | 8.0% | Above 200DMA |

- Munger's Daily Journal shows **only one NEW buy** in 2013-2026: Alibaba in
  2021 Q1. Two adds in 2021 also fell. His Wells Fargo, Bank of America and
  US Bancorp positions were already held at the first saved filing (2013).
- For SWK, SPOK and ECPG: **no tracked active/value fund held them** at
  2026-09-30; only large index/multi-strategy firms held them at 0.00-0.02%
  weight. So investor data gives no confirmation for the three names.

## 3. All 90 ideas — cycle results

Strict = `tools/safe_buy_eval.py` full gate. Promising = positive both halves
and beat-universe >50% in both large and mid caps, >=5 names per active year,
worst year >= -15 pp, positive CAGR vs frozen and universe, clear economic
reason. All results are in-sample and exploratory unless stated; the panels
are not strict point-in-time.

| Cycle | Worker | Report | Ideas | Main result |
|---|---|---|---:|---|
| 1 | investors | `worker_round5_investors.md` | 10 | 0 good. R02 (Value fund NEW/ADD + above 200-DMA) was strict in the large panel only (+4.1 pp, t 3.14) but failed the broad price universe (-0.2 pp), current large tier (-1.3 pp), mid caps (thin) and price-derived returns. Copying Buffett/Munger (R08) was negative. |
| 1 | path | `worker_round5_path.md` | 10 | 0 good; 8 exploratory rows. Best R10 `recent_high_pullback` (10-25% off high, above 200DMA, high in last 126 days): all +2.64 pp, t 1.56, halves +0.82/+4.45, worst -8.61, large +1.52, mid +2.87, beat 45.5%. R09 tight 5-15% base near high was negative in every universe. |
| 1 | fundamentals | `worker_round5_fundamentals.md` | 10 | 0 good. 10 rules on the 10-25% off-high + above-200DMA band; only F06 small-cap exploratory (+8.15 pp, worst -25.6, beat 49.5%). Band alone weak: large -1.42, mid +0.68, small +0.69 pp. |
| 1 | structure | `worker_round5_structure.md` | 10 | 0 good; 3 core exploratory rows. Limit/staged entries lost to immediate purchase because of cash drag (-6.9 to -12.8 pp); S04 zone hold driven by one 2011 name; S10 upper-half 52W band +1.26 pp core but beat 44.8%. |
| 2 | entry_zone | `worker_round5_entry_zone.md` | 10 | 0 good. E05 `active_holder_below_cost` annual all +6.73 pp (t 1.27, halves +5.22/+8.55, worst -15.12, beat 44.7%) but mid -20.01 pp (n=2); quarterly all +8.85 but driven by 2023-2024. E01 +3.34 all with half1 negative. Berkshire cost zone negative. |
| 2 | playbooks | `worker_round5_playbooks.md` | 10 | 0 good. Buffett, Munger, Lynch, Greenblatt, Schloss, Neff, Minervini, O'Neil, Klarman and Marks rules all failed in large and mid. P10 Marks was exploratory in small only (negative large); P05 Schloss was a thin-sample illusion (1-1.7 names/yr). |
| 2 | frozen_timing | `worker_round5_frozen_timing.md` | 10 | 0 good but one new lead: **R09 `frozen_off10`** = frozen top quintile + >=10% off 52W high (no trend filter). Large: +6.17 pp/yr, t 2.07, halves +7.95/+4.40, worst -8.49, beat 51.2%, 10/16 years positive, 23.8 names/yr, CAGR 19.3% vs frozen 17.0% and universe 14.3%, cost ~0.15 pp/yr. Fails mid (+1.95, half1 -1.70, beat 43.9%), small (+2.98, half1 +0.42), Bonferroni p 0.57. R02 off>=15% large +6.36 pp (t 1.95, worst -15.84, beat 52.0%) also fails mid/small. Adding above-200-DMA to the frozen mix hurt all universes. Staged entry large +9.26 pp but worst -20.9 and mid fails. |
| 3 | frozen_refine | `worker_round5_frozen_refine.md` | 10 | 0 good. **F02 `frozen_off12`** (frozen top quintile + >=12% off high) is the best lead: large +5.83 pp, t 2.27, halves +7.91/+3.75, worst -8.49, beat 51.69%, CAGR 19.11% vs frozen 16.99% and universe 14.33%, exploratory only; mid +3.04, half1 -1.08, beat 44.19% -> fails. F01 off>=8% large +5.39, mid fails. F06 large +10.83 but t 1.27, worst -18.19, beat 46.4%, mid -7.71 -> reject. F10 monthly cohorts negative large/mid. |
| 3 | gemini_zone | `worker_round5_gemini_zone.md` | 10 | 0 good. Tested Gemini's 10 fresh ideas: G05 (quarterly operating margin) and G08 (debt-service floor) are not testable with saved data; G02 short capitulation found 0 names under its stand-in; G03 cash-flow yield was exploratory in large only (a labelled stand-in: FCF/assets vs T-bill + 3%, not FCF/market cap vs 10Y + 3%); G01, G04, G06, G07, G09, G10 thin/mixed. |

### Collective review

- Of the 90 ideas, **0 are promising**. 23 idea-universe rows passed the
  exploratory harness flag, but all fail at least one core requirement (most
  often beat-universe <50%, negative half, negative mid caps, worst year below
  -15 pp, thin sample or Bonferroni).
- The only strict pass anywhere was investor **R02** in the large panel only;
  it did not survive the broad universe, the current large-cap tier, mid caps
  or price-derived returns.
- **Best current candidate (exploratory, large caps only):** frozen top
  quintile + **>=12% below the 52-week high** (F02) / >=10% (R09). It improves
  the frozen quality mix in large caps (CAGR 19.1% vs 17.0%) but does not work
  in mid or small caps and fails multiple-testing. Do not treat it as a rule.
- **Best broad exploratory remains** round 3's `off-high >=15% & above 200-DMA`:
  +4.63 pp all-universe, t 2.79, worst -6.31 pp, both halves positive,
  Bonferroni p 0.06, beat-universe 46.5%. Nothing in round five beats it on
  combined evidence.
- Conclusion: **no new buy zone works (proven) on the saved data.** The
  process ran three cycles (90 ideas) and stopped because no idea met the bar;
  repeating on the same panels would only add multiple-testing noise. Do not
  lower the bar to fill a list.

## 4. What this means for SWK, SPOK, ECPG and the frozen rule

- Facts from the 2026-12-28 scan: **SWK** $102.17, 16.7% below its 52W high,
  200-DMA $88.74, status Tactical (no buy zone); **SPOK** $10.90, 22.0% below
  high, 200-DMA $10.35, status Cheap, but not Core Quality; **ECPG** $97.82,
  22.8% below high, 200-DMA $91.39, status Cheap, but not Core Quality. All
  three are above their 200-DMA, have 10/13 research checks and 5/6 good-data
  checks, and have no hard or caution news flag. They are **16.7-22.8% below
  their 52W high**, so "near highs" is only loosely true; they are pullbacks
  in a trend. **None is in the frozen `IN BUY ZONE` list and none has a frozen
  safe buy.**
- Under the best exploratory lead (frozen top quintile + >=10-12% off high):
  SPOK is in the approximate frozen top quintile and passes the off-high rule;
  SWK and BBY are not in the frozen mix; ECPG lacks mix inputs. Under path rule
  R10 `recent_high_pullback`, SWK and ECPG pass, but BBY also passes, so R10
  does not fix the original BBY near-high complaint.
- The frozen method and `IN BUY ZONE` rule stay unchanged. No app edit was
  made. The honest next step is a **dated forward test** of the frozen top
  quintile + 12% off-high rule, not a production change.

### Dated forward test (started 2026-12-29)

- **Rule (fixed before any result):** S&P 500 members active on the record date
  (`sp500_membership.csv`) that are in the saved scan as a Corporation;
  frozen four-signal mix top quintile (score rank percentile >= 0.80); price
  at least 12% below the 52W high; equal weight. Universe is S&P 500
  membership, the same large-panel universe used in the research.
- **First cohort, 2026-12-29:** 503 active S&P 500 members, 502 in the saved
  scan, 252 with all four inputs, 51 in the top quintile, **37 picks**.
  Benchmarks recorded: the 51-name frozen top quintile and the 252-name scored
  universe. Picks are in `data/buyzone_forward_log.csv`; benchmark members in
  `data/buyzone_forward_benchmarks.csv`.
- **No result yet:** no horizon is finished on the start date. First 3-month
  read is 2027-03-29; 6-month is 2027-06-29; 12-month is 2027-12-29. The
  pre-registered pass bar needs at least 6 finished dated cohorts, at least 5
  priced picks each, positive mean 12-month excess overall and in both halves,
  worst cohort no worse than -15 points, and at least half of picks beating the
  universe. Record a new cohort with `tools/buyzone_forward_test.py --record`
  (one per date; monthly or quarterly) and score with `--score`.
- **Tool and report:** `tools/buyzone_forward_test.py`,
  `reports/buyzone_research/buyzone_forward_test.md`. All 37 picks now have a
  saved daily close on 2026-12-29; the report shows the scan price, the daily
  close used for scoring and the close date.

## 5. Limits and open gaps

- Annual panels are not strict point-in-time; restatements can leak. A true
  test needs point-in-time fundamentals, delisted prices, and historical fair
  value / analyst targets.
- 13F history has no cost basis, trade date or shorts; the estimated cost
  basis used in cycle 2 is a proxy from reported buy prices. 17.5% of value
  was unmapped on average (worse in early years), and filer quirks/splits add
  noise.
- Missing historical fields blocked two Gemini ideas: quarterly operating
  margins/YTD returns, and EBITDA/interest expense/debt history. No dated,
  labelled news/event history exists to backtest "no bad news".
- Saved data cannot show whether a rule works after 2026-12-28. The dated
  forward test started 2026-12-29 with 37 picks; it cannot give a 12-month
  verdict before at least 6 dated cohorts finish (2028-05 at the earliest if
  one cohort is recorded each month). The rule may return zero names / WAIT;
  that is normal.
- Data jobs closed on 2026-12-29: XOM row in `whole_market_scan.csv.gz`
  re-audited under CIK 34088 and universe count updated to 6,629 (6,540
  audited, 89 missing); the `HLX` S&P 600 row changed to `HOS` and `INDV` was
  removed; `panel_sp600.csv` rebuilt (3,246 rows, 420 tickers). PR #1 was
  already merged and closed. See `reports/data_fixes_2026-12-29.md`.

## 6. Files written in round five

- Briefs and Gemini: `ROUND5_BRIEF.md`, `ROUND5_CYCLE2.md`, `ROUND5_CYCLE3.md`,
  `gemini_round5_ideas.md`, `gemini_round5_c3_ideas.md`,
  `scratch/gemini_round5_prompt.md`, `scratch/gemini_round5_c3_prompt.md`.
- Reports: `worker_round5_investors.md`, `worker_round5_path.md`,
  `worker_round5_fundamentals.md`, `worker_round5_structure.md`,
  `worker_round5_entry_zone.md`, `worker_round5_playbooks.md`,
  `worker_round5_frozen_timing.md`, `worker_round5_frozen_refine.md`,
  `worker_round5_gemini_zone.md`, this file.
- Combined table: `round5_all_ideas.csv` (90 ideas, 110 idea-universe rows).
- Tracked data: `data/investor_13f_history_long.csv.gz` (long 13F stock
  history, 56,800 rows) and `data/investor_13f_history_long_README.md`.
- Forward test: `tools/buyzone_forward_test.py`,
  `data/buyzone_forward_cohorts.csv`, `data/buyzone_forward_log.csv`,
  `data/buyzone_forward_benchmarks.csv`,
  `reports/buyzone_research/buyzone_forward_test.md`.
- Other scratch outputs (not committed into reports): `scratch/worker_round5_*`,
  including the 63-example CSV, worker result CSVs and logs. Raw 13F XML is in
  ignored `cache/smart_money/history_raw/`.

Checks: each worker ran `tools/safe_buy_eval.py --check`; the lead checked the
combined idea table, ran `tools/buyzone_forward_test.py --check`, and confirmed
`reports/decisions.md`, `tools/scoring.py`, `tools/formula.py`,
`android_scanner_app.py` and tracked production data are unchanged. The only
new data files are the long 13F history and the forward-test records. Round-five
files, the saved 13F history and the first forward-test cohort are committed and
pushed to `main` (2026-12-29).
