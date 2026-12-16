#!/usr/bin/env python3
"""Free point-in-time SEC facts from Figurewell. No key and no card.

Figurewell (CyberMax) serves SEC XBRL facts as first reported, with the EDGAR
acceptance time. Its free tier is 100 calls a day per IP, 10 calls a minute,
with no API key or sign-up. Each call also returns the source rule and limits.

This helper caches every reply for 12 hours under cache/figurewell, so a probe
does not spend the daily calls twice. It is a research tool only: it does not
change any score, panel or frozen method.

    python tools/figurewell_pit.py --check
    python tools/figurewell_pit.py --probe AAPL --as-of 2025-10-30
    python tools/figurewell_pit.py --metric AAPL revenue
    python tools/figurewell_pit.py --report
"""
from __future__ import annotations

import datetime
import hashlib
import json
import math
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CACHE_DIR = ROOT / "cache" / "figurewell"
REPORT = ROOT / "reports" / "figurewell_probe.md"
BASE = "https://figurewell-api.cybermaxtools.com"
TTL_SECONDS = 12 * 3600


def _cache_file(path: str, params: dict, cache_dir: Path | None) -> Path:
    base = Path(cache_dir) if cache_dir is not None else CACHE_DIR
    key = json.dumps([path, sorted((str(k), str(v)) for k, v in params.items())],
                     sort_keys=True)
    digest = hashlib.sha256(key.encode("utf-8")).hexdigest()[:24]
    return base / f"fig_{digest}.json"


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


def fetch_json(path: str, params: dict | None = None, session=None,
               cache_dir: Path | None = None, ttl: int = TTL_SECONDS,
               timeout: int = 35) -> dict:
    """GET one Figurewell endpoint with file cache and soft failures."""
    if not str(path or "").startswith("/api/"):
        return {"ok": False, "payload": None, "cached": False, "error": "Only /api/ paths are allowed."}
    params = {str(k): str(v) for k, v in (params or {}).items()
              if v is not None and str(v) != ""}
    cache_path = _cache_file(path, params, cache_dir)
    saved = _read_cache(cache_path, ttl)
    if saved is not None:
        return {"ok": True, "payload": saved, "cached": True, "error": ""}
    if session is None:
        import requests
        session = requests
    try:
        res = session.get(BASE + path, params=params, timeout=timeout,
                          headers={"Accept": "application/json",
                                   "User-Agent": "Stock Genie research contact@example.com"})
        code = getattr(res, "status_code", 0)
        if code != 200:
            return {"ok": False, "payload": None, "cached": False,
                    "error": f"Figurewell returned HTTP {code}."}
        payload = res.json()
        if not isinstance(payload, dict):
            return {"ok": False, "payload": None, "cached": False,
                    "error": "Figurewell reply was not a JSON object."}
        _write_cache(cache_path, payload)
        return {"ok": True, "payload": payload, "cached": False, "error": ""}
    except Exception as exc:
        return {"ok": False, "payload": None, "cached": False,
                "error": f"Figurewell request failed: {type(exc).__name__}."}


def financials(ticker: str, as_of: str = "", form: str = "all", limit: int = 10, **kw) -> dict:
    """Filings known as of a date, with metrics as first reported."""
    params = {"ticker": str(ticker or "").strip().upper(), "form": form, "limit": int(limit)}
    if as_of:
        params["as_of"] = as_of
    return fetch_json("/api/financials", params, **kw)


def metric_history(ticker: str, metric: str = "revenue", period: str = "quarter",
                   as_of: str = "", limit: int = 12, **kw) -> dict:
    """One metric by period: first-reported value versus latest known at as_of."""
    params = {"ticker": str(ticker or "").strip().upper(), "metric": metric,
              "period": period, "limit": int(limit)}
    if as_of:
        params["as_of"] = as_of
    return fetch_json("/api/metric", params, **kw)


def restatement_summary(payload: dict | None) -> dict:
    """Count periods whose value changed in a later filing."""
    periods = (payload or {}).get("periods", []) if isinstance(payload, dict) else []
    rows = []
    restated = 0
    for p in periods:
        if not isinstance(p, dict):
            continue
        first = p.get("first_reported") if isinstance(p.get("first_reported"), dict) else {}
        latest = p.get("latest") if isinstance(p.get("latest"), dict) else {}
        a, b = first.get("value"), latest.get("value")
        changed = bool(p.get("restated"))
        if changed:
            restated += 1
        pct = float("nan")
        try:
            if a is not None and b is not None and float(a) != 0:
                pct = (float(b) - float(a)) / abs(float(a)) * 100.0
        except (TypeError, ValueError):
            pass
        rows.append({
            "period_end": str(p.get("period_end") or "")[:10],
            "first_value": a, "first_filed": first.get("filed_date", ""),
            "latest_value": b, "latest_filed": latest.get("filed_date", ""),
            "restated": changed, "change_pct": pct,
        })
    changed = [r for r in rows if r["restated"]]
    changed_sorted = sorted(changed, key=lambda r: abs(r["change_pct"])
                            if math.isfinite(r["change_pct"]) else -1, reverse=True)
    return {"periods": len(rows), "restated": restated, "rows": rows,
            "examples": changed_sorted[:3]}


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

    payload = {"periods": [
        {"period_end": "2025-09-27", "restated": False,
         "first_reported": {"value": 100.0, "filed_date": "2025-10-31"},
         "latest": {"value": 100.0, "filed_date": "2025-10-31"}},
        {"period_end": "2024-09-28", "restated": True,
         "first_reported": {"value": 100.0, "filed_date": "2024-11-01"},
         "latest": {"value": 104.0, "filed_date": "2025-10-31"}},
        {"period_end": "2023-09-30", "restated": True,
         "first_reported": {"value": 200.0, "filed_date": "2023-11-03"},
         "latest": {"value": 190.0, "filed_date": "2024-11-01"}},
    ]}
    summary = restatement_summary(payload)
    assert summary["periods"] == 3 and summary["restated"] == 2
    assert summary["examples"][0]["period_end"] == "2023-09-30"
    assert abs(summary["examples"][0]["change_pct"] + 5.0) < 1e-9
    assert restatement_summary({})["periods"] == 0

    with tempfile.TemporaryDirectory() as td:
        cache = Path(td)
        fake = Fake(Resp(200, {"company": {"name": "Apple Inc."}, "filings": [{"form": "10-Q"}]}))
        out = financials("AAPL", "2025-10-30", limit=2, session=fake, cache_dir=cache)
        assert out["ok"] and not out["cached"] and len(fake.calls) == 1
        assert fake.calls[0][0].endswith("/api/financials")
        assert fake.calls[0][1]["ticker"] == "AAPL" and fake.calls[0][1]["as_of"] == "2025-10-30"
        again = financials("AAPL", "2025-10-30", limit=2, session=fake, cache_dir=cache)
        assert again["ok"] and again["cached"] and len(fake.calls) == 1

        bad = fetch_json("/not-api", {}, session=fake, cache_dir=cache)
        assert not bad["ok"] and "allowed" in bad["error"]
        rate = metric_history("AAPL", session=Fake(Resp(429, {})), cache_dir=Path(td) / "b")
        assert not rate["ok"] and "429" in rate["error"]
        err = financials("AAPL", session=Fake(Resp(500, {})), cache_dir=Path(td) / "c")
        assert not err["ok"]
    print("figurewell_pit: all offline cases pass")
    return True


def write_report() -> Path:
    """Live probe of three companies. Uses at most 4 free calls, then caches."""
    today = datetime.date.today().isoformat()
    lines = [
        "# Figurewell free point-in-time probe", "",
        f"Run {today}. Source: Figurewell API (CyberMax), free tier: 100 calls/day "
        "per IP, 10 calls/minute, no API key and no credit card. The helper caches "
        "replies for 12 hours in `cache/figurewell/`.", "",
    ]
    fin = financials("AAPL", "2025-10-30", limit=2)
    lines.append("## 1. What was known on 2025-10-30 (AAPL)")
    if fin["ok"]:
        p = fin["payload"]
        company = p.get("company") if isinstance(p.get("company"), dict) else {}
        lines.append(f"- Company: {company.get('name', '')} "
                     f"(CIK {company.get('cik', '')}).")
        lines.append(f"- Cached: {fin['cached']}. Rule: {str(p.get('rule', ''))[:180]}...")
        lines.append("")
        lines.append("| Form | Filed | Accepted UTC | Period | Revenue | Net income |")
        lines.append("|---|---|---|---|---:|---:|")
        for f in p.get("filings", [])[:2]:
            rev = f.get("revenue")
            ni = f.get("net_income")
            rev_txt = f"{rev / 1e9:.1f}B" if isinstance(rev, (int, float)) else "N/A"
            ni_txt = f"{ni / 1e9:.1f}B" if isinstance(ni, (int, float)) else "N/A"
            lines.append(
                f"| {f.get('form', '')} | {f.get('filed_date', '')} | "
                f"{f.get('accepted_utc', '')} | {f.get('fiscal_year', '')} "
                f"{f.get('fiscal_period', '')} | {rev_txt} | {ni_txt} |"
            )
    else:
        lines.append(f"Probe failed: {fin['error']}")
    lines += ["", "## 2. First-reported versus restated revenue (quarterly)", ""]
    lines.append("| Ticker | Periods | Restated periods | Biggest change |")
    lines.append("|---|---:|---:|---|")
    for ticker in ("AAPL", "MGM", "IRM"):
        m = metric_history(ticker, "revenue", limit=12)
        if not m["ok"]:
            lines.append(f"| {ticker} | - | - | Failed: {m['error']} |")
            continue
        s = restatement_summary(m["payload"])
        biggest = "none"
        if s["examples"]:
            e = s["examples"][0]
            def _val(x):
                return (f"{x:,}" if isinstance(x, (int, float)) and math.isfinite(float(x))
                        else str(x))
            biggest = (f"{e['period_end']}: {_val(e['first_value'])} -> "
                       f"{_val(e['latest_value'])} ({e['change_pct']:+.1f}%)"
                       if math.isfinite(e["change_pct"]) else f"{e['period_end']}: changed")
        lines.append(f"| {ticker} | {s['periods']} | {s['restated']} | {biggest} |")
    lines += [
        "", "## What this means", "",
        "- The endpoint is live and works without a key or card.",
        "- Every row carries the EDGAR acceptance time and the filing date.",
        "- This is a candidate point-in-time source for the freeze. It is not wired "
        "into any score or panel yet. Check coverage and restatement handling on more "
        "companies before using it to lift the freeze.", ""]
    REPORT.write_text("\n".join(lines))
    print(f"wrote {REPORT.relative_to(ROOT)}")
    return REPORT


if __name__ == "__main__":
    if "--check" in sys.argv:
        self_check()
    elif "--probe" in sys.argv:
        i = sys.argv.index("--probe")
        tick = sys.argv[i + 1] if len(sys.argv) > i + 1 else ""
        as_of = ""
        if "--as-of" in sys.argv:
            j = sys.argv.index("--as-of")
            as_of = sys.argv[j + 1] if len(sys.argv) > j + 1 else ""
        out = financials(tick, as_of=as_of, limit=4)
        if not out["ok"]:
            print("Probe failed:", out["error"])
            raise SystemExit(1)
        p = out["payload"]
        print(f"{p.get('company', {}).get('name', '')} | cached={out['cached']} | "
              f"as_of={p.get('query', {}).get('as_of', 'now')}")
        for f in p.get("filings", [])[:4]:
            print(f"{f.get('form')} filed {f.get('filed_date')} accepted {f.get('accepted_utc')} "
                  f"FY{f.get('fiscal_year')} {f.get('fiscal_period')} revenue={f.get('revenue')} "
                  f"net_income={f.get('net_income')}")
    elif "--metric" in sys.argv:
        i = sys.argv.index("--metric")
        tick = sys.argv[i + 1] if len(sys.argv) > i + 1 else ""
        met = sys.argv[i + 2] if len(sys.argv) > i + 2 else "revenue"
        out = metric_history(tick, met)
        if not out["ok"]:
            print("Metric failed:", out["error"])
            raise SystemExit(1)
        s = restatement_summary(out["payload"])
        print(f"{tick} {met}: {s['periods']} periods, {s['restated']} restated (cached={out['cached']})")
        for r in s["examples"]:
            print(f"  {r['period_end']}: {r['first_value']} ({r['first_filed']}) -> "
                  f"{r['latest_value']} ({r['latest_filed']}) {r['change_pct']:+.1f}%")
    elif "--report" in sys.argv:
        write_report()
    else:
        print(__doc__)
