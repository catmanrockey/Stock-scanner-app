# Test on a universe we did not use to find the method

The S&P 500 panel is the one the methods were found on. A method found there can
be a coincidence of those names. So we built a second panel from the S&P MidCap
400, rebuilt from the dated change log on Wikipedia (2012-2025, 2,553 rows,
421 names). Only 88 tickers appear in both panels, so this is close to a clean
independent sample.

Same test in both: best fifth held one year, equal weight, 10 basis points a side.

| Method | S&P 500 | MidCap 400 | Holds up |
|---|---|---|---|
| Shareholder yield | +2.8 (11/16) | +3.8 (8/14) | **yes** |
| Shareholder yield + low share issuance | +1.3 (—) | +4.1 (9/14) | **yes** |
| Free cash flow/assets + gross margin | +1.5 (—) | +3.8 (9/14) | **yes** |
| Book/market + shareholder yield + low share issuance | +0.6 (—) | +3.8 (—) | weak yes |
| App four-signal mix | +4.5 (10/16) | +0.9 (8/14) | no |
| Fama-French value (book/market) | +3.2 (10/16) | +0.9 (6/14) | no |
| Piotroski + shareholder yield + low PEG | +4.7 (12/15) | +1.3 (6/14) | no |
| Magic Formula | +1.7 (8/16) | -2.1 (7/14) | no |
| App six-signal mix | 0.0 (7/16) | -2.8 (4/14) | no |

## What this means

1. **The best S&P 500 methods did not carry over.** The four-signal mix fell from
   +4.5 to +0.9 points; the Piotroski trio from +4.7 to +1.3. A method that only
   works in the sample it was found in is a fitted result.
2. **One theme did carry over: what the company does with its cash.** Shareholder
   yield (dividends plus buybacks) is positive in both panels, and adding low
   share issuance makes it stronger in mid-caps. This matches the published
   work on share issuance, and it is the only family that survived the move.
3. **The app's six-signal mix is the weakest of all** in the new panel. It is
   already stated in the app as a ranking aid with no proven edge. This is a
   second independent reason.

## Limits of this test

- 14 years, 421 names, and 3,289 company-years were skipped for a missing price
  file or a missing CIK. 214 of 994 mid-cap rows never got a CIK because the SEC
  file no longer lists a company that stopped filing.
- 234 tickers returned no price data at all. Those are mostly long-delisted
  names, and their absence flatters both panels the same way.
- No method here reaches a corrected p below 0.05 in either panel.

## Next step that would settle it

Run both panels as one test: pick the method on the S&P 500 years up to 2017,
then check it on mid-caps for 2018-2025. If it holds in that pairing, it is worth
trading. That is the test to do next, not another search.
