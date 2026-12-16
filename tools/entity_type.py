"""Classify a listed line as a corporation, partnership, fund, trust or secondary line.

Why this file exists
--------------------
The app used one name regex to skip partnerships (`is_partnership_entity` in
`android_scanner_app.py`). That regex misses names where Yahoo truncates "LP"
(EPD, PAA, KRP, RSTRF, GHI, NEN) and it admits funds (USO, BNO, UNL, USL, UNG).
This module is the reusable classifier for the gate. It reads saved files only:
no network, no Streamlit.

The rule is conservative. A name alone can flag an explicit LP, MLP, limited
partnership, royalty trust or fund. An LLC, or a name with the word "Partners"
but no LP, stays `Uncertain` unless the SEC facts show partners' capital or
members' equity. A normal corporation stays `Corporation`.

Public API
----------
classify_entity(name, sec_name="", quote_type="", cik="", tags=None, forms=None)
    -> {"entity_type", "is_partnership", "reasons", "confidence"}

classify_frame(df, cik_meta=None, facts_dir=None)
    -> a copy of df with `Entity Type`, `Is Partnership`, `Entity Reasons`,
       `Entity Confidence` columns. It also marks extra lines that share a CIK
       with a partnership or fund as `Preferred/Secondary`.

CLI
---
python tools/entity_type.py --self-test
python tools/entity_type.py --scan data/whole_market_scan.csv.gz \
    --out scratch/entity_classify.json
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
WIDE_PATH = ROOT / "data" / "wide_screen.csv"
SCAN_PATH = ROOT / "data" / "whole_market_scan.csv.gz"
CACHE_DIR = ROOT / "cache"

ENTITY_TYPES = (
    "Corporation",
    "Partnership",
    "Royalty Trust",
    "Fund",
    "Preferred/Secondary",
    "Uncertain",
)

# Explicit pass-through names. "Partners" alone is not enough: Virtus
# Investment Partners and Green Brick Partners are corporations.
LP_RE = re.compile(
    r"\bL\.?P\.?\b|\bMLP\b|LIMITED PARTNERSHIP|PARTNERS,\s*L\.?P\.?",
    re.IGNORECASE,
)
ROYALTY_RE = re.compile(r"ROYALTY\s+TRUST", re.IGNORECASE)
FUND_RE = re.compile(
    r"\bFUND\b|\bETF\b|\bETN\b|EXCHANGE[- ]TRADED|GRANTOR\s+TRUST|"
    r"UNIT\s+INVESTMENT\s+TRUST|COMMODITY\s+TRUST|INDEX\s+TRACKING",
    re.IGNORECASE,
)
SECONDARY_RE = re.compile(
    r"PREFERRED\s+(SHARES?|STOCK|SERIES|DEPOSITARY|UNITS?)|PERPETUAL\s+PREFERRED|"
    r"TRUST\s+PREFERRED|-\s*PREFERRED\b|"
    r"\bDEPOSIT(?:ARY|A)\b|\bDEPOS(?:IT\w*)?\b|\bDEPO\b|\bDEP\b|"
    r"\d+(?:\.\d+)?\s*%|\bSUBORDINATED\b|\bWARRANTS?\b|\bUNITS?\b|"
    r"\bRIGHTS?\b|\bPFD\b|\bNOTES?\b|\bDEBENTURES?\b|"
    r"\bCONTINGENT\s+VALUE\b|\bTANGIBLE\s+EQUITY\b|"
    r"-\s*(?:VARIABLE|FLOATING)\s+RATE\b|\bREDEEMABLE\b|"
    r"\bSERIES\s+[A-Z0-9]+\b|-\s*\$?D$",
    re.IGNORECASE,
)
# "American Depositary Shares" is a common share listed as an ADS, not a
# preferred line. Remove that phrase before the secondary-name check, so the
# word Depositary alone cannot demote every ADR.
ADS_RE = re.compile(r"\bAMERICAN\s+DEPO(?:S\w*)?", re.IGNORECASE)

# CIK groups where only one ticker is the common line. Every other tracked
# ticker in that CIK is a preferred, note or CVR line (read from the SEC
# filing names, checked 2026-12-15). An empty set means every listed line in
# that CIK is secondary.
SECONDARY_CIK_PRIMARY: dict[str, set[str]] = {
    "0001026214": {"FMCC"},   # Freddie Mac: OTC preferred series
    "0000310522": {"FNMA"},   # Fannie Mae: OTC preferred series
    "0000823277": set(),       # CHS Inc: every listed line is a preferred note
    "0000092122": {"SO"},     # Southern Company: preferred and notes
    "0001004724": {"RHEP"},   # Regional Health: preferred series
    "0000886163": {"LGND"},   # Ligand: CVRs LGNDZ/LGNXZ/LGNYZ/LGNZZ
    "0001527541": {"WHLR"},   # Wheeler REIT: preferred series
    "0001050446": {"MSTR"},   # Strategy: preferred series and notes
}
# Common stocks whose ticker looks like a preferred or unit suffix. Each one
# was checked against the company: GOOGL (Alphabet), NEMCL (Newmont CDI) and
# SSTO (System1) are ordinary common lines.
SECONDARY_TICKER_EXCEPTIONS = {"GOOGL", "NEMCL", "SSTO"}
LLC_RE = re.compile(r"\bL\.?L\.?C\.?\b", re.IGNORECASE)
PARTNERS_WORD_RE = re.compile(r"\bPARTNERS\b", re.IGNORECASE)
CORP_SUFFIX_RE = re.compile(
    r"\b(INC|INCORPORATED|CORP|CORPORATION|CO|COMPANY|LTD|LIMITED|PLC|"
    r"NV|SA|SE|AG|REIT)\b\.?",
    re.IGNORECASE,
)
PREF_TICKER_RE = re.compile(r"-(?:P[A-Z]?|PR[A-Z])$", re.IGNORECASE)
UNIT_TICKER_RE = re.compile(r"-(?:U|W|WS|WT|UN|R|RT)$", re.IGNORECASE)

# Tags that show a partnership or LLC structure in SEC company facts.
PARTNER_TAGS = {
    "PartnersCapital",
    "PartnersCapitalIncludingPortionAttributableToNoncontrollingInterest",
    "PartnersCapitalAccount",
    "LimitedPartnersCapitalAccount",
    "GeneralPartnersCapitalAccount",
    "MembersEquity",
    "MembersEquityIncludingPortionAttributableToNoncontrollingInterest",
}
EQUITY_TAGS = {
    "StockholdersEquity",
    "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest",
    "CommonStockholdersEquity",
}

# Ticker overrides from the latest 10-K tax sentence (checked 2026-12-15).
# An LLC name cannot show its tax status, and a facts tag can mislead:
# SunocoCorp LLC carries partners' capital but its 10-K says it is taxed as a
# corporation. Each row below was read one by one; keep the source in the reason.
ENTITY_OVERRIDES: dict[str, tuple[str, str]] = {
    "AMJB": ("Fund", "Alerian MLP Index ETN; CIK 19617 is JPMorgan Chase"),
    "SDSYA": ("Partnership", "10-K: taxed as a partnership"),
    "GBLI": ("Partnership", "10-K: publicly traded partnership for U.S. tax"),
    "LBRA": ("Partnership", "10-K: classified as a partnership for U.S. tax"),
    "MDBH": ("Partnership", "10-K: treated as a partnership"),
    "OZ": ("Partnership", "10-K: treated as a partnership since 2020"),
    "TRLC": ("Fund", "10-K: partnership fund"),
    "PHXE-P": ("Preferred/Secondary", "preferred line of a partnership LLC"),
    "OAK-PA": ("Preferred/Secondary", "preferred line of a partnership LLC"),
    "OAK-PB": ("Preferred/Secondary", "preferred line of a partnership LLC"),
    "SUNC": ("Corporation", "10-K: taxed as a corporation"),
    "KANP": ("Corporation", "10-K: elected to be taxed as a corporation"),
    "WBI": ("Corporation", "10-K: elected to be taxed as a corporation"),
    "FPH": ("Corporation", "10-K: elected to be taxed as a corporation"),
    "AHMA": ("Uncertain", "no 10-K or 20-F found to show tax status"),
}


def _text(value) -> str:
    """A clean string. A real ticker 'NA' is kept; only a true NaN is empty."""
    if value is None:
        return ""
    try:
        if pd.isna(value):
            return ""
    except (TypeError, ValueError):
        pass
    return str(value).strip()


def _cik_text(value) -> str:
    """A CIK as 10 digits, or ''. Handles 1061219, 1061219.0 and '1061219'."""
    raw = _text(value)
    if not raw:
        return ""
    try:
        return str(int(float(raw))).zfill(10)
    except (TypeError, ValueError):
        return raw.zfill(10) if raw.isdigit() else ""


def _result(entity_type: str, reasons: list[str], confidence: str) -> dict:
    if entity_type not in ENTITY_TYPES:
        raise ValueError(f"unknown entity type: {entity_type}")
    # A royalty trust is not a legal partnership, but it is a K-1 pass-through
    # entity and belongs with the partnerships in the gate.
    is_partnership = entity_type in ("Partnership", "Royalty Trust")
    return {
        "entity_type": entity_type,
        "is_partnership": bool(is_partnership),
        "reasons": list(reasons),
        "confidence": confidence,
    }


def classify_entity(
    name: str,
    sec_name: str = "",
    quote_type: str = "",
    cik: str = "",
    tags: set[str] | None = None,
    forms: list[str] | None = None,
    alt_name: str = "",
) -> dict:
    """Classify one listed line.

    `name` is the display name (the wide list has the full name; the scan
    truncates it). `sec_name` is the SEC `entityName` when it is known.
    `alt_name` is the other display name when the caller has two (the scan
    short name often keeps "Depositary Shares", "Warrant" or "ETF" that the
    wide name drops). `tags` are the us-gaap tag names present in the company
    facts. `forms` is accepted for callers that have filing forms; it is not
    needed today.
    """
    name = _text(name)
    sec_name = _text(sec_name)
    alt_name = _text(alt_name)
    quote_type = _text(quote_type).upper()
    tags = {str(t) for t in (tags or set())}
    forms = [str(f).upper() for f in (forms or [])]
    names = [n for n in (name, sec_name, alt_name) if n]
    secondary_names = [ADS_RE.sub(" ", n) for n in names]

    def any_match(regex) -> bool:
        return any(regex.search(n) for n in names)

    reasons: list[str] = []

    # 1. A preferred series, warrant, unit or right is a secondary line.
    #    The ticker check (ET-PI, OAK-PA) lives in classify_frame, because this
    #    function has no ticker argument.
    if any(SECONDARY_RE.search(n) for n in secondary_names):
        reasons.append("name has a preferred/unit/warrant word")
        return _result("Preferred/Secondary", reasons, "high")

    # 2. A royalty trust is a pass-through, not a corporation.
    if any_match(ROYALTY_RE):
        reasons.append("name has ROYALTY TRUST")
        return _result("Royalty Trust", reasons, "high")

    # 3. A fund, ETF or ETN is not an operating company.
    if any_match(FUND_RE) or quote_type in {"ETF", "MUTUALFUND"}:
        reasons.append("name or quote type is a fund/ETF/ETN")
        return _result("Fund", reasons, "high")

    # 4. An explicit LP, MLP or limited partnership.
    if any_match(LP_RE):
        reasons.append("name has LP/MLP/limited partnership")
        return _result("Partnership", reasons, "high")

    # 5. A clear corporate suffix wins over an odd SEC name. The SEC facts for
    #    Bank of America's CIK say "BofA Finance LLC", a subsidiary; the listed
    #    name says CORP, so the listed line is a corporation.
    if any_match(CORP_SUFFIX_RE):
        reasons.append("name has a corporate suffix")
        return _result("Corporation", reasons, "high")

    # 6. An LLC is not enough by itself: an LLC can elect C-corp tax status.
    if any_match(LLC_RE):
        if tags & PARTNER_TAGS:
            reasons.append("LLC and SEC facts have partners' capital")
            return _result("Partnership", reasons, "medium")
        if tags & EQUITY_TAGS:
            reasons.append("LLC and SEC facts have stockholders' equity")
            return _result("Corporation", reasons, "medium")
        reasons.append("LLC; tax status is not known from the name")
        return _result("Uncertain", reasons, "low")

    # 7. SEC facts can show a partnership even when the name is truncated.
    if tags & PARTNER_TAGS:
        reasons.append("SEC facts have partners' capital")
        return _result("Partnership", reasons, "medium")

    # 8. "Partners" without LP and without a corporate suffix is a question,
    #    not a partnership. This catches a truncated name such as
    #    "Enterprise Products Partners L." when the full name is not available.
    if any_match(PARTNERS_WORD_RE) and not any_match(CORP_SUFFIX_RE):
        reasons.append("name has Partners but no LP or corporate suffix")
        return _result("Uncertain", reasons, "low")

    # 9. Default: a normal corporation.
    reasons.append("no partnership, fund or trust evidence")
    return _result("Corporation", reasons, "high")


def _read_sec_name(cik: str, facts_dir: Path) -> str:
    """Read only the start of the facts file to get entityName. Fast."""
    cik = _cik_text(cik)
    if not cik:
        return ""
    path = facts_dir / f"facts_{cik}.json"
    if not path.exists():
        return ""
    try:
        with path.open("r", encoding="utf-8", errors="replace") as fh:
            head = fh.read(16384)
        m = re.search(r'"entityName"\s*:\s*"([^"]*)"', head)
        return m.group(1) if m else ""
    except OSError:
        return ""


def _read_sec_tags(cik: str, facts_dir: Path) -> set[str]:
    """Full facts read for the few rows that need tag evidence."""
    cik = _cik_text(cik)
    if not cik:
        return set()
    path = facts_dir / f"facts_{cik}.json"
    if not path.exists():
        return set()
    try:
        data = json.loads(path.read_text(encoding="utf-8", errors="replace"))
    except (OSError, ValueError):
        return set()
    facts = data.get("facts") if isinstance(data, dict) else None
    if not isinstance(facts, dict):
        return set()
    out: set[str] = set()
    for taxonomy in facts.values():
        if isinstance(taxonomy, dict):
            out.update(str(k) for k in taxonomy)
    return out


def _wide_names() -> dict[str, str]:
    """Ticker -> full name from the wide list. The scan name is truncated."""
    if not WIDE_PATH.exists():
        return {}
    try:
        wide = pd.read_csv(WIDE_PATH, keep_default_na=False, na_values=[""], low_memory=False)
    except (OSError, ValueError):
        return {}
    if "ticker" not in wide.columns or "name" not in wide.columns:
        return {}
    return {
        _text(t).upper(): _text(n)
        for t, n in zip(wide["ticker"], wide["name"])
        if _text(t)
    }


def _ticker_of(row) -> str:
    for key in ("Ticker", "ticker", "Symbol", "symbol"):
        if key in row and _text(row[key]):
            return _text(row[key]).upper()
    return ""


def _company_of(row) -> str:
    for key in ("Company", "company", "Name", "name"):
        if key in row and _text(row[key]):
            return _text(row[key])
    return ""


def _cik_of(row) -> str:
    for key in ("CIK", "cik"):
        if key in row:
            return _cik_text(row[key])
    return ""


def _primary_index(group: pd.DataFrame) -> int:
    """Pick the primary line of a CIK group: no preferred suffix, best coverage."""
    def key(idx):
        row = group.loc[idx]
        ticker = _text(row.get("Ticker", "")).upper()
        preferred = bool(PREF_TICKER_RE.search(ticker) or UNIT_TICKER_RE.search(ticker))
        coverage = pd.to_numeric(pd.Series([row.get("Evidence Coverage %", 0)]),
                                 errors="coerce").fillna(0).iloc[0]
        return (preferred, -float(coverage), len(ticker), ticker)

    return min(group.index, key=key)


def classify_frame(
    df: pd.DataFrame,
    cik_meta: dict | None = None,
    facts_dir: str | Path | None = None,
) -> pd.DataFrame:
    """Add entity columns to a scan frame.

    `df` needs a Ticker column. Company and CIK are used when present.
    `cik_meta` is an optional {ticker: {"name": ..., "tags": set, "quote_type": ...}}
    map for callers that already hold SEC data. `facts_dir` defaults to cache/.
    """
    if df is None or len(df) == 0:
        out = df.copy() if isinstance(df, pd.DataFrame) else pd.DataFrame()
        for col in ("Entity Type", "Is Partnership", "Entity Reasons", "Entity Confidence"):
            if col not in out.columns:
                out[col] = pd.Series(dtype=object)
        return out

    out = df.copy()
    facts_dir = Path(facts_dir) if facts_dir else CACHE_DIR
    wide = _wide_names()
    meta = cik_meta or {}

    types: list[str] = []
    partnerships: list[bool] = []
    reasons_out: list[str] = []
    confidence_out: list[str] = []

    for _, row in out.iterrows():
        ticker = _ticker_of(row)
        cik = _cik_of(row)
        company = _company_of(row)
        info = meta.get(ticker, {}) if isinstance(meta, dict) else {}
        full_name = _text(info.get("name")) or wide.get(ticker) or company
        sec_name = _text(info.get("sec_name")) or _read_sec_name(cik, facts_dir)
        tags = set(info.get("tags") or ())
        quote_type = _text(info.get("quote_type"))

        override = ENTITY_OVERRIDES.get(ticker)
        if override:
            kind, why = override
            types.append(kind)
            partnerships.append(kind in ("Partnership", "Royalty Trust"))
            reasons_out.append(why)
            confidence_out.append("high")
            continue

        # The ticker check belongs here: classify_entity has no ticker argument.
        if PREF_TICKER_RE.search(ticker) or UNIT_TICKER_RE.search(ticker):
            reasons = ["ticker has a preferred/unit suffix"]
            if full_name:
                reasons.append(f"name: {full_name}")
            types.append("Preferred/Secondary")
            partnerships.append(False)
            reasons_out.append("; ".join(reasons))
            confidence_out.append("high")
            continue

        # Full tag read only when the name alone cannot decide.
        if not tags and (LLC_RE.search(full_name) or PARTNERS_WORD_RE.search(full_name)):
            tags = _read_sec_tags(cik, facts_dir)

        res = classify_entity(
            name=full_name,
            sec_name=sec_name,
            quote_type=quote_type,
            cik=cik,
            tags=tags,
            alt_name=company,
        )
        types.append(res["entity_type"])
        partnerships.append(res["is_partnership"])
        reasons_out.append("; ".join(res["reasons"]))
        confidence_out.append(res["confidence"])

    out["Entity Type"] = types
    out["Is Partnership"] = partnerships
    out["Entity Reasons"] = reasons_out
    out["Entity Confidence"] = confidence_out

    if "CIK" in out.columns:
        ciks = out["CIK"].map(_cik_text)

        def mark_secondary(idx, why: str, confidence: str = "high") -> None:
            out.at[idx, "Entity Type"] = "Preferred/Secondary"
            out.at[idx, "Is Partnership"] = False
            old = _text(out.at[idx, "Entity Reasons"])
            out.at[idx, "Entity Reasons"] = f"{old}; {why}" if old else why
            out.at[idx, "Entity Confidence"] = confidence

        # A. CIK groups where the common ticker is known by hand. This catches
        #    truncated names such as CHSCO, LGNDZ and FNMAO.
        for idx in out.index[out["Entity Type"].eq("Corporation")]:
            cik = ciks.loc[idx]
            if cik not in SECONDARY_CIK_PRIMARY:
                continue
            ticker = _ticker_of(out.loc[idx]).upper()
            primary = SECONDARY_CIK_PRIMARY[cik]
            if ticker in primary:
                continue
            why = (f"secondary line in CIK {cik} (common line: {', '.join(sorted(primary))})"
                   if primary else f"all listed lines in CIK {cik} are preferred or notes")
            mark_secondary(idx, why)

        # B. In one CIK, a ticker that adds P/N/O/M/L/Z to a shorter common
        #    ticker is a preferred or note line. A ticker that adds U/W/R is a
        #    unit, warrant or right. Exceptions above are ordinary common lines.
        corp_mask = out["Entity Type"].eq("Corporation") & ciks.ne("")
        for cik, grp in out[corp_mask].groupby(ciks[corp_mask], sort=False):
            if len(grp) < 2:
                continue
            tickers = {_ticker_of(out.loc[i]).upper() for i in grp.index}
            for idx in grp.index:
                ticker = _ticker_of(out.loc[idx]).upper()
                if not ticker or ticker in SECONDARY_TICKER_EXCEPTIONS:
                    continue
                shorter = [o for o in tickers if o and o != ticker
                           and ticker.startswith(o) and len(o) < len(ticker)]
                if not shorter:
                    continue
                if ticker[-1] in "UWR":
                    mark_secondary(idx, f"ticker looks like a unit/warrant next to "
                                        f"{min(shorter, key=len)} in CIK {cik}")
                elif ticker[-1] in "PNOMLZ":
                    mark_secondary(idx, f"ticker adds a preferred/note suffix to "
                                        f"{min(shorter, key=len)} in CIK {cik}")

    # Extra lines of the same partnership share a CIK. Keep one primary line
    # and mark the rest as secondary. Do not do this for corporations: BRK-B
    # and GOOGL are normal share classes of a corporation.
    if "CIK" in out.columns:
        ciks = out["CIK"].map(_cik_text)
        for cik, group in out.groupby(ciks, sort=False):
            if not cik or len(group) < 2:
                continue
            group = group[group["Entity Type"].isin(["Partnership", "Royalty Trust"])]
            if len(group) < 2:
                continue
            primary = _primary_index(group)
            primary_ticker = _text(group.loc[primary].get("Ticker", ""))
            for idx in group.index:
                if idx == primary:
                    continue
                out.at[idx, "Entity Type"] = "Preferred/Secondary"
                out.at[idx, "Is Partnership"] = False
                old = _text(out.at[idx, "Entity Reasons"])
                add = f"same CIK as {primary_ticker}" if primary_ticker else "same CIK as the primary line"
                out.at[idx, "Entity Reasons"] = f"{old}; {add}" if old else add
                out.at[idx, "Entity Confidence"] = "medium"

    return out


def _self_test() -> int:
    cases = [
        # (name, sec_name, quote_type, ticker, tags, expected)
        ("Enterprise Products Partners L.", "ENTERPRISE PRODUCTS PARTNERS L.P.", "", "EPD", set(), "Partnership"),
        ("Energy Transfer LP", "", "", "ET", set(), "Partnership"),
        ("MPLX LP", "", "", "MPLX", set(), "Partnership"),
        ("Kimbell Royalty Partners", "KIMBELL ROYALTY PARTNERS, LP", "", "KRP", set(), "Partnership"),
        ("Black Stone Minerals, L.P.", "", "", "BSM", set(), "Partnership"),
        ("Enterprise Products Partners L.P. Units", "", "", "EPDU", set(), "Preferred/Secondary"),
        ("United States Oil Fund", "UNITED STATES OIL FUND, LP", "", "USO", set(), "Fund"),
        ("United States Brent Oil Fund, L", "UNITED STATES BRENT OIL FUND, LP", "", "BNO", set(), "Fund"),
        ("Alerian MLP Index ETN", "", "ETF", "AMJB", set(), "Fund"),
        ("United States Gasoline Fund LP", "", "ETF", "UGA", set(), "Fund"),
        ("Energy Transfer L.P. Series I Fixed", "", "", "ET-PI", set(), "Preferred/Secondary"),
        ("Empire State Realty OP, L.P.", "", "", "FISK", set(), "Partnership"),
        ("Empire State Realty OP, L.P.", "", "", "OGCP", set(), "Partnership"),
        ("JP Morgan Chase & Co.", "JPMORGAN CHASE & CO", "", "JPM", {"StockholdersEquity"}, "Corporation"),
        ("Vornado Realty Trust", "", "", "VNO", set(), "Corporation"),
        ("Virtus Investment Partners, Inc", "VIRTUS INVESTMENT PARTNERS, INC.", "", "VRTS", {"StockholdersEquity"}, "Corporation"),
        ("Green Brick Partners, Inc.", "", "", "GRBK", set(), "Corporation"),
        ("Apple Inc.", "Apple Inc.", "", "AAPL", {"StockholdersEquity", "GrossProfit"}, "Corporation"),
        ("SunocoCorp LLC", "", "", "SUNC", {"StockholdersEquity"}, "Corporation"),
        ("KAANAPALI LAND LLC", "", "", "KANP", {"PartnersCapital"}, "Partnership"),
        ("Some Truncated Partners L.", "", "", "XXXX", set(), "Uncertain"),
    ]
    failed = 0
    for name, sec_name, quote_type, ticker, tags, expected in cases:
        got = classify_entity(name=name, sec_name=sec_name, quote_type=quote_type,
                              cik=ticker, tags=tags)
        if got["entity_type"] != expected:
            failed += 1
            print(f"FAIL {ticker}: expected {expected}, got {got['entity_type']} ({got['reasons']})")
    alt_cases = [
        ("JPMORGAN CHASE & CO", "Alerian MLP Index ETN", "Fund"),
        ("U.S. Bancorp", "U.S. Bancorp Depositary Shares", "Preferred/Secondary"),
        ("VIX Short-Term Futures ETF", "VIX Short-Term Futures ETF", "Fund"),
        ("Apple Inc.", "Apple Inc.", "Corporation"),
        ("KANZHUN LIMITED - American Depo", "KANZHUN LIMITED - American Depo", "Corporation"),
        ("Arch Capital Group Ltd. - Depos", "Arch Capital Group Ltd. - Depos", "Preferred/Secondary"),
        ("Air T, Inc. - Trust Preferred S", "Air T, Inc. - Trust Preferred S", "Preferred/Secondary"),
        ("CHS Inc - Preferred", "CHS Inc - Preferred", "Preferred/Secondary"),
        ("SLM Corporation - Floating Rate", "SLM Corporation - Floating Rate", "Preferred/Secondary"),
        ("PennantPark Floating Rate Capital Ltd.", "PennantPark Floating Rate Capital Ltd.", "Corporation"),
        ("Preferred Bank", "Preferred Bank", "Corporation"),
        ("Ligand Pharmaceuticals Incorporated", "Ligand Pharmaceuticals Incorporated", "Corporation"),
    ]
    for name, alt_name, expected in alt_cases:
        got = classify_entity(name=name, alt_name=alt_name)
        if got["entity_type"] != expected:
            failed += 1
            print(f"FAIL alt {name!r}: expected {expected}, got {got['entity_type']} ({got['reasons']})")
    # Ticker-only preferred cases go through classify_frame.
    frame = pd.DataFrame({
        "Ticker": ["ET", "ET-PI", "ESBA", "FISK", "OGCP", "OAK-PA", "OAK-PB",
                   "SDSYA", "GBLI", "TRLC", "SUNC", "KANP", "AHMA",
                   "FMCC", "FMCCG", "CHSCO", "CHSCL", "SO", "SOJF",
                   "RHEP", "RHEPA", "LGND", "LGNDZ", "WHLR", "WHLRP",
                   "MSTR", "STRD", "GOOGL", "NEMCL", "SSTO", "NA",
                   "ZZZA", "ZZZAU", "ZZZAP"],
        "Company": ["Energy Transfer LP", "Energy Transfer L.P. Series I",
                    "Empire State Realty OP, L.P.", "Empire State Realty OP, L.P.",
                    "Empire State Realty OP, L.P.", "Brookfield Oaktree Holdings, LLC",
                    "Brookfield Oaktree Holdings, LLC", "South Dakota Soybean Processors LLC",
                    "Global Indemnity Group, LLC", "TriLinc Global Impact Fund LLC",
                    "SunocoCorp LLC", "KAANAPALI LAND LLC", "AMBITIONS ENTERPRISE MANAGEMENT CO. L.L.C",
                    "Freddie Mac", "Freddie Mac", "CHS Inc", "CHS Inc",
                    "Southern Company", "Southern Company", "Regional Health Properties",
                    "Regional Health Properties", "Ligand Pharmaceuticals",
                    "Ligand Pharmaceuticals", "Wheeler Real Estate", "Wheeler Real Estate",
                    "Strategy Inc", "Strategy Inc", "Alphabet Inc.", "Newmont Corporation",
                    "System1, Inc.", "Nano Labs", "Zeta Test Corp", "Zeta Test Corp", "Zeta Test Corp"],
        "CIK": ["0001276187", "0001276187", "0001606131", "0001606131",
                "0001606131", "0001403528", "0001403528", "0001160428", "0001591670",
                "0001538394", "0002080926", "0000873915", "0001706946",
                "0001026214", "0001026214", "0000823277", "0000823277",
                "0000092122", "0000092122", "0001004724", "0001004724",
                "0000886163", "0000886163", "0001527541", "0001527541",
                "0001050446", "0001050446", "0001652044", "0001164727",
                "0001805833", "0001111111", "0002222222", "0002222222", "0002222222"],
        "Evidence Coverage %": [90, 20, 80, 40, 30, 50, 45, 60, 50, 40, 60, 50, 40,
                                80, 20, 30, 30, 90, 20, 80, 30, 80, 20, 80, 30, 80, 20,
                                90, 90, 90, 70, 80, 30, 20],
    })
    got = classify_frame(frame, facts_dir=Path("/nonexistent"))
    checks = {
        "ET": "Partnership",
        "ET-PI": "Preferred/Secondary",
        "ESBA": "Partnership",
        "FISK": "Preferred/Secondary",
        "OGCP": "Preferred/Secondary",
        "OAK-PA": "Preferred/Secondary",
        "OAK-PB": "Preferred/Secondary",
        "SDSYA": "Partnership",
        "GBLI": "Partnership",
        "TRLC": "Fund",
        "SUNC": "Corporation",
        "KANP": "Corporation",
        "AHMA": "Uncertain",
        "FMCC": "Corporation", "FMCCG": "Preferred/Secondary",
        "CHSCO": "Preferred/Secondary", "CHSCL": "Preferred/Secondary",
        "SO": "Corporation", "SOJF": "Preferred/Secondary",
        "RHEP": "Corporation", "RHEPA": "Preferred/Secondary",
        "LGND": "Corporation", "LGNDZ": "Preferred/Secondary",
        "WHLR": "Corporation", "WHLRP": "Preferred/Secondary",
        "MSTR": "Corporation", "STRD": "Preferred/Secondary",
        "GOOGL": "Corporation", "NEMCL": "Corporation", "SSTO": "Corporation",
        "NA": "Corporation", "ZZZA": "Corporation", "ZZZAU": "Preferred/Secondary",
        "ZZZAP": "Preferred/Secondary",
    }
    for ticker, expected in checks.items():
        row = got[got["Ticker"] == ticker].iloc[0]
        if row["Entity Type"] != expected:
            failed += 1
            print(f"FAIL frame {ticker}: expected {expected}, got {row['Entity Type']}")
    if failed:
        print(f"self-test FAILED: {failed} case(s)")
        return 1
    print(f"self-test OK: {len(cases)} entity cases and {len(checks)} frame cases")
    return 0


def _run_scan(scan_path: str, out_path: str) -> int:
    path = Path(scan_path)
    if not path.exists():
        print(f"scan not found: {path}")
        return 2
    df = pd.read_csv(path, keep_default_na=False, na_values=[""], low_memory=False)
    out = classify_frame(df)
    counts = out["Entity Type"].value_counts().to_dict()
    counts = {k: int(counts.get(k, 0)) for k in ENTITY_TYPES}

    def rows_for(kind: str) -> list[dict]:
        part = out[out["Entity Type"] == kind]
        return [
            {
                "ticker": _text(r.get("Ticker", "")),
                "company": _company_of(r),
                "cik": _cik_of(r),
                "entity_type": kind,
                "is_partnership": bool(r.get("Is Partnership", False)),
                "confidence": _text(r.get("Entity Confidence", "")),
                "reasons": _text(r.get("Entity Reasons", "")),
            }
            for _, r in part.iterrows()
        ]

    payload = {
        "scanned": int(len(out)),
        "counts": counts,
        "partnerships": rows_for("Partnership"),
        "royalty_trusts": rows_for("Royalty Trust"),
        "funds": rows_for("Fund"),
        "secondary_lines": rows_for("Preferred/Secondary"),
        "uncertain": rows_for("Uncertain"),
    }
    out_file = Path(out_path)
    out_file.parent.mkdir(parents=True, exist_ok=True)
    out_file.write_text(json.dumps(payload, indent=1), encoding="utf-8")

    print(f"scanned {len(out):,} rows from {path}")
    for kind in ENTITY_TYPES:
        print(f"  {kind:20} {counts[kind]:,}")
    print(f"  partnership lines  {counts['Partnership'] + counts['Royalty Trust']:,}")
    print(f"  non-corporation    {len(out) - counts['Corporation']:,}")
    print(f"wrote {out_file}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Classify listed lines by entity type.")
    parser.add_argument("--self-test", action="store_true", help="run the hand cases")
    parser.add_argument("--scan", default=str(SCAN_PATH), help="saved scan CSV or CSV.GZ")
    parser.add_argument("--out", default=str(ROOT / "scratch" / "entity_classify.json"),
                        help="where to write the JSON summary")
    args = parser.parse_args(argv)
    if args.self_test:
        return _self_test()
    return _run_scan(args.scan, args.out)


if __name__ == "__main__":
    raise SystemExit(main())
