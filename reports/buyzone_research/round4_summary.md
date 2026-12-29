# Round-four buy-zone research — summary

Date: 2026-12-29. Research only. Frozen score, weights, ranks, bucket, buy-zone
rule, alerts, `reports/decisions.md` and existing saved data were not changed.

The user asked for **stocks that pass a lot of tests, are in a dip, have good
evidence in the data that they are doing good, and have no bad news**.

## 1. What was done

- One Gemini research call (`tools/gemini_research.py`, model
  `gemini-3.1-flash-lite`) gave four designs; saved in
  `gemini_round4_ideas.md`. Its main warnings: a count of tests only helps if
  the checks are independent; check that results are not driven by 2020/2025;
  log every gate and forward return.
- Three workers ran in parallel, all after reading `WHAT_WE_TRIED.md`:
  **passcount**, **dip**, **news**. Reports are
  `worker_round4_passcount.md`, `worker_round4_dip.md`,
  `worker_round4_news.md`.
- The lead built one standalone research tool, `tools/buyzone_scorecard.py`,
  that puts the four questions on one table. It is not wired into the app.

## 2. Main results

**No new rule or scorecard passes the strict evidence bar.** The three workers
ran **139 rule-universe comparisons** in total (40 pass-count, 60 dip, 39 news)
and found **0 strict passes**. Exploratory passes were 19, 7 and 4 (the fourth
is a single-flag context row); all fail
Bonferroni correction and most fail the "beat the universe more than half the
time" check.

| Area | Report | Main result |
|---|---|---|
| Pass count ("many checks") | `worker_round4_passcount.md` | 15 pre-registered checks, 12,620 annual rows. Pass count has almost no link to next-year return (Spearman -0.003 large, +0.039 mid, +0.037 small); buckets are not monotonic. 11 of 15 checks pass more than 40% of rows, so the count clusters at 7-10 and mostly measures ordinary traits. Best pooled `pc_top_decile_dip`: +2.74 pp gross / +1.84 pp net (t 1.61, worst -7.47 pp, Bonferroni p 1.00). Large caps flat to negative. |
| Dip + good data | `worker_round4_dip.md` | 10 pre-registered rules, 12,789 rows. "Good data" does **not** work better in a dip than near a high (difference-in-differences -0.87 large, -7.43 mid, -6.12 small pp). Good data alone was flat (+0.18/-0.13/-0.29 pp). Simple `off-high >=15% & above 200DMA` remains as good as or better than the new rules in mid/small caps. Best exploratory `R08_dip15_good_mom12` mid: +12.67 pp full but only +4.88 pp holdout and -5.51 pp large holdout. No rule is stable across sizes and halves. |
| No bad news | `worker_round4_news.md` | **No saved news history with labels or forward returns exists**, so a true "no bad news" rule cannot be backtested. The news archive has 3,880 headlines, 60 tickers, July-December 2026, including all 18 buy-zone names; keyword hits are noisy and not sentiment. Historical combined bad-news flag count (insider selling, accruals, days-to-cover, short spike): 0 strict in 39; clean variants are positive in small caps only (e.g. `clean_on_dip_short` +5.58 pp, t 1.80, 8 years, Bonferroni p 1.0). Snapshot flags: 77.8% of rows lack Beneish, 30% of dated 10-Q rows are stale, earnings TBD for 2,793 rows. |

Bottom line from the evidence: the only repeatable positive directions remain
the **dip guard** (`off-high >=15%`) and the **200-day trend** (`above 200DMA`),
and both are exploratory only. A count of passed tests does not add a proven
edge. "No bad news" can only be a review note from current flags, not a tested
rule.

## 3. Current snapshot reading (2026-12-28 scan, descriptive only)

Tool: `tools/buyzone_scorecard.py --run`. It uses **13 snapshot-usable checks**
(no 3-month return or short-interest change in the scan, so those two historical
checks fail closed) and 6 good-data checks (need at least 5). News flags are
hard `WAIT`, caution `review`, or clean. The 4 user criteria are: many checks
(at least 9 of 13), in a dip (15-45% below 52W high), good data (at least 5 of
6), and no hard bad-news flag.

All 18 `IN BUY ZONE` rows:

- **5 names meet all 4 user criteria:** HRB (11/13 checks, 17.8% off high),
  MCY (10/13, 35.2% off), SAIC (9/13, 16.3% off), PRDO (9/13, 27.9% off),
  EZPW (9/13, 38.8% off).
- **MCY** is the only one of the five with **no hard and no caution news flags**
  (plus an insider cluster buy). But it is **below its 200-DMA** and its price
  is **above the analyst-target research ceiling** (per the round-three lab).
- **HRB and SAIC** are above their 200-DMA and in a dip, but both have caution
  notes (HRB: recent 8-K 5.02, heavy insider selling, short 17%, days-to-cover
  8.1; SAIC: recent 8-K 5.02, days-to-cover 5.8) and both are above the
  analyst-target ceiling.
- **PRDO and EZPW** pass the price ceiling but are below their 200-DMA and have
  caution notes (stale 10-Q data; EZPW short 29%, days-to-cover 13.6).
- **BBY**: 9/13 checks and 6/6 good data, but only 13.8% below its 52W high
  (not a dip), caution notes, and above the near-high and analyst-target
  ceilings. The scorecard does not rescue the original BBY problem.
- **UHS and MLI**: hard `WAIT - bad news flag` from a fresh 10-Q warning
  (UHS Watch, MLI Early Warning).
- **HAL** passes only 5/13 and 2/6 good-data checks; **ENS** is 45.6% off high
  (very deep) and below 200-DMA.

So **no current buy-zone name meets all four user criteria plus clean news,
above 200-DMA and the price ceiling**. NO SAFE BUY / WAIT stays a normal result.

### Whole-market research watchlist (not the frozen list, not a buy signal)

`scorecard_watchlist.csv` lists 39 corporations with: dip 15-45% off high, good
data (at least 5 of 6), at least 10 of 13 checks, and no hard bad-news flag.
Only **7 have no caution note**: SWK, SPOK, ECPG, NEMCL, TBTC, MCY, CVS. Of those, 3 are also above their 200-DMA: **SWK, SPOK, ECPG**. None of those
three is in the frozen `IN BUY ZONE` list; their statuses are Tactical (no buy
zone) / Cheap, but not Core Quality, and they have no frozen safe-buy price,
so the price ceiling cannot be checked. The wider 39-name watchlist also
contains two frozen buy-zone names, **MCY and HRB**. These are research reading
only; they do not change any frozen status, rank, alert or safe-buy price.

Note on counts: the passcount worker's snapshot table counted 14 columns and
used `Net Buy` for the insider check; the lead tool uses the 13 snapshot-usable
checks and the exact `Cluster Buy` signal. That is why MCY shows 10/13 here
vs 9/14 in the worker snapshot table. The frozen app test columns (0/1/2) are
shown separately and are not part of the 13.

## 4. Open gaps and what to do next

1. **The buy zone is not "fixed" and was not changed.** No new rule is proven.
   The frozen rule stays in force. The new scorecard is a research reading, not
   a replacement rule.
2. **News cannot be tested yet.** Need a dated event archive with labelled
   categories (8-K items, 10-Q warnings, news event types) and forward returns.
   Until then, hard flags are WAIT notes only; missing data is not "clean".
3. **Point-in-time data is still needed** for any real rule: fundamentals as
   first reported, delisted names, analyst targets and fair values over time,
   and 8-12+ quarters of 13F history.
4. **Forward-test record.** Log each saved scan date, candidate list, check
   counts and news flags, and later compare 30/60/90-day and 12-month returns
   of pass vs non-pass groups. Do not lower thresholds to fill the list.
5. **Leftover data jobs from earlier rounds:** old XOM row in
   `whole_market_scan.csv.gz` and universe count in `whole_market/status.json`
   (next normal whole-market scan should fix both); `HLX` and `INDV` S&P 600
   rows need current-membership review; `panel_sp600.csv` has no rebuild;
   PR #1 could not be closed from here (needs manual close).

## 5. Files written

Reports: `ROUND4_BRIEF.md`, `gemini_round4_ideas.md`,
`round4_summary.md`, `worker_round4_passcount.md`, `worker_round4_dip.md`,
`worker_round4_news.md`, `scorecard_buyzone.csv`, `scorecard_watchlist.csv`.

Scripts: `tools/buyzone_scorecard.py`, `scratch/gemini_round4_prompt.md`,
`scratch/worker_round4_passcount/`, `scratch/worker_round4_dip/`,
`scratch/worker_round4_news/`.

Checks: run in the final chat reply. The only network call was the Gemini text
call; no paid data API was used. Nothing in the app was changed.
