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

Usage:
    python tools/smart_money.py --fetch      # read all managers, save the summary
    python tools/smart_money.py --check      # offline parser and file checks
"""
from __future__ import annotations

import bisect
import csv
import datetime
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
USER_AGENT = "InstitutionalStockScanner research@example.com"
OPENFIGI_URL = "https://api.openfigi.com/v3/mapping"
MIN_INTERVAL = 0.13          # ~7.5 requests/s, under the SEC 10/s cap
PORTFOLIO_TTL_HOURS = 20.0   # a daily refresh is enough for a quarterly filing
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


# ---------------------------------------------------------------- name lookup
def _norm_issuer_name(raw: str) -> str:
    """The same plain name key the app uses for SEC issuer names."""
    txt = re.sub(r"[^A-Z0-9 ]", " ", str(raw or "").upper())
    txt = re.sub(
        r"\b(INC|INCORPORATED|CORP|CORPORATION|CO|COMPANY|LTD|LIMITED|PLC|NV|SA|SE|AG|"
        r"GROUP|HOLDINGS|HOLDING|THE|OF|AND|CLASS|CL|SHS|NEW|ADR|ORD)\b", " ", txt)
    return re.sub(r"\s+", " ", txt).strip()


_NAME_MAP: tuple[dict, list] | None = None


def _name_maps() -> tuple[dict, list]:
    """Normalised issuer name -> ticker, from the repo list and SEC company_tickers."""
    global _NAME_MAP
    if _NAME_MAP is not None:
        return _NAME_MAP
    mapping: dict[str, str] = {}
    try:
        with (DATA_DIR / "wide_screen.csv").open(newline="", encoding="utf-8") as fh:
            for row in csv.DictReader(fh):
                nm = _norm_issuer_name(row.get("name", ""))
                tick = str(row.get("ticker") or "").strip().upper().replace(".", "-")
                if nm and tick and nm not in mapping:
                    mapping[nm] = tick
    except OSError:
        pass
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
        nm = _norm_issuer_name(value.get("title", ""))
        tick = str(value.get("ticker") or "").strip().upper().replace(".", "-")
        if nm and tick and nm not in mapping:
            mapping[nm] = tick
    _NAME_MAP = (mapping, sorted(mapping))
    return _NAME_MAP


def _lookup_name(norm: str, mapping: dict, keys: list) -> str:
    if not norm:
        return ""
    if norm in mapping:
        return mapping[norm]
    if len(norm) < 6:
        return ""
    # 13F issuer names are cut at 28 characters, so match a unique prefix.
    i = bisect.bisect_left(keys, norm)
    hits = []
    while i < len(keys) and keys[i].startswith(norm):
        hits.append(keys[i])
        i += 1
        if len(hits) > 1:
            break
    if len(hits) == 1:
        return mapping[hits[0]]
    # The filing name can add a country or class after the company name.
    words = norm.split()
    for cut in range(len(words) - 1, 0, -1):
        shorter = " ".join(words[:cut])
        if len(shorter) >= 6 and shorter in mapping:
            return mapping[shorter]
    return ""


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
            ticker = ""
            data = (item or {}).get("data") or []
            for cand in data:
                if str(cand.get("exchCode", "")).upper() == "US" and cand.get("ticker"):
                    ticker = str(cand["ticker"]).upper()
                    break
            if not ticker:
                for cand in data:
                    if cand.get("ticker") and str(cand.get("marketSector", "")) == "Equity":
                        ticker = str(cand["ticker"]).upper()
                        break
            cache[cusip] = ticker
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
        h["ticker"] = (str(cusip_cache.get(cusip) or "")
                       or _lookup_name(_norm_issuer_name(h.get("issuer", "")), mapping, keys))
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
                ticker = str(cusip_cache.get(cusip) or "")
                if ticker:
                    h["ticker"] = ticker


# --------------------------------------------------------- portfolio building
_PRICE_CACHE: tuple[dict, dict, list] | None = None


def _wide_prices() -> tuple[dict, dict, list]:
    """Local name -> ticker and ticker -> saved price, from data/wide_screen.csv."""
    global _PRICE_CACHE
    if _PRICE_CACHE is not None:
        return _PRICE_CACHE
    names: dict[str, str] = {}
    prices: dict[str, float] = {}
    try:
        with (DATA_DIR / "wide_screen.csv").open(newline="", encoding="utf-8") as fh:
            for row in csv.DictReader(fh):
                tick = str(row.get("ticker") or "").strip().upper().replace(".", "-")
                if not tick:
                    continue
                nm = _norm_issuer_name(row.get("name", ""))
                if nm and nm not in names:
                    names[nm] = tick
                try:
                    price = float(row.get("price") or 0)
                except (TypeError, ValueError):
                    price = 0.0
                if price > 0:
                    prices[tick] = price
    except OSError:
        pass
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


# ------------------------------------------------------------------- summary
def load_summary() -> dict:
    """The saved overview file, or {} when it has not been built yet."""
    data = _read_json(SUMMARY_PATH, {})
    return data if isinstance(data, dict) and isinstance(data.get("investors"), dict) else {}


def build_summary(refresh: bool = False, limit: int | None = None,
                  resolve_top: int = 10, use_openfigi: bool = True) -> dict:
    """Read each manager and write data/smart_money.json for the overview cards."""
    summary = load_summary()
    done = dict(summary.get("investors") or {})
    for inv in INVESTORS[:limit] if limit else INVESTORS:
        print(f"reading {inv['name']} ({inv['firm']})...", flush=True)
        try:
            portfolio = load_portfolio(inv["cik"], refresh=refresh, resolve_top=resolve_top,
                                       use_openfigi=use_openfigi)
        except Exception as exc:  # one bad filing must not stop the list
            print(f"  failed: {type(exc).__name__}: {exc}", flush=True)
            portfolio = None
        if portfolio:
            done[inv["id"]] = _compact(portfolio)
            top = done[inv["id"]]["top_holdings"][0] if done[inv["id"]]["top_holdings"] else {}
            print(f"  {done[inv['id']]['quarter']} · {money_label(portfolio['total_value'])} · "
                  f"{portfolio['holdings_count']} holdings · top "
                  f"{top.get('ticker') or top.get('issuer', '?')} {top.get('weight', 0):.1f}%",
                  flush=True)
        elif inv["id"] not in done:
            done[inv["id"]] = {"error": "No 13F-HR holdings filing could be read from SEC EDGAR."}
    out = {
        "generated_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
        "source": "SEC EDGAR Form 13F-HR (data.sec.gov and www.sec.gov/Archives)",
        "investors": done,
    }
    _write_json(SUMMARY_PATH, out)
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
    assert money_label(12_300_000_000) == "$12.30B" and money_label(0) == "$0"
    mapping = {"KRATOS DEFENSE SECURITY SOLUTIONS": "KTOS"}
    assert _lookup_name("KRATOS DEFENSE SECURITY SOLU", mapping, sorted(mapping)) == "KTOS"
    mapping = {"ALPHABET": "GOOGL"}
    assert _lookup_name("ALPHABET INC", mapping, sorted(mapping)) == "GOOGL"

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
    print("smart_money check: PASS")
    return 0


def main() -> None:
    args = sys.argv[1:]
    if "--check" in args:
        sys.exit(_check())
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
