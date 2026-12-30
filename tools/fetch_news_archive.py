#!/usr/bin/env python3
"""Refresh a compact, dated news/event archive for the biweekly job.

Primary source: Google News RSS (free, no key). It reads one RSS search per
ticker, keeps dated items from the last N days, cleans and dedupes them, then
merges them into data/news_archive.csv.gz. Optional sources are SEC EDGAR
full-text search for a few tickers and a small, explicitly capped number of
Tavily news searches. A missing key or a failed ticker is skipped, not fatal.

No API key is ever printed or written. Output rows contain only public text,
dates, links and source names.

Usage:
    python tools/fetch_news_archive.py --check
    python tools/fetch_news_archive.py --dry-run
    python tools/fetch_news_archive.py --refresh
    python tools/fetch_news_archive.py --refresh --tickers BBY,HRB --limit 2
    python tools/fetch_news_archive.py --refresh --tavily-calls 5
    python tools/fetch_news_archive.py --refresh --sec-limit 3
"""
from __future__ import annotations

import argparse
import csv
import datetime
import gzip
import html
import json
import os
import re
import sys
import time
import urllib.parse
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
DEFAULT_OUT = ROOT / "data" / "news_archive.csv.gz"
SCANS = ROOT / "cache" / "scans"
WHOLE_SCAN = ROOT / "data" / "whole_market_scan.csv.gz"
MEMBERSHIP = ROOT / "sp500_membership.csv"

FIELDS = ["ticker", "published", "headline", "source", "url",
          "fetched_utc", "source_type"]
GOOGLE_RSS = "https://news.google.com/rss/search"
SEC_FTS = "https://efts.sec.gov/LATEST/search-index"
TAVILY_SEARCH = "https://api.tavily.com/search"
DEFAULT_DAYS = 180
DEFAULT_LIMIT = 60
DEFAULT_PER_TICKER = 100
DEFAULT_MAX_ROWS = 60000
DEFAULT_DELAY = 0.25
DEFAULT_SEC_KEYWORDS = "going concern,material weakness,restatement,impairment"


def _utc_now() -> datetime.datetime:
    return datetime.datetime.now(datetime.timezone.utc)


def _iso_utc(when: datetime.datetime) -> str:
    return when.astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _user_agent() -> str:
    contact = os.environ.get("SEC_CONTACT_EMAIL", "").strip()
    suffix = f" ({contact})" if contact else ""
    return f"StockGenieNewsArchive/1.0{suffix}"


def clean_text(raw, max_len: int = 300) -> str:
    """Turn a feed title or snippet into one clean line of text."""
    text = html.unescape(str(raw or ""))
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"[\r\n\t]+", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text[:max_len]


def clean_url(raw) -> str:
    url = str(raw or "").strip()
    if not url.startswith(("http://", "https://")):
        return ""
    return url.replace(" ", "%20")[:1000]


def parse_published(raw) -> datetime.datetime | None:
    """Parse RSS/ISO dates to a UTC datetime, or None when missing/bad."""
    text = str(raw or "").strip()
    if not text:
        return None
    parsed = None
    try:
        parsed = parsedate_to_datetime(text)
    except (TypeError, ValueError):
        pass
    if parsed is None:
        try:
            parsed = datetime.datetime.fromisoformat(text.replace("Z", "+00:00"))
        except ValueError:
            return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=datetime.timezone.utc)
    return parsed.astimezone(datetime.timezone.utc)


def normalise_ticker(raw) -> str:
    text = str(raw or "").strip().upper().replace(".", "-")
    return text if re.fullmatch(r"[A-Z0-9\-]{1,12}", text) else ""


def normalise_tickers(raw: str) -> list[str]:
    seen, out = set(), []
    for part in re.split(r"[,\s]+", str(raw or "")):
        ticker = normalise_ticker(part)
        if ticker and ticker not in seen:
            seen.add(ticker)
            out.append(ticker)
    return out


def google_rss_url(ticker: str) -> str:
    query = f'"{ticker}" stock'
    return GOOGLE_RSS + "?" + urllib.parse.urlencode({
        "q": query, "hl": "en-US", "gl": "US", "ceid": "US:en",
    })


def parse_google_rss(xml_text: str, ticker: str, cutoff: datetime.date,
                     fetched_utc: str, item_limit: int = DEFAULT_PER_TICKER,
                     today: datetime.date | None = None) -> list[dict]:
    """Parse Google News RSS, keep dated recent items, dedupe and cap."""
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError:
        return []
    today = today or _utc_now().date()
    rows: list[dict] = []
    seen_url: set[str] = set()
    seen_headline: set[tuple[str, str]] = set()
    for node in root.iter("item"):
        headline = clean_text(node.findtext("title", ""))
        url = clean_url(node.findtext("link", ""))
        published = parse_published(node.findtext("pubDate", ""))
        if not headline or not url or published is None:
            continue
        day = published.date()
        if day < cutoff or day > today + datetime.timedelta(days=1):
            continue
        source = clean_text(node.findtext("source", "")) or \
            urllib.parse.urlparse(url).netloc
        if source and headline.endswith(" - " + source):
            headline = headline[:-(len(source) + 3)].strip()
        if not headline:
            continue
        head_key = (headline.lower(), day.isoformat())
        if url in seen_url or head_key in seen_headline:
            continue
        seen_url.add(url)
        seen_headline.add(head_key)
        rows.append({
            "ticker": ticker,
            "published": day.isoformat(),
            "headline": headline,
            "source": source,
            "url": url,
            "fetched_utc": fetched_utc,
            "source_type": "Google News RSS",
        })
        if len(rows) >= item_limit:
            break
    rows.sort(key=lambda r: (r["published"], r["headline"]), reverse=True)
    return rows


def fetch_google_news(ticker: str, cutoff: datetime.date, fetched_utc: str,
                      session: requests.Session | None = None,
                      item_limit: int = DEFAULT_PER_TICKER,
                      timeout: int = 20) -> tuple[list[dict], str]:
    """One ticker from Google News RSS. Returns (rows, short error text)."""
    own = session is None
    session = session or requests.Session()
    headers = {"User-Agent": _user_agent(),
               "Accept": "application/rss+xml, application/xml;q=0.9, */*;q=0.1"}
    error = ""
    try:
        for attempt in range(3):
            try:
                res = session.get(google_rss_url(ticker), headers=headers, timeout=timeout)
            except requests.RequestException as exc:
                error = f"{type(exc).__name__}"
                if attempt < 2:
                    time.sleep(1.0 + attempt)
                    continue
                return [], error
            if res.status_code == 200:
                rows = parse_google_rss(res.text, ticker, cutoff, fetched_utc,
                                        item_limit=item_limit)
                return rows, ""
            error = f"HTTP {res.status_code}"
            if res.status_code in (429, 500, 502, 503, 504) and attempt < 2:
                time.sleep(1.0 + attempt)
                continue
            return [], error
    finally:
        if own:
            session.close()
    return [], error


# ---------------------------------------------------------------- SEC optional
def _cik_map() -> dict[str, str]:
    """Ticker -> 10-digit CIK from saved files, for optional SEC search."""
    out: dict[str, str] = {}
    try:
        import pandas as pd
        if WHOLE_SCAN.exists():
            d = pd.read_csv(WHOLE_SCAN, usecols=["Ticker", "CIK"], low_memory=False,
                            keep_default_na=False, na_values=[""])
            for t, c in zip(d["Ticker"], d["CIK"]):
                tick = normalise_ticker(t)
                digits = re.sub(r"\D", "", str(c or ""))
                if tick and digits:
                    out.setdefault(tick, digits.zfill(10))
        if MEMBERSHIP.exists():
            d = pd.read_csv(MEMBERSHIP, usecols=["ticker", "cik"],
                            keep_default_na=False, na_values=[""])
            for t, c in zip(d["ticker"], d["cik"]):
                tick = normalise_ticker(t)
                digits = re.sub(r"\D", "", str(c or ""))
                if tick and digits and tick not in out:
                    out[tick] = digits.zfill(10)
    except Exception:
        pass
    return out


def parse_sec_fts(payload: dict, ticker: str, cutoff: datetime.date,
                  fetched_utc: str, item_limit: int = 20) -> list[dict]:
    """Parse SEC full-text search JSON hits into archive rows."""
    hits = ((payload or {}).get("hits") or {}).get("hits") or []
    rows: list[dict] = []
    seen: set[str] = set()
    for hit in hits:
        if not isinstance(hit, dict):
            continue
        src = hit.get("_source") or {}
        when = parse_published(src.get("file_date") or src.get("period_ending"))
        if when is None or when.date() < cutoff:
            continue
        form = clean_text(src.get("file_type") or src.get("form") or "filing", 24)
        names = src.get("display_names") or []
        company = clean_text(names[0] if isinstance(names, list) and names else "", 120)
        highlights = hit.get("highlight") or {}
        bits: list[str] = []
        if isinstance(highlights, dict):
            for value in highlights.values():
                if isinstance(value, list):
                    bits.extend(str(x) for x in value)
                elif value:
                    bits.append(str(value))
        snippet = clean_text(" ".join(bits), 180)
        headline = f"{form} {company}".strip()
        if snippet:
            headline = f"{headline}: {snippet}"
        elif not headline:
            headline = f"{form} filing for {ticker} matches a SEC risk keyword"
        ident = str(hit.get("_id") or "")
        adsh, _, filename = ident.partition(":")
        ciks = src.get("ciks") or []
        cik = ""
        if isinstance(ciks, list) and ciks:
            cik = re.sub(r"\D", "", str(ciks[0] or ""))
        if not cik and adsh and len(adsh) >= 12:
            cik = re.sub(r"\D", "", adsh.split("-")[0])
        url = ""
        if cik and adsh and filename:
            url = (f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/"
                   f"{adsh.replace('-', '')}/{filename}")
        if not url:
            url = f"https://efts.sec.gov/LATEST/search-index?q={urllib.parse.quote(ticker)}"
        if url in seen:
            continue
        seen.add(url)
        rows.append({
            "ticker": ticker,
            "published": when.date().isoformat(),
            "headline": headline[:300],
            "source": "SEC EDGAR",
            "url": url,
            "fetched_utc": fetched_utc,
            "source_type": "SEC EDGAR full-text",
        })
        if len(rows) >= item_limit:
            break
    return rows


def fetch_sec_fulltext(ticker: str, cik: str, keywords: str,
                       cutoff: datetime.date, fetched_utc: str,
                       session: requests.Session | None = None,
                       timeout: int = 25) -> tuple[list[dict], str]:
    """One light SEC full-text query for a ticker; optional and failure-safe."""
    own = session is None
    session = session or requests.Session()
    terms = [x.strip() for x in str(keywords or "").split(",") if x.strip()]
    query = " OR ".join(f'"{t}"' if " " in t else t for t in terms) or "restatement"
    params = {"q": query, "forms": "8-K,10-Q,10-K"}
    if cik:
        params["ciks"] = cik
    else:
        params["q"] = f'"{ticker}" ({query})'
    try:
        res = session.get(SEC_FTS, params=params,
                          headers={"User-Agent": _user_agent(),
                                   "Accept": "application/json"},
                          timeout=timeout)
        if res.status_code != 200:
            return [], f"HTTP {res.status_code}"
        try:
            payload = res.json()
        except ValueError:
            return [], "bad JSON"
        return parse_sec_fts(payload, ticker, cutoff, fetched_utc), ""
    except requests.RequestException as exc:
        return [], type(exc).__name__
    finally:
        if own:
            session.close()


# ---------------------------------------------------------------- Tavily optional
def fetch_tavily_news(ticker: str, key: str, cutoff: datetime.date,
                      fetched_utc: str, session: requests.Session | None = None,
                      timeout: int = 30) -> tuple[list[dict], str]:
    """One basic Tavily news search. Key is read by caller and never logged."""
    own = session is None
    session = session or requests.Session()
    payload = {
        "query": f"{ticker} stock news",
        "topic": "news",
        "search_depth": "basic",
        "max_results": 5,
        "time_range": "month",
        "include_answer": False,
        "include_raw_content": False,
    }
    try:
        res = session.post(TAVILY_SEARCH,
                           headers={"Authorization": f"Bearer {key}",
                                    "Content-Type": "application/json"},
                           json=payload, timeout=timeout)
        if res.status_code in (432, 433):
            try:
                import tavily_budget as tb
                tb.mark_exhausted()
            except Exception:
                pass
            return [], f"HTTP {res.status_code} (budget exhausted)"
        if res.status_code != 200:
            return [], f"HTTP {res.status_code}"
        try:
            data = res.json()
        except ValueError:
            return [], "bad JSON"
        try:
            import tavily_budget as tb
            credits = (data.get("usage") or {}).get("credits")
            if credits:
                tb.record(credits)
        except Exception:
            pass
        rows: list[dict] = []
        seen: set[str] = set()
        for item in (data.get("results") or []):
            if not isinstance(item, dict):
                continue
            headline = clean_text(item.get("title", ""))
            url = clean_url(item.get("url", ""))
            when = parse_published(item.get("published_date"))
            if not headline or not url or when is None or when.date() < cutoff:
                continue
            if url in seen:
                continue
            seen.add(url)
            rows.append({
                "ticker": ticker,
                "published": when.date().isoformat(),
                "headline": headline,
                "source": clean_text(item.get("source", ""), 80) or
                urllib.parse.urlparse(url).netloc,
                "url": url,
                "fetched_utc": fetched_utc,
                "source_type": "Tavily news",
            })
        return rows, ""
    except requests.RequestException as exc:
        return [], type(exc).__name__
    finally:
        if own:
            session.close()


# ---------------------------------------------------------------- archive
def _row_key(row: dict) -> tuple[str, str]:
    ticker = str(row.get("ticker") or "").upper()
    headline = str(row.get("headline") or "").strip().lower()
    published = str(row.get("published") or "")
    url = str(row.get("url") or "").strip()
    if url:
        return ("url", f"{ticker}|{url}")
    return ("head", f"{ticker}|{published}|{headline}")


def merge_archive(existing: list[dict], fresh: list[dict], cutoff: datetime.date,
                  fetched_utc: str, max_rows: int = DEFAULT_MAX_ROWS) -> list[dict]:
    """Keep recent dated rows, merge without duplicates, and cap total rows."""
    out: list[dict] = []
    seen: set[tuple[str, str]] = set()
    for row in list(existing) + list(fresh):
        if not isinstance(row, dict):
            continue
        clean = {k: str(row.get(k) or "") for k in FIELDS}
        clean["ticker"] = normalise_ticker(clean["ticker"])
        clean["headline"] = clean_text(clean["headline"])
        clean["url"] = clean_url(clean["url"])
        clean["fetched_utc"] = clean["fetched_utc"] or fetched_utc
        if not clean["ticker"] or not clean["headline"] or not clean["url"]:
            continue
        when = parse_published(clean["published"])
        if when is None:
            continue
        day = when.date()
        if day < cutoff or day > _utc_now().date() + datetime.timedelta(days=1):
            continue
        clean["published"] = day.isoformat()
        main_key = _row_key(clean)
        head_key = ("head", f"{clean['ticker']}|{clean['published']}|"
                            f"{clean['headline'].lower()}")
        url_key = ("url", f"{clean['ticker']}|{clean['url']}")
        if main_key in seen or head_key in seen or url_key in seen:
            continue
        seen.update((main_key, head_key, url_key))
        out.append(clean)
    out.sort(key=lambda r: (r["published"], r["ticker"], r["headline"]), reverse=True)
    out = out[:max(1, int(max_rows))]
    out.sort(key=lambda r: (r["ticker"], r["published"], r["headline"]), reverse=True)
    return out


def read_archive(path: Path) -> list[dict]:
    if not path.exists():
        return []
    try:
        with gzip.open(path, "rt", encoding="utf-8", newline="") as fh:
            reader = csv.DictReader(fh)
            return [{k: (row.get(k) or "") for k in FIELDS} for row in reader]
    except (OSError, csv.Error, EOFError):
        return []


def write_archive(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".part")
    with gzip.open(tmp, "wt", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=FIELDS, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)
    os.replace(tmp, path)


def _env_tickers(name: str) -> list[str]:
    """Tickers in holdings/watchlist JSON secrets; malformed JSON is ignored."""
    try:
        data = json.loads(os.environ.get(name, "") or "[]")
    except ValueError:
        return []
    out: list[str] = []
    if isinstance(data, list):
        for row in data:
            if isinstance(row, dict):
                pos = str(row.get("ticker") or row.get("Ticker") or "")
            else:
                pos = str(row)
            tick = normalise_ticker(pos)
            if tick and tick not in out:
                out.append(tick)
    return out


def _scan_tickers() -> tuple[list[str], list[str]]:
    """Newest saved scan top names and its IN BUY ZONE names."""
    top: list[str] = []
    buys: list[str] = []
    if not SCANS.exists():
        return top, buys
    files = sorted(SCANS.glob("*.csv.gz"), key=lambda p: p.name)
    if not files:
        return top, buys
    try:
        import pandas as pd
        d = pd.read_csv(files[-1], compression="gzip", low_memory=False,
                        keep_default_na=False, na_values=[""])
        if "Ticker" not in d.columns:
            return top, buys
        if "Rank" in d.columns:
            d["_rank"] = pd.to_numeric(d["Rank"], errors="coerce")
            d = d.sort_values("_rank", na_position="last")
        for _, row in d.iterrows():
            tick = normalise_ticker(row.get("Ticker"))
            if not tick:
                continue
            if tick not in top:
                top.append(tick)
            if str(row.get("Status") or "").strip().upper() == "IN BUY ZONE" \
                    and tick not in buys:
                buys.append(tick)
    except Exception:
        pass
    return top, buys


def _whole_buy_tickers() -> list[str]:
    out: list[str] = []
    try:
        import pandas as pd
        if WHOLE_SCAN.exists():
            d = pd.read_csv(WHOLE_SCAN, usecols=["Ticker", "Status"], low_memory=False,
                            keep_default_na=False, na_values=[""])
            mask = d["Status"].astype(str).str.strip().str.upper().eq("IN BUY ZONE")
            for t in d.loc[mask, "Ticker"]:
                tick = normalise_ticker(t)
                if tick and tick not in out:
                    out.append(tick)
    except Exception:
        pass
    return out


def default_tickers(limit: int = DEFAULT_LIMIT) -> list[str]:
    """Holdings, watchlist, whole-market buy zone, then newest scan names."""
    top, buys = _scan_tickers()
    ordered: list[str] = []
    for group in (_env_tickers("MY_HOLDINGS_JSON"), _env_tickers("MY_WATCHLIST_JSON"),
                  _whole_buy_tickers(), buys, top):
        for tick in group:
            if tick not in ordered:
                ordered.append(tick)
    return ordered[:max(1, int(limit))] if limit else ordered


# ---------------------------------------------------------------- self check
def _check() -> int:
    sample = """<rss><channel>
    <item><title>Best Buy cuts guidance - CNBC</title>
      <link>https://example.com/a</link><pubDate>Mon, 28 Dec 2026 12:00:00 GMT</pubDate>
      <source>CNBC</source></item>
    <item><title>Best Buy cuts guidance - CNBC</title>
      <link>https://example.com/b</link><pubDate>Mon, 28 Dec 2026 12:00:00 GMT</pubDate>
      <source>CNBC</source></item>
    <item><title>Old story</title><link>https://example.com/old</link>
      <pubDate>Mon, 01 Jan 2024 12:00:00 GMT</pubDate><source>Old</source></item>
    <item><title>No date</title><link>https://example.com/nodate</link></item>
    <item><title>Bad link</title><link>javascript:alert(1)</link>
      <pubDate>Mon, 28 Dec 2026 12:00:00 GMT</pubDate></item>
    </channel></rss>"""
    today = datetime.date(2026, 12, 29)
    cutoff = today - datetime.timedelta(days=180)
    rows = parse_google_rss(sample, "BBY", cutoff,
                            "2026-12-29T00:00:00Z", today=today)
    assert len(rows) == 1, rows
    assert rows[0]["headline"] == "Best Buy cuts guidance", rows
    assert rows[0]["source"] == "CNBC" and rows[0]["url"] == "https://example.com/a"
    assert rows[0]["published"] == "2026-12-28"
    assert normalise_tickers("bby, BRK.B brk-b bad!") == ["BBY", "BRK-B"]
    assert "q=%22BBY%22+stock" in google_rss_url("BBY")
    # Merge: duplicate from fresh is skipped, old row outside cutoff is dropped,
    # and a new ticker row is kept.
    existing = [
        {"ticker": "BBY", "published": "2026-12-20", "headline": "Old kept",
         "source": "X", "url": "https://example.com/keep", "fetched_utc":
         "2026-12-20T00:00:00Z", "source_type": "Google News RSS"},
        {"ticker": "BBY", "published": "2025-01-01", "headline": "Expired",
         "source": "X", "url": "https://example.com/expired", "fetched_utc":
         "2025-01-01T00:00:00Z", "source_type": "Google News RSS"},
    ]
    fresh = rows + [
        {"ticker": "HRB", "published": "2026-12-27", "headline": "HRB news",
         "source": "Y", "url": "https://example.com/hrb", "fetched_utc":
         "2026-12-29T00:00:00Z", "source_type": "Google News RSS"},
        {"ticker": "HRB", "published": "2026-12-27", "headline": "HRB news",
         "source": "Y", "url": "https://example.com/hrb2", "fetched_utc":
         "2026-12-29T00:00:00Z", "source_type": "Google News RSS"},
    ]
    merged = merge_archive(existing, fresh, cutoff, "2026-12-29T00:00:00Z")
    assert len(merged) == 3, merged
    assert {r["ticker"] for r in merged} == {"BBY", "HRB"}
    assert all(r["headline"] != "Expired" for r in merged)
    # SEC parser shape: one dated hit and one old hit.
    sec_payload = {"hits": {"hits": [
        {"_id": "0000320193-26-000001:aapl-2026.htm",
         "_source": {"file_date": "2026-12-01", "file_type": "8-K",
                     "display_names": ["APPLE INC"], "ciks": ["0000320193"]},
         "highlight": {"file_text": ["mentions restatement"]}},
        {"_id": "old", "_source": {"file_date": "2024-01-01", "file_type": "10-K",
                                    "display_names": ["APPLE INC"]}},
    ]}}
    sec = parse_sec_fts(sec_payload, "AAPL", cutoff, "2026-12-29T00:00:00Z")
    assert len(sec) == 1 and "restatement" in sec[0]["headline"], sec
    assert sec[0]["url"].startswith("https://www.sec.gov/Archives/edgar/data/320193/")
    print("fetch_news_archive: PASS (RSS parse, dates, dedupe, merge, SEC shape)")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--check", action="store_true", help="offline self-test")
    ap.add_argument("--refresh", action="store_true", help="fetch and merge")
    ap.add_argument("--dry-run", action="store_true", help="list tickers only")
    ap.add_argument("--limit", type=int, default=DEFAULT_LIMIT,
                    help="maximum number of tickers (default 60)")
    ap.add_argument("--days", type=int, default=DEFAULT_DAYS,
                    help="keep items from the last this many days")
    ap.add_argument("--tickers", default="", help="comma-separated tickers")
    ap.add_argument("--out", default=str(DEFAULT_OUT), help="archive CSV.gz path")
    ap.add_argument("--delay", type=float, default=DEFAULT_DELAY,
                    help="seconds between Google News requests")
    ap.add_argument("--per-ticker", type=int, default=DEFAULT_PER_TICKER,
                    help="maximum rows kept per ticker per run")
    ap.add_argument("--max-rows", type=int, default=DEFAULT_MAX_ROWS,
                    help="maximum rows kept in the archive")
    ap.add_argument("--sec-limit", type=int, default=0,
                    help="optional: first N tickers to search SEC full text")
    ap.add_argument("--sec-keywords", default=DEFAULT_SEC_KEYWORDS,
                    help="comma-separated SEC risk keywords")
    ap.add_argument("--tavily-calls", type=int, default=0,
                    help="optional: max Tavily basic searches (default 0)")
    args = ap.parse_args()
    if args.check:
        return _check()
    tickers = (normalise_tickers(args.tickers) if args.tickers
               else default_tickers(args.limit))
    if args.tickers and args.limit:
        tickers = tickers[:max(1, args.limit)]
    if args.dry_run:
        print(f"fetch_news_archive: would ask {len(tickers)} ticker(s): "
              + (", ".join(tickers[:50]) + (" ..." if len(tickers) > 50 else "")))
        return 0
    if not args.refresh:
        print("Use --refresh to fetch, --dry-run to list tickers, or --check.")
        return 0
    now = _utc_now()
    fetched_utc = _iso_utc(now)
    today = now.date()
    cutoff = today - datetime.timedelta(days=max(1, int(args.days)))
    out_path = Path(args.out)
    if not out_path.is_absolute():
        out_path = ROOT / out_path
    existing = read_archive(out_path)
    fresh: list[dict] = []
    errors: list[str] = []
    answered = 0
    session = requests.Session()
    try:
        for idx, ticker in enumerate(tickers):
            rows, err = fetch_google_news(ticker, cutoff, fetched_utc,
                                          session=session, item_limit=args.per_ticker)
            if rows:
                answered += 1
                fresh.extend(rows)
            if err:
                errors.append(f"{ticker}: {err}")
            if args.delay > 0 and idx < len(tickers) - 1:
                time.sleep(args.delay)
        sec_note = ""
        if args.sec_limit > 0:
            ciks = _cik_map()
            sec_asked = tickers[:max(0, int(args.sec_limit))]
            sec_rows = 0
            for idx, ticker in enumerate(sec_asked):
                rows, err = fetch_sec_fulltext(ticker, ciks.get(ticker, ""),
                                               args.sec_keywords, cutoff,
                                               fetched_utc, session=session)
                fresh.extend(rows)
                sec_rows += len(rows)
                if err:
                    errors.append(f"SEC {ticker}: {err}")
                if args.delay > 0 and idx < len(sec_asked) - 1:
                    time.sleep(args.delay)
            sec_note = f", SEC rows {sec_rows} for {len(sec_asked)} ticker(s)"
        tavily_note = ""
        if args.tavily_calls > 0:
            key = os.environ.get("TAVILY_API_KEY", "").strip()
            if not key:
                tavily_note = ", Tavily skipped (no key)"
            else:
                try:
                    import tavily_budget as tb
                except Exception:
                    tb = None
                used, stopped = 0, False
                for ticker in tickers:
                    if used >= args.tavily_calls:
                        break
                    if tb is not None and not tb.can_spend(1):
                        tavily_note = f", Tavily stopped at budget cap after {used} call(s)"
                        stopped = True
                        break
                    rows, err = fetch_tavily_news(ticker, key, cutoff,
                                                  fetched_utc, session=session)
                    used += 1
                    fresh.extend(rows)
                    if err:
                        errors.append(f"Tavily {ticker}: {err}")
                        if "exhausted" in err.lower():
                            stopped = True
                            break
                if not tavily_note:
                    tavily_note = f", Tavily calls {used}"
        merged = merge_archive(existing, fresh, cutoff, fetched_utc,
                               max_rows=args.max_rows)
        write_archive(out_path, merged)
    finally:
        session.close()
    print(f"fetch_news_archive: asked {len(tickers)} ticker(s), answered {answered}, "
          f"new rows {len(fresh)}, archive rows {len(merged)}, "
          f"old rows {len(existing)}, errors {len(errors)}"
          + sec_note + tavily_note
          + f", wrote {out_path}")
    for line in errors[:5]:
        print("note: " + line)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
