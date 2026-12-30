"""Put an as-filed share count on the same basis as a split-adjusted price.

A 10-K says "1,000,000,000 shares" because that was true on the cover date. The
price file says $120 because it has been adjusted for a 2-for-1 split since.
Book/market built from those two numbers is twice too small.

    adjusted_shares("AAPL", 6.1e9, "2013-12-31")  ->  1.7e11

That is not a bigger company. It is the same company counted in today's shares,
which is the only basis on which a split-adjusted price can be multiplied.

Usage:
    python3 tools/shares_basis.py --check     # known cases, plus the price test
    python3 tools/shares_basis.py --coverage  # how many tickers have a factor

The factor comes from cache/split_factors.parquet (tools/fetch_splits.py),
built from verified split events (Yahoo chart, Tiingo splitFactor, price-file
steps, overrides). A ticker with evidence and no split after 2009 has a written
factor of 1.0; a ticker with no usable evidence has a NaN factor and source
"unknown", so an unknown split can never silently count as 1.0.
"""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
FACTORS = ROOT / "cache" / "split_factors.parquet"

_table: pd.DataFrame | None = None
# Every fallback is counted, so a caller can print how often it happened.
stats = {"asked": 0, "unknown_ticker": 0, "ambiguous": 0, "no_split": 0, "factor": 0}


def _load() -> pd.DataFrame:
    global _table
    if _table is None:
        if not FACTORS.exists():
            raise SystemExit(f"no {FACTORS.relative_to(ROOT)}: run tools/fetch_splits.py")
        _table = pd.read_parquet(FACTORS)
        _table["ticker"] = _table["ticker"].str.upper()
        _table["valid_from"] = pd.to_datetime(_table["valid_from"], errors="coerce")
        _table["valid_to"] = pd.to_datetime(_table["valid_to"], errors="coerce")
    return _table


def cumulative_factor(ticker: str, day, cik=None) -> float:
    """The number to multiply an as-filed per-share figure on `day` by.

    Returns 1.0 for a ticker with no split after 2009, and NaN for a ticker the
    factor table does not know, or one where two companies share the symbol
    and no CIK was given. A silent 1.0 on an unknown ticker would hide a real
    split. Pass `cik` when it is known: one symbol can map to different CIKs in
    different index lists, and only the company's own spans apply to it.
    """
    stats["asked"] += 1
    d = pd.Timestamp(day).normalize()
    t = _load()
    rows = t[t["ticker"] == str(ticker).upper()]
    if cik is not None and str(cik).strip() and str(cik).strip().lower() != "nan":
        want = str(cik).split(".")[0].strip().zfill(10)
        own = rows[rows["cik"] == want]
        if not own.empty:
            rows = own
    if rows.empty:
        stats["unknown_ticker"] += 1
        return float("nan")
    spans = rows[((rows["valid_from"].isna()) | (rows["valid_from"] <= d))
                 & ((rows["valid_to"].isna()) | (d < rows["valid_to"]))]
    if spans.empty:
        # Before the first known basis: take the earliest span, which starts open.
        first = rows.sort_values("valid_from", na_position="first").iloc[0]
        spans = rows.loc[[first.name]]
    factors = spans["cumulative_split_factor"].dropna().unique()
    if len(factors) != 1:
        stats["ambiguous"] += 1
        return float("nan")
    f = float(factors[0])
    if f == 1.0:
        stats["no_split"] += 1
    else:
        stats["factor"] += 1
    return f


def adjusted_shares(ticker: str, shares_as_filed: float, day, cik=None) -> float:
    """An as-filed share count on today's split basis, or NaN if unknown."""
    if not np.isfinite(shares_as_filed) or shares_as_filed <= 0:
        return float("nan")
    f = cumulative_factor(ticker, day, cik)
    if not np.isfinite(f):
        return float("nan")
    return float(shares_as_filed) * f


def _shares_from_hf(cik: str, year: int) -> tuple[float, pd.Timestamp]:
    """As-filed shares and period end for one CIK and fiscal year, from hf_wide."""
    path = ROOT / "cache" / "hf_wide.parquet"
    if not path.exists():
        return float("nan"), pd.NaT
    d = pd.read_parquet(path, columns=["cik", "fiscal_year", "period_end", "shares_outstanding"])
    d["cik"] = d["cik"].astype(str).str.zfill(10)
    r = d[(d["cik"] == str(cik).zfill(10)) & (d["fiscal_year"] == year)].dropna(
        subset=["shares_outstanding"]).sort_values("period_end")
    if r.empty:
        return float("nan"), pd.NaT
    return float(r["shares_outstanding"].iloc[-1]), pd.Timestamp(r["period_end"].iloc[-1])


def check() -> int:
    t = _load()
    ciq = {"AAPL": "0000320193", "MSFT": "0000789019", "KO": "0000021344"}
    # A name with no split after 2009, for contrast, and one with a price file
    # so the printout is a real pair of years rather than an empty row.
    plain = next((tk for tk in ("PG", "JNJ", "PEP", "PG")
                  if ((t["ticker"] == tk) & t["confidence"].str.startswith("none")).any()),
                 "PG")
    print(f"company with no split after 2009: {plain}")
    print(f"{'ticker':7} {'year':5} {'shares as filed':>17} {'factor':>7} {'today basis':>16}  source")
    for ticker, cik in list(ciq.items()):
        for year in (2013, 2023):
            sh, end = _shares_from_hf(cik, year)
            f = cumulative_factor(ticker, end if pd.notna(end) else f"{year}-12-31")
            adj = sh * f if np.isfinite(sh) and np.isfinite(f) else float("nan")
            print(f"{ticker:7} {year:5} {sh:17,.0f} {f:7.0f} {adj:16,.0f}  hf_wide")
    cik = t.loc[t["ticker"] == plain, "cik"].iloc[0] if (t["ticker"] == plain).any() else ""
    for year in (2013, 2023):
        sh, end = _shares_from_hf(cik, year)
        if not np.isfinite(sh):
            print(f"{plain:7} {year:5} {'(no statement in hf_wide)':>17}")
            continue
        f = cumulative_factor(plain, end)
        print(f"{plain:7} {year:5} {sh:17,.0f} {f:7.0f} {sh * f:16,.0f}  hf_wide")

    # The price test. We hold no raw closes, so this asks the other question:
    # across a known split boundary, our adjusted series must NOT jump by the
    # split ratio. A jump near it means the file is not adjusted.
    print("\nprice continuity across each known split boundary (cache/daily_*.csv):")
    jumps, checked, missing = [], 0, 0
    # Only external split sources (Yahoo/Tiingo splits, checked overrides) are
    # expected to leave the adjusted series continuous. A price_step event is
    # read from close/adjClose itself, so the file's own factor may jump there.
    ext = t["source"].isin(["yahoo_splits", "tiingo_splitFactor"])
    ext |= t["source"].astype(str).str.startswith("override")
    bounds = t[ext & t["valid_from"].notna()][["ticker", "valid_from"]]
    for ticker, day in bounds.drop_duplicates().itertuples(index=False):
        path = ROOT / "cache" / f"daily_{ticker}.csv"
        if not path.exists():
            missing += 1
            continue
        p = pd.read_csv(path)
        p["date"] = pd.to_datetime(p["date"], errors="coerce", utc=True).dt.tz_localize(None)
        p = p.dropna(subset=["date"]).sort_values("date")
        before = p[p["date"] < day]
        after = p[p["date"] >= day]
        if before.empty or after.empty:
            continue
        a, b = float(before["adjClose"].iloc[-1]), float(after["adjClose"].iloc[0])
        if a <= 0 or b <= 0:
            continue
        checked += 1
        r = b / a
        if r > 1.5 or r < 0.67:
            jumps.append((ticker, day, r))
    print(f"  boundaries checked in our files: {checked}; no price file: {missing}")
    print(f"  files that jump 1.5x or more across a split boundary: {len(jumps)}")
    for ticker, day, r in jumps[:8]:
        print(f"    {ticker} {day:%Y-%m-%d} ratio {r:.2f}")
    print(f"  lookups: {stats['asked']} asked, {stats['factor']} with a real factor, "
          f"{stats['no_split']} unchanged, {stats['unknown_ticker']} unknown ticker, "
          f"{stats['ambiguous']} ambiguous")

    # The span table must be contiguous and end at a factor of 1.0.
    ok, bad, worst = _internal_consistency()
    print(f"\nspan tables well formed (contiguous, last factor 1.0): {ok:,}; "
          f"{bad:,} malformed")
    for cik, ticker, why, val in worst[:5]:
        print(f"    {ticker} cik {cik}: {why} ({val})")

    def cik_for(tk):
        rows = t[t["ticker"] == tk].sort_values("cik")
        return str(rows["cik"].iloc[0]) if len(rows) else None

    # Checked spans from verified sources: CRM 4:1, NABL/MAT/AEO/XEC none,
    # IVT 1:10 reverse, VFC 4:1 x 1.062 spin basis, NBR 1:50 reverse,
    # CMG 50:1 on 2024-06-26, COP 2012 spin basis, MCHP 2:1 in 2021.
    cases = [("CRM", "2013-01-31", 4.0, "0001108524"),
             ("CRM", "2014-07-01", 1.0, "0001108524"),
             ("NABL", "2025-07-01", 1.0, "0001834488"),
             ("IVT", "2021-01-01", 0.1, "0001307748"),
             ("VFC", "2012-12-29", 4.248, "0000103379"),
             ("MAT", "2012-12-29", 1.0, "0000063276"),
             ("NBR", "2012-12-29", 0.02, "0001163739"),
             ("CMG", "2024-06-25", 50.0, cik_for("CMG")),
             ("CMG", "2024-06-26", 1.0, cik_for("CMG")),
             ("CMG", "2025-07-01", 1.0, cik_for("CMG")),
             ("AEO", "2012-12-29", 1.0, cik_for("AEO")),
             ("XEC", "2012-12-29", 1.0, cik_for("XEC")),
             ("COP", "2011-12-29", 1311791 / 1000000, cik_for("COP")),
             ("MCHP", "2020-12-29", 2.0, cik_for("MCHP"))]
    bad_factors = []
    for ticker, day, want, cik in cases:
        got = cumulative_factor(ticker, day, cik)
        if not np.isfinite(got) or abs(got - want) > 1e-6:
            bad_factors.append((ticker, day, want, got))
    for ticker, day, want, got in bad_factors:
        print(f"    FAIL split factor {ticker} {day}: got {got}, want {want}")
    print(f"checked span cases: {len(cases) - len(bad_factors)} of {len(cases)} pass")

    # A share count labelled `ok` by the source can still be shares issued
    # rather than shares outstanding. Say so where the two counts disagree
    # strongly, because market value would be wrong by the difference.
    alt = _issued_vs_weighted("0000021344", 2023)
    if alt:
        print(f"\nKO 2023: shares_outstanding {alt[0]:,.0f} vs basic weighted {alt[1]:,.0f} "
              f"({alt[0] / alt[1]:.2f}x). The source marks the first `ok`; take the "
              "weighted count when the two differ this much.")
    return 0 if not jumps and not bad_factors else 1


def _internal_consistency():
    """Check every known ticker-CIK span table is contiguous and ends at 1.0."""
    d = pd.read_parquet(ROOT / "cache" / "split_factors.parquet")
    d = d[d["source"] != "unknown"]
    d["valid_from"] = pd.to_datetime(d["valid_from"], errors="coerce").dt.normalize()
    d["valid_to"] = pd.to_datetime(d["valid_to"], errors="coerce").dt.normalize()
    ok = bad = 0
    worst = []
    for (ticker, cik), g in d.groupby(["ticker", "cik"]):
        g = g.sort_values("valid_from", na_position="first")
        f = pd.to_numeric(g["cumulative_split_factor"], errors="coerce")
        why = ""
        if not np.isfinite(f).all() or (f <= 0).any():
            why = "non-positive or NaN factor"
        elif abs(float(f.iloc[-1]) - 1.0) > 1e-9:
            why = f"last factor {float(f.iloc[-1]):g}"
        elif len(g) > 1 and pd.notna(g["valid_from"].iloc[0]):
            why = "first span has a start date"
        elif pd.notna(g["valid_to"].iloc[-1]):
            why = "last span has an end date"
        else:
            for i in range(len(g) - 1):
                if pd.isna(g["valid_to"].iloc[i]) or pd.isna(g["valid_from"].iloc[i + 1]):
                    why = "gap or open middle boundary"
                    break
                if g["valid_to"].iloc[i] != g["valid_from"].iloc[i + 1]:
                    why = "discontiguous boundaries"
                    break
        if why:
            bad += 1
            if len(worst) < 5:
                worst.append((cik, ticker, why, 0.0))
        else:
            ok += 1
    return ok, bad, worst


def _issued_vs_weighted(cik: str, year: int):
    """(shares_outstanding, shares_basic_weighted) for one CIK and year, or None."""
    path = ROOT / "cache" / "hf_wide.parquet"
    if not path.exists():
        return None
    d = pd.read_parquet(path, columns=["cik", "fiscal_year", "period_end",
                                       "shares_outstanding", "shares_basic_weighted"])
    d["cik"] = d["cik"].astype(str).str.zfill(10)
    r = d[(d["cik"] == cik) & (d["fiscal_year"] == year)].dropna(
        subset=["shares_outstanding", "shares_basic_weighted"]).sort_values("period_end")
    if r.empty:
        return None
    return float(r["shares_outstanding"].iloc[-1]), float(r["shares_basic_weighted"].iloc[-1])


def coverage() -> int:
    t = _load()
    known = t[t["source"] != "unknown"]
    real = known[known["cumulative_split_factor"] != 1.0]["ticker"].nunique()
    unk = t.loc[t["source"] == "unknown", "ticker"].nunique()
    print(f"tickers in the table: {t.ticker.nunique():,}")
    print(f"  with a real factor after 2009: {real:,}")
    print(f"  unchanged: {known.ticker.nunique() - real:,}")
    print(f"  unknown split data: {unk:,}")
    print(f"spans by confidence: {t.confidence.value_counts().to_dict()}")
    return 0


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--coverage", action="store_true")
    a = ap.parse_args()
    _load()
    if a.check:
        raise SystemExit(check())
    raise SystemExit(coverage())


if __name__ == "__main__":
    main()
