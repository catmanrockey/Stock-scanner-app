#!/usr/bin/env python3
"""Refresh the saved price rows for the names you use.

The wide screen holds a saved price for every ticker it covers. A full refresh
asks for the whole list; this tool asks only for the names in your newest saved
scan, plus MY_HOLDINGS_JSON and MY_WATCHLIST_JSON when they are set, and replaces
just those rows in data/wide_prices_summary.csv. It uses the same free Yahoo
spark endpoint as tools/prices_online.py (one request for 20 tickers, no key).

Rules:
    A ticker the endpoint does not answer keeps its old saved row.
    A close at or below zero is dropped, never saved as a price.
    The summary columns are computed by wide_screen._stats, the same function the
    wide screen uses, so the two cannot differ.

Usage:
    python3 tools/refresh_small_prices.py
    python3 tools/refresh_small_prices.py --dry-run
    python3 tools/refresh_small_prices.py --check
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import prices_online as po  # noqa: E402
import wide_screen as ws  # noqa: E402

SCANS = ROOT / "cache" / "scans"


def _env_tickers(name: str) -> set[str]:
    """Tickers in a JSON list secret (holdings or watchlist), read without keys."""
    out: set[str] = set()
    try:
        data = json.loads(os.environ.get(name, "") or "[]")
    except ValueError:
        return out
    if not isinstance(data, list):
        return out
    for row in data:
        if isinstance(row, dict) and row.get("ticker"):
            t = str(row["ticker"]).strip().upper().replace(".", "-")
            if t and t.replace("-", "").isalnum():
                out.add(t)
    return out


def wanted_tickers() -> list[str]:
    """Newest saved scan names, plus holdings and watchlist names when set."""
    names: set[str] = set()
    if SCANS.exists():
        files = sorted(SCANS.glob("*.csv.gz"), key=lambda p: p.name)
        if files:
            try:
                d = pd.read_csv(files[-1], compression="gzip",
                                keep_default_na=False, na_values=[""])
                if "Ticker" in d.columns:
                    names.update(str(t).strip().upper().replace(".", "-")
                                 for t in d["Ticker"].dropna())
            except (OSError, ValueError):
                pass
    names |= _env_tickers("MY_HOLDINGS_JSON")
    names |= _env_tickers("MY_WATCHLIST_JSON")
    return sorted(t for t in names if t)


def apply(summary: pd.DataFrame, fresh: dict[str, dict]) -> tuple[pd.DataFrame, dict]:
    """Replace the rows of the refreshed tickers and keep every other row."""
    for c in ws.SUMMARY_COLUMNS:
        if c not in summary.columns:
            summary[c] = np.nan
    summary = summary.copy()
    summary["ticker"] = summary["ticker"].astype(str).str.upper()
    good = {t: v for t, v in fresh.items()
            if v and np.isfinite(v.get("price", np.nan)) and v.get("price", 0) > 0}
    old_n = len(summary)
    summary = summary[~summary["ticker"].isin(list(good))]
    kept = len(summary)
    if good:
        new = pd.DataFrame([{"ticker": t, **v} for t, v in sorted(good.items())])
        for c in ws.SUMMARY_COLUMNS:
            if c not in new.columns:
                new[c] = np.nan
        summary = pd.concat([summary[ws.SUMMARY_COLUMNS], new[ws.SUMMARY_COLUMNS]],
                            ignore_index=True)
    summary = summary.sort_values("ticker").reset_index(drop=True)
    return summary, {"updated": len(good), "replaced_rows": old_n - kept,
                     "total": len(summary)}


def refresh(tickers: list[str] | None = None) -> dict:
    """Ask the endpoint for these tickers and write their summary rows."""
    names = list(tickers) if tickers is not None else wanted_tickers()
    got = {"asked": len(names), "answered": 0, "updated": 0, "total": 0,
           "missing": [], "written": False, "source": str(ws.WIDE_SUMMARY)}
    if not names:
        return got
    try:
        summary = pd.read_csv(ws.WIDE_SUMMARY, dtype={"ticker": str},
                              keep_default_na=False, na_values=[""])
    except (OSError, ValueError):
        summary = pd.DataFrame(columns=ws.SUMMARY_COLUMNS)
    series, failed = po.fetch(names)
    fresh: dict[str, dict] = {}
    for sym, s in series.items():
        st = ws._stats(s)
        if np.isfinite(st.get("price", np.nan)) and st["price"] > 0:
            fresh[sym.upper()] = st
    got["answered"] = len(fresh)
    got["missing"] = sorted(set(names) - set(fresh))[:12]
    out, info = apply(summary, fresh)
    got.update({"updated": info["updated"], "total": info["total"]})
    if info["updated"]:
        tmp = ws.WIDE_SUMMARY.with_name(ws.WIDE_SUMMARY.name + ".part")
        out.to_csv(tmp, index=False, columns=ws.SUMMARY_COLUMNS)
        os.replace(tmp, ws.WIDE_SUMMARY)
        ws._SUMMARY = None
        got["written"] = True
    return got


def _check() -> int:
    old = pd.DataFrame({"ticker": ["AAA", "BBB"], "as_of": ["2026-01-02", "2026-01-02"],
                        "price": [10.0, 20.0], "mom12_1": [1.0, 2.0]})
    fresh = {"AAA": {"price": 11.0, "as_of": "2026-12-14", "mom12_1": 3.0,
                     "high_52": 12.0, "low_52": 8.0, "dma_200": 10.5, "vol_3y": 25.0},
             "CCC": {"price": 5.0, "as_of": "2026-12-14", "mom12_1": np.nan,
                     "high_52": np.nan, "low_52": np.nan, "dma_200": np.nan, "vol_3y": np.nan},
             "ZERO": {"price": 0.0, "as_of": "2026-12-14", "mom12_1": np.nan,
                      "high_52": np.nan, "low_52": np.nan, "dma_200": np.nan, "vol_3y": np.nan}}
    out, info = apply(old, fresh)
    by = out.set_index("ticker")
    assert by.at["AAA", "price"] == 11.0 and by.at["AAA", "high_52"] == 12.0
    assert by.at["BBB", "price"] == 20.0 and by.at["BBB", "as_of"] == "2026-01-02"
    assert by.at["CCC", "price"] == 5.0 and "ZERO" not in by.index
    assert info["updated"] == 2 and list(out.columns) == ws.SUMMARY_COLUMNS
    # Ticker env parsing: bad JSON gives an empty set, never an error.
    os.environ["_WL_TEST"] = "[{\"ticker\": \"brk.b\", \"target\": 1}, 5]"
    assert _env_tickers("_WL_TEST") == {"BRK-B"}
    os.environ["_WL_TEST"] = "not json"
    assert _env_tickers("_WL_TEST") == set()
    del os.environ["_WL_TEST"]
    # A NaN price is not a row.
    out2, info2 = apply(old, {"AAA": {"price": np.nan, "as_of": "", "mom12_1": np.nan,
                                      "high_52": np.nan, "low_52": np.nan,
                                      "dma_200": np.nan, "vol_3y": np.nan}})
    assert out2.set_index("ticker").at["AAA", "price"] == 10.0 and info2["updated"] == 0
    print("refresh_small_prices: PASS (row replace, old rows kept, zero and NaN dropped)")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--dry-run", action="store_true", help="list the tickers only")
    ap.add_argument("--check", action="store_true", help="self-test, no network")
    ap.add_argument("--tickers", default="", help="comma-separated tickers instead of the defaults")
    ap.add_argument("--limit", type=int, default=0, help="only this many tickers")
    args = ap.parse_args()
    if args.check:
        return _check()
    names = ([t.strip().upper() for t in args.tickers.split(",") if t.strip()]
             if args.tickers else wanted_tickers())
    if args.limit:
        names = names[:args.limit]
    if args.dry_run:
        print(f"refresh_small_prices: would ask for {len(names)} ticker(s): "
              + (", ".join(names[:40]) + (" ..." if len(names) > 40 else "")))
        return 0
    got = refresh(names)
    print(f"refresh_small_prices: asked {got['asked']}, answered {got['answered']}, "
          f"updated {got['updated']} row(s), summary now {got['total']} ticker(s)"
          + ("" if got["written"] else " (nothing written)"))
    if got["missing"]:
        print("no answer for: " + ", ".join(got["missing"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
