You are helping a research team improve a stock research app. We must NOT change the frozen score, ranks, buy-zone rule or alerts. We want new research ideas about how stocks move up and down, and about algorithms that could work together as a selective buy-zone overlay. A result may be "NO SAFE BUY" or "WAIT"; we do not want a rule that always finds names.

Here is everything we already tried. Do not suggest any of these again unless you have a genuinely different test design or a new combination.

DATA (saved, offline):
- Annual panels of fundamentals + 1-year forward returns: large 6,824 rows/664 tickers 2010-2025, mid 2,700/472 2012-2025, small 3,265/414 2011-2025. Not strict point-in-time. Fields: earnings yield, book/market, F-score, accruals, GPA, Ohlson, shareholder yield, PEG, 12-1 momentum, 1m reversal, 52W-high proxy, volatility, ROA, ROIC, Altman Z, asset growth, shares change, CFO/assets, FCF/assets, gross margin.
- Daily adjusted closes only (no volume/open/high/low) for 1,738 tickers, 2010-2025. Month-end panel with 52W high, 200DMA, 50DMA, RSI14, 1Y vol, 12-1 momentum, 3/6/12m forward returns.
- Short interest 2018-2026, insider monthly 2006-2026, one quarter of 13F data, current snapshot 6,540 rows, short 2024-2026 wide prices.
- Shared harness: winsorised yearly excess vs same-year universe, first/second half, worst year, max drawdown, 300 within-year shuffles + Bonferroni, 3/6/12m horizons. Strict gates: >=5 names/active year, active >=60% years, positive yearly edge, both halves positive, shuffle p<=0.10, Bonferroni p<=0.05, worst year >= -15 pp, beat universe >50%.

ALREADY TESTED (all exploratory, 0 proven strict across universes except one fragile small-cap pass):
1. Fundamental: EY floors 8/10/12%, EY+quality, book yield, FCF/assets, shareholder yield, Graham, ROIC-adjusted EY, risk-adjusted value, 3Y normalized EY/FCF, PEG, EY + 15-20% off 52W high, Graham+off-high, quality-defensive, EY cap.
2. Price: 70-90% of 52W high, 80-90% of 200DMA, % of highest close, vol-scaled cap, off-high + 200DMA, off-high + positive 12-1 momentum, off-high + RSI40, golden cross, low rebound from 52W low, market 10-month filter, min(high cap, 200DMA cap), low-vol + above 200DMA.
3. Composites (hard AND gates): EY + off-high + trend (+mom), quality+value+off-high+trend, EY+short-interest/DTC/buyback/insider, FCF/Graham/Altman/low-vol/deep-pullback/staged entry, 72 threshold sensitivity variants. Many gates make samples too thin.
4. Investor 13F: 30 managers, 6 quarters, 110k trades. Buys did not beat sells or market. Q3 2026 active_buy_clean +16 pts one quarter only; 0 buy-zone hits. Not a price setter.
5. News/events: no historical news archive. Snapshot analyst-target ceiling cuts BBY (frozen safe 95.10 vs price 92.65; target ceiling 77.96; 85% high 91.41). 10-Q dates often stale; 8-K items, earnings proximity only snapshot warnings.
6. Short interest/DTC (2018+): high DTC negative, short drop positive, cluster insider buy modest, buyback proxy modest. Weak after multiple testing.
7. Key finding so far: price at least 15-20% below 52W high is the most consistent idea (removes BBY). Best broad value rule ey10_below_high15 is only exploratory (yearly spread about +3.5/+2.2/+1.0 pp, t 1.2/0.8/0.5). After fair winsorisation price trend means are small and medians negative.

WHAT WE WANT FROM YOU:
A. Explain in plain, testable terms the main ways stocks go up and down that our tests have NOT covered (path dependence, drift, momentum/reversal horizons, volatility clustering, regimes, sector/market effects, base rates after drawdowns, etc.).
B. Propose 6-10 concrete new algorithms or tests that use ONLY the saved data above, with exact rules/features, target horizon, and how they would work together in an ensemble (e.g. what to buy, when, how much, when to wait or exit). They must be allowed to output NO SAFE BUY / WAIT and must not raise the frozen safe buy.
C. Include at least two "combination" ideas where separate algorithms (value, trend/timing, risk sizing, confirmation) work together without collapsing into one thin hard gate.
D. For each idea, state: the hypothesis, exact inputs, how to avoid lookahead/data mining, what result would be convincing, and what would prove it wrong.
E. Warn us about traps: multiple testing, in-sample overfit, non-point-in-time fundamentals, close-only prices, missing delisted names, short samples, tax/costs.
F. Suggest one simple, honest way to show the research in the app without changing frozen scores.

Be specific and practical. Do not give investment advice or price predictions. Keep it under 1800 words.
