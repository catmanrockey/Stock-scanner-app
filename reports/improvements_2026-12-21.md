# Improvements and verification — 2026-12-21

This round did not change any score, weight, rank, bucket or buy-zone rule
(`reports/decisions.md` stays in force). All new data is context or display.

## Deep research and worker output

| Report | What it covers |
|---|---|
| `reports/institutional_scanners_2026.md` | 14 platforms used by institutions, advisors and retail (Bloomberg EQS, LSEG Workspace, FactSet, S&P Capital IQ Pro, Morningstar Direct, YCharts, Finviz, TradingView, Koyfin, Stock Rover, Zacks, Seeking Alpha, Fintel, WhaleWisdom): setup, saved screens, alerts, API/Excel, data controls, sourced price where found, and a prioritized "copy next" list |
| `reports/api_token_audit.md` | Live check of all 12 environment tokens: Gemini, Tavily, FMP, Alpha Vantage, EODHD, Tiingo, Twelve Data, Massive, Business Quant, Wisesheets, Kaggle. All worked with small requests. No key value was printed, logged or saved |
| `reports/ux_deep_review.md` | Ranked usability findings with exact locations and acceptance checks |
| `reports/accuracy_review.md` | Accuracy audit of 13F overlap data and labels, including zero-share rows, stale rows and summary checks |
| `reports/gemini_improvement_ideas.md` | Three Gemini (gemini-3.1-flash-lite) prompts about ease of use, accurate information and free institutional features, with a critical review that rejects wrong or unverified claims |

## What changed in the app and tools

1. **Enter key runs the lookup.** The ticker box and button are now a Streamlit
   form. Pressing Enter or the button starts the audit. Multi-ticker paste and
   quick picks still work.
2. **Big fund ownership is visible at the top of a stock view.** One line under
   the headline says, for example, `Big funds: 9 of 30 tracked funds reported a
   position in ORLY (Q3 2026)`. It notes options-only funds and fails soft when
   the overlap file is missing.
3. **Stale 13F filings are marked.** Each overlap row now shows the `Filed`
   date from the saved summary. If a row comes from an older report quarter,
   the view shows a plain warning, for example Scion's Q3 2025 filing inside a
   Q3 2026 list. Stock and options-only funds are counted separately.
4. **Zero-share rows removed.** Fidelity rows with 0 shares are no longer
   counted as positions. Overlap file: 33,838 fund positions across 4,733
   tickers (was 33,842). Summary counts match the file.
5. **Overlap tables are easier to use and save.** Tiny weights show with 4
   significant digits (`%.4g%%`), tables show the phone swipe hint, and both
   stock and holdings overlap tables have CSV download buttons. The overlap
   note is split into short lines and says why fund rows can add to under 100%.
6. **Data dates are visible at the top.** "Today at a glance" now shows the
   saved scan date, 13F period and save date, short-interest settlement and
   insider month, using the saved files.
7. **Simpler labels.** The holdings and watchlist headings match the left menu.
   The watchlist copy says "on target", not "in the buy zone". The guide and
   glossary mention fund ownership and the filing dates.
8. **Optional Gemini plain-English audit summary.** Under Check one stock,
   Overview, a button sends only the computed audit fields to Gemini and shows
   3-5 short sentences. It is cached 24 hours, labelled AI text, and never
   changes a score. Live test passed on `gemini-3.1-flash-lite`.
9. **Stronger self-checks.** `tools/smart_money.py --check` now checks
   zero-share rows, summary counts against the overlap file, filing dates and
   stale flags. `tools/gemini_brief.py --check` covers the new audit summary.

## Checks run

| Check | Result |
|---|---|
| `python -m compileall -q android_scanner_app.py tools` | exit 0 |
| `python tools/smart_money.py --check` | PASS |
| `python tools/stock_changes.py --check` | all offline cases pass |
| `python tools/framework_check.py --check` | 54 items; Have 11, Partial 42, Missing 0, Blocked 1 |
| `python tools/gemini_brief.py --check` | all offline cases pass |
| `python tools/render_check.py` | PASS: cold page 889 draws / 22 tabs; saved scan 2077 draws / 57 tabs |
| `python tools/data_check.py` | 93 pass, 1 known warn (panel coverage), 0 fail |
| Overlap data check | 33,838 rows, 4,733 tickers, 0 zero-share rows, summary counts match |
| Live Gemini audit summary | HTTP 200, model `gemini-3.1-flash-lite`, plain-English answer returned |

## Browser verification (port 3002, preview host)

- ORLY lookup by pressing Enter: shows `Big funds: 9 of 30 tracked funds
  reported a position in ORLY (Q3 2026)` near the top; the full block shows
  `Stock positions: 9; options only: 0`, a CSV download button and no errors.
- LULU lookup: shows `10 of 30` with `1 reported options only`, the stock and
  options split, and the stale warning: `Scion Asset Management LLC: latest
  13F-HR is Q3 2025 (filed 2025-11-03) ... These rows are not current-quarter
  positions.`
- Added LULU to My holdings: the holdings overlap block appears with the stale
  warning, summary CSV download button and 15 fund-position rows.
- No Traceback or error text on the page.

## What to copy next (from the research)

1. Field and methodology catalog with definitions, formulas, units, source,
   update cadence and limits.
2. Saved screens with filters, sort order, data date and app version.
3. Point-in-time snapshot ledger for every audit row.
4. Screen-change alerts and a reason column (entered/left buy zone, gate
   changed, new 8-K flag, new 13F overlap).
5. Portfolio concentration panel for My holdings: sector weight, top 10 weight,
   overlap with tracked funds.

Do not add squeeze probability, an "institutional sentiment score", or any new
composite score while the freeze is in force. Those would look more certain
than the data allows.
