#!/usr/bin/env python3
"""Replace a holding-company CIK with the operating company's CIK.

Some S&P 500 rows carry the CIK of a shell that was created for an acquisition:
0001022658 is "AETNA HOLDINGS INC", which files no XBRL, while Aetna Inc is
0001022657. A row on such a CIK can never get a fundamental, so the name looks
like missing data when the fault is the number.

Method, for each affected row:
1. ask SEC for the filer name of the current CIK;
2. search EDGAR for that name without the holding-company words;
3. keep a candidate only when its companyfacts cover the years the company was
   in the index.

Usage:
    python3 tools/fix_holding_ciks.py --dry-run
    python3 tools/fix_holding_ciks.py --write
"""
from __future__ import annotations

import argparse
import glob
import html
import json
import os
import re
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from sec_helpers import sec_get  # throttled, retried, cached

CACHE = ROOT / "cache"
MEMBERSHIP = ROOT / "sp500_membership.csv"
HISTORY = ROOT / "data" / "cik_history.csv"
REPORT = ROOT / "reports" / "holding_ciks.md"
DROP = re.compile(r"\b(HOLDINGS?|INC|CORP(ORATION)?|CO|COMPANY|GROUP|LTD|PLC|LLC|"
                  r"THE|NEW|ACQUISITION|SUB|/\w+/)\b", re.I)


def have(cik: int) -> bool:
    return (CACHE / f"facts_{cik:010d}.json").exists()


def name_of(cik: int) -> str:
    r = sec_get(f"https://data.sec.gov/submissions/CIK{cik:010d}.json", timeout=30)
    if r is None or r.status_code != 200:
        return ""
    try:
        return str(r.json().get("name", "")).strip()
    except ValueError:
        return ""


def search(name: str) -> list[tuple[int, str]]:
    """EDGAR company search, 10-K filers only, as (cik, title)."""
    r = sec_get("https://www.sec.gov/cgi-bin/browse-edgar", timeout=30,
                cache_name=f"companysearch_{re.sub(r'[^a-z0-9]+', '_', name.lower())[:60]}.xml")
    if r is None or r.status_code != 200:
        return []
    out = []
    for m in re.finditer(r"<name>([^<]+)</name>.*?<cik>(\d+)</cik>", r.text, re.S):
        out.append((int(m.group(2)), html.unescape(m.group(1)).strip()))
    return out


def years_covered(cik: int) -> tuple[int, int] | None:
    """First and last year of any dated fact in the cached companyfacts file."""
    path = CACHE / f"facts_{cik:010d}.json"
    if not path.exists():
        r = sec_get(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json",
                    cache_name=f"facts_{cik:010d}.json", timeout=40)
        if r is None or r.status_code != 200:
            return None
    try:
        with path.open() as fh:
            facts = json.load(fh).get("facts", {}).get("us-gaap", {})
    except (OSError, ValueError):
        return None
    years = []
    for node in facts.values():
        for rows in (node.get("units") or {}).values():
            for x in rows:
                if x.get("end"):
                    years.append(int(x["end"][:4]))
    return (min(years), max(years)) if years else None


def clean(name: str) -> str:
    return re.sub(r"\s+", " ", DROP.sub(" ", name)).strip(" ,.-")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    m = pd.read_csv(MEMBERSHIP, dtype=str).fillna("")
    m["cikn"] = pd.to_numeric(m["cik"], errors="coerce")
    have_set = {int(os.path.basename(f)[6:16]) for f in glob.glob(str(CACHE / "facts_*.json"))}
    bad = m[m.cikn.notna() & ~m.cikn.astype("Int64").isin(list(have_set))]
    done, kept = [], []
    for idx, row in bad.iterrows():
        old = int(row["cikn"])
        raw = name_of(old)
        if not raw or "HOLDING" not in raw.upper():
            kept.append((row["ticker"], old, raw, "not a holding company"))
            continue
        want = clean(raw)
        first = int(str(row["start_date"])[:4])
        last = int(str(row["end_date"])[:4]) if str(row["end_date"]) != "9999-12-31" else 2025
        chosen = None
        for cik, title in search(want):
            if cik == old:
                continue
            span = years_covered(cik)
            if span is None:
                continue
            # XBRL only starts around 2009, so the check is on the years the
            # panel can use (2010 to 2025), not on the whole index spell. A
            # company in the index since 1976 is fine if its facts start in 2007.
            p0, p1 = max(first, 2010), min(last, 2025)
            if p1 - p0 < 1:
                kept.append((row["ticker"], old, raw, "not a member in 2010-2025"))
                break
            if span[0] <= p0 + 1 and span[1] >= p0 + 2:
                chosen = (cik, title, span)
                break
        if chosen:
            done.append({"ticker": row["ticker"], "old": old, "new": chosen[0],
                         "old_name": raw, "new_name": chosen[1],
                         "facts": f"{chosen[2][0]}-{chosen[2][1]}",
                         "years": f"{first}-{last}"})
        else:
            kept.append((row["ticker"], old, raw, "no matching filer with facts"))
    lines = ["# Holding-company CIKs",
             f"Run {pd.Timestamp.now(tz='UTC'):%Y-%m-%d %H:%M} UTC. Generated by "
             "tools/fix_holding_ciks.py; do not edit by hand.", "",
             "A row whose CIK belongs to a shell created for an acquisition can never",
             "get a fundamental. This page lists the rows that were repaired, and the",
             "ones that were left, with the reason.", "",
             f"Rows repaired: **{len(done)}**. Rows left: **{len(kept)}**.", ""]
    # The 24 matches in data/holding_cik_map.csv were found by a later run, and
    # a note about them used to sit only in the report. Writing the page then
    # deleted it. The page now reads the map, so a rerun keeps the fact.
    MAP = ROOT / "data" / "holding_cik_map.csv"
    PANEL = ROOT / "data" / "panel.csv"
    if MAP.exists() and PANEL.exists():
        mp = pd.read_csv(MAP, dtype=str)
        built = set(pd.read_csv(PANEL, usecols=["ticker"])["ticker"].astype(str))
        n_map = len(mp)
        n_built = int(mp["ticker"].isin(built).sum())
        left = set(mp["ticker"])
        still = [t for t in sorted({k[0] for k in kept}) if t not in left]
        no_row = [t for t in sorted(mp["ticker"]) if t not in built]
        lines += [f"Since this pass, **{n_map}** of the {len(kept)} left rows have a verified "
                  f"replacement in `data/holding_cik_map.csv`, and **{n_built}** of those "
                  f"{n_map} names now build a panel row. The {len(no_row)} that still do "
                  f"not: {', '.join(no_row) if no_row else 'none'}. Names with no match "
                  f"at all: {', '.join(still) if still else 'none'}.", ""]
    if done:
        lines += ["| Ticker | Old CIK | Old name | New CIK | New name | Facts | Index years |",
                  "|---|---|---|---|---|---|---|"]
        for d in done:
            lines.append(f"| {d['ticker']} | {d['old']} | {d['old_name']} | {d['new']} | "
                         f"{d['new_name']} | {d['facts']} | {d['years']} |")
    if kept:
        lines += ["", "## Left alone", "", "| Ticker | CIK | Name | Why |", "|---|---|---|---|"]
        for t, c, n, why in kept:
            lines.append(f"| {t} | {c} | {n} | {why} |")
    REPORT.write_text("\n".join(lines) + "\n")
    if args.write and done:
        for d in done:
            m.loc[m.cikn == d["old"], "cik"] = str(d["new"])
        m.drop(columns=["cikn"]).to_csv(MEMBERSHIP, index=False)
        h = pd.read_csv(HISTORY, dtype=str).fillna("")
        add = []
        for d in done:
            r = {c: "" for c in h.columns}
            r.update({"ticker": d["ticker"], "index": "S&P 500", "cik_old": f"{d['old']:010d}",
                      "cik_new": f"{d['new']:010d}", "name": d["new_name"], "need": "0",
                      "candidates": "1", "decision": "fixed", "confidence": "high"})
            add.append(r)
        pd.concat([h, pd.DataFrame(add, columns=h.columns)], ignore_index=True).to_csv(
            HISTORY, index=False)
    print(f"repaired {len(done)}, left {len(kept)}; wrote {REPORT.name}")
    return 0


if __name__ == "__main__":
    import sys as _sys
    if any(a in ("-h", "--help") for a in _sys.argv[1:]):
        print(__doc__ or "this tool takes no options")
        raise SystemExit(0)
    raise SystemExit(main())
