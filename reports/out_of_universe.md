# Test on a universe we did not use to find the method

> **Snapshot, written 2026-12-13.** Every number below comes from the panels of
> that day: the S&P 500 frames panel (518 names) and a MidCap 400 build of 2,572
> rows and 428 names. Both panels have since been rebuilt, and the mid-cap
> market cap was wrong by the split factor until 2026-12-14, so read the table
> as the first cross-universe test, not as the current one. Current three-universe
> numbers, on today's panels: `reports/cross_universe.md`.

The S&P 500 panel is the one the methods were found on. A method found there can
be a coincidence of those names. So we built a second panel from the S&P MidCap
400, rebuilt from the dated change log on Wikipedia (2012-2025, 2,572 rows,
428 names). 102 of 518 large-cap names appear in both panels, so the sample
is close to independent, not fully independent.

Same test in both: best fifth held one year, equal weight, 10 basis points a side.

| Method | S&P 500 | MidCap 400 | Holds up |
|---|---|---|---|
| Shareholder yield | +2.7 (11/16) | +3.7 (8/14) | **yes** |
| Shareholder yield + low share issuance | +1.4 (9/15) | +4.1 (9/14) | **yes** |
| Free cash flow/assets + gross margin | +1.3 (11/16) | +3.5 (8/14) | **yes** |
| Book/market + shareholder yield + low share issuance | +0.6 (8/15) | +3.9 (8/14) | weak yes |
| App four-signal mix | +4.3 (11/16) | +0.2 (8/14) | no |
| Fama-French value (book/market) | +3.5 (11/16) | +0.6 (7/14) | no |
| Piotroski + shareholder yield + low PEG | +4.4 (12/15) | +1.4 (6/14) | no |
| Magic Formula | +1.6 (8/16) | -2.6 (7/14) | no |
| App six-signal mix | +1.0 (7/16) | -2.7 (4/14) | no |

## What this means

1. **The best S&P 500 methods did not carry over.** The four-signal mix fell from
   +4.3 to +0.2 points; the Piotroski trio from +4.4 to +1.4. A method that only
   works in the sample it was found in is a fitted result.
2. **One theme did carry over: what the company does with its cash.** Shareholder
   yield (dividends plus buybacks) is positive in both panels, and adding low
   share issuance makes it stronger in mid-caps. This matches the published
   work on share issuance, and it is the only family that survived the move.
3. **The app's six-signal mix is the weakest of all** in the new panel. It is
   already stated in the app as a ranking aid with no proven edge. This is a
   second independent reason.

## Limits of this test

- 14 years and 428 names. The panel holds 2,572 of the 5,821 MidCap 400
  member-years; the rest were skipped for a missing price file or a missing CIK.
  215 of the 988 rows in `data/sp400_membership.csv` carry no CIK, so those
  names are dropped before any data test. 49 names in the S&P 500 list have no
  price file at all, most of them delisted. Other names have no file under their own ticker only
  because the ticker changed (COG is now CTRA, GPS is now GAP, HFC is now DINO);
  those changes are mapped in `data/ticker_changes.csv`, so their history no
  longer breaks at the rename.
- Ticker spellings with a dash (MOG-A) are normalised before the price fetch, so
  a share class no longer drops out silently.
- The mid-cap panel starts in 2012 because the dated change log does.
- No method here reaches a corrected p below 0.05 in either panel.

## The next step, now run

Run both panels as one test: pick the method on the S&P 500 years up to 2017,
then check it on mid-caps for 2018-2025, and the reverse. That test is now in
`reports/joint_test.md`. The rank correlation between the training spread and
the test spread is **+0.06** one way and **-0.23** the other: near zero, and
slightly negative in reverse. Of the ten best methods on the S&P 500, 4 stayed
positive on mid-caps; of the ten best on mid-caps, 1 stayed positive on the
S&P 500. A method chosen on one panel does not carry over to the other, which is
the same answer as the table above.

The honest next step is not another search on this data. It is one of two
things: point-in-time fundamentals, which needs a paid source, or two years of
forward record on the frozen mix, which needs real alerts to come in.
