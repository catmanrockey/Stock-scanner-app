"""Fill an empty membership CIK from the SEC's own ticker list.

One request to https://www.sec.gov/files/company_tickers.json returns the
ticker and CIK of every company that files with the SEC. A CIK is written only
on an exact ticker match, and an existing value is never overwritten: a wrong
CIK joins a company to another company's filings, and that is worse than a
blank, because a blank shows up as "missing" and a wrong number does not.

    python3 tools/fill_ciks.py             # fill the membership files
    python3 tools/fill_ciks.py --dry-run   # counts only, no write
    python3 tools/fill_ciks.py --check     # exit 1 if a panel name has no CIK
"""
import argparse
import json
import re
import sys
import time
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "cache"
# Same header and pace as tools/sec_helpers.py, but the request is made here:
# sec_helpers.sec_get raises NameError (HTTPAdapter is not imported), so every
# SEC fetch that goes through it fails before the call is sent.
HEADERS = {"User-Agent": "InstitutionalStockScanner research@example.com"}
MIN_INTERVAL = 0.13  # ~7.5 requests a second, under the SEC cap of 10

URL = "https://www.sec.gov/files/company_tickers.json"
LOCAL = CACHE / "company_tickers.json"


def fetch_tickers() -> dict:
    """The SEC ticker file. Kept for a day, so a rerun makes no request."""
    if LOCAL.exists() and time.time() - LOCAL.stat().st_mtime < 86400:
        try:
            return json.loads(LOCAL.read_text())
        except ValueError:
            LOCAL.unlink()
    time.sleep(MIN_INTERVAL)
    r = requests.get(URL, headers=HEADERS, timeout=30)
    if r.status_code != 200:
        raise SystemExit(f"SEC ticker file returned {r.status_code}; nothing written")
    raw = r.json()
    CACHE.mkdir(exist_ok=True)
    LOCAL.write_text(json.dumps(raw))
    return raw
FILES = [ROOT / "sp500_membership.csv",
         ROOT / "data" / "sp400_membership.csv",
         ROOT / "data" / "sp600_membership.csv"]


def norm_name(s: str) -> str:
    """Name with case, punctuation and suffix noise removed, for a soft match."""
    s = str(s).lower()
    s = re.sub(r"[^a-z0-9 ]", " ", s)
    for tail in (" inc", " corp", " corporation", " company", " co", " ltd",
                 " plc", " holdings", " group", " the"):
        s = re.sub(tail + r"$", "", s.strip())
    return re.sub(r"\s+", " ", s).strip()


def sec_tickers() -> tuple[dict[str, str], dict[str, list[str]]]:
    """{TICKER: cik} and {normalised name: [cik, ...]} from one SEC request."""
    raw = fetch_tickers()
    by_ticker: dict[str, str] = {}
    by_name: dict[str, list[str]] = {}
    for row in raw.values():
        ticker = str(row.get("ticker", "")).strip().upper()
        cik = str(int(row["cik_str"]))
        name = str(row.get("title", ""))
        if ticker:
            by_ticker.setdefault(ticker, cik)
        if name:
            by_name.setdefault(norm_name(name), []).append(cik)
    return by_ticker, by_name


def is_blank(v) -> bool:
    s = str(v).strip()
    return s == "" or s.lower() in {"nan", "none"}


def fill(path: Path, by_ticker: dict[str, str], by_name: dict[str, list[str]],
         dry: bool) -> dict:
    df = pd.read_csv(path, dtype=str).fillna("")
    if "cik" not in df.columns:
        return {"file": path.name, "note": "no cik column"}
    blank = df["cik"].apply(is_blank)
    stats = {"file": path.name, "rows": len(df), "blank_before": int(blank.sum()),
             "filled": 0, "missing": [], "name_only": []}
    for i in df.index[blank]:
        ticker = str(df.at[i, "ticker"]).strip().upper()
        cik = by_ticker.get(ticker)
        if cik:
            df.at[i, "cik"] = cik
            stats["filled"] += 1
            continue
        stats["missing"].append(ticker)
        # A name match is reported, never used: the same name can belong to a
        # different listed company, and a wrong join is silent.
        if "name" in df.columns:
            hits = by_name.get(norm_name(df.at[i, "name"]), [])
            if len(hits) == 1:
                stats["name_only"].append(f"{ticker}~{hits[0]}")
    stats["blank_after"] = int(df["cik"].apply(is_blank).sum())
    if not dry and stats["filled"]:
        df.to_csv(path, index=False)
    return stats


def check_panels(by_ticker: dict[str, str]) -> list[str]:
    """Panel names whose membership row still has no CIK. ACI was the last one."""
    bad: list[str] = []
    for panel, member in (("data/panel.csv", "sp500_membership.csv"),
                          ("data/panel_mid.csv", "data/sp400_membership.csv")):
        p, m = ROOT / panel, ROOT / member
        if not p.exists() or not m.exists():
            continue
        names = set(pd.read_csv(p, usecols=["ticker"])["ticker"].astype(str))
        mem = pd.read_csv(m, dtype=str).fillna("")
        has = {str(t).upper(): c for t, c in zip(mem["ticker"], mem["cik"])}
        for t in sorted(names):
            if is_blank(has.get(t.upper(), "")):
                bad.append(f"{t} ({p.name})")
    return bad


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    by_ticker, by_name = sec_tickers()
    print(f"SEC list: {len(by_ticker):,} tickers")

    if a.check:
        bad = check_panels(by_ticker)
        for b in bad:
            print(f"[FAIL] panel name without a membership CIK: {b}")
        print(f"panel check: {'PASS' if not bad else 'FAIL'} ({len(bad)} names)")
        raise SystemExit(1 if bad else 0)

    total_fill = 0
    remains: list[tuple[str, str]] = []
    for path in FILES:
        if not path.exists():
            print(f"{path.name}: not found, skipped")
            continue
        s = fill(path, by_ticker, by_name, a.dry_run)
        total_fill += s.get("filled", 0)
        remains += [(t, s["file"]) for t in s.get("missing", [])]
        print(f"{s['file']}: {s['rows']} rows, {s['blank_before']} blank, "
              f"{s.get('filled', 0)} filled, {s.get('blank_after', '?')} blank after")
        if s.get("missing"):
            print(f"  no exact ticker in the SEC list: {', '.join(s['missing'][:20])}"
                  + (f" (+{len(s['missing']) - 20} more)" if len(s["missing"]) > 20 else ""))
        if s.get("name_only"):
            print(f"  name matched but ticker did not (not written): "
                  f"{', '.join(s['name_only'][:10])}")
    if not a.dry_run and remains:
        # The SEC ticker file lists companies that file today. Almost every blank
        # row here is a company that left the index, and a left company is not in
        # that file: its ticker is retired or reused. The list is kept so the next
        # pass starts from it instead of rebuilding it.
        out = ROOT / "cache" / "missing_ciks.csv"
        pd.DataFrame(remains, columns=["ticker", "file"]).to_csv(out, index=False)
        print(f"still missing: {len(remains)} rows, listed in {out.relative_to(ROOT)}")
    bad = check_panels(by_ticker)
    print(f"panel names without a CIK: {len(bad)}" + (f" -> {bad}" if bad else ""))
    print(("dry run: nothing written" if a.dry_run else f"wrote {total_fill} CIKs"))


if __name__ == "__main__":
    main()
