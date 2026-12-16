#!/usr/bin/env python3
"""Download the Fama/French factors and save them as data/factors.csv.

The factors tell us whether our method earns anything the market does not
already pay for. HML is the value factor, RMW is quality, CMA is investment,
UMD is momentum. If our picks are just HML, the alpha against these factors
will be near zero.

Source: Kenneth R. French Data Library, free, no key.
"""
import io
import os
import urllib.request
import zipfile
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "factors.csv"
BASE = "https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/"
FILES = {
    "FF5": "F-F_Research_Data_5_Factors_2x3_CSV.zip",
    "MOM": "F-F_Momentum_Factor_CSV.zip",
}


def fetch(name: str) -> pd.DataFrame:
    req = urllib.request.Request(BASE + FILES[name], headers={"User-Agent": "research script"})
    raw = urllib.request.urlopen(req, timeout=120).read()
    zf = zipfile.ZipFile(io.BytesIO(raw))
    text = zf.read(zf.namelist()[0]).decode("latin-1")
    rows = []
    header = None
    started = False
    for line in text.splitlines():
        parts = [p.strip() for p in line.split(",")]
        if not started:
            if parts and parts[0].isdigit() and len(parts[0]) == 6:
                started = True
            else:
                continue
        if len(parts[0]) != 6 or not parts[0].isdigit():
            break
        values = [float("nan") if p in ("", "-99.99") else float(p) for p in parts[1:]]
        if header is None:
            header = ["yyyymm"] + [f"{name}_{i}" for i in range(len(values))]
        if len(values) != len(header) - 1:
            continue  # malformed row, never shift a column left into another factor
        rows.append([int(parts[0])] + values)
    if not rows:
        raise RuntimeError(f"{name}: no monthly factor rows were parsed")
    d = pd.DataFrame(rows, columns=header)
    return d


def main() -> None:
    out = None
    for name in FILES:
        d = fetch(name)
        cols = d.columns[1:]
        if name == "FF5":
            d = d.rename(columns={cols[0]: "mkt_rf", cols[1]: "smb", cols[2]: "hml",
                                  cols[3]: "rmw", cols[4]: "cma", cols[5]: "rf"})
            keep = ["mkt_rf", "smb", "hml", "rmw", "cma", "rf"]
        else:
            d = d.rename(columns={cols[0]: "umd"})
            keep = ["umd"]
        d = d[["yyyymm"] + keep]
        out = d if out is None else out.merge(d, on="yyyymm", how="outer")
    out = out.sort_values("yyyymm")
    if len(out) < 1100:
        print(f"refusing to save: only {len(out)} months (expected 1100+)")
        return
    tmp = OUT.with_name(OUT.name + ".part")
    out.to_csv(tmp, index=False)
    os.replace(tmp, OUT)
    print(f"saved {len(out)} months, {out.yyyymm.min()} to {out.yyyymm.max()} -> {OUT}")
    print(out.tail(3).to_string(index=False))


if __name__ == "__main__":
    main()
