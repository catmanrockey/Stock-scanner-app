#!/usr/bin/env python3
"""Headlines for one stock, from a free public feed. No key, no cost.

The Yahoo Finance headline feed is a free RSS file. This tool reads it, keeps
items from the last six months, and caches the answer for a day so a page
refresh does not ask again.

A headline is not a fact about the company. The page says so, keeps the link,
and never copies a number out of an article.

    python tools/news_links.py AAPL
    python tools/news_links.py AAPL --months 3 --limit 5
"""
from __future__ import annotations

import datetime
import json
import re
import sys
import urllib.parse
import xml.etree.ElementTree as ET
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "cache"
FEED = "https://feeds.finance.yahoo.com/rss/2.0/headline"
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; StockGenie/1.0)"}
CACHE_HOURS = 24
DEFAULT_MONTHS = 6
DEFAULT_LIMIT = 10


def _clean(text: str) -> str:
    """A title safe to show as a markdown link."""
    text = re.sub(r"\s+", " ", str(text or "")).strip()
    return text.replace("[", "(").replace("]", ")").replace("<", "(").replace(">", ")")


def _date(raw: str) -> datetime.date | None:
    if not raw:
        return None
    for fmt in ("%a, %d %b %Y %H:%M:%S %z", "%a, %d %b %Y %H:%M:%S %Z", "%Y-%m-%dT%H:%M:%SZ"):
        try:
            return datetime.datetime.strptime(raw.strip(), fmt).date()
        except ValueError:
            continue
    return None


def _parse(xml_text: str, ticker: str, months: int, limit: int) -> list[dict]:
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError:
        return []
    cutoff = datetime.date.today() - datetime.timedelta(days=int(months * 30.44))
    items = []
    for node in root.iter("item"):
        title = _clean(node.findtext("title", ""))
        link = (node.findtext("link", "") or "").strip()
        if not title or not link.startswith("http"):
            continue
        published = _date(node.findtext("pubDate", ""))
        if published and published < cutoff:
            continue
        source = _clean(node.findtext("source", "")) or urllib.parse.urlparse(link).netloc
        items.append({"title": title, "link": link, "source": source,
                      "date": published.isoformat() if published else "",
                      "_d": published})
    items.sort(key=lambda x: (x["_d"] or datetime.date.min), reverse=True)
    for item in items:
        item.pop("_d", None)
    # A feed can repeat one story under two hosts. Keep the first.
    seen, out = set(), []
    for item in items:
        key = item["title"].lower()[:80]
        if key in seen:
            continue
        seen.add(key)
        out.append(item)
    return out[:limit]


def _cached(ticker: str, months: int, limit: int) -> dict | None:
    path = CACHE / f"news_{ticker.upper()}.json"
    if not path.exists():
        return None
    try:
        data = json.loads(path.read_text())
        when = datetime.datetime.fromisoformat(data["read_at"])
    except Exception:
        return None
    if datetime.datetime.now(datetime.timezone.utc) - when > datetime.timedelta(hours=CACHE_HOURS):
        return None
    if data.get("months") != months or data.get("limit") != limit:
        return None
    return data


def recent(ticker: str, months: int = DEFAULT_MONTHS, limit: int = DEFAULT_LIMIT) -> dict:
    """{'ok', 'items', 'source', 'fetched', 'cached', 'message'} for one ticker."""
    ticker = (ticker or "").strip().upper()
    if not ticker or not re.fullmatch(r"[A-Z0-9.\-]{1,10}", ticker):
        return {"ok": False, "items": [], "message": "That is not a symbol I can search.",
                "source": "", "fetched": "", "cached": False}
    hit = _cached(ticker, months, limit)
    if hit:
        hit["cached"] = True
        return hit

    # One feed, and only one. A second feed was tried and it returned a junk
    # story for a symbol that does not exist. No headline is better than a
    # headline about a different company.
    sources = [(FEED, {"s": ticker, "region": "US", "lang": "en-US"},
                "Yahoo Finance headlines")]
    last_error = ""
    for url, params, label in sources:
        try:
            response = requests.get(url, params=params, headers=HEADERS, timeout=20)
        except Exception as exc:
            last_error = f"{label}: {type(exc).__name__}"
            continue
        if response.status_code != 200:
            last_error = f"{label}: HTTP {response.status_code}"
            continue
        items = _parse(response.text, ticker, months, limit)
        if not items:
            last_error = f"{label}: no item in the last {months} months"
            continue
        data = {"ok": True, "items": items, "source": label,
                "fetched": datetime.datetime.now(datetime.timezone.utc)
                .strftime("%Y-%m-%dT%H:%M:%SZ"),
                "message": "", "cached": False, "months": months, "limit": limit}
        try:
            (CACHE / f"news_{ticker}.json").write_text(json.dumps(
                {**data, "read_at": data["fetched"]}, indent=2))
        except OSError:
            pass
        return data
    return {"ok": False, "items": [], "source": "", "fetched": "", "cached": False,
            "message": last_error or "no free feed answered"}


def main() -> None:
    args = sys.argv[1:]
    if not args:
        print("usage: python tools/news_links.py TICKER [--months N] [--limit N]")
        raise SystemExit(2)
    ticker = args[0]
    months = DEFAULT_MONTHS
    limit = DEFAULT_LIMIT
    if "--months" in args:
        months = int(args[args.index("--months") + 1])
    if "--limit" in args:
        limit = int(args[args.index("--limit") + 1])
    got = recent(ticker, months=months, limit=limit)
    if not got["ok"]:
        print("FAIL", got["message"])
        raise SystemExit(1)
    print(f"{len(got['items'])} items from {got['source']} (cached={got['cached']}), "
          f"last {months} months")
    for item in got["items"]:
        print(f"- {item['date'] or 'no date'} | {item['source']} | {item['title']}")
        print(f"  {item['link']}")


if __name__ == "__main__":
    main()
