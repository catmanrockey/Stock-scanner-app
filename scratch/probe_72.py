import json, re, time, gzip, urllib.request, sys
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
HEAD = {"User-Agent": "stock research tool contact@example.com", "Accept-Encoding": "gzip"}

def get(url, timeout=30):
    req = urllib.request.Request(url, headers=HEAD)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        raw = r.read()
        if r.headers.get("Content-Encoding") == "gzip":
            raw = gzip.decompress(raw)
        return raw

log = open(ROOT / "logs" / "whole_market_retry.log").read()
err = set(re.findall(r"\$([A-Z0-9\-]+): ", log))
u = pd.read_csv(ROOT / "data" / "wide_screen.csv", keep_default_na=False, na_values=[""])
s = pd.read_csv(ROOT / "data" / "whole_market_scan.csv.gz", keep_default_na=False, na_values=[""])
have = set(s["Ticker"].astype(str).str.upper())
u["t"] = u["ticker"].astype(str).str.upper()
miss = u[~u["t"].isin(have)].copy()
e72 = miss[miss["t"].isin(err)].sort_values("t")

# SEC exchange map
exmap = {}
try:
    raw = get("https://www.sec.gov/files/company_tickers_exchange.json", timeout=60)
    js = json.loads(raw)
    fields = js.get("fields", [])
    for row in js.get("data", []):
        d = dict(zip(fields, row))
        try:
            exmap[int(d.get("cik", 0))] = (str(d.get("ticker", "")), str(d.get("exchange", "")))
        except Exception:
            pass
    print("sec exchange map rows:", len(exmap), flush=True)
except Exception as e:
    print("exmap err", type(e).__name__, e, flush=True)

out = []
for _, r in e72.iterrows():
    t = r["t"]
    cik = int(float(r["cik"]))
    d = {"t": t, "name": r["name"], "cik": cik,
         "sec_ticker_exchange": exmap.get(cik)}
    try:
        js = json.loads(get(f"https://data.sec.gov/submissions/CIK{cik:010d}.json"))
        recent = js.get("filings", {}).get("recent", {})
        forms = recent.get("form", [])
        dates = recent.get("filingDate", [])
        d["sec_name"] = js.get("name")
        d["recent_forms"] = forms[:8]
        d["last_filing"] = dates[0] if dates else None
        d["n_10K"] = sum(1 for f in forms if f == "10-K")
        d["n_10Q"] = sum(1 for f in forms if f == "10-Q")
        d["n_20F"] = sum(1 for f in forms if f == "20-F")
        d["has_delist"] = any(f in ("25-NSE", "15-15D", "15-12G", "15-12B", "15-12B/A") for f in forms)
        d["has_W"] = t.endswith(("W", "WS", "WT"))
        d["has_U"] = t.endswith(("U", "UU"))
        d["end_p"] = t.endswith("P")
        d["end_f_y"] = t.endswith(("F", "Y"))
    except Exception as e:
        d["sec_err"] = f"{type(e).__name__}: {e}"
    out.append(d)
    time.sleep(0.12)

json.dump(out, open(ROOT / "scratch" / "sec_72.json", "w"), indent=1)
from collections import Counter
print("delisted forms:", sum(1 for d in out if d.get("has_delist")))
print("has 10-K:", sum(1 for d in out if d.get("n_10K", 0) > 0))
print("has 10-Q:", sum(1 for d in out if d.get("n_10Q", 0) > 0))
print("has 20-F:", sum(1 for d in out if d.get("n_20F", 0) > 0))
print("exchange counts:", Counter(str(d.get("sec_ticker_exchange")[1] if d.get("sec_ticker_exchange") else None) for d in out))
for d in out:
    print(json.dumps(d, default=str), flush=True)
