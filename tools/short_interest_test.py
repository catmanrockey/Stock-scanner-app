#!/usr/bin/env python3
"""Do high or low short positions predict returns?

Same method as the insider test: read the signal at a month end, measure the
return to 3, 6 and 12 months later, and subtract the average stock of the same
month. FINRA reports twice a month, so the last report in each month is used.

Usage:
    python3 tools/short_interest_test.py
"""
import importlib.util
import os
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
SI = ROOT / "data" / "short_interest.csv.gz"
REPORT = ROOT / "reports" / "short_interest_test.md"
HORIZONS = [3, 6, 12]
SPLIT = 2021   # first half of the test ends here; the second half starts in 2022

spec = importlib.util.spec_from_file_location("it", ROOT / "tools" / "insider_test.py")
it = importlib.util.module_from_spec(spec)
spec.loader.exec_module(it)


def month_end_reports() -> tuple[pd.DataFrame, int, int]:
    """One row per ticker and month, plus (raw rows, placeholder rows)."""
    d = pd.read_csv(SI, dtype={"ticker": str})
    raw_rows = len(d)
    d = d.dropna(subset=["ticker"])
    d["settlement"] = pd.to_datetime(d["settlement"], errors="coerce")
    d = d.dropna(subset=["settlement"])
    # FINRA publishes a report about eight business days after settlement. A
    # signal is only usable at the first month end after it is public, so the
    # test cannot trade on numbers it could not have seen.
    d["stamp"] = (d["settlement"] + pd.offsets.BDay(8)) + pd.offsets.MonthEnd(0)
    # FINRA writes 999.99 when a stock had no trading volume, not a real value.
    # 173,248 ticker-months carry it; left in, they take the whole top fifth of
    # "days to cover" and the signal is a list of dead names.
    placeholders = int((d["days_to_cover"] >= 999).sum())
    d.loc[d["days_to_cover"] >= 999, "days_to_cover"] = np.nan
    # Keep the latest report inside each month. groupby.last() skips NaN, so
    # it would bring back an older report when the latest one held the 999
    # placeholder. Drop duplicates after sorting the whole row instead.
    d = d.sort_values(["ticker", "stamp", "settlement"]).drop_duplicates(
        ["ticker", "stamp"], keep="last")
    return d, raw_rows, placeholders


def main() -> None:
    px = it.load_monthly_prices().loc["2017-12-31":]
    si, raw_rows, placeholders = month_end_reports()
    si = si[si["ticker"].isin(px.columns)]
    print(f"prices: {px.shape[1]} stocks; stock-months kept: {len(si)} "
          f"of {raw_rows:,} FINRA rows; {placeholders:,} held the 999.99 placeholder", flush=True)

    fwd = {k: px.shift(-k) / px - 1 for k in HORIZONS}
    bench = {k: fwd[k].mean(axis=1) for k in HORIZONS}

    wide_dtc = si.pivot_table(index="stamp", columns="ticker", values="days_to_cover")
    wide_chg = si.pivot_table(index="stamp", columns="ticker", values="change_pct")
    wide_dtc = wide_dtc.reindex(index=px.index, columns=px.columns)
    wide_chg = wide_chg.reindex(index=px.index, columns=px.columns)
    rank = wide_dtc.rank(axis=1, pct=True)

    signals = {
        "high days to cover: top fifth": rank > 0.8,
        "low days to cover: bottom fifth": rank < 0.2,
        "heavily shorted: over 5 days to cover": wide_dtc > 5,
        "short interest rose 20% or more": wide_chg >= 20,
        "short interest fell 20% or more": wide_chg <= -20,
    }

    rows = []
    for name, flag in signals.items():
        row = {"signal": name}
        for k in HORIZONS:
            excess, months = [], []
            for stamp in px.index:
                if stamp not in flag.index:
                    continue
                picks = flag.loc[stamp].fillna(False).astype(bool)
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
                continue
            arr = np.array(excess)
            row[f"{k}m"] = arr.mean() * 100
            row[f"{k}m_t"] = it.tstat(arr)
            if k == 12:
                first = [e for m, e in zip(months, excess) if m.year <= SPLIT]
                second = [e for m, e in zip(months, excess) if m.year > SPLIT]
                row["first_half"] = float(np.mean(first)) * 100 if first else np.nan
                row["second_half"] = float(np.mean(second)) * 100 if second else np.nan
                row["months"] = len(excess)
        rows.append(row)

    res = pd.DataFrame(rows)
    second_year = px.index.max().year
    lines = ["# Short interest signals", "",
             f"Run {pd.Timestamp.now():%Y-%m-%d %H:%M}.",
             f"{px.shape[1]} stocks with prices and {len(si):,} stock-months of short "
             f"interest (from {raw_rows:,} FINRA rows). Excess return is against the "
             "average of those stocks in the same month, in percentage points.", "",
             f"{placeholders:,} raw rows hold 999.99, FINRA's no-volume placeholder. They "
             "are dropped, or they take the whole top fifth of days to cover.", "",
             f"| Signal | 3 months | 6 months | 12 months | t (12m) | "
             f"2018-{str(SPLIT)[-2:]} | {SPLIT + 1}-" + str(second_year - 2000) + " | 12m months |",
             "|---|---|---|---|---|---|---|---|"]
    for _, r in res.iterrows():
        def cell(k):
            return "n/a" if pd.isna(r[f"{k}m"]) else f"{r[f'{k}m']:+.1f}%"
        t12 = "n/a" if pd.isna(r["12m_t"]) else f"{r['12m_t']:+.2f}"
        def half(v):
            return "n/a" if pd.isna(v) else f"{v:+.1f}%"
        lines.append(f"| {r['signal']} | {cell(3)} | {cell(6)} | {cell(12)} | {t12} | "
                     f"{half(r.get('first_half'))} | {half(r.get('second_half'))} | {int(r.get('months', 0))} |")
    lines += ["", "A t above 2 (or below -2) means the edge is probably not luck. The t is "
              "computed over months, not over stocks, so one busy month counts once. "
              "The signal is read at the first month end after FINRA publishes the "
              "report (settlement plus 8 business days)."]
    REPORT.write_text("\n".join(lines) + "\n")
    res.to_csv(ROOT / "reports" / "short_interest_test.csv", index=False)
    print("\n".join(lines[6:]))


def _self_check() -> bool:
    # Stamp is the first month end after settlement + 8 business days; the
    # 999 placeholder is removed before any ranking.
    raw = pd.DataFrame({
        "ticker": ["AAA", "AAA", "BBB", "BBB"],
        "settlement": ["2020-01-02", "2020-01-15", "2020-02-14", "2020-02-28"],
        "days_to_cover": [2.0, 999.0, 4.0, 999.0],
        "change_pct": [5.0, 1.0, -20.0, 0.0],
    })
    tmp = Path(tempfile.gettempdir()) / f"short_check_{os.getpid()}.csv"
    global SI
    old_si = SI
    try:
        raw.to_csv(tmp, index=False)
        SI = tmp
        out, raw_n, placeholder_n = month_end_reports()
        assert raw_n == 4 and placeholder_n == 2
        assert (out["days_to_cover"].fillna(0) < 999).all()
        # The two January AAA reports share the January stamp; the later one
        # has the placeholder, so that month must be missing, not backfilled.
        assert len(out) == 3
        aaa = out[out["ticker"] == "AAA"].iloc[0]
        assert np.isnan(aaa["days_to_cover"])
        # A settlement in late January in the next case becomes the next
        # month-end stamp after the wait, so it cannot trade unpublished data.
        late = out[out["ticker"] == "BBB"].sort_values("settlement").iloc[0]
        assert late["stamp"] > pd.Timestamp("2020-02-14")
        assert not np.isfinite(it.tstat([0.1, 0.1, 0.1]))
    finally:
        SI = old_si
        try:
            tmp.unlink()
        except OSError:
            pass
    print("short_interest_test: all hand-worked cases pass")
    return True


if __name__ == "__main__":
    import sys

    if "--check" in sys.argv:
        _self_check()
        raise SystemExit(0)
    main()
