# Usability research and fixes — 2026-12-29

This round did not change any score, weight, rank, bucket, buy-zone rule,
alert or frozen record. `reports/decisions.md` stays in force.
All new fields are labels, context or data-quality fixes.

## Sources reviewed

1. Existing app reviews in the repo: `reports/ui_review.md`,
   `reports/ux_deep_review.md`, `reports/improvements_2026-12-21.md` and
   `reports/gemini_improvement_ideas.md`.
2. A fresh web research pass on 2024-2026 patterns for stock screeners and
   complex web apps. Sources checked:
   - NN/g, usability heuristics for complex applications:
     <https://www.nngroup.com/articles/usability-heuristics-complex-applications/>
   - NN/g, onboarding tutorials vs contextual help:
     <https://www.nngroup.com/articles/onboarding-tutorials/>
   - FINRA Rule 2214 (investment analysis tools: methodology and limits):
     <https://www.finra.org/rules-guidance/rulebooks/finra-rules/2214>
   - SEC Investor Alert, automated investment tools:
     <https://www.investor.gov/introduction-investing/general-resources/news-alerts/alerts-bulletins/investor-alerts/investor-56>
   - SEC Investor Bulletin on performance claims:
     <https://www.investor.gov/introduction-investing/general-resources/news-alerts/alerts-bulletins/investor-bulletins-47>
   - Morningstar screener help (data recency shown near results):
     <https://www.morningstar.com/help-center/screener/create-screen>
   - GOV.UK table guidance:
     <https://design-system.service.gov.uk/components/table>
   - Material Design density:
     <https://m3.material.io/foundations/layout/grids-spacing/density>
   - Fidelity saved searches and watchlists:
     <https://www.fidelity.com/help/research/learn_er_results.shtml>,
     <https://www.fidelity.com/help/research/learn_er_watch_lists.shtml>
   - Streamlit layout and page settings:
     <https://docs.streamlit.io/develop/api-reference/configuration/st.set_page_config>,
     <https://docs.streamlit.io/develop/concepts/design/layouts-and-containers>

The web sources are usability guidance and disclosure patterns, not proof of
investment returns. FINRA/SEC applicability depends on the product; this is
not a legal determination.

## Main findings

1. **Plain-language meaning beats more numbers.** Explain what each status
   means and what it does not mean. A score should read as "ranks higher under
   these rules", not "will go up". (NN/g, FINRA, SEC)
2. **Show data dates and limits next to results.** Users should see when data
   was saved and what is missing. Don't call data live when it is saved.
   (Morningstar, SEC)
3. **State "not advice / no proven edge" near the top, not only in the
   footer.** A short caveat should stay visible and be repeated in plain words.
   (SEC alerts)
4. **Guide one first task.** The three-path "Start here" card already does
   this. Keep quick picks and the single-stock box first.
5. **Keep ranking rules inspectable.** Show universe, sort, missing-data
   treatment and the reason for a result near the table. The app already has
   captions and "why this score" views.
6. **Use fewer columns by default on phones.** Keep key columns and let users
   open detail. The app already has short result tables and phone swipe hints.
7. **Make saving and returning easy.** Saved screens and watchlist quick-add
   exist; keep them visible and clearly named.
8. **Do not add new predictions or composite scores.** That would look more
   certain than the free data allows and would break the freeze.

## Changes made in this round

### Data and accuracy fixes

- `tools/missing_names_classify.py`: its offline self-check no longer hardcodes
  the old row count (73 rows, 34 duplicate, 22 operating). It now checks the
  category invariants and the known hand-reviewed tickers. The saved
  classification was refreshed for the new wide list: 89 rows, 33 duplicate
  and 21 operating, 24 pending/thin. See `reports/missing_names_classified.md`.
- `tools/whole_market.py`: `fill_13f_overlap()` now fills the `13F Overlap`
  column from the saved 30-manager overlap file during merge. Existing real
  labels are kept; non-corporations stay blank. Added a hand-worked self-check.
- Current `data/whole_market_scan.csv.gz`: backfilled only the `13F Overlap`
  column for 5,440 corporation rows. All other columns, order and ranks were
  left unchanged (verified column by column).
- `tools/wide_screen.py`:
  - The saved S&P 500 membership CIK now wins over the live SEC map for active
    members. This fixes XOM back to CIK 34088 (Exxon Mobil Corp) instead of the
    2026 holding company CIK 2115436.
  - The saved S&P 400/600 CIKs are deliberately **not** used. Their active rows
    hold wrong historical CIKs for 15 names (for example AN points at a former
    BP/Amoco CIK). That is recorded as an open data issue below.
  - Saved official titles from `data/company_names.csv` fix the displayed name
    for XOM only.
  - When both a local `wide_prices.parquet` and the tracked
    `wide_prices_summary.csv` exist, the newer close date wins. This stops a
    stale local archive from making the wide screen look older than the saved
    summary.
- Rebuilt `data/wide_screen.csv` and `reports/wide_screen.md`:
  - XOM now has its real annual facts and CIK 34088.
  - 18 additional tickers with current price/fact coverage appear (6,629 rows).
  - 267 shared tickers get a newer saved close date from the tracked summary.
  - The whole-market scan and its ranks were not rebuilt.
- `tools/source_coverage.py` and `reports/sources.md`:
  - Now cover 24 saved sources, including 13F history, fund overlap, whole
    market, wide screen, membership, snapshot ledger, investor forward record,
    news archive and Wisesheets facts.
  - `Newest` is the newest date inside the saved data, not the file change
    time. Files without a data date say `save date` or `current list`.
- `tools/data_check.py`:
  - Added a whole-market check for the `13F Overlap` column: no corporation
    may be left as "Not checked" when the saved overlap file exists.
  - Added the `wide_screen --check` self-test to the data check.

### Ease of use and understanding

- Top caption now states plainly: research and sorting aid only, a higher score
  does not prove future returns, data can be delayed or incomplete.
- The 60-second guide now explains three more statuses in plain words:
  `NO SAFE BUY`, `WAIT` and `Low Data`.
- Added a short **"What this app cannot tell you"** list in the guide:
  no promise of profit, no proven edge, no old point-in-time data, blanks mean
  missing data, headlines/AI text are leads and not scores, not personal advice.
- "Today at a Glance" now shows the next planned full refresh date
  (`1st and 15th at 10:00 UTC`) with the other data dates, and notes that a
  missing key skips only that source.
- "Suggested cash cushion" is now "Cash cushion (suggested)".
- The holdings fund block heading is now "Big fund ownership (13F) — your
  holdings", matching the stock view wording.
- A new **"Saved headlines from the two-week archive"** expander appears under
  Check one stock → Peers, news & tools. It shows up to 8 dated saved headlines
  for that ticker with source and link, and says a headline is a lead, not a
  fact or a score. Missing archive fails soft with no error.

## Open data issues found, not fixed yet

1. **S&P 400/600 membership CIKs are wrong for 15 active names.** These files
   are static and have wrong historical CIKs. The wide screen no longer trusts
   them. The files themselves should be rebuilt from the SEC ticker map or
   verified company filings before any job uses their CIK column.
2. **Whole-market scan still has the old XOM row.** The saved scan was not
   re-ranked or rebuilt because that would change ranks. Its XOM row still
   points at CIK 2115436 and shows Low Data. The next normal whole-market scan
   will read the fixed `wide_screen.csv` and fill the proper row.
3. **Whole-market status universe count (6,611) is older than the rebuilt wide
   list (6,629).** The next whole-market scan updates it. The saved scan has
   6,540 rows, which is 98.7% of the new wide list and still above the check
   floor.
4. **S&P 400 and S&P 600 have no scheduled rebuild**, and
   `data/wide_facts_extra.csv` has no scheduled rebuild. `panel_sp600.csv`
   also has no scheduled rebuild. Recorded in `reports/source_expansion/source_gaps.md`.
5. **No point-in-time fundamentals, old analyst targets or proven safe-buy
   rule.** No UI change can honestly claim otherwise. Keep the frozen rule.
6. **The new 13F history, news archive and Wisesheets files are saved but not
   shown in full.** The stock view now shows saved headlines; 13F history and
   Wisesheets facts await a dedicated research panel.

## Checks

- `python -m compileall -q android_scanner_app.py tools`: PASS.
- `python tools/render_check.py`: PASS (cold 912 draws / 22 tabs; saved scan
  2,096 draws / 57 tabs).
- `python tools/data_check.py`: 0 fail, 2 known warnings (price double-check
  and panel coverage), 93+ pass.
- `python tools/whole_market.py --check`: PASS, including the new 13F fill case.
- `python tools/wide_screen.py --check`: PASS (6,629 rows, 6,629 tickers).
- `python tools/source_coverage.py --check`: PASS (1,472 Yahoo names, 2,010 SEC
  cache files, 6,824 panel rows).
- `python tools/biweekly_refresh.py --check`: PASS. `--dry-run --phase data`
  lists 18 data steps; `--dry-run --phase research` lists 27 research steps.
- Broad tool self-check pass: 62 tool scripts with `--check`, `--selftest` or
  `--selfcheck` were run. All passed except `tools/news_links.py --check`,
  which has no offline check and tried the live Yahoo feed (the feed returned
  no item in the last 6 months). `tools/missing_names_classify.py --check`
  failed before its count fix and passed after it.
- Browser check (Cloud browser tab on port 3002): page loaded; the 60-second
guide opened and showed the new status meanings and "What this app cannot tell
you" list; the top data dates and next planned refresh appeared. An ORLY lookup
loaded its audit with the big-fund line and no Traceback. A BBY lookup loaded
its audit and the new "Saved headlines from the two-week archive (8)" expander
showed dated headlines with source and link. Streamlit needed CORS/XSRF off
locally only for the preview proxy; no app file setting was changed.
