# Tavily budget and reset plan

Written 2026-12-15 by the `tools/tavily_budget.py` work. Checked live on
2026-12-15 after the `TAVILY_API_KEY` secret was replaced: the new key works
and Tavily reports **1 of 1,000** credits used.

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
  "Tavily reported N credit(s) used." Since 2026-12-15 the guard below records
  each reported credit in `data/tavily_usage.json`, so the app knows when the
  free allowance is gone.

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

## How the app uses the guard (wired 2026-12-15)

`android_scanner_app.py` calls the guard in `tavily_research_missing_data()` and
`_tavily_request()`:

1. **Cached answers first.** The 24-hour cache check stays first. A cached answer
   makes no request and needs no budget check.
2. **Before each request.** The app asks `tb.can_spend(1)` before `_tavily_request`.
   When the month has no room, it returns the message
   "Tavily is paused for this month: ..." with `tb.status_line()`, which names the
   reset date. The check runs again before the second (open) search.
3. **After each reply.** Only the credits Tavily reports in `usage.credits` are
   added with `tb.record(got)`. A cache hit or an error reply records nothing.
4. **On a limit reply.** In `_tavily_request()`, HTTP 432 or 433 calls
   `tb.mark_exhausted()`. The guard blocks further requests for the rest of the
   month, and the app resumes on the first day of the next month with no click.
5. **Show the status.** The single-stock lookup shows
   "Tavily monthly budget: " plus `tb.status_line()`.

Each guard call sits in a `try/except`, so a damaged count file never breaks a
lookup.

### December 2026: new key, count reset

The first `TAVILY_API_KEY` hit its December cap (950 of 950 used). The owner
saved a new key on 2026-12-15. A live search returned HTTP 200, and Tavily's
usage endpoint reports `plan_usage: 1` of `plan_limit: 1,000` (the one search
made in the key check). `data/tavily_usage.json` now holds
`{"months": {"2026-12": {"updated_utc": "2026-12-15T14:36:56Z", "used": 1}}}`,
so the app can use Tavily again right away. The next automatic reset is still
2027-01-01 (UTC), when the month key changes and the count starts at 0.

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
  2026-12: 1 of 950 used, 949 left. The allowance resets on 2027-01-01 (first
  day of the month, UTC).`
- Live call on 2026-12-15: `POST https://api.tavily.com/search` returned HTTP
  200 with 1 result. `GET https://api.tavily.com/usage` returned
  `plan_usage: 1`, `plan_limit: 1000`.
