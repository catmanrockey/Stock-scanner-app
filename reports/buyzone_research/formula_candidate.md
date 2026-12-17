# Candidate formula: confidence-adjusted buy zone

> **Superseded for decision making by `recommended_formula.md`.** The first draft
> was found by `formula_audit.md` to be not a strict overlay: it could open
> `Wait (risk watch)` names and mixed scan and saved-history prices. Keep this
> file as the first draft and see the audit and the corrected final formula.

Date: 2026-12-16. Status: **research candidate only. Not applied to the app.**

This formula is a stricter overlay on the current buy-zone rule. It never raises
the safe buy above the current rule. It lowers the safe buy when the valuation is
uncertain, and it adds a confidence label.

The 2010-2025 panel and the frozen signals, weights, scores, ranks, buy-zone
tests and reports are not changed. This report does not promote a new method.

## 1. What the formula is trying to fix

The current rule asks three main questions:

1. Is quality good enough?
2. Is the price at or below fair value times a fixed margin of safety?
3. Has the price dipped enough from its 52-week high?

EZPW passes those questions, but its safe buy (`$34.44`) is 90.5% of its all-time
high (`$38.07`) and its fair value (`$42.00`) is exactly the analyst target. The
current rule does not ask how much the fair value depends on one method, or
whether the safe buy sits near an old ceiling.

The candidate adds five checks:

- **Valuation confidence:** how many methods support fair value, and whether
  fair value is just the analyst target.
- **Margin of safety adjusted for uncertainty:** a lower-confidence name needs a
  larger discount.
- **Historical ceiling:** a safe buy above the all-time high, or near an old high
  during a deep drawdown, gets a penalty and a cap.
- **Trend / falling knife:** a severe downtrend can block a new buy.
- **Size, volatility, liquidity and risk:** small or noisy names need more
  evidence or a larger discount.

## 2. Inputs

All inputs are already in `data/whole_market_scan.csv.gz`:

- `Price`, `Fair Value`, `Analyst Target`, `Safe Buy / Stop`
- `Valuation Model`, `Quality Score`, `Quality Gate`, `Bucket`, `Gates`
- `Evidence Coverage %`, `Cap Tier`, `Sector`, `Industry`
- `P/E`, `FCF/EV %`, `ROIC Spread %`, `Debt / Equity`
- `52W High`, `52W Low`, `200-DMA`, `200 Trend`
- `3Y Vol %`, `12-1M Mom %`, `5Y Val Percentile`
- `Short % Float`, `Avg $ Vol 20D`
- `Action`, `Sell Reason`, `Risk: Acc Flag`, `Risk: Debt Danger`
- `Interest Cov`

One input comes from saved daily prices: the **all-time high close** and its date.
The probe reads it through `tools/stock_changes.py`. If no saved daily history
exists, the formula uses `52W High` as a proxy and subtracts 5 confidence points.
The current 24 buy-zone rows all had saved daily history.

## 3. Exact formula

### 3.1 Hard gates (fail closed)

If any gate fails, the result is `WAIT` with the first reason. No confidence score
can open a buy.

```text
quality_gate_ok   = Quality Gate == "PASS"
core_ok           = Bucket == "Core Quality"
quality_ok        = Quality Score >= 50
price_ok          = Price > 0
fair_ok           = Fair Value > 0
safe_ok           = Safe Buy / Stop > 0
risk_gates_ok     = Gates == "PASS"
debt_ok           = Risk: Debt Danger is False
accounting_ok     = Risk: Acc Flag in ("Clean", "Watch", "PASS", "OK")
evidence_ok       = Action or Sell Reason is present
fcf_ok            = FCF/EV % is a number
roic_ok           = ROIC Spread % is a number
earnings_ok       = P/E > 0
trend_ok          = 200-DMA > 0 and NOT (Price < 0.70 * 200-DMA and 12-1M Mom % < -20)
liquidity_ok      = Avg $ Vol 20D >= $1,000,000
```

Notes:

- `Risk: Acc Flag = "Watch"` is allowed here but costs 10 confidence points.
  `Red Flag`, `Insufficient Data` or a blank value fails closed.
- A nonfinancial name with missing interest coverage is allowed but costs 5
  confidence points. Financial names are not penalised for missing interest
  coverage.
- The old safe-buy check is replaced by the **refined safe buy** in section 3.4.
  Because the refined safe buy is never higher than the old safe buy, this is a
  tightening, not a loosening.

### 3.2 Confidence score (0 to 100)

Start at 100 and apply every row that matches. Clamp to 0-100.

| Check | Condition | Adjustment |
|---|---|---:|
| Valuation methods | 0 methods | -40 |
| Valuation methods | 1 method | -30 |
| Valuation methods | 2 methods | -15 |
| Valuation methods | 3 methods | 0 |
| Valuation methods | 4 or more methods | +5 |
| Analyst dependence | `abs(Fair Value / Analyst Target - 1) <= 0.02` | -35 |
| Analyst dependence | `abs(Fair Value / Analyst Target - 1) <= 0.10` | -10 |
| Historical ceiling | `Safe Buy / Stop > all-time high` | -35 |
| Historical ceiling | `Price < 0.70 * ATH` and `Safe Buy / Stop > 0.85 * ATH` | -20 |
| Historical ceiling | `Safe Buy / Stop > 52W High` | -15 |
| Historical ceiling | `Price < 0.80 * ATH` and `Safe Buy / Stop > 0.90 * ATH` | -10 |
| Historical proxy | ATH missing; `52W High` used instead | -5 |
| Trend | `Price < 0.70 * 200-DMA` and `12-1M Mom % < -20` | -20 |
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
| Returns | `ROIC Spread % < 0` | -10 |
| Accounting | `Risk: Acc Flag == "Watch"` | -10 |
| Accounting | `Risk: Acc Flag` is `Red Flag`, `Insufficient Data` or blank | -20 |
| Interest coverage | missing, nonfinancial only | -5 |
| Short interest | `Short % Float > 30` | -10 |
| Short interest | `Short % Float > 20` | -5 |
| Momentum | `12-1M Mom % < -30` | -10 |
| Momentum | `12-1M Mom % > 20` | +5 |

The method count is read from the saved `Valuation Model` label. For example,
`Median of P/E model, P/B model and analyst target` counts as 3 methods. The
label does not hold the actual method values in the saved scan. A future version
should use the saved `Fair Value Methods` spread (`(max - min) / median`) when it
is available.

### 3.3 Required margin of safety and refined safe buy

Base margin of safety (same as the current rule):

| Type | Large / Mid | Small / Unknown |
|---|---:|---:|
| Financial | 15% | 18% |
| Nonfinancial | 22% | 25% |

Then add an uncertainty premium:

```text
extra_mos      = (100 - confidence) / 100 * 0.18
required_mos   = min(0.45, base_mos + extra_mos)
refined_safe   = Fair Value * (1 - required_mos)
```

Historical caps, applied after the confidence discount:

```text
if ATH > 0:
    if refined_safe > ATH:
        refined_safe = 0.90 * ATH
    elif Price < 0.70 * ATH and refined_safe > 0.85 * ATH:
        refined_safe = 0.85 * ATH
    elif 52W High > 0 and refined_safe > 52W High:
        refined_safe = 0.95 * 52W High
```

The result is rounded to cents. `required_mos` is capped at 45% so a very low
confidence name is not given a safe buy near zero.

### 3.4 Decision table

| Condition | Result |
|---|---|
| Any hard gate fails | `WAIT (<first failed gate>)` |
| Refined safe buy is missing or not positive | `WAIT (no refined safe buy)` |
| `Price > refined_safe` | `WAIT (above refined safe buy)` |
| `Price <= refined_safe` and `confidence >= 70` | `IN BUY ZONE` |
| `Price <= refined_safe` and `45 <= confidence < 70` | `BUY ZONE - LOW CONFIDENCE` |
| `Price <= refined_safe` and `confidence < 45` | `WATCH (valuation confidence)` |

The clean-buy floor is 70, not 50 or 65. This is deliberate: the current quality
gate can open a name with a score of 50, but a refined buy zone should require
stronger valuation evidence than the minimum quality bar.

## 4. Validation on the current scan

The probe ran on the 24 rows that are `IN BUY ZONE` in
`data/whole_market_scan.csv.gz`. It did not open any new names. Every refined
safe buy is at or below the current safe buy.

| Result | Count |
|---|---:|
| `IN BUY ZONE` | 10 |
| `BUY ZONE - LOW CONFIDENCE` | 5 |
| `WATCH (valuation confidence)` | 3 |
| `WAIT (above refined safe buy)` | 6 |

| Ticker | Confidence | Old safe | New safe | Result |
|---|---:|---:|---:|---|
| BBY | 100 | $94.25 | $94.25 | IN BUY ZONE |
| HRB | 40 | $70.59 | $55.74 | WATCH (valuation confidence) |
| AYI | 85 | $309.76 | $299.04 | WAIT (above refined safe buy) |
| EZPW | 15 | $34.44 | $28.01 | WATCH (valuation confidence) |
| ADBE | 85 | $332.49 | $320.98 | IN BUY ZONE |
| LOPE | 70 | $150.87 | $140.43 | IN BUY ZONE |
| MCY | 70 | $95.20 | $89.15 | IN BUY ZONE |
| PRDO | 40 | $41.91 | $35.87 | WATCH (valuation confidence) |
| SEIC | 100 | $98.84 | $98.84 | IN BUY ZONE |
| ACN | 100 | $257.07 | $257.07 | IN BUY ZONE |
| UNH | 60 | $366.19 | $332.38 | WAIT (above refined safe buy) |
| ALV | 100 | $127.93 | $127.93 | IN BUY ZONE |
| FCFS | 60 | $209.67 | $191.91 | BUY ZONE - LOW CONFIDENCE |
| SAIC | 55 | $181.19 | $162.37 | BUY ZONE - LOW CONFIDENCE |
| MAT | 65 | $15.53 | $14.28 | BUY ZONE - LOW CONFIDENCE |
| BMY | 80 | $54.96 | $52.42 | WAIT (above refined safe buy) |
| EVR | 55 | $300.47 | $271.84 | WAIT (above refined safe buy) |
| BRC | 80 | $90.05 | $85.89 | IN BUY ZONE |
| HAL | 55 | $31.38 | $28.12 | BUY ZONE - LOW CONFIDENCE |
| UHS | 85 | $207.01 | $199.84 | IN BUY ZONE |
| GOOG | 60 | $269.55 | $244.66 | WAIT (above refined safe buy) |
| GOOGL | 60 | $269.55 | $244.66 | WAIT (above refined safe buy) |
| BR | 100 | $195.70 | $195.69 | IN BUY ZONE |
| ENS | 65 | $190.28 | $174.90 | BUY ZONE - LOW CONFIDENCE |

Key changes:

- **HRB** and **PRDO** had safe buys above their all-time highs. They become
  `WATCH`.
- **EZPW** falls to confidence 15 and becomes `WATCH`.
- **UNH, GOOG, GOOGL, AYI, BMY, EVR** fail the new price-versus-refined-safe-buy
  check and become `WAIT`.
- **SAIC** has a safe buy above its all-time high and drops to low confidence.
- **FCFS, MAT, HAL, ENS** remain cheap but fall below the clean-buy confidence
  floor, so they become low-confidence buys.

## 5. EZPW worked example

Saved scan inputs:

- Price: **$23.65**
- Fair value: **$42.00**
- Analyst target: **$42.00**
- Old safe buy: **$34.44**
- Valuation model: **Median of P/E model, P/B model and analyst target**
- All-time high close: **$38.07** on 2011-07-07
- 52-week high: **$37.13**
- 200-DMA: **$29.98**
- 3-year volatility: **35.2%**
- Quality score: **51.4**
- Short % float: **29.0%**
- 12-1 momentum: **+32.5%**
- 5-year valuation percentile: **5**

Confidence:

```text
Start                                     100
3 valuation methods                         0
Fair value equals analyst target          -35
Price < 70% ATH and safe > 85% ATH        -20
Price < 80% of 200-DMA                    -10
3Y volatility > 35%                       -10
Small cap                                  -5
5Y valuation percentile <= 20              +5
Quality < 60                              -10
Short float > 20%                          -5
12-1 momentum > 20%                        +5
------------------------------------------------
Confidence                                 15
```

The P/E model is about `$28.88`, the P/B model about `$47.04`, and the analyst
target is `$42.00`. The median picks the analyst target. That is why the fair
value and the safe buy are high.

Refined safe buy:

```text
Base MOS, financial small cap              18.0%
Uncertainty premium, confidence 15         15.3%
Required MOS                               33.3%
Fair value * (1 - 0.333)                  $28.01
Historical cap, 0.85 * $38.07             $32.36  (not binding)
Price vs refined safe buy                 $23.65 <= $28.01  (cheap)
Confidence 15 < 45                        WATCH (valuation confidence)
```

So the formula does not call EZPW expensive. It says the current price is below
the refined safe buy, but the valuation case is too dependent on the analyst
target and too close to the old high to call it a clean buy. The old safe buy
falls from `$34.44` to `$28.01`, a 18.7% cut.

## 6. Limitations

- This is a **single-snapshot validation** on 24 current buy-zone rows. It is not
  a return backtest. A smaller buy list is not proof of better returns.
- The confidence weights are judgment, not fitted. Fitting them on the same
  2010-2025 panel would be a new method search and would break the research
  freeze.
- The all-time high is from saved daily history with adjusted closes. For a
  historical backtest, the all-time high must be computed only from prices known
  before the test date, or it is look-ahead.
- The saved scan has only the `Valuation Model` label, not the method values. The
  method count and the analyst-target gap are proxies for true model agreement.
- The current scan is survivorship-limited: it lists today's names and their
  saved history. A 20-year study must use the delisted names and the point-in-time
  panel, not only today's tickers.
- The formula uses a hard cut at confidence 70 and 45. Small changes near those
  lines can flip a name. The report shows the score so the user can see why.
- It does not use the 20-year price-history study, the panel study, or the
  analyst-source study that other workers are running. It should be combined
  with those results before any app change.

## 7. Recommended next tests

1. Compute the same confidence score on the 2010-2025 panel and on the 20-year
   price history. Use point-in-time ATH and only data known at each date.
2. Test whether the clean-buy list beats the old buy-zone list after costs, and
   whether it has lower drawdowns. Report year-by-year results and both halves.
3. Compare the current fixed 15%/18%/22%/25% margins with a small, pre-written
   set of alternatives. Do not search many weights on the same 16 years.
4. If the result survives, add it as a **non-scoring** detail label first. Keep
   the frozen score, rank and buy-zone status unchanged until the forward record
   or a point-in-time sample supports a rule change.
5. Use the live lookup's `Fair Value Methods` spread when available, so method
   disagreement is measured directly instead of inferred from the label.

## 8. Files

- Probe script: `scratch/buyzone_formula_probe.py`
- This report: `reports/buyzone_research/formula_candidate.md`

Run the probe with:

```bash
.venv/bin/python scratch/buyzone_formula_probe.py
```
