# Forward test: frozen four-signal mix + 12% off-high (large caps)

Date: 2026-12-29. Research record only. The frozen score, buy-zone 
rule, alerts, `reports/decisions.md` and the app are unchanged.

**Status:** Too early. No horizon is finished as of 2026-12-29. First 3-month read: 2027-03-29. First 6-month read: 2027-06-29. First 12-month read: 2027-12-29.

## Rule, fixed on 2026-12-29 before any forward result

- **Universe:** S&P 500 members active on the record date (`sp500_membership.csv`)
  that are in `data/whole_market_scan.csv.gz` as a Corporation.
- **Score:** the frozen four-signal mix (book/market, gross profit/assets,
  accruals, Ohlson O; equal weight) from `tools/custom_backtest.py`.
  Each input is ranked inside the universe; a name missing any input gets
  no score and is left out. Top quintile = score rank percentile >= 0.80.
- **Dip:** Price <= 0.88 x 52W High (at least 12% below the 52-week high).
- **Picks:** top quintile AND dip, equal weight. The rule may give zero names.
- **Entry:** scan Price on the record date. **Returns:** saved daily price
  files via `score_alerts.forward_return` at 3, 6 and 12 months from the
  record date (adjusted closes, so dividends are included).
- **Benchmarks:** the equal-weight S&P 500 scored universe (all four inputs)
  and the frozen top quintile with no dip filter, same date and price method.

## Recorded cohorts

| Date | S&P 500 members | In scan | Scored | Top quintile | Picks | 3m | 6m | 12m |
| --- | ---: | ---: | ---: | ---: | ---: | --- | --- | --- |
| 2026-12-29 | 503 | 502 | 252 | 51 | 37 | 2027-03-29 | 2027-06-29 | 2027-12-29 |

## Picks recorded 2026-12-29

| Rank | Ticker | Company | Price | 52W high | Off high | Frozen score | App status |
| ---: | --- | --- | ---: | ---: | ---: | ---: | --- |
| 1 | DECK | Deckers Outdoor Corporation | $76.37 | $122.29 | 37.6% | 74.9 | Cheap, but not Core Quality |
| 2 | ADBE | Adobe Inc. | $209.30 | $356.68 | 41.3% | 73.8 | IN BUY ZONE |
| 3 | RDDT | Reddit, Inc. | $115.27 | $263.50 | 56.3% | 73.2 | Tactical (no buy zone) |
| 4 | TWLO | Twilio Inc. | $176.22 | $308.40 | 42.9% | 73.0 | Tactical (no buy zone) |
| 5 | EQT | EQT Corporation | $48.75 | $68.24 | 28.6% | 72.9 | Tactical (no buy zone) |
| 6 | GOOG | Alphabet Inc. | $289.20 | $404.47 | 28.5% | 70.4 | Near (needs 7% dip) |
| 7 | GOOGL | Alphabet Inc. | $292.91 | $408.61 | 28.3% | 70.3 | Near (needs 8% dip) |
| 8 | JKHY | Jack Henry & Associates, Inc. | $158.80 | $193.39 | 17.9% | 70.1 | Wait (19% dip still needed) |
| 9 | NOW | ServiceNow, Inc. | $80.26 | $159.50 | 49.7% | 68.9 | Cheap, but not Core Quality |
| 10 | CVS | CVS Health Corporation | $80.43 | $110.68 | 27.3% | 68.8 | Wait (risk watch) |
| 11 | PODD | Insulet Corporation | $143.90 | $299.80 | 52.0% | 68.6 | Tactical (no buy zone) |
| 12 | CRM | Salesforce, Inc. | $156.67 | $269.11 | 41.8% | 68.2 | Cheap, but not Core Quality |
| 13 | LULU | lululemon athletica inc. | $96.18 | $217.22 | 55.7% | 67.8 | Tactical (no buy zone) |
| 14 | CSGP | CoStar Group, Inc. | $32.16 | $70.57 | 54.4% | 67.4 | Tactical (no buy zone) |
| 15 | APP | Applovin Corporation | $505.65 | $732.00 | 30.9% | 67.2 | Tactical (no buy zone) |
| 16 | ALGN | Align Technology, Inc. | $147.23 | $200.44 | 26.5% | 66.4 | Cheap, but not Core Quality |
| 17 | MU | Micron Technology, Inc. | $760.19 | $1,255.00 | 39.4% | 66.0 | Cheap, but not Core Quality |
| 18 | INCY | Incyte Corporation | $114.94 | $132.60 | 13.3% | 65.9 | Tactical (no buy zone) |
| 19 | DDOG | Datadog, Inc. | $196.83 | $300.68 | 34.5% | 65.4 | Tactical (no buy zone) |
| 20 | ALB | Albemarle Corporation | $82.71 | $221.00 | 62.6% | 65.0 | Cheap, but not Core Quality |
| 21 | FSLR | First Solar, Inc. | $149.78 | $320.95 | 53.3% | 64.9 | Cheap, but not Core Quality |
| 22 | BSX | Boston Scientific Corporation | $47.05 | $100.90 | 53.4% | 64.7 | Tactical (no buy zone) |
| 23 | VEEV | Veeva Systems Inc. | $274.38 | $325.99 | 15.8% | 64.4 | Tactical (no buy zone) |
| 24 | KHC | The Kraft Heinz Company | $24.57 | $28.09 | 12.5% | 64.2 | Tactical (no buy zone) |
| 25 | ACN | Accenture plc | $225.76 | $291.09 | 22.4% | 64.1 | IN BUY ZONE |
| 26 | MSFT | Microsoft Corporation | $466.63 | $559.15 | 16.5% | 63.8 | Wait (32% dip still needed) |
| 27 | XYZ | Block, Inc. | $74.35 | $89.39 | 16.8% | 62.8 | Tactical (no buy zone) |
| 28 | SNDK | Sandisk Corporation | $87.46 | $294.30 | 70.3% | 62.1 | Cheap, but not Core Quality |
| 29 | ADM | Archer-Daniels-Midland Company | $61.89 | $88.75 | 30.3% | 61.8 | Tactical (no buy zone) |
| 30 | APTV | Aptiv PLC | $37.58 | $88.93 | 57.7% | 61.6 | Cheap, but not Core Quality |
| 31 | RMD | ResMed Inc. | $243.21 | $277.67 | 12.4% | 61.5 | Tactical (no buy zone) |
| 32 | BMY | Bristol-Myers Squibb Company | $56.53 | $68.64 | 17.6% | 61.5 | Near (needs 3% dip) |
| 33 | HRL | Hormel Foods Corporation | $18.73 | $26.60 | 29.6% | 61.5 | Tactical (no buy zone) |
| 34 | ON | ON Semiconductor Corporation | $68.99 | $134.92 | 48.9% | 61.4 | Cheap, but not Core Quality |
| 35 | ELV | Elevance Health, Inc. | $387.53 | $450.69 | 14.0% | 61.2 | Cheap, but not Core Quality |
| 36 | UNH | UnitedHealth Group Incorporated | $350.35 | $461.62 | 24.1% | 61.0 | IN BUY ZONE |
| 37 | IP | International Paper Company | $30.10 | $50.25 | 40.1% | 60.6 | Cheap, but not Core Quality |

Benchmark members on this date: frozen top quintile **51** names; scored S&P 500 universe **252** names. They are saved in `data/buyzone_forward_benchmarks.csv`.

## Results

### 3 months

| Date | Picks finished | Pick return | S&P 500 scored | Excess vs universe | Frozen top excess | Picks beating universe |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 2026-12-29 | too early (opens 2027-03-29) | - | - | - | - | - |

### 6 months

| Date | Picks finished | Pick return | S&P 500 scored | Excess vs universe | Frozen top excess | Picks beating universe |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 2026-12-29 | too early (opens 2027-06-29) | - | - | - | - | - |

### 12 months

| Date | Picks finished | Pick return | S&P 500 scored | Excess vs universe | Frozen top excess | Picks beating universe |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 2026-12-29 | too early (opens 2027-12-29) | - | - | - | - | - |

## Verdict and pass bar

**12-month verdict: too early.** 0 of 6 needed finished 12-month cohorts. No verdict yet.

Fixed on 2026-12-29, before any result. The rule is **promising** only when all of these hold at 12 months among finished cohorts:

- at least 6 finished dated cohorts, each with at least 5 priced picks;
- mean 12-month excess vs the equal-weight scored S&P 500 universe is positive;
- mean excess is positive in the first half and the second half of finished cohorts;
- no finished cohort is worse than -15 points;
- at least half of the priced picks beat the equal-weight scored S&P 500 universe.

Otherwise the forward test fails the rule. A pass makes the rule a candidate only; it does not change the app or the frozen rule. The test is before trading costs and taxes. Overlapping monthly cohorts are correlated, so a pass with only the minimum number of cohorts is weak evidence.

## Price files and limits

- Saved daily price files for the latest picks end on: 2026-12-11: 9, 2026-12-23: 28.
- Picks whose last saved close is more than 15 days before the record date stay blank until prices refresh: RDDT, TWLO, EQT, APP, DDOG, FSLR, VEEV, XYZ, SNDK.

- The test starts with the scan snapshot saved on the record date; later cohorts use later scans. It is not point-in-time for restated fundamentals.
- The selection universe is S&P 500 membership, not the app's Cap Tier field; a few S&P 500 names can be tagged Mid-Cap by market cap in the app scan.
- A pick that stops trading gets no later price and is left blank, which can flatter the average. Returns are before costs and taxes.
- The test is research only. It does not feed the 16-test score, the frozen buy-zone rule or the app.

## Files

- `tools/buyzone_forward_test.py` - record and score the test.
- `data/buyzone_forward_cohorts.csv` - one row per dated cohort.
- `data/buyzone_forward_log.csv` - picks per dated cohort.
- `data/buyzone_forward_benchmarks.csv` - benchmark members per dated cohort.
- `reports/buyzone_research/buyzone_forward_test.md` - this report.
