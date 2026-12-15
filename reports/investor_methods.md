# Investor methods: what they look for, and what this app can check

Built from the saved scan `2026-12-15_034413_slot1.csv.gz (saved 2026-12-15T03:44:13Z)`: **505 names**. The app runs the same screens on today's live scan. A name needs every number a rule asks for; a missing number fails its check and is never filled in.

These screens filter today's list. They are not backtests. The project's measured tests of factor mixes on 2010-2025 data are in `reports/factor_lab.md` and `reports/preset_methods.md`; `reports/decisions.md` freezes new searches on that panel. New screens are measured only by the forward paper record in `reports/investor_forward.md`.

## What the saved scan passes

| Method | Status in this app | Names scored | Names that pass |
|---|---|---:|---:|
| Berkshire Hathaway — Buffett & Munger | Part in this data | 487 | 64 |
| Benjamin Graham | Part in this data | 467 | 19 |
| Peter Lynch | Part in this data | 413 | 162 |
| Joel Greenblatt — Magic Formula | Part in this data | 309 | 30 |
| Joseph Piotroski — F-score | Applied | 454 | 14 |
| William O'Neil — CANSLIM | Part in this data | 393 | 18 |
| Jim Cramer | Part in this data | 505 | 20 |
| Vanguard — factor funds | Part in this data | 247 | 83 |
| BlackRock — factor risk (Aladdin) | Part in this data | 471 | 257 |
| Blackstone — private markets | Part in this data | 385 | 61 |
| John Neff | Part in this data | 290 | 3 |
| David Dreman | Part in this data | 290 | 30 |
| James O'Shaughnessy | Part in this data | 467 | 50 |
| Geraldine Weiss — dividend yield | Not in this data | 335 | 29 |
| Fama-French five factors | Part in this data | 330 | 111 |
| Mohnish Pabrai — Dhandho | Applied | 505 | 31 |
| Martin Zweig — GARP growth | Part in this data | 382 | 4 |
| Tobias Carlisle — Acquirer's Multiple | Part in this data | 386 | 18 |
| Terry Smith — Fundsmith quality | Part in this data | 369 | 31 |
| AAII — Fundamental Rule of Thumb | Part in this data | 313 | 50 |
| Howard Marks, Seth Klarman, Philip Fisher, John Templeton | No numeric screen | 0 | - |

A scored count of 0 means the saved scan does not hold a number the screen needs (this file was saved before the EPS growth and debt/equity columns were added), so no name could be scored. The live scan fills those columns.

## The methods, rule by rule

### Berkshire Hathaway — Buffett & Munger

**Who:** Warren Buffett and Charlie Munger. **What they look for:** A wonderful business at a fair price, run with little debt, bought with a margin of safety below what its cash is worth.

| Rule | Number or test | Source |
|---|---|---|
| Owner earnings | Reported earnings + non-cash charges - maintenance capex. The scan holds FCF (operating cash - total capex) as the stand-in. | 1986 letter |
| Return on equity | The Fortune study Buffett cites: average ROE above 20% over 10 years, no year below 15%. The scan holds one year, so 15% is the floor used. | 1987 letter |
| Low debt | Good returns on equity with little or no debt. No fixed number in the letters. The app uses interest cover >= 5x. | 1989 and 2014 letters |
| Margin of safety | Buy only when value is clearly above price. No fixed percent is published. The app uses its own fair value. | 1992 letter |
| Wonderful at a fair price | Better a wonderful company at a fair price than a fair company at a wonderful price. | 1989 letter |

- **Status in this app:** Part in this data.
- **What 'pass' means here:** 5 of 5 checks (ROE, interest cover, free cash flow, ROIC spread, price at or below fair value).
- **Buy zone:** At or below the safe-buy price (a margin of safety below fair value).
- **Sell rule:** When the price is above fair value, the business no longer earns good returns, or the money has a better place to go.
- **Needs:** 10 years of ROE and the full cash-flow statement for exact owner earnings
- **Source:** berkshirehathaway.com/letters (1986, 1987, 1989, 1992, 2014); Owner's Manual

### Benjamin Graham

**Who:** Benjamin Graham, The Intelligent Investor. **What they look for:** Buy a dollar of assets and earnings for well under a dollar, with a strong balance sheet.

| Rule | Number or test | Source |
|---|---|---|
| Graham Number | sqrt(22.5 x EPS x book value per share). Buy at or below it. 22.5 is P/E 15 x P/B 1.5. | The Intelligent Investor ch. 14 |
| Moderate P/E | Price <= 15 x average earnings of the past 3 years. The scan holds trailing P/E. | ch. 14, rule 6 |
| Moderate P/B | Price <= 1.5 x book value. P/E x P/B <= 22.5. | ch. 14, rule 7 |
| Financial condition | Current assets >= 2 x current liabilities. | ch. 14, rule 2 |
| Earnings stability and dividends | Some earnings in each of 10 years; dividends for 20 years. | ch. 14, rules 3 and 4 |

- **Status in this app:** Part in this data.
- **What 'pass' means here:** 4 of 4 checks (price at or below the Graham Number, P/E <= 15, P/B <= 1.5, current ratio >= 2).
- **Buy zone:** At or below the Graham Number. A common rule of thumb is two-thirds of it.
- **Sell rule:** Above the Graham Number the stock is no longer a Graham buy.
- **Needs:** 10-year EPS history and 20-year dividend record for the full defensive list
- **Source:** The Intelligent Investor (1973 ed.), ch. 14; grahamvalue.com

### Peter Lynch

**Who:** Peter Lynch, One Up on Wall Street. **What they look for:** Know what you own, and pay a P/E below the growth rate.

| Rule | Number or test | Source |
|---|---|---|
| PEG | P/E / earnings growth. Half the growth rate is very attractive; twice the growth rate is poor. | One Up on Wall Street |
| Dividend-adjusted test | (growth % + dividend yield %) / P/E. 2 or more is what he wants; under 1 is poor. | One Up on Wall Street |
| Net cash per share | (cash + securities - long-term debt) / shares. Subtract it from the price to see what you pay for the business. | One Up on Wall Street |
| Sell rule | Sell a slow grower or stalwart after a 30-50% gain, or when the story breaks. | One Up on Wall Street |

- **Status in this app:** Part in this data.
- **What 'pass' means here:** PEG at or below 1, or the dividend-adjusted test at 2 or more.
- **Buy zone:** PEG at or below 1; at 0.5 the stock is very attractive by his rule.
- **Sell rule:** PEG at or above 2, the story breaks, or a stalwart has gained 30-50%.
- **Needs:** long-term earnings growth estimate; the scan holds one-year EPS growth only
- **Source:** One Up on Wall Street; AAII Lynch screen notes

### Joel Greenblatt — Magic Formula

**Who:** Joel Greenblatt. **What they look for:** Cheap on earnings and high on return on capital. Rank both, buy the best, hold one year.

| Rule | Number or test | Source |
|---|---|---|
| Earnings yield | EBIT / enterprise value. The scan holds EV/EBIT, its inverse. | The Little Book That Still Beats the Market |
| Return on capital | EBIT / (net working capital + net fixed assets). The scan holds no working-capital or fixed-asset lines; gross profit/assets is the tested stand-in. | The Little Book That Still Beats the Market |
| Portfolio | 20-30 stocks, bought 5-7 at a time; sell after one year. | The Little Book |

- **Status in this app:** Part in this data.
- **What 'pass' means here:** Combined rank in the top 30 of today's scan.
- **Buy zone:** Top 30 of the combined rank (earnings yield rank + return on capital rank).
- **Sell rule:** Sell after one year and re-rank. No stop loss in the book.
- **Needs:** net working capital and net fixed assets for the exact return on capital
- **Source:** The Little Book That Still Beats the Market; AAII Magic Formula notes

### Joseph Piotroski — F-score

**Who:** Joseph Piotroski. **What they look for:** Nine accounting checks from two years of filings. Buy the high scores among cheap stocks.

| Rule | Number or test | Source |
|---|---|---|
| F-score | 9 tests: ROA > 0, cash flow > 0, ROA up, cash flow > ROA, debt down, current ratio up, no new shares, gross margin up, asset turnover up. | Piotroski (2000) |
| Use | Buy high F-score names inside the cheap (high book/market) group. | Piotroski (2000) |

- **Status in this app:** Applied.
- **What 'pass' means here:** F-score 7 or more and P/B at or below 1.5.
- **Buy zone:** F-score 7 or more, with P/B <= 1.5 as the cheap test.
- **Sell rule:** Yearly rebalance: the paper measures one-year returns.
- **Needs:** the scan already computes the F-score from two 10-K years
- **Source:** Piotroski, 'Value Investing: The Use of Historical Financial Statement Information' (2000)

### William O'Neil — CANSLIM

**Who:** William O'Neil, Investor's Business Daily. **What they look for:** Fast-growing leaders at a new high in a rising market, with a hard 7-8% stop.

| Rule | Number or test | Source |
|---|---|---|
| C — current earnings | Quarterly EPS up 25% or more from a year earlier. | How to Make Money in Stocks |
| A — annual earnings | Earnings up each year; ROE at least 17%. | How to Make Money in Stocks |
| L — leader | Relative strength rating at least 80. Here it is the percentile inside today's scan list. | How to Make Money in Stocks |
| M — market direction | Buy only in a confirmed uptrend (price above its 200-day line). | IBD |
| S — supply and demand | Breakout volume 40-50% above the 50-day average. | How to Make Money in Stocks |
| Sell rule | Stop loss at 7-8% below the buy price; take most profit at +20-25%. | How to Make Money in Stocks |

- **Status in this app:** Part in this data.
- **What 'pass' means here:** 5 of 5 checks (EPS growth, ROE, relative strength, 200-day trend, positive cash flow).
- **Buy zone:** At the breakout pivot on volume. The scan has no base shape, so it marks the 7.5% stop and the 20-25% target instead.
- **Sell rule:** Stop at 7-8% below the buy price; take profit at +20-25%; sell on a high-volume break of the 50-day line.
- **Needs:** daily base shape, pivot point and breakout volume for the buy point
- **Source:** How to Make Money in Stocks; IBD University

### Jim Cramer

**Who:** Jim Cramer, Mad Money. **What they look for:** Multiple against growth, buy on a pullback, capped position size, and no excuses when the story breaks.

| Rule | Number or test | Source |
|---|---|---|
| PEG | PEG <= 1 is cheap; PEG >= 2 is too expensive. P/E twice the growth rate is too much. | CNBC, TheStreet |
| Entry | Wait for a 5-10% pullback from the high; do not buy at a 52-week high. | CNBC |
| Dividend | Blue chip with a yield of 2.5% or more, covered by earnings. | Real Money |
| Debt | Prefers little or no debt. | Real Money |
| Position size | No more than 20% of the portfolio in one stock or sector; 5-25 names. | CNBC, TheStreet |
| Sell discipline | Accounting irregularity or a broken thesis: sell. Wait two good quarters after a miss, and 30 days after a warning. | CNBC, Get Rich Carefully |

- **Status in this app:** Part in this data.
- **What 'pass' means here:** 4 of 5 checks (PEG, 5-10% pullback, covered 2.5% dividend, interest cover, cash flow).
- **Buy zone:** In a 5-10% pullback from the 52-week high, with PEG at or below 1.
- **Sell rule:** PEG at or above 2, thesis broken, accounting problem, or a better name to fund.
- **Needs:** earnings warning dates, analyst upgrades, same-store sales and sector news
- **Source:** CNBC articles; Real Money; Get Rich Carefully; Action Alerts PLUS rules

### Vanguard — factor funds

**Who:** Vanguard Quantitative Equity. **What they look for:** Low-cost index core, plus factor funds that rank value, quality and momentum.

| Rule | Number or test | Source |
|---|---|---|
| Value | Book/price, earnings/price, cash flow/price. | Vanguard factor fund fact sheets |
| Quality | Profitability (ROE), low leverage, low accruals, low share issuance. | Vanguard / FTSE factor rules |
| Momentum | Return over months 12 to 1. | FTSE factor rules |
| Low volatility | Lowest return volatility. | Vanguard VFMV |
| Multifactor | Drop the 20% most volatile names, then rank momentum + quality + value in equal weight, inside size buckets. | Vanguard VFMF fact sheet |
| Cost | Gross return minus costs = the return the owner keeps. | John Bogle |

- **Status in this app:** Part in this data.
- **What 'pass' means here:** Top third of the composite, after dropping the most volatile fifth.
- **Buy zone:** Top third of this scan's composite. Vanguard targets the best-scoring third and weights by factor score (Morningstar description).
- **Sell rule:** When a name falls out of the top third at a rebalance.
- **Needs:** sales/price, share issuance and size buckets for the full Vanguard model
- **Source:** Vanguard factor fact sheets; FTSE Global Factor Index Series Ground Rules; Bogle

### BlackRock — factor risk (Aladdin)

**Who:** BlackRock and iShares. **What they look for:** Factor exposures as Z-scores against the market: value, quality, momentum, low volatility. Aladdin adds a risk model and stress tests.

| Rule | Number or test | Source |
|---|---|---|
| Value | Earnings yield and dividend yield. | BlackRock Fundamental Risk for Equities |
| Quality | Profitability and low leverage. The sign on leverage is negative. | BlackRock BFRE |
| Momentum | 12-month return, with short-term reversal as a risk. | BlackRock BFRE |
| Low volatility | Return volatility. | BlackRock BFRE |
| Z-score | Standard deviations from the universe average, clipped at -3 and +3. | Aladdin factor box |
| Risk model | Aladdin runs thousands of risk factors and stress tests; this page runs the four public factor scores only. | BlackRock Aladdin |

- **Status in this app:** Part in this data.
- **What 'pass' means here:** Composite Z above zero (better than the scan average).
- **Buy zone:** A positive composite Z (better than the list average).
- **Sell rule:** At a factor review, when a name's composite Z turns negative or leaves the index.
- **Needs:** the factor covariance matrix and risk model for Aladdin itself
- **Source:** BlackRock equity factor exposure methodology; Aladdin Risk page

### Blackstone — private markets

**Who:** Blackstone (Blackstone PE, BREIT, BCRED). **What they look for:** Buy whole businesses and property with debt, improve them, and sell. This is not a public-stock screen; only the cash-flow and debt checks carry over.

| Rule | Number or test | Source |
|---|---|---|
| Cash flow yield | Cash flow against the price paid. No public threshold is published; the scan compares with its own median. | Blackstone 10-K |
| Interest cover | BCRED reports average interest cover of 2.3x at underwriting. | BCRED 2026 report |
| Leverage | BREIT targets about 60% leverage; BCRED runs 0.8x fund debt/equity. | BREIT prospectus; BCRED |
| Return | IRR on dated cash flows and MOIC = value / invested capital. | Blackstone 10-K |
| Buy and improve | Operational work, follow-on deals, NOI and margin growth. | Blackstone calls |

- **Status in this app:** Part in this data.
- **What 'pass' means here:** 3 of 3 checks (cash yield at or above the scan median, interest cover, Altman Z).
- **Buy zone:** Private deal only. The public screen marks stocks with cash yield above the list median, interest cover >= 2.3x and Altman Z >= 3.
- **Sell rule:** Private exit. No public price rule is published.
- **Needs:** deal cash flows, appraisals and loan terms; a public stock has none of these
- **Source:** Blackstone 10-K and reports; BREIT prospectus; BXPE/BXMT/BCRED filings

### John Neff

**Who:** John Neff. **What they look for:** Low P/E against the market with a growing dividend; total return near twice the market.

| Rule | Number or test | Source |
|---|---|---|
| Total return ratio | (EPS growth % + dividend yield %) / P/E. He wanted it about twice the market average. | Morningstar; AAII |
| P/E | 40-60% of the market's P/E; growth of 7-20%. | AAII Neff screen |

- **Status in this app:** Part in this data.
- **What 'pass' means here:** 3 of 3 checks (P/E band, EPS growth band, total return ratio).
- **Buy zone:** P/E 40-60% of the scan median, EPS growth 7-20%, and total return ratio at least twice the scan median ratio.
- **Sell rule:** No fixed sell price; he sold when the low P/E closed or the dividend was cut.
- **Needs:** long-term growth estimates; the scan median is used as the market stand-in
- **Source:** AAII John Neff screen; Morningstar

### David Dreman

**Who:** David Dreman. **What they look for:** Contrarian low P/E, with a dividend and a balance sheet no worse than the list.

| Rule | Number or test | Source |
|---|---|---|
| P/E | Bottom 40% of the list and below the market P/E. | AAII Dreman screen |
| Dividend | Yield of 1.5% or more. | AAII |
| Debt | Liabilities below the sector median. The scan uses its own median. | AAII |
| Growth | EPS growth at or above the median. | AAII |

- **Status in this app:** Part in this data.
- **What 'pass' means here:** 5 of 5 checks (cheap P/E, below median P/E, dividend, debt, growth).
- **Buy zone:** Passes the low P/E, dividend, debt and growth filters.
- **Sell rule:** When the P/E gap closes or the dividend is cut.
- **Needs:** sector medians and analyst estimates
- **Source:** AAII Dreman contrarian screen notes

### James O'Shaughnessy

**Who:** James O'Shaughnessy, What Works on Wall Street. **What they look for:** A composite of value ratios, ranked across the market.

| Rule | Number or test | Source |
|---|---|---|
| Composite value | Average percentile across P/S, P/E, P/B, P/CF, EBITDA/EV and shareholder yield. The scan holds P/E, P/B, FCF/EV and shareholder yield. | What Works on Wall Street |
| Cornerstone value | Large cap, high dividend yield, ranked. | OSAM |

- **Status in this app:** Part in this data.
- **What 'pass' means here:** Composite value rank in the top 50 of today's scan.
- **Buy zone:** Top 50 by the composite value score.
- **Sell rule:** Yearly rebalance.
- **Needs:** P/S and EV/EBITDA; FCF/EV stands in for P/CF here
- **Source:** What Works on Wall Street; OSAM research

### Geraldine Weiss — dividend yield

**Who:** Geraldine Weiss, IQ Trends. **What they look for:** Buy a blue chip when its dividend yield is at the high end of its own history; sell when the yield is at the low end.

| Rule | Number or test | Source |
|---|---|---|
| Buy zone | Yield at or above the stock's own historical high yield. Price = dividend / high yield. | AAII Weiss screen |
| Sell zone | Yield at or below its historical low yield. Price = dividend / low yield. | AAII |
| Blue-chip filters | Dividend raised at least 5 times in 12 years; earnings up in 7 of 12 years; 25 years of dividends; payout <= 50%. | AAII |

- **Status in this app:** Not in this data.
- **What 'pass' means here:** 4 of 4 listed filters. The yield channel (the main rule) is not computed.
- **Buy zone:** Not computed: the yield channel needs years of dividend history.
- **Sell rule:** Not computed: same reason. The payout, current ratio and debt filters are shown.
- **Needs:** 7-20 years of annual dividends and prices per stock; the scan holds today's yield only
- **Source:** AAII Geraldine Weiss screens; IQ Trends

### Fama-French five factors

**Who:** Eugene Fama and Kenneth French; AQR. **What they look for:** The academic factor model: value, profitability, conservative investment, size and market.

| Rule | Number or test | Source |
|---|---|---|
| Value (HML) | Book/market. | Fama-French (2015) |
| Profitability (RMW) | Operating profit / book equity. Gross profit/assets is the closest scan field. | Fama-French (2015) |
| Investment (CMA) | Asset growth: conservative (low growth) is better. | Fama-French (2015) |
| Momentum (UMD) | 12-1 return; not in the five-factor model but tested beside it. | Fama-French data library |
| Quality minus junk | Profitability, growth and safety, from AQR. | AQR QMJ |

- **Status in this app:** Part in this data.
- **What 'pass' means here:** Top third of the three-factor composite.
- **Buy zone:** Top third of the three-factor composite.
- **Sell rule:** Yearly rebalance. The project's measured results are in reports/factor_lab.md.
- **Needs:** size and market factors need the whole market, not one index scan
- **Source:** Fama-French (2015); French data library; AQR QMJ and BAB papers

### Mohnish Pabrai — Dhandho

**Who:** Mohnish Pabrai. **What they look for:** Buy at least 50% below intrinsic value, in a simple business you understand.

| Rule | Number or test | Source |
|---|---|---|
| Discount | Price at least 50% below intrinsic value, today and in 2-3 years. | The Dhandho Investor |
| Questions | Circle of competence, a moat, able and honest managers, minimal downside. | The Dhandho Investor |

- **Status in this app:** Applied.
- **What 'pass' means here:** Price at or below 50% of the app's fair value.
- **Buy zone:** At or below 50% of the app's fair value.
- **Sell rule:** When price reaches intrinsic value or the business changes.
- **Needs:** your own intrinsic value; the app's fair value is the median of its models
- **Source:** The Dhandho Investor; Pabrai interviews

### Martin Zweig — GARP growth

**Who:** Martin Zweig, Winning on Wall Street. **What they look for:** Strong earnings and sales growth at a P/E that is not too low and not too high, with positive price strength and moderate debt.

| Rule | Number or test | Source |
|---|---|---|
| Earnings growth | Same-quarter EPS growth positive for four quarters and 3-year annualized EPS growth of at least 15%; the last quarter's growth should also be at least 30% or above the 3-year rate. The scan holds one EPS growth number, so 30% or more is the floor used. | AAII Zweig screen; Winning on Wall Street (1997) |
| Sales growth | Annualized sales growth of at least 15% over the last three fiscal years. | AAII Zweig screen |
| P/E band | P/E above 5.0 and below 1.5 times the median P/E of the stock universe. The scan's own median P/E is the universe here. | AAII Zweig screen |
| Relative price strength | Positive relative strength against the S&P 500 over the last 26 weeks. Stand-in: 12-1 price momentum above zero. | AAII Zweig screen |
| Exclusions | No ADR or ADS, and no REIT or closed-end fund. The scan checks Is International = No and the Sector/Industry label for REIT. | AAII Zweig screen |
| Debt and liquidity | Debt moderate against industry norms, volume in the top 75% of the universe and no heavy insider selling. Stand-in: Debt/Equity at or below the scan median; volume and insider selling are not checked. | AAII Zweig screen |

- **Status in this app:** Part in this data.
- **What 'pass' means here:** 6 of 6 checks (EPS growth >= 30%, 3-year sales growth >= 15%, P/E band, momentum, ADR/REIT exclusion, debt at or below the scan median).
- **Buy zone:** Passes all six checks; the P/E ceiling is 1.5 times the scan median P/E times EPS.
- **Sell rule:** No fixed price sell rule in the AAII summary; it is a monthly re-ranked list. A momentum turn negative fails a check.
- **Needs:** four quarters of EPS and sales growth, 3-year EPS growth, 26-week relative strength against the S&P 500, average trading volume and insider selling data
- **Source:** AAII Journal, 'Martin Zweig's Winning Approach to Investing in Long-Term Growth Stocks' (May 2008); Martin Zweig, Winning on Wall Street (1997)

### Tobias Carlisle — Acquirer's Multiple

**Who:** Tobias Carlisle, The Acquirer's Multiple. **What they look for:** Buy the whole business cheap: enterprise value against operating earnings, with cash-backed earnings, modest debt and no financials.

| Rule | Number or test | Source |
|---|---|---|
| Acquirer's Multiple | Enterprise value / operating earnings. The scan holds EV / EBIT, which is close but uses reported EBIT rather than operating earnings built from the income statement. | The Acquirer's Multiple (2017); acquirersmultiple.com |
| Cheapness | Carlisle's site screen used a multiple below 12x in its November 2026 update; in a 2019 podcast interview he said he likes to buy below 10x. | acquirersmultiple.com screen update (Nov 2026); DIY Investing podcast (2019) |
| Cash and debt | Positive free cash flow yield and debt/equity below 50%, from the site's filters. He also asks for solvency and liquid assets, with earnings backed by cash. | acquirersmultiple.com screen update (Nov 2026); The Acquirer's Multiple |
| Universe | Financial companies are left out because debt is part of how they operate, so enterprise value is not comparable. | acquirersmultiple.com FAQ |
| 5-year return on assets | The site includes five-year average return on assets above 15%. The scan holds one year of ROE, not five-year ROA, so this check is not run. | acquirersmultiple.com screen update (Nov 2026) |

- **Status in this app:** Part in this data.
- **What 'pass' means here:** 4 of 4 checks (EV/EBIT under 12, positive FCF yield, Debt/Equity under 0.50, not a financial company).
- **Buy zone:** EV/EBIT below 12x (he prefers below 10x), positive free cash flow yield, debt/equity under 0.50, and not a financial company.
- **Sell rule:** No fixed sell rule in the book. In the 2019 podcast he said he may sell as the multiple moves to 15-20x.
- **Needs:** operating earnings built from the income statement and five-year average return on assets; EV/EBIT is the app's stand-in
- **Source:** Tobias Carlisle, The Acquirer's Multiple (2017); acquirersmultiple.com FAQ, formula page and November 2026 screen update; DIY Investing podcast (2019)

### Terry Smith — Fundsmith quality

**Who:** Terry Smith, Fundsmith. **What they look for:** Own high-quality businesses that earn high returns on capital in cash, need little debt, and grow at a price that is not too high.

| Rule | Number or test | Source |
|---|---|---|
| Return on capital | High return on operating capital employed, in cash. The Stockopedia Fundsmith screen asks for ROCE above 14%; the scan holds ROE, which is the stand-in. | Fundsmith Owner's Manual; Stockopedia Terry Smith screen |
| Valuation | Attractive free cash flow valuation: the Stockopedia screen asks for price/free cash flow below 30, which is a free cash flow yield of at least 3.3%. | Stockopedia Terry Smith screen; Fundsmith Owner's Manual |
| Leverage | No significant leverage: interest cover above 10x and net debt below 5 times net profit in the screen. Net debt per share is minus the scan's net cash per share; net profit is EPS from P/E times shares. | Fundsmith Owner's Manual; Stockopedia Terry Smith screen |
| Sectors | The Stockopedia screen covers consumer, technology, communication, healthcare and industrial companies. Fundsmith also excludes several sectors outright (such as tobacco and defence); the scan's sector labels do not map to that list exactly. | Stockopedia Terry Smith screen; Fundsmith fund factsheet |
| Growth | Growth from reinvesting cash at high returns. The screen asks for five-year free cash flow growth above 0%; the scan holds no five-year cash flow history. | Fundsmith Owner's Manual |
| Other filters | Market capitalisation above 500 million pounds and operating margin above 15% in the Stockopedia screen; the scan holds neither field. | Stockopedia Terry Smith screen |

- **Status in this app:** Part in this data.
- **What 'pass' means here:** 5 of 5 checks (ROE >= 14%, FCF yield >= 3.3%, interest cover >= 10x, net debt <= 5x net profit, sector in the screen list).
- **Buy zone:** All five checks: ROE at or above 14%, FCF yield at or above 3.3%, interest cover at or above 10x, net debt at or below 5 times net profit, and a sector in the screen list.
- **Sell rule:** Fundsmith is a long-term buy-and-hold fund and publishes no price sell rule. In this app a name leaves the list when a check fails.
- **Needs:** return on operating capital employed, operating margin, five-year free cash flow growth and the Fundsmith sector exclusion list; ROE and FCF/EV are the app's stand-ins
- **Source:** Fundsmith Owner's Manual and fund criteria (fundsmith.co.uk); Stockopedia, 'Building a Terry Smith Portfolio with UK Shares' (Dec 2023)

### AAII — Fundamental Rule of Thumb

**Who:** AAII Journal (2004), Fundamental Rule of Thumb screen. **What they look for:** Add the earnings yield, the earnings kept in the business against book value, and the dividend yield; take the highest scores with modest debt.

| Rule | Number or test | Source |
|---|---|---|
| Score | Earnings yield (EPS / price) + earnings retained to book value ((EPS - dividends per share) / book per share) + dividend yield. The screen takes the highest 50 scores. | AAII Journal, 'Screening for Value Using the Fundamental Rule of Thumb' (Nov 2004) |
| Balance sheet | Total liabilities / total assets below the industry median. The scan holds Debt/Equity only, so Debt/Equity at or below the scan median is the stand-in. | AAII Journal (Nov 2004) |
| Exclusions | No OTC stocks, ADRs, REITs or closed-end funds. The scan checks Is International = No and the Sector/Industry label for REIT; OTC and closed-end fund flags are not checked. | AAII Journal (Nov 2004) |

- **Status in this app:** Part in this data.
- **What 'pass' means here:** Top 50 scores of today's scan among the eligible names (ADR and REIT excluded, Debt/Equity at or below the scan median).
- **Buy zone:** Top 50 scores among the names that pass the exclusions and debt check.
- **Sell rule:** The AAII article gives no sell rule; it tracks a monthly list.
- **Needs:** total liabilities and total assets by industry, and closed-end fund and OTC flags; only names with a dividend yield on file are scored
- **Source:** AAII Journal, 'Screening for Value Using the Fundamental Rule of Thumb' (November 2004)

### Howard Marks, Seth Klarman, Philip Fisher, John Templeton

**Who:** Four more well-known investors. **What they look for:** They publish a process, not a formula. Read them for judgment, not for a threshold.

| Rule | Number or test | Source |
|---|---|---|
| Howard Marks | Second-level thinking: how much optimism is already in the price? You cannot predict, you can prepare. | Oaktree memos |
| Seth Klarman | Margin of safety, private-market value and scenario analysis. | Margin of Safety |
| Philip Fisher | 15 qualitative points and scuttlebutt research; allow three years before judging a buy. | Common Stocks and Uncommon Profits |
| John Templeton | Buy at the point of maximum pessimism; keep a wish list with prices set in advance. | Templeton interviews |

- **Status in this app:** No numeric screen.
- **What 'pass' means here:** no numeric screen
- **Buy zone:** No formula.
- **Sell rule:** No formula.
- **Needs:** judgment
- **Source:** Oaktree memos; Margin of Safety; Common Stocks and Uncommon Profits

## Not in this data

| Rule | Needs | Why it is not run |
|---|---|---|
| Geraldine Weiss yield bands | 7-20 years of dividends and prices per stock | The scan holds today's dividend yield only. |
| Buffett 10-year ROE record | 10 years of ROE per company | The scan holds one year of ROE. The 15% floor is a one-year stand-in. |
| Graham 10-year earnings and 20-year dividends | 10 years of EPS, 20 years of dividends | Not in the scan. |
| Greenblatt exact return on capital | net working capital and net fixed assets | Gross profit/assets is the tested stand-in. |
| O'Neil pivot, base shape and breakout volume | daily bars, base shape, 50-day average volume | The scan holds the 52-week range and the 200-day average only. |
| Cramer 30-day wait and two good quarters | warning and earnings-miss dates | The scan holds the next earnings date only. |
| Blackstone private deals (IRR, MOIC, LTV) | deal cash flows, appraisals, loan terms | Private markets. Only cash yield, interest cover and Altman Z carry over. |
| Vanguard and BlackRock optimizers | covariance matrix, size buckets, risk model | The page runs the public factor ranks and Z-scores across one list only. |
| BlackRock / MSCI quality variability | 5 years of EPS growth | The quality Z uses ROE and leverage only; earnings variability is not in the scan. |
| Marks, Klarman, Fisher, Templeton | judgment | They publish no numeric screen. |
| Zweig four-quarter EPS and sales growth, 26-week relative strength vs the S&P 500, volume rank and insider selling | quarterly history, index-relative strength, trading volume, insider trades | The scan holds one EPS growth, one 3-year sales growth and 12-1 momentum. |
| Carlisle five-year average return on assets | 5 years of ROA per company | The scan holds one year of ROE. EV/EBIT is the app's stand-in for operating earnings. |
| Fundsmith ROCE, operating margin, five-year free cash flow growth and excluded sectors | ROCE, operating margin, 5-year free cash flow history, exact sector list | The scan holds ROE, FCF/EV and sector labels only. |
| AAII Rule of Thumb liabilities/assets by industry | total liabilities, total assets and industry medians | The scan holds Debt/Equity only; the scan median Debt/Equity is the stand-in. |

## How a check is counted

- A check turns true only when the number is present and meets the rule. A blank number counts as a failed check, never as a pass.
- Graham Number = sqrt(22.5 x EPS x book value per share). EPS and book per share come from the row's own P/E and P/B, so the number needs no extra input.
- Vanguard, BlackRock, Neff and Dreman compare a name with today's scan list (percentile or Z-score). The list is the S&P 500 scan, not the whole market.
- Lynch's PEG uses the scan's one-year EPS growth (last quarter against a year earlier, clipped at 60%). It is a rough screen, not his long-term growth rate.
- Zweig and the AAII Rule of Thumb compare a name with today's scan list: the scan median P/E and the scan median Debt/Equity are their market or industry stand-ins.
- Zweig's 30% EPS floor uses the scan's single EPS growth number; the 3-year sales growth check uses the scan's own 3Y Revenue Growth % field. Four-quarter persistence, volume rank and insider selling are not in the scan.
- Carlisle's Acquirer's Multiple uses EV/EBIT as the stand-in for operating earnings. His 5-year ROA filter is not in the scan.
- Fundsmith's checks follow the published Stockopedia Terry Smith screen: ROCE above 14% (ROE stands in), price/FCF below 30 (FCF yield at least 3.3%), interest cover above 10x, net debt below 5x net profit, and the screen's sector list. Five-year cash flow growth and market cap are not checked.
- The AAII Rule of Thumb score is in percent: earnings yield + earnings retained to book + dividend yield. A name needs a dividend yield on file to score.
