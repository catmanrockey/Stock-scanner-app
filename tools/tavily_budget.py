#!/usr/bin/env python3
"""Keep the app inside Tavily's free monthly credit allowance.

Tavily's free Researcher plan gives 1,000 API credits a month, with no card.
A basic search costs 1 credit and an advanced search costs 2. The allowance
resets on the first day of each calendar month. (Sources and the access date are
in reports/tavily_budget.md.)

This module counts the credits the app actually reported spending, keeps the
count in a small JSON file (data/tavily_usage.json), and answers three
questions: how many credits are left this month, may one more request be made,
and when does the next allowance start. It never estimates spend: record() takes
only a credit number Tavily reported in a reply.

The guard keeps a 50-credit reserve (MONTHLY_CAP = 950). The count is kept on
the disk of the app; a hosted reboot can clear it, and another tool using the
same key is invisible here. The reserve leaves room for those gaps.

If Tavily answers HTTP 432 (plan or key limit exceeded) or 433 (pay-as-you-go
limit exceeded), call mark_exhausted(). That fills the month to the cap, so the
app stops asking until the new month starts. On the first day of the next month
the month key changes, used() is 0 again, and can_spend() allows requests again
with no manual step.

Usage:
    python3 tools/tavily_budget.py --status
    python3 tools/tavily_budget.py --check

Module use, before one basic Tavily request:
    import tavily_budget as tb
    if not tb.can_spend(1):
        return tb.status_line()          # wait for the reset, make no request
    # ... make the request; read reported = (data.get("usage") or {}).get("credits")
    if reported:
        tb.record(reported)              # only the number Tavily reported

Optional environment setting: TAVILY_MONTHLY_CAP overrides MONTHLY_CAP.
The reset day is the 1st in RESET_TIMEZONE (UTC). Change that one constant if
Tavily ever states a different reset timezone.
"""
from __future__ import annotations

import argparse
import datetime
import json
import math
import os
import re
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
USAGE_PATH = ROOT / "data" / "tavily_usage.json"

# Researched 2026-12-15: https://docs.tavily.com/documentation/api-credits
FREE_MONTHLY_CREDITS = 1000
# The guard cannot see spending by another tool with the same key, or a count
# lost when a hosted app reboots. Keep 50 credits back as room for those gaps.
RESERVE_CREDITS = 50
MONTHLY_CAP = FREE_MONTHLY_CREDITS - RESERVE_CREDITS    # 950
CREDITS_PER_BASIC_SEARCH = 1
CREDITS_PER_ADVANCED_SEARCH = 2
# Tavily: "credits reset on the first day of each month, regardless of the
# billing date." It does not state a timezone, so UTC is used here.
RESET_TIMEZONE = datetime.timezone.utc
# HTTP codes Tavily uses when the plan or key limit is spent.
EXHAUSTED_STATUS_CODES = (432, 433)

_MONTH_RE = re.compile(r"^\d{4}-\d{2}$")


def _when(when=None) -> datetime.datetime:
    """A timezone-aware UTC datetime from None, a date, a datetime or an ISO string."""
    if when is None:
        return datetime.datetime.now(datetime.timezone.utc)
    if isinstance(when, datetime.datetime):
        return when.astimezone(datetime.timezone.utc) if when.tzinfo else when.replace(tzinfo=datetime.timezone.utc)
    if isinstance(when, datetime.date):
        return datetime.datetime(when.year, when.month, when.day, tzinfo=datetime.timezone.utc)
    if isinstance(when, str):
        try:
            text = when.strip().replace("Z", "+00:00")
            if len(text) == 10 and _MONTH_RE.match(text[:7]) and text[7] == "-":
                text = text + "T00:00:00+00:00"
            parsed = datetime.datetime.fromisoformat(text)
        except ValueError as exc:
            raise ValueError(f"not an ISO date: {when!r}") from exc
        return parsed.astimezone(datetime.timezone.utc) if parsed.tzinfo else parsed.replace(tzinfo=datetime.timezone.utc)
    raise TypeError(f"expected a date, datetime, ISO string or None, got {type(when).__name__}")


def _local(when=None) -> datetime.datetime:
    """The moment in RESET_TIMEZONE (UTC by default)."""
    return _when(when).astimezone(RESET_TIMEZONE)


def month_key(when=None) -> str:
    """The credit month for a moment: 'YYYY-MM' in RESET_TIMEZONE."""
    return _local(when).strftime("%Y-%m")


def reset_date(when=None) -> str:
    """The first day of the next month (ISO date): the next allowance starts then."""
    now = _local(when)
    first = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    following = (first + datetime.timedelta(days=32)).replace(day=1)
    return following.date().isoformat()


def _clean_month(month=None) -> str:
    """Validate a 'YYYY-MM' string, or use the current month."""
    if month is None:
        return month_key()
    text = str(month).strip()[:7]
    if not _MONTH_RE.match(text) or not 1 <= int(text[5:7]) <= 12:
        raise ValueError(f"month must be YYYY-MM, got {month!r}")
    return text


def _clean_number(value, label: str) -> float:
    """A finite number zero or above. A bool, None, NaN or negative value is an error."""
    if value is None or isinstance(value, bool):
        raise ValueError(f"{label} must be a number zero or above, got {value!r}")
    try:
        out = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{label} must be a number zero or above, got {value!r}") from exc
    if not math.isfinite(out) or out < 0:
        raise ValueError(f"{label} must be a finite number zero or above, got {value!r}")
    return out


def _clean_cap(cap=None) -> float:
    """The monthly cap, from the argument, the environment or the constant."""
    if cap is not None:
        return _clean_number(cap, "cap")
    env = os.environ.get("TAVILY_MONTHLY_CAP", "").strip()
    if env:
        try:
            value = float(env)
            if math.isfinite(value) and value >= 0:
                return value
        except ValueError:
            pass
    return float(MONTHLY_CAP)


def _stored(value) -> int | float:
    """A credit count as the JSON file keeps it: int when whole, else 4 decimals."""
    value = float(value)
    return int(round(value)) if abs(value - round(value)) < 1e-9 else round(value, 4)


def _path(path=None) -> Path:
    return Path(path) if path is not None else USAGE_PATH


def load(path=None) -> dict:
    """The usage file as {'months': {'YYYY-MM': {'used': n, ...}}}.

    A missing or damaged file reads as empty. Bad month keys and bad credit
    counts are skipped, never guessed at. This function never writes a file.
    """
    p = _path(path)
    try:
        raw = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"months": {}}
    months = raw.get("months") if isinstance(raw, dict) else None
    out: dict = {"months": {}}
    if not isinstance(months, dict):
        return out
    for key, entry in months.items():
        if not isinstance(key, str) or not _MONTH_RE.match(key) or not 1 <= int(key[5:7]) <= 12:
            continue
        used_val = entry.get("used") if isinstance(entry, dict) else None
        try:
            value = _clean_number(used_val, "used")
        except ValueError:
            continue
        item = {"used": _stored(value)}
        if isinstance(entry.get("updated_utc"), str):
            item["updated_utc"] = entry["updated_utc"]
        out["months"][key] = item
    return out


def _write(data: dict, path=None) -> Path:
    """Write the usage file in one step, so a crash cannot leave half a file."""
    p = _path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(p.name + ".part")
    tmp.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    tmp.replace(p)
    return p


def _totals(month: str, path=None, cap=None) -> dict:
    cap_value = _clean_cap(cap)
    u = used(month=month, path=path)
    return {"month": month, "used": _stored(u), "cap": _stored(cap_value),
            "remaining": _stored(max(0.0, cap_value - u))}


def used(month=None, path=None) -> float:
    """Credits recorded as used in one month (default: this month)."""
    key = _clean_month(month)
    entry = load(path)["months"].get(key) or {}
    try:
        return _clean_number(entry.get("used", 0), "used")
    except ValueError:
        return 0.0


def remaining(cap=None, month=None, path=None) -> float:
    """Credits left under the cap this month. Never negative."""
    return max(0.0, _clean_cap(cap) - used(month=month, path=path))


def can_spend(estimate=1, cap=None, month=None, path=None) -> bool:
    """True when the month has room for `estimate` more credits.

    The estimate is only used for this test. It is never written to the file.
    A basic search costs 1 credit, so can_spend(1) checks one request.
    """
    need = _clean_number(estimate, "estimate")
    return remaining(cap=cap, month=month, path=path) >= need


def record(credits, month=None, path=None, cap=None) -> dict:
    """Add the credits Tavily reported spending, and return the new month totals.

    Pass only a number Tavily reported in a reply ((data.get("usage") or
    {}).get("credits")). A negative, missing or non-finite number raises
    ValueError and leaves the file as it was. Zero credits writes nothing.
    """
    key = _clean_month(month)
    add = _clean_number(credits, "credits")
    cap_value = _clean_cap(cap)
    data = load(path)
    if add > 0:
        old = used(month=key, path=path)
        data["months"][key] = {
            "used": _stored(old + add),
            "updated_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        }
        _write(data, path)
    return _totals(key, path=path, cap=cap_value)


def mark_exhausted(month=None, path=None, cap=None) -> dict:
    """Tavily said the plan limit is spent (HTTP 432 or 433): fill the month to the cap.

    The guard then refuses more requests until the month key changes on the
    first day of the next month. The new month starts at zero and requests are
    allowed again with no manual step.
    """
    key = _clean_month(month)
    cap_value = _clean_cap(cap)
    data = load(path)
    old = used(month=key, path=path)
    data["months"][key] = {
        "used": _stored(max(old, cap_value)),
        "updated_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    _write(data, path)
    return _totals(key, path=path, cap=cap_value)


def _fmt(value) -> str:
    value = float(value)
    return f"{value:,.0f}" if abs(value - round(value)) < 1e-9 else f"{value:,.2f}"


def status_line(cap=None, when=None, path=None) -> str:
    """One plain sentence: used, left, and the date the allowance starts again."""
    cap_value = _clean_cap(cap)
    key = month_key(when)
    u = used(month=key, path=path)
    left = max(0.0, cap_value - u)
    return (f"Tavily credits for {key}: {_fmt(u)} of {_fmt(cap_value)} used, "
            f"{_fmt(left)} left. The allowance resets on {reset_date(when)} "
            "(first day of the month, UTC).")


def _check() -> int:
    """Hand-worked cases in a temporary folder. The real usage file is not touched."""
    errs: list[str] = []

    def expect(ok: bool, msg: str) -> None:
        if not ok:
            errs.append(msg)

    dec = datetime.datetime(2026, 12, 15, 12, 0, tzinfo=datetime.timezone.utc)
    expect(month_key(dec) == "2026-12", "month key for 2026-12-15 is wrong")
    expect(reset_date(dec) == "2027-01-01", "reset date from December is not January 1")
    expect(reset_date(datetime.date(2026, 1, 31)) == "2026-02-01", "reset date from January 31 is wrong")
    expect(reset_date(datetime.date(2024, 2, 29)) == "2024-03-01", "reset date from leap day is wrong")
    expect(reset_date(datetime.date(2026, 6, 30)) == "2026-07-01", "reset date from June 30 is wrong")
    expect(month_key("2026-02-03T04:05:06Z") == "2026-02", "month key from an ISO string is wrong")

    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / "tavily_usage.json"
        expect(load(p) == {"months": {}}, "a missing file should load as empty months")
        expect(used(month="2026-12", path=p) == 0, "empty usage should be 0")
        expect(remaining(month="2026-12", path=p) == MONTHLY_CAP, "empty remaining should equal the cap")
        expect(can_spend(1, month="2026-12", path=p) is True, "one credit should fit an empty month")
        expect(not p.exists(), "a read-only call created the usage file")

        got = record(2, month="2026-12", path=p)
        expect(got["used"] == 2 and got["remaining"] == MONTHLY_CAP - 2,
               "record(2) should leave cap - 2 credits")
        expect(p.exists(), "record() did not write the file")
        record(3, month="2026-12", path=p)
        expect(used(month="2026-12", path=p) == 5, "record should add to the same month")
        record(10, month="2026-11", path=p)
        expect(used(month="2026-11", path=p) == 10 and used(month="2026-12", path=p) == 5,
               "months must not share one counter")

        before = p.read_text(encoding="utf-8")
        zero = record(0, month="2026-12", path=p)
        expect(zero["used"] == 5 and p.read_text(encoding="utf-8") == before,
               "recording zero credits must change nothing")
        for bad in (-1, None, float("nan"), float("inf"), "abc", True):
            try:
                record(bad, month="2026-12", path=p)
                errs.append(f"record({bad!r}) should have been refused")
            except ValueError:
                pass
        expect(json.loads(p.read_text(encoding="utf-8"))["months"]["2026-12"]["used"] == 5,
               "a refused record changed the file")

        record(MONTHLY_CAP - 5, month="2026-12", path=p)
        expect(remaining(month="2026-12", path=p) == 0, "a full month should leave 0")
        expect(can_spend(1, month="2026-12", path=p) is False, "a full month must refuse 1 credit")
        expect(can_spend(0, month="2026-12", path=p) is True, "a full month can still test 0 credits")
        over = record(5, month="2026-12", path=p)
        expect(over["remaining"] == 0, "remaining must never go negative")
        expect(used(month="2027-01", path=p) == 0 and can_spend(1, month="2027-01", path=p) is True,
               "the next month must start open with no manual step")

        p2 = Path(tmp) / "u2.json"
        full = mark_exhausted(month="2026-12", path=p2)
        expect(full["used"] == MONTHLY_CAP and full["remaining"] == 0, "mark_exhausted should fill the month")
        expect(can_spend(1, month="2026-12", path=p2) is False, "mark_exhausted must stop spending")
        expect(can_spend(1, month="2027-01", path=p2) is True, "mark_exhausted must not block the next month")

        p3 = Path(tmp) / "bad.json"
        p3.write_text("not json", encoding="utf-8")
        expect(load(p3) == {"months": {}}, "a damaged file should read as empty, not crash")
        expect(used(month="2026-12", path=p3) == 0, "a damaged file should report 0 used")

        p4 = Path(tmp) / "junk.json"
        p4.write_text(json.dumps({"months": {
            "2026-12": {"used": -5}, "2026-11": {"used": 4},
            "nope": {"used": 3}, "2026-10": "oops", "2026-09": {"used": "x"}
        }}), encoding="utf-8")
        expect(used(month="2026-11", path=p4) == 4, "a valid month entry should be read")
        expect(used(month="2026-12", path=p4) == 0 and used(month="2026-10", path=p4) == 0,
               "bad month entries must be skipped")

        p5 = Path(tmp) / "u5.json"
        expect(can_spend(946, path=p5, cap=950) is True and can_spend(951, path=p5, cap=950) is False,
               "a custom cap should be respected")
        line = status_line(when=dec, path=p5)
        expect("0 of 950 used" in line and "950 left" in line and "2027-01-01" in line
               and "2026-12" in line, f"status line is wrong: {line!r}")
        try:
            month_key("not-a-date")
            errs.append("a bad date was accepted")
        except ValueError:
            pass

    if errs:
        print("tavily_budget --check: FAIL: " + "; ".join(errs))
        return 1
    print("tavily_budget --check: PASS (month keys, reset dates, record, cap guard, "
          "mark_exhausted, rollover, damaged file, status line)")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--status", action="store_true", help="print the credit status line")
    ap.add_argument("--check", action="store_true", help="run the self-test in a temp folder")
    args = ap.parse_args()
    if args.check:
        return _check()
    if args.status:
        print(status_line())
        return 0
    ap.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
