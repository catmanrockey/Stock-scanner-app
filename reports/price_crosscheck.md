# Price cross-check against the free S&P 500 dataset

Source: `github.com/Johnbrick123/sp500-data`, snapshot 2026-12. It holds
daily bars for every S&P 500 member since 1968 and publishes its own
verification report.

## Files filled

Tickers with no price file before this run: 0.


## Days compared: 2,919,253 over 732 tickers

A day counts as off when the two daily returns differ by more than 2%. The price level is not compared, because one series is dividend-adjusted and the other is not.

- Tickers where more than 1% of days are off: **2**
- Share of tickers: **0.3%**
- Median share of off days across tickers: **0.00%**

| Ticker | Days | Share of days off | Worst one-day gap | Day |
|---|---|---|---|---|
| TEN | 4043 | 48.5% | 42.4% | 2008-10-28 |
| DD | 4252 | 4.0% | 9.5% | 2010-08-03 |
| MDR | 8883 | 1.0% | 96.1% | 2010-08-02 |
| UIS | 11555 | 0.5% | 15.1% | 1990-06-18 |
| PCH | 8159 | 0.3% | 4.8% | 1996-03-07 |
| AKS | 2564 | 0.2% | 4.0% | 2010-05-12 |
| DNR | 2659 | 0.2% | 9.6% | 2014-10-30 |
| LM | 2662 | 0.2% | 3.9% | 2014-10-29 |
| QEP | 2705 | 0.1% | 3.7% | 2011-10-27 |
| WRK | 693 | 0.1% | 10.5% | 2016-05-16 |
| CHK | 2796 | 0.1% | 10.0% | 2017-08-02 |
| NBR | 4252 | 0.1% | 7.4% | 2014-10-30 |
| CNX | 4252 | 0.1% | 16.7% | 2017-11-29 |
| ATI | 4252 | 0.1% | 10.1% | 2014-07-07 |
| FHN | 4252 | 0.1% | 8.1% | 2010-12-08 |

A large one-day gap on one date is usually a split or a dividend handled on a different day by the two sources, not a wrong price. A high share of off days is the serious case.

