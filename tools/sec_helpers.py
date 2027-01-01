#!/usr/bin/env python3
"""SEC filing helpers: cached HTTP, facts, and the stored-data status.

This block sat inside android_scanner_app.py under a note that called it
"INLINED sec_helpers.py". It is moved out unchanged, so the helpers can be
tested and reused without drawing a page. It keeps the Streamlit cache
decorator, because the page must not fetch the same filing twice.
"""
from __future__ import annotations

import datetime
import json
import os
import time
from pathlib import Path
from urllib.parse import quote

import numpy as np
import pandas as pd
import requests
import streamlit as st
from requests.adapters import HTTPAdapter, Retry

# ==============================================================================
# INLINED sec_helpers.py
# ==============================================================================
SEC_HEADERS = {"User-Agent": "InstitutionalStockScanner research@example.com"}
CACHE_DIR = Path(os.environ.get("SCANNER_CACHE", "cache"))
DATA_DIR = Path(os.environ.get("SCANNER_DATA", "data"))


@st.cache_data(ttl=3600, show_spinner=False)
def stored_data_status() -> str:
    """Say how fresh the saved tables in data/ are.

    The daily GitHub Action refreshes these files and commits them, so the app
    reads newer data after each deploy. If a file is missing the line is short.
    """
    parts = []
    try:
        f = pd.read_csv(DATA_DIR / "factors.csv", usecols=["yyyymm"])
        m = int(f["yyyymm"].max())
        parts.append(f"factors to {m // 100}-{m % 100:02d}")
    except FileNotFoundError:
        pass  # a fresh clone has no saved table yet, so the line stays short
    except Exception as exc:
        print(f"note: data/factors.csv will not read: {type(exc).__name__}", flush=True)
    for name, col, label in (
        ("insider_monthly.csv.gz", "month", "insider trades"),
        ("short_interest.csv.gz", "settlement", "short interest"),
    ):
        try:
            d = pd.read_csv(DATA_DIR / name, usecols=[col])
            parts.append(f"{label} to {str(d[col].max())[:10]}")
        except FileNotFoundError:
            pass  # no saved table yet, so the line stays short
        except Exception as exc:
            print(f"note: data/{name} will not read: {type(exc).__name__}", flush=True)
    try:
        stamp = (DATA_DIR / "last_update.txt").read_text().strip()
        if stamp:
            parts.append(stamp)
    except FileNotFoundError:
        pass  # no refresh has run yet, so there is no stamp to show
    except Exception as exc:
        print(f"note: data/last_update.txt will not read: {type(exc).__name__}", flush=True)
    return " · ".join(parts)


try:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
except OSError:
    pass  # read-only deploy: still run, just no new cache files
MIN_INTERVAL = 0.13  # ~7.5 req/s, under SEC's 10/s cap

_session: requests.Session | None = None
_last_call = 0.0


def _session_get() -> requests.Session:
    global _session
    if _session is None:
        s = requests.Session()
        s.mount("https://", HTTPAdapter(max_retries=Retry(
            total=3, backoff_factor=0.5,
            status_forcelist=(429, 500, 502, 503, 504),
            allowed_methods=("GET",),
        )))
        s.headers.update(SEC_HEADERS)
        _session = s
    return _session


def _throttle() -> None:
    global _last_call
    delta = time.monotonic() - _last_call
    if delta < MIN_INTERVAL:
        time.sleep(MIN_INTERVAL - delta)
    _last_call = time.monotonic()


def _cache_age_days(path: Path) -> float | None:
    """Age of a cached response in days from its `.date` sidecar.

    New sidecars hold an ISO UTC time, so a live scan can tell a filing fetched
    an hour ago from one fetched yesterday. Old sidecars still hold a plain
    date and remain readable. None means the sidecar is missing or unreadable.
    """
    try:
        raw = Path(str(path) + ".date").read_text().strip()
        if "T" in raw:
            stamp = datetime.datetime.fromisoformat(raw.replace("Z", "+00:00"))
            if stamp.tzinfo is None:
                stamp = stamp.replace(tzinfo=datetime.timezone.utc)
            now = datetime.datetime.now(datetime.timezone.utc)
            return max(0.0, (now - stamp.astimezone(datetime.timezone.utc)).total_seconds() / 86400.0)
        return float((datetime.date.today() - datetime.date.fromisoformat(raw[:10])).days)
    except (OSError, ValueError):
        return None


def sec_get(url: str, cache_name: str | None = None, timeout: int = 20,
            max_age_days: float = 7.0, refresh: bool = False) -> requests.Response | None:
    """GET with throttle + retry. Disk-caches successful responses for a week.

    A cached file is used only while its sidecar `.date` file says it is younger
    than `max_age_days`. `refresh=True` skips that copy and asks SEC again; a
    live scan uses it so a new filing cannot sit behind an old cache. If the
    refresh cannot reach SEC, the saved copy is used instead of blanking every
    filing metric for the name. The save is atomic, so a killed process cannot
    leave a half-written JSON that every later run trusts.
    """
    path = CACHE_DIR / cache_name if cache_name else None
    # data_check imports the app to test its filing math. The page also draws
    # its whole-market detail for the first row; on a fresh checkout that
    # fetched one filing and tripped the 0 < facts < 50 source check. With this
    # flag, uncached SEC reads return None; cached reads still work.
    if os.environ.get("SEC_READ_ONLY_CACHE") == "1" and (path is None or not path.exists()):
        return None
    if path is not None and path.exists() and not refresh:
        age = _cache_age_days(path)
        if age is not None and age <= max_age_days:
            try:
                content = path.read_bytes()
                json.loads(content)      # a truncated file must not be served
            except (OSError, ValueError):
                # Drop the bad copy and its date, then fetch a fresh one below.
                for bad in (path, Path(str(path) + ".date")):
                    try:
                        bad.unlink()
                    except OSError:
                        # A read-only deploy cannot delete it, which is fine: the
                        # fresh copy below is written over it, or kept in memory.
                        pass
            else:
                r = requests.Response()
                r.status_code = 200
                r._content = content
                return r
    _throttle()
    try:
        r = _session_get().get(url, timeout=timeout)
    except requests.RequestException as exc:
        # Say which request failed and why. A caller that gets None back would
        # otherwise show a company with no filings and no reason.
        print(f"note: SEC request failed: {url} ({type(exc).__name__})", flush=True)
        if refresh and path is not None and path.exists():
            try:
                content = path.read_bytes()
                json.loads(content)
            except (OSError, ValueError):
                return None
            print(f"note: using the saved SEC copy for {cache_name}", flush=True)
            fallback = requests.Response()
            fallback.status_code = 200
            fallback._content = content
            return fallback
        return None
    if r.status_code == 200 and path is not None:
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            tmp = Path(str(path) + ".tmp")
            tmp.write_bytes(r.content)
            os.replace(tmp, path)
            Path(str(path) + ".date").write_text(
                datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"))
        except OSError:
            pass  # read-only deploy: keep the response, skip the save
    return r


def annual_facts(us_gaap: dict, tags: list, as_of: str = "9999",
                 min_days: int = 330, max_days: int = 400) -> dict:
    """{period_end: value} from 10-K facts filed on or before as_of.

    Iterates ALL unit types (USD, USD/shares, shares), not just the first
    present. Latest filing wins per period; earlier tags in `tags` win
    per period. as_of='9999' means "use everything filed" (live mode).
    """
    merged: dict[str, float] = {}
    for tag in tags:
        units = us_gaap.get(tag, {}).get("units", {})
        per_tag: dict[str, float] = {}
        for _unit, rows in units.items():
            for x in sorted(rows, key=lambda v: v.get("filed", "")):
                # 20-F and 40-F are the annual report of a foreign filer. Their
                # statements carry the same tags, so they count as a year.
                if not str(x.get("form", "")).startswith(("10-K", "20-F", "40-F")):
                    continue
                if x.get("filed", "9999") > as_of:
                    continue
                if not x.get("end") or "val" not in x:
                    continue
                # Duration facts (income statement, cash flow) carry a start
                # date and must cover roughly a year. Instant facts (balance
                # sheet) have no start and are taken at face value.
                if x.get("start"):
                    try:
                        days = (pd.Timestamp(x["end"]) - pd.Timestamp(x["start"])).days
                    except (TypeError, ValueError):
                        # A start or end date that is not a date cannot be sized,
                        # so this filing is skipped and the next one is read.
                        continue
                    if not (min_days <= days <= max_days):
                        continue
                per_tag[x["end"]] = float(x["val"])
        for end, val in per_tag.items():
            merged.setdefault(end, val)
    return dict(sorted(merged.items()))


def fetch_gaap_facts(cik: str, max_age_days: float = 7.0) -> dict:
    """us-gaap facts from companyfacts. Shares disk cache with the scanner."""
    cik = str(cik or "").strip()
    if not cik:
        return {}
    if cik.isdigit():
        cik = cik.zfill(10)
    r = sec_get(
        f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik}.json",
        cache_name=f"facts_{cik}.json",
        timeout=20,
        max_age_days=max_age_days,
    )
    if r is None or r.status_code != 200:
        return {}
    try:
        return r.json().get("facts", {}).get("us-gaap", {}) or {}
    except (ValueError, KeyError):
        # A damaged cache file must not poison every later run.
        try:
            (CACHE_DIR / f"facts_{cik}.json").unlink()
        except OSError:
            pass  # read-only deploy: the bad copy is ignored, the next run refetches
        return {}
