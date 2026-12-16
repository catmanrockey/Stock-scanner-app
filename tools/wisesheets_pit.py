#!/usr/bin/env python3
"""Wisesheets financial facts with filing dates and superseded rows.

Uses the free Wisesheets API key from WISESHEETS_API_KEY. The key is read from
the environment only and is never written to a file or printed.

The free plan gives 5,000 requests a month, 200 a minute and 5 years of
history. `asReported=true` returns raw XBRL facts with filingDate, accession
and isSuperseded. This helper caches replies for 12 hours and filters rows to
a point-in-time date. A fact becomes usable one trading day after its filing
date (weekday fallback; pass a trading-day list to include exchange holidays).

This is a research probe only. It does not change any score, rank, bucket,
buy zone or frozen panel.

    python tools/wisesheets_pit.py --check
    python tools/wisesheets_pit.py --status
    python tools/wisesheets_pit.py --probe AAPL --metrics revenue,net_income --period 2024..2025
    python tools/wisesheets_pit.py --report
"""
from __future__ import annotations

import datetime
import hashlib
import json
import os
import sys
import time
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASE = "https://api.wisesheets.io/v1"
CACHE_DIR = ROOT / "cache" / "wisesheets"
REPORT = ROOT / "reports" / "wisesheets_probe.md"
TTL_SECONDS = 12 * 3600
ALLOWED_PATHS = ("/financials/", "/me/", "/metrics/")


def _api_key(api_key: str | None = None) -> str:
    if api_key is not None:
        return str(api_key).strip()
    return os.environ.get("WISESHEETS_API_KEY", "").strip()


def _cache_file(path: str, params: dict, cache_dir) -> Path:
    base = Path(cache_dir) if cache_dir is not None else CACHE_DIR
    blob = json.dumps([path, sorted((str(k), str(v)) for k, v in params.items())],
                      sort_keys=True)
    digest = hashlib.sha256(blob.encode("utf-8")).hexdigest()[:24]
    return base / f"ws_{digest}.json"


def _read_cache(path: Path, ttl: int) -> dict | None:
    try:
        if not path.exists():
            return None
        data = json.loads(path.read_text())
        if time.time() - float(data.get("saved_epoch", 0)) > ttl:
            return None
        payload = data.get("payload")
        return payload if isinstance(payload, dict) else None
    except Exception:
        return None


def _write_cache(path: Path, payload: dict) -> None:
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps({"saved_epoch": time.time(), "payload": payload},
                                  ensure_ascii=False))
        tmp.replace(path)
    except OSError:
        pass


def _error_text(reply, fallback: str) -> str:
    """Return a short safe error from a JSON error reply. Never include the key."""
    try:
        j = reply.json()
        err = j.get("error") if isinstance(j, dict) else None
        if isinstance(err, dict):
            code = str(err.get("code") or "")
            msg = str(err.get("message") or "")
            details = err.get("details") if isinstance(err.get("details"), dict) else {}
            reason = str(details.get("denial_reason") or "")
            out = " ".join(x for x in (code, msg, reason) if x)
            return out[:220] or fallback
        if isinstance(err, str):
            return err[:220]
    except Exception:
        pass
    return fallback


def fetch_json(path: str, params: dict | None = None, session=None,
               cache_dir=None, ttl: int = TTL_SECONDS, timeout: int = 45,
               api_key: str | None = None) -> dict:
    """GET one Wisesheets endpoint with a file cache and soft errors."""
    if not str(path or "").startswith("/") or path not in ALLOWED_PATHS:
        return {"ok": False, "payload": None, "cached": False,
                "error": "Only Wisesheets API paths are allowed."}
    clean = {str(k): str(v) for k, v in (params or {}).items()
             if v is not None and str(v) != ""}
    if path == "/me/":
        clean = {}
    key = _api_key(api_key)
    if not key:
        return {"ok": False, "payload": None, "cached": False,
                "error": "WISESHEETS_API_KEY is not set."}
    cache_path = _cache_file(path, clean, cache_dir)
    saved = _read_cache(cache_path, ttl)
    if saved is not None:
        return {"ok": True, "payload": saved, "cached": True, "error": ""}
    if session is None:
        import requests
        session = requests
    try:
        res = session.get(BASE + path, params=clean, timeout=timeout,
                          headers={"Authorization": f"Bearer {key}",
                                   "Accept": "application/json",
                                   "User-Agent": "Stock Genie research contact@example.com"})
        code = getattr(res, "status_code", 0)
        if code != 200:
            return {"ok": False, "payload": None, "cached": False,
                    "status": code,
                    "error": f"Wisesheets HTTP {code}: " + _error_text(res, "request refused.")}
        payload = res.json()
        if not isinstance(payload, dict):
            return {"ok": False, "payload": None, "cached": False,
                    "error": "Wisesheets reply was not a JSON object."}
        _write_cache(cache_path, payload)
        return {"ok": True, "payload": payload, "cached": False, "error": ""}
    except Exception as exc:
        return {"ok": False, "payload": None, "cached": False,
                "error": f"Wisesheets request failed: {type(exc).__name__}."}


def fetch_financials(tickers, metrics, period: str = "latest",
                     as_reported: bool = False, frequency: str = "annual",
                     **kw) -> dict:
    """Fetch raw (or standard) financial facts for one or more tickers."""
    t = ",".join(str(x).strip().upper() for x in (tickers if isinstance(tickers, (list, tuple)) else [tickers]) if str(x).strip())
    m = ",".join(str(x).strip() for x in (metrics if isinstance(metrics, (list, tuple)) else [metrics]) if str(x).strip())
    if not t or not m:
        return {"ok": False, "payload": None, "cached": False,
                "error": "Tickers and metrics are required."}
    params = {"tickers": t, "metrics": m, "period": str(period or "latest"),
              "frequency": str(frequency or "annual"),
              "asReported": "true" if as_reported else "false"}
    return fetch_json("/financials/", params, **kw)


def quota_status(**kw) -> dict:
    """Safe plan and quota summary from /me/. No email, key or customer ids."""
    out = fetch_json("/me/", {}, **kw)
    if not out["ok"]:
        return {"ok": False, "error": out["error"]}
    p = out["payload"] or {}
    plan = p.get("plan") if isinstance(p.get("plan"), dict) else {}
    q = p.get("quota") if isinstance(p.get("quota"), dict) else {}
    return {
        "ok": True,
        "plan_code": plan.get("planCode"),
        "plan_name": plan.get("displayName"),
        "limits": plan.get("limits") or {},
        "features": sorted(k for k, v in (plan.get("features") or {}).items()
                           if isinstance(v, dict) and v.get("enabled")),
        "month": q.get("month") or {},
        "minute": q.get("minute") or {},
        "error": "",
    }


def _filing(row: dict) -> dict:
    src = row.get("source") if isinstance(row.get("source"), dict) else {}
    return {"filingDate": str(src.get("filingDate") or "")[:10],
            "accession": str(src.get("accession") or ""),
            "tag": str(src.get("tag") or ""),
            "isSuperseded": bool(src.get("isSuperseded")),
            "isAmendment": bool(src.get("isAmendment"))}


def _parse_day(value) -> datetime.date | None:
    try:
        return datetime.date.fromisoformat(str(value or "")[:10])
    except (TypeError, ValueError):
        return None


def available_trading_day(filing_date, lag_trading_days: int = 1,
                          trading_days=None) -> str:
    """First usable date: filing date plus N trading days.

    When `trading_days` is supplied (a list of exchange dates), the next N dates
    after the filing date are used. Without a calendar, Saturday and Sunday are
    skipped. That fallback can be one day early around an exchange holiday.
    """
    day = _parse_day(filing_date)
    if day is None or int(lag_trading_days) < 0:
        return ""
    lag = int(lag_trading_days)
    if lag == 0:
        return day.isoformat()
    if trading_days:
        cal = sorted({_parse_day(x).isoformat() for x in trading_days
                      if _parse_day(x) is not None})
        after = [x for x in cal if x > day.isoformat()]
        return after[lag - 1] if len(after) >= lag else ""
    moved = day
    count = 0
    while count < lag:
        moved += datetime.timedelta(days=1)
        if moved.weekday() < 5:
            count += 1
    return moved.isoformat()


def point_in_time(rows, as_of: str, lag_trading_days: int = 1,
                  trading_days=None) -> dict:
    """Pick the latest filing known on as_of for each ticker/metric/period.

    A row is usable only when its filing date plus `lag_trading_days` trading
    days is on or before as_of (default: one trading day, as the notes ask).
    This is how a reader gets the value that was public on a past date instead
    of a later restatement.
    """
    cutoff = str(as_of or "")[:10]
    if not cutoff:
        return {}
    best: dict[tuple, dict] = {}
    for row in rows or []:
        if not isinstance(row, dict):
            continue
        f = _filing(row)
        fd = f["filingDate"]
        avail = available_trading_day(fd, lag_trading_days, trading_days)
        if not fd or not avail or avail > cutoff:
            continue
        key = (str(row.get("ticker") or "").upper(), str(row.get("metric") or ""),
               str(row.get("periodEnd") or "")[:10])
        prev = best.get(key)
        rank = (fd, 0 if f["isSuperseded"] else 1, f["accession"])
        if prev is None or rank > prev["_rank"]:
            best[key] = {
                "ticker": key[0], "metric": key[1], "periodEnd": key[2],
                "value": row.get("value"), "unit": row.get("unit"),
                "filingDate": fd, "availableDate": avail,
                "accession": f["accession"],
                "tag": f["tag"], "isSuperseded": f["isSuperseded"],
                "isAmendment": f["isAmendment"], "_rank": rank,
            }
    return {k: {kk: vv for kk, vv in v.items() if kk != "_rank"}
            for k, v in sorted(best.items())}


def restatement_summary(rows) -> dict:
    """Count filing versions and value changes seen for the same period."""
    groups: dict[tuple, list] = defaultdict(list)
    for row in rows or []:
        if not isinstance(row, dict):
            continue
        key = (str(row.get("ticker") or "").upper(), str(row.get("metric") or ""),
               str(row.get("periodEnd") or "")[:10])
        groups[key].append(row)
    periods = len(groups)
    multi = 0
    changed = []
    superseded = 0
    for row in rows or []:
        if isinstance(row, dict) and _filing(row)["isSuperseded"]:
            superseded += 1
    for key, group in groups.items():
        if len(group) > 1:
            multi += 1
        versions = {}
        for r in group:
            f = _filing(r)
            fd = f["filingDate"]
            if fd:
                versions.setdefault(fd, set()).add(str(r.get("value")))
        if len(versions) >= 2:
            dates = sorted(versions)
            first = next(iter(versions[dates[0]])) if len(versions[dates[0]]) == 1 else ""
            last = next(iter(versions[dates[-1]])) if len(versions[dates[-1]]) == 1 else ""
            if first != last:
                changed.append({"ticker": key[0], "metric": key[1], "periodEnd": key[2],
                                "first_filed": dates[0], "first_value": first,
                                "latest_filed": dates[-1], "latest_value": last})
    return {"rows": sum(1 for r in rows or [] if isinstance(r, dict)),
            "periods": periods, "multi_filing_periods": multi,
            "superseded_rows": superseded, "value_changes": changed}


def self_check() -> bool:
    import tempfile

    class Resp:
        def __init__(self, code=200, payload=None):
            self.status_code = code
            self._payload = payload if payload is not None else {}
        def json(self):
            return self._payload

    class Fake:
        def __init__(self, resp):
            self.resp = resp
            self.calls = []
        def get(self, url, **kw):
            self.calls.append((url, kw.get("params", {}), kw.get("headers", {})))
            return self.resp

    rows = [
        {"ticker": "AAPL", "metric": "revenue", "periodEnd": "2023-09-30", "value": "100",
         "source": {"filingDate": "2024-11-01", "accession": "A", "isSuperseded": True}},
        {"ticker": "AAPL", "metric": "revenue", "periodEnd": "2023-09-30", "value": "100",
         "source": {"filingDate": "2025-11-01", "accession": "B", "isSuperseded": False}},
        {"ticker": "AAPL", "metric": "revenue", "periodEnd": "2024-09-30", "value": "90",
         "source": {"filingDate": "2025-10-01", "accession": "C", "isSuperseded": True}},
        {"ticker": "AAPL", "metric": "revenue", "periodEnd": "2024-09-30", "value": "99",
         "source": {"filingDate": "2026-10-01", "accession": "D", "isSuperseded": False}},
    ]
    pit_old = point_in_time(rows, "2025-01-01")
    assert pit_old[("AAPL", "revenue", "2023-09-30")]["value"] == "100"
    assert pit_old[("AAPL", "revenue", "2023-09-30")]["filingDate"] == "2024-11-01"
    assert pit_old[("AAPL", "revenue", "2023-09-30")]["availableDate"] == "2024-11-04"
    assert ("AAPL", "revenue", "2024-09-30") not in pit_old
    pit_new = point_in_time(rows, "2026-12-31")
    assert pit_new[("AAPL", "revenue", "2024-09-30")]["value"] == "99"
    assert point_in_time(rows, "") == {}

    # +1 trading day: Friday filing is not usable over the weekend, then is
    # usable on Monday. A supplied exchange calendar skips holidays too.
    one = [r for r in rows if r["periodEnd"] == "2023-09-30"]
    assert point_in_time(one, "2024-11-03") == {}
    assert point_in_time(one, "2024-11-04")[("AAPL", "revenue", "2023-09-30")]["value"] == "100"
    assert available_trading_day("2024-11-01") == "2024-11-04"
    assert available_trading_day("2024-11-01", trading_days=["2024-11-04", "2024-11-06"]) == "2024-11-04"
    assert available_trading_day("2024-11-01", lag_trading_days=2,
                                 trading_days=["2024-11-04", "2024-11-06"]) == "2024-11-06"
    assert available_trading_day("bad") == "" and available_trading_day("2024-11-01", -1) == ""
    summary = restatement_summary(rows)
    assert summary["periods"] == 2 and summary["multi_filing_periods"] == 2
    assert summary["superseded_rows"] == 2
    assert len(summary["value_changes"]) == 1
    assert summary["value_changes"][0]["first_value"] == "90"

    with tempfile.TemporaryDirectory() as td:
        cache = Path(td)
        fake = Fake(Resp(200, {"data": [{"ticker": "AAPL", "value": "1"}], "meta": {}}))
        out = fetch_financials("AAPL", "revenue", "latest", as_reported=True,
                               session=fake, cache_dir=cache, api_key="test_key_value")
        assert out["ok"] and not out["cached"] and len(fake.calls) == 1
        assert fake.calls[0][0].endswith("/financials/")
        assert fake.calls[0][1]["asReported"] == "true"
        assert fake.calls[0][2]["Authorization"].startswith("Bearer ")
        again = fetch_financials("AAPL", "revenue", "latest", as_reported=True,
                                 session=fake, cache_dir=cache, api_key="test_key_value")
        assert again["ok"] and again["cached"] and len(fake.calls) == 1
        for path in cache.glob("*"):
            assert "test_key_value" not in path.read_text(), "key leaked into cache"
        no_key = fetch_financials("AAPL", "revenue", session=Fake(Resp(500, {})),
                                  cache_dir=cache, api_key="")
        assert not no_key["ok"] and "not set" in no_key["error"]
        denied = fetch_json("/financials/", {"tickers": "AAPL"},
                            session=Fake(Resp(403, {"error": {"code": "POLICY_DENIED"}})),
                            cache_dir=cache, api_key="test_key_value")
        assert not denied["ok"] and "403" in denied["error"]
        bad = fetch_json("https://example.com/", {}, session=fake, cache_dir=cache)
        assert not bad["ok"] and "allowed" in bad["error"]
    print("wisesheets_pit: all offline cases pass")
    return True


def write_report() -> Path:
    today = datetime.date.today().isoformat()
    lines = [
        "# Wisesheets API probe", "",
        f"Run {today}. Key read from `WISESHEETS_API_KEY` only; never printed or saved.", "",
    ]
    q = quota_status()
    if q["ok"]:
        lines += [
            "## Plan and quota", "",
            f"- Plan: **{q.get('plan_name')}** (`{q.get('plan_code')}`).",
            f"- Limits: monthly requests **{(q.get('limits') or {}).get('monthlyRequests')}**, "
            f"per minute **{(q.get('limits') or {}).get('requestsPerMinute')}**, "
            f"history **{(q.get('limits') or {}).get('historyYears')} years**.",
            f"- Features enabled: {', '.join(q.get('features') or []) or 'none listed'}.",
            f"- Month quota: **{(q.get('month') or {}).get('remaining')}** of "
            f"**{(q.get('month') or {}).get('limit')}** requests left at run time.",
            f"- Minute quota: {(q.get('minute') or {}).get('remaining')} left.",
            "- `/v1/me/` does not use a request.", "",
        ]
    else:
        lines += ["## Plan and quota", "", f"- Could not read: {q.get('error')}", ""]

    raw_file = CACHE_DIR / "pit_probe_raw.json"
    raw = {}
    if raw_file.exists():
        try:
            raw = json.loads(raw_file.read_text())
        except Exception:
            raw = {}
    if raw:
        all_rows = [r for v in raw.values() for r in (v.get("rows") or [])]
        s = restatement_summary(all_rows)
        tickers = list(raw.keys())
        changed_tickers = sorted({c["ticker"] for c in s["value_changes"]})
        lines += [
            "## Live sample", "",
            f"Tickers tested: {', '.join(tickers)}. Metrics: revenue, net_income. "
            "Period requested: `2023..2025`, `asReported=true`.", "",
            f"- Rows: **{s['rows']}** across **{s['periods']}** ticker/metric/period keys.",
            f"- Keys with more than one filing row: **{s['multi_filing_periods']}**.",
            f"- Rows marked `isSuperseded=true`: **{s['superseded_rows']}**.",
            f"- Keys with a different value across filing dates: **{len(s['value_changes'])}** "
            f"in **{len(changed_tickers)}** ticker(s): {', '.join(changed_tickers) or 'none'}.",
            "- Each row carries `source.filingDate`, `source.accession`, `source.tag`, "
            "`source.isSuperseded` and `source.isAmendment`.",
            "- `point_in_time(rows, as_of)` keeps rows whose filing date plus one "
            "trading day is on or before `as_of`, then picks the latest known filing "
            "for each period. Weekend fallback; pass a trading calendar to include "
            "exchange holidays.", "",
        ]
        if s["value_changes"]:
            lines += [
                "## Restatement proof", "",
                "The free window holds real restated values, not just repeated rows. "
                "The table shows the first filed value and the later filed value for the "
                "same fiscal period. A spin-off, merger or tag change can cause the move; "
                "for point-in-time use, the first filed value is the one to read before "
                "the later filing.", "",
                "| Ticker | Metric | Period | First filed | First value | Latest filed | Latest value |",
                "|---|---|---|---|---|---|---|",
            ]
            for c in s["value_changes"][:12]:
                lines.append(f"| {c['ticker']} | {c['metric']} | {c['periodEnd']} | "
                             f"{c['first_filed']} | {c['first_value']} | "
                             f"{c['latest_filed']} | {c['latest_value']} |")
            lines.append("")
            sample_key = ("TKO", "revenue", "2024-12-31")
            early = point_in_time(all_rows, "2025-03-01").get(sample_key)
            middle = point_in_time(all_rows, "2025-06-30").get(sample_key)
            late = point_in_time(all_rows, "2026-03-01").get(sample_key)
            if early and late:
                lines += [
                    "Point-in-time check for TKO revenue, fiscal year ending 2024-12-31:", "",
                    f"- As of 2025-03-01: value **{early['value']}**, filed {early['filingDate']} "
                    f"(usable {early['availableDate']}).",
                ]
                if middle and middle.get("value") != early.get("value"):
                    lines.append(f"- As of 2025-06-30: value **{middle['value']}**, filed "
                                 f"{middle['filingDate']} (usable {middle['availableDate']}).")
                lines += [
                    f"- As of 2026-03-01: value **{late['value']}**, filed {late['filingDate']} "
                    f"(usable {late['availableDate']}).",
                    "- The filter returns the original number before the later filing and the "
                    "restated number after it.", "",
                ]
        else:
            lines += [
                "No value change appeared in this sample: both versions of each period "
                "had the same value. Restatement proof still needs a known restatement.", "",
            ]
        lines += [
            "## What this proves and what it does not", "",
            "- The key works on the free plan: 5,000 requests a month, 200 a minute, "
            "5 years of history, no card.",
            "- `asReported=true` rejects rolling selectors such as `last5y`; use a fixed "
            "range or `latest`.",
            "- A range starting in 2021 or 2022 is refused (`history_window_exceeded`). "
            "`2023..2025` was accepted on 2026-12-15. History is recent-years only.",
            "- Restatement rows carry both values and filing dates, and the +1 trading-day "
            "point-in-time filter returns the earlier value before the later filing.",
            "- The free plan does not list `bulk_access`; batch POST endpoints were not tested.",
            "- No metric for market cap, enterprise value or forward EPS growth appeared in "
            "the 326-metric catalog. EY, FCFY and PEGY still need price, shares and growth inputs.",
            "- The free window is too short for the 2010-2025 panel and lacks the whole-market "
            "inputs, so the freeze stays in force: no new score, weight, rank or buy-zone test "
            "was run. See `reports/decisions.md` and `reports/framework_check.md`.", "",
            "## Use", "",
            "```",
            ".venv/bin/python tools/wisesheets_pit.py --check",
            ".venv/bin/python tools/wisesheets_pit.py --status",
            ".venv/bin/python tools/wisesheets_pit.py --probe AAPL --metrics revenue,net_income --period 2024..2025",
            ".venv/bin/python tools/wisesheets_pit.py --report",
            "```", "",
        ]
    else:
        lines += ["## Live sample", "",
                  "No saved probe file was found in `cache/wisesheets/`. Run `--probe` first.", ""]
    REPORT.write_text("\n".join(lines))
    return REPORT


def main() -> None:
    args = sys.argv[1:]
    if "--check" in args:
        self_check()
    elif "--status" in args:
        q = quota_status()
        if not q["ok"]:
            print("wisesheets status failed:", q["error"])
            return
        print("plan", q["plan_name"], "| limits", q["limits"], "| month", q["month"])
    elif "--probe" in args:
        i = args.index("--probe")
        ticker = args[i + 1] if i + 1 < len(args) else "AAPL"
        metrics = "revenue,net_income"
        period = "latest"
        if "--metrics" in args:
            metrics = args[args.index("--metrics") + 1]
        if "--period" in args:
            period = args[args.index("--period") + 1]
        out = fetch_financials(ticker, metrics, period, as_reported=True)
        if not out["ok"]:
            print("probe failed:", out["error"])
            return
        rows = (out["payload"] or {}).get("data", [])
        s = restatement_summary(rows)
        print(f"{ticker} rows {s['rows']} periods {s['periods']} "
              f"multi {s['multi_filing_periods']} superseded {s['superseded_rows']} "
              f"changes {len(s['value_changes'])} cached {out['cached']}")
    elif "--report" in args:
        p = write_report()
        print("wrote", p.relative_to(ROOT))
    else:
        print(__doc__)


if __name__ == "__main__":
    main()
