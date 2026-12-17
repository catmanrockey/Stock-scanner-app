# Implementation note: research-only refined buy-zone view

Date: 2026-12-17. Status: **implemented as a non-scoring detail view.**
The frozen buy-zone rule, status, score, rank, bucket, action, alerts, ledgers,
downloads and saved scan are not changed.

## 1. Freeze-safe boundary

The implementation does not change:

- `Status`, `Action`, `Sell Reason`, `Composite Score`, `Quality Score`,
  `Quality Rank %`, `Bucket`, `Quality Gate`, `Gates`, `Rank`, `Sector Rank %`,
  `Safe Buy / Stop`, `Fair Value`, `Fair Value Gap %` or `Buy Zone Gap %` in any
  saved scan or live lookup.
- `tools/scoring.py`, `tools/quality_status.py`, `tools/signals.py`,
  `data/panel*.csv`, `data/whole_market_scan.csv.gz`,
  `data/snapshot_ledger.csv.gz`, or any existing frozen report.
- Alerts, paper ledger, snapshot ledger, CSV/Excel downloads, or the scan list.

Files changed:

1. New pure helper: `tools/refined_buyzone.py`.
2. `android_scanner_app.py`:
   - module flag `REFINED_BUYZONE_RESEARCH_VIEW = True`;
   - new render function `render_refined_buyzone_view(...)`;
   - call sites in `render_whole_stock_detail` and the live lookup result;
   - "highest saved close" wording with history start date and row count in
     `render_stock_changes`.
3. `scratch/buyzone_recommended_probe.py` now calls the same helper so the
   probe and the detail view cannot drift apart.

Set `REFINED_BUYZONE_RESEARCH_VIEW = False` to hide the section.

## 2. Helper API

`tools/refined_buyzone.py` exposes:

```python
evaluate(row, history=None, fair_value_methods=None) -> dict
```

- `row` is one saved or live scan row (dict-like, such as a pandas Series).
- `history` is optional saved price history. It may be the `price` dict from
  `tools/stock_changes.py` or a normalised dict with `history_high`,
  `history_high_date`, `history_rows`, `first_date`, `latest_date`,
  `latest_close` and `high_52`.
- `fair_value_methods` is the live lookup's `Fair Value Methods` list when
  present. The helper counts rows with `In median == "Yes"` and a numeric value.
  The saved scan falls back to parsing the `Valuation Model` label.

The helper never imports Streamlit, reads the network or writes a file. It does
not mutate `row`.

Key result fields:

| Key | Meaning |
|---|---|
| `ok` | Hard gates passed and a positive refined safe buy exists |
| `raw_label` | `CLEAN`, `LOW CONFIDENCE`, `WATCH`, `WAIT`, `DATA CONFLICT` or `BLOCKED` |
| `display_label` | UI label with a `Research:` prefix; never the exact frozen buy label |
| `confidence` | Confidence score, 0 to 100 |
| `refined_safe`, `old_safe` | Research safe buy and frozen safe buy |
| `required_mos`, `base_mos`, `extra_mos` | Margin of safety values as decimals |
| `highest_saved_close`, `highest_saved_date` | Saved-history ceiling and its date |
| `history_source`, `history_start`, `history_rows` | Provenance of the ceiling |
| `history_high_52`, `scan_high_52`, `high_gap_pct` | 52-week-high reconciliation |
| `price_gap_pct` | Scan price versus latest saved-history close |
| `hard_failures` | One plain reason per failed hard gate |
| `reasons` | Matched checks with `check`, `value`, `effect`, `plain_reading` |
| `missing_fields` | Missing confidence-only fields |
| `notes` | Plain source and limitation notes |

## 3. Formula and fail-closed rules

The formula is `recommended_formula.md` section 3.

- Hard gate: exact `Status == "IN BUY ZONE"`.
- Other hard gates: `Quality Gate == PASS`, `Bucket == Core Quality`,
  `Quality Score >= 50`, positive `Price`, `Fair Value` and `Safe Buy / Stop`,
  no blocking `Gates`, explicit false `Risk: Debt Danger`, allowed accounting
  flag, action or sell reason present, no Watch Risk / Exit Risk action, numeric
  `FCF/EV %`, numeric `ROIC Spread % >= 0`, `P/E > 0`, `200-DMA > 0`, numeric
  `12-1M Mom %`, not a falling knife, `Avg $ Vol 20D >= $1,000,000`, and a
  positive highest saved close (or 52-week-high proxy).
- Blank or malformed values fail closed. A blank accounting flag is never read
  as clean. A blank debt flag is never read as false.
- A missing numeric confidence field takes the worst penalty for that check.
  Missing fields are listed beside the reasons table. Interest coverage is not
  scored for financial companies because that check does not apply to them.
- The 70 and 45 confidence cutoffs are unchanged and provisional. The corrected
  sensitivity table is in `recommended_formula.md` section 3.5.
- The `Valuation Model` label only counts methods. The live `Fair Value Methods`
  list gives a better count when available; the spread is shown, not scored.
- The saved-history ceiling uses the term **highest saved close**, not
  "all-time high". The ceiling cap is disabled when saved history is under 10
  years old; the 52-week-high cap still applies.
- The scan price is the decision price. A scan-to-history close gap above 5%
  gives `Research: data conflict (price)`. A scan-to-history 52-week-high gap
  above 10% gives `Research: data conflict (52W high)`; a gap above 5% costs 5
  confidence points.
- The refined safe buy is never above the frozen safe buy. If the guard binds,
  the result says so and the frozen field is unchanged.

## 4. UI placement and fields

Saved whole-market detail:

```python
changes = render_stock_changes(row, allow_network=False, key_prefix="whole")
render_refined_buyzone_view(row, changes=changes, saved=True)
render_dividend_view(row, changes)
```

Live lookup:

```python
changes = render_stock_changes(res, allow_network=True, key_prefix="lookup")
render_refined_buyzone_view(
    res, changes=changes, saved=False,
    fair_value_methods=res.get("Fair Value Methods"),
)
render_dividend_view(res, changes)
```

Section title: **`🧪 Refined buy zone (research)`**.

The section shows:

- caption: research candidate only; frozen fields do not change;
- four metrics: `Research label`, `Confidence`, `Refined safe buy`,
  `Required margin of safety`;
- comparison line: frozen safe buy, research safe buy, percent change, and the
  frozen status;
- history line: `Highest saved close: $X on YYYY-MM-DD (N saved closes from
  START; source: saved daily)`, or the 52-week-high proxy note;
- label tone: `st.info` for clean / low confidence, `st.warning` for watch,
  wait, data conflict and blocked; never `st.success`;
- hard-gate result: `Hard gates: passed` or the failed reasons;
- expander `Why this research label`: check, value, effect and plain reading;
- expander `How this research label is calculated`: formula, cutoffs and the
  path to `recommended_formula.md`, with a clear "not validated" note.

The research label never uses the exact frozen buy label. The frozen status
metric above the section remains the only place that can show it.

## 5. Fail-closed behavior

| Situation | Research view result | Frozen fields |
|---|---|---|
| Helper fails to load | Caption naming `tools/refined_buyzone.py`; no label | Unchanged |
| Hard gate missing or fails | `Research: blocked (<reason>)`; no clean label | Unchanged |
| Saved history missing, 52W high present | 52W-high proxy, −5 confidence, note | Unchanged |
| Saved history and 52W high missing | `Research: blocked (missing saved price history)` | Unchanged |
| Refined safe buy missing or not positive | `Research: blocked (no refined safe buy)` | Unchanged |
| Price above refined safe buy | `Research: wait (above refined safe)` | Unchanged |
| Scan price gap over 5% | `Research: data conflict (price)` | Unchanged |
| 52-week-high gap over 10% | `Research: data conflict (52W high)` | Unchanged |
| Price at/below refined safe, confidence 45-69 | `Research: low confidence` | Unchanged |
| Price at/below refined safe, confidence < 45 | `Research: watch (valuation confidence)` | Unchanged |
| Price at/below refined safe, confidence >= 70 | `Research: clean` | Unchanged |
| Missing confidence input | Worst penalty for that check; field listed | Unchanged |
| Guard would raise safe buy above frozen safe buy | Cap at frozen safe buy; note | Unchanged |
| Render exception | `_swallow(...)`; caption only | Unchanged |

## 6. Checks

Run after changes:

```bash
.venv/bin/python tools/refined_buyzone.py --check
.venv/bin/python scratch/buyzone_recommended_probe.py
.venv/bin/python tools/render_check.py
.venv/bin/python tools/stock_changes.py --check
.venv/bin/python tools/data_check.py
.venv/bin/python -m py_compile android_scanner_app.py tools/refined_buyzone.py
git diff --check
```

The new helper check covers clean, low-confidence, wait, price conflict, 52-week
high conflict, every hard gate, falling knife, proxy history, missing history,
all historical caps, the no-loosening guard, no mutation, no forbidden research
label, and live `Fair Value Methods` counting.

## 7. Remaining limits

- This is a single-snapshot research label. It is not a return backtest.
- The confidence weights are judgment, not fitted.
- The saved scan has no analyst contributor count or dispersion. The live page
  shows method spread, but the saved scan only has the display label.
- Missing fields are penalized, but the stricter "cap confidence at 69" idea was
  not applied. It would move several clean names and needs its own validation.
- A true 20-year test still needs survivorship-free OHLCV and point-in-time
  fundamentals/analyst history.
- No frozen rule change should happen until a new out-of-sample sample clears
  the promotion bar in `recommended_formula.md` section 6.
