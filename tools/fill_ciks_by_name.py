"""Fill the CIKs of names that left the index, using company names.

SEC's company_tickers.json lists only companies that file today, so the 238
membership rows for delisted names stay empty. Two free files close part of
that gap:

- data/membership_changes.csv has a company name beside each added and removed
  ticker (Zenodo 7789601).
- cik-lookup-data.txt from SEC lists every filer by name and CIK, but has no
  ticker column.

So a match is made on the normalised company name, never on a guess: the name
in the index event log must equal the name in the SEC list after removing the
usual suffixes and punctuation. A name that matches two filers is left empty
and printed.

Usage:
    python3 tools/fill_ciks_by_name.py --dry-run
    python3 tools/fill_ciks_by_name.py
    python3 tools/fill_ciks_by_name.py --check
"""
from __future__ import annotations

import argparse
import re
from collections import defaultdict
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
LOOKUP = Path("/tmp/cik_lookup.txt")
NAMES_OUT = ROOT / "data" / "index_names.csv"
MISSING = ROOT / "cache" / "missing_ciks.csv"

MEMBERSHIPS = [
    ("S&P 500", ROOT / "sp500_membership.csv"),
    ("S&P 400", ROOT / "data" / "sp400_membership.csv"),
    ("S&P 600", ROOT / "data" / "sp600_membership.csv"),
]

# Words that do not name a company, so the match ignores them. Order matters:
# the longest forms go first.
SUFFIX = re.compile(
    r"\b(INCORPORATED|INC|CORPORATION|CORP|COMPANY|CO|LIMITED|LTD|LLC|L L C|PLC|"
    r"HOLDING|HOLDINGS|GROUP|THE|NV|SA|AG|SE|TRUST|CLASS [A-Z]|COM|NEW|DEL)\b")


def norm(s: str) -> str:
    """A company name with case, punctuation and legal suffixes removed."""
    s = str(s).upper()
    s = s.replace("&", " AND ")
    s = re.sub(r"[^A-Z0-9 ]+", " ", s)
    s = SUFFIX.sub(" ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def read_lookup() -> dict[str, list[str]]:
    """normalised name -> list of CIKs, from the SEC name and CIK file."""
    if not LOOKUP.exists():
        raise SystemExit(f"{LOOKUP} not found; download cik-lookup-data.txt from SEC")
    out: dict[str, list[str]] = defaultdict(list)
    with LOOKUP.open("r", encoding="latin-1") as fh:
        for line in fh:
            parts = line.rstrip("\n").split(":")
            if len(parts) < 2 or not parts[1].strip().isdigit():
                continue
            key = norm(parts[0])
            if key:
                out[key].append(parts[1].strip().zfill(10))
    return out


def event_names() -> dict[str, str]:
    """ticker -> the company name from its most recent index event."""
    path = ROOT / "data" / "membership_changes.csv"
    if not path.exists():
        return {}
    ev = pd.read_csv(path, dtype=str).fillna("")
    ev = ev.sort_values("date")
    return {r.ticker: r.company for r in ev.itertuples() if r.company}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--check", action="store_true",
                    help="only report names in the panels that still have no CIK")
    args = ap.parse_args()

    if args.check:
        # Check each panel against its own membership list. The same ticker can
        # have a CIK in one index and be a blank row in another (JCP/RRD).
        pairs = [
            (ROOT / "data" / "panel.csv", ROOT / "sp500_membership.csv"),
            (ROOT / "data" / "panel_mid.csv", ROOT / "data" / "sp400_membership.csv"),
        ]
        bad: set[str] = set()
        for panel, membership in pairs:
            if not (panel.exists() and membership.exists()):
                continue
            names = set(pd.read_csv(panel, usecols=["ticker"])["ticker"]
                        .astype(str).str.upper())
            m = pd.read_csv(membership, dtype=str).fillna("")
            for t, c in zip(m["ticker"].str.upper(), m["cik"]):
                if t in names and str(c).strip() in ("", "nan", "None"):
                    bad.add(f"{panel.stem}:{t}")
        print(f"panel names with no CIK: {len(bad)}"
              + (f" ({', '.join(sorted(bad)[:10])})" if bad else ""))
        raise SystemExit(0 if not bad else 1)

    lookup = read_lookup()
    print(f"SEC name list: {sum(len(v) for v in lookup.values()):,} rows, "
          f"{len(lookup):,} distinct normalised names")
    ev = event_names()

    names_rows, filled, ambiguous, unknown = [], [], [], []
    for index, path in MEMBERSHIPS:
        m = pd.read_csv(path, dtype=str).fillna("")
        changed = 0
        for i, row in m.iterrows():
            if str(row.get("cik", "")).strip() not in ("", "nan", "None"):
                continue
            ticker = str(row["ticker"]).upper()
            company = ev.get(ticker) or str(row.get("name", ""))
            names_rows.append({"ticker": ticker, "index": index, "company": company,
                               "cik": ""})
            key = norm(company)
            cands = lookup.get(key, []) if key else []
            if len(cands) == 1:
                m.at[i, "cik"] = cands[0]
                names_rows[-1]["cik"] = cands[0]
                filled.append((index, ticker, company, cands[0]))
                changed += 1
            elif len(cands) > 1:
                ambiguous.append((index, ticker, company, len(cands)))
            else:
                unknown.append((index, ticker, company))
        if changed and not args.dry_run:
            m.to_csv(path, index=False)
        print(f"{index}: {changed} CIKs filled")

    if not args.dry_run:
        NAMES_OUT.parent.mkdir(parents=True, exist_ok=True)
        pd.DataFrame(names_rows).to_csv(NAMES_OUT, index=False)
        print(f"wrote {NAMES_OUT.relative_to(ROOT)}: {len(names_rows)} rows")

    print(f"filled {len(filled)}, ambiguous {len(ambiguous)}, name not in SEC list {len(unknown)}"
          + (" (dry run, nothing written)" if args.dry_run else ""))
    for label, rows in (("FILLED", filled), ("AMBIGUOUS", ambiguous), ("NOT FOUND", unknown)):
        print(f"\n{label} (first 10):")
        for r in rows[:10]:
            print("  ", " | ".join(str(x) for x in r))

    # Leftovers are written so the next pass has a work list.
    if not args.dry_run:
        MISSING.parent.mkdir(parents=True, exist_ok=True)
        pd.DataFrame([{"index": i, "ticker": t, "company": c} for i, t, c in unknown]
                     + [{"index": i, "ticker": t, "company": c} for i, t, c, _n in ambiguous]
                     ).to_csv(MISSING, index=False)
        print(f"\nwrote {MISSING.relative_to(ROOT)}: {len(unknown) + len(ambiguous)} rows "
              "that still need a CIK")


if __name__ == "__main__":
    main()
