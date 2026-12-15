import json, re, time, sys
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
import yfinance as yf
LP = re.compile(r"(\bL\.?P\.?\b|\bMLP\b|LIMITED PARTNERSHIP|PARTNERS,\s*L\.?P\.?|ROYALTY TRUST)", re.I)
def lp(name, ind=""):
    return bool(LP.search(f"{name or ''} {ind or ''}"))

u = pd.read_csv(ROOT / "data" / "wide_screen.csv", keep_default_na=False, na_values=[""])
u["t"] = u["ticker"].astype(str).str.upper()
names = "AB,AMJB,ARLP,BSM,CAPL,CQP,DKL,DLNG,DLNG-PA,DMLP,ESBA,ET,ET-PI,FGPR,FISK,GEL,GLP,HESM,IEP,KNOP,MMLP,MNR,MPLX,NGL,NGL-PB,NGL-PC,NMM,NRP,OGCP,PAGP,SGU,SPH,SUN,TXO,UAN,UGA,USAC,VPRB,WES,WLKP,XIFR".split(",")
res = []
for t in names:
    row = u[u["t"] == t].iloc[0]
    d = {"t": t, "wide": row["name"], "wide_price": None if pd.isna(row.get("price")) else row.get("price")}
    try:
        tk = yf.Ticker(t)
        info = tk.info or {}
        d["shortName"] = info.get("shortName")
        d["quoteType"] = info.get("quoteType")
        d["sector"] = info.get("sector")
        d["industry"] = info.get("industry")
        d["lp"] = lp(info.get("shortName") or row["name"], info.get("industry") or "")
        try:
            h = tk.history(period="3y")
            d["hist"] = int(len(h))
        except Exception as e:
            d["hist"] = f"ERR {type(e).__name__}"
    except Exception as e:
        d["err"] = f"{type(e).__name__}: {e}"
    res.append(d)
    print(json.dumps(d, default=str), flush=True)
    time.sleep(0.5)
json.dump(res, open(ROOT / "scratch" / "listed_probe.json", "w"), indent=1)
print("SUMMARY lp_true", sum(1 for d in res if d.get("lp")), "of", len(res))
print("non-lp:", [d for d in res if not d.get("lp")])
print("hist0:", [d["t"] for d in res if d.get("hist") == 0])
