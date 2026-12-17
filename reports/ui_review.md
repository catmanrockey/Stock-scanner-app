# User-interface review

Checked 2026-12-17 against public descriptions of several stock research
platforms. The goal is plain language and a clear first step, not new scoring
rules. No frozen test, weight, score, rank or buy-zone rule changed.

## What other platforms do

| Platform | Pattern that helps a new user | Source |
|---|---|---|
| Stock Rover | Left-side Start menu and dataset tree; saved views for tables; layout selector for table, chart or insight | [Layout](https://www.stockrover.com/help/introduction/stock-rover-layout/) |
| Finviz | Stock page header shows ticker, company, sector, country and latest price together; separate tabs hold chart, financials, filings and compare | [Stock page overview](https://finviz.com/knowledge-base/market-data-research/stock-research/stock-page-overview) |
| Simply Wall St | One visual summary of five criteria gives a quick read before detail | [How the Snowflake works](https://support.simplywall.st/hc/en-us/articles/360001740916) |
| TradingView | A standard screener table with filters that can be hidden; saved screens and CSV export | [Screeners walkthrough](https://www.tradingview.com/support/solutions/43000718885-tradingview-screeners-walkthrough/) |
| Morningstar | Quote page puts important information first and uses Summary then detail tabs; exposure to a stock is shown near the top | [Quote page updates](https://www.morningstar.com/insights/2023/10/26/new-enhancements-to-stock-quote-pages) |
| Robinhood | Strong visual hierarchy and short in-app lessons; dashboard widgets for the user's main tasks | [Learn work](https://www.jonhowell.com/work/robinhood-learn), [Dashboard](https://robinhood.com/us/en/support/articles/new-rh-app-experience) |
| Yahoo Finance | First-time watchlist wizard and a watchlist as the core habit | [Usability research](https://ixd.prattsi.org/2019/11/integrating-usability-research-at-yahoo-finance) |
| Vanguard / NN/g | Progressive disclosure: common tasks first, secondary detail behind a tap | [Vanguard mobile app](https://www.nngroup.com/articles/vanguard-mobile-app) |
| Investing-app design study | Expose risk and help users see what they could gain or lose | [ACM study](https://dl.acm.org/doi/fullHtml/10.1145/3461778.3462008) |

## What changed in Stock Genie

- Added a **Start here** card at the top with three paths: check one stock,
  find names to review, and test an idea.
- Added a collapsed 60-second guide with four key words and a "where to find
  things" table that matches the visible tab names.
- Moved **Today at a glance**, **Check one stock** and the glossary above the
  whole-market search and backtest panels, so simple tasks come first.
- Renamed vague headings and tabs: "Whole Market Scan" became "Search the whole
  market", the single-stock lookup became "Check one stock — full 16-test
  audit", and "The Whole Record" became "Track record & proof".
- Replaced "Ready to Buy" on the buy-zone metric with "Passed all buy rules".
  Added short help text to main metrics and clarified that a buy zone is not a
  promise of profit.
- Rebuilt the top of the Investor methods tab with counts for methods, numeric
  screens and stocks in the scan, "stocks with data" wording and clearer
  section names.

## Limits

The review is based on public documentation and product descriptions, not a
live usability test with users. The app keeps its compact phone layout. No
chart library or third-party analytics was added.
