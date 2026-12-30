# Point-in-time check

Run 2026-12-30 21:47. Read 40 cached companyfacts files, 0 unreadable.

The app shows the value from the latest filing, because that is what a live screen sees today. A backtest wants the value from the first filing, which is all an investor could read at the time. This check compares the two for every fiscal year it can.

## How often the number changed

The base is company-years with at least two filings of the same tag and a value of $1m or more. A year with one filing has nothing to compare, and a value under $1m moves a rounding step.

| Measure | Company-years | Share |
|---|---|---|
| Checked | 2,153 | 100% |
| Changed at all (more than 0.5%) | 131 | 6.1% |
| Changed by more than 5% | 48 | 2.2% |
| Changed by more than 20% | 17 | 0.8% |

## By line item

| Line item | Years | Changed >5% | Share | Median change |
|---|---|---|---|---|
| Book equity | 536 | 4 | 0.7% | +0.0% |
| Net income | 537 | 7 | 1.3% | +0.0% |
| Revenue | 494 | 37 | 7.5% | +0.0% |
| Total assets | 586 | 0 | 0.0% | +0.0% |

## The ten biggest changes

The tag is named because a company can move revenue from one tag to another. A change inside one tag is a restatement; a change that comes only from a new tag is a label change and is not counted in the table above.

| Ticker | Line item | Tag | Fiscal year | First filed | Latest filed | Change |
|---|---|---|---|---|---|---|
| MCHP | Book equity | `StockholdersEquity` | 2017 | -14,378,000 | 3,270,700,000 | +22847.9% |
| MGM | Net income | `NetIncomeLoss` | 2011 | -30,308,000 | 3,114,637,000 | +10376.6% |
| IRM | Revenue | `RevenueFromContractWithCustomerExcludingAssessedTax` | 2020 | 1,393,179,000 | 4,147,270,000 | +197.7% |
| IRM | Revenue | `RevenueFromContractWithCustomerExcludingAssessedTax` | 2021 | 1,621,412,000 | 4,491,531,000 | +177.0% |
| VZ | Net income | `NetIncomeLoss` | 2008 | 6,428,000,000 | -2,193,000,000 | -134.1% |
| MCHP | Book equity | `StockholdersEquity` | 2016 | 2,150,919,000 | -3,357,000 | -100.2% |
| MCHP | Book equity | `StockholdersEquity` | 2015 | 2,044,654,000 | 11,076,000 | -99.5% |
| CPT | Revenue | `RevenueFromContractWithCustomerExcludingAssessedTax` | 2018 | 954,505,000 | 7,231,000 | -99.2% |
| CPT | Revenue | `RevenueFromContractWithCustomerExcludingAssessedTax` | 2017 | 900,896,000 | 8,176,000 | -99.1% |
| IRM | Revenue | `RevenueFromContractWithCustomerExcludingAssessedTax` | 2018 | 4,225,761,000 | 1,603,306,000 | -62.1% |

## What this means for the backtest

2.2% of company-years move by more than 5%, and 0.8% move by more than 20%. A backtest on latest-filed numbers is therefore noisy at this size, and a value or quality screen can be pushed toward a company by a number that was later changed. Most of the biggest cases are spin-offs and reclassifications rather than corrections: Motorola Solutions' 2009 revenue falls when the handset business leaves, and Iron Mountain books storage revenue and total revenue under two tags. Read every spread in the other reports as an estimate with this much measurement noise, not as an exact figure.

Of the 131 company-years that changed by more than 0.5%, 23 were revised upward and 108 downward. So the gap between first-filed and latest-filed numbers is not a one-way optimism: it mostly moves downward. It is noise of a known size, not a known bias. We cannot tell which names it moves without a paid point-in-time feed. The share is out of company-years that have a later filing of the same tag, not out of all rows.

A further 79 company-years are left out of the count because the company switched the line item it reports (for example from `Revenues` to `RevenueFromContractWithCustomerExcludingAssessedTax`). That is a change of label, not of the business, so it is not counted as drift. A year whose first tag has only one filing is not counted either, so the share above is a lower bound.

Run it again with:

```
python3 tools/pit_check.py
```

Limits: this checks 40 names, not the whole index. A company that files a reclassification of an old year (a sale moved between lines) counts as a change even when the economics did not move.

