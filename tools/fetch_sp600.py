#!/usr/bin/env python3
"""Save the S&P SmallCap 600 members into data/sp600_membership.csv.

The page carries the ticker, the sector and the CIK. The official SEC ticker
map is used for the CIK when it knows the ticker, because the page sometimes
keeps an old registrant CIK (for example SUPN pointed at the former Supernus
Pharmaceuticals CIK instead of the current Supernus, Inc. CIK). The changes
table is not used yet; only today's members are written, with an open end date.
That is enough to widen the scan.

Usage:
    python3 tools/fetch_sp600.py
"""
import json
import os
import re
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "sp600_membership.csv"
CACHE_MAP = ROOT / "cache" / "company_tickers.json"
SEC_URL = "https://www.sec.gov/files/company_tickers.json"
URL = "https://en.wikipedia.org/wiki/List_of_S%26P_600_companies"
HEADERS = {"User-Agent": "Mozilla/5.0 (stock-scanner research; rockeysmith90@gmail.com)"}


def clean_ticker(value) -> str:
    """A ticker without a Wikipedia footnote or a share-class note."""
    text = str(value or "").strip().upper()
    if not text or text == "NAN":
        return ""
    text = re.sub(r"\[[^\]]*\]", "", text)
    text = re.sub(r"\([^)]*\)", "", text)
    text = text.strip().replace(".", "-")
    return text if re.fullmatch(r"[A-Z0-9][A-Z0-9\-]*", text) else ""


def _sec_raw():
    """The saved SEC ticker map, or the SEC file when the cache is missing."""
    raw = None
    try:
        if CACHE_MAP.exists():
            raw = json.loads(CACHE_MAP.read_text())
    except (OSError, ValueError):
        raw = None
    if not raw:
        try:
            import requests
            res = requests.get(SEC_URL, headers=HEADERS, timeout=40)
            if res.status_code == 200:
                raw = res.json()
        except Exception:
            raw = None
    return raw if isinstance(raw, dict) else {}


def sec_ciks() -> dict[str, str]:
    """Ticker -> current SEC CIK from the saved map, or the SEC file if missing."""
    out: dict[str, str] = {}
    for row in _sec_raw().values():
        ticker = clean_ticker(row.get("ticker"))
        cik = str(row.get("cik_str") or "").strip()
        if ticker and cik.isdigit():
            out[ticker] = cik
    return out


def sec_by_cik() -> dict[str, tuple[str, str]]:
    """CIK -> (current ticker, title), for a page row whose ticker changed."""
    out: dict[str, tuple[str, str]] = {}
    for row in _sec_raw().values():
        ticker = clean_ticker(row.get("ticker"))
        cik = str(row.get("cik_str") or "").strip()
        if ticker and cik.isdigit():
            out[cik] = (ticker, str(row.get("title") or "").strip() or ticker)
    return out


def main(argv=None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if any(a in ("-h", "--help") for a in args):
        print(__doc__)
        return 0
    if args:
        print("unknown argument(s): " + " ".join(args), file=sys.stderr)
        print(__doc__, file=sys.stderr)
        return 2
    tables = pd.read_html(URL, storage_options={"User-Agent": HEADERS["User-Agent"]})
    cur = tables[0]
    official = sec_ciks()
    by_cik = sec_by_cik()
    rows = []
    for _, r in cur.iterrows():
        t = clean_ticker(r.get("Symbol", ""))
        if not t:
            continue
        raw_cik = str(r.get("CIK", "")).strip()
        page_cik = ""
        try:
            num_cik = float(raw_cik)
            if num_cik.is_integer() and num_cik > 0:
                page_cik = str(int(num_cik))
        except (TypeError, ValueError):
            pass
        cik = official.get(t, page_cik)
        shown, name = t, str(r.get("Security", "")).strip()
        # The page can keep an old ticker after a company renames (HLX became
        # HOS in 2026 under the same CIK). When the page ticker is not in the
        # SEC map but its CIK is, use the SEC current ticker and title.
        if t not in official and page_cik in by_cik:
            sec_ticker, sec_title = by_cik[page_cik]
            if sec_ticker and sec_ticker != t:
                shown, name = sec_ticker, sec_title.title()
        rows.append({
            "ticker": shown,
            "start_date": "",
            "end_date": "9999-12-31",
            "name": name,
            "cik": cik,
            "sector": str(r.get("GICS Sector", "")).strip(),
            "industry": str(r.get("GICS Sub-Industry", "")).strip(),
        })
    df = pd.DataFrame(rows).drop_duplicates(subset="ticker")
    # A bad page or a changed table must not wipe the saved list.
    if not 400 <= len(df) <= 1000:
        print(f"refusing to write {len(df)} members; expected 400-1000")
        return 1
    OUT.parent.mkdir(parents=True, exist_ok=True)
    tmp = OUT.with_name(OUT.name + ".part")
    df.to_csv(tmp, index=False)
    os.replace(tmp, OUT)
    try:
        shown = OUT.relative_to(ROOT)
    except ValueError:
        shown = OUT
    print(f"wrote {shown}: {len(df)} members, {df.cik.ne('').sum()} with a CIK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
