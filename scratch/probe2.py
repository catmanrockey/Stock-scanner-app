#!/usr/bin/env python3
"""Probe HTML/API pages: stockanalysis.com, OTC Markets, macrotrends, marketwatch."""
import json
import time
import urllib.request
import urllib.error
import gzip
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "scratch" / "probe_pages.json"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"


def get(url, timeout=20):
    req = urllib.request.Request(url, headers={
        "User-Agent": UA, "Accept": "text/html,application/xhtml+xml,application/json,*/*",
        "Accept-Language": "en-US,en;q=0.9", "Accept-Encoding": "gzip"})
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw = r.read()
            if r.headers.get("Content-Encoding") == "gzip":
                try:
                    raw = gzip.decompress(raw)
                except Exception:
                    pass
            body = raw[:6000].decode("utf-8", errors="replace")
            return {"status": r.status, "len": len(raw), "secs": round(time.time() - t0, 2),
                    "ctype": r.headers.get("Content-Type", ""), "body": body}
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


URLS = [
    ("sa_stocks_et", "https://stockanalysis.com/stocks/et/"),
    ("sa_stocks_arlp", "https://stockanalysis.com/stocks/arlp/"),
    ("sa_quote_otc_bbaay", "https://stockanalysis.com/quote/otc/BBAAY/"),
    ("sa_quote_otc_vprb", "https://stockanalysis.com/quote/otc/VPRB/"),
    ("sa_quote_otc_aldwf", "https://stockanalysis.com/quote/otc/ALDWF/"),
    ("sa_stocks_zare", "https://stockanalysis.com/stocks/zare/"),
    ("sa_stocks_core", "https://stockanalysis.com/stocks/core/"),
    ("sa_stocks_uga", "https://stockanalysis.com/stocks/uga/"),
    ("sa_quote_otc_seqc", "https://stockanalysis.com/quote/otc/SEQC/"),
    ("otc_overview_vprb", "https://www.otcmarkets.com/stock/VPRB/overview"),
    ("otc_api_inside_vprb", "https://backend.otcmarkets.com/otcapi/stock/trade/inside/VPRB?symbol=VPRB"),
    ("otc_api_profile_vprb", "https://backend.otcmarkets.com/otcapi/company/profile/VPRB?symbol=VPRB"),
    ("otc_api_inside_aldwf", "https://backend.otcmarkets.com/otcapi/stock/trade/inside/ALDWF?symbol=ALDWF"),
    ("mt_et", "https://www.macrotrends.net/stocks/charts/ET/energy-transfer/stock-price-history"),
    ("mw_et", "https://www.marketwatch.com/investing/stock/et"),
    ("mw_vprb", "https://www.marketwatch.com/investing/stock/vprb"),
    ("sa_quote_txse_et", "https://stockanalysis.com/quote/txse/ET/"),
    ("sa_quote_nyse_et", "https://stockanalysis.com/stocks/et/statistics/"),
]


def main():
    out = {}
    for name, url in URLS:
        r = get(url)
        b = r.get("body", "")
        r["hints"] = [h for h in ("Energy Transfer", "Alliance Resource", "Alibaba", "VPR Brands",
                                  "VPRB", "Ares Real Estate", "Core Specialty", "United States Gasoline",
                                  "SeeQC", "Aldel", "Symbol", "not found", "404", "Just a moment",
                                  "cloudflare", "captcha") if h.lower() in b.lower()]
        r["body"] = b[:300].replace("\n", " ")
        out[name] = r
        print(name, r["status"], r["len"], r["hints"], flush=True)
        time.sleep(1.2)
    OUT.write_text(json.dumps(out, indent=1))
    print("wrote", OUT)


if __name__ == "__main__":
    main()
