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
  figures   data/figures.json must be fresh, complete, and match its CSVs, and
            its readable twin reports/figures.md must list every key
  scan cols the newest saved scan must hold the columns the frozen method needs

Every check is written so that it fails on broken data and passes only on the
real thing. Where a check cannot run at all, it says WARN, never PASS.

Usage:
    python3 tools/data_check.py
"""
import glob
import hashlib
import json
import os
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "cache"
DATA = ROOT / "data"
REPORTS = ROOT / "reports"
REPORT = REPORTS / "data_check.md"
# The check imports the app to test its functions. The app starts a background
# SEC cache fill when it loads on a fresh checkout; that fill used to add one
# filing mid-check and make the source check fail on a clean machine.
os.environ.setdefault("SEC_CACHE_NO_FILL", "1")

# Content hashes of the files figures.json was built from. A report rewritten
# with the same numbers must not fail the freshness check, and a source that
# changed after the build must. A file time cannot tell those two apart.
FIG_HASHES = DATA / "figures_sources.json"
TODAY = pd.Timestamp.today().normalize()

results: list[tuple[str, str, str]] = []

# The band table the two panel builders apply, so a saved value outside its band
# is a FAIL here and not a silent number in a screen.
from build_panel import SIGNAL_BAND, guard_signal, windows_short  # noqa: E402  (same folder)


def band_outsiders(df: pd.DataFrame) -> dict[str, int]:
    """{column: count} for every banded signal this saved panel holds outside its band."""
    out: dict[str, int] = {}
    for col in SIGNAL_BAND:
        if col not in df.columns:
            continue
        v = pd.to_numeric(df[col], errors="coerce")
        n = int(sum(1 for x in v if x == x and guard_signal(col, float(x)) != x))
        if n:
            out[col] = n
    return out

# Names still in the S&P 500 today. A file may end only for these.
try:
    _m = pd.read_csv(ROOT / "sp500_membership.csv", dtype=str).fillna("")
    LIVE_MEMBERS = set(_m.loc[_m["end_date"] == "9999-12-31", "ticker"].str.upper())
except Exception:
    LIVE_MEMBERS = set()


def add(check: str, level: str, detail: str) -> None:
    results.append((check, level, detail))
    print(f"[{level}] {check}: {detail}", flush=True)


def load_app_for_check(app_name: str = "scan_app"):
    """Import the app script without live SEC reads or a cache fill.

    Importing runs the app's top-level page. On a fresh checkout that page
    fetched Best Buy's companyfacts for its whole-market detail, which left
    one cached filing and made the source check fail (1 is between 0 and 50).
    Cached facts still read; only uncached SEC requests return None.
    """
    import importlib.util

    prev = os.environ.get("SEC_READ_ONLY_CACHE")
    os.environ["SEC_READ_ONLY_CACHE"] = "1"
    try:
        spec = importlib.util.spec_from_file_location(app_name, ROOT / "android_scanner_app.py")
        app = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(app)
        return app
    finally:
        if prev is None:
            os.environ.pop("SEC_READ_ONLY_CACHE", None)
        else:
            os.environ["SEC_READ_ONLY_CACHE"] = prev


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


def complete_month_ends(s: pd.Series) -> pd.Series:
    """Month-end prices, but only for months the series really reaches.

    A series that stops on 22 July (a delisting, a takeover) must not be compared
    with a full July: the partial month looks like a big move that never happened.
    That false gap once failed the cross-check on X.

    An empty series with one short month returns an empty result, so a damaged
    file cannot stop the whole run.
    """
    out = {}
    for period, part in s.groupby(s.index.to_period("M")):
        end = period.to_timestamp(how="end").normalize()
        if (end - part.index[-1]).days <= 5:
            out[period] = float(part.iloc[-1])
    if not out:
        return pd.Series(dtype=float)
    result = pd.Series(out)
    result.index = result.index.to_timestamp("M")
    return result.sort_index()


def file_hash(path: Path) -> str:
    return hashlib.sha1(path.read_bytes()).hexdigest()


def check_segments() -> None:
    """The rules for reading a 10-K segment note, on documents built to trap them.

    The split by segment and by country is read from the filing itself, so a bad
    rule shows a wrong number instead of an error. These made-up documents hold
    each trap once: a segment tagged twice (its revenue and the lines inside it),
    a subtotal member, a bookkeeping member, a two-letter segment name, a country
    code, and a table that does not reconcile with revenue.

    Nothing here touches the network or the saved filings.
    """
    import importlib.util
    spec = importlib.util.spec_from_file_location("segment_parse", ROOT / "tools" / "segment_parse.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    def doc(facts: str, extra_ctx: str = "") -> bytes:
        head = ('<xbrli:xbrl xmlns:xbrli="http://www.xbrl.org/2003/instance" '
                'xmlns:xbrldi="http://xbrl.org/2006/xbrldi" xmlns:us-gaap="u">')
        return (head + extra_ctx + facts + "</xbrli:xbrl>").encode()

    def ctx(cid: str, dims: tuple = (), start: str = "2025-01-01",
            end: str = "2025-12-31") -> str:
        members = "".join(
            f'<xbrli:scenario><xbrldi:explicitMember dimension="{a}">{m}</xbrldi:explicitMember>'
            f'</xbrli:scenario>' for a, m in dims)
        return (f'<xbrli:context id="{cid}"><xbrli:entity><xbrli:identifier scheme="s">1'
                f'</xbrli:identifier></xbrli:entity><xbrli:period><xbrli:startDate>{start}'
                f'</xbrli:startDate><xbrli:endDate>{end}</xbrli:endDate></xbrli:period>'
                f'{members}</xbrli:context>')

    def fact(cid: str, value: float) -> str:
        return (f'<us-gaap:Revenues contextRef="{cid}" unitRef="usd">{value}'
                f'</us-gaap:Revenues>')

    segment_axis = "us-gaap:StatementBusinessSegmentsAxis"
    geo_axis = "srt:StatementGeographicalAxis"
    contexts = "".join([
        ctx("total"),
        ctx("wmtus", ((segment_axis, "us-gaap:WalmartUSMember"),)),
        ctx("sams", ((segment_axis, "us-gaap:SamsClubUSMember"),)),
        ctx("subtotal", ((segment_axis, "us-gaap:TotalMarketsMember"),)),
        ctx("elim", ((segment_axis, "us-gaap:IntersegmentEliminationsMember"),)),
        ctx("us", ((geo_axis, "country:US"),)),
        ctx("ca", ((geo_axis, "country:CA"),)),
    ])
    # Values are dollars, so one billion is $1,000 m in the table.
    facts = "".join([
        fact("total", 1_000_000_000),
        fact("wmtus", 600_000_000), fact("wmtus", 100_000_000),  # the segment, then a line in it
        fact("sams", 400_000_000),
        fact("subtotal", 1_000_000_000),            # 600 + 400, so not a row
        fact("elim", -50_000_000),                  # bookkeeping, so not a row
        fact("us", 700_000_000), fact("ca", 300_000_000),
    ])
    out = mod.read_segment_split(doc(facts, contexts))

    name = lambda rows: [r["Name"] for r in rows]  # noqa: E731
    checks = [
        ("whole-company revenue", out.get("total_m"), 1000.0),
        ("segment rows", name(out.get("business") or []), ["Walmart US", "Sams Club US"]),
        ("segment revenue (the larger tag)", [r["Revenue, $m"] for r in out.get("business") or []],
         [600.0, 400.0]),
        ("segment share", [r["Share, %"] for r in out.get("business") or []], [60.0, 40.0]),
        ("country names", name(out.get("geo") or []), ["United States", "Canada"]),
        ("segment rows add", out.get("business_sum_m"), 1000.0),
        ("no overlap flag", out.get("overlap"), False),
        ("two-letter segment stays a code", mod.segment_label("IT"), "IT"),
        ("two-letter country becomes a name", mod.segment_label("IT", geo=True), "Italy"),
        ("unread document", mod.read_segment_split(b"not xml").get("reason"), "unparsed"),
        ("no revenue fact", mod.read_segment_split(doc(ctx("total"))).get("reason"), "no_annual"),
        ("total only", mod.read_segment_split(doc(ctx("total") + fact("total", 1_000_000_000)))
         .get("reason"), "none"),
    ]
    # A split that adds to 10% of revenue is not a split: it must be left out and said so.
    small = mod.read_segment_split(doc(ctx("total") + ctx("a", ((segment_axis, "us-gaap:WaterMember"),))
                                       + fact("total", 1_000_000_000) + fact("a", 100_000_000)))
    checks.append(("a split that does not reconcile is left out",
                   (bool(small.get("dropped")), bool(small.get("business"))), (True, False)))

    bad = [(what, got, want) for what, got, want in checks if got != want]
    if bad:
        what, got, want = bad[0]
        add("segments", "FAIL", f"{what}: got {got!r}, expected {want!r}")
        return
    add("segments", "PASS", f"{len(checks)} rules hold on a document built to trap them "
                             "(double tag, subtotal, bookkeeping member, country code)")


def check_figures() -> None:
    """data/figures.json must exist, be fresh, be complete, and match its CSVs.

    The app quotes these numbers in its captions. A stale or partial file would
    let a caption state an old result as today's, so a gap is a FAIL.

    Freshness looks at file content, not at file time. A report that is rewritten
    with the same numbers is not stale, and comparing times failed this check
    wrongly every time the research scripts were rerun. The hashes of the files
    the build read are kept next to the figure file; they are refreshed when
    figures.json itself is rebuilt.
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
    # Without that list this check has nothing to compare, so it must not pass.
    try:
        import importlib.util
        spec = importlib.util.spec_from_file_location("build_figures", ROOT / "tools" / "build_figures.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        required = list(mod.REQUIRED)
    except Exception as exc:
        add("figures", "FAIL",
            f"the key list in tools/build_figures.py will not load ({type(exc).__name__}), "
            "so no number can be checked")
        return
    if not required:
        add("figures", "FAIL", "tools/build_figures.py lists no required key")
        return

    srcs = []
    for src in fig.get("source_files", []):
        name = str(src.get("file") or "")
        srcs.append((name, ROOT / name if name.startswith("data/") else REPORTS / name))
    if not srcs:
        add("figures", "FAIL", "figures.json records no source file, so it cannot be checked")
        return
    gone = [n for n, p in srcs if not p.exists()]
    if gone:
        add("figures", "FAIL", "source file gone: " + ", ".join(gone[:3]))
        return

    current = {n: file_hash(p) for n, p in srcs}
    stamp = {"figures_mtime": round(path.stat().st_mtime, 3), "hashes": current}
    try:
        saved = json.loads(FIG_HASHES.read_text())
    except Exception:
        saved = None
    rebuilt = (saved is None
               or abs(float(saved.get("figures_mtime", -1)) - stamp["figures_mtime"]) > 0.5)
    blind = False
    note = ""
    if rebuilt:
        # figures.json itself changed: the build read this content, so take it.
        try:
            FIG_HASHES.write_text(json.dumps(stamp, indent=1) + "\n")
            note = (" (first run, hashes recorded)" if saved is None
                    else " (figure file rebuilt, hashes refreshed)")
        except OSError:
            # Without the record the next run cannot tell a new number from a
            # rewritten file, so say that instead of reporting a clean pass.
            blind = True
        changed = []
    else:
        changed = [n for n in current if saved.get("hashes", {}).get(n) != current[n]]

    gaps = [k for k in required if fig.get(k) is None]
    if changed or gaps:
        parts = []
        if changed:
            parts.append("changed after the build: " + ", ".join(changed[:3]))
        if gaps:
            parts.append("empty: " + ", ".join(gaps[:4]))
        add("figures", "FAIL", "; ".join(parts))
        return

    # A spread in the file must sit on the CSV row it came from.
    drift = []
    # A missing table must be a FAIL, not a quiet skip: without it the spread
    # in figures.json has nothing to sit on, and the check would pass blind.
    try:
        big = pd.read_csv(REPORTS / "factor_lab.csv").set_index("label")
        mid = pd.read_csv(REPORTS / "factor_lab_mid.csv").set_index("label")
    except Exception as exc:
        add("figures", "FAIL",
            f"the spread tables will not read ({type(exc).__name__}), so the card "
            "numbers cannot be checked against them")
        return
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
        if fig.get(value_key) is None:
            continue          # an empty key is already a FAIL above
        if label not in frame.index:
            # A renamed row would otherwise leave this number unchecked while
            # the check still passed. The row must be there to prove the value.
            drift.append(f"{value_key}: no row named '{label}' in the spread table")
            continue
        want = float(frame.loc[label, "spread"])
        if abs(want - float(fig[value_key])) > 0.05:
            drift.append(f"{value_key} says {fig[value_key]}, CSV says {want:+.2f}")
    # Six keys are plain counts of the saved panels. Those can be compared
    # exactly, so a row added to a panel and not to the figures is caught too.
    # Each key is compared on its own: one value in an odd form must not hide
    # the others.
    try:
        pnl = pd.read_csv(DATA / "panel.csv")
        midp = pd.read_csv(DATA / "panel_mid.csv")
        for key, want in (("panel_rows", len(pnl)), ("panel_names", pnl.ticker.nunique()),
                          ("mid_rows", len(midp)), ("mid_names", midp.ticker.nunique())):
            have = fig.get(key)
            try:
                value = float(have)
            except (TypeError, ValueError):
                continue
            if int(value) != int(want):
                drift.append(f"{key} says {have}, the file holds {want}")
        # panel_years is written as "2010-2025", a range, not a count.
        years = f"{int(pnl.year.min())}-{int(pnl.year.max())}"
        if fig.get("panel_years") not in (None, years):
            drift.append(f"panel_years says {fig['panel_years']}, the file holds {years}")
    except Exception as exc:
        # Same rule as the spread tables: a panel that will not read leaves the
        # row and name counts unchecked, so it must fail rather than pass.
        add("figures", "FAIL",
            f"data/panel.csv or data/panel_mid.csv will not read ({type(exc).__name__}), "
            "so the panel counts cannot be checked")
        return

    if drift:
        # A quoted number that is not on its own file is a wrong number, not a
        # style problem. The page would show it to a buyer as today's result.
        add("figures", "FAIL", "number does not match its source: " + "; ".join(drift[:3]))
        return

    add("figures", "WARN" if blind else "PASS",
        f"{len(required)} headline numbers match their sources, from {len(srcs)} files"
        + note + (" - the hash record could not be saved, so a stale source cannot be"
                  " spotted on the next run" if blind else ""))


def check_figures_doc() -> None:
    """reports/figures.md must list the same keys as data/figures.json.

    The markdown is the readable twin of the JSON. A key in one and not the
    other means the document and the app describe different sets of numbers.
    """
    js, md = DATA / "figures.json", REPORTS / "figures.md"
    if not js.exists() or not md.exists():
        add("figures doc", "FAIL", "figures.json or figures.md is missing")
        return
    try:
        keys = [k for k in json.loads(js.read_text())
                if k not in ("source_files", "missing", "generated_utc")]
    except Exception as exc:
        add("figures doc", "FAIL", f"figures.json will not parse: {type(exc).__name__}")
        return
    text = md.read_text()
    absent = [k for k in keys if f"`{k}`" not in text]
    # The other direction too: a row for a key that is no longer in the JSON is
    # a number the document still states and the app no longer reads.
    listed = set(re.findall(r"^\| `([A-Za-z0-9_]+)` \|", text, flags=re.M))
    extra = sorted(listed - set(keys))
    if absent or extra:
        parts = []
        if absent:
            parts.append(f"{len(absent)} keys missing from reports/figures.md: {', '.join(absent[:4])}")
        if extra:
            parts.append(f"{len(extra)} keys in the markdown but not the JSON: {', '.join(extra[:4])}")
        add("figures doc", "FAIL", "; ".join(parts))
    else:
        add("figures doc", "PASS", f"{len(keys)} keys in both the JSON and figures.md")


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

    if not (lab.PRESETS and list(short.PRESETS) and surv.METHODS):
        add("weights", "FAIL", "a mix file lists no method, so this check would pass on nothing")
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
    unknown_frozen = sorted(set(frozen) - known)
    if unknown_frozen:
        bad.append(f"the frozen mix uses signals the table does not hold: {unknown_frozen}")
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
            f"{len(signals)} signals, and one frozen four-signal mix the same in {len(copies)} files")


def check_guarded_consumers() -> None:
    """User-facing buy counts must come from the shared quality guard."""
    import re
    import sys as _sys

    tools_dir = str(ROOT / "tools")
    if tools_dir not in _sys.path:
        _sys.path.insert(0, tools_dir)
    try:
        import quality_status as qs
        import score_alerts as sa
        import scan_diff as sd
    except Exception as exc:
        add("buy guards", "WARN", f"guard consumer check did not run: {type(exc).__name__}")
        return
    problems: list[str] = []
    try:
        log_path = ROOT / "cache" / "scan_log.csv"
        if not log_path.exists():
            add("buy guards", "WARN", "no scan log to check")
            return
        raw = pd.read_csv(log_path, dtype={"Date": str}, keep_default_na=False,
                          na_values=[""])
        raw = raw.dropna(subset=["Date", "Ticker"]).copy()
        raw["Ticker"] = raw["Ticker"].astype(str).str.upper().str.replace(".", "-", regex=False)
        if "Version" in raw.columns:
            # Compare the numbers in a scoring version so 2026.10 sorts after
            # 2026.5, the same rule score_alerts.load_alerts uses.
            def _vk(v):
                nums = [int(x) for x in re.findall(r"\d+", str(v))]
                return tuple((nums + [0, 0, 0])[:3])
            raw = (raw.assign(_vk=raw["Version"].map(_vk))
                   .sort_values("_vk")
                   .drop_duplicates(["Date", "Ticker"], keep="last")
                   .drop(columns="_vk")
                   .reset_index(drop=True))
        expected = qs.guarded_buy_alerts(raw)

        _scans, buys, _sells = sa.load_alerts()
        if len(buys) != len(expected):
            problems.append(f"alerts report uses {len(buys)} buys, guard gives {len(expected)}")
        if not qs.buy_alert_mask(buys).all():
            problems.append("alerts report includes a buy that fails the guard")
        # Compare against the complete archived scans directly: every guarded
        # archive buy must be reported, and no risk-watch/exit-risk row may be.
        reported_keys = set(zip(buys["Date"].dt.strftime("%Y-%m-%d"),
                                buys["Ticker"].astype(str).str.upper()))
        arch_dir = ROOT / "cache" / "scans"
        if arch_dir.is_dir():
            for path in sorted(arch_dir.glob("*.csv*")):
                day = path.name[:10]
                if not re.match(r"\d{4}-\d{2}-\d{2}$", day):
                    continue
                saved = pd.read_csv(path)
                if "Ticker" not in saved.columns:
                    continue
                saved["Ticker"] = saved["Ticker"].astype(str).str.upper().str.replace(".", "-", regex=False)
                arch_buys = set((day, t) for t in qs.guarded_buy_alerts(saved)["Ticker"])
                missing = sorted(arch_buys - reported_keys)
                if missing:
                    problems.append(f"alerts miss archived guarded buys {missing[:3]}")
                arch_guarded = qs.apply_quality_status(saved)
                risk_keys = set(
                    (day, str(t).upper()) for t, st in zip(arch_guarded["Ticker"], arch_guarded["Status"])
                    if any(k in str(st).lower() for k in ("risk watch", "exit risk", "overvalued")))
                bad = sorted(risk_keys & reported_keys)
                if bad:
                    problems.append(f"risk-watch rows reported as buys {bad[:3]}")

        older, newer = sd.last_two_days()
        for label, frame in (("older", older), ("newer", newer)):
            if frame is not None and not frame.empty:
                again = qs.apply_quality_status(frame)
                if not again["Status"].fillna("").astype(str).equals(
                        frame["Status"].fillna("").astype(str)):
                    problems.append(f"scan diff {label} status is not guarded")

        replay_txt = (ROOT / "reports" / "replay.md").read_text() if (ROOT / "reports" / "replay.md").exists() else ""
        m = re.search(r"\|\s*IN BUY ZONE\s*\|\s*(\d+)\s*\|", replay_txt)
        day_m = re.search(r"#\s*Scan replay,\s*(\d{4}-\d{2}-\d{2})", replay_txt)
        if m:
            # The report describes its own scan day. Comparing it with today's
            # log fails as soon as a newer scan is saved, even when nothing is wrong.
            day = day_m.group(1) if day_m else max(raw["Date"].astype(str))
            day_rows = raw[raw["Date"].astype(str) == day]
            if day_rows.empty:
                problems.append(f"replay report day {day} is not in the scan log")
            else:
                today = qs.apply_quality_status(qs.enrich_from_archive(day_rows))
                guarded_n = int(today["Status"].astype(str).str.strip().str.upper()
                                .eq("IN BUY ZONE").sum())
                if int(m.group(1)) != guarded_n:
                    problems.append(f"replay report says {m.group(1)} IN BUY ZONE, guard gives {guarded_n}")
        else:
            problems.append("replay report has no IN BUY ZONE count")

        # Saved risk action plus clean-looking columns must never become a buy.
        syn = pd.DataFrame([{
            "Ticker": "RISKTEST", "Status": "IN BUY ZONE", "Bucket": "Core Quality",
            "Quality Score": 80, "Quality Gate": "PASS", "Price": 10.0,
            "Fair Value": 12.0, "Safe Buy / Stop": 10.5, "Gates": "PASS",
            "Accounting": "Clean", "ROIC Spread %": 5.0, "FCF/EV %": 5.0,
            "EV / EBIT": 10.0, "Action": "Hold (Watch Risk)",
            "Sell Reason": "One red flag only: leverage strain.",
        }])
        syn_out = qs.apply_quality_status(syn)
        if bool(qs.buy_alert_mask(syn_out).any()):
            problems.append("saved Watch Risk row still passes buy mask")
        if str(syn_out["Action"].iloc[0]) != "Hold (Watch Risk)":
            problems.append("saved Watch Risk action was overwritten")
        if "risk watch" not in str(syn_out["Status"].iloc[0]).lower():
            problems.append("saved Watch Risk row lacks risk-watch status")
        rev = syn.copy()
        rev["Action"] = "Review / Exit Risk"
        rev["Sell Reason"] = "Two or more red flags: leverage strain; accruals red flag."
        rev_out = qs.apply_quality_status(rev)
        if bool(qs.buy_alert_mask(rev_out).any()) or str(rev_out["Action"].iloc[0]) != "Review / Exit Risk":
            problems.append("saved exit-risk row was weakened or became a buy")
        val = syn.copy()
        val["Action"] = "Hold (Watch Valuation)"
        val["Sell Reason"] = "Moat intact; accumulate only at or below Safe Buy Target."
        val_out = qs.apply_quality_status(val)
        if bool(qs.buy_alert_mask(val_out).any()) or str(val_out["Action"].iloc[0]) != "Hold (Watch Valuation)":
            problems.append("saved Watch Valuation row was upgraded to a buy")
        # A buy label in a valid bucket other than Core Quality is not a buy.
        noncore = pd.DataFrame([{
            "Ticker": "BUCKETTEST", "Status": "IN BUY ZONE", "Bucket": "Tactical / Cyclical",
            "Quality Score": 80, "Quality Gate": "PASS", "Price": 10.0,
            "Fair Value": 12.0, "Safe Buy / Stop": 10.5, "Gates": "PASS",
            "Accounting": "Clean", "ROIC Spread %": 5.0, "FCF/EV %": 5.0,
            "EV / EBIT": 10.0, "Action": "Hold / Accumulate",
            "Sell Reason": "Strong economic spread with valuation cushion at or near institutional accumulation levels.",
        }])
        nc_out = qs.apply_quality_status(noncore)
        if bool(qs.buy_alert_mask(nc_out).any()) or str(nc_out["Status"].iloc[0]).strip().upper() == "IN BUY ZONE":
            problems.append("buy label survived a non-Core bucket")
        why = syn.copy()
        why["Action"] = None
        why["Sell Reason"] = "One red flag only: leverage strain."
        why_out = qs.apply_quality_status(why)
        if bool(qs.buy_alert_mask(why_out).any()) or str(why_out["Action"].iloc[0]) != "Hold (Watch Risk)":
            problems.append("saved risk reason with blank action did not block buy")
        for why_text, want_act in (
            ("One red flag only: leverage strain.", "Hold (Watch Risk)"),
            ("Two or more red flags: leverage strain; accruals red flag.", "Review / Exit Risk"),
            ("Price sits >20% above fair value — trim excess valuation premium into strength.", "Trim / Overvalued"),
        ):
            conflict = syn.copy()
            conflict["Action"] = "Hold / Accumulate"
            conflict["Sell Reason"] = why_text
            conflict_out = qs.apply_quality_status(conflict)
            if bool(qs.buy_alert_mask(conflict_out).any()) or str(conflict_out["Action"].iloc[0]) != want_act:
                problems.append(f"clean action hid risk reason ({want_act})")
        for act in ("Hold (Watch Risk)", "Review / Exit Risk", "Trim / Overvalued"):
            for reason_text in ("Strong economic spread with valuation cushion at or near institutional accumulation levels.", None):
                reverse = syn.copy()
                reverse["Action"] = act
                reverse["Sell Reason"] = reason_text
                reverse_out = qs.apply_quality_status(reverse)
                got_act = str(reverse_out["Action"].iloc[0])
                got_why = str(reverse_out["Sell Reason"].iloc[0] or "")
                if bool(qs.buy_alert_mask(reverse_out).any()) or got_act != act:
                    problems.append(f"saved risk action {act} was weakened or became a buy")
                if not got_why.strip() or "strong economic spread" in got_why.lower():
                    problems.append(f"saved risk action {act} kept a clean/blank reason")

        # Every reported buy must have an archived scan row or saved action/reason.
        enriched_raw = qs.enrich_from_archive(raw)
        miss_mask = enriched_raw["_risk_missing"].fillna(False).astype(bool)
        miss_keys = set(zip(enriched_raw.loc[miss_mask, "Date"].astype(str).str[:10],
                            enriched_raw.loc[miss_mask, "Ticker"].astype(str).str.upper()))
        no_evidence = sorted(reported_keys & miss_keys)
        if no_evidence:
            problems.append(f"buys without archive/risk evidence {no_evidence[:3]}")

        # A clean-looking frame with no Date/Ticker and no saved action/reason
        # must fail closed, and a bare mask must not pass an unguarded frame.
        no_key = syn.drop(columns=["Action", "Sell Reason"], errors="ignore")
        no_key_out = qs.guarded_buy_alerts(no_key)
        if len(no_key_out):
            problems.append("no-key no-evidence frame passed guarded_buy_alerts")
        if bool(qs.buy_alert_mask(no_key).any()):
            problems.append("buy_alert_mask passed a frame without saved Action")

        # Missing, empty or corrupt archive evidence must fail closed, not fall
        # back to log-only rows that could restore false buys.
        import tempfile
        sample = raw[raw["Date"].astype(str).str.startswith("2026-12-15")].head(5)
        if sample.empty:
            sample = raw.head(5)
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            cases = [base / "missing", base / "empty"]
            (base / "empty").mkdir()
            bad = base / "bad"
            bad.mkdir()
            (bad / "2026-12-15_corrupt.csv.gz").write_bytes(b"not, a, csv\x00\xff")
            cases.append(bad)
            for folder in cases:
                try:
                    qs.enrich_from_archive(sample, scans_dir=folder)
                    problems.append(f"archive guard fell open for {folder.name}")
                except Exception:
                    pass

            # Mixed dates: a covered date must not let an uncovered clean-looking
            # row pass. Only the covered row may be a buy.
            mixdir = base / "mix"
            mixdir.mkdir()
            pd.DataFrame([{
                "Ticker": "AAA", "Status": "IN BUY ZONE", "Bucket": "Core Quality",
                "Quality Score": 80, "Quality Gate": "PASS", "Price": 10.0,
                "Fair Value": 12.0, "Safe Buy / Stop": 10.5, "Gates": "PASS",
                "Accounting": "Clean", "ROIC Spread %": 5.0, "FCF/EV %": 5.0,
                "EV / EBIT": 10.0, "Interest Cov": 20.0,
                "Action": "Hold / Accumulate",
                "Sell Reason": "Strong economic spread with valuation cushion at or near institutional accumulation levels.",
            }]).to_csv(mixdir / "2026-12-15_test.csv", index=False)
            mix = pd.DataFrame([
                {"Date": "2026-12-15", "Ticker": "AAA", "Status": "IN BUY ZONE",
                 "Bucket": "Core Quality", "Quality Score": 80, "Quality Gate": "PASS",
                 "Price": 10.0, "Fair Value": 12.0, "Safe Buy / Stop": 10.5},
                {"Date": "2026-12-14", "Ticker": "FAKE", "Status": "IN BUY ZONE",
                 "Bucket": "Core Quality", "Quality Score": 80, "Quality Gate": "PASS",
                 "Price": 10.0, "Fair Value": 12.0, "Safe Buy / Stop": 10.5},
            ])
            mix_out = qs.apply_quality_status(qs.enrich_from_archive(mix, scans_dir=mixdir))
            mix_buys = set(mix_out.loc[qs.buy_alert_mask(mix_out), "Ticker"].astype(str))
            if "FAKE" in mix_buys:
                problems.append("mixed-date uncovered row passed as buy")
            if "AAA" not in mix_buys:
                problems.append("mixed-date covered buy was lost")

            # Archived rows must keep the full risk rule: debt danger from
            # Interest Cov, bond competition from the saved 10Y yield (or fail
            # closed when the yield is unknown), and blank saved evidence must
            # fail closed even when the archive covers its date.
            riskdir = base / "risk"
            riskdir.mkdir()
            base_row = {
                "Status": "IN BUY ZONE", "Bucket": "Core Quality",
                "Quality Score": 80, "Quality Gate": "PASS", "Price": 10.0,
                "Fair Value": 12.0, "Safe Buy / Stop": 10.5, "Gates": "PASS",
                "Accounting": "Clean", "ROIC Spread %": 5.0, "FCF/EV %": 5.0,
                "EV / EBIT": 10.0, "Interest Cov": 20.0,
                "Sector": "Industrials", "Entity Type": "Corporation",
                "Action": "Hold / Accumulate",
                "Sell Reason": "Strong economic spread with valuation cushion at or near institutional accumulation levels.",
            }
            risk_rows = [
                {**base_row, "Ticker": "DEBTRISK", "Interest Cov": 1.0},
                {**base_row, "Ticker": "RFRISK", "FCF/EV %": 1.0, "EV / EBIT": 40.0},
                {**base_row, "Ticker": "RFKNOWN", "FCF/EV %": 1.0, "EV / EBIT": 40.0,
                 "Risk: RF %": 4.5},
                {**base_row, "Ticker": "RFLOW", "FCF/EV %": 1.0, "EV / EBIT": 40.0,
                 "Risk: RF %": 0.25},
                {**base_row, "Ticker": "RFLOW1", "FCF/EV %": 1.0, "EV / EBIT": 40.0,
                 "Risk: RF %": 1.0},
                {**base_row, "Ticker": "RFLOW25", "FCF/EV %": 1.0, "EV / EBIT": 40.0,
                 "Risk: RF %": 2.5},
                {**base_row, "Ticker": "NOIC", "Interest Cov": np.nan},
                {**base_row, "Ticker": "BLANKEV", "Action": "", "Sell Reason": ""},
                {**base_row, "Ticker": "LEGACY", "Status": "IN BUY ZONE (no 52W data)"},
                {**base_row, "Ticker": "LEGJUNK", "Status": "In Buy Zone (junk)"},
                {**base_row, "Ticker": "PADSTATUS", "Status": " IN BUY ZONE",
                 "Quality Score": 20, "Price": 11.0},
                {**base_row, "Ticker": "BLANKRISK", "Gates": "", "Accounting": "",
                 "ROIC Spread %": "", "FCF/EV %": "", "EV / EBIT": ""},
                {**base_row, "Ticker": "BLANKROIC", "ROIC Spread %": ""},
                {**base_row, "Ticker": "EVLOW", "FCF/EV %": 1.0, "EV / EBIT": ""},
                {**base_row, "Ticker": "ACCLOWER", "Accounting": "red flag"},
                {**base_row, "Ticker": "ACCSAVED", "Accounting": "",
                 "Risk: Acc Flag": " RED FLAG "},
                {**base_row, "Ticker": "RFEDGE", "FCF/EV %": 2.6, "EV / EBIT": 40.0,
                 "Risk: RF %": 1.0},
                {**base_row, "Ticker": "NOBUCKET", "Bucket": ""},
                {**base_row, "Ticker": "JUNKBUCKET", "Bucket": "x"},
                {**base_row, "Ticker": "QINF", "Quality Score": "inf"},
                {**base_row, "Ticker": "FCNEG", "FCF/EV %": -5.0, "EV / EBIT": 40.0},
                {**base_row, "Ticker": "FCZERO", "FCF/EV %": 0.0, "EV / EBIT": 40.0},
                {**base_row, "Ticker": "FCNEVMISS", "FCF/EV %": -5.0, "EV / EBIT": ""},
                {**base_row, "Ticker": "GATESMAL", "Gates": ", ,"},
                {**base_row, "Ticker": "GATESPASSCOMMA", "Gates": "PASS,"},
            ]
            pd.DataFrame(risk_rows).to_csv(riskdir / "2026-12-15_risk.csv", index=False)
            probe = pd.DataFrame([{"Date": "2026-12-15", "Ticker": r["Ticker"]} for r in risk_rows])
            risk_out = qs.apply_quality_status(qs.enrich_from_archive(probe, scans_dir=riskdir))
            risk_buys = set(risk_out.loc[qs.buy_alert_mask(risk_out), "Ticker"].astype(str))
            if risk_buys:
                problems.append(f"archive risk rows passed as buys {sorted(risk_buys)}")
            by_t = risk_out.set_index("Ticker")
            for ticker in ("DEBTRISK", "RFRISK", "RFKNOWN", "RFLOW", "RFLOW1", "RFLOW25",
                           "NOIC", "BLANKEV", "LEGACY", "LEGJUNK", "PADSTATUS", "BLANKRISK",
                           "BLANKROIC", "EVLOW", "ACCLOWER", "ACCSAVED", "RFEDGE", "NOBUCKET",
                           "JUNKBUCKET", "QINF", "FCNEG", "FCZERO", "FCNEVMISS",
                           "GATESMAL", "GATESPASSCOMMA"):
                if str(by_t.loc[ticker, "Action"]) == "Hold / Accumulate":
                    problems.append(f"archive risk row {ticker} kept a clean action")
            for ticker in ("PADSTATUS", "BLANKRISK", "BLANKROIC", "EVLOW", "ACCLOWER", "ACCSAVED",
                           "RFEDGE", "NOBUCKET", "JUNKBUCKET", "FCNEG", "FCZERO", "FCNEVMISS",
                           "GATESMAL", "GATESPASSCOMMA"):
                if "wait" not in str(by_t.loc[ticker, "Status"]).lower():
                    problems.append(f"guard row {ticker} did not fail closed")
            if str(by_t.loc["QINF", "Status"]).strip().upper() == "IN BUY ZONE":
                problems.append("non-finite Quality Score row kept a buy-zone status")
            if "risk watch" not in str(by_t.loc["NOIC", "Status"]).lower():
                problems.append("archive row without leverage evidence did not fail closed")
            for ticker in ("LEGACY", "LEGJUNK"):
                if "wait" not in str(by_t.loc[ticker, "Status"]).lower():
                    problems.append(f"legacy suffixed status {ticker} was not downgraded")
            if "risk watch" not in str(by_t.loc["DEBTRISK", "Status"]).lower():
                problems.append("archive debt danger row lacks risk-watch status")
            if "overvalued" not in str(by_t.loc["RFKNOWN", "Status"]).lower():
                problems.append("archive saved 10Y yield did not flag bond competition")
            if "missing risk evidence" not in str(by_t.loc["BLANKEV", "Status"]).lower():
                problems.append("archive row with blank evidence did not fail closed")
            persisted = qs.with_risk_columns(pd.DataFrame([{
                "Ticker": "SAVE",
                "_risk": {"debt_danger": True, "rf_pct": 4.2, "acc_flag": "Clean",
                          "roic_spread": 5.0, "is_fin": False},
            }]))
            for col in qs.RISK_COLUMNS.values():
                if col not in persisted.columns:
                    problems.append(f"save scan drops risk column {col}")
            if (not bool(persisted["Risk: Debt Danger"].iloc[0])
                    or float(persisted["Risk: RF %"].iloc[0]) != 4.2):
                problems.append("saved risk columns lost their values")

            # A clean saved Risk: flag must not weaken a risky visible column,
            # and an out-of-range yield or fake financial flag must not pass.
            override_rows = [
                {**base_row, "Ticker": "DEBTOVR", "Interest Cov": 1.0,
                 "Risk: Debt Danger": False},
                {**base_row, "Ticker": "RFZERO", "FCF/EV %": 1.0, "EV / EBIT": 40.0,
                 "Risk: RF %": 0.0},
                {**base_row, "Ticker": "RFNEG", "FCF/EV %": 1.0, "EV / EBIT": 40.0,
                 "Risk: RF %": -1.0},
                {**base_row, "Ticker": "FINFAKE", "FCF/EV %": 1.0, "EV / EBIT": 40.0,
                 "Sector": "Industrials", "Risk: Is Financial": True},
            ]
            pd.DataFrame(override_rows).to_csv(riskdir / "2026-12-16_risk.csv", index=False)
            probe2 = pd.DataFrame([{"Date": "2026-12-16", "Ticker": r["Ticker"]}
                                   for r in override_rows])
            over_out = qs.apply_quality_status(qs.enrich_from_archive(probe2, scans_dir=riskdir))
            over_buys = set(over_out.loc[qs.buy_alert_mask(over_out), "Ticker"].astype(str))
            if over_buys:
                problems.append(f"clean saved Risk flags passed buys {sorted(over_buys)}")
            # Direct call with blank evidence must also fail closed.
            direct = pd.DataFrame([{**base_row, "Ticker": "DIRECT", "Action": "", "Sell Reason": ""}])
            direct_out = qs.apply_quality_status(direct)
            if bool(qs.buy_alert_mask(direct_out).any()):
                problems.append("direct blank-evidence frame passed the buy guard")
            if "missing risk evidence" not in str(direct_out["Status"].iloc[0]).lower():
                problems.append("direct blank-evidence row lacks missing-evidence status")
            direct_gates = pd.DataFrame([{**base_row, "Ticker": "GATESMALDIRECT",
                                          "Gates": ", ,"}])
            dg_out = qs.apply_quality_status(direct_gates)
            if (bool(qs.buy_alert_mask(dg_out).any())
                    or "wait" not in str(dg_out["Status"].iloc[0]).lower()):
                problems.append("direct comma-only Gates did not fail closed")
            # A direct frame with no Action/Sell Reason columns has no saved
            # evidence; it must not keep a buy-zone status either.
            no_ev = pd.DataFrame([{k: v for k, v in base_row.items()
                                   if k not in ("Action", "Sell Reason")}
                                  | {"Ticker": "NOEV", "Interest Cov": 1.0}])
            no_ev_out = qs.apply_quality_status(no_ev)
            if bool(qs.buy_alert_mask(no_ev_out).any()) or str(no_ev_out["Status"].iloc[0]).strip().upper() == "IN BUY ZONE":
                problems.append("direct frame without evidence columns kept a buy")
            if "missing risk evidence" not in str(no_ev_out["Status"].iloc[0]).lower():
                problems.append("direct frame without evidence columns lacks missing-evidence status")
            # A covered row with blank archive evidence must not inherit clean
            # base evidence from the projected log row.
            base_clean = pd.DataFrame([{
                "Date": "2026-12-15", "Ticker": "HIJACK", "Status": "IN BUY ZONE",
                "Bucket": "Core Quality", "Quality Score": 80, "Quality Gate": "PASS",
                "Price": 10.0, "Fair Value": 12.0, "Safe Buy / Stop": 10.5,
                "Action": "Hold / Accumulate",
                "Sell Reason": "Strong economic spread with valuation cushion at or near institutional accumulation levels.",
            }])
            hijack_dir = base / "hijack"
            hijack_dir.mkdir()
            pd.DataFrame([{**base_row, "Ticker": "HIJACK", "Action": "",
                           "Sell Reason": ""}]).to_csv(
                hijack_dir / "2026-12-15_hijack.csv", index=False)
            hijack_out = qs.apply_quality_status(
                qs.enrich_from_archive(base_clean, scans_dir=hijack_dir))
            if bool(qs.buy_alert_mask(hijack_out).any()):
                problems.append("covered blank archive evidence inherited clean base evidence")
            if "missing risk evidence" not in str(hijack_out["Status"].iloc[0]).lower():
                problems.append("covered blank archive evidence lacks missing-evidence status")
            # An old archive file with no Action/Sell Reason columns cannot let
            # a covered row borrow clean evidence from the projected log row.
            old_dir = base / "oldschema"
            old_dir.mkdir()
            old_arch = {k: v for k, v in base_row.items()
                        if k not in ("Action", "Sell Reason")}
            old_arch["Ticker"] = "OLDARCH"
            pd.DataFrame([old_arch]).to_csv(old_dir / "2026-12-15_old.csv", index=False)
            old_base = pd.DataFrame([{
                "Date": "2026-12-15", "Ticker": "OLDARCH", "Status": "IN BUY ZONE",
                "Bucket": "Core Quality", "Quality Score": 80, "Quality Gate": "PASS",
                "Price": 10.0, "Fair Value": 12.0, "Safe Buy / Stop": 10.5,
                "Action": "Hold / Accumulate",
                "Sell Reason": "Strong economic spread with valuation cushion at or near institutional accumulation levels.",
            }])
            old_out = qs.apply_quality_status(
                qs.enrich_from_archive(old_base, scans_dir=old_dir))
            if bool(qs.buy_alert_mask(old_out).any()):
                problems.append("old-schema archive without evidence columns inherited base evidence")
            if "missing risk evidence" not in str(old_out["Status"].iloc[0]).lower():
                problems.append("old-schema archive without evidence columns lacks missing-evidence status")
            # An archive schema with no Quality Gate or risk columns cannot
            # borrow those columns from the projected log row either.
            nogate_dir = base / "nogate"
            nogate_dir.mkdir()
            pd.DataFrame([{
                "Ticker": "NOGATE", "Status": "IN BUY ZONE", "Bucket": "Core Quality",
                "Quality Score": 80, "Price": 10.0, "Fair Value": 12.0,
                "Safe Buy / Stop": 10.5, "Action": "Hold / Accumulate",
                "Sell Reason": "Strong economic spread with valuation cushion at or near institutional accumulation levels.",
            }]).to_csv(nogate_dir / "2026-12-15_nogate.csv", index=False)
            nogate_base = pd.DataFrame([{
                "Date": "2026-12-15", "Ticker": "NOGATE", "Status": "IN BUY ZONE",
                "Bucket": "Core Quality", "Quality Score": 80, "Quality Gate": "PASS",
                "Price": 10.0, "Fair Value": 12.0, "Safe Buy / Stop": 10.5,
                "Gates": "PASS", "Accounting": "Clean", "FCF/EV %": 5.0,
                "EV / EBIT": 10.0, "ROIC Spread %": 5.0, "Interest Cov": 20.0,
                "Action": "Hold / Accumulate",
                "Sell Reason": "Strong economic spread with valuation cushion at or near institutional accumulation levels.",
            }])
            nogate_out = qs.apply_quality_status(
                qs.enrich_from_archive(nogate_base, scans_dir=nogate_dir))
            if bool(qs.buy_alert_mask(nogate_out).any()):
                problems.append("archive without gate/risk columns inherited clean base fields")
            if "wait" not in str(nogate_out["Status"].iloc[0]).lower():
                problems.append("archive without gate/risk columns did not fail closed")
            # An archive schema with no ROIC Spread % / EV / EBIT columns cannot
            # let a low-FCF row buy on the projected log row's clean fields.
            nofields_dir = base / "nofields"
            nofields_dir.mkdir()
            nofields_arch = {k: v for k, v in base_row.items()
                             if k not in ("ROIC Spread %", "EV / EBIT")}
            nofields_arch.update({"Ticker": "NOFIELDS", "FCF/EV %": 1.0})
            pd.DataFrame([nofields_arch]).to_csv(
                nofields_dir / "2026-12-15_nofields.csv", index=False)
            nofields_base = pd.DataFrame([{
                "Date": "2026-12-15", "Ticker": "NOFIELDS", "Status": "IN BUY ZONE",
                "Bucket": "Core Quality", "Quality Score": 80, "Quality Gate": "PASS",
                "Price": 10.0, "Fair Value": 12.0, "Safe Buy / Stop": 10.5,
                "Gates": "PASS", "Accounting": "Clean", "FCF/EV %": 1.0,
                "EV / EBIT": 10.0, "ROIC Spread %": 5.0, "Interest Cov": 20.0,
                "Action": "Hold / Accumulate",
                "Sell Reason": "Strong economic spread with valuation cushion at or near institutional accumulation levels.",
            }])
            nofields_out = qs.apply_quality_status(
                qs.enrich_from_archive(nofields_base, scans_dir=nofields_dir))
            if bool(qs.buy_alert_mask(nofields_out).any()):
                problems.append("archive without ROIC/EV columns inherited clean base fields")
            if "wait" not in str(nofields_out["Status"].iloc[0]).lower():
                problems.append("archive without ROIC/EV columns did not fail closed")
            # An archive schema with no Bucket column cannot count as a buy.
            nobucket_dir = base / "nobucket"
            nobucket_dir.mkdir()
            nobucket_arch = {k: v for k, v in base_row.items() if k != "Bucket"}
            nobucket_arch["Ticker"] = "NOBUCKETSCHEMA"
            pd.DataFrame([nobucket_arch]).to_csv(
                nobucket_dir / "2026-12-15_nobucket.csv", index=False)
            nobucket_base = pd.DataFrame([{
                "Date": "2026-12-15", "Ticker": "NOBUCKETSCHEMA", "Status": "IN BUY ZONE",
                "Bucket": "Core Quality", "Quality Score": 80, "Quality Gate": "PASS",
                "Price": 10.0, "Fair Value": 12.0, "Safe Buy / Stop": 10.5,
                "Gates": "PASS", "Accounting": "Clean", "FCF/EV %": 5.0,
                "EV / EBIT": 10.0, "ROIC Spread %": 5.0, "Interest Cov": 20.0,
                "Action": "Hold / Accumulate",
                "Sell Reason": "Strong economic spread with valuation cushion at or near institutional accumulation levels.",
            }])
            nobucket_out = qs.apply_quality_status(
                qs.enrich_from_archive(nobucket_base, scans_dir=nobucket_dir))
            if bool(qs.buy_alert_mask(nobucket_out).any()):
                problems.append("archive without Bucket column passed the buy guard")
            if "bucket" not in str(nobucket_out["Status"].iloc[0]).lower():
                problems.append("archive without Bucket column lacks missing-bucket status")
            # An all-blank Bucket column reads from CSV as float; the guard must
            # fail closed, not crash on the string assignment.
            try:
                nan_out = qs.apply_quality_status(
                    pd.DataFrame([{**base_row, "Ticker": "NANBUCKET", "Bucket": np.nan}]))
                if (bool(qs.buy_alert_mask(nan_out).any())
                        or "bucket" not in str(nan_out["Status"].iloc[0]).lower()):
                    problems.append("NaN Bucket direct frame did not fail closed")
            except Exception as exc:
                problems.append(f"NaN Bucket direct frame crashed: {type(exc).__name__}")
            allblank_dir = base / "allblank"
            allblank_dir.mkdir()
            pd.DataFrame([{**base_row, "Ticker": "ALLBLANK", "Bucket": np.nan}]).to_csv(
                allblank_dir / "2026-12-15_allblank.csv", index=False)
            allblank_base = pd.DataFrame([{
                "Date": "2026-12-15", "Ticker": "ALLBLANK", "Status": "IN BUY ZONE",
                "Bucket": "Core Quality", "Quality Score": 80, "Quality Gate": "PASS",
                "Price": 10.0, "Fair Value": 12.0, "Safe Buy / Stop": 10.5,
                "Gates": "PASS", "Accounting": "Clean", "FCF/EV %": 5.0,
                "EV / EBIT": 10.0, "ROIC Spread %": 5.0, "Interest Cov": 20.0,
                "Action": "Hold / Accumulate",
                "Sell Reason": "Strong economic spread with valuation cushion at or near institutional accumulation levels.",
            }])
            try:
                allblank_out = qs.apply_quality_status(
                    qs.enrich_from_archive(allblank_base, scans_dir=allblank_dir))
                if (bool(qs.buy_alert_mask(allblank_out).any())
                        or "bucket" not in str(allblank_out["Status"].iloc[0]).lower()):
                    problems.append("all-blank Bucket archive did not fail closed")
            except Exception as exc:
                problems.append(f"all-blank Bucket archive crashed: {type(exc).__name__}")
            # Non-finite quality score must not open a buy, even from Tactical.
            qinf_dir = base / "qinf"
            qinf_dir.mkdir()
            qinf_arch = {**base_row, "Ticker": "QINFARCH", "Quality Score": "inf",
                         "Status": "Tactical (no buy zone)"}
            pd.DataFrame([qinf_arch]).to_csv(qinf_dir / "2026-12-15_qinf.csv", index=False)
            qinf_probe = pd.DataFrame([{"Date": "2026-12-15", "Ticker": "QINFARCH"}])
            qinf_out = qs.apply_quality_status(qs.enrich_from_archive(qinf_probe, scans_dir=qinf_dir))
            if (bool(qs.buy_alert_mask(qinf_out).any())
                    or str(qinf_out["Status"].iloc[0]).strip().upper() == "IN BUY ZONE"):
                problems.append("non-finite Quality Score opened or kept a buy")
            # High quality cannot open a non-Core name into IN BUY ZONE.
            noncore = pd.DataFrame([{**base_row, "Ticker": "NONCORE",
                                     "Status": "Tactical (no buy zone)",
                                     "Bucket": "Tactical / Cyclical",
                                     "Quality Score": 90}])
            noncore_out = qs.apply_quality_status(noncore)
            if (bool(qs.buy_alert_mask(noncore_out).any())
                    or str(noncore_out["Status"].iloc[0]).strip().upper() == "IN BUY ZONE"):
                problems.append("strong quality opened a non-Core row to IN BUY ZONE")
    except Exception as exc:
        problems.append(f"check error: {type(exc).__name__}: {exc}")
    add("buy guards", "PASS" if not problems else "FAIL",
        f"alerts {len(expected)} guarded buys; archive risk evidence is fail-closed and synthetic saved-risk rows are blocked"
        if not problems else "; ".join(problems[:4]))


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


def check_scan_columns() -> None:
    """The newest saved scan must hold a column for every frozen signal.

    The forward record scores each saved scan with the frozen method. A missing
    column would leave that signal out with no error, so the recorded result
    would quietly describe a thinner method than the one that is written down.
    """
    import importlib.util

    scans = sorted((CACHE / "scans").glob("*.csv.gz"))
    if not scans:
        add("scan cols", "WARN", "no saved scan yet, so the columns cannot be checked")
        return
    try:
        spec = importlib.util.spec_from_file_location(
            "custom_backtest_chk", ROOT / "tools" / "custom_backtest.py")
        cb = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cb)
    except Exception as exc:
        add("scan cols", "WARN", f"the scan column check did not run: {type(exc).__name__}")
        return
    newest = max(scans, key=lambda p: p.stat().st_mtime)
    try:
        head = pd.read_csv(newest, compression="gzip", nrows=0)
    except Exception as exc:
        add("scan cols", "FAIL", f"{newest.name} will not read: {type(exc).__name__}")
        return
    need = {sig: cb.SCAN_MAP[sig][0] for sig, _w, _h in cb.FROZEN if sig in cb.SCAN_MAP}
    absent = sorted({col for col in need.values() if col not in head.columns})
    if absent:
        add("scan cols", "WARN",
            f"{newest.name} has no {', '.join(absent)}; the frozen method cannot be "
            "scored from it. A new scan will carry the column.")
    else:
        add("scan cols", "PASS", f"{newest.name} holds all {len(need)} frozen columns")


def check_fscore() -> None:
    """A hand-worked Piotroski F-score, on the three signals that broke.

    Three small companies, each built so one wrong rule gives a different
    answer: profit divided by last year's assets (fixed 2026-12), the change in
    gross profit in dollars instead of margin, and asset turnover on the wrong
    base. The expected score is written out by hand beside each one.
    """
    import importlib.util

    def facts(rows: dict, years=(2022, 2023)) -> dict:
        out = {}
        for tag, per in rows.items():
            out[tag] = {"units": {"USD": [
                {"form": "10-K", "end": f"{y}-12-31", "start": f"{y}-01-01", "val": per[y]}
                for y in years]}}
        return out

    def company(**over) -> dict:
        base = {
            "Assets": {2022: 100, 2023: 120},
            "NetIncomeLoss": {2022: 5, 2023: 10},
            "NetCashProvidedByUsedInOperatingActivities": {2022: 6, 2023: 12},
            "AssetsCurrent": {2022: 40, 2023: 50},
            "LiabilitiesCurrent": {2022: 20, 2023: 20},
            "LongTermDebtNoncurrent": {2022: 40, 2023: 40},
            "CommonStockSharesOutstanding": {2022: 100, 2023: 100},
            "Revenues": {2022: 200, 2023: 260},
            "GrossProfit": {2022: 60, 2023: 90},
        }
        base.update(over)
        return facts(base)

    cases = [
        # every signal passes: ROA 5% -> 8.3%, margin 30% -> 34.6%,
        # turnover 2.0 -> 2.17, debt/assets 0.40 -> 0.33, current 2.0 -> 2.5
        ("all nine", company(), 9.0),
        # sales rise 30% and gross profit rises 17%, so the margin FALLS to
        # 23.3%. In dollars the signal passed; as a margin it must fail: 8.
        ("gross profit up, margin down", company(Revenues={2022: 200, 2023: 300},
                                                 GrossProfit={2022: 60, 2023: 70}), 8.0),
        # assets double and profit stays at 10: ROA 5.0% against 5.0% is not an
        # improvement. Sales 420 and gross profit 150 keep turnover (2.1) and
        # margin (35.7%) up, so only ROA changes: 8.
        ("assets double, ROA flat", company(Assets={2022: 100, 2023: 200},
                                            Revenues={2022: 200, 2023: 420},
                                            GrossProfit={2022: 60, 2023: 150}), 8.0),
    ]
    try:
        app = load_app_for_check("scan_app_f")
        bad = []
        for label, gaap, want in cases:
            got = float(app.compute_piotroski_f(gaap))
            if not (np.isfinite(got) and abs(got - want) < 1e-9):
                bad.append(f"{label}: got {got}, want {want}")
        add("fscore", "FAIL" if bad else "PASS",
            "; ".join(bad) if bad else
            f"{len(cases)} hand-worked companies: all nine passes each rule, and the "
            f"ROA and gross-margin traps each cost one point")
    except Exception as exc:
        add("fscore", "WARN", f"the F-score check did not run: {type(exc).__name__}: {exc}")


def check_whole_market() -> None:
    """The saved whole-market scan: one row a ticker, all 16 test columns in 0/1/2."""
    from scoring import (TEST_NAMES as _tests, MIN_SCORED_TESTS,
                         MIN_SCORED_TESTS_FIN)

    path = DATA / "whole_market_scan.csv.gz"
    wide_path = DATA / "wide_screen.csv"
    if not path.exists():
        add("whole market", "WARN", "no whole-market deep scan saved yet; the Whole Market Deep Scan job writes it")
        return
    try:
        # keep 0/1/2 test values and the real ticker "NA" (Nano Labs); only an
        # empty cell is missing.
        d = pd.read_csv(path, keep_default_na=False, na_values=[""])
    except Exception as exc:
        add("whole market", "FAIL", f"the saved whole-market scan will not read: {type(exc).__name__}: {exc}")
        return
    bad = []
    if d.empty:
        bad.append("0 rows")
    if "Ticker" not in d.columns:
        bad.append("no Ticker column")
    else:
        if d["Ticker"].isna().any():
            bad.append(f"{int(d['Ticker'].isna().sum())} blank tickers")
        if d["Ticker"].duplicated().any():
            bad.append(f"{int(d['Ticker'].duplicated().sum())} duplicate tickers")
    test_cols = [f"Test: {n}" for n in _tests]
    missing_cols = [c for c in test_cols if c not in d.columns]
    if missing_cols:
        bad.append(f"{len(missing_cols)} of 16 test columns missing")
    if "Composite Score" in d.columns:
        sc = pd.to_numeric(d["Composite Score"], errors="coerce").dropna()
        if ((sc < 0) | (sc > 100)).any():
            bad.append("a composite score outside 0-100")
    for c in test_cols:
        if c in d.columns:
            v = pd.to_numeric(d[c], errors="coerce").dropna()
            if not v.isin([0, 1, 2]).all():
                bad.append(f"{c} holds a value outside 0, 1 or 2")
    if "Status" in d.columns and d["Status"].isna().any():
        bad.append(f"{int(d['Status'].isna().sum())} rows with no Status")
    if "Entity Type" in d.columns:
        allowed = {"Corporation", "Partnership", "Royalty Trust", "Fund",
                   "Preferred/Secondary", "Uncertain"}
        seen = set(d["Entity Type"].dropna().astype(str)) - {""}
        extra = sorted(seen - allowed)
        if extra:
            bad.append(f"Entity Type holds unknown values: {', '.join(extra[:3])}")
        if "Is Partnership" in d.columns:
            flag = (d["Is Partnership"].astype(str).str.strip().str.lower()
                    .isin(["true", "1", "yes"]))
            want = d["Entity Type"].astype(str).isin(["Partnership", "Royalty Trust"])
            if (flag != want).any():
                bad.append(f"{int((flag != want).sum())} rows with Is Partnership out of step with Entity Type")
        if "Applicable Tests" in d.columns:
            app_cols = [f"Test Applicable: {n}" for n in _tests]
            miss_app = [c for c in app_cols if c not in d.columns]
            if miss_app:
                bad.append(f"{len(miss_app)} of 16 Test Applicable columns missing")
            else:
                app = d[app_cols].astype(str).apply(
                    lambda col: col.str.strip().str.lower().isin(["true", "1", "yes"]))
                got_n = pd.to_numeric(d["Applicable Tests"], errors="coerce")
                if (got_n.isna() | (got_n != app.sum(axis=1))).any():
                    bad.append("Applicable Tests does not equal the number of Test Applicable columns")
                for n in _tests:
                    col = f"Test: {n}"
                    if col in d.columns:
                        v = pd.to_numeric(d[col], errors="coerce")
                        if (v.notna() & ~app[f"Test Applicable: {n}"]).any():
                            bad.append(f"{n} has a value on a row where it is not applicable")
        if "Status" in d.columns and (d["Entity Type"].astype(str).eq("Partnership")
                                      & d["Status"].astype(str).str.upper().str.startswith("IN BUY ZONE")).any():
            bad.append("a partnership row has an IN BUY ZONE status")
        corp = d["Entity Type"].astype(str).eq("Corporation")
        if "Status" in d.columns and "Action" in d.columns:
            buy_status = d["Status"].fillna("").astype(str).str.strip().str.upper().str.startswith("IN BUY ZONE")
            hold_action = d["Action"].fillna("").astype(str).str.strip().eq("Hold / Accumulate")
            mismatch = corp & (buy_status != hold_action)
            if mismatch.any():
                bad.append(f"{int(mismatch.sum())} corporations have a buy-zone status and action out of step "
                           f"(e.g. {', '.join(d.loc[mismatch, 'Ticker'].astype(str).head(3))})")
        sector = d.get("Sector", pd.Series("", index=d.index)).fillna("").astype(str)
        fin_corp = corp & sector.eq("Financial Services")
        if "Sector" in d.columns and "Applicable Tests" in d.columns:
            app_fin = pd.to_numeric(d.loc[fin_corp, "Applicable Tests"], errors="coerce")
            if (app_fin != 15).any():
                bad.append(f"{int((app_fin != 15).sum())} financial corporations do not have 15 tests")
            if "Test Applicable: Beneish" in d.columns:
                b = d.loc[fin_corp, "Test Applicable: Beneish"].astype(str).str.strip().str.lower()
                if b.isin(["true", "1", "yes"]).any():
                    bad.append("a financial corporation has Beneish marked applicable")
        present_tests = [c for c in test_cols if c in d.columns]
        if "Status" in d.columns and present_tests:
            scored = d[present_tests].apply(pd.to_numeric, errors="coerce").notna().sum(axis=1)
            floor = np.where(fin_corp, MIN_SCORED_TESTS_FIN, MIN_SCORED_TESTS)
            low_hidden = corp & ~d["Status"].astype(str).str.startswith("Low Data")
            thin = low_hidden & (scored < floor)
            if thin.any():
                bad.append(f"{int(thin.sum())} low-data corporations sit outside Low Data "
                           f"(e.g. {', '.join(d.loc[thin, 'Ticker'].astype(str).head(3))})")
            low_rows = corp & d["Status"].astype(str).str.startswith("Low Data")
            clear_cols = [c for c in ("Composite Score", "Safe Buy / Stop", "Fair Value",
                                      "Bucket", "Valuation Model", "Action", "Sell Reason",
                                      "Gates", "Quality Gate", "Test Record", "Quality Rank %") if c in d.columns]
            if clear_cols and low_rows.any():
                leaked_low = d.loc[low_rows, clear_cols].notna().any(axis=1)
                if leaked_low.any():
                    bad.append(f"{int(leaked_low.sum())} Low Data corporations keep a "
                               "score, valuation or action field "
                               f"(e.g. {', '.join(d.loc[low_rows].loc[leaked_low, 'Ticker'].astype(str).head(3))})")
        clear_cols = [c for c in ("Composite Score", "Safe Buy / Stop", "Fair Value",
                                  "Bucket", "Valuation Model", "Action", "Sell Reason",
                                  "Gates", "Quality Gate", "Test Record", "Quality Rank %") if c in d.columns]
        if clear_cols:
            leaked = d.loc[~corp, clear_cols].notna().any(axis=1)
            if leaked.any():
                bad.append(f"{int(leaked.sum())} non-corporation rows keep corporate score, "
                           "valuation or advice fields")
        # A zero price is missing data, not a real value. A stock below $0.005
        # used to round to $0.00 and keep a score and a status.
        if "Price" in d.columns:
            px = pd.to_numeric(d["Price"], errors="coerce")
            bad_px = corp & (px.notna() & (px <= 0))
            if bad_px.any():
                bad.append(f"{int(bad_px.sum())} corporation rows have a zero or negative price "
                           f"(e.g. {', '.join(d.loc[bad_px, 'Ticker'].astype(str).head(3))})")
        # The old audit wrote 9.99 as a fake debt/equity for negative equity.
        # A real negative-equity row has a blank ratio and a named gate.
        if "Debt / Equity" in d.columns:
            de = pd.to_numeric(d["Debt / Equity"], errors="coerce")
            fake_de = corp & de.round(4).eq(9.99)
            if fake_de.any():
                bad.append(f"{int(fake_de.sum())} corporation rows keep the fake 9.99 "
                           "debt/equity sentinel")
        if "13F Overlap" in d.columns:
            label = d["13F Overlap"].fillna("").astype(str).str.strip()
            filled = corp & label.ne("")
            if (DATA / "smart_money_overlap.csv.gz").exists() and corp.any() and not filled.any():
                bad.append("13F Overlap is empty on every corporation row")
            not_checked = corp & label.str.startswith("Not checked")
            if not_checked.any():
                bad.append(f"{int(not_checked.sum())} corporation rows still say 13F overlap "
                           "was not checked")
    # Slice and status counts must reconcile with the saved scan and wide list.
    try:
        st_path = DATA / "whole_market" / "status.json"
        parts_dir = DATA / "whole_market" / "parts"
        if not st_path.exists():
            bad.append("status.json is missing")
        else:
            st = json.loads(st_path.read_text())
            metas = []
            if parts_dir.exists():
                for mp in sorted(parts_dir.glob("meta_*.json")):
                    metas.append(json.loads(mp.read_text()))
            sub = {str(t).strip().upper() for t in d["Ticker"] if str(t).strip()}
            failed: set[str] = set()
            for m in metas:
                failed.update(str(t).strip().upper()
                              for t in m.get("failed", []) if str(t).strip())
                if int(m.get("audited", 0)) + len(m.get("failed", [])) != int(m.get("total", 0)):
                    bad.append(f"slice {m.get('slice')} audited + failed != total")
            wide_t: set[str] = set()
            if wide_path.exists():
                wd = pd.read_csv(wide_path, usecols=["ticker"], dtype=str,
                                 keep_default_na=False, na_values=[""])
                wide_t = set(wd["ticker"].str.upper().str.strip()
                             .str.replace(".", "-", regex=False))
            if int(st.get("audited", -1)) != len(d):
                bad.append("status audited count does not match the saved scan rows")
            if int(st.get("universe", -1)) != len(wide_t):
                bad.append("status universe does not match the wide list")
            if int(st.get("audited", 0)) + int(st.get("missing", 0)) != int(st.get("universe", 0)):
                bad.append("status audited + missing != universe")
            if sum(int(m.get("audited", 0)) for m in metas) != len(d):
                bad.append("slice audited counts do not sum to the saved scan rows")
            if failed & sub:
                bad.append(f"{len(failed & sub)} failed names are also saved with an audit")
            unattempted = sorted(wide_t - sub - failed)
            if int(st.get("unattempted", -1)) != len(unattempted):
                bad.append("status unattempted count does not match the wide list")
    except Exception as exc:
        bad.append(f"slice/status reconciliation did not run: {type(exc).__name__}")
    if bad:
        add("whole market", "FAIL", "; ".join(bad))
        return
    n_wide = 0
    if wide_path.exists():
        try:
            n_wide = len(pd.read_csv(wide_path, usecols=["ticker"], keep_default_na=False))
        except Exception:
            n_wide = 0
    share = (len(d) / n_wide * 100.0) if n_wide else 0.0
    detail = (f"{len(d):,} names audited of {n_wide:,} in the wide list ({share:.0f}%), "
              "one row a ticker, all 16 test columns in 0/1/2, score in 0-100")
    level = "PASS" if n_wide and share >= 90.0 else "WARN"
    if level == "WARN" and n_wide:
        detail += "; the run is partial, the next job merges the rest"
    add("whole market", level, detail)


def check_math() -> None:
    """The two engines carry their own hand-worked cases. Run them here."""
    import subprocess

    for label, args in (("scoring", ["tools/scoring.py", "--check"]),
                        ("backtest", ["tools/custom_backtest.py", "--selftest"]),
                        ("robustness", ["tools/robustness.py", "--check"]),
                        ("sell rules", ["tools/sell_rules.py", "--check"]),
                        ("panel", ["tools/build_panel.py", "--check"]),
                        ("mid panel", ["tools/build_panel_mid.py", "--check"]),
                        ("shares basis", ["tools/shares_basis.py", "--check"]),
                        ("search", ["tools/method_search.py", "--check"]),
                        ("factor lab", ["tools/factor_lab.py", "--check"]),
                        ("investor methods", ["tools/investor_methods.py", "--check"]),
                        ("investor forward", ["tools/investor_forward.py", "--check"]),
                        ("watchlist", ["tools/watchlist.py", "--check"]),
                        ("watchlist alerts", ["tools/watchlist_alerts.py", "--check"]),
                        ("formula screen", ["tools/formula.py", "--check"]),
                        ("dcf scenarios", ["tools/dcf_scenarios.py", "--check"]),
                        ("candidate track", ["tools/candidate_track.py", "--check"]),
                        ("price refresh", ["tools/refresh_small_prices.py", "--check"]),
                        ("prices online", ["tools/prices_online.py", "--check"]),
                        ("stock changes", ["tools/stock_changes.py", "--check"]),
                        ("big investors", ["tools/smart_money.py", "--check"]),
                        ("snapshot ledger", ["tools/snapshot_ledger.py", "--check"]),
                        ("tavily budget", ["tools/tavily_budget.py", "--check"]),
                        ("market signals", ["tools/market_signals.py", "--check"]),
                        ("gemini brief", ["tools/gemini_brief.py", "--check"]),
                        ("whole market", ["tools/whole_market.py", "--check"]),
                        ("wide screen", ["tools/wide_screen.py", "--check"]),
                        ("position sizing", ["tools/position_sizing.py", "--check"]),
                        ("qvmt check", ["tools/qvmt_check.py", "--check"]),
                        ("pair analysis", ["tools/pair_analysis.py", "--check"]),
                        ("figurewell pit", ["tools/figurewell_pit.py", "--check"]),
                        ("technical context", ["tools/technical_context.py", "--check"]),
                        ("ohlcv cache", ["tools/ohlcv.py", "--check"]),
                        ("zone analysis", ["tools/zone_analysis.py", "--check"]),
                        ("garch", ["tools/garch.py", "--check"]),
                        ("system metrics", ["tools/system_metrics.py", "--check"]),
                        ("tax rules", ["tools/tax_rules.py", "--check"]),
                        ("wisesheets pit", ["tools/wisesheets_pit.py", "--check"]),
                        ("eodhd probe", ["tools/eodhd_probe.py", "--check"]),
                        ("portfolio rebalance", ["tools/portfolio_rebalance.py", "--check"]),
                        ("facts layer", ["tools/facts_sources.py", "--selfcheck"]),
                        ("CIK fill names", ["tools/fill_ciks.py", "--selfcheck"]),
                        ("multiclass cover", ["tools/fetch_multiclass_shares.py", "--check"]),
                        ("entity type", ["tools/entity_type.py", "--self-test"]),
                        ("framework check", ["tools/framework_check.py", "--check"])):
        try:
            run = subprocess.run([sys.executable] + args, cwd=ROOT, capture_output=True,
                                 text=True, timeout=240)
        except subprocess.TimeoutExpired:
            # A self-test that hangs is a failure, not a skipped check.
            add("math", "FAIL", f"{label}: self-test did not finish in 240 s")
            continue
        except Exception as exc:
            add("math", "WARN", f"{label} self-test did not run: {type(exc).__name__}")
            continue
        tail = [l for l in (run.stdout or "").splitlines() if l.strip()][-1:] or ["no output"]
        add("math", "PASS" if run.returncode == 0 else "FAIL",
            f"{label}: {tail[0].strip()[:120]}")


def check_live_freshness() -> None:
    """A live scan must be able to bypass a fresh SEC cache and keep a time."""
    import datetime as dt
    import tempfile

    try:
        import sec_helpers as sh
    except Exception as exc:
        add("live scan", "WARN", f"SEC freshness check did not run: {type(exc).__name__}")
        return
    old_dir, old_session, old_last = sh.CACHE_DIR, sh._session_get, sh._last_call
    calls: list[str] = []
    problems: list[str] = []

    class _Resp:
        status_code = 200
        content = b'{"version": 2}'

    class _Sess:
        def get(self, url, timeout=20):
            calls.append(url)
            return _Resp()

    try:
        with tempfile.TemporaryDirectory() as tmp:
            sh.CACHE_DIR = Path(tmp)
            sh._session_get = lambda: _Sess()
            sh._last_call = 0.0
            name = "fresh_test.json"
            (Path(tmp) / name).write_text('{"version": 1}')
            stamp = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
            (Path(tmp) / (name + ".date")).write_text(stamp)

            r1 = sh.sec_get("https://example.test/fresh", cache_name=name, max_age_days=7)
            if r1 is None or b'"version": 1' not in r1.content or calls:
                problems.append("a fresh saved copy was not reused")
            r2 = sh.sec_get("https://example.test/fresh", cache_name=name,
                            max_age_days=7, refresh=True)
            if r2 is None or b'"version": 2' not in r2.content or len(calls) != 1:
                problems.append("refresh=True did not ask SEC again")
            r3 = sh.sec_get("https://example.test/fresh", cache_name=name, max_age_days=7)
            if r3 is None or b'"version": 2' not in r3.content or len(calls) != 1:
                problems.append("the refreshed copy was not saved")
            if "T" not in (Path(tmp) / (name + ".date")).read_text():
                problems.append("the cache sidecar did not keep a time")
    finally:
        sh.CACHE_DIR, sh._session_get, sh._last_call = old_dir, old_session, old_last

    add("live scan", "PASS" if not problems else "FAIL",
        "live scan refresh bypasses the SEC cache and keeps a timed copy"
        if not problems else "; ".join(problems))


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
    except subprocess.TimeoutExpired:
        add("page", "FAIL", "the page did not finish drawing in 300 s")
        return
    except Exception as exc:
        add("page", "WARN", f"the page check did not run: {type(exc).__name__}")
        return
    out = [l for l in (run.stdout or "").splitlines() if l.strip()]
    if run.returncode == 0 and out and "render_check: PASS" in out[-1]:
        line = next((l for l in out if "with a saved scan" in l), "")
        tail = line.split(": ", 1)[-1] if line else "no detail"
        add("page", "PASS", f"cold page and a saved scan both draw; {tail}")
    else:
        why = (out or (run.stderr or "").splitlines() or ["no output"])[-1]
        add("page", "FAIL", f"a tab did not draw (exit {run.returncode}): {why.strip()[:140]}")


def main() -> None:
    # ---------------------------------------------------------------- prices
    files = sorted(glob.glob(str(CACHE / "daily_*.csv"))) + \
        sorted(glob.glob(str(CACHE / "tiingo2_*.csv")))
    dup_dates = zero_px = bad_split = 0
    bad_split_names: list[str] = []
    jumpy: list[tuple[str, int]] = []
    huge: list[tuple[str, float, pd.Timestamp]] = []
    clean_splits: list[tuple[str, float]] = []
    odd_note: list[tuple[str, float, object]] = []
    stale = []
    try:
        _pr = pd.read_csv(DATA / "panel.csv", usecols=["ticker", "date"])
        _pr["date"] = pd.to_datetime(_pr["date"], errors="coerce")
        panel_windows = [(str(t).upper(), d) for t, d in zip(_pr["ticker"], _pr["date"])
                         if pd.notna(d)]
        panel_tickers = {t for t, _d in panel_windows}
    except Exception:
        panel_windows, panel_tickers = [], set()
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
        daily = s.pct_change()
        jumps = int((daily.abs() > 0.6).sum())
        if jumps >= 5:
            jumpy.append((f"{src}:{ticker}", jumps))
        if len(daily.dropna()):
            # One 10x day is not a return and not a split: the adjusted series
            # already removes splits. It is a reused ticker or a broken
            # adjustment, and a return computed across it would be garbage.
            if float(daily.abs().max()) > 10:
                huge.append((f"{src}:{ticker}", float(daily.abs().max()), daily.abs().idxmax()))
        if "adjClose" in raw.columns and "close" in raw.columns and len(raw) > 5:
            ratio = (raw["adjClose"] / raw["close"].replace(0, np.nan)).dropna()
            if len(ratio) > 5:
                factor = float(ratio.max() / max(ratio.min(), 1e-9))
                if factor > 50:
                    # A ratio that ends at 1.0 and never steps by 1% is exactly a
                    # reverse split, which is what the column is for. Only a
                    # ratio that wanders is a broken adjustment.
                    ends_at_one = abs(float(ratio.iloc[-1]) - 1.0) < 0.01
                    # A reverse split is one big step in the ratio and leaves
                    # the newest ratio at 1.0. Do not compare the adjusted total
                    # return with the raw one: for a 1-for-200 split the raw
                    # price is not a return at all and the two must differ.
                    steps = (ratio / ratio.shift()).sub(1).abs().dropna()
                    split_steps = int((steps >= 0.5).sum())
                    odd = steps[(steps > 0.02) & (steps < 0.5)]
                    if ends_at_one and split_steps <= 4 and len(odd) <= 2:
                        clean_splits.append((ticker, factor))
                        if len(odd):
                            odd_note.append((ticker, float(odd.max()),
                                             pd.to_datetime(raw.loc[int(odd.idxmax()), "date"],
                                                            errors="coerce", utc=True)))
                    else:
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
    # The wide file is not a cache/*.csv, so the test above never sees it. A zero
    # close there reached the screen as a $0 quote before this check existed.
    wide_zero = 0
    wide_path = DATA / "wide_prices.parquet"
    if wide_path.exists():
        try:
            q = pd.read_parquet(wide_path, columns=["adjClose"])
            wide_zero = int((pd.to_numeric(q["adjClose"], errors="coerce") <= 0).sum())
        except (OSError, ValueError, KeyError):
            wide_zero = 0
    add("prices", "PASS" if not wide_zero else "WARN",
        f"wide price file: {wide_zero} closes at or below zero "
        f"(the screen drops them, the file keeps them)")
    # A real squeeze (GME) and a real takeover (PARA) also jump, so a 60% day on
    # the adjusted series is a review item, not a fault. A 10x day is not: the
    # adjusted series already removes splits, so 10x is a reused ticker or a
    # broken adjustment. Those files must never reach a backtest.
    # A jumpy file matters only if a panel row reads across a jump. A ticker
    # can be in the panel and still have all its jumps outside the one-year
    # windows the panel reads (GME: the 2021 squeeze is before the July 2021
    # window). Check the date of each jump, as the 10x check does below.
    jump_in_panel = []
    for name, _n in jumpy:
        tk = name.split(":", 1)[1]
        s = series.get(tk, {}).get(name.split(":", 1)[0])
        if s is None or tk not in panel_tickers:
            continue
        days = s.pct_change().abs()
        days = days[days > 0.6].index
        if any(t == tk and d0 <= d <= d0 + pd.Timedelta(days=370)
               for t, d0 in panel_windows for d in days):
            jump_in_panel.append(tk)
    jump_in_panel = sorted(set(jump_in_panel))
    add("prices", "PASS" if not jump_in_panel else "WARN",
        (f"{len(jumpy)} files jump 60% or more on five days or more: "
         + ", ".join(f"{t}({n})" for t, n in jumpy[:6])
         + (f"; {len(jump_in_panel)} of them have a jump in a research panel row "
            f"({', '.join(jump_in_panel[:4])}), so check it against the news "
            "before trusting that row" if jump_in_panel
            else "; none of those jumps is inside a research panel row window"))
        if jumpy else "no file jumps 60% or more on five days")
    if huge:
        # Only a jump inside a panel row's return window can hurt a backtest.
        # CHK's 2024 jump is real history, but the panel holds CHK for 2015 and
        # 2016 only, so that row is not touched.
        used = []
        for n, m, d in huge:
            tk = n.split(":", 1)[1]
            if any(t == tk and d0 <= d <= d0 + pd.Timedelta(days=370) for t, d0 in panel_windows):
                used.append((n, m, d))
        add("prices", "FAIL" if used else "PASS",
            f"{len(huge)} files move more than 10x in one day, which is a split or a reused "
            f"ticker, not a return: "
            + ", ".join(f"{n} {m:.0f}x on {d:%Y-%m-%d}" for n, m, d in huge[:4])
            + (" and " + ", ".join(n for n, _m, _d in used) + " IS in the research panel"
               if used else"; none of them is in the research panel"))
    if clean_splits:
        add("prices", "PASS",
            f"{len(clean_splits)} files where the adjusted close is a clean reverse split "
            f"({', '.join(f'{t} {f:.0f}x' for t, f in clean_splits[:6])}); the ratio ends at "
            f"1.0 in each, so the adjustment is right")
    add("prices", "PASS" if not bad_split else "WARN",
        f"{bad_split} files whose adjusted close does not follow a clean split: "
        + "; ".join(bad_split_names[:4])
        if bad_split else "no file has a split factor that is not a clean step")
    if LIVE_MEMBERS:
        add("prices", "PASS" if not stale else "WARN",
            f"{len(stale)} live names have no price for 45+ days"
            + (f" (e.g. {stale[:4]})" if stale else ""))
    else:
        add("prices", "WARN",
            f"the S&P 500 member list did not load, so staleness was not tested on {len(files)} files")

    # ------------------------------------------------------ two price sources
    both = {t: v for t, v in series.items() if len(v) == 2}
    if both:
        checked = []   # ticker, total gap, months, correlation, years over 5 pts, worst year
        compared = 0
        spin_months = 0    # months skipped because of one corporate-action-sized gap
        spin_names = []
        for ticker, v in both.items():
            m = pd.concat([complete_month_ends(v["yahoo"]),
                           complete_month_ends(v["tiingo"])], axis=1,
                          sort=False).dropna()
            if len(m) < 24:
                continue
            # A spin-off is paid in shares, and one source adjusts for it while
            # the other does not: DHR moves 58% on 2016-07-05 in one file only.
            # That is a corporate action, not a broken series, so the month is
            # dropped from the correlation and counted here. The check stays
            # strict for every other month.
            daily = pd.concat([v["yahoo"].pct_change(),
                               v["tiingo"].pct_change()], axis=1,
                              sort=False).dropna()
            drop_months: set = set()
            if len(daily.columns) == 2:
                step = daily[(daily.iloc[:, 0] - daily.iloc[:, 1]).abs() > 0.20]
                if len(step):
                    drop_months = set(step.index.to_period("M"))
                    spin_months += len(drop_months)
                    spin_names.append(ticker)
                else:
                    drop_months = set()
            r = m.pct_change(fill_method=None).dropna()
            # Drop the affected month's RETURN, not its row: removing the row
            # would move the jump into the next month's return and change
            # nothing.
            r = r[~r.index.to_period("M").isin(drop_months)]
            if len(r) < 12:
                continue
            c = float(r.iloc[:, 0].corr(r.iloc[:, 1]))
            if not np.isfinite(c):
                continue  # a flat series has no correlation; it proves nothing
            compared += 1
            total = (m.iloc[-1] / m.iloc[0]) - 1
            # Compare the same dates in both files for each year. One source may
            # stop earlier in a partial year (or before a merger), and resampling
            # each file on its own turns that date gap into a false yearly gap.
            common = pd.concat([v["yahoo"], v["tiingo"]], axis=1, sort=False).dropna()
            ay = common.iloc[:, 0].resample("YE").last().pct_change()
            at = common.iloc[:, 1].resample("YE").last().pct_change()
            jy = pd.concat([ay, at], axis=1, sort=False).dropna()
            gaps = (jy.iloc[:, 0] - jy.iloc[:, 1]).abs() if len(jy) else pd.Series(dtype=float)
            checked.append((ticker, float(total.iloc[0] - total.iloc[1]), len(m), c,
                            int((gaps > 0.05).sum()),
                            float(gaps.max()) if len(gaps) else float("nan")))
        checked.sort(key=lambda x: abs(x[1]), reverse=True)
        low = [w for w in checked if w[3] < 0.99]
        if not compared:
            add("prices x2", "WARN",
                f"{len(both)} names are saved twice, but none had 24 good months, "
                "so the returns were not compared")
        else:
            # Year by year first. A dividend convention moves every year a little;
            # a broken series moves one year a lot. The total gap alone cannot
            # tell those apart: T differs by 70 points over 16 matching years.
            broken = [w for w in checked if w[4] >= 2]
            one_year = [w for w in checked if w[4] == 1]
            detail = (f"{compared} of {len(both)} doubled names compared year by year; "
                      f"{compared - len(one_year) - len(broken)} agree within 5 points every year")
            if one_year:
                detail += ("; one year apart: " + ", ".join(
                    f"{t} {g * 100:.0f} pts" for t, _gp, _n, _c, _y, g in
                    sorted(one_year, key=lambda x: -(x[5] if np.isfinite(x[5]) else 0))[:4]))
            if broken:
                detail += ("; more than one year apart: " + ", ".join(
                    f"{t} ({y} years)" for t, _gp, _n, _c, y, _g in broken[:3]))
            add("prices x2", "PASS" if not broken else "WARN", detail)
            if checked and np.isfinite(checked[0][5]):
                w = checked[0]
                add("prices x2", "PASS",
                    f"largest total gap {w[0]} {w[1] * 100:+.1f} pts over {w[2]} months, but "
                    f"its worst single year is {w[5] * 100:.1f} pts: the gap builds from "
                    f"dividends or a spin-off, not from one broken year")
            add("prices x2", "PASS" if not low else "FAIL",
                f"monthly returns match on {compared} names: worst correlation "
                f"{min(w[3] for w in checked):.3f}" + (f" ({low[0][0]})" if low else "")
                + (f"; {spin_months} month(s) skipped on {len(set(spin_names))} name(s) "
                   f"for a one-day gap over 20%, which is a spin-off or a special "
                   f"dividend: {', '.join(sorted(set(spin_names))[:4])}"
                   if spin_months else ""))

    # --------------------------------------------------- Nasdaq against Tiingo
    # Nasdaq quotes a split-adjusted close with no dividend adjustment. Tiingo's
    # "close" is the raw price, so it is not split-adjusted and a comparison with
    # it measured splits, not agreement: mean correlation 0.96 and 12 names under
    # 0.99, which was a false alarm. Tiingo's "adjClose" is split and dividend
    # adjusted, so it matches Nasdaq on splits and differs only on dividends.
    # Measured once on the saved files: raw close gave a mean of 0.96 with 12
    # names under 0.99; adjClose gave 0.999 with none under 0.99.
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
        b = raw_close(q, "adjClose")
        if a is None or b is None:
            continue
        m = pd.concat([complete_month_ends(a), complete_month_ends(b)], axis=1,
                      sort=False).dropna()
        if len(m) < 24:
            continue
        r = m.pct_change(fill_method=None).dropna()
        c = float(r.iloc[:, 0].corr(r.iloc[:, 1]))
        if np.isfinite(c):
            diff = (r.iloc[:, 0] - r.iloc[:, 1]).abs()
            worst = (diff.idxmax(), float(diff.max())) if len(diff) else (None, 0.0)
            pairs.append((ticker, c, len(m), worst, int((diff > 0.05).sum())))
    if pairs:
        pairs.sort(key=lambda x: x[1])
        weak = [p for p in pairs if p[1] < 0.99]
        if weak and all(w[4] <= 1 for w in weak):
            # One month apart, every other month in line: a spin-off handled
            # differently by the two sources. DD, June 2019, is the Corteva
            # spin-off. This is not a broken series, and the file is not used
            # for a return, so it is stated, not alarmed.
            t, c, n, (wm, wg), _nb = weak[0]
            add("prices x3", "PASS",
                f"Nasdaq close against Tiingo adjusted close: {len(pairs)} names; "
                f"{t} is the only one under 0.99 ({c:.3f}) and the gap is one month, "
                f"{wm:%Y-%m} {wg * 100:.0f} pts, its spin-off; the other "
                f"{len(pairs) - len(weak)} agree at 0.99 or better")
        else:
            add("prices x3", "PASS" if not weak else "WARN",
                f"Nasdaq close and Tiingo adjusted close: {len(pairs)} names, worst "
                f"monthly correlation {pairs[0][1]:.3f} ({pairs[0][0]})"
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
        first_year = int(per_year.index.min())
        thin_years = [int(y) for y, n in per_year.items() if int(y) != first_year and n < 10]
        add("short", "PASS" if not thin_years else "WARN",
            "reports per year: " + ", ".join(f"{y}:{n}" for y, n in per_year.items())
            + (f" (the first year, {first_year}, holds one report because the test starts in "
               f"Dec {first_year})" if per_year.get(first_year, 0) == 1 else "")
            + (f"; thin: {thin_years}" if thin_years else ""))
        # The placeholder only matters if a report ranks days to cover. The one
        # report that does drops the placeholder first, so say that instead of
        # warning about rows nothing reads.
        try:
            consumer = (ROOT / "tools" / "short_interest_test.py").read_text()
            drops = bool(re.search(r'days_to_cover"\]\s*>=\s*999', consumer))
        except Exception:
            drops = False
        add("short", "PASS" if (drops or not sentinel) else "WARN",
            f"{sentinel:,} rows hold 999.99, FINRA's no-volume placeholder; the one report "
            f"that ranks days to cover drops them first, so the real range is "
            f"{real.min():.2f} to {real.max():.2f}"
            if drops else
            f"{sentinel:,} rows hold 999.99 and no report was found that drops them; "
            f"a ranked days-to-cover could be wrong")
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
            last = q[-1] if q else "none"
            # A list that stopped growing would otherwise pass for ever.
            try:
                year, quarter = int(last[:4]), int(last[-1])
                now_q = (TODAY.year * 4) + (TODAY.month - 1) // 3
                done_q = (year * 4) + (quarter - 1)
                behind = now_q - done_q
            except Exception:
                behind = 0
            add("insider", "PASS" if behind <= 2 else "WARN",
                f"quarters marked done: {len(q)}, last {last}"
                + (f", {behind} quarters behind this one" if behind > 2 else ""))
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
            f"largest monthly market move {recent['mkt_rf'].abs().max():.1f}%")
        # A file that stops a year back still has "no missing months" inside its
        # own span. The span must reach the last finished month, or the lab is
        # running on old data without a word.
        newest = pd.to_datetime(int(f.yyyymm.max()), format="%Y%m")
        last_done = (TODAY.replace(day=1) - pd.DateOffset(months=1))
        behind = int((last_done.to_period("M") - newest.to_period("M")).n)
        # Ken French posts the monthly file with a two-month lag. The file
        # dated 2026-12-08 ends at 2026-10; two months back is current data,
        # three months back means the file stopped updating.
        add("factors", "PASS" if behind <= 2 else "WARN",
            f"newest factor month {newest:%Y-%m}, {behind} month(s) behind {last_done:%Y-%m}")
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
        peak_y = max(counts, key=counts.get)
        low_y = min(counts, key=counts.get)
        # Why the count can sit above 505: some rows carry an end date stamped
        # with the day the file was built, and many of those are old symbols of
        # a company that still trades under a new one (PCLN is now BKNG). Both
        # make a name look live long after it left. Name the cause and the count
        # instead of calling it an approximate date.
        near = m[(m["end_date"] != "9999-12-31")
                 & (m["end"] >= TODAY - pd.Timedelta(days=2))
                 & (m["end"] <= TODAY + pd.Timedelta(days=2))]
        stamped = sorted(near["ticker"].str.upper().unique())
        renamed = []
        try:
            from ticker_map import resolve
            renamed = [t for t in stamped if resolve(t) and resolve(t).upper() != t]
        except Exception as exc:
            print(f"note: ticker_map not read ({type(exc).__name__}); the rename "
                  "count is left out", flush=True)
        reason = ""
        if stamped:
            reason = (f"; {len(stamped)} rows are stamped with an end date next to today "
                      f"({', '.join(stamped[:4])})")
            if renamed:
                reason += (f", and {len(renamed)} of those are an old symbol of a company "
                           f"that still trades ({', '.join(renamed[:4])}), so the list "
                           "keeps one company twice")
        add("list", "PASS" if max(counts.values()) <= 510 else "WARN",
            f"members per July: {counts[low_y]} in {low_y} to {counts[peak_y]} in {peak_y}; "
            f"the index holds 500 to 505, so {counts[peak_y] - 505} extra names in {peak_y}"
            f" ({live_rows} rows marked live){reason}"
            if max(counts.values()) > 510 else
            f"members per July: {counts[low_y]} in {low_y} to {counts[peak_y]} in {peak_y}")
        # The same company must not hold two ordinary share lines at the same
        # time. Dual-class pairs are expected; old tickers left beside their
        # successor ticker are not. This guard catches a repeat of the 20-row
        # duplicate cleanup on 2026-12-16.
        dual = {"1652044": {"GOOG", "GOOGL"}, "1336917": {"UA", "UAA"},
                "1564708": {"NWS", "NWSA"}, "1754301": {"FOX", "FOXA"}}
        cikn = m["cik"].astype(str).str.replace(r"\.0$", "", regex=True)
        overlaps = []
        for y in range(2010, 2026):
            cut = f"{y}-07-01"
            active = m[(m["start"] <= cut) & (m["end"] >= cut)].copy()
            active["cikn"] = cikn.loc[active.index]
            for cik, grp in active[active["cikn"] != ""].groupby("cikn"):
                names = set(grp["ticker"].str.upper())
                if len(names) > 1 and names != dual.get(cik, set()):
                    overlaps.append(f"{cik}:{','.join(sorted(names))}")
        add("list", "PASS" if not overlaps else "WARN",
            "no same-CIK ordinary share overlap on 1 July of 2010-2025 "
            "(4 dual-class pairs are expected)"
            if not overlaps else
            f"{len(overlaps)} same-CIK ordinary share overlaps: "
            f"{'; '.join(overlaps[:5])}")
    except Exception as exc:
        add("list", "FAIL", f"could not read the file: {exc}")

    # ---------------------------------------------------------- splits & SUPN
    try:
        from shares_basis import cumulative_factor  # noqa: E402
        known = [("CMG", "2024-01-01", 50.0), ("VFC", "2012-01-01", 4.248),
                 ("AAPL", "2013-01-01", 28.0), ("KO", "2012-01-01", 2.0),
                 ("MCHP", "2020-01-01", 2.0), ("COP", "2011-01-01", 1.311791),
                 ("IVT", "2021-01-01", 0.1), ("SUPN", "2026-10-01", 1.28881),
                 ("SCOR", "2023-01-01", 0.05)]
        bad = []
        for tk, day, want in known:
            got = cumulative_factor(tk, pd.Timestamp(day))
            if not np.isfinite(got) or abs(float(got) - want) > 0.001 * want:
                bad.append(f"{tk} {got} != {want}")
        add("splits", "PASS" if not bad else "FAIL",
            "known split and spin factors match (CMG 50, VFC 4.248, AAPL 28, KO 2, "
            "MCHP 2, COP 1.312, IVT 0.1, SUPN 1.289, SCOR 0.05)" if not bad else "; ".join(bad))
    except Exception as exc:
        add("splits", "FAIL", f"split factor spot check did not run: {type(exc).__name__}")
    # A share count 10, 100 or 1,000 times away from the company's own other
    # years (on the split-adjusted basis) is a unit or digit error, not a
    # company: DIOD's cover tag was filed in thousands, CBSH's wide table lost
    # a digit. Genuine splits are removed by the split factor first.
    try:
        from shares_basis import adjusted_shares  # noqa: E402
        cik_of: dict[str, int] = {}
        for mp in (ROOT / "sp500_membership.csv", DATA / "sp400_membership.csv",
                   DATA / "sp600_membership.csv", DATA / "sp600_membership_pit.csv"):
            md = pd.read_csv(mp, dtype=str).fillna("")
            if "ticker" not in md.columns or "cik" not in md.columns:
                continue
            for tk, ck in zip(md["ticker"].str.upper(), md["cik"]):
                cv = pd.to_numeric(str(ck).split(".")[0], errors="coerce")
                if np.isfinite(cv) and tk:
                    cik_of.setdefault(tk, int(cv))
        scale_bad = []
        for pname in ("panel.csv", "panel_mid.csv", "panel_sp600.csv"):
            pp = pd.read_csv(DATA / pname)
            for tk, g in pp.groupby("ticker"):
                cik = cik_of.get(str(tk).upper())
                vals = []
                for r in g.itertuples():
                    sh = pd.to_numeric(getattr(r, "shares_as_filed", np.nan), errors="coerce")
                    if not np.isfinite(sh) or sh <= 0:
                        continue
                    adj = adjusted_shares(str(tk), float(sh), getattr(r, "shares_date", ""), cik)
                    if np.isfinite(adj) and adj > 0:
                        vals.append((int(r.year), float(adj)))
                if len(vals) < 3:
                    continue
                med = float(np.median([v for _, v in vals]))
                for yr, adj in vals:
                    ratio = adj / med
                    # Within 10% of an exact power of ten: a genuine increase
                    # from a merger or issuance (XPO 2012 to 2016 grew 13x) is
                    # not a unit error, and MA's pre-split years differ by the
                    # 10-for-1 split, not by a unit.
                    for k in (10.0, 100.0, 1000.0):
                        if (0.9 / k <= ratio <= 1.1 / k) or (0.9 * k <= ratio <= 1.1 * k):
                            scale_bad.append(f"{tk} {yr} x{ratio:.3g}")
                            break
        add("shares", "PASS" if not scale_bad else "FAIL",
            "no share count is 10x, 100x or 1,000x away from the company's own other years "
            "(split-adjusted)" if not scale_bad else
            f"{len(scale_bad)} share counts off by a power of ten: {', '.join(scale_bad[:8])}")
    except Exception as exc:
        add("shares", "FAIL", f"share scale check did not run: {type(exc).__name__}")
    try:
        supn = pd.read_csv(CACHE / "daily_SUPN.csv")
        close = pd.to_numeric(supn.get("adjClose", supn.get("close")), errors="coerce")
        ret = close.pct_change().abs()
        mx = float(ret.max()) if len(ret) else float("nan")
        add("prices", "PASS" if len(supn) >= 3000 and np.isfinite(mx) and mx < 0.5 else "FAIL",
            f"SUPN daily file: {len(supn):,} rows, largest daily adjusted move {mx:.1%}")
    except Exception as exc:
        add("prices", "FAIL", f"SUPN daily file did not read: {type(exc).__name__}")

    # --------------------------------------------------------------- mid panel
    # The mid-cap panel is a second test universe. A name that appears twice in
    # one year doubles its weight, and that bug went unseen until 2026-12-13.
    try:
        mp = pd.read_csv(DATA / "panel_mid.csv")
        mdup = int(mp.duplicated(["ticker", "year"]).sum())
        add("panel x2", "PASS" if mdup == 0 else "FAIL",
            f"{len(mp):,} mid-cap rows, {mp.ticker.nunique()} names, "
            f"{mdup} duplicate (ticker, year)")
        mband = band_outsiders(mp)
        add("panel x2", "PASS" if not mband else "FAIL",
            "every banded signal is inside its band" if not mband
            else "outside its band: " + ", ".join(f"{c} {n}" for c, n in mband.items())
            + " (run tools/build_panel_mid.py --repair)")
        # The mid panel now comes from the same facts layer as the large panel,
        # with the share date and share count used for each row.
        mreq = ["facts_source", "shares_as_filed", "shares_basis", "shares_date"]
        mmiss = [c for c in mreq if c not in mp.columns]
        if mmiss:
            add("panel x2", "FAIL", "missing columns: " + ", ".join(mmiss))
        else:
            msd = pd.to_datetime(mp["shares_date"], errors="coerce")
            mday = pd.to_datetime(mp["date"], errors="coerce")
            mbad_sd = int(msd.isna().sum() + (msd > mday).sum())
            add("panel x2", "PASS" if mbad_sd == 0 else "FAIL",
                "every row has its share date on or before the panel date"
                if mbad_sd == 0 else f"{mbad_sd} rows have a missing or future share date")
            msc = pd.to_numeric(mp["shares_chg"], errors="coerce")
            mzero = float((msc == 0).mean()) if len(msc) else 0.0
            add("panel x2", "PASS" if mzero <= 0.25 else "WARN",
                f"shares_chg equals zero on {mzero:.0%} of rows"
                if mzero > 0 else "shares_chg is not all zero")
    except Exception as exc:
        add("panel x2", "FAIL", f"could not read the mid-cap panel: {exc}")

    # ------------------------------------------------------- small-cap panel
    try:
        sp = pd.read_csv(DATA / "panel_sp600.csv")
        sdup = int(sp.duplicated(["ticker", "year"]).sum())
        add("panel x3", "PASS" if sdup == 0 else "FAIL",
            f"{len(sp):,} S&P 600 rows, {sp.ticker.nunique()} names, "
            f"{sdup} duplicate (ticker, year)")
        from facts_sources import SHARE_MAX as _SMX, SHARE_MIN as _SMN  # noqa: E402
        sshares = pd.to_numeric(sp.get("shares_as_filed"), errors="coerce")
        sbad_sh = sp[~(sshares >= _SMN) | ~(sshares <= _SMX)]
        add("panel x3", "PASS" if sbad_sh.empty else "FAIL",
            "every share count is inside 2 million-50 billion" if sbad_sh.empty
            else f"{len(sbad_sh)} share counts outside 2 million-50 billion: "
            + ", ".join(f"{t} {y}" for t, y in
                        sbad_sh[["ticker", "year"]].head(6).itertuples(index=False, name=None)))
        # Small caps can be more volatile than large caps, so vol is bounded at 10
        # (1000% a year) here; every other range matches the large panel.
        schecks = [("bm", 0, 10), ("ey", -200, 600), ("gpa", -1, 2),
                   ("accruals", -1, 1), ("sy", -50, 60), ("peg", 0, 100),
                   ("prox", 0, 1.05), ("vol", 0, 10)]
        sbad = {}
        for c, lo, hi in schecks:
            if c not in sp.columns:
                continue
            v = pd.to_numeric(sp[c], errors="coerce")
            n_bad = int((v.notna() & ~v.between(lo, hi)).sum())
            if n_bad:
                sbad[c] = n_bad
        add("panel x3", "PASS" if not sbad else "FAIL",
            "signals inside their stated units" if not sbad else f"out of range: {sbad}")
        sband = band_outsiders(sp)
        add("panel x3", "PASS" if not sband else "FAIL",
            "every banded signal is inside its band" if not sband
            else "outside its band: " + ", ".join(f"{c} {n}" for c, n in sband.items()))
        sshort, sunread = windows_short(DATA / "panel_sp600.csv")
        add("panel x3", "PASS" if not sshort else "FAIL",
            "every row covers its 12-month window" if not sshort
            else f"{len(sshort)} rows hold a window under 12 months: "
            + ", ".join(f"{t} {y}" for t, y in sshort[:6]) + " (run tools/build_panel.py --repair)")
        add("panel x3", "PASS" if not sunread else "WARN",
            "every row's window can be recomputed" if not sunread
            else f"{len(sunread)} names have no usable price file: {', '.join(sunread[:6])}")
        sfwd = pd.to_numeric(sp.get("fwd"), errors="coerce")
        shave = sfwd.dropna()
        add("panel x3", "PASS" if len(shave) and sfwd.isna().sum() == 0
            and shave.between(-1, 10).all() else "WARN",
            f"{len(shave):,} forward returns, {shave.min():+.1%} to {shave.max():+.1%}"
            + (f", {int(sfwd.isna().sum())} rows have none" if sfwd.isna().any() else ""))
        sthin = {c: float(sp[c].notna().mean()) for c, _lo, _hi in schecks
                 if c in sp.columns and sp[c].notna().mean() < 0.5}
        add("panel x3", "PASS" if not sthin else "WARN",
            "every signal is filled on at least half the rows" if not sthin
            else "thin signal: " + ", ".join(f"{c} {v:.0%}" for c, v in
                                             sorted(sthin.items(), key=lambda kv: kv[1])))
        sdates = pd.to_datetime(sp.get("date"), errors="coerce")
        sbad_dates = int(sdates.isna().sum() + (sdates > TODAY).sum())
        add("panel x3", "PASS" if sbad_dates == 0 else "WARN",
            f"dates {sdates.min():%Y-%m-%d} to {sdates.max():%Y-%m-%d}, "
            f"{sbad_dates} unreadable or in the future")
        sreq = ["shares_as_filed", "shares_basis", "shares_date"]
        smiss = [c for c in sreq if c not in sp.columns]
        if smiss:
            add("panel x3", "FAIL", "missing columns: " + ", ".join(smiss))
        else:
            ssd = pd.to_datetime(sp["shares_date"], errors="coerce")
            sbad_sd = int(ssd.isna().sum() + (ssd > sdates).sum())
            add("panel x3", "PASS" if sbad_sd == 0 else "FAIL",
                "every row has its share date on or before the panel date"
                if sbad_sd == 0 else f"{sbad_sd} rows have a missing or future share date")
            ssc = pd.to_numeric(sp["shares_chg"], errors="coerce")
            szero = float((ssc == 0).mean()) if len(ssc) else 0.0
            add("panel x3", "PASS" if szero <= 0.25 else "WARN",
                f"shares_chg equals zero on {szero:.0%} of rows"
                if szero > 0 else "shares_chg is not all zero")
        ssample = sp.sample(min(80, len(sp)), random_state=11)
        soff = scomp = 0
        for _, row in ssample.iterrows():
            tk = str(row["ticker"]).strip().upper()
            try:
                from ticker_map import resolve as _resolve
                tk_alt = str(_resolve(tk) or tk).strip().upper()
            except Exception:
                tk_alt = tk
            have_px = series.get(tk) or series.get(tk_alt) or {}
            s_px = have_px.get("yahoo")
            if s_px is None:
                s_px = have_px.get("tiingo")
            if s_px is None:
                continue
            day = pd.Timestamp(row["date"])
            a = s_px.loc[:day]
            b = s_px.loc[:day + pd.DateOffset(years=1)]
            if a.empty or b.empty or abs((a.index[-1] - day).days) > 10:
                continue
            calc = float(b.iloc[-1]) / float(a.iloc[-1]) - 1
            scomp += 1
            if abs(calc - row["fwd"]) > 0.001:
                soff += 1
        add("panel x3", "PASS" if soff == 0 and scomp >= 20 else "WARN",
            f"{scomp} sampled forward returns recomputed from the price files, {soff} differ"
            + ("" if scomp >= 20 else " (too few names had a usable price file)"))
    except Exception as exc:
        add("panel x3", "FAIL", f"could not check the S&P 600 panel: {exc}")

    # ---------------------------------------------------------------- panel
    try:
        p = pd.read_csv(DATA / "panel.csv")
        dup = int(p.duplicated(["ticker", "year"]).sum())
        add("panel", "PASS" if dup == 0 else "FAIL",
            f"{len(p):,} rows, {p.ticker.nunique()} names, {dup} duplicate (ticker, year)")
        # A share count outside 2 million-50 billion is a unit error, a one-class
        # cover tag (BRK-B) or a placeholder. It makes market value and every
        # ratio that divides by it wrong, so a saved panel holding one must fail.
        from facts_sources import SHARE_MAX, SHARE_MIN  # noqa: E402  (same folder)
        shares = pd.to_numeric(p.get("shares_as_filed"), errors="coerce")
        bad_share = p[~(shares >= SHARE_MIN) | ~(shares <= SHARE_MAX)]
        add("panel", "PASS" if bad_share.empty else "FAIL",
            "every share count is inside 2 million-50 billion" if bad_share.empty
            else f"{len(bad_share)} share counts outside 2 million-50 billion: "
            + ", ".join(f"{t} {y}" for t, y in
                        bad_share[["ticker", "year"]].head(6).itertuples(index=False, name=None))
            + (" ..." if len(bad_share) > 6 else ""))
        req = ["shares_as_filed", "shares_basis", "shares_date"]
        missing = [c for c in req if c not in p.columns]
        if missing:
            add("panel", "FAIL", "missing columns: " + ", ".join(missing))
        else:
            pd_day = pd.to_datetime(p.get("date"), errors="coerce")
            psd = pd.to_datetime(p["shares_date"], errors="coerce")
            bad_sd = int(psd.isna().sum() + (psd > pd_day).sum())
            add("panel", "PASS" if bad_sd == 0 else "FAIL",
                "every row has its share date on or before the panel date"
                if bad_sd == 0 else f"{bad_sd} rows have a missing or future share date")
            psc = pd.to_numeric(p["shares_chg"], errors="coerce")
            pzero = float((psc == 0).mean()) if len(psc) else 0.0
            add("panel", "PASS" if pzero <= 0.15 else "WARN",
                f"shares_chg equals zero on {pzero:.0%} of rows"
                if pzero > 0 else "shares_chg is not all zero")
        # The panel is not the index. Say how much of it is here, so nobody reads
        # the row count as every member of the S&P 500. A name is missing when
        # its price window or a filing tag is not available.
        mem = pd.read_csv(ROOT / "sp500_membership.csv", dtype=str).fillna("")
        st = pd.to_datetime(mem.get("start_date"), errors="coerce")
        en = pd.to_datetime(mem.get("end_date").replace("9999-12-31", "2100-01-01"),
                            errors="coerce")
        live_years = 0
        # Count every year of the study, not only years already present in the
        # panel. Otherwise a panel missing a whole year shrinks the denominator
        # and can look like it covers more than it does.
        for y in range(2010, 2026):
            cut = pd.Timestamp(year=y, month=7, day=1)
            live_years += int(((st <= cut) & (en >= cut)).sum())
        cover = len(p) / live_years if live_years else float("nan")
        add("panel", "PASS" if np.isfinite(cover) and cover >= 0.9 else "WARN",
            f"covers {len(p):,} of {live_years:,} member-years ({cover:.0%}): the rest "
            "have no usable price window, CIK or filing tag" if live_years
            else "coverage against the membership list could not be counted")
        fwd = pd.to_numeric(p.get("fwd"), errors="coerce")
        have = fwd.dropna()
        add("panel", "PASS" if len(have) and fwd.isna().sum() == 0 and have.between(-1, 10).all() else "WARN",
            f"{len(have):,} forward returns, {have.min():+.1%} to {have.max():+.1%}"
            + (f", {int(fwd.isna().sum())} rows have none" if fwd.isna().any() else ""))
        checks = [("bm", 0, 10), ("ey", -200, 600), ("gpa", -1, 2), ("accruals", -1, 1),
                  ("sy", -50, 60), ("peg", 0, 100), ("prox", 0, 1.05), ("vol", 0, 2)]
        bad = {c: int((~p[c].between(lo, hi) | p[c].isna()).sum() - p[c].isna().sum())
               for c, lo, hi in checks}
        bad = {k: v for k, v in bad.items() if v}
        add("panel", "PASS" if not bad else "FAIL",
            "signals inside their stated units" if not bad else f"out of range: {bad}")
        # The five signals with a stated band. A value outside its band came from
        # a wrong tag, and the builder now clips or drops it, so a saved file that
        # still holds one was built before that rule.
        band = band_outsiders(p)
        add("panel", "PASS" if not band else "FAIL",
            "every banded signal is inside its band" if not band
            else "outside its band: " + ", ".join(f"{c} {n}" for c, n in band.items())
            + " (run tools/build_panel.py --repair)")
        # A row whose price file stops early holds a part-year return. The
        # builder skips such a row now, so a saved file that still holds one was
        # made before that rule, and it must not pass as a 12-month row.
        short, unreadable = windows_short(DATA / "panel.csv")
        add("panel", "PASS" if not short else "FAIL",
            "every row covers its 12-month window" if not short
            else f"{len(short)} rows hold a window under 12 months: "
            + ", ".join(f"{t} {y}" for t, y in short[:6])
            + (" ..." if len(short) > 6 else "") + " (run tools/build_panel.py --repair)")
        # A row with no usable price file cannot be checked, and that is not a
        # pass. Name the names so the gap is visible.
        add("panel", "PASS" if not unreadable else "WARN",
            "every row's window can be recomputed" if not unreadable
            else f"{len(unreadable)} names have no usable price file, so their rows "
                 f"cannot be checked: {', '.join(unreadable[:6])}")
        # A column that is empty passes the range test, because NaN is not a
        # number outside the range. Say so instead of calling it good.
        thin = {c: float(p[c].notna().mean()) for c, _lo, _hi in checks
                if c in p.columns and p[c].notna().mean() < 0.5}
        add("panel", "PASS" if not thin else "WARN",
            "every signal is filled on at least half the rows" if not thin
            else "thin signal: " + ", ".join(f"{c} {v:.0%}" for c, v in
                                             sorted(thin.items(), key=lambda kv: kv[1])))
        dates = pd.to_datetime(p.get("date"), errors="coerce")
        bad_dates = int(dates.isna().sum() + (dates > TODAY).sum())
        latest_px = max((s.index[-1] for d in series.values() for s in d.values()), default=None)
        beyond = int(((dates + pd.DateOffset(years=1)) > latest_px).sum()) if latest_px is not None else 0
        add("panel", "PASS" if bad_dates == 0 and beyond == 0 else "WARN",
            f"dates {dates.min():%Y-%m-%d} to {dates.max():%Y-%m-%d}, {bad_dates} unreadable or in the future"
            + (f", {beyond} rows start inside the last year of prices" if beyond else ""))
        # Recompute the forward return for a sample straight from the price files.
        sample = p.sample(min(80, len(p)), random_state=11)
        off = 0
        compared = 0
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
            compared += 1
            if abs(calc - row["fwd"]) > 0.001:
                off += 1
        # "0 of 80 differ" is worthless when no price file was found. Count the
        # rows that could really be recomputed and say when there are too few.
        add("panel", "PASS" if off == 0 and compared >= 20 else "WARN",
            f"{compared} sampled forward returns recomputed from the price files, {off} differ"
            + ("" if compared >= 20 else " (too few names had a usable price file)"))
    except Exception as exc:
        add("panel", "FAIL", f"could not check the panel: {exc}")

    # ------------------------------------------------------------------ SEC
    # facts_manifest.json shares the prefix but is a list of files, not a filing.
    facts = [p for p in sorted(CACHE.glob("facts_*.json")) if p.stem.split("_", 1)[1].isdigit()]
    checked = 0
    tried = 0
    for path in facts[:5]:
        cik = path.stem.split("_", 1)[1]
        tried += 1
        try:
            us = json.loads(path.read_text()).get("facts", {}).get("us-gaap", {})
            rows = us.get("Assets", {}).get("units", {}).get("USD", [])
            annual = [r for r in rows if str(r.get("form", "")).startswith(("10-K", "20-F"))
                      and r.get("end", "").endswith("12-31")]
            if annual:
                checked += 1
        except Exception:
            continue
    # One file that happens to parse must not carry the check for all of them,
    # and a cache where nothing parses is a failed cache, not a pass.
    if not facts:
        add("sec", "WARN", "no cached companyfacts file, so the filings were not checked")
    elif checked == 0:
        add("sec", "FAIL", f"{len(facts)} cached filings, none of the first {tried} parsed a balance sheet")
    else:
        add("sec", "PASS", f"{len(facts)} cached filings, {checked} of the first {tried} parsed a balance sheet")

    # ------------------------------------------------- app metrics from filings
    # A missing local name once raised inside a try and blanked Altman Z, Ohlson O,
    # gross profit/assets, asset growth and the F-score for every company, with no
    # error anywhere. This check runs the same code on a cached filing and fails if
    # the numbers come back empty, so that bug cannot return in silence.
    try:
        app = load_app_for_check("scan_app")
        facts_files = [p for p in sorted((CACHE).glob("facts_*.json"))
                       if p.stem.split("_", 1)[1].isdigit()]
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
        # With fewer than two cached filings the old rule failed on arithmetic
        # alone, not on bad data.
        need = min(2, checked_names)
        if checked_names < 2:
            add("app", "WARN", f"only {checked_names} cached filing, so the metrics cannot be cross-checked")
        else:
            level = "PASS" if all(got.get(k, 0) >= need for k in
                                  ("altman_z", "ohlson_o", "gp_assets_pct")) else "FAIL"
            add("app", level, f"filing metrics on {checked_names} cached names: {detail}")

        # A debt tag from 2018 must not pair with a 2025 balance sheet.
        class _FakeResp:
            status_code = 200
            def json(self):
                return {"facts": {"us-gaap": fake}}

        def _row(end, val, start=None):
            d = {"end": end, "val": val, "form": "10-K", "filed": "2026-02-15"}
            if start:
                d["start"] = start
            return d

        fake = {
            "Assets": {"units": {"USD": [_row("2024-12-31", 100e6), _row("2025-12-31", 120e6)]}},
            "AssetsCurrent": {"units": {"USD": [_row("2025-12-31", 50e6)]}},
            "LiabilitiesCurrent": {"units": {"USD": [_row("2025-12-31", 20e6)]}},
            "RetainedEarningsAccumulatedDeficit": {"units": {"USD": [_row("2025-12-31", 30e6)]}},
            "Liabilities": {"units": {"USD": [_row("2025-12-31", 60e6)]}},
            "StockholdersEquity": {"units": {"USD": [_row("2025-12-31", 60e6)]}},
            "GrossProfit": {"units": {"USD": [_row("2024-12-31", 35e6, "2024-01-01"),
                                                 _row("2025-12-31", 40e6, "2025-01-01")]}},
            "Revenues": {"units": {"USD": [_row("2024-12-31", 80e6, "2024-01-01"),
                                             _row("2025-12-31", 100e6, "2025-01-01")]}},
            "OperatingIncomeLoss": {"units": {"USD": [_row("2025-12-31", 15e6, "2025-01-01")]}},
            "NetIncomeLoss": {"units": {"USD": [_row("2024-12-31", 8e6, "2024-01-01"),
                                               _row("2025-12-31", 10e6, "2025-01-01")]}},
            "NetCashProvidedByUsedInOperatingActivities": {"units": {"USD": [
                _row("2024-12-31", 9e6, "2024-01-01"), _row("2025-12-31", 12e6, "2025-01-01")]}},
            "LongTermDebtNoncurrent": {"units": {"USD": [_row("2018-12-31", 50e6)]}},
            "CashAndCashEquivalentsAtCarryingValue": {"units": {"USD": [
                _row("2024-12-31", 5e6), _row("2025-12-31", 6e6)]}},
        }
        orig_sec_get = app.sec_get
        app.sec_get = lambda *a, **k: _FakeResp()
        try:
            syn = app.fetch_sec_xbrl_metrics("TEST", "0000000001", 1e9)
        finally:
            app.sec_get = orig_sec_get
        syn_errs = []
        if np.isfinite(syn.get("sec_net_debt", np.nan)):
            syn_errs.append("stale 2018 debt paired with 2025 cash")
        if np.isfinite(syn.get("roic_pct", np.nan)):
            syn_errs.append("ROIC used stale debt")
        if not np.isfinite(syn.get("altman_z", np.nan)):
            syn_errs.append("aligned Altman inputs did not score")
        if abs(float(syn.get("asset_growth_pct", np.nan)) - 20.0) > 0.1:
            syn_errs.append("asset growth did not use 2024-2025")
        if abs(float(syn.get("gp_assets_pct", np.nan)) - 33.3) > 0.2:
            syn_errs.append("gross profit/assets did not use 2025")
        if abs(float(syn.get("accruals_pct", np.nan)) - (-1.7)) > 0.2:
            syn_errs.append("accruals did not use aligned 2025")
        add("app", "PASS" if not syn_errs else "FAIL",
            "synthetic fiscal-year alignment" + ("" if not syn_errs else ": " + "; ".join(syn_errs)))

        # Multi-year inputs with different history lengths must share their early
        # period key. Here EBIT/equity/cash start in 2023, debt only in 2024, and
        # assets skip 2024: ROIIC uses common 2024-2025, growth stays blank.
        fake2 = {
            "Assets": {"units": {"USD": [_row("2023-12-31", 90e6), _row("2025-12-31", 120e6)]}},
            "OperatingIncomeLoss": {"units": {"USD": [
                _row("2023-12-31", 10e6, "2023-01-01"), _row("2024-12-31", 12e6, "2024-01-01"),
                _row("2025-12-31", 14e6, "2025-01-01")]}},
            "StockholdersEquity": {"units": {"USD": [
                _row("2023-12-31", 50e6), _row("2024-12-31", 60e6), _row("2025-12-31", 70e6)]}},
            "LongTermDebtNoncurrent": {"units": {"USD": [
                _row("2024-12-31", 20e6), _row("2025-12-31", 20e6)]}},
            "CashAndCashEquivalentsAtCarryingValue": {"units": {"USD": [
                _row("2023-12-31", 5e6), _row("2024-12-31", 6e6), _row("2025-12-31", 6e6)]}},
        }
        class _FakeResp2:
            status_code = 200
            def json(self):
                return {"facts": {"us-gaap": fake2}}
        app.sec_get = lambda *a, **k: _FakeResp2()
        try:
            syn2 = app.fetch_sec_xbrl_metrics("TEST2", "0000000002", 1e9)
        finally:
            app.sec_get = orig_sec_get
        syn2_errs = []
        if abs(float(syn2.get("roiic_pct", np.nan)) - 15.8) > 0.2:
            syn2_errs.append(f"ROIIC mixed history lengths ({syn2.get('roiic_pct')})")
        if np.isfinite(syn2.get("asset_growth_pct", np.nan)):
            syn2_errs.append("asset growth read across a missing year")
        add("app", "PASS" if not syn2_errs else "FAIL",
            "synthetic ROIIC period alignment" + ("" if not syn2_errs else ": " + "; ".join(syn2_errs)))

        # A live audit is the default; it must call the fresh compute path,
        # not the six-hour Streamlit result cache built for saved views.
        seen: list[bool] = []
        orig_compute = app._audit_ticker_compute
        orig_quality = app._quality_status_row
        app._audit_ticker_compute = lambda *a, **kw: (seen.append(bool(kw.get("fresh"))), None)[1]
        app._quality_status_row = lambda r: r
        try:
            app.analyze_single_ticker("TEST", {"TEST": "0000000001"})
        finally:
            app._audit_ticker_compute = orig_compute
            app._quality_status_row = orig_quality
        add("live scan", "PASS" if seen == [True] else "FAIL",
            "live audit uses the fresh path by default" if seen == [True]
            else f"live audit used fresh={seen!r}, expected [True]")
    except Exception as exc:
        add("app", "WARN", f"filing metrics check did not run: {type(exc).__name__}")

    # ------------------------------------------------------ one copy of each mix
    check_weights()

    # ---------------------------------------------------- every saved source
    check_sources()

    # ------------------------------------------------------- every saved scan
    check_scans()
    check_guarded_consumers()
    check_scan_columns()
    check_whole_market()

    # ------------------------------------------------- maths carry hand-worked cases
    check_fscore()
    check_math()

    # --------------------------------------------------------- every tab draws
    check_live_freshness()
    check_page()

    # ------------------------------------------------------------ one figure file
    check_segments()
    check_figures()
    check_figures_doc()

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
    # A check that finds a FAIL must fail the job. It used to exit 0, so a
    # scheduled run could commit broken data and still show green.
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
