"""Repair membership CIKs that point at the wrong company.

Two faults put a wrong CIK on a membership row:

* the ticker now belongs to a new company (XOM's 2026 holding company, CIK
  2115436, has no history), and
* the saved CIK was never the issuer at all (GME's row says 1360490, but
  GameStop files under 1326380).

Either way the row has no facts, so the name silently leaves the panel. This
tool finds each such row, takes the company name from the dated index change
log, looks the name up in SEC's public CIK list, and keeps the candidate that
has annual Assets facts inside the years the name was a member. It writes every
decision to data/cik_history.csv and changes a CIK only when the choice is
clear.

Usage:
    python3 tools/fix_cik_history.py            # report only
    python3 tools/fix_cik_history.py --write    # update the membership files
"""
from __future__ import annotations

import argparse
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
CACHE = ROOT / "cache"
LOOKUP = Path("/tmp/cik_lookup.txt")

SETS = [("S&P 500", ROOT / "sp500_membership.csv"),
        ("S&P 400", DATA / "sp400_membership.csv"),
        ("S&P 600", DATA / "sp600_membership.csv")]


SUFFIX = {"INC", "INCORPORATED", "CORP", "CORPORATION", "CO", "COMPANY", "HOLDINGS",
          "HOLDING", "GROUP", "THE", "LTD", "LIMITED", "PLC", "NV", "SA", "AG",
          "CLASS", "A", "B", "C", "COM", "NEW", "DEL"}


def norm_name(s: str) -> str:
    """Upper case, letters and digits only, single spaces."""
    s = re.sub(r"[^A-Z0-9 ]+", " ", str(s).upper())
    return re.sub(r"\s+", " ", s).strip()


def token_key(s: str) -> str:
    """The name as a sorted set of words, with the legal form words removed.

    SEC writes "BARD C R INC" where the index log writes "C. R. Bard Inc", so
    the word order and the legal suffix must not decide a match.
    """
    words = sorted({w for w in norm_name(s).split() if w not in SUFFIX and len(w) > 1})
    return " ".join(words)


def load_lookup() -> tuple[dict[str, list[str]], dict[str, list[str]]]:
    """({exact name: [cik]}, {word set: [cik]}) from SEC's cik-lookup-data.txt."""
    if not LOOKUP.exists():
        raise SystemExit("run first: fetch https://www.sec.gov/Archives/edgar/"
                         "cik-lookup-data.txt to /tmp/cik_lookup.txt")
    exact: dict[str, list[str]] = {}
    words: dict[str, list[str]] = {}
    with LOOKUP.open(encoding="latin-1") as fh:
        for line in fh:
            parts = line.rstrip("\n").split(":")
            if len(parts) < 3 or not parts[1]:
                continue
            name, cik = parts[0], parts[1].strip().zfill(10)
            exact.setdefault(norm_name(name), []).append(cik)
            key = token_key(name)
            if key:
                words.setdefault(key, []).append(cik)
    return exact, words


def load_coverage() -> pd.DataFrame:
    """One row per (cik, year) that has an annual total-assets fact."""
    h = pd.read_parquet(CACHE / "hf_slim.parquet", columns=["cik", "tag", "period_end"])
    h = h[h["tag"] == "Assets"].copy()
    h["year"] = pd.to_datetime(h["period_end"], errors="coerce").dt.year
    h = h.dropna(subset=["year"])
    h = h[(h["year"] >= 2009) & (h["year"] <= 2026)]
    return h[["cik", "year"]].drop_duplicates()


def load_names() -> dict[str, list[str]]:
    """{ticker: [company names]} from the dated change log and the S&P 600 file."""
    out: dict[str, list[str]] = {}

    def add(tk: str, name: str) -> None:
        tk, name = str(tk).strip().upper(), str(name).strip()
        if not tk or not name:
            return
        out.setdefault(tk, [])
        if name not in out[tk]:
            out[tk].append(name)

    path = DATA / "membership_changes.csv"
    if path.exists():
        ch = pd.read_csv(path, dtype=str).fillna("")
        for tk, nm in zip(ch["ticker"], ch["company"]):
            add(tk, nm)
    six = DATA / "sp600_membership.csv"
    if six.exists():
        s6 = pd.read_csv(six, dtype=str).fillna("")
        if "name" in s6:
            for tk, nm in zip(s6["ticker"], s6["name"]):
                add(tk, nm)
    nm_path = DATA / "index_names.csv"
    if nm_path.exists():
        ix = pd.read_csv(nm_path, dtype=str).fillna("")
        if {"ticker", "company"} <= set(ix):
            for tk, nm in zip(ix["ticker"], ix["company"]):
                add(tk, nm)
    # The current SEC ticker file covers names that were already in the index at
    # the start of the change log (XOM joined in 1958, so no event names it).
    cur = CACHE / "company_tickers.json"
    if cur.exists():
        import json
        try:
            for row in json.loads(cur.read_text()).values():
                add(row.get("ticker", ""), row.get("title", ""))
        except (ValueError, OSError) as exc:
            print(f"company_tickers.json not read: {type(exc).__name__}")
    return out


FACT_DIR = Path("/tmp/cikfacts")


def fetch_facts(ciks: list[str]) -> int:
    """Download SEC companyfacts for these CIKs, once, and return the count.

    The slim Hugging Face extract holds only the CIKs that were in our files,
    which are the wrong ones. The right CIK for a delisted name is not in it,
    so its facts must come from SEC directly before it can be scored.
    """
    import sys
    sys.path.insert(0, str(ROOT / "tools"))
    from sec_helpers import sec_get

    FACT_DIR.mkdir(parents=True, exist_ok=True)
    got = 0
    for i, cik in enumerate(ciks, 1):
        path = FACT_DIR / f"{cik}.json"
        if path.exists() and path.stat().st_size > 1000:
            continue
        try:
            r = sec_get(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik}.json")
            if r.status_code == 200 and r.content[:1] == b"{":
                path.write_bytes(r.content)
                got += 1
            else:
                path.write_text("{}")
                print(f"  {cik}: HTTP {r.status_code}, no facts")
        except Exception as exc:  # the network can fail per name; keep going
            print(f"  {cik}: {type(exc).__name__}")
        if i % 50 == 0:
            print(f"  fetched {i}/{len(ciks)}", flush=True)
    return got


def fetch_coverage() -> dict[str, list[int]]:
    """{cik: [year]} of annual Assets facts in the downloaded facts files."""
    import json
    out: dict[str, list[int]] = {}
    if not FACT_DIR.exists():
        return out
    for path in FACT_DIR.glob("*.json"):
        try:
            d = json.loads(path.read_text())
        except (ValueError, OSError):
            continue
        rows = d.get("facts", {}).get("us-gaap", {}).get("Assets", {}).get("units", {})
        years = set()
        for unit in rows.values():
            for fact in unit:
                end = fact.get("end", "")
                if len(end) >= 4 and end[4:6] in ("12", "09", "06", "03"):
                    years.add(int(end[:4]))
        if years:
            out[path.stem] = sorted(years)
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true", help="update the membership files")
    ap.add_argument("--fetch", action="store_true",
                    help="download SEC facts for the candidate CIKs first")
    ap.add_argument("--min-years", type=int, default=3,
                    help="fewest annual assets facts a candidate needs")
    args = ap.parse_args()

    cov = load_coverage()
    by_cik = cov.groupby("cik")["year"].apply(lambda s: sorted(set(s))).to_dict()
    exact, words = load_lookup()
    names = load_names()
    print(f"CIK list: {len(exact):,} names; facts coverage: {len(by_cik):,} CIKs")

    if args.fetch:
        # A token match can pull in dozens of unrelated companies, so exact
        # names win and the word-set match is the fallback for one name only.
        wanted: set[str] = set()
        for tk in names:
            for nm in names[tk][:4]:
                hit = exact.get(norm_name(nm), []) or words.get(token_key(nm), [])[:2]
                wanted.update(hit)
        wanted -= set(by_cik)
        todo = sorted(wanted)[:700]
        print(f"{len(wanted):,} candidate CIKs have no facts on disk; fetching {len(todo)}")
        print(f"  downloaded {fetch_facts(todo)}")
        for cik, years in fetch_coverage().items():
            by_cik[cik] = sorted(set(by_cik.get(cik, [])) | set(years))

    rows, changed = [], 0
    for label, path in SETS:
        m = pd.read_csv(path, dtype=str).fillna("")
        m["cik"] = m["cik"].str.replace(r"\.0$", "", regex=True).str.strip().str.zfill(10)
        m["cik"] = m["cik"].replace("0000000000", "")
        start = pd.to_datetime(m["start_date"], errors="coerce").dt.year
        end = pd.to_datetime(m["end_date"], errors="coerce").dt.year.fillna(2026)
        end = end.clip(upper=2026)
        fixed = 0
        for i, ticker in m["ticker"].str.upper().items():
            old = m.at[i, "cik"]
            lo = int(start.get(i, 2009)) if pd.notna(start.get(i)) else 2009
            hi = int(end.get(i, 2026))
            lo = max(lo, 2009)
            if hi < lo:
                continue
            years = set(range(lo, hi + 1))
            # A name that was a member for one year cannot have three facts.
            need = min(args.min_years, max(len(years), 1))
            have = set(by_cik.get(old, [])) & years
            if len(have) >= need:
                continue  # this CIK already holds the company
            cands: dict[str, int] = {}
            for nm in names.get(ticker, [])[:6]:
                # Exact normalised name only. A word-set match put HSN Inc on
                # Match Group's CIK, and a wrong CIK is worse than an empty one:
                # it would silently pull another company's numbers into the panel.
                found = list(exact.get(norm_name(nm), []))
                for cik in found:
                    cover = len(set(by_cik.get(cik, [])) & years)
                    if cover >= need:
                        cands[cik] = max(cands.get(cik, 0), cover)
            best = None
            if cands:
                ranked = sorted(cands.items(), key=lambda kv: -kv[1])
                top, second = ranked[0], (ranked[1] if len(ranked) > 1 else (None, -1))
                if top[1] - second[1] >= 2:
                    best = top
            rows.append({
                "ticker": ticker, "index": label, "cik_old": old,
                "cik_new": best[0] if best else "",
                "name": "; ".join(names.get(ticker, []))[:120],
                "first_year": lo, "last_year": hi,
                "old_years": len(have),
                "new_years": best[1] if best else 0,
                "need": need,
                "candidates": len(cands),
                "confidence": ("single candidate" if len(cands) == 1
                               else f"best of {len(cands)} by coverage"),
                "decision": "fixed" if best else ("ambiguous" if len(cands) > 1 else "no match"),
            })
            if best:
                m.at[i, "cik"] = best[0]
                fixed += 1
        if args.write and fixed:
            m.to_csv(path, index=False)
        print(f"{label}: {fixed} CIKs repaired, {len(m)} rows")
        changed += fixed

    out = pd.DataFrame(rows)
    DATA.mkdir(exist_ok=True)
    if args.write:
        # Keep earlier decisions: a repaired row passes on the next run and
        # would otherwise vanish from the record of what was changed.
        old = DATA / "cik_history.csv"
        if old.exists():
            prev = pd.read_csv(old, dtype=str).fillna("")
            out = (pd.concat([prev, out.astype(str)], ignore_index=True)
                     .drop_duplicates(["ticker", "index"], keep="last"))
        out.to_csv(old if old.parent.exists() else DATA / "cik_history.csv", index=False)
    print(out["decision"].value_counts().to_dict())
    print(f"{changed} rows repaired; wrote data/cik_history.csv" if args.write
          else f"{changed} rows would be repaired; rerun with --write")
    left = out[out["decision"] != "fixed"]
    print(f"{len(left)} rows still wrong: {', '.join(left['ticker'].head(25))}")


if __name__ == "__main__":
    main()
