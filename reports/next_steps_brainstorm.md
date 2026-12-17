# What next: big-firm screeners, our gap, and an edge plan

Date: 2026-12-15. Author: Stock Genie review.
Sources: web research on 2026 vendor pages and filings, one Gemini research
prompt (`scratch/gemini_advice.md`), and the saved app data. Prices marked
"reported" are from third-party pages, not official quotes.

## Short answer

**No, we do not compete with big-firm screeners today, and we should not try to
copy them head-on.** They sell point-in-time data, broker-level estimates, daily
short and ownership data, transcripts, options, and API feeds. We have a free,
transparent 16-test audit over 6,537 US names and 23 investor-style screens.
That is closer to Koyfin, TIKR, Finviz or Fiscal.ai than to a Bloomberg or
FactSet terminal.

Our real advantages are **discipline and honesty**: a frozen method, SEC
filings as the source, a forward record, and no invented numbers. The big gaps
are **point-in-time fundamentals, estimate revisions, short/positioning data,
transcripts, and proof from a full forward record**.

## What big firms use

| Platform | Indicative cost | What it gives that we do not |
| --- | --- | --- |
| Bloomberg Terminal | ~$31,980/yr single seat reported (not official) | Point-in-time fundamentals (COFI), estimates and guidance, ownership, transcripts, options, alerts, APIs (BQuant/SAPI) |
| FactSet | ~$12k-$25k/yr reported | PIT fundamentals and consensus since 2009, deep estimates, ownership, screening, APIs |
| LSEG Workspace | ~$3.6k-$22k/seat reported | StarMine analytics, estimates, multi-asset screeners, feeds |
| S&P Capital IQ Pro | ~$13k-$30k/seat reported | Compustat PIT snapshots from 1987, as-reported financials, Visible Alpha consensus, 13F/insider |
| Morningstar Direct | ~$17k/license annualized (computed from filings) | Analyst fair values and moats, fund and manager data |
| AlphaSense + Tegus / BamSEC | quote-only; BamSEC Pro ~$69/mo annual | Transcripts, expert-call library, filing table export, search |

FactSet reports 9,200+ clients and 95 of the top 100 global asset managers
(FY2026 10-K). A 2026 survey of 101 institutions put Bloomberg at 69% and S&P
Global at 64% platform use. The institutional edge is not a prettier screener.
It is **point-in-time history plus data that is expensive to collect**.

## Self-serve tools we are closest to

| Tool | Price (checked late 2026) | Strength | Weakness vs us / gap |
| --- | --- | --- | --- |
| Koyfin | Free; Plus $39/mo, Premium $79/mo | Dashboards, 10Y history, transcripts, estimates | No API (prohibited); no deep custom test audit; not PIT |
| TIKR | Free; Plus ~$18-25/mo, Pro ~$38-55/mo | 10Y-30Y financials, estimates, 13F, transcripts | No API; estimates aggregate only; no short interest |
| Fiscal.ai | Free; Pro ~$39/mo, Max ~$79/mo | As-reported + standardized financials, AI chat, transcripts, API/MCP sold separately | No short interest; paywalled API; AI not a tested method |
| Finviz | Free; Elite ~$25-40/mo | Fast broad screen, short float, insider, options export API | Shallow history; no SEC test audit; no forward record |
| Zacks | Free; Premium $249/yr; Ultimate $299/mo | Estimate-revision rank, screens | Retail tiers do not document PIT; rank is a black box |
| Seeking Alpha | Free; Premium $299/yr; PRO $2,400/yr | Quant grades, transcripts, screens | Black-box scores; no API; no forward record |
| TradingView | Free; paid from ~$13-15/mo | Charts, alerts, screeners, deep backtests | Weak fundamental depth; not a research audit |
| Quiver Quant | Consumer from ~$25/mo; API from $30/mo | Congress, insider, 13F, lobbying | Price data only; no fundamentals audit |
| Morningstar Investor | $34.95/mo or $249/yr | Analyst fair value and moat | Narrow coverage; no screening depth or API |
| ORTEX | Basic $49/mo, Advanced $149/mo | Daily short-interest estimates, options, PIT history | Specialist add-on; not a full screener |
| Sharadar SF1 | ~$19-39/mo (reported) | PIT/as-reported fundamentals from 1998, delisted names | Data only, no app or screen |

## Where Stock Genie stands today

**Strong:**
- Full US list: 6,537 of 6,609 names audited; corporations, funds, preferred,
  warrants and partnerships separated.
- 16 transparent tests from SEC XBRL and quotes; no hidden black box.
- 23 investor-style screens (Graham, Buffett, Greenblatt, Lynch, Neff, Zweig,
  Schloss, Minervini, AQR quality, etc.) with hand-worked checks.
- A frozen method with a written rule, so we do not fool ourselves with new
  backtests.
- A separate partnership board with only 4 valid tests and no buy zone.
- Data-quality checks run daily and block fake numbers (zero prices, fake 9.99
  debt/equity, corporate fields on partnerships, thin-data scores).

**Weak versus the market:**
1. **No point-in-time fundamentals.** We store today's audit, not what the
   market knew on each filing date. Restatements and later filings leak in.
2. **No full estimates history.** FMP free gives current analyst data for listed
   names, capped at 250 calls a day; no PIT revisions.
3. **No short-interest or borrow data in scores/UI.** FINRA twice-monthly files
   are free; ORTEX/S3 are paid.
4. **No transcripts or filing-text search.** SEC 8-K exhibits and EDGAR are
   free; a Gemini summary or keyword search is feasible.
5. **No options or credit signals.** Cboe and FRED series are free; full
   options history is paid.
6. **72 names still have no quote; 986 rows are secondary lines/funds, not
   operating companies.**
7. **Forward record is still short.** The method cannot lift its freeze until
   there are two full years of finished buy alerts or a PIT fundamentals set.
8. **No public API or rich alerts.** The app is a Streamlit page and a weekly
   scan, not a product with feed access.

## What to get, and what it costs

| Need | Free / cheap option | Limit | Fit |
| --- | --- | --- | --- |
| PIT fundamentals | **Sharadar SF1** ~$19-39/mo reported; SEC as-reported XBRL + our own snapshot ledger | Paid plan; build own ledger from today | Best freeze-lifting path is a real PIT set; our own ledger starts today and needs 2 years |
| Estimates | FMP free (250 calls/day); no full history | small quota; OTC blocked | Use only as a context panel, not a score |
| Short interest | FINRA Equity Short Interest (free, twice a month); Nasdaq Trader 12-month series | 7-day lag; no daily borrow | Good free risk flag |
| Insider / 13F | SEC Form 4, 13F data sets, EDGAR full-text search (free) | parsing work | Good event flags |
| Transcripts / 8-K | SEC EDGAR 8-K exhibits (free) + Gemini for summaries | no live call audio | Good research aid; keep AI text separate from scores |
| Options / credit | Cboe VIX and put/call stats, FRED HY OAS (free) | market-level, not full single-stock options | Macro risk-regime panel |
| Delisted / full history | Tiingo Starter (already paid key), Sharadar | quotas / cost | Use Tiingo first |
| Alt data | UN Comtrade, OEC, World Flows (free/broad) | slow, not company-specific enough | Watch only; not a first build |

**Update later on 2026-12-15:** free context is now built into the app (FINRA
short interest, SEC Form 4 buys/sells, FRED high-yield spread and VIX fallback,
and an optional facts-only Gemini filing brief). See
`reports/compete_sources.md` for what changed, live test results and the source
shortlist.

Key sources for costs and limits: Koyfin pricing and API FAQ; TIKR pricing and
API article; Fiscal.ai pricing; Finviz Elite; Zacks products; Seeking Alpha
subscriptions; TradingView pricing; Quiver API pricing; ORTEX and Sharadar
sites; FINRA short-interest catalog; SEC 13F data sets; Cboe VIX history; FRED
BAMLH0A0HYM2. Full URLs are in the research notes below.

## 90-day plan (freeze-safe)

**Days 1-30: accuracy and a real PIT ledger**
- Finish re-auditing bad saved rows (zero-price sub-penny names and fake 9.99
  debt/equity rows), then re-merge and re-run all checks.
- Start a **snapshot ledger**: every audit row gets `filed_date`, `as_of`,
  `source`, and `known_at`. Store the version we saw, not only the latest.
  This is the seed of point-in-time data and costs no vendor fee.
- Add FINRA short interest and SEC Form 4 / 13F quarterly data sets as separate
  reference columns. Treat them as risk flags, not new score tests.
- Add a data-check rule for every new source; fail closed on missing dates.
- Get a decision on partnership methods (owner approval and written test plan).

**Days 31-60: research context without touching the method**
- Fetch SEC 8-K exhibit 99.1 and filing text for buy-zone names only. Run
  Gemini summaries with citations and a clear "AI text, not a score" label.
- Add an estimate-revision panel using FMP where available. Show the date and
  source; do not feed it into the frozen 16-test score.
- Add a macro risk panel: VIX, HY OAS, put/call ratio, 10Y yield. Show only.
- Test Sharadar SF1 for a month against our SEC numbers. If it matches well,
  buy the smallest plan and measure PIT coverage before any method change.

**Days 61-90: proof and product**
- Expand the forward record and publish the pre-set pass/fail bar. Do not add
  method tests until two years finish or a PIT set is installed.
- Add simple alerts: score change, new buy-zone entry, gate added, new filing.
- Add "Why this score?" on every row, with source links and missing inputs.
- Decide whether to open a small API or keep the app personal. Check vendor
  licences before showing any paid data publicly.

## New or upcoming tools and methods to watch

- **AI research over filings/transcripts:** Fiscal.ai, AlphaSense + Tegus,
  BamSEC, Quartr, EarningsCall.ai, Perplexity Finance, Danelfin. Useful for
  reading; unproven as return methods.
- **Retail 13F/congress/insider trackers:** Quiver Quant, WhaleWisdom,
  Capitol Trades, OpenInsider, FinKut, 13F Pro. Good event data; not a tested
  edge by itself.
- **Short and positioning specialists:** ORTEX, S3 Partners. Their pitch is
  daily short estimates and hedge-fund positioning ahead of filings; paid.
- **PIT and as-reported data:** Sharadar SF1, Calcbench (mentioned by Gemini;
  not checked here), S&P Compustat PIT, FactSet PIT. This is the most direct
  way to lift our freeze.
- **Open-source tooling:** OpenBB SDK, DuckDB, Polars (suggested by Gemini).
  They are engineering tools, not market edges. Check each source's licence.
- **Free macro/alt sources:** FRED credit spreads, Cboe volatility and put/call,
  UN Comtrade trade flows, World Flows shipping transits. Watch for context.

## What NOT to build

- Do not run more method searches on 2010-2025 data. That breaks the freeze and
  mostly fits noise.
- Do not add AI stock picks or chatbot ratings as scores.
- Do not scrape social media sentiment or build a price predictor.
- Do not copy expensive institutional alt data or buy a terminal.
- Do not show partnership buy/sell calls without owner-approved tests.
- Do not show paid vendor data publicly until the licence is checked.

## Gemini notes (ideas only, not verified facts)

We ran one prompt on `gemini-3.1-flash-lite` (the old `gemini-2.5-flash` name
returned HTTP 404; two 3.5 flash names returned HTTP 503). The full answer is
in `scratch/gemini_advice.md`. Its useful ideas: build a versioned filing ledger
from SEC EDGAR, use FINRA short volume, EDGAR RSS alerts, CBOE put/call, and
local tools such as DuckDB or Polars. Its claims that OpenBB is the "gold
standard for free transcripts" and that Stock Genie is "cleaner than 99% of
retail tools" were not verified and are not repeated as facts. Vendor names
and prices in this report come from the web research, not from Gemini.

## Research sources (checked 2026-12-15)

- FactSet FY2026 10-K: https://www.sec.gov/Archives/edgar/data/1013237/000162828026066391/fds-20260831.htm
- LSEG Data & Analytics: https://www.lseg.com/en/data-analytics
- Dedale 2026 market-data survey: https://www.dedale.com/reports/financial-and-market-data-survey-2026
- Koyfin pricing: https://www.koyfin.com/pricing ; API FAQ: https://www.koyfin.com/help/faq/can-i-get-the-data-via-api
- TIKR pricing: https://www.tikr.com/pricing ; API article: https://support.tikr.com/hc/en-us/articles/38745028283931-Does-TIKR-offer-an-API
- Fiscal.ai pricing: https://fiscal.ai/pricing ; API docs: https://docs.fiscal.ai/
- Finviz Elite: https://finviz.com/elite ; API note: https://finviz.com/blog/our-upgraded-api-higher-limits-clearer-data-and-more-ways-to-connect
- Zacks products: https://www.zacks.com/products
- Seeking Alpha subscriptions: https://seekingalpha.com/subscriptions
- TradingView pricing: https://www.tradingview.com/pricing
- Quiver API pricing: https://api.quiverquant.com/pricing
- Morningstar memberships: https://www.morningstar.com/memberships
- ORTEX short-interest data: https://docs.ortex.com/docs/dataset-short-interest ; pricing summary: https://www.dombey.capital/blog/ortex-alternatives
- S3 Partners: https://www.s3partners.com/
- Sharadar SF1: https://sharadar.com/fundamentals ; docs: https://sharadar.com/docs/fundamentals
- FINRA short interest: https://www.finra.org/finra-data/browse-catalog/equity-short-interest
- SEC 13F data sets: https://www.sec.gov/data-research/sec-markets-data/form-13f-data-sets
- Cboe VIX history: https://www.cboe.com/en/tradable-products/vix/vix-historical-data
- FRED high-yield spread: https://fred.stlouisfed.org/series/BAMLH0A0HYM2
- BamSEC pricing: https://www.bamsec.com/pricing
- AlphaSense pricing: https://www.alpha-sense.com/pricing
- UN Comtrade subscriptions: https://comtrade.un.org/en/subscriptions
- World Flows data: https://worldflows.org/data
