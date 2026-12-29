> Gemini model: `gemini-3.1-flash-lite` · 2026-12-29 18:38 UTC
> This is AI text, not a score, rating or advice.

### 1. Critique of the Plan
The primary risk is **Look-Ahead Bias via 13F timing**. Since 13F filings are reported 45 days after quarter-end and lack trade dates, we risk "buying" at the quarter-end price when the actual trade occurred weeks earlier or later. Additionally, "Investor Copycat" strategies often fail because they ignore the *intent* (e.g., Berkshire’s arbitrage vs. value plays). If we correlate returns to a 13F filing date without accounting for the reporting lag, we will overestimate alpha. We must use the *next-quarter-open* as the entry point to ensure the signal is actionable.

---

### 2. Worker Plan (4 Workers)
*   **Worker A (Investor Archeology):** Focuses on 13F/Historical filings. Reconstructs "Real-World Entry" by matching reported price to the stock's price range during the 45-day filing window.
*   **Worker B (Pullback Dynamics):** Focuses on the "off-high" signal. Investigates if specific types of pullbacks (e.g., RSI-oversold vs. 200-DMA proximity) improve the 15% off-high observation.
*   **Worker C (Valuation Anchors):** Tests fundamental floors (EY, FCF/EV, Book) specifically *only* when the price is near the 200-DMA.
*   **Worker D (Structure/Staging):** Tests "entry-gating"—using the frozen 4-signal mix as the *universe*, then applying dynamic filters (e.g., volatility-adjusted stops) to define the "Buy Zone."

---

### 3. Concrete Testable Ideas (10 per Worker)

#### Worker A: Investor Archeology (Focus: 13F/Trades)
1. **The Berkshire Lag:** Buy if Berkshire increases position by >10% in 13F; entry at next-quarter-open. *Fail: Alpha < 0.*
2. **Conviction Concentration:** Buy if top 5 holdings represent >60% of portfolio. *Fail: Sharpe < 0.5.*
3. **Munger’s "Fair Company" Rule:** Buy if ROIC > 15% + P/B < 1.5. *Fail: Fails Bonferroni.*
4. **Insider-Aligned:** Buy if 13F increase coincides with insider buy > $100k. *Fail: < 5 names/year.*
5. **The 3-Quarter Hold:** Buy if a manager holds for > 3 quarters. *Fail: Negative excess vs universe.*
6. **Sector Rotation:** Buy if 13F shows sector shift > 20%. *Fail: Beat-universe <= 50%.*
7. **The "New" Buy:** Buy only if the stock is a new entry in 13F. *Fail: Worst year < -15%.*
8. **Small-Cap Bias:** Buy only if 13F shows entry into small-cap (<$2B). *Fail: < 5 names/year.*
9. **Price-to-Report:** Buy if current price < reported 13F price. *Fail: Fails shuffle test.*
10. **The "Exit" Signal:** If a manager sells > 50%, trigger "WAIT" status. *Fail: No improvement in drawdown.*

#### Worker B: Pullback Dynamics (Focus: Price Path)
1. **The 15% Floor:** Buy if price is 15-25% off 52W high + above 200-DMA. *Fail: Fails Bonferroni.*
2. **Vol-Adjusted Dip:** Buy if drop is > 1.5 * annual volatility. *Fail: Fails halves test.*
3. **RSI-Floor:** Buy if 15% off high + 14D RSI < 40. *Fail: < 5 names/year.*
4. **200-DMA Bounce:** Buy if price is within 5% of 200-DMA. *Fail: Negative excess.*
5. **Momentum Recovery:** Buy if 12-1 momentum is positive but price is off-high. *Fail: Fails shuffle test.*
6. **The "Gap" Fill:** Buy if drop was caused by non-fundamental news (defined by news-flag). *Fail: No edge vs universe.*
7. **Volatility Compression:** Buy if 30-day ATR is at 52W low. *Fail: < 5 names/year.*
8. **The "Deep Value" Dip:** Buy if 30% off high + above 200-DMA. *Fail: Worst year < -15%.*
9. **Trend Strength:** Buy if 200-DMA is sloping up. *Fail: Fails halves test.*
10. **Mean Reversion:** Buy if price is 2 std-dev below 200-DMA. *Fail: Fails Bonferroni.*

#### Worker C: Valuation Anchors (Focus: Fundamentals)
1. **EY Floor:** Buy if EY > 8% + 15% off high. *Fail: Fails Bonferroni.*
2. **FCF Yield:** Buy if FCF/EV > 7% + 200-DMA. *Fail: < 5 names/year.*
3. **Graham-Lite:** Buy if P/E < 15 + P/B < 1.5. *Fail: Negative excess.*
4. **Accrual Quality:** Buy if Accruals < 5% of Assets. *Fail: Fails halves test.*
5. **Margin Expansion:** Buy if Gross Margin > Industry Avg + 15% off high. *Fail: Fails shuffle.*
6. **Debt-to-Equity Cap:** Buy if D/E < 0.5 + 200-DMA. *Fail: < 5 names/year.*
7. **Dividend Growth:** Buy if Yield > 2% + 10% off high. *Fail: Worst year < -15%.*
8. **Buyback Yield:** Buy if Buyback yield > 3%. *Fail: Fails Bonferroni.*
9. **Asset Turnover:** Buy if Turnover > 1.0. *Fail: Negative excess.*
10. **The "Safe Buy" Ratio:** Buy if Price < 0.8 * Fair Value (frozen). *Fail: Fails halves test.*

#### Worker D: Structure/Staging (Focus: Rule-Gating)
1. **The Core Gate:** Must be in "Core Quality" bucket + 15% off high. *Fail: Fails Bonferroni.*
2. **The 200-DMA Gate:** If price < 200-DMA, return "WAIT". *Fail: No edge vs universe.*
3. **Volatility Filter:** If 30-day vol > 40%, return "WAIT". *Fail: < 5 names/year.*
4. **The "Strict" Buy:** 15% off high + above 200-DMA + Quality Score > 75. *Fail: Fails halves test.*
5. **The 13F-Confirm:** 15% off high + 13F ownership > 5 managers. *Fail: Fails shuffle.*
6. **The "Safe" Floor:** Buy if price < 0.9 * 52W high. *Fail: Fails Bonferroni.*
7. **The "Wait" Trigger:** If 12-1 momentum < 0, return "WAIT". *Fail: No improvement.*
8. **The "Quality" Floor:** Quality Score > 50 is mandatory. *Fail: Negative excess.*
9. **The "Rebalance" Logic:** Rebalance quarterly instead of June. *Fail: Fails Bonferroni.*
10. **The "Stop" Logic:** If price drops 20% from entry, exit. *Fail: Fails shuffle.*

---

### 4. Lead Comparison Protocol
1. **Registration:** All 40 ideas are entered into `research/candidates.csv` with their specific formula.
2. **Testing:** Run all 40 against the 2010-2025 panel.
3. **Table:** A single summary table will be generated: `[Rule Name | Excess Return | Half-1 vs Half-2 | Bonferroni P-Value | Worst Year | Count per Year]`.
4. **Elimination:** Any rule that fails a single metric in the "Promising" or "Works" criteria is discarded.
5. **Iteration:** If zero rules pass, the Lead will identify the "closest" rule (e.g., high excess but high drawdown) and combine it with a secondary constraint (e.g., adding a vol-cap) for the next round. No "cherry-picking" allowed; the Bonferroni denominator must account for all 40 tests.
