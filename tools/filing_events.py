#!/usr/bin/env python3
"""Recent material SEC filings for the scan universe.

The app already reads SEC submissions one company at a time, on demand. This
module turns that into a feed: which companies had a material 8-K, or an insider
transaction, in the last N days.

It is built to be gentle with the SEC and fast for the app:
  * it reads cache/sub_<cik>.json first, and reuses the app's own
    cache/sub_sic_<cik>.json when that exists (same payload, different name);
  * it never fetches unless the caller asks, and then at most 40 requests per
    call, 0.15 s apart, with a progress line;
  * it caches only what the SEC returned, plus a sidecar date file, so an old
    entry can be refreshed without guessing its age.

Item labels: EIGHT_K_ITEMS below is a copy of the dictionary in
android_scanner_app.py (line ~2040). The app keeps it inside a Streamlit module
that runs the whole page at import time, so importing it here would start the
app; the labels are copied and must be kept in step. The same applies to the
User-Agent string, which can be overridden with SEC_USER_AGENT.

Form 4 rows say "Insider transaction". The submissions index does not carry the
transaction code (that is inside the ownership XML), so this module does not
invent one.

Usage:
    python3 tools/filing_events.py                  # cache only, 30 days
    python3 tools/filing_events.py --fetch --limit 40
"""
import argparse
import datetime
import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
CACHE = Path(os.environ.get("SCANNER_CACHE", ROOT / "cache"))
REPORT = ROOT / "reports" / "events.md"
MEMBERSHIP = ROOT / "sp500_membership.csv"

# Same string the app sends. sec.gov asks for a real contact address; set
# SEC_USER_AGENT to your own email before you run this in production.
USER_AGENT = os.environ.get("SEC_USER_AGENT", "InstitutionalStockScanner research@example.com")

# Plain words for the 8-K items worth acting on. Copied from the app so a feed
# row and an audit row say the same thing.
EIGHT_K_ITEMS = {
    "1.03": ("Bankruptcy/Receivership", "High"),
    "3.01": ("Delisting Notice", "High"),
    "4.01": ("Auditor Change", "High"),
    "4.02": ("Restatement/Non-Reliance", "High"),
    "5.02": ("Officer/Director Change", "Medium"),
    "2.06": ("Material Impairment", "Medium"),
}
FORMS = ("8-K", "8-K/A", "4", "4/A")
PAUSE = 0.15
MAX_FETCH = 40


def _cik_int(cik) -> int | None:
    try:
        return int(float(cik))
    except (TypeError, ValueError):
        return None


def cache_file(cik) -> Path | None:
    n = _cik_int(cik)
    return CACHE / f"sub_{n}.json" if n else None


def _app_cache_file(cik) -> Path | None:
    """The name android_scanner_app.py already uses, so we do not fetch twice."""
    n = _cik_int(cik)
    return CACHE / f"sub_sic_{n}.json" if n else None


def _cache_date(path: Path) -> datetime.date | None:
    side = path.with_suffix(".date")
    try:
        if side.exists():
            return datetime.date.fromisoformat(side.read_text().strip()[:10])
        return datetime.date.fromtimestamp(path.stat().st_mtime)
    except (OSError, ValueError) as exc:
        # Without a date the copy is not used. Say so: a cache file that will
        # not date itself looks exactly like a company with no filings.
        print(f"note: {path.name} has no readable date ({type(exc).__name__}); "
              "a fresh copy will be fetched", flush=True)
        return None


def _load(cik, max_age_days: int = 1) -> tuple[dict | None, str, bool]:
    """Cached submissions JSON for one company, where it came from, and its age.

    A stale saved copy is still returned, marked stale=True, so a cache-only
    read can show the saved filings instead of claiming there are none. The
    caller decides whether to refresh a stale copy from the SEC.
    """
    for path in (cache_file(cik), _app_cache_file(cik)):
        if not path or not path.exists():
            continue
        day = _cache_date(path)
        if day is None:
            continue
        stale = ((datetime.date.today() - day).days > max_age_days
                 and path == cache_file(cik))
        try:
            return (json.loads(path.read_text()),
                    ("cache" if path == cache_file(cik) else "app cache"), stale)
        except (OSError, ValueError) as exc:
            print(f"note: {path.name} will not parse ({type(exc).__name__}); "
                  "the next copy is tried", flush=True)
            continue
    return None, "none", False


def _save(cik, payload: dict) -> None:
    path = cache_file(cik)
    if path is None:
        return
    CACHE.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(payload))
    tmp.replace(path)
    path.with_suffix(".date").write_text(datetime.date.today().isoformat())


def _fetch(cik) -> dict | None:
    n = _cik_int(cik)
    if not n:
        return None
    url = f"https://data.sec.gov/submissions/CIK{n:010d}.json"
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=12) as r:
            if r.status != 200:
                return None
            payload = json.loads(r.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, ValueError) as exc:
        # The report counts this company as "no data". Name the reason, or a
        # blocked request and a company with no filings read the same.
        print(f"note: CIK {n} submissions did not download ({type(exc).__name__})", flush=True)
        return None
    _save(cik, payload)
    return payload


def recent_events(cik_map: dict, tickers, days_back: int = 30,
                  allow_fetch: bool = False, limit: int | None = None,
                  forms: tuple = FORMS) -> pd.DataFrame:
    """Material 8-K items and Form 4 filings in the last `days_back` days.

    cik_map: {ticker: cik}. Missing CIKs are counted, not guessed.
    allow_fetch: False reads the cache only. True fetches at most 40 companies,
    one request every 0.15 s.
    forms: which filings to keep. Form 4 outnumbers 8-K about twenty to one, so
    a caller that wants the red flags passes ("8-K", "8-K/A").
    """
    cutoff = (datetime.date.today() - datetime.timedelta(days=days_back)).isoformat()
    rows = []
    no_cik = 0
    from_cache = from_network = 0
    fetched = 0
    names = [str(t).upper() for t in tickers]
    if limit:
        names = names[: int(limit)]
    missing_payload = 0
    for ticker in names:
        cik = cik_map.get(ticker) or cik_map.get(ticker.upper())
        if not cik or str(cik) in ("", "nan"):
            no_cik += 1
            continue
        payload, source, stale = _load(cik)
        if (payload is None or stale) and allow_fetch and fetched < MAX_FETCH:
            fresh = _fetch(cik)
            fetched += 1
            if fetched % 10 == 0:
                print(f"  fetched {fetched} of at most {MAX_FETCH} ...")
            time.sleep(PAUSE)
            if fresh is not None:
                payload, source, stale = fresh, "network", False
        if payload is None:
            missing_payload += 1
            continue
        from_cache += int(source != "network")
        from_network += int(source == "network")

        rec = payload.get("filings", {}).get("recent", {})
        filed_forms = rec.get("form", []) or []
        dates = rec.get("filingDate", []) or []
        accs = rec.get("accessionNumber", []) or []
        docs = rec.get("primaryDocument", []) or []
        items = rec.get("items", []) or []
        for i, form in enumerate(filed_forms):
            if form not in forms:
                continue
            day = dates[i] if i < len(dates) else ""
            if day < cutoff:
                continue
            acc = (accs[i] if i < len(accs) else "").replace("-", "")
            doc = docs[i] if i < len(docs) else ""
            link = (f"https://www.sec.gov/Archives/edgar/data/{_cik_int(cik)}/{acc}/{doc}"
                    if acc and doc else "")
            if form.startswith("8-K"):
                raw = [x.strip() for x in str(items[i] if i < len(items) else "").split(",") if x.strip()]
                known = [(c, EIGHT_K_ITEMS[c]) for c in raw if c in EIGHT_K_ITEMS]
                if not known:
                    continue
                code, (label, level) = known[0]
                desc = "; ".join(f"Item {c}: {EIGHT_K_ITEMS[c][0]}" for c, _ in known)
                rows.append({"Ticker": ticker, "Date": day, "Form": form, "Item": code,
                             "Description": desc, "Level": level, "Link": link})
            else:
                rows.append({"Ticker": ticker, "Date": day, "Form": form, "Item": "",
                             "Description": "Insider transaction (Form 4)",
                             "Level": "Low", "Link": link})
    out = pd.DataFrame(rows, columns=["Ticker", "Date", "Form", "Item", "Description", "Level", "Link"])
    if len(out):
        out = out.sort_values(["Date", "Ticker"], ascending=[False, True]).reset_index(drop=True)
    out.attrs["counts"] = {
        "tickers": len(names), "no_cik": no_cik, "no_payload": missing_payload,
        "from_cache": from_cache, "from_network": from_network,
        "events": len(out), "days_back": days_back,
    }
    return out


def summary(events: pd.DataFrame | None) -> dict:
    """Counts by kind and by week. No event means zero, not a missing value."""
    if events is None:
        return {"by_kind": {}, "by_week": {}}
    counts = dict(events.attrs.get("counts", {}))
    if events.empty:
        return {**counts, "by_kind": {}, "by_week": {}}
    kind = events.assign(Kind=events["Form"].str.replace("/A", "", regex=False)
                         .map(lambda f: "8-K" if f.startswith("8-K") else "Form 4"))
    by_kind = kind["Kind"].value_counts().to_dict()
    weeks = pd.to_datetime(events["Date"], errors="coerce")
    iso = weeks.dt.isocalendar()
    keys = [f"{int(y)}-W{int(w):02d}" if pd.notna(y) else "unknown"
            for y, w in zip(iso.year, iso.week)]
    by_week = pd.Series(keys).value_counts().sort_index(ascending=False).to_dict()
    return {**counts, "by_kind": by_kind, "by_week": by_week}


def universe() -> tuple[dict, list]:
    """The live index list and its {ticker: cik} map, from the membership file."""
    try:
        m = pd.read_csv(MEMBERSHIP, dtype=str).fillna("")
    except FileNotFoundError:
        print("note: sp500_membership.csv is missing, so the feed has no universe", flush=True)
        return {}, []
    except Exception as exc:
        print(f"note: sp500_membership.csv will not read ({type(exc).__name__}), "
              "so the feed has no universe", flush=True)
        return {}, []
    live = m[m["end_date"] == "9999-12-31"]
    cik_map = {str(t).upper(): c for t, c in zip(live["ticker"], live["cik"]) if c}
    return cik_map, sorted(cik_map)


def main() -> None:
    ap = argparse.ArgumentParser(description="Recent material SEC filings for the scan universe.")
    ap.add_argument("--days", type=int, default=30)
    ap.add_argument("--fetch", action="store_true", help="allow up to 40 SEC requests")
    ap.add_argument("--limit", type=int, default=0, help="first N tickers only")
    ap.add_argument("--only-8k", action="store_true", help="hide insider Form 4 rows")
    args = ap.parse_args()

    cik_map, tickers = universe()
    keep = ("8-K", "8-K/A") if args.only_8k else FORMS
    events = recent_events(cik_map, tickers, days_back=args.days,
                           allow_fetch=args.fetch, limit=args.limit or None, forms=keep)
    s = summary(events)
    lines = ["# Recent SEC filing events", "",
             f"Run {datetime.datetime.now():%Y-%m-%d %H:%M}. Window: last {args.days} days. "
             f"Universe: {s.get('tickers', 0)} tickers"
             + (f" (first {args.limit})" if args.limit else "") + ".", ""]
    lines += ["| Measure | Value |", "|---|---|",
              f"| Tickers with no CIK | {s.get('no_cik', 0)} |",
              f"| Tickers read from cache | {s.get('from_cache', 0)} |",
              f"| Tickers fetched now | {s.get('from_network', 0)} |",
              f"| Tickers with no data | {s.get('no_payload', 0)} |",
              f"| Material events | {s.get('events', 0)} |", ""]
    if s.get("by_kind"):
        lines += ["| Kind | Events |", "|---|---|"]
        lines += [f"| {k} | {v} |" for k, v in s["by_kind"].items()]
        lines += [""]
    if events is not None and not events.empty:
        lines += ["| Date | Ticker | Form | What happened | Link |", "|---|---|---|---|---|"]
        for _, r in events.head(200).iterrows():
            link = f"[filing]({r['Link']})" if r.get("Link") else ""
            lines.append(f"| {r['Date']} | {r['Ticker']} | {r['Form']} | {r['Description']} | {link} |")
    else:
        lines += ["No material filing in the window for the tickers that had data. "
                  "That is a coverage result, not a market fact: check the cache count above."]
    lines += ["", "Only these 8-K items are treated as material: " +
              ", ".join(f"{k} {v[0]}" for k, v in EIGHT_K_ITEMS.items()) + ".",
              "Form 4 rows say only that an insider filed a transaction. The submissions "
              "index does not carry the buy or sell code, so this feed does not state one.", ""]
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text("\n".join(lines))
    print(f"events: {s.get('events', 0)} in {args.days} days from {s.get('from_cache', 0)} cached "
          f"and {s.get('from_network', 0)} fetched tickers; {s.get('no_cik', 0)} had no CIK")
    print(f"wrote {REPORT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
