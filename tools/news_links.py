#!/usr/bin/env python3
"""Headlines for one stock, from a free public feed. No key, no cost.

The Yahoo Finance headline feed is a free RSS file. This tool reads it, keeps
items from the last six months, and caches the answer for a day so a page
refresh does not ask again. A story with no date is dropped: it cannot be
shown under a heading that says six months. A "no news" answer is kept for
an hour, so a refresh does not ask the feed again either.

A headline is not a fact about the company. The page says so, keeps the link,
and never copies a number out of an article.

    python tools/news_links.py AAPL
    python tools/news_links.py AAPL --months 3 --limit 5
"""
from __future__ import annotations

import argparse
import datetime
import json
import re
import urllib.parse
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "cache"
FEED = "https://feeds.finance.yahoo.com/rss/2.0/headline"
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; StockGenie/1.0)"}
CACHE_HOURS = 24
EMPTY_CACHE_HOURS = 1      # a "no news" answer, so a refresh does not ask again
DEFAULT_MONTHS = 6
DEFAULT_LIMIT = 10


def _remember(ticker: str, data: dict) -> None:
    """Save one answer, a hit or a miss, with the time it was read."""
    try:
        CACHE.mkdir(parents=True, exist_ok=True)
        payload = {**data, "read_at": datetime.datetime.now(datetime.timezone.utc)
                   .strftime("%Y-%m-%dT%H:%M:%SZ")}
        (CACHE / f"news_{ticker}.json").write_text(json.dumps(payload, indent=2))
    except OSError:
        # Stay quiet: the answer is still returned to the caller. A read-only
        # deploy cannot save it, so the next page view asks the feed again.
        pass


def _clean(text: str) -> str:
    """A title safe to show as a markdown link."""
    text = re.sub(r"\s+", " ", str(text or "")).strip()
    return text.replace("[", "(").replace("]", ")").replace("<", "(").replace(">", ")")


def _date(raw: str) -> datetime.date | None:
    """The day an item was published, or None when the feed left it out.

    The three formats below are what the feed uses. parsedate_to_datetime is the
    fallback, so a correct date in another RFC 822 form is not thrown away.
    """
    if not raw:
        return None
    raw = raw.strip()
    for fmt in ("%a, %d %b %Y %H:%M:%S %z", "%a, %d %b %Y %H:%M:%S %Z", "%Y-%m-%dT%H:%M:%SZ"):
        try:
            return datetime.datetime.strptime(raw, fmt).date()
        except ValueError:
            continue
    try:
        parsed = parsedate_to_datetime(raw)
    except (TypeError, ValueError):
        return None
    return parsed.date() if parsed else None


def _safe_link(link: str) -> str:
    """A URL that survives a markdown link.

    Markdown ends the link at the first close bracket, so a URL with a bracket
    in it would cut the link short. Percent-encode the two brackets and a space.
    """
    return (link.strip().replace(" ", "%20")
            .replace("(", "%28").replace(")", "%29"))


def _months_ago(today: datetime.date, months: int) -> datetime.date:
    """The same day, some calendar months back. 13 June minus 6 is 13 December.

    A fixed 30.44 days a month is close, but the heading says six months, so the
    cut is six calendar months, with the day clamped to the month's length.
    """
    months = max(int(months), 0)
    year = today.year - (months // 12)
    month = today.month - (months % 12)
    if month <= 0:
        month += 12
        year -= 1
    day = min(today.day, [31, 29 if year % 4 == 0 and (year % 100 or year % 400 == 0) else 28,
                          31, 30, 31, 30, 31, 31, 30, 31, 30, 31][month - 1])
    return datetime.date(year, month, day)


def _parse(xml_text: str, ticker: str, months: int, limit: int) -> list[dict]:
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError as exc:
        # Not XML. The caller shows "no news", so without this line a feed that
        # answered with an error page looks like a quiet news day.
        print(f"note: the news feed for {ticker} is not XML ({type(exc).__name__})",
              flush=True)
        return []
    cutoff = _months_ago(datetime.date.today(), months)
    items = []
    for node in root.iter("item"):
        title = _clean(node.findtext("title", ""))
        link = _safe_link(node.findtext("link", "") or "")
        if not title or not link.startswith("http"):
            continue
        published = _date(node.findtext("pubDate", ""))
        # A story with no date cannot be shown under "the last six months".
        # It is dropped, not guessed at, so the heading stays true.
        if published is None or published < cutoff:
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
        # A broken cache file costs one feed request and is written again below,
        # so it stays quiet rather than warning on every page view.
        return None
    if when.tzinfo is None:
        when = when.replace(tzinfo=datetime.timezone.utc)
    # A "no news" answer is kept for an hour only. It saves a page refresh from
    # asking again, but a feed that was down must not hide a story all day.
    hours = CACHE_HOURS if data.get("ok") else EMPTY_CACHE_HOURS
    if datetime.datetime.now(datetime.timezone.utc) - when > datetime.timedelta(hours=hours):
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
        _remember(ticker, data)
        return data
    miss = {"ok": False, "items": [], "source": "",
            "fetched": datetime.datetime.now(datetime.timezone.utc)
            .strftime("%Y-%m-%dT%H:%M:%SZ"),
            "cached": False, "months": months, "limit": limit,
            "message": last_error or "no free feed answered"}
    _remember(ticker, miss)
    return miss


def main(argv: list[str] | None = None) -> None:
    # argparse, so `--help` prints the usage instead of reading "--help" as a ticker.
    ap = argparse.ArgumentParser(description="Recent news links for one ticker.")
    ap.add_argument("ticker", help="stock symbol")
    ap.add_argument("--months", type=int, default=DEFAULT_MONTHS,
                    help=f"how far back to look (default {DEFAULT_MONTHS})")
    ap.add_argument("--limit", type=int, default=DEFAULT_LIMIT,
                    help=f"most items to return (default {DEFAULT_LIMIT})")
    args = ap.parse_args(argv)
    got = recent(args.ticker, months=args.months, limit=args.limit)
    if not got["ok"]:
        print("FAIL", got["message"])
        raise SystemExit(1)
    print(f"{len(got['items'])} items from {got['source']} (cached={got['cached']}), "
          f"last {args.months} months")
    for item in got["items"]:
        print(f"- {item['date'] or 'no date'} | {item['source']} | {item['title']}")
        print(f"  {item['link']}")


if __name__ == "__main__":
    main()
