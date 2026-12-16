#!/usr/bin/env python3
"""Do insider buys predict returns? Tested on the stocks we have prices for.

Signal is read at the end of a month. Return is measured from that month end
to 3, 6 or 12 months later. Every return is compared with the average of all
stocks we hold prices for, so a rising market cannot make the signal look good.

Overlapping events in the same month are first averaged into one number, so a
single busy month cannot fake a high score. The t-stat is then computed over
months, not over trades.

Usage:
    python3 tools/insider_test.py
"""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "cache"
INSIDER = ROOT / "data" / "insider_monthly.csv.gz"
REPORT = ROOT / "reports" / "insider_test.md"
HORIZONS = [3, 6, 12]
SPLIT = 2017   # first half ends here; the second half starts in 2018


def load_monthly_prices() -> pd.DataFrame:
    series = {}
    for path in sorted(CACHE.glob("daily_*.csv")) + sorted(CACHE.glob("tiingo2_*.csv")):
        ticker = path.stem.split("_", 1)[1]
        try:
            d = pd.read_csv(path)
            col = "adjClose" if "adjClose" in d.columns else "close"
            s = pd.Series(pd.to_numeric(d[col], errors="coerce").values,
                          index=pd.to_datetime(d["date"], errors="coerce", utc=True).dt.tz_localize(None))
            s = s.dropna().sort_index()
            # Same guard as the panel builder: five 60% jumps is a broken series.
            if len(s) < 250 or int((s.pct_change().abs() > 0.6).sum()) > 5:
                continue
            series.setdefault(ticker, s.resample("ME").last())
        except Exception as exc:
            # A file that will not read is one name lighter, not a market fact.
            print(f"note: {path.name} will not read as prices ({type(exc).__name__})",
                  flush=True)
            continue
    return pd.DataFrame(series)


def tstat(values) -> float:
    """Month-level t statistic; NaN when there is no spread in the sample."""
    arr = np.asarray(values, dtype=float)
    arr = arr[np.isfinite(arr)]
    if len(arr) < 2:
        return float("nan")
    sd = float(arr.std(ddof=1))
    if not np.isfinite(sd) or sd <= 1e-12 * max(1.0, abs(float(arr.mean()))):
        return float("nan")
    return float(arr.mean() / (sd / np.sqrt(len(arr))))


def signals(ins: pd.DataFrame) -> dict[str, pd.Series]:
    """Each signal is a boolean table: True means the stock is a pick that month."""
    buy = ins["buy_dollars"]
    sell = ins["sell_dollars"]
    return {
        "cluster buy: 2+ insiders": ins["n_buyers"] >= 2,
        "cluster buy and net buying": (ins["n_buyers"] >= 2) & (buy > sell),
        "big cluster buy: 2+ insiders and $250k": (ins["n_buyers"] >= 2) & (buy >= 250_000),
        "single big buy: one insider, $1m+": (ins["n_buyers"] == 1) & (buy >= 1_000_000),
        "any insider buy": ins["n_buyers"] >= 1,
        "cluster sell: 2+ insiders": ins["n_sellers"] >= 2,
    }


def table_flags(ins: pd.DataFrame, flag: pd.Series, cols, index) -> pd.DataFrame:
    out = pd.DataFrame(False, index=index, columns=cols)
    d = ins.assign(flag=flag.values).dropna(subset=["stamp"])
    d = d[d["flag"]]
    for t, stamp in zip(d["ticker"], d["stamp"]):
        if t in out.columns and stamp in out.index:
            out.at[stamp, t] = True
    return out


def main() -> None:
    px = load_monthly_prices()
    px = px.loc["2009-06-30":]
    ins = pd.read_csv(INSIDER, dtype={"ticker": str})
    # A few tickers arrived wrapped in quotes ("B"), and six rows have no
    # ticker at all. Without this, those names can never match a price file.
    ins["ticker"] = ins["ticker"].fillna("").str.strip().str.strip('"')
    ins = ins[ins["ticker"] != ""]
    # A Form 4 reaches the public up to two business days after the trade, so the
    # signal is stamped at the first month end after that filing window.
    ins["stamp"] = ((pd.to_datetime(ins["month"], format="%Y-%m", errors="coerce")
                     + pd.offsets.MonthEnd(0)) + pd.offsets.BDay(2)) + pd.offsets.MonthEnd(0)
    ins = ins.dropna(subset=["stamp"])
    print(f"prices: {px.shape[1]} stocks, {px.shape[0]} months", flush=True)
    fwd = {k: px.shift(-k) / px - 1 for k in HORIZONS}
    bench = {k: fwd[k].mean(axis=1) for k in HORIZONS}

    rows = []
    for name, flag in signals(ins).items():
        mask = table_flags(ins, flag, px.columns, px.index)
        row = {"signal": name}
        for k in HORIZONS:
            excess, months = [], []
            for stamp in px.index:
                picks = mask.loc[stamp]
                if not picks.any():
                    continue
                vals = fwd[k].loc[stamp][picks].dropna()
                if vals.empty:
                    continue
                diff = (vals - bench[k].loc[stamp]).dropna()
                if diff.empty:
                    continue
                excess.append(float(diff.mean()))
                months.append(stamp)
            if len(excess) < 12:
                row[f"{k}m"] = np.nan
                row[f"{k}m_t"] = np.nan
                row[f"{k}m_n"] = len(excess)
                continue
            arr = np.array(excess)
            row[f"{k}m"] = arr.mean() * 100
            row[f"{k}m_t"] = tstat(arr)
            row[f"{k}m_n"] = len(arr)
            if k == 12:
                pairs = list(zip(months, excess))
                first = [e for m, e in pairs if m.year <= SPLIT]
                second = [e for m, e in pairs if m.year > SPLIT]
                row["first_half"] = float(np.mean(first)) * 100 if first else np.nan
                row["second_half"] = float(np.mean(second)) * 100 if second else np.nan
        row["name_months"] = int(mask.values.sum())
        rows.append(row)

    res = pd.DataFrame(rows)
    lines = ["# Insider signals", "",
             f"Run {pd.Timestamp.now():%Y-%m-%d %H:%M} on {len(ins):,} insider rows "
             f"({ins['month'].min()} to {ins['month'].max()}).",
             f"Prices for {px.shape[1]} stocks over {px.index.min().year}-"
             f"{px.index.max().year}. Excess return is against the average of those "
             "stocks, so the market is removed.", "",
             "| Signal | Name-months | 3 months | 6 months | 12 months | t (12m) | "
             f"{px.index.min().year}-{SPLIT} | {SPLIT + 1}-{px.index.max().year} |",
             "|---|---|---|---|---|---|---|---|"]
    for _, r in res.iterrows():
        def cell(k):
            return "n/a" if pd.isna(r[f"{k}m"]) else f"{r[f'{k}m']:+.1f}%"
        t12 = "n/a" if pd.isna(r["12m_t"]) else f"{r['12m_t']:+.2f}"
        def half(v):
            return "n/a" if pd.isna(v) else f"{v:+.1f}%"
        lines.append(f"| {r['signal']} | {r['name_months']} | {cell(3)} | {cell(6)} | {cell(12)} | "
                     f"{t12} | {half(r.get('first_half'))} | {half(r.get('second_half'))} |")
    lines += ["", "A t above 2 means the edge is probably not luck. Below 2 means it could be. "
              "The t is computed over months, not over trades: overlapping picks in one "
              "month are averaged first. Name-months counts one stock in one month once, "
              "however many Form 4s it filed."]
    REPORT.write_text("\n".join(lines) + "\n")
    res.to_csv(ROOT / "reports" / "insider_test.csv", index=False)
    print("\n".join(lines[6:]))


def _self_check() -> bool:
    ins = pd.DataFrame({
        "ticker": ["AAA", "AAA", "BBB", "CCC"],
        "month": ["2020-01", "2020-02", "2020-01", "2020-02"],
        "n_buyers": [2, 0, 1, 2],
        "n_sellers": [0, 3, 0, 2],
        "buy_dollars": [300_000.0, 0.0, 1_000_000.0, 0.0],
        "sell_dollars": [0.0, 1000.0, 0.0, 0.0],
        "stamp": pd.to_datetime(["2020-01-31", "2020-02-29", "2020-01-31", "2020-02-29"]),
    })
    sig = signals(ins)
    assert list(sig["cluster buy: 2+ insiders"]) == [True, False, False, True]
    assert list(sig["cluster buy and net buying"]) == [True, False, False, False]
    assert list(sig["single big buy: one insider, $1m+"]) == [False, False, True, False]
    assert list(sig["cluster sell: 2+ insiders"]) == [False, True, False, True]
    flags = table_flags(ins, sig["cluster buy: 2+ insiders"], ["AAA", "BBB", "CCC"],
                        pd.DatetimeIndex(["2020-01-31", "2020-02-29"]))
    assert flags.loc["2020-01-31", "AAA"] and not flags.loc["2020-01-31", "BBB"]
    assert flags.loc["2020-02-29", "CCC"] and not flags.loc["2020-02-29", "AAA"]
    assert not np.isfinite(tstat([0.1, 0.1, 0.1]))
    assert abs(tstat([0.1, -0.1]) - 0.0) < 1e-12
    print("insider_test: all hand-worked cases pass")
    return True


if __name__ == "__main__":
    import sys

    if "--check" in sys.argv:
        _self_check()
        raise SystemExit(0)
    main()
