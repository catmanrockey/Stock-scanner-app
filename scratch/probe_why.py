import json, re, time, urllib.request, sys
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import yfinance as yf

LP_PATTERN = re.compile(r"(\bL\.?P\.?\b|\bMLP\b|LIMITED PARTNERSHIP|PARTNERS,\s*L\.?P\.?|ROYALTY TRUST)", re.I)
def is_lp(name, industry=""):
    return bool(LP_PATTERN.search(f"{name or ''} {industry or ''}"))

u = pd.read_csv(ROOT / "data" / "wide_screen.csv", keep_default_na=False, na_values=[""])
u["t"] = u["ticker"].astype(str).str.upper()
test = ["ET", "MPLX", "BSM", "CQP", "UGA", "ALDWF", "ZARE", "SEQC", "AMJB", "CORE", "FGPR"]
HEAD = {"User-Agent": "stock research tool contact@example.com", "Accept-Encoding": "gzip"}

for t in test:
    row = u[u["t"] == t].iloc[0]
    cik = str(row["cik"]).strip()
    try:
        cik_i = int(float(cik))
    except Exception:
        cik_i = None
    out = {"ticker": t, "wide_name": row["name"], "wide_price": row.get("price")}
    try:
        tk = yf.Ticker(t)
        try:
            info = tk.info or {}
        except Exception as e:
            info = {}
            out["info_err"] = f"{type(e).__name__}: {e}"
        out["shortName"] = info.get("shortName")
        out["longName"] = info.get("longName")
        out["quoteType"] = info.get("quoteType")
        out["sector"] = info.get("sector")
        out["industry"] = info.get("industry")
        out["currentPrice"] = info.get("currentPrice")
        out["regularMarketPrice"] = info.get("regularMarketPrice")
        out["currency"] = info.get("currency")
        try:
            fi = tk.fast_info
            out["fi_last"] = getattr(fi, "last_price", None)
        except Exception as e:
            out["fi_err"] = f"{type(e).__name__}: {e}"
        try:
            h = tk.history(period="3y")
            out["hist_rows"] = int(len(h))
            out["hist_last"] = str(h.index[-1].date()) if len(h) else None
        except Exception as e:
            out["hist_err"] = f"{type(e).__name__}: {e}"
        nm = info.get("shortName") or row["name"] or t
        ind = info.get("industry") or ""
        out["lp_flag"] = is_lp(nm, ind)
    except Exception as e:
        out["outer_err"] = f"{type(e).__name__}: {e}"
    # SEC submissions
    if cik_i:
        url = f"https://data.sec.gov/submissions/CIK{cik_i:010d}.json"
        try:
            req = urllib.request.Request(url, headers=HEAD)
            with urllib.request.urlopen(req, timeout=30) as r:
                raw = r.read()
                if r.headers.get("Content-Encoding") == "gzip":
                    import gzip; raw = gzip.decompress(raw)
            js = json.loads(raw)
            recent = js.get("filings", {}).get("recent", {})
            forms = recent.get("form", [])[:12]
            out["sec_name"] = js.get("name")
            out["sec_forms_recent"] = forms
            out["sec_10K_count"] = sum(1 for f in recent.get("form", []) if f == "10-K")
            out["sec_20F_count"] = sum(1 for f in recent.get("form", []) if f == "20-F")
        except Exception as e:
            out["sec_err"] = f"{type(e).__name__}: {e}"
        # companyfacts existence
        furl = f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik_i:010d}.json"
        try:
            req = urllib.request.Request(furl, headers=HEAD, method="HEAD")
            with urllib.request.urlopen(req, timeout=30) as r:
                out["facts_http"] = r.status
                out["facts_len"] = r.headers.get("Content-Length")
        except Exception as e:
            out["facts_err"] = f"{type(e).__name__}: {e}"
        time.sleep(0.3)
    print(json.dumps(out, default=str), flush=True)
    time.sleep(1.0)
