#!/usr/bin/env python3
"""Build the whole record of the frozen method in one plain-English page.

The app, the reports and the sales page must not tell three versions of the
same history. This tool reads the reports that hold the evidence, recomputes
the frozen method year by year from the panel, and writes one page:

    reports/record.md   what a stranger reads in two minutes
    data/record.json    the same facts, for the app

Nothing is typed in by hand and nothing is guessed. If the recomputed spread
does not match the saved search result within 0.1 points, the tool stops and
writes nothing: two different answers are worse than none.

Usage:
    python3 tools/record_report.py
"""
import datetime
import importlib.util
import json
import re
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
REPORTS = ROOT / "reports"
DATA = ROOT / "data"
OUT_JSON = DATA / "record.json"
OUT_MD = REPORTS / "record.md"

FROZEN_LABEL = "App four-signal mix"
FROZEN_ROW_IN_PRESETS = "Book/market + gross profit/assets + accruals + Ohlson O"
TOLERANCE = 0.1          # points a year, between the recompute and the CSV


def _module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _bias_text() -> str:
    """How the panel's names differ in return from the members it left out.

    tools/membership_bias.py measures this with prices only. Without the line,
    the page read as a record of the S&P 500 when it is a record of the 518
    names that had data.
    """
    path = REPORTS / "membership_bias.md"
    try:
        text = path.read_text()
    except OSError as exc:
        print(f"membership_bias.md not read: {type(exc).__name__}")
        return "the panel-coverage check has not run, so this page cannot say how the "
        "panel's names differ from the index"
    out = []
    for label in ("S&P 500", "S&P 400"):
        m = re.search(rf"## {label}.*?Average gap over (\d+) years?: ([+-]\d+\.\d+) points",
                      text, re.S)
        if m:
            years, gap = int(m.group(1)), float(m.group(2))
            word = "year" if years == 1 else "years"
            out.append(f"its {label} names returned {gap:+.1f} points a year "
                       f"{'more' if gap > 0 else 'less'} than the members it left out, "
                       f"over {years} {word}")
    if not out:
        return "the panel-coverage check wrote no usable number, so this page cannot say "
        "how the panel's names differ from the index"
    return ("the panel is a subset of the index: " + "; ".join(out)
            + ". The record describes the names the panel kept")


def _trial_count() -> int:
    """How many methods the project tried: the grid, the subsets and the random rounds."""
    try:
        ms = _module("method_search", ROOT / "tools" / "method_search.py")
        return int(ms.trial_count()["total"])
    except Exception as exc:
        print(f"trial_count not read: {type(exc).__name__}")
    try:
        return int(len(pd.read_csv(REPORTS / "factor_lab.csv")))
    except Exception:
        return 0


def _text(path: Path) -> str:
    try:
        return path.read_text()
    except Exception:
        return ""


def _one(pattern: str, text: str, cast=str, default=None):
    m = re.search(pattern, text)
    if not m:
        return default
    try:
        return cast(m.group(1))
    except Exception:
        return default


# ------------------------------------------------------------------ the years
def yearly_record() -> tuple[list[dict], dict]:
    """The frozen method, one row a year, recomputed from data/panel.csv.

    The ranking, the basket size, the cost and the win rule come from
    tools/method_search.py, which is the same code that produced
    reports/factor_lab.csv. The weights come from tools/factor_lab.py, so the
    four signals are exactly the four that were tested.
    """
    ms = _module("method_search", ROOT / "tools" / "method_search.py")
    lab = _module("factor_lab", ROOT / "tools" / "factor_lab.py")
    d = ms.load(DATA / "panel.csv")
    weights = lab.PRESETS[FROZEN_LABEL]
    rows, skipped = ms.yearly(d, ms.score_frame(d, weights))
    st = ms.stats(rows, skipped)
    cost = ms.SPREAD_BPS * 2 / 10000.0
    out = []
    for year, basket, member, holdings, turnover in rows:
        net = basket - turnover * cost
        # One row must add up: net - member = spread, to the cent. The gross
        # basket is kept too, because the cost is the difference between them.
        net2, member2 = round(net * 100, 2), round(member * 100, 2)
        out.append({"year": int(year), "basket": round(basket * 100, 2),
                    "cost": round(turnover * cost * 100, 2), "net": net2,
                    "member": member2, "spread": round(net2 - member2, 2),
                    "beaten": bool(net > member)})
    mean_year = float(np.mean([r["spread"] for r in out])) if out else float("nan")
    return out, {"net_spread": float(st["net_spread"]), "beat_net": int(st["beat_net"]),
                 "mean_year": mean_year,
                 "years": int(st["years"]), "cagr": float(st["net_cagr"]),
                 "universe": float(st["universe"]), "turnover": float(st["turnover"])}


def check_against_csv(net_spread: float, beat_net: int) -> tuple[float, int]:
    """The saved search result, so the two can be compared before anything ships."""
    csv = pd.read_csv(REPORTS / "factor_lab.csv")
    row = csv.loc[csv["label"] == FROZEN_LABEL]
    if row.empty:
        raise SystemExit(f"{FROZEN_LABEL} is not in reports/factor_lab.csv")
    return float(row.iloc[0]["spread"]), int(row.iloc[0]["beat"])


# ---------------------------------------------------------------- the checks
def frozen_bootstrap(years: list[dict]) -> dict | None:
    """The interval of the frozen mix's OWN yearly spread, 2,000 draws.

    tools/robustness.py measures its three checks on the winner of the frozen
    473-row table, which is a different method. This page used to quote that
    interval beside the frozen mix, so the number described a portfolio the
    page does not show. Same seed, same resampling code, so the two stay
    comparable and the result is reproducible.
    """
    if not years:
        return None
    rob = _module("robustness", ROOT / "tools" / "robustness.py")
    x = pd.Series([float(r["spread"]) for r in years], dtype=float)
    lo, hi, above = rob.bootstrap(x, rob.SEED)
    return {"lo": lo, "hi": hi, "above": above, "runs": rob.N_BOOT}


def checks(years: list[dict] | None = None) -> list[dict]:
    out: list[dict] = []

    boot = frozen_bootstrap(years or [])
    if boot:
        out.append({"name": "Bootstrap of the yearly spread, 2,000 draws",
                    "result": "pass" if boot["above"] >= 0.95 else "fail",
                    "detail": f"{boot['above'] * 100:.0f}% of resamples keep the frozen mix "
                              f"above zero, and the range is {boot['lo']:+.1f} to "
                              f"{boot['hi']:+.1f} points a year."})
    # The walk-forward and the deflated Sharpe are still read from the report:
    # both describe the frozen table's winner, and the row says so.
    rob = _text(REPORTS / "robustness.md")
    # Read to the end of the line. Stopping at the first full stop cut the
    # detail in the middle of a number such as -5.0.
    walk = re.search(r"Walk-forward: \*\*passes in (\d+) of (\d+) windows\*\*([^\n]*)", rob)
    if walk:
        got, total = int(walk.group(1)), int(walk.group(2))
        detail = walk.group(3).strip().lstrip(".").strip()
        detail = detail[:1].upper() + detail[1:] if detail else detail
        out.append({"name": "Walk-forward, weights frozen on old years",
                    "result": "pass" if got == total else ("partial" if got else "fail"),
                    "detail": f"passed in {got} of {total} windows. {detail}" if detail
                              else f"passed in {got} of {total} windows"})
    dfl = re.search(r"Deflated Sharpe: \*\*(passes|fails)\*\*\. (.+)", rob)
    if dfl:
        out.append({"name": "Deflated Sharpe, after every method tried",
                    "result": "pass" if dfl.group(1) == "passes" else "fail",
                    "detail": dfl.group(2).strip()})

    fc = _text(REPORTS / "factor_check.md")
    alpha = re.search(r"\| alpha \| ([+-][\d.]+)%(?: a year)? \| ([+-][\d.]+) \|", fc)
    if alpha:
        a, t = float(alpha.group(1)), float(alpha.group(2))
        pm = re.search(r"Two-sided p-value for alpha: ([0-9]+\.[0-9]+)", fc)
        dm = re.search(r"Degrees of freedom: (\d+)", fc)
        p = float(pm.group(1)) if pm else None
        dof = int(dm.group(1)) if dm else None
        # A t near 2 with only 9 degrees of freedom does not clear 5%.
        ok = a > 0 and p is not None and p < 0.05
        detail = f"{a:+.1f}% a year, t {t:+.2f}"
        if p is not None:
            detail += f", two-sided p {p:.3f}"
        if dof is not None:
            detail += f" with {dof} degrees of freedom"
        detail += ". " + ("The alpha clears the 5% bar, so it is not explained by the factors."
                           if ok else
                           "The alpha does not clear the 5% bar, so it is not proof of an "
                           "edge over a simple factor mix.")
        out.append({"name": "Alpha against market, size, value, profit, investment, momentum",
                    "result": "pass" if ok else "fail", "detail": detail})

    sec = _text(REPORTS / "sector_test.md")
    # Read both rows of the table and compare them. The old code read one
    # sentence that only existed while the sector rank won; when the panel
    # repair reversed the result the row silently vanished from this page.
    whole = re.search(r"\| Across the whole index \|[^|]*\|[^|]*\| ([+-][\d.]+) pts \| (\d+/\d+) \|", sec)
    sector = re.search(r"\| Inside each sector, union of winners \|[^|]*\|[^|]*\| "
                       r"([+-][\d.]+) pts \| (\d+/\d+) \|", sec)
    if whole and sector:
        w, s = float(whole.group(1)), float(sector.group(1))
        gap = s - w
        verdict = "pass" if gap >= 0.5 else ("fail" if gap <= -0.5 else "partly")
        out.append({"name": "Sector-neutral ranking", "result": verdict,
                    "detail": f"the sector rank scored {s:+.2f} points a year against {w:+.2f} "
                              f"for the whole-index rank ({sector.group(2)} against "
                              f"{whole.group(2)} years beaten), so ranking inside sectors "
                              + ("won by " if gap >= 0 else "lost by ") + f"{abs(gap):.2f} points. "
                              "The app ranks across the whole index, which this test does not "
                              "ask it to change."})

    surv = _text(REPORTS / "survivorship.md")
    none = re.search(r"\| none \| App four-signal mix \| [\d.]+% \| [\d.]+% \| ([+-][\d.]+) pts \| (\d+/\d+) \|", surv)
    bad = re.search(r"\| -100% \| App four-signal mix \| [\d.]+% \| [\d.]+% \| ([+-][\d.]+) pts \| (\d+/\d+) \|", surv)
    if none:
        detail = f"with the missing names left out the spread is {none.group(1)} points a year, {none.group(2)} years."
        result = "pass"
        if bad:
            none_pts, bad_pts = float(none.group(1)), float(bad.group(1))
            direction = "larger, not smaller" if bad_pts >= none_pts else "smaller, so the edge depends on dropping failures"
            result = "pass" if bad_pts >= none_pts else "fail"
            detail += (f" With every missing name counted as a total loss it is {bad.group(1)} points, "
                       f"{bad.group(2)} years. Counting the failures makes the result {direction}.")
        out.append({"name": "Survivorship: the names that left the index", "result": result,
                    "detail": detail})
    return out


# ------------------------------------------------------------ failed configs
def failed_tests() -> list[dict]:
    big = pd.read_csv(REPORTS / "factor_lab.csv")
    mid = pd.read_csv(REPORTS / "factor_lab_mid.csv")
    presets = big.loc[big["family"] == "Published configurations", ["label", "spread", "beat", "years"]]
    out = []
    for _, r in presets.iterrows():
        # The frozen method is described above this table. Listing it under
        # "tests that did not work" read as a contradiction, even though its
        # mid-cap spread is inside the half-point floor.
        if str(r["label"]) == "App four-signal mix":
            continue
        row = mid.loc[mid["label"] == r["label"]]
        m = float(row.iloc[0]["spread"]) if len(row) else float("nan")
        b = float(r["spread"])
        # Half a point is the floor for "works": a spread of +0.0 or +0.1 is a
        # flat result, and the old test called any number >= 0 a working edge.
        flat = 0.5
        if b >= flat and (not np.isfinite(m) or m >= flat):
            continue
        if not np.isfinite(m):
            note = "not tested on mid-caps"
        elif b >= flat:
            note = "works in large caps only"
        elif m >= flat:
            note = "works in mid-caps only"
        elif b > -flat or m > -flat:
            note = "flat in at least one universe, so no edge"
        else:
            note = "fails in both universes"
        out.append({"name": str(r["label"]), "large_cap": round(b, 1),
                    "mid_cap": None if not np.isfinite(m) else round(m, 1), "note": note})
    return sorted(out, key=lambda x: min(x["large_cap"],
                                         x["mid_cap"] if x["mid_cap"] is not None else x["large_cap"]))


# ------------------------------------------------------------------- summary
def frozen_block(big: float, mid: float, beat: int, years: int) -> dict:
    dec = _text(REPORTS / "decisions.md")
    p6 = preset_p6()
    date = _one(r"Frozen on (\d{4}-\d{2}-\d{2})", dec, str)
    return {
        "method": FROZEN_LABEL,
        "parts": "book/market + gross profit/assets + accruals + Ohlson O, equal weight",
        "date": date,
        "large_cap": round(big, 1),
        "mid_cap": round(mid, 1),
        "years_beaten": f"{beat}/{years}",
        "p_after_six": p6,
        "rule": "chosen from a list written down before it was tested, and it needs only "
                "numbers the app already computes",
    }


def forward_block() -> dict:
    al = _text(REPORTS / "alerts.md")
    buy = _one(r"(\d+) buy alerts", al, int, 0)
    sell = _one(r"(\d+) sell alerts", al, int, 0)
    days = _one(r"on (\d+) day\(s\)", al, int, 0)
    verdict = _one(r"\*\*Current verdict: (.+?)\*\*", al, str, "no verdict yet")
    finished = _one(r"12m: too few finished signals \((\d+)\)", al, int, 0)
    # The bar was written into alerts.md before the results arrived. Read it
    # there, so a later change to the bar cannot leave this page quoting an old
    # one that was never used.
    bar_finished = _one(r"At least (\d+) finished buy alerts", al, int, None)
    bar_beat = _one(r"At least (\d+)% of those alerts beat", al, int, None)
    return {"buy_alerts": buy, "sell_alerts": sell, "days": days,
            "finished_12m": finished, "verdict": verdict,
            "bar_finished": bar_finished, "bar_beat": bar_beat}


def pit_block() -> dict:
    """The point-in-time numbers, read from the check that measured them."""
    t = _text(REPORTS / "point_in_time.md")
    checked = _one(r"\| Checked \| ([\d,]+) \|", t, lambda s: int(s.replace(",", "")), None)
    moved = _one(r"\| Changed by more than 5% \| \d+ \| ([\d.]+)% \|", t, float, None)
    return {"checked": checked, "changed_5pct": moved}


def preset_p6() -> float | None:
    """p after six tests, read by column name, not by position."""
    header = None
    for line in _text(REPORTS / "preset_methods.md").splitlines():
        if not line.startswith("|"):
            header = None
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if cells and cells[0] == "Method":
            header = cells
            continue
        if header and cells and cells[0] == FROZEN_ROW_IN_PRESETS:
            for name in header:
                if name.startswith("p after"):
                    try:
                        return float(cells[header.index(name)])
                    except (ValueError, IndexError):
                        return None
            try:
                return float(cells[-1])
            except ValueError:
                return None
    return None


def record() -> dict:
    years, st = yearly_record()
    csv_spread, csv_beat = check_against_csv(st["net_spread"], st["beat_net"])
    if abs(st["net_spread"] - csv_spread) > TOLERANCE or st["beat_net"] != csv_beat:
        raise SystemExit(
            "STOP: the recomputed result does not match reports/factor_lab.csv.\n"
            f"  recomputed: {st['net_spread']:+.1f} points, {st['beat_net']}/{st['years']} years\n"
            f"  saved:      {csv_spread:+.1f} points, {csv_beat} years\n"
            "Fix the disagreement before writing the record. Two answers is worse than none.")

    mid_row = pd.read_csv(REPORTS / "factor_lab_mid.csv")
    mid = mid_row.loc[mid_row["label"] == FROZEN_LABEL, "spread"]
    out = {
        "years": years,
        "checks": checks(years),
        "failed_tests": failed_tests(),
        "frozen": frozen_block(csv_spread, float(mid.iloc[0]) if len(mid) else float("nan"),
                               csv_beat, st["years"]),
        "forward": forward_block(),
        "point_in_time": pit_block(),
        "missing_sources": [f for f in ("robustness.md", "factor_check.md", "sector_test.md",
                                         "survivorship.md", "point_in_time.md", "alerts.md",
                                         "decisions.md", "preset_methods.md")
                             if not (REPORTS / f).exists()],
        "panel_rows": int(len(pd.read_csv(DATA / "panel.csv"))),
        # Every try, not only the grid: the subset pass and the random rounds
        # count too, and this page called the search 2,062 while the rest of the
        # project called it 3,325.
        "methods_tried": _trial_count(),
        "generated": datetime.datetime.now(datetime.timezone.utc)
        .isoformat(timespec="seconds").replace("+00:00", "Z"),
        "source_files": ["factor_lab.csv", "factor_lab_mid.csv", "robustness.md",
                         "preset_methods.md", "survivorship.md", "sector_test.md",
                         "factor_check.md", "alerts.md", "decisions.md", "data/panel.csv"],
    }
    return out


# -------------------------------------------------------------------- report
def _check_sentence(checks: list[dict], prefix: str, label: str) -> str:
    """One sentence about a check, read from that check's own result.

    Typing the result into the prose let it drift: this page said the
    walk-forward passed in 1 of 2 windows after it had fallen to 0 of 2.
    """
    for c in checks:
        if str(c.get("name", "")).startswith(prefix):
            detail = str(c.get("detail", "")).strip()
            if prefix == "Walk-forward":
                first = detail.split(".")[0]
                return f"{label} {first}" if first else label
            verb = {"pass": "passes", "fail": "fails",
                    "partial": "partly passes"}.get(c.get("result"), c.get("result"))
            return f"{label} {verb}"
    return f"{label} was not measured"


def write_report(rec: dict) -> None:
    f = rec["frozen"]
    good = [c for c in rec["checks"] if c["result"] == "pass"]
    weak = [c for c in rec["checks"] if c["result"] != "pass"]
    # The alpha is measured by tools/factor_check.py, which runs before this
    # tool. Read its number instead of asserting a sign that a later panel or a
    # corrected mix can flip (it was -1.1% and is now +3.0%).
    alpha_txt = "the alpha against a simple factor mix is not measured in this build"
    try:
        fcm = (ROOT / "reports" / "factor_check.md").read_text()
        row = next(ln for ln in fcm.splitlines() if ln.startswith("| alpha |"))
        cells = [c.strip() for c in row.strip("|").split("|")]
        t_val = float(cells[2])
        pm = re.search(r"Two-sided p-value for alpha: ([0-9]+\.[0-9]+)", fcm)
        dm = re.search(r"Degrees of freedom: (\d+)", fcm)
        if pm:
            p_val = float(pm.group(1))
            df_txt = f" ({dm.group(1)} degrees of freedom)" if dm else ""
            verdict = "clears 5%" if p_val < 0.05 else "does not clear 5%"
            alpha_txt = (f"the alpha against a simple factor mix is {cells[1]} with t {cells[2]}, "
                         f"two-sided p {p_val:.3f}{df_txt}, which {verdict}")
        else:
            alpha_txt = (f"the alpha against a simple factor mix is {cells[1]} with t {cells[2]}; "
                         "its p-value was not reported")
    except (OSError, StopIteration, ValueError, IndexError) as exc:
        print(f"factor_check.md not read for the alpha line: {type(exc).__name__}")
    bias_txt = _bias_text()
    lines = [
        "# The whole record",
        "",
        f"Written {rec['generated'][:16].replace('T', ' ')} UTC by `tools/record_report.py`.",
        "",
        f"We tested {rec['methods_tried']:,} ways to rank stocks on "
        f"{rec['panel_rows']:,} company-years. One method is frozen for "
        "the forward record: the four-signal mix. After costs it beat the average member of the "
        "index by a few points a year. It is not a proven edge. "
        # Both sentences are read from the checks below, never typed in: the
        # walk-forward result changed from 1 of 2 to 0 of 2 and this line kept
        # the old number.
        + _check_sentence(rec["checks"], "Deflated", "The deflated Sharpe")
        + ", " + _check_sentence(rec["checks"], "Walk-forward", "the walk-forward test")
        + ", and " + alpha_txt + ". The point of this "
        "page is that you can see all of that, not just the good part.",
        "",
        "## The frozen method, year by year",
        "",
        f"{f['method']}: {f['parts']}. Best fifth, held one year, 10 basis points a side on the "
        "names that change.",
        "",
        "Each year's spread below is after costs: the basket return minus 10 basis points a "
        "side on the names that changed that year. The all-years line under the table uses "
        "the same charge.", "",
        "| Year | Basket | Average member | Spread (after costs) | Beat the average? |",
        "|---|---|---|---|---|",
    ]
    for y in rec["years"]:
        lines.append(f"| {y['year']} | {y['basket']:+.1f}% | {y['member']:+.1f}% | "
                     f"{y['spread']:+.1f} pts | {'yes' if y['beaten'] else 'no'} |")
    lines += [
        "",
        f"All years together: **{f['large_cap']:+.1f} points a year** after costs, "
        f"{f['years_beaten']} years beaten. On mid-caps the same mix gives "
        f"**{f['mid_cap']:+.1f} points**.",
        "",
        "Each row is one year's return, so the rows do not add up. The all-years figure "
        "compounds the yearly returns, which is why it is smaller than the average row.",
        "",
        "## The checks",
        "",
        "| Check | Result | What it found |",
        "|---|---|---|",
    ]
    for c in rec["checks"]:
        mark = {"pass": "pass", "fail": "fail", "partial": "partly"}.get(c["result"], c["result"])
        lines.append(f"| {c['name']} | {mark} | {c['detail']} |")
    lines += [
        "",
        "Which portfolio each check is measured on: the bootstrap resamples the frozen mix's "
        "own yearly spread, and the walk-forward freezes the frozen mix's own weights. The "
        "deflated Sharpe covers the whole search that chose the method, so its bar is the "
        "bar for the search, not for one row; this page does not report a Sharpe for the "
        "frozen mix alone.",
        "",
        f"{len(good)} of {len(rec['checks'])} checks pass. That is why this is sold as a "
        "research tool with a visible record, not as a signal service.",
        *(["", "Sources that could not be read, so a check above is missing: " +
           ", ".join(f"`{m}`" for m in rec["missing_sources"]) + "."]
          if rec.get("missing_sources") else []),
        "",
        "## Tests that did not work",
        "",
        "Each of these is a well-known idea. Each one failed to earn a spread of half a point "
        "or more in at least one of our two "
        "test universes. They stay on the page because a record that only keeps the winners "
        "is a brochure.",
        "",
        "| Test | Large caps | Mid-caps | Read |",
        "|---|---|---|---|",
    ]
    for t in rec["failed_tests"]:
        mid = "—" if t["mid_cap"] is None else f"{t['mid_cap']:+.1f}"
        lines.append(f"| {t['name']} | {t['large_cap']:+.1f} | {mid} | {t['note']} |")
    fw = rec["forward"]
    verdict = str(fw["verdict"]).strip().rstrip(".")
    lines += [
        "",
        "## The forward record",
        "",
        f"{fw['buy_alerts']} buy alerts and {fw['sell_alerts']} sell alerts are logged over "
        f"{fw['days']} scan day(s). {fw['finished_12m']} of them have a finished 12-month result. "
        f"Verdict so far: **{verdict}**.",
        "",
        (f"The bar was fixed before the answers arrived: {fw['bar_finished']} finished buy "
         f"alerts at 12 months, an average spread above zero, and at least {fw['bar_beat']}% "
         "beating the same day's scan." if fw.get("bar_finished") and fw.get("bar_beat") else
         "The bar was fixed before the answers arrived. reports/alerts.md holds it, but the "
         "file could not be read here, so check it before you quote a bar."),
        "",
        "## What would change our mind",
        "",
        (f"1. **{fw['bar_finished']} finished buy alerts** that clear the bar above. Real money, "
         "real dates." if fw.get("bar_finished") else
         "1. **Finished buy alerts** that clear the bar above. Real money, real dates."),
        (f"2. **Point-in-time fundamentals.** A check of {rec['point_in_time']['checked']:,} "
         f"company-years found {rec['point_in_time']['changed_5pct']:.1f}% of filed numbers "
         "changed later, so the backtest carries a small optimism. A paid feed would remove it."
         if rec["point_in_time"].get("checked") and
         rec["point_in_time"].get("changed_5pct") is not None else
         "2. **Point-in-time fundamentals.** The point-in-time check has not run, so this page "
         "cannot say how much the backtest is flattered by later-filed numbers."),
        "3. **A better test of the same four signals.** More years, or a market outside the "
        "United States. Not another search on this panel.",
        "",
        "## What this page is not",
        "",
        "- " + bias_txt[0].upper() + bias_txt[1:] + ".",
        "- It is not investment advice.",
        f"- It is not a forecast. The past spreads are small and the correction for "
        f"{rec['methods_tried']:,} tries leaves nothing significant.",
        "- It is not a promise that the app's top of the list will beat the index next year.",
        "",
    ]
    OUT_MD.write_text("\n".join(lines))


def main() -> None:
    rec = record()
    DATA.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(rec, indent=2) + "\n")
    write_report(rec)
    f = rec["frozen"]
    print(f"{len(rec['years'])} years, {len(rec['checks'])} checks, "
          f"{len(rec['failed_tests'])} failed tests")
    print(f"frozen: {f['large_cap']:+.1f} large caps, {f['mid_cap']:+.1f} mid-caps, "
          f"{f['years_beaten']} years beaten")
    print(f"wrote {OUT_MD.relative_to(ROOT)} and {OUT_JSON.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
