#!/usr/bin/env python3
"""Probe no-key data sources for missing whole-market tickers. Polite: 1 request/sec."""
import json
import time
import urllib.request
import urllib.error
import gzip
import io
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "scratch" / "probe_raw.json"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"
SEC_UA = "Stock Scanner Research contact@example.com"

SAMPLE = [
    ("ET", "1276187"), ("ARLP", "1086600"), ("BSM", "1621434"), ("CQP", "1383650"),
    ("UGA", "1396878"), ("AB", "825313"), ("CORE", "1834261"), ("ALDWF", "2031561"),
    ("BBAAY", "1577552"), ("ZARE", "1327978"), ("VPRB", "1376231"), ("SEQC", "1779977"),
]


def get(url, ua=UA, timeout=20):
    req = urllib.request.Request(url, headers={
        "User-Agent": ua, "Accept": "*/*", "Accept-Language": "en-US,en;q=0.9",
        "Accept-Encoding": "gzip",
    })
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw = r.read()
            if r.headers.get("Content-Encoding") == "gzip":
                try:
                    raw = gzip.decompress(raw)
                except Exception:
                    pass
            return {"status": r.status, "len": len(raw), "secs": round(time.time() - t0, 2),
                    "body": raw[:4000].decode("utf-8", errors="replace")}
    except urllib.error.HTTPError as e:
        raw = b""
        try:
            raw = e.read()[:1000]
        except Exception:
            pass
        return {"status": e.code, "len": 0, "secs": round(time.time() - t0, 2),
                "body": raw.decode("utf-8", errors="replace")}
    except Exception as e:
        return {"status": 0, "len": 0, "secs": round(time.time() - t0, 2),
                "body": f"{type(e).__name__}: {e}"}


def get_json(url, ua=SEC_UA, timeout=30):
    req = urllib.request.Request(url, headers={"User-Agent": ua, "Accept": "application/json"})
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw = r.read()
            return {"status": r.status, "len": len(raw), "secs": round(time.time() - t0, 2),
                    "json": json.loads(raw.decode("utf-8", errors="replace"))}
    except urllib.error.HTTPError as e:
        return {"status": e.code, "len": 0, "secs": round(time.time() - t0, 2),
                "body": str(e)[:300]}
    except Exception as e:
        return {"status": 0, "len": 0, "secs": round(time.time() - t0, 2),
                "body": f"{type(e).__name__}: {e}"}


def main():
    res = {}
    for t, cik in SAMPLE:
        sym = t.lower()
        res.setdefault(t, {})
        # 1. Stooq per-ticker CSV
        for s in (sym, sym.replace("-", "_")):
            r = get(f"https://stooq.com/q/d/l/?s={s}.us&i=d")
            r["lines"] = r["body"].count("\n") + 1
            r["tail"] = r["body"].splitlines()[-2:] if r["body"] else []
            r["body"] = r["body"][:500]
            res[t][f"stooq_{s}"] = r
            time.sleep(1.0)
        # 2. Nasdaq API info + historical
        for path in (f"https://api.nasdaq.com/api/quote/{t}/info?assetclass=stocks",
                     f"https://api.nasdaq.com/api/quote/{t}/historical?assetclass=stocks&fromdate=2026-12-01&limit=5"):
            r = get(path, ua=UA, timeout=20)
            r["body"] = r["body"][:800]
            res[t][path.split("?")[0].split("/api/")[-1].replace("/", "_") + "_" + path.split("?")[1][:20]] = r
            time.sleep(1.0)
        # 3. SEC companyfacts + submissions
        cik10 = cik.zfill(10)
        r = get_json(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik10}.json", ua=SEC_UA)
        if r["status"] == 200:
            facts = r["json"].get("facts", {})
            tags = {tax: len(v) for tax, v in facts.items()}
            r["summary"] = {"entity": r["json"].get("entityName"), "tags": tags,
                            "total_tags": sum(tags.values())}
            r.pop("json", None)
        res[t]["sec_companyfacts"] = r
        time.sleep(1.0)
        r2 = get_json(f"https://data.sec.gov/submissions/CIK{cik10}.json", ua=SEC_UA)
        if r2["status"] == 200:
            rec = r2["json"].get("filings", {}).get("recent", {})
            forms = rec.get("form", [])
            dates = rec.get("filingDate", [])
            annual = [(f, d) for f, d in zip(forms, dates) if f in ("10-K", "20-F", "40-F", "10-Q", "6-K")]
            r2["summary"] = {"name": r2["json"].get("name"),
                             "annual_forms": annual[:5], "count_annual": len(annual),
                             "count_recent": len(forms)}
            r2.pop("json", None)
        res[t]["sec_submissions"] = r2
        time.sleep(1.0)
        # 6. Yahoo chart
        r3 = get(f"https://query1.finance.yahoo.com/v8/finance/chart/{t}?range=5d&interval=1d", timeout=20)
        r3["body"] = r3["body"][:400]
        res[t]["yahoo_chart"] = r3
        time.sleep(1.0)
        print("done", t, flush=True)
    OUT.write_text(json.dumps(res, indent=1))
    print("wrote", OUT)


if __name__ == "__main__":
    main()
