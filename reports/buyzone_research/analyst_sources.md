# Analyst, Insider, and Institutional Data Sources for a Refined Buy-Zone Formula

Research only, 2026-12-16. No keys or secrets are included. Use environment variables or a secret manager.

**Scope:** US equities; analyst targets/ratings/estimate revisions, insider transactions, 13F ownership, short interest, 20-year price history including delisted names, and point-in-time fundamentals. Prices and limits below are from vendor pages reviewed in 2026; re-check before purchase.

## 1. Top recommendations

1. **Use SEC EDGAR as the free primary source** for Form 4 insider transactions, 13F holdings, filing history, and XBRL fundamentals. It is free, keyless, public-domain reusable, and includes delisted filers. Respect the 10 requests/second limit and declare a User-Agent. ([SEC APIs](https://www.sec.gov/edgar/sec-api-documentation), [fair access](https://www.sec.gov/edgar/searchedgar/accessing-edgar-data.htm), [reuse FAQ](https://www.sec.gov/about/webmaster-frequently-asked-questions))
2. **Use FINRA for short interest, but not for 20-year history.** FINRA publishes bi-monthly consolidated short interest with a seven-business-day publication lag; the online/API history is about five rolling years, and exchange-listed history only begins around June 2021. Pre-2021 files are OTC-only. ([FINRA about](https://www.finra.org/finra-data/browse-catalog/equity-short-interest), [files](https://www.finra.org/finra-data/browse-catalog/equity-short-interest/files))
3. **Buy a survivorship-free price/fundamentals source for 20-year work.** Best low-cost options: **Sharadar full-history bundle** at $69/month or $499/year personal, covering 1997/1998 onward, 21,000 stocks including delisted, and point-in-time fundamentals; or **Norgate Platinum** at $630/year for delisted prices back to 1990 and historical index constituents. ([Sharadar pricing](https://sharadar.com/subscribe), [Sharadar prices](https://sharadar.com/prices), [Norgate packages](https://norgatedata.com/stockmarketpackages.php))
4. **For analyst targets/ratings, use a low-cost licensed feed for current data, but expect to pay for true point-in-time estimate-revision history.** Benzinga via Massive/Polygon is $99/month individual with ratings history back to 2011/2012; Finnhub Estimate-1 is $75/month per market with 10 years of estimates and upgrades/downgrades. For institutional-grade PIT consensus and revisions, license LSEG I/B/E/S, FactSet, Zacks, or Visible Alpha. ([Benzinga/Massive](https://polygon.io/partners/benzinga), [Finnhub estimates](https://finnhub.io/pricing-stock-estimates), [LSEG](https://www.lseg.com/en/data-analytics/financial-data/company-data/ibes-estimates))
5. **Do not ship personal-plan data to end users.** FMP, Finnhub, EODHD, Tiingo, Polygon/Massive individual plans, Norgate, and direct Sharadar plans are personal/internal-use licenses. A public or commercial app needs commercial/display/redistribution rights. ([FMP](https://site.financialmodelingprep.com/pricing-plans?planType=commercial), [Finnhub](https://finnhub.io/pricing), [EODHD](https://eodhd.com/commercial-pricing), [Tiingo](https://www.tiingo.com/documentation/general), [Polygon/Massive](https://polygon.io/legal/market-data-terms-of-service), [Norgate](https://norgatedata.com/subscribe/eula.php), [Sharadar](https://sharadar.com/subscribe))

## 2. Free and primary sources

| Source | What it provides | History/coverage | Limits and licensing | Verdict |
|---|---|---|---|---|
| **SEC EDGAR APIs** | Submissions history; XBRL company facts/concepts/frames; bulk ZIPs | Filings from 1994/1995; XBRL required from 2009 | No key; 10 req/s; User-Agent required; public-domain reuse | **Use now** for filings, XBRL, delisted filers |
| **SEC Insider Transactions Data Sets** | Flattened Form 3/4/5 XML, as filed | January 2006–September 2026; quarterly updates | Free; quarterly lag; use EDGAR submissions for current Form 4 | **Use now** for backfill; EDGAR for real-time |
| **SEC Form 13F Data Sets** | Flattened 13F XML holdings | July 2013–August 2026; quarterly | Free; quarterly lag; 13F-reportable managers only | **Use now** for 13F backfill |
| **SEC Financial Statement Data Sets** | Numeric face financials from XBRL filings | January 2009–September 2026 | Free; as-filed data; XBRL tagging/restatement caveats | **Use now** for PIT fundamentals since 2009 |
| **FINRA Equity Short Interest** | Consolidated short interest, average volume, days to cover | ~5 rolling years online/API; files from 2014 but pre-June 2021 OTC-only | Free access; non-commercial redistribution restrictions; commercial use needs FINRA permission | **Use now for current/non-commercial**; buy history for 20-year work |

### SEC details

- `data.sec.gov` APIs require no authentication or API key. The submissions API gives filing history; XBRL APIs give company facts, concepts, and frames. Bulk `companyfacts.zip` and `submissions.zip` are rebuilt nightly. ([SEC API docs](https://www.sec.gov/edgar/sec-api-documentation))
- SEC’s fair-access policy is **10 requests/second**, with a declared User-Agent; automated crawling outside policy can be blocked. ([Accessing EDGAR Data](https://www.sec.gov/edgar/searchedgar/accessing-edgar-data.htm))
- SEC says government-created content and EDGAR public filings are free to access and reuse. Attribute the SEC and do not imply endorsement. ([SEC Webmaster FAQ](https://www.sec.gov/about/webmaster-frequently-asked-questions))
- **Insider data sets** are extracted from the XML portion of Forms 3, 4, and 5, presented as filed, and updated quarterly. The page lists data from January 2006 through September 2026. For a live app, use the submissions API and Form 4 XML directly; use the quarterly data sets for historical backfill. ([SEC insider data sets](https://www.sec.gov/data-research/sec-markets-data/insider-transactions-data-sets))
- **13F data sets** are extracted from 13F XML, presented as filed, and updated quarterly; coverage listed as July 2013–August 2026. 13F is a quarterly, lagged holdings disclosure from larger institutional managers, not a complete ownership or short-interest database. ([SEC 13F data sets](https://www.sec.gov/data-research/sec-markets-data/form-13f-data-sets))
- **Financial Statement Data Sets** cover January 2009–September 2026 and provide numeric face-financial data from XBRL filings. They are more useful for as-filed/PIT work than a current snapshot, but XBRL tags, amendments, and restatements still require normalization. ([SEC financial statement data sets](https://www.sec.gov/data-research/sec-markets-data/financial-statement-data-sets))

### FINRA details

- FINRA Rule 4560 requires member firms to report short positions twice monthly. Reports are due by 6 p.m. ET on the second business day after settlement; FINRA publishes compiled data on the **seventh business day after the settlement date**. ([FINRA about](https://www.finra.org/finra-data/browse-catalog/equity-short-interest))
- The interactive grid and API contain about **five rolling years**. Historical files go back to 2014, but **prior to June 2021 the data contains OTC securities only** and does not reflect exchange-listed short interest. ([FINRA files](https://www.finra.org/finra-data/browse-catalog/equity-short-interest/files))
- Short interest is a bi-monthly **position** report, not daily short-sale volume. Do not substitute FINRA daily short-sale volume for short interest. ([FINRA investor insight](https://www.finra.org/investors/insights/short-interest))
- FINRA’s website terms limit use to non-commercial personal/professional use. FINRA’s API equity-data terms permit redistribution to end users only for non-commercial use, with attribution, no fee, and no further redistribution. A commercial app should obtain FINRA permission. ([FINRA terms](https://www.finra.org/legal), [FINRA API terms](https://developer.finra.org/finra-api-terms-service))

## 3. Analyst targets, ratings, and estimate revisions

### What is available at low cost

| Vendor | Analyst data | History/coverage | Price/limits | Licensing |
|---|---|---|---|---|
| **FMP** | Analyst estimates, ratings snapshot/history, price-target summary/consensus, upgrades/downgrades | Personal Starter: 5 years, US, annual estimates only, 10 results; Premium: 30+ years, US/UK/Canada; Ultimate: global | Free 250 calls/day; Starter $29/mo ($19 annual); Premium $69/mo ($49 annual); Ultimate $139/mo ($99 annual) | Personal plans; display/redistribution requires a separate FMP agreement; commercial is Enterprise |
| **Finnhub** | Recommendation trends; price target; historical price target; upgrades/downgrades; EPS/revenue/EBITDA/etc. estimates | Free: recommendation trends, US, 60 calls/min. Estimate-1: 10 years historical estimates, 1 quarter forward, 10 years upgrades/downgrades. Estimate-2: 20+ years, 5 years forward | Estimate-1 $75/mo per market; Estimate-2 $200/mo per market; personal use | Commercial/redistribution requires Enterprise |
| **EODHD** | `AnalystRatings` block: rating, target price, strong buy/buy/hold/sell/strong sell counts | Snapshot in fundamentals; no per-firm rating actions documented in that block | Fundamentals $59.99/mo; All-in-One $99.99/mo; commercial internal $499/mo; enterprise $2,499/mo | Personal; commercial internal use only; displaying outside the company is not permitted |
| **Benzinga via Massive/Polygon** | Individual analyst ratings, price-target changes, consensus ratings, analyst/firm details | Ratings history back to 2011/2012; 9,000+ tickers; all history on the $99 plan | $99/mo individual per dataset; business pricing by contact | Individual use only; business/display requires business agreement |
| **Zacks via Nasdaq Data Link** | Consensus EPS history, analyst rating history, target-price history | EPS from 1979; ratings from 1995; target prices from 2011; includes delisted companies | Premium; pricing requires Nasdaq Data Link login | Premium/commercial terms |
| **LSEG I/B/E/S** | Analyst detail, consensus, actuals, guidance, StarMine | US from 1976; 23,000+ active companies; 19,000+ analysts; PIT daily snapshots available | Enterprise/API or WRDS | Enterprise license |
| **FactSet** | Consensus, broker detail, ratings, surprises, guidance; ownership and short interest APIs | Estimates since 1999; PIT consensus from 2009; 19,000+ active companies | Enterprise/API | Enterprise license |
| **Visible Alpha** | Granular consensus and broker-model estimates | 2015 onward; 8,000+ companies; 260+ brokers | Enterprise API/feed/Snowflake | Enterprise license |

**Sources:** [FMP pricing](https://site.financialmodelingprep.com/api/pricing-md), [FMP commercial](https://site.financialmodelingprep.com/pricing-plans?planType=commercial), [Finnhub pricing](https://finnhub.io/pricing), [Finnhub estimates](https://finnhub.io/pricing-stock-estimates), [Finnhub docs](https://finnhub.io/docs/api/recommendation-trends), [EODHD pricing](https://eodhd.com/pricing), [EODHD commercial](https://eodhd.com/commercial-pricing), [Benzinga/Massive](https://polygon.io/partners/benzinga), [Zacks/Nasdaq Data Link](https://data.nasdaq.com/databases/ZEEH), [LSEG I/B/E/S](https://www.lseg.com/en/data-analytics/financial-data/company-data/ibes-estimates), [FactSet Estimates](https://developer.factset.com/api-catalog/factset-estimates-api), [Visible Alpha](https://visiblealpha.com/products/data-services).

### Key distinctions

- **Price targets are not estimates.** A target is a single analyst’s price view; consensus targets can be stale, split-adjusted differently, or dominated by one firm. Store the number of contributors, high/low, median, and timestamp.
- **Ratings are ordinal and firm-specific.** “Buy” at one firm is not “Buy” at another. Use rating counts and changes, not an unweighted average of raw labels.
- **Estimate revisions require historical snapshots.** Current consensus cannot tell you whether estimates were revised up or down 30/60/90 days ago. Finnhub Estimate-1/2, Zacks history, LSEG PIT, FactSet PIT, and Visible Alpha are the relevant products. FMP’s “Financial Estimates” endpoint is useful for current/period estimates, but do not assume it is a revision-history database. ([FMP estimates](https://site.financialmodelingprep.com/developer/docs/stable/financial-estimates))
- **Coverage is sparse for small caps.** Require a minimum analyst count before using analyst factors. A single target on a microcap should not drive a buy zone.
- **Benzinga is the strongest low-cost individual feed for individual rating actions and target changes.** Its records include rating action, price-target action, previous target, analyst, firm, and timestamp. ([Benzinga ratings docs](https://polygon.io/docs/rest/partners/benzinga/analyst-ratings))
- **Finnhub’s free tier gives recommendation trends**, but price targets, historical targets, upgrades/downgrades, and estimates are premium. ([Finnhub docs](https://finnhub.io/docs/api/recommendation-trends))
- **EODHD’s analyst block is a snapshot**, not a per-firm action history. It is convenient if you already buy EODHD fundamentals, but not a substitute for Benzinga/LSEG/FactSet for revisions. ([EODHD fundamentals](https://eodhd.com/financial-apis/stock-etfs-fundamental-data-feeds))

## 4. Twenty-year US stock history, including delisted names

### Free reality check

There is **no free, production-grade, survivorship-free 20-year US price history** with delisting returns. SEC gives fundamentals and filings, not prices. FINRA gives only about five years of short interest. Yahoo/Stooq-style scraping is not a licensed production source and should not be used for a commercial app.

### Paid options

| Vendor | Price history | Delisted coverage | PIT fundamentals | Licensing/notes |
|---|---|---|---|---|
| **Sharadar** | EOD from December 1997; 21,000 stocks and 10,000 funds; unadjusted, split-adjusted, and split/dividend/spinoff-adjusted | Yes; 12,000 delisted companies; 99% survivorship-bias-free | Yes; SF1 from January 1998; AR and MR dimensions; filing-date indexed | Direct plans are personal; commercial via Nasdaq Data Link/contact |
| **Norgate Data** | Daily EOD; Platinum back to 1990; Diamond back to 1950 | Yes; delisted securities back to 1990 on Platinum; historical index constituents | Current fundamentals only; no historical fundamentals; no broker consensus | Personal license; no redistribution/commercial use without permission; no delisting returns |
| **EODHD** | 30+ years EOD; US delisted tickers from January 2000 | Yes; delisted after 2018 get EOD + fundamentals; before 2018 EOD only | Historical financials available, but not documented as as-reported/PIT | Personal; commercial internal $499/mo; display outside company not permitted |
| **Tiingo** | 30+ years EOD; delisted via `permaTicker` | Yes; fundamentals include delisted tickers | Yes; 20+ years; “as-reported” PIT and latest-reported | Internal use only; redistribution license required; fundamentals add-on $49.99/mo individual for 20+ years |
| **Polygon/Massive** | 20+ years on Advanced; 20+ years on Business | Yes; delisted tickers supported; point-in-time ticker reference | Financials add-on; not the primary strength | Individual plans non-commercial; Business $2,499/mo |
| **CRSP via WRDS** | Daily/monthly from 1925; 32,000+ active/inactive securities | Yes; survivor-bias-free; delisting returns and delisting reasons | Paired with Compustat | Institutional/academic subscription; not for individual investors |
| **Compustat Snapshot via WRDS** | Fundamentals from 1986/1987 | Active and inactive companies | Yes; PIT preliminary/final data | Institutional/academic subscription |

**Sources:** [Sharadar prices](https://sharadar.com/prices), [Sharadar fundamentals](https://sharadar.com/fundamentals), [Norgate packages](https://norgatedata.com/stockmarketpackages.php), [Norgate data content](https://norgatedata.com/data-content-tables.php), [Norgate FAQ](https://norgatedata.com/data-package-faq.php), [EODHD delisted](https://eodhd.com/financial-apis/delisted-stock-companies-data-2), [Tiingo fundamentals](https://www.tiingo.com/products/fundamental-data-api), [Tiingo pricing](https://www.tiingo.com/pricing), [Polygon pricing](https://polygon.io/pricing), [Polygon delisted FAQ](https://polygon.io/knowledge-base/article/what-does-polygon-do-with-delisted-tickers), [CRSP](https://www.crsp.org/products/research-products/crsp-us-stock-databases), [Compustat Snapshot](https://wrds-www.wharton.upenn.edu/pages/about/data-vendors/sp-global-market-intelligence).

### Important caveats

- **Delisting returns matter.** CRSP is the gold standard because it includes delisting returns and reasons. Norgate explicitly does not provide delisting returns; it recommends closing positions on the final available bar. Sharadar has delisting dates/reasons and corporate actions, but confirm whether your extract includes a delisting return. If you backtest without delisting returns, you will overstate returns for bankrupt/delisted names. ([CRSP guide](https://www.crsp.org/wp-content/uploads/guides/CRSP_US_Stock_&_Indexes_Database_Guide_Flat_File_Format_2.0.pdf), [Norgate FAQ](https://norgatedata.com/data-package-faq.php))
- **Ticker reuse is a real problem.** Use permanent identifiers where available: CRSP PERMNO, Tiingo `permaTicker`, Sharadar ticker/actions, Norgate delisted suffix. Polygon/Massive has point-in-time ticker reference data. ([Polygon point-in-time tickers](https://polygon.io/blog/new-point-in-time-tickers-api))
- **Index history is separate.** Norgate Platinum includes historical index constituents for S&P 500, Russell, Nasdaq, and Dow families. Sharadar includes S&P 500 membership history. CRSP includes the S&P 500 Composite Index. For 20-year index levels, use a licensed index vendor; do not assume a free price API is licensed for index redistribution. ([Norgate data content](https://norgatedata.com/data-content-tables.php), [Sharadar fundamentals](https://sharadar.com/fundamentals), [CRSP](https://www.crsp.org/products/research-products/crsp-us-stock-databases))

## 5. Point-in-time fundamentals

| Source | PIT quality | History | Cost/licensing | Recommendation |
|---|---|---|---|---|
| **SEC Financial Statement Data Sets** | As-filed XBRL numeric data; good for PIT if you use filing date and handle amendments | 2009–2026 | Free | **Use now** for 2009+ |
| **SEC companyfacts** | Aggregated facts with `filed` dates; not a clean PIT database by itself; restatements/amendments require care | 2009+ | Free | Use for convenience, not as sole PIT source |
| **Sharadar SF1** | Explicit AR (as-reported, filing-date indexed) and MR (most-recent-reported) dimensions | 1998+ | $39/mo full history personal; commercial via Nasdaq Data Link | **Best low-cost PIT fundamentals** |
| **Tiingo Fundamentals** | As-reported PIT and latest-reported; 20+ years; delisted via permaTicker | 20+ years | $49.99/mo individual add-on for 20+ years; redistribution extra | Good alternative if you already use Tiingo |
| **Compustat Snapshot** | PIT preliminary/final data; 1986/1987+ | 1986/1987+ | Institutional/WRDS | **Institutional gold standard** |
| **EODHD/FMP fundamentals** | Historical financials available, but not documented as as-reported/PIT | EODHD 30+ years; FMP 30+ years on higher plans | Personal/commercial plans | Do not assume PIT; verify before backtesting |

**Sources:** [SEC financial statement data sets](https://www.sec.gov/data-research/sec-markets-data/financial-statement-data-sets), [SEC XBRL APIs](https://www.sec.gov/edgar/sec-api-documentation), [Sharadar SF1 docs](https://sharadar.com/docs/fundamentals), [Tiingo fundamentals](https://www.tiingo.com/products/fundamental-data-api), [Compustat Snapshot](https://wrds-www.wharton.upenn.edu/pages/about/data-vendors/sp-global-market-intelligence).

**Rule:** In backtests, join fundamentals on **filing date**, not fiscal period end. Use as-reported values for PIT; use most-recent-reported values only for current analysis. SEC companyfacts includes `filed` dates, but it aggregates facts across filings and can include amended/restated values; the Financial Statement Data Sets are safer for as-filed work.

## 6. Insider transactions and 13F ownership

### Insider transactions

- **Primary source:** SEC Form 4 XML via EDGAR submissions; SEC Insider Transactions Data Sets for historical backfill. The data sets are as-filed, flattened Form 3/4/5 XML, January 2006–September 2026, updated quarterly. ([SEC insider data sets](https://www.sec.gov/data-research/sec-markets-data/insider-transactions-data-sets))
- **Useful fields:** reporting person, relationship, transaction date, transaction code, shares, price, post-transaction holdings, direct/indirect ownership, amendment flag, and 10b5-1 flag where available. The SEC notes the 2023–2025 data sets were updated to include the `AFF10B5ONE` element. ([SEC insider data sets](https://www.sec.gov/data-research/sec-markets-data/insider-transactions-data-sets))
- **Formula use:** focus on open-market purchases and sales (typically codes P and S), not option exercises, grants, tax withholding, or gifts. Use filing date for PIT. Flag 10b5-1 planned trades separately. Look for cluster buying and net open-market buying over 6–12 months.
- **Aggregators:** FMP, Finnhub, EODHD, and Sharadar offer normalized insider data. They are convenient, but SEC is the primary source and avoids vendor normalization/licensing issues. ([FMP insider](https://site.financialmodelingprep.com/developer/docs/stable/latest-insider-trade), [Finnhub insider](https://finnhub.io/docs/api/institutional-ownership), [EODHD insider](https://eodhd.com/financial-apis/insider-transactions-api))

### 13F ownership

- **Primary source:** SEC Form 13F Data Sets, July 2013–August 2026, quarterly, extracted from 13F XML as filed. ([SEC 13F data sets](https://www.sec.gov/data-research/sec-markets-data/form-13f-data-sets))
- **Limitations:** 13F covers 13F-reportable institutional managers, not all owners; it is long US equity holdings, not short positions; it is quarterly and lagged; amendments and confidential treatment exist. Do not treat 13F as a real-time ownership signal.
- **Formula use:** aggregate by CUSIP/issuer, compare quarter-over-quarter share changes, and use filing date for PIT. Treat 13F as a slow institutional-interest factor, not a short-term catalyst.
- **Aggregators:** FMP, Finnhub, EODHD, and Sharadar provide normalized 13F/holdings. Check whether they handle amendments, CUSIP mapping, and duplicate managers. ([FMP 13F](https://site.financialmodelingprep.com/developer/docs/stable/latest-filings), [Finnhub ownership](https://finnhub.io/docs/api/institutional-ownership), [Sharadar investors](https://sharadar.com/subscribe))

## 7. Short interest

- **Primary source:** FINRA consolidated short interest. Twice monthly; settlement on the 15th and last business day; publication on the seventh business day after settlement. ([FINRA about](https://www.finra.org/finra-data/browse-catalog/equity-short-interest))
- **History:** about five rolling years online/API; files from 2014 but pre-June 2021 OTC-only. For a 20-year backtest, buy a vendor history or accept that short interest is only a recent factor. ([FINRA files](https://www.finra.org/finra-data/browse-catalog/equity-short-interest/files))
- **Fields:** shares short, previous shares short, average daily volume, days to cover. FINRA does not provide float; short % of float requires shares outstanding/float from another source. ([FINRA data glossary](https://www.finra.org/finra-data/browse-catalog/equity-short-interest/data/glossary))
- **Formula use:** use short interest / float, days to cover, and change over two reports. Do not confuse with daily short-sale volume. ([FINRA investor insight](https://www.finra.org/investors/insights/short-interest))
- **Licensing:** FINRA website/API terms are non-commercial; commercial display needs permission. ([FINRA terms](https://www.finra.org/legal), [FINRA API terms](https://developer.finra.org/finra-api-terms-service))

## 8. What the app can use now vs. what needs a paid source

### Use now, free/primary

- **SEC EDGAR:** Form 4, 13F, 13D/G, filing history, XBRL fundamentals, delisted filers.
- **SEC Financial Statement Data Sets:** PIT fundamentals from 2009 onward.
- **FINRA short interest:** current and ~5-year history, if the app is non-commercial or FINRA-licensed.
- **Finnhub free recommendation trends:** useful for a current analyst-sentiment display, but not for price targets or history.
- **FMP free tier:** evaluation only; 250 calls/day and limited symbols/history.

### Needs a paid source

- **20-year survivorship-free prices including delisted names:** Sharadar full history, Norgate Platinum, EODHD, Tiingo, Polygon/Massive Advanced/Business, or CRSP.
- **PIT fundamentals before 2009:** Sharadar, Tiingo, Compustat Snapshot.
- **Analyst price targets, ratings history, and estimate revisions:** Benzinga/Massive, Finnhub Estimate-1/2, FMP paid, EODHD, Zacks/Nasdaq Data Link, LSEG I/B/E/S, FactSet, Visible Alpha.
- **Commercial display/redistribution:** FMP Enterprise, Finnhub Enterprise, EODHD Enterprise/Custom, Tiingo redistribution, Polygon/Massive Business, Benzinga Business, FINRA commercial license, Sharadar commercial via Nasdaq Data Link, Norgate commercial permission.
- **Float and normalized ownership:** usually a paid vendor add-on; FINRA and SEC do not provide a clean float field.

### Suggested stack

| Layer | Prototype/personal | Production/commercial |
|---|---|---|
| Insider, 13F, filings, XBRL | SEC EDGAR + SEC data sets | Same; add commercial normalization only if needed |
| Short interest | FINRA files/API | FINRA commercial license or vendor with licensed history |
| Analyst targets/ratings | Benzinga/Massive $99/mo or Finnhub Estimate-1 $75/mo | Benzinga Business, Finnhub Enterprise, LSEG/FactSet/Zacks |
| 20-year prices | Sharadar full bundle $69/mo or Norgate Platinum $630/yr | Sharadar via Nasdaq Data Link, Norgate commercial, CRSP, Polygon/Massive Business |
| PIT fundamentals | SEC 2009+; Sharadar/Tiingo for older | Compustat Snapshot/CRSP via WRDS or licensed vendor |
| Commercial redistribution | Not permitted on personal plans | Negotiate display/redistribution rights before launch |

## 9. Formula implications

- **Analyst target factor:** use median target upside, require at least 3 contributing analysts, cap extreme upside, and penalize high dispersion. Track target changes, not just the level.
- **Ratings factor:** map ratings to a consistent ordinal scale, use counts and 30/90-day changes, and avoid averaging raw labels across firms.
- **Estimate revisions:** compute 30/60/90-day net revisions from PIT snapshots; require coverage. Do not use current consensus as a historical revision signal.
- **Insider factor:** net open-market purchases over 6–12 months, cluster buys, and 10b5-1 flags. Exclude option exercises, grants, and tax withholding.
- **13F factor:** quarter-over-quarter change in institutional shares, using filing date; treat as slow and lagged. Do not interpret 13F as short interest or complete ownership.
- **Short interest factor:** short % of float, days to cover, and change; use two-report smoothing; remember the seven-business-day publication lag.
- **Fundamentals:** use as-reported PIT values and filing dates; avoid restated data in backtests.
- **Backtest universe:** include delisted names and delisting returns. If your price vendor lacks delisting returns, model a conservative terminal return and disclose the limitation.

## 10. What I could not verify

- Exact current **commercial** pricing for FMP Enterprise, Finnhub Enterprise, Benzinga Business, Zacks/Nasdaq Data Link premium datasets, CRSP, FactSet, LSEG I/B/E/S, and Visible Alpha; these are quote-based or require login.
- Whether FMP has a dedicated short-interest endpoint; I found FMP commentary on short interest but did not confirm a specific endpoint in its docs.
- Exact delisted-price coverage for FMP and Finnhub. FMP lists a delisted-companies endpoint on Premium, and Finnhub advertises survivorship-bias-free data, but I did not verify per-ticker historical coverage.
- Whether FINRA’s keyless API access is sufficient for any particular commercial use; the terms require a credential and restrict redistribution, so treat keyless access as technical, not legal, permission.
- Whether EODHD’s historical fundamentals are as-reported/PIT; its docs show historical financials but do not explicitly label them PIT. Treat them as non-PIT unless confirmed.
- Whether FMP’s “Financial Estimates” endpoint provides historical revision snapshots or only current/period estimates; Finnhub Estimate-1/2 and Zacks/LSEG/FactSet are clearer for revision history.
- Exact 13F and Form 4 data-set amendment handling and field completeness; the SEC pages confirm as-filed extraction and quarterly updates, but not every edge case.
- A free, licensed source for 20-year S&P 500 index levels; the paid vendors above provide index/constituent history, but index-level redistribution is a separate licensing question.
