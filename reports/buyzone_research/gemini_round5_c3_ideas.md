> Gemini model: `gemini-3.1-flash-lite` · 2026-12-29 20:24 UTC
> This is AI text, not a score, rating or advice.

### 1. Analysis of Failure: The Mid-Cap Drag
The "Frozen Mix + 10% off-high" rule likely fails in mid-caps because it conflates **value-driven mean reversion** with **structural deterioration**. In large caps, a 10% dip from the 52W high is often a liquidity-driven correction of a high-quality name. In mid-caps, a 10% dip is frequently the start of a fundamental decay cycle (e.g., margin compression, loss of competitive moat) that the "Frozen Mix" (based on annual snapshots) captures too slowly. The "Frozen" annual data is stale for mid-caps, which are more sensitive to quarterly earnings volatility.

**Test:** Compare the "Frozen Mix" performance against a "Rolling Quarterly" version of the same factors. If the rolling version outperforms the frozen version in mid-caps, the failure is a latency issue. If it fails to outperform, the failure is a risk-profile mismatch (the frozen factors do not capture mid-cap specific risk premiums like liquidity or credit spreads).

---

### 2. Cycle 3: 10 Fresh, Testable Ideas

*Constraints: No price-only filters, no 200-DMA/52W-high caps, no simple "off-high" triggers.*

1.  **13F Institutional "Conviction" Delta:** Frozen quintile names where the *aggregate* number of "Top 22" investors increased by >10% in the last 2 quarters, despite the price being down >10% from the 52W high. (Tests: Does institutional accumulation mitigate fundamental decay?)
2.  **Short-Interest "Capitulation" Signal:** Frozen quintile names with >15% short interest that saw a >20% *decrease* in short interest over the last 3 months. (Tests: Does short-covering provide the catalyst for mean reversion?)
3.  **The "Cash-Flow Yield" Spread:** Frozen quintile names where (Free Cash Flow / Market Cap) is > (10-Year Treasury Yield + 3%). (Tests: Does an absolute yield hurdle outperform relative valuation?)
4.  **Insider "Cluster" Buying:** Frozen quintile names with at least 3 distinct insiders buying shares in the open market within the last 90 days. (Tests: Does insider signaling override the "stale" annual snapshot?)
5.  **Operating Margin Expansion vs. Price:** Frozen quintile names where the quarterly Operating Margin has expanded for 3 consecutive quarters, but the stock price is down >5% YTD. (Tests: Does fundamental improvement during price weakness signal a mispricing?)
6.  **Accruals Quality Reversal:** Frozen quintile names that switched from "high accruals" (negative signal) to "low accruals" in the most recent quarter. (Tests: Does earnings quality improvement drive re-rating?)
7.  **Sector-Neutral "Relative Strength" of Fundamentals:** Frozen quintile names that rank in the top 10% of their specific GICS sector for ROIC, but are in the bottom 25% of their sector for Price-to-Book. (Tests: Does sector-relative valuation isolate mispriced quality?)
8.  **The "Debt-Service" Floor:** Frozen quintile names where (EBITDA / Total Interest Expense) > 8.0 AND Total Debt / Equity < 0.5. (Tests: Does financial solvency act as a "safe zone" for value plays?)
9.  **Institutional "Cost-Basis" Cushion:** Frozen quintile names currently trading within 5% of the estimated volume-weighted average cost of the "Top 22" investors. (Tests: Does buying at the "institutional floor" provide a safety net?)
10. **The "Recovery" Momentum:** Frozen quintile names that have reclaimed their 50-day moving average from below in the last 30 days, provided the 50-day is now sloping upward. (Tests: Does technical confirmation of a trend-change filter out "value traps"?)

**Failure condition for all:** If the strategy shows a negative return in either the large-cap or mid-cap panel, or fails the Bonferroni p-test, it is rejected.

---

### 3. Worker Plan

**Team:**
*   **Worker A (Fundamental/Institutional):** Focuses on Ideas 1, 4, 6, 8, 9. Responsible for 13F/Insider data mapping and balance sheet sanity checks.
*   **Worker B (Quantitative/Sector):** Focuses on Ideas 2, 3, 5, 7, 10. Responsible for sector-neutralization and technical/momentum overlays.

**Execution:**
1.  **Phase 1 (Days 1-3):** Build the data pipelines for the 10 ideas using the monthly/quarterly panel (abandoning the annual-only snapshot constraint where necessary).
2.  **Phase 2 (Days 4-7):** Run each idea against the 2010-2025 panel. Calculate CAGR, Max Drawdown, and "Beat Universe" percentage.
3.  **Phase 3 (Days 8-10):** Apply the `tools/safe_buy_eval.py` strict criteria.
4.  **Comparison:** Use a "Performance Matrix" where each idea is scored on:
    *   *Stability:* (Excess return in both halves).
    *   *Breadth:* (Average names per year > 5).
    *   *Risk:* (Worst year > -15%).
    *   *Consistency:* (Win rate vs. Universe).

**Fairness Constraint:** All 10 ideas must be evaluated using the same look-ahead-free logic (using only data available at the time of the hypothetical decision). No "optimization" of thresholds; use the logic as defined in the list above.
