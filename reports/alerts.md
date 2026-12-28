# Alert scorecard

Run 2026-12-28 23:25. Sources: 1629 scored rows on 4 day(s) (2026-12-12 to 2026-12-28), 11 buy alerts, 3 sell alerts.

A buy alert is `IN BUY ZONE` in `Core Quality` after the shared quality, risk and price guard with archived scan evidence. Older raw `IN BUY ZONE` rows that fail the current guard are excluded. The spread is the alert's return minus the equal-weight average of every name scored that day, so a rising market does not flatter it. A sell alert is good when the spread is negative.

## Result

No horizon has finished yet. A 3-month result needs a scan that is at least 3 months old, and the log starts on 2026-12-12. The scorecard fills in as scans run: a scan adds a row per name, and this script needs no network.


## The bar, written before the answers arrive

Fixed on 2026-12-13, before any horizon had finished. It does not move.

- At least 30 finished buy alerts at 12 months.
- The average spread at 12 months is above zero.
- At least 55% of those alerts beat the average name in the same scan.

Read it this way:
- **Passed** when all three hold.
- **Failed** when the average spread is zero or below, or fewer than 45% beat the scan.
- **Draw** in between. A draw means more waiting, not a new search.

The 3-month and 6-month numbers are shown for information. They are not the test.

**Current verdict: Too early. The bar needs 30 finished buy alerts at 12 months; there are 0. No verdict yet.**

## What this shows

- Buy alerts at 3, 6 and 12 months — 3m: too few finished signals (0); 6m: too few finished signals (0); 12m: too few finished signals (0).
- Sell alerts at 3, 6 and 12 months — 3m: too few finished signals (0); 6m: too few finished signals (0); 12m: too few finished signals (0).

How to read the numbers:

- A horizon is 3, 6 or 12 calendar months after the scan date, not 30, 60 or 360 trading days.
- A horizon under 10 finished signals is not reported as a number. Spreads use the saved price files and skip a name when its start or end price is more than 15 days from the date asked for.
- The benchmark is the names scanned that day, not the S&P 500 index. The scan runs in three parts a day, so a day holds all three parts.
- One alert counts once per name per day.

