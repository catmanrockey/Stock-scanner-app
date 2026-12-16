# Unconventional and public-archive data source hunt

Checked 2026-12-15 by the alternative-source worker. This page only records
research. No app, tool, score, rank, bucket, buy zone or frozen panel changed.

I read `reports/compete_sources.md`, `reports/data_sources_hunt.md`,
`reports/next_steps_brainstorm.md` and `reports/free_data_guide.md` first, so
the old dead ends are not repeated here.

Rules used: free access only, small probes only, no paywall or login bypass, no
captcha or robots.txt bypass, no pirated data. Sources with unclear rights are
marked **legal hold** and are not recommended for the app without written
permission.

## Best 3 leads

1. **ZipLime/company-fundamentals (already used, Apache-2.0).** The full free
   dataset has 16,206 US companies, 433,717 filings and 97.9M facts from
   2009-04-15 to 2026-06-30. It keeps the filing date, acceptance time and
   superseded values. The project already reads a filtered extract:
   `cache/hf_slim.parquet` has 5,038,017 rows for 1,792 CIKs, and
   `cache/hf_wide.parquet` has 73,585 rows for 1,779 CIKs. The 2010-2025 annual
   subset in `hf_wide` has 69,076 rows and 24,155 company-year keys; 22,064 keys
   have more than one version. First-version coverage: revenue 97.0%, net income
   97.3%, assets 97.8%, equity 99.1%, gross profit 39.2%. This is the best legal
   free route for more fundamentals. It has no prices, market cap or forward
   estimates. Full download is 4.06 GB.
2. **DarkMatterNet SEC company fundamentals, ratios and restatements (free
   Kaggle, U.S. Government Works).** 16,918 registrants, fiscal periods
   2009-2026, 5,845,322 selected facts. It carries `filed_date`, accession
   number, original XBRL tag, `is_amended_filing`, competing fact count and
   distinct value count, plus annual, quarterly and TTM tables and a separate
   182 MB restatement/amendment signal file. I downloaded the small metadata
   files live: `quality_report.json` passed its checks, `source_manifest.json`
   lists the SEC source archives, and `company_reference.csv` includes delisted
   names such as Aetna, CIK 0001122304, with no ticker. It does not carry
   prices, market cap or EV. Good free cross-check and restatement study; check
   the restatement signal file before treating it as a full point-in-time feed.
3. **glopardo/sp500-earnings-transcripts (free Hugging Face; legal hold).**
   20,681 rows for 496 S&P 500 companies from 2013Q2 to 2025Q1, with forward
   12-month EPS (`eps12mfwd_qavg`, `eps12mfwd_eoq`), long-term EPS growth
   (`eps_lt`), forward P/E and transcripts. This is the only free historical
   estimate-like series found that covers 2013-2025. A live row for A (Agilent)
   on 2014-02-13 returned `eps_lt` 4.57, forward EPS 3.232 and forward P/E
   17.52. **No licence is listed.** Do not use it in the app until the uploader
   or paper authors give clear permission.

## Sources tested live

| Source and URL | Gap it targets | Fields and history | Free limits | License | Live test result | Recommendation |
|---|---|---|---|---|---|---|
| ZipLime/company-fundamentals: https://huggingface.co/datasets/ZipLime/company-fundamentals | PIT fundamentals | 16,206 companies, 433,717 filings, 97.9M facts, 2009-04-15 to 2026-06-30; filing and acceptance dates, tags, versions, 48 concepts | Free, no login; 4.06 GB total | Apache-2.0 | Local extract checked: 73,585 annual rows, 1,779 CIKs; 22,064 of 24,155 annual keys have multiple versions. Aetna CIK 0001122304 has 0 rows in the local filtered copy; a live filter on the full dataset timed out, so full coverage of that CIK is not verified | **Keep.** Already in use. Full download is the best legal way to fill more fundamentals; no prices |
| DarkMatterNet: https://www.kaggle.com/datasets/darkmatternet/sec-company-fundamentals-ratios-restatements | PIT fundamentals cross-check, restatements | 16,918 companies, 5.85M selected facts, 2009-2026; annual 50 MB, quarterly 150 MB, TTM 106 MB, long parquet 56 MB, restatement signals 182 MB; `filed_date`, accession, tag, amendments | Free Kaggle account; 546 MB total | U.S. Government Works | Live download of small files worked. Quality report passed; Aetna CIK 0001122304 found in company reference. No price or market-cap columns in the dictionary | **Keep as cross-check.** Smaller than ZipLime. Verify the restatement table holds both old and new values before using it as PIT |
| glopardo/sp500-earnings-transcripts: https://huggingface.co/datasets/glopardo/sp500-earnings-transcripts | Historical estimates, transcripts | 20,681 rows, 496 S&P 500 names, 2013Q2-2025Q1, 562 MB; forward EPS, long-term growth, forward P/E, transcript text | Free, no login | **None listed** | Live rows API returned data; A 2014-02-13 had `eps_lt` 4.57 and forward EPS 3.232 | **Legal hold.** Best free estimates content, but no permission to reuse |
| zcyeee/sp500-earnings-call-turns: https://huggingface.co/datasets/zcyeee/sp500-earnings-call-turns | Transcripts | 33,362 calls, 685 tickers, 2005-10-13 to 2025-05-15, 1.19 GB; speaker turns, roles, CIK, full text | Free, no login | MIT for annotations; upstream transcripts from another HF copy with unclear rights | Live row for Agilent 2006 returned 73,430 chars and speaker data | **Legal hold.** Ask about upstream transcript rights before storing or showing |
| Syncster historical market data: https://huggingface.co/datasets/syncster-data/historical-market-data | Market cap, short volume, options, 1-minute bars | 78.1 GB, 9.56B rows; `market_cap` 8.89M rows from 2016-01-04; `short_volume` 19.8M rows from 2018-08-01; `options_flow_daily` 2.5M rows from 2014; 1-minute stocks and options | Free, no login; huge files | `other` with no terms text | Rows API worked: A market cap 2016-01-04 $13.52B; A short volume 2018-08-01; options flow row returned. Root tree has no LICENSE file | **Legal hold / internal research only.** Do not put in the public app without written terms. No 2010-2015 market cap |
| Hardy0102/quant-research-dataset: https://huggingface.co/datasets/Hardy0102/quant-research-dataset | Delisted daily prices and bid/ask, fundamentals, SPX options | CRSP daily 2015-2025: 23.1M rows, 16,915 permnos, delisted names, delisting returns, `bid`, `ask`, `mktcap`; Compustat annual/quarterly; OptionMetrics SPX | Gated; manual approval; 2.26 GB | Vendor terms (WRDS/CRSP/Compustat/OptionMetrics); non-commercial academic only, no redistribution | Live card confirmed gate and terms; files not downloaded | **Legal reject for product.** Best data content found, but the licence does not fit this app |
| Kaggle Arandkei delisted archive: https://www.kaggle.com/datasets/rodas86/arandkei-historical-delisted-assets-archive | Delisted daily OHLCV | 20 tickers, 21 files; multi-decade but mixed quality; 6.3 MB zip; some dates show reversed ranges (`CEY_20060131_20010620`) | Free Kaggle account | CC BY 4.0 | Downloaded zip live and inspected. Tickers: ABP, ADVM, AHL, AKRO, ANEB, APLT, AVDL, CEY, IDC, LGNZZ, LVRO, MEL, MOFG, RCC, SOHO, SSKN, TEF, THS, VIEW, ZEUS. **0 overlap** with the 31 S&P 500 names that have no price file | **Reject for this gap.** Too small and no match |
| Kaggle SEC financial statements and fails-to-deliver: https://www.kaggle.com/datasets/joebeachcapital/sec-financial-statements-ftd | SEC facts plus short-selling fails-to-deliver | 33.7 GB; SEC Financial Statement Data Sets from 2009q1 and fails-to-deliver files from 2009-07 | Free Kaggle account | CC0 / SEC public records | File list shows `cnsfails200907a` onward and quarterly FSDS zips. Not downloaded due size | **Optional alt only.** Official SEC fails-to-deliver could be a short signal; no prices; too big for core |
| Kaggle historical US stock market data: https://www.kaggle.com/datasets/chrisjackson7/historical-stock-market-data | Long price history | 734 MB, Stooq-based extracts for names with 1,000 or 3,500 days since 2025-10-12; files are log-change pickle plus one fundamentals snapshot | Free Kaggle account | CC0 | Metadata and file list checked; no bulk download | **Reject for delisted 2010-2025.** Same Stooq live-symbol limit already tested |
| Kaggle point-in-time samples: https://www.kaggle.com/datasets/christianpichichero/point-in-time-us-equity-fundamentals-sample ; https://www.kaggle.com/datasets/bitemporal/sec-xbrl-gaap-fundamentals-pit ; https://huggingface.co/datasets/Tradevodata/point-in-time-us-equity-fundamentals-sample | PIT method samples | 5 companies (48 KB), 100 sample rows (14 KB), 225 rows (8 files) with `first_filed`, lag and restatement columns | Free | CC0 | Metadata and sample rows checked. Too small for the universe | **Method reference only.** Use to cross-check lag and restatement logic |
| Internet Archive Wayback scraper: https://github.com/Acelogic/WayBackMachineStockScraper ; CDX API https://web.archive.org/cdx/search/cdx | Delisted historical prices | Archived Yahoo CSV and HTML price pages, no key | Public archive; rate limited; about 2 s per request | Scraper MIT; archived content rights vary | Live CDX probe: ANSS 11 snapshots (2004-2015), BBBY 21 (2004-2015), DISCA 8 (2007-2015), CBE 7 (2004-2012), MEE 9 (2004-2010), TYC 18 (2003-2016), CDAY 0. Last snapshots are often before the needed 2017-2025 window | **Reject for the full panel.** Thin and too old. Could fill a few single-name windows only |
| Stock Data Archive: https://stockdataarchive.com/ ; https://stockdataarchive.com/guides/stock-exchange-dataset | Delisted OHLCV, historical quotes | Claims 36k+ symbols since 2003, 23k+ delisted, trades and quotes | Free sample only: one AAPL day and AAPL daily; bulk paid | Paid terms; sample download works | Sample `AAPL_daily.parquet` returned HTTP 200 (235,777 bytes). Pricing page HTTP 200 | **Reject for bulk free.** No free universe |
| NYSE TAQ, Cboe DataShop, FirstRateData: https://www.nyse.com/market-data/historical/daily-taq ; https://datashop.cboe.com/ ; https://firstratedata.com/tick-data | Historical bid/ask spreads | TAQ from 1993; Cboe quotes; FirstRate tick from 2010 | Free sample files only; full history paid | Paid commercial | Web pages checked only; no free bulk download found | **Reject.** No legal free broad quote history |
| Kaggle single-name option chains: https://www.kaggle.com/datasets/kylegraupe/aapl-options-data-2016-2020 | Options history | AAPL chains 2016-2023, plus NVDA/TSLA sets; one name each | Free Kaggle account | CC0 | Metadata checked | **Not useful for universe.** Single names only |
| Kaggle ALGOPACK extra market data: https://www.kaggle.com/datasets/olegshpagin/algopack-extra-market-data | Intraday market data | 5-minute Russian market data in rubles since 2020; 9.96 GB | Free Kaggle account | MIT | Metadata checked; description confirms Russian ruble market | **Reject.** Not US equities |
| Joshua-Xia/yahoo-finance-data: https://huggingface.co/datasets/Joshua-Xia/yahoo-finance-data | Prices, estimates, statements, transcripts, SEC filings | 3.37 GB; 4,452 symbols; `stock_earning_estimates` 29,244 rows; 49 `report_date` values from 2020-12-31 to 2027-12-31 are fiscal periods, not snapshot dates; `stock_earning_calendar` 55,496 rows from 2023 to 2026 | Free, no login; viewer disabled | ODC-BY, but described as scraped Yahoo/Nasdaq/Treasury | Downloaded small estimates, revenue estimates and calendar parquet files live. Estimates look like a current snapshot, not point-in-time history | **Reject for PIT estimates.** Legal gray because source terms may not allow redistribution |
| Hugging Face earnings estimate sets: https://huggingface.co/datasets/jwigginton/earnings-estimate-sp500 ; https://huggingface.co/datasets/chuyin0321/earnings-estimate-stocks | Analyst estimates | 997 and 1,356 rows; sample dates 2024-02-26 and 2023-09-07; current/next quarter and year estimates | Free | **None listed** | Rows API returned samples; single snapshot style | **Reject.** No licence and no history |
| Kaggle transcripts: https://www.kaggle.com/datasets/ramssvimala/earning-call-transcripts ; https://www.kaggle.com/datasets/ashwinm500/earnings-call-transcripts ; https://www.kaggle.com/datasets/tpotterer/motley-fool-scraped-earnings-call-transcripts | Transcripts | 197 MB subset; 12 MB NASDAQ 2016-2020; 282 MB scraped Motley Fool | Free Kaggle account | CC0 claimed, Apache 2.0 claimed, Unknown | Metadata and file lists checked | **Legal hold or reject.** Uploader may not hold transcript rights; scraped set is unknown |
| Public Google Sheets search | Any missing data | Mostly index-level S&P 500 history, company lists, unrelated public sheets | Free web search | None clear | Search found no licensed point-in-time fundamentals sheet | **Reject.** No reliable or licensed sheet found |
| Wikipedia, Wikidata, Common Crawl, OpenBB, edgartools, QuantLib | General reference and tools | Metadata, SEC readers, library samples; no full historical US market dataset bundled | Open | Mixed | No new numeric source found in this pass. OpenBB and edgartools read other providers; QuantLib has no market history | **Reject as a data source.** Use only as readers or reference |

## Official and already-used sources

- **SEC EDGAR company facts, submissions, full-text search, DERA data sets, 13F data sets, Form 4 monthly files and fails-to-deliver files** are free public records. They are already used or listed in `reports/compete_sources.md`. They give facts, not prices or estimates.
- **FINRA short interest** is already saved from 2017 to 2026-11-30. Hugging Face copies such as `FinzData/finra-short-interest` and `Quotelinks/market-short-interest` add no history and are duplicates or market aggregates.
- **FRED and Cboe public put/call files** are macro-level only. They do not give single-stock option chains or historical spreads.
- **OpenBB, edgartools and yfinance** do not ship the missing history. They call the same free or paid sources already tested.

## Ethical and legal rejects

- **CRSP, Compustat and OptionMetrics via `Hardy0102/quant-research-dataset`** have the exact delisted prices and bid/ask data the project wants, but the licence is non-commercial academic only, gated by hand, and bans redistribution. Do not use it in this app.
- **Syncster historical market data** is free and huge, with daily market cap from 2016 and options from 2014, but the licence is `other` with no terms text. Do not add it to a public app without written permission.
- **Transcript sets with no licence or unclear upstream rights** (`glopardo`, `zcyeee` upstream copy, `Joshua-Xia`, Kaggle scraped sets) are not safe to store or show. Ask the uploader or paper authors for permission first.
- **No paywall bypass, login bypass, captcha bypass or robots.txt bypass was tried.** No pirated or leaked data was used.
- **No source found gives a legal free daily bid/ask history for US stocks for 2010-2025, or daily prices for the 31 S&P 500 names with no price file.** The Wayback archive is too thin and old; paid vendors or institutional licences are the remaining route.

## What to do next

1. Keep ZipLime as the first fundamentals source. A full download (4.06 GB) is the best free way to test whether it fills the missing delisted CIKs. It will not fix prices.
2. Download the small DarkMatterNet files and inspect `restatement_and_amendment_signals.csv` on a few known restatements. If it holds old and new values with filing dates, use it as a free second check for point-in-time logic.
3. Ask for written permission for `glopardo/sp500-earnings-transcripts` if historical forward EPS and long-term growth for S&P 500 names are wanted for context. Do not use it for scores or rank.
4. Do not use CRSP or Syncster in the app without a suitable licence. Do not repeat the search for free historical quotes without a new paid or academic source.
5. The 31 no-price names and the 47 old delisted names still need a price source. Wayback can at best recover a few partial series; Tiingo already gives 5 OTC names and EODHD free gives 1-2 sparse rows.
