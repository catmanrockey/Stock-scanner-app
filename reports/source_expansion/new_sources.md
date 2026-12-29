# New free and paid data sources beyond the current repo

Date: 2026-12-29. Research only. No production file, score, rank, buy-zone rule,
or existing report was changed. No new account, key, purchase, or scrape of a
paywalled page was used.

Method: read the existing source reports first (`reports/free_data_guide.md`,
`free_source_tests.md`, `source_hunt_summary.md`, `data_sources_hunt.md`, and
`reports/buyzone_research/worker_news.md`), then searched the web and read
official pricing and documentation pages. Prices and limits below were seen on
those pages on 2026-12-29 unless marked uncertain. Vendor pages and exchange
rules change often; check again before paying. "Verified" means the vendor page
showed it. "Uncertain" means the page did not state it, pages disagreed, or the
service was too new to trust without a live test.

The repo already has keys or code for: SEC EDGAR, Yahoo/yfinance, FRED, FINRA
short interest, Tiingo, FMP, EODHD, Alpha Vantage, Twelve Data, Wisesheets,
Business Quant, Massive/Polygon, Tavily, Gemini, Kaggle, Figurewell, ZipLime and
Quotelinks. The ranked list below focuses on what adds data the repo does **not**
have, especially: point-in-time fundamentals, historical analyst targets and
revisions, historical 13F holdings, dated news/events, and unconventional
signals.

## 1. Top 25 ranked sources and upgrades

| Rank | Source | Adds data we lack | Cost and limits (seen on official page) | First verdict |
|---:|---|---|---|---|
| 1 | **SEC Form 13F Data Sets** | All-manager 13F holdings history, 2013 to 2026 | **Free**, no key. Quarterly ZIPs about 82-100 MB each; updated quarterly | **Top free win.** Adds long 13F history the repo does not store. Use with SEC User-Agent and 10 req/s limit. |
| 2 | **Business Quant API** (existing key) | Statements 20Y+, analyst estimates, 13F ownership, insider, Congress, macro; transcripts since 2019 on Max | Free 0 USD, 300 calls/day, 50 holders/page, preview on paid endpoints. Pro 29 USD/mo billed annually; Max 69 USD/mo billed annually (full API, transcripts) | **Best existing-key upgrade.** Test existing key first; Max is the cheapest path to transcripts and full institutional data if the current key is on Free. |
| 3 | **Sharadar SF1 direct API** | As-reported and restated fundamentals back to 1998; active and delisted; daily fundamentals, events, actions, insiders, institutional holdings, S&P 500 history | Fundamentals 19/29/39 USD/mo for 5/10/full years; Bundle 29/49/69 USD/mo or 299/399/499 USD/yr | **Best paid value for the 2010-2025 freeze.** Personal use only, no commercial use or redistribution. Strongest way to fix survivorship and restatement bias. |
| 4 | **Tiingo Fundamentals** (existing key) | As-reported fundamentals with filing date, 14,000+ tickers including ADR/OTC, 80+ indicators, daily ratios; 20+ years | Power 30 USD/mo. Add-on: 3 years 9.99 USD/mo (99/yr); 10 years 29.99 USD/mo (199/yr); 20+ years 49.99 USD/mo (299/yr) | **Good existing-key paid upgrade.** As-reported is true point-in-time; internal use only. Does not include analyst estimates or transcripts. |
| 5 | **SEC EDGAR Full-Text Search** | Dated filing text search since 2001, with form, CIK and date filters; no key | **Free**, no key. Send User-Agent; stay under 10 req/s | **Free quick win for event research.** Search for `going concern`, `material weakness`, `restatement`, `impairment`, or supply-chain terms in 10-K/10-Q/8-K filings. Undocumented JSON endpoint; test and cache. |
| 6 | **Eulerpool** | 85,000+ stocks in 130 countries; full annual/quarterly statements and ratios; 100+ years prices; 363+ endpoints; analyst estimates on paid | Free 0 USD, 100,000 requests/mo, non-commercial. Builder 990 USD/yr (about 82.50/mo) includes estimates, segments, commercial use. Analyst estimates page says point-in-time history add-on 250 USD/mo (page conflict; verify) | **Best new free fundamentals/fallback.** Free tier is large. Verify data quality, restatement handling and true point-in-time before trusting the 250 USD/mo add-on. |
| 7 | **SentiSense** | Price-target band and analyst count on free; analyst actions/estimates, KPIs/segments, insider/institutional/congress, options analytics, sentiment on paid | Free 0 USD, 1,000 req/mo, 30/min, preview (11 sample companies full). Pro 15 USD/mo list, 6.75 USD/mo current promo, no cap. Data License from 300 USD/mo list (135 launch) to display data in a product | **Cheapest analyst/target/sentiment layer.** Great for starting a forward archive now. Deep point-in-time history is not documented; display rights cost more. |
| 8 | **OHLC.io** | US/CA/UK/EU/AU prices, fundamentals, financial statements with `as_of` revisions, SEC facts, analyst estimates on Pro | Free 0 USD, 25,000 credits/day, 100 US symbols/day, 5 years, 30/min. Developer 49 USD/mo; Pro 149 USD/mo adds estimates with 15 years "as published" | **Best new point-in-time-style API on a budget.** Free tier fits a watchlist or 100 names; Pro clears whole-market symbol caps and adds estimates. Personal only until Commercial 899 USD/mo. |
| 9 | **FMP Ultimate** (existing key) | Full global statements, estimates, news, 13F holdings, earnings-call transcripts, bulk data; Starter adds US statements, insider, Senate/House trades, filings | Basic free 250 calls/day. Starter 19 USD/mo billed annually (29 monthly); Premium 49 USD/mo annual (69 monthly); Ultimate 99 USD/mo annual (139 monthly) | **Best one-vendor bundle using an existing key.** Ultimate is the only tier with 13F, transcripts and bulk; Starter is a cheap step up for US fundamentals and political/insider trades. Display licence separate. |
| 10 | **sec-api.io** | Structured SEC data: 13F holdings from May 2013, insider, N-PORT, 30+ years filings, XBRL, extractor | Free 100 calls total. Personal & Startups 49 USD/mo or 588/yr; Business Internal 199 USD/mo or 2,388/yr adds full-text search, 13D/G, N-PORT; Enterprise for redistribution | **Good paid alternative to raw SEC.** Personal includes 13F, 50 GB/mo, 20 req/s. SEC raw data is free, but this saves parsing time and adds historical/real-time APIs. |
| 11 | **QuiverQuant API** | Congress trades, dark pool/off-exchange, government contracts, lobbying, insider, 13F holdings, top shareholders, patents, app ratings, layoffs, Polymarket, news | Hobbyist 30 USD/mo (25 annual); Trader 75 USD/mo (62.50 annual) adds insider, 13F, patents, app ratings, newsfeed; Startup 250 USD/mo (125 first-year if under 1M revenue) for commercial use | **Best broad unconventional bundle.** Hobbyist + Trader cover many ideas in one key. Non-commercial plans. 13F depth not published; verify before relying on it. |
| 12 | **Marketaux** | Global news with ticker metadata, entity and sentiment data, 5,000+ sources, 30+ languages | Free 0 USD, 25 requests/day, 3 articles/request. Basic 29 USD/mo (24 annual), 2,500 req/day, 20 articles; Standard 49 USD/mo, 10,000 req/day, 50 articles | **Cheap forward news/sentiment layer.** Free tier is small but enough to test. Historical depth is not stated; use to start storing news now, not as a 2010-2025 archive. |
| 13 | **Intrinio US Fundamentals** | As-reported and standardized statements from 2006, estimates sourced from Zacks (EPS 20+ years), insider, institutional holdings | Individual from 150 USD/mo; Startup 333 USD/mo billed quarterly with commercial/display rights; Business 1,099 USD/mo; free trial available | **Established but expensive.** Useful if a commercial licence plus clean point-in-time fundamentals and Zacks estimates matter. Get a quote for exact estimate datasets. |
| 14 | **API Ninjas Earnings Call Transcripts** | Full earnings-call transcripts, speaker turns, guidance, risk factors, sentiment; 5-year history on Developer, full archive on Business | Free 3,000 calls/mo but no transcripts. Developer 59 USD/mo or 39/mo annual (100k calls); Business 149 USD/mo or 99/mo annual (1M calls; full archive; caching/storing allowed) | **Good standalone transcript API.** Business tier is needed for full archive and storage. Compare with FMP Ultimate and Business Quant Max, which bundle transcripts with other data. |
| 15 | **Tradytics** | Options flow and dark pool prints/levels/flow, dealer gamma, FINRA short interest; history since Jan 3, 2022 | Free 0 USD, 5/min and 50/day, prior completed session. Plus 39 USD/mo (299/yr), 1,000/day, live OPRA chains. Pro 69 USD/mo (499/yr), 50,000/day, dark-pool bid/ask. Business from 499 USD/mo for commercial use | **Best cheap options-flow test.** Free tier lets us check one session a day; historical flow starts 2022. Unproven as a safe-buy input, so test as a warning/filter before paying for Pro. |
| 16 | **Estimize** | Crowd-sourced and analyst EPS/revenue consensus, individual estimates, Estimize Signal; point-in-time history back to 2012 on institutional/academic licences | Premium Plus 249 USD/mo (21-day free trial; 100 calls/day then 300/min); Academic/Institutional licence quoted; equity history can be queried by date range | **Only clear crowd-estimate point-in-time archive found.** Expensive; the API tier's exact historical depth needs a sales answer. Lower priority than Zacks/Intrinio unless crowd estimates are the goal. |
| 17 | **Adanos sentiment API** | Reddit, X, news, Polymarket and crypto sentiment; 50,000+ tickers; 38 endpoints | Free 0 USD, 250 req/mo, 100/min, 30-day history, non-commercial. Hobby 29 USD/mo non-commercial; paid higher tiers not fully reviewed | **Low-cost social sentiment experiment.** Only 30 days of history on free; useful to start collecting forward. Has no proven link to safe-buy prices yet. |
| 18 | **Unusual Whales** | Options flow, dark pool, GEX, news, prediction markets; 13F data downloads; 1-2 years API history | API Options Starter 99 USD/mo (25k req/mo, 1 year); Basic 150 USD/mo (2 years); Advanced 375 USD/mo (WebSocket); 13F Data Shop 100 USD for all filers for one period; commercial starts higher | **Expensive for this use.** Useful if options flow/dark pool becomes a validated signal. Not a first paid buy; 13F history is cheaper from SEC or sec-api.io. |
| 19 | **WhaleWisdom** | 13F holdings history back to 2001, fund groups, combined holdings, backtester | Free limited site access, 2-year 13F. Standard 90 USD/quarter (300/yr) allows 50 funds and 50 stocks per 90 days via API; Pro 150 USD/quarter (500/yr), 200/200 | **API limits are too small for universe-wide work.** Useful for manual research on a few managers, not a biweekly full scan. Prefer SEC data or sec-api.io. |
| 20 | **ORATS** | Options chains, Greeks/IV, IV rank, earnings history, backtests; end-of-day data back to 2007; intraday back to 2020 | Delayed Data API 199 USD/mo (20k req/mo); Live 299 USD/mo; All-In 899 USD/mo; Trading Tools 99 USD/mo | **Too expensive for a first pass.** Keep as a later research source only if options/volatility becomes part of the safe-buy method. |
| 21 | **ClinicalTrials.gov API v2** | Trial status, phase, sponsor, enrollment, dates, conditions; refreshed weekdays daily | **Free**, no key. Base `https://clinicaltrials.gov/api/v2`; check `/version` `dataTimestamp` | **Free biotech event win.** Map sponsors to tickers for catalyst/risk warnings. No price data. |
| 22 | **openFDA** | Drug/device recalls, approvals, adverse events, labels, enforcement reports | **Free**. No key: 240 req/min and 1,000 req/day; free key: 120,000 req/day | **Free risk/event overlay for pharma, medtech, food and consumer names.** Alert on recalls and warning letters; not a valuation input. |
| 23 | **USAspending API** | Federal contracts, grants, loans and obligations by recipient over time | **Free**, no key; POST search endpoints; paced around 4 req/s | **Free revenue/risk context for defense, government services and industrials.** Adds contract trend data not in the app. |
| 24 | **LDA.gov API** | Federal lobbying registrations and quarterly reports by company, client and issue | **Free**. Anonymous 15 req/min; free API key 120 req/min; all disclosures public | **Free political-exposure overlay.** Watch sudden lobbying growth or new issues; low priority weight, low cost to test. |
| 25 | **SEC Form N-PORT Data Sets** | Quarterly ETF and mutual-fund portfolio holdings and flows | **Free**, no key. Quarterly ZIPs about 390-480 MB each; updated quarterly | **Free fund-ownership data.** Useful for ETF flow/overlap research, not direct stock buy prices. Large files; parse offline and store only summaries. |

## 2. Free quick wins and exact access steps

These cost 0 USD and need no paid plan. Most need no key at all.

| Source | Exact URL and access | Limit and caveat | What to add to the app |
|---|---|---|---|
| SEC Form 13F Data Sets | https://www.sec.gov/data-research/sec-markets-data/form-13f-data-sets ; download quarterly ZIP, read `form_13f_readme.pdf` | Public domain. Updated quarterly; filer names and CUSIPs, not tickers | Parse to manager-quarter holdings and trades; build 2013-2026 history for manager skill and buy/sell outcome tests. Keep raw ZIPs out of git. |
| SEC EDGAR Full-Text Search | https://www.sec.gov/edgar/search/efts-faq.html ; JSON backend `https://efts.sec.gov/LATEST/search-index?q=...` | Free, since 2001; send User-Agent, stay under 10 req/s; endpoint is not formally documented and caps at 10,000 results | Search recent filings for going-concern, material weakness, restatement, impairment, buyback, guidance and supply-chain phrases; date each hit. |
| SEC Form N-PORT | https://www.sec.gov/data-research/sec-markets-data/form-n-port-data-sets | Free; quarterly files are 390-480 MB | Parse ETF/mutual-fund holdings for flow and crowding research; store summaries only. |
| ClinicalTrials.gov API v2 | https://clinicaltrials.gov/data-api/api ; base `https://clinicaltrials.gov/api/v2` ; `/version` has `dataTimestamp` | Free, no key; refreshed weekdays daily | Flag trial delays, phase changes and new trials for biotech/pharma tickers. |
| openFDA | https://open.fda.gov/apis/authentication | No key: 240/min, 1,000/day; free key: 120,000/day | Recall, approval and adverse-event alerts for pharma, medtech, food and consumer names. |
| USAspending | https://api.usaspending.gov/docs/ | Free, no key; POST search endpoints; paced around 4/s | Federal contract awards and obligations for defense, government services and industrials. |
| LDA.gov lobbying API | https://lda.gov/api ; docs https://lda.gov/api/redoc/v1/ | Free; anonymous 15/min or free key 120/min | Lobbying growth and new issues as a political-risk or revenue-catalyst note. |
| Treasury Fiscal Data | https://fiscaldata.treasury.gov/api-documentation/ | Free, no key; around 4/s | Debt, auctions and rates context; can complement existing FRED macro data. |
| BLS Public Data API | https://www.bls.gov/developers/ | Free; no key 25 queries/day; free v2 key 500/day | CPI, payrolls, unemployment, JOLTS for macro regimes. |
| EIA API v2 | https://www.eia.gov/opendata/register.php | Free key required; bulk files need no key | Energy prices, inventories and production for energy/utility names. |
| National Weather Service API | https://www.weather.gov/documentation/services-web-api | Free, no key; generous rate limit | Weather anomalies for utilities, agriculture, retail and insurance. Low priority. |
| PatentsView | https://patentsview.org/apis/api-faqs ; bulk via https://data.uspto.gov/ | Free PatentSearch API key required (legacy API retired 2025-05-01); MyUSPTO login for bulk | Patent growth/momentum for tech, pharma and industrials; QuiverQuant also sells this. |
| Apple App Store reviews RSS | `https://itunes.apple.com/us/rss/customerreviews/page=1/id=<app id>/sortby=mostrecent/json` | Free, no key; 50 reviews/page, max 500; no history archive | App rating/review trend for consumer app companies (e.g. Robinhood, Uber, Duolingo). Low priority; map app to ticker manually. |
| Reddit Data API | https://support.reddithelp.com/hc/en-us/articles/16160319875092-Reddit-Data-API-Wiki | Free OAuth app required; terms restrict retention/deleted content; commercial rules apply | Retail sentiment and mention spikes. Needs a registered app; test carefully before using. |

Other free leads already noted by earlier hunts but not yet integrated: **Mostly Right** free account for daily delisted OHLCV 2010-2025 (25,000 rows/month; user must create account) and the **ZipLime** point-in-time facts already used. No new free source in this search provided a complete 2010-2025 delisted OHLCV file.

## 3. Deep data comparison: what actually closes the gaps

| Missing data | Best free option | Best low-cost option | Best proven/paid option | Reality check |
|---|---|---|---|---|
| Point-in-time / as-reported fundamentals, 2010-2025 | Eulerpool free (100k req/mo, non-commercial); OHLC.io free (100 symbols/day, 5 years); SEC/XBRL and ZipLime already used | Tiingo Fundamentals existing key: 30 USD Power + 29.99 USD add-on = about 59.99 USD/mo for 10 years; OHLC.io Pro 149 USD/mo for 15 years; Business Quant existing key Pro 29 USD/mo annual | Sharadar SF1 full history 39 USD/mo (Bundle 69 USD/mo) for 1998-now, active + delisted, as-reported, events, actions; Intrinio Individual 150 USD/mo | Sharadar is the strongest fix for delisted/survivorship and restatements, but its licence is personal only and forbids redistribution. Tiingo is the cheapest existing-key path for 10 years. |
| Historical analyst estimates, targets and revisions | SentiSense free returns price-target band and analyst count; Business Quant existing key may include estimates on Free/Pro | SentiSense Pro 6.75-15 USD/mo collects targets/actions/estimates forward; Business Quant Pro 29 USD/mo annual; Eulerpool Builder 990 USD/yr (plus PIT add-on quoted at 250 USD/mo) | Intrinio/Zacks estimates (quote; EPS estimates 20+ years); Estimize Premium Plus 249 USD/mo with PIT history back to 2012 on academic/institutional licence; Nasdaq Data Link Zacks ratings history from 1995 (premium quote) | No free source gives a 2010-2025 point-in-time analyst-target archive. Start storing daily snapshots from SentiSense/Business Quant now, and buy a deep archive only if the safe-buy test strictly needs it. |
| Historical 13F holdings and changes | SEC Form 13F Data Sets (2013-2026, all filers); Business Quant free 300 calls/day if ownership endpoint included | sec-api.io Personal 49 USD/mo includes 13F from May 2013; QuiverQuant Trader 62.50 USD/mo annual; Business Quant Pro/Max | sec-api.io Business 199 USD/mo; Intrinio Institutional Holdings (quote); FMP Ultimate 99 USD/mo annual | SEC 13F data sets make paid 13F almost unnecessary for research. Paid APIs save parsing and ticker/CUSIP cleanup. WhaleWisdom API limits are too small for universe-wide work. |
| News history and sentiment | Marketaux free 25 req/day; Tavily existing key for search; Gemini existing key for summarising text | Marketaux Basic 29 USD/mo (2,500 req/day); Tiingo News included in Power 30 USD/mo but only 3 months history | FMP Ultimate 99 USD/mo annual includes news; Benzinga/Enterprise news feeds quoted; deep historical archives cost more | Cheap news APIs are good for a **forward** archive, not for 2010-2025 backtests. Do not pretend recent headlines are a tested history. |
| Earnings-call transcripts | None free beyond single-filing text; SEC 8-K/10-Q text is free but not a transcript | API Ninjas Developer 39 USD/mo annual (5 recent years, no storage per price table) or Business 99 USD/mo annual (full archive, storage allowed) | FMP Ultimate 99 USD/mo annual; Business Quant Max 69 USD/mo annual (transcripts since 2019); Intrinio/other quoted | Business Quant Max and FMP Ultimate bundle transcripts with 13F/estimates, so compare total cost before buying a separate transcript API. |
| Options flow, dark pool and positioning | Tradytics free (50 calls/day, previous session, history since 2022); SEC/FINRA data already saved | Tradytics Plus 39 USD/mo or Pro 69 USD/mo; QuiverQuant Hobbyist 30 USD/mo includes off-exchange/dark-pool and Polymarket data | Unusual Whales 99-375 USD/mo; ORATS 199-899 USD/mo; Databento pay-as-you-go with 125 USD free credits | Unproven for safe-buy pricing. Test free/cheap data first; do not buy expensive flow feeds until a rule shows value. |

### Best budget combinations

- **Zero new cost:** SEC 13F data sets + SEC full-text search + ClinicalTrials/openFDA/USAspending/LDA + existing Business Quant/Tiingo/FMP free tiers + free accounts for Eulerpool, OHLC.io, SentiSense, Marketaux and Tradytics. This covers historical 13F, event research, forward analyst targets/news and a small options-flow test.
- **About 36 USD/month, personal/research:** SentiSense Pro (6.75 promo, 15 list) + Marketaux Basic (29) gives forward analyst targets/ratings, sentiment and news. Add a free/handled fundamentals layer from Eulerpool/OHLC unless full point-in-time is required.
- **About 69-76 USD/month, best research value:** Sharadar SF1 full history (39, personal only) OR Business Quant Max (69 annual) plus SentiSense Pro (6.75-15). Sharadar fixes historical fundamentals; Business Quant Max adds transcripts/13F/estimates. Pick one based on whether the priority is backtesting or current data breadth.
- **Existing-key upgrades only:** Tiingo Power + 10-year Fundamentals (about 59.99 USD/mo) or FMP Ultimate (99 USD/mo annual) or Business Quant Max (69 USD/mo annual). No new account needed beyond saving the upgrade to the existing key.
- **Public/commercial app:** personal plans are not enough. Budget for display/commercial licences: SentiSense Data License from 135-300+ USD/mo, Quiver Startup 125-250 USD/mo, Business Quant Enterprise 249+ USD/mo, Intrinio Startup 333 USD/mo, sec-api Business 199 USD/mo, FMP display licence separately. Sharadar's personal licence is not available for a company or public redistribution.

## 4. Unconventional ideas worth testing

These are not standard valuation data. Test them as small overlays or warning flags, never as a proven safe-buy rule without a backtest.

| Idea | Data and source | Cost and ease | Why it might help with safe-buy timing | First test |
|---|---|---|---|---|
| Filing-language red flags | SEC EDGAR full-text search: phrases such as `going concern`, `material weakness`, `restatement`, `impairment`, `covenant`, `dilution` in 8-K/10-Q/10-K | Free; easy with cached queries | Bad news and accounting stress can make a low price a value trap | For current scan tickers, count hits in last 12 months and test against later returns and 52-week drawdowns. |
| Federal contract momentum | USAspending awards by recipient CIK/name | Free; medium parsing (POST search) | Revenue visibility for defense, government services, healthcare and industrials | Map top contractors to tickers; test contract growth vs next-year returns/fundamental surprises. |
| Lobbying and political exposure | LDA.gov filings; QuiverQuant lobbying/politics datasets | Free LDA; Quiver Hobbyist 30 USD/mo | New lobbying or political spending may signal regulatory risk or contract opportunity | Compare new lobbying topics/amounts with 6-12 month returns and volatility. |
| Clinical and FDA catalysts | ClinicalTrials.gov v2 + openFDA recalls/approvals | Free; easy | Trial failures and recalls are sudden losses; trial starts/approvals are catalysts | Tag pharma/medtech tickers; check whether a 20%+ drawdown was followed by a trial/recall event. |
| Options flow and dark-pool blocks | Tradytics free/Plus; Quiver Hobbyist; Unusual Whales (paid) | Free to 30-69 USD/mo; medium | Large off-exchange blocks or unusual call buying may show informed positioning before moves | Start with Tradytics free previous-session prints on 50-100 tickers; test 1/3-month forward returns. No proof yet. |
| Congressional and insider trades | Quiver Hobbyist/Trader; Business Quant existing key; SEC Form 4 already saved | 30-75 USD/mo or existing key; easy | Political/insider buying can be a weak confidence note; selling often noisy | Combine clean insider buys with off-high and trend filters; test whether it adds return or only reduces drawdown. |
| Patents and innovation | PatentsView free API/bulk; Quiver Trader includes patent drift/momentum | Free key; medium | Patent acceleration may precede revenue growth for tech/pharma | Compare patent counts/momentum with 1-2 year returns and R&D trends. |
| App ratings and product buzz | Apple App Store RSS free; Quiver Trader app ratings | Free; low-medium | Product momentum for consumer app/travel/fintech names | Test rating velocity against next-quarter revenue surprise; beware small samples. |
| Layoffs / WARN notices | Quiver Trader layoffs dataset | 62.50-75 USD/mo; easy | Layoffs may signal margin repair (bullish) or distress (bearish) | Classify layoff reason; test with cash flow and debt metrics. |
| Job postings and hiring | Adzuna API free key, Gloom Data API pay-per-request, bourse.pl datasets | Free evaluation key; commercial licence needed for derived/commercial use; unverified | Hiring growth/decline can lead revenue shifts | Pick 30 tickers; test whether job-posting trend predicts next-year revenue growth. |
| Social and prediction sentiment | Reddit API, Adanos free/29 USD/mo, bourse.pl WSB dataset; Polymarket via Quiver | Free to 29 USD/mo; medium | Crowd attention can flag speculative spikes and near-high risk | Test whether mention spikes or prediction-market odds improve near-high avoidance; do not use as a buy signal alone. |
| Macro point-in-time vintages | FRED ALFRED (`realtime_start`) with existing FRED key | Free; easy | Revised macro data leaks future revisions into backtests | Use ALFRED vintages for all macro rules; existing FRED key can do this without a new vendor. |
| Fund/ETF crowding | SEC N-PORT data sets | Free; medium-large files | Crowded ETF ownership can raise drawdown risk | Parse quarterly fund holdings; measure ownership concentration and test drawdowns. |
| Supply chain, shipping, weather | NWS, EIA, Eulerpool/Carbon Arc/Gloom datasets | Free to paid; mostly unverified | Useful for utilities, agriculture, retail, transport and energy | Only test with named tickers and dates; many alt datasets are noisy or expensive. |

Watchlist/newer services not fully verified: Gloom Data API (https://gloom.sh/datasets/docs, alternative datasets such as hiring, supply chain, social mentions, GPU rental prices; pay-per-call credits), bourse.pl alternative-data API (https://www.bourse.pl/datasets, 40+ datasets; free key with 48-hour delay; paid tiers), and ApeWisdom/Reddit mirrors. Treat them as tests only; check terms, latency and data lineage first.

## 5. Integration order

### Phase 1 — free, do now

1. **Add SEC Form 13F Data Sets to the 2-week refresh.** Fetch only the new quarterly ZIP, parse manager holdings, and save compact manager-quarter tables under `data/` (raw ZIPs stay outside git or in ignored cache). Build 2013-2026 history for the investor trade audit. This fills the biggest 13F gap at zero cost.
2. **Add a small SEC full-text event scan.** For each scan/watchlist ticker, query recent 10-K/10-Q/8-K text for going-concern, restatement, material-weakness, impairment and covenant terms. Cache results; do not hammer SEC (under 10 req/s; one User-Agent).
3. **Add free federal/health overlays.** ClinicalTrials.gov v2 and openFDA for healthcare names; USAspending and LDA.gov for government/defense/industrial names. Keep these as labelled warnings/notes, not score changes.
4. **Test the existing Business Quant key** on estimates, financial statements, institutional ownership, insider and Congress endpoints under its 300 calls/day limit. Do the same for existing FMP, Tiingo (DOW 30 fundamentals and news), EODHD, Twelve Data, Alpha Vantage, Massive, Wisesheets. Record which endpoints actually return data before paying for any upgrade.
5. **Start a forward archive with free keys (user creates accounts; save keys in Freebuff Secrets).** Eulerpool (100k requests/month), SentiSense (1,000/month), OHLC.io (100 symbols/day), Marketaux (25 requests/day), Tradytics (50 calls/day). Store daily or weekly snapshots of fundamentals, estimates/targets, news and options flow so we build point-in-time history instead of waiting.
6. **Use existing Tavily and Gemini** to summarise only the stored news/filing text for scan names. Never let AI text set a score or safe-buy price; mark it as AI text.

### Phase 2 — paid upgrades, only after owner approval

1. **For the 2010-2025 research freeze:** Sharadar SF1 full history (39 USD/mo personal) or Bundle (69 USD/mo) is the strongest single fix for delisted and as-reported fundamentals. If the owner prefers an existing key and 10 years is enough, add the Tiingo 10-year Fundamentals add-on (29.99 USD/mo) to Power (30 USD/mo).
2. **For current breadth and transcripts:** compare Business Quant Max (69 USD/mo annual, existing key) against FMP Ultimate (99 USD/mo annual, existing key). Max is cheaper and adds transcripts since 2019 plus full API; FMP Ultimate adds 13F, transcripts, global statements and news. Test both free tiers first.
3. **For analyst targets and cheap sentiment:** SentiSense Pro (6.75 promo, 15 USD/mo list) and Marketaux Basic (29 USD/mo) are the lowest-cost way to collect forward analyst actions and news. For deep point-in-time consensus history, get a quote from Intrinio/Zacks or Estimize; those are 150-249+ USD/mo and need a clear research case.
4. **For 13F parsing without SEC ZIP work:** sec-api.io Personal at 49 USD/mo is cheaper than WhaleWisdom or Unusual Whales and includes 13F from 2013 plus N-PORT/insider. Start with free SEC ZIPs first.
5. **For options flow/unconventional breadth:** test Tradytics free, then QuiverQuant Hobbyist/Trader (30/75 USD/mo or 25/62.50 annual) if options/dark-pool, Congress, lobbying, patents or app ratings show value. Do not buy Unusual Whales or ORATS until a tested rule needs their depth.

### Phase 3 — the two-week refresh design

- Schedule the full refresh on the **1st and 15th of each month at 06:00 UTC** (twice a month, about every 14-15 days). Keep lightweight sources (prices, filings, 13F, news, macro) in that run; heavy whole-market scans can stay on their own existing workflow.
- Each source runs as its own step or function; a missing key or single-source error is logged as `skipped` or `failed` and never aborts the other sources. Write a compact status file (for example `data/source_refresh_status.json`) with last success date, row count and error per source so the app can show stale data.
- Pass every needed key through GitHub Actions repository secrets; missing secrets must skip cleanly. Freebuff project secrets do not automatically become GitHub repository secrets.
- Commit compact data/report outputs only; keep large ZIPs, raw 13F files and vendor caches out of git or in ignored paths.
- Run the existing data checks after refresh and commit the refreshed data and reports.

## 6. What the user must provide or approve

### Free accounts to create (no card needed)

Save keys in Freebuff under **Settings → Project settings → Secrets**, never in chat or a file. Suggested secret names are ours; the vendor may call them something else:

| Source | Sign-up page | Suggested secret name | Free limit |
|---|---|---|---|
| Eulerpool | https://eulerpool.com/developers/register | `EULERPOOL_API_KEY` | 100,000 requests/month, non-commercial |
| SentiSense | https://app.sentisense.ai/get-api-key (or `npx sentisense init` temp key) | `SENTISENSE_API_KEY` | 1,000 requests/month, preview; 11 full sample companies |
| OHLC.io | https://ohlc.io/start?plan=free | `OHLC_API_KEY` | 25,000 credits/day, 100 US symbols/day, 5 years |
| Marketaux | https://marketaux.com/register | `MARKETAUX_API_KEY` | 25 requests/day, 3 articles/request |
| Tradytics | https://tradytics.com/docs/pricing (free key) | `TRADYTICS_API_KEY` | 50 calls/day, 5/min, previous session |
| Adanos (optional) | https://adanos.com/register?signup_plan=free | `ADANOS_API_KEY` | 250 requests/month, 30-day history |
| Reddit/Apple/PatentsView (optional) | Reddit developer app, PatentsView service desk | separate config | Free but terms/registration needed |

No card is needed for these. Free plans are for personal/non-commercial use; the app must not show their data publicly without the licence noted above.

### Paid decisions (we will not purchase without a clear yes)

- **Minimum useful paid bundle (about 36-45 USD/month personal):** SentiSense Pro (6.75 promo, 15 list) + Marketaux Basic (29) for forward analyst targets, ratings, sentiment and news. Add free Eulerpool/OHLC for fundamentals.
- **Research-grade bundle (about 69-76 USD/month personal):** Sharadar SF1 full history (39, personal only) **or** Business Quant Max (69 annual, existing key) + SentiSense Pro (6.75-15). Choose Sharadar for 1998-2025 as-reported/delisted fundamentals; choose Business Quant Max for transcripts, 13F, estimates and full API breadth.
- **Existing-key upgrades only:** Tiingo Power + 10-year Fundamentals (about 59.99 USD/month, existing key); FMP Ultimate (99 USD/month annual, existing key); Business Quant Max (69 USD/month annual, existing key). These avoid new accounts but are internal/personal plans.
- **Commercial/public app:** add a display/commercial licence before showing vendor data: SentiSense Data License from 135-300+ USD/month launch/list; Quiver Startup 125-250 USD/month; Business Quant Enterprise 249+ USD/month; Intrinio Startup 333 USD/month; sec-api Business 199 USD/month; FMP display licence separately. Sharadar's personal licence forbids company use and redistribution.
- **Paid research archive (only if needed):** Estimize Premium Plus 249 USD/month for consensus history (institutional/academic PIT archive quoted separately); Intrinio Individual 150 USD/month for 15+ years as-reported/standardized fundamentals and Zacks estimates (exact estimates quote needed); API Ninjas Business 99 USD/month annual for transcripts.

### GitHub Actions secrets

For the 2-week workflow to use existing keys, each key in Freebuff is **not** automatically a GitHub secret. In the GitHub repo, open Settings → Secrets and variables → Actions and add the needed names (for example `FMP_API_KEY`, `TIINGO_API_KEY`, `BUSINESSQUANT_API_KEY`, `EODHD_API_TOKEN`, `TWELVEDATA_API_KEY`, `ALPHAVANTAGE_API_KEY`, `WISESHEETS_API_KEY`, `MASSIVE_API_KEY`, `TAVILY_API_KEY`, `GEMINI_API_KEY`, `SEC_CONTACT_EMAIL`, plus any new keys). The workflow should skip missing secrets and show them as skipped in the status file.

## 7. Overlap with existing keys and other paid options

These already have keys in the workspace. They are not new, but some paid tiers add data worth knowing before buying a new vendor.

| Existing key | Free status | Paid step and price | Adds / verdict |
|---|---|---|---|
| `BUSINESSQUANT_API_KEY` | Free 300 calls/day, 5Y statements, estimates 8Q/2Y, 50 holders/page, preview on paid endpoints | Pro 29 USD/mo annual; Max 69 USD/mo annual adds full API and transcripts since 2019 | **Best existing-key upgrade.** Test current key endpoints now. |
| `TIINGO_API_KEY` | Price data and DOW 30 fundamentals 3 years | Power 30 USD/mo + Fundamentals add-on 9.99/29.99/49.99 USD/mo for 3/10/20+ years | **Best existing-key PIT fundamentals.** Internal use only; no estimates/transcripts. News included with 3 months history. |
| `FMP_API_KEY` | 250 calls/day, 87 symbols, limited endpoints | Starter 19 USD/mo annual; Premium 49 USD/mo annual; Ultimate 99 USD/mo annual (13F, transcripts, global, bulk) | **Best single-provider bundle.** Ultimate needed for 13F/transcripts; display licence separate. |
| `EODHD_API_TOKEN` | 20 calls/day, 1 year | EOD 19.99 USD/mo; Fundamentals 59.99 USD/mo; All-In-One 99.99 USD/mo | Global fundamentals, but more expensive than Tiingo/Sharadar for US depth; no as-reported clarity seen. |
| `TWELVEDATA_API_KEY` | 800 credits/day, 8/min | Grow 29 USD/mo; Pro 99 USD/mo; Grow includes fundamentals | Price/market data is strong; fundamentals point-in-time history not verified. Lower priority. |
| `ALPHAVANTAGE_API_KEY` | 25 calls/day, latest 100 bars | 49.99 USD/mo (75 req/min), 99.99 real-time | Weak free history; analyst/news endpoints premium. Low priority. |
| `MASSIVE_API_KEY` | 5 calls/min, EOD, 2 years | Stocks Starter 29 USD/mo; Advanced 199 USD/mo; Financials & Ratios add-on 29 USD/mo | Cheap financials add-on, but not as-reported/PIT verified; options separate. Low priority. |
| `WISESHEETS_API_KEY` | 5,000 calls/month, 5 years; as-reported 2023-2025 tested | Paid plan info not verified | Already used for 2023-2025 restatement proof; not a long-history fix. |
| `TAVILY_API_KEY` / `GEMINI_API_KEY` | Search credits / AI model | Usage-based or paid plans as configured | Existing news search and AI summaries; keep as text research, not data truth. |

## 8. Verification notes and unresolved items

- I did not create accounts, spend vendor quotas, or live-test new API keys. Costs and limits are from official vendor pages read on 2026-12-29. Existing-key statuses are from prior repo probes. Verify rate limits and endpoint plans before coding the refresh.
- Point-in-time history remains the biggest gap. The only services found that clearly sell deep historical analyst estimates are Estimize (PIT back to 2012 on institutional/academic licence), Intrinio/Zacks (EPS estimates 20+ years; quote), Nasdaq Data Link Zacks ratings history from 1995 (premium quote) and Eulerpool's point-in-time add-on (250 USD/mo quoted on its analyst page; its pricing page is contradictory and needs a sales/test check).
- No free source found gives 2010-2025 historical news sentiment or historical NBBO quotes. Tiingo News at 30 USD/mo gives 3 months history; Marketaux history depth is not documented. Plan to collect forward.
- Some pages contain conflicting limits: Marketaux search snippets showed 100 requests/day while the official pricing page showed 25 requests/day for Free; use 25. Eulerpool pricing page says free 100,000 requests/month while its analyst page says 1,000 free test requests for estimates; assume estimates are limited on free and verify. SentiSense PRO price is promotional (55% off) and can change.
- Sharadar requires a personal licence only; do not use it for a public or organizational app. Tiingo, FMP, Massive, Twelve Data, EODHD, Alpha Vantage, Marketaux and Business Quant free/individual plans are personal or internal only. Public display needs separate licences.
- Raw working notes and ranked CSV: `scratch/src_new/sources_ranked.csv` (this folder is untracked).
