#!/usr/bin/env python3
"""EODHD history probe with a daily call guard.

Uses the free EODHD token from EODHD_API_TOKEN. The token is read from the
environment only and is never written to a file or printed.

Known free plan limits on 2026-12-15: 20 API calls a day, 1 year of history.
This helper caches replies for 24 hours and refuses a new call after 18 calls
in a UTC day, leaving a small margin under the plan limit.

This is a research probe only. It does not change any score, rank, bucket,
buy zone or frozen panel.

    python tools/eodhd_probe.py --check
    python tools/eodhd_probe.py --status
    python tools/eodhd_probe.py --probe FSTWF,ICRL --limit 5
    python tools/eodhd_probe.py --report
"""
from __future__ import annotations

import datetime
import hashlib
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASE = "https://eodhd.com/api"
CACHE_DIR = ROOT / "cache" / "eodhd"
REPORT = ROOT / "reports" / "eodhd_probe.md"
TTL_SECONDS = 24 * 3600
DAILY_MAX_CALLS = 18


def _api_token(api_key: str | None = None) -> str:
    if api_key is not None:
        return str(api_key).strip()
    return os.environ.get("EODHD_API_TOKEN", "").strip()


def _safe_symbol(ticker: str) -> str:
    t = str(ticker or "").strip().upper().replace("-", ".")
    if not t:
        return ""
    if "." not in t:
        t += ".US"
    return t


def _csv_name(ticker: str) -> str:
    sym = _safe_symbol(ticker)
    safe = "".join(c if c.isalnum() or c in "._" else "_" for c in sym)
    return safe[:80] or "ticker"


def _cache_path(ticker: str, cache_dir) -> Path:
    base = Path(cache_dir) if cache_dir is not None else CACHE_DIR
    return base / f"{_csv_name(ticker)}.json"


def _counter_path(day: str, cache_dir) -> Path:
    base = Path(cache_dir) if cache_dir is not None else CACHE_DIR
    return base / f"calls_{day}.json"


def _read_counter(path: Path) -> int:
    try:
        return int(json.loads(path.read_text()).get("calls", 0))
    except Exception:
        return 0


def _write_counter(path: Path, calls: int) -> None:
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps({"calls": int(calls),
                                   "updated": datetime.datetime.now(datetime.timezone.utc).isoformat()}))
        tmp.replace(path)
    except OSError:
        pass


def user_status(session=None, timeout: int = 25, api_key: str | None = None) -> dict:
    """Safe plan summary from /user. No token, name or email is returned."""
    token = _api_token(api_key)
    if not token:
        return {"ok": False, "error": "EODHD_API_TOKEN is not set."}
    if session is None:
        import requests
        session = requests
    try:
        res = session.get(BASE + "/user", params={"api_token": token, "fmt": "json"},
                          timeout=timeout)
        if getattr(res, "status_code", 0) != 200:
            return {"ok": False, "error": f"EODHD HTTP {getattr(res, 'status_code', 0)}."}
        j = res.json()
        if not isinstance(j, dict):
            return {"ok": False, "error": "EODHD reply was not a JSON object."}
        return {"ok": True, "subscriptionType": j.get("subscriptionType"),
                "dailyRateLimit": j.get("dailyRateLimit"),
                "apiRequests": j.get("apiRequests"),
                "apiRequestsDate": j.get("apiRequestsDate"),
                "extraLimit": j.get("extraLimit"),
                "paymentMethod": j.get("paymentMethod"), "error": ""}
    except Exception as exc:
        return {"ok": False, "error": f"EODHD status failed: {type(exc).__name__}."}


def fetch_eod(ticker: str, limit: int = 5, session=None, cache_dir=None,
              ttl: int = TTL_SECONDS, timeout: int = 25, api_key: str | None = None,
              daily_max: int = DAILY_MAX_CALLS, today: str | None = None) -> dict:
    """Download EOD rows for one ticker, with a cache and a daily call guard."""
    sym = _safe_symbol(ticker)
    if not sym:
        return {"ok": False, "ticker": "", "rows": [], "cached": False,
                "error": "Ticker is empty."}
    token = _api_token(api_key)
    if not token:
        return {"ok": False, "ticker": sym, "rows": [], "cached": False,
                "error": "EODHD_API_TOKEN is not set."}
    path = _cache_path(sym, cache_dir)
    try:
        if path.exists():
            data = json.loads(path.read_text())
            if time.time() - float(data.get("saved_epoch", 0)) <= ttl:
                return {"ok": bool(data.get("rows")), "ticker": sym,
                        "rows": data.get("rows") or [], "cached": True,
                        "error": "" if data.get("rows") else "EODHD returned no rows."}
    except Exception:
        pass
    day = today or datetime.datetime.now(datetime.timezone.utc).date().isoformat()
    cpath = _counter_path(day, cache_dir)
    calls = _read_counter(cpath)
    if calls >= int(daily_max):
        return {"ok": False, "ticker": sym, "rows": [], "cached": False,
                "error": f"Daily EODHD probe cap of {daily_max} calls reached."}
    if session is None:
        import requests
        session = requests
    try:
        res = session.get(BASE + f"/eod/{sym}",
                          params={"api_token": token, "fmt": "json",
                                  "period": "d", "limit": int(limit)},
                          timeout=timeout)
        _write_counter(cpath, calls + 1)
        code = getattr(res, "status_code", 0)
        if code != 200:
            return {"ok": False, "ticker": sym, "rows": [], "cached": False,
                    "error": f"EODHD HTTP {code}."}
        rows = res.json()
        if not isinstance(rows, list):
            rows = []
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            tmp = path.with_suffix(".tmp")
            tmp.write_text(json.dumps({"saved_epoch": time.time(), "rows": rows},
                                      ensure_ascii=False))
            tmp.replace(path)
        except OSError:
            pass
        if not rows:
            return {"ok": False, "ticker": sym, "rows": [], "cached": False,
                    "error": "EODHD returned no rows."}
        return {"ok": True, "ticker": sym, "rows": rows, "cached": False, "error": ""}
    except Exception as exc:
        _write_counter(cpath, calls + 1)
        return {"ok": False, "ticker": sym, "rows": [], "cached": False,
                "error": f"EODHD request failed: {type(exc).__name__}."}


def probe_missing(tickers, limit: int = 5, **kw) -> list[dict]:
    """Probe a short list of missing names; return one safe summary row each."""
    out = []
    for raw in tickers:
        got = fetch_eod(str(raw).strip().upper(), limit=limit, **kw)
        rows = got.get("rows") or []
        dated = [r for r in rows if isinstance(r, dict) and str(r.get("date") or "")]
        last = max(dated, key=lambda r: str(r.get("date") or "")) if dated else {}
        out.append({
            "ticker": str(raw).strip().upper(), "ok": bool(got.get("ok")),
            "rows": len(rows), "last_date": str(last.get("date") or "")[:10],
            "last_close": last.get("close"), "cached": bool(got.get("cached")),
            "error": got.get("error") or "",
        })
    return out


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
            self.calls.append((url, kw.get("params", {})))
            return self.resp

    with tempfile.TemporaryDirectory() as td:
        cache = Path(td)
        fake = Fake(Resp(200, [{"date": "2026-12-14", "close": 10.0},
                               {"date": "2026-12-15", "close": 11.0}]))
        out = fetch_eod("ross", limit=5, session=fake, cache_dir=cache,
                        api_key="secret_token", today="2026-12-15")
        assert out["ok"] and len(out["rows"]) == 2 and not out["cached"]
        assert fake.calls[0][0].endswith("/eod/ROSS.US")
        assert fake.calls[0][1]["api_token"] == "secret_token"
        again = fetch_eod("ROSS", limit=5, session=fake, cache_dir=cache,
                          api_key="secret_token", today="2026-12-15")
        assert again["ok"] and again["cached"] and len(fake.calls) == 1
        for path in cache.glob("*.json"):
            assert "secret_token" not in path.read_text(), "token leaked into cache"
        no_key = fetch_eod("ROSS", session=fake, cache_dir=cache, api_key="")
        assert not no_key["ok"] and "not set" in no_key["error"]
        empty = fetch_eod("NONE", session=Fake(Resp(200, [])), cache_dir=cache,
                          api_key="secret_token", today="2026-12-15")
        assert not empty["ok"] and "no rows" in empty["error"]
        missing = fetch_eod("GONE", session=Fake(Resp(404, {})), cache_dir=cache,
                            api_key="secret_token", today="2026-12-15")
        assert not missing["ok"] and "404" in missing["error"]
        # Daily guard: the six calls above (two real fake calls plus rejects) hit the cap.
        capped = fetch_eod("NEW", session=fake, cache_dir=cache,
                           api_key="secret_token", daily_max=2, today="2026-12-15")
        assert not capped["ok"] and "cap" in capped["error"]
        st = user_status(session=Fake(Resp(200, {"subscriptionType": "free",
                                                 "dailyRateLimit": 20,
                                                 "email": "x@example.com"})),
                         api_key="secret_token")
        assert st["ok"] and st["dailyRateLimit"] == 20 and "email" not in st
        summary = probe_missing(["ROSS"], session=fake, cache_dir=cache,
                                api_key="secret_token", today="2026-12-15")
        assert summary[0]["ok"] and summary[0]["rows"] == 2
    print("eodhd_probe: all offline cases pass")
    return True


def write_report() -> Path:
    today = datetime.date.today().isoformat()
    lines = [
        "# EODHD Free API probe", "",
        f"Run {today}. Token read from `EODHD_API_TOKEN` only; never printed or saved.", "",
    ]
    st = user_status()
    if st["ok"]:
        lines += [
            "## Plan", "",
            f"- Subscription: **{st.get('subscriptionType')}**; payment method: "
            f"{st.get('paymentMethod')}.",
            f"- Daily call limit: **{st.get('dailyRateLimit')}**; extra limit: "
            f"{st.get('extraLimit')}.",
            f"- API calls recorded by EODHD on {st.get('apiRequestsDate')}: "
            f"**{st.get('apiRequests')}**.", "",
        ]
    else:
        lines += ["## Plan", "", f"- Could not read: {st.get('error')}", ""]
    summary_file = CACHE_DIR / "probe_summary.json"
    summary = []
    if summary_file.exists():
        try:
            summary = json.loads(summary_file.read_text())
        except Exception:
            summary = []
    if summary:
        good = [r for r in summary if r.get("ok")]
        saved_day = datetime.date.fromtimestamp(summary_file.stat().st_mtime).isoformat()
        lines += [
            "## Missing-name probe", "",
            f"Saved probe summary from {saved_day} covered **{len(summary)}** of the missing "
            "whole-market names. Each call asked for EOD bars with `limit=5`.", "",
            f"- Returned rows: **{len(good)}** names: "
            + (", ".join(f"{r['ticker']} ({r['rows']} row(s), last {r['last_date']} close {r['last_close']})"
                         for r in good) if good else "none") + ".",
            "- No rows or not found: "
            + ", ".join(str(r["ticker"]) for r in summary if not r.get("ok")) + ".",
            "- Earlier single-name test call (2026-12-15 report): AAPL.US returned 251 "
            "daily bars ending 2026-12-14, close 332.67.",
            "- The free plan allows only 20 calls a day and about 1 year of history. "
            "A 1-2 row result is too short for the 3-year audit. The missing-name gap is "
            "not closed, and no score, rank, bucket or buy zone changed.", "",
            "| Ticker | Rows | Last date | Last close | Result |",
            "|---|---:|---|---:|---|",
        ]
        for r in summary:
            lines.append(f"| {r['ticker']} | {r.get('rows', 0)} | {r.get('last_date', '')} | "
                         f"{r.get('last_close', '')} | {'OK' if r.get('ok') else 'no rows / not found'} |")
        lines.append("")
    else:
        lines += ["## Missing-name probe", "",
                  "No saved probe summary in `cache/eodhd/`. Run `--probe` first.", ""]
    lines += [
        "## Use", "",
        "```",
        ".venv/bin/python tools/eodhd_probe.py --check",
        ".venv/bin/python tools/eodhd_probe.py --status",
        ".venv/bin/python tools/eodhd_probe.py --probe FSTWF,ICRL --limit 5",
        ".venv/bin/python tools/eodhd_probe.py --report",
        "```", "",
        "The tool caches replies for 24 hours and stops after 18 new calls in a UTC day.", "",
    ]
    REPORT.write_text("\n".join(lines))
    return REPORT


def main() -> None:
    args = sys.argv[1:]
    if "--check" in args:
        self_check()
    elif "--status" in args:
        st = user_status()
        print(st if not st["ok"] else
              f"plan {st['subscriptionType']} | daily limit {st['dailyRateLimit']} | "
              f"calls {st['apiRequests']} on {st['apiRequestsDate']}")
    elif "--probe" in args:
        i = args.index("--probe")
        tickers = [t.strip() for t in (args[i + 1] if i + 1 < len(args) else "").split(",") if t.strip()]
        limit = 5
        if "--limit" in args:
            limit = int(args[args.index("--limit") + 1])
        for r in probe_missing(tickers, limit=limit):
            print(r)
    elif "--report" in args:
        p = write_report()
        print("wrote", p.relative_to(ROOT))
    else:
        print(__doc__)


if __name__ == "__main__":
    main()
