"""Split factors, so an as-filed share count can meet a split-adjusted price.

A filing states shares as of the day it was made. Every price series in
cache/daily_*.csv is adjusted for splits since. Multiply the two and the
market value is wrong by the cumulative split factor: Apple's 2013 share count
against a price adjusted for the 2014 seven-for-one and the 2020 four-for-one
gives a 2013 market value 28 times too small.

Source: ZipLime/corporate-actions (Apache-2.0), built from SEC XBRL. It recovers
a split from the trace it leaves in restated per-share figures, so a split has a
window, not a day. The `adjustment_factors` table turns that into spans, which is
what this file keeps.

Usage:
    python3 tools/fetch_splits.py              # download if needed, then write the cache
    python3 tools/fetch_splits.py --check      # read the cache back and report coverage
    python3 tools/fetch_splits.py --download   # download only

Limits, stated once here and printed by --check:
  * A split before 2009 is invisible (XBRL starts in 2009 Q1). The factor is
    still right for a 2010+ date, because a 2006 split is already inside the
    price basis we hold.
  * A span starts at the first filing that used the new basis, not at the
    exchange date. A split window is usually one quarter wide.
  * 164 of the 1,187 factor spans in the saved table are `low` confidence,
    inferred from two or three restated figures. They are kept and labelled,
    not dropped.
  * A checked span in data/split_overrides.csv replaces the inferred spans for
    that ticker. The CSV holds the reason for each override.
"""
import argparse
import io
from pathlib import Path

import numpy as np
import pandas as pd
import requests

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "cache" / "split_factors.parquet"
OVERRIDES = ROOT / "data" / "split_overrides.csv"
RAW_DIR = Path("/tmp/corp")
BASE = "https://huggingface.co/datasets/ZipLime/corporate-actions/resolve/main/"
FILES = {"factors": "data/adjustment_factors/part-00000.parquet",
         "splits": "data/splits/part-00000.parquet"}
MEMBERSHIP = [ROOT / "sp500_membership.csv",
              ROOT / "data" / "sp400_membership.csv",
              ROOT / "data" / "sp600_membership.csv"]
DATASET_DATE = "2026-12-07"


def download(force: bool = False) -> dict[str, Path]:
    """Fetch the two parquet files this tool needs, once."""
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    out = {}
    for name, path in FILES.items():
        local = RAW_DIR / f"{name}.parquet"
        if local.exists() and not force and local.stat().st_size > 1000:
            out[name] = local
            continue
        r = requests.get(BASE + path, timeout=120)
        r.raise_for_status()
        local.write_bytes(r.content)
        out[name] = local
        print(f"downloaded {name}: {len(r.content) / 1e6:.2f} MB")
    return out


def tickers_by_cik() -> pd.DataFrame:
    """{ticker, cik} from the three membership files, CIK as 10 digits."""
    rows = []
    for path in MEMBERSHIP:
        if not path.exists():
            print(f"note: {path.name} is missing, its names are not mapped")
            continue
        d = pd.read_csv(path, dtype=str).fillna("")
        d["ticker"] = d["ticker"].str.upper().str.strip()
        d["cik"] = d["cik"].str.split(".").str[0].str.strip()
        rows.append(d.loc[d["ticker"] != "", ["ticker", "cik"]])
    m = pd.concat(rows, ignore_index=True)
    m = m[m["cik"] != ""].drop_duplicates(["ticker", "cik"])
    m["cik"] = m["cik"].str.zfill(10)
    return m


def apply_overrides(out: pd.DataFrame) -> pd.DataFrame:
    """Replace a ticker's inferred spans with checked spans from the CSV.

    The source infers splits from restated per-share figures, so a restatement
    can look like a split. A checked override in data/split_overrides.csv
    replaces every span for that ticker and CIK, with the reason kept in the
    file. If the source is downloaded again, the override still wins.
    """
    if not OVERRIDES.exists():
        return out
    o = pd.read_csv(OVERRIDES, dtype=str).fillna("")
    if o.empty:
        return out
    o["ticker"] = o["ticker"].str.upper().str.strip()
    o["cik"] = o["cik"].str.strip().str.zfill(10)
    o["valid_from"] = pd.to_datetime(o["valid_from"].replace("", None), errors="coerce")
    o["valid_to"] = pd.to_datetime(o["valid_to"].replace("", None), errors="coerce")
    o["cumulative_split_factor"] = pd.to_numeric(o["cumulative_split_factor"], errors="coerce")
    o["splits_after"] = pd.to_numeric(o["splits_after"], errors="coerce").astype(int)
    o["source"] = "override (data/split_overrides.csv)"
    keys = set(o["ticker"] + "|" + o["cik"])
    out = out.loc[~(out["ticker"] + "|" + out["cik"]).isin(keys)].copy()
    cols = ["ticker", "cik", "valid_from", "valid_to", "cumulative_split_factor",
            "splits_after", "confidence", "source"]
    print(f"overrides: replaced {len(o)} span rows for {o['ticker'].nunique()} tickers "
          f"from {OVERRIDES.relative_to(ROOT)}")
    return pd.concat([out, o[cols]], ignore_index=True)


def build(raw: dict[str, Path]) -> pd.DataFrame:
    factors = pd.read_parquet(raw["factors"])
    factors["cik"] = factors["cik"].astype(str).str.zfill(10)
    factors["valid_from"] = pd.to_datetime(factors["valid_from"], errors="coerce")
    factors["valid_to"] = pd.to_datetime(factors["valid_to"], errors="coerce")
    factors = factors[["cik", "valid_from", "valid_to", "cumulative_split_factor",
                       "splits_after", "confidence"]]

    m = tickers_by_cik()
    out = m.merge(factors, on="cik", how="left")
    out["source"] = np.where(out["cumulative_split_factor"].notna(),
                             f"ZipLime/corporate-actions {DATASET_DATE}", "none")
    # A ticker whose CIK is absent from the factor table has no split after
    # 2009, so the factor is 1.0. Write that row: then "no row" means "unknown
    # ticker" and the two can never be confused.
    none = out["cumulative_split_factor"].isna()
    out.loc[none, ["valid_from", "valid_to", "cumulative_split_factor",
                   "splits_after", "confidence"]] = [
        pd.NaT, pd.NaT, 1.0, 0, "none (no split after 2009)"]
    out.loc[none, "source"] = "none"
    out = apply_overrides(out)
    out = out.sort_values(["ticker", "cik", "valid_from"], na_position="first")

    # Two tickers that share a CIK (a rename) get the same spans. That is
    # correct: the split factor belongs to the company, not the symbol.
    OUT.parent.mkdir(parents=True, exist_ok=True)
    out.to_parquet(OUT, index=False)
    return out


def check() -> int:
    if not OUT.exists():
        print(f"FAIL no {OUT.relative_to(ROOT)}: run without --check first")
        return 1
    d = pd.read_parquet(OUT)
    real = d["source"] != "none"
    print(f"rows {len(d):,}, tickers {d.ticker.nunique():,}, CIKs {d.cik.nunique():,}")
    print(f"tickers with a real factor: {d.loc[real, 'ticker'].nunique():,}")
    print(f"tickers with no split after 2009 (factor 1.0): {(~real).sum():,} rows")
    print(f"spans by confidence: {d.confidence.value_counts().to_dict()}")
    # A ticker must not have two CIKs whose spans cover the same day, or a
    # lookup could take either factor. Count any that do.
    clash = 0
    for ticker, g in d[real].groupby("ticker"):
        g = g.sort_values("valid_from", na_position="first")
        prev_end, prev_cik = None, None
        for r in g.itertuples():
            start = r.valid_from if pd.notna(r.valid_from) else pd.Timestamp("1990-01-01")
            if prev_end is not None and prev_cik != r.cik and start < prev_end:
                clash += 1
            prev_end = r.valid_to if pd.notna(r.valid_to) else pd.Timestamp("2100-01-01")
            prev_cik = r.cik
    print(f"tickers where two CIKs claim the same day: {clash}")
    for t in ("AAPL", "KO", "MSFT"):
        rows = d[(d.ticker == t) & real]
        print(f"  {t}: " + (", ".join(
            f"{r.valid_from.date() if pd.notna(r.valid_from) else 'before'} to "
            f"{r.valid_to.date() if pd.notna(r.valid_to) else 'today'} = x{r.cumulative_split_factor:g}"
            for r in rows.itertuples()) or "no real factor row"))
    return 0


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--download", action="store_true")
    ap.add_argument("--force", action="store_true", help="download again")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    if a.check:
        raise SystemExit(check())
    raw = download(force=a.force)
    if a.download:
        return
    out = build(raw)
    real = out["source"] != "none"
    print(f"wrote {OUT.relative_to(ROOT)}: {len(out):,} rows, "
          f"{out.loc[real, 'ticker'].nunique():,} tickers with a real factor, "
          f"{out.loc[~real, 'ticker'].nunique():,} with none after 2009")
    print(f"{out.cik.nunique():,} CIKs, spans by confidence {out.confidence.value_counts().to_dict()}")


if __name__ == "__main__":
    main()
