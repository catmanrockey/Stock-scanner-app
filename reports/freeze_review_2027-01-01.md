# Freeze review — 2027-01-01

Short answer: **keep the freeze for now; do not unfreeze the frozen method.**
You can still fix data and display problems and update the app safely while the
freeze stays on. Use the separate shadow track in `reports/candidate_track.md`
for any new rule you want to collect forward data on. Unfreezing now would not
give honest new evidence, because it would re-use the same 2010–2025 panel.

## What we have on the frozen method

Frozen on 2026-12-13 (19 days ago). Method: App four-signal mix — book/market,
gross profit/assets, accruals and Ohlson O, equal weight, hold the best fifth
one year, rebalance in June.

| Item | Current reading | Plain reading |
|---|---|---|
| Large-cap spread | **+2.1 points a year**, beat the average member in **7 of 16 years** | A small positive edge, not a strong one |
| Mid-cap spread | **-0.8 points a year** | Did not work in mid-caps |
| After six robustness tests | **2 of 6 pass**; chance it is luck **p = 0.80** | Most tests fail; high chance of luck |
| Weekly/forward record | **11 buy alerts, 3 sell alerts over 4 scan days; 0 finished horizons** | Too early to say anything |
| Forward bar (fixed in advance) | 30 finished buy alerts at 12 months, average spread above zero, at least 55% beat the scan | Not close yet: 0 of 30 finished |
| Point-in-time check | 2,153 company-years; **2.2%** of figures changed later | Good enough to run, not a true point-in-time feed |
| Panel coverage | 6,772 company-years across 663 names (85% of member-years) | Workable, with visible gaps |
| Methods tried | 3,325 | Many chances to find a lucky rule |
| Lift condition (from `reports/decisions.md`) | None met | Freeze stays on by its own rule |

What the checks say in detail (from `reports/record.md`):

- Alpha test passes by a thin margin: +8.3% a year, t = 2.28, p = 0.049.
- Survivorship test passes.
- Bootstrap fails (86% of random runs are as good or better).
- Walk-forward fails (0 of 2).
- Deflated Sharpe fails (0.58 against a 0.78 bar).
- Sector test is partial, not a pass.

## Does it show promise?

**A little, not enough to act on.** The large-cap spread is positive and the
alpha test passes, but the edge is modest, absent in mid-caps, and fails most
robustness checks. With 3,325 methods tried, finding a result this good by luck
is not surprising (p = 0.80 after the six tests). The forward record has 0
finished results, so it has not added evidence yet.

The one real way to get new evidence is time on the forward record or a true
point-in-time fundamentals feed. Unfreezing and re-testing on the same
2010–2025 panel would just add more chances to find a lucky backtest.

## Should you unfreeze now?

**No, not now.** Keep the freeze running while we do safe work:

1. **Keep collecting the frozen forward record.** Weekly Monday scans are
   already running. First 12-month results can appear around Dec 2027; two full
   years around Dec 2028. The app now shows a progress bar and countdown
   (0 of 30 finished buy alerts at 12 months).
2. **Fix and improve everything that does not change the frozen rule.** Done on
   2027-01-01: clearer data gaps, forward progress, analyst rating-change
   context, Gemini plain-word screen builder, watchlist saved-data check, chart
   reference lines, DCF bull/base/bear + sensitivity, cited filing comparison,
   and easier watchlist/holdings/method-sheet CSV exports. These are display,
   data-quality and context only; they do not change scores, ranks, buckets,
   buy zone, alert rules or the frozen record.
3. **Collect new ideas separately.** Use `tools/candidate_track.py` and
   `reports/candidate_track.md` to log a candidate rule from each new saved scan
   into `data/candidate_forward_log.csv`. Write the rule and its bar down before
   looking at results. The frozen record stays untouched as a control.
4. **Only lift the freeze if** a lift condition is met, or you decide to replace
   the method on purpose. If you replace it, start a new freeze with its own
   written bar and a new forward record, and keep the old frozen record running
   beside it as a control so you can compare the two honestly.

## What stays undone because the data is not there

These gaps are shown in the app and reports; they are not filled with guesses:

- Saved panel covers 85% of member-years (6,772 of 7,923); PEG is filled for
  about half the panel.
- 71 missing tickers include 33 secondary lines for a CIK already in the scan
  and 21 OTC/foreign operating names; most are not usable for the 16-test audit.
- Price sources differ after spin-offs or special dividends for a few names
  (DHR, XRX, DELL, CSCO, XEC, WPX); both sources stay visible.
- A true point-in-time fundamentals feed is still missing. That remains a lift
  condition, not a display fix.
