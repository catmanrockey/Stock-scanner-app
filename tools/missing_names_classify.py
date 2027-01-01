#!/usr/bin/env python3
"""Classify the names in the whole-market scan that have no audit row.

`whole_market.missing_names()` returns the tickers with no audit row. That count is misleading:
many are another line for a company that is already in the saved scan. This
tool labels each line from saved files only. It does not fetch prices, does not
spend an API call and does not add an audit row.

The categories follow `reports/source_hunt_missing.md`:

* Secondary line (CIK already in scan)
* Non-traded REIT
* Fund/Partnership-like
* SPAC/Blank check/Warrant
* Pending/thin/deregistered
* Operating OTC/Foreign corporation

Usage:
    python3 tools/missing_names_classify.py            # write CSV and report
    python3 tools/missing_names_classify.py --check    # offline checks only
"""
from __future__ import annotations

import argparse
import datetime
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

CSV = ROOT / "data" / "missing_names_classified.csv"
REPORT = ROOT / "reports" / "missing_names_classified.md"
WIDE = ROOT / "data" / "wide_screen.csv"
SCAN = ROOT / "data" / "whole_market_scan.csv.gz"
SEC = ROOT / "scratch" / "sec_72.json"
TIINGO = ROOT / "scratch" / "tiingo_test.json"

SECONDARY = "Secondary line (CIK already in scan)"
REIT = "Non-traded REIT"
FUND = "Fund/Partnership-like"
SPAC = "SPAC/Blank check/Warrant"
PENDING = "Pending/thin/deregistered"
OPERATING = "Operating OTC/Foreign corporation"
CATEGORY_ORDER = (SECONDARY, REIT, FUND, SPAC, PENDING, OPERATING)

# The 17 unique CIKs that are not operating corporations. These are the names
# checked one by one in reports/source_hunt_missing.md. A name not in this table
# and not a duplicate CIK is an operating OTC/foreign corporation.
SPECIAL = {
    # Non-traded REITs: SEC SIC 6798, 10-K/10-Q filers, no active exchange quote.
    "BSTT": (REIT, "Blackstone Real Estate Income Trust; non-traded REIT."),
    "HGIT": (REIT, "Hines Global Income Trust; non-traded REIT."),
    "PRXA": (REIT, "Procaccianti Hotel REIT; non-traded REIT."),
    "SGST": (REIT, "Strategic Storage Trust VI; non-traded REIT."),
    "ZARE": (REIT, "Ares Real Estate Income Trust; non-traded REIT."),
    # Fund or partnership-like issuers.
    "PGIM": (FUND, "PGIM Private Credit Fund; fund, not an operating company."),
    "RWDMU": (FUND, "Redwood Mortgage Investors IX; mortgage fund-like issuer."),
    "XAEIU": (FUND, "AEI Income & Growth Fund XXII LP; limited partnership."),
    # Blank-check, SPAC or warrant lines.
    "CPTKW": (SPAC, "Crown PropTech warrant; trust value is not an operating price."),
    "ROSS": (SPAC, "BPGC Acquisition Corp.; former Ross Acquisition Corp II, blank check."),
    "YTFD": (SPAC, "Yale Transaction Finders; blank-check issuer."),
    # Pending, thin or deregistered issuers.
    "CORE": (PENDING, "S-1/DRS only; no 10-K or 10-Q yet."),
    "FFLY": (PENDING, "One 10-Q and a 15-15D; no full annual history."),
    "GOTV": (PENDING, "One 10-Q and a 1-A; no 10-K yet."),
    "NYO": (PENDING, "F-4/DRS only; no 10-K or 10-Q yet."),
    "SEQC": (PENDING, "One 10-Q and a 15-15D; no full annual history."),
    "SKG": (PENDING, "F-4/DRS only; no 10-K or 10-Q yet."),
}

# The 22 unique CIKs that are operating OTC/foreign corporations. They have
# filings but no Yahoo quote. This list is the reviewed set from the source hunt.
OPERATING_TICKERS = {
    "APLR", "BYOP", "CPLX", "CWLXF", "GCGJ", "GLEI", "GPOD", "HAMVF",
    "ILXP", "KBGHF", "KNIH", "LGSP", "LLPS", "MRCL", "ODRS", "PVIT",
    "RMGL", "SCVE", "TEGO", "TPTI", "TVCN", "WNHK",
}

# Long-history Tiingo checks from reports/source_hunt_missing.md. The saved
# scratch/tiingo_test.json is a shorter probe (since 2025-01-01), so both are
# shown where they exist. No new Tiingo call is made here.
LONG_HISTORY = {
    "BSTT": (860, "2023-07-05"),
    "CPTKW": (1374, "2021-03-30"),
    "GCGJ": (642, "2022-03-08"),
    "HGIT": (163, "2026-04-23"),
    "ROSS": (1407, "2021-05-03"),
    "TEGO": (42, "2026-10-15"),
}


def normalize_cik(value) -> str:
    """A CIK as digits without leading zeros, or an empty string."""
    text = str(value if value is not None else "").strip()
    if text.endswith(".0"):
        text = text[:-2]
    if text.lower() in ("", "nan", "none"):
        return ""
    try:
        return str(int(float(text)))
    except (TypeError, ValueError):
        return text


def cik10(value) -> str:
    """A CIK in the 10-digit form used by SEC files."""
    got = normalize_cik(value)
    return got.zfill(10) if got.isdigit() else got


def missing_tickers() -> list[str]:
    """The exact gap from the saved whole-market scan."""
    import whole_market as wm

    return [str(t).upper() for t in wm.missing_names()]


def read_scan_ciks(path: Path = SCAN) -> dict[str, set[str]]:
    """Map each CIK in the saved scan to the tickers that use it."""
    d = pd.read_csv(path, usecols=["Ticker", "CIK"], dtype=str, keep_default_na=False)
    d["ticker"] = d["Ticker"].fillna("").astype(str).str.strip().str.upper()
    d["cik"] = d["CIK"].map(normalize_cik)
    out: dict[str, set[str]] = {}
    for ticker, cik in zip(d["ticker"], d["cik"]):
        if ticker and cik:
            out.setdefault(cik, set()).add(ticker)
    return out


def read_sec(path: Path = SEC) -> dict[str, dict]:
    """The saved SEC metadata for the missing names, keyed by ticker."""
    rows = json.loads(path.read_text())
    return {str(r.get("t") or "").upper(): r for r in rows if r.get("t")}


def read_tiingo(path: Path = TIINGO) -> dict[str, dict]:
    """The saved Tiingo probe, keyed by ticker. No network call is made."""
    data = json.loads(path.read_text())
    return {str(k).upper(): v for k, v in data.items()}


def classify_missing() -> pd.DataFrame:
    """One labelled row for every ticker in the saved missing-name gap."""
    tickers = missing_tickers()
    scan_by_cik = read_scan_ciks()
    sec = read_sec()
    tiingo = read_tiingo()
    wide = pd.read_csv(WIDE, dtype=str, keep_default_na=False)
    wide["ticker"] = wide["ticker"].fillna("").astype(str).str.strip().str.upper()
    wide_by_ticker = wide.drop_duplicates("ticker").set_index("ticker").to_dict("index")

    rows = []
    for ticker in tickers:
        meta = sec.get(ticker, {})
        fallback = wide_by_ticker.get(ticker, {})
        cik = normalize_cik(meta.get("cik") or fallback.get("cik"))
        name = (str(meta.get("sec_name") or meta.get("name")
                    or fallback.get("name") or "").strip())
        forms = [str(x) for x in (meta.get("recent_forms") or []) if str(x).strip()]
        hits = sorted(scan_by_cik.get(cik, set())) if cik else []

        if hits:
            category = SECONDARY
            evidence = (f"CIK {cik} is already in the saved scan as "
                        f"{', '.join(hits)}; this is another line, not a new company.")
        elif ticker in SPECIAL:
            category, note = SPECIAL[ticker]
            evidence = note
        elif ticker in OPERATING_TICKERS:
            category = OPERATING
            evidence = ("Operating OTC/foreign corporation with 10-K/10-Q/20-F "
                        "filings; no Yahoo quote.")
        else:
            # A new name needs a human decision. Do not call it an operating
            # company just because it is not in the saved special list.
            category = PENDING
            evidence = "Not in the reviewed special list; needs a manual check."

        tiingo_row = tiingo.get(ticker, {})
        saved_rows = int(tiingo_row.get("rows") or 0)
        long_rows, long_start = LONG_HISTORY.get(ticker, (0, ""))
        if ticker == "GCGJ":
            tiingo_note = (f"saved probe since 2025-01-01: {saved_rows} rows; "
                           f"2019 long-history check: {long_rows} rows from {long_start}")
        elif ticker == "BSTT":
            tiingo_note = (f"saved probe since 2025-01-01: {saved_rows} rows; "
                           f"2019 long-history check: {long_rows} rows from {long_start}; "
                           "non-traded REIT, not an operating corporation")
        elif saved_rows:
            tiingo_note = f"saved probe since 2025-01-01: {saved_rows} rows"
        else:
            tiingo_note = ""

        rows.append({
            "ticker": ticker,
            "cik": cik10(cik),
            "company_name": name,
            "category": category,
            "is_duplicate_cik": bool(hits),
            "is_operating_corporation": category == OPERATING,
            "scanned_cik_tickers": ", ".join(hits),
            "tiingo_rows_saved_probe": saved_rows,
            "tiingo_note": tiingo_note,
            "recent_forms": ", ".join(forms[:8]),
            "evidence": evidence,
        })

    out = pd.DataFrame(rows)
    out["category"] = pd.Categorical(out["category"], categories=CATEGORY_ORDER, ordered=True)
    return out.sort_values(["category", "ticker"]).reset_index(drop=True)


def write_outputs(df: pd.DataFrame) -> None:
    """Write the CSV and the short report from the same frame."""
    CSV.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(CSV, index=False)
    counts = df["category"].value_counts().reindex(CATEGORY_ORDER, fill_value=0)
    unique = int((~df["is_duplicate_cik"]).sum())
    operating = int(df["is_operating_corporation"].sum())
    non_operating = unique - operating
    lines = [
        "# Missing-name classification",
        "",
        f"Checked {datetime.date.today().isoformat()} from saved files only. No price fetch, no EODHD call,",
        "no audit row and no score change. Source: `reports/source_hunt_missing.md`,",
        "`scratch/sec_72.json`, `scratch/tiingo_test.json` and",
        "`data/whole_market_scan.csv.gz`.",
        "",
        "## Short answer",
        "",
        f"`whole_market.missing_names()` returns **{len(df)} tickers**, but they are",
        f"**not {len(df)} missing companies**. **{int(df['is_duplicate_cik'].sum())}**",
        "are another line for a CIK already in the saved scan. Only",
        f"**{unique} CIKs** are unique to the gap. Of those, **{operating}** are",
        f"operating OTC/foreign corporations; **{non_operating}** are non-traded",
        "REITs, funds, SPAC/warrant lines or pending/thin issuers.",
        "",
        "| Category | Tickers |",
        "| --- | ---: |",
    ]
    lines += [f"| {cat} | {int(counts[cat])} |" for cat in CATEGORY_ORDER]
    lines += [
        f"| **Total** | **{len(df)}** |",
        "",
        "## Tiingo check",
        "",
        "The saved `scratch/tiingo_test.json` probe (since 2025-01-01) has",
        "**345 rows for GCGJ** and **485 rows for BSTT**. The earlier 2019",
        "long-history check in `reports/source_hunt_missing.md` found **642 rows",
        "for GCGJ** from 2022-03-08 and **860 rows for BSTT** from 2023-07-05.",
        "",
        "**GCGJ is the only clear operating corporation with long Tiingo history.**",
        "BSTT is a non-traded REIT. CPTKW is a SPAC warrant, ROSS is a SPAC Class A",
        "line, and HGIT and TEGO have too little history for the 16-test audit.",
        "",
        "## What to do next",
        "",
        f"1. Label or hide the {int(df['is_duplicate_cik'].sum())} duplicate-CIK lines. Do not map a warrant, unit or",
        "   preferred line to the common stock.",
        f"2. Report the gap as **{operating} unique operating OTC/foreign corporations**, not",
        f"   {len(df)} tickers. Keep the {int(counts[REIT])} non-traded REITs, {int(counts[FUND])} funds, {int(counts[SPAC])} SPAC/warrant lines",
        f"   and {int(counts[PENDING])} pending/thin issuers in separate labels.",
        "3. Add a Tiingo price fallback for GCGJ first. Add BSTT only if non-traded",
        "   REITs are accepted. Do not audit CPTKW, ROSS, HGIT or TEGO as full",
        "   companies yet.",
        "",
        "## Limits",
        "",
        "- This is a saved-file classification, not a new price or audit run.",
        f"- The {int(df['is_duplicate_cik'].sum())} duplicate lines are found by matching CIK to the saved scan; the",
        f"  {non_operating} unique non-operating names use the reviewed lists in the source hunt.",
        "- A future wide list can add a new name. The tool marks an unknown unique",
        "  name as pending and says it needs a manual check; it does not guess.",
        "",
        "Files: `data/missing_names_classified.csv` and this report.",
    ]
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text("\n".join(lines) + "\n")


def self_check() -> bool:
    """Offline checks on the saved files. No network and no writes.

    A future wide list can add names, so the row count is not fixed. The
    checks verify the category rules and the known hand-reviewed cases.
    """
    df = classify_missing()
    # The gap shrinks as the whole-market scan covers more names, so the row
    # count is not fixed. It only has to be non-empty and internally consistent.
    assert len(df) > 0, "expected at least one missing name"
    assert df["ticker"].is_unique, "duplicate ticker in the classification"
    assert df["cik"].str.len().eq(10).all(), "every CIK must be 10 digits"
    counts = df["category"].value_counts().to_dict()
    assert sum(int(v) for v in counts.values()) == len(df), "category counts do not sum to rows"
    dup = int(df["is_duplicate_cik"].sum())
    op = int(df["is_operating_corporation"].sum())
    assert dup == int(counts.get(SECONDARY, 0)), "duplicate-CIK flag differs from SECONDARY count"
    assert op == int(counts.get(OPERATING, 0)), "operating flag differs from OPERATING count"
    assert bool(df.loc[df["ticker"] == "AERGP", "is_duplicate_cik"].iloc[0])
    assert bool(df.loc[df["ticker"] == "GCGJ", "is_operating_corporation"].iloc[0])
    assert not bool(df.loc[df["ticker"] == "BSTT", "is_operating_corporation"].iloc[0])
    assert not bool(df.loc[df["ticker"] == "CPTKW", "is_operating_corporation"].iloc[0])
    assert not bool(df.loc[df["ticker"] == "ZARE", "is_operating_corporation"].iloc[0])
    print(f"missing_names_classify: all checks pass ({len(df)} rows; {dup} duplicate; {op} operating)")
    return True


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="run offline checks only")
    args = ap.parse_args()
    if args.check:
        return 0 if self_check() else 1
    df = classify_missing()
    write_outputs(df)
    print(f"wrote {CSV.relative_to(ROOT)} and {REPORT.relative_to(ROOT)}")
    print(df["category"].value_counts().reindex(CATEGORY_ORDER, fill_value=0).to_string())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
