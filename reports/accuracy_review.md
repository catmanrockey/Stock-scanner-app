# Accuracy review — 13F overlap and Stock Genie labels

Date: 2026-12-21. Read-only audit. No code or data was changed.
Scope: `data/smart_money.json`, `data/smart_money_overlap.csv.gz`,
`tools/smart_money.py`, `android_scanner_app.py`, `reports/data_check.md`.

## What is clean

- Summary and overlap file agree: `overlap_rows` 33,842 and `overlap_tickers`
  4,733 match the CSV exactly.
- 30 tracked funds, 30 unique IDs and 30 unique CIKs. No duplicate fund.
- No duplicate `(ticker, fund_id, put_call, period)` rows.
- Ticker keys are clean: 0 blank tickers, all match `A-Z`, `0-9`, `-`; no dots
  or slashes; `BRK-A` and `BRK-B` are present.
- Values and weights are in range: no negative value, share count or weight;
  per-fund weight totals 79.74% to 100.0003%. The sub-100% totals are expected
  because unmatched issuer names are not in the file (Soros 79.74%, Millennium
  90.36%, Citadel 91.16%), but the app should say so.
- Value units check out: Baupost and Duquesne are filed in thousands and were
  scaled by 1,000; all other funds use dollars. Matched overlap values equal the
  cached portfolio holdings (difference 0).
- Share-change math is consistent: 0 rows have `share_change` larger than
  `shares`; all 3,868 `new_position` rows have a blank share change; the only
  2 rows with a change and blank percent are zero-share rows.
- The manager cards and detail panel already warn that Scion is stale
  (`_smart_money_card`, line 9801; `render_smart_money_section`, lines
  10064–10065). `_saved_overlap_labels` (line 1270) puts the quarter in each
  scan-table label, so the saved-scan table does not hide Scion's Q3 2025.

## Findings, most important first

### 1. Zero-share holdings are counted as current positions (data error)

The overlap CSV has 4 rows with `shares = 0` and tiny values from Fidelity:
`DTST` ($1), `MLTX` ($5), `TGEN` ($1), `WYY` ($2). These are exits or filing
artifacts, but they appear as Fidelity positions. `MLTX` shows a 100% sale
(`share_change -143,559`, `share_change_pct -100.0`) and `TGEN` shows -53. In a
stock view the app can say Fidelity "reported a position" when Fidelity reported
0 shares. Their weight is 0.0%, so they also display as 0.00%.

- Where: `tools/smart_money.py`, `collect_overlap` (line 1011, holding loop
  around lines 1022–1028). It skips only a blank ticker, not `shares <= 0`.
- Fix: skip holdings with `shares <= 0` in `collect_overlap` (or keep them with
  an explicit "Exited (0 shares)" label and do not count them in the fund
  count). Add a self-check case.
- Check after fix: rebuild overlap, then confirm 0 rows with `shares <= 0`.

### 2. Stale and mixed-period 13F rows are hidden in the overlap blocks

The file mixes Q3 2026 (33,835 rows) with Q3 2025 (7 Scion rows: `HAL`, `LULU`,
`MOH`, `NVDA`, `PFE`, `PLTR`, `SLM`). The lookup heading says “in their latest
Form 13F filing” and the holdings summary says “the latest Form 13F each one
filed”. The only date note in the lookup is “Latest report quarter in this list:
Q3 2026”, which can make a reader think every row is Q3 2026. The table does
show “Q3 2025” in the Report column, but there is no warning.

- Where: `android_scanner_app.py`:
  - `render_fund_overlap` (line 9878): heading 9909–9912, note 9917–9923.
  - `render_holdings_fund_overlap` (line 9927): summary rows 9960–9964,
    caption 9976.
  - `_overlap_detail_frame` (line 9838) shows quarter only; no filing date.
  - Glossary line 10574 and field description line 4049 repeat “latest 13F”.
- Fix:
  1. Read `filed` and `stale` from `smart_money.json` (`load_summary()`), map by
     `fund_id`.
  2. Add a visible warning above each overlap table listing any fund whose
     period is older than the newest period in the list, for example:
     `Scion Asset Management's latest 13F-HR is Q3 2025 (filed 2025-11-03).
     That is more than a year old and is not a Q3 2026 position.`
  3. Flag any row with `period != latest_period`, not only `is_stale`. Today
     `is_stale` (tools/smart_money.py line 222) uses a 400-day cutoff, so a fund
     one or two quarters behind would not warn at all.
  4. Add a `Filed` column (or “Filed” caption) next to `Report`.
  5. Change the heading to “latest available Form 13F-HR” and update glossary
     and field description to match.
  6. In `render_holdings_fund_overlap`, add the stale fund to the summary
     caption or add a “Stale filing” column next to `Tracked funds`. Do not
     silently drop it from the count.

### 3. Fund counts mix stock and option positions without saying so

The overlap file has 4,646 CALL rows, 4,142 PUT rows and 25,054 STOCK rows.
724 tickers have at least one fund that reports an option row but no stock
row, and 3,888 ticker/fund pairs have both CALL and PUT rows. The lookup says
“N of 30 tracked big funds reported a position”, and the holdings summary
column says “Tracked funds”, without saying that some funds hold only calls or
puts. `_overlap_firm_winners` (line 9860) does add “Call” or “Put” to the firm
name, which helps, but the count itself is not split.

- Where: `render_fund_overlap` line 9911; `render_holdings_fund_overlap`
  lines 9960–9964 and 9976; `render_smart_money_section` line 9996.
- Fix: split the count or add a caption: “X funds reported a stock position;
  Y reported options only” and “Tracked funds (stock or option)”. In the
  holdings summary, either label “Tracked funds (stock or option)” or add a
  “Stock funds” and “Option-only funds” split. Add “For Call/Put rows, Shares is
  the underlying share count” to the option note.

### 4. Small non-zero weights display as 0.00%

5,507 overlap rows have a rounded weight of `0.0`, but their value is not zero;
the largest is $3,389,685. `_overlap_detail_config` (line 9823) formats
`Weight %` with `%.2f%%`, so a real position can show `0.00%` in the table.
This is a display rounding problem, not a bad data value.

- Where: `_overlap_detail_config` line 9823; `render_fund_overlap` and
  `render_holdings_fund_overlap`.
- Fix: show `<0.01%` when `0 < weight < 0.005`, or use 4 decimal places for
  tiny weights. Keep the CSV numeric value unchanged.

### 5. The overlap file has no integrity check against the summary

`reports/data_check.md` (run 2026-12-21 02:28, 93 pass, 1 warn, 0 fail) runs
only `tools/smart_money.py --check` for this feature (data_check.py line 1294).
The self-check validates shapes and per-fund weights, but does not assert:
`summary.overlap_rows == len(rows)`, `summary.overlap_tickers == actual`,
every overlap fund ID is in the summary, every investor's `stale` flag matches
its `period`, or that zero-share rows are absent. Today the counts happen to
match; a future rebuild could drift and still pass.

- Where: `tools/smart_money.py`, `_check` (line 1208); `tools/data_check.py`
  line 1294.
- Fix: add those assertions to `_check`. Also check that summary `investors`
  have a `filed` date and a `period`; flag stale rows in the report.

### 6. Weight sums below 100% need one plain sentence

The per-fund weight total runs from 79.74% (Soros) to 100.0003% (Fairfax). The
cause is unmatched issuer names, which are correctly kept out of the overlap
file. The glossary mentions this, but the stock and holdings overlap notes do
not. A reader adding one fund's rows may think money is missing.

- Where: `render_fund_overlap` note (around 9917–9923) and
  `render_holdings_fund_overlap` caption (line 9976).
- Fix: add: “A fund's rows can add to less than 100% because issuers with no
  matched US ticker are left out. Weight % is each row's share of that fund's
  total 13F portfolio.”

### 7. Wording and summary details

- `render_smart_money_section` caption (line 9996) says “latest Form 13F
  filing”; for a fund with a later 13F-NT notice, the detail panel correctly
  shows the last detailed 13F-HR (line 10069). Use “latest detailed Form
  13F-HR” in the caption and glossary.
- The glossary line 10574 says “reported holding a stock”; option-only positions
  are included in the count. Add “or option position”.
- The summary `overlap_rows` count includes option rows. If a label is added
  to the JSON or report, call it “fund positions (stock and option rows)” so
  it does not read as 33,842 stock holdings.
- `render_smart_money_section` cards show “Q3 2025” and a stale warning for
  Scion, so the card path is honest. Only the overlap blocks and glossary need
  the stale wording above.

## Checks I ran

All read-only with `/tmp/venv/bin/python` against the saved files:
summary/file counts, per-fund periods and `stale`, duplicate keys, weight and
value ranges, option counts, option-only tickers, zero-share rows, share-change
checks, ticker format, value scales, overlap-vs-cached-portfolio value match,
and `reports/data_check.md` inspection. No files were modified.
