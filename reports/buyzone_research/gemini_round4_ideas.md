> Gemini model: `gemini-3.1-flash-lite` · 2026-12-29 15:42 UTC
> This is AI text, not a score, rating or advice.

This research is currently hitting the "multiple testing" ceiling. When you combine dozens of variables, you aren't finding alpha; you are finding the specific noise in your 2010–2025 dataset. If the individual composites failed, a "scorecard" will only succeed if you prune the inputs to those with distinct, non-overlapping causal mechanisms.

Here are four research designs for Round Four.

### 1. The "Structural Integrity" Scorecard
**Hypothesis:** A count of tests works only if the tests measure *independent* dimensions of risk (Quality, Valuation, and Sentiment). The failure of prior composites was likely due to high correlation between inputs (e.g., ROA and ROIC).
**Rule:** Select exactly three uncorrelated indicators: 1) Altman Z-score (Solvency), 2) Shareholder Yield (Capital Allocation), 3) 12-month Price Momentum (Market Consensus). A stock must be in the top 20% of all three.
**Test Design:** Use a "Leave-One-Out" cross-validation. Run the scan 100 times, each time dropping one variable. If the result variance is high, the "count" is unstable.
**Proof of Failure:** If the "3-pass" cohort fails to outperform the "2-pass" cohort, the scorecard is redundant.

### 2. The "Mean-Reversion of Quality" Dip
**Hypothesis:** Dips are only buyable when they represent a temporary dislocation between price and *operating efficiency*, not a permanent impairment of the business model.
**Rule:** Define "Dip" as: (Price < 200DMA) AND (Off-High > 20%). Define "Improving Fundamentals" as: (ROIC > 5-year average ROIC) AND (Asset Growth < 5%). This filters for companies that are getting more efficient while the market is punishing them.
**Data Fields:** Daily price, ROIC (annual), Asset Growth (annual).
**Test Design:** Compare the 6-month forward return of this "Quality-Dip" group against a "Value-Dip" group (low P/E, high off-high).
**Proof of Failure:** If the "Quality-Dip" cohort shows higher volatility-adjusted drawdowns than the "Value-Dip" cohort, the quality premium is being priced out.

### 3. Proxying "No Bad News" via Volatility Clustering
**Hypothesis:** Since you lack a long-term news archive, you must use price behavior as a proxy for "hidden" bad news. High-quality companies that are truly "fine" do not exhibit erratic, idiosyncratic volatility during a dip.
**Rule:** "No Bad News" = (Realized Volatility over the last 20 days < 1.5x the 1-year average). If a stock is in a dip but volatility is spiking, it is a "Bad News" proxy.
**Data Fields:** Daily close prices, 20-day standard deviation, 1-year standard deviation.
**Test Design:** Calculate the "Volatility Surprise" (current vol / historical vol). Filter out the top decile of "Volatility Surprise" stocks.
**Proof of Failure:** If the filtered group has lower returns than the unfiltered group, the volatility spike was actually a "capitulation" signal (a buy) rather than a "bad news" signal (a avoid).

### 4. The "Zero-Candidate" Reporting Framework
**Hypothesis:** A scanner that forces a result is a broken scanner. The research must treat "No Buy" as a valid, high-information output.
**Rule:** The output dashboard must display: [Total Universe Size] -> [Passes Filter 1 (Valuation)] -> [Passes Filter 2 (Dip)] -> [Passes Filter 3 (No-News Proxy)] -> [Final Candidates].
**Data Fields:** All fields used in the scorecard.
**Test Design:** Log the "Attrition Rate" at each gate. If the attrition rate at the "No-News" gate is >90%, the gate is too restrictive.
**Proof of Failure:** If the final list of candidates is consistently 0 for more than 12 consecutive months, the "Buy-Zone" rule is statistically impossible to satisfy under current market conditions.

---

### Implementation Guidelines
*   **The "Bonferroni" Reality Check:** You mentioned a p-value of 0.06. In a dataset this size, this is indistinguishable from luck. To prove an edge, you must require that the alpha is not driven by the 2020 or 2025 periods. Split your data into 2010–2019 and 2020–2025. If the strategy only works in one period, it is a regime-dependent fluke, not an edge.
*   **Forward Test Log:** For every scan, record:
    1.  The exact date/time of the scan.
    2.  The number of stocks that passed each gate.
    3.  The 30/60/90-day forward return of the "0-pass" universe vs. the "pass" universe.
*   **Final Skepticism:** If you find a strategy that works, look for the "economic rationale." If you cannot explain *why* the market is mispricing these specific companies in a way that is repeatable (e.g., tax-loss harvesting, institutional rebalancing), assume the result is data mining. If you have 0 candidates, do not lower your thresholds to "find" something; report "No Safe Buy" and move to the next period.
