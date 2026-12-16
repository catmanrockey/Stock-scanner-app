#!/usr/bin/env python3
"""Cross-check our saved prices against the free S&P 500 dataset, and fill gaps.

Source: https://github.com/Johnbrick123/sp500-data (a release snapshot). It holds
daily bars for every S&P 500 member since 1968, with a price on every day, and a
published verification report. It is free and needs no key.

Two jobs:

* **Fill.** A member ticker with no price file gets one, so the panel can use it.
  An existing file is never overwritten: a source that is already quoted stays
  the one the app reads.
* **Check.** Every ticker in both places is compared day by day on the return,
  not the price level, because one series is dividend-adjusted and the other is
  not. The report says how many days agree and names the worst cases.

Usage:
    python3 tools/sp500data_check.py --fill --report
    python3 tools/sp500data_check.py --report
"""
from __future__ import annotations

import argparse
import glob
import os
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "cache"
SRC = Path(os.environ.get("SP500DATA_DIR", "/tmp/sp500data"))
REPORT = ROOT / "reports" / "price_crosscheck.md"
MEMBERSHIP = ROOT / "sp500_membership.csv"
# A daily return that differs by more than this is a real disagreement, not the
# last decimal of two rounding paths.
TOLERANCE = 0.02


def _dataset() -> pd.DataFrame | None:
    path = SRC / "prices.parquet"
    if not path.exists():
        print(f"{path} is not on disk; run the download first")
        return None
    d = pd.read_parquet(path, columns=["date", "ticker", "adj_close", "close"])
    d["ticker"] = d["ticker"].astype(str).str.upper()
    d["date"] = pd.to_datetime(d["date"]).dt.normalize()
    return d.dropna(subset=["adj_close"])


def _ours(ticker: str) -> pd.Series | None:
    """Our saved series, split-adjusted, as a daily return indexed by date."""
    for name in (f"daily_{ticker}.csv", f"tiingo2_{ticker}.csv", f"wiki_{ticker}.csv"):
        path = CACHE / name
        if not path.exists():
            continue
        try:
            d = pd.read_csv(path)
            col = "adjClose" if "adjClose" in d.columns else ("close" if "close" in d.columns else None)
            if col is None or "date" not in d.columns:
                continue
            s = pd.Series(pd.to_numeric(d[col], errors="coerce").values,
                          index=pd.to_datetime(d["date"], errors="coerce", utc=True).dt.tz_localize(None).dt.normalize())
            s = s.dropna().sort_index()
        except (OSError, ValueError):
            continue
        if len(s) < 30:
            continue
        return s
    return None


def members() -> pd.DataFrame:
    m = pd.read_csv(MEMBERSHIP, dtype=str).fillna("")
    m["t"] = m["ticker"].str.upper()
    return m


def fill(data: pd.DataFrame) -> list[str]:
    """Write a daily file for a member that has none. Returns the tickers saved."""
    m = members()
    have = {os.path.basename(p).split("_", 1)[1][:-4]
            for p in (glob.glob(str(CACHE / "daily_*.csv"))
                      + glob.glob(str(CACHE / "tiingo2_*.csv"))
                      + glob.glob(str(CACHE / "wiki_*.csv")))}
    saved = []
    for t in sorted(set(m["t"]) - have):
        part = data[data["ticker"] == t]
        if len(part) < 60:
            continue
        rows = part.sort_values("date")[["date", "adj_close"]].rename(
            columns={"date": "date", "adj_close": "adjClose"})
        rows["date"] = rows["date"].dt.strftime("%Y-%m-%d")
        tmp = CACHE / f"daily_{t}.csv.part"
        rows.to_csv(tmp, index=False)
        os.replace(tmp, CACHE / f"daily_{t}.csv")
        saved.append(t)
    return saved


def check(data: pd.DataFrame) -> tuple[list[dict], int]:
    rows = []
    for ticker, part in data.groupby("ticker"):
        mine = _ours(ticker)
        if mine is None:
            continue
        theirs = (part.set_index("date")["adj_close"].astype(float).sort_index()
                  .pct_change())
        mine_ret = mine.pct_change()
        both = pd.concat([mine_ret.rename("ours"), theirs.rename("theirs")],
                         axis=1, sort=False).dropna()
        both = both[np.isfinite(both["ours"]) & np.isfinite(both["theirs"])]
        if len(both) < 30:
            continue
        diff = (both["ours"] - both["theirs"]).abs()
        rows.append({"ticker": ticker, "days": len(both),
                     "share_off": float((diff > TOLERANCE).mean()),
                     "worst": float(diff.max()),
                     "worst_day": diff.idxmax().date().isoformat()})
    return rows, len(rows)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--fill", action="store_true", help="write a file for a missing ticker")
    ap.add_argument("--report", action="store_true", help="cross-check and write the report")
    args = ap.parse_args()
    data = _dataset()
    if data is None:
        return 1
    out = ["# Price cross-check against the free S&P 500 dataset", "",
           "Source: `github.com/Johnbrick123/sp500-data`, snapshot 2026-12. It holds",
           "daily bars for every S&P 500 member since 1968 and publishes its own",
           "verification report.", ""]
    if args.fill:
        saved = fill(data)
        out += [f"## Files filled", "",
                f"Tickers with no price file before this run: {len(saved)}.",
                "", *(f"- {t}" for t in saved), ""]
        print(f"filled {len(saved)}: {saved}")
    if args.report:
        rows, n = check(data)
        if not rows:
            out += ["No ticker could be compared: no saved file overlaps the dataset.", ""]
        else:
            df = pd.DataFrame(rows).sort_values("share_off", ascending=False)
            off = float((df["share_off"] > 0.01).mean())
            out += [f"## Days compared: {int(df['days'].sum()):,} over {n} tickers", "",
                    f"A day counts as off when the two daily returns differ by more than "
                    f"{TOLERANCE:.0%}. The price level is not compared, because one series "
                    "is dividend-adjusted and the other is not.", "",
                    f"- Tickers where more than 1% of days are off: **{int((df['share_off'] > 0.01).sum())}**",
                    f"- Share of tickers: **{off:.1%}**",
                    f"- Median share of off days across tickers: **{df['share_off'].median():.2%}**",
                    "",
                    "| Ticker | Days | Share of days off | Worst one-day gap | Day |",
                    "|---|---|---|---|---|"]
            for _, r in df.head(15).iterrows():
                out.append(f"| {r.ticker} | {r.days} | {r.share_off:.1%} | {r.worst:.1%} | {r.worst_day} |")
            out += ["", "A large one-day gap on one date is usually a split or a dividend "
                    "handled on a different day by the two sources, not a wrong price. "
                    "A high share of off days is the serious case.", ""]
            print(f"compared {n} tickers; {int((df['share_off'] > 0.01).sum())} with >1% off days")
    REPORT.parent.mkdir(exist_ok=True)
    REPORT.write_text("\n".join(out) + "\n")
    print(f"wrote {REPORT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
