# Worker report: round-four "no bad news" research check

Date: 2026-12-29. Research only. No production code, data, app file, frozen
score, weights, ranks, buy-zone rule, alert, `reports/decisions.md` or another
worker's files were changed. No network and no paid API were used. All files
are under `scratch/worker_round4_news/` and this report.

## 1. Bottom line

1. **A true "no bad news" rule cannot be backtested from saved data.** There
   is no saved news history with labelled sentiment or forward returns. The
   news archive (`data/news_archive.csv.gz`) has 3,880 headlines for 60
   tickers from 2026-07-02 to 2026-12-29, including all 18 current `IN BUY
   ZONE` tickers (1,234 rows). A crude keyword check finds 70 hits, but it is
   noisy (for example a LOPE headline "Plunge Opens The Door For Bulls" and an
   unrelated UHS university-admissions headline both match) and is **not
   sentiment**. Treat it as reading material only, not a rule.
2. **Saved snapshot flags can be split into hard "bad news" warnings and
   caution notes.** One of 18 buy-zone rows has no hard flag and no caution
   note at all: **MCY** (also has an insider cluster buy). **15 of 18** have no
   hard flag but at least one caution note. **2 of 18** have a hard flag:
   **UHS** (fresh 10-Q `Watch`) and **MLI** (fresh 10-Q `Early Warning`; MLI is
   also one of the eight example names). No buy-zone row has a high-severity
   8-K in the last 90 days, a Beneish Red Flag, or earnings within 7 days.
3. **The single most common caution is a single 8-K Item 5.02 in 90 days**
   (12 of 18 buy-zone rows). It is too common to call bad news by itself.
   Stale 10-Q strings (7 of 18) and high days-to-cover > 5 (9 of 18) are the
   next most common cautions. These are freshness/risk notes, not proof of
   bad news.
4. **Historical test of a combined bad-news flag count: 0 strict passes in 39
   rule-universe comparisons.** Only 4 of 39 rows pass the weaker exploratory
   gate (three combined rules plus one single-flag context row); Bonferroni
   p = 1.0 for every row. The negative "bad flag" versions
   are mildly negative in large and small caps and inconsistent in mid caps.
   The "clean / no bad flag" versions are positive in small caps only and
   negative or flat elsewhere. **No bad-news veto and no clean-news edge is
   proven.** This matches the earlier single-signal findings, which were also
   weak.
5. **What to do now:** use the hard warnings as **WAIT / review notes** in
   research, never as a safe-buy price or a change to the frozen status.
   Keep single 5.02, stale 10-Q, insider selling and short/DTC as caution
   text beside a name. Do not mark a company "good" from missing data: 61% of
   buy-zone rows have no Beneish flag, 29% have no short-float figure and 20%
   have no days-to-cover figure.

## 2. Exact snapshot definitions

Snapshot: `data/whole_market_scan.csv.gz` (6,540 rows, scan date 2026-12-28;
18 `IN BUY ZONE` rows; eight example tickers BBY, HRB, PRDO, SAIC, BRC, UNH,
EVR, MLI are all inside the 18).

**Hard bad-news flags** (any one → `WAIT - bad news flag`):

- **Fresh 10-Q Watch or Early Warning.** Parse the kind and the date inside
  `10-Q Inflection`; use only rows with a date age of 0-365 days from
  2026-12-28. Stale rows never count as current.
- **High-severity 8-K in the last 90 days.** Parse dated items from `8-K Red
  Flags`; high severity = Items `1.03`, `2.06`, `3.01`, `4.01`, `4.02`.
- **Beneish Red Flag** (from `Beneish Flag`).
- **Next earnings within 7 days** (upcoming event risk; `Next Earnings` date
  minus 2026-12-28; past dates are stale and do not count).

**Caution flags** (if no hard flag → `CAUTION - review`):

- 10-Q data stale (>365 days old) or has no usable date.
- Fresh 10-Q `Clean` but weakening: operating margin change ≤ -100 bps and
  revenue year-over-year growth < 0 (both parsed from the string).
- One or more 8-K Item 5.02 (executive/director change) in 90 days; two or
  more is labelled with the count.
- Insider `Heavy Selling` (weak historical evidence, caution only).
- `Days to Cover` > 5 (also noted above 10) or `Short % Float` > 10%.
- Next earnings in 8-21 days (labelled as near); past date or TBD goes to data
  notes, not hard.
- Latest filing date more than 180 days old.
- Beneish `Watch`.

**Data notes** (not bad news): 10-Q string missing; 8-K field missing;
earnings TBD or past date; short float or days-to-cover missing; ADR 20-F
filer; `Accounting` Watch or Red Flag (very broad: 3,718 of 6,540 rows =
56.9%); Beneish missing (5,089 of 6,540 = 77.8%).

**Positive notes** (never removes a warning or raises a safe buy): insider
`Cluster Buy`, `C-Suite Buys` > 0, and tracked-fund 13F overlap (common:
3,942 of 6,540 rows = 60.3%, 16 of 18 buy-zone rows).

**Reading labels:** `WAIT - bad news flag` (hard > 0), `CAUTION - review`
(no hard, caution > 0), `NO BAD NEWS FLAG` (no hard, no caution).

## 3. Snapshot frequency and freshness

Saved in `snapshot_flag_frequency.csv`. Full per-row flags are in
`snapshot_news_flags.csv`.

| Check | All 6,540 rows | Buy zone 18 | Examples 8 |
|---|---:|---:|---:|
| `WAIT - bad news flag` | 711 | 2 | 1 |
| `CAUTION - review` | 3,049 | 15 | 7 |
| `NO BAD NEWS FLAG` | 2,780 | 1 | 0 |
| Any hard flag | 711 | 2 | 1 |
| Fresh 10-Q Watch/Early Warning | 411 | 2 | 1 |
| High-severity 8-K in 90d | 121 | 0 | 0 |
| Beneish Red Flag | 208 | 0 | 0 |
| Earnings within 7 days | 23 | 0 | 0 |
| Earnings within 14 days | 60 | 0 | 0 |
| Heavy insider selling | 687 | 1 | 1 |
| Days to Cover > 5 | 1,591 | 9 | 4 |
| Short % Float > 10 | 1,273 | 6 | 2 |
| 10-Q data stale (>365d) | 765 | 7 | 3 |
| Any 8-K 5.02 in 90d | 1,048 | 12 | 7 |
| Accounting Watch/Red Flag | 3,718 | 2 | 0 |
| Beneish missing | 5,089 | 11 | 3 |

Field freshness:

- `10-Q Inflection`: 3,274 missing; 3,266 present, of which 2,543 have a
  parseable date. Of the dated rows, 1,778 are fresh (≤365 days) and **765
  are stale (>365 days, 30% of dated rows)**; 723 more have no usable date
  (for example "Normal 10-Q trend"). Kinds: 2,615 Clean, 436 Early Warning,
  213 Watch, 2 Not checked. **Seven buy-zone rows carry stale dated 10-Q
  strings** (BBY 604d, BRC 2,157d, PRDO 3,194d, EZPW 3,194d, LOPE 5,020d, ENS
  2,554d, HAL 5,660d). ENS is marked "Early Warning" but its date is
  2019-12-31, so it is stale data, not current bad news.
- `8-K Red Flags`: 3,266 filled, 3,274 missing. Item counts across all rows:
  5.02 = 2,732 events, 3.01 = 171, 4.01 = 49, 2.06 = 23, 4.02 = 10, 1.03 = 7;
  1,536 rows are clean. 197 rows have any high-severity item (121 in the last
  90 days).
- `Next Earnings`: 2,793 rows are TBD; past dates exist and are treated as
  stale. `Short % Float` is missing for 1,891 rows (28.9%); `Days to Cover`
  is missing for 1,327 rows (20.3%).
- `Beneish Flag`: missing for 5,089 rows (77.8%), 1,134 Clean, 208 Red Flag,
  109 Watch. `Accounting`: Red Flag 2,791, Clean 2,708, Watch 927,
  Insufficient Data 114. The broad accounting flag is not useful as a hard
  news veto.

## 4. Current buy-zone rows (and examples)

The eight example names are marked with `*`. Full table in
`buyzone_examples_news_screen.csv`.

| Ticker | News screen | Hard flags | Caution flags | Positive notes |
|---|---|---|---|---|
| BBY* | CAUTION | — | 10-Q stale 604d; 1 x 5.02 90d; short 11.1%; DTC 5.9 | 13F overlap |
| HRB* | CAUTION | — | 1 x 5.02 90d; heavy insider selling; short 17.0%; DTC 8.1 | — |
| EZPW | CAUTION | — | 10-Q stale 3,194d; short 29.0%; DTC 13.6 | 13F overlap |
| ADBE | CAUTION | — | 1 x 5.02 90d | 13F overlap |
| LOPE | CAUTION | — | 10-Q stale 5,020d; 1 x 5.02 90d; short 10.7%; DTC 5.3 | 13F overlap |
| MCY | **NO BAD NEWS FLAG** | — | — | insider cluster buy |
| PRDO* | CAUTION | — | 10-Q stale 3,194d; DTC 6.3 | 13F overlap |
| FCFS | CAUTION | — | DTC 6.1 | 13F overlap |
| UNH* | CAUTION | — | 1 x 5.02 90d; earnings in 18d | 13F overlap |
| ACN | CAUTION | — | 1 x 5.02 90d | C-Suite buys 1; 13F overlap |
| SAIC* | CAUTION | — | 1 x 5.02 90d; DTC 5.8 | 13F overlap |
| MAT | CAUTION | — | 4 x 5.02 90d; short 15.6%; DTC 6.2 | 13F overlap |
| EVR* | CAUTION | — | 1 x 5.02 90d | 13F overlap |
| BRC* | CAUTION | — | 10-Q stale 2,157d; 2 x 5.02 90d | 13F overlap |
| UHS | **WAIT** | fresh 10-Q Watch | — | 13F overlap |
| ENS | CAUTION | — | 10-Q stale 2,554d; short 11.9%; DTC 5.3 | 13F overlap |
| HAL | CAUTION | — | 10-Q stale 5,660d; 2 x 5.02 90d | 13F overlap |
| MLI* | **WAIT** | fresh 10-Q Early Warning | 1 x 5.02 90d | 13F overlap |

Reading:

- **MCY** is the only buy-zone row with a clean hard-and-caution screen:
  fresh clean 10-Q, clean 8-K, no recent 5.02, short 3.8%, DTC 5.0, clean
  accounting, and an insider Cluster Buy. Note DTC 5.0 is right at the caution
  line; it was not flagged because the rule is > 5.0. (The frozen buy-zone
  rule and price checks are separate; this is only the news slice.)
- **UHS and MLI** have fresh 10-Q warnings and should be marked WAIT for news
  until the next 10-Q clean update. MLI's warning is an `Early Warning` with
  OpM -577 bps; UHS is a fresh `Watch` with OpM -200 bps.
- **BBY** has no hard bad news in the saved fields but four caution notes:
  stale 10-Q (604 days), one recent 5.02, short 11.1% and DTC 5.9. This is
  consistent with the earlier finding that BBY's frozen safe buy is too high
  and its analyst-target ceiling is below the current price.
- **HRB** has the only heavy insider selling among buy-zone names, plus short
  17.0% and DTC 8.1. Heavy selling alone had weak historical evidence (see
  below), so it is a caution, not a hard veto.
- **MAT** has the most 5.02 events (4 in 90 days), short 15.6%, DTC 6.2 and
  an Accounting Watch flag.

## 5. Historical test of a combined bad-news flag count

Data: `scratch/worker_composite/common_panel.csv.gz` (12,789 annual rows,
2010-2025; large 6,824, mid 2,700, small 3,265). Not strict point-in-time
fundamentals; membership is a current-membership proxy. Short interest starts
in 2018. Returns are the panel 1-year `fwd`; the shared harness winsorises
within year, compares to the same-year universe, and checks halves, worst
year, shuffle p and Bonferroni p.

Flags (all known at the decision date):

- `heavy_sell_3m`: at least 2 insiders selling and sell dollars > 2 x buy
  dollars and sell dollars ≥ $250k in the prior 3 months.
- `net_sell_3m`: insider sell dollars > buy dollars in the prior 3 months.
- `accruals_high`: accruals in the top quintile (≥ 80th percentile) within
  the same decision date.
- `dtc_high`: days-to-cover in the top quintile within the same decision date
  (prior definition).
- `si_spike_20`: latest short interest change ≥ +20%.

Pre-registered rules (before results): three full-period combination rules
on rows with accruals (`bad_any_ins_acc`, `bad_2plus_ins_acc`,
`clean_ins_acc`), and five short-period rules on 2018-2025 rows with short
data and off-high (`bad_any_all4_short`, `bad_2plus_all4_short`,
`clean_all4_short`, `bad_on_dip_short`, `clean_on_dip_short`). Five single
flags were re-run for context only (already tested in prior waves).
`n_tested = 39` = (8 combined + 5 single) rules x 3 universes, counting every
comparison in this script. Bonferroni p is 1.0 for every row.

Combined results (yearly mean excess in pp; full table in
`historical_results.csv`):

| Rule | Large: n / pp (t) | Mid: n / pp (t) | Small: n / pp (t) | Strict? |
|---|---:|---:|---:|---|
| `bad_any_ins_acc` (full) | 5,076 / -0.60 (-1.44) | 1,794 / +0.58 (0.91) | 2,186 / -1.13 (-1.16) | No |
| `bad_2plus_ins_acc` (full) | 3,709 / -0.32 (-0.37) | 1,163 / +0.35 (0.32) | 1,313 / -1.07 (-0.74) | No |
| `clean_ins_acc` (full) | 1,739 / +1.41 (1.31) | 906 / -1.41 (-1.30) | 1,068 / +1.50 (0.97) | No (exploratory large only) |
| `bad_any_all4_short` (2018-25) | 2,338 / -0.36 (-0.34) | 1,036 / +0.27 (0.32) | 1,522 / -1.52 (-1.32) | No |
| `bad_2plus_all4_short` | 559 / -2.14 (-0.99) | 333 / +2.00 (1.19) | 595 / -5.24 (-1.79) | No |
| `clean_all4_short` | 1,273 / +0.47 (0.24) | 539 / -0.59 (-0.40) | 575 / +3.08 (1.30) | No (exploratory small only) |
| `bad_on_dip_short` (off-high ≥15%) | 678 / -2.38 (-0.96) | 417 / -0.89 (-0.37) | 741 / +1.34 (0.69) | No |
| `clean_on_dip_short` (off-high ≥15%) | 633 / -1.30 (-0.40) | 297 / -0.20 (-0.06) | 352 / +5.58 (1.80) | No (exploratory small only) |

The main exploratory rows (three combined plus one single-flag context row):

- `clean_ins_acc` large: +1.41 pp (t 1.31), halves +1.35 / +1.46, worst
  -9.37 pp, 108.7 names/yr, 16 years. But mid is -1.41 pp and small +1.50 pp;
  not consistent across universes.
- `clean_all4_short` small: +3.08 pp (t 1.30), halves +5.09 / +1.08, worst
  -5.21 pp, 71.9 names/yr, 8 years. Large +0.47 and mid -0.59.
- `clean_on_dip_short` small: +5.58 pp (t 1.80), halves +8.66 / +2.50, worst
  -1.60 pp, 44.0 names/yr, 8 years. Large -1.30 and mid -0.20.
- `single_accruals_high` mid (context single flag, not combined): +2.22 pp
  (t 1.22), halves +1.32 / +3.13, worst -8.98 pp, 37.1 names/yr, 14 years;
  large +0.22 and small -1.68.

Why none is strict: all fail the beat-universe majority and Bonferroni
checks; short-period rules have only 8 active years (2018-2025) and no
pre-2018 split; the positive clean results are small-cap-only, and small caps
are most exposed to survivorship/membership bias.

Single flags (descriptive, replications of prior work; same n_tested=39):

| Flag | Large pp (t) | Mid pp (t) | Small pp (t) | Prior view |
|---|---:|---:|---:|---|
| `heavy_sell_3m` | -0.52 (-0.57) | +0.60 (0.46) | -1.38 (-0.86) | weak/ambiguous |
| `net_sell_3m` | -0.64 (-1.10) | +0.07 (0.07) | -0.86 (-0.66) | weak |
| `accruals_high` | +0.22 (0.15) | +2.22 (1.22) | -1.68 (-1.13) | inconsistent |
| `dtc_high` (2018-25) | -3.82 (-1.89) | -1.59 (-0.62) | -1.85 (-1.50) | negative; strongest |
| `si_spike_20` (2018-25) | -3.62 (-1.26) | -0.08 (-0.03) | -3.77 (-0.81) | negative, thin |

Beneish was not re-tested here because the reusable common panel has no
Beneish field; the earlier `sbc_beneish_gates.md` tested it and found it not
supported as a hard gate (missing for 15 of 24 current buy rows at that time,
and the strict-block gain was weak and hurt the worst year). The current scan
still has Beneish missing for 11 of 18 buy-zone rows, so it cannot be a hard
filter for most of the list.

## 6. News archive scan (descriptive only, not a rule)

Saved in `news_archive_facts.csv`, `news_archive_buyzone_summary.csv`, and
`news_archive_buyzone_headlines.csv`.

- Archive: 3,880 rows, 60 tickers, published 2026-07-02 to 2026-12-29;
  94 duplicate ticker-headline rows. Sources are Google News RSS items and
  include market-data pages, option chains and unrelated stories.
- All 18 buy-zone tickers are in the archive: 1,234 headlines (XPEL and other
  non-buy-zone tickers make up the rest). The smallest coverage is PRDO (20
  headlines), FCFS (25), EZPW (27), MLI (34), LOPE (42); the largest are ADBE
  (101), HAL (99), UNH (98), ACN (97), BBY (95).
- A crude keyword search (downgrade, cut, miss, lawsuit, probe,
  investigation, bankruptcy, fraud, layoff, warning, slump, plunge, recall,
  class action, resign, steps down, sell-off, tumble, crash, decline, weak)
  finds 70 hits across the 18 tickers. Examples: UNH "Shares Plunge Over 10%
  in Two Days on Medicare Audit Fears"; MAT "downgraded as rivals are better
  at turning toys into entertainment"; MLI "Is Mueller Industries (MLI)
  Undervalued As Earnings Miss And Probe Raise Fresh Questions?"; LOPE
  "Plunge Opens The Door For Bulls (Rating Upgrade)" (a positive-sounding
  article that matches "plunge"); UHS "Punjab MBBS Admissions 2026: UHS
  shares Application Deadlines" (an unrelated match). **These are keyword
  matches, not sentiment labels and not a bad-news test.**
- Why it cannot be a rule: no labelled sentiment, no point-in-time forward
  returns, duplicates and irrelevant sources, and only about six months of
  data. Do not use keyword counts to reject or approve a stock.

## 7. Failure reasons, limits, and what would prove it

- **No historical news labels.** Snapshot-only items (8-K items, 10-Q
  inflection, earnings proximity, analyst target, 13F overlap, news headlines)
  have no saved historical values paired with forward returns. They cannot be
  tested as rules from saved data.
- **Stale and missing snapshot fields.** 30% of dated 10-Q rows are stale;
  3,274 rows have no 10-Q value; 2,793 rows have TBD earnings dates; Beneish is
  missing for 78% of rows and short float for 29%. A missing flag must not be
  read as "clean".
- **Panels are not strict point-in-time** and use current-membership proxies;
  short interest starts in 2018, so short-inclusive rules have 8 years and no
  pre-2018 half; no costs or taxes; small-cap results are the least robust.
- **Multiple testing.** Every combined and single comparison (39 rule-universe
  rows) was counted. All Bonferroni p = 1.0. The 4 exploratory rows (three
  combined plus one single-flag context row) are not evidence.
- **What would prove it:** a dated point-in-time event archive with labelled
  categories (8-K item, 10-Q warning, news event type), complete source
  coverage, and saved forward returns; pre-registered rules tested on future
  scans with costs and multiple-testing correction; then a forward test. Until
  then keep hard warnings as WAIT notes only and keep the frozen rule as is.
- **How it could be wrong:** a warning flag may matter only in a larger
  sample or only when combined with valuation; the snapshot screen may be too
  strict (single 5.02 hits 12/18 names) or too loose (missing data looks
  clean); small-cap clean-on-dip could be a real effect that this sample cannot
  confirm.

## 8. Files and reproduction

Scripts (all offline):

- `scratch/worker_round4_news/snapshot_news_flags.py`
- `scratch/worker_round4_news/historical_bad_news_test.py`
- `scratch/worker_round4_news/scan_news_archive.py`

Outputs:

- `scratch/worker_round4_news/snapshot_news_flags.csv` (6,540 rows)
- `scratch/worker_round4_news/snapshot_flag_frequency.csv`
- `scratch/worker_round4_news/buyzone_examples_news_screen.csv`
- `scratch/worker_round4_news/historical_results.csv` (39 rows)
- `scratch/worker_round4_news/news_archive_facts.csv`
- `scratch/worker_round4_news/news_archive_buyzone_summary.csv`
- `scratch/worker_round4_news/news_archive_buyzone_headlines.csv`
- `reports/buyzone_research/worker_round4_news.md` (this report)

Checks run:

- `/tmp/venv/bin/python tools/safe_buy_eval.py --check` — PASS.
- `/tmp/venv/bin/python scratch/worker_round4_news/snapshot_news_flags.py` — exit 0.
- `/tmp/venv/bin/python scratch/worker_round4_news/historical_bad_news_test.py` — exit 0.
- `/tmp/venv/bin/python scratch/worker_round4_news/scan_news_archive.py` — exit 0.

Nothing was committed or pushed by this worker. No production file was
changed.
