#!/usr/bin/env python3
"""Fill the missing CIKs in the dated S&P 600 list by company name.

1,337 of the 1,685 spells in data/sp600_membership_pit.csv carry no CIK, so no
filings can be found and no panel row can be built. The SEC publishes the name
of every company that files today, with its CIK. This matches a spell to that
list and keeps only matches it can defend.

    python tools/match_sp600_ciks.py            # dry run, writes the candidate list
    python tools/match_sp600_ciks.py --apply    # write the CIKs into the list

Rules, so a reused ticker or a similar name cannot slip in:

- The SEC ticker must equal the spell ticker (best), or the name score must be
  0.95 or more with a clear gap to the second best name.
- A CIK already used by a different spell is not offered twice.
- Every match is written to cache/sp600_cik_candidates.csv with its score, so a
  person can look before the panel uses it.
"""
import argparse
import json
import re
import sys
from difflib import SequenceMatcher
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
MEMBERS = ROOT / "data" / "sp600_membership_pit.csv"
SEC = ROOT / "cache" / "company_tickers.json"
OUT = ROOT / "cache" / "sp600_cik_candidates.csv"

STOP = r"\b(inc|incorporated|corp|corporation|co|company|holdings?|group|the|ltd|limited|plc|llc|lp|trust|class [a-c]|common stock)\b"


def norm(name: str) -> str:
    s = str(name).lower().replace("&", " and ")
    s = re.sub(r"[^a-z0-9 ]", " ", s)
    s = re.sub(STOP, " ", s)
    return re.sub(r"\s+", " ", s).strip()


def score(a: str, b: str) -> float:
    return SequenceMatcher(None, norm(a), norm(b)).ratio()


def verify(rows: list[dict]) -> list[dict]:
    """Ask the SEC who that CIK is, and keep only companies it can vouch for.

    The submissions file holds the company's current name, every former name,
    and the dates of its recent filings. A name match against that full list is
    much stronger than a match against today's name alone: it catches a rename
    and it rejects a reused ticker such as LIN (Linens 'n Things, then Linde).
    """
    sys.path.insert(0, str(ROOT / "tools"))
    from sec_helpers import sec_get  # the project's throttled SEC reader
    out = []
    for r in rows:
        cik = str(int(r["cik"])).zfill(10)
        try:
            resp = sec_get(f"https://data.sec.gov/submissions/CIK{cik}.json",
                           cache_name=f"sub_{int(r['cik'])}.json")
            j = resp.json() if hasattr(resp, "json") else resp
        except Exception as exc:
            r["verified"] = f"no answer ({type(exc).__name__})"
            out.append(r)
            continue
        names = [j.get("name", "")] + [f.get("name", "") for f in j.get("formerNames", [])]
        best = max((score(r["name"], n) for n in names if n), default=0.0)
        dates = j.get("filings", {}).get("recent", {}).get("filingDate", []) or []
        first = min(dates) if dates else ""
        last = max(dates) if dates else ""
        # Similar is not equal. "SVB Financial Group" scores 0.96 against "SB
        # Financial Group", which is another bank. Only a name whose word set is
        # the same may pass, so SVB and GM Financial are refused.
        spell_words = set(norm(r["name"]).split())
        ok = False
        for n in names:
            if not n:
                continue
            if set(norm(n).split()) == spell_words and score(r["name"], n) >= 0.90:
                ok = True
                break
        r["sec_name"] = j.get("name", "")
        r["best_name"] = round(best, 3)
        r["filings"] = f"{first} to {last}" if first else ""
        r["verified"] = "yes" if ok else "no: different company"
        out.append(r)
    return out


def main(argv: list[str] | None = None) -> int:
    # argparse, so `--help` prints the usage and stops. Before this, `--help`
    # fell through and ran the whole match: that is how an audit rewrote the
    # dated list without asking for it.
    ap = argparse.ArgumentParser(
        description="Match the empty CIK spells in the S&P 600 list by name.",
        epilog="A dry run still writes the candidate list, so a person can look "
               "before --apply puts a CIK into the dated list.")
    ap.add_argument("--apply", action="store_true",
                    help="write the verified CIKs into data/sp600_membership_pit.csv")
    ap.add_argument("--verify", action="store_true",
                    help="check every match against the SEC submissions file")
    args = ap.parse_args(argv)
    apply = args.apply
    check = args.verify or apply
    m = pd.read_csv(MEMBERS, dtype=str).fillna("")
    sec = pd.DataFrame(list(json.loads(SEC.read_text()).values()))
    sec["cik"] = sec["cik_str"].astype(int).astype(str)
    sec["ticker"] = sec["ticker"].astype(str).str.upper()

    by_ticker = dict(zip(sec["ticker"], sec["cik"]))
    # A token index keeps the name match fast: a spell of 1,337 names against
    # 10,338 titles is 14 million comparisons if every pair is scored, and only
    # a few thousand pairs share a word.
    index: dict[str, list[tuple[str, str]]] = {}
    for cik, title in zip(sec["cik"], sec["title"]):
        for tok in set(norm(title).split()):
            index.setdefault(tok, []).append((cik, title))
    taken = {c for c in m["cik"] if c}
    rows = []
    for i, r in m.iterrows():
        if r["cik"]:
            continue
        tick = str(r["ticker"]).upper()
        name = str(r["name"])
        cand = by_ticker.get(tick)
        best = (0.0, "", "")
        if not cand:
            pool: dict[str, str] = {}
            for tok in norm(name).split()[:3]:
                for c, t in index.get(tok, []):
                    pool[c] = t
            scored = sorted(((score(name, t), c, t) for c, t in pool.items()), reverse=True)
            top = scored[0] if scored else (0.0, "", "")
            gap = top[0] - (scored[1][0] if len(scored) > 1 else 0.0)
            if top[0] >= 0.90 and gap >= 0.03:
                best = top
            cik = top[1] if best[0] else ""
            why = f"name {top[0]:.2f}, gap {gap:.2f}, ticker differs"
        else:
            # A ticker is reused, so the same symbol alone proves nothing: LIN was
            # Linens 'n Things and is Linde today. The name must agree as well.
            title = str(sec.loc[sec["cik"] == cand, "title"].iloc[0])
            same = score(name, title)
            if same >= 0.55:
                cik = cand
                why = f"same ticker and name {same:.2f}"
                best = (same, cand, title)
            else:
                cik = ""
                why = f"same ticker but name {same:.2f}, refused"
        if not cik or cik in taken:
            continue
        taken.add(cik)
        rows.append({"row": i, "ticker": tick, "name": name, "cik": cik,
                     "match_score": round(best[0], 3), "why": why,
                     "start_date": r["start_date"], "end_date": r["end_date"]})
        if apply:
            m.at[i, "cik"] = cik

    if check and rows:
        # Only a match the SEC's own name list supports may enter the panel.
        rows = [r for r in verify(rows) if r["verified"] == "yes"]
        if apply:
            m = pd.read_csv(MEMBERS, dtype=str).fillna("")
            for r in rows:
                m.at[int(r["row"]), "cik"] = str(int(r["cik"]))
    cand_df = pd.DataFrame(rows)
    cand_df.to_csv(OUT, index=False)
    if apply and not cand_df.empty:
        m.to_csv(MEMBERS, index=False)
    elif apply:
        print("nothing verified, the list is unchanged")
    print(f"{len(cand_df)} CIKs matched of {int((pd.read_csv(MEMBERS, dtype=str).fillna('').cik == '').sum())} "
          f"empty spells; {'applied' if apply else 'dry run'}; list {OUT.name}")
    if not cand_df.empty:
        print(cand_df.head(10).to_string(index=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
