# Deep checks — 2027-01-01

All checks were run after the 2027-01-01 improvements and the price cross-check
fix. Nothing below changes the frozen score, weights, ranks, buckets, buy-zone
rule, alert rule or the frozen forward record.

## Full audit suite

Command: `/tmp/full_check.sh final_2027_01_01`

| Check | Result |
|---|---|
| Python compile (`tools`, `scratch`, app) | PASS |
| Tool `--check` self-checks | **70 checked, 0 failed** |
| Extra checks (`scan_diff`, `facts_sources`, `fill_ciks`, `facts_fallback`, `entity_type`) | all exit 0 |
| Framework check | PASS (54 items: 11 have, 42 partial, 0 missing, 1 blocked) |
| App render check (cold page + saved-scan page) | PASS |
| Data check summary | **0 fail, 2 warn** |
| Overall | **CLEAN** |

## Full data check

Command: `python tools/data_check.py`

- **118 pass, 2 warn, 0 fail**.
- The two remaining warnings are real data limits, not faked:
  - Thin PEG signal: **48%** of saved panel rows have a usable PEG.
    PEG only exists when earnings are positive and one-year growth is above 2%.
  - Panel coverage: **6,772 of 7,923 member-years (85%)**. The rest lack a usable
    price window, CIK or filing tag.
- Price cross-check fix: both price sources are now compared on their **common
  dates** for each year. Before, different last dates in a partial year (for
  example CSCO, DELL, XRX and DHR in 2026) were counted as a full-year gap.
  Result: **223 of 231** doubled names agree within 5 points every year (was
  172); no name is more than one year apart. One-year differences remain for
  DHR, XRX, FMC and VTR around spin-offs/special dividends, shown honestly.

## Fresh-checkout check

A clean copy was made from tracked and new project files only (no local
`__pycache__`, logs or extra cache files). Command: `python tools/data_check.py`
inside the clean copy.

- **116 pass, 0 fail, 4 warn**.
- The extra two warnings are expected in a fresh checkout with no SEC company
  facts cache: `sec: no cached companyfacts file` and `app: only 0 cached filing`.
- Cached `facts_*.json` count stayed **1 before and 1 after**: the import guard
  still stops `data_check` from creating new facts cache files.

## Live functional checks

- Gemini plain-word screen builder: one live request returned a valid rule:
  `[P/E] < 15 AND [EV / EBIT] < 12 AND [F-Score (0-9)] >= 7 AND [Altman Z] > 3 AND [Interest Cov] > 5`.
- Gemini filing comparison: one live request compared two saved 10-Q filings
  and returned cited text.
- Watchlist end-of-day tool: checked against the latest saved scan; test
  watchlist hit gave target hit and 8-K flag rows with data dates.
- Candidate track: test rule logged matching names from the latest saved scan to
  a temporary CSV, not the frozen record.
- Streamlit server: started on the preview port; `/_stcore/health` returned `ok`
  and the page returned HTTP 200.

## Limits

- The live browser view was blocked by sign-in/admin, so the new UI was not
  clicked in a real browser. The offline render check drew the cold page and the
  saved-scan page without errors.
- Free data still does not contain a point-in-time fundamentals feed, the
  missing OTC prices or a full PEG/panel fill. These stay shown as gaps, not
  guessed.
