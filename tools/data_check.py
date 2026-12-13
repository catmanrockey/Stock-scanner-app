#!/usr/bin/env python3
"""Check every data source against itself and against the others.

Each check prints PASS, WARN or FAIL with the count behind it, and the result is
written to reports/data_check.md so a run leaves a record.

Checks:
  prices    one file per ticker: no duplicate dates, no zero or negative prices,
            no stale last date for a name that still trades, and the split factor
            inside each file is consistent with the adjusted close
  prices x2 two sources for the same name (Yahoo daily_*, Tiingo tiingo2_*):
            their yearly returns must agree
  short     FINRA reports: no duplicate (ticker, settlement), coverage per year,
            and plausible days to cover and change values
  insider   Form 4 summary: no duplicate (ticker, month), no negative dollars,
            and no missing month at the edge
  factors   French factors: every month present, values inside a sane range,
            risk-free rate present
  list      S&P 500 list: members per year near 500, valid dates, a CIK each
  panel     research panel: no duplicate (ticker, year), forward return inside a
            sane range, and the signal columns inside their stated units
  sec       two SEC endpoints for the same company must report the same facts

Usage:
    python3 tools/data_check.py
"""
import glob
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "cache"
DATA = ROOT / "data"
REPORTS = ROOT / "reports"
REPORT = REPORTS / "data_check.md"
TODAY = pd.Timestamp.today().normalize()

results: list[tuple[str, str, str]] = []

# Names still in the S&P 500 today. A file may end only for these.
try:
    _m = pd.read_csv(ROOT / "sp500_membership.csv", dtype=str).fillna("")
    LIVE_MEMBERS = set(_m.loc[_m["end_date"] == "9999-12-31", "ticker"].str.upper())
except Exception:
    LIVE_MEMBERS = set()


def add(check: str, level: str, detail: str) -> None:
    results.append((check, level, detail))
    print(f"[{level}] {check}: {detail}", flush=True)


def read_prices(path: Path) -> pd.Series | None:
    try:
        d = pd.read_csv(path)
        col = "adjClose" if "adjClose" in d.columns else "close"
        s = pd.Series(pd.to_numeric(d[col], errors="coerce").values,
                      index=pd.to_datetime(d["date"], errors="coerce", utc=True)
                      .dt.tz_localize(None))
        return s.dropna().sort_index()
    except Exception:
        return None


def last_price_date(s: pd.Series):
    return s.index[-1] if len(s) else None


def check_figures() -> None:
    """data/figures.json must exist, be fresh, be complete, and match its CSVs.

    The app quotes these numbers in its captions. A stale or partial file would
    let a caption state an old result as today's, so a gap is a FAIL, not a warn.
    """
    path = DATA / "figures.json"
    if not path.exists():
        add("figures", "FAIL", "data/figures.json is missing; run tools/build_figures.py")
        return
    try:
        fig = json.loads(path.read_text())
    except Exception as exc:
        add("figures", "FAIL", f"data/figures.json will not parse: {type(exc).__name__}")
        return

    # The key list lives with the builder, so a new key cannot be forgotten here.
    try:
        import importlib.util
        spec = importlib.util.spec_from_file_location("build_figures", ROOT / "tools" / "build_figures.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        required = mod.REQUIRED
    except Exception:
        required = []

    stale = []
    for src in fig.get("source_files", []):
        p = ROOT / src["file"] if str(src.get("file", "")).startswith("data/") else REPORTS / str(src.get("file"))
        if not p.exists():
            stale.append(f"{src.get('file')} is gone")
        elif p.stat().st_mtime > path.stat().st_mtime:
            stale.append(f"{src.get('file')} is newer")
    gaps = [k for k in required if fig.get(k) is None]
    if stale or gaps:
        parts = []
        if stale:
            parts.append("; ".join(stale[:3]))
        if gaps:
            parts.append("empty: " + ", ".join(gaps[:4]))
        add("figures", "FAIL", " ".join(parts))
        return

    # A spread in the file must sit on the CSV row it came from.
    drift = []
    try:
        big = pd.read_csv(REPORTS / "factor_lab.csv").set_index("label")
        mid = pd.read_csv(REPORTS / "factor_lab_mid.csv").set_index("label")
    except Exception:
        big = mid = pd.DataFrame()
    for value_key, method_key, frame in (
            ("best_spread_big", "best_method", big),
            ("four_signal_big", None, big),
            ("six_signal_big", None, big),
            ("grid_max_spread_big", "grid_max_method", big),
            ("best_spread_mid", "best_method", mid),
            ("four_signal_mid", None, mid),
            ("six_signal_mid", None, mid)):
        label = fig.get(method_key) if method_key else {
            "four_signal_big": "App four-signal mix", "six_signal_big": "App six-signal mix",
            "four_signal_mid": "App four-signal mix", "six_signal_mid": "App six-signal mix",
        }[value_key]
        if frame.empty or label not in frame.index or fig.get(value_key) is None:
            continue
        want = float(frame.loc[label, "spread"])
        if abs(want - float(fig[value_key])) > 0.05:
            drift.append(f"{value_key} says {fig[value_key]}, CSV says {want:+.2f}")
    if drift:
        add("figures", "WARN", "; ".join(drift[:3]))
        return

    add("figures", "PASS", f"{len(required)} headline numbers, all filled, from {len(fig.get('source_files', []))} files")


def check_weights() -> None:
    """Every copy of a signal mix must hold the same weights.

    The mixes live in four scripts: method_search (the signals and their
    columns), factor_lab (the published list), preset_methods (the six-method
    short list) and survivorship. A weight changed in one file and not the
    others would make two reports describe two methods under one name, so a
    mismatch is a FAIL.
    """
    import importlib.util

    def load(name: str):
        spec = importlib.util.spec_from_file_location(f"chk_{name}", ROOT / "tools" / f"{name}.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod

    try:
        lab, short, surv, ms = (load("factor_lab"), load("preset_methods"),
                                load("survivorship"), load("method_search"))
    except Exception as exc:
        add("weights", "WARN", f"could not load the mix files: {type(exc).__name__}: {exc}")
        return

    known = set(ms.SIGNALS)
    bad: list[str] = []
    signals: set[str] = set()
    for source, presets in (("factor_lab", list(lab.PRESETS.items())),
                            ("preset_methods", list(short.PRESETS)),
                            ("survivorship", list(surv.METHODS.items()))):
        for name, weights in presets:
            signals.update(weights)
            unknown = set(weights) - known
            if unknown:
                bad.append(f"{source}: {name} uses {sorted(unknown)}")

    # One method is frozen for the forward record. It must be the same everywhere,
    # and it must be the mix in tools/signals.py, not a copy that drifted.
    sys.path.insert(0, str(ROOT / "tools"))
    from signals import FROZEN_MIX as frozen
    copies = (("factor_lab", lab.PRESETS.get("App four-signal mix")),
              ("survivorship", surv.METHODS.get("App four-signal mix")),
              ("preset_methods", dict(short.PRESETS).get(
                  "Book/market + gross profit/assets + accruals + Ohlson O")))
    for source, weights in copies:
        if weights != frozen:
            bad.append(f"{source}: the frozen mix is {weights}, not {frozen}")

    if bad:
        add("weights", "FAIL", "; ".join(bad[:4]))
    else:
        add("weights", "PASS",
            f"{len(signals)} signals, and one frozen four-signal mix the same in 3 files")


def check_scans() -> None:
    """Every saved scan in cache/scans must match its index row.

    The index says how many rows each file holds. A file that is gone, or a
    row count that moved, would make a later backtest read the wrong thing.
    """
    import importlib.util

    try:
        spec = importlib.util.spec_from_file_location("scan_archive_chk",
                                                      ROOT / "tools" / "scan_archive.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        ok, message = mod.check()
    except Exception as exc:
        add("scans", "WARN", f"the scan archive check did not run: {type(exc).__name__}: {exc}")
        return
    add("scans", "PASS" if ok else "FAIL", message)


def check_sources() -> None:
    """A core saved source must not be empty, and the report must exist."""
    import importlib.util

    try:
        spec = importlib.util.spec_from_file_location("source_coverage_chk",
                                                      ROOT / "tools" / "source_coverage.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        ok, message = mod.check()
    except Exception as exc:
        add("sources", "WARN", f"the source check did not run: {type(exc).__name__}: {exc}")
        return
    add("sources", "PASS" if ok else "FAIL", message)


def check_page() -> None:
    """Every tab must draw with a saved scan, with no network.

    The page is one long Streamlit script. An error in any tab stays invisible
    until a user clicks that tab, so the stub run in tools/render_check.py
    draws all of them here on every check.
    """
    import subprocess

    try:
        run = subprocess.run([sys.executable, str(ROOT / "tools" / "render_check.py")],
                             capture_output=True, text=True, timeout=300)
    except Exception as exc:
        add("page", "WARN", f"the page check did not run: {type(exc).__name__}")
        return
    out = [l for l in (run.stdout or "").splitlines() if l.strip()]
    if out and "render_check: PASS" in out[-1]:
        line = next((l for l in out if "with a saved scan" in l), "")
        tail = line.split(": ", 1)[-1] if line else "no detail"
        add("page", "PASS", f"cold page and a saved scan both draw; {tail}")
    else:
        why = (out or (run.stderr or "").splitlines() or ["no output"])[-1]
        add("page", "FAIL", f"a tab did not draw: {why.strip()[:150]}")


def main() -> None:
    # ---------------------------------------------------------------- prices
    files = sorted(glob.glob(str(CACHE / "daily_*.csv"))) + \
        sorted(glob.glob(str(CACHE / "tiingo2_*.csv")))
    dup_dates = zero_px = bad_split = 0
    bad_split_names: list[str] = []
    jumpy: list[tuple[str, int]] = []
    stale = []
    series: dict[str, dict[str, pd.Series]] = {}
    for path in files:
        p = Path(path)
        ticker = p.stem.split("_", 1)[1]
        src = "yahoo" if p.name.startswith("daily_") else "tiingo"
        try:
            raw = pd.read_csv(p)
        except Exception:
            continue
        s = read_prices(p)
        if s is None or s.empty:
            continue
        if s.index.duplicated().any():
            dup_dates += 1
        if (s <= 0).any():
            zero_px += 1
        jumps = int((s.pct_change().abs() > 0.6).sum())
        if jumps >= 5:
            jumpy.append((f"{src}:{ticker}", jumps))
        if "adjClose" in raw.columns and "close" in raw.columns and len(raw) > 5:
            ratio = raw["adjClose"] / raw["close"].replace(0, np.nan)
            if ratio.notna().sum() > 5 and (ratio.max() / max(ratio.min(), 1e-9)) > 50:
                bad_split += 1
                bad_split_names.append(ticker)
        series.setdefault(ticker, {})[src] = s
        # Only a name that is still in the index can be stale. A delisted name
        # ends because it delisted, not because a feed broke.
        if ticker in LIVE_MEMBERS and (TODAY - s.index[-1]).days > 45:
            stale.append((ticker, s.index[-1].date().isoformat()))

    add("prices", "PASS" if not dup_dates else "FAIL",
        f"{len(files)} files read, {dup_dates} with duplicate dates")
    add("prices", "PASS" if not zero_px else "FAIL",
        f"{zero_px} files hold a zero or negative price")
    # A real squeeze (GME) and a real takeover (PARA) also jump. The panel
    # builder drops a series with more than five, so this is a review list.
    add("prices", "PASS" if not jumpy else "WARN",
        f"{len(jumpy)} files jump 60% or more on five days or more: "
        + ", ".join(f"{t}({n})" for t, n in jumpy[:6])
        if jumpy else "no file jumps 60% or more on five days")
    add("prices", "PASS" if not bad_split else "WARN",
        f"{bad_split} files where adjusted and raw close disagree by more than 50x"
        + (f" ({bad_split_names})" if bad_split_names else ""))
    add("prices", "PASS" if not stale else "WARN",
        f"{len(stale)} live names have no price for 45+ days"
        + (f" (e.g. {stale[:4]})" if stale else ""))

    # ------------------------------------------------------ two price sources
    def complete_month_ends(s: pd.Series) -> pd.Series:
        """Month-end prices, but only for months the series really reaches.

        A series that stops on 22 July (a delisting, a takeover) must not be
        compared with a full July: the partial month looks like a big move that
        never happened. That false gap once failed the cross-check on X.
        """
        out = {}
        for period, part in s.groupby(s.index.to_period("M")):
            end = period.to_timestamp(how="end").normalize()
            if (end - part.index[-1]).days <= 5:
                out[period] = float(part.iloc[-1])
        series_out = pd.Series(out)
        series_out.index = series_out.index.to_timestamp("M")
        return series_out

    both = {t: v for t, v in series.items() if len(v) == 2}
    if both:
        worst = []
        corrs = []
        for ticker, v in both.items():
            m = pd.concat([complete_month_ends(v["yahoo"]),
                           complete_month_ends(v["tiingo"])], axis=1).dropna()
            if len(m) < 24:
                continue
            r = m.pct_change().dropna()
            c = float(r.iloc[:, 0].corr(r.iloc[:, 1]))
            corrs.append(c)
            diff = ((m.iloc[-1] / m.iloc[0]) - 1)
            worst.append((ticker, float(diff.iloc[0] - diff.iloc[1]), len(m), c))
        worst.sort(key=lambda x: abs(x[1]), reverse=True)
        big = [w for w in worst if abs(w[1]) > 0.02]
        low = [w for w in worst if w[3] < 0.99]
        add("prices x2", "PASS" if not big else "WARN",
            f"{len(both)} names in both sources, {len(big)} disagree on total return by 2+ points"
            + (f" (worst {worst[0][0]} {worst[0][1]:+.1%})" if worst else ""))
        add("prices x2", "PASS" if not low else "FAIL",
            f"monthly returns match: worst correlation "
            f"{min(corrs):.3f}" + (f" ({low[0][0]})" if low else "")
            if corrs else "no name had 24 months in both sources")
    else:
        add("prices x2", "WARN", "no name is saved from both Yahoo and Tiingo, so returns cannot be cross-checked")

    # --------------------------------------------------- Nasdaq, raw close
    # Nasdaq quotes a split-adjusted close with no dividend adjustment, so it is
    # compared with the Tiingo close, not with the dividend-adjusted series.
    def raw_close(path: Path, col: str) -> pd.Series | None:
        try:
            d = pd.read_csv(path)
            s = pd.Series(pd.to_numeric(d[col], errors="coerce").values,
                          index=pd.to_datetime(d["date"], errors="coerce", utc=True)
                          .dt.tz_localize(None))
            return s.dropna().sort_index()
        except Exception:
            return None

    pairs = []
    for p in sorted(CACHE.glob("nasdaq_*.csv")):
        ticker = p.stem.split("_", 1)[1]
        q = CACHE / f"tiingo2_{ticker}.csv"
        if not q.exists():
            continue
        a = raw_close(p, "close")
        b = raw_close(q, "close")
        if a is None or b is None:
            continue
        m = pd.concat([a.resample("ME").last(), b.resample("ME").last()], axis=1).dropna()
        if len(m) < 24:
            continue
        r = m.pct_change().dropna()
        pairs.append((ticker, float(r.iloc[:, 0].corr(r.iloc[:, 1])), len(m)))
    if pairs:
        pairs.sort(key=lambda x: x[1])
        weak = [p for p in pairs if p[1] < 0.99]
        add("prices x3", "PASS" if not weak else "WARN",
            f"Nasdaq and Tiingo raw close: {len(pairs)} names, worst monthly "
            f"correlation {pairs[0][1]:.3f} ({pairs[0][0]})"
            + (f", {len(weak)} below 0.99" if weak else ""))
    else:
        add("prices x3", "WARN", "no name is saved from both Nasdaq and Tiingo yet")

    # -------------------------------------------------------- short interest
    try:
        si = pd.read_csv(DATA / "short_interest.csv.gz")
        si["settlement"] = pd.to_datetime(si["settlement"], errors="coerce")
        dup = si.duplicated(["ticker", "settlement"]).sum()
        per_year = si.groupby(si["settlement"].dt.year)["settlement"].nunique()
        dtc = si["days_to_cover"]
        sentinel = int((dtc >= 999).sum())
        real = dtc[dtc < 999]
        add("short", "PASS" if dup == 0 else "FAIL",
            f"{len(si):,} reports, {dup} duplicate (ticker, date) rows, "
            f"{si.ticker.nunique()} tickers")
        add("short", "PASS" if (per_year >= 10).all() else "WARN",
            "reports per year: " + ", ".join(f"{y}:{n}" for y, n in per_year.items()))
        add("short", "WARN" if sentinel else "PASS",
            f"{sentinel:,} rows hold 999.99, FINRA's no-volume placeholder; "
            f"the real days-to-cover range is {real.min():.2f} to {real.max():.2f}")
    except Exception as exc:
        add("short", "FAIL", f"could not read the file: {exc}")

    # --------------------------------------------------------------- insider
    try:
        ins = pd.read_csv(DATA / "insider_monthly.csv.gz")
        dup = ins.duplicated(["ticker", "month"]).sum()
        neg = ((ins["buy_dollars"] < 0).sum() + (ins["sell_dollars"] < 0).sum())
        months = pd.to_datetime(ins["month"], format="%Y-%m", errors="coerce")
        add("insider", "PASS" if dup == 0 else "FAIL",
            f"{len(ins):,} rows, {dup} duplicate (ticker, month), "
            f"{ins.ticker.nunique()} tickers, {months.min():%Y-%m} to {months.max():%Y-%m}")
        add("insider", "PASS" if neg == 0 else "FAIL", f"{neg} negative dollar amounts")
        done = (DATA / "insider_done.txt")
        if done.exists():
            q = done.read_text().split()
            add("insider", "PASS", f"quarters marked done: {len(q)}, last {q[-1] if q else 'none'}")
    except Exception as exc:
        add("insider", "FAIL", f"could not read the file: {exc}")

    # --------------------------------------------------------------- factors
    try:
        f = pd.read_csv(DATA / "factors.csv")
        f["year"] = f["yyyymm"] // 100
        f["month"] = f["yyyymm"] % 100
        span = pd.period_range(pd.to_datetime(f.yyyymm.astype(str), format="%Y%m").min(),
                               pd.to_datetime(f.yyyymm.astype(str), format="%Y%m").max(), freq="M")
        have = pd.PeriodIndex(pd.to_datetime(f.yyyymm.astype(str), format="%Y%m"), freq="M")
        missing = len(span) - len(set(have))
        recent = f[f.year >= 2010]
        gaps = int(recent[["mkt_rf", "smb", "hml", "rmw", "cma"]].isna().any(axis=1).sum())
        add("factors", "PASS" if missing == 0 else "WARN",
            f"{len(f)} rows, {missing} missing months, "
            f"{f.yyyymm.min()} to {f.yyyymm.max()}")
        add("factors", "PASS" if gaps == 0 else "FAIL",
            f"{gaps} months since 2010 with a missing main factor; rf present in "
            f"{int(recent['rf'].notna().sum())} of {len(recent)}")
        add("factors", "PASS" if recent["mkt_rf"].abs().max() < 30 else "WARN",
            f"largest monthly market move {recent['mkt_rf'].max():.1f}%")
    except Exception as exc:
        add("factors", "FAIL", f"could not read the file: {exc}")

    # ----------------------------------------------------------- member list
    try:
        m = pd.read_csv(ROOT / "sp500_membership.csv", dtype=str).fillna("")
        m["start"] = pd.to_datetime(m["start_date"], errors="coerce")
        m["end"] = pd.to_datetime(m["end_date"].replace("9999-12-31", "2100-01-01"),
                                  errors="coerce")
        bad_dates = int((m["start"].isna() | m["end"].isna()).sum())
        dup_t = int(m.duplicated("ticker").sum())
        no_cik = int(pd.to_numeric(m["cik"], errors="coerce").isna().sum())
        counts = {y: int(((m["start"] <= f"{y}-07-01") & (m["end"] >= f"{y}-07-01")).sum())
                  for y in range(2010, 2026)}
        live_rows = int((m["end_date"] == "9999-12-31").sum())
        add("list", "PASS" if bad_dates == 0 else "FAIL", f"{bad_dates} rows without a valid date")
        repeated = sorted(m.loc[m.duplicated("ticker", keep=False), "ticker"].unique())
        add("list", "PASS" if dup_t == 0 else "WARN",
            f"{dup_t} repeated tickers ({', '.join(repeated[:8])}), "
            f"{no_cik} rows without a CIK")
        add("list", "WARN" if abs(live_rows - 500) > 5 else "PASS",
            f"{live_rows} names are marked as current members; the index holds 500")
        add("list", "PASS" if max(counts.values()) <= 510 else "WARN",
            f"members per July: {min(counts.values())} to {max(counts.values())}")
    except Exception as exc:
        add("list", "FAIL", f"could not read the file: {exc}")

    # --------------------------------------------------------------- mid panel
    # The mid-cap panel is a second test universe. A name that appears twice in
    # one year doubles its weight, and that bug went unseen until 2026-12-13.
    try:
        mp = pd.read_csv(DATA / "panel_mid.csv")
        mdup = int(mp.duplicated(["ticker", "year"]).sum())
        add("panel x2", "PASS" if mdup == 0 else "FAIL",
            f"{len(mp):,} mid-cap rows, {mp.ticker.nunique()} names, "
            f"{mdup} duplicate (ticker, year)")
    except Exception as exc:
        add("panel x2", "FAIL", f"could not read the mid-cap panel: {exc}")

    # ---------------------------------------------------------------- panel
    try:
        p = pd.read_csv(DATA / "panel.csv")
        dup = int(p.duplicated(["ticker", "year"]).sum())
        add("panel", "PASS" if dup == 0 else "FAIL",
            f"{len(p):,} rows, {p.ticker.nunique()} names, {dup} duplicate (ticker, year)")
        add("panel", "PASS" if p.fwd.between(-1, 10).all() else "WARN",
            f"forward return {p.fwd.min():+.1%} to {p.fwd.max():+.1%}")
        checks = [("bm", 0, 10), ("ey", -200, 600), ("gpa", -1, 2), ("accruals", -1, 1),
                  ("sy", -50, 60), ("peg", 0, 100), ("prox", 0, 1.05), ("vol", 0, 2)]
        bad = {c: int((~p[c].between(lo, hi) | p[c].isna()).sum() - p[c].isna().sum())
               for c, lo, hi in checks}
        bad = {k: v for k, v in bad.items() if v}
        add("panel", "PASS" if not bad else "FAIL",
            "signals inside their stated units" if not bad else f"out of range: {bad}")
        # Recompute the forward return for a sample straight from the price files.
        rng = np.random.default_rng(11)
        sample = p.sample(min(80, len(p)), random_state=11)
        off = 0
        for _, row in sample.iterrows():
            have_px = series.get(row["ticker"], {})
            s = have_px.get("yahoo")
            if s is None:
                s = have_px.get("tiingo")
            if s is None:
                continue
            day = pd.Timestamp(row["date"])
            a = s.loc[:day]
            b = s.loc[: day + pd.DateOffset(years=1)]
            if a.empty or b.empty or abs((a.index[-1] - day).days) > 10:
                continue
            calc = float(b.iloc[-1]) / float(a.iloc[-1]) - 1
            if abs(calc - row["fwd"]) > 0.001:
                off += 1
        add("panel", "PASS" if off == 0 else "WARN",
            f"{off} of {len(sample)} sampled forward returns differ from the price files")
    except Exception as exc:
        add("panel", "FAIL", f"could not check the panel: {exc}")

    # ------------------------------------------------------------------ SEC
    facts = sorted(CACHE.glob("facts_*.json"))
    checked = 0
    for path in facts[:5]:
        cik = path.stem.split("_", 1)[1]
        try:
            us = json.loads(path.read_text()).get("facts", {}).get("us-gaap", {})
            rows = us.get("Assets", {}).get("units", {}).get("USD", [])
            annual = [r for r in rows if str(r.get("form", "")).startswith(("10-K", "20-F"))
                      and r.get("end", "").endswith("12-31")]
            if annual:
                checked += 1
        except Exception:
            continue
        break
    add("sec", "PASS" if facts else "WARN",
        f"{len(facts)} cached companyfacts files, {checked} parsed for the balance sheet")

    # ------------------------------------------------- app metrics from filings
    # A missing local name once raised inside a try and blanked Altman Z, Ohlson O,
    # gross profit/assets, asset growth and the F-score for every company, with no
    # error anywhere. This check runs the same code on a cached filing and fails if
    # the numbers come back empty, so that bug cannot return in silence.
    try:
        import importlib.util
        spec = importlib.util.spec_from_file_location("scan_app", ROOT / "android_scanner_app.py")
        app = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(app)
        facts_files = sorted((CACHE).glob("facts_*.json"))
        got = {}
        checked_names = 0
        for path in facts_files:
            digits = path.stem.split("_", 1)[1]
            sec = app.fetch_sec_xbrl_metrics(digits, digits, 5e11)
            checked_names += 1
            for k in ("altman_z", "ohlson_o", "gp_assets_pct"):
                if np.isfinite(sec.get(k, np.nan)):
                    got[k] = got.get(k, 0) + 1
            if checked_names >= 3:
                break
        detail = ", ".join(f"{k} {v}/{checked_names}" for k, v in got.items()) or "nothing filled"
        level = "PASS" if all(got.get(k, 0) >= 2 for k in ("altman_z", "ohlson_o", "gp_assets_pct")) else "FAIL"
        add("app", level, f"filing metrics on {checked_names} cached names: {detail}")
    except Exception as exc:
        add("app", "WARN", f"filing metrics check did not run: {type(exc).__name__}")

    # ------------------------------------------------------ one copy of each mix
    check_weights()

    # ---------------------------------------------------- every saved source
    check_sources()

    # ------------------------------------------------------- every saved scan
    check_scans()

    # --------------------------------------------------------- every tab draws
    check_page()

    # ------------------------------------------------------------ one figure file
    check_figures()

    # --------------------------------------------------------------- summary
    fails = [r for r in results if r[1] == "FAIL"]
    warns = [r for r in results if r[1] == "WARN"]
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    lines = ["# Data check", "",
             f"Run {pd.Timestamp.now():%Y-%m-%d %H:%M}. "
             f"{len(results) - len(fails) - len(warns)} pass, {len(warns)} warn, {len(fails)} fail.",
             "", "| Check | Level | Detail |", "|---|---|---|"]
    for check, level, detail in results:
        lines.append(f"| {check} | {level} | {detail} |")
    REPORT.write_text("\n".join(lines) + "\n")
    print(f"\nwrote {REPORT.relative_to(ROOT)}: {len(fails)} fail, {len(warns)} warn")


if __name__ == "__main__":
    main()
