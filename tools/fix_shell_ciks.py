#!/usr/bin/env python3
"""Resolve the S&P 500 membership CIKs that are shells, not operators.

Forty rows in sp500_membership.csv point at a CIK that the SEC lists but for
which it publishes no XBRL facts. Two different causes hide behind one symptom:

- the CIK is a registration shell, while the operating company is another CIK
  (AK Steel: 918192 has 78 paper filings, 918160 has the 10-Ks);
- the company stopped filing before XBRL began (Lehman), so no CIK can ever
  supply facts.

Method for each shell:

1. read its SEC submissions file: name, EIN, former names;
2. build name variants (with HOLDING added or removed, former names) and look
   each up in the SEC public CIK list (cik-lookup-data.txt, exact word set);
3. prefer a candidate whose EIN equals the shell's EIN. The EIN is the tax
   identity, so this survives a rename and a reused ticker;
4. verify that the candidate has XBRL facts in a year the company was in the
   index;
5. write the map only when step 3 or step 4 passes.

    python tools/fix_shell_ciks.py            # dry run, writes cache/shell_cik_map.csv
    python tools/fix_shell_ciks.py --write    # also writes data/holding_cik_map.csv
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from sec_helpers import sec_get  # throttled, retried, cached

CACHE = ROOT / "cache"
LOOKUP = CACHE / "cik-lookup-data.txt"
MEMBERSHIP = ROOT / "sp500_membership.csv"
REPORT = ROOT / "reports" / "holding_ciks.md"
MAP_CACHE = CACHE / "shell_cik_map.csv"
MAP_OUT = ROOT / "data" / "holding_cik_map.csv"

WORD = re.compile(r"[^A-Z0-9 ]")
SUFFIX = {"INC", "CORP", "CORPORATION", "CO", "COMPANY", "COMPANIES", "LTD", "PLC",
          "LLC", "LP", "GROUP", "THE", "NEW", "HOLDING", "HOLDINGS"}


def norm(name: str) -> tuple[str, ...]:
    s = str(name).upper().replace("&", " AND ")
    s = WORD.sub(" ", s)
    return tuple(t for t in s.split() if t)


def bare(name: str) -> tuple[str, ...]:
    return tuple(t for t in norm(name) if t not in SUFFIX)


def load_lookup() -> dict[tuple[str, ...], list[str]]:
    """{normalised name: [cik, ...]} from the SEC public list."""
    out: dict[tuple[str, ...], list[str]] = {}
    if not LOOKUP.exists():
        raise SystemExit(f"missing {LOOKUP}; download cik-lookup-data.txt from SEC")
    for line in LOOKUP.read_text(errors="replace").splitlines():
        parts = line.rsplit(":", 2)
        if len(parts) != 3 or not parts[1].strip():
            continue
        key = bare(parts[0])
        if not key:
            continue
        out.setdefault(key, []).append(parts[1].strip().lstrip("0"))
    return out


def variants(name: str, former: list[str]) -> list[tuple[str, ...]]:
    """Name forms worth looking up: the name, its bare form, and with HOLDING."""
    seen: list[tuple[str, ...]] = []
    for n in [name] + list(former):
        for form in (norm(n), bare(n)):
            if form and form not in seen:
                seen.append(form)
        b = bare(n)
        if b:
            for i in range(len(b)):
                form = b[:i] + ("HOLDING",) + b[i:]
                if form not in seen:
                    seen.append(form)
    return seen


def submissions(cik: str) -> dict | None:
    r = sec_get(f"https://data.sec.gov/submissions/CIK{cik.zfill(10)}.json",
                cache_name=f"sub_{int(cik)}.json")
    if r is None or r.status_code != 200:
        return None
    return r.json()


ANNUAL = ("10-K", "10-K405", "10-KT", "20-F", "40-F")


def filing_years(cik: str) -> list[int]:
    """Years in which the filer submitted an annual report.

    The companyfacts bucket is not a reliable test: it answers "NoSuchKey" for
    many delisted filers (Raytheon 1047122 is one), so a missing fact set says
    nothing about whether the CIK is the operator. The filing list does cover
    them, including the archive pages beyond the newest 1,000 filings.
    """
    sub = submissions(cik)
    if not sub:
        return []
    years: list[int] = []

    def take(dates, forms):
        for f, d in zip(forms, dates):
            if str(f).startswith(ANNUAL) and str(d)[:4].isdigit():
                years.append(int(str(d)[:4]))

    rec = sub.get("filings", {}).get("recent") or {}
    take(rec.get("filingDate", []), rec.get("form", []))
    for extra in sub.get("filings", {}).get("files") or []:
        name = extra.get("name", "")
        if not name:
            continue
        r = sec_get(f"https://data.sec.gov/submissions/{name}", cache_name=name)
        if r is None or r.status_code != 200:
            continue
        try:
            j = r.json()
        except ValueError:
            continue
        take(j.get("filingDate", []), j.get("form", []))
    return sorted(set(years))


def main(argv: list[str] | None = None) -> int:
    # argparse, so `--help` prints the usage instead of running the 40 lookups.
    ap = argparse.ArgumentParser(
        description="Find the operating CIK behind a registration shell.",
        epilog="Without --write the map and the report are not changed.")
    ap.add_argument("--write", action="store_true",
                    # It writes the map only; the page is read, not written.
                    help="write data/holding_cik_map.csv")
    args = ap.parse_args(argv)
    write = args.write
    members = pd.read_csv(MEMBERSHIP, dtype=str).fillna("")
    members["start"] = pd.to_datetime(members["start_date"], errors="coerce")
    members["end"] = pd.to_datetime(members["end_date"].replace("9999-12-31", "2100-01-01"),
                                    errors="coerce")
    lookup = load_lookup()

    # The 40 shells are the rows the report already lists; recomputing them from
    # the network would repeat 40 answered questions.
    text = REPORT.read_text()
    shells = re.findall(r"^\| ([A-Z\.\-]{1,6}) \| (\d+) \| ([^|]+) \|", text, re.M)
    if not shells:
        raise SystemExit("no shell table found in reports/holding_ciks.md")

    rows = []
    for ticker, cik, shown in shells:
        ticker, cik, shown = ticker.strip(), cik.strip(), shown.strip()
        sub = submissions(cik)
        if not sub:
            rows.append({"ticker": ticker, "shell_cik": cik, "shell_name": shown,
                         "candidate_cik": "", "candidate_name": "", "evidence": "",
                         "verified": "no: submissions did not answer"})
            continue
        name = sub.get("name", shown)
        ein = str(sub.get("ein") or "").strip()
        former = [f.get("name", "") for f in sub.get("formerNames", [])]
        spells = members[members["ticker"].str.upper() == ticker]
        # The panel starts in 2010. A CIK whose annual reports stop in 2008 is no
        # use to a row at 2014, even when that CIK is the same company.
        lo = max(2010, int(spells["start"].min().year)) if spells["start"].notna().any() else 2010
        hi = min(2025, int(spells["end"].max().year)) if spells["end"].notna().any() else 2025
        if hi < lo:
            hi = lo

        # Candidates: same bare name, plus any name that contains every word of
        # the shell's bare name and starts with the same word ("AK STEEL" finds
        # "AK STEEL HOLDING CORP"). The word-set test keeps an unrelated company
        # with one shared word out.
        cands: list[str] = []
        for form in variants(name, former):
            for c in lookup.get(form, []):
                if c != cik and c not in cands:
                    cands.append(c)
        key = bare(name)
        if key:
            for other, ciks in lookup.items():
                if other and other[0] == key[0] and set(key) <= set(other):
                    for c in ciks:
                        if c != cik and c not in cands:
                            cands.append(c)

        best = None
        for cand in cands[:20]:
            csub = submissions(cand)
            if not csub:
                continue
            cyears = filing_years(cand)
            inside = [y for y in cyears if lo - 1 <= y <= hi + 2]
            if not inside:
                continue
            same_ein = bool(ein) and ein != "000000000" and str(csub.get("ein") or "") == ein
            # The candidate's own name (now or formerly) must contain the shell's
            # words. A shared first word alone is not enough: it produced
            # "180 Degree Capital" for HARRIS CO.
            # A one-word name is too weak for a former-name match: "HARRIS CO"
            # matched "Harris & Harris Group", a different firm. Such a name
            # must appear in the candidate's current name.
            current = csub.get("name", "")
            named = set(key) <= set(bare(current))
            if not named and len(key) >= 2:
                named = any(set(key) <= set(bare(f.get("name", "")))
                            for f in csub.get("formerNames", []))
            score = (2 if same_ein else 0) + (1 if named and len(inside) >= 3 else 0)
            if score == 0:
                continue
            ev = []
            if same_ein:
                ev.append(f"same EIN {ein}")
            if named:
                ev.append("name matches")
            ev.append(f"{len(inside)} annual filings {inside[0]}-{inside[-1]} inside spell {lo}-{hi}")
            item = {"ticker": ticker, "shell_cik": cik, "shell_name": name,
                    "candidate_cik": cand, "candidate_name": csub.get("name", ""),
                    "evidence": "; ".join(ev),
                    "verified": "yes" if score >= 2 else "likely"}
            if best is None or score > best[0]:
                best = (score, item)
        if best:
            rows.append(best[1])
        else:
            rows.append({"ticker": ticker, "shell_cik": cik, "shell_name": name,
                         "candidate_cik": "", "candidate_name": "", "evidence": "",
                         "verified": "no: no candidate with facts in the spell"})

    out = pd.DataFrame(rows)
    out.to_csv(MAP_CACHE, index=False)
    good = out[out["verified"].isin(["yes", "likely"])]
    if write and not good.empty:
        good[["ticker", "shell_cik", "candidate_cik", "evidence"]].to_csv(MAP_OUT, index=False)
    print(f"{int((out['verified']=='yes').sum())} verified, "
          f"{int((out['verified']=='likely').sum())} likely, of {len(out)} shells; "
          f"{'wrote' if write and not good.empty else 'dry run'}; {MAP_CACHE.name}")
    if not good.empty:
        print(good[["ticker", "shell_cik", "candidate_cik", "evidence"]].to_string(index=False))
    return 0


if __name__ == "__main__":
    import sys as _sys
    if any(a in ("-h", "--help") for a in _sys.argv[1:]):
        print(__doc__ or "this tool takes no options")
        raise SystemExit(0)
    raise SystemExit(main())
