# Competitor buy-zone and feature review — 2027-01-01

Research only. No app score, weight, rank, bucket, buy-zone rule or alert
logic was changed.

## Method

- Gemini (`gemini-3-flash-preview`) watched the downloaded 45-second Facebook
  reel at <https://www.facebook.com/share/r/1K73XQQmAz/> and transcribed the
  speech and on-screen text.
- Six web research workers read official product pages, help centres and
  independent reviews for 30+ stock platforms, websites and trading programs.
- A claim is marked **unverified** when it comes from vendor marketing or a
  video. "Unknown" means the vendor does not publish the calculation.

## 1. The Facebook reel

The reel is a Tim Bohen / StocksToTrade advertisement for **Oracle** alerts and
the free StocksToTrade app.

- Spoken claim in the video: "This one trading bot scans all 15,000 stocks and
  then texts me the one ticker to watch. Plus it recommends where to set my
  stop loss, when to buy, and when to sell. And so far it's already alerted us
  of over 2,000 winning picks." It shows NWGL "signaled at $3" and "jumped up
  to $8 in one day" for 133% (unverified anecdote; a small on-screen disclaimer
  says past performance does not guarantee future results).
- The Facebook caption says **19,000 stocks every second**. The video and the
  official platform page say **15,000 stocks**. No latency test or feed
  specification supports "every second".
- Gemini found these on-screen table columns: **Stop Loss, Buy Zone, Profit
  Delta, Sell Zone**, with rows such as SXTC, LGCL, OLB and QTEX. No formula,
  input or calculation is shown.
- StocksToTrade's own help centre calls Oracle's formulas **proprietary** and
  says it picks about **20 stocks**, locks them after the open, and shows a
  long/short bias, signal prices, support/resistance levels, deltas and
  min/max. Tim Bohen's article says he cannot tell the exact algorithm.
- Official platform price: **$179.95/month or $1,899.50/year** (14-day trial
  from $7; add-ons extra). The mobile app landing page promises free daily
  alerts, but the help centre says the mobile app has fewer features than the
  desktop platform. In-app purchase prices were not verified.
- The video shows **no calculation** for Buy Zone, Stop Loss, Profit Delta or
  Sell Zone. The "2,000 winning picks", 133% day gain and "5-to-1 risk ratios"
  are marketing claims without an audited track record.

## 2. How other tools define a buy zone, score or fair value

| Platform | What it sells | What is disclosed | What is not disclosed |
| --- | --- | --- | --- |
| **StocksToTrade Oracle** | Intraday long/short alerts, signal price, stop, buy zone, sell zone | About 20 low-float/volatile names; support/resistance and signal levels displayed; some scanner filters | Exact formula, thresholds, weights, risk/reward rule, ranking and track record |
| **Trade Ideas (Holly, OddsMaker)** | AI entry/stop signals and event backtester | Holly retests strategies nightly and supplies entry and stop (usually about 3% from entry, gaps can be worse); OddsMaker uses about 64 days of one-minute bars; profit factor = gross profit / gross loss | Holly strategy formulas, Smart Stop weighting, full audited track record |
| **Benzinga Pro** | Price/volume/options event alerts, 0–100 score | Some price/volume spike thresholds and block-trade definitions (official help articles conflict); 0–100 score uses momentum, catalysts, unusual activity and context | Score weights and current live signal thresholds |
| **MarketBeat** | Analyst consensus rating, target and MarketRank | Latest rating per analyst in 12 months; Sell=1, Hold=2, Buy=3, Strong Buy=4; mean rating with published thresholds; mean target; MarketRank has 6 categories | MarketRank weights, Idea Engine and Momentum Alert rules |
| **TipRanks** | Analyst consensus, Smart Score, star ranks | Last three months of ratings; Buy=1, Hold=3, Sell=5 with published thresholds; average target; Smart Score is 1–10 from 8 factors; star ranking uses success rate, average return and Z-test | Smart Score weights (older pages said equal weighting; current pages call it proprietary), star formula |
| **Zacks** | Zacks Rank #1–#5 and estimates | Four inputs: agreement, magnitude, upside (Most Accurate Estimate) and surprise; percentile groups (top 5% #1, next 15% #2, middle 60% #3, next 15% #4, bottom 5% #5) | Composite weights, raw cutoffs, target-price model |
| **TradingView** | Technical rating, screeners, consensus target | 15 moving-average inputs and 11 oscillator inputs scored +1/0/−1; overall is the mean of both groups; target is the mean of analysts' 12-month targets | Exact buy/sell score cutoffs; no house fair-value DCF |
| **Finviz** | Screener with ratios and technical filters | Standard formulas for P/E, forward P/E, PEG, market cap, RSI buy/sell descriptions | No proprietary fair value or composite buy-zone score |
| **StockInvest.us** | Technical score and "Top Buy" lists | Top 100 buys need a score of +5 or higher, a rising 3-month trend and room from trend-channel edges | Underlying score formula; no official discrete "Buy Zone" definition found |
| **Simply Wall St** | DCF fair value and Snowflake | Uses four DCF variations (including two-stage DCF and dividend discount); analyst estimates feed the model; Snowflake is 5 criteria × 6 binary checks | Exact discount rate/WACC, fade assumptions and full check thresholds |
| **Morningstar** | Analyst fair value, moat, stars | Proprietary DCF built by analysts; moat is qualitative (intangible assets, switching costs, network effect, cost advantage, efficient scale); stars compare price with fair value adjusted for uncertainty | Exact model assumptions and star boundaries |
| **Stock Rover** | DCF fair value and margin of safety | DCF uses WACC, forward EBITDA growth fading toward industry average by year 5; margin of safety = gap to fair value; peer valuation rating is 0–100 | Final proprietary adjustments and buy-zone threshold; no fixed "buy zone" |
| **Koyfin** | Multiples, estimates, custom formulas | Valuation multiples, consensus estimates and custom formula builder | No house fair-value or buy-zone formula |
| **TIKR** | Valuation model builder | Guided model uses growth, margin and exit P/E; shows target price, annualised return, IRR and bull/base/bear cases | No precomputed house fair value or "buy below" price |
| **Seeking Alpha** | Quant grades | Value grade is sector-relative over P/E, P/B, P/S, EV/EBITDA and forward estimates; over 100 metrics; overall rating is not a simple average | Factor weights and exact grade cutoffs |
| **Finbox** | Fair value estimate | Blends models including DCF, comparables and dividend discount; upside = fair value / price − 1 | Aggregation weights and default assumptions |
| **Old School Value** | Many model values and scores | DCF variants (EPS, FCF, owner earnings), DDM, EPV, Graham, NCAV, EBIT multiples; OSV Value Score weights Price/FCF most | Composite aggregation formula and universal buy-zone threshold |
| **GuruFocus** | GF Value, DCF, GF Score | GF Value blends historical multiples, price/fundamentals and growth; published bands: <0.7 significantly undervalued, 0.7–0.9 modestly undervalued, 0.9–1.1 fair, 1.1–1.3 modestly overvalued, >1.3 significantly overvalued; DCF MOS = (intrinsic value − price) / intrinsic value | GF Value weights and exact model |
| **Value Line** | Target ranges, Timeliness and Safety ranks | 18-month and 3–5-year target ranges from projected earnings and P/E; Timeliness ranks ~1,700 stocks 1–5 | Full formulas and weights |
| **Danelfin** | 1–10 AI Score | Probability of beating a benchmark over next 3 months; about 10,000 features per security per day from technical, fundamental and sentiment data; vendor backtest published | Model weights, exact features, "buy zone"; backtest is vendor-run |
| **Kavout** | Kai Score 1–9 | Combines fundamentals, technicals and alternative data; older docs mention 200+ factors; 13 factor strategies | Model architecture and weights; track record is vendor-reported |
| **AltIndex** | 0–100 AI Score | Score bands: >80 strong buy, 60–80 buy, 45–60 hold, 31–45 sell, ≤31 strong sell; uses social, web traffic, hiring, insider/Congress, fundamentals and momentum | Pillar weights, exact inputs, normalization; vendor backtest is short and gross of costs |
| **Tickeron** | Pattern and trend signals | About 39 chart-pattern types; breakout, target, confidence and historical pattern odds | Exact models; independent review challenges simulated/sandbox track records |
| **Composer** | Rules-based automated portfolios | Users write the rules; backtests use daily adjusted closes, estimated fees and default 1 bp slippage; live decisions in the last 15 minutes before close | No house stock score or buy zone |
| **TrendSpider** | Charting, scanners, AI strategies | User-built AI strategy looks for take-profit X% before stop-loss Y%; 70+ built-in scans; strategy tester has out-of-sample and Monte Carlo tools | AI strategy is a black box; alert buffer is not a buy zone; independent tests found data/backtest caveats |
| **Robinhood, Webull, Schwab, Fidelity, IBKR, eToro** | Broker tools | Robinhood Cortex and screeners; Webull Quant Ratings (weights unknown); Schwab thinkorswim 400+ studies and Sizzle Index (option volume / 5-day average); Fidelity Recognia patterns/stops; IBKR AI Screeners and research; eToro condition alerts | Broker buy-zone/composite formulas are not disclosed; most are tools, not a house buy zone |
| **QuantConnect, backtrader, Freqtrade** | Open-source/algo platforms | User writes the strategy; backtest, paper and live modes; Freqtrade is crypto-focused and candle-close signals | No built-in fundamental buy zone or proprietary score |

## 3. What our app already has

- A written, frozen, SEC-filing-based **16-test audit**; a published fair-value
  mix and safe-buy rule (`IN BUY ZONE`); sell rules; risk gates and a research
  confidence overlay.
- A **whole US market scan** (about 6,558 audited names) and S&P 500/400/600
  panels; S&P 500 coverage in the main app; international/ADR rows in the
  saved list.
- **Fundamental data**: SEC XBRL facts, first-reported/point-in-time checks,
  FINRA short interest, SEC Form 4 insider data, superinvestor 13F overlap,
  8-K red flags, FRED macro data, Fama-French factors.
- **Workflow**: custom rule screen, saved screens, watchlist, holdings with
  sell alerts, position sizing and Quarter-Kelly, phone push (ntfy), email,
  carrier SMS alerts, Excel download, DCF scenario with user assumptions,
  Gemini brief for a filing, paper ledger and forward scorecard with a fixed
  pass bar.
- **Auditability**: transparent formula, method freeze, published failed tests
  and forward record. Most competitors keep their buy-zone or score formula
  secret and publish only vendor-run backtests.

## 4. Gaps: things they have that we do not (or only partly have)

1. **Real-time / intraday scanning and event alerts.** StocksToTrade Oracle,
   Trade Ideas, Benzinga Pro and broker tools watch price, volume, gaps, halts,
   block trades and options activity every second. Our scans run from saved
   files on a daily/weekly schedule; alerts are not intraday event triggers.
2. **Charting, technical indicators and chart patterns.** TradingView,
   TrendSpider, thinkorswim and Fidelity Recognia offer hundreds of indicators,
   drawing tools, candlestick/pattern detection, support/resistance and
   Fibonacci/ABCD zones. We have only a small technical context (200-DMA,
   12-1 momentum, volatility, beta, 52-week range).
3. **Global, ETF, options, crypto and FX coverage.** TradingView, TIKR, Koyfin,
   Simply Wall St, Finbox and StockInvest cover tens of thousands of non-US
   names plus ETFs; broker tools include options chains, Greeks, IV and crypto.
   Our scan is US-listed stocks (with ADR/international rows in the list);
   options and crypto are not covered.
4. **Deep analyst estimates and revisions.** Zacks, TipRanks, MarketBeat and
   TradingView use full consensus estimates, estimate-revision history,
   surprise history and analyst ratings. We show a current analyst target and
   some EPS revision data as context, but not a full point-in-time estimate
   history or an estimate-revision rank.
5. **Alternative and social data.** AltIndex uses social mentions, web traffic,
   app downloads, hiring and employee reviews; TipRanks and Danelfin use news
   and crowd sentiment. We have short interest, insider trades, 13F, macro and
   filing flags, but not social/buzz or web-traffic data.
6. **AI assistants and natural-language screeners.** TradingView AI Screener,
   IBKR AI Screeners, Robinhood Cortex, Simply Wall St Charlie and TrendSpider
   Sidekick answer questions and build screens. We have a Gemini summary of one
   filing and a rule parser, but not a general AI screen or chat over the scan.
7. **Broker execution and automation.** Robinhood, Webull, Schwab, IBKR, eToro,
   Composer and Trade Ideas connect to brokers, support fractional shares,
   paper-trading accounts or automated orders. We have a paper ledger and
   position sizing, not live trading or broker routing.
8. **Deeper valuation and scenario tools.** Simply Wall St, Stock Rover,
   Finbox, Old School Value, Morningstar, TIKR and Value Line offer several
   valuation models, analyst-driven DCFs, target ranges, bull/base/bear
   scenarios and IRR/sensitivity. We have one filing-based fair value mix and
   one user-set DCF scenario; no full multi-model scenario suite.
9. **Commercial data breadth and exports.** Transcripts, full 13F holdings,
   options chains, vendor point-in-time data, APIs, bulk CSV/Excel and
   institutional feeds are paid upgrades at most competitors. Our data is
   free/limited and our export is mainly the Top 10 Excel workbook.

## 5. Main sources

- Facebook reel: <https://www.facebook.com/share/r/1K73XQQmAz/>
- StocksToTrade: <https://lp.stockstotrade.com/algo-stt-app/>,
  <https://stockstotrade.com/platform/>,
  <https://support.stockstotrade.com/hc/en-us/articles/12761370640023-Breakdown-of-the-Oracle-Algorithm-Scanner>,
  <https://stockstotrade.com/how-to-use-stockstotrades-oracle>,
  <https://support.stockstotrade.com/hc/en-us/articles/4405721952791-StocksToTrade-Plans-and-Costs>
- Trade Ideas: <https://www.trade-ideas.com/features/ai-signals/>,
  <https://www.trade-ideas.com/guide/chapter/22/22Backtesting_Oddsmaker.html>,
  <https://www.trade-ideas.com/pricing>
- Benzinga: <https://www.benzinga.com/pro/handbook>,
  <https://help.benzinga.com/en/articles/2568655-signals-what-s-that>,
  <https://www.benzinga.com/pro/pricing>
- MarketBeat: <https://www.marketbeat.com/stocks/NASDAQ/AMZN/forecast/>,
  <https://www.marketbeat.com/faq/>
- TipRanks: <https://www.tipranks.com/faq>,
  <https://www.tipranks.com/glossary/s/smart-score>
- Zacks: <https://advisortools.zacks.com/Content/ZAT_ZacksRankGuide.pdf>,
  <https://www.zacks.com/help/est_research.php>
- TradingView: <https://www.tradingview.com/support/solutions/43000614331-technical-ratings/>,
  <https://www.tradingview.com/support/solutions/43000734804-target-price>
- Finviz: <https://finviz.com/help/screener>, <https://finviz.com/elite>
- StockInvest.us: <https://stockinvest.us/intro>,
  <https://stockinvest.us/list/buy/top100>
- Simply Wall St: <https://support.simplywall.st/hc/en-us/articles/4751563581071-Understanding-the-Valuation-section-in-the-company-report>,
  <https://support.simplywall.st/hc/en-us/articles/360001740916-How-does-the-Snowflake-work>
- Morningstar: <https://www.morningstar.com/investing-terms/fair-value-estimate>
- Stock Rover: <https://www.stockrover.com/metrics/fair-value-dcf-model>,
  <https://www.stockrover.com/support-database/how-are-fair-value-and-margin-of-safety-calculated>
- Koyfin: <https://www.koyfin.com/help/global-equities-fundamentals-valuatiion>
- TIKR: <https://support.tikr.com/hc/en-us/articles/41118126176667-Forecasting-upside-with-TIKR-s-Valuation-Model-Builder>
- Seeking Alpha: <https://help.seekingalpha.com/premium/quant-ratings-and-factor-grades-faq>
- Finbox: <https://finbox.com/blog/the-finbox-fair-value>,
  <https://finbox.com/blog/the-25-most-used-filters-for-stock-screens>
- Old School Value: <https://www.oldschoolvalue.com/guide-to-stock-valuation>
- GuruFocus: <https://www.gurufocus.com/term/gf-value>,
  <http://www.gurufocus.com/screener/gf-value>,
  <https://www.gurufocus.com/term/intrinsic-value-dcf-earnings-based>
- Value Line: <https://www.valuelinepro.com/ranking-system>
- Danelfin: <https://danelfin.com/how-it-works>,
  <https://help.danelfin.com/en/articles/how-are-the-ai-scores-and-subscores-calculated>
- Kavout: <https://www.kavout.com/k-score>
- AltIndex: <https://altindex.com/autopilot/whitepaper>
- Tickeron: <http://tickeron.com/stock-pattern-screener>,
  <https://tickeron.com/stock-tpe>
- Composer: <https://help.composer.trade/article/67-backtest-basics>,
  <https://help.composer.trade/article/78-slippage-and-fees>
- TrendSpider: <https://help.trendspider.com/kb/ai-strategies/what-is-an-ai-strategy>
- Brokers: <https://robinhood.com/us/en/support/articles/stock-screeners>,
  <https://www.webull.com/stock-trading>,
  <https://www.schwab.com/trading/thinkorswim/desktop>,
  <https://www.fidelity.com/products/atbt/help/ActiveTraderTools_Chart_Help.html>,
  <https://www.interactivebrokers.com/en/trading/ai-hub.php>,
  <https://edge.etoro.com/blog/condition-alerts>
- Open source: <https://www.quantconnect.com/docs/v2/cloud-platform/live-trading/brokerages/quantconnect-paper-trading>,
  <https://backtrader.com/home/features>,
  <https://www.freqtrade.io/en/stable/strategy-customization>
