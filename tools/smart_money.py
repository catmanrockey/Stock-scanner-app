#!/usr/bin/env python3
"""Big investor portfolios from SEC Form 13F filings (free, no API key).

Large managers file Form 13F-HR with the SEC 45 days after each quarter end.
The filing lists each US-listed long position: issuer, class, CUSIP, reported
value and share count. This module reads the latest filing (and the one before
it for the share change) for a curated list of well-known investors and firms,
computes each holding's weight in the reported portfolio, and caches the result
as JSON.

Tickers come from the project's own ticker/name list, the SEC company tickers
file, and OpenFIGI for the largest holdings (CUSIP lookup, no key required).
The 13F itself carries no ticker, so a blank ticker never hides the issuer.

Files:
    cache/smart_money/portfolio_<CIK>.json   parsed latest two quarters
    cache/smart_money/cusip_tickers.json     CUSIP -> US ticker cache
    data/smart_money.json                    small summary for the overview cards
    data/smart_money_overlap.csv.gz          ticker -> manager positions (fund overlap)

Usage:
    python tools/smart_money.py --fetch      # read all managers, save summary + overlap
    python tools/smart_money.py --auto       # fetch only when the saved list is 14 days old
    python tools/smart_money.py --overlap    # rebuild the overlap file from cache
    python tools/smart_money.py --check      # offline parser and file checks
"""
from __future__ import annotations

import bisect
import csv
import datetime
import gzip
import json
import os
import re
import statistics
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
CACHE_DIR = Path(os.environ.get("SCANNER_CACHE", ROOT / "cache")) / "smart_money"
DATA_DIR = Path(os.environ.get("SCANNER_DATA", ROOT / "data"))
SUMMARY_PATH = DATA_DIR / "smart_money.json"
OVERLAP_PATH = DATA_DIR / "smart_money_overlap.csv.gz"
OVERLAP_COLUMNS = ["ticker", "fund_id", "put_call", "weight", "value", "shares",
                   "share_change", "share_change_pct", "new_position", "period", "quarter"]
USER_AGENT = "InstitutionalStockScanner research@example.com"
OPENFIGI_URL = "https://api.openfigi.com/v3/mapping"
MIN_INTERVAL = 0.13          # ~7.5 requests/s, under the SEC 10/s cap
PORTFOLIO_TTL_HOURS = 20.0   # a daily refresh is enough for a quarterly filing
REFRESH_EVERY_DAYS = 14.0    # automatic refresh of the saved 13F list
AUTO_RETRY_HOURS = 24.0      # wait this long after a failed automatic attempt
AUTO_STATE_PATH = CACHE_DIR / "auto_refresh.json"
SUMMARY_TOP = 8              # holdings saved in the overview cards

# ------------------------------------------------------------------ the list
# Each manager: label, legal filer, SEC CIK and a plain description. The CIKs
# were checked against data.sec.gov/submissions on 2026-12-20.
INVESTORS = [
    # Value investors
    {"id": "berkshire", "name": "Warren Buffett", "firm": "Berkshire Hathaway Inc.",
     "cik": "0001067983", "style": "Value", "note": "Long-term owner of whole companies and big US stocks."},
    {"id": "pershing", "name": "Bill Ackman", "firm": "Pershing Square Inc.",
     "cik": "0002026053", "style": "Value", "note": "Concentrated activist picks. New filer CIK from 2026."},
    {"id": "baupost", "name": "Seth Klarman", "firm": "Baupost Group LLC",
     "cik": "0001061768", "style": "Value", "note": "Deep-value and special situations."},
    {"id": "akre", "name": "Chuck Akre", "firm": "Akre Capital Management LLC",
     "cik": "0001112520", "style": "Value", "note": "High-quality compounders held for years."},
    {"id": "fundsmith", "name": "Terry Smith", "firm": "Fundsmith LLP",
     "cik": "0001569205", "style": "Value", "note": "Buy good companies, hold them, do little."},
    {"id": "himalaya", "name": "Li Lu", "firm": "Himalaya Capital Management LLC",
     "cik": "0001709323", "style": "Value", "note": "Concentrated value with a long horizon."},
    {"id": "dalal", "name": "Mohnish Pabrai", "firm": "Dalal Street LLC",
     "cik": "0001549575", "style": "Value", "note": "Few bets, low cost, heavy reading."},
    {"id": "harris", "name": "Bill Nygren", "firm": "Harris Associates L.P. (Oakmark)",
     "cik": "0000813917", "style": "Value", "note": "Oakmark funds: value with a long view."},
    {"id": "fairfax", "name": "Prem Watsa", "firm": "Fairfax Financial Holdings Ltd.",
     "cik": "0000915191", "style": "Value", "note": "Insurance group with a value portfolio."},
    {"id": "dodge", "name": "Dodge & Cox", "firm": "Dodge & Cox",
     "cik": "0000200217", "style": "Value", "note": "Team-run value funds since 1931."},
    # Hedge funds and activists
    {"id": "scion", "name": "Michael Burry", "firm": "Scion Asset Management LLC",
     "cik": "0001649339", "style": "Hedge fund", "note": "Deep-value bets. Latest EDGAR filing is older."},
    {"id": "appaloosa", "name": "David Tepper", "firm": "Appaloosa LP",
     "cik": "0001656456", "style": "Hedge fund", "note": "Distressed and event-driven bets."},
    {"id": "thirdpoint", "name": "Daniel Loeb", "firm": "Third Point LLC",
     "cik": "0001040273", "style": "Hedge fund", "note": "Event-driven and activist positions."},
    {"id": "icahn", "name": "Carl Icahn", "firm": "Icahn Carl C",
     "cik": "0000921669", "style": "Hedge fund", "note": "Activist stakes and controlled companies."},
    {"id": "soros", "name": "George Soros", "firm": "Soros Fund Management LLC",
     "cik": "0001029160", "style": "Hedge fund", "note": "Macro and family office positions."},
    {"id": "bridgewater", "name": "Ray Dalio", "firm": "Bridgewater Associates LP",
     "cik": "0001350694", "style": "Hedge fund", "note": "Systematic macro; 13F shows ETF and equity legs."},
    {"id": "citadel", "name": "Ken Griffin", "firm": "Citadel Advisors LLC",
     "cik": "0001423053", "style": "Hedge fund", "note": "Multi-strategy firm; many small positions and options."},
    {"id": "millennium", "name": "Israel Englander", "firm": "Millennium Management LLC",
     "cik": "0001273087", "style": "Hedge fund", "note": "Multi-manager firm with thousands of positions."},
    {"id": "point72", "name": "Steve Cohen", "firm": "Point72 Asset Management L.P.",
     "cik": "0001603466", "style": "Hedge fund", "note": "Multi-strategy firm."},
    {"id": "renaissance", "name": "Renaissance Technologies", "firm": "Renaissance Technologies LLC",
     "cik": "0001037389", "style": "Hedge fund", "note": "Quant fund; many small positions."},
    {"id": "duquesne", "name": "Stanley Druckenmiller", "firm": "Duquesne Family Office LLC",
     "cik": "0001536411", "style": "Hedge fund", "note": "Macro investor's family office."},
    {"id": "tiger", "name": "Chase Coleman", "firm": "Tiger Global Management LLC",
     "cik": "0001167483", "style": "Hedge fund", "note": "Growth-focused hedge fund."},
    # Growth investors
    {"id": "ark", "name": "Cathie Wood", "firm": "ARK Investment Management LLC",
     "cik": "0001697748", "style": "Growth", "note": "Disruptive-innovation funds; active every day."},
    {"id": "thiel", "name": "Peter Thiel", "firm": "Thiel Macro LLC",
     "cik": "0001562087", "style": "Growth", "note": "Concentrated macro and technology bets."},
    {"id": "coatue", "name": "Philippe Laffont", "firm": "Coatue Management LLC",
     "cik": "0001135730", "style": "Growth", "note": "Technology and growth investing."},
    {"id": "baillie", "name": "Baillie Gifford", "firm": "Baillie Gifford & Co",
     "cik": "0001088875", "style": "Growth", "note": "Long-horizon growth funds from Edinburgh."},
    # Large firms and institutions
    {"id": "blackrock", "name": "BlackRock", "firm": "BlackRock, Inc.",
     "cik": "0002012383", "style": "Large firm", "note": "Index and active funds; thousands of positions."},
    {"id": "statestreet", "name": "State Street", "firm": "State Street Corp",
     "cik": "0000093751", "style": "Large firm", "note": "Index funds and ETFs (SPDR)."},
    {"id": "fidelity", "name": "Fidelity Investments", "firm": "FMR LLC",
     "cik": "0000315066", "style": "Large firm", "note": "Fidelity's funds and accounts; thousands of positions."},
    {"id": "alphabet", "name": "Alphabet", "firm": "Alphabet Inc.",
     "cik": "0001652044", "style": "Large firm", "note": "The company's own reported investment portfolio."},
]
BY_ID = {row["id"]: row for row in INVESTORS}
# Trailing words a 13F issuer name adds after the company (Camtek Ltd/Israel).
_GEO_WORDS = frozenset({
    "ISRAEL", "CAYMAN", "ISLANDS", "IRELAND", "BERMUDA", "CANADA", "LUXEMBOURG",
    "NETHERLANDS", "SWITZERLAND", "UNITED", "KINGDOM", "STATES", "JERSEY", "SINGAPORE",
    "CHINA", "HONG", "KONG", "JAPAN", "FRANCE", "GERMANY", "SWEDEN", "DENMARK",
    "FINLAND", "SPAIN", "ITALY", "AUSTRALIA", "BRAZIL", "MEXICO", "INDIA", "KOREA",
    "TAIWAN", "PANAMA", "MONACO", "GREECE", "MALTA", "CYPRUS", "DELAWARE", "DEL",
    "MD", "USA", "US", "UK", "YORK", "DE", "RI", "PA", "OH", "NJ", "VA", "MA",
    "CA", "TX", "FL", "GA", "IL", "MI", "MN", "MO", "WI", "CT", "IN", "IND",
})


def _looks_like_fund_title(title: str) -> bool:
    """True for ETF/trust/fund names that cannot be mapped by name alone."""
    up = re.sub(r"\s+", " ", str(title or "").upper()).strip()
    words = set(up.replace("/", " ").replace(",", " ").split())
    return (bool(words & {"ETF", "ETN"}) or "EXCHANGE TRADED" in up
            or up.endswith(("TRUST", "FUND", "TR", "SERIES")) or " FUND " in up
            or bool(re.search(r"\bTRUST\b.*\b(?:I{1,3}|IV|V|SERIES)\b", up)))

# ---------------------------------------------------------------- small tools
_last_call = 0.0
_openfigi_block_until = 0.0


def _throttle() -> None:
    global _last_call
    now = time.monotonic()
    if now - _last_call < MIN_INTERVAL:
        time.sleep(MIN_INTERVAL - (now - _last_call))
    _last_call = time.monotonic()


def _get(url: str, timeout: int = 20):
    """One polite SEC GET. None on any failure, so callers can show a message."""
    global _last_call
    _throttle()
    try:
        r = requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=timeout)
    except requests.RequestException as exc:
        print(f"note: SEC request failed: {url} ({type(exc).__name__})", flush=True)
        return None
    if r.status_code != 200:
        print(f"note: SEC returned HTTP {r.status_code}: {url}", flush=True)
        return None
    return r


def _read_json(path: Path, default=None):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {} if default is None else default


def _write_json(path: Path, data) -> None:
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = Path(str(path) + ".tmp")
        tmp.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, path)
    except OSError:
        pass  # read-only deploy: keep the result in memory, no cache file


def _age_hours(stamp: str | None) -> float:
    if not stamp:
        return 1e9
    try:
        when = datetime.datetime.fromisoformat(str(stamp).replace("Z", "+00:00"))
        if when.tzinfo is None:
            when = when.replace(tzinfo=datetime.timezone.utc)
        now = datetime.datetime.now(datetime.timezone.utc)
        return max(0.0, (now - when).total_seconds() / 3600.0)
    except ValueError:
        return 1e9


def _num(value) -> float:
    try:
        text = str(value or "").replace(",", "").replace("$", "").strip()
        number = float(text)
        return number if number == number else 0.0
    except (TypeError, ValueError):
        return 0.0


def quarter_label(report_date: str | None) -> str:
    """'2026-09-30' -> 'Q3 2026'."""
    try:
        day = datetime.date.fromisoformat(str(report_date)[:10])
        return f"Q{(day.month - 1) // 3 + 1} {day.year}"
    except (TypeError, ValueError):
        return str(report_date or "N/A")


def is_stale(report_date: str | None, today: datetime.date | None = None) -> bool:
    """True when the latest 13F-HR period is older than about 13 months."""
    try:
        day = datetime.date.fromisoformat(str(report_date)[:10])
    except (TypeError, ValueError):
        return True
    return ((today or datetime.date.today()) - day).days > 400


def money_label(value) -> str:
    """Compact dollar label: $1.23T, $45.6B, $789.0M, $12.3K."""
    number = _num(value)
    if number <= 0:
        return "$0"
    for size, suffix in ((1e12, "T"), (1e9, "B"), (1e6, "M"), (1e3, "K")):
        if number >= size:
            return f"${number / size:,.2f}{suffix}"
    return f"${number:,.0f}"


def reported_price_per_share(value, shares) -> float:
    """Quarter-end reported value divided by the shares in the same 13F row.

    A 13F filing shows shares and value at the report date. It has no purchase
    price and no cost basis, so this is the reported price at quarter end, not
    what the manager paid for the position.
    """
    v, s = _num(value), _num(shares)
    if v <= 0 or s <= 0:
        return float("nan")
    return v / s


# ---------------------------------------------------------------- name lookup
def _ticker_key(raw) -> str:
    """One ticker form everywhere: BRK.B, BRK/B -> BRK-B."""
    return str(raw or "").strip().upper().replace(".", "-").replace("/", "-")


_ABBREV = {
    "FINL": "FINANCIAL", "SVCS": "SERVICES", "SVSC": "SERVICES", "SV": "SERVICES",
    "SYS": "SYSTEMS", "INVTS": "INVESTMENTS", "FMRS": "FARMERS", "MKT": "MARKET",
    "HLTH": "HEALTH", "SOLNS": "SOLUTIONS", "ASSOC": "ASSOCIATES", "FGHT": "FREIGHT",
    "INSTRS": "INSTRUMENTS", "INTL": "INTERNATIONAL", "MACS": "MACHINES",
    "MACHS": "MACHINES",
    "MTRS": "MOTORS", "MTR": "MOTOR", "MGMT": "MANAGEMENT",
    "HLDGS": "HOLDINGS", "HLDG": "HOLDING", "HLDNGS": "HOLDINGS", "HLDNG": "HOLDING",
    "PETE": "PETROLEUM", "PWR": "POWER", "ELEC": "ELECTRIC", "PPTY": "PROPERTY",
    "RLTY": "REALTY", "PPTYS": "PROPERTIES", "COS": "COMPANIES", "NY": "NEW YORK",
    "INDS": "INDUSTRIES", "INDL": "INDUSTRIAL", "MATLS": "MATERIALS",
    "LABS": "LABORATORIES", "RES": "RESOURCES", "STR": "STREET", "BK": "BANK",
    "BKS": "BANKS", "SOUTHN": "SOUTHERN", "WKS": "WORKS", "AIRLS": "AIRLINES",
    "CTRS": "CENTERS", "CMNTYS": "COMMUNITIES", "CTZNS": "CITIZENS",
    "MNG": "MINING", "INVT": "INVESTMENT", "INVS": "INVESTORS",
    "UTILS": "UTILITIES", "MFG": "MANUFACTURING", "ELECTRS": "ELECTRONICS",
    "RESH": "RESEARCH", "ENTMT": "ENTERTAINMENT", "TRANSN": "TRANSPORTATION",
    "TRANSP": "TRANSPORTATION", "TRANS": "TRANSPORT", "NATL": "NATIONAL",
    "GEN": "GENERAL", "AMERN": "AMERICAN", "TOB": "TOBACCO", "CDA": "CANADA",
    "WHSL": "WHOLESALE", "APT": "APARTMENT", "RIV": "RIVER", "WTR": "WATER",
    "PMTS": "PAYMENTS", "CAP": "CAPITAL", "TECH": "TECHNOLOGY",
    "TR": "TRUST", "MTN": "MOUNTAIN", "SVC": "SERVICE", "MKTS": "MARKETS",
}
_LEGAL_WORDS = (
    "INC", "INCORPORATED", "CORP", "CORPORATION", "COMPANY", "LTD", "LIMITED",
    "PLC", "NV", "SA", "SE", "AG", "GROUP", "HOLDINGS", "HOLDING",
    "PARTNERS", "PROPERTIES", "INDUSTRIES", "INDUSTRIAL", "TECHNOLOGIES",
    "SERVICES", "SOLUTIONS", "INVESTORS", "MANAGEMENT", "RESOURCES",
    "LABORATORIES", "MATERIALS", "ELECTRONICS", "AIRLINES", "COMMUNITIES",
    "DELAWARE", "DEL",
) + tuple(_GEO_WORDS)


def _norm_issuer_name(raw: str) -> str:
    """The same plain name key the app uses for SEC issuer names.

    Apostrophes are dropped (O'REILLY -> OREILLY), spaced initials are joined
    (M&T -> MT, N V -> NV), and common 13F abbreviations are expanded so a
    filing name matches the company name used by the app and SEC.
    """
    up = str(raw or "").upper().replace("'", "").replace("\u2019", "")
    txt = re.sub(r"[^A-Z0-9 ]", " ", up)
    txt = re.sub(r"\s+", " ", txt).strip()
    txt = re.sub(r"\b(?:[A-Z] ){1,}[A-Z]\b", lambda m: m.group(0).replace(" ", ""), txt)
    txt = re.sub(r"\b[A-Z0-9]+\b", lambda m: _ABBREV.get(m.group(0), m.group(0)), txt)
    txt = re.sub(
        r"\b(INC|INCORPORATED|CORP|CORPORATION|CO|COMPANY|LTD|LIMITED|PLC|PL|NV|SA|SE|AG|"
        r"GROUP|HOLDINGS|HOLDING|HOLD|THE|OF|AND|CLASS|CL|SHS|NEW|ADR|ORD)\b", " ", txt)
    return re.sub(r"\s+", " ", txt).strip()


_NAME_MAP: tuple[dict, list] | None = None


def _name_maps() -> tuple[dict, list]:
    """Normalised issuer name -> ticker, from the repo list and SEC company_tickers."""
    global _NAME_MAP
    if _NAME_MAP is not None:
        return _NAME_MAP
    wide_candidates: dict[str, set[str]] = {}
    fund_names: set[str] = set()
    try:
        with (DATA_DIR / "wide_screen.csv").open(newline="", encoding="utf-8") as fh:
            for row in csv.DictReader(fh):
                raw_name = str(row.get("name") or "")
                nm = _norm_issuer_name(raw_name)
                tick = _ticker_key(row.get("ticker"))
                if nm and tick:
                    wide_candidates.setdefault(nm, set()).add(tick)
                    if _looks_like_fund_title(raw_name):
                        fund_names.add(nm)
    except OSError:
        pass
    sec_candidates: dict[str, set[str]] = {}
    path = CACHE_DIR / "company_tickers.json"
    saved = _read_json(path, {})
    saved = saved if isinstance(saved, dict) else {}
    data = saved.get("items") if isinstance(saved.get("items"), dict) else None
    if not isinstance(data, dict) or not data or _age_hours(saved.get("_saved_utc")) > 24 * 7:
        r = _get("https://www.sec.gov/files/company_tickers.json")
        if r is not None:
            try:
                fresh = r.json()
            except ValueError:
                fresh = None
            if isinstance(fresh, dict) and fresh:
                data = fresh
                _write_json(path, {
                    "_saved_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
                    "items": fresh,
                })
    for value in (data or {}).values() if isinstance(data, dict) else []:
        if not isinstance(value, dict):
            continue
        raw_title = str(value.get("title") or "")
        nm = _norm_issuer_name(raw_title)
        tick = _ticker_key(value.get("ticker"))
        # Preferred lines, units and foreign symbols cannot be mapped safely
        # by name: many share a company name but have different tickers.
        if not nm or not tick or len(tick) > 5:
            continue
        sec_candidates.setdefault(nm, set()).add(tick)
        if _looks_like_fund_title(raw_title):
            fund_names.add(nm)
    # Preferred and note tickers share a company name (GS, GS-PA; SO, SOJC).
    # If the plain tickers have one shortest symbol, it is the common stock.
    # The repo (app universe) list wins so VAL stays VAL, not an OTC line.
    # Otherwise the name is ambiguous (Alphabet classes) and stays blank.
    def _pick_name(ticks: set[str]) -> str:
        plain = sorted(t for t in ticks if "-" not in t)
        if not plain:
            return ""
        # Known dual share classes (GOOG/GOOGL, FOX/FOXA) are not picked by
        # name. Other equal-name lines (DUK and a DUK+letter note) keep the
        # shortest plain ticker, which is the common stock.
        plain_set = set(plain)
        if any(pair <= plain_set for pair in _CLASS_PAIRS):
            return ""
        shortest = min(len(t) for t in plain)
        best = [t for t in plain if len(t) == shortest]
        return best[0] if len(best) == 1 else ""

    def _resolve_names(candidate_sets: dict[str, set[str]]) -> dict[str, str]:
        out: dict[str, str] = {}
        for nm, ticks in candidate_sets.items():
            if nm in fund_names:
                # A fund or trust name maps only when it has one plain ticker:
                # Camden Property Trust -> CPT is safe, ProShares Trust II
                # (many ETFs) stays blank.
                plain = {t for t in ticks if "-" not in t}
                tick = next(iter(plain)) if len(plain) == 1 else ""
            else:
                tick = next(iter(ticks)) if len(ticks) == 1 else _pick_name(ticks)
            if tick:
                out[nm] = tick
        return out

    mapping = _resolve_names(wide_candidates)
    for nm, tick in _resolve_names(sec_candidates).items():
        mapping.setdefault(nm, tick)
    # "AMPHENOL DE" and "CORNING NY" also answer to the plain company name.
    for nm, tick in list(mapping.items()):
        words = nm.split()
        while len(words) > 1 and words[-1] in _GEO_WORDS:
            words.pop()
            alias = " ".join(words)
            if len(alias) >= 3:
                mapping.setdefault(alias, tick)
    for alias, tick in _NAME_ALIASES.items():
        mapping.setdefault(alias, tick)
    _NAME_MAP = (mapping, sorted(mapping))
    return _NAME_MAP


_NAME_ALIASES = {
    "DISNEY WALT": "DIS",
    "GE AEROSPACE": "GE",
    "WABTEC": "WAB",
    "WARNER BROS DISCOVERY": "WBD",
    # 13F issuer names in last-name-first order or short forms.
    "DR HORTON": "DHI", "HORTON DR": "DHI",
    "GALLAGHER ARTHUR J": "AJG",
    "LAUDER ESTEE COMPANIES": "EL", "LAUDER ESTEE": "EL",
    "SCHEIN HENRY": "HSIC",
    "MADDEN STEVEN": "SHOO",
    "SMUCKER J M": "SJM",
    "AFFILIATED MANAGERS": "AMG",
    "COREBRIDGE FINANCIAL": "CRBG",
    "PRUDENTIAL FINANCIAL": "PRU",
    "MID AMER APARTMENT COMMUNITIES": "MAA",
    "STRATEGY": "MSTR",
    "PULTE": "PHM",
    "BHP BILLITON": "BHP",
    "WW GRAINGER": "GWW",
    "OREILLY AUTOMOTIVE": "ORLY",
    "CRH": "CRH",
    "SMUCKER JM": "SJM",
    "HENRY JACK ASSOCIATES": "JKHY",
    "SIRIUSXM": "SIRI",
    "REINSURANCE AMERICA": "RGA",
    "FIRST CITIZENS BANCSHARES": "FCNCA",
    "DTE ENERGY": "DTE",
    "ICON PUB": "ICLR",
}

_CLASS_PAIRS = (
    {"GOOG", "GOOGL"}, {"FOX", "FOXA"}, {"NWS", "NWSA"}, {"UA", "UAA"},
)

_CLASS_TICKERS = {
    "BERKSHIRE HATHAWAY": {"A": "BRK-A", "B": "BRK-B"},
    "ALPHABET": {"A": "GOOGL", "C": "GOOG"},
    "FOX": {"A": "FOXA", "B": "FOX"},
    "NEWS": {"A": "NWSA", "B": "NWS"},
}


def _class_ticker(norm: str, title: str) -> str:
    """Ticker for a named share class when the issuer name alone is ambiguous."""
    words = norm.split()
    while len(words) > 1 and words[-1] in _GEO_WORDS:
        words.pop()
    classes = _CLASS_TICKERS.get(" ".join(words))
    if not classes:
        return ""
    text = re.sub(r"[^A-Z0-9 ]", " ", str(title or "").upper())
    match = re.search(r"\b(?:CL|CLASS)\s+([ABC])\b", text)
    if not match:
        return ""
    return classes.get(match.group(1), "")


def _lookup_name(norm: str, mapping: dict, keys: list) -> str:
    """Map a normalised 13F issuer name to a ticker. Blank is safer than wrong.

    Only an exact company-name match, a unique full name that starts with the
    cut 28-character issuer name, or the same name with a trailing country
    word is accepted. A loose first-word match is never used: it mapped every
    Invesco fund to IVZ and every ProShares fund to AGQ.
    """
    if not norm:
        return ""
    if norm in mapping:
        return mapping[norm]
    words = norm.split()
    trimmed = list(words)
    changed = False
    while len(trimmed) > 1 and trimmed[-1] in _GEO_WORDS:
        trimmed.pop()
        changed = True
    if changed:
        short = " ".join(trimmed)
        if short in mapping:
            return mapping[short]
        norm = short
    # A 13F issuer name is cut at 28 characters, so match a unique full name
    # that starts with it (L3HARRIS TECHNOLOGIES -> L3HARRIS TECHNOLOGIES DE).
    def _prefix_hit(name: str) -> str:
        if len(name) < 10:
            return ""
        i = bisect.bisect_left(keys, name)
        hits = []
        while i < len(keys) and keys[i].startswith(name):
            hits.append(keys[i])
            i += 1
            if len(hits) > 1:
                break
        if len(hits) == 1 and len(hits[0]) <= len(name) + 24:
            return mapping[hits[0]]
        return ""

    # Try this full-name match before trimming a cut last word. NEW MTN FIN
    # CORP (MOUNTAIN FIN) must reach MOUNTAIN FINANCE (NMFC), not the
    # single-word key MOUNTAIN (a different company, EQF).
    hit = _prefix_hit(norm)
    if hit:
        return hit
    # A 13F name can cut a suffix word in half (CREDO TECHNOLOGY HOLDI) or
    # end in a cut state code (FIRST CITIZENS BANCSHARES D). Trim it only when
    # the rest is an exact company key, or a unique longer name starts with it
    # (KRATOS DEFENSE SEC SOLUTIO -> KRATOS DEFENSE SECURITY SOLUTIONS).
    words = norm.split()
    if len(words) > 1:
        last = words[-1]
        cut_suffix = last not in _ABBREV and (
            (len(last) == 1 and last in ("I", "D")) or (
                len(last) >= 2 and any(full.startswith(last) and full != last
                                       for full in _LEGAL_WORDS)))
        if cut_suffix:
            short = " ".join(words[:-1])
            if short in mapping:
                return mapping[short]
            if len(short) >= 10:
                norm = short
                hit = _prefix_hit(norm)
                if hit:
                    return hit
    if len(norm) < 10:
        return ""
    # A few 13F names end in a short cut word (AUTOMATIC DATA PROCESSING IN).
    words = norm.split()
    tail_hits: set[str] = set()
    for cut in range(1, len(words)):
        candidate = " ".join(words[:cut])
        rest = " ".join(words[cut:])
        if len(rest) <= 3 and candidate in mapping:
            tail_hits.add(mapping[candidate])
    if len(tail_hits) == 1:
        return next(iter(tail_hits))
    # Simple number forms: UNITED PARCEL SERVICES -> UNITED PARCEL SERVICE,
    # SS C TECHNOLOGY -> SS C TECHNOLOGIES.
    last = norm.rsplit(" ", 1)[-1]
    head = norm[: len(norm) - len(last)]
    variants: list[str] = []
    if last.endswith("IES") and len(last) > 3:
        variants.append(head + last[:-3] + "Y")
    if last.endswith("Y") and len(last) > 1:
        variants.append(head + last[:-1] + "IES")
    if last.endswith("S") and len(last) > 3:
        variants.append(head + last[:-1])
    for candidate in variants:
        if candidate in mapping:
            return mapping[candidate]
    return ""


def _is_common_title(title: str) -> bool:
    """True for common stock and ADR titles; False for debt, preferred and funds.

    A 13F issuer name maps to the company's common ticker. Debt, preferred
    shares, warrants and fund units must not share that row: their value and
    share count belong to a different security.
    """
    up = re.sub(r"\s+", " ", str(title or "").upper()).strip()
    if not up:
        return True
    if re.search(r"\b(NOTE|NOTES|BOND|BONDS|DEBT|DEBENTURE|PFD|PREF|PREFERRED|PERP|"
                 r"CONV|CONVERTIBLE|WARRANT|WARRANTS|WT|RIGHT|RIGHTS|ETF|ETN|FUND|"
                 r"TRUST|UNIT|UNITS|OPTION|OPTIONS|DEPOSITARY|DEP)\b", up):
        return False
    return bool(re.search(r"\b(COM|COMMON|CL|CLASS|SHS|SHARES|SH|BEN|ORD|ADR|ADS|SPON|"
                          r"DEPOSIT|REGISTRY|NAMEN|AKT|ACT|CAP|STK|SUB|VTG|NEW)\b", up))


# -------------------------------------------------------------- 13F fetching
def _filings_13f(cik: str, refresh: bool = False) -> dict | None:
    """The 13F rows from the SEC submissions file, with a one-day cache."""
    cik = str(cik).zfill(10)
    path = CACHE_DIR / f"filings_{cik}.json"
    saved = _read_json(path, {})
    if not refresh and isinstance(saved, dict) and saved.get("filings") and _age_hours(saved.get("saved_utc")) <= 24:
        return saved
    r = _get(f"https://data.sec.gov/submissions/CIK{cik}.json")
    if r is None:
        return saved if isinstance(saved, dict) and saved.get("filings") else None
    try:
        raw = r.json()
    except ValueError:
        return saved if isinstance(saved, dict) and saved.get("filings") else None
    rec = raw.get("filings", {}).get("recent", {}) or {}
    forms = rec.get("form", []) or []
    rows = []
    for i, form in enumerate(forms):
        if not str(form).startswith("13F"):
            continue
        rows.append({
            "form": str(form),
            "filed": str((rec.get("filingDate") or [""] * (i + 1))[i] or ""),
            "report": str((rec.get("reportDate") or [""] * (i + 1))[i] or ""),
            "accession": str((rec.get("accessionNumber") or [""] * (i + 1))[i] or ""),
            "primary": str((rec.get("primaryDocument") or [""] * (i + 1))[i] or ""),
        })
    saved = {"cik": cik, "name": str(raw.get("name") or ""), "filings": rows,
             "saved_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")}
    _write_json(path, saved)
    return saved


def _pick_filings(filings: list[dict]) -> tuple[dict | None, dict | None, str]:
    """Latest and previous 13F-HR by report period. A later amendment wins.

    A 13F-NT is a notice without holdings, so it is never used for holdings.
    Its newest filing date is returned so the page can say a later notice exists.
    """
    by_period: dict[str, dict] = {}
    latest_nt = ""
    for row in filings or []:
        form = row.get("form", "")
        if form in ("13F-NT", "13F-NT/A"):
            if row.get("filed", "") > latest_nt:
                latest_nt = row["filed"]
            continue
        if form not in ("13F-HR", "13F-HR/A"):
            continue
        period = row.get("report") or ""
        if not period:
            continue
        old = by_period.get(period)
        rank_new = (row.get("filed", ""), row.get("form") == "13F-HR/A")
        rank_old = (old.get("filed", ""), old.get("form") == "13F-HR/A") if old else None
        if rank_old is None or rank_new > rank_old:
            by_period[period] = row
    periods = sorted(by_period, reverse=True)
    if not periods:
        return None, None, latest_nt
    latest = by_period[periods[0]]
    prior = by_period[periods[1]] if len(periods) > 1 else None
    return latest, prior, latest_nt


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1].lower()


def _rows_from_root(root) -> list[dict]:
    """Holding rows from one 13F information table, whatever its namespace."""
    out: list[dict] = []
    for elem in root.iter():
        if _local(elem.tag) != "infotable":
            continue
        fields: dict[str, str] = {}
        for child in elem.iter():
            name = _local(child.tag)
            if child.text and child.text.strip() and name not in fields:
                fields[name] = child.text.strip()
        cusip = fields.get("cusip", "").upper().strip()
        value = _num(fields.get("value"))
        if not cusip or value <= 0:
            continue
        out.append({
            "issuer": fields.get("nameofissuer", "") or cusip,
            "title": fields.get("titleofclass", ""),
            "cusip": cusip,
            "value": value,
            "shares": _num(fields.get("sshprnamt")),
            "share_type": (fields.get("sshprnamttype", "") or "SH").upper(),
            "put_call": fields.get("putcall", "").upper(),
        })
    return out


def _cover_from_root(root) -> dict:
    """Report period and cover totals when the XML is a 13F cover page."""
    fields: dict[str, str] = {}
    for elem in root.iter():
        name = _local(elem.tag)
        if elem.text and elem.text.strip() and name not in fields:
            fields[name] = elem.text.strip()
    period = fields.get("periodofreport") or fields.get("reportcalendarorquarter") or ""
    parsed = ""
    for fmt in ("%m-%d-%Y", "%Y-%m-%d"):
        try:
            parsed = datetime.datetime.strptime(period, fmt).date().isoformat()
            break
        except ValueError:
            continue
    return {"period": parsed,
            "filer_name": fields.get("name", ""),
            "table_value_total": _num(fields.get("tablevaluetotal")),
            "table_entry_total": _num(fields.get("tableentrytotal"))}


def _fetch_filing(cik: str, filing: dict) -> dict | None:
    """Download the XML documents for one 13F-HR and parse the holdings."""
    cik = str(cik).zfill(10)
    accession = filing.get("accession") or ""
    acc_plain = accession.replace("-", "")
    base = f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{acc_plain}"
    r = _get(base + "/index.json")
    if r is None:
        return None
    try:
        items = r.json().get("directory", {}).get("item", [])
    except ValueError:
        return None
    names = [str(it.get("name", "")) for it in items
             if str(it.get("name", "")).lower().endswith(".xml")]
    names.sort(key=lambda n: (not any(k in n.lower() for k in ("info", "table")), n))
    holdings: list[dict] = []
    cover: dict = {}
    for name in names[:8]:
        xr = _get(f"{base}/{name}", timeout=40)
        if xr is None:
            continue
        try:
            root = ET.fromstring(xr.content)
        except ET.ParseError:
            continue
        rows = _rows_from_root(root)
        if rows:
            holdings.extend(rows)
        found_cover = _cover_from_root(root)
        if found_cover.get("period") or found_cover.get("table_value_total"):
            cover.update({k: v for k, v in found_cover.items() if v})
    if not holdings:
        return None
    return {
        "holdings": holdings,
        "cover": cover,
        "source_url": f"{base}/{accession}-index.htm" if accession else base + "/",
    }


# ------------------------------------------------------------- OpenFIGI names
def _openfigi_ticker(data: list) -> str:
    """US-listed ticker from OpenFIGI rows; blank for a foreign-only line."""
    for cand in data or []:
        if str(cand.get("exchCode", "")).upper() == "US" and cand.get("ticker"):
            return _ticker_key(cand["ticker"])
    return ""


def _openfigi_lookup(cusips: list[str], cache: dict, max_jobs: int = 40) -> dict:
    """Map CUSIPs to US tickers in batches of 10. Stops cleanly on any limit."""
    global _openfigi_block_until
    todo = [c for c in dict.fromkeys(cusips) if c and c not in cache][:max_jobs]
    if not todo or time.time() < _openfigi_block_until:
        return cache
    changed = False
    for start in range(0, len(todo), 10):
        batch = todo[start:start + 10]
        time.sleep(0.3)
        try:
            r = requests.post(
                OPENFIGI_URL,
                headers={"Content-Type": "application/json", "User-Agent": USER_AGENT},
                json=[{"idType": "ID_CUSIP", "idValue": c} for c in batch],
                timeout=15,
            )
        except requests.RequestException as exc:
            print(f"note: OpenFIGI request failed ({type(exc).__name__}); using name-matched tickers",
                  flush=True)
            break
        if r.status_code == 429:
            _openfigi_block_until = time.time() + 60
            print("note: OpenFIGI rate limit; using name-matched tickers for one minute", flush=True)
            break
        if r.status_code != 200:
            print(f"note: OpenFIGI returned HTTP {r.status_code}; keeping name-matched tickers",
                  flush=True)
            break
        try:
            items = r.json()
        except ValueError:
            break
        if not isinstance(items, list) or len(items) != len(batch):
            break
        for cusip, item in zip(batch, items):
            cache[cusip] = _openfigi_ticker((item or {}).get("data") or [])
            changed = True
    if changed:
        _write_json(CACHE_DIR / "cusip_tickers.json", cache)
    return cache


def _resolve_tickers(holdings: list[dict], top_n: int = 40, use_openfigi: bool = True) -> None:
    """Add a 'ticker' field to each holding. Issuer name always stays."""
    mapping, keys = _name_maps()
    cusip_cache = _read_json(CACHE_DIR / "cusip_tickers.json", {})
    if not isinstance(cusip_cache, dict):
        cusip_cache = {}
    for h in holdings:
        cusip = h.get("cusip") or ""
        issuer_norm = _norm_issuer_name(h.get("issuer", ""))
        ticker = _ticker_key(cusip_cache.get(cusip))
        if not ticker and _is_common_title(h.get("title", "")):
            ticker = _lookup_name(issuer_norm, mapping, keys) or _class_ticker(
                issuer_norm, h.get("title", ""))
        h["ticker"] = ticker
    if use_openfigi and top_n > 0:
        need = []
        for h in holdings[:top_n]:
            cusip = h.get("cusip") or ""
            if cusip and cusip not in cusip_cache:
                need.append(cusip)
        if need:
            cusip_cache = _openfigi_lookup(need, cusip_cache)
            for h in holdings:
                cusip = h.get("cusip") or ""
                ticker = _ticker_key(cusip_cache.get(cusip))
                if ticker:
                    h["ticker"] = ticker


# --------------------------------------------------------- portfolio building
_PRICE_CACHE: tuple[dict, dict, list] | None = None


def _wide_prices() -> tuple[dict, dict, list]:
    """Local name -> ticker and ticker -> saved price, from data/wide_screen.csv."""
    global _PRICE_CACHE
    if _PRICE_CACHE is not None:
        return _PRICE_CACHE
    name_ticks: dict[str, set[str]] = {}
    prices: dict[str, float] = {}
    try:
        with (DATA_DIR / "wide_screen.csv").open(newline="", encoding="utf-8") as fh:
            for row in csv.DictReader(fh):
                tick = _ticker_key(row.get("ticker"))
                if not tick:
                    continue
                nm = _norm_issuer_name(row.get("name", ""))
                if nm:
                    name_ticks.setdefault(nm, set()).add(tick)
                try:
                    price = float(row.get("price") or 0)
                except (TypeError, ValueError):
                    price = 0.0
                if price > 0:
                    prices[tick] = price
    except OSError:
        pass
    names = {nm: next(iter(ticks)) for nm, ticks in name_ticks.items() if len(ticks) == 1}
    _PRICE_CACHE = (names, prices, sorted(names))
    return _PRICE_CACHE


def _value_scale(rows: list[dict]) -> float:
    """1.0 when values are dollars, 1000.0 when the filer still reports thousands.

    Most 13F filers report dollars since 2023, but some still send thousands
    (Baupost and Duquesne in 2026, for example). Compare value / shares with
    the saved share price where a name matches, and fall back to the typical
    implied share price: a US stock at $0.30 in a 13F means thousands.
    """
    names, prices, keys = _wide_prices()
    ratios: list[float] = []
    implied: list[float] = []
    equity = [r for r in rows if r.get("share_type", "SH") == "SH"
              and _num(r.get("shares")) > 0 and _num(r.get("value")) > 0]
    equity.sort(key=lambda r: _num(r.get("value")), reverse=True)
    for row in equity[:25]:
        per_share = _num(row.get("value")) / _num(row.get("shares"))
        ticker = _lookup_name(_norm_issuer_name(row.get("issuer", "")), names, keys)
        known = prices.get(ticker, 0.0) if ticker else 0.0
        if known > 0:
            ratios.append(per_share / known)
        elif 0.0001 < per_share < 5:
            implied.append(per_share)
    if len(ratios) >= 2:
        median = statistics.median(ratios)
        if 0.0002 <= median <= 0.005:
            return 1000.0
        if 0.2 <= median <= 5:
            return 1.0
    if len(implied) >= 2:
        median = statistics.median(implied)
        if median < 1.0:
            return 1000.0
    return 1.0


def _aggregate(rows: list[dict]) -> list[dict]:
    """One row per CUSIP and option type; add lots of the same security."""
    merged: dict[tuple, dict] = {}
    for row in rows:
        key = (row["cusip"], row["put_call"], row["share_type"])
        item = merged.get(key)
        if item is None:
            merged[key] = {
                "issuer": row["issuer"],
                "title": row["title"],
                "cusip": row["cusip"],
                "share_type": row["share_type"],
                "put_call": row["put_call"],
                "value": float(row["value"]),
                "shares": float(row["shares"]),
            }
        else:
            item["value"] += float(row["value"])
            item["shares"] += float(row["shares"])
            # Keep the most descriptive issuer name in the filing.
            if len(row["issuer"]) > len(item["issuer"]):
                item["issuer"] = row["issuer"]
    return list(merged.values())


def _build_holdings(latest_rows: list[dict], prior_rows: list[dict]) -> tuple[list[dict], float, float]:
    """Merge rows, add weight and the share change against the prior quarter."""
    scale = _value_scale(latest_rows)
    holdings = _aggregate(latest_rows)
    prior = _aggregate(prior_rows) if prior_rows else []
    if scale != 1.0:
        for item in holdings:
            item["value"] *= scale
        for item in prior:
            item["value"] *= scale
    total = sum(h["value"] for h in holdings)
    prior_total = sum(h["value"] for h in prior)
    prior_map = {(h["cusip"], h["put_call"], h["share_type"]): h for h in prior}
    holdings.sort(key=lambda h: h["value"], reverse=True)
    for rank, h in enumerate(holdings, start=1):
        h["rank"] = rank
        h["weight"] = (h["value"] / total * 100.0) if total > 0 else 0.0
        old = prior_map.get((h["cusip"], h["put_call"], h["share_type"]))
        if old is None:
            h["prior_shares"] = None
            h["share_change"] = None
            h["share_change_pct"] = None
        else:
            change = h["shares"] - old["shares"]
            h["prior_shares"] = old["shares"]
            h["share_change"] = change
            h["share_change_pct"] = (change / old["shares"] * 100.0) if old["shares"] else None
    return holdings, total, prior_total


def _compact(portfolio: dict) -> dict:
    """Small card summary: period, totals and the largest holdings."""
    top = []
    for h in portfolio.get("holdings", [])[:SUMMARY_TOP]:
        top.append({
            "ticker": h.get("ticker", ""),
            "issuer": h.get("issuer", ""),
            "title": h.get("title", ""),
            "put_call": h.get("put_call", ""),
            "value": round(float(h.get("value") or 0), 0),
            "weight": round(float(h.get("weight") or 0), 2),
            "shares": float(h.get("shares") or 0),
            "share_change": h.get("share_change"),
        })
    return {
        "period": portfolio.get("period", ""),
        "quarter": quarter_label(portfolio.get("period", "")),
        "filed": portfolio.get("filed", ""),
        "prior_period": portfolio.get("prior_period", ""),
        "total_value": portfolio.get("total_value", 0.0),
        "holdings_count": portfolio.get("holdings_count", 0),
        "top_holdings": top,
        "stale": is_stale(portfolio.get("period", "")),
        "notice_after": portfolio.get("notice_after", False),
        "source_url": portfolio.get("source_url", ""),
    }


def load_portfolio(cik: str, max_age_hours: float = PORTFOLIO_TTL_HOURS,
                   refresh: bool = False, resolve_top: int = 40,
                   use_openfigi: bool = True) -> dict | None:
    """Latest 13F-HR portfolio for one manager, read from disk cache when fresh."""
    cik = str(cik).zfill(10)
    path = CACHE_DIR / f"portfolio_{cik}.json"
    cached = _read_json(path, {})
    if not isinstance(cached, dict):
        cached = {}
    if not refresh and cached.get("holdings") and _age_hours(cached.get("fetched_utc")) <= max_age_hours:
        return cached
    filings = _filings_13f(cik, refresh=refresh)
    if not filings:
        return cached if cached.get("holdings") else None
    latest, prior, latest_nt = _pick_filings(filings.get("filings", []))
    if latest is None:
        return cached if cached.get("holdings") else None
    latest_data = _fetch_filing(cik, latest)
    if latest_data is None:
        return cached if cached.get("holdings") else None
    prior_data = _fetch_filing(cik, prior) if prior else None
    holdings, total, prior_total = _build_holdings(
        latest_data["holdings"], prior_data["holdings"] if prior_data else [])
    if not holdings or total <= 0:
        return cached if cached.get("holdings") else None
    _resolve_tickers(holdings, top_n=resolve_top, use_openfigi=use_openfigi)
    result = {
        "cik": cik,
        "manager_name": filings.get("name", ""),
        "period": latest.get("report") or latest_data["cover"].get("period", ""),
        "filed": latest.get("filed", ""),
        "form": latest.get("form", ""),
        "accession": latest.get("accession", ""),
        "source_url": latest_data.get("source_url", ""),
        "prior_period": prior.get("report", "") if prior else "",
        "total_value": total,
        "prior_total_value": prior_total,
        "holdings_count": len(holdings),
        "holdings": holdings,
        "notice_after": bool(latest_nt and latest_nt > (latest.get("filed") or "")),
        "latest_notice_filed": latest_nt,
        "value_scale": _value_scale(latest_data["holdings"]),
        "fetched_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
    }
    _write_json(path, result)
    return result


# ------------------------------------------------------------------- overlap
def _opt_num(value):
    """A number, or None when the CSV cell is blank."""
    if value is None:
        return None
    text = str(value).strip()
    if text == "" or text.lower() == "none" or text.lower() == "nan":
        return None
    try:
        number = float(text)
    except ValueError:
        return None
    return number if number == number else None


def collect_overlap(portfolios: dict[str, dict]) -> list[dict]:
    """One row per ticker, manager and option type, ready for the overlap file.

    Rows come only from holdings with a matched US ticker. A manager that holds
    the same ticker in two lots or share classes has the values and weights
    added. Stock and option rows stay separate because a Call or Put is a
    different position.
    """
    merged: dict[tuple, dict] = {}
    for inv in INVESTORS:
        portfolio = portfolios.get(inv["id"])
        if not isinstance(portfolio, dict):
            continue
        period = str(portfolio.get("period") or "")
        for h in portfolio.get("holdings", []) or []:
            ticker = _ticker_key(h.get("ticker"))
            if not ticker:
                continue
            # A 0-share row is an exit or a filing artifact, not a position.
            if float(h.get("shares") or 0) <= 0:
                continue
            put_call = str(h.get("put_call") or "").upper()
            key = (ticker, inv["id"], put_call)
            item = merged.get(key)
            if item is None:
                item = {
                    "ticker": ticker, "fund_id": inv["id"], "put_call": put_call,
                    "weight": 0.0, "value": 0.0, "shares": 0.0,
                    "_prior": 0.0, "_prior_seen": False, "_missing_prior": False,
                    "_seen": 0, "period": period, "quarter": quarter_label(period),
                }
                merged[key] = item
            item["weight"] += float(h.get("weight") or 0)
            item["value"] += float(h.get("value") or 0)
            item["shares"] += float(h.get("shares") or 0)
            item["_seen"] += 1
            prior_shares = h.get("prior_shares")
            if prior_shares is None:
                item["_missing_prior"] = True
            else:
                item["_prior_seen"] = True
                item["_prior"] += float(prior_shares)
    rows: list[dict] = []
    for item in merged.values():
        prior = float(item.pop("_prior"))
        prior_seen = bool(item.pop("_prior_seen"))
        missing = bool(item.pop("_missing_prior"))
        item.pop("_seen")
        change = (item["shares"] - prior) if prior_seen else None
        pct = (change / prior * 100.0) if (prior_seen and prior > 0 and change is not None) else None
        new_position = bool(missing and not prior_seen)
        item["share_change"] = round(change, 4) if change is not None else None
        item["share_change_pct"] = round(pct, 4) if pct is not None else None
        item["new_position"] = "1" if new_position else "0"
        item["weight"] = round(item["weight"], 4)
        item["value"] = round(item["value"], 2)
        rows.append(item)
    rows.sort(key=lambda r: (r["ticker"], -r["weight"], r["fund_id"], r["put_call"]))
    return rows


def _write_overlap(rows: list[dict]) -> None:
    try:
        OVERLAP_PATH.parent.mkdir(parents=True, exist_ok=True)
        tmp = Path(str(OVERLAP_PATH) + ".part")
        with gzip.open(tmp, "wt", encoding="utf-8", newline="") as fh:
            writer = csv.DictWriter(fh, fieldnames=OVERLAP_COLUMNS)
            writer.writeheader()
            for row in rows:
                writer.writerow({k: row.get(k, "") for k in OVERLAP_COLUMNS})
        os.replace(tmp, OVERLAP_PATH)
    except OSError:
        pass  # read-only deploy: the app keeps working with the old file


def build_overlap(portfolios: dict[str, dict] | None = None, write: bool = True) -> list[dict]:
    """Build the ticker -> manager overlap rows from the cached portfolios.

    Reads the saved portfolio cache and never calls the network. Run --fetch
    first when the cache is empty or old.
    """
    if portfolios is None:
        portfolios = {}
        for inv in INVESTORS:
            cached = _read_json(CACHE_DIR / f"portfolio_{str(inv['cik']).zfill(10)}.json", {})
            if isinstance(cached, dict) and cached.get("holdings"):
                portfolios[inv["id"]] = cached
    rows = collect_overlap(portfolios)
    if write:
        _write_overlap(rows)
    return rows


_OVERLAP_CACHE: dict | None = None
_OVERLAP_STAMP: tuple | None = None


def load_overlap() -> dict[str, list[dict]]:
    """Saved overlap rows grouped by ticker, heaviest position first."""
    global _OVERLAP_CACHE, _OVERLAP_STAMP
    try:
        stat = OVERLAP_PATH.stat()
        stamp = (stat.st_mtime_ns, stat.st_size)
    except OSError:
        return {}
    if _OVERLAP_CACHE is not None and _OVERLAP_STAMP == stamp:
        return _OVERLAP_CACHE
    out: dict[str, list[dict]] = {}
    try:
        with gzip.open(OVERLAP_PATH, "rt", encoding="utf-8", newline="") as fh:
            for row in csv.DictReader(fh):
                ticker = _ticker_key(row.get("ticker"))
                if not ticker:
                    continue
                out.setdefault(ticker, []).append({
                    "ticker": ticker,
                    "fund_id": str(row.get("fund_id") or ""),
                    "put_call": str(row.get("put_call") or "").upper(),
                    "weight": _num(row.get("weight")),
                    "value": _num(row.get("value")),
                    "shares": _num(row.get("shares")),
                    "share_change": _opt_num(row.get("share_change")),
                    "share_change_pct": _opt_num(row.get("share_change_pct")),
                    "new_position": str(row.get("new_position") or "").strip() == "1",
                    "period": str(row.get("period") or ""),
                    "quarter": str(row.get("quarter") or ""),
                })
    except (OSError, EOFError, csv.Error, ValueError):
        return {}
    for rows in out.values():
        rows.sort(key=lambda r: (-r["weight"], r["fund_id"], r["put_call"]))
    _OVERLAP_CACHE, _OVERLAP_STAMP = out, stamp
    return out


# ------------------------------------------------------------------- summary
def load_summary() -> dict:
    """The saved overview file, or {} when it has not been built yet."""
    data = _read_json(SUMMARY_PATH, {})
    return data if isinstance(data, dict) and isinstance(data.get("investors"), dict) else {}


def _parse_utc(text) -> datetime.datetime | None:
    """A saved ISO time as an aware UTC datetime, or None for bad text."""
    try:
        when = datetime.datetime.fromisoformat(str(text or "").replace("Z", "+00:00"))
    except ValueError:
        return None
    if when.tzinfo is None:
        when = when.replace(tzinfo=datetime.timezone.utc)
    return when


def refresh_due(summary: dict | None = None,
                now: datetime.datetime | None = None) -> bool:
    """True when the saved 13F list is missing or at least 14 days old."""
    summary = load_summary() if summary is None else summary
    summary = summary if isinstance(summary, dict) else {}
    investors = summary.get("investors")
    if not isinstance(investors, dict) or not investors:
        return True
    when = _parse_utc(summary.get("generated_utc"))
    if when is None:
        return True
    now = now or datetime.datetime.now(datetime.timezone.utc)
    return (now - when).total_seconds() >= REFRESH_EVERY_DAYS * 86400.0


def auto_refresh(force: bool = False) -> dict:
    """Refresh every 13F portfolio when the saved list is 14 days old.

    Returns {"ran", "ok", "message"}. A failed attempt is not repeated for
    AUTO_RETRY_HOURS, so an offline host does not call the SEC on every page.
    """
    summary = load_summary()
    if not force and not refresh_due(summary):
        age = _age_hours(str(summary.get("generated_utc") or "")) / 24.0
        return {"ran": False, "ok": True,
                "message": f"13F data is {age:.1f} days old. It refreshes automatically "
                           f"when it is {REFRESH_EVERY_DAYS:g} days old."}
    state = _read_json(AUTO_STATE_PATH, {})
    state = state if isinstance(state, dict) else {}
    last = _parse_utc(state.get("last_attempt_utc"))
    if not force and last is not None:
        hours = (datetime.datetime.now(datetime.timezone.utc) - last).total_seconds() / 3600.0
        if 0 <= hours < AUTO_RETRY_HOURS:
            return {"ran": False, "ok": False,
                    "message": f"The last automatic 13F refresh attempt was {hours:.1f} hours "
                               "ago. The app will try again later."}
    started_iso = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
    _write_json(AUTO_STATE_PATH, {"last_attempt_utc": started_iso, "ok": None})
    before = str(summary.get("generated_utc") or "")
    ok = False
    try:
        build_summary(refresh=True)
        ok = str(load_summary().get("generated_utc") or "") != before
    except Exception as exc:
        print(f"note: automatic 13F refresh failed: {type(exc).__name__}", flush=True)
    message = ("13F data refreshed." if ok else
               "The automatic 13F refresh could not get new filings from SEC. "
               "The old saved data is still shown.")
    _write_json(AUTO_STATE_PATH, {"last_attempt_utc": started_iso, "ok": ok, "message": message})
    return {"ran": True, "ok": ok, "message": message}


def build_summary(refresh: bool = False, limit: int | None = None,
                  resolve_top: int = 10, use_openfigi: bool = True) -> dict:
    """Read each manager and write data/smart_money.json for the overview cards."""
    summary = load_summary()
    done = {k: v for k, v in (summary.get("investors") or {}).items() if k in BY_ID}
    started = datetime.datetime.now(datetime.timezone.utc)
    fresh = 0
    for inv in INVESTORS[:limit] if limit else INVESTORS:
        print(f"reading {inv['name']} ({inv['firm']})...", flush=True)
        try:
            portfolio = load_portfolio(inv["cik"], refresh=refresh, resolve_top=resolve_top,
                                       use_openfigi=use_openfigi)
        except Exception as exc:  # one bad filing must not stop the list
            print(f"  failed: {type(exc).__name__}: {exc}", flush=True)
            portfolio = None
        if portfolio:
            fetched = _parse_utc(portfolio.get("fetched_utc"))
            if fetched is not None and fetched >= started - datetime.timedelta(seconds=2):
                fresh += 1
            done[inv["id"]] = _compact(portfolio)
            top = done[inv["id"]]["top_holdings"][0] if done[inv["id"]]["top_holdings"] else {}
            print(f"  {done[inv['id']]['quarter']} · {money_label(portfolio['total_value'])} · "
                  f"{portfolio['holdings_count']} holdings · top "
                  f"{top.get('ticker') or top.get('issuer', '?')} {top.get('weight', 0):.1f}%",
                  flush=True)
        elif inv["id"] not in done:
            done[inv["id"]] = {"error": "No 13F-HR holdings filing could be read from SEC EDGAR."}
    overlap_rows = build_overlap()
    stamp = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
    old_stamp = str(summary.get("generated_utc") or "")
    out = {
        # Keep the old stamp when no filing was fetched, so an offline run does
        # not hide that the saved list is still old.
        "generated_utc": stamp if (fresh or not old_stamp) else old_stamp,
        "source": "SEC EDGAR Form 13F-HR (data.sec.gov and www.sec.gov/Archives)",
        "overlap_rows": len(overlap_rows),
        "overlap_tickers": len({r["ticker"] for r in overlap_rows}),
        "investors": done,
    }
    _write_json(SUMMARY_PATH, out)
    print(f"saved {OVERLAP_PATH} · {len(overlap_rows):,} fund positions across "
          f"{out['overlap_tickers']:,} tickers", flush=True)
    return out


# --------------------------------------------------------------------- check
_SAMPLE_INFO = """<?xml version="1.0"?>
<informationTable xmlns="http://www.sec.gov/edgar/document/thirteenf/informationtable">
  <infoTable>
    <nameOfIssuer>APPLE INC</nameOfIssuer><titleOfClass>COM</titleOfClass>
    <cusip>037833100</cusip><value>3000000</value>
    <shrsOrPrnAmt><sshPrnamt>15000</sshPrnamt><sshPrnamtType>SH</sshPrnamtType></shrsOrPrnAmt>
  </infoTable>
  <infoTable>
    <nameOfIssuer>APPLE INC</nameOfIssuer><titleOfClass>COM</titleOfClass>
    <cusip>037833100</cusip><value>1000000</value>
    <shrsOrPrnAmt><sshPrnamt>5000</sshPrnamt><sshPrnamtType>SH</sshPrnamtType></shrsOrPrnAmt>
  </infoTable>
  <infoTable>
    <nameOfIssuer>MICROSOFT CORP</nameOfIssuer><titleOfClass>COM</titleOfClass>
    <cusip>594918104</cusip><value>6000000</value>
    <shrsOrPrnAmt><sshPrnamt>12000</sshPrnamt><sshPrnamtType>SH</sshPrnamtType></shrsOrPrnAmt>
    <putCall>Call</putCall>
  </infoTable>
</informationTable>"""


def _check() -> int:
    root = ET.fromstring(_SAMPLE_INFO)
    rows = _rows_from_root(root)
    assert len(rows) == 3, rows
    holdings, total, _ = _build_holdings(rows, [
        {"issuer": "APPLE INC", "title": "COM", "cusip": "037833100", "value": 5000000.0,
         "shares": 25000.0, "share_type": "SH", "put_call": ""},
    ])
    assert total == 10_000_000, total
    assert len(holdings) == 2, holdings                     # two Apple lots add up
    assert holdings[0]["cusip"] == "594918104" and holdings[0]["put_call"] == "CALL"
    assert abs(holdings[0]["weight"] - 60.0) < 1e-6 and holdings[0]["shares"] == 12000
    assert abs(reported_price_per_share(5_000_000, 25_000) - 200.0) < 1e-9
    assert _num(reported_price_per_share(100, 0)) == 0.0      # no shares, no price
    assert holdings[0]["share_change"] is None              # new option position
    assert holdings[1]["shares"] == 20000 and holdings[1]["share_change"] == -5000
    assert abs(holdings[1]["share_change_pct"] + 20.0) < 1e-6
    assert abs(sum(h["weight"] for h in holdings) - 100.0) < 1e-6

    # Values filed in thousands (a $200 stock at $0.20 per share) become dollars.
    thousand_rows = [
        {"issuer": "APPLE INC", "title": "COM", "cusip": "037833100", "value": 3000.0,
         "shares": 15000.0, "share_type": "SH", "put_call": ""},
        {"issuer": "MICROSOFT CORP", "title": "COM", "cusip": "594918104", "value": 5000.0,
         "shares": 10000.0, "share_type": "SH", "put_call": ""},
    ]
    assert _value_scale(thousand_rows) == 1000.0
    assert _value_scale(rows) == 1.0
    scaled, scaled_total, _ = _build_holdings(thousand_rows, [])
    assert scaled_total == 8_000_000, scaled_total
    assert scaled[0]["value"] == 5_000_000 and abs(scaled[0]["weight"] - 62.5) < 1e-6

    assert quarter_label("2026-09-30") == "Q3 2026" and quarter_label("") == "N/A"
    assert is_stale("2025-09-30", datetime.date(2026, 12, 20)) is True
    assert is_stale("2026-09-30", datetime.date(2026, 12, 20)) is False
    fixed_now = datetime.datetime(2026, 12, 28, 12, 0, tzinfo=datetime.timezone.utc)
    assert refresh_due({"generated_utc": "2026-12-14T12:00:01+00:00",
                        "investors": {"a": {}}}, fixed_now) is False
    assert refresh_due({"generated_utc": "2026-12-14T11:59:59+00:00",
                        "investors": {"a": {}}}, fixed_now) is True
    assert refresh_due({}, fixed_now) is True
    assert refresh_due({"generated_utc": "not a date",
                        "investors": {"a": {}}}, fixed_now) is True

    filings = [
        {"form": "13F-HR", "filed": "2026-08-14", "report": "2026-06-30", "accession": "a1"},
        {"form": "13F-HR/A", "filed": "2026-11-16", "report": "2026-06-30", "accession": "a2"},
        {"form": "13F-HR", "filed": "2026-11-16", "report": "2026-09-30", "accession": "a3"},
        {"form": "13F-NT", "filed": "2026-12-01", "report": "2026-09-30", "accession": "a4"},
    ]
    latest, prior, notice = _pick_filings(filings)
    assert latest and latest["accession"] == "a3", latest
    assert prior and prior["accession"] == "a2", prior       # later amendment wins
    assert notice == "2026-12-01", notice

    ids = [row["id"] for row in INVESTORS]
    ciks = [row["cik"] for row in INVESTORS]
    assert len(ids) == len(set(ids)), "duplicate investor id"
    assert len(ciks) == len(set(ciks)), "duplicate CIK"
    assert all(len(c) == 10 and c.isdigit() for c in ciks), "CIK must be 10 digits"
    assert all(row["name"] and row["firm"] and row["style"] for row in INVESTORS)

    assert _norm_issuer_name("Apple Inc.") == "APPLE"
    assert _ticker_key("BRK/B") == "BRK-B" and _ticker_key("BRK.B") == "BRK-B"
    assert _ticker_key(" aapl ") == "AAPL"
    assert _class_ticker("BERKSHIRE HATHAWAY", "CL A") == "BRK-A"
    assert _class_ticker("BERKSHIRE HATHAWAY DEL", "CL B") == "BRK-B"
    assert _class_ticker("ALPHABET", "CAP STK CL C") == "GOOG"
    assert _class_ticker("ALPHABET", "DEP SHS RP1/20 A") == ""
    assert _class_ticker("FOX", "COM CL A") == "FOXA"
    assert _openfigi_ticker([{"ticker": "K7X", "exchCode": "GR"},
                             {"ticker": "BN", "exchCode": "US"}]) == "BN"
    assert _openfigi_ticker([{"ticker": "K7X", "exchCode": "GR"}]) == ""
    assert money_label(12_300_000_000) == "$12.30B" and money_label(0) == "$0"
    mapping = {"KRATOS DEFENSE SECURITY SOLUTIONS": "KTOS"}
    assert _lookup_name("KRATOS DEFENSE SECURITY SOLU", mapping, sorted(mapping)) == "KTOS"
    mapping = {"ALPHABET": "GOOGL", "INVESCO": "IVZ", "CITIZENS": "CIA", "SOUTHERN": "SO",
               "CAMTEK": "CAMT",
               "TAIWAN SEMICONDUCTOR MANUFACTURING": "TSM",
               "L3HARRIS TECHNOLOGIES DE": "LHX"}
    keys = sorted(mapping)
    assert _lookup_name("ALPHABET", mapping, keys) == "GOOGL"
    # Loose first-word matches must not map whole fund families to one ticker.
    assert _lookup_name("INVESCO QQQ TR", mapping, keys) == ""
    assert _lookup_name("CITIZENS FINL", mapping, keys) == ""
    assert _lookup_name("SOUTHERN MO BANCORP", mapping, keys) == ""
    assert _lookup_name("PROSHARES TR", mapping, keys) == ""
    # Cut 28-character issuer names and country words still match.
    assert _lookup_name("CAMTEK ISRAEL", mapping, keys) == "CAMT"
    assert _lookup_name("TAIWAN SEMICONDUCTOR MANUFAC", mapping, keys) == "TSM"
    assert _lookup_name("L3HARRIS TECHNOLOGIES", mapping, keys) == "LHX"
    assert _looks_like_fund_title("ProShares Trust II") is True
    assert _looks_like_fund_title("Northern Trust Corp") is False
    assert _norm_issuer_name("CITIZENS FINL GROUP INC") == "CITIZENS FINANCIAL"
    assert _norm_issuer_name("CISCO SYS INC") == "CISCO SYSTEMS"
    adp_map = {"AUTOMATIC DATA PROCESSING": "ADP"}
    assert _lookup_name("AUTOMATIC DATA PROCESSING IN", adp_map, sorted(adp_map)) == "ADP"
    assert _lookup_name("CITIZENS FINL", {"CITIZENS": "CIA"}, ["CITIZENS"]) == ""
    assert _norm_issuer_name("INTERNATIONAL BUSINESS MACHS") == "INTERNATIONAL BUSINESS MACHINES"
    assert _lookup_name("DANAHER DEL", {"DANAHER": "DHR"}, ["DANAHER"]) == "DHR"
    # A cut last word must not beat a unique longer company name: NEW MTN FIN
    # CORP is MOUNTAIN FINANCE (NMFC), not the one-word key MOUNTAIN (EQF).
    mt_map = {"MOUNTAIN": "EQF", "MOUNTAIN FINANCE": "NMFC"}
    mt_keys = sorted(mt_map)
    assert _lookup_name("MOUNTAIN FIN", mt_map, mt_keys) == "NMFC"
    assert _lookup_name(_norm_issuer_name("NEW MTN FIN CORP"), mt_map, mt_keys) == "NMFC"
    # A cut last word still reaches a unique longer name after trimming.
    kratos_map = {"KRATOS DEFENSE SECURITY SOLUTIONS": "KTOS"}
    kratos_keys = sorted(kratos_map)
    assert _lookup_name(_norm_issuer_name("KRATOS DEFENSE & SEC SOLUTIO"),
                        kratos_map, kratos_keys) == "KTOS"
    # Apostrophes, spaced initials, suffixes and 13F abbreviations.
    assert _norm_issuer_name("O'Reilly Automotive, Inc.") == "OREILLY AUTOMOTIVE"
    assert _norm_issuer_name("M&T Bank Corp") == "MT BANK"
    assert _norm_issuer_name("AerCap Holdings N.V.") == "AERCAP"
    assert _norm_issuer_name("Camden Property Trust") == "CAMDEN PROPERTY TRUST"
    assert _norm_issuer_name("C. H. Robinson Worldwide, Inc.") == "CH ROBINSON WORLDWIDE"
    big_map = {
        "TARGA RESOURCES": "TRGP", "UNITED PARCEL SERVICE": "UPS",
        "CREDO TECHNOLOGY": "CRDO", "TEXAS PACIFIC LAND": "TPL",
        "FIDELITY NATIONAL INFORMATION SERVICES": "FIS",
        "CAMDEN PROPERTY TRUST": "CPT", "SPDR GOLD TRUST": "GLD",
        "CRH PUBLIC": "CRH", "CRH": "CRH", "MT BANK": "MTB", "SIRIUS XM": "SIRI",
    }
    big_keys = sorted(big_map)
    assert _lookup_name(_norm_issuer_name("TARGA RES CORP"), big_map, big_keys) == "TRGP"
    assert _lookup_name(_norm_issuer_name("UNITED PARCEL SVCS INC"), big_map, big_keys) == "UPS"
    assert _lookup_name(_norm_issuer_name("CREDO TECHNOLOGY GROUP HOLDI"), big_map, big_keys) == "CRDO"
    assert _lookup_name(_norm_issuer_name("TEXAS PACIFIC LAND CORPORATI"), big_map, big_keys) == "TPL"
    assert _lookup_name(_norm_issuer_name("FIDELITY NATL INFORMATION SV"), big_map, big_keys) == "FIS"
    assert _lookup_name(_norm_issuer_name("CAMDEN PPTY TR"), big_map, big_keys) == "CPT"
    assert _lookup_name(_norm_issuer_name("SPDR GOLD TR"), big_map, big_keys) == "GLD"
    assert _lookup_name(_norm_issuer_name("M & T BK CORP"), big_map, big_keys) == "MTB"
    assert _lookup_name(_norm_issuer_name("CRH PLC"), big_map, big_keys) == "CRH"
    assert _norm_issuer_name("SMUCKER J M CO") == "SMUCKER JM"
    # Common stock titles map by name; debt, preferred and fund units do not.
    assert _is_common_title("COM") and _is_common_title("CL A NEW")
    assert _is_common_title("SH BEN INT") and _is_common_title("AMERICAN DEPOSIT")
    assert not _is_common_title("NOTE 6/1") and not _is_common_title("DEP CONV PFD A")
    assert not _is_common_title("TR UNIT") and not _is_common_title("COM UNIT")

    # Overlap rows: one per ticker, manager and option type.
    sample_portfolios = {
        "berkshire": {"period": "2026-09-30", "prior_period": "2026-06-30", "holdings": [
            {"ticker": "aapl", "put_call": "", "weight": 25.0, "value": 1000.0,
             "shares": 100.0, "prior_shares": 90.0, "share_change": 10.0, "share_change_pct": 11.11},
            {"ticker": "BRK.B", "put_call": "", "weight": 5.0, "value": 200.0,
             "shares": 20.0, "prior_shares": None, "share_change": None, "share_change_pct": None},
            {"ticker": "", "put_call": "", "weight": 1.0, "value": 1.0,
             "shares": 1.0, "prior_shares": None, "share_change": None, "share_change_pct": None},
        ]},
        "ark": {"period": "2026-09-30", "prior_period": "2026-06-30", "holdings": [
            {"ticker": "AAPL", "put_call": "", "weight": 2.0, "value": 50.0,
             "shares": 5.0, "prior_shares": 10.0, "share_change": -5.0, "share_change_pct": -50.0},
            {"ticker": "AAPL", "put_call": "", "weight": 0.5, "value": 10.0,
             "shares": 2.0, "prior_shares": 4.0, "share_change": -2.0, "share_change_pct": -50.0},
            {"ticker": "AAPL", "put_call": "CALL", "weight": 1.0, "value": 25.0,
             "shares": 2.0, "prior_shares": None, "share_change": None, "share_change_pct": None},
            {"ticker": "ZERO", "put_call": "", "weight": 0.0, "value": 1.0,
             "shares": 0.0, "prior_shares": 10.0, "share_change": -10.0, "share_change_pct": -100.0},
        ]},
        "unknown_fund": {"period": "2026-09-30", "holdings": [
            {"ticker": "MSFT", "put_call": "", "weight": 50.0, "value": 10.0,
             "shares": 1.0, "prior_shares": None, "share_change": None, "share_change_pct": None},
        ]},
    }
    orows = collect_overlap(sample_portfolios)
    assert len(orows) == 4, orows
    by_key = {(r["ticker"], r["fund_id"], r["put_call"]): r for r in orows}
    assert ("AAPL", "ark", "") in by_key and ("AAPL", "ark", "CALL") in by_key
    assert ("BRK-B", "berkshire", "") in by_key and ("MSFT", "unknown_fund", "") not in by_key
    assert ("ZERO", "ark", "") not in by_key              # 0-share exits are not positions
    ark_stock = by_key[("AAPL", "ark", "")]
    assert abs(ark_stock["weight"] - 2.5) < 1e-9 and ark_stock["shares"] == 7.0
    assert ark_stock["value"] == 60.0 and ark_stock["share_change"] == -7.0
    assert abs(ark_stock["share_change_pct"] + 50.0) < 1e-9 and ark_stock["new_position"] == "0"
    ark_call = by_key[("AAPL", "ark", "CALL")]
    assert ark_call["new_position"] == "1" and ark_call["share_change"] is None
    brk_b = by_key[("BRK-B", "berkshire", "")]
    assert brk_b["new_position"] == "1" and brk_b["share_change"] is None
    berkshire_aapl = by_key[("AAPL", "berkshire", "")]
    assert berkshire_aapl["share_change"] == 10.0 and abs(berkshire_aapl["share_change_pct"] - 11.1111) < 0.01
    # One old lot plus one new lot: change uses the old shares; not New.
    mixed = collect_overlap({"berkshire": {"period": "2026-09-30", "holdings": [
        {"ticker": "MSFT", "put_call": "", "weight": 1.0, "value": 10.0,
         "shares": 10.0, "prior_shares": 8.0},
        {"ticker": "MSFT", "put_call": "", "weight": 2.0, "value": 20.0,
         "shares": 2.0, "prior_shares": None},
    ]}})
    assert mixed[0]["shares"] == 12.0 and mixed[0]["share_change"] == 4.0
    assert abs(mixed[0]["share_change_pct"] - 50.0) < 1e-9 and mixed[0]["new_position"] == "0"
    # A prior row with zero shares gives the share change and a blank percent.
    zero_prior = collect_overlap({"berkshire": {"period": "2026-09-30", "holdings": [
        {"ticker": "MSFT", "put_call": "", "weight": 1.0, "value": 10.0,
         "shares": 5.0, "prior_shares": 0.0},
    ]}})
    assert zero_prior[0]["share_change"] == 5.0
    assert zero_prior[0]["share_change_pct"] is None and zero_prior[0]["new_position"] == "0"

    summary = load_summary()
    if summary:
        assert isinstance(summary.get("generated_utc"), str)
        for inv_id, meta in summary["investors"].items():
            if meta.get("error"):
                continue
            assert inv_id in BY_ID, inv_id
            assert meta.get("period") and meta.get("holdings_count", 0) > 0, inv_id
            weights = [float(h.get("weight") or 0) for h in meta.get("top_holdings", [])]
            assert all(0 <= w <= 100 for w in weights), inv_id
            assert sum(weights) <= 100.0 + 1e-6, inv_id
    overlap = load_overlap()
    if overlap:
        fund_weight: dict[str, float] = {}
        seen_keys: set[tuple] = set()
        total_rows = sum(len(v) for v in overlap.values())
        for ticker, ov_rows in overlap.items():
            assert ticker == ticker.upper() and "." not in ticker, ticker
            for r in ov_rows:
                assert r["fund_id"] in BY_ID, r
                assert 0.0 <= r["weight"] <= 100.0 + 1e-6, r
                assert r["value"] >= 0.0 and r["shares"] > 0.0, r
                assert r["quarter"] == quarter_label(r["period"]), r
                key = (ticker, r["fund_id"], r["put_call"])
                assert key not in seen_keys, key
                seen_keys.add(key)
                fund_weight[r["fund_id"]] = fund_weight.get(r["fund_id"], 0.0) + r["weight"]
                if r["put_call"]:
                    assert r["put_call"] in ("CALL", "PUT"), r
        for fund_id, weight in fund_weight.items():
            assert weight <= 100.0 + 0.05, (fund_id, weight)
        if summary:
            assert summary.get("overlap_rows") == total_rows, (
                summary.get("overlap_rows"), total_rows)
            assert summary.get("overlap_tickers") == len(overlap), (
                summary.get("overlap_tickers"), len(overlap))
            for inv_id, meta in summary["investors"].items():
                if meta.get("error"):
                    continue
                assert meta.get("filed"), inv_id
                if meta.get("stale"):
                    assert is_stale(meta.get("period")) is True, inv_id
    print("smart_money check: PASS")
    return 0


def main() -> None:
    args = sys.argv[1:]
    if "--check" in args:
        sys.exit(_check())
    if "--auto" in args:
        result = auto_refresh(force="--force" in args)
        print(result["message"], flush=True)
        sys.exit(0 if result["ok"] else 1)
    if "--overlap" in args and "--fetch" not in args:
        overlap_rows = build_overlap()
        tickers = len({r["ticker"] for r in overlap_rows})
        summary = load_summary()
        if summary and (summary.get("overlap_rows") != len(overlap_rows)
                        or summary.get("overlap_tickers") != tickers):
            summary["overlap_rows"] = len(overlap_rows)
            summary["overlap_tickers"] = tickers
            _write_json(SUMMARY_PATH, summary)
        print(f"saved {OVERLAP_PATH} · {len(overlap_rows):,} fund positions across "
              f"{tickers:,} tickers", flush=True)
        sys.exit(0 if overlap_rows else 1)
    if "--fetch" in args:
        limit = None
        if "--limit" in args:
            try:
                limit = int(args[args.index("--limit") + 1])
            except (IndexError, ValueError):
                sys.exit("--limit needs a number")
        refresh = "--refresh" in args
        out = build_summary(refresh=refresh, limit=limit)
        ok = sum(1 for m in out["investors"].values() if not m.get("error"))
        print(f"saved {SUMMARY_PATH} · {ok} of {len(INVESTORS)} managers loaded", flush=True)
        sys.exit(0 if ok else 1)
    print(__doc__)
    sys.exit(0)


if __name__ == "__main__":
    main()
