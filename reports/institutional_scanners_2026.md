# How big firms screen stocks, and what Stock Genie should copy next

Checked 2026-12-21. This is a research note. It does not change any score, weight,
rank, bucket or buy-zone rule. The frozen method stays in force
(`reports/decisions.md`).

The earlier note `reports/next_steps_brainstorm.md` covered cost and data gaps.
`reports/ui_review.md` covered first-use layout. This note adds the part those
notes did not cover: **how each platform is set up, how it saves and alerts, how
it checks accuracy, and which specific workflow features are worth copying into
our one-page Streamlit app.**

## 1. Short answer

Institutions do not buy a "stock score" in a box. They buy a **workflow** around
a data library:

1. Build a universe (active, primary listing, security type, region, index).
2. Apply eligibility gates, then ranking factors.
3. Save the screen as a named, repeatable query.
4. Export to Excel/Python or push to a watchlist/portfolio.
5. Alert on price, news, rating, ownership or screen membership changes.
6. Explain why a name passed or failed, with a source and date.

The expensive part is the data and the audit trail. The cheap part we can copy
is the **shape of the workflow**: clear universe, explainable filters, saved
views, dated data, exports, and change alerts.

No public, independent accuracy benchmark exists for these vendors. Vendor
marketing says "clean data" or "high quality"; that is not proof. Accuracy comes
from provenance, identifiers, timestamps, point-in-time handling, and visible
known gaps. Our app should compete on **honesty and usability**, not on matching
a terminal data budget.

## 2. Quick comparison

| Platform | Main user | Core screening setup | Saved screens / alerts | Excel / API | Approx. price (sourced) |
|---|---|---|---|---|---|
| **Bloomberg EQS / BEQS** | Traders, analysts, portfolio managers | EQS: pick universe, add fields and conditions, set "as of" date, view results; EQBT backtests a screen | Named saved screens; alerts exist in Terminal but EQS screen-specific alerting was not verified here | Excel Add-In, BQL, Equity Screening task pane | No public price. Reported ~$31,980/yr single seat (2025-26 rate) [1] |
| **LSEG Workspace / Refinitiv Screener** | Analysts, portfolio managers | SCREENER app: choose universe (public/private companies, deals, funds), quick filters plus Data Item Library, add columns, view hits live | Save/export; output as Excel formulas; Workspace Excel and Portfolio & Lists Manager | Refinitiv/LSEG Data Library for Python; formula export | Quote-only; no standard public seat price verified |
| **FactSet Universal Screening** | Buy-side analysts, portfolio teams | Universe builder, criteria, report columns, save; separate modules for equity, ETF, debt, activism/governance, holders | Saved screens; API runs them later; portfolio analytics and holdings sync | Universal Screening API (`/CALCULATE`, `/EXPORT`, `/ARCHIVE`); Portfolio API; Office add-ins | Quote-only; no public price. Reported ~$19.5k-$25k/user/yr in third-party contract summaries [2] |
| **S&P Capital IQ Pro** | Investment banking, PE, research | Screener across companies, transactions, securities, people; custom formulas and filters; Excel screen builder; click-through to source docs | Saved screens, watchlists, email alerts, report builder | Capital IQ Pro Office add-in; REST APIs | Quote-only. UK G-Cloud listing £65,000/yr up to 5 seats; US federal login $18,000/yr [3] |
| **Morningstar Direct** | Research, fund/advisor teams | Equity Screener and Direct Web Services: exact/range/exclusion filters, AND/OR/NOT logic, custom output fields, sorting, pagination | Research workflows; saved screen/alert specifics not verified from primary source | Equity Screener API, data-point catalog, MCP tools | Quote-only; no public Direct price verified |
| **YCharts** | Advisors, research teams | Stock Screener: universe, qualitative and quantitative filters, Add/Exclude/Intersect, scoring models | Save screens; screen-entry/exit alerts; Alerts Manager; watchlists; Excel add-in; compliance controls on higher tiers | Excel Add-in; screen outputs; no general public API verified | Analyst $3,000 first seat / $1,500 extra; Professional $6,300 / $3,600 (Sept 2026 sheet) [4] |
| **Finviz Elite** | Retail traders | Fast US screener with basic/advanced filters, presets, compact quote page | 200 saved presets (Elite); alerts for price, insider, ratings, news, screener, portfolio, calendar | Excel/CSV export; API/CSV access on Elite | $39.50/mo or $299.50/yr ($24.96/mo annual) [5] |
| **TradingView** | Retail traders, chartists | Screener with market/fundamental/technical filters, column sets, table/chart view; saved templates | Save screens (filters, columns, sort, view); CSV export on paid; price/technical/watchlist alerts | No general fundamental-data API verified; export on paid | Essential $14.95/mo ($12.95 annual) up to Ultimate $239.95/mo ($199.95 annual) [6] |
| **Koyfin** | Retail and advisor research | Stock/ETF screener with 5,900+ criteria; "Check Ticker" shows why a name passes or fails each criterion | Save screens, watchlists, dashboards; alerts on higher plans | No general public API verified | Free; Plus $39/mo yearly ($49 monthly); Premium $79/mo yearly ($110 monthly) [7] |
| **Stock Rover** | Long-term fundamental investors | 400-800+ metrics depending on plan; ranked screening, historical equation screening, AI screen builder from plain language | Saved screens, portfolios, brokerage sync, exports with limits | Data exports; no public API verified | Premium $34/mo or $348/yr; higher plans to $1,788/yr [8] |
| **Zacks** | Retail, some advisors | Custom Screener 145+ items; Zacks Rank from 4 estimate-revision factors; Advisor Tools adds 1,000+ metrics, backtesting, Excel Link | Saved screens; Premium Screens; alerts in app | Zacks Excel Link on Advisor Tools | Premium $249/yr; Advisor Tools quote-only [9] |
| **Seeking Alpha** | Retail, some analysts | Ratings screener around Quant Ratings and factor grades (Value, Growth, Profitability, Momentum, EPS Revisions); ~100 criteria | Save named screens; price and rating alerts; portfolio mirrors holdings | No public API verified | Quote-only here; earlier note reported Premium $299/yr (not re-verified this pass) |
| **Fintel** | Ownership/insider/short researchers | Data-rich stock pages and workbench screens; institutional, insider, short, options, quant signals | Screens and alerts on higher tiers; leaderboards | Public paid API; broker sync on entry tier | Bronze $32.85/quarter; Silver $59.85/quarter; Gold $285/quarter (checkout, checked 2026) [10] |
| **WhaleWisdom** | 13F researchers | 13F stock screener, fund groups, combined holdings, heat map, backtester | Email alerts free; watchlists/fund groups; export higher | API and Excel add-in on paid tiers | Free; Standard $90/quarter ($300/yr); Pro $150/quarter [11] |

Prices are indicative and change. Check the vendor page before buying.

## 3. Platform notes: setup and strengths

### Bloomberg Terminal — EQS / BEQS

**Setup.** Type `EQS <GO>`. Choose screening criteria (country, exchange, index,
sector, security type), add data fields with conditions, set an `As of` date,
then `See Results`. Columns can be added without conditions ("display only").
Saved screens are reopened from `All Saved Screens`; results can be exported to
Excel or used in the Excel Equity Screening task pane. `EQBT` backtests a screen.
[Bloomberg EQS guide](https://vodici.cek.ef.uni-lj.si/bbg-eng/comparing-securities/equity-screening),
[Cranfield EQS guide](https://blogs.cranfield.ac.uk/library/bloomberg-eqs/),
[Imperial College functions guide](https://library-guides.imperial.ac.uk/bloomberg/functions)

**Strengths.** Huge field set, as-of screening, integrated estimates,
fundamentals and prices, deep Excel/BQL support, strong backtesting.
**Weaknesses.** Very high cost, terminal-first workflow, steep learning curve,
no public price. Screen-specific audit/compliance features were not verified.

### LSEG Workspace — Screener

**Setup.** Type `SCREENER` in Workspace search. Choose a universe (public or
private companies, deals, funds), apply quick filters or browse the Data Item
Library for thousands of fields, add output columns, then view hits. Exporting
the screen can produce an Excel formula that can also be copied into the LSEG
Data Library for Python (`ld.get_data(...)`).
[LSEG developer screener article](https://developers.lseg.com/en/article-catalog/article/find-your-right-companies-with-screener),
[LSEG Data Library article](https://developers.lseg.com/en/article-catalog/article/dataquery-a-syntax-builder-for-screening),
[LSEG screener data guide](https://developers.lseg.com/content/dam/devportal/en_us/product-docs/lseg-data-guide/chapter04)

**Strengths.** Broad universe (companies, deals, funds, ESG), query export to
Excel/Python, strong global data.
**Weaknesses.** Quote-only, complexity, some field metadata is thin (the
Stanford help page warns definitions can be limited), screen-alert/audit
behavior not verified here.

### FactSet — Universal Screening

**Setup.** Build a screen from a Starter Screen or blank template: limit the
universe, add criteria/parameters, choose report columns, view results, save.
Universal Screening has modules for equity, ETF, debt, activism/governance and
holders. Saved screens can be run by the Universal Screening API in three ways:
calculate to STACH JSON, archive results to an Open FactSet Database file, or
export to delimited, PDF, Excel or summary format. Only the desktop app can
create or edit a Universal Screen document; the API calculates saved ones.
[FactSet Universal Screening API](https://developer.factset.com/api-catalog/universal-screening-api),
[Stanford FactSet guide](https://libguides.stanford.edu/library/factset/screening-excel),
[FactSet screening data](https://usefinance.github.io/data/factset/screening)

**Portfolio integration.** FactSet's technology overview says client holdings
are extracted from accounting/order-management systems for daily position
updates, and workspaces, ticker lists, portfolios, formulas and screens are
stored centrally with entitlements controlled per user.
[FactSet technology overview](https://download.factset.com/documents/general/FactSet_Technology_Overview.pdf)

**Strengths.** Deep fundamentals, ownership, governance/activism screens,
enterprise entitlements, reproducible API execution, portfolio analytics.
**Weaknesses.** High cost, complex setup, quote-only pricing. The API is for
saved screens, not ad-hoc screen creation.

### S&P Capital IQ Pro

**Setup.** Use the Screener app from the Apps menu. Filter companies,
transactions, securities, people or assets with quantitative and qualitative
criteria; add report fields; run and export. Screens can also start in Excel
with the Capital IQ Pro Office add-in and refresh with one click. Watchlists,
dashboards, alerts and report builder sit beside it; vendor material highlights
click-through from financials to source documents for validation.
[S&P Capital IQ Pro Office](https://www.spglobal.com/market-intelligence/en/solutions/products/resources/sp-capital-iq-pro-office),
[S&P G-Cloud service description](https://assets.applytosupply.digitalmarketplace.service.gov.uk/g-cloud-13/documents/716762/801962122385069-service-definition-document-2022-05-18-1348.pdf),
[S&P Capital IQ Pro brochure](https://www.spglobal.com/marketintelligence/en/documents/sp-capital-iq-pro-platform-brochure-updated.pdf)

**Strengths.** Very broad cross-dataset screening, Visible Alpha KPIs, source
click-through, Office integration, alerts, strong audit support.
**Weaknesses.** Expensive, dense, enterprise sales process.

### Morningstar Direct / Direct Web Services

**Setup.** Morningstar's equities Screener API takes a `scope` (universe),
`query` with exact, range, inclusion/exclusion and nested AND/OR/NOT filters,
`dataPoints` to return (up to 100), sorting and token pagination. The API can
list available equity data points. Direct is known for analyst fair value,
uncertainty rating and star rating: fair value comes from long-term cash-flow
forecasts, and the star rating compares price with fair value while demanding a
larger margin of safety when uncertainty is higher.
[Morningstar Equities Screener API](https://developer.morningstar.com/direct-web-services/documentation/direct-web-services/screener---equities/overview),
[Morningstar rating definition](https://www.morningstar.com/investing-terms/morningstar-rating-for-stocks),
[Morningstar uncertainty rating](https://www.morningstar.com/investing-terms/uncertainty-rating)

**Strengths.** Rigorous analyst-driven valuation, explicit uncertainty, clean
API filter logic, wide fund/ETF coverage.
**Weaknesses.** Quote-only, analyst coverage narrower than a full market data
terminal, saved-screen alert specifics not verified.

### YCharts

**Setup.** Stock Screener: pick universe (security type, index, sector), add
qualitative/quantitative filters with Range, Equation, Percentile or Rank
options, choose Add/Exclude/Intersect, then save. Custom Scoring Models blend
dozens of metrics into one number. Saved screens can become watchlists, feed
Comp Tables/Timeseries, export to the Excel add-in, and trigger alerts when a
security enters or leaves the screen. Alerts can be email/in-app at real-time,
daily or weekly frequency; Alerts Manager covers stocks, funds and model
portfolios. Compliance controls are listed on higher tiers.
[YCharts screener overview](https://go.ycharts.com/knowledge-base/stock-screener-overview),
[YCharts screen alerts](https://go.ycharts.com/knowledge-base/set-alerts-in-screeners),
[YCharts Alerts Manager](https://go.ycharts.com/knowledge-base/alerts-manager-overview),
[YCharts plans](https://get.ycharts.com/plans),
[YCharts pricing PDF (Sept 2026)](https://go.ycharts.com/hubfs/Plans-and-Pricing.pdf)

**Strengths.** Adviser-friendly workflow, screen-entry alerts, scoring models,
Excel, compliance features on higher tiers.
**Weaknesses.** Expensive for individuals, North American focus, no general
public API verified.

### Finviz Elite

**Setup.** Pick a universe tab, choose filters, add columns, sort; saved
presets store a screen. Elite adds real-time quotes, advanced filters, 200
saved presets, 100 rows per page, unlimited alerts (stock, price, screener,
portfolio, calendar), Excel/CSV export, 20 watchlists and 100 portfolios.
[Finviz Elite official](https://finviz.com/elite),
[Finviz Free vs Elite](https://finviz.com/knowledge-base/getting-started/plans-pricing/finviz-free-vs-elite)

**Strengths.** Very fast, simple, cheap, strong compact stock snapshot,
screener-match alerts and export.
**Weaknesses.** US focus, shallow history vs institutional tools, limited
explanation of why a name passes, no institutional audit trail.

### TradingView

**Setup.** Open Stock Screener, choose region/market, add filters and columns,
toggle table/chart view, save template. A saved screen stores active/inactive
filters, columns, sorting and view mode; users can duplicate, rename and export
CSV on paid plans. Watchlists can be filters on paid plans; alerts cover price,
technicals and (on Premium/Ultimate) watchlists. The mobile app does not
support the stock screener according to TradingView help.
[TradingView screener guide](https://www.tradingview.com/support/solutions/43000718866-tradingview-stock-screener-trade-smarter-not-harder/),
[TradingView save screen](https://www.tradingview.com/support/solutions/43000718804-how-to-create-save-and-update-a-custom-screen/),
[TradingView pricing](https://www.tradingview.com/pricing/),
[TradingView screeners walkthrough](https://www.tradingview.com/support/solutions/43000718885-tradingview-screeners-walkthrough/)

**Strengths.** Global coverage, excellent charting, saved screens and alerts.
**Weaknesses.** Fundamentals less deep than research platforms, free plan
limits (1 filter, 1 saved screen, no export), weak mobile screener.

### Koyfin

**Setup.** Choose region and security type, add filters (region, sector,
performance, technicals, financials, growth, analyst ratings, estimate
revisions among 5,900+ criteria), sort results, save screen, add to watchlist
or download. "Check Ticker" shows why a stock passes or fails each criterion.
[Dashboards/Screener](https://www.koyfin.com/features/stock-screener),
[My Screens help](https://www.koyfin.com/help/my-screens),
[Pricing and plan guide](https://www.koyfin.com/pricing-llm-info)

**Strengths.** Clean interface, broad data with S&P Capital IQ fundamentals
and Morningstar fund data, saved screens, watchlists, "why pass/fail",
dashboards, transcripts.
**Weaknesses.** Pricey for full alerts/custom formulas, export restrictions on
some data, no public API, learning curve, limited explanation of vendor
calculations noted in third-party reviews (anecdotal).

### Stock Rover

**Setup.** Pick universe (North American stocks/ETFs/funds), choose from
400-800+ metrics depending on plan, use ranked screening, equation-based and
historical screening, or describe a screen in plain language and let the AI
draft criteria. Save screens; analyst ratings and insider metrics appear on
Ultimate. Exports are limited by plan.
[Stock Rover screener overview](https://www.stockrover.com/help/screener-overview),
[Stock Rover screening strategies](https://www.stockrover.com/screening-strategies),
[Compare plans](https://www.stockrover.com/plans/compare)

**Strengths.** Deep fundamentals, fair value/scoring/warnings, portfolio sync,
ranking, screen presets.
**Weaknesses.** Complex, dated interface per reviews, North America focus,
export limits, no public API.

### Zacks

**Setup.** Custom Screener has 145+ items; Premium unlocks Zacks Rank,
Industry Rank, Style Scores and 45+ preset screens. Zacks Rank is a 1-5 model
from four earnings-estimate factors: agreement, magnitude, upside and surprise;
it is recalculated nightly. Price, estimates, insider data update daily after
close; other data weekly. Advisor Tools adds 1,000+ metrics, backtesting and
Excel Link.
[Zacks screener help](https://screener-api.zacks.com/?scr_type=stock),
[Zacks Rank data method](http://www.zacksdata.com/content/research-reports),
[Zacks FAQ](https://www.zacks.com/help/faq),
[Zacks Advisor Tools](https://advisortools.zacks.com/Screener)

**Strengths.** Clear, documented rank factors, estimate-revision focus,
affordable Premium tier, screening and presets.
**Weaknesses.** Rank is short-term and model-dependent, not an intrinsic value;
research recommends checking raw estimate revisions yourself; vendor
performance claims are not independently validated.

### Seeking Alpha

**Setup.** Create a screen from ~100 criteria including Quant Ratings, factor
grades (Value, Growth, Profitability, Momentum, EPS Revisions), analyst ratings,
dividend grades and company details; save and name screens. Quant Ratings use
100+ metrics and compare a stock with its sector; factor grades use A+ to F.
Rating-change and price alerts and portfolio-level Quant alerts exist.
[Seeking Alpha ratings screener help](https://help.seekingalpha.com/premium/what-are-screeners-and-how-can-i-discover-stocks-using-them),
[Quant ratings help](https://help.seekingalpha.com/what-exclusive-stock-ratings-does-seeking-alpha-offer),
[Seeking Alpha feature list](https://help.seekingalpha.com/premium/seeking-alpha-premium-feature-list)

**Strengths.** Clear factor breakdown, sector-relative comparison, useful
history of rating changes, alerts.
**Weaknesses.** Black-box relative score, no public API, paywalled depth.

### Fintel and WhaleWisdom (specialist ownership tools)

**Fintel** focuses on institutional ownership (13F), 13D/G, insider Forms 3/4/5,
short interest, options flow, quant scores, alerts and custom screens. Plans
range from free to Gold; Bronze unlocks short/insider data, Silver adds
screens/leaderboards/options flow, Gold adds portfolio construction and custom
models. [Fintel home](https://fintel.io/),
[Fintel institutional ownership](https://fintel.io/institutional-ownership-data),
[Fintel checkout](https://fintel.io/sbc/us/catx)

**WhaleWisdom** is a pure 13F research platform: 13F data back to 2001,
13F stock screener, heat map, fund groups, combined holdings, backtester, email
alerts and Excel/API on paid tiers; free tier covers two years.
[WhaleWisdom features](https://whalewisdom.com/info/features),
[WhaleWisdom pricing](http://whalewisdom.com/pricing),
[WhaleWisdom subscription details](https://whalewisdom.com/info/subscription_info)

**What to copy.** Show the report period and filing date next to every 13F row,
mark stale filers, separate shares/value/weight, show change vs prior quarter,
and show which managers hold a stock together. Do not call a 13F a current
position or a buy signal. We already do much of this; the stale-quarter label
and filed date per row are the gaps.

## 4. Accuracy controls that matter

These are the controls institutions and standard-setters emphasize. They are
more valuable than adding another flashy metric.

- **Point-in-time data.** Store the value as it was known on the decision date,
  with filing/report date, ingestion date and restatement status. Current-only
  data leaks later restatements into history.
  [SEC EDGAR APIs](https://www.sec.gov/search-filings/edgar-application-programming-interfaces),
  [LSEG point-in-time](https://www.lseg.com/en/data-analytics/asset-management-solutions/portfolio-management/backtest-your-portfolio-performance)
- **As-of screening.** Bloomberg EQS and FactSet backtest tools both support
  an as-of/backtest date; our screens should show "as of" for every number.
- **Stable identifiers.** Use CIK/CUSIP/ISIN and share-class mapping, not ticker
  text alone. Handle primary vs secondary listings and ADRs explicitly.
- **Corporate actions.** Keep raw and adjusted prices separate; apply splits on
  the effective date; define dividend adjustment.
- **Freshness and completeness flags.** Show stale data, missing fields and
  coverage % instead of silently filling blanks. Our Evidence Coverage % is a
  good example; carry it into every new panel.
- **Source click-through.** S&P highlights audit click-through to source
  documents. Our SEC filing links and report archive serve the same role.
- **Visible uncertainty.** Morningstar pairs fair value with an uncertainty
  rating and demands a bigger discount when uncertainty is higher. Our score
  has an evidence haircut; show it next to the score, not only in detail.
- **Reproducible saved screens.** Save universe, filters, columns, sort, data
  timestamp and app version. A saved screen should be a query, not just UI state.
- **Audit vs compliance.** Research screens are not pre-trade compliance or a
  restricted list. For personal use, a clear change log and dated snapshots are
  enough; team use would need roles, permissions and retention.

## 5. What Stock Genie should copy next

Prioritized for our single-page Streamlit app. All items are **context or UI**;
none changes the frozen score, rank or buy zone.

### Priority 1 — do first (small, high value)

1. **Make "why this passed or failed" the first thing on each stock view.**
   Koyfin's Check Ticker and YCharts scoring models show criterion-by-criterion
   logic. We already have `render_why_score`; move the plain summary and missing
   inputs higher, collapse raw details, and link each test to its plain meaning.
2. **Put source, as-of date and lag on every panel.** Price (last close date
   and source), SEC facts (latest filing date), FINRA short (settlement date),
   insider (latest month), 13F (report quarter + filing date + stale flag).
   Where a fund's latest 13F is more than a year old (Scion Q3 2025), say so
   beside the row, not only in a footnote.
3. **Add a field/methodology catalog.** A searchable table of every score,
   factor, ratio and data field: plain meaning, formula, units, period, source,
   update cadence, coverage and known limits. Link it from the sidebar and from
   each metric label. This is the single biggest trust feature we can build
   cheaply.
4. **Make every results table downloadable.** Scan tabs, fund overlap, holdings
   overlap, watchlist, snapshots and test inspector should each have a CSV
   download button using `_download_csv`. Today export is uneven.
5. **Add clear empty/error states with a next step.** "No matched ticker in
   13F — this can be a name-matching gap, not zero ownership. Open the fund
   filing or the methodology." Each screen should say what input it needs and
   what to try next.
6. **Add a visible "screen summary" line above each result table.** Show count,
   filters in use, sort order, data as-of date and a "clear filters" action,
   like TradingView/Koyfin screen headers.

### Priority 2 — next (medium, workflow value)

7. **Saved screens with full metadata.** Let a user save the current scan
   filters and sort order under a name, with the app version and data
   timestamp. First presets: Buy Zone, Core Quality, Low Debt, High FCF Yield,
   High ROIC, Big-Fund Overlap, Insider Buying, Short Squeeze Risk (context
   only). Store in session/JSON download; no login needed.
8. **Screen-change alerts and a reason column.** Show which names entered or
   left the buy zone, gained/lost a gate, or had a new 8-K red flag or 13F
   overlap. Our `scan_diff` and alert settings are the base; add a "what
   changed and why" table and a watchlist digest.
9. **Portfolio overlap and concentration panel for My Real Holdings.** Compare
   holdings with each other and with the scan/funds: sector concentration, top
   10 weight, overlap with 13F funds, names held by many tracked funds, and
   duplicated thesis exposure. Keep it context only.
10. **Structured watchlist workflow.** Add status (Screened, Researching,
    Watchlist, Approved, Rejected), reason, next action, review date and owner
    note. This mirrors how funds manage ideas and stops watchlists becoming a
    parking lot.
11. **Consistent company tabs and one-page visual summary.** One compact
    scorecard (Valuation, Quality, Growth, Momentum, Ownership, Risk) with a
    letter/band and a plain explanation, then detail tabs. Morningstar/Simply
    Wall St style, but built only from our existing numbers.
12. **AI briefs with citations and strict labels.** Keep Gemini filing brief
    facts-only, cached, labelled "AI text — not a score", and add a comparison
    of the last two 10-Q/10-K filings on request. Add a plain-English audit
    explainer that reads computed fields only, never invents numbers.

### Priority 3 — larger, data-gated

13. **Point-in-time ledger.** Snapshot every audit row with `as_of`,
    `filed_date`, `accession`, `source` and value. This is the seed of a real
    PIT dataset and costs no vendor fee.
14. **Licensed consensus estimates and revisions.** FMP free gives current
    context only; full history needs a licensed feed. Keep it out of the score
    until the freeze is lifted.
15. **Daily short/borrow, transcripts and options.** Useful context, but paid
    or licence-limited; do not scrape or republish restricted data.
16. **Automation and audit log.** Saved screen versions, run history, export
    log and data-version hashes; needed if the app ever serves more than one
    person or needs compliance review.

## 6. What we could not verify

- Independent comparative **accuracy** of any vendor. All quality claims are
  vendor statements or third-party summaries.
- Current official **enterprise prices** for Bloomberg, LSEG Workspace, FactSet,
  Morningstar Direct and S&P Capital IQ Pro. Figures here are reported,
  contract-derived or public-sector listings, not list prices.
- Exact **screen-level alerts and compliance/audit controls** for Bloomberg EQS,
  LSEG Workspace and Morningstar Direct. Some alert/audit details are
  plan-dependent and not documented publicly.
- **Fintel and WhaleWisdom** current pricing and feature boundaries change;
  some figures came from checkout summaries or third-party pages. Confirm on the
  vendor site.
- **Seeking Alpha** current subscription prices were not re-verified in this
  pass.
- **Bloomberg EQS** field definitions and BQL/SAPI entitlements per contract.
- Whether **TradingView mobile** supports the stock screener today (help page
  said no; mobile apps change).
- Any vendor's handling of delisted names, restatements and point-in-time
  history beyond what its documentation states.

## 7. Sources

1. Bloomberg EQS guides: <https://vodici.cek.ef.uni-lj.si/bbg-eng/comparing-securities/equity-screening>, <https://blogs.cranfield.ac.uk/library/bloomberg-eqs/>, <https://library-guides.imperial.ac.uk/bloomberg/functions>. Reported price: <https://macroplane.com/compare/bloomberg-terminal-cost>, <https://connect.neugroup.com/public/blogs/bloomberg-terminals-how-much-more-youll-pay-next-year>.
2. FactSet: <https://developer.factset.com/api-catalog/universal-screening-api>, <https://developer.factset.com/learn/workstation-users-universal-screening-api>, <https://libguides.stanford.edu/library/factset/screening-excel>, <https://download.factset.com/documents/general/FactSet_Technology_Overview.pdf>. Reported price: <https://privateequitylist.com/intelligence/bloomberg-terminal-cost>.
3. S&P Capital IQ Pro: <https://www.spglobal.com/market-intelligence/en/solutions/products/resources/sp-capital-iq-pro-office>, <https://assets.applytosupply.digitalmarketplace.service.gov.uk/g-cloud-13/documents/716762/801962122385069-service-definition-document-2022-05-18-1348.pdf>, <https://www.applytosupply.digitalmarketplace.service.gov.uk/g-cloud/services/734045997153168>. Price: <https://gloom.sh/answers/capital-iq-cost>.
4. Morningstar: <https://developer.morningstar.com/direct-web-services/documentation/direct-web-services/screener---equities/overview>, <https://www.morningstar.com/investing-terms/morningstar-rating-for-stocks>, <https://www.morningstar.com/investing-terms/uncertainty-rating>.
5. YCharts: <https://go.ycharts.com/knowledge-base/stock-screener-overview>, <https://go.ycharts.com/knowledge-base/set-alerts-in-screeners>, <https://go.ycharts.com/knowledge-base/alerts-manager-overview>, <https://get.ycharts.com/plans>, <https://go.ycharts.com/hubfs/Plans-and-Pricing.pdf>.
6. Finviz: <https://finviz.com/elite>, <https://finviz.com/knowledge-base/getting-started/plans-pricing/finviz-free-vs-elite>.
7. TradingView: <https://www.tradingview.com/support/solutions/43000718866-tradingview-stock-screener-trade-smarter-not-harder/>, <https://www.tradingview.com/support/solutions/43000718804-how-to-create-save-and-update-a-custom-screen/>, <https://www.tradingview.com/pricing/>.
8. Koyfin: <https://www.koyfin.com/features/stock-screener>, <https://www.koyfin.com/help/my-screens>, <https://www.koyfin.com/pricing-llm-info>.
9. Stock Rover: <https://www.stockrover.com/help/screener-overview>, <https://www.stockrover.com/screening-strategies>, <https://www.stockrover.com/plans/compare>.
10. Zacks: <https://screener-api.zacks.com/?scr_type=stock>, <http://www.zacksdata.com/content/research-reports>, <https://www.zacks.com/help/faq>, <https://advisortools.zacks.com/Screener>, <https://bestaistocktools.com/tools/zacks-premium>.
11. Seeking Alpha: <https://help.seekingalpha.com/premium/what-are-screeners-and-how-can-i-discover-stocks-using-them>, <https://help.seekingalpha.com/what-exclusive-stock-ratings-does-seeking-alpha-offer>, <https://help.seekingalpha.com/premium/seeking-alpha-premium-feature-list>.
12. Fintel and WhaleWisdom: <https://fintel.io/>, <https://fintel.io/institutional-ownership-data>, <https://fintel.io/sbc/us/catx>, <https://whalewisdom.com/info/features>, <http://whalewisdom.com/pricing>, <https://whalewisdom.com/info/subscription_info>.
13. Earlier context: `reports/next_steps_brainstorm.md`, `reports/ui_review.md`, `reports/compete_sources.md`, `reports/institutional_checklist.md`, `reports/get_keys.md`.
