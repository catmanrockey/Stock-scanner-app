# Gemini ideas for Stock Genie

Date: 2026-12-21. Model: `gemini-3.1-flash-lite` (first model tried; all three calls returned HTTP 200).
Key: read from `GEMINI_API_KEY` only. The key value is not saved in this file or in the cache.
These are AI suggestions, not verified facts. The critical review below marks what is wrong, already built, or risky.

## Critical review (read this first)

| Gemini claim | Check | Verdict |
|---|---|---|
| "Free sources like yfinance or SEC XBRL are restated, so backtests will always have look-ahead bias." | The app stores `filed` dates from SEC company facts, uses a dated universe and an as-filed panel (`reports/point_in_time.md`, `reports/pit_rebuild_check.md`). It is not perfect point-in-time data (one vintage, no restated copy), but "always look-ahead" is too strong. | **Partly wrong** |
| "FINRA Daily Short Volume ... aggregate to show Days to Cover." | Wrong. FINRA explains that daily short-sale volume is not short interest. Days to cover uses the twice-monthly short-interest snapshot divided by average daily volume. The app already saves FINRA short interest and shows days to cover. | **Wrong and already built** |
| "Short Squeeze Heatmap / Squeeze Probability." | Free data cannot give a reliable squeeze probability. A heatmap or "probability" would look like a new signal and could mislead. The frozen rules do not allow a new score. | **Reject** |
| "Automated filing brief with Gemini / MD&A." | The app already has a facts-only Gemini filing brief for the latest SEC filing (`tools/gemini_brief.py`). Comparing two filings could be an addition, but only as labelled AI text. | **Already built** |
| "SEC EDGAR Full-Text Search API." | EDGAR full-text search exists as a public search service, but it is not a stable bulk data API with a guaranteed quota. The app already reads filing documents directly from SEC Archives. | **Unverified source claim** |
| "Peer comparison table via yfinance or FMP." | The lookup already has a "Peers, news & tools" tab (`render_peers`). Check it before adding another table. Any peer table must stay inside the same industry and show dates. | **Likely already built** |
| "Macro overlay vs 10Y yield (TNX) or DXY from FRED." | FRED carries the 10-year Treasury yield (`DGS10`) but not ICE DXY. The app already has a macro panel (VIX, HY OAS, curve, ERP). A stock-vs-`DGS10` correlation using saved prices is possible, context only. | **Partly wrong data source** |
| "Insider clustering by executive role." | The saved SEC Form 4 monthly file has monthly buy/sell dollars and buyer/seller counts. It does not carry role detail; that needs parsing individual Form 4 XML. | **Not available from current saved data** |
| "13F conviction concentration metric." | The app already stores and shows `Weight %` (share of each manager's 13F portfolio) and the holdings view lists top holders with weight. Do not call it "conviction". | **Already built** |
| "Pre-populate the watchlist with MSFT, GOOGL, BRK.B." | The app already has Quick picks (AAPL, MSFT, NVDA, GOOGL, AMZN, META, BRK-B, JPM) and quick-pick should not silently write into the user's watchlist. | **Avoid silent writes** |
| "Quick-check input bar at the very top." | The app already has "Check one stock" near the top after "Today at a glance". Moving it up or adding a compact search could help, but it is not missing. | **Partly already built** |
| "Investor persona presets." | `tools/preset_methods.py` and the Investor methods page already group methods. Check that page before adding a second preset selector. | **Likely already built** |
| "Institutional Sentiment Score / net buy-sell card." | A new combined score would change the scoring system and is outside the freeze. Raw counts (number of funds holding, buys vs sells) are safe; a score is not. | **Reject as a score** |

## Prompt 1: easier first 2 minutes

**Prompt**

```
Stock Genie is a free Streamlit stock scanner. Features: 16-test audit built from SEC XBRL facts; fair value; buy zone; 30 tracked 13F big investors; 13F fund overlap for stocks and My Real Holdings; 23 investor-style methods; backtests; saved scans; watchlist; FINRA short interest; SEC Form 4 insider data; Gemini filing brief; Tavily missing-data research; whole-market scan. Frozen rules: no change to scores, weights, ranks or buy-zone rules. Data gaps: no point-in-time fundamentals, no analyst estimate history, no options data.

Question: How can this app make it easier for a NEW user to get real value in the first 2 minutes? Give 5 concrete, low-risk UI or copy changes for a Streamlit page. Do not suggest changing scores or rules.
```

**Answer**

To provide value in the first 2 minutes, you must shift the user from **"What is this?"** to **"What is my stock doing?"** without requiring them to learn your methodology first.

Here are 5 concrete, low-risk UI/copy changes for your Streamlit app:

### 1. The "Instant Value" Hero Section
Currently, users likely land on a dashboard and have to navigate. Replace your top-level header with a **"Quick-Check" Input Bar**.
*   **The Change:** Place a prominent text input field at the very top of the page: *"Enter a Ticker to Audit (e.g., AAPL, NVDA)."*
*   **Why:** It removes the friction of navigating menus. The user gets an immediate, personalized result (the 16-test audit) before they even understand the rest of the platform.

### 2. "The Big 3" Summary Cards
New users are overwhelmed by 23 investor-style methods. They don't know which one to pick.
*   **The Change:** Above your main data tables, add three "Summary Cards" that display the most critical data points: **[Audit Score]**, **[Fair Value vs. Price]**, and **[Institutional Sentiment (Net Buy/Sell)]**.
*   **Why:** This provides a "TL;DR" for the stock. It gives the user a high-level verdict in 5 seconds, allowing them to decide if they want to dive into the deeper 13F or SEC data.

### 3. Contextual "Why This Matters" Tooltips
Your features (like "16-test audit" or "13F overlap") sound technical. A new user might not know why they should care.
*   **The Change:** Add a small `(?)` icon next to each major feature header. When hovered, show a 1-sentence "Value Proposition" (e.g., *"16-Test Audit: Checks SEC filings for red flags like debt-to-equity spikes or declining cash flow."*).
*   **Why:** It educates the user on the *benefit* of the data without cluttering the UI or changing your underlying logic.

### 4. The "Smart Default" Watchlist
A blank watchlist is a "cold start" problem that kills retention.
*   **The Change:** When a new user logs in, pre-populate their watchlist with 3-5 "Blue Chip" stocks (e.g., MSFT, GOOGL, BRK.B) that have high institutional overlap. Label the list as "Example Watchlist."
*   **Why:** It allows the user to click a stock immediately and see the app in action. They can see how the 13F overlap and SEC data look on a familiar company before they search for their own portfolio.

### 5. "Investor Persona" Presets
23 methods are too many for a beginner. They don't know if they are a "Buffett" or "Growth" investor yet.
*   **The Change:** Add a "Quick Start" dropdown above the method selector with 3 presets: **"Conservative/Value," "Institutional Favorite,"** and **"High Growth."** Selecting one automatically toggles the relevant 3-4 methods.
*   **Why:** It acts as a "filter" that guides the user toward the most relevant data for their goals, preventing "analysis paralysis" while keeping your original 23 methods intact.

***
**Pro-tip for Streamlit:** Use `st.columns` to group these elements tightly at the top of your `main()` function. By keeping the "Quick-Check" and "Summary Cards" above the fold, you ensure the user sees the value before they ever have to scroll.

## Prompt 2: more accurate and useful information

**Prompt**

```
Stock Genie is a free Streamlit stock scanner. Features: 16-test audit built from SEC XBRL facts; fair value; buy zone; 30 tracked 13F big investors; 13F fund overlap for stocks and My Real Holdings; 23 investor-style methods; backtests; saved scans; watchlist; FINRA short interest; SEC Form 4 insider data; Gemini filing brief; Tavily missing-data research; whole-market scan. Frozen rules: no change to scores, weights, ranks or buy-zone rules. Data gaps: no point-in-time fundamentals, no analyst estimate history, no options data.

Question: What information would make the single-stock page and the My Real Holdings page more accurate and more useful WITHOUT adding black-box scores or buy/sell advice? Give 5 concrete additions, say where the data can come from, and name risks of misleading the user.
```

**Answer**

To enhance the utility of **Stock Genie** while maintaining your commitment to transparency (no black-box scores or advice), you must focus on **contextualizing existing data** rather than synthesizing new opinions.

Here are 5 concrete additions to the Single-Stock and My Real Holdings pages:

### 1. SEC Filing "Sentiment & Context" Tags
Instead of a score, use Gemini to extract and display **"Key Narrative Drivers"** from the most recent 10-K/10-Q.
*   **The Data:** Use the Gemini API to parse the "Management Discussion and Analysis" (MD&A) section for recurring keywords (e.g., "supply chain constraints," "AI integration," "regulatory headwinds," "share buybacks").
*   **Placement:** A "Recent Filing Context" sidebar on the Single-Stock page.
*   **Risk of Misleading:** **Confirmation Bias.** Users might interpret a neutral mention of "regulatory headwinds" as a negative signal. *Mitigation:* Explicitly label these as "Extracted from Management Narrative" and provide a direct link to the source paragraph.

### 2. Insider Transaction "Clustering" Visualization
Form 4 data is often noisy. Adding a visual cluster view helps users see if insiders are acting in concert.
*   **The Data:** SEC Form 4 filings. Aggregate transactions by date and role (e.g., C-suite vs. Board members) over a rolling 6-month window.
*   **Placement:** A timeline chart on the Single-Stock page showing the volume of buys/sells by executive role.
*   **Risk of Misleading:** **False Correlation.** Insiders sell for many reasons (tax planning, diversification, scheduled 10b5-1 plans). Users may mistake a scheduled sale for a lack of confidence. *Mitigation:* Add a disclaimer: "Insider sales are often pre-scheduled and may not reflect current sentiment."

### 3. 13F "Conviction" Concentration Metric
Currently, you track 30 big investors. Add a metric showing the **percentage of the fund's total portfolio** that the stock represents.
*   **The Data:** 13F filings. Calculate the weight of the stock within each of the 30 tracked funds.
*   **Placement:** A table on the My Real Holdings page showing: "Ticker | Avg. Weight in Tracked Funds | # of Funds Holding."
*   **Risk of Misleading:** **The "Follow the Leader" Trap.** Users might assume a stock is "safer" because a famous investor holds it, ignoring that the position might be a tiny, speculative "lottery ticket" for that fund. *Mitigation:* Label the metric as "Portfolio Weighting" rather than "Conviction."

### 4. Peer-Group "Relative Valuation" Range
Since you have fair value and fundamental data, show how the stock sits relative to its sector peers without suggesting a "buy."
*   **The Data:** Use your existing XBRL facts to pull the same metrics (e.g., P/E, P/S, Debt/Equity) for the top 5 competitors in the same GICS sector.
*   **Placement:** A "Peer Comparison" table on the Single-Stock page.
*   **Risk of Misleading:** **Apples-to-Oranges.** Comparing a high-growth tech stock to a legacy industrial stock using the same metrics can be misleading. *Mitigation:* Only display peers within the same industry sub-sector and include a "Data Source" link for each peer's SEC filing.

### 5. "Data Freshness" & Filing Lag Indicators
Since you lack point-in-time fundamentals, users need to know exactly how "stale" the data is to avoid making decisions on outdated information.
*   **The Data:** Metadata from your XBRL ingestion pipeline.
*   **Placement:** A small "Data Status" badge on both pages: "Last SEC Filing: [Date] | Data Age: [X] days."
*   **Risk of Misleading:** **False Sense of Precision.** Users might assume that because the data is "fresh" (e.g., from yesterday), it is "complete." *Mitigation:* Add a tooltip explaining that this reflects the *filing date*, not the *market price* or *current operational status*.

---
### Summary of Risks
The primary risk across all these additions is **"The Illusion of Certainty."** Because Stock Genie is a powerful tool, users will naturally try to use it to predict price movement.

**To protect your project:**
1.  **Use "Neutral" UI:** Avoid colors like green/red for data points (e.g., don't color a P/E ratio red just because it's high). Use neutral grays or blues.
2.  **The "Source-First" Rule:** Every data point added should have a hover-over or link that takes the user directly to the SEC EDGAR filing or the specific 13F document.
3.  **Explicit Disclaimers:** Include a permanent footer on the Single-Stock page: *"Stock Genie provides data aggregation, not financial advice. Data is sourced from SEC filings and may be subject to reporting lags."*

## Prompt 3: institutional features realistic to copy for free

**Prompt**

```
Stock Genie is a free Streamlit stock scanner. Features: 16-test audit built from SEC XBRL facts; fair value; buy zone; 30 tracked 13F big investors; 13F fund overlap for stocks and My Real Holdings; 23 investor-style methods; backtests; saved scans; watchlist; FINRA short interest; SEC Form 4 insider data; Gemini filing brief; Tavily missing-data research; whole-market scan. Frozen rules: no change to scores, weights, ranks or buy-zone rules. Data gaps: no point-in-time fundamentals, no analyst estimate history, no options data.

Question: Which features from institutional screeners (Bloomberg, LSEG, FactSet, Capital IQ, Morningstar Direct) are realistic to copy for free in this app? Give 5 features, explain the free data source, and say what is not realistic.
```

**Answer**

To compete with institutional terminals like Bloomberg or FactSet, you must leverage the "democratization of data" via APIs that provide raw SEC/FINRA/Exchange data.

Here are 5 features realistic to implement in **Stock Genie** using free data sources, along with the reality check on what remains out of reach.

---

### 1. Real-Time "Smart Money" Flow (13F/Form 4 Aggregation)
*   **The Feature:** A dashboard showing the "Institutional Sentiment Score" based on the net change in shares held by your 30 tracked investors, combined with a "Net Insider Buying" signal from Form 4s.
*   **Free Data Source:** **SEC EDGAR API** (for raw XML/XBRL filings). You can parse `Form 13F-HR` and `Form 4` filings to calculate the aggregate "conviction" of insiders and institutions.
*   **Institutional Comparison:** Bloomberg's *HDS* (Holdings) function.

### 2. Automated "Filing Brief" (LLM-based Summarization)
*   **The Feature:** Use Gemini to summarize the "Management Discussion & Analysis" (MD&A) section of the 10-K/10-Q to identify "Risk Factors" or "Forward-Looking Statements" that differ from the previous quarter.
*   **Free Data Source:** **SEC EDGAR Full-Text Search API**. You can pull the raw text of the latest 10-K and feed it into the Gemini API.
*   **Institutional Comparison:** FactSet's *Document Search* and *Call Transcript* sentiment analysis.

### 3. Short Interest & "Squeeze" Probability
*   **The Feature:** A "Short Squeeze Heatmap" that correlates FINRA short interest data with your existing "Buy Zone" scores.
*   **Free Data Source:** **FINRA Daily Short Volume Data** (publicly available via their website/FTP). You can aggregate this to show the "Days to Cover" ratio.
*   **Institutional Comparison:** S3 Partners' *S3 Blacklight* (the gold standard for short data).

### 4. Peer Group Relative Valuation (Multiples Expansion)
*   **The Feature:** A dynamic "Peer Comparison" table that automatically pulls the top 10 competitors (by sector/industry) and compares their P/E, P/S, and EV/EBITDA against your "Fair Value" model.
*   **Free Data Source:** **Yahoo Finance API (yfinance)** or **Financial Modeling Prep (Free Tier)**. These provide the current market cap and fundamental ratios needed for peer-relative benchmarking.
*   **Institutional Comparison:** Capital IQ's *Screening & Targeting* tools.

### 5. Macro-Correlation Overlay
*   **The Feature:** A "Macro Sensitivity" toggle that overlays a stock's price action against the 10-Year Treasury Yield (TNX) or the DXY (Dollar Index) to see if the stock is trading on fundamentals or macro-beta.
*   **Free Data Source:** **FRED (Federal Reserve Economic Data) API**. It is the industry standard for free, high-quality macroeconomic data.
*   **Institutional Comparison:** Bloomberg's *G* (Graph) function with correlation overlays.

---

### What is NOT Realistic (The "Institutional Moat")

Even with clever engineering, you will hit a wall with these three areas:

1.  **Point-in-Time (PIT) Fundamentals:** Institutional terminals spend millions to maintain databases that reflect what the market *knew* on a specific date in 2015. Free sources (like yfinance or SEC XBRL) are "restated"—they show the current data, not the data as it appeared on the day of the filing. **Backtesting will always be subject to "look-ahead bias" without expensive PIT databases.**
2.  **Cleaned/Normalized Financials:** Institutional providers have armies of analysts who manually adjust "Non-GAAP" earnings to make them comparable across companies. Your app will struggle with "apples-to-apples" comparisons because companies report their financials in idiosyncratic ways that raw XBRL parsing cannot always normalize.
3.  **High-Frequency/Options Data:** Real-time options flow (the "Greeks," implied volatility surfaces, and dark pool prints) is proprietary. Free sources provide delayed or incomplete options chains, making it impossible to build a professional-grade "Options Sentiment" scanner.

**Recommendation:** Focus on **"The SEC-First Approach."** Since you already have the 16-test audit, lean into the *filings* rather than the *market data*. Institutional terminals are often bloated; if Stock Genie can provide a cleaner, faster "Filing-to-Insight" pipeline than a $25k/year terminal, you have a viable niche.

## The 5 best actionable ideas

1. **Add a compact "Data as of" badge to the single-stock and holdings pages.**
   Show the latest price date, latest SEC filing date, short-interest settlement date, insider month and 13F quarter in one line. Mark stale data, such as Scion's Q3 2025 filing. Use the dates already in the saved files; no new vendor is needed. Risk: do not call fresh data "complete".
2. **Put the 13F overlap answer in the stock headline.**
   Add one stat or line near the top of the lookup: "Big funds: 9 of 30 held this in their latest 13F." The detailed block already exists under Overview, but new users do not see it. Use the saved overlap file; do not change any score.
3. **Make 13F overlap fully honest about old filings and easier to save.**
   Show the report quarter for each row (already there), add a clear warning when a row is older than the latest quarter or more than a year old, and add a CSV download button for the overlap table and the holdings overlap table.
4. **Add an optional plain-English "Explain this audit" button with Gemini.**
   Pass only the computed audit fields and test results to Gemini. Return 3-5 short sentences in simple words. Label it as AI text, cache it for 24 hours, and never use it in a score. This helps new users more than another table.
5. **Add a cautious peer valuation context block only if the Peers tab does not already cover it.**
   Show the same industry's median P/E, P/B and EV/EBIT from the saved scan, with the date and the number of peers. If the lookup already shows this, skip the new block. Do not add a "relative value score".

Do not build: squeeze probability, institutional sentiment score, or any new composite score. Those break the freeze and make the tool look more certain than the data allows.
