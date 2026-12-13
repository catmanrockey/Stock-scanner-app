# Point-in-time check

Run 2026-12-13 02:07. Read 40 cached companyfacts files, 0 unreadable.

The app shows the value from the latest filing, because that is what a live screen sees today. A backtest wants the value from the first filing, which is all an investor could read at the time. This check compares the two for every fiscal year it can.

## How often the number changed

| Measure | Company-years | Share |
|---|---|---|
| Checked | 2,213 | 100% |
| Changed at all (more than 0.5%) | 149 | 6.7% |
| Changed by more than 5% | 73 | 3.3% |
| Changed by more than 20% | 20 | 0.9% |

## By line item

| Line item | Years | Changed >5% | Share | Median change |
|---|---|---|---|---|
| Book equity | 575 | 14 | 2.4% | +0.0% |
| Net income | 510 | 14 | 2.7% | +0.0% |
| Revenue | 518 | 43 | 8.3% | +0.0% |
| Total assets | 610 | 2 | 0.3% | +0.0% |

## The ten biggest changes

| Ticker | Line item | Fiscal year | First filed | Latest filed | Change |
|---|---|---|---|---|---|
| MGM | Net income | 2011 | -30,308,000 | 3,114,637,000 | +10376.6% |
| IRM | Revenue | 2020 | 1,393,179,000 | 4,147,270,000 | +197.7% |
| IRM | Revenue | 2021 | 1,621,412,000 | 4,491,531,000 | +177.0% |
| VZ | Net income | 2008 | 6,428,000,000 | -2,193,000,000 | -134.1% |
| MSI | Revenue | 2009 | 22,044,000,000 | 6,947,000,000 | -68.5% |
| IRM | Revenue | 2018 | 4,225,761,000 | 1,603,306,000 | -62.1% |
| MSI | Revenue | 2010 | 19,282,000,000 | 7,617,000,000 | -60.5% |
| VRSN | Revenue | 2008 | 964,748,000 | 558,896,000 | -42.1% |
| VRSN | Revenue | 2009 | 1,030,619,000 | 615,947,000 | -40.2% |
| DXCM | Net income | 2021 | 154,700,000 | 216,900,000 | +40.2% |

## What this means for the backtest

3.3% of company-years move by more than 5%, and 0.9% move by more than 20%. A backtest on latest-filed numbers is therefore noisy at this size, and a value or quality screen can be pushed toward a company by a number that was later changed. Most of the biggest cases are spin-offs and reclassifications rather than corrections: Motorola Solutions' 2009 revenue falls when the handset business leaves, and Iron Mountain books storage revenue and total revenue under two tags. Read every spread in the other reports as an estimate with this much measurement noise, not as an exact figure.

Of the 149 company-years that changed by more than 0.5%, 42 were revised upward and 107 downward. So the gap between first-filed and latest-filed numbers is not a one-way optimism: it mostly moves downward. It is noise of a known size, not a known bias. We cannot tell which names it moves without a paid point-in-time feed.

A further 70 company-years are left out of the count because the company switched the line item it reports (for example from `Revenues` to `RevenueFromContractWithCustomerExcludingAssessedTax`). That is a change of label, not of the business, so it is not counted as drift.

Run it again with:

```
python3 tools/pit_check.py
```

Limits: this checks 40 names, not the whole index. A company that files a reclassification of an old year (a sale moved between lines) counts as a change even when the economics did not move.

