# Recommended refined buy-zone formula

Date: 2026-12-16. Updated 2026-12-17. **Research only for the frozen rule.**
The non-scoring detail view is now added behind `REFINED_BUYZONE_RESEARCH_VIEW = True`.
It does not change the frozen status, score, rank, bucket, action or buy zone.

This is the corrected final formula after the panel study, 20-year price study,
market-regime study, academic evidence, analyst-data probe, proxy backtest and
independent audit. It replaces the earlier `formula_candidate.md` for decision
making; the earlier file is kept as the first draft.

## 1. Bottom line

Keep the frozen buy-zone rule unchanged. The data available today cannot prove a
better rule:

- There is no true 20-year stock-by-stock price history. The useful broad price
  sample is 2010-2025, and the fundamental panels cover 2010-2025.
- The proxy backtest does not justify replacing the frozen mix or adding a
  universal gate. Quality above the yearly median helps mid and small caps but
  hurts large caps and raises the worst-year loss. Deep-drawdown recovery is a
  candidate filter, not a proven rule.
- The exact formula needs historical fair value, safe buy, analyst targets and
  point-in-time highs. Those fields do not exist in the saved history.

The useful improvement is a **strict, non-scoring confidence overlay on existing
`IN BUY ZONE` rows**. It can only label or downgrade a current buy. It never opens
a new name and never raises the old safe buy. It fixes the EZPW problem by
showing when the buy depends on the analyst target, sits near the highest saved
close, or has weak trend, volatility, quality or balance-sheet evidence.

## 2. What the research found

| Study | Main result | Effect on the formula |
|---|---|---|
| Panel, 2010-2025 | Frozen mix remains best in large caps. Quality above median is the only gate positive in all three universes, but it is worse in large caps and raises the worst-year loss in all three. No gate cuts drawdowns consistently. | Do not replace the frozen mix. Treat quality as a confidence input, not a universal hard gate. |
| Price history, 2010-2025 | Drawdown alone is weak. `drawdown >= 30% and price above the 200-day average` is the best price-only candidate, but it is fragile, right-tail driven, and has a t-stat near 2.0. | Use trend as a warning/falling-knife check, not a standalone buy signal. |
| Market regimes, 2000-2025 | Five major drawdowns: 2000-02 (-45.0%), 2007-09 (-50.3%), 2018 (-14.5%), 2020 (-20.2%), 2021-22 (-24.8%). Style leadership rotates sharply. No fixed 20-year cycle. | Keep the formula multi-factor. Do not hard-code a cycle or one style. |
| Academic evidence | Margin of safety 20-30% base, 35-50% for uncertain/cyclical names. Analyst targets are noisy; high dispersion is a warning. Quality, value-trap and falling-knife filters help. New factors need t > 3.0 and point-in-time data. | Scale margin of safety by confidence. Penalize analyst-target dependence. Add quality, trend and risk checks. |
| Analyst data probe | Free FMP returned HTTP 402 on 9 of 10 sampled buy-zone names. `Fair Value = Analyst Target` in 233 of 2,352 rows with both fields (9.9%), and 3 of 24 buys, because the median picks the target. | The free key cannot support a universe-wide analyst factor. Use the equality as a warning, not as proof the fair value is wrong. |
| Independent audit | The first candidate could open `Wait (risk watch)` names (JLL, CI, CVS), mixed scan and history prices, called a saved-history high an “all-time high”, and failed open on blank debt danger. | This corrected formula is a strict overlay on `IN BUY ZONE`, uses scan price for the decision, renames the high, and fails closed. |

## 3. Formula

### 3.1 Inputs

Use the saved scan fields:

- `Status`, `Bucket`, `Quality Gate`, `Quality Score`, `Gates`, `Action`, `Sell Reason`
- `Risk: Acc Flag`, `Risk: Debt Danger`, `Interest Cov`
- `Price`, `Fair Value`, `Analyst Target`, `Safe Buy / Stop`, `P/E`
- `FCF/EV %`, `ROIC Spread %`, `Debt / Equity`
- `52W High`, `200-DMA`, `12-1M Mom %`, `3Y Vol %`, `5Y Val Percentile`
- `Short % Float`, `Avg $ Vol 20D`, `Evidence Coverage %`, `Cap Tier`
- `Valuation Model` (used only to count methods; it is a proxy, not a measure of model spread)

Use saved daily price history only for:

- the **highest saved close**, its date, the history start date and the row count;
- the latest saved-history close, for a price reconciliation note.

The decision price is the scan `Price`, the same source the frozen rule uses.
This prevents an EVR-style flip when history close differs from the scan price.

Cross-source note: the scan `52W High` and `200-DMA` come from the scan, while
the highest saved close and the latest history close come from saved daily
prices. They can differ by a few percent and can be dated a few days apart. The
formula uses the scan fields for trend and the 52-week cap, and uses saved
history only for the saved-history ceiling and the reconciliation penalty. It
does not claim the two sources are identical. If the scan price differs from the
latest history close by more than 5%, the result is `Research: data conflict
(price)`.

Add a second cross-source check for the 52-week high. If the scan `52W High`
differs from the saved-history 52-week high by more than 5%, subtract 5
confidence points. If it differs by more than 10%, the result is `Research:
data conflict (52W high)`. The scan 52-week high still feeds the 52-week cap;
the mismatch is now visible and capped instead of hidden.

### 3.2 Hard gates: fail closed

If any gate fails, the result is `Research: blocked` with the failed reason(s).

```text
Status == "IN BUY ZONE"                 # strict overlay: never open a new name
Quality Gate == "PASS"
Bucket == "Core Quality"
Quality Score >= 50
Price > 0, Fair Value > 0, Safe Buy / Stop > 0
Gates == "PASS"
Risk: Debt Danger is explicitly False
Risk: Acc Flag in ("Clean", "Watch", "Pass", "OK")
Action or Sell Reason is present
Action is not "Watch Risk" or "Exit Risk"
FCF/EV % is numeric
ROIC Spread % is numeric and >= 0
P/E > 0
200-DMA > 0
not falling knife: Price >= 0.70 * 200-DMA OR 12-1M Mom % >= -20
Avg $ Vol 20D >= $1,000,000
```

If this formula is ever applied to rows that are not already `IN BUY ZONE`, it
must also require the exact current dip/growth trigger:

- Nonfinancial: `Price <= 0.90 * 52W High` (at least 10% below the 52-week high).
- Financial: `Price <= 0.95 * 52W High` (at least 5% below) **or** `EPS Growth % >= 8`.

For now, the research overlay is only allowed on existing `IN BUY ZONE` rows.

### 3.3 Confidence score: start at 100 and add every match

Clamp to 0-100.

| Check | Condition | Adjustment |
|---|---|---:|
| Valuation methods | 0 methods | -40 |
| Valuation methods | 1 method | -30 |
| Valuation methods | 2 methods | -15 |
| Valuation methods | 4 or more methods | +5 |
| Analyst dependence | `Fair Value` equals `Analyst Target` within 2% and 1 method | -35 |
| Analyst dependence | Same, 2 methods | -25 |
| Analyst dependence | Same, 3 or more methods (median proxy) | -15 |
| Analyst dependence | `Fair Value` within 10% of `Analyst Target` | -5 |
| Analyst dependence | `Analyst Target` missing | -5 |
| Saved-history ceiling | No saved history; 52-week high proxy used | -5 |
| Saved-history ceiling | Saved history under 10 years | -5 |
| Saved-history ceiling | `Safe Buy / Stop > highest saved close` and history >= 10 years | -35 |
| Saved-history ceiling | `Price < 0.70 * highest saved close` and `Safe Buy / Stop > 0.85 * highest saved close` | -20 |
| Saved-history ceiling | `Safe Buy / Stop > 52W High` | -15 |
| Saved-history ceiling | `Price < 0.80 * highest saved close` and `Safe Buy / Stop > 0.90 * highest saved close` | -10 |
| 52-week high reconciliation | Scan `52W High` differs from saved-history 52-week high by more than 5% | -5 |
| Price reconciliation | Scan price differs from latest history close by more than 2% | -5 |
| Price reconciliation | Same, more than 5% | -10 |
| Trend | `Price < 0.80 * 200-DMA` | -10 |
| Trend | `Price < 200-DMA` and `12-1M Mom % < 0` | -5 |
| Volatility | `3Y Vol % > 45` | -15 |
| Volatility | `3Y Vol % > 35` | -10 |
| Volatility | `3Y Vol % > 30` | -5 |
| Size | `Cap Tier == "Small-Cap"` | -5 |
| Size | `Cap Tier == "Unknown"` | -10 |
| Evidence coverage | `Evidence Coverage % < 70` | -15 |
| Evidence coverage | `Evidence Coverage % < 85` | -5 |
| Liquidity | `Avg $ Vol 20D < $2,000,000` | -10 |
| Liquidity | `Avg $ Vol 20D < $5,000,000` | -5 |
| Own-history valuation | `5Y Val Percentile <= 20` | +5 |
| Own-history valuation | `5Y Val Percentile >= 80` | -5 |
| Quality | `Quality Score >= 80` | +5 |
| Quality | `Quality Score < 60` | -10 |
| Leverage | `Debt / Equity > 10` | -30 |
| Leverage | `Debt / Equity > 5` | -20 |
| Leverage | `Debt / Equity > 2` | -10 |
| Cash flow | `FCF/EV % < 0` | -10 |
| Accounting | `Risk: Acc Flag == "Watch"` | -10 |
| Interest coverage | Missing, nonfinancial only | -5 |
| Short interest | `Short % Float > 30` | -10 |
| Short interest | `Short % Float > 20` | -5 |
| Momentum | `12-1M Mom % < -30` | -10 |
| Momentum | `12-1M Mom % > 20` | +5 |

Notes:

- The earlier draft had an unreachable `-20` row for a blank accounting flag.
  Blank accounting flags now fail the hard gate. The `-20` row is removed.
- Negative `ROIC Spread %` now fails the hard gate, so it is not also a
  confidence penalty.
- The `Valuation Model` label counts methods that entered the median. It does
  not measure how far apart the methods are. The live lookup's `Fair Value
  Methods` list is used to count the methods that entered the median when
  available; the spread itself is shown on the page, not scored.
- `Fair Value = Analyst Target` is a median-proxy warning. It is not proof that
  the fair value is wrong. The penalty is smaller when 3+ methods entered the
  median because other models may be close to the target.
- A missing numeric confidence field takes the worst penalty for that check.
  For example, a missing `5Y Val Percentile` costs 5 points and a missing
  `Short % Float` costs 10 points. A blank is never treated as zero or neutral.
  The list of missing fields is shown beside the reasons table.
- Interest coverage is not scored for financial companies because that check
  does not apply to them.

### 3.4 Margin of safety and refined safe buy

Base margin of safety, same as the current rule:

| Type | Large / Mid | Small / Unknown |
|---|---:|---:|
| Financial | 15% | 18% |
| Nonfinancial | 22% | 25% |

Add an uncertainty premium:

```text
extra_mos    = (100 - confidence) / 100 * 0.20
required_mos = min(0.45, base_mos + extra_mos)
refined_safe = Fair Value * (1 - required_mos)
```

The 45% cap is now active: 25% base + 20% maximum extra = 45%.

Saved-history ceiling cap, applied only when saved history is at least 10 years
old:

```text
if refined_safe > highest_saved_close:
    refined_safe = 0.90 * highest_saved_close
elif Price < 0.70 * highest_saved_close and refined_safe > 0.85 * highest_saved_close:
    refined_safe = 0.85 * highest_saved_close
elif 52W High > 0 and refined_safe > 52W High:
    refined_safe = 0.95 * 52W High
```

If saved history is shorter than 10 years, do not use the highest saved close as
a ceiling. Apply only the 52-week-high cap and subtract 5 confidence points.

Finally, enforce the strict-overlay rule:

```text
refined_safe = min(refined_safe, old_safe_buy)
```

The refined safe buy can never be higher than the current safe buy.

Use the term **highest saved close**, not “all-time high.” Show its date, the
history start date and the row count beside it. For EZPW, the saved file starts
2011-01-03, so $38.07 is the highest close since 2011, not a proven all-time
high.

### 3.5 Research labels

| Condition | Research label |
|---|---|
| Any hard gate fails | `Research: blocked (<reason>)` |
| Refined safe buy is missing or not positive | `Research: blocked (no refined safe buy)` |
| `Price > refined_safe` | `Research: wait (above refined safe)` |
| Scan price differs from latest history close by more than 5% | `Research: data conflict (price)` |
| Scan 52-week high differs from saved-history 52-week high by more than 10% | `Research: data conflict (52W high)` |
| `Price <= refined_safe` and confidence >= 70 | `Research: clean` |
| `Price <= refined_safe` and 45 <= confidence < 70 | `Research: low confidence` |
| `Price <= refined_safe` and confidence < 45 | `Research: watch (valuation confidence)` |

The labels never use the exact phrase `IN BUY ZONE`. The frozen status, score,
rank, bucket, action, alerts, ledgers and downloads do not change.

The 70 and 45 confidence cutoffs are provisional. Show the continuous
confidence score and the reason list so the user can see the margin.

Sensitivity on the corrected 24-row snapshot, keeping the low-confidence floor
at 45 and the 6 wait rows plus 3 data-conflict rows out of the buy bands:

| Clean-buy floor | Clean buys | Low-confidence buys | Watch buys |
|---|---:|---:|---:|
| 75 | 10 | 2 | 3 |
| 70 (current) | 12 | 0 | 3 |
| 65 | 12 | 0 | 3 |
| 60 | 12 | 0 | 3 |

Low-confidence floor sensitivity with clean floor at 70:

| Low-confidence floor | Low-confidence buys | Watch buys |
|---|---:|---:|
| 45 (current) | 0 | 3 |
| 35 | 1 | 2 |
| 30 | 3 | 0 |

The cutoffs are still a judgment call, not a fitted result. Show the continuous
confidence score first and let the reasons table explain the margin.

## 4. Current scan result: 24 existing buy-zone rows

Run: `.venv/bin/python scratch/buyzone_recommended_probe.py`

| Research label | Count | Names |
|---|---:|---|
| `Research: clean` | 12 | BBY, ADBE, LOPE, MCY, SEIC, UNH, FCFS, EVR, BRC, UHS, BR, ENS |
| `Research: wait (above refined safe)` | 6 | AYI, MAT, BMY, GOOG, GOOGL, HAL |
| `Research: watch (valuation confidence)` | 3 | HRB, EZPW, PRDO |
| `Research: data conflict (price)` | 3 | ACN, ALV, SAIC |
| `Research: low confidence` | 0 | none |

No new names were opened. JLL, CI and CVS are now blocked because they are not
`IN BUY ZONE` and carry a `Watch Risk` action. All 24 refined safe buys are at or
below the old safe buy.

Changes from the earlier snapshot after the follow-up fixes:

- **HAL** now shows `Research: wait (above refined safe)`. Its missing 5-year
  valuation percentile used to be skipped; it now costs 5 confidence points.
  The refined safe buy falls to $27.36, just under the $27.53 scan price.
- **GOOG** drops from confidence 60 to 50 for missing short interest; its label
  stays `Research: wait (above refined safe)`.
- **UNH** (7.1% 52-week-high gap) and **HRB** (6.9%) each lose 5 confidence
  points for the cross-source gap. Their labels stay clean and watch.
- **BRC** drops from confidence 85 to 80 for a missing confidence input; it
  stays clean.
- **PRDO** and **HRB** keep their watch labels, and their refined safe buys now
  follow the documented cap order.

### EZPW

| Field | Value |
|---|---:|
| Scan price | $23.65 |
| Old safe buy | $34.44 |
| Refined safe buy | $28.56 |
| Fair value / analyst target | $42.00 / $42.00 |
| Highest saved close | $38.07 on 2011-07-07 (history starts 2011-01-03, 4,011 rows) |
| Confidence | 30 |
| Research label | `Research: watch (valuation confidence)` |

Reasons: fair value equals the analyst target (median proxy), the safe buy is
near the highest saved close in a deep drawdown, price is more than 20% below the
200-day average, volatility is above 35%, the company is small-cap, quality is
below 60, and the scan price differs from the latest history close by 2.7%.

The refined safe buy falls from $34.44 to $28.56. The current price is still
below it, so the formula does not call EZPW expensive. It says the valuation case
is too dependent on the target and the saved-history ceiling to call it a clean
buy.

## 5. What is not proven

- The exact formula cannot be backtested on the saved history. There is no
  historical fair value, safe buy, analyst target, quality score or point-in-time
  all-time high.
- The proxy tests cover 2010-2025, not 20 years. A true 20-year study needs
  survivorship-free daily OHLCV with delisted names and point-in-time
  fundamentals.
- The confidence weights are judgment, not fitted. Fitting them on the same
  2010-2025 panel would be a new method search and would break the research
  freeze.
- The current scan is one snapshot. A smaller or cleaner list is not proof of
  higher returns.
- The free analyst key cannot support a universe-wide analyst factor. The app
  targets come from Yahoo; the saved scan has one target per ticker, not
  contributor count or dispersion.
- The saved-history high is not a true all-time high for many names. Show the
  start date; do not use the cap when history is under 10 years.
- A new factor should clear t > 3.0, include costs and delisted names, and be
  tested out of sample before any frozen rule change.

## 6. Recommended next work

1. Review the non-scoring detail view in saved detail and live lookup. Confirm
   that EZPW still shows frozen `IN BUY ZONE` and the research label says
   `Research: watch (valuation confidence)`.
2. Acquire a real 20-year survivorship-free OHLCV file and point-in-time
   fundamentals/analyst history. Low-cost candidates: Sharadar, Tiingo
   fundamentals, Norgate; for analyst revisions: Benzinga/Massive, Finnhub
   Estimate-1/2, LSEG, FactSet or Zacks. These need paid or wider keys; the free
   probes in this folder could not cover the universe.
3. Pre-register one narrow test before looking at more data: the strict overlay
   on a new point-in-time sample, with the 8-name floor, 10 bp a side, both
   halves, worst-year loss and drawdown. Do not tune the confidence weights on
   the same 2010-2025 panel.
4. Keep the formula as a non-scoring research label until a new sample clears
   t > 3.0 with costs and delisted names. Only then should the owner consider
   changing the frozen buy-zone rule.

## 7. Files

- `tools/refined_buyzone.py`: pure helper used by the probe and the detail view.
- `scratch/buyzone_recommended_probe.py`: corrected probe used for section 4.
- `reports/buyzone_research/followup_fixes.md`: follow-up changes and checks.
- `reports/buyzone_research/formula_audit.md`: independent audit and gaps.
- `reports/buyzone_research/panel_analysis.md`: 2010-2025 panel study.
- `reports/buyzone_research/price_history.md`: 2010-2025 price study.
- `reports/buyzone_research/market_regimes.md`: 2000-2025 market regimes.
- `reports/buyzone_research/academic_evidence.md`: academic and industry evidence.
- `reports/buyzone_research/analyst_sources.md`: analyst and institutional data sources.
- `reports/buyzone_research/analyst_data_probe.md`: live FMP probe.
- `reports/buyzone_research/data_inventory.md`: data coverage and gaps.
- `reports/buyzone_research/formula_backtest.md`: proxy backtest.
- `reports/buyzone_research/implementation_plan.md`: freeze-safe integration plan.
