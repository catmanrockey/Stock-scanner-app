> Gemini model: `gemini-3.1-flash-lite` · 2026-12-29 13:54 UTC
> This is AI text, not a score, rating or advice.

This proposal shifts focus from "static factor combinations" (which have failed to produce robust alpha) toward **state-dependent filters**. Since your hard gates have consistently thinned the sample size to the point of noise, these suggestions rely on **conditional overlays**—rules that only activate when the "regime" is favorable.

### A. Mechanisms Not Yet Covered
1.  **Volatility-Adjusted Momentum (Drift):** You have 12-1 momentum, but not the *quality* of that momentum. Stocks that climb via steady, low-volatility gains (low "idiosyncratic volatility") behave differently than those that gap up on news.
2.  **Cross-Sectional Dispersion:** When fundamental valuation spreads are wide, value strategies work; when they are narrow, they don't. You are likely testing in regimes where value was compressed.
3.  **The "Correction" Base Rate:** You test "off-high" as a static filter. You haven't tested the *velocity* of the drawdown. A 20% drop in 2 weeks is a "crash" (reversal candidate); a 20% drop over 12 months is a "value" candidate.
4.  **Relative Strength vs. Absolute Trend:** A stock can be in a 200DMA uptrend but underperforming the S&P 500 (a "laggard"). You haven't filtered for stocks that are "leading" the market while being "cheap."

---

### B & C. Proposed Algorithms & Combinations

#### 1. The "Quality Drift" Filter (Trend Quality)
*   **Hypothesis:** Stocks with high 12-1 momentum but low 1-month volatility have higher persistence (less likely to mean-revert).
*   **Rule:** Calculate `12-1 Momentum / 1-Month Volatility`. Only buy if the ratio is in the top decile of the universe.
*   **Horizon:** 3 months.

#### 2. The "Volatility Clustering" Overlay (Risk Gate)
*   **Hypothesis:** High volatility regimes hide "value traps."
*   **Rule:** Calculate the 1-year rolling volatility of the *market index* (or the universe average). If the current month’s volatility is > 1.5x the 3-year rolling mean, the algorithm returns "WAIT."

#### 3. The "Drawdown Velocity" Filter (Path Dependence)
*   **Hypothesis:** A 20% drop from 52W high is only a buy if the drop was *slow* (fundamental erosion vs. panic).
*   **Rule:** If `Price < 0.8 * 52W High`, check if the drop occurred over > 6 months. If the drop occurred in < 1 month, return "WAIT."

#### 4. The "Relative Strength" Confirmation (Combination 1)
*   **Algorithm:** (Value) AND (Trend) AND (Relative Strength).
*   **Logic:**
    1. **Value:** EY > Universe Median.
    2. **Trend:** Price > 200DMA.
    3. **Confirmation:** The stock’s 12-month return must be higher than the universe’s 12-month median return.
*   **Goal:** Avoids "cheap" stocks that are cheap because they are failing.

#### 5. The "Fundamental Divergence" (Combination 2)
*   **Algorithm:** (Value) AND (Insider/Short Signal).
*   **Logic:**
    1. **Value:** FCF/Assets in top tercile.
    2. **Signal:** Short Interest % of Float must be *decreasing* over the last 3 months.
    3. **Result:** If Short Interest is rising, return "WAIT" regardless of how cheap the stock is.

---

### D. Implementation & Validation Framework

| Idea | Convincing Result | What proves it wrong? |
| :--- | :--- | :--- |
| **Quality Drift** | Sharpe ratio > 0.8 | Returns lower than raw 12-1 momentum. |
| **Drawdown Velocity** | Higher hit rate on "Buy" signals. | No difference in returns between fast/slow drops. |
| **Relative Strength** | Reduced drawdown during market corrections. | Underperforms the "Cheap" bucket entirely. |

**Avoiding Lookahead:** Use only data available at the *close of the month* for the next month's signal. For fundamentals, use the *most recent filing date* available at the time, not the period end-date.

---

### E. The "Trap" Warnings
*   **Survival Bias:** If your price data excludes delisted names, your backtests are hallucinating alpha. You *must* check if your 1,738 ticker list includes companies that went to zero or were acquired. If it doesn't, your "Wait" signals are likely missing the most dangerous stocks.
*   **The "Zero-Result" Trap:** If your gates are too tight, you will end up with 0 trades. The goal is not to find the "perfect" stock, but to filter out the "guaranteed losers."
*   **Transaction Costs:** With 12-month horizons, costs are manageable; with 3-month horizons, costs will eat the alpha. Factor in a 0.5% slippage/commission per trade.

---

### F. Honest App Presentation (The "Dashboard")
Do not change the frozen score. Instead, add a **"Market Context Overlay"** below the score:

1.  **"Regime Indicator":** A simple traffic light based on the **Volatility Clustering** idea (Green = Normal, Yellow = High Vol, Red = Crash/Wait).
2.  **"Trend Alignment":** A binary checkmark: "Does the stock’s current price trend align with its fundamental value?" (Yes/No).
3.  **"Confidence Index":** A simple count of how many "gates" the stock passed. If 0/3, the app displays **"NO SAFE BUY"** in a neutral, informative font.

**Why this works:** It keeps your "frozen" score as the primary anchor, but provides the research team with the "context" needed to justify *why* the app might be suggesting a "WAIT" even if the fundamental score is high. It turns the app from a "Buy-Finder" into a "Risk-Manager."
