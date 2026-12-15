#!/usr/bin/env python3
"""Third probe: stockanalysis pages, SEC submissions for special missing names, Yahoo chart."""
import json
import re
import time
import urllib.request
import urllib.error
import gzip
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "scratch" / "probe_more.json"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"
SEC_UA = "Stock Scanner Research contact@example.com"


def get(url, ua=UA, timeout=20, parse_json=False):
    req = urllib.request.Request(url, headers={
        "User-Agent": ua, "Accept": "*/*", "Accept-Language": "en-US,en;q=0.9",
        "Accept-Encoding": "gzip"})
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw = r.read()
            if r.headers.get("Content-Encoding") == "gzip":
                try:
                    raw = gzip.decompress(raw)
                except Exception:
                    pass
            if parse_json:
                return {"status": r.status, "len": len(raw), "secs": round(time.time() - t0, 2),
                        "json": json.loads(raw.decode("utf-8", errors="replace"))}
            txt = raw.decode("utf-8", errors="replace")
            return {"status": r.status, "len": len(raw), "secs": round(time.time() - t0, 2),
                    "text": txt}
    except urllib.error.HTTPError as e:
        return {"status": e.code, "len": 0, "secs": round(time.time() - t0, 2), "text": str(e)[:200]}
    except Exception as e:
        return {"status": 0, "len": 0, "secs": round(time.time() - t0, 2), "text": f"{type(e).__name__}: {e}"}


def sa_summary(html):
    title = re.search(r"<title>(.*?)</title>", html, re.S | re.I)
    title = re.sub(r"\s+", " ", title.group(1)).strip() if title else ""
    text = re.sub(r"<script.*?</script>|<style.*?</style>", " ", html, flags=re.S | re.I)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", text)
    nums = re.findall(r"\$\s?\d[\d,]*\.\d{2}", text)
    return {"title": title, "first_text": text[:260], "dollar_samples": nums[:5],
            "has_price_word": "price" in text.lower(), "text_len": len(text)}


def main():
    out = {}
    # stockanalysis pages
    for t in ["SGST", "QFNHF", "FVGPY", "ZHIHF", "KNIH", "LGSP", "PMVC", "ROSS", "AMJB", "FGPR"]:
        url = f"https://stockanalysis.com/quote/otc/{t}/"
        r = get(url)
        if r["status"] == 404:
            r2 = get(f"https://stockanalysis.com/stocks/{t.lower()}/")
            r = {"url": f"https://stockanalysis.com/stocks/{t.lower()}/", **r2}
        else:
            r["url"] = url
        if "text" in r:
            r["summary"] = sa_summary(r.pop("text"))
        out[f"sa_{t}"] = r
        print("sa", t, r["status"], r.get("summary", {}).get("title"), flush=True)
        time.sleep(1.2)
    # SEC submissions for special names
    sec = {"AMJB": "19617", "FGPR": "922358", "CORE": "1834261", "SGST": "1852575",
           "QFNHF": "1741530", "ZHIHF": "1835724", "PMVC": "1807765", "ROSS": "1841610"}
    for t, cik in sec.items():
        r = get(f"https://data.sec.gov/submissions/CIK{cik.zfill(10)}.json", ua=SEC_UA, parse_json=True)
        if r["status"] == 200:
            j = r["json"]
            rec = j.get("filings", {}).get("recent", {})
            forms = rec.get("form", [])
            dates = rec.get("filingDate", [])
            recent = list(zip(forms, dates))[:5]
            annual = [(f, d) for f, d in zip(forms, dates) if f in ("10-K", "20-F", "40-F")][:3]
            r["summary"] = {"name": j.get("name"), "tickers": j.get("tickers"),
                            "exchanges": j.get("exchanges"), "recent": recent,
                            "annual": annual, "count_recent": len(forms)}
            r.pop("json", None)
        out[f"sec_{t}"] = r
        print("sec", t, r["status"], r.get("summary", {}).get("name"), r.get("summary", {}).get("tickers"),
              r.get("summary", {}).get("exchanges"), flush=True)
        time.sleep(0.4)
    # Yahoo chart for AMJB, FGPR
    for t in ["AMJB", "FGPR"]:
        r = get(f"https://query1.finance.yahoo.com/v8/finance/chart/{t}?range=5d&interval=1d")
        if "text" in r:
            txt = r.pop("text")
            try:
                j = json.loads(txt)
                meta = (j.get("chart", {}).get("result") or [{}])[0].get("meta", {})
                r["summary"] = {k: meta.get(k) for k in ("symbol", "exchangeName", "fullExchangeName",
                                                          "instrumentType", "regularMarketPrice")}
            except Exception:
                r["body"] = txt[:200]
        out[f"yahoo_{t}"] = r
        print("yahoo", t, r["status"], r.get("summary"), flush=True)
        time.sleep(1.0)
    OUT.write_text(json.dumps(out, indent=1))
    print("wrote", OUT)


if __name__ == "__main__":
    main()
