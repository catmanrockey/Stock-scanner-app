# Tavily budget and reset plan

Written 2026-12-15 by the `tools/tavily_budget.py` work. No Tavily request was
made while writing this page: there is no key in this workspace.

## What Tavily's own pages say (checked 2026-12-15)

| Fact | Value | Source |
| --- | --- | --- |
| Free plan ("Researcher") | **1,000 API credits a month**, no credit card | [pricing](https://www.tavily.com/pricing), [credits docs](https://docs.tavily.com/documentation/api-credits) |
| Basic search cost | **1 credit** a request | [credits docs](https://docs.tavily.com/documentation/api-credits) |
| Advanced search cost | 2 credits a request | [credits docs](https://docs.tavily.com/documentation/api-credits) |
| Reset rule | Credits reset **on the first day of each month**, whatever the billing date | [FAQ](https://docs.tavily.com/faq/faq), [Help Center](https://help.tavily.com/articles/3116968635-when-do-my-monthly-api-credits-reset) |
| Free plan runs out | Requests stop until the reset or an upgrade; no surprise charge | [Help Center billing](https://help.tavily.com/articles/8298987937-billing-credits-usage-limits) |
| "Limit spent" reply | **HTTP 432** "Plan Limit Exceeded"; 433 is the pay-as-you-go limit; 429 is a rate limit | [Help Center error codes](https://help.tavily.com/articles/8645538886-understanding-http-errors) |

Tavily does **not** state a timezone for the reset. This plan treats the reset as
00:00 UTC on the first day of the month. If Tavily resets on another clock, the
app could resume a few hours early or late. Change one constant in the tool if
that ever matters.

## What the app does today

`android_scanner_app.py`, `tavily_research_missing_data()`:

- Tavily runs only for one single-stock lookup and only when `TAVILY_API_KEY` is set.
- It makes at most **two basic searches** a lookup: first on three finance sites,
  then, only if the first search gave fewer usable results, one open search.
  At 1 credit a basic search, that is at most **2 credits** a lookup.
- Answers are cached 24 hours in `cache/tavily_<hash>.json`, keyed by ticker,
  query and the domain list. A cache hit makes no request and spends no credit.
- The reply's `usage.credits` value is summed into `credits`, and the page shows
  "Tavily reported N credit(s) used." Nothing counted those credits across
  lookups or months, so the app could not tell when the free allowance was gone.

## The guard: `tools/tavily_budget.py`

- `MONTHLY_CAP = 950`: the free 1,000 credits minus a **50-credit reserve**. The
  count lives on the app's own disk. A hosted reboot can clear it, and another
  tool using the same key is invisible here. The reserve leaves room for those
  gaps.
- `FREE_MONTHLY_CREDITS = 1000`, `RESERVE_CREDITS = 50`.
- `RESET_TIMEZONE = UTC`: the reset day is the first day of the next month in
  that timezone.
- `EXHAUSTED_STATUS_CODES = (432, 433)`.
- A month starts open with no manual step: the month key (`YYYY-MM`) changes on
  the first day, so the new month reads 0 used and `can_spend()` allows requests
  again, as soon as Tavily allows them.
- The count file is `data/tavily_usage.json`:

  ```json
  {"months": {"2026-12": {"used": 2, "updated_utc": "2026-12-15T05:00:00Z"}}}
  ```

  A missing or damaged file reads as empty and never crashes a lookup. No
  read-only call writes the file. Only a credit number Tavily reported is ever
  added; nothing is estimated into the file.
- `TAVILY_MONTHLY_CAP` in the environment can set a different cap (for example
  a smaller cap for a test month).

### Functions

| Call | What it does |
| --- | --- |
| `month_key(when=None)` | `'YYYY-MM'` for a date, datetime, ISO string or now (UTC) |
| `reset_date(when=None)` | ISO date of the next allowance: first day of next month |
| `load(path=None)` | the usage dict; bad entries skipped, never guessed |
| `used(month=None, path=None)` | credits recorded for a month (default this month) |
| `remaining(cap=None, month=None, path=None)` | credits left, never below 0 |
| `can_spend(estimate=1, cap=None, month=None, path=None)` | True when the month has room for that many credits |
| `record(credits, month=None, path=None, cap=None)` | add Tavily-reported credits; refuses negative, missing, NaN or bool values; returns `{month, used, cap, remaining}` |
| `mark_exhausted(month=None, path=None, cap=None)` | call on HTTP 432/433: fills the month to the cap so no more requests go out until the month changes |
| `status_line(cap=None, when=None, path=None)` | one plain sentence: used, left, reset date |

CLI: `python3 tools/tavily_budget.py --status` prints the status line;
`--check` runs hand-worked cases in a temporary folder.

## How to wire it into the app (not done yet)

The app file is owned by another worker. These are the exact spots in
`tavily_research_missing_data()` and `_tavily_request()`:

1. **Cached answers first.** Keep the 24-hour cache check first. A cached answer
   makes no request and needs no budget check.
2. **Before each request.** Get the helper with `tb = _helper("tavily_budget")`
   (wrap the calls in `try/except` so a bad count file never breaks a lookup).
   Inside the `for include_domains in (...)` loop, before `_tavily_request(...)`:

   ```python
   if tb is not None:
       try:
           if not tb.can_spend(1):
               return {"ok": False, "cached": False, "results": [],
                       "message": "Tavily credits are used up for this month. " + tb.status_line()}
       except Exception as exc:
           _swallow("tavily_budget", exc)
   ```

   `can_spend(1)` checks the one credit a basic search costs. Check it again
   before the second (open) search, because the first search may have spent the
   last credit.
3. **After each reply.** Take the reported credits for that request and record
   them straight away, so a later failed search cannot lose the count:

   ```python
   got = int((data.get("usage") or {}).get("credits") or 0)
   credits += got
   if got > 0 and tb is not None:
       try:
           tb.record(got)
       except Exception as exc:
           _swallow("tavily_budget", exc)
   ```

   Never call `record()` with an estimate, and do not record for a cache hit or
   an error reply (no credits were reported).
4. **On a limit reply.** In `_tavily_request()`, in the `response.status_code != 200`
   branch, when the code is 432 or 433, call `tb.mark_exhausted()` in a
   `try/except`. The guard then blocks further requests for the rest of the
   month, and the app goes back to normal on the first day of the next month
   with no click.
5. **Show the status.** Print `tb.status_line()` next to the Tavily block on the
   single-stock lookup (for example under the "Tavily missing-data research
   results" expander, and beside the key field). When blocked, the message from
   step 2 already includes the reset date.

### If December's allowance is already spent

This workspace has no `data/tavily_usage.json`, so the tool has no record of
earlier use. If the Tavily dashboard says this month's credits are gone, run
this once and commit the file:

```python
import sys; sys.path.insert(0, "tools")
import tavily_budget
tavily_budget.mark_exhausted()
```

The app then skips Tavily requests until 2027-01-01 (UTC), and the first lookup
in January works again with no other change. Without that file, the first
request that hits HTTP 432 marks the month itself.

**Limitation, stated plainly:** the count file lives on the app's disk.
Streamlit Community Cloud clears that disk when the app reboots, so the count
can drop to the last saved copy. The 50-credit reserve is the allowance for that
gap; the file can also be committed to the repo to set a starting count. The
start of each month still resets the count by the month key.

## Tests run

- `.venv/bin/python tools/tavily_budget.py --check` → PASS (month keys, reset
  dates, record adds, cap guard, mark_exhausted, month rollover, damaged file,
  status line), all in a temp folder; the real `data/tavily_usage.json` is not
  created.
- `.venv/bin/python tools/tavily_budget.py --status` → `Tavily credits for
  2026-12: 0 of 950 used, 950 left. The allowance resets on 2027-01-01 (first
  day of the month, UTC).`
- No live Tavily call was made or tested (no key here).
