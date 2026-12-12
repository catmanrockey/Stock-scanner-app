# Alert scorecard

Run 2026-12-12 22:21. Sources: 519 scored rows on 1 day(s) (2026-12-12 to 2026-12-12), 58 buy alerts, 2 sell alerts.

A buy alert is `IN BUY ZONE` in `Core Quality`. The spread is the alert's return minus the equal-weight average of every name scored that day, so a rising market does not flatter it. A sell alert is good when the spread is negative.

## Result

No horizon has finished yet. A 3-month result needs a scan that is at least 3 months old, and the log starts on 2026-12-12. The scorecard will fill in on its own: the weekday scan adds a row per name each day, and this script needs no network.


## What this shows

- Buy alerts at 3, 6 and 12 months — 3m: too few finished signals (0); 6m: too few finished signals (0); 12m: too few finished signals (0).
- Sell alerts at 3, 6 and 12 months — 3m: too few finished signals (0); 6m: too few finished signals (0); 12m: too few finished signals (0).

A horizon under 10 finished signals is not reported as a number. Spreads use the saved price files and skip a name when its start or end price is more than 15 days from the date asked for.

