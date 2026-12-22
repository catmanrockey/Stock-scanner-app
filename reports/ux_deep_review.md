# UX deep review — Stock Genie app

Checked 2026-12-21. Read `android_scanner_app.py`, `tools/render_check.py` and
`reports/ui_review.md`. This is a read-only review: no app file was changed.
No score, weight, rank, bucket or buy-zone rule is involved in any item below.

Focus: a new user on a phone and on a desktop. The app is one long page with a
left jump menu. The top already has a "Start here" card, a 60-second guide,
"Today at a glance" and "Check one stock". The main task is still hard to scan
because features are spread over 11,500 lines and several nested tabs and
expanders.

## Ranked improvements

### 1. Let Enter run the ticker lookup (high value, low risk)

- Where: `android_scanner_app.py` lines 10183–10228, the "Check one stock" box.
- Problem: `st.text_input` updates the page on Enter, but the audit runs only
  when `run_lookup` is true (`if run_lookup and len(pasted) > 1` / `do_run =
  bool(run_lookup or auto_run)`). A new user types `ORLY`, presses Enter, and
  sees no audit. They must find the "Check this stock" button. Quick-pick
  buttons work because they set `lookup_auto`.
- Change: put the ticker input and the submit button in a `st.form`, and use
  `st.form_submit_button("Check this stock")` as `run_lookup`. Keep the quick
  pick buttons outside the form. Do not auto-run on every keystroke.
- Risk: low. Form keys and session state need a quick check; the multi-ticker
  table and quick picks must still work.
- Acceptance check: type `ORLY` and press Enter -> audit opens without a click;
  quick pick `AAPL` still opens its audit; pasting `AAPL, MSFT` still shows the
  ranked table; `python tools/render_check.py` passes.

### 2. Show big-fund ownership near the top of a stock view (high value, medium risk)

- Where: `render_stock_headline` (line 4228), lookup tabs (line 10263),
  saved-scan detail tabs (line 4837), test-inspector view (line 9239), and
  `render_fund_overlap` (line 9878).
- Problem: 13F overlap is one of the newest and most useful features, but in a
  live lookup it sits at the bottom of the long **Overview** tab, after the
  refined buy zone, dividends, 16-test table, watchlist form and evidence text.
  In the saved-scan detail and the whole-market detail it is also below other
  blocks inside the Summary tab. A new user will not know it exists.
- Change: add one compact line under the headline, for example
  `🐋 Big funds: 9 of 30 tracked funds reported a position in ORLY (Q3 2026)`.
  Reuse `_fund_overlap_all()` and `_tracked_fund_count()`. If no rows, show
  `🐋 Big funds: none of 30 tracked funds reported a position`. Keep the full
  table where it is, or move it to its own tab. Do not add a new score.
- Risk: medium. The headline is shared by live lookup and saved views, so the
  overlap file must fail soft when it is missing. Do not add a second expensive
  read. No keyed widget is added.
- Acceptance check: ORLY lookup shows "9 of 30" near the top and the table below
  still matches; a ticker with no overlap shows the "none" line and no error;
  a missing `data/smart_money_overlap.csv.gz` shows a short note, not a crash.
  `python tools/render_check.py` still passes in both cold and saved-scan runs.

### 3. Mark stale 13F rows (accuracy and trust, low risk)

- Where: `render_fund_overlap` (line 9878), `_overlap_detail_frame` (around
  line 9843), `render_holdings_fund_overlap` (line 9927).
- Problem: the saved overlap file mixes Q3 2026 (33,835 rows) with Q3 2025
  (7 rows for Scion). The heading says "in their latest Form 13F filing" and the
  caption only adds "Latest report quarter in this list: Q3 2026." A reader can
  think every row is from Q3 2026. A fund whose latest detailed filing is more
  than a year old is stale.
- Change: add a `Filed` or `Stale` note per row, using the saved summary's
  `filed` and `period` values. Add one short warning above the table when any
  row is older than 13 months, for example: `Scion's latest 13F is Q3 2025,
  filed 2025-11-14. That is over a year old.` Keep the existing period column.
- Risk: low. Read-only label change; uses `data/smart_money.json`.
- Acceptance check: a stock held by Scion (for example LULU or HAL) shows the
  old quarter and a clear stale warning; Q3 2026 rows are not marked stale; the
  count of tracked funds does not change.

### 4. Add CSV download and a phone swipe hint to overlap tables (low risk)

- Where: `render_fund_overlap` (line 9878) and
  `render_holdings_fund_overlap` (line 9927), plus `_overlap_detail_config`
  (around line 9834).
- Problem: both tables use nine columns with fixed widths that total about
  920 px (`Holding 78`, `Manager 130`, `Firm 160`, `Report 74`, `Type 58`,
  `Weight 100`, `Value 100`, `Shares 90`, `Change 130`). On a phone this needs
  sideways scrolling, but `_swipe_hint()` is not called under either table.
  Other results tables offer CSV download; these two do not.
- Change: call `_swipe_hint()` after each overlap dataframe. Add
  `st.download_button("⬇️ Download this overlap table (CSV)",
  _download_csv(frame), file_name=..., mime="text/csv", key=...)` with a unique
  key per block. For the holdings detail, export `detail_df` when it exists.
- Risk: low. `_download_csv` already removes empty rows and uses plain line
  endings. Unique keys are needed because two blocks can be on one page.
- Acceptance check: download opens a CSV whose rows and columns match the table;
  on a narrow viewport the hint shows under the table; `render_check` finds no
  duplicate widget key.

### 5. Show data dates in "Today at a glance" (low risk)

- Where: `render_today_summary` (line 9681).
- Problem: the top summary shows market regime, buy-zone count, top name, cash
  cushion, holdings and watchlist. It does not show how fresh the saved data is.
  "Saved data" appears only in the sidebar status box. Users cannot tell whether
  a scan is from today, last week, or if the 13F list is two quarters old.
- Change: add one short caption after the cash/holdings/watchlist lines, for
  example: `Data dates — saved scan: 2026-12-19 · 13F overlap: Q3 2026 (saved
  2026-12-20) · short interest: 2026-11-30 · insider trades: 2026-09.` Read the
  dates from the saved files, cache them, and show `not saved` for a missing one.
- Risk: low. Read-only caption. Catch missing or unreadable files and keep the
  line short.
- Acceptance check: cold page shows the dates or "not saved" without an error;
  after a new scan the saved-scan date changes; render_check passes.

### 6. Make My Holdings and watchlist easier to reach and name their next step (low risk)

- Where: lines 10635 (`💼 My Real Holdings & Sell-Alert Monitor`), 10690
  (`render_holdings_fund_overlap` call), 10762 (`🎯 Watchlist & Target Alerts`).
- Problem: both tools are collapsed expanders far down the page. For a new user
  the sidebar link says "My holdings", but the heading is "My Real Holdings &
  Sell-Alert Monitor". The empty state does not say that a fund-overlap table
  appears after holdings are added. Also, the watchlist caption says "A name is
  in the buy zone when its price is at or below your target" (line 10778). That
  conflicts with the app's guarded `IN BUY ZONE` status and glossary.
- Change: rename the headings to `💼 My holdings & sell alerts` and
  `🎯 Watchlist & price targets`. In the holdings box, before any holding is
  saved, add: `Add holdings to see value, gain/loss and big-fund 13F overlap
  here.` Change the watchlist sentence to `A name is on target when its price
  is at or below your target.` Add "My holdings" and "Watchlist" to the Start
  guide only if space allows; they are already in the left menu.
- Risk: low. Text-only change. No logic changes.
- Acceptance check: the words "in the buy zone" no longer describe watchlist
  targets; headings match the left menu names; an empty holdings box shows the
  hint; render_check passes.

### 7. Shorten the 13F overlap explanation and use it in the 60-second guide (low risk)

- Where: `render_fund_overlap` note (around lines 9906–9914), `render_holdings_fund_overlap`
  caption (around lines 9970–9975), glossary entries (around lines 10573–10574),
  and the 60-second guide "Where to find things" table (around line 9629).
- Problem: the overlap note is seven long sentences in one caption. The guide
  mentions big investor portfolios but not the fund-overlap table in a stock
  view or in My Holdings.
- Change: split the note into three short lines:
  1. `Weight % is the position's share of that fund's 13F portfolio, not of the
     company.`
  2. `Value is the reported quarter-end value. Report is the filing quarter; a
     13F can arrive up to 45 days after quarter end.`
  3. `Change compares shares with the prior filing. Call and Put are options.
     A 13F does not show short positions.`
  Add one guide row: `("Fund ownership of a stock", "In Check one stock under
  Overview, in saved-scan detail, and in My holdings.")`.
- Risk: low. Text-only.
- Acceptance check: each sentence is under about 20 words; no meaning is lost;
  the guide row names tabs that are visible; render_check passes.

## Other wording that can be simpler

| Current text | Simpler text |
|---|---|
| "Check one stock — full 16-test audit" | "Check one stock" (the caption already says 16 tests) |
| "Type a ticker to see its score, buy zone, fair value and the reason for each test. A ticker audit opens five tabs..." | "Type a ticker to see its score, buy zone, fair value and the reason for each test. A lookup opens five tabs." |
| "A ticker audit opens five tabs: Overview, Reports for the last 3 years, Valuation, Financial health, and Peers, news & tools." | "A lookup opens five tabs: Overview, Reports, Valuation, Health, and Peers & tools." |
| "My Real Holdings & Sell-Alert Monitor" | "My holdings & sell alerts" |
| "Watchlist & Target Alerts" | "Watchlist & price targets" |
| "A name is in the buy zone when its price is at or below your target." | "A name is on target when its price is at or below your target." |
| "Big fund ownership — 13F overlap" | "Big fund ownership (13F)" |
| "Suggested cash cushion" | "Cash cushion (suggested)" |
| "Saved now: ..." | "Your list: ..." |

## Notes and limits

- I did not run a live browser or phone test. The layout findings come from the
  CSS at lines 300–380 and the widget calls in the app. The biggest real risk is
  not the CSS but discoverability: the best new feature (13F overlap) is below
  the fold.
- `st.tabs` draws all tab bodies on every rerun in Streamlit unless lazy tabs
  are used. The app already has 57 tabs with a saved scan. The new features above
  should not add expensive work inside every tab.
- No app code, score, weight, rank or buy-zone rule was changed by this review.
