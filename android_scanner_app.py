import io
import html as _html
import base64
import hashlib
import os
import re
import importlib
import sys
import json
import zipfile
import subprocess
import threading
import time
import smtplib
import datetime
import xml.etree.ElementTree as ET
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.application import MIMEApplication

import numpy as np
import pandas as pd
import requests
import streamlit as st
import yfinance as yf
from pathlib import Path
try:
    # Keep the Yahoo cookie cache inside the project. A stale global cookie
    # made getcrumb answer HTTP 429 and every audit fail while the chart API
    # still worked.
    yf.set_tz_cache_location(str(Path(__file__).resolve().parent / "cache" / "yfinance"))
except Exception:
    pass

# The helpers that carry the record, the change log, the custom screen, the
# filing feed and the industry ranks live in tools/. The app reads them as plain
# functions, so each one can be tested without Streamlit.
_TOOLS = Path(__file__).resolve().parent / "tools"
if str(_TOOLS) not in sys.path:
    sys.path.insert(0, str(_TOOLS))


# Why a helper module did not load. A syntax error and a missing file look the
# same to a caller that only sees None, so the reason is kept per module and the
# message that hides the section says which one it was.
_HELPER_ERRORS: dict = {}


# Research-only detail view. Set to False to hide the section completely.
REFINED_BUYZONE_RESEARCH_VIEW = True


def _anchor(name: str) -> None:
    """An invisible jump target for the menu links in the sidebar."""
    st.markdown(f"<div id='{name}' style='scroll-margin-top: 70px;'></div>",
                unsafe_allow_html=True)


def market_session_label(now: datetime.datetime | None = None) -> str:
    """US market session label from the New York clock. Holidays are not checked."""
    stamp = now or datetime.datetime.now(datetime.timezone.utc)
    try:
        from zoneinfo import ZoneInfo
        now_et = stamp.astimezone(ZoneInfo("America/New_York"))
    except Exception:
        now_et = stamp.astimezone(datetime.timezone.utc) - datetime.timedelta(hours=5)
    if now_et.weekday() >= 5:
        return f"US market: Closed (weekend) · {now_et:%H:%M} ET"
    mins = now_et.hour * 60 + now_et.minute
    if 4 * 60 <= mins < 9 * 60 + 30:
        session = "Pre-market"
    elif 9 * 60 + 30 <= mins < 16 * 60:
        session = "Open (regular session)"
    elif 16 * 60 <= mins < 20 * 60:
        session = "After hours"
    else:
        session = "Closed"
    return f"US market: {session} · {now_et:%H:%M} ET"


def render_sidebar_nav(macro: dict) -> None:
    """Left menu of jump links and a short status box, like big-firm screeners."""
    with st.sidebar:
        st.markdown("### 🧭 Stock Genie menu")
        st.caption("Jump to a section. The page is long, so this menu works on any screen.")
        for label, anchor in (
            ("📌 Today at a glance", "sg-today"),
            ("🔍 Check one stock", "sg-check"),
            ("🐋 Big investor portfolios", "sg-smart-money"),
            ("🚀 Run a full scan", "sg-run-scan"),
            ("🌐 Search the whole market", "sg-market"),
            ("🏆 Scan results", "sg-results"),
            ("📊 Backtest area", "sg-backtest"),
            ("💼 My holdings", "sg-holdings"),
            ("🎯 Watchlist", "sg-watchlist"),
            ("🔔 Alert settings", "sg-alerts"),
            ("📈 Live track record", "sg-track-record"),
            ("📖 Glossary", "sg-glossary"),
            ("📂 Saved scans", "sg-saved"),
        ):
            st.markdown(f"[{label}](#{anchor})")
        st.divider()
        st.markdown("**Status**")
        regime = str((macro or {}).get("regime") or "N/A").split(" — ")[0]
        st.caption(f"Market regime: **{regime}**")
        st.caption(market_session_label() + ". Holidays are not checked.")
        scan = st.session_state.get("scan_df")
        if isinstance(scan, pd.DataFrame) and not scan.empty:
            st.caption(f"Scan loaded: **{len(scan):,}** names")
        else:
            st.caption("Scan loaded: **none yet**")
        try:
            st.caption(f"SEC filings saved: **{facts_cache_count():,}**")
        except Exception as exc:
            _swallow("sidebar_filings_count", exc)
        data_line = stored_data_status()
        if data_line:
            st.caption(f"Saved data: {data_line}")
        st.caption("Research only — not investment advice.")


def _helper(name: str):
    """One helper module, or None. A missing helper hides its section, never a crash."""
    try:
        return importlib.import_module(name)
    except Exception as exc:
        _HELPER_ERRORS[name] = f"{type(exc).__name__}: {exc}"
        _swallow(f"helper {name}", exc)
        return None


def _helper_reason(name: str) -> str:
    """Why a helper did not load, for the message that hides its section."""
    return _HELPER_ERRORS.get(name, "did not load")


def _drop_empty_rows(frame: pd.DataFrame) -> pd.DataFrame:
    """Remove rows where every value is blank, so downloads have no empty rows."""
    if frame is None or not isinstance(frame, pd.DataFrame) or frame.empty:
        return frame
    d = frame.copy()
    blank = d.apply(lambda col: col.isna() | col.astype(str).str.strip().str.lower().isin(
        ["", "nan", "none", "<na>", "nat"]))
    keep = ~blank.all(axis=1)
    return d.loc[keep].reset_index(drop=True)


def _download_csv(frame: pd.DataFrame) -> bytes:
    """CSV bytes with no all-empty rows and plain line endings."""
    d = _drop_empty_rows(frame)
    return d.to_csv(index=False, lineterminator="\n").encode("utf-8")


from dataclasses import asdict, field

try:
    from finvizfinance.screener.overview import Overview
    FINVIZ_AVAILABLE = True
except ImportError:
    FINVIZ_AVAILABLE = False

# Moved to tools/sec_helpers.py, so the helpers can be tested alone.
from sec_helpers import (
    SEC_HEADERS, CACHE_DIR, stored_data_status, sec_get, annual_facts, fetch_gaap_facts,
)  # noqa: F401
# ==============================================================================
# The score engine lives in tools/scoring.py, so it can be tested on its own.
from scoring import *  # noqa: F401,F403
from scoring import (  # noqa: F401  (private helpers the page still calls)
    _fv_dcf_value, _fv_median, _money, _num, _pct, _revenue_cagr, _sp,
)
from quality_status import (  # noqa: F401
    apply_quality_status, buy_alert_mask, guarded_buy_alerts, enrich_from_archive,
    sell_discipline, is_financial_sector, FINANCIAL_TICKERS, RF_MIN_PCT, RF_MAX_PCT,
)
# The segment and country reading rules live in tools/segment_parse.py, so they
# can be tested on a small made-up 10-K without a browser or a download.
from segment_parse import read_segment_split, SEGMENT_REASONS  # noqa: F401

# ==============================================================================
# THE SEC FILINGS CACHE
# ==============================================================================
# cache/facts_<CIK>.json is not in git: one file per company, about 3 MB each,
# and the SEC answers the same request again for free. That means a fresh clone
# or a restarted host starts empty, and every filing has to be fetched before the
# page can score a name. Two things keep that from being a rebuild chore:
#   * the background fill below, so a cold start warms itself;
#   * tools/warm_cache.py --check, which says how warm the cache is.
# The page never waits for the fill: it starts a thread and draws.
CACHE_MIN_FILES = 600     # below this the cache counts as cold
CACHE_FILL_PER_RUN = 120  # names one background run may fetch, so it cannot run for hours
_CACHE_FILL_STATE = {"started": False, "finished": False, "failed": False}


def facts_cache_count() -> int:
    """How many saved SEC filing files the page can read right now."""
    try:
        return sum(1 for _ in Path(CACHE_DIR).glob("facts_*.json"))
    except OSError:
        return 0


def keep_sec_cache_warm() -> str:
    """Start one background fill when the cache is cold, and say what it found.

    Called on every rerun, so the guard flag stops a second thread in the same
    process. A second process (a second page visit) is safe too: warm_cache
    writes each file to a unique .part name and renames it into place.
    """
    saved = facts_cache_count()
    if saved >= CACHE_MIN_FILES:
        return f"{saved:,} SEC filings saved"
    if os.environ.get("SEC_CACHE_NO_FILL") == "1":
        return f"{saved:,} SEC filings saved; background fill is off for this check"
    if not _CACHE_FILL_STATE["started"]:
        _CACHE_FILL_STATE["started"] = True
        script = Path(__file__).resolve().parent / "tools" / "warm_cache.py"

        def _fill() -> None:
            try:
                proc = subprocess.run(
                    [sys.executable, str(script), "--fill",
                     "--limit", str(CACHE_FILL_PER_RUN)],
                    timeout=1800, check=False,
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                )
                _CACHE_FILL_STATE["failed"] = proc.returncode != 0
            except (OSError, subprocess.SubprocessError) as exc:
                # A read-only or offline deploy cannot fill the cache. That is
                # not a page error: say so in the log and draw with what we have.
                _CACHE_FILL_STATE["failed"] = True
                print(f"note: SEC cache fill stopped: {type(exc).__name__}", flush=True)
            finally:
                _CACHE_FILL_STATE["finished"] = True

        threading.Thread(target=_fill, daemon=True).start()
    # Say what actually happened. The old line promised a background fill even
    # on a host that cannot write a file or reach the SEC.
    if _CACHE_FILL_STATE["finished"] and _CACHE_FILL_STATE["failed"]:
        return (f"{saved:,} SEC filings saved; the refill did not finish (offline or "
                "read-only disk), so some names have no filings on this host")
    if _CACHE_FILL_STATE["finished"]:
        return f"{saved:,} SEC filings saved; a refill run has finished"
    return f"{saved:,} SEC filings saved, filling the rest in the background"


# Errors this session that the page handled and went past. A handled error must
# leave a trace: the count is shown at the foot of the page, and the places that
# caught one are kept with a count each. One place that fails on every name must
# not fill every line; 50 places is the cap. Nothing here raises.
_SWALLOWED: dict = {"count": 0, "places": {}}


def _swallow(where: str, exc: BaseException) -> None:
    """Record one handled error and carry on. This function never raises."""
    try:
        _SWALLOWED["count"] += 1
        places = _SWALLOWED["places"]
        key = f"{type(exc).__name__}: {exc}"[:240]
        seen, n = places.get(where, (key, 0))
        places[where] = (seen if seen == key else f"{seen} / {key}", n + 1)
        while len(places) > 50:
            places.pop(next(iter(places)))
    except Exception:
        return


def _swallowed_lines() -> list[str]:
    """One line per place that caught an error, with how many times."""
    return [f"{where} x{n}: {msg}" for where, (msg, n) in _SWALLOWED["places"].items()]


_SAFE_BUY_HISTORY: dict[str, dict] = {}


def _safe_buy_check_text(res: dict, price: float) -> str:
    """A short safe-buy label for the scan table, from a research result."""
    safe = _num(res.get("refined_safe"))
    if not (np.isfinite(safe) and safe > 0):
        return ""
    label = str(res.get("display_label") or "")
    fails = [str(x) for x in (res.get("hard_failures") or [])]
    other = [x for x in fails if x != "not in the frozen buy zone"]
    if "data conflict" in label:
        return "Data conflict"
    if other:
        return "Blocked - " + other[0]
    if np.isfinite(price) and price > safe:
        return "Wait - above refined"
    if "not in the frozen buy zone" in fails:
        return "Not in buy zone"
    if "clean" in label:
        return "Clean"
    if "low confidence" in label:
        return "Low confidence"
    if "watch" in label:
        return "Watch"
    return ""


def _strict_safe_buy(row) -> tuple[float, str]:
    """Research-only strict limit that can say NO SAFE BUY or WAIT.

    It never raises the frozen safe buy. It caps the limit at 85% of the
    52-week high and at the analyst target with the frozen margin of safety,
    when those fields exist. A dollar limit is returned only when all checks
    pass: price at or below the limit, price above the 200-day average,
    positive 12-1 momentum, P/E at or below 12.5 (earnings yield 8%+), and
    positive ROE. Otherwise the limit is blank and the reason is shown.
    """
    frozen = _num(row.get("Safe Buy / Stop"))
    price = _num(row.get("Price"))
    high = _num(row.get("52W High"))
    if not (np.isfinite(frozen) and frozen > 0 and np.isfinite(price) and price > 0
            and np.isfinite(high) and high > 0):
        return np.nan, "NO CHECK - missing price data"
    cap_high = 0.85 * high
    caps = [frozen, cap_high]
    labels = ["above frozen safe", "near 52W high"]
    fair = _num(row.get("Fair Value"))
    target = _num(row.get("Analyst Target"))
    if np.isfinite(target) and target > 0 and np.isfinite(fair) and fair > 0:
        cap_target = target * (frozen / fair)
        if cap_target > 0:
            caps.append(cap_target)
            labels.append("above analyst-target safe")
    strict_limit = min(caps)
    if price > strict_limit + 1e-9:
        for cap, label in zip(caps, labels):
            if price > cap + 1e-9:
                return np.nan, "NO SAFE BUY - " + label
        return np.nan, "NO SAFE BUY - above strict limit"
    dma = _num(row.get("200-DMA"))
    mom = _num(row.get("12-1M Mom %"))
    if not (np.isfinite(dma) and dma > 0 and np.isfinite(mom)):
        return np.nan, "WAIT - trend data missing"
    if price < dma:
        return np.nan, "WAIT - below 200-DMA"
    if mom <= 0:
        return np.nan, "WAIT - negative 12-1 momentum"
    pe = _num(row.get("P/E"))
    if not (np.isfinite(pe) and pe > 0):
        return np.nan, "WAIT - no P/E"
    if 100.0 / pe < 8.0:
        return np.nan, "WAIT - earnings yield below 8%"
    roe = _num(row.get("ROE %"))
    if not (np.isfinite(roe) and roe > 0):
        return np.nan, "WAIT - ROE not positive"
    return float(strict_limit), "PASS (research)"


def _add_safe_buy_columns(frame: pd.DataFrame) -> pd.DataFrame:
    """Add the research safe buys and short checks to each scan row.

    The frozen Safe Buy / Stop and Status are not changed. The refined check
    uses a bigger margin of safety when the evidence is weaker. The strict
    check also caps the limit at 85% of the 52-week high and the analyst-target
    safe, requires trend and value gates, and returns NO SAFE BUY/WAIT often.
    It reads saved price files only: no network call and no file write.
    """
    if frame is None:
        return frame
    out = frame.copy()
    refined: list[float] = []
    checks: list[str] = []
    strict: list[float] = []
    strict_checks: list[str] = []
    rb = _helper("refined_buyzone")
    sc = _helper("stock_changes")
    for _, row in out.iterrows():
        strict_val, strict_txt = _strict_safe_buy(row)
        strict.append(strict_val)
        strict_checks.append(strict_txt)
        safe = _num(row.get("Safe Buy / Stop"))
        if rb is None or not (np.isfinite(safe) and safe > 0):
            refined.append(np.nan)
            checks.append("")
            continue
        hist = None
        if sc is not None:
            tick = str(row.get("Ticker") or "").strip().upper()
            if tick:
                if tick not in _SAFE_BUY_HISTORY:
                    try:
                        px, _src = sc.load_price_history(tick, allow_network=False)
                        _SAFE_BUY_HISTORY[tick] = (
                            sc.price_changes(px, level=safe) if not px.empty else {})
                    except Exception as exc:
                        _swallow("safe_buy_history", exc)
                        _SAFE_BUY_HISTORY[tick] = {}
                hist = _SAFE_BUY_HISTORY[tick] or None
        try:
            res = rb.evaluate(row, history=hist)
        except Exception as exc:
            _swallow("safe_buy_check", exc)
            refined.append(np.nan)
            checks.append("")
            continue
        val = _num(res.get("refined_safe"))
        refined.append(val if np.isfinite(val) else np.nan)
        checks.append(_safe_buy_check_text(res, _num(row.get("Price"))))
    out["Refined safe buy"] = refined
    out["Safe buy check"] = checks
    out["Strict safe buy"] = strict
    out["Strict check"] = strict_checks
    return out


# 1. PAGE CONFIG & MOBILE STYLING
# ==============================================================================
LOGO_SVG = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" width="100" height="100">'
    '<path d="M16 48 L18 10 L42 28 Z M84 48 L82 10 L58 28 Z" fill="#f4a340"/>'
    '<path d="M22 34 L23 19 L35 28 Z M78 34 L77 19 L65 28 Z" fill="#f7b5b5"/>'
    '<ellipse cx="50" cy="58" rx="38" ry="34" fill="#f4a340"/>'
    '<path d="M13 48 Q30 36 50 49 Q70 36 87 48 Q85 66 68 65 Q57 64 50 56 Q43 64 32 65 Q15 66 13 48 Z" fill="#6b2fb3"/>'
    '<ellipse cx="32" cy="52" rx="9" ry="7" fill="#fff"/><ellipse cx="68" cy="52" rx="9" ry="7" fill="#fff"/>'
    '<circle cx="33" cy="53" r="4" fill="#222"/><circle cx="67" cy="53" r="4" fill="#222"/>'
    '<path d="M45 68 L55 68 L50 74 Z" fill="#d9536f"/>'
    '<path d="M50 74 Q46 82 40 78 M50 74 Q54 82 60 78 M30 72 L6 69 M30 77 L8 82 M70 72 L94 69 M70 77 L92 82" '
    'stroke="#4a2a10" stroke-width="2" fill="none" stroke-linecap="round"/></svg>'
)

if "--scheduled" not in sys.argv and "--whole-market" not in sys.argv:
    st.set_page_config(
        page_title="Stock Genie",
        page_icon=LOGO_SVG,
        layout="centered",
        initial_sidebar_state="auto",
    )

    st.markdown("""
    <style>
        .block-container { padding-top: calc(3.4rem + env(safe-area-inset-top, 0px)); padding-bottom: 2.5rem; padding-left: 0.7rem; padding-right: 0.7rem; max-width: 720px; }
        div[data-testid="stMetricValue"] { font-size: 1.25rem; }
        .stButton>button { width: 100%; border-radius: 10px; font-weight: 600; padding: 0.55rem 0.9rem; }
        div[data-testid="stDataFrame"] td, div[data-testid="stDataFrame"] th { padding: 4px 6px !important; font-size: 0.82rem !important; }
        /* Small text tables that wrap on a phone instead of clipping. */
        .sg-table { width: 100%; border-collapse: collapse; font-size: 0.88rem; line-height: 1.4; margin: 0.3rem 0 0.65rem; }
        .sg-table th, .sg-table td { border: 1px solid rgba(128,128,128,.28); padding: 6px 8px; text-align: left; vertical-align: top; overflow-wrap: break-word; word-break: normal; }
        .sg-table th { background: rgba(128,128,128,.12); font-weight: 600; }
        .sg-table tr:nth-child(even) td { background: rgba(128,128,128,.05); }
        .sg-stats { display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 0.5rem; margin: 0.35rem 0 0.6rem; }
        .sg-stat { border: 1px solid rgba(128,128,128,.25); border-radius: 8px; padding: 0.4rem 0.55rem; }
        .sg-stat .k { font-size: 0.78rem; opacity: .75; line-height: 1.25; }
        .sg-stat .v { font-size: 1.05rem; font-weight: 650; line-height: 1.3; overflow-wrap: anywhere; }
        .sg-hint { display: none; }
        @media (max-width: 760px) {
            .sg-hint { display: block; font-size: 0.8rem; opacity: .8; margin: -0.3rem 0 0.6rem; }
            .block-container { padding-left: 0.6rem; padding-right: 0.6rem; }
            /* Wrap tabs on a phone, so no label is cut off at the edge. */
            div[data-baseweb="tab-list"], div[role="tablist"] {
                flex-wrap: wrap !important; overflow-x: visible !important;
                white-space: normal !important; height: auto !important;
                row-gap: 2px; padding-bottom: 2px;
            }
            div[data-baseweb="tab-list"] [role="tab"], div[role="tablist"] [role="tab"] {
                flex: 0 1 auto !important; min-width: 0 !important;
                white-space: normal !important; height: auto !important;
                line-height: 1.25; padding: 0.36rem 0.42rem !important;
                font-size: 0.81rem !important; text-align: left;
            }
            div[role="tablist"] [role="tab"] p { font-size: 0.81rem !important; line-height: 1.25 !important; }
            /* Help icons get a bigger touch area on a touch screen. */
            [data-testid="stTooltipIcon"] { min-width: 24px; min-height: 24px; display: inline-flex; align-items: center; justify-content: center; }
            /* Wrapped two- and three-column tables: keep the first column wide enough for whole words. */
            .sg-table:not(.sg-cards) { table-layout: fixed; }
            .sg-table:not(.sg-cards) th:first-child, .sg-table:not(.sg-cards) td:first-child { width: 36%; }
            /* On a phone, a cards table stacks each row as one readable card. */
            .sg-table.sg-cards td { overflow-wrap: anywhere; }
            .sg-table.sg-cards, .sg-table.sg-cards tbody, .sg-table.sg-cards tr, .sg-table.sg-cards td { display: block; width: 100%; }
            .sg-table.sg-cards thead { display: none; }
            .sg-table.sg-cards tr { border: 1px solid rgba(128,128,128,.28); border-radius: 8px; padding: 0.45rem 0.6rem; margin: 0 0 0.55rem; background: transparent; }
            .sg-table.sg-cards tr:nth-child(even) td { background: transparent; }
            .sg-table.sg-cards td { border: none; padding: 2px 0; display: flex; gap: 8px; align-items: baseline; }
            .sg-table.sg-cards td::before { content: attr(data-label); flex: 0 0 37%; font-weight: 600; opacity: .75; font-size: 0.78rem; }
            .sg-table.sg-cards td:first-child { display: block; font-weight: 650; font-size: 0.95rem; padding: 0 0 4px; margin-bottom: 3px; border-bottom: 1px solid rgba(128,128,128,.2); }
            .sg-table.sg-cards td:first-child::before { display: none; }
            /* Report tables drawn from markdown wrap inside the screen. */
            div[data-testid="stMarkdownContainer"] table:not(.sg-table) {
                display: table; width: 100% !important; table-layout: fixed;
                border-collapse: collapse; font-size: 0.78rem; line-height: 1.35;
            }
            div[data-testid="stMarkdownContainer"] table:not(.sg-table) th,
            div[data-testid="stMarkdownContainer"] table:not(.sg-table) td {
                padding: 3px 4px !important; white-space: normal !important;
                overflow-wrap: break-word; word-break: normal;
                text-align: left; vertical-align: top;
            }
        }
    </style>
    """, unsafe_allow_html=True)


def _html_cell(value) -> str:
    """One table cell as safe HTML text. A missing value shows a dash."""
    if value is None:
        return "—"
    try:
        if bool(pd.isna(value)):
            return "—"
    except (TypeError, ValueError):
        pass
    return _html.escape(str(value)).replace("\n", "<br>")


def _html_table(frame, cards: bool = False, link_cols: tuple = ()) -> None:
    """Draw a small text table that wraps on a phone and never clips.

    cards=True stacks each row as a card on narrow screens, with the column
    name beside each value. link_cols holds link cells drawn as 'Open filing'.
    """
    if frame is None or frame.empty:
        return
    show = frame.copy()
    for c in show.columns:
        if pd.api.types.is_float_dtype(show[c]):
            show[c] = show[c].round(2)
    cols = [str(c) for c in show.columns]
    cls = "sg-table sg-cards" if cards else "sg-table"
    parts = [f"<table class='{cls}'><thead><tr>"]
    parts += [f"<th>{_html.escape(c)}</th>" for c in cols]
    parts.append("</tr></thead><tbody>")
    for _, row in show.iterrows():
        parts.append("<tr>")
        for c in cols:
            val = row.get(c)
            if c in link_cols and str(val or "").strip() and str(val).strip().lower() != "nan":
                url = _html.escape(str(val).strip(), quote=True)
                cell = f"<a href='{url}' target='_blank' rel='noopener'>Open filing ↗</a>"
            else:
                cell = _html_cell(val)
            parts.append(f"<td data-label='{_html.escape(c, quote=True)}'>{cell}</td>")
        parts.append("</tr>")
    parts.append("</tbody></table>")
    st.markdown("".join(parts), unsafe_allow_html=True)


def _stat_grid(items: list) -> None:
    """Key numbers as a grid: two across on a phone, up to four on a wide screen."""
    parts = ["<div class='sg-stats'>"]
    for name, value in items:
        parts.append("<div class='sg-stat'>"
                     f"<div class='k'>{_html.escape(str(name))}</div>"
                     f"<div class='v'>{_html.escape(str(value))}</div></div>")
    parts.append("</div>")
    st.markdown("".join(parts), unsafe_allow_html=True)


def _swipe_hint() -> None:
    """Tell a phone reader that a wide table scrolls sideways."""
    st.markdown("<div class='sg-hint'>Swipe the table sideways to see more columns.</div>",
                unsafe_allow_html=True)

# ==============================================================================
# 2. CONSTANTS, WEIGHTS, FINANCIAL VALUATION SPECS & CARRIER GATEWAYS
# ==============================================================================
CARRIER_GATEWAYS = {
    "None (Push / Email Only)": "",
    "Verizon (@vtext.com)": "vtext.com",
    "AT&T (@txt.att.net)": "txt.att.net",
    "T-Mobile / Mint (@tmomail.net)": "tmomail.net",
    "US Cellular (@email.uscc.net)": "email.uscc.net",
    "Google Fi (@msg.fi.google.com)": "msg.fi.google.com",
    "Boost Mobile (@sms.myboostmobile.com)": "sms.myboostmobile.com",
    "Cricket (@sms.cricketwireless.net)": "sms.cricketwireless.net",
}

LP_PATTERN = re.compile(
    r"(\bL\.?P\.?\b|\bMLP\b|LIMITED PARTNERSHIP|PARTNERS,\s*L\.?P\.?|ROYALTY TRUST)",
    re.IGNORECASE,
)

def is_partnership_entity(company_name: str, industry: str = "") -> bool:
    text = f"{company_name or ''} {industry or ''}"
    return bool(LP_PATTERN.search(text))

def classify_financial_subsector(ticker: str, industry: str) -> str:
    t = ticker.upper()
    if t in {"SEIC", "BLK", "TROW", "AMP", "RJF", "BEN"}:
        return "Asset & Wealth Management"
    if t in {"AJG", "MMC", "BRO", "AON"}:
        return "Insurance Brokers"
    if t in {"AFL", "MET", "PRU", "UNM"}:
        return "Life & Health Insurance"
    if t in {"JPM", "BAC", "USB", "MTB", "FITB"}:
        return "Banking & Custody"
    if t in {"MA", "V", "AXP", "COF", "DFS", "PYPL", "FI", "FIS", "GPN", "JKHY"}:
        return "Payments & Card Networks"
    ind = (industry or "").lower()
    if any(k in ind for k in ("credit service", "payment", "transaction", "card")):
        return "Payments & Card Networks"
    if "asset" in ind or "wealth" in ind or "capital" in ind:
        return "Asset & Wealth Management"
    if "broker" in ind:
        return "Insurance Brokers"
    if "life" in ind or "health" in ind:
        return "Life & Health Insurance"
    if "bank" in ind or "custody" in ind:
        return "Banking & Custody"
    if any(k in ind for k in ("insur", "property", "casualty", "reinsur")):
        return "P&C Insurance"
    return "Diversified Financials"

def get_secret_default(key: str, fallback: str = "") -> str:
    try:
        if key in st.secrets:
            return str(st.secrets[key])
    except Exception as exc:
        _swallow('get_secret_default', exc)
    return os.environ.get(key, fallback)


# ==============================================================================
# OPTIONAL TAVILY RESEARCH FALLBACK
# ==============================================================================
TAVILY_SEARCH_URL = "https://api.tavily.com/search"
TAVILY_CACHE_TTL_SECONDS = 24 * 60 * 60
# Current-figure sites only. SEC's raw .htm archives return cover-page text, not
# statement figures, so SEC is not in this list.
TAVILY_FINANCE_DOMAINS = ["stockanalysis.com", "macrotrends.net", "finance.yahoo.com"]
# A result older than this many years counts as outdated, not current.
TAVILY_MAX_AGE_YEARS = 2
TAVILY_COVER_PAGE_MARKERS = (
    "indicate by check mark if the registrant is a well-known seasoned issuer",
    "indicate by check mark whether the registrant",
    "indicate the number of shares outstanding",
    "documents incorporated by reference",
    "commission file number",
    "securities registered pursuant to section 12",
    "large accelerated filer",
    "emerging growth company",
)


def _tavily_query(ticker: str, company: str, missing: list) -> str:
    """Name the current year and TTM figures. Old filings do not match these words."""
    year = datetime.date.today().year
    focus = ", ".join(missing[:6])
    return (f"{ticker.upper()} {company} {year} latest TTM financial ratios revenue "
            f"net income {focus}")[:380]


def _tavily_years(text: str) -> set:
    return {int(y) for y in re.findall(r"\b((?:19|20)\d{2})\b", str(text or ""))}


def _tavily_hidden_reason(item: dict) -> str:
    """Say why a result can not answer the question: 'cover page', 'outdated' or ''."""
    text = " ".join(str(item.get(k) or "") for k in ("title", "content"))
    low = text.lower()
    if sum(1 for m in TAVILY_COVER_PAGE_MARKERS if m in low) >= 2:
        return "cover page"
    cutoff = datetime.date.today().year - TAVILY_MAX_AGE_YEARS
    years = _tavily_years(text) | _tavily_years(item.get("url"))
    if years and max(years) < cutoff:
        return "outdated"
    published = re.match(r"\s*((?:19|20)\d{2})", str(item.get("published_date") or ""))
    if published and int(published.group(1)) < cutoff:
        return "outdated"
    return ""


def _tavily_request(payload: dict, key: str, timeout: int = 25):
    """Post one search. Return (payload, "") or (None, error message)."""
    try:
        response = requests.post(
            TAVILY_SEARCH_URL,
            headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
            json=payload, timeout=timeout,
        )
    except requests.RequestException as exc:
        return None, f"Tavily connection error: {exc}"
    if response.status_code != 200:
        # HTTP 432 and 433: the monthly plan is used up. Mark the month as
        # exhausted so the app stops sending requests; the month key turns
        # over on the first of the next month (UTC) and research resumes.
        if response.status_code in (432, 433):
            tb = _helper("tavily_budget")
            if tb is not None:
                try:
                    tb.mark_exhausted()
                except Exception as exc:
                    _swallow('_tavily_request', exc)
        detail = "Tavily request failed"
        try:
            detail = response.json().get("detail", detail)
        except Exception as exc:
            _swallow('_tavily_request', exc)
        return None, f"{detail} (HTTP {response.status_code})"
    try:
        return response.json(), ""
    except Exception as exc:
        return None, f"Tavily returned an unreadable response: {exc}"


def tavily_research_missing_data(ticker: str, company: str, missing_inputs: str,
                                 api_key: str, max_results: int = 5) -> dict:
    """Find current public sources for missing inputs; never silently writes web
    values into the scoring model. Web snippets require verification against
    filings. Outdated filings and cover-page-only text are dropped. At most two
    basic searches are made per ticker per 24h cache window.
    """
    key = (api_key or "").strip()
    if not key:
        return {"ok": False, "message": "Add a Tavily API key to enable web research.", "results": []}
    missing = [x.strip() for x in str(missing_inputs or "").split(";") if x.strip()]
    if not missing or missing == ["No key missing inputs detected"]:
        return {"ok": True, "message": "No missing inputs were listed by the scanner.", "results": []}

    # Keep the query focused to limit credit use and avoid searching for every
    # individual field. The 24-hour cache is keyed by ticker + query + domains,
    # not API key.
    limit = max(1, min(int(max_results), 5))
    query = _tavily_query(ticker, company, missing)
    cache_id = hashlib.sha256(
        f"{ticker.upper()}|{query}|{','.join(TAVILY_FINANCE_DOMAINS)}".encode()).hexdigest()[:24]
    cache_path = CACHE_DIR / f"tavily_{cache_id}.json"
    try:
        if cache_path.exists() and (time.time() - cache_path.stat().st_mtime) < TAVILY_CACHE_TTL_SECONDS:
            cached = json.loads(cache_path.read_text(encoding="utf-8"))
            cached["cached"] = True
            return cached
    except Exception as exc:
        _swallow('tavily_research_missing_data', exc)

    results: list = []
    hidden = 0
    credits = 0
    tb = _helper("tavily_budget")
    # First try the current-figure sites. If they have no usable page, one more
    # basic search without the domain filter keeps small caps covered.
    for include_domains in (list(TAVILY_FINANCE_DOMAINS), []):
        # Stop before spending past the monthly cap (950 of 1,000 credits,
        # keeping a 50-credit reserve). The guard resets on the 1st (UTC).
        if tb is not None:
            try:
                if not tb.can_spend(1):
                    msg = ("Tavily is paused for this month: " + tb.status_line() +
                           " No request was sent.")
                    if results:
                        break
                    return {"ok": False, "message": msg, "results": []}
            except Exception as exc:
                _swallow('tavily_research_missing_data', exc)
        payload = {"query": query, "topic": "finance", "search_depth": "basic",
                   "max_results": limit * 2 if include_domains else max(limit, 5),
                   "include_answer": False, "include_raw_content": False}
        if include_domains:
            payload["include_domains"] = include_domains
        data, error = _tavily_request(payload, key)
        if data is None:
            if results:
                break
            return {"ok": False, "message": error, "results": []}
        got = int((data.get("usage") or {}).get("credits") or 0)
        credits += got
        if got > 0 and tb is not None:
            try:
                tb.record(got)
            except Exception as exc:
                _swallow('tavily_research_missing_data', exc)
        for item in data.get("results", []):
            entry = {
                "title": str(item.get("title") or "Untitled source")[:240],
                "url": str(item.get("url") or ""),
                "content": str(item.get("content") or "")[:1800],
                "score": item.get("score"),
                "published_date": item.get("published_date"),
            }
            if _tavily_hidden_reason(entry):
                hidden += 1
                continue
            results.append(entry)
        if len(results) >= limit:
            break

    seen, unique = set(), []
    for item in results:
        url = item["url"]
        if url and url in seen:
            continue
        seen.add(url)
        unique.append(item)
    results = unique[:limit]

    if results:
        message = ("Current research results found. Verify every figure in the "
                   "latest 10-K or 10-Q before using it.")
    else:
        message = ("No current page with statement figures was found. "
                   "Open the latest 10-K on SEC EDGAR directly.")
    result = {"ok": True, "message": message, "results": results, "hidden": hidden,
              "cached": False, "credits": credits or None}
    if results:
        try:
            cache_path.write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")
        except Exception as exc:
            _swallow('tavily_research_missing_data', exc)
    return result


def render_tavily_research(result: dict) -> None:
    """Render research leads without presenting snippets as verified facts."""
    if not result:
        return
    if not result.get("ok"):
        st.warning(result.get("message", "Tavily research unavailable."))
        return
    st.caption(result.get("message", ""))
    if result.get("hidden"):
        st.caption(f"{result['hidden']} outdated or SEC cover-page result(s) were hidden.")
    if not result.get("results"):
        return
    if result.get("cached"):
        st.caption("Using the 24-hour cached search; no new Tavily request was made.")
    elif result.get("credits") is not None:
        st.caption(f"Tavily reported {result['credits']} credit(s) used.")
    for i, item in enumerate(result.get("results", []), 1):
        title = item.get("title") or "Source"
        url = item.get("url") or ""
        st.markdown(f"**{i}. [{title}]({url})**" if url else f"**{i}. {title}**")
        if item.get("published_date"):
            st.caption(f"Published: {item['published_date']}")
        if item.get("content"):
            st.write(item["content"])


# --- Display-only estimate: the score as if the web numbers were true --------
# Nothing here writes a web value into the score, the ranking or the alerts.
TAVILY_SCORE_FIELDS = {
    "ROE": ("roe", "pct", ("return on equity", r"\broe\b")),
    "ROA": ("roa", "pct", ("return on assets", r"\broa\b")),
    "Net income": ("net_income", "money", ("net income", "net earnings", "net profit")),
    "FCF": ("fcf", "money", ("free cash flow",)),
    "Debt": ("total_debt", "money", ("total debt",)),
    "Cash": ("total_cash", "money", ("cash and short-term investments",
                                       "cash and equivalents", "total cash")),
    "EBITDA": ("ebitda", "money", ("ebitda",)),
    "EPS growth": ("eps_growth", "pct", ("eps growth", "earnings per share growth")),
    "Revenue growth": ("rev_growth", "pct", ("revenue growth", "sales growth")),
    "Gross margin": ("gross_margin", "pct", ("gross margin",)),
    "Operating margin": ("op_margin", "pct", ("operating margin",)),
    "Payout ratio": ("payout_ratio", "pct", ("payout ratio",)),
    "200-DMA": ("dma_200", "price", (r"200[- ]day (?:moving average|sma|dma)", r"200[- ]dma")),
}
_TAVILY_NUMBER_RE = re.compile(
    r"(-)?\s*[$\u20ac\u00a3]?\s*(\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?)\s*"
    r"(%|thousand|million|billion|trillion|k|m|b|t)?",
    re.IGNORECASE,
)
_TAVILY_SCALES = {"k": 1e3, "thousand": 1e3, "m": 1e6, "million": 1e6,
                  "b": 1e9, "billion": 1e9, "t": 1e12, "trillion": 1e12}


def _tavily_read_number(text: str, kind: str):
    """Read one number of the given kind. None when the text is not clear enough.

    A year between the label and the value is skipped ("Gross margin (2026)"),
    and an impossible percent is refused, so a year can never become a margin.
    """
    for m in _TAVILY_NUMBER_RE.finditer(str(text or "")):
        try:
            value = float(m.group(2).replace(",", ""))
        except ValueError as exc:
            _swallow('_tavily_read_number', exc)
            continue
        unit = (m.group(3) or "").lower()
        if m.group(1):
            value = -value
        is_year = not m.group(1) and 1900 <= abs(value) <= 2100 and unit in ("", "k", "m", "b", "t")
        if kind == "pct":
            if is_year and unit != "%":
                continue
            pct = value / 100.0 if (unit == "%" or abs(value) > 1.5) else value
            if abs(pct) <= 5.0:
                return pct
            continue
        if kind == "money":
            scale = _TAVILY_SCALES.get(unit)
            if scale:
                return value * scale
            if abs(value) >= 1e5 and not is_year:
                return value
            continue
        if kind == "price":
            if not unit and 0.5 <= abs(value) <= 100000 and not is_year:
                return value
            continue
    return None


def _tavily_first_values(research: dict, patterns: tuple, kind: str) -> list:
    """First number after each label hit, one per result, best result first."""
    values = []
    for item in research.get("results", []):
        text = f"{item.get('title', '')}. {str(item.get('content') or '')}"
        hits = sorted((m for pat in patterns for m in re.finditer(pat, text, re.IGNORECASE)),
                      key=lambda m: m.start())
        for hit in hits:
            value = _tavily_read_number(text[hit.end():hit.end() + 90], kind)
            if value is not None:
                values.append((value, item))
                break
    return values


def _tavily_fmt(value: float, kind: str) -> str:
    if kind == "pct":
        return f"{value * 100:.2f}%"
    if kind == "price":
        return f"${value:,.2f}"
    for cut, suffix in ((1e12, "T"), (1e9, "B"), (1e6, "M"), (1e3, "K")):
        if abs(value) >= cut:
            return f"${value / cut:,.2f}{suffix}"
    return f"${value:,.0f}"


def _tavily_host(url: str) -> str:
    parts = str(url or "").split("/")
    return parts[2].replace("www.", "") if len(parts) > 2 and parts[2] else str(url or "")


def tavily_estimate_score(res: dict, research: dict) -> dict:
    """Re-run the scorer with the numbers found on the web, for display only.

    The audit dict is not changed. A filled input is used only when one clear
    number follows its label on a result page.
    """
    if not res or not research or not research.get("ok") or not research.get("results"):
        return {}
    fund = res.get("_fundamentals")
    if not isinstance(fund, dict):
        return {"note": "This audit has no saved input data, so no estimate can be made. Run the audit again."}
    missing = [x.strip() for x in str(res.get("Data Quality / Missing Inputs", "")).split(";") if x.strip()]
    updates, used, wanted, conflicts = {}, [], 0, 0
    for raw in missing:
        base = raw.split(" (")[0].replace(" unavailable", "").strip()
        spec = TAVILY_SCORE_FIELDS.get(base)
        if not spec:
            continue
        wanted += 1
        field, kind, patterns = spec
        values = _tavily_first_values(research, patterns, kind)
        if not values:
            continue
        value, item = values[0]
        differs = any(abs(v - value) > abs(value) * 0.05 for v, _ in values[1:])
        conflicts += 1 if differs else 0
        updates[field] = value
        used.append({"Input": base, "Value used": _tavily_fmt(value, kind),
                     "Source": _tavily_host(item.get("url")), "Check": "differs" if differs else ""})
    if not updates:
        return {"wanted": wanted, "used": [], "note": ""}
    try:
        shadow = score_stock(Fundamentals(**{**fund, **updates}))
    except Exception as exc:
        return {"note": f"The score could not be re-run with these values: {exc}"}
    return {"score": shadow.composite, "base": _num(res.get("Composite Score"), 0.0),
            "coverage": shadow.evidence_coverage * 100.0, "used": used, "wanted": wanted,
            "total": len(missing), "conflicts": conflicts, "note": ""}


def render_tavily_estimate(est: dict) -> None:
    if not est:
        return
    if est.get("note"):
        st.caption(est["note"])
        return
    if not est.get("used"):
        st.caption("The results held no usable numbers, so there is no estimate of the score.")
        return
    delta = est["score"] - est.get("base", 0.0)
    c1, c2, c3 = st.columns(3)
    c1.metric("Score with web data", f"{est['score']}/100", f"{delta:+.1f} vs now")
    c2.metric("Data coverage", f"{est['coverage']:.0f}%")
    c3.metric("Inputs read", f"{len(est['used'])} of {est.get('total', est['wanted'])} missing")
    st.dataframe(pd.DataFrame(est["used"]), width="stretch", hide_index=True)
    st.caption("Estimate only. These web numbers are not used in the score, the ranking "
               "or the alerts. Check every value in the latest 10-K.")
    if est.get("conflicts"):
        st.caption(f"{est['conflicts']} input(s) show a different value on another page (marked 'differs').")

# SEC asks for a real contact address: set SEC_CONTACT_EMAIL in secrets or the environment.
SEC_HEADERS["User-Agent"] = ("InstitutionalStockScanner " + (str(get_secret_default(
    'SEC_CONTACT_EMAIL', '') or '').strip() or 'research@example.com'))

# ==============================================================================
# FORWARD TRACK RECORD (the real test of the live composite score)
# ==============================================================================
SCAN_LOG = CACHE_DIR / "scan_log.csv"

def read_scan_log() -> pd.DataFrame:
    return (pd.read_csv(SCAN_LOG, dtype={"Date": str}, keep_default_na=False, na_values=[""])
            if SCAN_LOG.exists() else pd.DataFrame())

def merge_scan_log(new: pd.DataFrame) -> None:
    """One snapshot per name, day and scoring version; the first is kept.

    The scan now runs in three parts a day, so the key must include the ticker.
    With only (day, version) the second and third parts were dropped.
    """
    old = read_scan_log()
    if not old.empty:
        seen = set(zip(old["Date"], old["Version"], old["Ticker"].astype(str).str.upper()))
        keep = [k not in seen
                for k in zip(new["Date"], new["Version"], new["Ticker"].astype(str).str.upper())]
        new = new[keep]
    merged = pd.concat([old, new], ignore_index=True)
    if {"Rank", "Composite Score", "Date"} <= set(merged.columns):
        # Rank is per slice inside each run, so a day held three rank 1 rows.
        merged = merged.sort_values(["Date", "Composite Score"], ascending=[True, False])
        merged["Rank"] = merged.groupby("Date").cumcount() + 1
    merged.to_csv(SCAN_LOG, index=False)

def log_scan(df: pd.DataFrame) -> None:
    # "Fair Value Methods" is a list of rows, not a number, so keep it out of the CSV.
    extra = [c for c in df.columns
             if ("target" in c.lower() or "fair" in c.lower())
             and c != "Fair Value Methods"]
    # Keep the two fields the buy-zone rule needs, so a saved row can be
    # re-scored and audited later without a new scan.
    extra += [c for c in ("Quality Score", "Quality Gate", "Safe Buy / Stop", "Entity Type",
                          "Action", "Sell Reason", "Accounting", "ROIC Spread %", "Gates",
                          "FCF/EV %", "EV / EBIT", "Sector", "Industry")
              if c in df.columns and c not in extra]
    snap = df[["Rank", "Ticker", "Composite Score", "Price", "Bucket", "Status"] + extra].copy()
    snap.insert(0, "Date", datetime.date.today().isoformat())
    snap["Version"] = SCORING_VERSION
    try:
        merge_scan_log(snap)
    except Exception as ex:
        print(f"Scan log not saved: {ex}")

SELL_LOG = CACHE_DIR / "sell_log.csv"

def read_sell_log() -> pd.DataFrame:
    return (pd.read_csv(SELL_LOG, dtype={"Date": str}, keep_default_na=False, na_values=[""])
            if SELL_LOG.exists() else pd.DataFrame())

def merge_sell_log(new: pd.DataFrame) -> None:
    try:
        pd.concat([read_sell_log(), new]).drop_duplicates(["Date", "Ticker"]).to_csv(SELL_LOG, index=False)
    except Exception as ex:
        print(f"Sell log not saved: {ex}")

def log_sell(ticker: str, price: float, action: str) -> None:
    merge_sell_log(pd.DataFrame([{"Date": datetime.date.today().isoformat(), "Ticker": ticker,
                                  "Price": price, "Action": action}]))

def evaluate_signals(scans: pd.DataFrame, sells: pd.DataFrame) -> pd.DataFrame:
    """What happened 1, 3 and 12 months after each buy or sell signal, against SPY."""
    sig = []
    if not scans.empty:
        # The track record counts only buy signals that pass the current guard.
        try:
            b = guarded_buy_alerts(scans)
        except Exception as exc:
            _swallow('evaluate_signals_guard', exc)
            b = scans.iloc[0:0]
        if not b.empty:
            sig.append(b[["Date", "Ticker"]].assign(Signal="Buy"))
    if not sells.empty:
        sig.append(sells[["Date", "Ticker"]].assign(Signal="Sell"))
    if not sig:
        return pd.DataFrame()
    sig = pd.concat(sig).sort_values("Date")
    sig = sig[~sig.assign(M=sig["Date"].str[:7]).duplicated(["M", "Ticker", "Signal"])]  # once a month
    px = {}
    for t in set(sig["Ticker"]) | {"SPY"}:
        try:
            h = yf.Ticker(t).history(period="5y")["Close"].dropna()
            if not h.empty:
                h.index = h.index.tz_localize(None)
                px[t] = h
        except Exception as exc:
            _swallow('evaluate_signals', exc)

    def fwd(t, date, days):
        h = px.get(t)
        if h is None:
            return np.nan
        a = h[h.index > pd.Timestamp(date)]
        return (a.iloc[days] / a.iloc[0] - 1) * 100 if len(a) > days else np.nan

    rows = []
    for kind, g in sig.groupby("Signal"):
        for label, days in (("1 month", 21), ("3 months", 63), ("12 months", 252)):
            x = pd.Series([fwd(t, d, days) - fwd("SPY", d, days) for t, d in zip(g["Ticker"], g["Date"])],
                          dtype=float).dropna()
            if len(x):
                rows.append({"Signal": kind, "After": label, "Count": len(x),
                             "Average vs SPY %": round(x.mean(), 1), "Beat SPY %": round((x > 0).mean() * 100)})
    return pd.DataFrame(rows)

def evaluate_scan_log(log: pd.DataFrame, min_days: int = 30) -> pd.DataFrame:
    """Return since each saved scan: top 10 vs everything scanned vs SPY."""
    cutoff = (datetime.date.today() - datetime.timedelta(days=min_days)).isoformat()
    old = log[log["Date"] <= cutoff]
    if old.empty:
        return pd.DataFrame()
    px = {}
    for t in set(old["Ticker"]) | {"SPY"}:
        try:
            h = yf.Ticker(t).history(period="5y")["Close"].dropna()
            if not h.empty:
                h.index = h.index.tz_localize(None)
                px[t] = h
        except Exception as exc:
            _swallow('evaluate_scan_log', exc)

    def since(t, date):
        h = px.get(t)
        if h is None or h.empty:
            return np.nan
        after = h[h.index > pd.Timestamp(date)]  # first close after the scan day
        return (h.iloc[-1] / after.iloc[0] - 1) * 100 if len(after) else np.nan

    rows = []
    for (date, ver), g in old.groupby(["Date", "Version"]):
        r = pd.Series([since(t, date) for t in g.sort_values("Rank")["Ticker"]], dtype=float)
        rows.append({"Scan": date, "Version": ver, "Stocks": len(g), "Missing prices": int(r.isna().sum()),
                     "Top 10 %": round(r.head(10).mean(), 1), "All scanned %": round(r.mean(), 1),
                     "SPY %": round(since("SPY", date), 1),
                     "Top 10 minus all %": round(r.head(10).mean() - r.mean(), 1)})
    return pd.DataFrame(rows)

# ==============================================================================
# 2B. MACRO MARKET FORECASTER & BUBBLE REGIME RADAR
# ==============================================================================
_SUBUNITS = {"GBp": ("GBP", 0.01), "GBX": ("GBP", 0.01), "ZAc": ("ZAR", 0.01), "ILA": ("ILS", 0.01)}

def _fx_multiplier_live(fin_ccy: str, px_ccy: str):
    """Multiply an amount in the reporting currency by this to get the share-price currency.
    Uses the latest Yahoo exchange rate; None if no rate can be found."""
    fb, fs = _SUBUNITS.get(fin_ccy, (fin_ccy, 1.0))
    pb, ps = _SUBUNITS.get(px_ccy, (px_ccy, 1.0))
    if fb == pb:
        return fs / ps
    for pair, inverse in ((f"{fb}{pb}=X", False), (f"{pb}{fb}=X", True)):
        try:
            c = yf.Ticker(pair).history(period="5d")["Close"].dropna()
            if len(c) and float(c.iloc[-1]) > 0:
                rate = 1.0 / float(c.iloc[-1]) if inverse else float(c.iloc[-1])
                return rate * fs / ps
        except Exception as exc:
            _swallow('fx_multiplier', exc)
    return None


@st.cache_data(ttl=21600, show_spinner=False)
def _cached_fx_multiplier(fin_ccy: str, px_ccy: str):
    return _fx_multiplier_live(fin_ccy, px_ccy)


def fx_multiplier(fin_ccy: str, px_ccy: str, fresh: bool = False):
    """Cached FX rate for page views; a live scan asks Yahoo again."""
    return (_fx_multiplier_live(fin_ccy, px_ccy) if fresh
            else _cached_fx_multiplier(fin_ccy, px_ccy))

def current_rf_pct() -> float:
    """Latest 10Y Treasury yield (%); unavailable rather than a stale fixed proxy."""
    try:
        v = float(fetch_macro_regime().get("y10"))
        return v if RF_MIN_PCT <= v <= RF_MAX_PCT else np.nan
    except Exception as exc:
        _swallow('current_rf_pct', exc)
        return np.nan

@st.cache_data(ttl=900, show_spinner=False)
def fetch_macro_regime() -> dict:
    # 1. US Treasury Yield Curve (10Y, 2Y, 3M)
    y10, y2, y3m, was_inv, as_of = np.nan, np.nan, np.nan, False, datetime.date.today().isoformat()
    try:
        yr = datetime.date.today().year
        for try_yr in (yr, yr - 1):
            t_url = (
                f"https://home.treasury.gov/resource-center/data-chart-center/interest-rates/"
                f"daily-treasury-rates.csv/{try_yr}/all?type=daily_treasury_yield_curve&field_tdr_date_value={try_yr}&page&_format=csv"
            )
            tr = requests.get(t_url, headers={"User-Agent": "Mozilla/5.0"}, timeout=6)
            if tr.status_code == 200 and "10 Yr" in tr.text and "2 Yr" in tr.text:
                t_df = pd.read_csv(io.StringIO(tr.text))
                if not t_df.empty and "10 Yr" in t_df.columns and "2 Yr" in t_df.columns:
                    if "Date" in t_df.columns:
                        t_df["_dt"] = pd.to_datetime(t_df["Date"], errors="coerce")
                        t_df = t_df.dropna(subset=["_dt"]).sort_values("_dt")
                        as_of = str(t_df.iloc[-1]["Date"])
                    latest = t_df.iloc[-1]
                    y10 = float(latest["10 Yr"])
                    y2 = float(latest["2 Yr"])
                    if "3 Mo" in t_df.columns and pd.notna(latest["3 Mo"]):
                        y3m = float(latest["3 Mo"])
                    recent_6m = t_df.tail(130)
                    was_inv = bool(((recent_6m["10 Yr"] - recent_6m["2 Yr"]) < 0).any())
                    break
    except Exception as exc:
        _swallow('fetch_macro_regime', exc)

    # 2. World Bank Nominal US GDP ($ Trillions)
    gdp_t = np.nan
    try:
        wb = requests.get(
            "https://api.worldbank.org/v2/country/USA/indicator/NY.GDP.MKTP.CD?format=json&per_page=5",
            timeout=5,
        )
        if wb.status_code == 200:
            rows = wb.json()[1]
            for r in rows:
                if r.get("value"):
                    gdp_t = round(float(r["value"]) / 1e12, 2)
                    break
    except Exception as exc:
        _swallow('fetch_macro_regime', exc)

    # 3. Wilshire 5000 (^W5000), VIX (^VIX), HYG/IEF Credit Ratio, S&P 500 & SPY Earnings Yield
    w5000, vix_val, hyg_ief_chg, sp_price, sp_dma200, spy_pe = (np.nan, np.nan, np.nan, np.nan, np.nan, np.nan)
    try:
        w_hist = yf.Ticker("^W5000").history(period="1mo")
        if not w_hist.empty:
            w5000 = float(w_hist["Close"].dropna().iloc[-1])
    except Exception as exc:
        _swallow('fetch_macro_regime', exc)
    vix_source = "Yahoo"
    try:
        v_hist = yf.Ticker("^VIX").history(period="1mo")
        if not v_hist.empty:
            vix_val = float(v_hist["Close"].dropna().iloc[-1])
    except Exception as exc:
        _swallow('fetch_macro_regime', exc)

    # 3b. FRED high-yield spread for context, and FRED VIX only as a fallback
    # when Yahoo has no VIX value. HY OAS does not enter the regime or cash cushion.
    hy_oas, hy_oas_chg, hy_oas_date = np.nan, np.nan, ""
    ms = _helper("market_signals")
    if ms is not None:
        try:
            hy = ms.fetch_fred_latest("BAMLH0A0HYM2")
            hy_oas = float(hy.get("value"))
            hy_oas_chg = float(hy.get("change"))
            hy_oas_date = str(hy.get("date") or "")
        except Exception as exc:
            _swallow('fetch_macro_regime', exc)
        if not np.isfinite(vix_val):
            try:
                vx = ms.fetch_fred_latest("VIXCLS")
                if np.isfinite(float(vx.get("value"))):
                    vix_val = float(vx["value"])
                    vix_source = f"FRED ({vx.get('date', '')})"
            except Exception as exc:
                _swallow('fetch_macro_regime', exc)
    if not np.isfinite(vix_val):
        vix_source = "N/A"
    try:
        hyg_h = yf.Ticker("HYG").history(period="3mo")["Close"].dropna()
        ief_h = yf.Ticker("IEF").history(period="3mo")["Close"].dropna()
        n_pair = min(len(hyg_h), len(ief_h))
        if n_pair >= 21:
            ratio = hyg_h.tail(n_pair).values / np.maximum(ief_h.tail(n_pair).values, 0.01)
            hyg_ief_chg = float(((ratio[-1] - ratio[-21]) / ratio[-21]) * 100.0)
    except Exception as exc:
        _swallow('fetch_macro_regime', exc)
    try:
        sp_h = yf.Ticker("^GSPC").history(period="1y")["Close"].dropna()
        if not sp_h.empty:
            sp_price = float(sp_h.iloc[-1])
            sp_dma200 = float(sp_h.tail(200).mean())
    except Exception as exc:
        _swallow('fetch_macro_regime', exc)
    try:
        spy_info = yf.Ticker("SPY").info or {}
        if spy_info.get("trailingPE") and float(spy_info["trailingPE"]) > 0:
            spy_pe = float(spy_info["trailingPE"])
    except Exception as exc:
        _swallow('fetch_macro_regime', exc)

    mkt_cap_t = w5000 / 1000.0 if np.isfinite(w5000) else np.nan
    buffett_pct = round((mkt_cap_t / gdp_t) * 100.0, 1) if np.isfinite(mkt_cap_t) and np.isfinite(gdp_t) and gdp_t > 0 else np.nan
    spread_10_2 = round(y10 - y2, 2) if np.isfinite(y10) and np.isfinite(y2) else np.nan
    spread_10_3m = round(y10 - y3m, 2) if np.isfinite(y10) and np.isfinite(y3m) else np.nan
    spy_ey = round((1.0 / spy_pe) * 100.0, 2) if np.isfinite(spy_pe) and spy_pe > 0 else np.nan
    erp_pct = round(spy_ey - y10, 2) if np.isfinite(spy_ey) and np.isfinite(y10) else np.nan
    sp_vs_dma = round(((sp_price - sp_dma200) / sp_dma200) * 100.0, 1) if np.isfinite(sp_price) and np.isfinite(sp_dma200) and sp_dma200 > 0 else np.nan

    b_stat = ("Cheap" if buffett_pct < 85 else ("Fair" if buffett_pct < 135 else ("Stretched" if buffett_pct < 200 else "Playing w/ Fire (200%+)"))) if np.isfinite(buffett_pct) else "N/A"
    c_stat = ("Inverted" if (spread_10_2 < 0 or spread_10_3m < 0) else ("Un-Inverting Caution" if (was_inv and spread_10_2 <= 0.65) else ("Normal" if spread_10_2 >= 0.25 else "Flat"))) if np.isfinite(spread_10_2) else "N/A"
    cr_stat = ("Credit Stress" if ((np.isfinite(hyg_ief_chg) and hyg_ief_chg <= -2.0) or (np.isfinite(vix_val) and vix_val >= 28)) else ("Caution" if ((np.isfinite(hyg_ief_chg) and hyg_ief_chg <= -0.75) or (np.isfinite(vix_val) and vix_val >= 21)) else ("Calm Risk-On" if np.isfinite(hyg_ief_chg) and np.isfinite(vix_val) else "N/A")))
    e_stat = ("Negative ERP" if erp_pct < 0 else ("Tight ERP" if erp_pct < 1.2 else "Healthy ERP")) if np.isfinite(erp_pct) else "N/A"

    pts = 0
    dangers = 0
    macro_checks = [
        (np.isfinite(buffett_pct), buffett_pct < 85, buffett_pct >= 200),
        (np.isfinite(spread_10_2) and np.isfinite(spread_10_3m), spread_10_2 >= 0.25 and not was_inv, spread_10_2 < 0 or spread_10_3m < 0),
        (np.isfinite(hyg_ief_chg) and np.isfinite(vix_val), hyg_ief_chg > -0.75 and vix_val < 21, hyg_ief_chg <= -2.0 or vix_val >= 28),
        (np.isfinite(erp_pct), erp_pct >= 1.2, erp_pct < 0),
    ]
    for available, cond_b, cond_d in macro_checks:
        if not available:
            continue
        if cond_d:
            pts -= 2
            dangers += 1
        elif cond_b:
            pts += 1

    # One stretched valuation costs one point, not one point for every check.
    if np.isfinite(buffett_pct) and 135 <= buffett_pct < 200:
        pts -= 1

    available_macro_checks = sum(1 for x in macro_checks if x[0])
    if available_macro_checks < 3:
        regime, guidance = "Insufficient Macro Data", "Macro inputs are incomplete; no regime call is made. Refresh data before using this panel."
    elif dangers >= 2 or pts <= -4:
        regime, guidance = "Defensive / Bubble Alert", "Require wide Safe Buy margins, avoid chasing momentum above targets, hold cash cushion."
    elif dangers == 1 or pts <= -1:
        regime, guidance = "Late-Cycle Caution", "Favor discounted Core Quality stocks inside their Safe Buy Zone with clean volume support."
    elif pts >= 2:
        regime, guidance = "Risk-On / Favorable", "Macro tailwind supports high-ROIC compounders that have data for at least 9 of the 16 tests, which is the minimum for a comparable score."
    else:
        regime, guidance = "Balanced / Selective", "Stay disciplined on Safe Buy Targets and accruals quality."

    return {
        "regime": regime,
        "guidance": guidance,
        "buffett_pct": buffett_pct,
        "buffett_status": b_stat,
        "mkt_cap_t": round(mkt_cap_t, 1) if np.isfinite(mkt_cap_t) else np.nan,
        "gdp_t": gdp_t,
        "y10": round(y10, 2) if np.isfinite(y10) else np.nan,
        "y2": round(y2, 2) if np.isfinite(y2) else np.nan,
        "spread_10_2": spread_10_2,
        "spread_10_3m": spread_10_3m,
        "curve_status": c_stat,
        "vix": round(vix_val, 1),
        "vix_source": vix_source,
        "hy_oas": round(hy_oas, 2) if np.isfinite(hy_oas) else np.nan,
        "hy_oas_chg": round(hy_oas_chg, 2) if np.isfinite(hy_oas_chg) else np.nan,
        "hy_oas_date": hy_oas_date,
        "hyg_ief_chg": round(hyg_ief_chg, 2),
        "credit_status": cr_stat,
        "erp_pct": erp_pct,
        "erp_status": e_stat,
        "sp_vs_dma": sp_vs_dma,
        "as_of": as_of,
    }

# ==============================================================================
# 3. SEC EDGAR & UNIVERSE DISCOVERY HELPERS
# ==============================================================================
def _load_sec_cik_map_live() -> dict:
    try:
        r = requests.get("https://www.sec.gov/files/company_tickers.json", headers=SEC_HEADERS, timeout=10)
        if r.status_code == 200:
            data = r.json()
            return {v["ticker"].upper(): str(v["cik_str"]).zfill(10) for v in data.values()}
    except Exception as exc:
        _swallow('load_sec_cik_map', exc)
    return {}


def _saved_cik_map() -> dict:
    """Ticker to CIK from saved repo files, used when SEC's list cannot be read."""
    out: dict[str, str] = {}
    root_dir = Path(__file__).resolve().parent
    for path, tcol, ccol in ((root_dir / "data" / "wide_screen.csv", "ticker", "cik"),
                             (root_dir / "sp500_membership.csv", "ticker", "cik")):
        if not path.exists():
            continue
        try:
            d = pd.read_csv(path, usecols=[tcol, ccol], dtype=str, keep_default_na=False)
        except Exception as exc:
            _swallow("saved_cik_map", exc)
            continue
        for t, c in zip(d[tcol], d[ccol]):
            key = str(t).strip().upper().replace(".", "-").replace("/", "-")
            digits = re.sub(r"\D", "", str(c or ""))
            if key and digits:
                out[key] = digits.zfill(10)
    return out


def _build_sec_cik_map() -> dict:
    """Saved repo CIKs first, then the live SEC list for names not yet saved.

    The saved list keeps the CIK that has the company's history. SEC's current
    ticker list can map a long-lived ticker to a new holding company (XOM in
    2026), which has no annual facts. A blocked SEC call still leaves CIKs.
    """
    out = _saved_cik_map()
    live = _load_sec_cik_map_live()
    for ticker, cik in (live or {}).items():
        out.setdefault(ticker, cik)
    return out


@st.cache_data(ttl=86400, show_spinner=False)
def _cached_load_sec_cik_map() -> dict:
    return _build_sec_cik_map()


def load_sec_cik_map(fresh: bool = False) -> dict:
    """Ticker to CIK map. A live scan refreshes SEC's list and keeps the saved fallback."""
    return _build_sec_cik_map() if fresh else _cached_load_sec_cik_map()

def _norm_issuer_name(raw: str) -> str:
    txt = re.sub(r"[^A-Z0-9 ]", " ", (raw or "").upper())
    txt = re.sub(r"\b(INC|INCORPORATED|CORP|CORPORATION|CO|COMPANY|LTD|LIMITED|PLC|NV|SA|SE|AG|GROUP|HOLDINGS|HOLDING|THE|OF|AND|CLASS|CL|SHS|NEW|ADR|ORD)\b", " ", txt)
    return re.sub(r"\s+", " ", txt).strip()

def _overlap_key(ticker) -> str:
    """Ticker form used by the saved overlap file: BRK.B, BRK/B -> BRK-B."""
    return str(ticker or "").strip().upper().replace(".", "-").replace("/", "-")


def _fund_overlap_all() -> dict:
    """Saved ticker -> manager overlap rows from data/smart_money_overlap.csv.gz."""
    sm = _helper("smart_money")
    if sm is None:
        return {}
    try:
        data = sm.load_overlap()
    except Exception as exc:
        _swallow("fund_overlap_load", exc)
        return {}
    return data if isinstance(data, dict) else {}


def _tracked_fund_count() -> int:
    sm = _helper("smart_money")
    try:
        return len(sm.INVESTORS) if sm is not None else 6
    except Exception:
        return 6


def _overlap_fund_meta(sm) -> dict:
    """fund_id -> saved summary fields (period, quarter, filed, stale)."""
    try:
        summary = sm.load_summary() if sm is not None else {}
    except Exception as exc:
        _swallow("fund_overlap_meta", exc)
        return {}
    investors = summary.get("investors", {}) if isinstance(summary, dict) else {}
    return investors if isinstance(investors, dict) else {}


def _overlap_stale_note(rows: list[dict], by_id: dict, meta: dict) -> str:
    """Plain warning when rows come from an older report quarter than the newest one."""
    periods = [str(r.get("period") or "") for r in rows if str(r.get("period") or "")]
    if not periods:
        return ""
    newest = max(periods)
    old_ids: list[str] = []
    for r in rows:
        fid = str(r.get("fund_id") or "")
        if not fid or fid in old_ids:
            continue
        period = str(r.get("period") or "")
        fund_meta = meta.get(fid, {}) or {}
        # Warn for an older quarter in a mixed list, and for a fund the saved
        # summary marks stale even when every row in this list is that old.
        if (period and period < newest) or bool(fund_meta.get("stale")):
            old_ids.append(fid)
    if not old_ids:
        return ""
    bits: list[str] = []
    for fid in old_ids[:4]:
        inv = by_id.get(fid, {}) or {}
        m = meta.get(fid, {}) or {}
        name = str(inv.get("firm") or inv.get("name") or fid)
        q = next((str(r.get("quarter") or r.get("period") or "") for r in rows
                  if str(r.get("fund_id") or "") == fid), "")
        filed = str(m.get("filed") or "")
        part = f"{name}: latest 13F-HR is {q}".strip()
        if filed:
            part += f" (filed {filed})"
        bits.append(part)
    newest_q = max((str(r.get("quarter") or "") for r in rows), default=newest)
    return ("Older filing in this list — " + "; ".join(bits)
            + f". The newest report here is {newest_q}. "
            "These rows are not current-quarter positions.")


def _overlap_headline(ticker) -> str:
    """One short line for a stock view: how many tracked funds reported a 13F position."""
    tick = _overlap_key(ticker)
    if not tick:
        return ""
    try:
        data = _fund_overlap_all()
        if not data:
            return ""
        n = _tracked_fund_count()
        rows = data.get(tick) or []
        if not rows:
            return (f"🐋 Big funds: none of {n} tracked funds reported {tick} "
                    "in their latest available Form 13F-HR.")
        fund_ids: list[str] = []
        stock_ids: set[str] = set()
        quarters: list[str] = []
        for r in rows:
            fid = str(r.get("fund_id") or "")
            if fid and fid not in fund_ids:
                fund_ids.append(fid)
            if fid and not str(r.get("put_call") or "").strip():
                stock_ids.add(fid)
            q = str(r.get("quarter") or "")
            if q:
                quarters.append(q)
        opt_only = max(0, len(fund_ids) - len(stock_ids))
        line = f"🐋 Big funds: {len(fund_ids)} of {n} tracked funds reported a position in {tick}"
        if quarters:
            line += f" ({max(quarters)})"
        if opt_only:
            line += f". {opt_only} reported options only"
        return line + "."
    except Exception:
        return ""


_13F_AUTO_REFRESH = {"started": False, "finished": False, "ran": False,
                     "ok": None, "message": ""}
_13F_REFRESH_MSG = ""


def keep_13f_fresh() -> str:
    """Start one background 13F refresh when the saved list is 14 days old.

    Runs on each page load. The guard flag starts one thread per process. The
    thread only reads SEC filings and rewrites the saved 13F files, so the page
    keeps drawing with the old list. A failed try waits 24 hours.
    """
    sm = _helper("smart_money")
    if sm is None:
        return ""
    try:
        summary = sm.load_summary()
        if not sm.refresh_due(summary):
            return ""
    except Exception as exc:
        _swallow("13f_refresh_check", exc)
        return ""
    age = 0.0
    try:
        when = datetime.datetime.fromisoformat(
            str(summary.get("generated_utc") or "").replace("Z", "+00:00"))
        if when.tzinfo is None:
            when = when.replace(tzinfo=datetime.timezone.utc)
        age = max(0.0, (datetime.datetime.now(datetime.timezone.utc)
                        - when).total_seconds() / 86400.0)
    except Exception:
        age = 0.0
    state = _13F_AUTO_REFRESH
    if not state["started"]:
        state["started"] = True

        def _run() -> None:
            try:
                res = sm.auto_refresh()
                state["ran"] = bool(res.get("ran"))
                state["ok"] = res.get("ok")
                state["message"] = str(res.get("message") or "")
            except Exception as exc:
                state["ok"] = False
                state["message"] = f"Automatic 13F refresh failed ({type(exc).__name__})."
            finally:
                state["finished"] = True

        threading.Thread(target=_run, daemon=True).start()
    if state["finished"]:
        return state["message"]
    return (f"The saved 13F list is {age:.0f} days old. A refresh runs in the background. "
            "Reload in a minute to see new filings.")


def _compact_overlap_labels(labels: list[str], limit: int = 2) -> str:
    """A short fund list for table cells: first names plus a count of the rest."""
    if not labels:
        return ""
    if len(labels) <= limit:
        return ", ".join(labels)
    return ", ".join(labels[:limit]) + f" +{len(labels) - limit} more"


def _saved_overlap_labels() -> dict:
    """Ticker -> compact fund labels from the saved 30-firm overlap file."""
    saved = _fund_overlap_all()
    if not saved:
        return {}
    sm = _helper("smart_money")
    by_id = {}
    if sm is not None:
        try:
            by_id = {inv["id"]: inv for inv in sm.INVESTORS}
        except Exception:
            by_id = {}
    out: dict[str, list[str]] = {}
    for tick, rows in saved.items():
        labels: list[str] = []
        for r in rows:
            inv = by_id.get(str(r.get("fund_id") or ""), {}) or {}
            firm = str(inv.get("firm") or inv.get("name") or r.get("fund_id") or "")
            pc = str(r.get("put_call") or "").upper()
            quarter = str(r.get("quarter") or "")
            label = firm
            if pc:
                label += f" {pc.title()}"
            if quarter:
                label += f" ({quarter})"
            if label and label not in labels:
                labels.append(label)
        out[_overlap_key(tick)] = labels
    return out


@st.cache_data(ttl=86400, show_spinner=False)
def load_superinvestor_13f_overlap() -> dict:
    """Ticker -> fund labels from the saved 30-firm 13F overlap file.

    Falls back to the old live six-fund check when the saved file is not built.
    None means "not checked"; {} means "checked, no overlap".
    """
    saved_labels = _saved_overlap_labels()
    if saved_labels:
        return saved_labels
    overlap = {}
    try:
        r_map = requests.get("https://www.sec.gov/files/company_tickers.json", headers=SEC_HEADERS, timeout=10)
        if r_map.status_code != 200:
            return None   # None means "not checked", {} means "checked, no overlap"
        norm_to_sym = {}
        for v in r_map.json().values():
            nm = _norm_issuer_name(v.get("title", ""))
            if nm and nm not in norm_to_sym:
                norm_to_sym[nm] = str(v["ticker"]).upper()

        funds = [
            ("Berkshire Hathaway", "0001067983"),
            ("Akre Capital", "0001112520"),
            ("Fundsmith LLP", "0001569205"),
            ("Baupost Group", "0001061768"),
            ("Pershing Square", "0002026053"),
            ("Dodge & Cox", "0000200217"),
        ]
        for fname, fcik in funds:
            sub = requests.get(f"https://data.sec.gov/submissions/CIK{fcik}.json", headers=SEC_HEADERS, timeout=8)
            if sub.status_code != 200:
                continue
            rec = sub.json().get("filings", {}).get("recent", {})
            forms = rec.get("form", [])
            accs = rec.get("accessionNumber", [])
            reps = rec.get("reportDate", []) or rec.get("filingDate", [])
            idx13 = next((i for i, f in enumerate(forms) if f in ("13F-HR", "13F-HR/A")), None)
            if idx13 is None or idx13 >= len(accs):
                continue
            acc_plain = accs[idx13].replace("-", "")
            cik_int = str(int(fcik))
            idx_r = requests.get(f"https://www.sec.gov/Archives/edgar/data/{cik_int}/{acc_plain}/index.json", headers=SEC_HEADERS, timeout=8)
            if idx_r.status_code != 200:
                continue
            items = idx_r.json().get("directory", {}).get("item", [])
            xmls = [x for x in items if str(x.get("name", "")).lower().endswith(".xml") and "primary_doc" not in str(x.get("name", "")).lower()]
            if not xmls:
                continue
            xmls.sort(key=lambda x: int(x.get("size", 0) or 0), reverse=True)
            xres = requests.get(f"https://www.sec.gov/Archives/edgar/data/{cik_int}/{acc_plain}/{xmls[0]['name']}", headers=SEC_HEADERS, timeout=10)
            if xres.status_code != 200:
                continue
            root = ET.fromstring(xres.content)
            seen_fund_syms = set()
            rep_dt = reps[idx13] if idx13 < len(reps) else ""
            for elem in root.iter():
                if elem.tag.lower().endswith("nameofissuer") and elem.text:
                    sym = norm_to_sym.get(_norm_issuer_name(elem.text))
                    if sym:
                        sym = _overlap_key(sym)
                    if sym and sym not in seen_fund_syms:
                        seen_fund_syms.add(sym)
                        overlap.setdefault(sym, []).append(f"{fname} ({rep_dt[:7]})")
    except Exception as exc:
        _swallow('load_superinvestor_13f_overlap', exc)
    return overlap

EIGHT_K_ITEMS = {
    "1.03": ("Bankruptcy/Receivership", "High"),
    "3.01": ("Delisting Notice", "High"),
    "4.01": ("Auditor Change", "High"),
    "4.02": ("Restatement/Non-Reliance", "High"),
    "5.02": ("Officer/Director Change", "Medium"),
    "2.06": ("Material Impairment", "Medium"),
}

def _fetch_sec_sub_8k_and_links_live(cik: str) -> dict:
    out = {"k10_url": "", "def14a_url": "", "flags_8k": [], "high_8k": False, "checked": False,
           "latest_filing_url": "", "latest_filing_form": "", "latest_filing_date": ""}
    if not cik:
        return out
    try:
        sub = requests.get(f"https://data.sec.gov/submissions/CIK{cik}.json", headers=SEC_HEADERS, timeout=8)
        if sub.status_code != 200:
            return out
        rec = sub.json().get("filings", {}).get("recent", {})
        out["checked"] = True
        forms = rec.get("form", [])
        dates = rec.get("filingDate", [])
        accs = rec.get("accessionNumber", [])
        docs = rec.get("primaryDocument", [])
        items_list = rec.get("items", [])
        cik_int = str(int(cik))
        cutoff = (datetime.date.today() - datetime.timedelta(days=180)).isoformat()
        for i, f in enumerate(forms):
            acc = accs[i].replace("-", "") if i < len(accs) else ""
            doc = docs[i] if i < len(docs) else ""
            url = f"https://www.sec.gov/Archives/edgar/data/{cik_int}/{acc}/{doc}" if (acc and doc) else ""
            if not out["k10_url"] and f in ("10-K", "20-F"):
                out["k10_url"] = url
            if not out["def14a_url"] and f == "DEF 14A":
                out["def14a_url"] = url
            if (not out["latest_filing_url"] and url
                    and f in ("8-K", "8-K/A", "10-Q", "10-K", "20-F", "6-K")):
                out["latest_filing_url"] = url
                out["latest_filing_form"] = f
                out["latest_filing_date"] = dates[i] if i < len(dates) else ""
            if f in ("8-K", "8-K/A") and i < len(dates) and dates[i] >= cutoff and len(out["flags_8k"]) < 4:
                raw_items = [x.strip() for x in str(items_list[i] if i < len(items_list) else "").split(",") if x.strip()]
                matched = [(c, EIGHT_K_ITEMS[c]) for c in raw_items if c in EIGHT_K_ITEMS]
                if matched:
                    if any(m[1][1] == "High" for m in matched):
                        out["high_8k"] = True
                    lbl = "; ".join([f"Item {c}: {m[0]}" for c, m in matched])
                    out["flags_8k"].append(f"{dates[i]} {lbl}")
    except Exception as exc:
        _swallow('fetch_sec_sub_8k_and_links', exc)
    return out


@st.cache_data(ttl=43200, show_spinner=False)
def _cached_fetch_sec_sub_8k_and_links(cik: str) -> dict:
    return _fetch_sec_sub_8k_and_links_live(cik)


def fetch_sec_sub_8k_and_links(cik: str, fresh: bool = False) -> dict:
    """Latest filing links and 8-K flags. A live scan asks SEC again."""
    return (_fetch_sec_sub_8k_and_links_live(cik) if fresh
            else _cached_fetch_sec_sub_8k_and_links(cik))


@st.cache_data(ttl=43200, show_spinner=False)
def compute_piotroski_f(us_gaap: dict) -> float:
    """Real Piotroski F-Score (0-9) from two consecutive 10-K years.

    Returns NaN unless at least six of the nine signals can be evaluated, so a
    thin filer is scored on nothing rather than scored as a failure.
    """
    A = lambda tags: annual_facts(us_gaap, tags)
    ni, ta = A(["NetIncomeLoss", "ProfitLoss"]), A(["Assets"])
    years = sorted(set(ni) & set(ta))
    if len(years) < 2:
        return np.nan
    t, p = years[-1], years[-2]

    cfo = A(["NetCashProvidedByUsedInOperatingActivities",
             "NetCashProvidedByUsedInOperatingActivitiesContinuingOperations"])
    ca, cl = A(["AssetsCurrent"]), A(["LiabilitiesCurrent"])
    ltd = A(["LongTermDebtNoncurrent", "LongTermDebt"])
    sh = A(["CommonStockSharesOutstanding",
            "WeightedAverageNumberOfDilutedSharesOutstanding",
            "WeightedAverageLimitedPartnershipUnitsOutstanding",
            "LimitedPartnersCapitalAccountUnitsOutstanding"])
    rev = A(["Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax",
             "SalesRevenueNet"])
    gp = A(["GrossProfit"])
    cogs = A(["CostOfRevenue", "CostOfGoodsAndServicesSold", "CostOfGoodsSold"])

    def g(series, y):
        if y is None:
            return np.nan
        v = series.get(y)
        return float(v) if v is not None else np.nan

    def gm(y):
        """Gross margin as a share of revenue, not gross profit in dollars.

        Piotroski's signal 8 is the change in the margin. Comparing dollars
        passes a company whose profit grew because sales grew, while the margin
        fell, which is the opposite of the signal.
        """
        r = g(rev, y)
        if not np.isfinite(r) or r <= 0:
            return np.nan
        v = g(gp, y)
        if np.isfinite(v):
            return v / r
        c = g(cogs, y)
        return (r - c) / r if np.isfinite(c) else np.nan

    signals, evaluated = [], 0

    def check(cond):
        nonlocal evaluated
        if cond is None:
            return
        evaluated += 1
        signals.append(1 if cond else 0)

    def safe(fn):
        try:
            v = fn()
            return v if np.isfinite(v) else None
        except Exception as exc:
            _swallow('piotroski rule', exc)
            return None

    # Piotroski (2000) uses the same year on both sides: NI / total assets.
    # An earlier version divided this year's profit by last year's assets, so
    # the change in ROA compared two differently scaled ratios.
    roa_t = safe(lambda: g(ni, t) / g(ta, t))
    roa_p = safe(lambda: g(ni, p) / g(ta, p))
    check(None if roa_t is None else roa_t > 0)                    # 1 ROA > 0
    cfo_t = safe(lambda: g(cfo, t))
    check(None if cfo_t is None else cfo_t > 0)                    # 2 CFO > 0
    check(None if (roa_t is None or roa_p is None) else roa_t > roa_p)   # 3 ΔROA
    ni_t = safe(lambda: g(ni, t))
    check(None if (cfo_t is None or ni_t is None) else cfo_t > ni_t)     # 4 accruals
    lev_t = safe(lambda: g(ltd, t) / g(ta, t))
    lev_p = safe(lambda: g(ltd, p) / g(ta, p))
    check(None if (lev_t is None or lev_p is None) else lev_t < lev_p)   # 5 Δleverage
    cr_t = safe(lambda: g(ca, t) / g(cl, t))
    cr_p = safe(lambda: g(ca, p) / g(cl, p))
    check(None if (cr_t is None or cr_p is None) else cr_t > cr_p)       # 6 Δcurrent ratio
    s_t, s_p = safe(lambda: g(sh, t)), safe(lambda: g(sh, p))
    check(None if (s_t is None or s_p is None) else s_t <= s_p * 1.001)  # 7 no issuance
    gm_t, gm_p = safe(lambda: gm(t)), safe(lambda: gm(p))
    check(None if (gm_t is None or gm_p is None) else gm_t > gm_p)       # 8 Δgross margin
    to_t = safe(lambda: g(rev, t) / g(ta, t))
    to_p = safe(lambda: g(rev, p) / g(ta, p))
    check(None if (to_t is None or to_p is None) else to_t > to_p)       # 9 Δasset turnover

    if evaluated < 6:
        return np.nan
    return float(sum(signals))


def fetch_sec_xbrl_metrics(ticker: str, cik: str, mkt_cap: float = np.nan,
                          partnership: bool = False, fx_m: float | None = 1.0,
                          ord_per_adr: float = 1.0, fresh: bool = False) -> dict:
    """SEC XBRL metrics, with totals in the share-price currency when known.

    `fx_m` is price currency per reporting currency. `ord_per_adr` converts a
    per-ordinary-share amount to a per-ADR amount. `None` for fx_m means no rate
    is known, so money fields stay blank instead of mixing two currencies.
    """
    out = {
        "sec_margin_std": np.nan,
        "sec_sbc_ocf": np.nan,
        "sec_dilution_cagr": np.nan,
        "rev_cagr_3y": np.nan,   # fraction per year, from annual filings
        "rev_growth_pct": np.nan,
        "altman_z": np.nan,
        "roiic_pct": np.nan,
        "gp_assets_pct": np.nan,
        "owner_eps": np.nan,
        "interest_cov": np.nan,
        "asset_growth_pct": np.nan,
        "ar_growth_pct": np.nan,
        "accruals_pct": np.nan,
        "sec_net_debt": np.nan,
        "sec_ebit": np.nan,
        "q10_warning": "Clean",
        "q10_summary": "Normal 10-Q trend",
        "sec_ok": False,
        # --- v15 factor inputs ---
        "roic_pct": np.nan,
        "f_score": np.nan,
        "cfo": np.nan,
        "total_assets": np.nan,
        "accruals_ratio": np.nan,
        "beneish_m": np.nan,
        "ohlson_o": np.nan,
        "shareholder_yield_pct": np.nan,
    }
    if not cik:
        return out
    # The SEC names a facts file by ten digits and pads with zeros. An unpadded
    # CIK (":320193") answers no file, so it returned an empty dict with no
    # error and the page looked like the company had no filings.
    cik = str(cik).strip().zfill(10)
    try:
        url = f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik}.json"
        r = sec_get(url, cache_name=f"facts_{cik}.json", timeout=15, refresh=bool(fresh))
        if r is None or r.status_code != 200:
            return out
        us_gaap = r.json().get("facts", {}).get("us-gaap", {})
        out["sec_ok"] = True

        # Align every formula to one common fiscal period end. Taking each tag's
        # own latest year mixed a 2025 balance sheet with 2018 debt or cash and
        # corrupted Altman, Ohlson, ROIC, accruals, net debt and owner EPS.
        assets_map = annual_facts(us_gaap, ["Assets"])
        if assets_map:
            latest_end = max(assets_map)
        else:
            core_ends = []
            for _tag in ("Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax",
                         "SalesRevenueNet", "NetIncomeLoss", "ProfitLoss",
                         "OperatingIncomeLoss", "StockholdersEquity"):
                core_ends.extend(annual_facts(us_gaap, [_tag]))
            latest_end = max(core_ends) if core_ends else None

        def aligned_map(tags):
            m = annual_facts(us_gaap, tags)
            if latest_end is None or latest_end not in m:
                return {}
            return {e: v for e, v in m.items() if e <= latest_end}

        def prior_year_end(m, late=None):
            """The period end about one year before `late`, or None for a gap."""
            late = latest_end if late is None else late
            if not m or late is None or late not in m:
                return None
            cands = [e for e in m if e < late]
            if not cands:
                return None
            target = pd.Timestamp(late) - pd.DateOffset(years=1)
            prev = min(cands, key=lambda e: abs((pd.Timestamp(e) - target).days))
            days = (pd.Timestamp(late) - pd.Timestamp(prev)).days
            return prev if 300 <= days <= 430 else None

        def latest_annual_series(tags, n=5):
            m = aligned_map(tags)
            if not m:
                return []
            return [m[e] for e in sorted(m)[-n:]]

        rev_all = annual_facts(us_gaap, ["Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax", "SalesRevenueNet"])
        if latest_end is not None and latest_end not in rev_all:
            rev_all = {}
        else:
            rev_all = {e: v for e, v in rev_all.items() if latest_end is None or e <= latest_end}
        out["rev_cagr_3y"] = _revenue_cagr(rev_all, 3)
        prev_rev = prior_year_end(rev_all)
        if prev_rev and rev_all.get(prev_rev, 0) > 0 and latest_end in rev_all:
            out["rev_growth_pct"] = round(
                ((rev_all[latest_end] - rev_all[prev_rev]) / rev_all[prev_rev]) * 100.0, 1)
        # Pair revenue and operating income by fiscal year end. Comparing list
        # lengths pairs different years when one tag skips a year.
        op_map = annual_facts(us_gaap, ["OperatingIncomeLoss"])
        shared = [e for e in sorted(rev_all) if e in op_map and rev_all[e] > 0][-5:]
        if len(shared) >= 3:
            margins = [op_map[e] / rev_all[e] for e in shared]
            out["sec_margin_std"] = round(float(np.std(margins)) * 100, 2)

        sbc = latest_annual_series(["ShareBasedCompensation", "AllocatedShareBasedCompensationExpense"], 1)
        ocf = latest_annual_series(["NetCashProvidedByUsedInOperatingActivities"], 1)
        if sbc and ocf and ocf[-1] > 0:
            out["sec_sbc_ocf"] = round((sbc[-1] / ocf[-1]) * 100, 1)

        share_tags = (["WeightedAverageLimitedPartnershipUnitsOutstanding",
                       "LimitedPartnersCapitalAccountUnitsOutstanding",
                       "WeightedAverageNumberOfDilutedSharesOutstanding",
                       "CommonStockSharesOutstanding"]
                      if partnership else
                      ["WeightedAverageNumberOfDilutedSharesOutstanding",
                       "CommonStockSharesOutstanding",
                       "WeightedAverageLimitedPartnershipUnitsOutstanding"])
        shares = latest_annual_series(share_tags, 4)
        share_map = aligned_map(share_tags)
        if len(share_map) >= 3 and latest_end in share_map and share_map[latest_end] > 0:
            share_ends = [e for e in sorted(share_map) if e <= latest_end][-4:]
            early_shares = share_map[share_ends[0]]
            span = (pd.Timestamp(share_ends[-1]) - pd.Timestamp(share_ends[0])).days / 365.25
            if early_shares > 0 and span >= 1.5:
                cagr = ((share_map[latest_end] / early_shares) ** (1.0 / span)) - 1.0
                out["sec_dilution_cagr"] = round(cagr * 100, 2)

        assets_s = latest_annual_series(["Assets"], 3)
        curr_a = latest_annual_series(["AssetsCurrent"], 1)
        curr_l = latest_annual_series(["LiabilitiesCurrent"], 1)
        re_earn = latest_annual_series(["RetainedEarningsAccumulatedDeficit"], 1)
        ebit_s = latest_annual_series(["OperatingIncomeLoss"], 3)
        pretax_s = latest_annual_series([
            "IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest",
            "IncomeLossFromContinuingOperationsBeforeIncomeTaxesMinorityInterestAndIncomeLossFromEquityMethodInvestments",
        ], 3)
        eq_tags = (["PartnersCapital",
                    "PartnersCapitalIncludingPortionAttributableToNoncontrollingInterest",
                    "MembersEquity",
                    "StockholdersEquity",
                    "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest"]
                   if partnership else
                   ["StockholdersEquity",
                    "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest",
                    "PartnersCapital",
                    "PartnersCapitalIncludingPortionAttributableToNoncontrollingInterest",
                    "MembersEquity"])
        eq_s = latest_annual_series(eq_tags, 3)
        liab = latest_annual_series(["Liabilities"], 1)
        # Altman's fifth term needs sales. This name was used below but never set,
        # which raised a NameError that the function's try swallowed: Altman Z,
        # Ohlson O, gross profit/assets, interest cover, asset growth and accruals
        # all came back empty on every company.
        revs = latest_annual_series(["Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax",
                                     "SalesRevenueNet"], 1)
        if not liab and assets_s and eq_s:
            # Filers that never tag total Liabilities: derive it from the balance sheet.
            liab = [assets_s[-1] - eq_s[-1]]

        # Altman X3 wants EBIT. When OperatingIncomeLoss is absent, rebuild it from
        # pretax income plus interest expense rather than dropping the whole score.
        z_ebit = ebit_s[-1] if ebit_s else np.nan
        if not np.isfinite(z_ebit) and pretax_s:
            int_add = latest_annual_series(
                ["InterestExpense", "InterestExpenseNonoperating", "InterestExpenseDebt"], 1)
            z_ebit = pretax_s[-1] + (int_add[-1] if int_add else 0.0)

        if assets_s and assets_s[-1] > 0 and curr_a and curr_l and re_earn and liab and liab[-1] > 0 and eq_s and revs and np.isfinite(z_ebit):
            ta = assets_s[-1]
            wc = curr_a[-1] - curr_l[-1]
            # Altman X4 is market value of equity over total liabilities. Passing
            # book equity here understated Z badly enough to trip the Z<1.8 gate,
            # so use market cap when the caller has it.
            if np.isfinite(mkt_cap) and mkt_cap > 0 and fx_m is not None:
                x4 = mkt_cap / (liab[-1] * float(fx_m))
            else:
                x4 = eq_s[-1] / liab[-1]
            z = (
                1.2 * (wc / ta)
                + 1.4 * (re_earn[-1] / ta)
                + 3.3 * (z_ebit / ta)
                + 0.6 * x4
                + 1.0 * (revs[-1] / ta)
            )
            out["altman_z"] = round(float(z), 2)

        # Ohlson O: bankruptcy risk from the 1980 model. Lower is safer.
        # Probability of distress = 1 / (1 + e^-O); the error-minimising cutoff
        # is 0.038, which is about O = -3.2.
        ni_map = aligned_map(["NetIncomeLoss", "ProfitLoss"])
        prev_ni = prior_year_end(ni_map)
        ni2 = ([ni_map[prev_ni], ni_map[latest_end]]
               if prev_ni and latest_end in ni_map else
               ([ni_map[latest_end]] if latest_end in ni_map else []))
        if (assets_s and assets_s[-1] > 0 and liab and liab[-1] > 0 and curr_a and curr_l
                and ni2 and ocf):
            ta = assets_s[-1]
            wc = curr_a[-1] - curr_l[-1]
            # Ohlson's size term uses total assets in millions. With plain dollars
            # the whole score sat 5.6 points too low, so the -3.2 cutoff never fired.
            ta_model = ta * float(fx_m) if fx_m is not None else ta
            o = (-1.32 - 0.407 * float(np.log(ta_model / 1e6)) + 6.03 * (liab[-1] / ta)
                 - 1.43 * (wc / ta)
                 + (0.0757 * (curr_l[-1] / curr_a[-1]) if curr_a[-1] > 0 else 0.0)
                 - 1.72 * (1.0 if liab[-1] > ta else 0.0)
                 - 2.37 * (ni2[-1] / ta)
                 - 1.83 * (ocf[-1] / liab[-1])
                 + 0.285 * (1.0 if (ni2[-1] < 0 and len(ni2) >= 2 and ni2[-2] < 0) else 0.0))
            if len(ni2) >= 2:
                denom = abs(ni2[-1]) + abs(ni2[-2])
                if denom > 0:
                    o -= 0.521 * ((ni2[-1] - ni2[-2]) / denom)
            out["ohlson_o"] = round(float(o), 2)

        if np.isfinite(z_ebit) and fx_m is not None:
            out["sec_ebit"] = float(z_ebit) * float(fx_m)

        gp_s = latest_annual_series(["GrossProfit"], 1)
        if not gp_s:
            _rev1 = latest_annual_series(
                ["Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax", "SalesRevenueNet"], 1)
            _cogs = latest_annual_series(
                ["CostOfRevenue", "CostOfGoodsAndServicesSold", "CostOfGoodsSold"], 1)
            if _rev1 and _cogs:
                gp_s = [_rev1[-1] - _cogs[-1]]
        if gp_s and assets_s and assets_s[-1] > 0:
            out["gp_assets_pct"] = round((gp_s[-1] / assets_s[-1]) * 100.0, 1)

        int_s = latest_annual_series(["InterestExpense", "InterestExpenseDebt"], 1)
        if np.isfinite(z_ebit) and z_ebit > 0 and int_s and int_s[-1] > 0:
            # No cap: a company that covers its interest 400 times is a real
            # reading, and printing "99.0x" for it would be a made-up number.
            out["interest_cov"] = round(abs(z_ebit) / int_s[-1], 1)

        assets_aligned = aligned_map(["Assets"])
        prev_assets = prior_year_end(assets_aligned)
        if prev_assets and assets_aligned[prev_assets] > 0:
            out["asset_growth_pct"] = round(
                ((assets_aligned[latest_end] - assets_aligned[prev_assets])
                 / assets_aligned[prev_assets]) * 100.0, 1)

        ar_map = aligned_map(["AccountsReceivableNetCurrent", "ReceivablesNetCurrent"])
        prev_ar = prior_year_end(ar_map)
        if prev_ar and ar_map[prev_ar] > 0:
            out["ar_growth_pct"] = round(
                ((ar_map[latest_end] - ar_map[prev_ar]) / ar_map[prev_ar]) * 100.0, 1)

        ni_s = latest_annual_series(["NetIncomeLoss", "ProfitLoss"], 1)
        if ni_s and ocf and assets_s and assets_s[-1] > 0:
            out["accruals_pct"] = round(((ni_s[-1] - ocf[-1]) / assets_s[-1]) * 100.0, 1)

        da_s = latest_annual_series(["DepreciationDepletionAndAmortization", "DepreciationAndAmortization"], 1)
        capex_s = latest_annual_series(["PaymentsToAcquirePropertyPlantAndEquipment"], 1)
        # Owner earnings = net income + D&A - all reported capex. No share of
        # capex is assumed: the old 72% maintenance figure was invented.
        if ni_s and shares and shares[-1] > 0 and da_s and capex_s and fx_m is not None:
            owner_total = ni_s[-1] + da_s[-1] - abs(capex_s[-1])
            out["owner_eps"] = round(
                owner_total * float(fx_m) * float(ord_per_adr) / shares[-1], 2)

        debt_s = latest_annual_series(["LongTermDebtNoncurrent", "LongTermDebt", "DebtAndCapitalLeaseObligations"], 3)
        cash_s = latest_annual_series(["CashAndCashEquivalentsAtCarryingValue", "CashCashEquivalentsAndShortTermInvestments"], 3)
        if debt_s and cash_s and fx_m is not None:
            # A missing debt or cash tag is unknown, not zero: a zero stub would
            # understate enterprise value and make the stock look cheaper.
            out["sec_net_debt"] = float(debt_s[-1] - cash_s[-1]) * float(fx_m)

        # Shareholder yield: dividends plus buybacks over market cap.
        bb_s = latest_annual_series(["PaymentsForRepurchaseOfCommonStock"], 1)
        dv_s = latest_annual_series(["PaymentsOfDividendsCommonStock", "PaymentsOfDividends",
                                     "DistributionMadeToLimitedPartnerCashDistributionsPaid",
                                     "PartnersCapitalAccountDistributions"], 1)
        if np.isfinite(mkt_cap) and mkt_cap > 0 and (bb_s or dv_s) and fx_m is not None:
            paid = ((abs(bb_s[-1]) if bb_s else 0.0) + (abs(dv_s[-1]) if dv_s else 0.0)) * float(fx_m)
            out["shareholder_yield_pct"] = round(paid / mkt_cap * 100.0, 2)

        ebit_map = aligned_map(["OperatingIncomeLoss"])
        eq_map = aligned_map(eq_tags)
        debt_map = aligned_map(["LongTermDebtNoncurrent", "LongTermDebt", "DebtAndCapitalLeaseObligations"])
        cash_map = aligned_map(["CashAndCashEquivalentsAtCarryingValue", "CashCashEquivalentsAndShortTermInvestments"])
        common = set(ebit_map) & set(eq_map) & set(debt_map) & set(cash_map)
        if latest_end in common and len(common) >= 2:
            early_cands = [e for e in common if e < latest_end]
            target = pd.Timestamp(latest_end) - pd.DateOffset(years=2)
            early = (min(early_cands, key=lambda e: abs((pd.Timestamp(e) - target).days))
                     if early_cands else None)
            span = ((pd.Timestamp(latest_end) - pd.Timestamp(early)).days / 365.25
                    if early else 0.0)
            if early and 0.5 <= span <= 4.0:
                ic_early = max(eq_map[early] + debt_map[early] - cash_map[early], 1.0)
                ic_late = max(eq_map[latest_end] + debt_map[latest_end] - cash_map[latest_end], 1.0)
                ic_delta = ic_late - ic_early
                if ic_delta > max(abs(ic_early) * 0.03, 1e6):
                    nopat_delta = (ebit_map[latest_end] - ebit_map[early]) * 0.79
                    out["roiic_pct"] = round(float(np.clip((nopat_delta / ic_delta) * 100.0, -25.0, 75.0)), 1)

        # --- v15: NOPAT / invested capital, accruals ratio, Piotroski F ---
        if assets_s and assets_s[-1] > 0:
            out["total_assets"] = float(assets_s[-1])
        if ocf:
            out["cfo"] = float(ocf[-1])
        ni_latest = ni_s[-1] if ni_s else np.nan
        if (np.isfinite(ni_latest) and ocf and assets_s and prev_assets
                and assets_aligned.get(prev_assets, 0) > 0):
            avg_ta = (assets_aligned[latest_end] + assets_aligned[prev_assets]) / 2.0
            out["accruals_ratio"] = round((ni_latest - ocf[-1]) / avg_ta, 4)

        tax_s = latest_annual_series(["IncomeTaxExpenseBenefit", "IncomeTaxExpenseBenefitContinuingOperations"], 1)
        tax_rate = 0.21
        if tax_s and pretax_s and pretax_s[-1] > 0:
            tax_rate = float(np.clip(tax_s[-1] / pretax_s[-1], 0.0, 0.35))
        if np.isfinite(z_ebit) and eq_s and debt_s and cash_s:
            d_late = debt_s[-1]
            c_late = cash_s[-1]
            invested = eq_s[-1] + d_late - c_late
            if invested > 0:
                eval_tax = tax_rate if z_ebit > 0 else 0.0
                nopat = z_ebit * (1.0 - eval_tax)
                out["roic_pct"] = round(float(np.clip(nopat / invested, -1.0, 2.0)) * 100.0, 1)

        try:
            out["f_score"] = compute_piotroski_f(us_gaap)
        except Exception as exc:
            _swallow('fetch_sec_xbrl_metrics', exc)
            out["f_score"] = np.nan

        try:
            out["beneish_m"] = float(calculate_beneish_m_score(us_gaap)["score"])
        except Exception as exc:
            _swallow('fetch_sec_xbrl_metrics', exc)
            out["beneish_m"] = np.nan

        # Quarterly 10-Q early warning trend (margin delta & AR creep vs revenue)
        def quarter_map(tags):
            """end date -> value for single-quarter figures from 10-Qs.

            A company can stop updating an old tag and move to a new one, so an
            early tag may hold only old quarters. Pick the tag with the newest
            quarter, not the first tag in the list.
            """
            best = {}
            for tag in tags:
                vals = us_gaap.get(tag, {}).get("units", {}).get("USD", [])
                q_map = {}
                for x in vals:
                    if x.get("form") == "10-Q" and x.get("end") and x.get("start") and "val" in x:
                        try:
                            dur = (pd.Timestamp(x["end"]) - pd.Timestamp(x["start"])).days
                        except Exception as exc:
                            _swallow('quarter_map', exc)
                            continue
                        if 60 <= dur <= 115:
                            q_map[x["end"]] = float(x["val"])
                if len(q_map) >= 2 and (not best or max(q_map) > max(best)):
                    best = q_map
            return best

        def year_earlier(q_map):
            """(latest quarter end, the end of the same quarter a year before) or None."""
            if not q_map:
                return None
            last = max(q_map)
            for k in sorted(q_map, reverse=True):
                gap = (pd.Timestamp(last) - pd.Timestamp(k)).days
                if 350 <= gap <= 380:
                    return last, k
            return None

        q_rev = quarter_map(["Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax",
                             "RevenueFromContractWithCustomerIncludingAssessedTax", "SalesRevenueNet"])
        q_op = quarter_map(["OperatingIncomeLoss"])
        pair = year_earlier(q_rev)  # same quarter last year, so seasonality cancels out
        if pair and q_rev[pair[0]] > 0 and q_rev[pair[1]] > 0:
            now_e, then_e = pair
            rev_yoy_pct = (q_rev[now_e] / q_rev[then_e] - 1.0) * 100.0
            bps_delta = np.nan
            if now_e in q_op and then_e in q_op and q_rev[now_e] > 0 and q_rev[then_e] > 0:
                bps_delta = int(round(((q_op[now_e] / q_rev[now_e]) - (q_op[then_e] / q_rev[then_e])) * 10000))
            if np.isfinite(bps_delta) and bps_delta <= -350:
                out["q10_warning"] = "Early Warning"
            elif np.isfinite(bps_delta) and bps_delta <= -150:
                out["q10_warning"] = "Watch"
            opm_txt = f"{bps_delta:+d} bps YoY" if np.isfinite(bps_delta) else "N/A (operating income missing)"
            out["q10_summary"] = f"10-Q OpM {opm_txt} · Rev {rev_yoy_pct:+.1f}% YoY ({now_e})"
    except Exception as exc:
        _swallow('fetch_sec_xbrl_metrics', exc)
    return out

GLOBAL_ADR_META = {
    "TSM": {"Company": "Taiwan Semiconductor", "Sector": "Technology", "Industry": "Semiconductors", "Country": "Taiwan"},
    "ASML": {"Company": "ASML Holding", "Sector": "Technology", "Industry": "Semiconductor Equipment", "Country": "Netherlands"},
    "NVO": {"Company": "Novo Nordisk", "Sector": "Healthcare", "Industry": "Biotechnology", "Country": "Denmark"},
    "SAP": {"Company": "SAP SE", "Sector": "Technology", "Industry": "Software—Application", "Country": "Germany"},
    "AZN": {"Company": "AstraZeneca PLC", "Sector": "Healthcare", "Industry": "Pharmaceuticals", "Country": "United Kingdom"},
    "RELX": {"Company": "RELX PLC", "Sector": "Consumer & Media", "Industry": "Publishing", "Country": "United Kingdom"},
    "BTI": {"Company": "British American Tobacco", "Sector": "Consumer Defensive", "Industry": "Tobacco", "Country": "United Kingdom"},
    "SNY": {"Company": "Sanofi", "Sector": "Healthcare", "Industry": "Pharmaceuticals", "Country": "France"},
    "RIO": {"Company": "Rio Tinto Group", "Sector": "Basic Materials", "Industry": "Metals & Mining", "Country": "United Kingdom"},
    "DEO": {"Company": "Diageo plc", "Sector": "Consumer Defensive", "Industry": "Beverages", "Country": "United Kingdom"},
    "UL": {"Company": "Unilever PLC", "Sector": "Consumer Defensive", "Industry": "Household Products", "Country": "United Kingdom"},
    "TM": {"Company": "Toyota Motor Corp", "Sector": "Consumer Cyclical", "Industry": "Auto Manufacturers", "Country": "Japan"},
    "HDB": {"Company": "HDFC Bank Limited", "Sector": "Financial Services", "Industry": "Banks—Foreign", "Country": "India"},
    "SHOP": {"Company": "Shopify Inc.", "Sector": "Technology", "Industry": "Software", "Country": "Canada"},
    "SPOT": {"Company": "Spotify Technology", "Sector": "Communication", "Industry": "Entertainment", "Country": "Sweden"},
}

def _sp500_list(meta_map: dict) -> list[str]:
    """Every name in the S&P 500, with its sector, from the live page.

    The saved list is the fallback: it has no sector, but it still lets a scan
    run when the page is down.
    """
    names: list[str] = []
    try:
        # Wikipedia answers 403 to the default Python header, so send a browser
        # one. Without it the page read fails and the scan drops to 13 names.
        import requests as _rq
        html = _rq.get("https://en.wikipedia.org/wiki/List_of_S%26P_500_companies",
                       headers={"User-Agent": "Mozilla/5.0 (stock-scanner research)"},
                       timeout=45).text
        t = pd.read_html(io.StringIO(html))[0]
        for _, r in t.iterrows():
            sym = str(r.get("Symbol", "")).replace(".", "-").strip().upper()
            comp = str(r.get("Security", "")).strip()
            sec = str(r.get("GICS Sector", "Other")).strip()
            ind = str(r.get("GICS Sub-Industry", "General")).strip()
            if not sym or is_partnership_entity(comp, ind) or sym in names:
                continue
            names.append(sym)
            meta_map.setdefault(sym, {"Company": comp, "Sector": sec,
                                      "Industry": ind, "Country": "United States"})
    except Exception as exc:
        _swallow('_sp500_list', exc)
    if len(names) < 480:
        try:
            d = pd.read_csv(Path(__file__).with_name("sp500_membership.csv"),
                            dtype=str).fillna("")
            for t in d[d["end_date"] == "9999-12-31"]["ticker"].str.upper():
                t = str(t).replace(".", "-").strip()
                if t and t not in names:
                    names.append(t)
        except Exception as exc:
            _swallow('_sp500_list', exc)
    # The mid-cap and small-cap lists widen the scan. Those names are not in the
    # S&P 500, and several tests work better on them, so leaving them out loses
    # real chances. Both files are rebuilt by tools/fetch_midcap.py and
    # tools/fetch_sp600.py.
    for probe, tag in (("data/sp400_membership.csv", "Mid-cap 400"),
                       ("data/sp600_membership.csv", "Small-cap 600")):
        path = Path(__file__).with_name(probe) if "/" not in probe else Path(__file__).parent / probe
        if not path.exists():
            continue
        try:
            d = pd.read_csv(path, dtype=str).fillna("")
            live = d[d["end_date"] == "9999-12-31"]
            for _, r in live.iterrows():
                t = str(r.get("ticker", "")).upper().replace(".", "-").strip()
                if not t or t in names:
                    continue
                if is_partnership_entity(str(r.get("name", "")), ""):
                    continue
                names.append(t)
                sector = str(r.get("sector", "")).strip() or "Other"
                meta_map.setdefault(t, {"Company": str(r.get("name", t)), "Sector": sector,
                                        "Industry": str(r.get("industry", "")).strip() or tag,
                                        "Country": "United States"})
        except Exception as exc:
            _swallow('_sp500_list', exc)
    return names


def _discover_market_candidates_live(max_candidates: int = 150) -> tuple[list, dict]:
    meta_map = {k: dict(v) for k, v in GLOBAL_ADR_META.items()}
    if FINVIZ_AVAILABLE:
        try:
            filters_dict = {
                "Market Cap.": "+Small (over $300mln)",
                "Return on Equity": "Over +15%",
                "Debt/Equity": "Under 0.6",
                "Price/Free Cash Flow": "Under 30",
            }
            fin_filters_dict = {
                "Sector": "Financial",
                "Market Cap.": "+Mid (over $2bln)",
                "Return on Equity": "Over +10%",
                "P/E": "Under 22",
                "P/B": "Under 6",
            }
            intl_filters_dict = {
                "Country": "Foreign (ex-USA)",
                "Market Cap.": "+Mid (over $2bln)",
                "Return on Equity": "Over +10%",
                "Debt/Equity": "Under 0.8",
            }
            seen = ["PGR", "SEIC", "ALL"] + list(GLOBAL_ADR_META.keys())
            for cfg in [filters_dict, fin_filters_dict, intl_filters_dict]:
                for sort_col in ["Return on Equity", "Market Cap."]:
                    foverview = Overview()
                    foverview.set_filter(filters_dict=cfg)
                    df_fv = foverview.screener_view(order=sort_col, ascend=False)
                    if df_fv is not None and not df_fv.empty and "Ticker" in df_fv.columns:
                        for _, r in df_fv.iterrows():
                            t = str(r.get("Ticker", "")).strip().upper()
                            comp = str(r.get("Company", "")).strip()
                            sec = str(r.get("Sector", "")).strip()
                            ind = str(r.get("Industry", "")).strip()
                            cntry = str(r.get("Country", "")).strip() or "United States"
                            if not t or is_partnership_entity(comp, ind):
                                continue
                            if t not in meta_map:
                                meta_map[t] = {"Company": comp, "Sector": sec, "Industry": ind, "Country": cntry}
                            if t not in seen:
                                seen.append(t)
            if seen:
                # Add the index, so the scan always covers the S&P 500 and not
                # only the names the screener happened to return first.
                for sym in _sp500_list(meta_map):
                    if sym not in seen:
                        seen.append(sym)
                return seen[:max_candidates], meta_map
        except Exception as exc:
            _swallow('discover_market_candidates', exc)

    clean = ["SEIC", "PGR", "ALL"] + list(GLOBAL_ADR_META.keys())
    for sym in _sp500_list(meta_map):
        if sym not in clean:
            clean.append(sym)
    if len(clean) > 20:
        return clean[:max_candidates], meta_map
    fallback = ["SEIC", "TEL", "JKHY", "STRL", "PGR", "ALL", "NYT", "FIX", "CINF", "AOS", "MU", "LLY", "MLI"] + list(GLOBAL_ADR_META.keys())
    return fallback, meta_map


@st.cache_data(ttl=3600, show_spinner=False)
def _cached_discover_market_candidates(max_candidates: int = 150) -> tuple[list, dict]:
    return _discover_market_candidates_live(max_candidates)


def discover_market_candidates(max_candidates: int = 150, fresh: bool = False) -> tuple[list, dict]:
    """Current scan candidates. A live scan reads the lists again."""
    return (_discover_market_candidates_live(max_candidates) if fresh
            else _cached_discover_market_candidates(max_candidates))

# ==============================================================================
# 3.9 QUANTITATIVE INSTITUTIONAL EDGE & FORENSIC MODELS
# ==============================================================================
def calculate_beneish_m_score(gaap: dict) -> dict:
    """All eight Beneish inputs from two years of 10-K data, or N/A. No assumed values."""
    na = {"score": np.nan, "flag": "N/A", "rating": "Not enough filed data", "summary": "Not scored."}
    def get(*t): return annual_facts(gaap, list(t))

    def gross_profit():
        gp = get("GrossProfit")
        if gp:
            return gp
        rev = get("RevenueFromContractWithCustomerExcludingAssessedTax", "Revenues", "SalesRevenueNet")
        cogs = get("CostOfRevenue", "CostOfGoodsAndServicesSold", "CostOfGoodsSold")
        return {e: rev[e] - cogs[e] for e in rev if e in cogs}

    def total_liabilities():
        liab = get("Liabilities")
        if liab:
            return liab
        ta_s = get("Assets")
        eq_s = get("StockholdersEquity",
                   "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest",
                   "PartnersCapital",
                   "PartnersCapitalIncludingPortionAttributableToNoncontrollingInterest",
                   "MembersEquity")
        return {e: ta_s[e] - eq_s[e] for e in ta_s if e in eq_s}

    def long_term_debt():
        ltd = get("LongTermDebtNoncurrent", "LongTermDebt")
        liab_all, cl_all = total_liabilities(), get("LiabilitiesCurrent")
        for e in cl_all:                      # filers that stop tagging LT debt
            if e not in ltd and e in liab_all:
                ltd[e] = liab_all[e] - cl_all[e]
        return ltd

    def sga():
        out_s = get("SellingGeneralAndAdministrativeExpense")
        if out_s:
            return out_s
        sell = get("SellingAndMarketingExpense")
        ga = get("GeneralAndAdministrativeExpense")
        return {e: sell[e] + ga[e] for e in sell if e in ga}

    rows = [get("RevenueFromContractWithCustomerExcludingAssessedTax", "Revenues", "SalesRevenueNet"),
            get("AccountsReceivableNetCurrent", "ReceivablesNetCurrent"), gross_profit(),
            get("AssetsCurrent"), get("PropertyPlantAndEquipmentNet"), get("Assets"),
            get("DepreciationDepletionAndAmortization", "DepreciationAndAmortization", "Depreciation",
                "DepreciationAmortizationAndAccretionNet", "DepreciationAmortizationAndOther"),
            sga(), get("LiabilitiesCurrent"),
            long_term_debt(), get("NetIncomeLoss", "ProfitLoss"),
            get("NetCashProvidedByUsedInOperatingActivities")]
    ends = list(rows[5])[-2:]
    try:
        (r0, ar0, g0, ca0, p0, a0, d0, sg0, cl0, lt0, _, _), (r1, ar1, g1, ca1, p1, a1, d1, sg1, cl1, lt1, ni, cfo) = \
            [[row.get(e, np.nan) for row in rows] for e in ends]
        m = (-4.84 + 0.920 * ((ar1 / r1) / (ar0 / r0)) + 0.528 * ((g0 / r0) / (g1 / r1))
             + 0.404 * ((1 - (ca1 + p1) / a1) / (1 - (ca0 + p0) / a0)) + 0.892 * (r1 / r0)
             + 0.115 * ((d0 / (d0 + p0)) / (d1 / (d1 + p1))) - 0.172 * ((sg1 / r1) / (sg0 / r0))
             + 4.679 * ((ni - cfo) / a1) - 0.327 * (((cl1 + lt1) / a1) / ((cl0 + lt0) / a0)))
    except (ValueError, ZeroDivisionError) as exc:
        _swallow('calculate_beneish_m_score', exc)
        return na
    if not np.isfinite(m):
        return na
    flag = "Red Flag" if m > -1.78 else ("Watch" if m > -2.22 else "Clean")
    return {"score": round(float(m), 2), "flag": flag, "rating": flag,
            "summary": "Statistical screen from filed data; not proof of manipulation."}

def calculate_dupont_decomposition(roe: float, roa: float, de_ratio: float, op_margins: float) -> dict:
    """DuPont parts, computed only from numbers the filings gave.

    Equity multiplier is assets / equity. With filed ROE and ROA it equals
    ROE / ROA, which is exact and needs no revenue. The old code used
    1 + debt/equity, which is not the equity multiplier because it omits
    operating liabilities. The margin and turnover split still stays N/A
    because this check has no revenue to separate them.
    """
    roe_ok = roe is not None and np.isfinite(roe)
    roa_ok = roa is not None and np.isfinite(roa)
    mult_ok = bool(roe_ok and roa_ok and roe > 0 and roa > 0)
    eq_mult = round(float(roe / roa), 2) if mult_ok else np.nan
    calc_roe_pct = round(float(roe) * 100.0, 1) if roe_ok else np.nan
    is_leverage_heavy = bool(mult_ok and eq_mult >= 4.5 and roe < 0.08)
    tail = "The margin and turnover split needs revenue, which this check does not read."
    if not mult_ok:
        driver = "Not available"
        summary = ("DuPont needs a positive filed return on equity and return on assets. "
                   "One of them is missing or not positive, so no multiplier is shown.")
    elif is_leverage_heavy:
        driver = "High Financial Leverage"
        summary = (f"Assets are {eq_mult:.1f} times equity, and the return still sits "
                   f"below 8%, so leverage is the main driver. {tail}")
    elif roa >= 0.08:
        driver = "High Return on Assets"
        summary = (f"Assets earn {roa * 100:.1f}% before financing, and assets are "
                   f"{eq_mult:.1f} times equity. {tail}")
    else:
        driver = "Balanced Core"
        summary = f"Assets are {eq_mult:.1f} times equity. {tail}"
    return {"net_margin_pct": np.nan, "asset_turnover": np.nan,
            "equity_multiplier": eq_mult, "calc_roe_pct": calc_roe_pct,
            "driver": driver, "is_leverage_heavy": is_leverage_heavy, "summary": summary}

def calculate_shareholder_yield(div_yield: float, dilution_cagr: float, net_debt: float, fcf_conv: float) -> dict:
    div_known = np.isfinite(_num(div_yield))
    div_pct = round(float(div_yield), 2) if div_known else 0.0
    bb_pct = round(float(max(0.0, -dilution_cagr if pd.notna(dilution_cagr) and dilution_cagr < 0 else 0.0)), 2)
    # No filing input gives a debt-paydown yield, so none is counted. The old
    # flat 0.8/0.4 values were a guess and changed the total and the rating.
    debt_paydown_pct = 0.0
    total_yield = round(div_pct + bb_pct + debt_paydown_pct, 2)
    if not div_known:
        # The number stays buybacks only for the scan field; say so instead of
        # calling the missing dividend zero and rating it as a full total.
        rating = "N/A (no dividend data)"
        summary = (f"Div N/A (dividend data missing) + Buybacks {bb_pct:.1f}% = "
                   f"{total_yield:.1f}% before dividends (debt paydown not counted).")
    else:
        if total_yield >= 8.0:
            rating = "Elite (>8%)"
        elif total_yield >= 5.0:
            rating = "Strong (5–8%)"
        elif total_yield >= 2.0:
            rating = "Moderate (2–5%)"
        else:
            rating = "Low (<2%)"
        summary = (f"Div {div_pct:.1f}% + Buybacks {bb_pct:.1f}% = {total_yield:.1f}% "
                   "Total Yield (debt paydown not counted).")
    return {"div_yield": div_pct, "buyback_yield": bb_pct, "debt_paydown": debt_paydown_pct, "total_yield": total_yield, "rating": rating, "summary": summary}

def calculate_valuation_percentile(tk, gaap: dict, price: float) -> dict:
    """Today's P/E ranked against 5 years of month-end P/E, using only EPS filed by each month."""
    out = {"current_multiple": np.nan, "multiple_type": "P/E", "low_5y": np.nan, "high_5y": np.nan,
           "percentile": np.nan, "rating": "N/A", "summary": "Not enough history."}
    try:
        h = tk.history(period="5y", interval="1mo", auto_adjust=False)
        if h.empty:
            return out
        px = h["Close"].dropna()   # split-only adjusted; matches as-filed EPS
        px.index = px.index.tz_localize(None)
        splits = tk.splits.copy()
        if len(splits):
            splits.index = splits.index.tz_localize(None)
        units = gaap.get("EarningsPerShareDiluted", {}).get("units", {}).get("USD/shares", [])
        eps = sorted((x["filed"], x["end"], x["val"]) for x in units
                     if x.get("form", "").startswith("10-K") and x.get("start")
                     and 330 <= (pd.Timestamp(x["end"]) - pd.Timestamp(x["start"])).days <= 400)
        def eps_at(date):
            known = [e for e in eps if pd.Timestamp(e[0]) <= date]
            if not known:
                return np.nan
            filed, _, val = max(known, key=lambda e: (e[1], e[0]))
            factor = splits[splits.index > pd.Timestamp(filed)].prod() if len(splits) else 1.0
            return val / factor
        pe = pd.Series([p / v if (v := eps_at(d + pd.offsets.MonthEnd(0))) > 0 else np.nan
                        for d, p in px.items()]).dropna()
        now = eps_at(pd.Timestamp.today())
        if len(pe) < 36 or not now > 0:
            return out
        cur = price / now
        pct = int(round((pe <= cur).mean() * 100))
        out.update(current_multiple=round(cur, 1), low_5y=round(pe.min(), 1), high_5y=round(pe.max(), 1),
                   percentile=pct, rating="Cheap vs own history" if pct <= 30 else ("Mid range" if pct <= 70 else "Expensive vs own history"),
                   summary=f"Annual-EPS P/E is above {pct}% of {len(pe)} monthly readings.")
    except Exception as exc:
        _swallow('calculate_valuation_percentile', exc)
    return out

def calculate_csuite_cluster(itx) -> dict:
    """Distinct senior officers with open-market purchases dated in the last 90 days."""
    if itx is None or itx.empty or not {"Text", "Position", "Insider", "Start Date"} <= set(itx.columns):
        return {"cluster_count": 0, "has_csuite": False, "conviction": "No data", "summary": "Insider data unavailable."}
    recent = pd.to_datetime(itx["Start Date"], errors="coerce") >= pd.Timestamp.today() - pd.Timedelta(days=90)
    buy = itx["Text"].astype(str).str.contains("purchase", case=False)
    senior = itx["Position"].astype(str).str.contains("chief|CEO|CFO|COO|president", case=False)
    n = int(itx[recent & buy & senior]["Insider"].nunique())
    return {"cluster_count": n, "has_csuite": n >= 2,
            "conviction": "Cluster" if n >= 2 else ("Single buyer" if n else "None"),
            "summary": f"{n} senior officer(s) reported purchases in the last 90 days (Yahoo data)."}

QUALITY_TAGS = {
    "ni": ["NetIncomeLoss", "ProfitLoss"],
    "ocf": ["NetCashProvidedByUsedInOperatingActivities"],
    "capex": ["PaymentsToAcquirePropertyPlantAndEquipment", "PaymentsToAcquireProductiveAssets"],
    "sh": ["WeightedAverageNumberOfDilutedSharesOutstanding"],
    "assets": ["Assets"], "ca": ["AssetsCurrent"], "cl": ["LiabilitiesCurrent"],
    "rev": ["Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax", "SalesRevenueNet"],
    "cogs": ["CostOfRevenue", "CostOfGoodsAndServicesSold"],
    "debt": ["LongTermDebtNoncurrent", "LongTermDebt"],
    "ebit": ["OperatingIncomeLoss"],
}


def _ramp(x, low, high, points=20.0):
    """Straight line from 0 points at `low` to `points` at `high`."""
    if not np.isfinite(_num(x)):
        return np.nan
    return float(np.clip((x - low) / (high - low), 0.0, 1.0) * points)


def quality_v2(us_gaap: dict, as_of: str) -> dict:
    """Quality score built from filings only (0-100, five equal parts).

    Parts: free cash flow on invested capital, gross profit on assets, return on
    invested capital, Piotroski F-score, and low accruals. The weights and the
    direction come from a 2014-2024 test of 133 S&P 500 names; each part had the
    same sign in the build half and the hold-out half. Missing parts are not scored
    as zero: the score is the average of the parts that the filings support, and a
    score needs at least three parts.
    """
    empty = {"score": np.nan, "parts": {}, "gates": ["NO FILINGS"], "gate_txt": "NO FILINGS"}
    if not us_gaap:
        return empty
    f = {k: annual_facts(us_gaap, tags, as_of) for k, tags in QUALITY_TAGS.items()}
    ends = sorted(e for e in f["ni"] if e in f["assets"] and e in f["ocf"])
    if not ends:
        return empty
    e0 = ends[-1]
    e1 = ends[-2] if len(ends) > 1 else None
    get = lambda d, e: (d or {}).get(e, np.nan)  # noqa: E731
    assets, ni, ocf = get(f["assets"], e0), get(f["ni"], e0), get(f["ocf"], e0)
    ca, cl = get(f["ca"], e0), get(f["cl"], e0)
    rev, cogs = get(f["rev"], e0), get(f["cogs"], e0)
    ebit, sh = get(f["ebit"], e0), get(f["sh"], e0)
    capex = get(f["capex"], e0)
    a1, n1, o1 = get(f["assets"], e1), get(f["ni"], e1), get(f["ocf"], e1)
    ca1, cl1, ltd1 = get(f["ca"], e1), get(f["cl"], e1), get(f["debt"], e1)
    rev1, cogs1, sh1 = get(f["rev"], e1), get(f["cogs"], e1), get(f["sh"], e1)
    ltd = get(f["debt"], e0)

    ic = assets - cl if (np.isfinite(assets) and np.isfinite(cl)) else np.nan
    # A missing capex tag is unknown, not zero capital spending: the free cash
    # flow stays blank and its part is not scored.
    fcf = (ocf - capex) if (np.isfinite(ocf) and np.isfinite(capex)) else np.nan
    roa = ni / assets if (np.isfinite(ni) and np.isfinite(assets) and assets > 0) else np.nan
    roa1 = n1 / a1 if (np.isfinite(n1) and np.isfinite(a1) and a1 > 0) else np.nan
    cr = ca / cl if (np.isfinite(ca) and np.isfinite(cl) and cl > 0) else np.nan
    cr1 = ca1 / cl1 if (np.isfinite(ca1) and np.isfinite(cl1) and cl1 > 0) else np.nan
    gm = (rev - cogs) / rev if (np.isfinite(rev) and rev > 0 and np.isfinite(cogs)) else np.nan
    gm1 = (rev1 - cogs1) / rev1 if (np.isfinite(rev1) and rev1 > 0 and np.isfinite(cogs1)) else np.nan
    turn = rev / assets if (np.isfinite(rev) and np.isfinite(assets) and assets > 0) else np.nan
    turn1 = rev1 / a1 if (np.isfinite(rev1) and np.isfinite(a1) and a1 > 0) else np.nan
    lev = ltd / assets if (np.isfinite(ltd) and np.isfinite(assets) and assets > 0) else np.nan
    lev1 = ltd1 / a1 if (np.isfinite(ltd1) and np.isfinite(a1) and a1 > 0) else np.nan

    # None means the filing gave nothing for that signal. A missing signal must
    # not count as a failed signal, so only the known ones are scored.
    signals = [
        (roa > 0) if np.isfinite(roa) else None,
        (ocf > 0) if np.isfinite(ocf) else None,
        (roa > roa1) if (np.isfinite(roa) and np.isfinite(roa1)) else None,
        (ocf > ni) if (np.isfinite(ocf) and np.isfinite(ni)) else None,
        (lev < lev1) if (np.isfinite(lev) and np.isfinite(lev1)) else None,
        (cr > cr1) if (np.isfinite(cr) and np.isfinite(cr1)) else None,
        (sh <= sh1 * 1.001) if (np.isfinite(sh) and np.isfinite(sh1) and sh1 > 0) else None,
        (gm > gm1) if (np.isfinite(gm) and np.isfinite(gm1)) else None,
        (turn > turn1) if (np.isfinite(turn) and np.isfinite(turn1)) else None,
    ]
    known_signals = [s for s in signals if s is not None]
    f_score = sum(1 for s in known_signals if s)
    # Fewer than six known signals is not a Piotroski score.
    f_part = (round(f_score / len(known_signals) * 20.0, 1)
              if len(known_signals) >= 6 else np.nan)

    parts = {
        "FCF / invested capital": _ramp(fcf / ic if (np.isfinite(ic) and ic > 0) else np.nan, 0.0, 0.20),
        "Gross profit / assets": _ramp((rev - cogs) / assets if (np.isfinite(rev) and np.isfinite(cogs)) else np.nan, 0.10, 0.50),
        "ROIC": _ramp(ebit / ic if (np.isfinite(ebit) and np.isfinite(ic) and ic > 0) else np.nan, 0.0, 0.30),
        "Piotroski F": f_part,
        "Low accruals": _ramp(-(ni - ocf) / assets if (np.isfinite(ni) and np.isfinite(ocf) and np.isfinite(assets) and assets > 0) else np.nan, -0.10, 0.10),
    }
    known = {k: v for k, v in parts.items() if np.isfinite(_num(v))}
    # Each part is worth 20 points, so five parts are worth 100.
    score = round(float(np.mean(list(known.values())) * 5.0), 1) if len(known) >= 3 else np.nan

    gates = []
    if np.isfinite(sh) and np.isfinite(sh1) and sh1 > 0 and sh > sh1 * 1.02:
        gates.append("SHARES UP >2%")
    if np.isfinite(ltd) and np.isfinite(assets) and assets > 0 and ltd / assets > 0.60:
        gates.append("DEBT >60% OF ASSETS")
    return {"score": score, "parts": {k: (round(v, 1) if np.isfinite(_num(v)) else np.nan)
                                       for k, v in parts.items()},
            "gates": gates, "gate_txt": ", ".join(gates) if gates else "PASS"}


def _quality_status_row(res: dict | None) -> dict | None:
    """One audit dict with the same quality, buy-zone and action guard as a scan."""
    if not isinstance(res, dict):
        return res
    try:
        return apply_quality_status(pd.DataFrame([res])).iloc[0].to_dict()
    except Exception as exc:
        _swallow("quality_status_row", exc)
        return res


def _price_precision(x) -> float:
    """Keep sub-dollar prices real; a $0.00005 stock must not print as $0.00."""
    v = _num(x)
    if not np.isfinite(v):
        return np.nan
    v = float(v)
    if abs(v) < 0.01:
        out = round(v, 6)
    elif abs(v) < 1.0:
        out = round(v, 4)
    else:
        out = round(v, 2)
    if v > 0 and out <= 0:
        return v
    return out


# ==============================================================================
# 4. 16-TEST SCORING ENGINE & SINGLE-STOCK AUDIT (WITH RATE-LIMIT PROTECTION)
# ==============================================================================
def _audit_ticker_compute(ticker: str, cik: str, fv_company: str = "", fv_sector: str = "", fv_industry: str = "", fv_country: str = "", cache_ver: str = "unversioned", allow_partnership: bool = False, fresh: bool = False) -> dict | None:
    """One full audit. `fresh=True` asks Yahoo and SEC for current data."""
    try:
        tk = yf.Ticker(ticker)
        info = {}
        try:
            info = tk.info or {}
        except Exception as exc:
            _swallow('_cached_audit_ticker', exc)
            info = {}

        price = info.get("currentPrice") or info.get("regularMarketPrice")
        hi_52 = info.get("fiftyTwoWeekHigh")
        lo_52 = info.get("fiftyTwoWeekLow")
        # Unknown stays unknown: a 0 here became a "Small-Cap" label and the
        # wider margin of safety that goes with it, from no data at all.
        mkt_cap = info.get("marketCap") or np.nan
        shares_out = info.get("sharesOutstanding") or 0.0

        try:
            fi = tk.fast_info
            if not price and getattr(fi, "last_price", None):
                price = float(fi.last_price)
            if not hi_52 and getattr(fi, "year_high", None):
                hi_52 = float(fi.year_high)
            if not lo_52 and getattr(fi, "year_low", None):
                lo_52 = float(fi.year_low)
            if not np.isfinite(_num(mkt_cap)) and getattr(fi, "market_cap", None):
                mkt_cap = float(fi.market_cap)
            if not shares_out and getattr(fi, "shares", None):
                shares_out = float(fi.shares)
        except Exception as exc:
            _swallow('_cached_audit_ticker', exc)

        hist = tk.history(period="3y")
        if not price or pd.isna(price):
            if hist.empty:
                return None
            price = float(hist["Close"].iloc[-1])

        if not hi_52 and not hist.empty:
            hi_52 = float(hist["High"].tail(252).max())
        if not lo_52 and not hist.empty:
            lo_52 = float(hist["Low"].tail(252).min())
        hi_52 = hi_52 if hi_52 and np.isfinite(hi_52) else np.nan
        lo_52 = lo_52 if lo_52 and np.isfinite(lo_52) else np.nan

        name = info.get("shortName") or fv_company or ticker
        sector = info.get("sector") or fv_sector or "Other"
        industry = info.get("industry") or fv_industry or "General"
        country = info.get("country") or fv_country or GLOBAL_ADR_META.get(ticker, {}).get("Country", "United States")
        is_adr = (country.strip() not in ["United States", "USA", "US", ""]) or (ticker in GLOBAL_ADR_META)

        _et = _helper("entity_type")
        partnership_flag = False
        entity_type = ""
        if _et is not None:
            try:
                _ent = _et.classify_entity(
                    name=fv_company or name, alt_name=name,
                    quote_type=info.get("quoteType") or "", cik=cik,
                )
                partnership_flag = bool(_ent.get("is_partnership"))
                entity_type = str(_ent.get("entity_type") or "")
            except Exception as exc:
                _swallow('_cached_audit_ticker', exc)
        if (is_partnership_entity(name, industry) or partnership_flag) and not allow_partnership:
            return None

        pe = info.get("trailingPE") or info.get("forwardPE") or np.nan
        pb = info.get("priceToBook") or np.nan
        roe = info.get("returnOnEquity")
        roa = info.get("returnOnAssets")
        de_raw = info.get("debtToEquity")
        de_ratio = (float(de_raw) / 100.0) if de_raw is not None and pd.notna(de_raw) else np.nan
        negative_equity = False
        if np.isfinite(de_ratio) and de_ratio < 0:
            negative_equity = True
            de_ratio = np.nan
        curr_raw = info.get("currentRatio")
        curr_ratio = float(curr_raw) if curr_raw is not None and pd.notna(curr_raw) else np.nan
        eps_growth = info.get("earningsQuarterlyGrowth") if info.get("earningsQuarterlyGrowth") is not None else info.get("earningsGrowth")
        try:  # one odd quarter off a tiny base must not drive the score or fair value
            eps_growth = float(np.clip(float(eps_growth), -0.60, 0.60))
        except (TypeError, ValueError) as exc:
            _swallow('_cached_audit_ticker', exc)
            eps_growth = np.nan
        rev_growth = info.get("revenueGrowth")
        try:  # None here raised inside np.isfinite later and dropped the whole ticker
            rev_growth = float(np.clip(float(rev_growth), -0.95, 3.0))
        except (TypeError, ValueError) as exc:
            _swallow('_cached_audit_ticker', exc)
            rev_growth = np.nan
        fcf = info.get("freeCashflow")
        net_inc = info.get("netIncomeToCommon")
        total_cash = info.get("totalCash")
        total_debt = info.get("totalDebt")
        ebitda = info.get("ebitda")
        gross_margins = info.get("grossMargins")
        op_margins = info.get("operatingMargins")
        payout_ratio = info.get("payoutRatio")

        # Fallback to financial statements if Yahoo throttled tk.info or omitted balance-sheet ratios
        if (
            roe is None or fcf is None or net_inc is None
            or pd.isna(de_ratio) or pd.isna(curr_ratio) or pd.isna(pb)
        ):
            try:
                inc_s = tk.income_stmt
                bal_s = tk.balance_sheet
                cf_s = tk.cashflow
                if inc_s is not None and not inc_s.empty:
                    if net_inc is None and "Net Income" in inc_s.index:
                        net_inc = float(inc_s.loc["Net Income"].dropna().iloc[0])
                    if (ebitda is None or pd.isna(ebitda)) and "EBITDA" in inc_s.index:
                        ebitda = float(inc_s.loc["EBITDA"].dropna().iloc[0])
                    if (gross_margins is None or pd.isna(gross_margins) or float(gross_margins) == 0.0) and "Gross Profit" in inc_s.index and "Total Revenue" in inc_s.index:
                        gp = float(inc_s.loc["Gross Profit"].dropna().iloc[0])
                        tr = float(inc_s.loc["Total Revenue"].dropna().iloc[0])
                        if tr > 0:
                            gross_margins = gp / tr
                if bal_s is not None and not bal_s.empty:
                    eq_val = None
                    for eq_k in ["Stockholders Equity", "Common Stock Equity", "Total Equity Gross Minority Interest"]:
                        if eq_k in bal_s.index and not bal_s.loc[eq_k].dropna().empty:
                            eq_val = float(bal_s.loc[eq_k].dropna().iloc[0])
                            break
                    if total_cash is None:
                        for cash_k in ["Cash Cash Equivalents And Short Term Investments", "Cash And Cash Equivalents", "Cash And Cash Equivalents And Short Term Investments"]:
                            if cash_k in bal_s.index and not bal_s.loc[cash_k].dropna().empty:
                                total_cash = float(bal_s.loc[cash_k].dropna().iloc[0])
                                break
                    if roe is None and net_inc is not None and eq_val is not None and eq_val > 0:
                        eq_series = None
                        for eq_k in ["Stockholders Equity", "Common Stock Equity", "Total Equity Gross Minority Interest"]:
                            if eq_k in bal_s.index:
                                eq_series = bal_s.loc[eq_k].dropna()
                                if not eq_series.empty:
                                    break
                        avg_eq = (float(eq_series.iloc[0]) + float(eq_series.iloc[1])) / 2.0 if eq_series is not None and len(eq_series) >= 2 and float(eq_series.iloc[1]) > 0 else eq_val
                        roe = net_inc / avg_eq if avg_eq > 0 else np.nan
                    if total_debt is None and "Total Debt" in bal_s.index and not bal_s.loc["Total Debt"].dropna().empty:
                        total_debt = float(bal_s.loc["Total Debt"].dropna().iloc[0])
                    if pd.isna(de_ratio) and total_debt is not None and eq_val is not None:
                        if eq_val > 0:
                            de_ratio = total_debt / eq_val
                        elif eq_val <= 0:
                            # Negative equity is a fact. Do not save a fake 9.99
                            # debt/equity ratio; scoring uses this flag instead.
                            negative_equity = True
                            de_ratio = np.nan
                    if pd.isna(pb) and mkt_cap > 0 and eq_val is not None and eq_val > 0:
                        pb = mkt_cap / eq_val
                    if pd.isna(curr_ratio) and "Current Assets" in bal_s.index and "Current Liabilities" in bal_s.index:
                        ca_s = bal_s.loc["Current Assets"].dropna()
                        cl_s = bal_s.loc["Current Liabilities"].dropna()
                        if not ca_s.empty and not cl_s.empty and float(cl_s.iloc[0]) > 0:
                            curr_ratio = float(ca_s.iloc[0]) / float(cl_s.iloc[0])
                if cf_s is not None and not cf_s.empty and fcf is None:
                    if "Free Cash Flow" in cf_s.index and not cf_s.loc["Free Cash Flow"].dropna().empty:
                        fcf = float(cf_s.loc["Free Cash Flow"].dropna().iloc[0])
                    elif "Operating Cash Flow" in cf_s.index and "Capital Expenditure" in cf_s.index:
                        ocf_v = float(cf_s.loc["Operating Cash Flow"].dropna().iloc[0])
                        cap_v = float(cf_s.loc["Capital Expenditure"].dropna().iloc[0])
                        fcf = ocf_v + cap_v
            except Exception as exc:
                _swallow('_cached_audit_ticker', exc)

        roe = float(roe) if roe is not None and pd.notna(roe) else np.nan
        roa = float(roa) if roa is not None and pd.notna(roa) else np.nan
        de_ratio = float(de_ratio) if pd.notna(de_ratio) else np.nan
        fcf = float(fcf) if fcf is not None and pd.notna(fcf) else np.nan
        net_inc = float(net_inc) if net_inc is not None and pd.notna(net_inc) else np.nan
        total_debt = float(total_debt) if total_debt is not None and pd.notna(total_debt) else np.nan
        total_cash = float(total_cash) if total_cash is not None and pd.notna(total_cash) else np.nan
        ebitda = float(ebitda) if ebitda is not None and pd.notna(ebitda) else np.nan
        gross_margins = float(gross_margins) if gross_margins is not None and pd.notna(gross_margins) else np.nan
        op_margins = float(op_margins) if op_margins is not None and pd.notna(op_margins) else np.nan
        payout_ratio = float(payout_ratio) if payout_ratio is not None and pd.notna(payout_ratio) else np.nan
        if (pe is None or pd.isna(pe)) and mkt_cap > 0 and np.isfinite(net_inc) and net_inc > 0:
            pe = mkt_cap / net_inc

        analyst_target = info.get("targetMeanPrice")
        try:  # a target under 0.3x or over 3x the price is almost always bad data
            if analyst_target is not None and not (0.3 * float(price) <= float(analyst_target) <= 3.0 * float(price)):
                analyst_target = None
        except (TypeError, ValueError) as exc:
            _swallow('_cached_audit_ticker', exc)
            analyst_target = None
        if not shares_out and mkt_cap > 0 and price > 0:
            shares_out = mkt_cap / price
        if (not np.isfinite(_num(mkt_cap)) and np.isfinite(_num(price)) and float(price) > 0
                and np.isfinite(_num(shares_out)) and float(shares_out) > 0):
            mkt_cap = float(price) * float(shares_out)
        # The share count must be a real number before any division uses it.
        shares_out = float(shares_out) if (np.isfinite(_num(shares_out))
                                           and float(shares_out) > 0) else np.nan

        # No default beta: 1.0 is not a measured value and it was shown as one.
        try:
            beta = float(info.get("beta")) if pd.notna(info.get("beta")) else np.nan
        except (TypeError, ValueError) as exc:
            _swallow('_cached_audit_ticker', exc)
            beta = np.nan
        div_rate = info.get("dividendRate")
        div_yield = (float(div_rate) / float(price) * 100.0
                     if div_rate is not None and pd.notna(div_rate) else np.nan)

        # Reporting currency differs from the share price currency (foreign companies / ADRs):
        # convert every money amount, and take per-share figures from totals over the share
        # count implied by market cap (Yahoo's per-share figures are per ordinary share).
        eps_ttm_in, eps_fwd_in, bvps_in = info.get("trailingEps"), info.get("forwardEps"), info.get("bookValue")
        fin_ccy, px_ccy = info.get("financialCurrency"), info.get("currency")
        ccy_blocked, ccy_note = False, ""
        fx_use, ord_per_adr = 1.0, 1.0
        if fin_ccy and px_ccy and fin_ccy != px_ccy:
            fx_m = fx_multiplier(fin_ccy, px_ccy, fresh=fresh)
            adr_sh = (mkt_cap / float(price)) if (mkt_cap and mkt_cap > 0 and price > 0) else None
            if fx_m is None or adr_sh is None or px_ccy in _SUBUNITS:
                ccy_blocked = True
                fx_use = None
                # Never mix reporting-currency money amounts with a price in
                # another currency. Without a rate these fields stay blank.
                fcf = net_inc = total_debt = total_cash = ebitda = np.nan
                eps_ttm_in = eps_fwd_in = bvps_in = None
            else:
                fx_use = float(fx_m)
                fcf, net_inc, total_debt, total_cash, ebitda = (x * fx_m for x in (fcf, net_inc, total_debt, total_cash, ebitda))
                shares_out = adr_sh
                eps_ttm_in, eps_fwd_in = net_inc / adr_sh, None
                bvps_in = None
                try:
                    bs = tk.balance_sheet
                    for eq_k in ("Stockholders Equity", "Common Stock Equity", "Total Equity Gross Minority Interest"):
                        if bs is not None and eq_k in bs.index and not bs.loc[eq_k].dropna().empty:
                            eq_conv = float(bs.loc[eq_k].dropna().iloc[0]) * fx_m
                            bvps_in = eq_conv / adr_sh if eq_conv > 0 else None
                            break
                except Exception as exc:
                    _swallow('_cached_audit_ticker', exc)
                    bvps_in = None
                pe = (float(price) / eps_ttm_in) if eps_ttm_in > 0 else np.nan
                pb = (float(price) / bvps_in) if (bvps_in and bvps_in > 0) else np.nan
                ords = info.get("sharesOutstanding")
                ord_per_adr = (float(ords) / float(adr_sh)) if (ords and adr_sh and adr_sh > 0) else 1.0
                per_adr = f", about {ord_per_adr:.1f} ordinary shares per ADR" if ords and adr_sh else ""
                ccy_note = f"{fin_ccy} converted to {px_ccy} at today's rate{per_adr}"

        mom_12_1m = np.nan
        ret_tail = []
        avg_dollar_volume_20d = np.nan
        if len(hist) >= 20 and "Volume" in hist.columns:
            try:
                _c20 = pd.to_numeric(hist["Close"].tail(20), errors="coerce")
                _v20 = pd.to_numeric(hist["Volume"].tail(20), errors="coerce").fillna(0.0)
                if len(_c20) >= 20 and int((_v20 > 0).sum()) >= 10:
                    avg_dollar_volume_20d = float((_c20 * _v20).mean())
            except Exception as exc:
                _swallow('_cached_audit_ticker', exc)
        five_year_growth_est_pct = np.nan
        try:
            _ge = tk.growth_estimates
            if _ge is not None and not _ge.empty and "LTG" in _ge.index:
                for _col in ("stockTrend", "indexTrend"):
                    if _col in _ge.columns:
                        _gv = _num(_ge.loc["LTG", _col])
                        if np.isfinite(_gv):
                            five_year_growth_est_pct = float(_gv * 100.0 if abs(_gv) <= 2.0 else _gv)
                            break
        except Exception as exc:
            _swallow('_cached_audit_ticker', exc)
        if len(hist) > 60:
            rets = hist["Close"].pct_change().dropna()
            ret_tail = [round(float(x), 5) for x in rets.tail(65).tolist()]
            vol_3y = float(rets.std() * np.sqrt(252) * 100)
            dma_200 = float(hist["Close"].tail(200).mean()) if len(hist) >= 200 else np.nan
            if len(hist) >= 252:
                c_1m = float(hist["Close"].iloc[-21])
                c_12m = float(hist["Close"].iloc[-252])
                if c_12m > 0:
                    mom_12_1m = round(((c_1m - c_12m) / c_12m) * 100.0, 1)
        else:
            vol_3y = np.nan
            dma_200 = np.nan
        trend_200 = ("Above 200-DMA" if price >= dma_200 else "Below 200-DMA") if np.isfinite(dma_200) else "N/A (history <200d)"

        # Volume accumulation vs distribution (20D vs 50D avg & up-day vs down-day volume)
        vol_ratio_20_50 = np.nan
        up_dn_vol_ratio = np.nan
        if len(hist) >= 50 and "Volume" in hist.columns:
            vols = hist["Volume"].fillna(0.0)
            v50 = float(vols.tail(50).mean())
            v20 = float(vols.tail(20).mean())
            if v50 > 0:
                vol_ratio_20_50 = round(v20 / v50, 2)
            h21 = hist.tail(21)
            chgs = h21["Close"].diff().iloc[1:]
            v21 = h21["Volume"].iloc[1:]
            up_v = float(v21[chgs >= 0].sum())
            dn_v = float(v21[chgs < 0].sum())
            if dn_v > 0:
                up_dn_vol_ratio = round(up_v / dn_v, 2)
            elif up_v > 0:
                up_dn_vol_ratio = np.nan   # no down-volume day: the ratio is undefined

        # Analyst EPS revisions & Insider Form 4 cluster lookup
        eps_rev_net = 0
        try:
            rev_df = tk.eps_revisions
            if rev_df is not None and not rev_df.empty:
                up30 = float(rev_df.get("upLast30days", pd.Series([0])).iloc[0] or 0)
                dn30 = float(rev_df.get("downLast30days", pd.Series([0])).iloc[0] or 0)
                eps_rev_net = int(up30 - dn30)
        except Exception as exc:
            _swallow('_cached_audit_ticker', exc)

        insider_buys_cnt = 0
        insider_net_buys = 0
        try:
            itx = tk.insider_transactions
            if itx is not None and not itx.empty and "Text" in itx.columns:
                recent_itx = itx[pd.to_datetime(itx["Start Date"], errors="coerce") >= pd.Timestamp.today() - pd.Timedelta(days=90)]
                txt_col = recent_itx["Text"].astype(str).str.lower()
                buys_n = int(txt_col.str.contains("purchase|buy").sum())
                sells_n = int(txt_col.str.contains("sale|sell").sum())
                insider_buys_cnt = buys_n
                insider_net_buys = buys_n - sells_n
        except Exception as exc:
            _swallow('_cached_audit_ticker', exc)

        sec = fetch_sec_xbrl_metrics(ticker, cik, mkt_cap, partnership=partnership_flag,
                                     fx_m=fx_use, ord_per_adr=ord_per_adr, fresh=fresh)
        # A missing 52-week range is not "in the middle of its range". 50.0 here
        # was an invented number on the screen and in a leader rank.
        pos_52w = ((price - lo_52) / (hi_52 - lo_52) * 100.0
                   if (np.isfinite(_num(hi_52)) and np.isfinite(_num(lo_52))
                       and np.isfinite(_num(price)) and hi_52 > lo_52)
                   else np.nan)
        if not np.isfinite(_num(mkt_cap)):
            # No cap means no size class. Unknown takes the tighter bar, never
            # the small-cap discount.
            cap_tier = "Unknown"
        else:
            cap_tier = "Large-Cap" if mkt_cap >= 10e9 else ("Mid-Cap" if mkt_cap >= 2e9 else "Small-Cap")
        pe_val = float(pe) if (pe is not None and pd.notna(pe) and float(pe) > 0) else np.nan
        pb_val = float(pb) if (pb is not None and pd.notna(pb) and float(pb) > 0) else np.nan

        is_fin_flag = is_financial_sector(ticker, sector, industry)
        if is_fin_flag:
            nd_ebitda_for_fund = np.nan
        elif (np.isfinite(ebitda) and ebitda > 0 and np.isfinite(total_debt) and np.isfinite(total_cash)):
            nd_ebitda_for_fund = (total_debt - total_cash) / ebitda
        else:
            nd_ebitda_for_fund = np.nan
        _fund = Fundamentals(
            ticker=ticker, as_of=datetime.date.today().isoformat(),
            sector=sector, industry=industry,
            is_financial=is_fin_flag,
            fin_subsector=classify_financial_subsector(ticker, industry),
            cap_tier=cap_tier,
            price=float(price), market_cap=mkt_cap, shares_out=shares_out,
            hi_52=hi_52, lo_52=lo_52, dma_200=dma_200, vol_3y=vol_3y, beta=beta,
            pe=pe, pb=pb,
            eps_ttm=eps_ttm_in,
            eps_fwd=eps_fwd_in,
            book_value_per_share=bvps_in,
            analyst_target=analyst_target,
            roe=roe, roa=roa, gross_margin=gross_margins, op_margin=op_margins,
            de_ratio=de_ratio, current_ratio=curr_ratio,
            eps_growth=eps_growth, rev_growth=rev_growth,
            rev_cagr_3y=sec.get("rev_cagr_3y", np.nan),
            fcf=fcf, net_income=net_inc, total_debt=total_debt,
            total_cash=total_cash, ebitda=ebitda,
            net_debt_ebitda=nd_ebitda_for_fund,
            dividend_yield=div_yield, payout_ratio=payout_ratio,
            altman_z=sec["altman_z"],
            gp_assets_pct=sec.get("gp_assets_pct", np.nan),
            ohlson_o=sec.get("ohlson_o", np.nan),
            sec_margin_std=sec["sec_margin_std"],
            sec_sbc_ocf=sec["sec_sbc_ocf"],
            sec_dilution_cagr=sec["sec_dilution_cagr"],
            negative_equity=bool(negative_equity),
            roiic_pct=sec["roiic_pct"],
            # EBIT/EV is not a bank measure (deposits are funding, not debt), so
            # the earnings-yield band stays out of the bank Value + Quality test.
            ebit=(sec.get("sec_ebit", np.nan) if not is_fin_flag else np.nan),
            roic_pct=sec.get("roic_pct", np.nan),
            f_score=sec.get("f_score", np.nan),
            accruals_ratio=sec.get("accruals_ratio", np.nan),
            beneish_m=sec.get("beneish_m", np.nan),
            momentum_12_1=(mom_12_1m / 100.0) if np.isfinite(mom_12_1m) else np.nan,
            cfo=sec.get("cfo", np.nan),
            total_assets=sec.get("total_assets", np.nan),
        )
        _s = score_stock(_fund)
        test_scores = _s.tests
        gates = _s.gates
        composite = _s.composite
        test_summary = _s.test_summary
        strat_pts, inst_pts = _s.strat_pts, _s.inst_pts
        bucket = _s.bucket
        fair_val = _s.fair_value
        safe_buy = _s.safe_buy
        diff_pct = _s.diff_pct
        status = _s.status
        fair_gap_pct = _s.fair_gap_pct
        if ccy_blocked:
            # No exchange rate or share count to convert with: give no valuation
            # rather than one that only repeats the price back. The model gap
            # quotes that same fair value, so it goes blank with it.
            fair_val, diff_pct, safe_buy, fair_gap_pct = np.nan, np.nan, np.nan, np.nan
            status = f"Foreign Currency (no valuation, {fin_ccy} reports)"
        moat_count = _s.moat_count
        roic_spread = _s.roic_spread
        fcf_conv = _s.fcf_conv
        val_model = _s.val_model
        fcf_conv_pct = (round(_s.fcf_conv * 100, 0)
                        if (not _s.is_financial and np.isfinite(_num(_s.fcf_conv))) else np.nan)

        # 5-Signal Individual Stock Rise/Fall Forecaster
        # The target signal reads the analyst target only. Using our own fair value
        # here made the signal circular and tied it to a later re-pricing pass.
        target_upside_pct = ((float(analyst_target) - float(price)) / float(price) * 100.0
                             if (analyst_target and analyst_target > 0) else np.nan)
        if not np.isfinite(target_upside_pct):
            f_rev_pts, f_rev_txt = 0, "N/A (no analyst target)"
        elif eps_rev_net > 0 or (eps_growth >= 0.10 and target_upside_pct >= 8.0):
            f_rev_pts, f_rev_txt = 1, f"Bullish (Target {target_upside_pct:+.1f}%)"
        elif eps_rev_net < -1 or target_upside_pct < -5.0 or eps_growth < -0.05:
            f_rev_pts, f_rev_txt = -1, f"Bearish (Target {target_upside_pct:+.1f}%)"
        else:
            f_rev_pts, f_rev_txt = 0, f"Neutral (Target {target_upside_pct:+.1f}%)"

        if insider_buys_cnt >= 3 or insider_net_buys >= 3:
            f_ins_pts, f_ins_txt = 1, f"Cluster Buy ({max(insider_buys_cnt, insider_net_buys)})"
        elif insider_net_buys >= 1:
            f_ins_pts, f_ins_txt = 1, f"Net Buy (+{insider_net_buys})"
        elif insider_net_buys <= -3:
            f_ins_pts, f_ins_txt = -1, f"Heavy Selling ({insider_net_buys})"
        elif is_adr:
            f_ins_pts, f_ins_txt = 0, "ADR (20-F Filer)"
        else:
            f_ins_pts, f_ins_txt = 0, "No Cluster"

        if _s.is_financial:
            if roe >= 0.14 and payout_ratio <= 0.65 and vol_3y <= 32.0:
                f_acc_pts, f_acc_txt = 1, f"Quality (ROE {roe*100:.0f}%)"
            elif vol_3y > 42.0 or payout_ratio > 0.90:
                f_acc_pts, f_acc_txt = -1, "Payout/Vol Risk"
            else:
                f_acc_pts, f_acc_txt = 0, "Moderate"
        else:
            if fcf > 0 and fcf_conv >= 0.90:
                f_acc_pts, f_acc_txt = 1, f"Cash-Backed ({fcf_conv*100:.0f}%)"
            elif fcf_conv < 0.60 or (net_inc > 0 and fcf < 0):
                f_acc_pts, f_acc_txt = -1, f"Accrual Risk ({fcf_conv*100:.0f}%)"
            elif np.isfinite(fcf_conv):
                f_acc_pts, f_acc_txt = 0, f"Moderate ({fcf_conv*100:.0f}%)"
            else:
                f_acc_pts, f_acc_txt = 0, "N/A (cash conversion missing)"

        above_200 = np.isfinite(dma_200) and float(price) >= float(dma_200)
        if above_200 and ((np.isfinite(up_dn_vol_ratio) and up_dn_vol_ratio >= 1.10) or (np.isfinite(vol_ratio_20_50) and vol_ratio_20_50 >= 1.05)):
            _vr = up_dn_vol_ratio if np.isfinite(up_dn_vol_ratio) else vol_ratio_20_50
            f_vol_pts, f_vol_txt = 1, f"Accumulation ({_vr:.2f}x)"
        elif np.isfinite(up_dn_vol_ratio) and (not above_200) and up_dn_vol_ratio < 0.92:
            f_vol_pts, f_vol_txt = -1, f"Distribution ({up_dn_vol_ratio:.2f}x)"
        elif not np.isfinite(dma_200) or not np.isfinite(up_dn_vol_ratio):
            f_vol_pts, f_vol_txt = 0, "N/A (insufficient price/volume history)"
        else:
            _vr = vol_ratio_20_50 if np.isfinite(vol_ratio_20_50) else up_dn_vol_ratio
            f_vol_pts, f_vol_txt = 0, f"{'Above' if above_200 else 'Below'} 200 ({_vr:.2f}x)"

        dil_cagr = float(sec["sec_dilution_cagr"]) if pd.notna(sec["sec_dilution_cagr"]) else np.nan
        if np.isfinite(dil_cagr) and dil_cagr <= -0.5:
            f_sh_pts, f_sh_txt = 1, f"Net Buyback ({dil_cagr:.1f}%)"
        elif np.isfinite(dil_cagr) and dil_cagr > 2.0:
            f_sh_pts, f_sh_txt = -1, f"Diluting (+{dil_cagr:.1f}%)"
        else:
            f_sh_pts, f_sh_txt = 0, (f"Stable ({dil_cagr:+.1f}%)" if np.isfinite(dil_cagr) else "N/A (SEC share data missing)")

        f_total = f_rev_pts + f_ins_pts + f_acc_pts + f_vol_pts + f_sh_pts - (1 if gates else 0)
        if f_total >= 3:
            f_verdict = f"Tailwind (+{f_total})"
        elif f_total >= 1:
            f_verdict = f"Constructive (+{f_total})"
        elif f_total <= -2:
            f_verdict = f"Headwind ({f_total})"
        else:
            f_verdict = f"Mixed ({f_total:+d})"

        forecaster_breakdown = {
            "Analyst Revisions & Target": (f_rev_pts, f_rev_txt),
            "Insider Buying (Form 4)": (f_ins_pts, f_ins_txt),
            "Accruals / Cash Quality": (f_acc_pts, f_acc_txt),
            "200-DMA & Volume Flow": (f_vol_pts, f_vol_txt),
            "Buybacks vs. Dilution": (f_sh_pts, f_sh_txt),
        }

        # Berkshire, Vanguard & Institutional Deep Audit + Sell Discipline
        is_fin_flag = is_financial_sector(ticker, sector, industry)
        rf_pct = current_rf_pct()
        if np.isfinite(_num(mkt_cap)) and float(mkt_cap) > 0:
            eff_mkt_cap = float(mkt_cap)
        elif (np.isfinite(_num(price)) and float(price) > 0
              and np.isfinite(_num(shares_out)) and float(shares_out) > 0):
            eff_mkt_cap = float(price) * float(shares_out)
        else:
            eff_mkt_cap = np.nan
        net_debt_val = 0.0 if is_fin_flag else (float(sec["sec_net_debt"]) if pd.notna(sec["sec_net_debt"]) else ((total_debt - total_cash) if np.isfinite(total_debt) and np.isfinite(total_cash) else np.nan))
        ev_val = (max(eff_mkt_cap + net_debt_val, eff_mkt_cap * 0.5, 1.0)
                  if (np.isfinite(eff_mkt_cap) and np.isfinite(net_debt_val)) else np.nan)
        est_ebit = float(sec["sec_ebit"]) if pd.notna(sec["sec_ebit"]) else np.nan

        de_for_calc = float(de_ratio) if np.isfinite(de_ratio) else np.nan
        if pd.notna(sec["roiic_pct"]):
            roiic_pct = float(sec["roiic_pct"])
        else:
            roiic_pct = np.nan

        gp_assets_pct = float(sec["gp_assets_pct"]) if pd.notna(sec["gp_assets_pct"]) else np.nan

        if pd.notna(sec["owner_eps"]):
            owner_eps = float(sec["owner_eps"])
        elif not ccy_blocked and np.isfinite(fcf) and np.isfinite(shares_out) and shares_out > 0:
            owner_eps = round(float(fcf / shares_out), 2)
        else:
            owner_eps = np.nan
        owner_yield = round((owner_eps / max(float(price), 0.01)) * 100.0, 2) if np.isfinite(owner_eps) else np.nan

        # No cap either way: a tiny EBIT can give a real 300x multiple, and a 99x
        # cap would print 99.0x as if that were the measurement.
        ev_ebit = np.nan if is_fin_flag else (round(float(ev_val / est_ebit), 1) if np.isfinite(ev_val) and np.isfinite(est_ebit) and est_ebit > 0 else np.nan)
        # Use the same rounded P/E that the saved row shows, so the label and
        # the value cannot disagree at the 0-99 boundary (for example 98.96).
        pe_saved = round(pe_val, 1) if np.isfinite(pe_val) else np.nan
        fcf_ev_yield = round((1.0 / pe_val) * 100.0, 2) if (is_fin_flag and 0 < pe_saved < 99) else round((fcf / ev_val) * 100.0, 2)

        int_cov = float(sec["interest_cov"]) if pd.notna(sec["interest_cov"]) else np.nan

        asset_growth_pct = float(sec["asset_growth_pct"]) if pd.notna(sec["asset_growth_pct"]) else np.nan
        accruals_pct = float(sec["accruals_pct"]) if pd.notna(sec["accruals_pct"]) else np.nan
        # Compare receivables growth with revenue growth over the same annual
        # SEC periods. Yahoo's revenueGrowth is a different period, so mixing
        # the two was an apples-to-oranges gap.
        ar_gap = (round(float(sec["ar_growth_pct"]) - float(sec.get("rev_growth_pct", np.nan)), 1)
                  if pd.notna(sec["ar_growth_pct"]) and pd.notna(sec.get("rev_growth_pct"))
                  and np.isfinite(_num(sec.get("rev_growth_pct"))) else np.nan)

        accounting_inputs = [np.isfinite(x) for x in (fcf_conv, accruals_pct, ar_gap)]
        accounting_observed = any(accounting_inputs) or pd.notna(sec["altman_z"]) or pd.notna(sec["sec_margin_std"])
        if (not is_fin_flag and ((np.isfinite(fcf_conv) and fcf_conv < 0.55) or (np.isfinite(accruals_pct) and accruals_pct > 6.0) or (np.isfinite(ar_gap) and ar_gap > 12.0))) or (pd.notna(sec["altman_z"]) and sec["altman_z"] < 1.8):
            acc_flag = "Red Flag"
        elif (not is_fin_flag and ((np.isfinite(fcf_conv) and fcf_conv < 0.78) or (np.isfinite(accruals_pct) and accruals_pct > 3.0) or (np.isfinite(ar_gap) and ar_gap > 6.0))) or (pd.notna(sec["sec_margin_std"]) and sec["sec_margin_std"] > 5.0):
            acc_flag = "Watch"
        else:
            acc_flag = "Clean" if accounting_observed else "Insufficient Data"

        nd_ebitda_val = float(nd_ebitda_for_fund) if (not is_fin_flag and np.isfinite(nd_ebitda_for_fund)) else np.nan
        debt_danger = ((not is_fin_flag and np.isfinite(nd_ebitda_val) and nd_ebitda_val > 3.5)
                       or (np.isfinite(int_cov) and int_cov < 3.0))
        debt_ok = ((np.isfinite(de_ratio) and de_ratio <= 0.90 and np.isfinite(int_cov) and int_cov >= 5.0)
                   if is_fin_flag else (np.isfinite(nd_ebitda_val) and nd_ebitda_val <= 2.2 and np.isfinite(int_cov) and int_cov >= 5.0))
        gate_list = list(gates or [])
        sell_action, sell_reason = sell_discipline({
            "Price": price, "Fair Value": fair_val, "EV / EBIT": ev_ebit,
            "FCF/EV %": fcf_ev_yield, "Status": status, "Accounting": acc_flag,
            "Gates": ", ".join(gate_list) if gate_list else "PASS",
            "_risk": {"gates": gate_list, "debt_danger": bool(debt_danger),
                      "acc_flag": acc_flag, "roic_spread": float(roic_spread),
                      "rf_pct": float(rf_pct), "is_fin": bool(is_fin_flag)},
        })

        roiic_pts = 0 if pd.isna(roiic_pct) else (1 if roiic_pct >= 15.0 else (0 if roiic_pct >= 8.0 else -1))
        gp_pts = (1 if (np.isfinite(roe) and np.isfinite(op_margins) and roe >= 0.16 and op_margins >= 0.15) else (0 if np.isfinite(roe) and roe >= 0.11 else -1)) if is_fin_flag else (1 if (np.isfinite(gp_assets_pct) and np.isfinite(gross_margins) and gp_assets_pct >= 28.0 and gross_margins >= 0.35) else (0 if np.isfinite(gp_assets_pct) and gp_assets_pct >= 16.0 else -1))
        oe_pts = 0 if not np.isfinite(owner_eps) else (-1 if owner_eps <= 0 else (1 if owner_yield >= rf_pct + 1.0 else 0))
        ev_pts = (1 if fcf_ev_yield >= rf_pct + 2.0 else (-1 if fcf_ev_yield < rf_pct - 0.5 else 0)) if is_fin_flag else (1 if (pd.notna(ev_ebit) and ev_ebit <= 16.0 and fcf_ev_yield >= rf_pct) else (-1 if ((pd.notna(ev_ebit) and ev_ebit > 28.0) or fcf_ev_yield < rf_pct - 1.2) else 0))
        cov_pts = -1 if debt_danger else (1 if debt_ok else 0)
        mom_pts = 0 if not np.isfinite(mom_12_1m) else (1 if mom_12_1m >= 10.0 else (-1 if mom_12_1m <= -12.0 else 0))
        cma_pts = 0 if not np.isfinite(asset_growth_pct) else (1 if asset_growth_pct <= 14.0 else (-1 if asset_growth_pct > 25.0 else 0))
        acc_pts = 1 if acc_flag == "Clean" else (0 if acc_flag in ("Watch", "Insufficient Data") else -1)
        de_txt = f"{de_ratio:.2f}x" if np.isfinite(de_ratio) else "N/A"

        inst_breakdown = {
            "Incremental ROIC (ROIIC)": (roiic_pts, f"{roiic_pct:.1f}%" if pd.notna(roiic_pct) else "N/A", "High Compounder" if roiic_pts == 1 else ("Value Creative" if roiic_pts == 0 else "Low Reinvest")),
            ("Underwriting / Fee Power" if is_fin_flag else "Gross Profit / Assets"): (gp_pts, f"OpM {op_margins*100:.1f}%" if is_fin_flag else f"{gp_assets_pct:.1f}% · GM {gross_margins*100:.0f}%", "Pricing Power" if gp_pts == 1 else ("Adequate" if gp_pts == 0 else "Thin Margin")),
            "Owner Earnings / Sh": (oe_pts, f"${owner_eps:.2f} ({owner_yield:.1f}%)" if np.isfinite(owner_eps) else "N/A", "Attractive Yield" if oe_pts == 1 else ("Full Multiple" if oe_pts == 0 and np.isfinite(owner_eps) else ("Negative Cash" if np.isfinite(owner_eps) else "Insufficient Data"))),
            ("Earnings Yield vs 10Y" if is_fin_flag else "EV / EBIT & FCF Yield"): (ev_pts, f"EY {fcf_ev_yield:.1f}% vs {rf_pct:.1f}%" if is_fin_flag else f"{ev_ebit:.1f}x · FCF/EV {fcf_ev_yield:.1f}%" if pd.notna(ev_ebit) else f"FCF/EV {fcf_ev_yield:.1f}%", "Cheap vs EV" if ev_pts == 1 else ("Fair EV" if ev_pts == 0 else "Rich vs Bonds")),
            "Interest Cov. & Leverage": (cov_pts, f"D/E {de_txt} · Cov {int_cov:.1f}x" if is_fin_flag and np.isfinite(int_cov) else (f"D/E {de_txt} · Cov N/A" if is_fin_flag else (f"ND/EB {nd_ebitda_val:.1f}x · Cov {int_cov:.1f}x" if np.isfinite(nd_ebitda_val) and np.isfinite(int_cov) else "Leverage / Coverage N/A")), "Strained" if debt_danger else ("Verified" if debt_ok else "Insufficient Data")),
            "12-1M Price Momentum": (mom_pts, f"{mom_12_1m:+.1f}%", "Positive Trend" if mom_pts == 1 else ("Consolidating" if mom_pts == 0 else "Downtrend Trap")),
            "Asset Discipline (CMA)": (cma_pts, f"{asset_growth_pct:+.1f}%/yr", "Disciplined" if cma_pts == 1 else ("Moderate" if cma_pts == 0 else "Empire Building")),
            "Accounting & Accruals": (acc_pts, f"{acc_flag} (Accr {accruals_pct:+.1f}%)" if np.isfinite(accruals_pct) else acc_flag, acc_flag),
        }

        sec_links = fetch_sec_sub_8k_and_links(cik, fresh=fresh)
        short_pct = info.get("shortPercentOfFloat")
        short_pct_val = round(float(short_pct) * 100.0, 1) if short_pct else np.nan
        short_days = info.get("shortRatio")
        next_ern = ""
        try:
            cal = tk.calendar
            if isinstance(cal, dict) and cal.get("Earnings Date"):
                ed = cal["Earnings Date"]
                next_ern = str(ed[0])[:10] if isinstance(ed, list) and ed else str(ed)[:10]
        except Exception as exc:
            _swallow('_cached_audit_ticker', exc)
        map_13f = load_superinvestor_13f_overlap()
        if map_13f is None:
            funds_13f = "Not checked (SEC 13F list unavailable)"
        else:
            labels_13f = map_13f.get(_overlap_key(ticker), [])
            funds_13f = _compact_overlap_labels(labels_13f) or f"None ({_tracked_fund_count()} tracked funds)"
        if sec_links.get("checked") is False:
            flags_8k_txt = "Not checked (SEC 8-K list unavailable)"
        else:
            flags_8k_txt = "; ".join(sec_links.get("flags_8k", [])) or "Clean (No Item 4.01/4.02/5.02)"
        if sec_links.get("high_8k") and sell_action != "Review / Exit Risk":
            sell_action = "Review / Exit Risk"
            sell_reason = f"High-severity SEC 8-K filed: {flags_8k_txt}"

        # Quantitative Institutional Edge & Forensic Radar
        try:
            # A live audit's first SEC read just refreshed facts_<CIK>.json.
            # Reuse that copy here instead of asking SEC for the same file twice.
            gaap = fetch_gaap_facts(cik, max_age_days=1.0 if fresh else 7.0)
        except Exception as exc:
            _swallow('_cached_audit_ticker', exc)
            gaap = {}
        beneish_res = calculate_beneish_m_score({} if is_fin_flag else gaap)
        dupont_res = calculate_dupont_decomposition(roe, roa, de_ratio, op_margins)
        yield_res = calculate_shareholder_yield(div_yield, sec.get("sec_dilution_cagr"), net_debt_val, fcf_conv)
        val_pct_res = calculate_valuation_percentile(tk, gaap, float(price))
        try:
            csuite_res = calculate_csuite_cluster(tk.insider_transactions)
        except Exception as exc:
            _swallow('_cached_audit_ticker', exc)
            csuite_res = calculate_csuite_cluster(None)

        quant_edge_data = {
            "beneish_score": beneish_res["score"],
            "beneish_flag": beneish_res["flag"],
            "beneish_rating": beneish_res["rating"],
            "beneish_summary": beneish_res["summary"],
            "dupont_net_margin": dupont_res["net_margin_pct"],
            "dupont_turnover": dupont_res["asset_turnover"],
            "dupont_multiplier": dupont_res["equity_multiplier"],
            "dupont_calc_roe": dupont_res["calc_roe_pct"],
            "dupont_driver": dupont_res["driver"],
            "dupont_is_leverage_heavy": dupont_res["is_leverage_heavy"],
            "dupont_summary": dupont_res["summary"],
            "dividend_yield": yield_res["div_yield"],
            "buyback_yield": yield_res["buyback_yield"],
            "debt_paydown_yield": yield_res["debt_paydown"],
            "total_yield": yield_res["total_yield"],
            "yield_rating": yield_res["rating"],
            "yield_summary": yield_res["summary"],
            "val_current_multiple": val_pct_res["current_multiple"],
            "val_multiple_type": val_pct_res["multiple_type"],
            "val_5y_low": val_pct_res["low_5y"],
            "val_5y_high": val_pct_res["high_5y"],
            "val_percentile": val_pct_res["percentile"],
            "val_rating": val_pct_res["rating"],
            "val_summary": val_pct_res["summary"],
            "csuite_buys": csuite_res["cluster_count"],
            "csuite_has_buys": csuite_res["has_csuite"],
            "csuite_conviction": csuite_res["conviction"],
            "csuite_summary": csuite_res["summary"],
        }

        q2 = quality_v2(gaap, _s.as_of)

        return {
            "Ticker": ticker,
            "Company": name,
            "Entity Type": entity_type,
            "Sector": sector,
            "Industry": industry,
            "Cap Tier": cap_tier,
            "Valuation Model": val_model,
            "Bucket": bucket,
            "Composite Score": round(composite, 1),
            "Evidence Coverage %": round(_s.evidence_coverage * 100.0, 1),
            "Pre-Evidence Score": _s.pre_evidence_score,
            "Evidence Adjustment %": round(_s.evidence_adjustment * 100.0, 1),
            "Test Record": test_summary,
            "Forecaster": f_verdict,
            "Action": sell_action,
            "Sell Reason": sell_reason,
            "10-Q Inflection": (f"{sec['q10_warning']}: {sec['q10_summary']}" if sec.get("sec_ok")
                                else "Not checked (SEC XBRL unavailable)"),
            "8-K Red Flags": flags_8k_txt,
            "13F Overlap": funds_13f,
            "Short % Float": short_pct_val,
            "Days to Cover": round(float(short_days), 1) if short_days else np.nan,
            "Next Earnings": next_ern or "TBD",
            "10-K URL": sec_links.get("k10_url", ""),
            "Latest Filing URL": sec_links.get("latest_filing_url", ""),
            "Latest Filing Form": sec_links.get("latest_filing_form", ""),
            "Latest Filing Date": sec_links.get("latest_filing_date", ""),
            # The deep-history block reads these two: the filing, and the share
            # count that turns a dollar amount into a per-share value.
            "CIK": cik,
            "Shares Out": shares_out,
            "DEF 14A URL": sec_links.get("def14a_url", ""),
            "Strat Pts (/12)": strat_pts,
            "Inst Pts (/20)": inst_pts,
            "Moat Pillars (/5)": moat_count,
            "Price": _price_precision(price),
            "Fair Value": _price_precision(fair_val),
            "Fair Value Methods": _s.fair_value_methods,
            "Growth Inputs": _s.fair_value_growth,
            "_risk": {"gates": list(gates or []), "debt_danger": bool(debt_danger),
                      "acc_flag": acc_flag, "roic_spread": float(roic_spread),
                      "rf_pct": float(rf_pct), "is_fin": bool(is_fin_flag)},
            "Analyst Target": analyst_target,
            "Safe Buy / Stop": safe_buy,
            "Fair Value Gap %": (fair_gap_pct if np.isfinite(_num(fair_gap_pct)) else np.nan),
            "Buy Zone Gap %": (round(diff_pct, 1) if np.isfinite(_num(diff_pct)) else np.nan),
            "Status": status,
            "P/E": pe_saved,
            "P/B": round(pb_val, 2) if np.isfinite(pb_val) else np.nan,
            "EV / EBIT": ev_ebit,
            "Ohlson O": sec.get("ohlson_o", np.nan),
            "F-Score (0-9)": sec.get("f_score", np.nan),
            "FCF/EV %": fcf_ev_yield,
            "ROE %": round(roe * 100, 1),
            "3Y Revenue Growth %": (round(float(_num(sec.get("rev_cagr_3y"))) * 100.0, 1)
                                    if np.isfinite(_num(sec.get("rev_cagr_3y"))) else np.nan),
            "ROIC Spread %": round(roic_spread, 1),
            "ROIIC %": roiic_pct,
            "GP/Assets %": gp_assets_pct,
            # Accruals were computed and used by a test but never shown, so the
            # frozen four-signal method had no accruals number on the scan rows.
            "Accruals %": sec.get("accruals_pct", np.nan),
            "Owner EPS": owner_eps,
            "Interest Cov": int_cov,
            "12-1M Mom %": mom_12_1m,
            "Asset Gr %": asset_growth_pct,
            "Accounting": acc_flag,
            "Cash Conv %": fcf_conv_pct,
            "Altman Z": sec["altman_z"],
            "SEC SBC %": sec["sec_sbc_ocf"],
            "3Y Vol %": round(vol_3y, 1),
            "Beta": round(beta, 2),
            "Div Yield %": round(div_yield, 2),
            # Inputs the investor methods screens read. Each one is already
            # computed above; none is estimated here.
            "EPS Growth %": (round(eps_growth * 100.0, 1)
                             if np.isfinite(eps_growth) else np.nan),
            "Current Ratio": (round(float(curr_ratio), 2)
                              if np.isfinite(_num(curr_ratio)) else np.nan),
            "Payout %": (round(payout_ratio * 100.0, 1)
                         if np.isfinite(payout_ratio) else np.nan),
            "Debt / Equity": (round(de_ratio, 2) if np.isfinite(de_ratio) else np.nan),
            "Net Cash / Sh ($)": (
                round((total_cash - total_debt) / shares_out, 2)
                if (not ccy_blocked and np.isfinite(total_cash)
                    and np.isfinite(total_debt) and shares_out > 0) else np.nan),
            "52W Pos %": round(pos_52w, 0),
            "52W High": _price_precision(hi_52),
            "52W Low": _price_precision(lo_52),
            "200-DMA": _price_precision(dma_200),
            "200 Trend": trend_200,
            "Up/Dn Vol": up_dn_vol_ratio,
            "Avg $ Vol 20D": (round(avg_dollar_volume_20d, 0)
                              if np.isfinite(_num(avg_dollar_volume_20d)) else np.nan),
            "5Y EPS Growth Est %": (round(five_year_growth_est_pct, 1)
                                    if np.isfinite(_num(five_year_growth_est_pct)) else np.nan),
            "Insider Signal": f_ins_txt,
            "Beneish M-Score": beneish_res["score"],
            "Beneish Flag": beneish_res["flag"],
            "DuPont Driver": dupont_res["driver"],
            "Shareholder Yield %": yield_res["total_yield"],
            "5Y Val Percentile": val_pct_res["percentile"],
            "C-Suite Buys": csuite_res["cluster_count"],
            "Quant Edge": quant_edge_data,
            "Country": country,
            "Is International": "Yes" if is_adr else "No",
            "Currency Note": ccy_note,
            "Gates": ", ".join(gates) if gates else "PASS",
            "Quality Score": q2["score"],
            "Quality Gate": q2["gate_txt"],
            "Quality Parts": q2["parts"],
            "Test Breakdown": test_scores,
            "Test Detail Breakdown": _s.test_detail_rows(),
            "Forecaster Breakdown": forecaster_breakdown,
            "Institutional Breakdown": inst_breakdown,
            "Data Quality / Missing Inputs": "; ".join([
                label for ok, label in [
                    (not np.isfinite(roe), "ROE unavailable"),
                    (not np.isfinite(roa), "ROA unavailable"),
                    (not np.isfinite(net_inc), "Net income unavailable"),
                    (not np.isfinite(fcf), "FCF unavailable"),
                    (not np.isfinite(total_debt), "Debt unavailable"),
                    (not np.isfinite(total_cash), "Cash unavailable"),
                    (not np.isfinite(ebitda), "EBITDA unavailable"),
                    (not np.isfinite(eps_growth), "EPS growth unavailable"),
                    (not np.isfinite(rev_growth), "Revenue growth unavailable"),
                    (not np.isfinite(gross_margins), "Gross margin unavailable"),
                    (not np.isfinite(op_margins), "Operating margin unavailable"),
                    (not np.isfinite(payout_ratio), "Payout ratio unavailable"),
                    (not np.isfinite(dma_200), "200-DMA unavailable (<200 sessions)"),
                    (not np.isfinite(int_cov), "Interest coverage unavailable (not estimated)"),
                    (not np.isfinite(roiic_pct), "ROIIC unavailable (SEC filing data missing)"),
                    (not np.isfinite(gp_assets_pct), "Gross profit/assets unavailable"),
                    (not np.isfinite(owner_eps), "Owner earnings unavailable"),
                    (not np.isfinite(mom_12_1m), "12-1 momentum unavailable"),
                    (not np.isfinite(asset_growth_pct), "Asset growth unavailable"),
                    (not np.isfinite(accruals_pct), "Accruals unavailable"),
                    (not np.isfinite(ar_gap), "Receivables gap unavailable"),
                    (negative_equity, "Negative equity (debt/equity not meaningful)"),
                ] if ok
            ]) or "No key missing inputs detected",
            "_ret_tail": ret_tail,
            "_fundamentals": asdict(_fund),
        }
    except Exception as exc:
        _swallow('_cached_audit_ticker', exc)
        return None


@st.cache_data(ttl=21600, show_spinner=False)
def _cached_audit_ticker(ticker: str, cik: str, fv_company: str = "", fv_sector: str = "", fv_industry: str = "", fv_country: str = "", cache_ver: str = "unversioned", allow_partnership: bool = False) -> dict | None:
    return _audit_ticker_compute(ticker, cik, fv_company, fv_sector, fv_industry,
                                  fv_country, cache_ver, allow_partnership, fresh=False)


def analyze_single_ticker(ticker: str, cik_map: dict, meta_map: dict | None = None, pace: bool = False, allow_partnership: bool = False, fresh: bool = True) -> dict | None:
    """Audit one name. Live scans use fresh data; only an explicit saved view opts out."""
    sym = ticker.strip().upper().replace(".", "-")
    if not sym:
        return None
    meta = (meta_map or {}).get(sym, {})
    if not meta and sym in GLOBAL_ADR_META:
        meta = GLOBAL_ADR_META[sym]
    args = (
        sym,
        cik_map.get(sym, ""),
        meta.get("Company", ""),
        meta.get("Sector", ""),
        meta.get("Industry", ""),
        meta.get("Country", ""),
        SCORING_VERSION,
    )
    if fresh:
        res = _audit_ticker_compute(*args, allow_partnership=allow_partnership, fresh=True)
    else:
        res = _cached_audit_ticker(*args, allow_partnership=allow_partnership)
    if pace:
        time.sleep(0.15)
    return _quality_status_row(res)


def _as_float(value) -> float:
    """A number, or NaN. A word such as N/A becomes NaN, never 0."""
    try:
        out = float(value)
    except (TypeError, ValueError):
        return float("nan")
    return out if np.isfinite(out) else float("nan")


def render_ticker_list(tickers: list[str], limit: int = 12) -> None:
    """Audit a pasted list and rank it. One row a name, the same tests as one audit.

    The limit is real. Each name reads its SEC filings, so a long list takes
    minutes and the SEC treats a burst of requests as abuse. Names past the limit
    are named on the page, not dropped in silence. For a wider list, use the wide
    screen below: it holds every name the free data covers, and hands its best 12
    to this function.
    """
    names: list[str] = []
    for raw in tickers:
        sym = str(raw).strip().upper().replace(".", "-")
        if sym and sym not in names:
            names.append(sym)
    over = names[limit:]
    names = names[:limit]
    if not names:
        st.info("No ticker in the box.")
        return
    cik_map = load_sec_cik_map(fresh=True)
    rows: list[dict] = []
    failed: list[str] = []
    started = time.time()
    bar = st.progress(0.0, text=f"Auditing {len(names)} names…")
    for i, sym in enumerate(names, 1):
        res = None
        try:
            res = analyze_single_ticker(sym, cik_map, pace=True)
        except Exception as exc:          # one bad name must not stop the list
            _swallow("list_audit", exc)
        if not res:
            failed.append(sym)
        else:
            rows.append({
                "Ticker": sym,
                "Company": res.get("Company", ""),
                "Score": _as_float(res.get("Composite Score")),
                "Bucket": res.get("Bucket", ""),
                "Test Record": res.get("Test Record", ""),
                "Price": res.get("Price"),
                "Buy / Stop": res.get("Safe Buy / Stop"),
                "Status": res.get("Status", ""),
                "ROE %": _as_float(res.get("ROE %")),
                "3Y Rev Growth %": _as_float(res.get("3Y Revenue Growth %")),
                "Institutional /20": _as_float(res.get("Inst Pts (/20)")),
                "Strategy /12": _as_float(res.get("Strat Pts (/12)")),
                "Evidence %": _as_float(res.get("Evidence Coverage %")),
            })
        bar.progress(i / len(names), text=f"Audited {i} of {len(names)}: {sym}")
    bar.empty()
    took = time.time() - started
    if not rows:
        st.error("No name in the list could be audited. Check the symbols: "
                 + ", ".join(failed) + ".")
        return
    board = pd.DataFrame(rows).sort_values("Score", ascending=False, na_position="last")
    board.insert(0, "Rank", range(1, len(board) + 1))
    st.markdown(f"#### {len(board)} names, ranked by the same score a single audit shows")
    st.dataframe(board, width="stretch", hide_index=True)
    st.caption(f"Audited {len(board)} of {len(names)} names in {took:.0f} seconds. The score is "
               "the 0-100 score of one audit, with the same tests. A blank cell means the "
               "data was not found, not that the value is zero.")
    if failed:
        st.warning(f"No audit for {len(failed)} name(s): {', '.join(failed)}. The symbol may "
                   "be wrong, or the filing and price data may be missing.")
    if over:
        st.info(f"{len(over)} name(s) past the limit of {limit} were not audited: "
                f"{', '.join(over)}. Paste them next.")


WIDE_SCREEN_PATH = Path(__file__).with_name("data") / "wide_screen.csv"
WIDE_SUMMARY_PATH = Path(__file__).with_name("data") / "wide_prices_summary.csv"


def wide_summary_bytes() -> bytes | None:
    """The small saved-price file, or None before the first import."""
    try:
        return WIDE_SUMMARY_PATH.read_bytes()
    except OSError:
        return None


@st.cache_data(ttl=3600, show_spinner=False)
def wide_screen_frame() -> pd.DataFrame | None:
    """The wide screen: one row a ticker, a blank cell where a free source had nothing.

    The saved summary rows are joined by ticker. When a summary row is newer than
    the screen's own close, its price, momentum and date replace the old ones, and
    the 52-week high and low, 200-day line and 3-year volatility are added.
    """
    try:
        # keep_default_na=False keeps the real ticker "NA" (Nano Labs); only an
        # empty cell is missing.
        frame = pd.read_csv(WIDE_SCREEN_PATH, dtype={"ticker": str},
                            keep_default_na=False, na_values=[""])
    except (OSError, ValueError) as exc:
        _swallow("wide_screen_read", exc)
        return None
    def _with_blank_price_stats(d: pd.DataFrame) -> pd.DataFrame:
        for c in ("high_52", "low_52", "dma_200", "vol_1y", "vol_3y"):
            if c not in d.columns:
                d[c] = np.nan
        return d

    frame = frame.drop(columns=[c for c in ("high_52", "low_52", "dma_200", "vol_1y", "vol_3y")
                                if c in frame.columns])
    ws = _helper("wide_screen")
    if ws is None or frame.empty or "ticker" not in frame.columns:
        return _with_blank_price_stats(frame)
    try:
        sm = ws.summary_map()
    except Exception as exc:
        _swallow("wide_screen_summary", exc)
        return _with_blank_price_stats(frame)
    if not sm:
        return _with_blank_price_stats(frame)
    extra = pd.DataFrame([{
        "ticker": sym.upper(),
        "sum_as_of": v.get("as_of") or "",
        "sum_price": v.get("price"),
        "sum_mom12_1": v.get("mom12_1"),
        "high_52": v.get("high_52"),
        "low_52": v.get("low_52"),
        "dma_200": v.get("dma_200"),
        "vol_1y": v.get("vol_1y"),
        "vol_3y": v.get("vol_3y"),
    } for sym, v in sm.items()])
    out = frame.merge(extra, on="ticker", how="left")
    own = pd.to_datetime(out.get("as_of"), errors="coerce")
    newer = ((pd.to_datetime(out["sum_as_of"], errors="coerce") > own)
             & out["sum_price"].notna())
    if "price" in out.columns:
        out.loc[newer, "price"] = out.loc[newer, "sum_price"]
        if "mom12_1" in out.columns:
            out.loc[newer, "mom12_1"] = out.loc[newer, "sum_mom12_1"]
        out.loc[newer, "as_of"] = out.loc[newer, "sum_as_of"]
    return out.drop(columns=["sum_as_of", "sum_price", "sum_mom12_1"])


def _wide_import_done(got: dict, screener, seq: int) -> None:
    """Say what a price import saved, then rebuild the screen with the new prices."""
    made = got.get("summary") or {}
    if made.get("written"):
        st.info(f"Saved {made['tickers']:,} prices in data/wide_prices_summary.csv. Download "
                "the small file and add it to the repo, so a reboot keeps the prices.")
    elif made:
        st.warning(f"The small summary file was not written: "
                   f"{made.get('error', 'no closes to save')}")
    with st.spinner("Rebuilding the screen with the new prices..."):
        try:
            screener.build()
            st.cache_data.clear()
            st.session_state["ws_zip_seq"] = seq + 1
            st.rerun()
        except Exception as exc:
            _swallow("wide_rebuild", exc)
            st.error(f"The screen was not rebuilt: {type(exc).__name__}: {exc}")


def render_wide_screen(bare: bool = False) -> None:
    """Screen every name the free data covers, then audit the best few in full.

    bare=True draws it inside a tab of the combined market section (no second
    border and no second heading). The default keeps the old standalone look.
    """
    box = st.container(border=False) if bare else st.container(border=True)
    with box:
        if not bare:
            st.subheader("🧮 All names: prices and ratios")
        frame = wide_screen_frame()
        if frame is None or frame.empty:
            st.caption("No wide screen file yet. Build it once with "
                       "`python3 tools/wide_screen.py --build`.")
            return
        priced = int(frame["price"].notna().sum())
        facts = int(frame["revenue"].notna().sum())
        ratios = int(frame["pe"].notna().sum())
        # A delisted name keeps its last close, so the file mixes fresh and old
        # prices. Count the old ones instead of letting them pass as today's.
        ages = pd.to_datetime(frame.get("as_of"), errors="coerce")
        stale = int((ages < pd.Timestamp.today() - pd.Timedelta(days=400)).sum())
        st.caption(f"{len(frame):,} tickers in the file. {facts:,} have an annual revenue, "
                   f"{priced:,} have a last price ({stale:,} of those closes are more than "
                   f"400 days old; `as_of` shows each date), and {ratios:,} have a P/E. A blank cell is "
                   "a gap in the free data, not a zero. The file and its build rules are in "
                   "reports/wide_screen.md.")
        c1, c2, c3, c4 = st.columns(4)
        need_price = c1.checkbox("Only names with a price", value=True, key="ws_price")
        min_rev = c2.number_input("Revenue at least ($m)", min_value=0, value=100, step=50,
                                  key="ws_rev")
        min_roe = c3.number_input("ROE at least (%)", min_value=None, value=None, step=1.0,
                                  key="ws_roe")
        max_pe = c4.number_input("P/E at most (0 = any)", min_value=0.0, value=0.0, step=5.0,
                                 key="ws_pe")
        rule = st.selectbox("Rule from the Investor methods tab (optional)", [
            "None",
            "Cramer: 5-10% below the 52-week high",
            "O'Neil: above the 200-day line",
            "Low volatility: lowest 20% of yearly volatility",
        ], key="ws_rule")
        keep = frame
        if need_price:
            keep = keep[keep["price"].notna()]
        if min_rev:
            keep = keep[keep["revenue"] >= float(min_rev) * 1_000_000]
        if min_roe is not None:
            keep = keep[keep["roe"] >= float(min_roe)]
        if max_pe:
            keep = keep[(keep["pe"] > 0) & (keep["pe"] <= float(max_pe))]
        if rule.startswith("Cramer"):
            hi, px = keep["high_52"], keep["price"]
            keep = keep[hi.notna() & px.notna() & (px >= hi * 0.90) & (px <= hi * 0.95)]
            st.caption("Cramer rule: the saved price is 5-10% below the saved 52-week high. "
                       "A name without 200 saved closes is left out.")
        elif rule.startswith("O'Neil"):
            keep = keep[keep["dma_200"].notna() & keep["price"].notna()
                        & (keep["price"] > keep["dma_200"])]
            st.caption("O'Neil trend rule: the saved price is above the 200-day average. "
                       "A name without 200 saved closes is left out.")
        elif rule.startswith("Low volatility"):
            vols = keep["vol_1y"].dropna()
            if vols.empty:
                keep = keep.iloc[0:0]
            else:
                keep = keep[keep["vol_1y"] <= float(vols.quantile(0.20))]
            st.caption("Low volatility: the lowest 20% of yearly volatility among the names "
                       "above. Volatility here is the standard deviation of daily returns "
                       "over the last 252 saved sessions (200 needed), times sqrt(252), in "
                       "percent. It is a one-year figure, not three years.")
        keep = keep.sort_values(["net_margin", "roe"], ascending=False)
        st.write(f"**{len(keep):,} names pass these limits.**")
        if keep.empty:
            st.caption("Loosen a limit to see names. The file holds only what the free "
                       "sources answer, so a tight limit can leave nothing.")
            return
        cols = ["ticker", "name", "price", "pe", "revenue", "net_margin", "roe",
                "mom12_1", "high_52", "low_52", "dma_200", "vol_1y", "as_of"]
        wide_show = keep.head(50)[cols].rename(columns={
            "ticker": "Ticker", "name": "Name", "price": "Price", "pe": "P/E",
            "revenue": "Revenue ($)", "net_margin": "Net margin (%)", "roe": "ROE (%)",
            "mom12_1": "12-1 momentum (%)", "high_52": "52W high", "low_52": "52W low",
            "dma_200": "200-day avg", "vol_1y": "1Y volatility (%)", "as_of": "Price date",
        })
        st.dataframe(wide_show, width="stretch", hide_index=True,
                     column_config={
                         "Ticker": st.column_config.TextColumn("Ticker", width=70),
                         "Name": st.column_config.TextColumn("Name", width=150),
                         "Price": st.column_config.NumberColumn("Price", format="$%.2f", width=70),
                         "P/E": st.column_config.NumberColumn("P/E", format="%.1f", width=70),
                         "52W high": st.column_config.NumberColumn("52W high", format="$%.2f", width="small"),
                         "52W low": st.column_config.NumberColumn("52W low", format="$%.2f", width="small"),
                         "200-day avg": st.column_config.NumberColumn("200-day avg", format="$%.2f", width="small"),
                         "Price date": st.column_config.TextColumn("Price date", width="small")})
        st.markdown("<div class='sg-hint'>Swipe the table sideways to see more columns.</div>",
                    unsafe_allow_html=True)
        st.caption("The first 50 rows, sorted by net margin. Revenue is in dollars. "
                   f"`52W high` and `52W low` need 200 saved closes ({int(frame['high_52'].notna().sum()):,} "
                   f"names have them), `200-day avg` is the 200-day mean, and `1Y volatility (%)` is the "
                   f"yearly volatility from the last 252 saved sessions ({int(frame['vol_1y'].notna().sum()):,} "
                   "names have it; 200 returns are needed). A blank cell means the price file is "
                   "too short or missing. `12-1 momentum (%)` is the 12-1 price momentum in percent, and "
                   "`Price date` is the date of the last close. The sort is a reading order, not a "
                   "recommendation.")
        top = [str(t) for t in keep["ticker"].head(12)]
        st.caption(f"The first 12 in this order: {', '.join(top)}.")
        if st.button("Audit these 12 in full", key="ws_audit"):
            render_ticker_list(top)
        with st.expander("➕ Add prices for the wide screen", expanded=False):
            st.caption(f"{priced:,} of the {len(frame):,} tickers have a price. Two ways to "
                       "fill the rest. Both write a year of closes a ticker, then a small "
                       "summary beside it: the last close, its date and the 12-1 momentum. "
                       "The app's own disk is cleared when it reboots, so the small summary "
                       "is the file that keeps the prices.")
            saved = wide_summary_bytes()
            if saved is not None:
                st.download_button("⬇️ Download the saved prices (small CSV)", data=saved,
                                   file_name="wide_prices_summary.csv", mime="text/csv",
                                   key="ws_summary_dl")
                st.caption("This file holds the last close, its date and the 12-1 momentum "
                           "of every ticker the app kept. It is small because it holds two "
                           "numbers a ticker, not every close. Add it to the repo at "
                           "`data/wide_prices_summary.csv` (GitHub, Add file, Upload files) "
                           "and every later build reads the prices.")
            st.markdown("**1. Fetch the prices online.** The app asks a public price "
                        "endpoint for a year of closes, 20 tickers a call, then takes the "
                        "last sale from a list of every listed stock for a ticker that "
                        "gave no closes. No key and no file. It takes a few minutes for "
                        "every ticker in this screen.")
            if st.button("📡 Fetch the prices online", key="ws_fetch"):
                online = _helper("prices_online")
                screener = _helper("wide_screen")
                if online is None or screener is None:
                    st.error("The fetcher did not load, so no price was fetched.")
                else:
                    bar = st.progress(0.0, text="Asking for prices...")

                    def step(done: int, total: int, kept: int) -> None:
                        bar.progress(min(done / max(total, 1), 1.0),
                                     text=f"{done:,} of {total:,} asked, {kept:,} with closes")

                    with st.spinner("Fetching a year of closes..."):
                        try:
                            got_fetch = online.build(progress=step)
                        except Exception as exc:
                            _swallow("price_fetch", exc)
                            st.error(f"The fetch failed: {type(exc).__name__}: {exc}")
                            got_fetch = None
                    if got_fetch is not None:
                        st.write(f"**Asked {got_fetch['asked']:,} tickers. "
                                 f"{got_fetch['tickers']:,} answered, "
                                 f"{got_fetch['missing']:,} gave no closes.**")
                        _wide_import_done(got_fetch, screener, 0)
            st.markdown("**2. Or read a Stooq ZIP you saved.** This does not work for the "
                        "US archive on the free plan: the file is about 0.6 GB, and that "
                        "much memory stops the app. The box below takes a file up to 150 MB, "
                        "so use the online fetch above for the whole market.")
            # The key changes after a good import, so the next run starts with an
            # empty uploader and the file leaves the memory of the app.
            seq = int(st.session_state.get("ws_zip_seq", 0))
            try:
                # The per-widget cap stays under the memory the free plan gives, so a
                # large archive is refused before it can stop the app.
                upload = st.file_uploader("The saved d_us_txt.zip", type=["zip"],
                                          key=f"ws_zip_{seq}", max_upload_size=150)
            except TypeError:          # an older Streamlit has no per-widget limit
                upload = st.file_uploader("The saved d_us_txt.zip", type=["zip"],
                                          key=f"ws_zip_{seq}")
            if upload is not None and st.button("Read the ZIP and rebuild the screen",
                                                key="ws_zip_go"):
                tool = _helper("import_stooq_bulk")
                screener = _helper("wide_screen")
                if tool is None or screener is None:
                    st.error("The importer did not load, so the ZIP was not read.")
                else:
                    with st.spinner("Reading the ZIP one file at a time..."):
                        try:
                            # The upload is already a file in memory: give it to the
                            # importer as it is, because a copy costs another 0.6 GB.
                            upload.seek(0)
                            got_zip = tool.import_wide(upload)
                        except Exception as exc:
                            _swallow("stooq_upload", exc)
                            st.error(f"The ZIP could not be read: {type(exc).__name__}: {exc}")
                            got_zip = None
                    if got_zip is not None:
                        if not got_zip["tickers"]:
                            st.warning(f"Read {got_zip['files']:,} text files, but no ticker "
                                       "in the ZIP is in the SEC list, so no price was added. "
                                       "Check that the file is the US archive.")
                        else:
                            st.write(f"**Read {got_zip['files']:,} text files. Kept "
                                     f"{got_zip['tickers']:,} tickers and "
                                     f"{got_zip['rows']:,} closes.**")
                            _wide_import_done(got_zip, screener, seq)

WHOLE_SCAN_PATH = Path(__file__).with_name("data") / "whole_market_scan.csv.gz"
WHOLE_STATUS_PATH = Path(__file__).with_name("data") / "whole_market" / "status.json"


@st.cache_data(ttl=600, show_spinner=False)
def whole_market_scan_frame() -> pd.DataFrame | None:
    """The saved whole-market deep scan: one row a name, or None before a run."""
    try:
        # keep_default_na=False: "NA" is a real Nasdaq ticker, and the default
        # reader would turn it into a missing value. Only an empty cell is NaN.
        frame = pd.read_csv(WHOLE_SCAN_PATH, dtype={"Ticker": str},
                            keep_default_na=False, na_values=[""], low_memory=False)
    except (OSError, ValueError) as exc:
        _swallow("whole_market_read", exc)
        return None
    if frame is None or frame.empty or "Ticker" not in frame.columns:
        return None
    # Saved whole-market rows can predate the quality veto. Apply the same guard
    # here so an old IN BUY ZONE row cannot be counted or shown as a buy.
    try:
        frame = apply_quality_status(frame)
    except Exception as exc:
        # A guard failure must not expose an unguarded buy-zone row.
        _swallow("whole_market_quality", exc)
        return None
    return frame


@st.cache_data(ttl=600, show_spinner=False)
def whole_market_status() -> dict:
    """What the last merge saved: counts, time built and the slice list."""
    try:
        return json.loads(WHOLE_STATUS_PATH.read_text())
    except (OSError, ValueError) as exc:
        _swallow("whole_market_status", exc)
        return {}


def split_scan_entities(frame: pd.DataFrame | None) -> tuple[pd.DataFrame, pd.DataFrame]:
    """(corporate rows, partnership rows) for the whole-market scan.

    An older saved scan has no Entity Type column; it is treated as all
    corporate, so the app still works before the next merge. Funds, secondary
    lines and uncertain names stay out of both lists.
    """
    if frame is None or len(frame) == 0:
        empty = frame if isinstance(frame, pd.DataFrame) else pd.DataFrame()
        return empty, empty
    if "Entity Type" not in frame.columns:
        return frame, frame.iloc[0:0]
    kind = frame["Entity Type"].fillna("").astype(str)
    corp = frame[kind.eq("Corporation") | kind.eq("")]
    part = frame[kind.isin(["Partnership", "Royalty Trust"])]
    return corp, part


def enough_corporation_data(frame: pd.DataFrame | None) -> pd.DataFrame:
    """Corporate rows with enough scored tests to enter a table.

    At least 9 scored tests, or 8 for a financial corporation (Beneish does
    not apply there). A Low Data row is excluded too, so an older saved scan
    and a newly merged scan get the same floor.
    """
    if frame is None or len(frame) == 0:
        return frame if isinstance(frame, pd.DataFrame) else pd.DataFrame()
    out = frame
    cols = [f"Test: {t}" for t in TEST_NAMES if f"Test: {t}" in out.columns]
    if cols:
        scored = out[cols].apply(pd.to_numeric, errors="coerce").notna().sum(axis=1)
        sector = (out["Sector"].fillna("").astype(str) if "Sector" in out.columns
                  else pd.Series("", index=out.index))
        floor = np.where(sector.eq("Financial Services"), MIN_SCORED_TESTS_FIN,
                         MIN_SCORED_TESTS)
        out = out[scored >= floor]
    if "Status" in out.columns:
        out = out[~out["Status"].astype(str).str.startswith("Low Data")]
    return out


@st.cache_data(ttl=600, show_spinner=False)
def whole_market_leaders(top_n: int = 100) -> dict:
    """The top names of every test and every investor method in the saved scan.

    Each test is ranked inside the whole saved scan, never against a fixed
    cut-off. A test or method with no numbers returns an empty list and the
    reason, so the page says so instead of showing a blank table as a win.
    Also returns the names that passed 2 or more score tests, and the names
    that appear in 2 or more of the top-N leader-test and method lists.
    """
    out: dict = {"tests": [], "leaders": [], "methods": [],
                 "multi": {"rows": pd.DataFrame(), "count": 0},
                 "overlap": {"rows": pd.DataFrame(), "count": 0},
                 "partnerships": {"rows": pd.DataFrame(), "count": 0}}
    frame_all = whole_market_scan_frame()
    if frame_all is None:
        return out
    frame, part_frame = split_scan_entities(frame_all)
    # A name below the scored-test floor or marked Low Data is not comparable
    # to the rest. It stays on file with its status, but never enters the
    # corporate tables.
    frame = enough_corporation_data(frame)

    n = max(3, int(top_n))
    for name in TEST_NAMES:
        try:
            rows = get_top_passers_for_test(frame, name, top_n=n)
        except Exception as exc:
            _swallow("whole_market_leaders", exc)
            rows = pd.DataFrame()
        col = f"Test: {name}"
        pts = (pd.to_numeric(frame[col], errors="coerce") if col in frame.columns
               else pd.Series(dtype=float))
        out["tests"].append({"name": name, "rows": rows,
                             "passed": int((pts >= 1).sum()),
                             "scored": int(pts.notna().sum())})

    # Names that passed 2 or more of the 16 score tests (1 part, 2 full).
    test_cols = [f"Test: {t}" for t in TEST_NAMES if f"Test: {t}" in frame.columns]
    if test_cols:
        try:
            pts_all = frame[test_cols].apply(pd.to_numeric, errors="coerce")
            passed_mask = pts_all.ge(1)
            n_pass = passed_mask.sum(axis=1)
            scored_n = pts_all.notna().sum(axis=1)
            keep = n_pass >= 2
            if keep.any():
                rows = frame.loc[keep].copy()
                rows["_passed"] = n_pass[keep].astype(int)
                rows["_scored"] = scored_n[keep].astype(int)
                rows["_which"] = [
                    ", ".join(TEST_SHORT.get(t, t) for t in TEST_NAMES
                              if f"Test: {t}" in passed_mask.columns
                              and bool(passed_mask.at[i, f"Test: {t}"]))
                    for i in rows.index
                ]
                rows["_score"] = (pd.to_numeric(rows["Composite Score"], errors="coerce")
                                  if "Composite Score" in rows.columns
                                  else pd.Series(np.nan, index=rows.index))
                rows = rows.sort_values(["_passed", "_score"], ascending=[False, False],
                                        na_position="last").reset_index(drop=True)

                def _c(name, default=np.nan):
                    if name in rows.columns:
                        return rows[name]
                    return pd.Series([default] * len(rows))

                status_txt = _c("Status", "").astype(str).str.strip().str.upper()
                full = pd.DataFrame({
                    "Ticker": _c("Ticker", ""),
                    "Tests passed (of 16)": rows["_passed"],
                    "Which tests": rows["_which"],
                    "Tests scored (of 16)": rows["_scored"],
                    "Composite Score": rows["_score"],
                    "Price": _c("Price"),
                    "Safe Buy / Stop": _c("Safe Buy / Stop"),
                    "Status": _c("Status", ""),
                    "Buy Zone": np.where(status_txt.eq("IN BUY ZONE"), "YES", "no"),
                    "Test Record": _c("Test Record", ""),
                    "Sector": _c("Sector", ""),
                    "Company": _c("Company", ""),
                })
                out["multi"] = {"rows": full.reset_index(drop=True),
                                "count": int(keep.sum()),
                                "buy_zone_count": int(status_txt.eq("IN BUY ZONE").sum())}
        except Exception as exc:
            _swallow("whole_market_leaders", exc)

    try:
        per_test, _board, _counts = leader_tables(frame, top_n=n)
    except Exception as exc:
        _swallow("whole_market_leaders", exc)
        per_test = []
    # Put the saved safe-buy price beside each leader-table name when it is missing.
    if "Safe Buy / Stop" in frame.columns:
        buy_by = frame.drop_duplicates("Ticker").set_index("Ticker")["Safe Buy / Stop"]
        for block in per_test:
            rows = block.get("rows")
            if rows is None or rows.empty or "Ticker" not in rows.columns:
                continue
            if "Safe Buy / Stop" not in rows.columns:
                rows = rows.copy()
                rows["Safe Buy / Stop"] = rows["Ticker"].map(buy_by)
                block["rows"] = rows
    out["leaders"] = per_test

    im = _helper("investor_methods")
    if im is not None:
        for m in im.METHODS:
            func = im.EVALUATORS.get(m.get("func") or "")
            if func is None:
                out["methods"].append({"name": m["name"], "rows": pd.DataFrame(),
                                       "scored": 0, "pass": 0,
                                       "note": "This method has no numeric screen. It is "
                                               "judgment, not a threshold."})
                continue
            try:
                t = func(frame)
            except Exception as exc:
                _swallow("whole_market_leaders", exc)
                out["methods"].append({"name": m["name"], "rows": pd.DataFrame(),
                                       "scored": 0, "pass": 0,
                                       "note": "The screen could not run on this scan: "
                                               f"{type(exc).__name__}."})
                continue
            if t is None or t.empty or "Ticker" not in t.columns:
                out["methods"].append({"name": m["name"], "rows": pd.DataFrame(),
                                       "scored": 0, "pass": 0,
                                       "note": "No saved name holds the numbers this screen needs."})
                continue
            if "Scored" in t.columns:
                scored = int(t["Scored"].fillna(False).astype(bool).sum())
                t = t[t["Scored"].fillna(False).astype(bool)]
            else:
                scored = len(t)
            passed = (int(t["Pass"].fillna(False).astype(bool).sum())
                      if "Pass" in t.columns else 0)
            show = t.drop(columns=[c for c in ("Scored",) if c in t.columns])
            out["methods"].append({"name": m["name"], "rows": show.head(n),
                                   "scored": scored, "pass": passed, "note": ""})

    # Names that appear in the top-N lists of 2 or more leader tests or methods.
    try:
        lists_by_ticker: dict[str, list[str]] = {}
        for block in out["leaders"]:
            rows = block.get("rows")
            if rows is None or rows.empty or "Ticker" not in rows.columns:
                continue
            label = f"🏅 {block['name']}"
            for t in rows["Ticker"].dropna().astype(str):
                bucket = lists_by_ticker.setdefault(t, [])
                if label not in bucket:
                    bucket.append(label)
        for block in out["methods"]:
            rows = block.get("rows")
            if rows is None or rows.empty or "Ticker" not in rows.columns:
                continue
            label = f"📚 {block['name']}"
            for t in rows["Ticker"].dropna().astype(str):
                bucket = lists_by_ticker.setdefault(t, [])
                if label not in bucket:
                    bucket.append(label)
        picked = {t: names for t, names in lists_by_ticker.items() if len(names) >= 2}
        if picked:
            base = frame.drop_duplicates("Ticker").set_index("Ticker")
            rows = []
            for t, names in picked.items():
                if t not in base.index:
                    continue
                r = base.loc[t]
                if isinstance(r, pd.DataFrame):
                    r = r.iloc[0]
                shown = ", ".join(names[:6]) + (" …" if len(names) > 6 else "")
                rows.append({
                    "Ticker": t,
                    "Company": r.get("Company", ""),
                    "Lists": len(names),
                    "Which lists": shown,
                    "Price": r.get("Price", np.nan),
                    "Composite Score": pd.to_numeric(
                        pd.Series([r.get("Composite Score", np.nan)]), errors="coerce").iloc[0],
                    "Status": r.get("Status", ""),
                })
            if rows:
                overlap = pd.DataFrame(rows)
                overlap = overlap.sort_values(["Lists", "Composite Score"],
                                              ascending=[False, False], na_position="last")
                out["overlap"] = {"rows": overlap.head(n).reset_index(drop=True),
                                  "count": int(len(picked))}
    except Exception as exc:
        _swallow("whole_market_leaders", exc)

    # Partnerships on their own board. The 16 tests were built for
    # corporations, so these rows never enter the corporate winners, leader
    # tests, investor methods or the overlap list.
    if part_frame is not None and not part_frame.empty:
        try:
            p = part_frame.copy()
            pcols = [f"Test: {t}" for t in TEST_NAMES if f"Test: {t}" in p.columns]
            if pcols:
                p_pts = p[pcols].apply(pd.to_numeric, errors="coerce")
                p_pass = p_pts.ge(1)
                p["_passed"] = p_pass.sum(axis=1).astype(int)
                p["_scored"] = p_pts.notna().sum(axis=1).astype(int)
                p["_which"] = [
                    ", ".join(TEST_SHORT.get(t, t) for t in TEST_NAMES
                              if f"Test: {t}" in p_pass.columns
                              and bool(p_pass.at[i, f"Test: {t}"]))
                    for i in p.index
                ]
            else:
                p["_passed"] = 0
                p["_scored"] = 0
                p["_which"] = ""

            def _pcol(name, default=""):
                return (p[name] if name in p.columns
                        else pd.Series([default] * len(p), index=p.index))

            p["_applicable"] = pd.to_numeric(_pcol("Applicable Tests", 0),
                                              errors="coerce").fillna(0).astype(int)
            p = p.sort_values(["_passed", "_scored"], ascending=[False, False],
                              na_position="last")
            out["partnerships"] = {
                "rows": pd.DataFrame({
                    "Ticker": _pcol("Ticker"),
                    "Company": _pcol("Company"),
                    "Sector": _pcol("Sector"),
                    "Price": _pcol("Price", np.nan),
                    "Tests passed": p["_passed"],
                    "Tests scored": p["_scored"],
                    "Applicable tests": p["_applicable"],
                    "Which tests": p["_which"],
                    "Entity Type": _pcol("Entity Type"),
                }).head(n).reset_index(drop=True),
                "count": int(len(p)),
            }
        except Exception as exc:
            _swallow("whole_market_leaders", exc)
    return out


TEST_SHORT = {
    "Buffett Moat": "Moat",
    "GARP": "Growth at fair price",
    "Piotroski": "Piotroski F-score",
    "Quant Factor": "Quality for price",
    "Ben Graham": "Graham value",
    "CAN SLIM": "CAN SLIM growth",
    "ROIC Spread": "ROIC above cost of money",
    "Cash Conv": "Cash conversion",
    "Margin Stab": "Stable margins",
    "Low Disrupt": "Low disruption risk",
    "Balance Sheet": "Balance sheet",
    "Low SBC": "Low stock pay",
    "Momentum": "12-1 momentum",
    "Accruals": "Low accruals",
    "Beneish": "Beneish check",
    "Value + Quality": "Value + quality",
}

TEST_PLAIN = {
    "Buffett Moat": "Durable business: return on equity above the sector, low debt on a full pass, and at least three signs of a moat (two for partial).",
    "GARP": "Growth at a fair price: profit, EPS growth, a P/E near its sector, cash-backed profit, and PEG around 1 or less when PEG can be measured.",
    "Piotroski": "A 0-9 score for improving profit, cash and debt. 7 or more is a full pass; 4-6 is partial.",
    "Quant Factor": "Return on equity above the sector for a P/E at or below the sector, with positive profit. 1.35x ROE and P/E at 1.0x sector is a full pass; 1.10x and 1.2x is partial.",
    "Ben Graham": "Price at or below the Graham Number, built from EPS and book value. A full pass also needs a current ratio of 1.5 or more (or no current ratio data).",
    "CAN SLIM": "Strong EPS growth and a price near its 52-week high. 15%+ growth and within 15% of the high is a full pass.",
    "ROIC Spread": "Return on invested capital above the 9.5% cost of money. 3+ points is partial; 10+ is full. Financial firms use return on equity instead.",
    "Cash Conv": "Operating cash flow divided by net income. For non-financial firms, free cash flow is used only when operating cash flow is missing. 0.7+ is partial; 0.9+ is full.",
    "Margin Stab": "How steady the operating margin is over recent years. Smaller swings score higher: 2.5% or less is full, 6% or less is partial.",
    "Low Disrupt": "Steady margins, low debt, and stable or growing revenue. A full pass needs margins steady within 3% and debt/equity below 0.60.",
    "Balance Sheet": "Low net debt compared with EBITDA (or safe debt/equity for a financial firm). Altman Z is also a check for non-financials.",
    "Low SBC": "Stock-based pay divided by operating cash flow. 8% or less is full; 18% or less is partial.",
    "Momentum": "Price gain over the past year, skipping the last month. 15%+ is full; 0%+ is partial.",
    "Accruals": "The part of profit not backed by cash, as a share of assets. 0% or less is full; up to 5% is partial.",
    "Beneish": "A check for stretched accounts. -2.22 or lower is full; -1.78 or lower is partial; higher is a warning.",
    "Value + Quality": "Cheap plus good: six checks - price against book value, earnings yield, Piotroski F-score, accruals, gross profit/assets and Ohlson O. Needs at least 3 checks.",
}

COLUMN_PLAIN = {
    "Ticker": ("Ticker", "The stock symbol."),
    "Company": ("Company", "The company name."),
    "Sector": ("Sector", "The broad industry group."),
    "Industry": ("Industry", "The narrower business group used for peer comparisons."),
    "Composite Score": ("Score (0-100)", "Weighted total of the 16 tests. Higher means more tests passed with stronger numbers. Gates and thin evidence can lower it."),
    "Pre-Evidence Score": ("Pre-evidence score", "The score before the evidence haircut and any gate penalty."),
    "Evidence Adjustment %": ("Evidence adjustment %", "The share of full confidence left after the haircut for missing test data. 100% means every applicable test had data."),
    "Status": ("Buy zone status", "IN BUY ZONE needs the Core Quality bucket, a price at or below the safe buy price, and the quality guard: Quality Score 50+ (65+ to open from another status), PASS Quality Gate, complete risk evidence, and no blocking risk or missing-evidence flag. Names scored directly by the tests also met the dip or growth trigger. Other words mean wait or no buy."),
    "Action": ("Suggested action", "The app's plain instruction: Hold / Accumulate, Hold (Watch Valuation), Hold (Watch Risk), Trim / Overvalued, or Review / Exit Risk."),
    "Sell Reason": ("Sell reason", "The rule that would make the app sell or avoid this stock."),
    "Bucket": ("Bucket", "Core Quality means the Core Quality rules passed and gets the long-term buy check. Tactical / Cyclical means other corporates; they need a tighter stop. Core (quality not scored) means the Core label was kept but the quality score is missing."),
    "Price": ("Price", "The latest saved share price."),
    "Fair Value": ("Fair value", "The middle of the app's valuation estimates, from filed numbers. An estimate, not a promise."),
    "Analyst Target": ("Analyst target", "The average price target from analysts, when saved."),
    "Safe Buy / Stop": ("Safe buy price", "The reference buy price: fair value times a safety margin. It is one condition, not a buy signal by itself."),
    "Fair Value Gap %": ("Gap to fair value %", "Room to fair value: fair value minus price, divided by price. Positive means the price is below fair value; negative means it is above."),
    "Buy Zone Gap %": ("Gap to buy price %", "Room to the safe buy price: safe buy minus price, divided by price. Positive means the price is below the safe buy price; negative means it is above."),
    "ROE %": ("ROE %", "Return on equity: yearly profit divided by the owners' book money."),
    "ROIC Spread %": ("ROIC spread %", "Return on invested capital minus the 9.5% cost of money. Financial firms use return on equity; when ROIC is missing, the displayed column falls back to return on assets."),
    "P/E": ("P/E", "Price divided by yearly earnings per share. Lower is cheaper, but compare within the same industry."),
    "P/B": ("P/B", "Price divided by book value per share. Lower is cheaper against the company's net assets."),
    "P/L": ("P/L (profit or loss)", "Profit or loss: money made or lost on a holding. P/L % is that amount divided by your cost."),
    "FCF/EV %": ("FCF / EV %", "Free cash flow divided by enterprise value: the cash return a buyer gets. For financial firms this column holds earnings yield (1 / P/E) when P/E is valid (0 to 99); otherwise it holds FCF / EV."),
    "EV / EBIT": ("EV / EBIT", "Enterprise value divided by operating profit. Lower means cheaper on earnings."),
    "Div Yield %": ("Dividend yield %", "Yearly dividend divided by the share price."),
    "Altman Z": ("Altman Z", "A bankruptcy-risk score from filed numbers. Higher is safer."),
    "Ohlson O": ("Ohlson O", "A distress score from filed numbers. Lower is safer."),
    "F-Score (0-9)": ("Piotroski F-score", "Nine checks on profit, cash and debt, scored 0 to 9. Higher is stronger."),
    "Accruals %": ("Accruals %", "The part of profit not backed by cash, as a share of assets. High accruals are a caution sign."),
    "Cash Conv %": ("Cash conversion %", "For non-financial firms this column is operating cash flow divided by net income; free cash flow is used only when operating cash flow is missing. It is blank for financial firms."),
    "Beneish M-Score": ("Beneish M-score", "A flag for stretched accounts. Above the cutoff is a warning, not proof of fraud."),
    "Beneish Flag": ("Beneish flag", "Clean means no warning; Watch or Red Flag means check the filings. A screen, not proof of fraud."),
    "Debt / Equity": ("Debt / equity", "Total debt divided by owners' book money. High means more borrowed money."),
    "Current Ratio": ("Current ratio", "Short-term assets divided by short-term bills. Above 1 means the company can cover near-term bills."),
    "Interest Cov": ("Interest coverage", "Operating profit divided by interest cost. Higher means interest is easier to pay. Near or below 1 is a red flag."),
    "ROIIC %": ("ROIIC %", "Return on the new money the company has invested recently."),
    "GP/Assets %": ("Gross profit / assets %", "Gross profit divided by total assets: how well the assets turn into profit."),
    "3Y Revenue Growth %": ("3Y revenue growth %", "How fast revenue grew each year over three years."),
    "EPS Growth %": ("EPS growth %", "How fast earnings per share grew."),
    "Asset Gr %": ("Asset growth %", "How fast total assets grew. Slow asset growth is often a good sign."),
    "Equity_Cover": ("Equity cover", "Owners' book money compared with debt."),
    "Gate": ("Quality gate", "A rule that blocks Core Quality status when a red flag is present."),
    "Gates": ("Gates", "The red-flag checks that fired. PASS means none fired."),
    "Accounting": ("Accounting flag", "Clean means no accounting warning; Watch or Red Flag means check the filings."),
    "Quality Score": ("Quality score", "The 0-100 quality total that feeds the buy guard. The buy guard needs 50 or more to keep a buy label and 65 or more to open one from another status, with a passing Quality Gate, complete risk evidence, and no blocking risk or missing-evidence flag."),
    "Quality Gate": ("Quality gate", "PASS or the reason the quality check failed."),
    "Quality Rank %": ("Quality rank %", "Where the Quality Score sits among the saved names, from 0 to 100."),
    "Test Record": ("Test record", "Short counts: P = full pass (2 points), M = partial pass (1 point), F = fail (0 points), NA = no data or not applicable."),
    "Evidence Coverage %": ("Evidence coverage %", "The share of test importance that had data to score. It is weighted by each test's weight, not a simple count of tests."),
    "Forecaster": ("Forecaster", "A five-signal trend label: Tailwind, Constructive, Mixed, or Headwind, with a numeric score."),
    "Data Quality / Missing Inputs": ("Missing inputs", "The numbers the free data did not have. A blank result is not a zero."),
    "12-1M Mom %": ("12-1 momentum %", "Price change from a year ago to one month ago. The last month is left out."),
    "3Y Vol %": ("3Y volatility %", "Annualized price volatility over three years, in percent. Higher means a wilder ride."),
    "Beta": ("Beta", "How much a stock tends to move when the market moves 1%. Above 1 is more."),
    "Payout %": ("Payout %", "The share of profit paid out as dividends."),
    "Shareholder Yield %": ("Shareholder yield %", "Dividend yield plus net buyback yield from a falling share count, as a share of company value. Debt paydown is not counted."),
    "52W High": ("52-week high", "The highest share price in the past year."),
    "52W Low": ("52-week low", "The lowest share price in the past year."),
    "52W Pos %": ("52-week position %", "Where the price sits between its 52-week low and high: 100 is at the high."),
    "200-DMA": ("200-day average", "The average share price over the last 200 trading days."),
    "200 Trend": ("200-day trend", "Above 200-DMA means the price is above its 200-day average; Below 200-DMA means it is under it."),
    "Net Cash / Sh ($)": ("Net cash per share", "Cash minus debt per share. Positive means more cash than debt."),
    "Short % Float": ("Short interest %", "The share of tradable shares sold short. High can mean many people expect a fall."),
    "Days to Cover": ("Days to cover", "Short interest divided by average daily trading volume: how many days it would take to buy back all shorted shares."),
    "C-Suite Buys": ("Executive buys", "Distinct senior officers with open-market purchases in the last 90 days (saved insider transaction data)."),
    "Insider Signal": ("Insider signal", "A short label for recent insider buying or selling from filed Form 4 data."),
    "Up/Dn Vol": ("Up/down volume ratio", "Trading volume on up days divided by volume on down days. Above 1 means more volume on up days."),
    "DuPont Driver": ("DuPont driver", "A short label from filed ROE and ROA: High Return on Assets, High Financial Leverage, Balanced Core, or Not available. The margin and turnover split is not computed."),
    "SEC SBC %": ("Stock pay / cash flow %", "Stock-based pay divided by operating cash flow. High means owners are diluted more."),
    "Owner EPS": ("Owner earnings per share", "Free cash flow per share, or a filing-based owner earnings figure when saved."),
    "Shares Out": ("Shares outstanding", "The number of company shares in issue."),
    "Volume": ("Volume", "The number of shares traded."),
    "Cap Tier": ("Size group", "Small, mid, or large cap, or Unknown when market value is missing."),
    "Entity Type": ("Entity type", "Corporation, partnership, fund, or preferred/secondary line. The corporate tests apply to corporations."),
    "Applicable Tests": ("Applicable tests", "How many of the 16 tests apply to this entity type. Financial firms and partnerships have fewer applicable tests."),
    "Country": ("Country", "The company's home country."),
    "Is International": ("International", "Yes means the company is outside the United States."),
    "Currency Note": ("Currency note", "A note when saved numbers were converted from another currency or an ADR ratio was used."),
    "Valuation Model": ("Valuation model", "The mix of valuation methods that made the fair value: DCF, sector P/E, earnings power, P/E and P/B models, and analyst target when available."),
    "Next Earnings": ("Next earnings date", "The next scheduled earnings report, or TBD when unknown."),
    "CIK": ("SEC CIK", "The company's ID number at the US SEC."),
    "10-K URL": ("10-K link", "A link to the company's latest annual report on the SEC site."),
    "DEF 14A URL": ("Proxy link", "A link to the company's latest proxy statement on the SEC site."),
    "10-Q Inflection": ("10-Q trend", "A short read of the latest quarterly filing, such as margin and revenue change."),
    "8-K Red Flags": ("8-K red flags", "Recent SEC 8-K events such as auditor changes or officer and director changes. Clean means none were found in the checked forms."),
    "13F Overlap": ("Fund ownership overlap", "Which of the tracked big funds reported holding this stock in their latest 13F filing, or that the check was unavailable."),
    "Rank": ("Rank", "The saved rank in today's scan, ordered by score."),
    "Strat Pts (/12)": ("Strategy points (of 12)", "Points from the six strategy tests: 2 for full, 1 for partial."),
    "Inst Pts (/20)": ("Institutional points (of 20)", "Points from the ten institutional tests: 2 for full, 1 for partial."),
    "Moat Pillars (/5)": ("Moat signs (of 5)", "How many of five moat signs the company showed: high ROE, high gross margin, low debt with positive FCF, growth or high ROA, and a dividend."),
    "5Y Val Percentile": ("5-year valuation percentile", "Where today's P/E sits in the stock's own 5-year range. Lower means cheaper than its own past."),
    "Is Partnership": ("Is partnership", "Yes means the entity was classified as a partnership and kept out of the corporate tables."),
    "Entity Reasons": ("Entity reasons", "The naming evidence used to classify the entity type."),
    "Entity Confidence": ("Entity confidence", "How strong the naming evidence is for the entity type: high, medium, or low."),
}

MONEY_FIELDS = {
    "Price", "Fair Value", "Analyst Target", "Safe Buy / Stop", "52W High", "52W Low",
    "200-DMA", "Owner EPS", "Net Cash / Sh ($)", "Alloc ($)",
}
PERCENT_FIELDS = {
    "ROE %", "ROIC Spread %", "ROIIC %", "FCF/EV %", "GP/Assets %", "Accruals %",
    "Cash Conv %", "3Y Revenue Growth %", "EPS Growth %", "12-1M Mom %", "Asset Gr %",
    "3Y Vol %", "Div Yield %", "Payout %", "Shareholder Yield %", "52W Pos %", "SEC SBC %",
    "Short % Float", "Fair Value Gap %", "Buy Zone Gap %", "Evidence Coverage %",
    "Evidence Adjustment %", "Percentile", "Sector Rank %", "Quality Rank %", "Weight %",
}

DETAIL_GROUPS = [
    ("What the app says", ["Status", "Action", "Sell Reason", "Forecaster", "Composite Score",
                            "Pre-Evidence Score", "Evidence Adjustment %", "Evidence Coverage %",
                            "Quality Score", "Quality Rank %", "Bucket", "Quality Gate", "Gates",
                            "Accounting", "Test Record", "Data Quality / Missing Inputs"]),
    ("Price and value", ["Price", "Fair Value", "Analyst Target", "Safe Buy / Stop",
                         "Fair Value Gap %", "Buy Zone Gap %", "P/E", "P/B", "EV / EBIT", "FCF/EV %",
                         "Div Yield %", "Payout %", "52W High", "52W Low", "52W Pos %", "200-DMA",
                         "200 Trend", "12-1M Mom %", "Beta", "3Y Vol %", "5Y Val Percentile"]),
    ("Business quality and growth", ["ROE %", "ROIC Spread %", "ROIIC %", "GP/Assets %",
                                     "3Y Revenue Growth %", "EPS Growth %", "Asset Gr %",
                                     "Debt / Equity", "Current Ratio", "Interest Cov", "Altman Z",
                                     "Ohlson O", "F-Score (0-9)", "Beneish M-Score", "Beneish Flag",
                                     "Accruals %", "Cash Conv %", "SEC SBC %", "Shareholder Yield %",
                                     "Owner EPS", "Shares Out", "Net Cash / Sh ($)", "Short % Float",
                                     "Days to Cover", "C-Suite Buys", "Insider Signal", "Up/Dn Vol",
                                     "DuPont Driver"]),
    ("Company facts", ["Ticker", "Company", "Sector", "Industry", "Cap Tier", "Entity Type",
                       "Applicable Tests", "Country", "Is International", "Currency Note",
                       "Valuation Model", "Next Earnings", "CIK", "10-K URL", "DEF 14A URL",
                       "10-Q Inflection", "8-K Red Flags", "13F Overlap", "Rank",
                       "Strat Pts (/12)", "Inst Pts (/20)", "Moat Pillars (/5)"]),
]


def _detail_value(col: str, value) -> str:
    """Show a saved field in a calm, readable form; a blank stays a dash."""
    if value is None:
        return "—"
    try:
        if pd.isna(value):
            return "—"
    except (TypeError, ValueError):
        pass
    if isinstance(value, (bool, np.bool_)):
        return "Yes" if value else "No"
    if isinstance(value, (int, float, np.integer, np.floating)):
        v = float(value)
        if not np.isfinite(v):
            return "—"
        if col in MONEY_FIELDS:
            return f"-${abs(v):,.2f}" if v < 0 else f"${v:,.2f}"
        if col in PERCENT_FIELDS:
            return f"{v:.1f}%"
        if v == int(v):
            return f"{int(v):,}"
        return f"{v:,.2f}".rstrip("0").rstrip(".")
    text = str(value).strip()
    return text if text and text.lower() not in {"nan", "none"} else "—"


def _applicable(value) -> bool | None:
    """Read a saved Test Applicable cell as True, False, or unknown."""
    if value is None:
        return None
    try:
        if pd.isna(value):
            return None
    except (TypeError, ValueError):
        pass
    if isinstance(value, (bool, np.bool_)):
        return bool(value)
    text = str(value).strip().lower()
    if text in {"true", "yes", "1"}:
        return True
    if text in {"false", "no", "0"}:
        return False
    return None


def _field_label_meaning(col: str, row: pd.Series) -> tuple[str, str]:
    """A saved field's plain label and meaning, with the financial-firm exceptions."""
    label, meaning = COLUMN_PLAIN.get(col, (col, ""))
    fin = is_financial_sector(str(row.get("Ticker", "") or ""),
                              str(row.get("Sector", "") or ""),
                              str(row.get("Industry", "") or ""))
    if fin and col == "FCF/EV %":
        pe = _num(row.get("P/E"))
        if np.isfinite(pe) and 0 < pe < 99:
            return "Earnings yield %", "For financial firms this column holds earnings yield: 1 divided by P/E."
        return "FCF / EV %", "For financial firms with no valid P/E (0 to 99), this column falls back to free cash flow divided by enterprise value."
    if fin and col == "ROIC Spread %":
        return "ROE spread %", "For financial firms this column is return on equity minus the 9.5% cost of money."
    return label, meaning


def _render_test_meanings() -> None:
    """Plain words for all 16 tests, so no table needs a decoder ring."""
    with st.expander("📖 What the 16 tests mean", expanded=False):
        st.caption("Each test earns 2 points for a full pass, 1 point for a partial pass and "
                   "0 for a fail. A blank cell means the free data did not have the number, "
                   "or the test does not apply (for example Beneish for a financial firm).")
        _html_table(pd.DataFrame([{
            "Test": t,
            "Short name": TEST_SHORT.get(t, t),
            "What it checks": TEST_PLAIN.get(t, ""),
        } for t in TEST_NAMES]), cards=True)


def _fmt_change_value(value, unit: str) -> str:
    """A filed or price value in a short, readable form."""
    v = _num(value)
    if not np.isfinite(v):
        return "—"
    sign = "-" if v < 0 else ""
    a = abs(v)
    if unit == "USD":
        if a >= 1e9:
            return f"{sign}${a / 1e9:,.2f}B"
        if a >= 1e6:
            return f"{sign}${a / 1e6:,.1f}M"
        if a >= 1e3:
            return f"{sign}${a / 1e3:,.1f}K"
        return f"{sign}${a:,.2f}"
    if unit == "USD/shares":
        return f"{sign}${a:,.2f}"
    if unit == "shares":
        if a >= 1e9:
            return f"{sign}{a / 1e9:,.2f}B"
        if a >= 1e6:
            return f"{sign}{a / 1e6:,.1f}M"
        return f"{sign}{a:,.0f}"
    if unit == "%":
        return f"{v:.1f}%"
    return f"{v:,.2f}"


def _fmt_change(value, unit: str) -> str:
    v = _num(value)
    if not np.isfinite(v):
        return "—"
    if unit == "pp":
        return f"{v:+.1f} pp"
    return f"{v:+.1f}%"


def _int_or_zero(value) -> int:
    v = _num(value)
    return int(v) if np.isfinite(v) else 0


def render_status_note(item_data) -> None:
    """The guarded buy-zone note, shared by the saved detail and the live lookup."""
    status = str(item_data.get("Status", "") or "").strip()
    if status.upper() == "IN BUY ZONE":
        st.success("This stock's status is IN BUY ZONE. That means it is in the Core "
                   "Quality bucket, its price is at or below the safe buy price, and the quality "
                   "guard passed: Quality Score 50+ (65+ to open from another status), Quality "
                   "Gate PASS, complete risk evidence, and no blocking risk or missing-evidence "
                   "flag. Names scored directly by the tests also met the dip or growth trigger. "
                   "A buy zone is not a promise of profit.")
    else:
        st.info(f"This stock is not in the buy zone. Status: {status or 'blank'}. "
                "The test results below show why it scored as it did.")


_DATA_OLD_DAYS = {"price": 14, "scan": 14, "13f_saved": 14, "short": 45}
_DATA_OLD_MONTHS = {"insider": 2}
_DATA_AS_OF_NOTE = (
    "⚠ old = behind the usual update: prices or saved scan over 14 days, 13F list over "
    "14 days or a fund on an older quarter, short interest over 45 days, insider trades "
    "over 2 months. Saved files only. This line changes no score.")


def _days_since(date_text, today: datetime.date | None = None) -> int | None:
    """Whole days from a saved YYYY-MM-DD date to today. None for bad text."""
    try:
        day = datetime.date.fromisoformat(str(date_text or "")[:10])
    except (ValueError, TypeError):
        return None
    return ((today or datetime.date.today()) - day).days


def _months_since(month_text, today: datetime.date | None = None) -> int | None:
    """Calendar months from a saved YYYY-MM month to today's month. None for bad text."""
    try:
        day = datetime.date.fromisoformat(str(month_text or "")[:7] + "-01")
    except ValueError:
        return None
    now = today or datetime.date.today()
    return (now.year - day.year) * 12 + (now.month - day.month)


def _date_range(dates: list[str]) -> str:
    """'2026-12-14' or '2026-12-11 to 2026-12-14' for one or more ISO dates."""
    vals = sorted({str(d)[:10] for d in dates if str(d or "").strip()})
    if not vals:
        return ""
    return vals[0] if vals[0] == vals[-1] else f"{vals[0]} to {vals[-1]}"


@st.cache_data(ttl=1800, show_spinner=False)
def _saved_date_index() -> dict:
    """Latest saved date per ticker for price, short interest and insider data.

    Reads saved files only, with no network call. Cached for 30 minutes so the
    large gzip files are not read on every page click.
    """
    root = Path(__file__).resolve().parent
    out: dict = {"price": {}, "short": {}, "insider": {}, "scan": ""}

    def _keys(series: pd.Series) -> pd.Series:
        return (series.astype(str).str.upper().str.strip()
                .str.replace(".", "-", regex=False).str.replace("/", "-", regex=False))

    try:
        px = pd.read_csv(root / "data" / "wide_prices_summary.csv",
                         usecols=["ticker", "as_of"], dtype={"ticker": str},
                         keep_default_na=False, na_values=[""])
        px["ticker"] = _keys(px["ticker"])
        px["as_of"] = px["as_of"].astype(str).str[:10]
        px = px[px["as_of"].str.len() == 10]
        out["price"] = px.groupby("ticker")["as_of"].max().to_dict()
    except Exception as exc:
        _swallow("data_as_of_price", exc)
    try:
        # Fill names that are in the scan list but not in the price summary.
        ws = pd.read_csv(root / "data" / "wide_screen.csv",
                         usecols=["ticker", "as_of"], dtype={"ticker": str},
                         keep_default_na=False, na_values=[""])
        ws["ticker"] = _keys(ws["ticker"])
        ws["as_of"] = ws["as_of"].astype(str).str[:10]
        ws = ws[ws["as_of"].str.len() == 10]
        for tick, day in ws.groupby("ticker")["as_of"].max().items():
            out["price"].setdefault(tick, day)
    except Exception as exc:
        _swallow("data_as_of_price_scan", exc)
    try:
        sh = pd.read_csv(root / "data" / "short_interest.csv.gz",
                         usecols=["ticker", "settlement"], dtype={"ticker": str},
                         keep_default_na=False, na_values=[""])
        sh["ticker"] = _keys(sh["ticker"])
        sh["settlement"] = sh["settlement"].astype(str).str[:10]
        sh = sh[sh["settlement"].str.len() == 10]
        out["short"] = sh.groupby("ticker")["settlement"].max().to_dict()
    except Exception as exc:
        _swallow("data_as_of_short", exc)
    try:
        ins = pd.read_csv(root / "data" / "insider_monthly.csv.gz",
                          usecols=["ticker", "month"], dtype={"ticker": str},
                          keep_default_na=False, na_values=[""])
        ins["ticker"] = _keys(ins["ticker"])
        ins["month"] = ins["month"].astype(str).str[:7]
        ins = ins[ins["month"].str.len() == 7]
        out["insider"] = ins.groupby("ticker")["month"].max().to_dict()
    except Exception as exc:
        _swallow("data_as_of_insider", exc)
    try:
        idx = pd.read_csv(root / "cache" / "scans" / "index.csv")
        for col in ("saved_utc", "saved", "date", "when"):
            if col in idx.columns and len(idx):
                out["scan"] = str(idx[col].astype(str).max())[:10]
                break
    except Exception as exc:
        _swallow("data_as_of_scan", exc)
    return out


def _as_of_part(tick_list: list[str], date_map: dict, unit: str,
                old_days: int | None = None, old_months: int | None = None,
                today: datetime.date | None = None) -> tuple[str, bool]:
    """(saved date text, old flag) for these tickers, or the whole file with no tickers."""
    today = today or datetime.date.today()
    width = 10 if unit == "day" else 7
    if tick_list:
        vals = [str(date_map.get(t) or "")[:width] for t in tick_list]
    else:
        vals = [str(v)[:width] for v in date_map.values() if str(v or "").strip()]
    vals = [v for v in vals if len(v) == width]
    if not vals:
        return "not saved", False
    text = _date_range(vals)
    if old_days is not None:
        ages = [_days_since(v, today) for v in vals]
        old = any(age is None or age > old_days for age in ages)
    else:
        ages = [_months_since(v, today) for v in vals]
        old = any(age is None or age > (old_months or 0) for age in ages)
    if tick_list:
        missing = sum(1 for t in tick_list if not str(date_map.get(t) or "").strip())
        if missing:
            text += f" (none saved for {missing})"
    return text, old


def _data_as_of_line(tickers=None) -> str:
    """One 'Data as of' line from saved files only. Old items get '⚠ old'."""
    today = datetime.date.today()
    idx = _saved_date_index()
    tick_list: list[str] = []
    for t in tickers or []:
        key = _overlap_key(t)
        if key and key not in tick_list:
            tick_list.append(key)
    bits: list[str] = []

    text, old = _as_of_part(tick_list, idx.get("price") or {}, "day",
                            old_days=_DATA_OLD_DAYS["price"], today=today)
    bits.append("price: " + text + (" ⚠ old" if old else ""))

    scan_date = str(idx.get("scan") or "")
    if scan_date:
        scan_age = _days_since(scan_date, today)
        scan_old = scan_age is None or scan_age > _DATA_OLD_DAYS["scan"]
        bits.append("saved scan: " + scan_date + (" ⚠ old" if scan_old else ""))
    else:
        bits.append("saved scan: not saved")

    sm = _helper("smart_money")
    saved_utc = ""
    meta: dict = {}
    newest_period = ""
    try:
        summary = sm.load_summary() if sm is not None else {}
        if isinstance(summary, dict):
            saved_utc = str(summary.get("generated_utc") or "")[:10]
            raw_meta = summary.get("investors")
            meta = raw_meta if isinstance(raw_meta, dict) else {}
            newest_period = max((str(m.get("period") or "") for m in meta.values()
                                 if isinstance(m, dict)), default="")
    except Exception as exc:
        _swallow("data_as_of_13f", exc)
    if not saved_utc:
        bits.append("13F: not saved")
    else:
        newest_q = sm.quarter_label(newest_period) if (sm is not None and newest_period) else ""
        text = "13F: " + (newest_q or "quarter not saved") + f", saved {saved_utc}"
        saved_age = _days_since(saved_utc, today)
        old = saved_age is None or saved_age > _DATA_OLD_DAYS["13f_saved"]
        stale: dict[str, str] = {}
        if tick_list and sm is not None:
            data = _fund_overlap_all()
            by_id = {inv["id"]: inv for inv in getattr(sm, "INVESTORS", [])}
            for t in tick_list:
                for r in data.get(t) or []:
                    fid = str(r.get("fund_id") or "")
                    if not fid or fid in stale:
                        continue
                    period = str(r.get("period") or "")
                    fm = meta.get(fid, {}) or {}
                    if ((period and newest_period and period < newest_period)
                            or bool(fm.get("stale"))):
                        inv = by_id.get(fid, {}) or {}
                        name = str(inv.get("name") or inv.get("firm") or fid)
                        q = sm.quarter_label(str(fm.get("period") or period or ""))
                        stale[fid] = f"{name} {q}".strip()
        if stale:
            labels = list(stale.values())
            text += " — older filing: " + ", ".join(labels[:3])
            if len(labels) > 3:
                text += f" +{len(labels) - 3} more"
            old = True
        bits.append(text + (" ⚠ old" if old else ""))

    text, old = _as_of_part(tick_list, idx.get("short") or {}, "day",
                            old_days=_DATA_OLD_DAYS["short"], today=today)
    bits.append("short interest: " + text + (" ⚠ old" if old else ""))
    text, old = _as_of_part(tick_list, idx.get("insider") or {}, "month",
                            old_months=_DATA_OLD_MONTHS["insider"], today=today)
    bits.append("insider trades: " + text + (" ⚠ old" if old else ""))
    return "Data as of — " + " · ".join(bits) + "."


def render_data_as_of(tickers=None) -> None:
    """Show one 'Data as of' line with saved data dates, and mark old items."""
    try:
        line = _data_as_of_line(tickers)
    except Exception as exc:
        _swallow("data_as_of_render", exc)
        return
    if not line:
        return
    st.caption(line)
    st.caption(_DATA_AS_OF_NOTE)


def render_stock_headline(item_data, saved: bool = False) -> None:
    """The list columns, in the same order as the scan table, for one stock."""
    ticker = str(item_data.get("Ticker", "") or "")
    company = str(item_data.get("Company", "") or "")
    sector = str(item_data.get("Sector", "") or "")
    industry = str(item_data.get("Industry", "") or "")
    model = str(item_data.get("Valuation Model", "") or "")
    st.markdown(f"#### {ticker} — {company}")
    bits = [x for x in (sector, industry, model) if x]
    if bits:
        st.caption(" · ".join(bits))
    score = _num(item_data.get("Composite Score"))
    cov = _num(item_data.get("Evidence Coverage %"))
    status = str(item_data.get("Status", "") or "").strip() or "—"
    action = str(item_data.get("Action", "") or "").strip() or "—"
    forecaster = str(item_data.get("Forecaster", "") or "").strip() or "—"
    record = str(item_data.get("Test Record", "") or "").strip() or "—"
    bucket = str(item_data.get("Bucket", "") or "").strip() or "—"
    rank = _num(item_data.get("Rank"))
    sector_rank = _num(item_data.get("Sector Rank %"))
    gap = _num(item_data.get("Buy Zone Gap %"))
    _stat_grid([
        ("Score", f"{score:.1f}" if np.isfinite(score) else "N/A"),
        ("Data coverage", f"{cov:.1f}%" if np.isfinite(cov) else "N/A"),
        ("Price", _detail_value("Price", item_data.get("Price"))),
        ("Safe buy / stop", _detail_value("Safe Buy / Stop", item_data.get("Safe Buy / Stop"))),
        ("Status", status),
        ("Action", action),
        ("Forecaster", forecaster),
        ("Test record", record),
        ("Bucket", bucket),
        ("Rank", f"#{int(rank)}" if np.isfinite(rank) else "—"),
        ("Sector rank", f"{sector_rank:.0f}%" if np.isfinite(sector_rank) else "—"),
        ("Fair value", _detail_value("Fair Value", item_data.get("Fair Value"))),
    ])
    if np.isfinite(gap):
        st.caption(f"Gap to buy price: {gap:+.1f}%. "
                   + ("Price is at or below the safe buy price." if gap >= 0
                      else "Price is above the safe buy price."))
    ov_line = _overlap_headline(ticker)
    if ov_line:
        st.caption(ov_line)
    render_data_as_of([ticker])


def render_why_score(item_data) -> None:
    """The 16 tests in list order, with the reason each one scored as it did."""
    st.markdown("#### 🧪 Why this score — the 16 tests in list order")
    breakdown = item_data.get("Test Breakdown") if isinstance(item_data.get("Test Breakdown"), dict) else {}
    detail_rows = (item_data.get("Test Detail Breakdown")
                   if isinstance(item_data.get("Test Detail Breakdown"), list) else [])
    detail = {str(r.get("Test")): r for r in detail_rows if isinstance(r, dict)}
    rows = []
    for t in TEST_NAMES:
        v = _num(breakdown.get(t)) if t in breakdown else _num(item_data.get(f"Test: {t}"))
        applicable = _applicable(item_data.get(f"Test Applicable: {t}"))
        d = detail.get(t, {})
        if not np.isfinite(v):
            if applicable is False:
                result = "Not applicable (blank)"
            elif d.get("Result"):
                result = str(d.get("Result"))
            elif applicable is True:
                result = "No data (blank)"
            else:
                result = "Not scored (no data or not applicable)"
        elif v >= 2:
            result = "Full pass (2/2)"
        elif v >= 1:
            result = "Part pass (1/2)"
        else:
            result = "Fail (0/2)"
        rows.append({
            "Test": t,
            "Plain name": TEST_SHORT.get(t, t),
            "What it checks": TEST_PLAIN.get(t, ""),
            "Result": result,
            "Points": v if np.isfinite(v) else np.nan,
            "Required data": str(d.get("Required data") or TEST_DATA_REQUIREMENTS.get(t, "")),
        })
    _html_table(pd.DataFrame(rows), cards=True)
    missing = str(item_data.get("Data Quality / Missing Inputs", "") or "").strip()
    if missing and missing.lower() not in {"nan", "none"}:
        st.caption(f"Missing inputs: {missing}")
    st.caption("A blank is missing data or a test that does not apply, never a zero. "
               "The score uses the same 16 tests and weights as the scan list.")


def price_chart_frame(monthly_rows, item_data) -> pd.DataFrame:
    """Month-end closes plus flat reference lines from today's saved audit row."""
    frame = pd.DataFrame({"Close": [float(m["close"]) for m in (monthly_rows or [])]},
                         index=[m["month"] for m in (monthly_rows or [])])
    refs = [("Safe buy", "Safe Buy / Stop"), ("200-day average", "200-DMA"),
            ("52W high", "52W High"), ("52W low", "52W Low")]
    src_data = item_data if item_data is not None else {}
    for label, key in refs:
        val = _num(src_data.get(key))
        if np.isfinite(val) and val > 0:
            frame[label] = round(float(val), 2)
    return frame


def render_stock_changes(item_data, allow_network: bool = False, key_prefix: str = "") -> dict | None:
    """Price, filed numbers, short interest, insider trades, filings and scan history."""
    sc = _helper("stock_changes")
    st.markdown("#### 📈 What changed in the last 6–12 months")
    if sc is None:
        st.caption("The change history helper could not load (tools/stock_changes.py: "
                   f"{_helper_reason('stock_changes')}).")
        return
    ticker = str(item_data.get("Ticker", "") or "")
    cik = str(item_data.get("CIK", "") or "")
    if not cik.strip() or cik.strip().lower() in {"nan", "none"}:
        # Top 10 tables and older saved scans can lack the CIK column.
        try:
            cik = str((load_sec_cik_map() or {}).get(ticker.upper(), "") or "")
        except Exception as exc:
            _swallow("render_stock_changes", exc)
            cik = ""
    shares = _num(item_data.get("Shares Out"))
    safe_buy = _num(item_data.get("Safe Buy / Stop"))
    try:
        ch = sc.build_changes(ticker, cik, allow_network=allow_network,
                              shares_out=shares if np.isfinite(shares) else None,
                              safe_buy=safe_buy if np.isfinite(safe_buy) else None)
    except Exception as exc:
        _swallow("render_stock_changes", exc)
        st.caption(f"Change history unavailable right now ({type(exc).__name__}).")
        return
    st.caption("Saved data with its dates. Context only: these changes do not change the "
               "score, rank, bucket or buy zone.")

    pc = ch.get("price") or {}
    if pc.get("ok"):
        src = pc.get("source") or "saved price file"
        st.markdown(f"**Price** — last close ${pc['latest_close']:,.2f} on {pc['latest_date']} ({src}).")
        scan_price = _num(item_data.get("Price"))
        if (np.isfinite(scan_price) and pc["latest_close"] > 0
                and abs(scan_price - pc["latest_close"]) / pc["latest_close"] > 0.005):
            st.caption(f"The scan list shows ${scan_price:,.2f}; the dated price history ends "
                       f"{pc['latest_date']} at ${pc['latest_close']:,.2f}. The table and chart "
                       "use the dated history.")
        rows = []
        for p in pc.get("periods", []):
            rows.append({
                "Period": f"{p['months']} month" + ("s" if p['months'] != 1 else ""),
                "From date": p.get("from_date") or "—",
                "From price": _fmt_change_value(p.get("from_close"), "USD"),
                "Now": f"${pc['latest_close']:,.2f}",
                "Change": _fmt_change(p.get("change_pct"), "%"),
            })
        _html_table(pd.DataFrame(rows), cards=True)
        st.caption(f"52-week range: ${pc['low_52']:,.2f} ({pc['low_date']}) to "
                   f"${pc['high_52']:,.2f} ({pc['high_date']}). Price is "
                   f"{pc['pct_from_high']:+.1f}% from the high and "
                   f"{pc['pct_above_low']:+.1f}% above the low.")
        hist_high = _num(pc.get("history_high"))
        if np.isfinite(safe_buy) and np.isfinite(hist_high) and hist_high > 0:
            ratio = safe_buy / hist_high * 100.0
            days = pc.get("days_above_level")
            total = pc.get("history_rows")
            pct_days = _num(pc.get("pct_days_above_level"))
            start = pc.get("first_date") or "unknown"
            span = (f"saved history starts {start}, {int(total):,} closes"
                    if total else "saved history")
            if ratio >= 100.0:
                st.warning(f"The safe buy price ${safe_buy:,.2f} is at or above the highest "
                           f"saved close in the saved price history (${hist_high:,.2f} on "
                           f"{pc.get('history_high_date')}; {span}). The buy zone comes from fair "
                           "value, not from a past price ceiling.")
            elif ratio >= 90.0:
                extra = (f" Only {int(days):,} of {int(total):,} saved closes "
                         f"({pct_days:.1f}%) were at or above the safe buy price."
                         if days is not None and total else "")
                st.warning(f"The safe buy price ${safe_buy:,.2f} is {ratio:.0f}% of the highest "
                           f"saved close in the saved price history (${hist_high:,.2f} on "
                           f"{pc.get('history_high_date')}; {span}).{extra} The buy zone comes from "
                           "fair value, not from a past price ceiling.")
            else:
                st.caption(f"Safe buy price is {ratio:.0f}% of the highest saved close in the "
                           f"saved history (${hist_high:,.2f} on {pc.get('history_high_date')}; "
                           f"{span}).")
        monthly = pc.get("monthly") or []
        if monthly:
            chart_df = price_chart_frame(monthly, item_data)
            st.line_chart(chart_df, height=180)
            st.caption("The close line is saved month-end history. Flat lines are today's saved "
                       "reference prices: Safe buy, 200-day average, 52-week high and 52-week low. "
                       "Context only, not part of the score or buy rule.")
            mrows = [{"Month": m["month"], "Close": f"${m['close']:,.2f}",
                      "Change from prior month": _fmt_change(m.get("change_pct"), "%")}
                     for m in monthly]
            with st.expander("Month-end closes (last 12 months)", expanded=False):
                _html_table(pd.DataFrame(mrows))
    else:
        st.caption("No saved price history for this ticker. A live lookup can fetch it.")

    fc = ch.get("fundamentals") or {}
    if fc.get("ok"):
        st.markdown(f"**Filed numbers** — from SEC company facts; latest filing date in "
                    f"this set: {fc.get('latest_filed') or 'unknown'}.")
        frows = []
        for r in fc.get("rows", []):
            unit = r.get("unit", "")
            frows.append({
                "Metric": r.get("metric", ""),
                "Period": r.get("period_type", ""),
                "Latest period": r.get("latest_period", ""),
                "Latest": _fmt_change_value(r.get("latest_value"), unit),
                "Previous": _fmt_change_value(r.get("prior_value"), unit),
                "Change": _fmt_change(r.get("change_pct"), r.get("change_unit", "%")),
                "1 year ago": _fmt_change_value(r.get("year_ago_value"), unit),
                "1 year change": _fmt_change(r.get("year_change_pct"), r.get("change_unit", "%")),
                "Filed": r.get("latest_filed", ""),
            })
        _html_table(pd.DataFrame(frows), cards=True)
        st.caption("Quarterly when the filing tags it; otherwise yearly. A blank means the "
                   "filing did not tag that line. Margins show the change in percentage "
                   "points (pp).")
    else:
        st.caption("No saved SEC facts for this ticker. Run a live audit to fetch them.")

    sh = ch.get("short") or {}
    if sh.get("ok"):
        srows = []
        for r in sh.get("rows", []):
            days = _num(r.get("days_to_cover"))
            pct_out = _num(r.get("short_pct_shares_out"))
            srows.append({
                "Settlement": str(r.get("settlement", ""))[:10],
                "Short shares": f"{_num(r.get('short_shares')):,.0f}" if np.isfinite(_num(r.get('short_shares'))) else "—",
                "Days to cover": f"{days:.1f}" if np.isfinite(days) else "—",
                "Change from prior report": _fmt_change(r.get("change_pct"), "%"),
                "% of shares out": f"{pct_out:.1f}%" if np.isfinite(pct_out) else "—",
            })
        st.markdown("**Short interest** — FINRA, twice a month.")
        _html_table(pd.DataFrame(srows), cards=True)
    else:
        st.caption("No saved FINRA short-interest rows for this ticker.")

    ins = ch.get("insider") or {}
    if ins.get("ok"):
        irows = []
        for r in ins.get("rows", []):
            irows.append({
                "Month": r.get("month", ""),
                "Buys": _fmt_change_value(r.get("buy_dollars"), "USD"),
                "Sells": _fmt_change_value(r.get("sell_dollars"), "USD"),
                "Net": _fmt_change_value(r.get("net_dollars"), "USD"),
                "Buyers": _int_or_zero(r.get("n_buyers")),
                "Sellers": _int_or_zero(r.get("n_sellers")),
            })
        st.markdown("**Insider trades** — SEC Form 4 monthly totals.")
        _html_table(pd.DataFrame(irows), cards=True)
    else:
        st.caption("No saved SEC Form 4 rows for this ticker.")

    fl = ch.get("filings") or {}
    if fl.get("ok") and fl.get("rows"):
        # The helper keeps 3 years of filings for the Reports tab. This short
        # list stays at 12 months, so its title still says what it shows.
        cutoff12 = (pd.Timestamp.today().normalize()
                    - pd.DateOffset(months=12)).date().isoformat()
        all_rows = [r for r in fl.get("rows", [])
                    if str(r.get("filed", "")) >= cutoff12]
        counts_map: dict[str, int] = {}
        for r in all_rows:
            counts_map[str(r.get("form", ""))] = counts_map.get(str(r.get("form", "")), 0) + 1
        counts = ", ".join(f"{k}: {v}" for k, v in sorted(counts_map.items()))
        insider_forms = {"3", "4", "5", "144"}
        material = [r for r in all_rows if str(r.get("form", "")) not in insider_forms]
        insider = [r for r in all_rows if str(r.get("form", "")) in insider_forms]
        if all_rows:
            st.markdown(f"**Recent SEC filings** — last 12 months ({counts}).")
            frows = [{"Filed": r.get("filed", ""), "Form": r.get("form", ""),
                      "What it says": r.get("description", ""), "Link": r.get("link", "")}
                     for r in (material + insider)[:15]]
            _html_table(pd.DataFrame(frows), cards=True, link_cols=("Link",))
            if material and insider:
                st.caption("Company reports and events are listed first; insider forms (3, 4, 5, 144) follow. "
                           "Every filing for the last 3 years is in the Reports tab.")
        else:
            st.caption("No SEC filing in the last 12 months. The Reports tab lists filings for the last 3 years.")
    else:
        st.caption("No saved SEC filing list for this ticker.")

    scans = ch.get("scans") or {}
    if scans.get("ok"):
        st.markdown("**Saved scan history** — what the app showed on earlier scan dates.")
        rows = []
        for r in scans.get("rows", []):
            sc_v = _num(r.get("score"))
            rows.append({
                "Saved (UTC)": r.get("saved_utc", ""),
                "Slot": r.get("slot", ""),
                "Score": f"{sc_v:.1f}" if np.isfinite(sc_v) else "—",
                "Status": r.get("status", ""),
                "Price": _fmt_change_value(r.get("price"), "USD"),
                "Safe buy": _fmt_change_value(r.get("safe_buy"), "USD"),
                "Action": r.get("action", ""),
                "Test record": r.get("test_record", ""),
            })
        _html_table(pd.DataFrame(rows), cards=True)
    else:
        st.caption("No earlier saved scan has this ticker yet.")
    return ch


def render_valuation_note(item_data) -> None:
    """Say when the median fair value is just the analyst target."""
    fair = _num(item_data.get("Fair Value"))
    target = _num(item_data.get("Analyst Target"))
    if np.isfinite(fair) and np.isfinite(target) and target > 0 and abs(fair - target) <= 0.01:
        st.info(f"Fair value ${fair:,.2f} equals the analyst target. The median of the "
                "valuation methods picked the analyst target. Open the live lookup to see "
                "the P/E and P/B models beside it.")


def render_refined_buyzone_view(
    item_data,
    changes: dict | None = None,
    saved: bool = False,
    fair_value_methods=None,
) -> None:
    """Research-only refined buy-zone label. It never changes frozen fields."""
    if not REFINED_BUYZONE_RESEARCH_VIEW:
        return
    rb = _helper("refined_buyzone")
    st.markdown("#### 🧪 Refined buy zone (research)")
    if rb is None:
        st.caption("The refined buy-zone helper could not load (tools/refined_buyzone.py: "
                   f"{_helper_reason('refined_buyzone')}).")
        return
    history = None
    if isinstance(changes, dict):
        pc = changes.get("price")
        if isinstance(pc, dict) and pc.get("ok"):
            history = pc
    try:
        result = rb.evaluate(item_data, history=history,
                             fair_value_methods=fair_value_methods)
    except Exception as exc:
        _swallow("render_refined_buyzone_view", exc)
        st.caption(f"Refined buy-zone view unavailable right now ({type(exc).__name__}).")
        return

    st.caption("Research candidate only. It does not change the frozen status, score, rank, "
               "bucket, action or buy zone. Backtest and audit are still pending.")
    conf = _num(result.get("confidence"))
    required = _num(result.get("required_mos"))
    refined = _num(result.get("refined_safe"))
    old_safe = _num(result.get("old_safe"))
    label = str(result.get("display_label", "") or "").strip()
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Research label", label or "N/A")
    c2.metric("Confidence", f"{conf:.0f}" if np.isfinite(conf) else "N/A")
    c3.metric("Refined safe buy", _detail_value("Safe Buy / Stop", refined))
    c4.metric("Required margin of safety",
              f"{required * 100.0:.1f}%" if np.isfinite(required) else "N/A")

    frozen_status = str(item_data.get("Status", "") or "").strip() or "—"
    if np.isfinite(old_safe) and old_safe > 0 and np.isfinite(refined):
        change = (refined / old_safe - 1.0) * 100.0
        st.markdown(
            f"Frozen safe buy: **${old_safe:,.2f}**. Research safe buy: "
            f"**${refined:,.2f}** (**{change:+.1f}%**). Frozen status stays "
            f"**{frozen_status}**; this research label is not used in the score, rank, "
            "bucket, alerts or downloads."
        )
    else:
        st.caption("Frozen safe buy: N/A. This research label is not used in the score, "
                   "rank, bucket, alerts or downloads.")
    if result.get("guard_bound"):
        st.caption("Research safe buy capped at the frozen safe buy.")

    high = _num(result.get("highest_saved_close"))
    source = str(result.get("history_source") or "")
    if source == "saved daily" and np.isfinite(high):
        start = result.get("history_start") or "unknown"
        rows = int(result.get("history_rows") or 0)
        high_date = result.get("highest_saved_date") or "unknown"
        st.caption(f"Highest saved close: **${high:,.2f}** on **{high_date}** "
                   f"({rows:,} saved closes from {start}; source: saved daily).")
    elif source == "52W high proxy" and np.isfinite(high):
        st.caption(f"Highest saved close unavailable. Using 52W high **${high:,.2f}** "
                   "as a proxy (−5 confidence).")
    else:
        st.caption("Highest saved close unavailable.")

    if (label.startswith("Research: blocked") or label.startswith("Research: wait")
            or label.startswith("Research: data conflict")
            or label.startswith("Research: watch")):
        st.warning(label)
    elif label.startswith("Research: clean") or label.startswith("Research: low confidence"):
        st.info(label + " — research label only, not a buy signal.")

    failures = result.get("hard_failures") or []
    if failures:
        st.warning("Hard gates failed: " + "; ".join(str(x) for x in failures) + ".")
    else:
        st.caption("Hard gates: passed.")

    reasons = result.get("reasons") or []
    with st.expander("Why this research label", expanded=False):
        if reasons:
            rows = []
            for reason in reasons:
                effect = int(reason.get("effect", 0) or 0)
                effect_text = (f"+{effect} confidence" if effect > 0 else
                               (f"−{abs(effect)} confidence" if effect < 0 else "0 confidence"))
                rows.append({
                    "Check": reason.get("check", ""),
                    "Value": reason.get("value", ""),
                    "Effect": effect_text,
                    "Plain reading": reason.get("plain_reading", ""),
                })
            _html_table(pd.DataFrame(rows), cards=True)
        else:
            st.caption("No confidence adjustments matched.")
        if result.get("missing_fields"):
            st.caption("Missing confidence fields: "
                       + ", ".join(result["missing_fields"]) + ".")

    with st.expander("How this research label is calculated", expanded=False):
        st.markdown(
            "Start at confidence 100 and add every matched adjustment. "
            "The required margin of safety is the base margin plus "
            "`(100 - confidence) / 100 * 20%`, capped at 45%. "
            "The research safe buy is fair value times `(1 - required margin)`, "
            "then capped by the highest saved close when history is at least 10 years, "
            "the scan 52-week high, and never above the frozen safe buy.\n\n"
            "Confidence 70 or more is clean. Confidence 45 to 69 is low confidence. "
            "Below 45 is watch. A price above the refined safe buy is wait. "
            "A scan-to-history price gap above 5% is a price data conflict; a 52-week-high "
            "gap above 10% is a 52-week-high data conflict.\n\n"
            "The weights are judgment, not fitted. This is a single-snapshot research "
            "candidate, not a validated rule. See `reports/buyzone_research/recommended_formula.md`."
        )
        st.caption("This view never changes the frozen status, score, rank, bucket, action, "
                   "alerts, ledgers, downloads or buy zone.")


def render_dividend_view(item_data, changes: dict | None = None) -> None:
    """Dividend and total-return reading guide. It never changes the score."""
    st.markdown("#### 💵 Dividend and total return view")
    st.caption("Plain reading guide from the dividend lessons in the linked video. "
               "It does not change the score, rank, bucket or buy zone.")
    div = _num(item_data.get("Div Yield %"))
    payout = _num(item_data.get("Payout %"))
    sh_yield = _num(item_data.get("Shareholder Yield %"))
    fcf_ev = _num(item_data.get("FCF/EV %"))
    cash_conv = _num(item_data.get("Cash Conv %"))
    debt_eq = _num(item_data.get("Debt / Equity"))
    rev3 = _num(item_data.get("3Y Revenue Growth %"))
    eps_g = _num(item_data.get("EPS Growth %"))
    price = _num(item_data.get("Price"))
    fair = _num(item_data.get("Fair Value"))
    safe = _num(item_data.get("Safe Buy / Stop"))
    pays = np.isfinite(div) and div > 0
    pct12 = np.nan
    if isinstance(changes, dict):
        pc = changes.get("price") or {}
        if pc.get("ok"):
            for p in pc.get("periods", []):
                if int(p.get("months", 0)) == 12:
                    pct12 = _num(p.get("change_pct"))
                    break
    total_ret = (pct12 + div) if (np.isfinite(pct12) and np.isfinite(div)) else pct12
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Dividend yield", f"{div:.2f}%" if pays else "No dividend")
    c2.metric("Payout ratio", f"{payout:.1f}%" if (pays and np.isfinite(payout)) else "—")
    c3.metric("Shareholder yield", f"{sh_yield:.2f}%" if np.isfinite(sh_yield) else "—")
    c4.metric("12-month total return estimate" if pays else "12-month price return",
              f"{total_ret:+.1f}%" if np.isfinite(total_ret) else "—")
    if np.isfinite(total_ret):
        if pays:
            st.caption("Estimate = 12-month price change + current dividend yield. "
                       "It does not assume dividends are reinvested.")
        else:
            st.caption("This company pays no dividend, so the 12-month return is the price change.")
    if pays and div >= 5.0 and ((np.isfinite(pct12) and pct12 < 0)
                                or (np.isfinite(payout) and payout > 80)):
        st.warning("High yield warning: the dividend yield is 5% or more, and the price is "
                   "down over 12 months or the payout ratio is above 80%. A high yield can "
                   "be a warning sign, not a gift.")
    if pays and np.isfinite(payout) and payout > 100:
        st.warning("Payout ratio is over 100%: the dividend is more than earnings. "
                   "That is a red flag.")
    if pays and np.isfinite(fcf_ev) and np.isfinite(div) and fcf_ev < div:
        st.warning("Free cash flow yield is below the dividend yield. Check whether the "
                   "dividend is covered.")
    rows = []

    def add(check: str, value: str, reading: str) -> None:
        rows.append({"Check": check, "This stock": value, "Plain reading": reading})

    if not pays:
        add("Dividend", "No dividend", "The company keeps its cash or returns it through "
            "buybacks. The same total-return and safety checks still apply.")
    else:
        add("Dividend yield", f"{div:.2f}%", "A high yield can be a warning sign. Check "
            "payout and cash flow before you buy for income.")
    if pays and np.isfinite(payout):
        if payout < 50:
            reading = "Under 50%: comfortable room."
        elif payout <= 70:
            reading = "50-70%: acceptable for a stable business."
        elif payout <= 80:
            reading = "70-80%: watch it."
        elif payout <= 100:
            reading = "80-100%: nervous. Check whether earnings can grow the dividend."
        else:
            reading = "Over 100%: red flag. The dividend is more than earnings."
        add("Payout ratio", f"{payout:.1f}%", reading)
    elif pays:
        add("Payout ratio", "—", "Missing payout data. Check the dividend against free cash flow.")
    if np.isfinite(fcf_ev):
        if pays and np.isfinite(div):
            reading = ("Free cash flow yield covers the dividend." if fcf_ev >= div
                       else "Free cash flow yield is below the dividend yield. Check coverage.")
        else:
            reading = ("Free cash flow yield is positive." if fcf_ev > 0
                       else "Free cash flow yield is negative.")
        add("Free cash flow yield (FCF/EV)", f"{fcf_ev:.2f}%", reading)
    else:
        add("Free cash flow yield (FCF/EV)", "—", "Missing free cash flow data.")
    if np.isfinite(cash_conv):
        reading = ("Cash earnings are above accounting profit." if cash_conv >= 100
                   else ("Cash conversion is below 80%. Check quality of earnings."
                         if cash_conv < 80 else "Cash conversion is acceptable."))
        add("Cash conversion", f"{cash_conv:.0f}%", reading)
    if np.isfinite(debt_eq):
        reading = ("Low debt." if debt_eq < 0.5 else
                   ("Moderate debt." if debt_eq < 1.5 else "High debt. Check interest coverage."))
        add("Debt / equity", f"{debt_eq:.2f}", reading)
    if np.isfinite(rev3) or np.isfinite(eps_g):
        parts = []
        if np.isfinite(rev3):
            parts.append(f"revenue {rev3:+.1f}%")
        if np.isfinite(eps_g):
            parts.append(f"EPS {eps_g:+.1f}%")
        reading = ("Growing." if (np.isfinite(rev3) and rev3 > 0
                                  and np.isfinite(eps_g) and eps_g > 0)
                   else "Mixed or falling. Check whether the dividend can grow.")
        add("Business growth (3Y revenue, EPS)", ", ".join(parts), reading)
    if np.isfinite(price) and np.isfinite(fair) and fair > 0 and price > 0:
        gap = (fair / price - 1.0) * 100.0
        add("Price vs fair value", f"{gap:+.1f}%",
            "Price is below fair value." if gap > 0 else "Price is above fair value.")
    if np.isfinite(price) and np.isfinite(safe) and safe > 0 and price > 0:
        gap = (safe / price - 1.0) * 100.0
        add("Price vs safe buy", f"{gap:+.1f}%",
            "Price is at or below the safe buy price." if price <= safe
            else "Price is above the safe buy price.")
    _html_table(pd.DataFrame(rows), cards=True)
    with st.expander("Dividend lessons used in this view", expanded=False):
        st.markdown(
            "- Total return is price change plus dividends. A high yield alone is not the goal.\n"
            "- Payout ratio: under 50% is comfortable, 50-70% is acceptable, 70-80% needs "
            "watching, 80-100% is nervous, and over 100% is a red flag.\n"
            "- Dividend growth should track earnings growth. Check revenue and EPS growth.\n"
            "- A high yield can be a warning sign. Check free cash flow coverage and the "
            "balance sheet before buying for income.\n"
            "- Dividends are taxed when received in a taxable account. Price gains are taxed "
            "when you sell. Hold dividend stocks in tax-advantaged accounts when possible.\n"
            "- Reinvested dividends can compound, but this view does not assume reinvestment.\n"
            "- Valuation, diversification and patience still matter. A dividend does not "
            "replace the buy-zone and quality checks."
        )
    st.caption("Tax note: dividends are taxed when received in a taxable account. "
               "Price gains are taxed when you sell. Hold dividend stocks in tax-advantaged "
               "accounts when possible.")
    st.caption("Reinvestment: dividends reinvested can compound, but the estimate above "
               "does not assume reinvestment. This checklist is a reading guide, not a new score.")


def render_coverage_gaps(corp_scan: pd.DataFrame) -> None:
    """Which of the 16 tests have the most blanks in the saved whole-market scan."""
    if corp_scan is None or corp_scan.empty:
        return
    rows = []
    for t in TEST_NAMES:
        col = f"Test: {t}"
        if col not in corp_scan.columns:
            continue
        vals = pd.to_numeric(corp_scan[col], errors="coerce")
        scored = int(vals.notna().sum())
        blank = int(len(vals) - scored)
        rows.append({"Test": t, "Scored": scored, "Blank": blank,
                     "Blank %": round(blank / len(vals) * 100.0, 1) if len(vals) else np.nan})
    if not rows:
        return
    df = pd.DataFrame(rows).sort_values("Blank %", ascending=False)
    with st.expander("Coverage gaps — which tests have the most blanks", expanded=False):
        st.caption("Corporations in the saved whole-market scan. A blank is missing free "
                   "data or a test that does not apply, never a zero. Low Data names have "
                   "fewer than 9 scored tests (8 for financials) and get no score.")
        st.dataframe(df, width="stretch", hide_index=True)


def render_missing_names_note() -> None:
    """Plain words for the names that have no saved audit row."""
    path = Path(__file__).resolve().parent / "data" / "missing_names_classified.csv"
    if not path.exists():
        return
    try:
        d = pd.read_csv(path, dtype=str, keep_default_na=False)
    except Exception:
        return
    if d.empty or "category" not in d.columns:
        return
    counts = d["category"].value_counts()
    with st.expander("Why some names are missing", expanded=False):
        st.caption(f"The last saved classification covers {len(d)} missing names. They are "
                   "not all missing companies: some are another line for a company already "
                   "in the scan, and some are funds, warrants or thin issuers.")
        st.dataframe(pd.DataFrame([{"Category": k, "Tickers": int(v)}
                                   for k, v in counts.items()]),
                     width="stretch", hide_index=True)
        st.caption("A name with no audit stays missing and never gets a made-up score.")


def render_whole_stock_detail(row: pd.Series) -> None:
    """Everything the saved whole-market scan knows about one stock."""
    ticker = str(row.get("Ticker", "") or "")
    render_stock_headline(row, saved=True)
    render_status_note(row)
    render_valuation_note(row)
    changes = render_stock_changes(row, allow_network=False, key_prefix="whole")
    whole_tabs = st.tabs(["📊 Summary", "📑 Reports — last 3 years", "🗂️ All saved facts"])
    with whole_tabs[0]:
        render_refined_buyzone_view(row, changes=changes, saved=True)
        render_dividend_view(row, changes)
        render_why_score(row)
        render_watchlist_quick_add(ticker, row.get("Safe Buy / Stop"), key_prefix="whole_")
        render_fund_overlap(ticker, key_prefix="whole_")
    with whole_tabs[1]:
        render_report_archive(row, changes=changes, allow_network=False, key_prefix="whole_")
    with whole_tabs[2]:
        seen: set[str] = set()
        fact_groups = []
        for group_title, columns in DETAIL_GROUPS:
            facts = []
            for col in columns:
                if col in seen or col not in row.index:
                    continue
                seen.add(col)
                label, meaning = _field_label_meaning(col, row)
                facts.append({"Field": label, "Saved value": _detail_value(col, row.get(col)),
                              "Plain meaning": meaning})
            if facts:
                fact_groups.append((group_title, facts))
        n_fields = sum(len(f) for _, f in fact_groups)
        if fact_groups:
            with st.expander(f"All saved facts for this stock ({n_fields} fields)", expanded=False):
                for group_title, facts in fact_groups:
                    st.markdown(f"**{group_title}**")
                    _html_table(pd.DataFrame(facts), cards=True)
        others = []
        skip_internal = {"Test Breakdown", "Test Detail Breakdown", "_risk", "Quality Parts",
                         "Fair Value Methods", "Growth Inputs", "Forecaster Breakdown",
                         "Institutional Breakdown", "Quant Edge", "_ret_tail", "_fundamentals"}
        for col in row.index:
            if (col in seen or col in skip_internal or str(col).startswith("_")
                    or str(col).startswith("Test:") or str(col).startswith("Test Applicable:")):
                continue
            value = row.get(col)
            shown = _detail_value(str(col), value)
            if shown != "—":
                label, meaning = _field_label_meaning(str(col), row)
                others.append({"Field": label, "Saved value": shown, "Plain meaning": meaning})
        if others:
            with st.expander("All other saved fields for this stock", expanded=False):
                _html_table(pd.DataFrame(others), cards=True)
    st.caption(f"To run a fresh live audit for {ticker} with today's price and headlines, "
               f"paste **{ticker}** into the 🔍 Check one stock box near the top.")


def _markdown_table(path: Path) -> pd.DataFrame:
    """Read the first Markdown table in a report, or an empty frame."""
    try:
        lines = path.read_text().splitlines()
    except OSError:
        return pd.DataFrame()
    header = None
    rows = []
    for line in lines:
        s = line.strip()
        if not s.startswith("|"):
            if header is not None and rows:
                break
            continue
        cells = [c.strip() for c in s.strip("|").split("|")]
        if all(set(c) <= set("-: ") for c in cells):
            continue
        if header is None:
            header = cells
        else:
            rows.append(cells)
    if header is None or not rows:
        return pd.DataFrame()
    return pd.DataFrame(rows, columns=header)


def render_backtest_area() -> None:
    """Second main tool: test a rule on saved past years, with plain reading help."""
    with st.container(border=True):
        st.subheader("📊 Backtest Area — test a method on past years")
        st.caption("This is the second main tool. Use it to test a rule on saved past data "
                   "before you trust it on today's scan. A backtest describes the past. It "
                   "cannot promise what will happen next. The frozen tests here are the same "
                   "ones in reports/; nothing is refitted or made up.")
        bt_tabs = st.tabs(["🧪 Test my method", "📋 Preset methods", "📖 How to read a backtest"])
        with bt_tabs[0]:
            helper = _helper("method_ui")
            if helper is None:
                st.info("The method tester could not load (tools/method_ui.py: "
                        f"{_helper_reason('method_ui')}).")
            else:
                today = st.session_state.get("scan_df")
                if not isinstance(today, pd.DataFrame) or today.empty:
                    today = pd.DataFrame()
                helper.render_method_lab(today)
        with bt_tabs[1]:
            presets = _markdown_table(Path(__file__).resolve().parent / "reports" / "preset_methods.md")
            if presets.empty:
                st.caption("The preset report could not be read.")
            else:
                st.caption(f"{len(presets)} preset methods fixed in advance, tested year by year over saved data. "
                           "Points show how much the method beat the average member after costs. "
                           f"p after {len(presets)} tests above 0.05 means the result could still be luck. "
                           "A higher t is stronger evidence; above 2 is usually called strong.")
                _html_table(presets, cards=True)
            with st.expander("Read the full whole record and its checks", expanded=False):
                try:
                    st.markdown((Path(__file__).resolve().parent / "reports" / "record.md").read_text())
                except OSError as exc:
                    _swallow("render_backtest_record", exc)
                    st.caption("The record report could not be read right now.")
        with bt_tabs[2]:
            st.caption("A backtest repeats one rule on past years and compares it with the "
                       "average stock in the same list. Start with the method tab, then read "
                       "these words:")
            _html_table(pd.DataFrame([
                {"Word": "Points a year", "What it means": "The average yearly return gap after costs: method minus the average member."},
                {"Word": "All years together", "What it means": "The same gap compounded across all years. It is not the sum of single years."},
                {"Word": "Years beaten", "What it means": "How many single years the method beat the average member."},
                {"Word": "t value", "What it means": "Signal compared with noise. A bigger number is stronger; under 2 is usually weak."},
                {"Word": "p value", "What it means": "The chance of seeing this result if the method had no edge. Under 0.05 is usually called significant."},
                {"Word": "Turnover", "What it means": "The share of the basket replaced each year, in percent. More turnover means more trading cost."},
                {"Word": "Frozen mix", "What it means": "One method fixed before the forward record started. Changing the method after seeing results does not prove an edge."},
                {"Word": "Survivorship bias", "What it means": "Old lists often leave out companies that failed or were bought out, which can make past returns look too good."},
            ]))
            st.caption("The detailed price-history backtest with a 7-check quality score is in "
                       "the 🔬 Backtest section below. It downloads prices and needs a few "
                       "minutes; this area uses the saved panel and shows its answer at once.")


def render_whole_market_scan(bare: bool = False) -> None:
    """The deep 16-test scan over every name in the wide list, from its saved file.

    bare=True draws it inside a tab of the combined market section (no second
    border and no second heading). The default keeps the old standalone look.
    """
    box = st.container(border=False) if bare else st.container(border=True)
    with box:
        if not bare:
            st.subheader("🌐 Whole-market results (every name, same 16 tests)")
        scan = whole_market_scan_frame()
        # Only read the saved status when its file is there: a cached copy must not
        # speak for a scan file that is gone.
        status = whole_market_status() if WHOLE_STATUS_PATH.exists() else {}
        wide = wide_screen_frame()
        n_wide = int(status.get("universe") or (len(wide) if wide is not None else 0))
        if scan is None:
            st.caption("No whole-market deep scan is saved yet.")
            if status and status.get("audited"):
                st.caption(f"The last merge saved {status.get('audited', 0):,} names of "
                           f"{status.get('universe', n_wide):,} at "
                           f"{status.get('built_utc', 'an unknown time')}. A new run replaces it "
                           "when it finishes.")
            st.markdown("**How to start it.** The deep audit reads each company's own SEC "
                        "filing and its quote, so the full list takes hours. The GitHub job "
                        "**Whole Market Deep Scan** runs it in 12 slices and saves the result "
                        "to `data/whole_market_scan.csv.gz`. Open the repo on GitHub → "
                        "Actions → **Whole Market Deep Scan** → **Run workflow** to start it "
                        "now. The monthly run starts on the first Saturday. A name with no "
                        "audit stays missing; it never gets a made-up score.")
            return
        audited = len(scan)
        missing = max(n_wide - audited, 0) if n_wide else int(status.get("missing", 0) or 0)
        when = str(status.get("built_utc") or "")
        if not when and "saved_utc" in scan.columns and scan["saved_utc"].notna().any():
            when = str(scan["saved_utc"].dropna().iloc[0])
        if not when:
            try:
                when = datetime.datetime.fromtimestamp(
                    WHOLE_SCAN_PATH.stat().st_mtime,
                    datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            except OSError as exc:
                _swallow("whole_market_read", exc)
        st.caption("Start here. The first tab lists eligible corporations that passed 2 or more "
                   "of the 16 tests, shows which tests they passed, and puts their buy-zone status "
                   "in one column. Pick any corporation in the detail box to see all saved numbers "
                   "and why each test passed or failed.")
        st.caption(f"{audited:,} names audited of {n_wide:,} in the wide list. Saved "
                   f"{when or 'date unknown'}. The same 16 tests and the same investor rules as "
                   "the index scan, run on the wider list. The test tables use corporations with "
                   "enough data; partnerships are on their own tab. A blank cell is a gap in the "
                   "free data or a test that does not apply, not a zero. This is a ranking of "
                   "today's free-data list: the tested evidence comes from the S&P 500 and "
                   "mid-cap lists (see 🏛️ Track record & proof).")
        corp_scan, part_scan = split_scan_entities(scan)
        corp_enough = enough_corporation_data(corp_scan)
        score = (pd.to_numeric(corp_enough["Composite Score"], errors="coerce")
                 if "Composite Score" in corp_enough.columns
                 else pd.Series(dtype=float))
        st_txt = (corp_enough["Status"].fillna("").astype(str)
                  if "Status" in corp_enough.columns else pd.Series(dtype=str))
        test_cols_now = [f"Test: {t}" for t in TEST_NAMES if f"Test: {t}" in corp_enough.columns]
        if test_cols_now and not corp_enough.empty:
            pass_counts = (corp_enough[test_cols_now].apply(pd.to_numeric, errors="coerce")
                           .ge(1).sum(axis=1))
            n_pass2 = int((pass_counts >= 2).sum())
        else:
            n_pass2 = 0
        k1, k2, k3, k4 = st.columns(4)
        k1.metric("Stocks checked", f"{audited:,}",
                  help="Names with a saved audit in the whole-market file.")
        k2.metric("Passed 2+ tests", f"{n_pass2:,}",
                  help="Eligible corporations that earned points on at least 2 of the 16 tests.")
        k3.metric("In buy zone",
                  f"{int(st_txt.str.strip().str.upper().eq('IN BUY ZONE').sum()):,}",
                  help="Eligible corporations with the exact status IN BUY ZONE.")
        k4.metric("Median score", f"{score.median():.1f}" if score.notna().any() else "N/A",
                  help="The middle Composite Score. Half the stocks score higher and half lower.")
        st.caption(f"Passed 2+ tests, buy zone, and median score use the {len(corp_enough):,} "
                   "eligible corporations with enough data (at least 9 scored tests; 8 for "
                   "financials). Partnerships are kept out and shown on their own tab.")
        if len(part_scan):
            st.caption(f"{len(part_scan):,} partnerships are flagged and kept out of the "
                       "corporate tables. They are on the Partnerships tab.")
        if missing > 0:
            st.caption(f"{missing:,} names in the wide list have no saved audit yet. The next "
                       "run fills them. A failed name is never given a score.")
            render_missing_names_note()
        render_coverage_gaps(corp_scan)
        st.caption("For a fresh audit of one name — live price, fair value, filed numbers, "
                   "investor buy and sell zones, and headlines — paste its symbol into the "
                   "**🔍 Check one stock** box near the top.")
        top_n = int(st.number_input("How many names to show in each list (minimum 3)", min_value=3,
                                    max_value=100, value=25, step=1, key="wm_top_n"))
        page = whole_market_leaders(top_n)
        pcount = int((page.get("partnerships") or {}).get("count", 0) or 0)
        wm_tabs = st.tabs(["⭐ Passed 2+ tests",
                           f"🧪 {len(TEST_NAMES)} score tests",
                           f"🏅 {len(LEADER_TESTS)} leader tests",
                           f"📚 {len(page['methods'])} investor methods",
                           f"🤝 Partnerships ({pcount})"])
        with wm_tabs[0]:
            st.caption("Corporate names with enough data (at least 9 scored tests; 8 for "
                       "financials) that passed at least 2 of the 16 score tests. A test counts "
                       "as passed when the audit gave it part or full points (1 or 2). 'Buy Zone' "
                       "is YES only when the guarded status is exactly IN BUY ZONE. Sorted by "
                       "tests passed, then by composite score.")
            _render_test_meanings()
            multi = page.get("multi") or {}
            mrows = multi.get("rows")
            mcount = int(multi.get("count", 0) or 0)
            bcount = int(multi.get("buy_zone_count", 0) or 0)
            if mrows is None or mrows.empty:
                st.caption("No name in the saved scan passed 2 or more tests yet.")
            else:
                view = st.radio(
                    "Which names to show",
                    [f"In buy zone only ({bcount})",
                     f"All eligible corporations that passed 2+ tests ({mcount:,})"],
                    horizontal=True, key="wm_multi_view", label_visibility="collapsed")
                only_buy = str(view).startswith("In buy")
                shown = (mrows[mrows["Buy Zone"].astype(str).eq("YES")]
                         if only_buy and "Buy Zone" in mrows.columns else mrows)
                if only_buy:
                    st.caption(f"Eligible corporations in both lists: passed 2+ tests and in the buy "
                               f"zone ({bcount:,}). A buy zone is not a promise of profit.")
                else:
                    st.caption(f"All {mcount:,} eligible corporations that passed 2+ tests. Showing "
                               "the top names by tests passed and score; download the CSV for the full list.")
                if shown.empty:
                    st.caption("No name matches this view yet.")
                else:
                    limit = len(shown) if only_buy else min(top_n, len(shown))
                    table_rows = _add_safe_buy_columns(shown.head(limit))
                    cols = [c for c in ("Ticker", "Tests passed (of 16)", "Which tests",
                                        "Tests scored (of 16)", "Composite Score", "Price",
                                        "Safe Buy / Stop", "Refined safe buy", "Safe buy check",
                                        "Strict safe buy", "Strict check",
                                        "Buy Zone", "Status", "Test Record",
                                        "Sector", "Company") if c in table_rows.columns]
                    st.dataframe(table_rows[cols], width="stretch", hide_index=True,
                                 column_config={
                                     "Ticker": st.column_config.TextColumn("Ticker", width=70),
                                     "Tests passed (of 16)": st.column_config.NumberColumn("Passed /16", format="%.0f", width=70, help="How many of the 16 tests earned part or full points."),
                                     "Which tests": st.column_config.TextColumn("Which tests", width="large", help="The 16 score tests that earned part or full points."),
                                     "Tests scored (of 16)": st.column_config.NumberColumn("Scored /16", format="%.0f", width=70, help="Tests with enough data to score."),
                                     "Composite Score": st.column_config.NumberColumn("Score", format="%.1f", width=70, help="Weighted total of the 16 tests, 0-100."),
                                     "Price": st.column_config.NumberColumn(format="$%.2f", width=70, help="Latest saved share price."),
                                     "Safe Buy / Stop": st.column_config.NumberColumn("Safe buy", format="$%.2f", width=75, help="Frozen reference buy price: fair value times a safety margin. It is one condition, not a buy signal by itself."),
                                     "Refined safe buy": st.column_config.NumberColumn("Refined buy", format="$%.2f", width=80, help="Research safe buy: a bigger margin of safety when evidence is weaker, capped by saved history high and the 52-week high, and never above the frozen safe buy. It does not change the frozen status."),
                                     "Safe buy check": st.column_config.TextColumn("Buy check", width=135, help="Research check on the refined safe buy. Clean means price at or below it with good confidence. Wait means price is above it. It is not a buy signal."),
                                     "Strict safe buy": st.column_config.NumberColumn("Strict buy", format="$%.2f", width=80, help="Research strict limit: the lower of the frozen safe buy, 85% of the 52-week high, and the analyst target with the frozen margin of safety. Blank unless price is at or below the limit and trend, value and profit checks pass. Not a proven rule."),
                                     "Strict check": st.column_config.TextColumn("Strict check", width=150, help="Research strict check that can say NO SAFE BUY or WAIT. PASS (research) needs price at or below the strict limit, price above the 200-day average, positive 12-1 momentum, P/E at or below 12.5, and positive ROE. It does not change the frozen status, ranks or alerts."),
                                     "Buy Zone": st.column_config.TextColumn("Buy zone", width=70, help="YES means the guarded status is exactly IN BUY ZONE."),
                                     "Status": st.column_config.TextColumn("Status", width=240, help="The full guarded status. IN BUY ZONE needs the Core Quality bucket, a price at or below the safe buy price, and the quality guard. Names scored directly by the tests also met the dip or growth trigger."),
                                     "Test Record": st.column_config.TextColumn("Test record", width=95),
                                     "Sector": st.column_config.TextColumn("Sector", width=130),
                                     "Company": st.column_config.TextColumn("Company", width=220)})
                    st.markdown("<div class='sg-hint'>Swipe the table sideways to see more columns.</div>",
                                unsafe_allow_html=True)
                    if only_buy:
                        st.caption(f"Showing all {len(shown):,} eligible corporations in the buy zone that passed 2+ tests.")
                    else:
                        st.caption(f"Showing the top {limit:,} of {len(shown):,} eligible corporations. Use the "
                                   "number box above to change the list size, or download all rows.")
                    st.caption("Refined buy and Buy check are research guidance on the safe buy price. "
                               "They never change the frozen Safe buy, Status, ranks or alerts.")
                    download_cols = [c for c in cols if c in shown.columns]
                    st.download_button("📥 Download this list (CSV)",
                                       _download_csv(shown[download_cols]),
                                       "whole_market_passed_tests.csv", "text/csv",
                                       key="wm_multi_csv")

            if corp_scan is not None and not corp_scan.empty:
                st.markdown("#### 🔎 View one stock in detail")
                st.caption("Pick any corporation from the saved whole-market scan to see every saved "
                           "number, its buy-zone status, and why each of the 16 tests passed or failed.")
                pool = corp_scan.copy()
                pool["_bz"] = (pool["Status"].astype(str).str.strip().str.upper().eq("IN BUY ZONE")
                               if "Status" in pool.columns
                               else pd.Series(False, index=pool.index))
                pool["_sc"] = pd.to_numeric(pool.get("Composite Score"), errors="coerce")
                pool["_tk"] = (pool["Ticker"].astype(str) if "Ticker" in pool.columns
                               else pd.Series("", index=pool.index))
                pool = pool.sort_values(["_bz", "_sc"], ascending=[False, False],
                                        na_position="last").reset_index(drop=True)
                detail_opts = [
                    f"{r['_tk']} — {r.get('Company', '') or ''} ({r.get('Status', '') or ''})"
                    for _, r in pool.iterrows()
                ]
                if detail_opts:
                    picked = st.selectbox("Pick a stock to inspect", detail_opts,
                                          key="wm_stock_detail", label_visibility="collapsed")
                    if picked in detail_opts:
                        render_whole_stock_detail(pool.iloc[detail_opts.index(picked)])

            st.markdown("#### Names in more than one top list")
            st.caption("Counts the top lists of the leader tests and the numeric investor "
                       "methods at the list size above. It counts list appearances; it is not "
                       "a separate score.")
            overlap = page.get("overlap") or {}
            orows = overlap.get("rows")
            ocount = int(overlap.get("count", 0) or 0)
            if orows is None or orows.empty:
                st.caption("No name is in 2 or more top lists at this list size.")
            else:
                ocols = [c for c in ("Ticker", "Company", "Lists", "Which lists", "Price",
                                     "Composite Score", "Status") if c in orows.columns]
                st.dataframe(orows.head(top_n)[ocols], width="stretch", hide_index=True,
                             column_config={
                                 "Price": st.column_config.NumberColumn(format="$%.2f"),
                                 "Composite Score": st.column_config.NumberColumn(format="%.1f")})
                st.markdown("<div class='sg-hint'>Swipe the table sideways to see more columns.</div>",
                            unsafe_allow_html=True)
                st.caption(f"{ocount:,} names appear in 2 or more top lists. Showing the first "
                           f"{min(top_n, len(orows))}. '…' after the list names means more "
                           "lists than fit.")
        with wm_tabs[1]:
            st.caption("Each of the 16 tests ranked inside this whole-market scan, corporations with "
                       "enough data only. Only names "
                       "that earned part or all of the test are listed; the count in each title "
                       "is how many names passed it. `Test Record` is the full 16-test line from "
                       "the audit.")
            for block in page["tests"]:
                rows = block["rows"]
                n_show = min(top_n, len(rows))
                with st.expander(f"🧪 {block['name']} — top {n_show} of {block['passed']:,} that passed",
                                 expanded=False):
                    if rows.empty:
                        st.caption("No name passed this test in the saved whole-market scan.")
                    else:
                        cols = [c for c in ("Test Rank", "Ticker", "Company", "Price",
                                            "Composite Score", "Test Rating", "Status",
                                            "Safe Buy / Stop", "Next Earnings", "Test Record")
                                if c in rows.columns]
                        st.dataframe(rows.head(top_n)[cols], width="stretch", hide_index=True,
                                     column_config={
                                         "Composite Score": st.column_config.NumberColumn(format="%.1f"),
                                         "Price": st.column_config.NumberColumn(format="$%.2f"),
                                         "Safe Buy / Stop": st.column_config.NumberColumn(format="$%.2f")})
                        _swipe_hint()
                        st.caption(f"{block['passed']:,} names passed at least part of this test; "
                                   f"{block['scored']:,} names had the numbers needed to score it.")
        with wm_tabs[2]:
            st.caption("The tests from the 🏅 Test leaders tab, each ranked inside this "
                       "whole-market scan, corporations with enough data only. The proof line is the measured result from our two "
                       "test lists; it does not change with today's names.")
            for block in page["leaders"]:
                rows = block.get("rows")
                n_show = min(top_n, 0 if rows is None else len(rows))
                with st.expander(f"🏅 {block['name']}" + (f" — top {n_show}" if n_show else " — none yet"),
                                 expanded=False):
                    st.caption(_plain_test_line(block))
                    if block.get("proof"):
                        st.caption(f"**How we tested it:** {block['proof']}")
                    if rows is not None and not rows.empty:
                        cfg = {"Price": st.column_config.NumberColumn(format="$%.2f"),
                               "Score": st.column_config.NumberColumn(format="%.0f")}
                        if "Safe Buy / Stop" in rows.columns:
                            cfg["Safe Buy / Stop"] = st.column_config.NumberColumn(format="$%.2f")
                        st.dataframe(rows.head(top_n), width="stretch", hide_index=True,
                                     column_config=cfg)
                        _swipe_hint()
                    else:
                        st.caption("Not enough names in the saved scan hold the numbers this "
                                   "test needs.")
            if len(page["leaders"]) < len(LEADER_TESTS):
                shown = {b["name"] for b in page["leaders"]}
                hidden = [spec["name"] for spec in LEADER_TESTS if spec["name"] not in shown]
                st.caption("Not shown from this scan: " + ", ".join(hidden) +
                           ". Each needs at least 8 names with its numbers.")
        with wm_tabs[3]:
            st.caption("The investor methods run on the whole-market scan, corporations with "
                       "enough data only. The list is the method's own order. Pass means every check the method can test passed; "
                       "a missing number fails its check and is never filled in.")
            for block in page["methods"]:
                rows = block["rows"]
                n_show = min(top_n, len(rows))
                label = (f"📚 {block['name']} — no numeric screen" if block["note"] else
                         f"📚 {block['name']}" + (f" — top {n_show}" if n_show else " — none"))
                with st.expander(label, expanded=False):
                    if block["note"]:
                        st.caption(block["note"])
                    elif rows.empty:
                        st.caption("No saved name holds the numbers this screen needs.")
                    else:
                        st.caption(f"{block['pass']:,} of {block['scored']:,} scored names pass. "
                                   f"Showing the first {n_show} in the method's own order.")
                        st.dataframe(rows.head(top_n), width="stretch", hide_index=True)
                        st.markdown("<div class='sg-hint'>Swipe the table sideways to see more columns.</div>",
                                    unsafe_allow_html=True)
        with wm_tabs[4]:
            st.caption("Partnerships (MLPs, LPs and LLCs taxed as partnerships). They are scored "
                       "only on the tests that apply to them: Momentum, Margin Stab, Low SBC and "
                       "ROIC Spread. The other 12 tests are marked not applicable and blank. They "
                       "are not in the corporate winners, leader tests or investor methods, and "
                       "no buy zone is shown.")
            part = page.get("partnerships") or {}
            prows = part.get("rows")
            ptotal = int(part.get("count", 0) or 0)
            if prows is None or prows.empty:
                st.caption("No partnership is flagged in the saved scan yet.")
            else:
                pcols = [c for c in ("Ticker", "Company", "Sector", "Price",
                                     "Tests passed", "Tests scored", "Applicable tests",
                                     "Which tests", "Entity Type")
                         if c in prows.columns]
                st.dataframe(prows.head(top_n)[pcols], width="stretch", hide_index=True,
                             column_config={
                                 "Price": st.column_config.NumberColumn(format="$%.2f")})
                _swipe_hint()
                st.caption(f"{ptotal:,} partnership names flagged. Showing the first "
                           f"{min(top_n, len(prows))}. The counts use the four tests that apply "
                           "to partnerships; the other 12 are blank.")


def render_market_section() -> None:
    """One container, two tabs: the whole-market deep scan and the wide table."""
    with st.container(border=True):
        st.subheader("🌐 Search the whole market")
        wide_now = wide_screen_frame()
        n_names = int(len(wide_now)) if wide_now is not None else 0
        scope = (f"every ticker in the free-data list ({n_names:,} names)"
                 if n_names else "every ticker in the free-data list")
        st.caption(f"Use this search to see {scope}, not only the S&P 500 list. The first tab "
                   "lists eligible corporations that passed 2+ tests, which tests they passed, "
                   "and whether they are in the buy zone. Pick one corporation there to see all "
                   "saved facts and test results. A blank cell is missing free data, not a zero. "
                   "Scores rank today's free-data list; the tested evidence comes from the S&P 500 "
                   "and mid-cap test lists.")
        mkt_tab_whole, mkt_tab_wide = st.tabs(["🌐 Results: tests & buy zone",
                                                "🧮 All names: prices & ratios"])
        with mkt_tab_whole:
            render_whole_market_scan(bare=True)
        with mkt_tab_wide:
            render_wide_screen(bare=True)# ==============================================================================
# 5. NOTIFICATION ENGINE (NTFY PUSH + GMAIL EMAIL + EXCEL ATTACHMENT)
# ==============================================================================
def dispatch_alerts(
    subject: str,
    body_text: str,
    short_sms: str,
    ntfy_topic: str,
    recipient_email: str,
    phone_digits: str,
    carrier_domain: str,
    sender_email: str,
    sender_app_pw: str,
    excel_bytes: bytes | None = None,
    excel_filename: str = "Institutional_Scan.xlsx",
) -> list[str]:
    logs = []

    if ntfy_topic.strip():
        clean_topic = re.sub(r"[^a-zA-Z0-9_-]", "", ntfy_topic.strip())
        try:
            r = requests.post(
                f"https://ntfy.sh/{clean_topic}",
                data=short_sms.encode("utf-8"),
                headers={"Title": subject[:60], "Priority": "high", "Tags": "chart_with_upwards_trend"},
                timeout=10,
            )
            if r.status_code == 200:
                logs.append(f"Phone push sent to ntfy topic '{clean_topic}'.")
            else:
                logs.append(f"ntfy returned status {r.status_code}.")
        except Exception as e:
            logs.append(f"ntfy error: {e}")

    clean_pw = sender_app_pw.replace(" ", "").strip()
    clean_sender = sender_email.strip()
    clean_recip = recipient_email.strip()
    clean_phone = re.sub(r"\D", "", phone_digits)
    sms_addr = f"{clean_phone}@{carrier_domain}" if (len(clean_phone) == 10 and carrier_domain) else ""

    if (clean_recip or sms_addr) and clean_sender and clean_pw:
        try:
            with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=20) as server:
                server.login(clean_sender, clean_pw)
                if clean_recip:
                    msg = MIMEMultipart()
                    msg["From"] = clean_sender
                    msg["To"] = clean_recip
                    msg["Subject"] = subject
                    msg.attach(MIMEText(body_text, "plain"))
                    if excel_bytes:
                        part = MIMEApplication(excel_bytes, Name=excel_filename)
                        part["Content-Disposition"] = f'attachment; filename="{excel_filename}"'
                        msg.attach(part)
                    server.sendmail(clean_sender, clean_recip, msg.as_string())
                    logs.append(f"Email sent to {clean_recip}.")
                if sms_addr:
                    sms_msg = MIMEText(short_sms[:155])
                    sms_msg["From"] = clean_sender
                    sms_msg["To"] = sms_addr
                    sms_msg["Subject"] = (subject[:60] or "Stock Alert")
                    server.sendmail(clean_sender, sms_addr, sms_msg.as_string())
                    logs.append(f"SMS text sent to {sms_addr}.")
        except Exception as e:
            logs.append(f"Gmail/SMS error: {e}")
    elif (clean_recip or sms_addr) and not (clean_sender and clean_pw):
        logs.append("Email/SMS skipped: enter Sender Gmail and 16-letter App Password to enable email/SMS.")

    if not logs:
        logs.append("No alert channel configured yet.")
    return logs

# ==============================================================================
# 6. PORTFOLIO, INDUSTRY, TEST LEADERS & EXCEL EXPORT HELPERS
# ==============================================================================
def build_top10_portfolio(df: pd.DataFrame, budget: float) -> pd.DataFrame:
    # A model portfolio only holds a name that passed every buy guard. It must
    # not allocate cash to Low Data, weak quality, failed gates, a missing price,
    # or a name still waiting for a dip, even when fewer than ten names qualify.
    work = df.copy()
    required = ("Status", "Action", "Quality Score", "Quality Gate",
                "Composite Score", "Price")
    if any(c not in work.columns for c in required):
        return pd.DataFrame()
    status = work["Status"].fillna("").astype(str).str.strip().str.upper()
    work = work[status.eq("IN BUY ZONE")]
    action = work["Action"].fillna("").astype(str).str.strip()
    work = work[action.eq("Hold / Accumulate")]
    q = pd.to_numeric(work["Quality Score"], errors="coerce")
    work = work[q.notna() & q.ge(50)]
    gate = work["Quality Gate"].fillna("").astype(str).str.strip().str.upper()
    work = work[gate.eq("PASS")]
    work = work[pd.to_numeric(work["Composite Score"], errors="coerce").notna()]
    px = pd.to_numeric(work["Price"], errors="coerce")
    work = work[px.notna() & px.gt(0)]
    if work.empty:
        return pd.DataFrame()
    if "Composite Score" in work.columns:
        work = work.sort_values("Composite Score", ascending=False)
    # A saved frame can miss a display column. Do not crash the portfolio
    # builder just because Bucket, Industry or Sector is absent.
    for col in ("Bucket", "Industry", "Sector"):
        if col not in work.columns:
            work[col] = ""
    core_pool = work[work["Bucket"] == "Core Quality"].drop_duplicates(subset=["Industry"], keep="first")
    selected = core_pool.head(10).copy()

    if len(selected) < 10:
        used_industries = set(selected["Industry"].tolist())
        used_tickers = set(selected["Ticker"].tolist())
        tac_pool = work[
            (~work["Ticker"].isin(used_tickers)) & (~work["Industry"].isin(used_industries))
        ].drop_duplicates(subset=["Industry"], keep="first")
        needed = 10 - len(selected)
        selected = pd.concat([selected, tac_pool.head(needed)], ignore_index=True)

    if selected.empty:
        return pd.DataFrame()

    # A frame read back from the archive can miss a display column. Use the
    # neutral volatility instead of stopping the portfolio build.
    vol = (pd.to_numeric(selected["3Y Vol %"], errors="coerce").fillna(30.0).clip(lower=12.0)
           if "3Y Vol %" in selected.columns else pd.Series(30.0, index=selected.index))
    score_s = (pd.to_numeric(selected["Composite Score"], errors="coerce").fillna(0)
               if "Composite Score" in selected.columns
               else pd.Series(0.0, index=selected.index))
    selected["Raw_W"] = score_s / vol
    total_w = selected["Raw_W"].sum()
    selected["Weight"] = (selected["Raw_W"] / total_w) if total_w > 0 else (1.0 / len(selected))

    for _ in range(5):
        sec_sum = selected.groupby("Sector")["Weight"].transform("sum")
        if (sec_sum <= 0.25 + 1e-4).all():
            break
        for sec, grp in selected.groupby("Sector"):
            if grp["Weight"].sum() > 0.25:
                selected.loc[selected["Sector"] == sec, "Weight"] *= (0.25 / grp["Weight"].sum())
        deficit = 1.0 - selected["Weight"].sum()
        uncapped = selected.groupby("Sector")["Weight"].transform("sum") < 0.2499
        if uncapped.any() and deficit > 0:
            selected.loc[uncapped, "Weight"] += deficit * (selected.loc[uncapped, "Weight"] / selected.loc[uncapped, "Weight"].sum())

    # When the 25% sector cap cannot be met (fewer than 4 sectors in the pool)
    # the loop above gives up with part of the budget unallocated. Scale the
    # weights back to 100% so the table does not hide half the money.
    weight_sum = selected["Weight"].sum()
    if 0 < weight_sum < 1.0 - 1e-6:
        selected["Weight"] = selected["Weight"] / weight_sum
    # Rounding each weight on its own can make the printed column add to 100.1.
    # Put the rounding gap on the largest holding, so the column reads 100.0.
    w_pct = (selected["Weight"] * 100).round(1)
    gap = round(100.0 - float(w_pct.sum()), 1)
    if abs(gap) >= 0.1 and not w_pct.empty:
        big = w_pct.idxmax()
        w_pct.loc[big] = round(float(w_pct.loc[big]) + gap, 1)
    selected["Weight %"] = w_pct
    selected["Alloc ($)"] = (selected["Weight"] * budget).round(2)
    # A price of zero or below cannot buy a share. Dividing by it would print a
    # negative or infinite share count, so the count stays blank instead.
    price_now = pd.to_numeric(selected["Price"], errors="coerce")
    selected["Shares"] = (selected["Alloc ($)"] / price_now.where(price_now > 0)).round(4)
    # Keep every column that exists, so a saved frame with fewer columns still
    # builds a table instead of raising a KeyError.
    wanted = [
        "Ticker",
        "CIK",
        "Shares Out",
        "Composite Score",
        "Evidence Coverage %",
        "Price",
        "Safe Buy / Stop",
        "Status",
        "Action",
        "Sell Reason",
        "Forecaster",
        "Test Record",
        "Bucket",
        "Alloc ($)",
        "Weight %",
        "Shares",
        "Industry",
        "Company",
        "Sector",
        "Rank",
        "EV / EBIT",
        "ROIIC %",
        "12-1M Mom %",
        "Accounting",
        "52W High",
        "52W Low",
        "200-DMA",
        "200 Trend",
        "10-Q Inflection",
        "8-K Red Flags",
        "13F Overlap",
        "Short % Float",
        "Next Earnings",
        "Currency Note",
        "10-K URL",
        "DEF 14A URL",
        "Quant Edge",
        "Test Breakdown",
        "Test Detail Breakdown",
        "Forecaster Breakdown",
        "Institutional Breakdown",
        "Data Quality / Missing Inputs",
        "_ret_tail",
    ]
    return selected[[c for c in wanted if c in selected.columns]]

def live_sector_pe_table(df: pd.DataFrame) -> dict:
    """Median P/E per sector from this scan. A sector with too few names keeps the table."""
    out = {}
    if df is None or df.empty or "Sector" not in df.columns or "P/E" not in df.columns:
        return out
    for sector, grp in df.groupby("Sector"):
        pe = pd.to_numeric(grp["P/E"], errors="coerce")
        pe = pe[pe > 0].dropna()
        if len(pe) >= MIN_SECTOR_PE_NAMES:
            out[str(sector)] = round(float(pe.median()), 2)
    return out


def reprice_row_values(row, sector_pe) -> dict:
    """The fields that change when one row is re-priced with a sector median P/E."""
    get = getattr(row, "get", None)
    fund = get("_fundamentals") if callable(get) else None
    risk = get("_risk") if callable(get) else None
    if not isinstance(fund, dict) or not isinstance(risk, dict):
        return {}
    try:
        s = score_stock(Fundamentals(**fund), sector_pe=sector_pe)
    except Exception as exc:
        _swallow('reprice_row_values', exc)
        return {}
    rf_val = _num(risk.get("rf_pct"))
    if not np.isfinite(rf_val):
        # Unknown stays NaN so sell_discipline fails closed, not a zero yield.
        rf_val = _num(current_rf_pct())
    act, why = sell_discipline({
        "Price": get("Price"), "Fair Value": s.fair_value,
        "EV / EBIT": get("EV / EBIT"), "FCF/EV %": get("FCF/EV %"),
        "Status": s.status, "Accounting": get("Accounting"),
        "Gates": get("Gates", ""),
        "_risk": {**risk, "rf_pct": rf_val},
    })
    return {"Fair Value": s.fair_value, "Safe Buy / Stop": s.safe_buy,
            "Fair Value Gap %": s.fair_gap_pct, "Buy Zone Gap %": s.diff_pct,
            "Status": s.status, "Valuation Model": s.val_model,
            "Fair Value Methods": s.fair_value_methods,
            "Growth Inputs": s.fair_value_growth,
            "Action": act, "Sell Reason": why}


def apply_live_sector_pe(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Re-price every row with the live sector P/E of this scan.

    The audit is cached per ticker and cannot see its peers. This second pass reads
    the saved inputs (`_fundamentals`), recomputes the valuation with the sector
    median, and rebuilds every field that comes from it.
    """
    table = live_sector_pe_table(df)
    if not table or "_fundamentals" not in df.columns:
        return df, table
    out = df.copy()
    changed = 0
    for i, row in out.iterrows():
        fund = row.get("_fundamentals")
        if not isinstance(fund, dict):
            continue
        # Rows cached before the risk flags existed keep their own sell action.
        risk = row.get("_risk")
        if not isinstance(risk, dict):
            continue
        sector = str(row.get("Sector") or fund.get("sector") or "")
        if sector not in table:
            continue
        upd = reprice_row_values(row, table[sector])
        if not upd:
            continue
        for key, val in upd.items():
            out.at[i, key] = val
        changed += 1
    return out, table


def compute_portfolio_diversity(top10_df: pd.DataFrame) -> dict:
    if top10_df is None or top10_df.empty:
        return {"rating": "Concentrated", "summary": "No portfolio holdings selected.", "avg_corr": None}
    # A saved scan from before the weight column, or one read back from the
    # archive, has no "Weight %". Treat the names as equal then, instead of
    # stopping the page with a KeyError. A scan with no Sector column cannot be
    # rated for spread, so it says so rather than inventing a rating.
    n_rows = len(top10_df)
    raw_sec = (top10_df["Sector"] if "Sector" in top10_df.columns
               else pd.Series([""] * n_rows, index=top10_df.index))
    # A blank sector stays a float NaN after astype(str), so clean it first.
    sec = pd.Series([str(s).strip() if pd.notna(s) else "" for s in raw_sec],
                    index=top10_df.index, dtype=object)
    has_sec = bool((sec != "").any())
    raw_ind = (top10_df["Industry"] if "Industry" in top10_df.columns
               else pd.Series([""] * n_rows, index=top10_df.index))
    ind = pd.Series([str(s).strip() if pd.notna(s) else "" for s in raw_ind],
                    index=top10_df.index, dtype=object)
    n_ind = int(ind[ind != ""].nunique())
    if not has_sec:
        return {"rating": "Not rated",
                "summary": ("This scan has no Sector column, so the sector spread cannot be "
                            f"measured. {n_rows} names, {n_ind} "
                            f"{'industry' if n_ind == 1 else 'industries'}."),
                "avg_corr": None}
    # Blank sectors stay in the total as Unknown, so the weights still add to 100%.
    sec_group = sec.where(sec != "", "Unknown")
    n_sec = int(sec[sec != ""].nunique())
    if "Weight %" in top10_df.columns:
        w = pd.to_numeric(top10_df["Weight %"], errors="coerce")
    else:
        w = pd.Series(np.nan, index=top10_df.index)
    if w.notna().any() and float(w.fillna(0.0).sum()) > 0:
        weights = w.fillna(0.0)
    else:
        # No weights on file: treat the names as equal, each worth 100 / count percent.
        weights = pd.Series(100.0 / n_rows, index=top10_df.index)
    sec_sums = weights.groupby(sec_group).sum()
    max_sec = str(sec_sums.idxmax()) if not sec_sums.empty else "Other"
    max_wt = float(sec_sums.max()) if not sec_sums.empty else 0.0

    corrs = []
    if "_ret_tail" in top10_df.columns:
        series_list = [r for r in top10_df["_ret_tail"].tolist() if isinstance(r, list) and len(r) >= 20]
        for i in range(len(series_list)):
            for j in range(i + 1, len(series_list)):
                n = min(len(series_list[i]), len(series_list[j]))
                if n >= 20:
                    a = np.array(series_list[i][-n:], dtype=float)
                    b = np.array(series_list[j][-n:], dtype=float)
                    if np.std(a) > 1e-9 and np.std(b) > 1e-9:
                        c = float(np.corrcoef(a, b)[0, 1])
                        if np.isfinite(c):
                            corrs.append(c)
    avg_corr = round(float(np.mean(corrs)), 2) if corrs else None
    corr_high = (avg_corr is not None and avg_corr > 0.55)
    rating = "Well Diversified" if (n_sec >= 4 and max_wt <= 25.5 and not corr_high) else ("Moderate Overlap" if (n_sec >= 3 and max_wt <= 35.0) else "Concentrated")
    corr_txt = f" · Pairwise Corr {avg_corr:.2f}" if avg_corr is not None else ""
    summary = (f"{n_sec} {'sector' if n_sec == 1 else 'sectors'} · "
               f"{n_ind} {'industry' if n_ind == 1 else 'industries'} · "
               f"Max {max_sec} ({max_wt:.1f}%){corr_txt}")
    return {"rating": rating, "summary": summary, "avg_corr": avg_corr}

def build_industry_top10_df(df: pd.DataFrame) -> pd.DataFrame:
    if df is None or df.empty or "Industry" not in df.columns:
        return pd.DataFrame()
    rows = []
    keys = [c for c in ("Composite Score", "Inst Pts (/20)", "ROIC Spread %")
            if c in df.columns]
    for ind, grp in df.groupby("Industry"):
        top_ind = (grp.sort_values(by=keys, ascending=[False] * len(keys)).head(10).copy()
                   if keys else grp.head(10).copy())
        top_ind.insert(0, "Ind Rank", range(1, len(top_ind) + 1))
        rows.append(top_ind)
    if not rows:
        return pd.DataFrame()
    return pd.concat(rows, ignore_index=True)

def get_top_passers_for_test(df: pd.DataFrame, test_name: str, top_n: int = 3) -> pd.DataFrame:
    temp = df.copy()
    if "Test Breakdown" in df.columns:
        def _pts(d):
            if not isinstance(d, dict):
                return 0
            v = d.get(test_name, 0)
            return 0 if v is None else v
        temp["Test Pts"] = temp["Test Breakdown"].apply(_pts)
    elif f"Test: {test_name}" in df.columns:
        # The whole-market scan saves each test point as its own numeric column,
        # because a CSV cannot hold the dict the live scan uses.
        temp["Test Pts"] = pd.to_numeric(temp[f"Test: {test_name}"], errors="coerce").fillna(0)
    else:
        return pd.DataFrame()  # a saved scan without per-test detail
    passers = temp[temp["Test Pts"] >= 1].sort_values(
        by=["Test Pts", "Composite Score", "Inst Pts (/20)", "ROIC Spread %"],
        ascending=[False, False, False, False],
    ).head(top_n).copy()
    passers["Test Rating"] = passers["Test Pts"].map({2: "Full (2/2)", 1: "Part (1/2)"})
    passers.insert(0, "Test Rank", range(1, len(passers) + 1))
    return passers

# Half a point a year is the floor for calling a spread an edge. reports/record.md
# and the verdict below use the same number, so the two pages cannot disagree.
WORKS_FLOOR = 0.5


@st.cache_data(ttl=600, show_spinner=False)
def factor_check_numbers() -> dict:
    """The alpha, t, p-value and degrees of freedom from reports/factor_check.md.

    The verdict is derived from the reported p-value, not typed in. A t near 2
    with only 9 degrees of freedom does not clear 5%.
    """
    path = Path(__file__).resolve().parent / "reports" / "factor_check.md"
    try:
        text = path.read_text()
        out = {}
        for line in text.splitlines():
            if line.startswith("| alpha |"):
                cells = [c.strip() for c in line.strip("|").split("|")]
                out = {"alpha": cells[1].replace(" a year", ""), "t": cells[2]}
                break
        if not out:
            return {}
        pm = re.search(r"Two-sided p-value for alpha: ([0-9]+\.[0-9]+)", text)
        dm = re.search(r"Degrees of freedom: (\d+)", text)
        if pm:
            p = float(pm.group(1))
            out["p"] = p
            out["clears"] = p < 0.05
        if dm:
            out["dof"] = int(dm.group(1))
        return out
    except OSError as exc:
        _swallow("factor_check_numbers", exc)
    return {}

# The tests shown on the Test Leaders page. Each one is a rank inside today's
# scan, so a quiet market and a cheap market score the same. A test with no
# proven edge in our two test universes is not listed; the note says where each
# one came from.
LEADER_TESTS: list = [
    # Every entry names the tested version in reports/factor_lab.csv. The page
    # reads the measured numbers from that file at run time, so nothing here can
    # drift away from the evidence.
    {"name": "Value + quality trio", "tested": "Piotroski + shareholder yield + low PEG",
     "note": "Piotroski's checks, cash paid to owners, and a low price against earnings. "
             "One of the strongest results in the search in large caps, but weak in "
             "mid-caps; the measured spread is on the proof line below, read from "
             "reports/factor_lab.csv. PEG is not computed in this app, so P/E stands in.",
     "parts": [("_pio", True, "Piotroski"), ("Shareholder Yield %", True, "Shareholder yield %"),
               ("P/E", False, "P/E")]},
    {"name": "Fama-French value", "tested": "book/market",
     "note": "Low price against book value. The classic value test that most funds run.",
     "parts": [("P/B", False, "P/B")]},
    {"name": "Graham value", "tested": "book/market + earnings yield",
     "note": "Cheap against the assets and cheap against the earnings at the same time.",
     "parts": [("P/B", False, "P/B"), ("P/E", False, "P/E")]},
    {"name": "Shareholder yield", "tested": "shareholder yield",
     "note": "Dividends plus buybacks over market value. Of the 14 configurations fixed in "
             "advance, this one has the best weaker side of the two test universes.",
     "parts": [("Shareholder Yield %", True, "Shareholder yield %")]},
    {"name": "Value index blend", "tested": "book/market + earnings yield + shareholder yield",
     "note": "Book, earnings and cash returned, blended the way a value index does it.",
     "parts": [("P/B", False, "P/B"), ("P/E", False, "P/E"),
               ("Shareholder Yield %", True, "Shareholder yield %")]},
    {"name": "Cash machine", "tested": "free cash flow/assets + gross margin",
     "note": "Free cash flow against price, and profit that arrives as cash. The tested "
             "version used cash flow over assets with gross margin, so this is close, not identical.",
     "parts": [("FCF/EV %", True, "FCF / EV %"), ("Cash Conv %", True, "Cash conversion %")]},
    {"name": "Low accruals", "tested": "accruals",
     "note": "Profit that shows up as cash instead of accounting entries. Measured here from "
             "the cash side, so a high conversion rate means low accruals.",
     "parts": [("Cash Conv %", True, "Cash conversion %")]},
    {"name": "Safe balance sheet", "tested": "Ohlson O + Altman Z",
     "note": "Two independent tests of trouble ahead, one from the 1980 Ohlson model and one "
             "from Altman. Both need a split balance sheet, so some filers have no value.",
     "parts": [("Ohlson O", False, "Ohlson O"), ("Altman Z", True, "Altman Z")]},
    {"name": "Piotroski F-score", "tested": "Piotroski",
     "note": "Nine checks of a company getting stronger. Weak on its own; useful inside a "
             "value screen.",
     "parts": [("_pio", True, "Piotroski")]},
    {"name": "Cheap and profitable", "tested": "earnings yield + gross profit/assets",
     "note": "A low price with the business still earning well. Growth is not in this test.",
     "parts": [("P/E", False, "P/E"), ("GP/Assets %", True, "Gross profit / assets %")]},
    {"name": "Quality minus junk", "tested": "Quality minus Junk (AQR): profit, safety",
     "note": "Profitability plus safety, the AQR idea. Shown because funds run it. The "
             "tested version is gross profit/assets, accruals and Ohlson O; accruals is read "
             "here from cash conversion, the same stand-in the low-accruals test uses.",
     "parts": [("GP/Assets %", True, "Gross profit / assets %"),
               ("Cash Conv %", True, "Cash conversion % (low accruals)"),
               ("Ohlson O", False, "Ohlson O")]},
    {"name": "Fama-French profitability (RMW)", "tested": "gross profit/assets",
     "note": "Gross profit over assets. Real in the literature; weak in large caps and "
             "flat in mid-caps in our sample. The measured pair is in the line below.",
     "parts": [("GP/Assets %", True, "Gross profit / assets %")]},
    {"name": "Fama-French momentum", "tested": "momentum 12-1",
     "note": "Price gain over the past year, skipping the last month.",
     "parts": [("12-1M Mom %", True, "12-1 month momentum %")]},
    {"name": "Low volatility", "tested": "low volatility",
     "note": "Quiet stocks. The tested number uses one year of daily returns; this table "
             "ranks three years. The two usually agree, but it is not the same measurement.",
     "parts": [("3Y Vol %", False, "3Y volatility %")]},
    {"name": "Near 52-week high", "tested": "near 52w high",
     "note": "Price close to its high for the year.",
     "parts": [("52W Pos %", True, "52-week position %")]},
    {"name": "Magic Formula", "tested": "Magic Formula (Greenblatt): EBIT/EV + ROC",
     "note": "Greenblatt's screen: cheap on earnings and high return on capital. EBIT/EV is "
             "read here as P/E, and return on capital as gross profit/assets, so this is a "
             "close stand-in, not the original formula.",
     "parts": [("P/E", False, "P/E"), ("GP/Assets %", True, "Gross profit / assets %")]},
    {"name": "Low asset growth", "tested": "low asset growth",
     "note": "Companies that grow their balance sheet slowly.",
     "parts": [("Asset Gr %", False, "Asset growth %")]},
]


def _leader_pio(row) -> float:
    """Piotroski's F-score, 0 to 9, from the filing. No score, no value.

    This used to multiply a 0/1/2 opinion by 4.5, which printed 9.00 for a
    company with a weak score. The real nine-check number is computed from the
    filing and carried in the row as "F-Score (0-9)".
    """
    if not hasattr(row, "get"):
        return np.nan
    v = _num(row.get("F-Score (0-9)"))
    return v if np.isfinite(v) and 0 <= v <= 9 else np.nan


@st.cache_data(ttl=600, show_spinner=False)
def app_figures() -> dict:
    """The one headline file: data/figures.json, written by tools/build_figures.py.

    Every number the page quotes comes from here, so a caption and a report
    cannot disagree. An empty dict means the file is missing or unreadable, and
    the page then says so instead of guessing. A file that is present but out of
    date is caught by tools/data_check.py (its figure hashes), not here.
    """
    path = Path(__file__).resolve().parent / "data" / "figures.json"
    try:
        data = json.loads(path.read_text())
    except Exception as exc:
        _swallow('app_figures', exc)
        return {}
    return data if isinstance(data, dict) else {}


@st.cache_data(ttl=600, show_spinner=False)
def leader_measurements() -> dict:
    """{tested label: (large-cap spread, mid-cap spread)} from the last full run.

    The page quotes these numbers instead of carrying its own copy, so a caption
    can never say something the reports do not.
    """
    out: dict = {}
    for fname, slot in (("factor_lab.csv", 0), ("factor_lab_mid.csv", 1)):
        path = Path(__file__).resolve().parent / "reports" / fname
        try:
            d = pd.read_csv(path)
        except Exception as exc:
            _swallow('leader_measurements', exc)
            continue
        for _, r in d.iterrows():
            label = str(r.get("label", ""))
            val = _num(r.get("spread"))
            big, mid = out.get(label, (np.nan, np.nan))
            out[label] = (val, mid) if slot == 0 else (big, val)
    return out


def _leader_pct(series: pd.Series, higher: bool) -> pd.Series:
    """Percentile 0-100: bigger is better when `higher`, smaller is better otherwise.

    A lower-is-better metric must give its smallest value 100, not 100 - 100/n,
    so every part of a composite sits on the same 0-100 scale.
    """
    return pd.to_numeric(series, errors="coerce").rank(ascending=higher, pct=True) * 100.0


def leader_tables(df: pd.DataFrame, top_n: int = 5, board_n: int = 10):
    """(per-test top n, overlap board, count of tests per name).

    Every test is a mean of percentiles inside today's scan, so a name is only
    scored when it has every number the test needs.
    """
    if df is None or df.empty:
        return [], pd.DataFrame(), pd.Series(dtype=int)
    work = df.copy()
    work["_pio"] = work.apply(_leader_pio, axis=1)
    per_test, listed = [], {}
    for spec in LEADER_TESTS:
        score_parts = []
        for col, higher, _label in spec["parts"]:
            if col not in work.columns:
                score_parts = []
                break
            score_parts.append(_leader_pct(work[col], higher))
        if not score_parts:
            continue
        score = pd.concat(score_parts, axis=1).mean(axis=1, skipna=False)
        work["_score"] = score
        got = work[work["_score"].notna()]
        # A percentile rank on a handful of names means nothing. Eight is the floor.
        if len(got) < 8:
            continue
        top = got.nlargest(top_n, "_score")
        board = got.nlargest(min(board_n, len(got)), "_score")
        for t in board["Ticker"].astype(str):
            listed.setdefault(t, []).append(spec["name"])
        rows = []
        for i, (_, r) in enumerate(top.iterrows(), start=1):
            why = " · ".join(f"{label} {_fmt_value(_num(r.get(col)), '')}".replace("  ", " ")
                            for col, _h, label in spec["parts"])
            rows.append({"Rank": i, "Ticker": r.get("Ticker"), "Company": r.get("Company"),
                         "Price": r.get("Price"), "Score": round(float(r["_score"]), 0),
                         "What the test sees": why, "Status": r.get("Status")})
        meas = leader_measurements()
        big, mid = meas.get(spec.get("tested", ""), (np.nan, np.nan))
        if np.isfinite(big) and np.isfinite(mid):
            proof = (f"Tested as **{spec['tested']}**: {big:+.1f} points a year in large caps, "
                     f"{mid:+.1f} in mid-caps, after costs.")
            # The same half-point floor reports/record.md uses for "works". A
            # spread of +0.1 is not an edge, and the two pages must agree.
            verdict = "kept" if (big >= WORKS_FLOOR and mid >= WORKS_FLOOR) else "no edge"
        else:
            proof = f"Tested as **{spec.get('tested', 'this test')}**: no reading found in the reports."
            verdict = "unmeasured"
        per_test.append({"name": spec["name"], "note": spec["note"], "rows": pd.DataFrame(rows),
                         "proof": proof, "verdict": verdict,
                         "big": big, "mid": mid})
    counts = pd.Series({t: len(v) for t, v in listed.items()}).sort_values(ascending=False)
    board_rows = []
    for ticker, names in listed.items():
        if len(names) < 2:
            continue
        r = work[work["Ticker"].astype(str) == ticker]
        if r.empty:
            continue
        r = r.iloc[0]
        board_rows.append({"Ticker": ticker, "Company": r.get("Company"), "Tests": len(names),
                           "Which tests": ", ".join(names[:6]) + (" …" if len(names) > 6 else ""),
                           "Price": r.get("Price"), "Composite Score": r.get("Composite Score"),
                           "Status": r.get("Status"), "Action": r.get("Action"),
                           "P/B": r.get("P/B"), "Shareholder Yield %": r.get("Shareholder Yield %"),
                           "FCF/EV %": r.get("FCF/EV %"), "Altman Z": r.get("Altman Z"),
                           "Ohlson O": r.get("Ohlson O"), "ROIC Spread %": r.get("ROIC Spread %")})
    board = pd.DataFrame(board_rows).sort_values(
        by=["Tests", "Composite Score"], ascending=[False, False]) if board_rows else pd.DataFrame()
    return per_test, board, counts


def _lean(value, kind: str) -> str:
    """An arrow and two words for one number, so the table reads without a key."""
    v = _num(value)
    if not np.isfinite(v):
        return "no data"
    if kind == "pb":
        return "▼ cheap" if v <= 1.5 else ("→ fair" if v <= 3 else "▲ rich")
    if kind == "yield":
        return "▲ strong" if v >= 4 else ("→ ok" if v >= 2 else "▼ weak")
    if kind == "fcf":
        return "▲ strong" if v >= 5 else ("→ ok" if v >= 2 else "▼ weak")
    if kind == "z":
        return "▲ safe" if v >= 3 else ("→ watch" if v >= 1.8 else "▼ risky")
    if kind == "o":
        return "▲ safe" if v <= -3 else ("→ watch" if v <= -1 else "▼ risky")
    if kind == "roic":
        return "▲ above cost" if v >= 0 else "▼ below cost"
    return ""


def _name_profile(df: pd.DataFrame, ticker: str) -> pd.Series:
    """How one name ranks inside today's scan on six numbers, 0 to 100."""
    if df is None or df.empty or "Ticker" not in df.columns:
        return pd.Series(dtype=float)
    specs = [("P/B", False, "Cheap on book"), ("Shareholder Yield %", True, "Cash to owners"),
             ("FCF/EV %", True, "Free cash flow"), ("Altman Z", True, "Safety (Altman)"),
             ("Ohlson O", False, "Safety (Ohlson)"), ("ROIC Spread %", True, "Return on capital")]
    out = {}
    for col, higher, label in specs:
        if col not in df.columns:
            continue
        pct = _leader_pct(df[col], higher)
        match = df.index[df["Ticker"].astype(str) == ticker]
        if len(match) == 0:
            continue
        v = pct.loc[match[0]]
        if pd.notna(v):
            out[label] = float(v)
    return pd.Series(out)


def _fig_text(fig: dict, key: str) -> str:
    """One headline number as text, or a dash when the file has no value."""
    v = fig.get(key)
    if isinstance(v, float) and not np.isfinite(v):
        return "—"
    if isinstance(v, float):
        return f"{v:,.1f}"
    if isinstance(v, int):
        return f"{v:,}"
    return "—" if v is None else str(v)


def _fig_p(fig: dict, key: str) -> str:
    """A probability as two decimals: a p of 0.24 must not print as 0.2."""
    v = fig.get(key)
    if isinstance(v, (int, float)) and np.isfinite(v):
        return f"{float(v):.2f}"
    return "—"


def _plain_test_line(block: dict) -> str:
    """One line a new user can read without knowing any finance words."""
    big, mid = _num(block.get("big")), _num(block.get("mid"))
    start = f"**In one line:** {block.get('note', '')}"
    if not (np.isfinite(big) and np.isfinite(mid)):
        return start
    if block.get("verdict") == "kept":
        end = (f" It beat the average member by {big:+.1f} points a year in large caps and "
               f"{mid:+.1f} in mid-caps.")
    elif big >= WORKS_FLOOR:
        end = (f" It worked in large caps ({big:+.1f}) but not in mid-caps ({mid:+.1f}).")
    elif mid >= WORKS_FLOOR:
        # The mirror of the line above: one universe works, the other does not.
        end = (f" It worked in mid-caps ({mid:+.1f}) but not in large caps ({big:+.1f}).")
    elif big > -WORKS_FLOOR or mid > -WORKS_FLOOR:
        # A +0.1 spread is not "worked". Say flat, so the line agrees with the
        # section heading that lists it as a test with no edge.
        end = (f" It was flat ({big:+.1f} large caps, {mid:+.1f} mid-caps), which is not an "
               "edge.")
    else:
        end = (f" It did not beat the average member ({big:+.1f} large caps, {mid:+.1f} mid-caps).")
    return start + end


def _name_verdict(row, prof: pd.Series) -> str:
    """Three short sentences about one name: price, safety, and what to do."""
    parts = []
    price, fair = _num(row.get("Price")), _num(row.get("Fair Value"))
    if np.isfinite(price) and np.isfinite(fair) and fair > 0:
        gap = (price / fair - 1) * 100
        side = "below" if gap < 0 else "above"
        parts.append(f"It trades {abs(gap):.0f}% {side} our fair value of ${fair:,.0f}.")
    else:
        parts.append("We have no fair value for it today.")
    z, o = _num(row.get("Altman Z")), _num(row.get("Ohlson O"))
    if np.isfinite(z) and np.isfinite(o):
        parts.append(f"Two bankruptcy tests: Altman {z:.1f} and Ohlson {o:.1f} "
                     f"({_lean(z, 'z').strip()}, {_lean(o, 'o').strip()}).")
    else:
        parts.append("At least one bankruptcy test is missing, so safety is unknown.")
    if not prof.empty:
        best = prof.idxmax()
        worst = prof.idxmin()
        parts.append(f"Its strongest rank today is {best.lower()} ({prof[best]:.0f} of 100) and its "
                     f"weakest is {worst.lower()} ({prof[worst]:.0f}). Studying it means checking "
                     f"why the weakest number is weak.")
    else:
        parts.append("It has too few numbers today to rank, so look at the missing fields first.")
    return " ".join(parts)


def _forward_progress(d: pd.DataFrame) -> tuple[int, int]:
    """Finished and total logged buy alerts at the 12-month horizon."""
    finished, total = 0, 0
    try:
        if d is None or d.empty or not {"signal", "horizon_months", "finished"}.issubset(d.columns):
            return finished, total
        sub = d[(d["signal"].astype(str).str.lower() == "buy")
                & (pd.to_numeric(d["horizon_months"], errors="coerce") == 12)]
        if sub.empty:
            return finished, total
        finished = int(pd.to_numeric(sub["finished"], errors="coerce").fillna(0).sum())
        if "signals" in sub.columns:
            total = int(pd.to_numeric(sub["signals"], errors="coerce").fillna(0).sum())
    except Exception:
        pass
    return finished, total


def method_sheet_csv(rec: dict) -> str:
    """One small CSV that says what the frozen method is and where its record stands."""
    frozen = rec.get("frozen", {}) if isinstance(rec, dict) else {}
    fwd = rec.get("forward", {}) if isinstance(rec, dict) else {}
    rows = [
        ("Frozen method", frozen.get("method", "")),
        ("Frozen on", frozen.get("date", "")),
        ("Parts", frozen.get("parts", "")),
        ("How it was chosen", frozen.get("rule", "")),
        ("Large-cap spread (pts/year)", frozen.get("large_cap", "")),
        ("Mid-cap spread (pts/year)", frozen.get("mid_cap", "")),
        ("Years beaten", frozen.get("years_beaten", "")),
        ("Chance after six tests (p)", frozen.get("p_after_six", "")),
        ("Panel company-years", rec.get("panel_rows", "")),
        ("Methods tried", rec.get("methods_tried", "")),
        ("Point-in-time company-years checked", (rec.get("point_in_time") or {}).get("checked", "")),
        ("Forward buy alerts", fwd.get("buy_alerts", "")),
        ("Forward sell alerts", fwd.get("sell_alerts", "")),
        ("Forward scan days", fwd.get("days", "")),
        ("Forward finished at 12 months", fwd.get("finished_12m", "")),
        ("Forward verdict", fwd.get("verdict", "")),
        ("Forward bar", "30 finished buy alerts at 12 months, average spread above zero, at least 55% beat scan"),
        ("Lift condition", "point-in-time fundamentals source, or two full years of forward record on the frozen method"),
        ("Record built (UTC)", rec.get("generated", "")),
        ("Disclaimer", DISCLAIMER),
    ]
    return pd.DataFrame(rows, columns=["Item", "Value"]).to_csv(index=False)


def known_data_gaps_lines(rec: dict) -> list[str]:
    """Plain lines for gaps we can show but do not fill with guesses."""
    lines = [f"Saved panel coverage: {rec.get('panel_rows', 'unknown')} company-years."]
    try:
        src = Path(__file__).resolve().parent / "reports" / "sources.md"
        if src.exists():
            m = re.search(r"\|\s*peg\s*\|\s*([\d,]+) of ([\d,]+)\s*\|\s*([\d.]+)\s*\|",
                          src.read_text(errors="ignore"))
            if m:
                lines.append(f"PEG filled in the saved panel: {m.group(1)} of {m.group(2)} ({m.group(3)}%).")
    except Exception:
        pass
    lines.append("Price sources can differ after spin-offs or special dividends (DHR, XRX, DELL, CSCO, XEC, WPX); both stay visible instead of forcing a match.")
    lines.append("71 missing tickers include 33 lines for a CIK already in the scan and 21 OTC/foreign operating names; details are in reports/missing_names_classified.md and reports/sources.md.")
    lines.append("These gaps stay visible, not filled with guesses. A point-in-time fundamentals feed is one lift condition in reports/decisions.md.")
    return lines


def _render_forward_record() -> None:
    """The alerts we made, and the bar they must clear. Nothing is claimed early."""
    path = Path(__file__).resolve().parent / "reports" / "alerts.csv"
    st.markdown("#### The forward record")
    if not path.exists():
        st.caption("No alert log yet. The scorecard writes reports/alerts.csv after each scan.")
        return
    try:
        d = pd.read_csv(path)
    except Exception:
        st.caption("The alert file could not be read. Run tools/score_alerts.py.")
        return
    fig = app_figures()
    finished, total = _forward_progress(d)
    st.caption(f"{_fig_text(fig, 'alert_buy_count')} buy alerts and "
               f"{_fig_text(fig, 'alert_sell_count')} sell alerts are logged over "
               f"{_fig_text(fig, 'alerts_logged_days')} scan day(s). A horizon is shown only when "
               "at least 10 signals have finished, so the table stays empty until enough time "
               "passes. The bar was fixed in reports/alerts.md before any answer arrived: "
               "at least 30 finished buy alerts at 12 months, an average spread above zero, "
               "and at least 55% beating the scan average.")
    st.progress(min(1.0, finished / 30.0))
    remaining = max(0, 30 - finished)
    st.caption(f"Bar progress: {finished} of 30 finished 12-month buy alerts "
               f"({finished / 30.0 * 100:.0f}%). {remaining} more finished alert(s) needed. "
               f"{total} buy alert(s) are logged at this horizon so far. Each needs 12 months from "
               "its scan date: the earliest 12-month result can appear around Dec 2027, and two "
               "full years of forward record around Dec 2028. Nothing is claimed before then.")
    if d is not None and not d.empty and "status" in d.columns:
        st.dataframe(d, width="stretch", hide_index=True)
    st.caption("Read the full report in reports/alerts.md. A draw is not a reason to change the "
               "method: only the bar decides.")


DISCLAIMER = ("This is a research tool, not investment advice. It does not know your "
              "situation, your taxes or your debts. Past results do not repeat, and a "
              "measured spread is not a promise.")


def render_whole_record() -> None:
    """One page with the whole record: every year, every failed check, no claims."""
    path = Path(__file__).resolve().parent / "data" / "record.json"
    st.markdown("### The whole record")
    st.caption("Every year we tested, every check that failed, and what the forward record "
               "says so far. Nothing here is a promise. If a number looks bad, it stays.")
    if not path.exists():
        st.info("The record file is missing. Run tools/record_report.py to build it.")
        return
    try:
        rec = json.loads(path.read_text())
    except Exception:
        st.warning("The record file could not be read. Run tools/record_report.py.")
        return
    st.download_button("⬇️ Download method sheet + record status (CSV)",
                       data=method_sheet_csv(rec),
                       file_name="frozen_method_sheet.csv", mime="text/csv",
                       key="whole_record_method_sheet_dl")
    with st.expander("Known data gaps (shown, not filled)", expanded=False):
        for _line in known_data_gaps_lines(rec):
            st.caption("- " + _line)

    frozen = rec.get("frozen", {})
    if frozen:
        # A missing number must print as missing. With a 0 default the page said
        # "+0.0 points a year" as if that had been measured.
        big, mid = _num(frozen.get("large_cap")), _num(frozen.get("mid_cap"))
        big_txt = f"{big:+.1f}" if np.isfinite(big) else "—"
        mid_txt = f"{mid:+.1f}" if np.isfinite(mid) else "—"
        st.markdown(f"#### The frozen method: {frozen.get('method', 'unknown')}")
        st.caption(f"{frozen.get('parts', '')}. Frozen on {frozen.get('date', 'unknown')}. "
                   f"It adds {big_txt} points a year in large caps and "
                   f"{mid_txt} on mid-caps, and beats the average member in "
                   f"{frozen.get('years_beaten', '?')} years. The figure is the gap between the "
                   f"two compounded yearly returns, so it is smaller than the average of the "
                   f"yearly rows; each row is a spread, and spreads do not compound. After six "
                   f"tests the chance it is luck is p {frozen.get('p_after_six', float('nan')):.2f}.")

    years = pd.DataFrame(rec.get("years", []))
    if not years.empty:
        st.markdown("#### Year by year")
        st.caption("Basket is what the method earned that year. Member is the average stock in "
                   "the same index. Spread is the difference, after costs.")
        st.dataframe(years.rename(columns={"year": "Year", "basket": "Basket % (before cost)",
                                           "cost": "Cost pts", "net": "Basket % (after cost)",
                                           "member": "Member %", "spread": "Spread pts",
                                           "beaten": "Beat member"}),
                     width="stretch", hide_index=True,
                     column_config={"Basket % (before cost)": st.column_config.NumberColumn(format="%.2f"),
                                    "Cost pts": st.column_config.NumberColumn(format="%.2f"),
                                    "Basket % (after cost)": st.column_config.NumberColumn(format="%.2f"),
                                    "Member %": st.column_config.NumberColumn(format="%.2f"),
                                    "Spread pts": st.column_config.NumberColumn(format="%+.2f")})
        _swipe_hint()
        won = int(years["beaten"].sum())
        mean_row = float(pd.to_numeric(years["spread"], errors="coerce").mean())
        st.caption(f"Each row adds up after rounding: basket after cost minus member equals the spread. "
                   f"The rows average {mean_row:+.1f} points a year. The headline below "
                   f"compounds the {len(years)} years instead, which gives a lower number.")
        st.caption(f"It beat the average member in {won} of {len(years)} years. "
                   "A method that wins a small majority of years is not a sure thing; it is a "
                   "small edge.")

    checks = pd.DataFrame(rec.get("checks", []))
    if not checks.empty:
        st.markdown("#### The checks, including the ones it fails")
        st.caption("Pass, fail or partial is the result of a test fixed before it ran. "
                   "A partial is not a pass.")
        st.dataframe(checks.rename(columns={"name": "Check", "result": "Result",
                                            "detail": "What it showed"}),
                     width="stretch", hide_index=True)
        _swipe_hint()

    failed = pd.DataFrame(rec.get("failed_tests", []))
    if not failed.empty:
        st.markdown("#### Tests that did not work")
        st.caption("Published ideas that failed in at least one of our two test universes. "
                   "They stay on the page so you can see what we tried.")
        st.dataframe(failed, width="stretch", hide_index=True)
        _swipe_hint()

    fwd = rec.get("forward", {})
    if fwd:
        st.markdown("#### The forward record")
        st.caption(f"{fwd.get('buy_alerts', '—')} buy alerts and {fwd.get('sell_alerts', '—')} "
                   f"sell alerts over {fwd.get('days', '—')} scan day(s). "
                   f"Finished at 12 months: {fwd.get('finished_12m', '—')}. "
                   f"Verdict: {fwd.get('verdict', 'too early')}. The bar was fixed in advance.")
        _fin = _num(fwd.get("finished_12m"))
        _fin = int(_fin) if np.isfinite(_fin) else 0
        st.progress(min(1.0, _fin / 30.0))
        st.caption(f"Progress to the bar: {_fin} of 30 finished 12-month buy alerts "
                   f"({max(0, 30 - _fin)} left). The earliest 12-month result can appear around "
                   "Dec 2027; two full years of forward record around Dec 2028.")

    st.markdown("#### What would change our mind")
    st.markdown("- Two years of forward record that clears the bar written in reports/decisions.md.\n"
                "- A point-in-time fundamentals feed, so the backtest uses only what was public "
                "on each date.\n"
                "- A different result in a market we have not tested, such as a non-US index.")
    st.caption("A new idea can collect forward data separately without changing this frozen "
               "method: see reports/candidate_track.md and tools/candidate_track.py.")
    st.caption(f"Built {rec.get('generated', 'unknown')} from {rec.get('panel_rows', 0):,} "
               f"company-years. The long form is reports/record.md.")
    st.caption(f"⚠️ {DISCLAIMER}")


def render_scan_changes() -> None:
    """What moved since the previous saved scan, with the reasons a diff can mislead."""
    helper = _helper("scan_diff")
    st.markdown("#### What changed since the last scan")
    if helper is None:
        st.caption(f"The change helper could not load (tools/scan_diff.py: "
                   f"{_helper_reason('scan_diff')}).")
        return
    try:
        older, newer = helper.last_two_days(Path(__file__).resolve().parent / "cache" / "scan_log.csv")
    except Exception as exc:
        st.caption(f"The scan log could not be read: {exc}")
        return
    if older is None or getattr(older, "empty", True) or newer is None or newer.empty:
        st.caption("Only one scan day is saved so far. A comparison needs two days.")
        return
    diff = helper.compute_scan_diff(older, newer)
    if getattr(diff, "empty", True):
        st.caption("No meaningful change between the two saved scans.")
        return
    # Two honest warnings: a smaller scan and a new scoring version both look
    # like changes but are not company news.
    old_n, new_n = len(older), len(newer)
    if new_n < old_n * 0.9:
        st.warning(f"The newer scan covers {new_n} names against {old_n} before. Some "
                   "'dropped' rows are only names the smaller run did not reach.")
    def _one_version(frame) -> str:
        """The scoring version of a saved scan, as plain text or an empty string."""
        try:
            col = frame.get("Version")
            if col is None:
                return ""
            vals = pd.Series(col).dropna().astype(str).unique()
            return str(vals[0]) if len(vals) else ""
        except Exception as exc:
            _swallow('_one_version', exc)
            return ""

    old_v, new_v = _one_version(older), _one_version(newer)
    if old_v and new_v and old_v != new_v:
        st.warning(f"The scoring version changed ({old_v} to {new_v}), so part of a score move "
                   "is the new version, not the company.")
    st.caption(f"{len(diff)} changes. Score moves of 5 points or more, status and bucket "
               "changes, fair value gaps of 10 points or more, price moves of 5% or more, "
               "new names and dropped names.")
    st.dataframe(diff.head(200), width="stretch", hide_index=True)
    _swipe_hint()
    if len(diff) > 200:
        st.caption(f"Showing the first 200 of {len(diff)}. The full list is in "
                   "reports/scan_changes.md.")


def render_formula_screen(df: pd.DataFrame) -> None:
    """Let the user write a rule, show what it means, then show the names."""
    helper = _helper("formula")
    if helper is None or df is None or df.empty:
        return
    if "saved_screens" not in st.session_state:
        st.session_state["saved_screens"] = []
    with st.expander("🔧 Custom screen: write your own rule", expanded=False):
        st.caption("Combine any number the scan already shows. Use [brackets] when a name has "
                   "a space or a slash, for example [P/B] < 1.5 and [Composite Score] > 70.")
        examples = helper.example_formulas()
        st.caption("Examples: " + " · ".join(f"`{e}`" for e in examples))
        st.markdown("**Or describe the screen in plain words (Gemini)**")
        nl_desc = st.text_input("Describe the screen", key="custom_nl_text",
                                placeholder="cheap companies with strong profit and low debt")
        if st.button("Ask Gemini for a rule", key="custom_nl_btn"):
            if not nl_desc.strip():
                st.warning("Describe the screen you want first.")
            else:
                _nl_key = get_secret_default("GEMINI_API_KEY", "").strip()
                if not _nl_key:
                    st.info("Add GEMINI_API_KEY to Streamlit Cloud Secrets to use the plain-word builder.")
                else:
                    with st.spinner("Asking Gemini to translate your words into a rule..."):
                        nl_res = helper.suggest_rule(nl_desc, columns=set(df.columns), api_key=_nl_key)
                    st.session_state["custom_nl_result"] = {"description": nl_desc, **nl_res}
        nl_res = st.session_state.get("custom_nl_result")
        if isinstance(nl_res, dict) and nl_res.get("description") == nl_desc:
            if nl_res.get("ok"):
                st.caption("Gemini parsed your words into this exact rule. Read it before it runs:")
                st.code(str(nl_res.get("rule", "")), language="text")
                st.caption(str(nl_res.get("explanation", "")))
                st.caption(f"Model: {nl_res.get('model', '')}. This only proposes a rule; nothing "
                           "runs until you press the button below.")
                if st.button("Use this parsed rule", key="custom_nl_use"):
                    st.session_state["custom_formula_text"] = str(nl_res.get("rule", ""))
                    st.rerun()
            else:
                st.info("Gemini could not make a valid rule: " + str(nl_res.get("error", "")))
        _screen_flash = st.session_state.pop("screen_flash", None)
        if _screen_flash:
            st.success(_screen_flash)
        text = st.text_input("Your rule", key="custom_formula_text",
                             placeholder=examples[0] if examples else "[P/B] < 1.5")
        rule_ok = False
        if text.strip():
            ok, message = helper.validate_formula(text)
            if not ok:
                st.error(f"That rule cannot run: {message}")
            else:
                try:
                    filtered = helper.apply_formula(df, text)
                except Exception as exc:
                    st.error(f"That rule cannot run: {exc}")
                else:
                    rule_ok = True
                    st.caption(helper.explain_formula(text))
                    if filtered.empty:
                        st.info("No name in today's scan passes this rule.")
                    else:
                        st.success(f"{len(filtered)} of {len(df)} names pass.")
                        cols = [c for c in ("Ticker", "Composite Score", "Status", "Price", "P/B", "P/E",
                                            "Shareholder Yield %", "Industry") if c in filtered.columns]
                        st.dataframe(filtered[cols].sort_values("Composite Score", ascending=False)
                                     if "Composite Score" in cols else filtered[cols],
                                     width="stretch", hide_index=True)
                        _swipe_hint()
                        st.caption("This screen tests the rule you wrote. It does not test whether the "
                                   "rule makes money. A rule that fits last year's winners is not a method.")
        if rule_ok:
            screen_name = st.text_input("Name this screen", key="custom_screen_name",
                                        placeholder="My screen")
            if st.button("💾 Save this screen", key="custom_screen_save_btn"):
                loaded_scan = st.session_state.get("loaded_saved_scan") or {}
                scan_date = (str(loaded_scan.get("saved_utc", "") or "")[:10]
                             or datetime.date.today().isoformat())
                scoring_mod = _helper("scoring")
                version = str(getattr(scoring_mod, "SCORING_VERSION", "") or "")
                record = helper.screen_record(screen_name, text, scan_date=scan_date,
                                              scan_version=version)
                st.session_state["saved_screens"] = helper.add_screen(
                    st.session_state.get("saved_screens"), record)
                st.session_state["screen_flash"] = f"Saved screen “{record['name']}”."
                st.rerun()
        saved_screens = st.session_state.get("saved_screens") or []
        if saved_screens:
            st.markdown("**Saved screens** — kept in this browser session. Download a backup "
                        "to keep them after a refresh.")
            st.download_button("⬇️ Download saved screens (JSON)",
                               data=helper.dump_screens(saved_screens),
                               file_name="my_screens.json", mime="application/json",
                               key="saved_screens_dl")
            for _i, _sc in enumerate(saved_screens):
                _meta = (f"Saved {str(_sc.get('saved_utc') or '')[:10] or 'date unknown'} · "
                         f"data {_sc.get('scan_date') or 'date unknown'} · "
                         f"version {_sc.get('scan_version') or 'unknown'} · "
                         f"sort: {_sc.get('sort') or 'Composite Score, high to low'}")
                st.caption(f"**{_sc.get('name')}** — `{_sc.get('rule')}` · {_meta}")
                sc1, sc2 = st.columns(2)
                with sc1:
                    if st.button("Run this screen", key=f"saved_screen_run_{_i}"):
                        st.session_state["custom_formula_text"] = str(_sc.get("rule") or "")
                        st.rerun()
                with sc2:
                    if st.button("Remove", key=f"saved_screen_remove_{_i}"):
                        st.session_state["saved_screens"] = helper.remove_screen(
                            saved_screens, _sc.get("name"))
                        st.session_state["screen_flash"] = f"Removed screen “{_sc.get('name')}”."
                        st.rerun()
        if st.checkbox("Restore saved screens from a backup", key="saved_screens_restore_toggle"):
            backup_text = st.text_area("Saved screens JSON", value="", height=90,
                                       key="saved_screens_paste")
            if st.button("Load pasted screens", key="saved_screens_load_btn"):
                loaded_rows, note = helper.parse_screens(backup_text)
                if loaded_rows:
                    merged = list(saved_screens)
                    for _row in reversed(loaded_rows):
                        merged = helper.add_screen(merged, _row)
                    st.session_state["saved_screens"] = merged
                    st.session_state["screen_flash"] = (
                        f"Loaded {len(loaded_rows)} saved screen(s)." + (f" {note}" if note else ""))
                    st.rerun()
                else:
                    st.warning(note or "No saved screen could be read.")


def _saved_scan_when(value) -> str:
    """A saved scan time in plain words, in UTC."""
    raw = str(value or "").strip()
    if not raw:
        return "date unknown"
    try:
        stamp = pd.to_datetime(raw, errors="coerce", utc=True)
        if pd.notna(stamp):
            return stamp.strftime("%d %b %Y, %H:%M UTC")
    except Exception:
        pass
    return raw


def render_saved_scans() -> None:
    """Saved scans, newest first, each with a button to open it in the app."""
    helper = _helper("scan_archive")
    if helper is None:
        st.info("The saved-scan list could not load (tools/scan_archive.py: "
                f"{_helper_reason('scan_archive')}).")
        return
    try:
        index = helper.read_index()
    except Exception as exc:
        st.warning(f"The saved scans could not be read: {exc}")
        return
    if index is None or index.empty:
        st.info("No scans are saved yet. Run a scan, or save the current scan in the "
                "🕒 Scan history tab. Saved scans will appear here in date order.")
        return
    listed = index.copy()
    listed["_sort"] = listed["saved_utc"].astype(str)
    listed = listed.sort_values("_sort", ascending=False, kind="stable").reset_index(drop=True)
    opened = str((st.session_state.get("loaded_saved_scan") or {}).get("file", "")
                 or (st.session_state.get("auto_saved") or {}).get("file", ""))
    noun = "scan" if len(listed) == 1 else "scans"
    st.caption(f"{len(listed)} saved {noun}, newest first. Press Open this scan to load it "
               "into the scorecard tabs.")
    folder = Path(__file__).resolve().parent / "cache" / "scans"
    for pos, row in listed.iterrows():
        file_name = str(row.get("file", "") or "").strip()
        when = _saved_scan_when(row.get("saved_utc", ""))
        names_v = _num(row.get("names"))
        buy_v = _num(row.get("buy_zone"))
        names = int(names_v) if np.isfinite(names_v) else 0
        buy_zone = int(buy_v) if np.isfinite(buy_v) else 0
        median = _num(row.get("median_score"))
        bytes_v = _num(row.get("bytes"))
        size_kb = int(round(bytes_v / 1024)) if np.isfinite(bytes_v) else 0
        slot = str(row.get("slot", "") or "").strip()
        slot_txt = {"manual": "Saved by hand", "scan": "In-app scan",
                    "slot1": "Scheduled scan, part 1",
                    "slot2": "Scheduled scan, part 2",
                    "slot3": "Scheduled scan, part 3"}.get(slot, slot or "Scan")
        bits = [slot_txt, f"{buy_zone:,} in buy zone when saved"]
        if np.isfinite(median):
            bits.append(f"median score {median:.1f}")
        if size_kb > 0:
            bits.append(f"{size_kb:,} KB")
        with st.container(border=True):
            st.markdown(f"**{when}** — {names:,} stocks")
            st.caption(" · ".join(bits))
            if file_name and file_name == opened:
                st.caption("This scan is open now.")
                continue
            if not file_name:
                st.caption("This row has no file name, so it cannot be opened.")
                continue
            if st.button("Open this scan", key=f"open_saved_scan_{pos}_{file_name}"):
                path = folder / Path(file_name).name
                try:
                    loaded = pd.read_csv(path, keep_default_na=False, na_values=[""])
                except Exception as exc:
                    st.error(f"{file_name} could not be read: {exc}")
                    continue
                if loaded.empty or "Ticker" not in loaded.columns:
                    st.error(f"{file_name} has no stock rows, so it was not opened.")
                    continue
                try:
                    top = build_top10_portfolio(loaded, 100.0)
                except Exception as exc:
                    _swallow("open_saved_scan_top10", exc)
                    top = pd.DataFrame()
                st.session_state["scan_df"] = loaded
                st.session_state["top10_df"] = top
                st.session_state["scan_meta"] = {"scanned": len(loaded)}
                st.session_state["loaded_saved_scan"] = {
                    "file": file_name,
                    "saved_utc": str(row.get("saved_utc", "") or ""),
                    "slot": slot,
                    "names": len(loaded),
                }
                st.session_state.pop("auto_saved", None)
                st.rerun()


def render_filings() -> None:
    """Recent 8-K items and insider filings for the scan list, from the saved cache."""
    helper = _helper("filing_events")
    st.markdown("### New filings in the scan list")
    st.caption("Company events and insider trades from SEC filings. A filing is a fact, not a "
               "signal: most 8-K items are routine.")
    if helper is None:
        st.info(f"The filing helper could not load (tools/filing_events.py: "
                f"{_helper_reason('filing_events')}).")
        return
    days = st.slider("Days back", 7, 90, 30, step=7, key="filing_days")
    fetch = st.checkbox("Fetch up to 40 new names from the SEC now (0.15 s apart)",
                        value=False, key="filing_fetch")
    try:
        cik_map = load_sec_cik_map()
    except Exception as exc:
        _swallow('render_filings', exc)
        cik_map = {}
    tickers = []
    try:
        tickers = sorted(set(pd.read_csv(Path(__file__).resolve().parent / "sp500_membership.csv",
                                         dtype=str).query("end_date == '9999-12-31'")["ticker"].str.upper()))
    except Exception as exc:
        _swallow('render_filings', exc)
    try:
        with st.spinner("Reading saved filings..."):
            events = helper.recent_events(cik_map, tickers, days_back=days,
                                          allow_fetch=fetch, limit=40 if fetch else None)
    except Exception as exc:
        st.warning(f"The filings could not be read: {exc}")
        return
    if events is None or events.empty:
        st.info("No saved filings in that window yet. Tick the box above to fetch a first batch "
                "from the SEC, or wait for the daily job.")
        return
    info = helper.summary(events)
    by_kind = info.get("by_kind", {}) or {}
    c1, c2, c3 = st.columns(3)
    c1.metric("Filings", f"{len(events):,}")
    c2.metric("8-K events", f"{int(by_kind.get('8-K', 0)):,}")
    c3.metric("Insider trades", f"{int(by_kind.get('Form 4', 0)):,}")
    st.caption("Only the names with a saved SEC page are covered. A name with no filing here "
               "may still have filed; the cache is built in small batches.")
    show = events.copy()
    filing_cfg = {
        "Ticker": st.column_config.TextColumn("Sym", width="small"),
        "Date": st.column_config.TextColumn("Date", width="small"),
        "Form": st.column_config.TextColumn("Form", width="small"),
        "Item": st.column_config.TextColumn("Item", width="small"),
        "Description": st.column_config.TextColumn("What happened", width="medium"),
        "Level": st.column_config.TextColumn("Level", width="small"),
    }
    if "Link" in show.columns:
        filing_cfg["Link"] = st.column_config.LinkColumn("Filing", width="small",
                                                         display_text="Open filing")
    st.dataframe(show, width="stretch", hide_index=True, column_config=filing_cfg)
    _swipe_hint()


def render_test_leaders(df: pd.DataFrame) -> None:
    """Plain-English page: where each test stands, the top five, and the overlap."""
    fig = app_figures()
    if not fig:
        st.warning("The number file is missing (data/figures.json). Run tools/build_figures.py. "
                   "The page still ranks names, but it cannot quote a measured result.")
    st.markdown("### What each test has proved, and what it has not")
    st.caption(f"{len(LEADER_TESTS)} tests, each ranked inside today's scan. Some rows use a "
               "close stand-in where the app lacks the exact tested input; the proof line "
               "names the tested version. The spread beside a test comes from the last full "
               "test run: best fifth, held one year, after 10 basis "
               f"points a side, on {_fig_text(fig, 'panel_rows')} large-cap row-years and "
               f"{_fig_text(fig, 'mid_rows')} mid-cap row-years. No test has a corrected chance "
               "under 5% of being luck, so treat this as a short list to study, not a buy signal. "
               f"A test counts as an edge only at {WORKS_FLOOR:.1f} points or more a year.")
    filled = {}
    for col in ("Ohlson O", "Altman Z", "GP/Assets %"):
        if col in df.columns:
            filled[col] = int(pd.to_numeric(df[col], errors="coerce").notna().sum())
    if filled:
        st.caption("Data filled today: " + ", ".join(f"{k} {v} of {len(df)}" for k, v in filled.items())
                   + ". A test that needs a missing number is hidden instead of guessed.")
    if fig:
        fn = factor_check_numbers() or {}
        alpha_txt = fn.get("alpha", _fig_text(fig, "alpha_pct") + "%")
        t_txt = fn.get("t", "not read")
        if fn.get("p") is not None:
            stat_txt = f"two-sided p {fn['p']:.3f}"
            if fn.get("dof") is not None:
                stat_txt += f" with {fn['dof']} degrees of freedom"
            if fn.get("clears"):
                verdict_txt = ("which clears the 5% bar in this sample: evidence that the mix "
                               "adds value over a simple factor portfolio, though one sample "
                               "is not proof by itself")
            else:
                verdict_txt = ("which does not clear the 5% bar: it is not proof that the mix "
                               "adds value over a simple factor portfolio")
        else:
            stat_txt = "its p-value was not reported"
            verdict_txt = "so the page does not claim the alpha is outside the noise"
        st.caption(f"Against the index fund: the four-signal mix earned "
                   f"{_fig_text(fig, 'four_signal_return')}% a year against "
                   f"{_fig_text(fig, 'index_return_pct')}% for the S&P 500 index. After the six "
                   f"Fama-French and momentum factors are removed, the alpha is "
                   f"{alpha_txt} a year with t {t_txt}, {stat_txt}, {verdict_txt}. The same "
                   f"mix adds {_fig_text(fig, 'four_signal_big')} points in large caps but only "
                   f"{_fig_text(fig, 'four_signal_mid')} on mid-caps.")
        st.caption(f"The configuration that holds best in both universes is "
                   f"{fig.get('best_method', 'not measured')}, at "
                   f"{_fig_text(fig, 'best_spread_big')} points in large caps and "
                   f"{_fig_text(fig, 'best_spread_mid')} in mid-caps. Chosen by a fixed rule: "
                   f"{fig.get('best_rule', 'the higher of the two weaker spreads')}. The best of "
                   f"the whole grid is {fig.get('search_best_method', 'not measured')} at "
                   f"{_fig_text(fig, 'search_best_big')} large caps and "
                   f"{_fig_text(fig, 'search_best_mid')} mid-caps, but that pick carries the "
                   f"correction for {_fig_text(fig, 'methods_tried')} methods and does not carry "
                   f"over. The method frozen for the forward record stays the four-signal mix.")
        st.caption(f"Three checks on the frozen method: {fig.get('walk_forward_windows_passed', 0)} "
                   f"of {fig.get('walk_forward_windows_total', 2)} frozen-weight windows pass, and "
                   f"the chance it clears the deflation bar is "
                   f"{_fig_text(fig, 'deflated_prob_pct')}%, under the 95% bar. So this is a "
                   "ranking aid, not a proven edge.")
        st.caption(f"Fundamentals come from the latest filing, not a point-in-time feed. A check of "
                   f"{_fig_text(fig, 'pit_rows_checked')} company-years found "
                   f"{_fig_text(fig, 'pit_change_5_pct')}% changed by more than 5% after the first "
                   f"filing. The changes go both ways, so the backtest carries a small, "
                   f"two-way uncertainty.")

    # A pooled rank compares a 2010 name with a 2025 name, which no live screen
    # can do. The four numbers come from reports/robustness.md through the one
    # reader in tools/method_ui.py, so this line and the method page cannot show
    # two different pairs after a rerun.
    _mu = _helper("method_ui")
    _note = (_mu.pooled_rank_note() if _mu is not None
             else "The ranking puts every company-year together: a name from the first year is "
                  "ranked against a name from the last year. reports/robustness.md holds the "
                  "year-by-year numbers beside the pooled ones.")
    st.caption("Every spread on this page comes from that ranking. " + _note)

    per_test, board, counts = leader_tables(df)
    if not per_test:
        st.info("Run a scan first. The page needs the scan results to rank.")
        return
    if len(per_test) < len(LEADER_TESTS):
        shown = {t["name"] for t in per_test}
        hidden = [spec["name"] for spec in LEADER_TESTS if spec["name"] not in shown]
        st.caption(f"{len(per_test)} of {len(LEADER_TESTS)} tests have enough numbers in this "
                   f"scan. Not shown today: {', '.join(hidden)}.")

    if not board.empty:
        st.markdown("#### Names that appear in more than one top ten")
        st.caption("A name on several lists passes several different ideas at once. That is worth "
                   "more than a high score on one list.")
        st.bar_chart(board.head(12).set_index("Ticker")["Tests"])
        st.dataframe(board, width="stretch", hide_index=True,
                     column_config={"Price": st.column_config.NumberColumn(format="$%.2f"),
                                    "Composite Score": st.column_config.NumberColumn(format="%.1f")})
        _swipe_hint()
    else:
        st.caption("No name is in more than one top ten today.")

    kept = [b for b in per_test if b.get("verdict") == "kept"]
    unmeasured = [b for b in per_test if b.get("verdict") == "unmeasured"]
    failed = [b for b in per_test if b.get("verdict") not in ("kept", "unmeasured")]
    st.markdown(f"#### {len(kept)} tests that beat the average member in both universes")
    for block in kept:
        st.markdown(f"#### {block['name']}")
        st.caption(_plain_test_line(block))
        st.caption(f"**How we tested it:** {block['proof']}")
        st.dataframe(block["rows"], width="stretch", hide_index=True,
                     column_config={"Price": st.column_config.NumberColumn(format="$%.2f"),
                                    "Score": st.column_config.NumberColumn(format="%.0f")})
        _swipe_hint()

    if failed:
        st.markdown(f"#### {len(failed)} tests with no edge in our data")
        st.caption("Kept on the page so you can see the names each one likes. The line under "
                   "each test is what it earned in our two test universes, after costs. A test "
                   "that works in only one of the two is listed here, not above.")
        for block in failed:
            st.markdown(f"#### {block['name']}")
            st.caption(_plain_test_line(block))
            st.caption(f"**How we tested it:** {block['proof']}")
            st.dataframe(block["rows"], width="stretch", hide_index=True,
                         column_config={"Price": st.column_config.NumberColumn(format="$%.2f"),
                                        "Score": st.column_config.NumberColumn(format="%.0f")})
            _swipe_hint()

    if unmeasured:
        st.markdown(f"#### {len(unmeasured)} tests we have not measured yet")
        st.caption("No saved result covers these tests, so nothing here says whether they work. "
                   "They are listed so you can see the names each one likes, not as a verdict.")
        for block in unmeasured:
            st.markdown(f"#### {block['name']}")
            st.caption(_plain_test_line(block))
            st.caption(f"**How we tested it:** {block['proof']}")
            st.dataframe(block["rows"], width="stretch", hide_index=True,
                         column_config={"Price": st.column_config.NumberColumn(format="$%.2f"),
                                        "Score": st.column_config.NumberColumn(format="%.0f")})
            _swipe_hint()

    if not board.empty:
        st.markdown("#### The strongest names in detail")
        for _, r in board.head(5).iterrows():
            with st.expander(f"{r['Ticker']} — on {int(r['Tests'])} lists"):
                st.caption(f"{r['Company']} · {r['Status']} · action: {r['Action']}")
                st.dataframe(pd.DataFrame([
                    ["Price", f"${_fmt_value(_num(r['Price']), '')}", "", "what you pay today"],
                    ["Price / book", _fmt_value(_num(r.get('P/B')), 'x'), _lean(r.get('P/B'), "pb"),
                     "under 1.5 is cheap against the assets"],
                    ["Shareholder yield", _fmt_value(_num(r.get('Shareholder Yield %')), '%'),
                     _lean(r.get('Shareholder Yield %'), "yield"), "cash paid to owners each year"],
                    ["Free cash flow / EV", _fmt_value(_num(r.get('FCF/EV %')), '%'),
                     _lean(r.get('FCF/EV %'), "fcf"), "cash the business makes against its price"],
                    ["Altman Z", _fmt_value(_num(r.get('Altman Z')), ''),
                     _lean(r.get('Altman Z'), "z"), "above 3 is safe"],
                    ["Ohlson O", _fmt_value(_num(r.get('Ohlson O')), ''),
                     _lean(r.get('Ohlson O'), "o"), "below -3.2 is safe"],
                    ["ROIC spread", _fmt_value(_num(r.get('ROIC Spread %')), '%'),
                     _lean(r.get('ROIC Spread %'), "roic"), "return above the cost of money"],
                ], columns=["Number", "Value", "Lean", "What it means"]), width="stretch", hide_index=True)
                _swipe_hint()
                prof = _name_profile(df, str(r["Ticker"]))
                if not prof.empty:
                    st.caption("How it ranks in today's scan (0 = worst, 100 = best)")
                    st.bar_chart(prof)
                st.markdown(f"**Should you look at {r['Ticker']}?** {_name_verdict(r, prof)}")
                rank = _helper("industry_rank")
                if rank is not None:
                    try:
                        line = rank.sentence(df, str(r["Ticker"]))
                    except Exception as exc:
                        _swallow('render_test_leaders', exc)
                        line = ""
                    if line:
                        st.caption(f"**Against its own industry:** {line}")

    _render_forward_record()


def get_top_value_quality(df: pd.DataFrame, top_n: int = 3) -> pd.DataFrame:
    """Top passers of the value and quality check, by points, then score."""
    rows = []
    for _, r in df.iterrows():
        try:
            _, pts, top, verdict = value_quality_score(r)
        except Exception as exc:
            _swallow('get_top_value_quality', exc)
            continue
        if top // 2 < 6:  # Good or Strong needs 6 of the 7 checks (see verdict)
            continue
        rows.append({"Ticker": r.get("Ticker"), "Price": r.get("Price"),
                     "Composite Score": r.get("Composite Score"),
                     "Status": r.get("Status"), "Test Record": r.get("Test Record"),
                     "Industry": r.get("Industry"), "Company": r.get("Company"),
                     "VQ Points": pts, "VQ Top": top, "Verdict": verdict})
    if not rows:
        return pd.DataFrame()
    # Rank by the share of the available checks, not the raw points: a name with
    # four known checks can reach 8 points, so raw points would put thin data
    # above a name that passed more checks out of seven.
    out = pd.DataFrame(rows)
    out["_share"] = out["VQ Points"] / out["VQ Top"].replace(0, np.nan)
    out = out.sort_values(
        by=["_share", "VQ Points", "Composite Score"], ascending=[False, False, False]
    ).head(top_n).copy()
    out = out.drop(columns=["_share"])
    out["Test Rating"] = out["VQ Points"].astype(str) + "/" + out["VQ Top"].astype(str)
    out.insert(0, "Test Rank", range(1, len(out) + 1))
    return out


def scan_value_quality_rank(df: pd.DataFrame, top_n: int = 10) -> pd.DataFrame:
    """Rank the whole scan on six signals, each scored against the others.

    Old-style tests use fixed cut-offs. This method puts every stock on a
    0-100 scale against today's scan, so a quiet market and a cheap market
    score the same. It needs all six numbers.

    The F-score uses the real 0-9 number and accruals use the real accruals %,
    because those are the signals the tests were run on. A saved scan from before
    those columns existed carries only the 0/1/2 opinion band; the band is then
    used and the page says so. This ranking is not the frozen four-signal mix:
    that mix holds book/market, gross profit/assets, accruals and Ohlson O, and
    its measured result is in data/figures.json. Rank, do not treat as a promise.
    """
    if df is None or df.empty:
        return pd.DataFrame()
    pb = pd.to_numeric(df.get("P/B"), errors="coerce")
    ev = pd.to_numeric(df.get("EV / EBIT"), errors="coerce")
    tb = df.get("Test Breakdown")
    tb = tb if tb is not None else pd.Series([None] * len(df), index=df.index)

    def _pts(name):
        return pd.to_numeric(tb.apply(lambda t: t.get(name) if isinstance(t, dict) else np.nan),
                             errors="coerce")

    def _col(name):
        if name in df.columns:
            return pd.to_numeric(df[name], errors="coerce")
        return pd.Series(np.nan, index=df.index)

    # 0/1/2 band -> 0/4.5/9, the same points scale as the real F-score.
    band_pio = _pts("Piotroski")
    band_acc = _pts("Accruals")
    sig = pd.DataFrame({
        "bm": np.where(pb > 0, 1.0 / pb, np.nan),
        "ey": np.where(ev > 0, 100.0 / ev, np.nan),
        "gpa": pd.to_numeric(df.get("GP/Assets %"), errors="coerce"),
        "f": _col("F-Score (0-9)").fillna(band_pio * 4.5),
        "ac": _col("Accruals %"),
        "ac_band": band_acc,
        "oh": pd.to_numeric(df.get("Ohlson O"), errors="coerce"),
    }, index=df.index)
    ok = sig[['bm', 'ey', 'gpa', 'f', 'oh']].dropna().index
    if len(ok) < 5:
        return pd.DataFrame()
    parts = sig.loc[ok]
    # Accruals: a bigger real percentage is worse, a bigger band score is better,
    # so each goes to its own percentile and the band fills where the % is absent.
    acc_pct = parts["ac"].rank(pct=True, ascending=False)
    acc_pct = acc_pct.fillna(parts["ac_band"].rank(pct=True))
    ok = acc_pct.dropna().index
    if len(ok) < 5:
        return pd.DataFrame()
    parts, acc_pct = parts.loc[ok], acc_pct.loc[ok]
    score = (
        parts["bm"].rank(pct=True) + parts["ey"].rank(pct=True)
        + parts["gpa"].rank(pct=True) + parts["f"].rank(pct=True)
        + acc_pct + parts["oh"].rank(pct=True, ascending=False)
    ) / 6.0 * 100.0
    out = df.loc[ok].copy()
    out["Method Score"] = score.round(1)
    out = out.sort_values("Method Score", ascending=False).head(top_n).copy()
    # The scan frame already has a Rank column: inserting a second one raises.
    out["Rank"] = range(1, len(out) + 1)
    return out


def build_test_top3_df(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for t_name in TEST_NAMES:
        top_t = get_top_passers_for_test(df, t_name, top_n=3)
        if not top_t.empty:
            top_t.insert(0, "Test Name", t_name)
            rows.append(top_t)
    if not rows:
        return pd.DataFrame()
    return pd.concat(rows, ignore_index=True)

def to_excel_bytes(df: pd.DataFrame, top10: pd.DataFrame) -> bytes:
    buf = io.BytesIO()
    skip_cols = {"Test Breakdown", "Forecaster Breakdown", "Institutional Breakdown",
                 "Quant Edge", "_ret_tail", "_fundamentals", "Fair Value Methods",
                 "Growth Inputs", "_risk", "Quality Parts", "Test Detail Breakdown"}
    export_cols = [c for c in df.columns if c not in skip_cols]
    top10_export = [c for c in top10.columns if c not in skip_cols]
    ind_df = build_industry_top10_df(df)
    test_df = build_test_top3_df(df)
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        _drop_empty_rows(df[df["Bucket"] == "Core Quality"][export_cols]).to_excel(
            writer, sheet_name="1_Core_Quality", index=False)
        _drop_empty_rows(df[df["Bucket"] != "Core Quality"][export_cols]).to_excel(
            writer, sheet_name="2_Tactical_Cyclical", index=False)
        _drop_empty_rows(top10[top10_export]).to_excel(
            writer, sheet_name="3_Top10_Portfolio", index=False)
        if "Is International" in df.columns:
            intl_df = _drop_empty_rows(df[df["Is International"] == "Yes"][export_cols])
            if not intl_df.empty:
                intl_df.to_excel(writer, sheet_name="4_International_ADRs", index=False)
        if not ind_df.empty:
            ind_cols = ["Ind Rank", "Industry"] + [c for c in export_cols if c != "Industry"]
            _drop_empty_rows(ind_df[ind_cols]).to_excel(
                writer, sheet_name="5_Top10_By_Industry", index=False)
        if not test_df.empty:
            test_cols = ["Test Name", "Test Rank", "Test Rating"] + export_cols
            _drop_empty_rows(test_df[test_cols]).to_excel(
                writer, sheet_name="6_Top3_Test_Passers", index=False)
        _drop_empty_rows(df[export_cols]).to_excel(
            writer, sheet_name="7_Full_Universe", index=False)
    return buf.getvalue()

def render_corridor_and_trend(item_data):
    px_now = _num(item_data.get("Price"))
    hi_52 = _num(item_data.get("52W High"))
    lo_52 = _num(item_data.get("52W Low"))
    dma_val = _num(item_data.get("200-DMA"))
    _trend = item_data.get("200 Trend")
    if _trend:
        trend_txt = str(_trend)
    elif np.isfinite(px_now) and np.isfinite(dma_val):
        trend_txt = "Above 200-DMA" if px_now >= dma_val else "Below 200-DMA"
    else:
        trend_txt = "N/A (200-DMA unavailable)"
    is_bull = "Above" in trend_txt
    dma_txt = f"${dma_val:,.2f}" if np.isfinite(dma_val) else "N/A"
    px_txt = f"${px_now:,.2f}" if np.isfinite(px_now) else "N/A"

    st.markdown(
        f"**{item_data['Ticker']} — {item_data['Company']}** · {px_txt} · "
        f"<span style='color:{'#15803d' if is_bull else '#b45309'};font-weight:600;'>"
        f"{'▲' if is_bull else '▼'} {trend_txt} (200-DMA: {dma_txt})</span>",
        unsafe_allow_html=True,
    )

    _px = px_now
    if (np.isfinite(_px) and np.isfinite(lo_52) and np.isfinite(hi_52) and hi_52 > lo_52):
        pos_pct = int(np.clip(((_px - lo_52) / (hi_52 - lo_52)) * 100, 0, 100))
        st.progress(
            pos_pct / 100.0,
            text=f"52W Position: {pos_pct}% (Low ${lo_52:,.2f} ── Buy {_money(item_data.get('Safe Buy / Stop'))} [{item_data.get('Status', 'N/A')}] ── High ${hi_52:,.2f})",
        )
    else:
        lo_txt = f"${lo_52:,.2f}" if np.isfinite(lo_52) else "N/A"
        hi_txt = f"${hi_52:,.2f}" if np.isfinite(hi_52) else "N/A"
        st.caption(f"52W range unavailable (Low {lo_txt} ── "
                   f"Buy {_money(item_data.get('Safe Buy / Stop'))} "
                   f"[{item_data.get('Status', 'N/A')}] ── High {hi_txt})")

def render_fair_value_methods(item_data):
    """Show every fair-value method. The score uses the median of the 'Yes' rows."""
    rows = item_data.get("Fair Value Methods") if "Fair Value Methods" in item_data else None
    if not isinstance(rows, list) or not rows:
        return
    fair = _num(item_data.get("Fair Value"))
    used = [r["Value"] for r in rows
            if r.get("In median") == "Yes" and pd.notna(r.get("Value"))]
    spread = ((max(used) - min(used)) / fair * 100.0
              if len(used) >= 2 and np.isfinite(fair) and fair > 0 else np.nan)
    st.markdown(f"**💰 Fair value by method** — {item_data.get('Valuation Model', '')}")
    c1, c2, c3 = st.columns(3)
    c1.metric("Fair value (median)", _money(fair))
    c2.metric("Safe buy", _money(item_data.get("Safe Buy / Stop")))
    c3.metric("Spread between methods", f"{spread:.0f}%" if np.isfinite(spread) else "N/A")
    st.dataframe(pd.DataFrame(rows), width="stretch", hide_index=True,
                 column_config={"Value": st.column_config.NumberColumn("Value", format="$%.2f")})
    st.caption("The score and the buy zone use the median of the methods marked 'Yes'. "
               "With an even number of methods the median is the average of the middle two, "
               "so the highest and the lowest value do not set it. A wide spread means the "
               "value is less certain. Rows marked 'reference only' never enter the median.")
    gi = item_data.get("Growth Inputs") if "Growth Inputs" in item_data else None
    if isinstance(gi, dict) and gi:
        st.caption("**Growth inputs** — " + " · ".join(
            f"{k}: {_pct(v)}" for k, v in gi.items()))


KEY_NUMBER_FIELDS = [
    ("Quality score (0-100)", "Quality Score", ""),
    ("Price", "Price", "$"),
    ("52-week high", "52W High", "$"),
    ("52-week low", "52W Low", "$"),
    ("200-day average", "200-DMA", "$"),
    ("P/E", "P/E", "x"),
    ("P/B", "P/B", "x"),
    ("EV / EBIT", "EV / EBIT", "x"),
    ("FCF / EV", "FCF/EV %", "%"),
    ("ROE", "ROE %", "%"),
    ("ROIC spread", "ROIC Spread %", "%"),
    ("ROIIC", "ROIIC %", "%"),
    ("Owner EPS", "Owner EPS", "$"),
    ("Interest cover", "Interest Cov", "x"),
    ("12-1 momentum", "12-1M Mom %", "%"),
    ("Asset growth", "Asset Gr %", "%"),
    ("Cash conversion", "Cash Conv %", "%"),
    ("EPS growth", "EPS Growth %", "%"),
    ("Current ratio", "Current Ratio", "x"),
    ("Payout ratio", "Payout %", "%"),
    ("Debt / equity", "Debt / Equity", "x"),
    ("Net cash per share", "Net Cash / Sh ($)", "$"),
    # Same numerator as the score's accruals test, but divided by the year-end
    # assets that the panel signal uses, so the label says which one it is.
    ("Accruals % (year-end assets)", "Accruals %", "%"),
    ("Altman Z", "Altman Z", ""),
    ("Stock pay / operating cash", "SEC SBC %", "%"),
    ("3-year revenue growth", "3Y Revenue Growth %", "%"),
    ("Beta", "Beta", ""),
    ("Dividend yield", "Div Yield %", "%"),
    ("3-year volatility", "3Y Vol %", "%"),
    ("Short % of float", "Short % Float", "%"),
    ("Days to cover", "Days to Cover", ""),
]


def _fmt_value(v, unit: str) -> str:
    x = _num(v)
    if not np.isfinite(x):
        return "N/A"
    if unit == "$":
        return f"${x:,.2f}"
    if unit == "%":
        return f"{x:,.1f}%"
    if unit == "x":
        return f"{x:,.2f}x"
    return f"{x:,.2f}"


def _api_json(url: str, params: dict, timeout: int = 10, issues: list | None = None):
    """GET a JSON API. Any failure returns None and adds one short reason to `issues`."""
    host = url.split("/")[2]
    try:
        r = requests.get(url, params=params, timeout=timeout)
    except Exception:
        if issues is not None:
            issues.append(f"{host}: network error")
        return None
    if r.status_code != 200:
        reason = {401: "key rejected", 403: "plan does not include this endpoint",
                  404: "endpoint not found", 429: "daily limit hit"}.get(
                      r.status_code, f"HTTP {r.status_code}")
        if issues is not None:
            issues.append(f"{host}: {reason}")
        return None
    try:
        body = r.json()
    except Exception:
        if issues is not None:
            issues.append(f"{host}: reply was not JSON")
        return None
    if isinstance(body, dict):
        bad = body.get("error") or body.get("Error Message") or body.get("message")
        if bad:
            if issues is not None:
                text = bad.get("message") if isinstance(bad, dict) else str(bad)
                issues.append(f"{host}: {str(text)[:80]}")
            return None
    return body


def _bq_estimate_rows(payload) -> list:
    """The estimate rows inside a Business Quant reply, whatever the nesting.

    The reply wraps its rows in `data`, and `data` holds an annual and a quarterly
    section. This walks the tree and keeps every dict with a numeric
    `value_estimate` and a period, so a change in the nesting cannot empty the panel.
    """
    data = payload.get("data") if isinstance(payload, dict) else payload
    rows, stack = [], [data]
    while stack:
        node = stack.pop()
        if isinstance(node, dict):
            if np.isfinite(_num(node.get("value_estimate"))) and node.get("period"):
                rows.append(node)
            else:
                stack.extend(node.values())
        elif isinstance(node, list):
            stack.extend(node)
    return rows


def analyst_source_keys() -> dict:
    """Which outside data sources have a key on this deployment."""
    return {name: get_secret_default(env, "").strip()
            for name, env in (("FMP", "FMP_API_KEY"), ("Finnhub", "FINNHUB_API_KEY"),
                              ("Business Quant", "BUSINESSQUANT_API_KEY"))}


def _pick_num(items, names):
    """First numeric value found under any of `names` in a dict."""
    if not isinstance(items, dict):
        return np.nan
    for n in names:
        x = _num(items.get(n))
        if np.isfinite(x):
            return float(x)
    return np.nan


@st.cache_data(ttl=86400, show_spinner=False)
def analyst_snapshot(ticker: str, key_signature: str = "") -> dict:
    """Analyst estimates, targets, ratings and insider trades for one ticker.

    Three optional sources: FMP (estimates, targets, ratings), Finnhub (recommendation
    trends, insider trades, earnings surprises) and Business Quant (estimates). Each
    call is skipped when its key is absent. Every value keeps its source label and its
    as-of date; a value that a source did not return is left empty, never filled in.

    `key_signature` only names the sources that have a key. It is part of the cache
    key, so a key you add now takes effect at once instead of after the 24-hour cache.
    """
    keys = analyst_source_keys()
    out = {"ticker": ticker, "sources": [k for k, v in keys.items() if v], "errors": [],
           "rows": [], "estimates": {}, "cross_check": None}

    def row(label, value, unit, source, as_of=""):
        if np.isfinite(_num(value)):
            # Whole numbers are counts: do not print them as 1.00.
            text = (f"{int(value):,}" if (not unit and float(value).is_integer())
                    else _fmt_value(value, unit))
            out["rows"].append({"Metric": label, "Value": text,
                                "Source": source, "As of": as_of})

    if keys.get("FMP"):
        est = _api_json("https://financialmodelingprep.com/stable/analyst-estimates",
                        {"symbol": ticker, "period": "annual", "limit": 8, "apikey": keys["FMP"]},
                        issues=out["errors"])
        if isinstance(est, list) and est:
            today = pd.Timestamp.today().normalize()
            future = sorted([e for e in est if isinstance(e, dict) and e.get("date")
                             and pd.Timestamp(e["date"]) > today], key=lambda e: e["date"])
            if future:
                e = future[0]
                row(f"EPS estimate, FY {str(e['date'])[:4]}", _pick_num(e, ["epsAvg", "eps"]), "$",
                    "FMP", str(e["date"]))
                row("Analysts giving that estimate", _pick_num(e, ["numAnalystsEps", "numAnalysts"]),
                    "", "FMP", str(e["date"]))
                out["estimates"]["FMP"] = (str(e["date"])[:4],
                                           _pick_num(e, ["epsAvg", "eps"]))
        else:
            out["errors"].append("FMP estimates unavailable")
        tgt = _api_json("https://financialmodelingprep.com/stable/price-target-consensus",
                        {"symbol": ticker, "apikey": keys["FMP"]}, issues=out["errors"])
        if isinstance(tgt, list) and tgt and isinstance(tgt[0], dict):
            t = tgt[0]
            row("Analyst price target", _pick_num(t, ["targetConsensus", "targetMedian"]), "$", "FMP")
            row("Target range low", _pick_num(t, ["targetLow"]), "$", "FMP")
            row("Target range high", _pick_num(t, ["targetHigh"]), "$", "FMP")
        else:
            out["errors"].append("FMP price target unavailable")
        rat = _api_json("https://financialmodelingprep.com/stable/ratings-historical",
                        {"symbol": ticker, "limit": 6, "apikey": keys["FMP"]},
                        issues=out["errors"])
        if isinstance(rat, list) and rat and isinstance(rat[0], dict):
            r0 = rat[0]
            text = str(r0.get("rating") or r0.get("ratingRecommendation") or "").strip()
            if text:
                out["rows"].append({"Metric": "Latest analyst rating", "Value": text,
                                    "Source": "FMP", "As of": str(r0.get("date", ""))})
                if len(rat) >= 2 and isinstance(rat[-1], dict):
                    old_txt = str(rat[-1].get("rating") or rat[-1].get("ratingRecommendation") or "").strip()
                    if old_txt and old_txt.lower() != text.lower():
                        out["rows"].append({
                            "Metric": f"Rating change since {str(rat[-1].get('date', ''))[:10]}",
                            "Value": f"{old_txt} -> {text}",
                            "Source": "FMP", "As of": str(r0.get("date", "")),
                        })

    if keys.get("Finnhub"):
        rec = _api_json("https://finnhub.io/api/v1/stock/recommendation",
                        {"symbol": ticker, "token": keys["Finnhub"]}, issues=out["errors"])
        if isinstance(rec, list) and rec:
            rec = sorted([r for r in rec if isinstance(r, dict)], key=lambda r: str(r.get("period", "")))
            def pos(r):
                b = _num(r.get("strongBuy")) + _num(r.get("buy"))
                tot = b + _num(r.get("hold")) + _num(r.get("sell")) + _num(r.get("strongSell"))
                return (b / tot * 100.0, tot) if (np.isfinite(b) and np.isfinite(tot) and tot > 0) else (np.nan, np.nan)
            p_now, n_now = pos(rec[-1])
            old_i = max(0, len(rec) - 4)
            p_old, _ = pos(rec[old_i])
            row("Analysts positive", p_now, "%", "Finnhub", str(rec[-1].get("period", "")))
            if np.isfinite(p_now) and np.isfinite(p_old) and old_i != len(rec) - 1:
                # Name the month actually compared: a new ticker may have only two
                # rows, and calling that "over 3 months" would be a false label.
                row(f"Change in positive share since {str(rec[old_i].get('period', ''))}",
                    p_now - p_old, "%", "Finnhub", str(rec[-1].get("period", "")))
            row("Analysts covering", n_now, "", "Finnhub", str(rec[-1].get("period", "")))
        # Give Finnhub the date window: its free plan needs it to return rows.
        end_day = pd.Timestamp.today().normalize()
        ins = _api_json("https://finnhub.io/api/v1/stock/insider-transactions",
                        {"symbol": ticker, "token": keys["Finnhub"],
                         "from": (end_day - pd.Timedelta(days=180)).date().isoformat(),
                         "to": end_day.date().isoformat()}, issues=out["errors"])
        data = ins.get("data") if isinstance(ins, dict) else None
        if isinstance(data, list) and data:
            dates = [pd.Timestamp(d.get("transactionDate")) for d in data
                     if isinstance(d, dict) and d.get("transactionDate")]
            if dates:
                end = max(dates)
                start = end - pd.Timedelta(days=90)
                window = [d for d in data if d.get("transactionDate")
                          and start <= pd.Timestamp(d["transactionDate"]) <= end]
                buys = sum(1 for d in window if _num(d.get("change")) > 0)
                sells = sum(1 for d in window if _num(d.get("change")) < 0)
                net = sum(_num(d.get("change")) for d in window if np.isfinite(_num(d.get("change"))))
                row("Insider buys, last 90 days", buys, "", "Finnhub", end.date().isoformat())
                row("Insider sells, last 90 days", sells, "", "Finnhub", end.date().isoformat())
                row("Insider net shares, last 90 days", net, "", "Finnhub", end.date().isoformat())
        sur = _api_json("https://finnhub.io/api/v1/stock/earnings",
                        {"symbol": ticker, "token": keys["Finnhub"]}, issues=out["errors"])
        if isinstance(sur, list) and sur:
            q = sorted([x for x in sur if isinstance(x, dict)], key=lambda x: str(x.get("period", "")))[-4:]
            beat = [x for x in q if np.isfinite(_num(x.get("actual"))) and np.isfinite(_num(x.get("estimate")))
                    and _num(x["actual"]) > _num(x["estimate"])]
            if q:
                out["rows"].append({"Metric": f"Earnings beats, last {len(q)} quarters",
                                    "Value": f"{len(beat)} of {len(q)}", "Source": "Finnhub",
                                    "As of": str(q[-1].get("period", ""))})

    if keys.get("Business Quant"):
        bq = _api_json("https://data.businessquant.com/estimates",
                       {"ticker": ticker, "mode": "eps", "api_key": keys["Business Quant"]},
                       issues=out["errors"])
        rows_all = _bq_estimate_rows(bq)
        forward = [r for r in rows_all
                   if str(r.get("data_type", "")).lower() == "estimate"]
        annual = sorted([r for r in forward
                         if not str(r.get("period", "")).upper().startswith("Q")],
                        key=lambda r: str(r.get("period", "")))
        quarter = sorted([r for r in forward
                          if str(r.get("period", "")).upper().startswith("Q")],
                         key=lambda r: _num(r.get("sno"), 0.0))
        if annual:
            e = annual[0]
            row(f"Business Quant EPS estimate, FY {e.get('period')}", e.get("value_estimate"),
                "$", "Business Quant")
            row("Business Quant estimate high", e.get("high_estimate"), "$", "Business Quant")
            row("Business Quant estimate low", e.get("low_estimate"), "$", "Business Quant")
            out["estimates"]["Business Quant"] = (str(e.get("period")),
                                                  _num(e.get("value_estimate")))
        if quarter:
            q = quarter[0]
            row(f"Business Quant EPS estimate, {q.get('period')}", q.get("value_estimate"),
                "$", "Business Quant")
        if not annual and not quarter:
            out["errors"].append("Business Quant estimates unavailable")
        # Reported rows come in the same reply, so the beat rate costs no extra call.
        quarters = sorted([r for r in rows_all
                           if str(r.get("data_type", "")).lower() == "reported"
                           and str(r.get("period", "")).upper().startswith("Q")],
                          key=lambda r: _num(r.get("sno"), 0.0))[-4:]
        graded = [r for r in quarters if np.isfinite(_num(r.get("value_reported")))
                  and np.isfinite(_num(r.get("value_estimate")))]
        if graded:
            beats = sum(1 for r in graded
                        if _num(r.get("value_reported")) > _num(r.get("value_estimate")))
            out["rows"].append({"Metric": f"Earnings beats, last {len(graded)} quarters",
                                "Value": f"{beats} of {len(graded)}", "Source": "Business Quant",
                                "As of": str(graded[-1].get("period", ""))})

    # Cross-check: next-year EPS from two sources. Compare only the same fiscal
    # year, because two different years can look like disagreement.
    by_year: dict = {}
    for src, (year, val) in out["estimates"].items():
        if year and np.isfinite(_num(val)):
            by_year.setdefault(str(year), {})[src] = _num(val)
    shared = {y: d for y, d in by_year.items() if len(d) >= 2}
    if shared:
        year, pair = sorted(shared.items())[-1]
        vals = list(pair.values())
        mean = float(np.mean(vals))
        spread = (max(vals) - min(vals)) / abs(mean) * 100.0 if mean else np.nan
        if np.isfinite(spread):
            read = "agree" if spread <= 10 else ("near" if spread <= 25 else "differ")
            label = f"Cross-check, FY {year} EPS ({spread:.1f}% apart, {read})"
        else:
            read, label = "not comparable", f"Cross-check, FY {year} EPS"
        out["rows"].append({"Metric": label,
                            "Value": " · ".join(f"{k} {v:,.2f}" for k, v in pair.items()),
                            "Source": "cross-check", "As of": ""})
        out["cross_check"] = {"year": year, "sources": len(pair),
                              "spread": spread, "read": read}
    elif len(by_year) >= 2:
        out["rows"].append({
            "Metric": "Cross-check, next-year EPS (different fiscal years)",
            "Value": " · ".join(f"{src} FY {y} {v:,.2f}"
                                for src, (y, v) in out["estimates"].items()),
            "Source": "cross-check", "As of": ""})


    if not out["rows"] and not keys.get("FMP") and not keys.get("Finnhub") and not keys.get("Business Quant"):
        out["errors"].append("No outside key set")
    return out


def render_analyst_view(item_data):
    """Outside analyst and insider data, with the source and date of every value."""
    ticker = item_data.get("Ticker")
    if not ticker:
        return
    keys = analyst_source_keys()
    configured = [k for k, v in keys.items() if v]
    st.markdown("**🏦 Analyst and insider data**")
    if not configured:
        st.caption("No outside source is set. Add FMP_API_KEY, FINNHUB_API_KEY or "
                   "BUSINESSQUANT_API_KEY in Streamlit Secrets to fill this panel. "
                   "The score does not use these fields.")
        return
    snap = analyst_snapshot(str(ticker), ",".join(configured))
    counts = {}
    for r in snap.get("rows", []):
        counts[r.get("Source", "")] = counts.get(r.get("Source", ""), 0) + 1
    st.dataframe(pd.DataFrame([
        {"Source": name, "Key": "set" if keys[name] else "missing",
         "Values shown": counts.get(name, 0),
         "State": ("working" if counts.get(name, 0)
                   else ("no value returned" if keys[name] else "no key"))}
        for name in keys]), width="stretch", hide_index=True)
    cc = snap.get("cross_check")
    if cc:
        st.caption(f"Agreement: {cc['sources']} sources give an FY {cc['year']} EPS that is "
                   f"{cc['spread']:.1f}% apart ({cc['read']}).")
    elif len(configured) >= 2:
        st.caption("Agreement: no two sources returned an EPS for the same fiscal year, "
                   "so there is nothing to cross-check yet.")
    else:
        st.caption("Agreement: a cross-check needs two sources. Add another key to compare.")
    if snap.get("rows"):
        st.dataframe(pd.DataFrame(snap["rows"]), width="stretch", hide_index=True)
        price = _num(item_data.get("Price"))
        tgt = next((_num(r["Value"].replace("$", "").replace(",", ""))
                    for r in snap["rows"] if r["Metric"] == "Analyst price target"), np.nan)
        if np.isfinite(tgt) and np.isfinite(price) and price > 0:
            st.caption(f"Target is {(tgt / price - 1) * 100:+.1f}% versus the price of ${price:,.2f}. "
                       "A target is one opinion with a date on it. It is not a forecast, and "
                       "this page does not test it.")
    else:
        st.caption(f"No data returned for {ticker} from {', '.join(configured)}. "
                   "Check the key, the daily limit, or the ticker format.")
    if snap.get("errors"):
        st.caption("Not available: " + "; ".join(snap["errors"]) + ".")
    st.caption(f"Sources in use: {', '.join(configured)}. Each value keeps its own date. "
               "These fields do not change the quality score or the buy rule.")


def value_quality_score(item_data):
    """(rows, points, top, verdict) for the value and quality check.

    The bands are the classic ones: Graham's P/B 1.5 and P/E 15, an 8% earnings
    yield on EV, Piotroski 7, Altman 3. Each row shows the number and the band it
    met, so a reader can disagree with the band and still use the number.
    """
    pb = _num(item_data.get("P/B"))
    ev_ebit = _num(item_data.get("EV / EBIT"))
    altman = _num(item_data.get("Altman Z"))
    scores = {str(r.get("Test")): str(r.get("Score")) for r in
              (item_data.get("Test Detail Breakdown") or [])}

    def tier(value, full, partial, unit="", label=""):
        v = _num(value)
        if not np.isfinite(v):
            return (label, "N/A", "no data", None)
        pts = 2 if v >= full else (1 if v >= partial else 0)
        return (label, _fmt_value(v, unit), f"{'>=' if pts == 2 else ('>=' if pts == 1 else '<')} "
                f"{_fmt_value(full if pts == 2 else partial, unit)}", pts)

    # The bands are on P/B and EV/EBIT, so the test uses those numbers directly.
    # Testing 1/P/B against 0.67 made P/B 1.5 a one-point row (1/1.5 = 0.6667),
    # while the band cell and the caption both said 1.5 is a full pass.
    # The points come from tools/scoring.py, where the edge cases are tested.
    # The value cell and the band cell must use one unit, or a reader compares
    # 1/P/B = 0.04 with "P/B > 3.0" and sees a contradiction.
    def pb_tier(value):
        v = _num(value)
        pts = pb_points(v)
        if pts is None:
            return ("Price / book (P/B)", "N/A", "no data", None)
        if v < 0:
            # A negative book value is a real reading and scores 0. "-1.00x"
            # beside "P/B > 3.0" would read as a band it missed for the wrong
            # reason, so the cells say what the number is.
            return ("Price / book (P/B)", "negative", "book value < 0", 0)
        return ("Price / book (P/B)", _fmt_value(v, "x"),
                "P/B <= 1.5" if pts == 2 else ("P/B <= 3.0" if pts == 1 else "P/B > 3.0"), pts)

    def ey_tier(value):
        v = _num(value)
        pts = ey_points(v)
        if pts is None:
            return ("Earnings yield on EV (1 / EV/EBIT)", "N/A", "no data", None)
        return ("Earnings yield on EV (1 / EV/EBIT)", _fmt_value(100.0 / v, "%"),
                "yield >= 8%" if pts == 2 else ("yield >= 5%" if pts == 1 else "yield < 5%"),
                pts)

    f_pts = None
    f_txt = scores.get("Piotroski", "")
    if "/" in f_txt:
        try:
            f_pts = int(float(f_txt.split("/")[0]))
        except ValueError as exc:
            _swallow('value_quality_score', exc)
            f_pts = None
    acc_pts = None
    acc_txt = scores.get("Accruals", "")
    if "/" in acc_txt:
        try:
            acc_pts = int(float(acc_txt.split("/")[0]))
        except ValueError as exc:
            _swallow('value_quality_score', exc)
            acc_pts = None

    # The 0-9 F-score is the number the caption promises. The 0-2 band is what
    # earns the points, so keep it beside the score and fall back to it when the
    # row has no F-score column. When the scan holds the score but not the band,
    # the score decides the band: a 7/9 company must not earn 0 points for a
    # number it does have.
    f_score = _num(item_data.get("F-Score (0-9)"))
    band_from_score = False
    if f_pts is None and np.isfinite(f_score):
        f_pts = 2 if f_score >= 7 else (1 if f_score >= 4 else 0)
        band_from_score = True
    if np.isfinite(f_score):
        f_show = f"{f_score:.0f}/9" + (f" (band {f_pts}/2)" if f_pts is not None else "")
    else:
        f_show = f"{f_pts}/2" if f_pts is not None else "N/A"
    if f_pts is None:
        f_band = "no data"
    elif band_from_score:
        f_band = (f">= 7 (from F-score)" if f_pts == 2 else
                  (f">= 4 (from F-score)" if f_pts == 1 else "< 4 (from F-score)"))
    else:
        # The band cell must match the points beside it. It used to say
        # "pass at 2/2" for a 1/2 row, which read as a full pass with 1 point.
        f_band = f"band {f_pts}/2"

    o = _num(item_data.get("Ohlson O"))
    if np.isfinite(o):
        o_pts = 2 if o <= -3.2 else (1 if o <= -1.0 else 0)
        ohlson_row = ("Ohlson O (lower is safer)", f"{o:.2f}",
                      "<= -3.20" if o_pts == 2 else ("<= -1.00" if o_pts == 1 else "> -1.00"),
                      o_pts)
    else:
        ohlson_row = ("Ohlson O (lower is safer)", "N/A", "no data", None)

    rows = [
        pb_tier(pb),
        ey_tier(ev_ebit),
        ("Piotroski F-score", f_show, f_band, f_pts),
        tier(altman, 3.0, 1.8, "", "Altman Z (safety)"),
        ohlson_row,
        tier(_num(item_data.get("Shareholder Yield %")), 4.0, 2.0, "%",
             "Shareholder yield (div + buyback)"),
        ("Accruals quality", f"{acc_pts}/2" if acc_pts is not None else "N/A",
         f"band {acc_pts}/2" if acc_pts is not None else "no data", acc_pts),
    ]
    known = [r[3] for r in rows if r[3] is not None]
    total = sum(known)
    top = 2 * len(known)
    if not known:
        verdict = "No value or quality data"
    elif len(known) < 4:
        verdict = "Too little data to judge"  # one or two numbers cannot carry a verdict
    elif len(known) < 6:
        # Four full rows out of seven is not evidence of strength. The caption
        # beside this verdict says 6 of 7 is the bar.
        verdict = "Too few checks to judge"
    elif total >= 0.8 * top:
        verdict = "Strong on value and quality"
    elif total >= 0.6 * top:
        verdict = "Good on value and quality"
    elif total >= 0.4 * top:
        verdict = "Mixed on value and quality"
    else:
        verdict = "Weak on value and quality"

    return rows, total, top, verdict


def render_value_verdict(item_data):
    """Show the value and quality check with its pass bands."""
    rows, total, top, verdict = value_quality_score(item_data)
    known = [r[3] for r in rows if r[3] is not None]
    st.markdown(f"**💵 Value and quality check — {verdict}** "
                f"({total} of {top} points, {len(known)} of 7 checks; Good or Strong needs 6)")
    st.dataframe(pd.DataFrame([{"Check": r[0], "Value": r[1], "Band": r[2],
                                "Points": "N/A" if r[3] is None else r[3]}
                               for r in rows]), width="stretch", hide_index=True)
    _fig = app_figures()
    st.caption("Bands: book-to-market 0.67 (P/B 1.5) and 0.33 (P/B 3); earnings yield 8% and 5%; "
               "Piotroski 7; Altman 3 and 1.8; Ohlson O -3.2 (3.9% distress) and -1.0; "
               "shareholder yield 4% and 2%. On "
               f"{_fig_text(_fig, 'panel_rows')} company-years, with delisted names included, "
               "the value-plus-quality subset (book/market, gross profit/assets, accruals, "
               f"Ohlson O) put the top fifth about {_fig_text(_fig, 'four_signal_mean')} points "
               "a year above the average member after costs, in "
               f"{_fig.get('four_signal_mean_years', 'N/A')} years. That is the mean of the "
               "yearly rows; all years together compound to "
               f"{_fig_text(_fig, 'four_signal_big')} points. After six tests the correction "
               f"makes p about {_fig_p(_fig, 'four_signal_p_adj6')}: a ranking aid, not a "
               "proven edge.")


# ==============================================================================
# DEEP HISTORY: many years of statements, the debt that is due, and a DCF you set
# ==============================================================================
# Everything here reads the saved SEC filing for one company. No value is
# estimated: a line the filing does not tag stays blank, and a missing year is
# an empty cell, not a zero.
DEBT_DUE_TAGS = [
    ("Next 12 months", ["LongTermDebtMaturitiesRepaymentsOfPrincipalInNextTwelveMonths",
                        "LongTermDebtMaturitiesRepaymentsOfPrincipalInRemainderOfFiscalYear"]),
    ("Year 2", ["LongTermDebtMaturitiesRepaymentsOfPrincipalInYearTwo"]),
    ("Year 3", ["LongTermDebtMaturitiesRepaymentsOfPrincipalInYearThree"]),
    ("Year 4", ["LongTermDebtMaturitiesRepaymentsOfPrincipalInYearFour"]),
    ("Year 5", ["LongTermDebtMaturitiesRepaymentsOfPrincipalInYearFive"]),
    ("After year 5", ["LongTermDebtMaturitiesRepaymentsOfPrincipalAfterYearFive",
                      "LongTermDebtMaturitiesRepaymentsOfPrincipalInRollingAfterYearFive"]),
]


def _pick_end(values: dict, end: str, days: int = 20) -> float:
    """The value filed at `end`, or at the closest period end within `days`.

    Revenue and the balance sheet can be tagged a few days apart (a 52/53-week
    year). Anything further apart is a different period, and stays missing.
    """
    if not values:
        return np.nan
    if end in values:
        return float(values[end])
    try:
        near = min(values, key=lambda e: abs((pd.Timestamp(e) - pd.Timestamp(end)).days))
        if abs((pd.Timestamp(near) - pd.Timestamp(end)).days) <= days:
            return float(values[near])
    except (TypeError, ValueError):
        return np.nan
    return np.nan


def _millions(x) -> float:
    v = _num(x)
    return round(v / 1e6, 1) if np.isfinite(v) else np.nan


@st.cache_data(ttl=86400, show_spinner=False)
def deep_history(cik: str, years: int = 15) -> dict:
    """Annual statement lines and the debt-due schedule from one saved 10-K set.

    Returns {} when the company has no cached filing. The history holds one row
    per fiscal year end, in millions. The debt table holds what the latest 10-K
    says is due in each of the next five years and after.
    """
    us = fetch_gaap_facts(str(cik).zfill(10)) if cik else {}
    if not us:
        return {}
    rev = annual_facts(us, ["Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax",
                            "SalesRevenueNet", "RevenueFromContractWithCustomerIncludingAssessedTax"])
    ni = annual_facts(us, ["NetIncomeLoss", "ProfitLoss"])
    cfo = annual_facts(us, ["NetCashProvidedByUsedInOperatingActivities"])
    capex = annual_facts(us, ["PaymentsToAcquirePropertyPlantAndEquipment"])
    assets = annual_facts(us, ["Assets"])
    equity = annual_facts(us, ["StockholdersEquity",
                               "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest"])
    # Several filers put their bonds under the capital-lease tag instead of
    # LongTermDebtNoncurrent, so the tag list covers both spellings.
    debt = annual_facts(us, ["LongTermDebtNoncurrent", "LongTermDebt",
                             "LongTermDebtAndCapitalLeaseObligations",
                             "LongTermDebtNoncurrentAndCapitalLeaseObligations"])
    ends = sorted(assets)[-years:]
    if not ends:
        return {}
    rows = []
    for end in ends:
        cfo_v, capex_v = _pick_end(cfo, end), _pick_end(capex, end)
        fcf = (cfo_v - abs(capex_v)) if (np.isfinite(cfo_v) and np.isfinite(capex_v)) else np.nan
        rows.append({
            "Fiscal year end": end,
            "Revenue, $m": _millions(_pick_end(rev, end)),
            "Net income, $m": _millions(_pick_end(ni, end)),
            "Operating cash flow, $m": _millions(cfo_v),
            "Capital spending, $m": _millions(abs(capex_v)) if np.isfinite(capex_v) else np.nan,
            "Free cash flow, $m": _millions(fcf),
            "Total assets, $m": _millions(_pick_end(assets, end)),
            "Equity, $m": _millions(_pick_end(equity, end)),
            "Long-term debt, $m": _millions(_pick_end(debt, end)),
        })
    debt_rows, debt_ends = [], []
    for label, tags in DEBT_DUE_TAGS:
        got = annual_facts(us, tags)
        if not got:
            continue
        end = max(got)
        debt_ends.append(end)
        debt_rows.append({"Due in": label, "Fiscal year": end,
                          "Amount, $m": round(float(got[end]) / 1e6, 1)})
    # One schedule, one filing: keep only the rows from the newest period end.
    debt_df = pd.DataFrame(debt_rows)
    debt_asof = ""
    if not debt_df.empty:
        debt_asof = max(debt_ends)
        debt_df = debt_df[debt_df["Fiscal year"] == debt_asof].reset_index(drop=True)
    return {"history": pd.DataFrame(rows), "debt": debt_df, "debt_asof": debt_asof}


# ------------------------------------------------------------------------------
# SEGMENTS AND COUNTRIES
# ------------------------------------------------------------------------------
# The reading rules live in tools/segment_parse.py, so they can be tested on a
# small made-up document. This part fetches the filing, keeps a small summary
# and draws it. Nothing here is estimated: a row the filing does not tag is not
# in the table, and a split that does not reconcile with revenue is left out.
SEGMENT_CACHE_DAYS = 30


def _ten_k_instance(cik: str) -> tuple[str, str]:
    """(url of the latest 10-K data file, its filing date) or ("", "")."""
    sub = sec_get(f"https://data.sec.gov/submissions/CIK{str(cik).zfill(10)}.json", timeout=20)
    if sub is None or sub.status_code != 200:
        return "", ""
    try:
        recent = sub.json().get("filings", {}).get("recent", {})
        for i, form in enumerate(recent.get("form", [])):
            if form != "10-K":          # an amendment can be partial, so skip 10-K/A
                continue
            acc = str(recent["accessionNumber"][i]).replace("-", "")
            primary = str(recent["primaryDocument"][i])
            stem = re.sub(r"\.html?$", "", primary)
            base = f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{acc}"
            return f"{base}/{stem}_htm.xml", str(recent.get("filingDate", [""])[i])
    except (KeyError, IndexError, TypeError, ValueError):
        return "", ""
    return "", ""


@st.cache_data(ttl=86400, show_spinner=False)
def segment_breakdown(cik: str) -> dict:
    """Revenue by business segment and by country, from the latest 10-K file.

    Returns a dict with a "reason" key when nothing can be shown, and the reason
    is the one the code met: no CIK, no 10-K in the recent filings, a download
    that failed, a file that would not read, or a filing that tags no split.

    A kept file in cache/segments_<CIK>.json avoids reading a 4 MB document on
    every visit. It expires after 30 days, and it holds the filing date it came
    from, so the caption can name that filing and not claim to be newer.
    """
    cik = str(cik or "").strip()
    if not cik.isdigit():
        return {"reason": "no_cik"}
    kept = CACHE_DIR / f"segments_{cik.zfill(10)}.json"
    try:
        cached = json.loads(kept.read_text())
        rows = cached.get("rows") if isinstance(cached, dict) else None
        saved = pd.Timestamp(str(cached.get("saved", ""))) if isinstance(cached, dict) else None
        if isinstance(rows, dict) and saved is not None:
            if (pd.Timestamp.today().normalize() - saved).days < SEGMENT_CACHE_DAYS:
                return rows
    except (OSError, ValueError, TypeError):
        pass      # no kept copy, a damaged one, or a bad date: read the filing again

    url, filed = _ten_k_instance(cik)
    if not url:
        return {"reason": "no_10k"}
    r = sec_get(url, timeout=45)
    if r is None or r.status_code != 200:
        return {"reason": "fetch_failed"}
    try:
        out = read_segment_split(r.content)
    except Exception as exc:                  # a damaged document must not stop the page
        _swallow("segment_breakdown", exc)
        return {"reason": "unread"}
    out["filed"] = filed
    out["source"] = url
    if out.get("reason") or not (out.get("business") or out.get("geo") or out.get("dropped")):
        return out
    try:
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        tmp = kept.with_suffix(".json.tmp")
        tmp.write_text(json.dumps({"saved": str(pd.Timestamp.today().date()), "rows": out}))
        os.replace(tmp, kept)
    except OSError:
        pass                                  # read-only deploy: the session cache still holds it
    return out


def render_segments(item_data):
    """The revenue split by segment and by country, from the last 10-K."""
    st.markdown("**🌍 Segments and countries — from the last 10-K**")
    try:
        seg = segment_breakdown(str(item_data.get("CIK") or "")) or {}
    except Exception as exc:
        _swallow("render_segments", exc)
        seg = {"reason": "unread"}
    if seg.get("reason"):
        st.caption(SEGMENT_REASONS.get(seg["reason"], SEGMENT_REASONS["unread"]))
        return
    shown = 0
    for key, title in (("business", "Business segments"), ("geo", "Countries and regions")):
        block = seg.get(key) or []
        if not block:
            continue
        shown += 1
        st.markdown(f"*{title}*")
        st.dataframe(pd.DataFrame(block), width="stretch", hide_index=True)
    if seg.get("dropped"):
        st.caption("Not shown: " + "; and ".join(seg["dropped"]) +
                   ". A split that does not reconcile with revenue would be a wrong picture, "
                   "so it is left out rather than shown as if it were right.")
    if not shown:
        # A table left out above is not the same as a filing with no split, and the
        # sentence must not claim the second when the first happened.
        st.caption("No table can be shown from this filing, for the reason above."
                   if seg.get("dropped") else SEGMENT_REASONS["none"])
        return
    total = _num(seg.get("total_m"))
    note = (f"Tagged in the 10-K filed {seg.get('filed') or 'on an unknown date'} for the year "
            f"ended {seg.get('period', 'unknown')}. ")
    if np.isfinite(total):
        note += f"Whole-company revenue in that filing: ${total:,.1f} m. "
    bits = []
    for key, label in (("business_sum_m", "segment"), ("geo_sum_m", "country")):
        s = _num(seg.get(key))
        if np.isfinite(s):
            share = (f" ({s / total * 100:.1f}% of revenue)"
                     if np.isfinite(total) and total else "")
            bits.append(f"the {label} rows add to ${s:,.1f} m{share}")
    if bits:
        note += "Against that revenue, " + "; ".join(bits) + ". "
    if seg.get("overlap"):
        note += ("The rows overlap: a country that sits inside a region is tagged as well, "
                 "so the shares add to more than 100%. ")
    note += ("Corporate items and sales between segments are usually not tagged, so a table "
             "can add to less than revenue.")
    st.caption(note)


def render_deep_history(item_data, key_prefix: str = ""):
    """Fifteen years of statements, the debt due, and a DCF the reader sets.

    The history and the debt table are filed facts. The DCF is a scenario: it
    says so on the screen, and it never feeds the score or an alert.
    """
    st.markdown("**🌳 Deep history — from the saved 10-K filings**")
    cik = str(item_data.get("CIK") or "")
    deep = deep_history(cik) if cik else {}
    if not deep:
        st.caption("No saved filing for this company, so no history is shown. A missing "
                   "filing is fetched once and kept.")
        return
    st.caption("One row per fiscal year, in millions of dollars, read from the company's own "
               "10-K filings. A line the filing does not tag stays blank; no value is filled in.")
    st.dataframe(deep["history"], width="stretch", hide_index=True)

    debt_df = deep.get("debt")
    st.markdown("**🏦 Debt due — from the latest 10-K**")
    if isinstance(debt_df, pd.DataFrame) and not debt_df.empty:
        st.dataframe(debt_df.drop(columns=["Fiscal year"]), width="stretch", hide_index=True)
        st.caption(f"Long-term debt maturities as tagged in the 10-K for the period ending "
                   f"{deep['debt_asof']}. Short-term borrowing is not in this note, so it is "
                   "not in this table. A year the filing does not tag is left out, not shown "
                   "as zero.")
    else:
        st.caption("This company's filing has no tagged debt maturity note, so no schedule is shown.")

    last = deep["history"].iloc[-1]
    fcf_m = _num(last.get("Free cash flow, $m"))
    shares = _num(item_data.get("Shares Out"))
    price = _num(item_data.get("Price"))
    with st.expander("🧮 DCF scenario — bull, base, bear and sensitivity", expanded=False):
        if not (np.isfinite(fcf_m) and np.isfinite(shares) and shares > 0):
            st.caption("No DCF here: the latest filing has no free cash flow, or the share "
                       "count is unknown. A model built on a missing number would be a guess.")
            return
        dcf = _helper("dcf_scenarios")
        if dcf is None:
            st.caption(f"The DCF helper could not load (tools/dcf_scenarios.py: {_helper_reason('dcf_scenarios')}).")
            return
        fcf_ps = fcf_m * 1e6 / shares
        st.caption(f"Starting free cash flow per share: ${fcf_ps:,.2f}. That is operating cash "
                   f"flow minus capital spending for the year ended {last['Fiscal year end']}, "
                   "divided by the shares outstanding.")
        c1, c2, c3 = st.columns(3)
        g = c1.slider("Cash flow growth, years 1-5", -5.0, 20.0, 6.0, 0.5, key=f"{key_prefix}dcf_g") / 100.0
        r = c2.slider("Discount rate", 5.0, 16.0, 9.5, 0.5, key=f"{key_prefix}dcf_r") / 100.0
        t = c3.slider("Growth after year 5", 0.0, 5.0, 2.5, 0.25, key=f"{key_prefix}dcf_t") / 100.0
        if r <= t + 0.005:
            st.caption("The discount rate must be above the growth after year 5, or the "
                       "perpetuity has no finite value. Raise the discount rate.")
            return
        pv = dcf.value_per_share(fcf_ps, g, r, t)
        if not np.isfinite(pv):
            st.caption("These assumptions do not give a finite value. Check the growth and "
                       "discount rate.")
            return
        out = [("Free cash flow per share today", f"${fcf_ps:,.2f}"),
               ("Value per share in this scenario", f"${pv:,.2f}")]
        if np.isfinite(price) and price > 0:
            out.append(("Price now", f"${price:,.2f}"))
            out.append(("Gap to the scenario value", f"{(pv / price - 1) * 100:+.1f}%"))
        st.dataframe(pd.DataFrame(out, columns=["Item", "Value"]), width="stretch", hide_index=True)
        st.markdown("**Bull, base and bear** — fixed shifts around your sliders")
        sc = dcf.scenarios(fcf_ps, g, r, t)
        st.dataframe(sc, width="stretch", hide_index=True, column_config={
            "Value per share": st.column_config.NumberColumn("Value per share", format="$%.2f"),
            "Growth years 1-5": st.column_config.NumberColumn("Growth 1-5 (%)", format="%.2f"),
            "Discount rate": st.column_config.NumberColumn("Discount (%)", format="%.2f"),
            "Growth after year 5": st.column_config.NumberColumn("Terminal growth (%)", format="%.2f"),
        })
        st.caption("Bull: growth +2 pts, discount -1 pt, terminal growth +0.5 pt. Bear: growth "
                   "-2 pts, discount +1 pt, terminal growth -0.5 pt (never below zero). "
                   "These are fixed scenarios, not forecasts.")
        st.markdown("**Sensitivity — value per share if growth or discount rate changes**")
        sens = dcf.sensitivity(fcf_ps, g, t)
        cfg = {"Growth years 1-5": st.column_config.NumberColumn("Growth 1-5 (%)", format="%.2f")}
        for col in sens.columns:
            if col != "Growth years 1-5":
                cfg[col] = st.column_config.NumberColumn(col, format="$%.2f",
                                                         help=f"Discount rate {col} per year.")
        st.dataframe(sens, width="stretch", hide_index=True, column_config=cfg)
        st.caption("Rows change growth in years 1-5 by -2, 0 and +2 pts around your slider. "
                   "Columns are discount rates. Terminal growth stays at your slider. "
                   "A blank cell means discount is too close to terminal growth for a finite value.")
        st.caption("This is your scenario, not a forecast, and it does not touch the score, the "
                   "buy zone or any alert. The score's own fair value is the median of the "
                   "methods in the table above.")


FILING_GROUPS = [
    ("Annual and quarterly reports",
     {"10-K", "10-K/A", "10-Q", "10-Q/A", "20-F", "20-F/A", "40-F", "40-F/A",
      "6-K", "6-K/A"}),
    ("Current reports and events", {"8-K", "8-K/A"}),
    ("Proxy and ownership",
     {"DEF 14A", "DEFA14A", "PRE 14A", "SC 13D", "SC 13D/A", "SC 13G", "SC 13G/A",
      "SCHEDULE 13D", "SCHEDULE 13D/A", "SCHEDULE 13G", "SCHEDULE 13G/A",
      "13F-HR", "13F-HR/A"}),
    ("Insider forms", {"3", "3/A", "4", "4/A", "5", "5/A", "144", "144/A"}),
]
INSIDER_FORMS = set(FILING_GROUPS[-1][1])
REPORT_FORMS = set(FILING_GROUPS[0][1])


def _filing_group(form: str) -> str:
    f = str(form or "").strip().upper()
    for name, forms in FILING_GROUPS:
        if f in forms:
            return name
    return "Other filings"


@st.cache_data(ttl=86400, show_spinner=False)
def statement_reports_cached(cik: str) -> dict:
    """Three years of annual and quarterly statement lines, from SEC facts."""
    empty = {"ok": False, "annual": pd.DataFrame(), "quarterly": pd.DataFrame()}
    sc = _helper("stock_changes")
    if sc is None:
        return empty
    # A saved scan can hold the CIK as a number (12659.0). SEC names its files
    # with ten digits, so clean the value before asking for them.
    raw = str(cik or "").strip()
    try:
        raw = str(int(float(raw)))
    except (TypeError, ValueError):
        pass
    cik10 = raw.zfill(10) if raw.isdigit() else ""
    if not cik10.strip("0"):
        return empty
    us = fetch_gaap_facts(cik10) or {}
    if not us:
        return empty
    return sc.statement_reports(us)


def render_report_archive(item_data, changes: dict | None = None, allow_network: bool = False,
                          key_prefix: str = "") -> None:
    """Every SEC filing and statement line for the last 3 years, with links.

    Reads saved data first. A live lookup may fetch the filing list and facts.
    Context only: nothing here changes the score, status, rank or buy zone.
    """
    st.markdown("#### 📑 Reports — last 3 years")
    st.caption("The SEC filings from the last 3 years with a link to each original document, "
               "plus the yearly and quarterly numbers those filings tagged. Context only: "
               "this never changes the score, status, rank or buy zone.")
    sc = _helper("stock_changes")
    if sc is None:
        st.caption("The reports helper could not load (tools/stock_changes.py: "
                   f"{_helper_reason('stock_changes')}).")
        return
    ticker = str(item_data.get("Ticker", "") or "")
    cik = str(item_data.get("CIK", "") or "")
    if not cik.strip() or cik.strip().lower() in {"nan", "none"}:
        # The Top 10 table and older saved scans can lack the CIK column. Look
        # it up from the ticker so the reports still load.
        try:
            cik = str((load_sec_cik_map() or {}).get(ticker.upper(), "") or "")
        except Exception as exc:
            _swallow("render_report_archive", exc)
            cik = ""
    if not isinstance(changes, dict):
        try:
            shares = _num(item_data.get("Shares Out"))
            safe_buy = _num(item_data.get("Safe Buy / Stop"))
            changes = sc.build_changes(
                ticker, cik, allow_network=allow_network,
                shares_out=shares if np.isfinite(shares) else None,
                safe_buy=safe_buy if np.isfinite(safe_buy) else None,
            )
        except Exception as exc:
            _swallow("render_report_archive", exc)
            changes = {}
    fl = (changes or {}).get("filings") or {}
    if cik and (not fl.get("ok") or fl.get("source") != "SEC submissions"):
        # Prefer the complete SEC submissions index. It is saved once per
        # company, and a failure falls back to the saved XBRL facts list.
        try:
            full = sc.recent_filings(cik, months=36, allow_fetch=True) or {}
            if full.get("ok") and full.get("source") == "SEC submissions":
                fl = full
        except Exception as exc:
            _swallow("render_report_archive", exc)
    rows = fl.get("rows") or []
    try:
        statements = statement_reports_cached(cik)
    except Exception as exc:
        _swallow("render_report_archive", exc)
        statements = {"ok": False, "annual": pd.DataFrame(), "quarterly": pd.DataFrame()}

    def _count(forms: set[str]) -> int:
        return sum(1 for r in rows if str(r.get("form", "")).upper() in forms)

    n_annual = _count({"10-K", "10-K/A", "20-F", "20-F/A", "40-F", "40-F/A"})
    n_quarter = _count({"10-Q", "10-Q/A", "6-K", "6-K/A"})
    n_current = _count({"8-K", "8-K/A"})
    n_insider = _count(INSIDER_FORMS)
    k1, k2, k3, k4, k5 = st.columns(5)
    k1.metric("Filings (3 years)", f"{len(rows):,}")
    k2.metric("Annual reports", f"{n_annual}")
    k3.metric("Quarterly reports", f"{n_quarter}")
    k4.metric("Current reports", f"{n_current}")
    k5.metric("Insider forms", f"{n_insider}")
    dates_f = sorted(str(r.get("filed", "")) for r in rows if r.get("filed"))
    cik_digits = "".join(ch for ch in cik.split(".")[0] if ch.isdigit())
    if cik_digits:
        st.markdown(f"[Open every filing for {ticker or 'this company'} on SEC EDGAR]"
                    f"(https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK="
                    f"{int(cik_digits)}&type=&dateb=&owner=include&count=40)")
    if rows and dates_f:
        source = str(fl.get("source") or "SEC filings")
        st.caption(f"Filing window: {dates_f[0]} to {dates_f[-1]}. Source: {source}. "
                   "A filing is a fact, not a forecast; each link opens the original "
                   "document on the SEC site.")
        if source != "SEC submissions":
            st.caption("This saved list comes from SEC XBRL company facts, so it holds "
                       "only the forms that tag financial data (10-K, 10-Q, 8-K and "
                       "similar). Insider forms and other paper filings are not in it. "
                       "Use the EDGAR link above for the complete list.")
    else:
        st.caption(f"No saved SEC filing list for {ticker or 'this ticker'} was found. "
                   "Use the EDGAR link above for the complete list."
                   + (" A live lookup asks SEC again." if allow_network else ""))

    rep_tabs = st.tabs(["📊 Annual & quarterly reports",
                        "🗂️ All SEC filings — 3 years",
                        "📈 3-year price",
                        "🌍 Segments & 15-year history"])

    with rep_tabs[0]:
        annual = statements.get("annual")
        quarterly = statements.get("quarterly")
        if isinstance(annual, pd.DataFrame) and not annual.empty:
            st.markdown("**Annual reports — last 3 fiscal years**")
            st.dataframe(annual, width="stretch", hide_index=True)
            st.caption("$m = millions of dollars. EPS is dollars per share. Read from the "
                       "company's own 10-K filings. A line the filing did not tag stays blank.")
            st.download_button("⬇️ Annual statements (CSV)", _download_csv(annual),
                               f"{ticker or 'stock'}_annual_3y.csv", "text/csv",
                               key=f"{key_prefix}dl_annual_3y")
        else:
            st.caption("No annual statement lines were tagged in the saved 10-K facts.")
        if isinstance(quarterly, pd.DataFrame) and not quarterly.empty:
            st.markdown("**Quarterly reports — last 12 quarters**")
            st.dataframe(quarterly, width="stretch", hide_index=True)
            st.caption("Three-month periods tagged in the SEC filings. Many companies do "
                       "not tag the fourth quarter on its own in a 10-K, so some blanks are "
                       "expected. Blank means not tagged, not zero.")
            st.download_button("⬇️ Quarterly statements (CSV)", _download_csv(quarterly),
                               f"{ticker or 'stock'}_quarterly_3y.csv", "text/csv",
                               key=f"{key_prefix}dl_quarterly_3y")
        else:
            st.caption("No quarterly statement lines were tagged in the saved SEC facts.")
        reports = [r for r in rows if str(r.get("form", "")).upper() in REPORT_FORMS]
        if reports:
            st.markdown("**Report filings — every 10-K, 10-Q, 20-F and 6-K in the last 3 years**")
            rdf = pd.DataFrame([{
                "Filed": r.get("filed", ""),
                "Period": r.get("period", "") or "—",
                "Form": r.get("form", ""),
                "What it says": r.get("description", ""),
                "Link": r.get("link", ""),
            } for r in reports])
            st.dataframe(rdf, width="stretch", hide_index=True,
                         column_config={"Link": st.column_config.LinkColumn(
                             "Filing", display_text="Open on SEC")})
        else:
            st.caption("No annual or quarterly report filing is in the saved 3-year list.")

    with rep_tabs[1]:
        if not rows:
            st.caption("No saved SEC filing list for this ticker. A live single-stock lookup "
                       "asks SEC for a fresh list.")
        else:
            groups: dict[str, list[dict]] = {}
            for r in rows:
                groups.setdefault(_filing_group(str(r.get("form", ""))), []).append(r)
            order = [g for g, _ in FILING_GROUPS] + ["Other filings"]
            summary = pd.DataFrame([{
                "Group": g,
                "Filings": len(groups.get(g, [])),
                "Latest filing": max((str(r.get("filed", "")) for r in groups.get(g, [])),
                                     default="—"),
            } for g in order if groups.get(g)])
            st.markdown(f"**All SEC filings — {len(rows):,} in the last 3 years**")
            st.dataframe(summary, width="stretch", hide_index=True)
            for g in order:
                group_rows = groups.get(g) or []
                if not group_rows:
                    continue
                with st.expander(f"{g} — {len(group_rows)} filing(s)",
                                 expanded=(g == "Annual and quarterly reports")):
                    fdf = pd.DataFrame([{
                        "Filed": r.get("filed", ""),
                        "Period": r.get("period", "") or "—",
                        "Form": r.get("form", ""),
                        "What it says": r.get("description", ""),
                        "Link": r.get("link", ""),
                    } for r in group_rows])
                    st.dataframe(fdf, width="stretch", hide_index=True,
                                 column_config={"Link": st.column_config.LinkColumn(
                                     "Filing", display_text="Open on SEC")})
            filings_all = pd.DataFrame([{
                "Filed": r.get("filed", ""), "Period": r.get("period", ""),
                "Form": r.get("form", ""), "What it says": r.get("description", ""),
                "Link": r.get("link", ""),
            } for r in rows])
            st.download_button("⬇️ All SEC filings in the last 3 years (CSV)",
                               _download_csv(filings_all),
                               f"{ticker or 'stock'}_filings_3y.csv", "text/csv",
                               key=f"{key_prefix}dl_filings_3y")
            total = int(fl.get("total") or len(rows))
            if total > len(rows):
                st.caption(f"The saved list holds {len(rows):,} of {total:,} filings.")
            gem_cmp = _helper("gemini_brief")
            cmp_key = get_secret_default("GEMINI_API_KEY", "").strip()
            cand = []
            seen_urls = set()
            for r in rows:
                link = str(r.get("link") or r.get("url") or "").strip()
                form = str(r.get("form", "")).upper()
                if (gem_cmp is not None and form in REPORT_FORMS
                        and gem_cmp.valid_sec_url(link) and link not in seen_urls):
                    seen_urls.add(link)
                    cand.append((f"{r.get('form', '')} filed {r.get('filed', '')}", link))
            if gem_cmp is not None and len(cand) >= 2:
                with st.expander("🧠 Compare two filings (Gemini, cited excerpts)", expanded=False):
                    st.caption("Pick two SEC reports in the saved 3-year list. Gemini compares only "
                               "their text and must quote each one. AI text — check the filings; "
                               "context only, never a score, rating or advice.")
                    if not cmp_key:
                        st.caption("Add GEMINI_API_KEY to Streamlit Cloud Secrets to compare filings.")
                    else:
                        labels = [f"{lab} — {url.rsplit('/', 1)[-1]}" for lab, url in cand]
                        _new_i = st.selectbox("Newer filing", list(range(len(cand))), index=0,
                                              format_func=lambda i: labels[i],
                                              key=f"{key_prefix}cmp_new")
                        _old_i = st.selectbox("Older filing", list(range(len(cand))),
                                              index=min(1, len(cand) - 1),
                                              format_func=lambda i: labels[i],
                                              key=f"{key_prefix}cmp_old")
                        if st.button("Compare these two filings", key=f"{key_prefix}cmp_btn"):
                            with st.spinner("Reading both filings and comparing them..."):
                                cmp_res = gem_cmp.compare_filings(
                                    ticker or "STOCK", cand[_old_i][1], cand[_old_i][0],
                                    cand[_new_i][1], cand[_new_i][0], cmp_key)
                            st.session_state[f"{key_prefix}cmp_result"] = cmp_res
                        cmp_res = st.session_state.get(f"{key_prefix}cmp_result")
                        if (isinstance(cmp_res, dict)
                                and cmp_res.get("older_url") == cand[_old_i][1]
                                and cmp_res.get("newer_url") == cand[_new_i][1]):
                            if cmp_res.get("ok"):
                                st.markdown(cmp_res.get("text", ""))
                                st.caption(f"AI comparison of [{cand[_old_i][0]}]({cand[_old_i][1]}) "
                                           f"and [{cand[_new_i][0]}]({cand[_new_i][1]}). "
                                           f"Model: {cmp_res.get('model', '')}. "
                                           f"Saved: {cmp_res.get('saved_utc', '')}. Uses the opening "
                                           "sections of each filing; check the filings before you act. "
                                           "Not a score, rating or advice.")
                            else:
                                st.info("Comparison unavailable: " + str(cmp_res.get("error", "")))

    with rep_tabs[2]:
        pc = (changes or {}).get("price") or {}
        if not pc.get("ok"):
            st.caption("No saved price history for this ticker, so the 3-year price view is empty.")
        else:
            ml = pc.get("monthly_long") or []
            if ml:
                chart_df = price_chart_frame(ml, item_data)
                st.markdown("**Month-end close — up to 3 years**")
                st.line_chart(chart_df, height=220)
                st.caption(f"Monthly closes from {ml[0].get('date')} to {ml[-1].get('date')} "
                           f"({pc.get('source') or 'saved price file'}). Flat lines are today's "
                           "saved Safe buy, 200-day average, 52-week high and 52-week low. "
                           "Context only.")
            yrs = pc.get("year_returns") or []
            if yrs:
                ydf = pd.DataFrame([{
                    "Year": r.get("label", r.get("year", "")),
                    "Start date": r.get("start_date", ""),
                    "Start close": _fmt_change_value(r.get("start_close"), "USD"),
                    "End date": r.get("end_date", ""),
                    "End close": _fmt_change_value(r.get("end_close"), "USD"),
                    "Return": _fmt_change(r.get("return_pct"), "%"),
                } for r in yrs])
                st.markdown("**Price return by year — last 3 years and this year to date**")
                _html_table(ydf)
                st.caption("Price return only. Dividends are not added, so this is not a "
                           "total return. A year starts from the prior year's last saved close.")
            if not ml and not yrs:
                st.caption("The saved price history is too short for a 3-year chart.")

    with rep_tabs[3]:
        render_segments(item_data)
        render_deep_history(item_data, key_prefix=key_prefix)


def render_key_numbers(item_data):
    """Every number the audit measured, with N/A where it is missing."""
    rows = [{"Metric": label, "Value": _fmt_value(item_data.get(key), unit)}
            for label, key, unit in KEY_NUMBER_FIELDS]
    known = sum(1 for r in rows if r["Value"] != "N/A")
    st.markdown(f"**📊 All numbers** ({known} of {len(rows)} measured, the rest show N/A)")
    st.dataframe(pd.DataFrame(rows), width="stretch", hide_index=True)


def render_peers(item_data):
    """Sector peers from the last scan, and the sector P/E they set.

    Peers are the other companies in the same sector that your scan audited. Their
    middle P/E is what the fair value uses when the sector has five or more names.
    """
    scan_df = st.session_state.get("scan_df")
    sector = item_data.get("Sector")
    if not isinstance(scan_df, pd.DataFrame) or scan_df.empty or "Sector" not in scan_df.columns:
        st.markdown("**👥 Sector peers**")
        st.caption("Peers need one market scan. Run a scan, then open a ticker to see its "
                   "sector peers and the live sector P/E they set.")
        return
    peers = scan_df[(scan_df["Sector"] == sector)
                    & (scan_df["Ticker"] != item_data.get("Ticker"))]
    st.markdown(f"**👥 Sector peers — {sector}** ({len(peers)} in your last scan)")
    if peers.empty:
        st.caption("No other company in this sector was in the last scan.")
        return
    med = _num((st.session_state.get("sector_pe_table") or {}).get(sector))
    own_pe = _num(item_data.get("P/E"))
    c1, c2, c3 = st.columns(3)
    c1.metric("Peer median P/E", f"{med:.1f}x" if np.isfinite(med) else "N/A")
    c2.metric("This stock P/E", f"{own_pe:.1f}x" if np.isfinite(own_pe) else "N/A")
    c3.metric("Peers needed for a median", f"{MIN_SECTOR_PE_NAMES}")
    cols = [c for c in ("Ticker", "Company", "Composite Score", "P/E", "Bucket", "Status")
            if c in peers.columns]
    view = peers.sort_values("Composite Score", ascending=False).head(8)[cols]
    st.dataframe(view, width="stretch", hide_index=True)

def render_forecaster_signals(item_data):
    fb = item_data.get("Forecaster Breakdown") if "Forecaster Breakdown" in item_data else None
    if not isinstance(fb, dict) or not fb:
        return
    verdict = item_data.get("Forecaster", "Mixed")
    st.markdown(f"**🧭 5-Signal Rise/Fall Forecaster:** {verdict}")
    fc_rows = [
        {"Signal": k, "Read": "✅ Bullish" if pts == 1 else ("⚠️ Neutral" if pts == 0 else "🔻 Bearish"), "Metric": txt}
        for k, (pts, txt) in fb.items()
    ]
    st.dataframe(pd.DataFrame(fc_rows), width="stretch", hide_index=True)

def render_institutional_audit(item_data):
    action = item_data.get("Action") if "Action" in item_data else None
    reason = item_data.get("Sell Reason") if "Sell Reason" in item_data else ""
    if action:
        st.markdown(f"**🎯 Institutional Sell / Hold Discipline:** **{action}** — {reason}")
    q10 = item_data.get("10-Q Inflection") if "10-Q Inflection" in item_data else None
    f8k = item_data.get("8-K Red Flags") if "8-K Red Flags" in item_data else None
    f13 = item_data.get("13F Overlap") if "13F Overlap" in item_data else None
    spct = item_data.get("Short % Float") if "Short % Float" in item_data else np.nan
    ern = item_data.get("Next Earnings") if "Next Earnings" in item_data else "TBD"
    k10 = item_data.get("10-K URL") if "10-K URL" in item_data else ""
    p14 = item_data.get("DEF 14A URL") if "DEF 14A URL" in item_data else ""
    short_str = f"{spct:.1f}%" if pd.notna(spct) else "N/A (no data)"
    st.caption(f"10-Q: **{q10 or 'N/A'}** · 8-K: **{f8k or 'Clean'}** · Big fund overlap: **{f13 or 'None'}** · Short Float: **{short_str}** · Next Earnings: **{ern}**")
    if k10 or p14:
        links_md = " · ".join([lbl for lbl in ([f"[Latest 10-K]({k10})" if k10 else "", f"[DEF 14A Proxy]({p14})" if p14 else ""]) if lbl])
        st.markdown(links_md)
    ms = _helper("market_signals")
    if ms is not None:
        tbl_t = item_data.get("Ticker", "")
        sh_t = item_data.get("Shares Out")
        try:
            sig_lines = ms.describe(tbl_t, shares_out=sh_t) if tbl_t else []
        except Exception as exc:
            _swallow('render_institutional_audit', exc)
            sig_lines = []
        with st.expander("📊 Saved free market signals (FINRA short interest + SEC Form 4)", expanded=False):
            if sig_lines:
                for one in sig_lines:
                    st.markdown("- " + one)
                st.caption("Saved free data with its date. Context only: these lines do not change "
                           "the score, rank, bucket or buy zone.")
            else:
                st.caption("No saved FINRA short-interest row or SEC Form 4 row for this ticker.")
    qe = item_data.get("Quant Edge") if "Quant Edge" in item_data else None
    if isinstance(qe, dict) and qe:
        st.markdown("##### 🔬 Institutional Quant Edge & Forensic Audit")
        qc1, qc2, qc3, qc4, qc5 = st.columns(5)
        b_val = qe.get("beneish_score")
        d_val = qe.get("dupont_calc_roe")
        y_val = qe.get("total_yield")
        vp_val = qe.get("val_percentile")
        cs_val = qe.get("csuite_buys", 0)
        with qc1:
            b_str = f"{float(b_val):.2f}" if (b_val is not None and pd.notna(b_val)) else "N/A"
            st.metric("Beneish M-Score", b_str, qe.get('beneish_flag', 'N/A'))
        with qc2:
            d_str = f"{float(d_val):.1f}%" if (d_val is not None and pd.notna(d_val)) else "N/A"
            st.metric("ROE (DuPont)", d_str, qe.get('dupont_driver', 'N/A'))
        with qc3:
            y_str = f"{float(y_val):.1f}%" if (y_val is not None and pd.notna(y_val)) else "N/A"
            st.metric("Shareholder Yield", y_str, qe.get('yield_rating', 'N/A'))
        with qc4:
            vp_str = f"{int(round(float(vp_val)))}%" if (vp_val is not None and pd.notna(vp_val)) else "N/A"
            st.metric("5Y Valuation", vp_str, qe.get('val_rating', 'N/A'))
        with qc5:
            st.metric("C-Suite Buys", f"{int(cs_val or 0)} Execs", qe.get('csuite_conviction', 'Neutral'))
        with st.expander("🔎 Forensic Quant Edge Breakdown Details", expanded=False):
            st.markdown(
                f"""• **Beneish Forensic Radar:** {qe.get('beneish_summary', '')}

• **DuPont ROE Drivers:** {qe.get('dupont_summary', '')}

• **Comprehensive Yield:** {qe.get('yield_summary', '')}

• **5Y Historical Multiples:** {qe.get('val_summary', '')}

• **Form 4 C-Suite Conviction:** {qe.get('csuite_summary', '')}"""
            )
    ib = item_data.get("Institutional Breakdown") if "Institutional Breakdown" in item_data else None
    if not isinstance(ib, dict) or not ib:
        return
    rows = [
        {"Institutional Check": k, "Metric": txt, "Read": "✅ Strong" if pts == 1 else ("⚠️ Neutral" if pts == 0 else "🔻 Caution"), "Signal": badge}
        for k, (pts, txt, badge) in ib.items()
    ]
    st.dataframe(pd.DataFrame(rows), width="stretch", hide_index=True)

def render_qvmt_gate(item_data):
    """Four QVMT quality gates for one company. Context only; no score change."""
    qv = _helper("qvmt_check")
    if qv is None:
        return
    fund = item_data.get("_fundamentals")
    try:
        dvol = item_data.get("Avg $ Vol 20D")
        gate = qv.quality_gate(fund if isinstance(fund, dict) else None, dollar_volume=dvol)
        vg = qv.value_growth(
            fund if isinstance(fund, dict) else None,
            five_year_growth_pct=item_data.get("5Y EPS Growth Est %"),
            dividend_yield_pct=item_data.get("Div Yield %"),
        )
    except Exception as exc:
        _swallow('render_qvmt_gate', exc)
        return
    with st.expander("🧱 QVMT quality and solvency gate (context only)", expanded=False):
        st.caption("Four quality tests and three value inputs from your QVMT notes. "
                   "Dollar volume is the live 20-day average from Yahoo history. "
                   "PEGY growth uses the Yahoo long-term growth estimate as a proxy. "
                   "Context only: no change to score, rank, bucket or buy zone.")
        st.markdown("**Quality and solvency gates**")
        st.dataframe(pd.DataFrame(gate["rows"]), width="stretch", hide_index=True)
        st.caption(f"Passed {gate['passed']} of {gate['evaluated']} checkable tests. "
                   f"Failed {gate['failed']}. Unknown {gate['unknown']}. "
                   f"Not applicable {gate['not_applicable']}.")
        st.markdown("**Value-growth inputs (Engine 2)**")
        st.dataframe(pd.DataFrame(vg["rows"]), width="stretch", hide_index=True)
        st.caption("No percentile rank or Top-20% list: that needs the whole universe, "
                   "and the freeze blocks new scores on the 2010-2025 panel.")

def render_position_sizing(item_data):
    """Position size and Quarter-Kelly calculators. Your inputs only; not advice."""
    ps = _helper("position_sizing")
    if ps is None:
        return
    sym = str(item_data.get("Ticker") or "stock")
    try:
        price = float(item_data.get("Price"))
    except (TypeError, ValueError):
        price = float("nan")
    with st.expander("🧮 Position sizing (stop risk and Quarter-Kelly)", expanded=False):
        st.caption("From the pasted notes. Uses your inputs only, not a backtest. "
                   "Not advice. Context only: no change to score, rank, bucket or buy zone.")
        st.markdown("**1. Size from stop risk (long only)**")
        c1, c2, c3 = st.columns(3)
        eq = c1.number_input("Account equity ($)", min_value=0.0, value=25000.0,
                             step=1000.0, key=f"ps_eq_{sym}")
        rp = c2.number_input("Risk per trade (% of equity)", min_value=0.1, max_value=10.0,
                             value=1.0, step=0.1, key=f"ps_rp_{sym}")
        stop_default = round(price * 0.925, 2) if np.isfinite(price) and price > 0 else 0.0
        stop = c3.number_input("Stop price ($)", min_value=0.0, value=stop_default,
                               step=0.01, format="%.2f", key=f"ps_stop_{sym}")
        gap_pct = None
        gap_source = ""
        try:
            _ol = _helper("ohlcv")
            if _ol is not None:
                _df = _ol.load_daily(sym)
                if _df is not None:
                    _gap = _ol.max_overnight_gap(_df, 3)
                    if _gap.get("ok"):
                        gap_pct = float(_gap["max_gap_pct"])
                        gap_source = f"saved 3y max overnight gap {gap_pct:.2f}% on {_gap.get('date', '')}"
        except Exception as exc:
            _swallow('render_position_sizing', exc)
        if np.isfinite(price) and price > 0:
            size = ps.stop_based_size(eq, rp, price, stop, max_gap_pct=gap_pct)
            if size["ok"]:
                st.write(f"**{size['shares']:,} shares** at ${price:,.2f} = "
                         f"${size['position_value']:,.2f} ({size['weight_pct']:.1f}% of equity). "
                         f"Risk ${size['risk_dollars']:,.2f} ({size['risk_pct_actual']:.2f}% of equity).")
                for note in size["notes"]:
                    st.caption(note)
                if gap_source:
                    st.caption(f"Gap floor source: {gap_source}. "
                               f"Stop distance ${size['stop_distance']:.2f}; "
                               f"gap floor ${size['gap_floor_per_share']:.2f} per share.")
            else:
                st.info(size["error"])
        else:
            st.caption("No saved entry price, so no share count is shown.")
        st.markdown("**2. Quarter-Kelly from your own trade record**")
        k1, k2 = st.columns(2)
        win = k1.number_input("Win rate (%)", min_value=0.0, max_value=100.0, value=55.0,
                              step=1.0, key=f"ps_win_{sym}")
        payoff = k2.number_input("Average win / average loss", min_value=0.01, max_value=100.0,
                                 value=2.5, step=0.1, key=f"ps_pay_{sym}")
        kd = ps.quarter_kelly_discrete(win / 100.0, payoff)
        if kd["ok"]:
            cap_txt = " Raw stake cut to the 15% cap." if kd["capped"] else ""
            st.write(f"Quarter-Kelly stake: **{kd['weight_pct']:.1f}%** of equity "
                     f"(raw {kd['raw_weight_pct']:.1f}%).{cap_txt}")
        else:
            st.info(kd["error"])
        st.caption("Your inputs only. The app does not estimate a win rate from a backtest.")
        st.markdown("**3. Quarter-Kelly for a core holding**")
        macro_now = globals().get("macro") or {}
        rf_now = _num(macro_now.get("y10")) if isinstance(macro_now, dict) else np.nan
        rf_default = float(rf_now) if np.isfinite(rf_now) and 0.0 <= rf_now <= 20.0 else 0.0
        vol_now = _num(item_data.get("3Y Vol %"))
        vol_default = float(vol_now) if np.isfinite(vol_now) and 1.0 <= vol_now <= 300.0 else 25.0
        vol_source = ("saved 3-year volatility" if np.isfinite(vol_now)
                      and 1.0 <= vol_now <= 300.0 else "a 25% default (no saved volatility)")
        try:
            _g = _helper("garch")
            if _g is not None:
                _gv = _g.garch_vol_pct(sym)
                if _gv.get("ok") and np.isfinite(_num(_gv.get("forecast_vol_annual_pct"))):
                    _vol = float(_gv["forecast_vol_annual_pct"])
                    if 1.0 <= _vol <= 300.0:
                        vol_default = round(_vol, 1)
                        vol_source = f"GARCH(1,1) from saved closes as of {_gv.get('as_of', '')}"
        except Exception as exc:
            _swallow('render_position_sizing', exc)
        c1, c2, c3 = st.columns(3)
        mu = c1.number_input("Expected return (% a year)", min_value=-50.0, max_value=100.0,
                             value=10.0, step=0.5, key=f"ps_mu_{sym}")
        rf = c2.number_input("Risk-free rate (%)", min_value=0.0, max_value=20.0,
                             value=round(rf_default, 2), step=0.1, key=f"ps_rf_{sym}")
        vol = c3.number_input("Volatility (% a year)", min_value=1.0, max_value=300.0,
                              value=round(vol_default, 1), step=1.0, key=f"ps_vol_{sym}")
        spx_vs_dma = _num(macro_now.get("sp_vs_dma")) if isinstance(macro_now, dict) else np.nan
        spx_above = bool(spx_vs_dma >= 0) if np.isfinite(spx_vs_dma) else None
        cb = ps.macro_circuit_breaker(spx_above)
        kc = ps.quarter_kelly_continuous(mu / 100.0, rf / 100.0, vol / 100.0,
                                         fraction=cb["kelly_fraction"])
        if kc["ok"]:
            cap_txt = " Cut to the 15% cap." if kc["capped"] else ""
            st.write(f"Quarter-Kelly weight: **{kc['weight_pct']:.1f}%** of equity "
                     f"(raw {kc['raw_weight_pct']:.1f}%).{cap_txt}")
            if cb["known"] and cb["below_200dma"]:
                st.caption("Macro circuit breaker: SPX is below its 200-DMA. "
                           "Quarter-Kelly c is cut from 0.25 to 0.10, and the entry Z floor "
                           "rises from -1.5 to -2.2 (the Z floor is not used in this calculator).")
        else:
            st.info(kc["error"])
        st.caption(f"Expected return is your input. Risk-free rate prefills from the saved 10Y "
                   f"Treasury yield when known. Volatility prefills from {vol_source} when available.")

HOLDING_ACCOUNTS = {"taxable": "taxable", "brokerage": "taxable", "ira": "ira",
                    "roth": "roth", "roth-ira": "roth"}
HOLDING_STRATEGIES = {"quality_value": "quality_value", "quality-value": "quality_value",
                      "core": "quality_value", "value": "quality_value",
                      "swing": "swing", "tactical": "swing", "pair": "pair",
                      "pairs": "pair"}


def _clean_holding_tax_fields(raw: dict) -> dict:
    """Optional account, strategy, buy date and hard stop for a holding."""
    out: dict = {}
    if not isinstance(raw, dict):
        return out
    acc = str(raw.get("account") or raw.get("account_type") or "").strip().lower()
    if acc in HOLDING_ACCOUNTS:
        out["account"] = HOLDING_ACCOUNTS[acc]
    strat = (str(raw.get("strategy") or "").strip().lower()
             .replace(" ", "_").replace("-", "_"))
    if strat in HOLDING_STRATEGIES:
        out["strategy"] = HOLDING_STRATEGIES[strat]
    bd = str(raw.get("buy_date") or raw.get("purchase_date") or "").strip()[:10]
    if bd:
        try:
            datetime.date.fromisoformat(bd)
            out["buy_date"] = bd
        except ValueError:
            pass
    stop_raw = raw.get("stop") if raw.get("stop") is not None else raw.get("stop_price")
    if stop_raw not in (None, ""):
        try:
            stop_val = float(str(stop_raw).strip().replace("$", "").replace(",", ""))
            if np.isfinite(stop_val) and stop_val > 0:
                out["stop_price"] = round(stop_val, 4)
        except (TypeError, ValueError):
            pass
    return out


def parse_holdings_text(text: str) -> tuple[list[dict], list[str]]:
    """Read lines of 'TICKER shares average cost', or a JSON backup. Returns rows and bad lines."""
    raw = str(text or "")
    if raw.strip().startswith("["):
        rows = parse_holdings_json(raw)
        return rows, [] if rows else [raw.strip()[:60]]
    rows: list[dict] = []
    bad: list[str] = []
    for line in raw.splitlines():
        clean = line.split("#")[0].strip().replace(",", " ").replace("$", "")
        if not clean:
            continue
        parts = clean.split()
        ticker = parts[0].upper().replace(".", "-") if parts else ""
        try:
            shares = float(parts[1])
            cost = float(parts[2]) if len(parts) > 2 else 0.0
        except (IndexError, ValueError):
            bad.append(line.strip())
            continue
        if (not ticker or not ticker.replace("-", "").isalnum()
                or not np.isfinite(shares) or shares <= 0
                or not np.isfinite(cost) or cost < 0):
            bad.append(line.strip())
            continue
        extras: dict = {}
        for tok in parts[3:]:
            if "=" in tok:
                k, v = tok.split("=", 1)
                extras[k.strip().lower()] = v.strip()
            elif tok.strip().lower() in HOLDING_ACCOUNTS:
                extras["account"] = tok.strip().lower()
            elif tok.strip().lower() in HOLDING_STRATEGIES:
                extras["strategy"] = tok.strip().lower()
            else:
                extras.setdefault("buy_date", tok.strip())
        rows.append({"ticker": ticker, "shares": shares, "avg_cost": cost,
                     **_clean_holding_tax_fields(extras)})
    return rows, bad


def parse_holdings_json(raw: str) -> list[dict]:
    """A JSON list of holdings, from the MY_HOLDINGS_JSON secret or a backup file."""
    try:
        data = json.loads(raw or "[]")
    except Exception as exc:
        _swallow('parse_holdings_json', exc)
        return []
    if not isinstance(data, list):
        return []
    clean = []
    for h in data:
        if not isinstance(h, dict) or not h.get("ticker"):
            continue
        try:
            shares = float(h.get("shares") or 0)
            cost = float(h.get("avg_cost") or 0)
        except (TypeError, ValueError) as exc:
            _swallow('parse_holdings_json', exc)
            continue
        if not np.isfinite(shares) or not np.isfinite(cost) or shares <= 0 or cost < 0:
            continue
        clean.append({"ticker": str(h["ticker"]).upper().replace(".", "-"),
                      "shares": shares, "avg_cost": cost,
                      **_clean_holding_tax_fields(h)})
    return clean


def load_holdings() -> list[dict]:
    """Holdings from the MY_HOLDINGS_JSON secret only. No shared file is read."""
    return parse_holdings_json(get_secret_default("MY_HOLDINGS_JSON", "[]"))


def save_holdings(rows: list[dict]) -> str:
    """Keep holdings for this browser session. The app never writes a shared file."""
    if not rows:
        return "Cleared the holdings in this session."
    return (f"Kept {len(rows)} holding(s) in this session only. Use Download backup to save "
            "a copy, and paste the JSON into the MY_HOLDINGS_JSON secret to keep it after a "
            "refresh.")


def _load_watchlist() -> list[dict]:
    """Watchlist from the MY_WATCHLIST_JSON secret only. No shared file is read."""
    wl = _helper("watchlist")
    if wl is None:
        return []
    return wl.parse_json(get_secret_default("MY_WATCHLIST_JSON", "[]"))


def save_watchlist(rows: list[dict]) -> str:
    """Keep the watchlist for this browser session. The app never writes a shared file."""
    return (f"Kept {len(rows)} watchlist name(s) in this session only. Download the backup "
            "to keep a copy, and paste the JSON into the MY_WATCHLIST_JSON secret to keep it "
            "after a refresh.")


def _watchlist_quick_add(ticker: str, target_key: str, note_key: str, msg_prefix: str) -> None:
    """Button callback: add or update one watchlist row before the page reruns."""
    t = str(ticker or "").strip().upper().replace(".", "-")
    tv = _num(st.session_state.get(target_key))
    if not t:
        return
    if not np.isfinite(tv) or tv <= 0:
        st.session_state[f"wl_add_msg_{msg_prefix}{t}"] = (
            "warn", "Type a target price above zero first.")
        return
    rows = [dict(r) for r in (st.session_state.get("my_watchlist") or _load_watchlist())]
    raw_note = st.session_state.get(note_key) or ""
    clean_note = " ".join(str(raw_note).split())[:80]
    replaced = False
    for r in rows:
        if str(r.get("ticker", "")).upper() == t:
            r["target"] = float(tv)
            if clean_note:
                r["note"] = clean_note
            replaced = True
    if not replaced:
        rows.append({"ticker": t, "target": float(tv), "note": clean_note})
    st.session_state["my_watchlist"] = rows
    st.session_state["wl_flash"] = save_watchlist(rows)
    st.session_state[f"wl_add_msg_{msg_prefix}{t}"] = (
        "ok", ("Updated " if replaced else "Added ")
        + f"{t} at target ${tv:,.2f}. It is in the Watchlist box below.")


def render_watchlist_quick_add(ticker: str, default_target, key_prefix: str = "") -> None:
    """One-line form to put a stock on the watchlist with a target price."""
    t = str(ticker or "").strip().upper().replace(".", "-")
    if not t:
        return
    if "my_watchlist" not in st.session_state:
        st.session_state["my_watchlist"] = _load_watchlist()
    d = _num(default_target)
    default = round(float(d), 2) if np.isfinite(d) and d > 0 else 0.0
    tgt_key = f"wl_add_tgt_{key_prefix}{t}"
    note_key = f"wl_add_note_{key_prefix}{t}"
    with st.expander(f"🎯 Add {t} to my watchlist", expanded=False):
        st.caption("The watchlist flags a name when its price is at or below your target. "
                   "The list stays in this browser session or your own MY_WATCHLIST_JSON secret.")
        c1, c2, c3 = st.columns([1, 1.4, 1])
        c1.number_input("Target price ($)", min_value=0.0, value=default,
                        step=0.5, format="%.2f", key=tgt_key)
        c2.text_input("Note (optional)", key=note_key, placeholder="wait for a dip")
        with c3:
            st.write("")
            st.button("Add to watchlist", key=f"wl_add_btn_{key_prefix}{t}",
                      on_click=_watchlist_quick_add,
                      args=(t, tgt_key, note_key, key_prefix))
        msg = st.session_state.pop(f"wl_add_msg_{key_prefix}{t}", None)
        if msg and isinstance(msg, (list, tuple)) and len(msg) == 2:
            if msg[0] == "warn":
                st.warning(msg[1])
            else:
                st.success(msg[1])
        current = [r for r in (st.session_state.get("my_watchlist") or [])
                   if str(r.get("ticker", "")).upper() == t]
        if current:
            ctv = _num(current[-1].get("target"))
            cnote = str(current[-1].get("note") or "").strip()
            st.caption(f"On your watchlist now: **{t}** at target "
                       + (f"**${ctv:,.2f}**" if np.isfinite(ctv) else "**not set**")
                       + (f" — {cnote}" if cnote else "") + ".")


def _saved_price_lookup(sym: str) -> dict:
    """Saved close for one ticker, from the wide screen price files."""
    ws = _helper("wide_screen")
    if ws is None:
        return {}
    try:
        return ws.price_of(str(sym).upper())
    except Exception as exc:
        _swallow("saved_price_lookup", exc)
        return {}


def live_watch_prices(tickers) -> dict[str, dict]:
    """Latest price for each watchlist ticker. Live first, saved close second."""
    out: dict[str, dict] = {}
    for raw in tickers:
        sym = str(raw).upper()
        got: dict = {}
        try:
            fi = yf.Ticker(sym).fast_info
            price = None
            for key in ("last_price", "lastPrice", "regular_market_price", "regularMarketPrice"):
                try:
                    v = fi.get(key) if isinstance(fi, dict) else fi[key]
                except Exception:
                    v = None
                if v is not None:
                    price = v
                    break
            if price is not None and np.isfinite(float(price)) and float(price) > 0:
                got = {"price": float(price),
                       "as_of": datetime.date.today().isoformat(),
                       "source": "live (Yahoo)"}
        except Exception as exc:
            _swallow("live_watch_prices", exc)
        if not got:
            saved = _saved_price_lookup(sym)
            if saved and np.isfinite(_num(saved.get("price"))) and _num(saved.get("price")) > 0:
                got = {"price": float(saved["price"]),
                       "as_of": str(saved.get("as_of") or ""),
                       "source": f"saved ({saved.get('source', '')})"}
        out[sym] = got
    return out


def _market_pe_now() -> float:
    """Median P/E of the latest scan or the wide screen, for the Neff zone."""
    frame = st.session_state.get("scan_df")
    if isinstance(frame, pd.DataFrame) and "P/E" in frame.columns:
        s = pd.to_numeric(frame["P/E"], errors="coerce")
        s = s[s > 0]
        if s.notna().any():
            return float(s.median())
    wide = wide_screen_frame()
    if isinstance(wide, pd.DataFrame) and "pe" in wide.columns:
        s = pd.to_numeric(wide["pe"], errors="coerce")
        s = s[(s > 0) & (s < 300)]
        if s.notna().any():
            return float(s.median())
    return np.nan


def render_investor_zones(item_data) -> None:
    """Buy and sell zones from the investor rules, for the name on screen."""
    im = _helper("investor_methods")
    if im is None:
        return
    data = item_data.to_dict() if hasattr(item_data, "to_dict") else dict(item_data)
    clean = {k: v for k, v in data.items() if not isinstance(v, (dict, list, set, tuple))}
    if not clean.get("Ticker"):
        return
    frame = pd.DataFrame([clean])
    try:
        table = im.zones(frame, str(clean["Ticker"]), market_pe=_market_pe_now())
    except Exception as exc:
        _swallow("render_investor_zones", exc)
        return
    if table is None or table.empty:
        return
    with st.expander("🧭 Investor Buy and Sell Zones", expanded=False):
        st.dataframe(table, width="stretch", hide_index=True)
        st.caption("Each line uses one investor rule and the numbers in this audit. A zone "
                   "reads N/A when an input it needs is missing. The Neff zone uses the "
                   "median P/E of the latest scan (or the wide screen) as the market P/E. "
                   "These are the rules in the Investor methods tab; they are not a forecast.")


def cash_cushion_pct(macro: dict) -> float:
    """Cash to hold, from the regime and the live risk inputs.

    The regime sets the base. A high VIX, a widening high-yield spread or an
    inverted curve add cash on top, because a calm label can still hide stress.
    The total is capped at 40%. A missing input never counts as calm: when the
    regime itself is unknown the answer is 20%.
    """
    regime_txt = str(macro.get("regime", ""))
    if "Defensive" in regime_txt:
        base = 30.0
    elif "Caution" in regime_txt:
        base = 20.0
    elif "Balanced" in regime_txt:
        base = 12.0
    elif "Risk-On" in regime_txt or "Favorable" in regime_txt:
        base = 5.0
    else:
        base = 20.0

    vix = _num(macro.get("vix"))
    hy = _num(macro.get("hyg_ief_chg"))
    curve = _num(macro.get("spread_10_2"))

    add = 0.0
    if np.isfinite(vix):
        if vix >= 30:
            add += 8.0
        elif vix >= 25:
            add += 5.0
        elif vix >= 20:
            add += 2.0
    if np.isfinite(hy):
        if hy <= -3.0:
            add += 8.0
        elif hy <= -2.0:
            add += 5.0
        elif hy <= -0.75:
            add += 2.0
    if np.isfinite(curve):
        if curve < 0:
            add += 3.0
        elif curve < 0.25:
            add += 1.0
    return float(np.clip(base + add, 0.0, 40.0))


def evaluate_user_holdings_list(holdings: list[dict], cik_map: dict, macro: dict,
                               sales: list[dict] | None = None) -> tuple[pd.DataFrame, list[dict]]:
    cash_pct = cash_cushion_pct(macro)
    tax = _helper("tax_rules")
    today_iso = datetime.date.today().isoformat()
    rows = []
    sell_alerts = []
    for h in holdings:
        if not isinstance(h, dict):
            continue
        sym = str(h.get("ticker", "")).strip().upper()
        try:
            shares = float(h.get("shares", 0) or 0)
            avg_cost = float(h.get("avg_cost", 0) or 0)
        except (TypeError, ValueError):
            continue
        if not sym or not np.isfinite(shares) or shares <= 0:
            continue
        if not np.isfinite(avg_cost) or avg_cost < 0:
            avg_cost = np.nan
        res = analyze_single_ticker(sym, cik_map)
        # No quote means no live value: showing the cost price as the market price
        # would report a 0% P&L that never happened.
        cur_p = float(res["Price"]) if res else np.nan
        val = cur_p * shares
        cost = avg_cost * shares
        pl_pct = ((val - cost) / cost * 100.0
                  if (cost > 0 and np.isfinite(val)) else np.nan)
        action = (res.get("Action", "Hold (Watch Valuation)") if res else "No Quote")
        reason = (res.get("Sell Reason", "") if res else "Audit failed; no live price.")
        try:
            stop_at = float(str(get_secret_default("STOP_LOSS_PCT", "0")).strip().rstrip("%") or 0)
        except (TypeError, ValueError) as exc:
            _swallow('evaluate_user_holdings_list', exc)
            stop_at = 0.0
        stopped = stop_at > 0 and pl_pct <= -stop_at
        if stopped:
            action, reason = "Stop-Loss Hit", f"Down {abs(pl_pct):.0f}% from your average cost (limit {stop_at:.0f}%)."
        pos_stop = _num(h.get("stop_price")) if isinstance(h, dict) else np.nan
        pos_stop_hit = False
        if np.isfinite(pos_stop) and pos_stop > 0 and np.isfinite(cur_p):
            _ps_h = _helper("position_sizing")
            _sp = (_ps_h.stop_price_hit(cur_p, pos_stop) if _ps_h is not None
                   else {"ok": True, "triggered": bool(cur_p < pos_stop)})
            pos_stop_hit = bool(_sp.get("triggered"))
            if pos_stop_hit:
                action, reason = ("Stop Price Hit",
                                  f"Live price ${cur_p:.2f} is below your hard stop ${pos_stop:.2f}.")
            stop_check = (f"Hit: ${cur_p:.2f} < ${pos_stop:.2f}" if pos_stop_hit
                          else f"Clear: ${cur_p:.2f} vs ${pos_stop:.2f}")
        elif np.isfinite(pos_stop) and pos_stop > 0:
            stop_check = "No live price"
        elif isinstance(h, dict) and h.get("stop_price") is not None:
            stop_check = "Bad stop price"
        else:
            stop_check = "Not set"
        tac_stop = bool(res and res.get("Bucket") != "Core Quality" and np.isfinite(avg_cost)
                        and avg_cost > 0 and np.isfinite(cur_p) and cur_p <= avg_cost * 0.925)
        if tac_stop and not stopped and not pos_stop_hit:
            action, reason = "Tactical Stop Hit", f"Down {abs(pl_pct):.1f}% from your average cost (limit 7.5%)."
        is_sell = stopped or pos_stop_hit or tac_stop or action in ("Review / Exit Risk", "Trim / Overvalued")
        if is_sell:
            log_sell(sym, cur_p, action)
            sell_alerts.append({"Ticker": sym, "Price": cur_p, "Action": action, "Reason": reason})
        rows.append({
            "Ticker": sym,
            "Shares": shares,
            "Avg Cost": round(avg_cost, 2),
            "Price": round(cur_p, 2),
            "Value ($)": round(val, 2),
            "Cost ($)": round(cost, 2) if (avg_cost > 0 and np.isfinite(cost)) else np.nan,
            "Gain ($)": np.nan,
            "P&L %": round(pl_pct, 1),
            "Weight %": np.nan,
            "Action": f"SELL: {action}" if is_sell else action,
            "Reason": reason,
            "Stop check": stop_check,
            "Account check": "Not set",
            "Holding days": np.nan,
            "366-day hold": "Not set",
            "Wash-sale block": "Not checked",
            "_cash_pct": cash_pct,
        })
        if tax is not None:
            acct = str(h.get("account") or "").strip().lower()
            strat = str(h.get("strategy") or "").strip().lower()
            buy_date = str(h.get("buy_date") or "").strip()[:10]
            if acct and strat:
                routed = tax.route_account(strat, acct)
                if routed.get("ok"):
                    rows[-1]["Account check"] = (
                        "Fits" if routed.get("match")
                        else f"Move to {routed.get('recommended_account', 'other account')}")
                else:
                    rows[-1]["Account check"] = "Unknown"
            if buy_date:
                wh = tax.winner_hold_ok(buy_date, today_iso)
                if wh.get("ok"):
                    rows[-1]["Holding days"] = int(wh.get("days", 0))
                    rows[-1]["366-day hold"] = "Yes" if wh.get("meets_366_day_rule") else "No"
                else:
                    rows[-1]["366-day hold"] = "Bad date"
                if sales:
                    wb = tax.wash_sale_blocked(sales, sym, buy_date)
                    if wb.get("ok"):
                        rows[-1]["Wash-sale block"] = (
                            f"Blocked (day {wb.get('days_since_loss_sale')})"
                            if wb.get("blocked") else "Clear")
                    else:
                        rows[-1]["Wash-sale block"] = "Unknown"
    frame = pd.DataFrame(rows)
    if not frame.empty:
        cost_s = pd.to_numeric(frame["Cost ($)"], errors="coerce")
        val_s = pd.to_numeric(frame["Value ($)"], errors="coerce")
        total = float(val_s.sum(min_count=1)) if val_s.notna().any() else np.nan
        if np.isfinite(total) and total > 0:
            frame["Weight %"] = (val_s / total * 100.0).round(1)
        frame["Gain ($)"] = (val_s - cost_s).round(2)
    return frame, sell_alerts

@st.cache_data(ttl=21600, show_spinner=False)
def run_failed_company_audit() -> dict:
    bankrupt_cases = []
    for cik, as_of in (
        ("0000719739", "2022-12-31"), ("0000886158", "2022-12-31"), ("0001813756", "2023-06-30"),
        ("0000867773", "2024-06-30"), ("0000084129", "2023-06-30"), ("0001657853", "2020-03-31"),
        ("0001592058", "2022-12-31"), ("0001483510", "2024-03-31"), ("0000768835", "2024-06-30"),
        ("0001008654", "2024-06-30"), ("0000895126", "2020-03-31"), ("0001498710", "2024-09-30"),
        ("0001720990", "2024-03-31"), ("0001820630", "2023-06-30"), ("0001759546", "2023-03-31"),
    ):
        row = {"CIK": cik, "Data filed by": as_of, "7-check score": np.nan, "Lost money": "N/A", "Negative op. cash": "N/A"}
        try:
            g = fetch_gaap_facts(cik)
            ni = list(annual_facts(g, ["NetIncomeLoss", "ProfitLoss"], as_of).values())
            cf = list(annual_facts(g, ["NetCashProvidedByUsedInOperatingActivities",
                                       "NetCashProvidedByUsedInOperatingActivitiesContinuingOperations"], as_of).values())
            row.update({
                "7-check score": pit_score(g, as_of),
                "Lost money": ("Yes" if ni[-1] < 0 else "No") if ni else "N/A",
                "Negative op. cash": ("Yes" if cf[-1] < 0 else "No") if cf else "N/A",
            })
        except Exception as exc:
            _swallow('run_failed_company_audit', exc)
        bankrupt_cases.append(row)
    delistings = []
    try:
        dr = requests.get("https://efts.sec.gov/LATEST/search-index?forms=25,25-NSE,15-12B&startdt=2025-01-01", headers=SEC_HEADERS, timeout=8)
        if dr.status_code == 200:
            for h in dr.json().get("hits", {}).get("hits", [])[:6]:
                src = h.get("_source", {})
                delistings.append({
                    "Date": src.get("file_date", ""),
                    "Form": src.get("form", ""),
                    "Company": ", ".join(src.get("display_names", []))[:60],
                })
    except Exception as exc:
        _swallow('run_failed_company_audit', exc)
    return {"bankrupt_df": pd.DataFrame(bankrupt_cases), "delist_df": pd.DataFrame(delistings)}

# ==============================================================================
# POINT-IN-TIME BACKTEST + FACTOR & CREDIT DATA
# ==============================================================================
PIT_UNIVERSE = ("AAPL MSFT INTC CSCO IBM ORCL QCOM TXN KLAC HPQ GE MMM BA CAT HON FDX UPS "
                "F GM KO PEP PG KHC CL KMB WMT TGT KSS M NKE SBUX MCD DIS T VZ CMCSA XOM CVX "
                "SLB HAL JNJ PFE MRK BMY ABT MDT UNH CVS NEM FCX DOW NUE AAL PARA WHR HAS")

# annual_facts: imported from sec_helpers

def pit_score(gaap: dict, as_of: str) -> float:
    """0-100 quality score using only what had been filed by as_of."""
    def get(*tags):
        return annual_facts(gaap, list(tags), as_of)
    assets = get("Assets")
    nis = get("NetIncomeLoss", "ProfitLoss")
    ocfs = get("NetCashProvidedByUsedInOperatingActivities",
               "NetCashProvidedByUsedInOperatingActivitiesContinuingOperations")
    full = [d for d in assets if d in nis and d in ocfs]
    if not full:
        return np.nan
    end = full[-1]
    year_ago = [d for d in assets if 330 <= (pd.Timestamp(end) - pd.Timestamp(d)).days <= 400]
    if not year_ago or (pd.Timestamp(as_of) - pd.Timestamp(end)).days > 550:
        return np.nan  # no prior year, or stale filer
    prev, ni, ocf = year_ago[-1], nis[end], ocfs[end]
    op = get("OperatingIncomeLoss").get(end)
    eq = get("StockholdersEquity",
             "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest").get(end)
    sh = get("WeightedAverageNumberOfDilutedSharesOutstanding",
             "CommonStockSharesOutstanding")
    if assets[end] <= 0 or assets[prev] <= 0:
        return np.nan
    ta = assets[end]
    checks = [
        ni / ta > 0.06,
        ocf / ta > 0.10,
        ocf > ni,
        assets[end] / assets[prev] - 1 < 0.14,
        end in sh and prev in sh and sh[end] <= sh[prev] * 1.005,
        op is not None and op / ta > 0.10,
        eq is not None and eq > 0 and (ta - eq) / ta < 0.65,
    ]
    return 100.0 * sum(checks) / len(checks)

# fetch_gaap_facts: imported from sec_helpers

@st.cache_data(ttl=86400, show_spinner=False)
def fetch_french_factors() -> pd.DataFrame:
    """Monthly Fama-French 5 factors + momentum (Kenneth French Data Library)."""
    base = "https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/"
    frames = []
    for name in ("F-F_Research_Data_5_Factors_2x3_CSV.zip", "F-F_Momentum_Factor_CSV.zip"):
        r = requests.get(base + name, timeout=20)
        r.raise_for_status()
        with zipfile.ZipFile(io.BytesIO(r.content)) as z:
            lines = z.read(z.namelist()[0]).decode("latin-1").splitlines()
        head = next(l for l in lines if l.startswith(","))
        rows = [l for l in lines if re.match(r"^\s*\d{6}\s*,", l)]
        df = pd.read_csv(io.StringIO("\n".join([head] + rows)), index_col=0)
        df.index = pd.to_datetime([str(i).strip() for i in df.index], format="%Y%m").to_period("M")
        df.columns = [c.strip() for c in df.columns]
        frames.append(df / 100.0)
    return frames[0].join(frames[1], how="inner")

def factor_attribution(monthly: pd.Series, factors: pd.DataFrame) -> dict:
    d = factors.join(monthly.rename("p"), how="inner").dropna()
    if len(d) < 36:
        return {}
    names = [c for c in d.columns if c not in ("RF", "p")]
    X = np.column_stack([np.ones(len(d)), d[names].values])
    y = (d["p"] - d["RF"]).values
    coef = np.linalg.lstsq(X, y, rcond=None)[0]
    resid = y - X @ coef
    cov = np.linalg.pinv(X.T @ X) * (resid @ resid) / (len(d) - X.shape[1])
    return {"months": len(d), "alpha_pct_yr": coef[0] * 1200, "alpha_t": coef[0] / np.sqrt(cov[0, 0]),
            "betas": dict(zip(names, np.round(coef[1:], 2)))}

def perf_stats(m: pd.Series) -> dict:
    curve = (1 + m).cumprod()
    dd = (curve / curve.cummax().clip(lower=1.0) - 1).min()
    return {"CAGR %": round((curve.iloc[-1] ** (12 / len(m)) - 1) * 100, 1),
            "Volatility %": round(m.std() * np.sqrt(12) * 100, 1),
            "Max Drawdown %": round(dd * 100, 1)}

def tie_fair_weights(scores: pd.Series, top_n: int, sectors: dict, cap: int) -> pd.Series:
    """Slots per stock. Names tied on score share the remaining slots equally."""
    left, used, w = float(top_n), {}, {}
    for _, tier in reversed(list(scores.groupby(scores))):
        if left <= 1e-9:
            break
        share = min(1.0, left / len(tier))
        keys = pd.Series({t: sectors.get(t, t) for t in tier.index})
        for sec, members in keys.groupby(keys):
            f = share
            if cap:
                f = min(share, max(cap - used.get(sec, 0.0), 0.0) / len(members))
            for t in members.index:
                if f > 0:
                    w[t] = f
            used[sec] = used.get(sec, 0.0) + f * len(members)
            left -= f * len(members)
    return pd.Series(w, dtype=float)

def plan_membership(m: pd.DataFrame, cik_map: dict, since: str = "2012-06-30"):
    """From ticker,start_date,end_date[,cik]: (entries to test, membership periods, rows needing a CIK)."""
    m = m.copy()
    m.columns = [c.strip().lower() for c in m.columns]
    if "cik" not in m:
        m["cik"] = np.nan
    m["ticker"] = m["ticker"].astype(str).str.upper().str.strip().str.replace(".", "-", regex=False)
    start = pd.to_datetime(m["start_date"])
    end = pd.to_datetime(m["end_date"])
    m["start_date"] = start.dt.strftime("%Y-%m-%d")
    m["end_date"] = end.dt.strftime("%Y-%m-%d").fillna("9999-12-31")
    m = m[m["end_date"] > since]
    entries, periods, need = [], [], []
    for t, g in m.groupby("ticker"):
        cik = pd.to_numeric(g["cik"], errors="coerce").dropna()
        if len(cik):
            entries.append(f"{t}:{int(cik.iloc[-1])}")
        elif (g["end_date"] == "9999-12-31").any() and t in cik_map:
            entries.append(t)
        else:  # left the index: the symbol may now belong to someone else, so never guess
            need.append({"ticker": t, "start_date": g["start_date"].iloc[-1],
                         "end_date": g["end_date"].iloc[-1], "cik": "",
                         "cik_using_symbol_today_VERIFY": cik_map.get(t, "")})
        periods += [(t, a, b) for a, b in zip(g["start_date"], g["end_date"])]
    return tuple(entries), tuple(periods), pd.DataFrame(need)

def tiingo_monthly(t: str, key: str):
    """(adjusted closes, split-adjusted closes, splits) by month, saved to disk."""
    path = CACHE_DIR / f"tiingo2_{t}.csv"
    if not path.exists():
        r = requests.get(f"https://api.tiingo.com/tiingo/daily/{t}/prices", timeout=20,
                         params={"startDate": "2010-01-01", "token": key})
        if r.status_code == 429 or "request allocation" in r.text[:300]:
            raise RuntimeError("tiingo limit")
        r.raise_for_status()
        try:
            pd.DataFrame(r.json())[["date", "adjClose", "close", "splitFactor"]].to_csv(path, index=False)
        except OSError:
            pass  # read-only deploy: use the prices, skip the save
    d = pd.read_csv(path)
    d.index = pd.to_datetime(d["date"], utc=True).dt.tz_localize(None).dt.to_period("M")
    later = d["splitFactor"].iloc[::-1].cumprod().iloc[::-1] / d["splitFactor"]
    g = d.assign(c=d["close"] / later).groupby(level=0)
    adj = g["adjClose"].last()
    adj.index = adj.index.to_timestamp()
    return adj, g["c"].last(), g["splitFactor"].prod()

def pit_fair_value(gaap: dict, as_of: str, splits: pd.Series) -> float:
    """Median of a filing DCF and a filing earnings-power value, on today's split basis.

    The live rule uses several methods and the median. A past month has no analyst
    estimate, so the backtest uses the two methods that a filing alone supports.
    """
    ocf = annual_facts(gaap, ["NetCashProvidedByUsedInOperatingActivities"], as_of)
    capex = annual_facts(gaap, ["PaymentsToAcquirePropertyPlantAndEquipment",
                                "PaymentsToAcquireProductiveAssets"], as_of)
    tag = "WeightedAverageNumberOfDilutedSharesOutstanding"
    sh = annual_facts(gaap, [tag], as_of)
    ni = annual_facts(gaap, ["NetIncomeLoss", "ProfitLoss"], as_of)
    rev = annual_facts(gaap, ["Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax",
                              "SalesRevenueNet"], as_of)
    ends = [d for d in ocf if d in capex and d in sh]
    if not ends or (pd.Timestamp(as_of) - pd.Timestamp(ends[-1])).days > 550:
        return np.nan
    end = ends[-1]
    filed = max(x["filed"] for rows in gaap[tag]["units"].values() for x in rows
                if x.get("end") == end and x.get("filed", "9999") <= as_of)
    later = splits[(splits > 0) & (splits.index > pd.Period(filed, freq="M"))]
    shares = sh[end] * later.prod()
    if not (np.isfinite(shares) and shares > 0):
        return np.nan
    fcf_ps = (ocf[end] - capex[end]) / shares
    growth = _revenue_cagr({d: v for d, v in rev.items() if d <= end}, 3)
    dcf = _fv_dcf_value(fcf_ps, growth, COST_OF_EQUITY)
    eps = (ni[end] / shares) if end in ni else np.nan
    epv = (eps / COST_OF_EQUITY) if (np.isfinite(eps) and eps > 0) else np.nan
    return _fv_median([dcf, epv])

# ticker: (CIK confirmed against SEC filings or a CIK profile, last year it traded, bought out?)
DELISTED = {"ATVI": (718877, 2023, True), "TWTR": (1418091, 2022, True), "CELG": (816284, 2019, True),
            "XLNX": (743988, 2022, True), "CERN": (804753, 2022, True), "EMC": (790070, 2016, True),
            "RHT": (1087423, 2019, True), "SIVB": (719739, 2023, False)}

def _filed_10k_during(cik10: str, start: str, end: str) -> bool:
    """True if this CIK filed a 10-K while the company was in the index (guards against reused symbols)."""
    try:
        gaap = fetch_gaap_facts(cik10)
    except Exception as exc:
        _swallow('_filed_10k_during', exc)
        return False
    lo = pd.Timestamp(start)
    hi = pd.Timestamp(end) + pd.Timedelta(days=400)
    for tag in ("Assets", "NetIncomeLoss", "Revenues", "StockholdersEquity"):
        for rows in (gaap.get(tag) or {}).get("units", {}).values():
            for x in rows:
                if x.get("form", "").startswith("10-K") and x.get("filed"):
                    if lo <= pd.Timestamp(x["filed"]) <= hi:
                        return True
    return False

def edgar_name_candidates(name: str, limit: int = 4) -> list:
    r = sec_get("https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&type=10-K&owner=include&count=40"
                "&company=" + requests.utils.quote(re.sub(r"[,.]| (Inc|Corp|Corporation|Co|Ltd|plc)\b.*$", "", name,
                                                          flags=re.I).strip()))
    if r is None or r.status_code != 200:
        return []
    seen = []
    for c in re.findall(r"CIK=(\d{10})", r.text):
        if c not in seen:
            seen.append(c)
    return seen[:limit]

def resolve_ciks(need: pd.DataFrame, cik_map: dict, names: dict, limit: int = 40) -> pd.DataFrame:
    """Try to fill in CIKs. A guess is accepted only if that company filed a 10-K while in the index."""
    rows = []
    for _, r in need.head(limit).iterrows():
        t, found, how = r["ticker"], "", "not found"
        guesses = []
        if t in cik_map:
            guesses.append((str(cik_map[t]).zfill(10), "same symbol still files with the SEC"))
        for c in edgar_name_candidates(names.get(t, "")) if names.get(t) else []:
            guesses.append((c, f"EDGAR name search ({names[t]})"))
        for c, why in guesses:
            if _filed_10k_during(c, r["start_date"], r["end_date"] if r["end_date"] != "9999-12-31"
                                 else datetime.date.today().isoformat()):
                found, how = str(int(c)), why
                break
        rows.append({"ticker": t, "cik": found, "how": how, "name_used": names.get(t, "")})
    return pd.DataFrame(rows)

def wikipedia_removed_names() -> dict:
    """ticker -> company name for companies removed from the S&P 500 (Wikipedia's changes table)."""
    try:
        r = requests.get("https://en.wikipedia.org/wiki/List_of_S%26P_500_companies", timeout=20,
                         headers={"User-Agent": "StockGenie/1.0"})
        tables = pd.read_html(io.StringIO(r.text))
    except Exception as exc:
        _swallow('wikipedia_removed_names', exc)
        return {}
    for tb in tables:
        cols = [" ".join(map(str, c)) if isinstance(c, tuple) else str(c) for c in tb.columns]
        tick = [i for i, c in enumerate(cols) if "Removed" in c and "Ticker" in c]
        name = [i for i, c in enumerate(cols) if "Removed" in c and "Security" in c]
        if tick and name:
            out = {}
            for tk, nm in zip(tb.iloc[:, tick[0]], tb.iloc[:, name[0]]):
                if isinstance(tk, str) and isinstance(nm, str):
                    out[tk.strip().upper().replace(".", "-")] = nm.strip()
            return out
    return {}

def financial_subsector(cik: str, ticker: str):
    """Subsector name for banks, insurers and other financials, else None (SEC industry code)."""
    r = sec_get(f"https://data.sec.gov/submissions/CIK{cik}.json", cache_name=f"sub_sic_{cik}.json")
    try:
        sic = int(r.json().get("sic") or 0)
    except Exception as exc:
        _swallow('financial_subsector', exc)
        sic = 0
    if not (6000 <= sic <= 6411) or sic == 6324:
        return "Diversified Financials" if ticker in FINANCIAL_TICKERS and not sic else None
    if sic < 6100:
        return "Banking & Custody"
    if sic == 6411:
        return "Insurance Brokers"
    if 6310 <= sic <= 6321:
        return "Life & Health Insurance"
    if 6330 <= sic <= 6399:
        return "P&C Insurance"
    return "Asset & Wealth Management" if 6200 <= sic <= 6299 else "Diversified Financials"

def pit_financial_inputs(gaap: dict, as_of: str, splits: pd.Series):
    """(eps, book value per share, roe, eps growth) from filings made by as_of."""
    tag = "WeightedAverageNumberOfDilutedSharesOutstanding"
    ni = annual_facts(gaap, ["NetIncomeLoss", "ProfitLoss"], as_of)
    eq = annual_facts(gaap, ["StockholdersEquity"], as_of)
    sh = annual_facts(gaap, [tag], as_of)
    ends = [d for d in ni if d in eq and d in sh]
    if not ends or (pd.Timestamp(as_of) - pd.Timestamp(ends[-1])).days > 550:
        return None

    def shares(end):
        filed = max(x["filed"] for rows in gaap[tag]["units"].values() for x in rows
                    if x.get("end") == end and x.get("filed", "9999") <= as_of)
        return sh[end] * splits[(splits > 0) & (splits.index > pd.Period(filed, freq="M"))].prod()

    end = ends[-1]
    n, eps = shares(end), ni[end] / shares(end)
    if n <= 0 or eq[end] <= 0:
        return None
    old = ends[-4] if len(ends) >= 4 else ends[0]
    before = ni[old] / shares(old)
    years = (pd.Timestamp(end) - pd.Timestamp(old)).days / 365.25
    growth = (eps / before) ** (1 / years) - 1 if years >= 1 and before > 0 and eps > 0 else 0.0
    return eps, eq[end] / n, ni[end] / eq[end], growth

def buy_zone_rows(window_start, names, facts, raw, rets, last_full, as_of, kinds, targets) -> list:
    """For each month of the year: did stocks in the buy zone beat the other stocks tested?"""
    base = {}
    for t in names:
        if t not in raw:
            continue
        splits = raw[t][1]
        if kinds.get(t):  # banks and insurers: P/E and P/B model
            f = pit_financial_inputs(facts[t], as_of, splits)
            if f and f[0] > 0 and f[2] >= COST_OF_EQUITY:
                base[t] = f
        elif pit_score(facts[t], as_of) >= 70:  # stand-in for Core Quality
            base[t] = pit_fair_value(facts[t], as_of, splits)
    rows = []
    for k in range(12):
        m = window_start - 1 + k
        hits = []
        for t, v in base.items():
            close = raw[t][0]
            price, hi = close.get(m, np.nan), close.loc[m - 11:m].max()
            known = [x for d, x in targets.get(t, []) if m - 5 <= d <= m]
            target = known[-1] if known else 0.0
            if kinds.get(t):
                eps, bvps, roe, growth = v
                fv = compute_pe_pb_fair_value(price, eps, bvps, roe, growth, kinds[t], target)["fair_val"]
                hit = price <= fv * FINANCIAL_MOS and (price <= hi * 0.95 or growth >= 0.08)
            else:
                # Same rule as the live app: the middle of the values it has.
                fv = (_fv_median([v, target]) if (pd.notna(v) and target > 0)
                      else (v if pd.notna(v) else target))
                hit = price <= fv * 0.78 and price <= hi * 0.90
            if hit:
                hits.append(t)
        if not hits:
            continue
        for h in (1, 3, 12):
            if m + h <= last_full:  # rets include the loss when a stock disappears
                move = (1 + rets.loc[m + 1:m + h, list(names)].fillna(0)).prod() - 1
                diff = move[hits].mean() - move.mean()
                if pd.notna(diff):
                    rows.append({"h": h, "diff": diff * 100, "n": len(hits)})
    return rows

def random_portfolio_cagrs(windows: list, top_n: int, cost: float, sims: int = 1000) -> np.ndarray:
    """CAGR of portfolios that pick top_n names at random from each year's same pool."""
    rng = np.random.default_rng(0)
    total, months = np.ones(sims), 0
    for win in windows:
        growth = (1 + win.fillna(0)).cumprod().values  # months x stocks
        idx = np.argsort(rng.random((sims, growth.shape[1])), axis=1)[:, :top_n]
        end = growth[-1][idx].mean(axis=1)
        first = growth[0][idx].mean(axis=1)
        # Match the picked portfolio: the yearly cost comes off the first
        # month's return, so the year ends at end - cost * end / first.
        total *= end - cost * end / np.where(first > 0, first, np.nan)
        months += len(win)
    return (total ** (12 / months) - 1) * 100

@st.cache_data(ttl=86400, show_spinner=False)
def run_pit_backtest(tickers: tuple, top_n: int = 10, cost_bps: int = 20, tiingo_key: str = "",
                     inv_vol: bool = False, stop_pct: int = 0, sector_cap: int = 0,
                     delist_loss: int = 30, members: tuple = (),
                     target_rows: tuple = ()) -> dict:
    cik_map = load_sec_cik_map()
    facts, prices, skipped, limited, raw = {}, {}, [], False, {}
    for entry in tickers:
        t, _, given_cik = entry.partition(":")  # TICKER:CIK adds a delisted company
        try:
            if given_cik:  # Tiingo only, since Yahoo may reuse dead symbols
                h, close, splits = tiingo_monthly(t, tiingo_key)
                if t in DELISTED and h.index[-1].year > DELISTED[t][1] + 1:
                    raise ValueError("symbol now belongs to a different company")
                raw[t] = (close, splits)
            else:
                full = yf.Ticker(t).history(period="max", interval="1mo", auto_adjust=False)
                full = full.dropna(subset=["Close"])
                full.index = full.index.tz_localize(None).to_period("M")
                full = full[~full.index.duplicated(keep="last")]
                raw[t] = (full["Close"], full["Stock Splits"])
                h = full["Adj Close"].dropna()
                h.index = h.index.to_timestamp()
            if h.empty:
                raise ValueError("no prices")
            h.index = h.index.to_period("M")
            facts[t] = fetch_gaap_facts(given_cik.zfill(10) if given_cik else cik_map[t])
            prices[t] = h[~h.index.duplicated(keep="last")]
        except Exception as ex:
            limited = limited or str(ex) == "tiingo limit"
            skipped.append(t)
    sectors = {}
    if sector_cap:
        for t in prices:  # uses today's sector labels
            try:
                sectors[t] = yf.Ticker(t).info.get("sector") or t
            except Exception as exc:
                _swallow('run_pit_backtest', exc)
                sectors[t] = t
    try:
        spy = yf.Ticker("SPY").history(period="max", interval="1mo")["Close"].dropna()
    except Exception as exc:
        _swallow('run_pit_backtest', exc)
        spy = pd.Series(dtype=float)
    if spy.empty:
        return {"error": "SPY price history is unavailable, so the benchmark cannot be "
                         "built. Check the connection and run again.",
                "skipped": skipped, "limited": limited}
    spy.index = spy.index.tz_localize(None).to_period("M")
    spy_m = spy[~spy.index.duplicated(keep="last")].pct_change()
    px = pd.DataFrame(prices)
    rets = px.pct_change(fill_method=None)
    last_full = pd.Timestamp.today().to_period("M") - 1
    for t in px:  # a series that just stops is not a flat stock
        end = px[t].last_valid_index()
        if t in DELISTED and DELISTED[t][2]:
            continue  # bought out: no failure penalty
        if end is not None and end < last_full and end + 1 in rets.index:
            rets.loc[end + 1, t] = -delist_loss / 100
    strat, equal, picks, gaps = [], [], [], []
    windows, yearly, coverage, zone = [], [], [], []
    ciks = dict((e.partition(":")[0], e.partition(":")[2]) for e in tickers)
    kinds = {t: financial_subsector(ciks[t].zfill(10) if ciks[t] else cik_map[t], t) for t in prices}
    targets = {}
    for t, month, value in sorted(target_rows, key=lambda x: x[1]):
        targets.setdefault(t, []).append((pd.Period(month, freq="M"), value))
    for year in range(2012, last_full.year + 1):
        start = pd.Period(f"{year}-07", freq="M")  # buy at June close
        if start > last_full:
            break
        as_of = f"{year}-06-30"
        scores = pd.Series({t: pit_score(facts[t], as_of) for t in facts
                            if pd.notna(px[t].get(start - 1))
                            and (not members or t in {m for m, a, b in members if a <= as_of < b})},
                           dtype=float).dropna()
        if members:
            total = len({m for m, a, b in members if a <= as_of < b})
            coverage.append({"June": year, "Members": total, "Tested": len(scores),
                             "Coverage %": round(100 * len(scores) / max(total, 1))})
        if len(scores) < top_n * 2:
            priced = sum(pd.notna(px[t].get(start - 1)) for t in facts)
            gaps.append(f"{year} ({priced} had prices, {len(scores)} had usable filings)")
            # A year left out must not be counted as a year the strategy won.
            yearly.append({"From July": year, "Months": 0, "Picks %": np.nan,
                           "Universe %": np.nan, "SPY %": np.nan, "Excess %": np.nan,
                           "Rank IC": np.nan})
            continue
        slots = tie_fair_weights(scores, top_n, sectors, sector_cap)
        chosen = slots.index
        window = rets.loc[start:min(start + 11, last_full)]
        for names, out in ((chosen, strat), (scores.index, equal)):
            growth = (1 + window[list(names)].fillna(0)).cumprod()  # buy and hold
            picked = out is strat
            if picked and stop_pct:  # month-end stop, then hold cash until next June
                hit = (growth <= 1 - stop_pct / 100).shift(1, fill_value=False).astype(int).cummax().astype(bool)
                growth = growth.mask(hit).ffill()
            w = slots.reindex(growth.columns) if picked else pd.Series(1.0, index=growth.columns)
            if picked and inv_vol:  # calmer stocks get more money
                iv = 1 / rets.loc[start - 12:start - 1, list(names)].std()
                iv = iv.replace(np.inf, np.nan)
                w = w * iv.fillna(iv.median()).fillna(1.0)
            value = growth.mul(w / w.sum(), axis=1).sum(axis=1)
            m = value / value.shift(1).fillna(1.0) - 1
            m.iloc[0] -= cost_bps / 10000  # annual rebalance cost
            out.append(m)
        picks.append({"Bought": as_of, "Holdings": ", ".join(
            f"{t} ({v:.0%})" if v < 0.995 else t for t, v in slots.items())})
        windows.append(window[list(scores.index)])
        try:
            zone += buy_zone_rows(start, scores.index, facts, raw, rets, last_full, as_of, kinds, targets)
        except Exception as ex:
            print(f"Buy zone test skipped {year}: {ex}")
        fwd = (1 + window[list(scores.index)].fillna(0)).prod() - 1
        s_yr, e_yr = ((1 + x[-1]).prod() - 1 for x in (strat, equal))
        spy_yr = (1 + spy_m.reindex(window.index).fillna(0)).prod() - 1
        yearly.append({"From July": year, "Months": len(window), "Picks %": round(s_yr * 100, 1),
                       "Universe %": round(e_yr * 100, 1), "SPY %": round(spy_yr * 100, 1),
                       "Excess %": round((s_yr - e_yr) * 100, 1),
                       "Rank IC": round(scores.rank().corr(fwd.rank()), 2)})
    if not strat:
        return {"error": "Not enough data. Check your connection or add more tickers.", "skipped": skipped,
                "limited": limited}
    s, e = pd.concat(strat), pd.concat(equal)
    series = {"Quality picks": s, "Equal-weight universe": e, "SPY": spy_m.reindex(s.index)}
    out = {"stats": pd.DataFrame({k: perf_stats(v.dropna()) for k, v in series.items()}).T,
           "curve": pd.DataFrame({k: (1 + v.fillna(0)).cumprod() for k, v in series.items()}),
           "picks": pd.DataFrame(picks), "gaps": gaps, "skipped": skipped, "attr": {}}
    out["curve"].index = out["curve"].index.astype(str)
    y = pd.DataFrame(yearly)
    out["yearly"] = y
    out["coverage"], out["limited"] = pd.DataFrame(coverage), limited
    z = pd.DataFrame(zone)
    out["zone"] = pd.DataFrame([{"Held for (months)": h, "Months with signals": len(g),
                                 "Signals": int(g["n"].sum()), "Average edge %": round(g["diff"].mean(), 1),
                                 "Months it won %": round((g["diff"] > 0).mean() * 100)}
                                for h, g in z.groupby("h")]) if not z.empty else z
    sims = random_portfolio_cagrs(windows, top_n, cost_bps / 10000)
    full = y[y["Months"] == 12]
    ic = full["Rank IC"].dropna()
    half = len(full) // 2
    # A year with no usable filings has no excess return. Counting its blank as
    # a loss would understate the wins, and counting it as a win would overstate
    # them, so it is left out of the win count and named in the caption.
    excess = pd.to_numeric(full["Excess %"], errors="coerce").dropna()
    out["tests"] = {
        "beat_random": float((out["stats"].loc["Quality picks", "CAGR %"] > sims).mean() * 100),
        "random_median": float(np.median(sims)),
        "ic_mean": float(ic.mean()) if len(ic) else np.nan,
        "ic_t": float(ic.mean() / ic.std() * np.sqrt(len(ic))) if len(ic) > 2 and ic.std() > 0 else np.nan,
        "early": float(excess.iloc[:half].mean()) if len(excess) else np.nan,
        "late": float(excess.iloc[half:].mean()) if len(excess) else np.nan,
        "wins": int((excess > 0).sum()), "years": int(len(excess)),
        "years_skipped": int(len(full) - len(excess))}
    try:
        out["attr"] = factor_attribution(s, fetch_french_factors())
    except Exception as exc:
        _swallow('run_pit_backtest', exc)
    return out

@st.cache_data(ttl=86400, show_spinner=False)
def earnings_surprise_test(ticker: str, key: str) -> pd.DataFrame:
    """3-month return versus SPY after beats and misses (Alpha Vantage history)."""
    r = requests.get("https://www.alphavantage.co/query", timeout=20,
                     params={"function": "EARNINGS", "symbol": ticker, "apikey": key})
    q = r.json().get("quarterlyEarnings")
    if not q:
        raise ValueError("No data: check the ticker, key or 25-per-day limit.")
    px, spy = (yf.Ticker(t).history(period="max")["Close"] for t in (ticker, "SPY"))
    if px.empty or spy.empty:
        raise ValueError("No price history for the ticker or SPY, so the test cannot run.")
    rows = []
    for x in q:
        s = pd.to_numeric(x.get("surprisePercentage"), errors="coerce")
        rd = pd.to_datetime(x.get("reportedDate"), errors="coerce")
        if pd.isna(rd):
            continue
        if px.index.tz is not None and rd.tzinfo is None:
            rd = rd.tz_localize(px.index.tz)
        elif px.index.tz is None and rd.tzinfo is not None:
            rd = rd.tz_localize(None)
        d = rd + pd.Timedelta(days=1)
        # Both legs start on the same first close after the report day.
        a, b = px[px.index > d], spy[spy.index > d]
        common = a.index.intersection(b.index)
        if pd.notna(s) and d >= px.index[0] and len(common) > 63:
            a, b = px.loc[common], spy.loc[common]
            rows.append({"Result": "Beat" if s > 0 else "Miss or in line",
                         "vs SPY %": (a.iloc[63] / a.iloc[0] - b.iloc[63] / b.iloc[0]) * 100})
    return pd.DataFrame(rows).groupby("Result")["vs SPY %"].agg(["count", "mean", "median"]).round(1)

@st.cache_data(ttl=3600, show_spinner=False)
def fetch_credit_stress() -> pd.DataFrame:
    rows = []
    for sid, label in (("BAA10Y", "Baa credit spread %"), ("T10Y3M", "10Y minus 3M %"),
                       ("NFCI", "Financial conditions (above 0 = tight)")):
        try:
            r = requests.get(f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={sid}", timeout=10)
            r.raise_for_status()
            d = pd.read_csv(io.StringIO(r.text))
            v = pd.to_numeric(d.iloc[:, 1], errors="coerce")
            d, v = d[v.notna()], v.dropna()
            rows.append({"Indicator": label, "Latest": round(float(v.iloc[-1]), 2),
                         "Percentile of history": int((v <= v.iloc[-1]).mean() * 100),
                         "As of": str(d.iloc[-1, 0])})
        except Exception as exc:
            _swallow('fetch_credit_stress', exc)
    return pd.DataFrame(rows)

def render_buy_zone_metric(subset_df: pd.DataFrame, label: str = "In buy zone"):
    if subset_df is None or subset_df.empty or "Status" not in subset_df.columns:
        n = 0
    else:
        try:
            guarded = apply_quality_status(subset_df)
            n = int(guarded["Status"].astype(str).str.strip().str.upper()
                    .eq("IN BUY ZONE").sum())
        except Exception as exc:
            _swallow('buy_zone_metric_guard', exc)
            n = 0
    st.metric(
        label,
        f"{n} stocks",
        "None in buy zone now" if n == 0 else "Passed all buy rules",
        delta_color="normal" if n > 0 else "off",
        help="Count of stocks with the exact status IN BUY ZONE. A buy zone is a filter result, not a promise of profit.",
    )

def render_test_inspector(subset_df: pd.DataFrame, key_prefix: str):
    if subset_df.empty:
        return
    st.markdown("#### 🔎 Tap a Stock to Inspect Passed & Failed Tests")
    options = [
        f"{r['Ticker']} — {r['Company']} (Score {r['Composite Score']} • {r['Test Record']})"
        for _, r in subset_df.iterrows()
    ]
    choice = st.selectbox("Select stock", options, key=f"inspect_{key_prefix}", label_visibility="collapsed")
    # Index by position: a company name can hold " — ", which broke the lookup.
    row = subset_df.reset_index(drop=True).iloc[list(options).index(choice)]

    render_corridor_and_trend(row)
    changes = render_stock_changes(row, allow_network=False, key_prefix=f"inspect_{key_prefix}")
    render_report_archive(row, changes=changes, allow_network=False,
                          key_prefix=f"inspect_{key_prefix}_")
    render_watchlist_quick_add(row.get("Ticker", ""), row.get("Safe Buy / Stop"),
                               key_prefix=f"inspect_{key_prefix}_")
    render_fund_overlap(row.get("Ticker", ""), key_prefix=f"inspect_{key_prefix}_")
    render_fair_value_methods(row)
    render_investor_zones(row)
    render_forecaster_signals(row)
    render_institutional_audit(row)

    breakdown = row["Test Breakdown"] if "Test Breakdown" in row and isinstance(row["Test Breakdown"], dict) else {}

    passed = [k for k, v in breakdown.items() if v == 2]
    partial = [k for k, v in breakdown.items() if v == 1]
    failed = [k for k, v in breakdown.items() if v == 0]

    na = [k for k, v in breakdown.items() if v is None]
    st.markdown(
        f"**Evidence coverage:** {row.get('Evidence Coverage %', 0):.1f}%  |  "
        f"**Score before evidence adjustment:** {row.get('Pre-Evidence Score', 0):.1f}  |  "
        f"**Evidence adjustment:** {row.get('Evidence Adjustment %', 100):.1f}%"
    )
    detail_rows = row.get("Test Detail Breakdown", [])
    if isinstance(detail_rows, list) and detail_rows:
        st.dataframe(pd.DataFrame(detail_rows), width="stretch", hide_index=True)
        _swipe_hint()
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.markdown(f"**✅ Passed ({len(passed)})**")
        st.caption(", ".join(passed) if passed else "None")
    with c2:
        st.markdown(f"**⚠️ Partial ({len(partial)})**")
        st.caption(", ".join(partial) if partial else "None")
    with c3:
        st.markdown(f"**❌ Failed ({len(failed)})**")
        st.caption(", ".join(failed) if failed else "None")
    with c4:
        st.markdown(f"**⚪ Not scored ({len(na)})**")
        st.caption(", ".join(na) if na else "None")

# ==============================================================================
# 7. HEADLESS SCHEDULED MODE (FOR GITHUB ACTIONS WEEKDAY CRON + HOLDINGS MONITOR)
# ==============================================================================
def run_scheduled_headless():
    print(f"[{datetime.datetime.now(datetime.timezone.utc).isoformat()}] Starting scheduled discovery scan...")
    # A scheduled run is the cheapest place to warm the filing cache: it is not
    # a page visit, so it can spend the time, and the next page visit finds the
    # files already saved.
    print(f"SEC filings: {keep_sec_cache_warm()}.")
    cik_map = load_sec_cik_map(fresh=True)
    if len(cik_map) < 450:
        # Without the ticker list every name loses its SEC filing and the scan
        # looks fine at Low Data. Fail loudly instead of saving a broken record.
        raise SystemExit(f"Scan failed: the ticker to CIK map has only {len(cik_map)} names.")
    candidates, meta_map = discover_market_candidates(max_candidates=1600, fresh=True)
    # The weekly job runs three times on Monday. Each run takes one third of the
    # list, so no run hits the 40 minute limit and the whole index is covered by
    # the last run of the day. A single run of the app by hand takes a slice too.
    # The cron string decides the third. Choosing by wall-clock hour went wrong
    # when GitHub started the 20:05 run at 20:58, and that third was skipped.
    slot = os.environ.get("SCAN_SLOT", "").strip()
    hour = datetime.datetime.now(datetime.timezone.utc).hour
    if slot.startswith("30 14"):
        slice_no = 0
    elif slot.startswith("0 17") or slot.startswith("00 17"):
        slice_no = 1
    elif slot.startswith("30 19"):
        slice_no = 2
    else:
        slice_no = 0 if hour < 16 else (1 if hour < 18 else 2)
    override = os.environ.get("SCAN_SLICE", "").strip()
    if override.isdigit():
        slice_no = int(override) % 3
    if len(candidates) < 450:
        # A short list means the member page and the saved list both failed.
        raise SystemExit(f"Scan failed: only {len(candidates)} candidates, expected the S&P 500.")
    candidates = [c for i, c in enumerate(candidates) if i % 3 == slice_no]
    print(f"Scanning {len(candidates)} names (S&P 500 slice {slice_no + 1} of 3).")
    results = []
    for sym in candidates:
        row = analyze_single_ticker(sym, cik_map, meta_map=meta_map, pace=True)
        if row:
            results.append(row)

    if not results:
        # A green run that scanned nothing hides a blocked data feed. Fail loudly.
        raise SystemExit(f"Scan failed: 0 of {len(candidates)} audits returned data.")

    sec_ok = sum(1 for r in results
                 if str(r.get("CIK") or "").strip() or str(r.get("Latest Filing Date") or "").strip())
    if sec_ok < 0.8 * len(results):
        # No SEC filing links means every fundamental test is blank. Saving that
        # as a weekly scan poisons the forward record, so stop before the save.
        raise SystemExit(f"Scan failed: only {sec_ok} of {len(results)} names read a SEC "
                         "filing. The SEC data feed was not available.")

    df = pd.DataFrame(results).sort_values(
        by=["Composite Score", "Inst Pts (/20)", "ROIC Spread %"],
        ascending=[False, False, False],
    ).reset_index(drop=True)
    df.insert(0, "Rank", df.index + 1)
    df, pe_table = apply_live_sector_pe(df)
    df = apply_quality_status(df)
    print("Live sector P/E:", pe_table or "none (fixed table used)")

    log_scan(df)
    # Keep the whole run as well as the log row. A later backtest needs every
    # number the screen saw that day, not only the first slice of the index.
    try:
        archive = _helper("scan_archive")
        if archive is not None:
            print(f"Full scan saved: {archive.save_scan(df, slot=f'slot{slice_no + 1}').name}")
    except Exception as exc:
        print(f"Full scan not saved: {exc}")
    top10 = build_top10_portfolio(df, budget=100.0)
    excel_data = to_excel_bytes(df, top10)
    excel_name = f"Stock_Genie_{datetime.date.today().isoformat()}.xlsx"

    try:
        min_score = float(get_secret_default("ALERT_MIN_SCORE", "70"))
    except (TypeError, ValueError) as exc:
        _swallow('run_scheduled_headless', exc)
        min_score = 70.0
    send_summary = get_secret_default("ALERT_DAILY_SUMMARY", "0") in {"1", "true", "True"}

    # Check the user's holdings and watchlist once a day, not once per slice.
    # Both come from their own Streamlit secrets; the app writes no shared file.
    sell_hits = []
    if slice_no == 0:
        parsed_h = load_holdings()
        if parsed_h:
            try:
                macro_now = fetch_macro_regime()
                _, sell_hits = evaluate_user_holdings_list(parsed_h, cik_map, macro_now)
            except Exception as exc:
                print("holdings check skipped:", exc)
    watch_hits = []
    if slice_no == 0:
        wl_mod = _helper("watchlist")
        watch_rows = _load_watchlist()
        if wl_mod is not None and watch_rows:
            today_w = datetime.date.today()

            def _fresh_saved(sym):
                # A saved close more than 10 days old is not a price alert.
                p = _saved_price_lookup(sym)
                as_of = pd.to_datetime(p.get("as_of"), errors="coerce")
                if pd.notna(as_of) and (today_w - as_of.date()).days <= 10:
                    return {**p, "source": "saved"}
                return {}

            try:
                wtable = wl_mod.check_rows(watch_rows, _fresh_saved)
                watch_hits = wtable[wtable["Hit"]].to_dict("records")
            except Exception as exc:
                print("watchlist check skipped:", exc)

    buy_hits = df[
        buy_alert_mask(df)
        & (df["Composite Score"] >= min_score)
    ]

    # One alert per signal per day. Three crons a day would otherwise send the
    # same email again each time.
    alert_log = CACHE_DIR / f"alerted_{datetime.date.today().isoformat()}.txt"
    try:
        already = set(alert_log.read_text().split()) if alert_log.exists() else set()
    except OSError as exc:
        _swallow('run_scheduled_headless', exc)
        already = set()
    buy_hits = buy_hits[~buy_hits["Ticker"].map(lambda t: f"B:{t}").isin(already)]
    sell_hits = [h for h in sell_hits if f"S:{h['Ticker']}:{h['Action']}" not in already]
    watch_hits = [h for h in watch_hits
                  if f"W:{h['Ticker']}:{datetime.date.today()}" not in already]

    nl = chr(10)
    if buy_hits.empty and not sell_hits and not watch_hits and not send_summary:
        print(f"Scan complete ({len(df)} corporations audited). No Buy Zone, Holdings Sell or "
              "Watchlist target alerts triggered.")
        return

    sections = []
    subject_parts = []
    sms_parts = []
    if sell_hits:
        subject_parts.append(f"SELL ALERT: {', '.join(h['Ticker'] for h in sell_hits)}")
        sms_parts.append("SELL: " + "; ".join(f"{h['Ticker']} ({h['Action']})" for h in sell_hits))
        sections.append(
            f"HOLDINGS SELL / TRIM ALERTS ({datetime.date.today()}):{nl}"
            + nl.join(f"• {h['Ticker']} (${h['Price']:.2f}) -> {h['Action']}: {h['Reason']}" for h in sell_hits)
        )
    if watch_hits:
        subject_parts.append("Watchlist target: " + ", ".join(h["Ticker"] for h in watch_hits))
        sms_parts.append("WATCH: " + "; ".join(
            f"{h['Ticker']} ${h['Price']} <= ${h['Target']}" for h in watch_hits))
        sections.append(
            f"WATCHLIST TARGET HITS ({datetime.date.today()}):{nl}"
            + nl.join(f"{h['Ticker']} | Price: ${h['Price']} <= Target: ${h['Target']} | "
                      f"As of: {h['As of']} ({h['Source']})" for h in watch_hits)
        )
    if not buy_hits.empty:
        subject_parts.append(f"Buy Zone: {', '.join(buy_hits['Ticker'].tolist())}")
        sms_parts.append("BUY ZONE: " + "; ".join(f"{r['Ticker']} ${r['Price']}" for _, r in buy_hits.iterrows()))
        sections.append(
            f"BUY-ZONE HITS ({datetime.date.today()}):{nl}"
            + nl.join(f"{r['Ticker']} ({r['Company']}) | Price: ${r['Price']} <= Buy: {_money(r.get('Safe Buy / Stop'))} | Score: {r['Composite Score']}/100 ({r['Test Record']})" for _, r in buy_hits.iterrows())
        )
    if not sections:
        top_core = df[df["Bucket"] == "Core Quality"].head(3)
        subject_parts.append(f"Stock Genie Daily Digest ({datetime.date.today()})")
        core_lines = [
            f"• {r['Ticker']}: {_money(r['Price'])} | Buy Target {_money(r.get('Safe Buy / Stop'))} ({r['Status']}) | Score {r['Composite Score']}"
            for _, r in top_core.iterrows()
        ]
        sections.append(
            f"Stock Genie Daily Digest ({datetime.date.today()}):{nl}"
            f"{len(df)} corporations audited.{nl}Top Core Quality Watchlist:{nl}"
            + nl.join(core_lines)
        )
        sms_parts.append(f"Daily Scan: {len(df)} audited.")

    subject = " | ".join(subject_parts)
    body_txt = f"{nl}{nl}".join(sections) + f"{nl}{nl}Full 7-tab Excel scan workbook is attached."
    sms_txt = " | ".join(sms_parts)

    carrier_sel = get_secret_default("ALERT_CARRIER", "None (Push / Email Only)")
    logs = dispatch_alerts(
        subject=subject,
        body_text=body_txt,
        short_sms=sms_txt,
        ntfy_topic=get_secret_default("NTFY_TOPIC", ""),
        recipient_email=get_secret_default("ALERT_RECIPIENT_EMAIL", ""),
        phone_digits=get_secret_default("ALERT_PHONE", ""),
        carrier_domain=CARRIER_GATEWAYS.get(carrier_sel, ""),
        sender_email=get_secret_default("SENDER_GMAIL", ""),
        sender_app_pw=get_secret_default("GMAIL_APP_PASSWORD", ""),
        excel_bytes=excel_data,
        excel_filename=excel_name,
    )
    for l in logs:
        print(l)
    if any(l.startswith(("Email sent", "Phone push sent", "SMS text sent")) for l in logs):
        keys = [f"B:{t}" for t in buy_hits["Ticker"]] + [
            f"S:{h['Ticker']}:{h['Action']}" for h in sell_hits] + [
            f"W:{h['Ticker']}:{datetime.date.today()}" for h in watch_hits]
        try:
            with alert_log.open("a") as fh:
                for k in keys:
                    fh.write(k + chr(10))
        except OSError as exc:
            _swallow('run_scheduled_headless', exc)

if "--scheduled" in sys.argv:
    run_scheduled_headless()
    sys.exit(0)


def run_whole_market_headless():
    """Deep-scan one slice of the wide list for the whole-market GitHub job.

    The same 16-test audit as the index scan, over the names in data/wide_screen.csv.
    The job runs several slices at once; each slice saves its part every 25 names,
    so a failed or timed-out slice keeps what it finished.

    Set WHOLE_MARKET_MISSING=1 to audit only the names that have no saved row yet.
    Each filled row goes into the slice part that owns its ticker, so a later
    full scan replaces it in place.
    """
    print(f"[{datetime.datetime.now(datetime.timezone.utc).isoformat()}] "
          "Starting whole-market deep scan slice...", flush=True)
    wm = _helper("whole_market")
    if wm is None:
        raise SystemExit("Whole-market scan failed: the helper did not load "
                         f"(tools/whole_market.py: {_helper_reason('whole_market')}).")
    try:
        slice_no = int(os.environ.get("WHOLE_MARKET_SLICE", "0"))
        slices = max(1, int(os.environ.get("WHOLE_MARKET_SLICES", "12")))
        limit = int(os.environ.get("WHOLE_MARKET_LIMIT", "0") or 0)
    except ValueError as exc:
        raise SystemExit(f"Whole-market scan failed: bad slice setting ({exc}).")
    slice_no %= slices
    missing_mode = os.environ.get("WHOLE_MARKET_MISSING", "").strip() == "1"
    uni = wm.universe()
    all_names = uni["ticker"].tolist()
    if missing_mode:
        mine = wm.missing_names()
        if limit > 0:
            mine = mine[:limit]
        print(f"Whole market: retry of {len(mine)} missing names of "
              f"{len(all_names):,}.", flush=True)
    else:
        mine = wm.slice_of(all_names, slice_no, slices)
        if limit > 0:
            mine = mine[:limit]
        print(f"Whole market: slice {slice_no + 1} of {slices}, "
              f"{len(mine)} names of {len(all_names):,}.", flush=True)
    if not mine:
        raise SystemExit("Whole-market scan failed: the slice is empty. "
                         "Check data/wide_screen.csv.")
    cik_map = load_sec_cik_map(fresh=True)
    meta_map = {}
    for _, r in uni.iterrows():
        sym = str(r["ticker"])
        meta_map[sym] = {"Company": str(r.get("name") or sym),
                         "Sector": "", "Industry": "", "Country": "United States"}
        cik = str(r.get("cik") or "").strip()
        if cik:
            try:
                cik_map[sym] = str(int(float(cik))).zfill(10)
            except ValueError as exc:
                _swallow("whole_market_scan", exc)
    rows, failed = [], []
    started = time.time()
    for i, sym in enumerate(mine, 1):
        res = None
        try:
            res = analyze_single_ticker(sym, cik_map, meta_map=meta_map, pace=True,
                                        allow_partnership=True)
        except Exception as exc:          # one bad name must not stop the slice
            _swallow("whole_market_scan", exc)
        if res:
            rows.append(res)
        else:
            failed.append(sym)
        if i % 25 == 0 or i == len(mine):
            if missing_mode:
                got = wm.add_rows(rows, failed=failed)
                saved = f"{got.get('added', 0)} rows filled into slice parts"
            else:
                wm.save_part(rows, slice_no, total=len(mine), done=i, failed=failed,
                             finished=(i == len(mine)))
                saved = f"slice {slice_no + 1} saved"
            print(f"  {i}/{len(mine)} done, {len(rows)} audited, {len(failed)} failed, "
                  f"{time.time() - started:.0f}s, {saved}", flush=True)
    if not rows:
        raise SystemExit(f"Whole-market scan failed: 0 of {len(mine)} names returned an audit.")
    if missing_mode:
        print(f"Whole-market missing-name retry done: {len(rows)} of {len(mine)} names audited, "
              f"{len(failed)} still missing. Run tools/whole_market.py --merge next.", flush=True)
    else:
        print(f"Whole-market slice {slice_no + 1} saved: {len(rows)} of {len(mine)} names audited, "
              f"{len(failed)} failed.", flush=True)


if "--whole-market" in sys.argv:
    run_whole_market_headless()
    sys.exit(0)

# ==============================================================================
# 8. MAIN MOBILE APP INTERFACE
# ==============================================================================
logo_b64 = base64.b64encode(LOGO_SVG.encode()).decode()
st.markdown(
    "<style>@import url('https://fonts.googleapis.com/css2?family=Bangers&display=swap');</style>"
    "<div style='display:flex;align-items:center;gap:12px'>"
    f"<img src='data:image/svg+xml;base64,{logo_b64}' width='72' alt='Masked cartoon cat'>"
    "<div><div style='font-size:2.2rem;font-weight:800;line-height:1.3;padding-top:0.15em'>Stock Genie</div>"
    "<div style=\"font-family:Bangers,cursive;font-size:1.35rem;letter-spacing:2px;color:#8b4fd6\">"
    "Catman Softworks</div></div></div>",
    unsafe_allow_html=True,
)
st.caption("Find stocks that passed the 16 tests and sit in the buy zone. Check one stock, "
           "browse a scan, or test a rule on past years. Research and sorting aid only — not "
           "investment advice. A higher score ranks today's rules and does not prove future "
           "returns. Data can be delayed or incomplete; verify before you act.")

with st.container(border=True):
    st.markdown("#### 👋 Start here — three ways to use Stock Genie")
    st.caption("A stock scanner checks many rules for you. It shows which stocks pass and why. "
               "It does not promise that a stock will go up.")
    s1, s2, s3 = st.columns(3)
    with s1:
        st.markdown("**1. Check one stock**")
        st.caption("Use the **Check one stock** box below. Type a ticker to see its score, buy "
                   "zone, fair value and the reason for each test.")
    with s2:
        st.markdown("**2. Find names to review**")
        st.caption("Open **Search the whole market** below, or run a scan and use the result "
                   "tabs. Start with names that passed 2 or more tests and are in the buy zone.")
    with s3:
        st.markdown("**3. Test an idea**")
        st.caption("Use **Backtest Area** to test a rule on past years. Open **Investor methods** "
                   "to see what famous investors look for.")
    has_scan = (isinstance(st.session_state.get("scan_df"), pd.DataFrame)
                and not st.session_state["scan_df"].empty)
    if has_scan:
        opened_scan = st.session_state.get("loaded_saved_scan") or {}
        if opened_scan:
            st.success(f"Opened saved scan from {_saved_scan_when(opened_scan.get('saved_utc'))} "
                       f"with {len(st.session_state['scan_df']):,} stocks. Use the scorecard "
                       "tabs near the bottom of the page to browse it.")
        else:
            st.success(f"A saved scan is ready with {len(st.session_state['scan_df']):,} stocks. "
                       "Use the scorecard tabs near the bottom of the page to browse it.")
    else:
        st.info("No scan is loaded yet. Open **📂 Saved scans** near the bottom of the page "
                "(or in the menu on the left) to load a saved scan, check one stock below, or "
                "use **Run Full Market Discovery Scan** in the Run a fresh market scan box below. "
                "The menu on the left jumps to any part of the page.")
    with st.expander("📖 New here? Read the 60-second guide", expanded=False):
        st.markdown("**The four words that matter**")
        _html_table(pd.DataFrame([
            ("Composite Score", "A 0-100 total from the 16 tests. A higher score means more tests passed and stronger numbers."),
            ("Tests passed", "How many of the 16 tests earned points. A full pass earns 2, a part pass earns 1, and a fail earns 0."),
            ("In buy zone", "The exact status IN BUY ZONE. The price is at or below the safe buy price and the quality rules passed. It is not a promise of profit."),
            ("Data coverage", "The share of test weight with real data. A blank cell means missing data, not a zero."),
            ("NO SAFE BUY", "The research strict check failed at least one rule: price is too high, the trend is down, or profit or value is weak. Do not treat it as a safe buy."),
            ("WAIT", "The research strict limit exists, but the price is above it. Wait for a lower price."),
            ("Low Data", "Too few of the 16 tests had real data. The app hides the score and buy status instead of guessing."),
        ], columns=["Word", "Plain meaning"]))
        st.markdown("**What this app cannot tell you**")
        st.markdown("- It cannot tell you that a stock will go up. A higher score is a ranking of today's rules, not proof of profit.\n"
                   "- The frozen method has not proven an edge. See **🏛️ Track record & proof** for the tests it fails.\n"
                   "- It does not have old point-in-time fundamentals or old analyst targets, so it cannot promise a backtest would repeat.\n"
                   "- A blank cell means missing data, not zero. Headlines and AI text are leads, not scores or facts.\n"
                   "- It is research only, not personal investment advice.")
        st.markdown("**Where to find things**")
        _html_table(pd.DataFrame([
            ("Check one stock", "The 'Check one stock' box near the top: full 16-test audit for one ticker."),
            ("What big investors hold", "🐋 Big investor portfolios below Check one stock, or the menu on the left. Click an investor to see the full 13F holdings."),
            ("Fund ownership of a stock", "In Check one stock under Overview, in saved-scan detail, and in My holdings."),
            ("Today's market", "📌 Today at a glance."),
            ("Best names in today's scan", "Scorecard tabs: 🏆 Top 10 picks, 💎 Core Quality, ⚡ Tactical, 🌍 International."),
            ("Whole market list", "🌐 Search the whole market: passed tests, buy zone and one-stock detail."),
            ("Test a rule on past years", "📊 Backtest Area."),
            ("Famous investor checklists", "📚 Investor methods tab."),
            ("Run a new scan", "The Run a fresh market scan box below Check one stock, or 🚀 Run a full scan in the menu on the left."),
            ("My holdings and watchlist", "💼 My holdings and 🎯 Watchlist & price targets, or the menu on the left."),
            ("Proof and warnings", "🏛️ Track record & proof, and 📖 What the words mean."),
        ], columns=["If you want to…", "Go to"]))
        st.caption("Screens filter the list. They are not a promise of profit. Only exact "
                   "IN BUY ZONE is the app's buy status.")

macro = fetch_macro_regime()
render_sidebar_nav(macro)


def _macro_fmt(key: str, template: str, dash: str = "N/A") -> str:
    """Format one macro value, or show N/A when the feed gave nothing."""
    value = _num(macro.get(key))
    return template.format(value) if np.isfinite(value) else dash


with st.expander(f"🌍 Market conditions — {macro['regime']} (Buffett {_macro_fmt('buffett_pct', '{:.1f}%')} | Curve {_macro_fmt('spread_10_2', '{:+.2f}%')})", expanded=False):
    st.caption("Background for the whole market. These numbers do not change any stock's score or buy zone.")
    buffett_now = _num(macro.get("buffett_pct"))
    spread_now = _num(macro.get("spread_10_2"))
    mc1, mc2 = st.columns(2)
    with mc1:
        st.metric("Buffett Mkt Cap/GDP", _macro_fmt("buffett_pct", "{:.1f}%"), macro["buffett_status"],
                  delta_color="inverse" if (np.isfinite(buffett_now) and buffett_now >= 135) else "normal")
        st.metric("Credit (HYG/IEF · VIX)", f"VIX {_macro_fmt('vix', '{:.1f}')}",
                  f"{macro['credit_status']} ({_macro_fmt('hyg_ief_chg', '{:+.1f}%')})")
    with mc2:
        st.metric("Treasury 10Y – 2Y", _macro_fmt("spread_10_2", "{:+.2f}%"),
                  f"{macro['curve_status']} (10Y {_macro_fmt('y10', '{:.2f}%')})",
                  delta_color="inverse" if (np.isfinite(spread_now) and spread_now < 0) else "normal")
        st.metric("Equity Risk Premium", _macro_fmt("erp_pct", "{:+.2f}%"),
                  f"{macro['erp_status']} (SPX {_macro_fmt('sp_vs_dma', '{:+.1f}%')} DMA)")
    st.metric("High-Yield Spread (FRED · context only)", _macro_fmt("hy_oas", "{:.2f}%"),
              f"{_macro_fmt('hy_oas_chg', '{:+.2f} pt')} in 1 month · {macro.get('hy_oas_date') or 'N/A'}")
    st.caption("The high-yield spread is context only. It is not an input to the regime call "
               "or the cash cushion. Source: FRED BAMLH0A0HYM2 (ICE BofA US High Yield OAS). "
               f"VIX source: {macro.get('vix_source', 'N/A')}.")
    st.caption(f"**Guidance:** {macro['guidance']} *(US Mkt ~{_macro_fmt('mkt_cap_t', '${:.1f}T')} vs GDP {_macro_fmt('gdp_t', '${:.1f}T')} · as of {macro['as_of']})*")

@st.cache_data(ttl=3600, show_spinner=False)
def _data_freshness_line() -> str:
    """One short line with the date of each saved data source, for the top summary."""
    root = Path(__file__).resolve().parent
    bits: list[str] = []
    scan_stamp = ""
    try:
        idx = pd.read_csv(root / "cache" / "scans" / "index.csv")
        for col in ("saved_utc", "saved", "date", "when"):
            if col in idx.columns and len(idx):
                scan_stamp = str(idx[col].astype(str).max())[:10]
                break
        if not scan_stamp:
            files = sorted((root / "cache" / "scans").glob("*.csv.gz"))
            if files:
                scan_stamp = datetime.datetime.fromtimestamp(
                    files[-1].stat().st_mtime, datetime.timezone.utc).strftime("%Y-%m-%d")
    except Exception as exc:
        _swallow("data_freshness_scan", exc)
    bits.append("saved scan: " + (scan_stamp or "not saved"))
    try:
        smj = json.loads((root / "data" / "smart_money.json").read_text())
        inv = smj.get("investors", {}) if isinstance(smj, dict) else {}
        periods = [str(v.get("period") or "") for v in inv.values()
                   if isinstance(v, dict) and v.get("period")]
        gen = str(smj.get("generated_utc") or "")[:10] if isinstance(smj, dict) else ""
        if periods:
            bits.append("13F: " + max(periods) + (f" (saved {gen})" if gen else ""))
        else:
            bits.append("13F: not saved")
    except Exception as exc:
        _swallow("data_freshness_13f", exc)
        bits.append("13F: not saved")
    try:
        sh = pd.read_csv(root / "data" / "short_interest.csv.gz", usecols=["settlement"])
        dates = sh["settlement"].dropna().astype(str)
        bits.append("short interest: " + (dates.max()[:10] if len(dates) else "not saved"))
    except Exception as exc:
        _swallow("data_freshness_short", exc)
        bits.append("short interest: not saved")
    try:
        ins = pd.read_csv(root / "data" / "insider_monthly.csv.gz", usecols=["month"])
        months = ins["month"].dropna().astype(str)
        bits.append("insider trades: " + (months.max()[:10] if len(months) else "not saved"))
    except Exception as exc:
        _swallow("data_freshness_insider", exc)
        bits.append("insider trades: not saved")
    try:
        now = datetime.datetime.now(datetime.timezone.utc)
        year, month = now.year, now.month
        nxt = None
        for _ in range(4):
            for day in (1, 15):
                when = datetime.datetime(year, month, day, 10, tzinfo=datetime.timezone.utc)
                if when > now and (nxt is None or when < nxt):
                    nxt = when
            month += 1
            if month > 12:
                month = 1
                year += 1
        if nxt is not None:
            bits.append("next planned refresh: " + nxt.strftime("%Y-%m-%d 10:00 UTC"))
    except Exception as exc:
        _swallow("data_freshness_next", exc)
    return ("Data dates — " + " · ".join(bits)
            + ". The full two-week refresh is planned for the 1st and 15th at 10:00 UTC. "
            "A missing key skips only that source.")


@st.cache_data(ttl=3600, show_spinner=False)
def _saved_news_for_ticker(ticker: str, limit: int = 8) -> pd.DataFrame:
    """Latest saved headlines for one ticker from the two-week news archive."""
    path = Path(__file__).resolve().parent / "data" / "news_archive.csv.gz"
    if not path.exists() or not str(ticker or "").strip():
        return pd.DataFrame()
    try:
        d = pd.read_csv(path, dtype=str, keep_default_na=False)
    except Exception:
        return pd.DataFrame()
    if "ticker" not in d.columns:
        return pd.DataFrame()
    key = str(ticker).strip().upper().replace(".", "-")
    t = d["ticker"].astype(str).str.strip().str.upper().str.replace(".", "-", regex=False)
    out = d[t.eq(key)].copy()
    if out.empty:
        return out
    if "published" in out.columns:
        out = out.sort_values("published", ascending=False)
    if "headline" in out.columns:
        out = out.drop_duplicates("headline")
    keep = [c for c in ("published", "headline", "source", "url", "source_type") if c in out.columns]
    return out[keep].head(max(1, int(limit))).reset_index(drop=True)


def render_today_summary(macro: dict) -> None:
    """What matters today, in a few lines a phone can read."""
    with st.container(border=True):
        st.subheader("📌 Today at a Glance")
        regime = str(macro.get("regime") or "N/A")
        cash = cash_cushion_pct(macro)
        scan = st.session_state.get("scan_df")
        holdings = st.session_state.get("my_holdings")
        if holdings is None:
            holdings = load_holdings()
            st.session_state["my_holdings"] = holdings
        watch = st.session_state.get("my_watchlist")
        if watch is None:
            watch = _load_watchlist()
            st.session_state["my_watchlist"] = watch
        c1, c2, c3 = st.columns(3)
        with c1:
            st.metric("Market regime", regime.split(" — ")[0][:30] or "N/A",
                      help="The market's current background label. It is context, not a buy or sell call for one stock.")
        if isinstance(scan, pd.DataFrame) and not scan.empty:
            if "Bucket" in scan.columns and "Status" in scan.columns:
                try:
                    guarded_scan = apply_quality_status(scan)
                    core_buy = guarded_scan[buy_alert_mask(guarded_scan)]
                except Exception as exc:
                    _swallow('today_summary_guard', exc)
                    core_buy = scan.iloc[0:0]
            else:
                core_buy = scan.iloc[0:0]
            with c2:
                st.metric("Core Quality in buy zone", f"{len(core_buy)} of {len(scan)}",
                          help="Core Quality stocks with the exact status IN BUY ZONE, out of all stocks in this scan.")
            with c3:
                if "Composite Score" in scan.columns:
                    top_row = scan.dropna(subset=["Composite Score"]).sort_values(
                        "Composite Score", ascending=False).head(1)
                    st.metric("Top name in this scan",
                              f"{top_row['Ticker'].iloc[0]} ({top_row['Composite Score'].iloc[0]:.0f})"
                              if not top_row.empty else "N/A",
                              help="The stock with the highest Composite Score in this scan. The score ranks today's list.")
                else:
                    st.metric("Top name in this scan", "N/A",
                              help="The stock with the highest Composite Score in this scan. The score ranks today's list.")
        else:
            with c2:
                st.metric("Scan", "None loaded")
            with c3:
                st.metric("Top name in this scan", "—")
        lines = [f"Cash cushion (suggested): **{cash:.0f}%** (regime plus VIX, credit and curve)."]
        lines.append(f"Holdings: **{len(holdings)}** "
                     + f"holding{'s' if len(holdings) != 1 else ''}"
                     + (" (this session or your secret)." if holdings
                        else " — add them in the holdings box below."))
        if watch:
            wl_mod = _helper("watchlist")
            rows = pd.DataFrame()
            if wl_mod is not None:
                try:
                    rows = wl_mod.check_rows(watch, _saved_price_lookup)
                except Exception as exc:
                    _swallow("today_watchlist", exc)
            hits = rows[rows["Hit"]] if not rows.empty else rows
            lines.append(f"Watchlist: **{len(watch)}** "
                         f"name{'s' if len(watch) != 1 else ''}, **{len(hits)}** at or below "
                         "target at saved prices."
                         + (" " + ", ".join(hits["Ticker"].head(6).tolist()) if len(hits) else ""))
        else:
            lines.append("Watchlist: none yet — add names in the Watchlist box below, or from any "
                         "stock view with 🎯 Add to my watchlist.")
        for line in lines:
            st.markdown(line)
        st.caption(_data_freshness_line())
        st.caption(market_session_label()
                   + ". Hours are the regular US session, 9:30 to 16:00 New York time. Holidays are not checked.")
        st.caption("Holdings and the watchlist stay in this browser session or your own "
                   "Streamlit secrets; the app writes no shared file. Prices in this box are "
                   "the saved closes. Press the check button in each box for a live price.")


_anchor("sg-today")
render_today_summary(macro)
# Check the saved 13F list once per page load: when it is 14 days old, a
# background thread reads SEC again and rewrites the saved files.
_13F_REFRESH_MSG = keep_13f_fresh()

QUICK_LOOKUP_TICKERS = ("AAPL", "MSFT", "NVDA", "GOOGL", "AMZN", "META", "BRK-B", "JPM")


def _queue_quick_lookup(sym: str) -> None:
    """Quick-pick button: fill the ticker box and start the lookup on the rerun."""
    st.session_state["lookup_input"] = sym
    st.session_state["lookup_auto"] = sym


def _pick_smart_money(inv_id: str) -> None:
    """Card button: make this manager the open portfolio on the next redraw."""
    st.session_state["smart_money_pick"] = inv_id


def _smart_money_card(sm, inv: dict, meta: dict) -> None:
    """One manager card in the overview grid."""
    with st.container(border=True):
        st.markdown(f"**{inv['name']}**")
        st.caption(f"{inv['firm']} · {inv.get('note', '')}")
        meta = meta if isinstance(meta, dict) else {}
        if meta.get("error"):
            st.caption("No 13F-HR holdings found on EDGAR for this manager.")
        elif meta.get("period"):
            st.markdown(f"**{meta.get('quarter') or sm.quarter_label(meta.get('period'))}** report · "
                        f"filed {meta.get('filed') or 'N/A'}")
            st.caption(f"Portfolio **{sm.money_label(meta.get('total_value'))}** · "
                       f"**{int(meta.get('holdings_count') or 0):,}** holdings")
            tops = meta.get("top_holdings") or []
            if tops:
                bits = []
                for h in tops[:3]:
                    label = h.get("ticker") or str(h.get("issuer") or "?")[:14]
                    if h.get("put_call") == "CALL":
                        label += " Call"
                    elif h.get("put_call") == "PUT":
                        label += " Put"
                    bits.append(f"{label} {float(h.get('weight') or 0):.1f}%")
                st.caption("Top 3: " + ", ".join(bits))
            if meta.get("stale"):
                st.caption("⚠️ Latest 13F-HR is over a year old.")
            elif meta.get("notice_after"):
                st.caption("A later 13F-NT notice exists; the last detailed filing is shown.")
        else:
            st.caption("Press Open to read the latest 13F filing from SEC EDGAR.")
        st.button("Open holdings →", key=f"sm_open_{inv['id']}",
                  on_click=_pick_smart_money, args=(inv["id"],))


def _overlap_change_text(row: dict) -> str:
    if row.get("new_position"):
        return "New"
    change = row.get("share_change")
    if change is None:
        return "—"
    pct = row.get("share_change_pct")
    text = f"{float(change):+,.0f}"
    if pct is not None:
        text += f" ({float(pct):+.1f}%)"
    return text


def _overlap_detail_config() -> dict:
    return {
        "Holding": st.column_config.TextColumn("Holding", width=78),
        "Manager": st.column_config.TextColumn("Manager", width=130),
        "Firm": st.column_config.TextColumn("Firm", width=160),
        "Report": st.column_config.TextColumn("Report", width=74),
        "Filed": st.column_config.TextColumn("Filed", width=86),
        "Type": st.column_config.TextColumn("Type", width=58),
        "Weight %": st.column_config.ProgressColumn("Weight %", format="%.4g%%",
                                                     min_value=0.0, max_value=100.0, width=100),
        "Value": st.column_config.NumberColumn("Value", format="$%,.0f", width=100),
        "Shares": st.column_config.NumberColumn("Shares", format="%,.0f", width=90),
        "Reported price / share": st.column_config.NumberColumn(
            "Reported price / share", format="$%.2f", width=105,
            help="Quarter-end value divided by the shares in the same filing. A 13F has no purchase price or cost basis."),
        "Change vs prior": st.column_config.TextColumn("Change vs prior", width=130),
    }


def _overlap_detail_frame(rows: list[dict], by_id: dict, holding: str = "",
                          meta: dict | None = None) -> pd.DataFrame:
    out = []
    meta = meta if isinstance(meta, dict) else {}
    for r in rows:
        fid = str(r.get("fund_id") or "")
        inv = by_id.get(fid, {}) or {}
        inv_meta = meta.get(fid, {}) or {}
        pc = str(r.get("put_call") or "").upper()
        item = {}
        if holding:
            item["Holding"] = holding
        item.update({
            "Manager": inv.get("name") or fid,
            "Firm": inv.get("firm") or "",
            "Report": r.get("quarter") or r.get("period") or "—",
            "Filed": str(inv_meta.get("filed") or "—"),
            "Type": pc.title() if pc else "Stock",
            "Weight %": float(r.get("weight") or 0.0),
            "Value": float(r.get("value") or 0.0),
            "Shares": float(r.get("shares") or 0.0),
            "Reported price / share": (
                float(r.get("value") or 0.0) / float(r.get("shares") or 0.0)
                if float(r.get("shares") or 0.0) > 0 and float(r.get("value") or 0.0) > 0
                else np.nan),
            "Change vs prior": _overlap_change_text(r),
        })
        out.append(item)
    return pd.DataFrame(out)


def _overlap_firm_winners(rows: list[dict], by_id: dict, limit: int = 3) -> str:
    bits: list[str] = []
    seen: set[str] = set()
    for r in rows:
        fid = str(r.get("fund_id") or "")
        if fid in seen:
            continue
        seen.add(fid)
        inv = by_id.get(fid, {}) or {}
        firm = str(inv.get("firm") or inv.get("name") or fid)
        pc = str(r.get("put_call") or "").upper()
        label = firm + (f" {pc.title()}" if pc else "")
        bits.append(f"{label} {float(r.get('weight') or 0):.1f}%")
        if len(bits) == limit:
            break
    return ", ".join(bits)


def render_fund_overlap(ticker: str, key_prefix: str = "") -> None:
    """Saved 13F overlap block for one stock: which tracked big funds hold it."""
    tick = _overlap_key(ticker)
    with st.container(border=True):
        st.markdown("**🐋 Big fund ownership (13F)**")
        if not tick:
            return
        sm = _helper("smart_money")
        if sm is None:
            st.caption("Big fund overlap could not load (tools/smart_money.py).")
            return
        data = _fund_overlap_all()
        if not data:
            st.caption("No saved 13F overlap file yet. It is built by tools/smart_money.py --fetch.")
            return
        n_tracked = _tracked_fund_count()
        rows = data.get(tick) or []
        if not rows:
            st.caption(f"No tracked big fund reported {tick} in its latest available Form 13F-HR "
                       f"({n_tracked} tracked funds). A 13F shows long US-listed positions only: "
                       "shorts, small positions and issuers without a matched ticker are not counted.")
            return
        by_id = {inv["id"]: inv for inv in getattr(sm, "INVESTORS", [])}
        meta = _overlap_fund_meta(sm)
        fund_ids: list[str] = []
        stock_ids: set[str] = set()
        for r in rows:
            fid = str(r.get("fund_id") or "")
            if fid and fid not in fund_ids:
                fund_ids.append(fid)
            if fid and not str(r.get("put_call") or "").strip():
                stock_ids.add(fid)
        opt_only = max(0, len(fund_ids) - len(stock_ids))
        periods = [str(r.get("period") or "") for r in rows if str(r.get("period") or "")]
        latest_period = max(periods) if periods else ""
        latest_q = next((str(r.get("quarter") or "") for r in rows
                         if str(r.get("period") or "") == latest_period), "") if latest_period else ""
        if not latest_q:
            latest_q = max((str(r.get("quarter") or "") for r in rows), default="")
        count_line = (f"**{len(fund_ids)} of {n_tracked} tracked big funds** reported a position in "
                      f"**{tick}** in their latest available Form 13F-HR")
        if latest_q:
            count_line += f" (newest report here: {latest_q})"
        count_line += f". Stock positions: {len(stock_ids)}; options only: {opt_only}."
        st.markdown(count_line)
        stale_note = _overlap_stale_note(rows, by_id, meta)
        if stale_note:
            st.warning(stale_note)
        frame = _overlap_detail_frame(rows, by_id, meta=meta)
        st.dataframe(frame, hide_index=True, width="stretch",
                     height=max(80, min(420, 45 + 35 * len(frame))),
                     column_config=_overlap_detail_config())
        _swipe_hint()
        st.download_button("⬇️ Download this overlap table (CSV)", _download_csv(frame),
                           file_name=f"big_fund_overlap_{tick}.csv", mime="text/csv",
                           key=f"{key_prefix}overlap_dl_{tick}")
        st.caption("Weight % is the position's share of that fund's 13F portfolio, not of the "
                   "company. Value is the reported quarter-end value. Report is the filing quarter; "
                   "a 13F can arrive up to 45 days after quarter end. Filed is the date the SEC "
                   "received it.")
        st.caption("Reported price / share is the quarter-end value divided by the shares in that "
                   "filing. It is not the price the manager paid: a 13F has no purchase price or cost "
                   "basis.")
        st.caption("Change compares shares with the prior filing. New means it was not in that "
                   "filing. Call and Put rows are option positions; Shares is the underlying share "
                   "count. A 13F does not show short positions.")
        st.caption("A fund's rows can add to less than 100% because issuers with no matched US "
                   "ticker are left out. Some funds report only calls or puts in a stock.")


def render_holdings_fund_overlap(holdings: list[dict]) -> None:
    """Fund overlap summary for all holdings in My holdings."""
    tickers: list[str] = []
    for h in holdings or []:
        if not isinstance(h, dict):
            continue
        t = _overlap_key(h.get("ticker"))
        if t and t not in tickers:
            tickers.append(t)
    if not tickers:
        return
    with st.container(border=True):
        st.markdown("**🐋 Big fund ownership (13F) — your holdings**")
        sm = _helper("smart_money")
        if sm is None:
            st.caption("Big fund overlap could not load (tools/smart_money.py).")
            return
        data = _fund_overlap_all()
        if not data:
            st.caption("No saved 13F overlap file yet. It is built by tools/smart_money.py --fetch.")
            return
        n_tracked = _tracked_fund_count()
        by_id = {inv["id"]: inv for inv in getattr(sm, "INVESTORS", [])}
        meta = _overlap_fund_meta(sm)
        summary_rows = []
        detail_rows = []
        all_rows: list[dict] = []
        for t in tickers:
            rows = data.get(t) or []
            all_rows.extend(rows)
            fund_ids: list[str] = []
            stock_ids: set[str] = set()
            for r in rows:
                fid = str(r.get("fund_id") or "")
                if fid and fid not in fund_ids:
                    fund_ids.append(fid)
                if fid and not str(r.get("put_call") or "").strip():
                    stock_ids.add(fid)
            top = _overlap_firm_winners(rows, by_id)
            summary_rows.append({
                "Holding": t,
                "Tracked funds": len(fund_ids),
                "Stock funds": len(stock_ids),
                "Options only": max(0, len(fund_ids) - len(stock_ids)),
                "Top holders (weight % of their 13F)": top or "None reported in the tracked 13F filings",
            })
            if rows:
                detail_rows.append(_overlap_detail_frame(rows, by_id, holding=t, meta=meta))
        summary_df = pd.DataFrame(summary_rows)
        stale_note = _overlap_stale_note(all_rows, by_id, meta)
        if stale_note:
            st.warning(stale_note)
        st.dataframe(summary_df, hide_index=True, width="stretch",
                     height=max(80, min(300, 45 + 35 * len(summary_df))),
                     column_config={
                         "Holding": st.column_config.TextColumn("Holding", width=80),
                         "Tracked funds": st.column_config.NumberColumn("Tracked funds", format="%d", width=100),
                         "Stock funds": st.column_config.NumberColumn("Stock funds", format="%d", width=90),
                         "Options only": st.column_config.NumberColumn("Options only", format="%d", width=90),
                         "Top holders (weight % of their 13F)": st.column_config.TextColumn(
                             "Top holders (weight % of their 13F)", width=460),
                     })
        _swipe_hint()
        st.download_button("⬇️ Download this overlap summary (CSV)", _download_csv(summary_df),
                           file_name="big_fund_overlap_holdings.csv", mime="text/csv",
                           key="holdings_overlap_summary_dl")
        st.caption(f"Counts use the {n_tracked} tracked big funds and the latest available Form "
                   "13F-HR each one filed. Counts include stock and option positions. A 13F shows "
                   "long US-listed positions only: shorts, small positions and issuers without a "
                   "matched ticker are not counted. Weight % is the position's share of that "
                   "manager's own portfolio, not of the company.")
        if detail_rows:
            detail_df = pd.concat(detail_rows, ignore_index=True)
            with st.expander(f"Show every fund position for these holdings ({len(detail_df)} rows)",
                             expanded=False):
                st.dataframe(detail_df, hide_index=True, width="stretch",
                             height=max(100, min(420, 45 + 35 * len(detail_df))),
                             column_config=_overlap_detail_config())
                _swipe_hint()
                st.download_button("⬇️ Download every fund position (CSV)", _download_csv(detail_df),
                                   file_name="big_fund_overlap_holdings_detail.csv", mime="text/csv",
                                   key="holdings_overlap_detail_dl")
                st.caption("Reported price / share is quarter-end value divided by the shares in "
                           "the same filing. A 13F has no purchase price or cost basis.\n\nCall and "
                           "Put rows are option positions; Shares is the underlying share count. "
                           "Change compares shares with the prior filing; New means it was not in "
                           "that filing.")


def _render_investor_trade_outcomes() -> None:
    """Research summary of saved big-investor 13F trade outcomes."""
    data_dir = Path(__file__).resolve().parent / "data"
    score_path = data_dir / "investor_manager_scorecard.csv"
    action_path = data_dir / "investor_action_outcomes.csv"
    examples_path = data_dir / "investor_trade_examples.csv"
    if not (score_path.exists() and action_path.exists() and examples_path.exists()):
        return
    with st.container(border=True):
        st.subheader("📊 Big investor trade outcomes — research")
        st.caption("Workers read 30 managers/firms and 170 13F filings (six quarter-ends, "
                   "2025-06-30 to 2026-09-30): 109,932 stock trades (82,874 at or above $1M) "
                   "and 44,327 option positions. 13F data is quarter-end, filed up to 45 days "
                   "later, and shows no cost basis or short positions. The evidence does not "
                   "show reliable skill: 6-month buys did not beat sells or the market. Treat "
                   "this as research, not a buy signal.")
        with st.expander("Show manager scorecard, buy/sell outcomes and best/worst trades",
                         expanded=False):
            try:
                score = pd.read_csv(score_path)
                st.markdown("**Manager scorecard — 6-month signed excess return vs US market**")
                st.caption("Signed excess treats a sell as positive when the stock fell after "
                           "the sale. Small trade counts are not a verdict. Only 23 managers "
                           "have 20 or more trades with a 6-month result.")
                sc = score.copy()
                if "enough_6m" in sc.columns:
                    sc["_enough"] = sc["enough_6m"].astype(str).str.lower().eq("true")
                else:
                    sc["_enough"] = False
                sc = sc.sort_values(["_enough", "mean_signed_6m"], ascending=[False, False])
                show = pd.DataFrame({
                    "Manager": sc["manager"],
                    "Firm": sc["firm"],
                    "Style": sc["style"],
                    "6m trades": sc["trades_6m"],
                    "6m buys": sc["buys_6m"],
                    "6m sells": sc["sells_6m"],
                    "Mean signed 6m %": sc["mean_signed_6m"],
                    "Median signed 6m %": sc["median_signed_6m"],
                    "Hit 6m %": sc["hit_6m"],
                    "Note": sc["short_window_label"],
                })
                st.dataframe(
                    show, hide_index=True, width="stretch", height=300,
                    column_config={
                        "Mean signed 6m %": st.column_config.NumberColumn(format="%.1f%%"),
                        "Median signed 6m %": st.column_config.NumberColumn(format="%.1f%%"),
                        "Hit 6m %": st.column_config.NumberColumn(format="%.1f%%"),
                    })
                act = pd.read_csv(action_path)
                st.markdown("**All stock trades — forward excess return vs US market**")
                st.caption("For SELL and TRIM, a negative excess means the stock fell after "
                           "the manager sold: a good sell. Signed flips that sign so a "
                           "positive value is a good call for both buys and sells.")
                a = pd.DataFrame({
                    "Months": act["horizon_m"],
                    "Action": act["action"],
                    "Trades": act["n"],
                    "Mean raw excess %": act["mean_excess"],
                    "Signed mean %": act["mean_signed"],
                    "Median excess %": act["median_excess"],
                    "Signed hit %": act["hit_signed_pct"],
                    "t-stat": act["t_signed"],
                })
                st.dataframe(a, hide_index=True, width="stretch",
                             column_config={
                                 "Mean raw excess %": st.column_config.NumberColumn(format="%.2f%%"),
                                 "Signed mean %": st.column_config.NumberColumn(format="%.2f%%"),
                                 "Median excess %": st.column_config.NumberColumn(format="%.2f%%"),
                                 "Signed hit %": st.column_config.NumberColumn(format="%.1f%%"),
                                 "t-stat": st.column_config.NumberColumn(format="%.2f"),
                             })
                ex = pd.read_csv(examples_path)
                st.markdown("**Best and worst individual 6-month trades**")
                st.caption("A good sell means the stock fell after the sale. A bad sell means "
                           "the stock rose after the manager sold it. Returns are split-adjusted "
                           "and measured from quarter-end; 13F prices are not purchase prices.")
                e = pd.DataFrame({
                    "Outcome": ex["Outcome"],
                    "Ticker": ex["ticker"],
                    "Report": ex["period"],
                    "Managers": ex["managers"],
                    "# managers": ex["n_managers"],
                    "Value $M": ex["value_m"],
                    "6m return %": ex["ret6"],
                    "6m vs market %": ex["excess_ff6"],
                })
                st.dataframe(e, hide_index=True, width="stretch", height=340,
                             column_config={
                                 "Value $M": st.column_config.NumberColumn(format="$%.1fM"),
                                 "6m return %": st.column_config.NumberColumn(format="%.1f%%"),
                                 "6m vs market %": st.column_config.NumberColumn(format="%.1f%%"),
                             })
                st.caption("Full method, coverage and caveats: reports/buyzone_research/"
                           "worker_investor_trades.md and worker_investor_deep.md.")
            except Exception as exc:
                _swallow("investor_outcomes", exc)
                st.caption("The saved investor outcome tables could not be read.")


def render_smart_money_section() -> None:
    """Big investor portfolios from SEC 13F filings: overview cards and full holdings."""
    sm = _helper("smart_money")
    with st.container(border=True):
        st.subheader("🐋 Big investor portfolios — SEC 13F holdings")
        st.caption("See what well-known investors and large firms report in their latest detailed "
                   "Form 13F-HR: each holding, its reported value, its share of the portfolio and the "
                   "share change from the prior quarter. Source: SEC EDGAR Form 13F-HR, free public "
                   "filings. Not investment advice.")
        if sm is None:
            st.info("Big investor portfolios could not load "
                    f"(tools/smart_money.py: {_helper_reason('smart_money')}).")
            return
        summary = sm.load_summary()
        saved = summary.get("investors", {}) if isinstance(summary, dict) else {}
        saved = saved if isinstance(saved, dict) else {}
        investors = list(sm.INVESTORS)
        by_id = {inv["id"]: inv for inv in investors}
        if st.session_state.get("smart_money_pick") not in by_id:
            st.session_state["smart_money_pick"] = investors[0]["id"]
        st.selectbox(
            "Choose an investor or firm",
            [inv["id"] for inv in investors],
            format_func=lambda i: f"{by_id[i]['name']} — {by_id[i]['firm']}",
            key="smart_money_pick",
        )
        st.caption("Click a card or use this list to open the full holdings. A 13F filing shows "
                   "long US-listed positions only. It does not show short positions. Managers file "
                   "it up to 45 days after each quarter end.")
        groups = [("⭐ Value investors", "Value"),
                  ("⚡ Hedge funds & activists", "Hedge fund"),
                  ("🚀 Growth investors", "Growth"),
                  ("🏦 Large firms & institutions", "Large firm")]
        tabs = st.tabs([f"{label} ({sum(1 for i in investors if i['style'] == style)})"
                        for label, style in groups])
        for tab, (label, style) in zip(tabs, groups):
            with tab:
                members = [inv for inv in investors if inv["style"] == style]
                cols = st.columns(2)
                for idx, inv in enumerate(members):
                    with cols[idx % 2]:
                        _smart_money_card(sm, inv, saved.get(inv["id"], {}))
        if summary.get("generated_utc"):
            st.caption(f"Card list saved {str(summary['generated_utc'])[:10]}. Open a manager to "
                       "read the latest filing from SEC. The saved list refreshes by itself when "
                       "it is 14 days old.")
        if _13F_REFRESH_MSG:
            st.info(_13F_REFRESH_MSG)

        selected = st.session_state.get("smart_money_pick") or investors[0]["id"]
        inv = by_id.get(selected) or investors[0]
        meta = saved.get(inv["id"], {}) if isinstance(saved, dict) else {}
        meta = meta if isinstance(meta, dict) else {}
        with st.container(border=True):
            st.markdown(f"#### {inv['name']} — {inv['firm']}")
            st.caption(inv.get("note", ""))
            portfolio = None
            try:
                with st.spinner(f"Reading SEC 13F filing for {inv['firm']}..."):
                    portfolio = sm.load_portfolio(inv["cik"], resolve_top=30)
            except Exception as exc:
                _swallow("smart_money_load", exc)
            if not portfolio or not portfolio.get("holdings"):
                st.warning("Could not read a 13F-HR holdings filing from SEC EDGAR right now. "
                           "The SEC may be slow, or the manager may file only a notice (13F-NT) "
                           "for this quarter. Try again later.")
                if meta.get("top_holdings"):
                    st.caption("Saved top holdings from the last card build "
                               f"({meta.get('quarter') or meta.get('period') or 'N/A'}):")
                    st.dataframe(pd.DataFrame(meta["top_holdings"]), hide_index=True, width="stretch")
                return
            period = str(portfolio.get("period") or "")
            st.markdown(f"**Latest 13F-HR: {sm.quarter_label(period)}** "
                        f"(period {period or 'N/A'}, filed {portfolio.get('filed') or 'N/A'})")
            if portfolio.get("source_url"):
                st.markdown(f"[Open this filing on SEC EDGAR]({portfolio['source_url']})")
            if sm.is_stale(period):
                st.warning(f"This is the latest detailed filing on EDGAR for {inv['firm']}, but its "
                           f"report date is {period or 'N/A'}. That is more than a year old. Read "
                           "the filing date before you use these numbers.")
            elif portfolio.get("notice_after"):
                st.caption("A later 13F-NT notice exists without holdings, so the last detailed "
                           "13F-HR is shown.")
            m1, m2, m3, m4 = st.columns(4)
            m1.metric("Report quarter", sm.quarter_label(period))
            m2.metric("Total reported", sm.money_label(portfolio.get("total_value")))
            m3.metric("Holdings", f"{int(portfolio.get('holdings_count') or 0):,}")
            top10 = sum(float(h.get("weight") or 0) for h in portfolio.get("holdings", [])[:10])
            m4.metric("Top 10 weight", f"{top10:.1f}%")
            st.caption(f"Filed {portfolio.get('filed') or 'N/A'}. Weights divide by the total "
                       "reported value of this filing."
                       + (" Values were filed in thousands and are shown in dollars."
                          if float(portfolio.get("value_scale") or 1) != 1.0 else "")
                       + (f" Share change compares with the previous filing (period "
                          f"{portfolio['prior_period']})." if portfolio.get("prior_period")
                          else " No prior filing was found for a share change."))

            rows = portfolio.get("holdings", [])
            if not rows:
                st.info("No holdings rows were found in this filing.")
                return
            hdf = pd.DataFrame(rows)
            for col in ("ticker", "issuer", "title", "put_call", "share_type", "cusip"):
                if col not in hdf.columns:
                    hdf[col] = ""
                hdf[col] = hdf[col].fillna("").astype(str)
            hdf["rank"] = pd.to_numeric(hdf.get("rank"), errors="coerce").fillna(0).astype(int)
            for col in ("value", "weight", "shares", "prior_shares", "share_change", "share_change_pct"):
                hdf[col] = pd.to_numeric(hdf.get(col), errors="coerce")
            hdf["price_per_share"] = np.where(
                (hdf["value"] > 0) & (hdf["shares"] > 0), hdf["value"] / hdf["shares"], np.nan)
            hdf["put_call"] = hdf["put_call"].str.upper()
            hdf["option_suffix"] = hdf["put_call"].map({"CALL": " Call", "PUT": " Put"}).fillna("")
            if portfolio.get("prior_period"):
                def _share_change_label(row) -> str:
                    if pd.isna(row.get("prior_shares")):
                        return "New"
                    change = row.get("share_change")
                    if pd.isna(change):
                        return "—"
                    pct = row.get("share_change_pct")
                    text = f"{float(change):+,.0f}"
                    if pd.notna(pct):
                        text += f" ({float(pct):+.1f}%)"
                    return text
                hdf["change_label"] = hdf.apply(_share_change_label, axis=1)
            else:
                hdf["change_label"] = "—"
            c_s1, c_s2 = st.columns([2, 1])
            with c_s1:
                query = st.text_input("Search ticker or issuer", key="smart_money_search",
                                      placeholder="e.g. NVDA, Apple, GOOG").strip().upper()
            with c_s2:
                show = st.selectbox("Show", ["Top 25", "Top 50", "Top 100", "All holdings"],
                                    index=1, key="smart_money_show")
            view = hdf
            if query:
                mask = (view["ticker"].str.upper().str.contains(query, regex=False)
                        | view["issuer"].str.upper().str.contains(query, regex=False))
                view = view[mask]
            cap = {"Top 25": 25, "Top 50": 50, "Top 100": 100, "All holdings": None}.get(show)
            if cap:
                view = view.head(cap)
            table = pd.DataFrame({
                "#": view["rank"],
                "Ticker": view["ticker"].where(view["ticker"].str.len() > 0, "—") + view["option_suffix"],
                "Issuer (as filed)": view["issuer"],
                "Weight %": view["weight"],
                "Value": view["value"],
                "Shares / principal": view["shares"],
                "Reported price / share": view["price_per_share"],
                "Change vs prior quarter": view["change_label"],
            })
            config = {
                "#": st.column_config.NumberColumn("#", format="%d", width=42),
                "Ticker": st.column_config.TextColumn("Ticker", width=74),
                "Issuer (as filed)": st.column_config.TextColumn("Issuer (as filed)", width=180),
                "Weight %": st.column_config.ProgressColumn("Weight %", format="%.2f%%",
                                                             min_value=0.0, max_value=100.0, width=125),
                "Value": st.column_config.NumberColumn("Value", format="$%,.0f", width=108),
                "Shares / principal": st.column_config.NumberColumn("Shares / principal", format="%,.0f", width=115),
                "Reported price / share": st.column_config.NumberColumn(
                    "Reported price / share", format="$%.2f", width=105,
                    help="Quarter-end value divided by the shares in the same filing. A 13F has no purchase price or cost basis."),
                "Change vs prior quarter": st.column_config.TextColumn("Change vs prior quarter", width=150),
            }
            st.dataframe(table, hide_index=True, width="stretch", height=520, column_config=config)
            if query and table.empty:
                st.caption(f"No holding matches '{query}'. Clear the search to see all holdings.")
            st.caption(f"Showing {len(table):,} of {len(hdf):,} reported holdings. Value is the "
                       "dollar value the manager reported at quarter end. Reported price / share "
                       "is that value divided by the shares in the same filing. It is not the price "
                       "the manager paid: a 13F has no cost basis. Weight % is the value divided "
                       "by the total reported portfolio. A dash Ticker means no US ticker was "
                       "matched; the issuer name is still from the filing. Call and Put after a "
                       "ticker are option positions. Change compares the share count with the "
                       "previous filing; New means the position was not in that filing. Class, "
                       "CUSIP and the raw share change are in the CSV download.")
            dl = hdf.rename(columns={
                "rank": "#", "ticker": "Ticker", "issuer": "Issuer", "title": "Class",
                "put_call": "Put/Call", "cusip": "CUSIP", "value": "Value ($)",
                "weight": "Weight %", "shares": "Shares / principal",
                "price_per_share": "Reported price / share",
                "share_type": "Share/Principal", "prior_shares": "Prior shares",
                "share_change": "Share change", "share_change_pct": "Change %",
            })
            keep = ["#", "Ticker", "Issuer", "Class", "Put/Call", "CUSIP", "Value ($)",
                    "Weight %", "Shares / principal", "Reported price / share",
                    "Share/Principal", "Prior shares", "Share change", "Change %"]
            dl = dl[[c for c in keep if c in dl.columns]].copy()
            if "Weight %" in dl.columns:
                dl["Weight %"] = pd.to_numeric(dl["Weight %"], errors="coerce").round(2)
            st.download_button(
                "⬇️ Download all holdings (CSV)",
                data=_download_csv(dl),
                file_name=f"13f_{inv['id']}_{period or 'latest'}.csv",
                mime="text/csv",
                key=f"smart_money_download_{inv['id']}",
            )
    _render_investor_trade_outcomes()


_anchor("sg-check")
with st.container(border=True):
    st.subheader("🔍 Check one stock")
    st.caption("Type a ticker to see its score, buy zone, fair value and the reason for each test. "
               "A lookup opens five tabs: Overview, Reports, Valuation, Health, and Peers & tools. "
               "Big fund 13F ownership is near the top of Overview. This is a live lookup; it does "
               "not change the saved scan.")
    with st.form("lookup_form"):
        col_t1, col_t2 = st.columns([2, 1])
        with col_t1:
            lookup_ticker = st.text_input(
                "Enter a stock ticker",
                placeholder="e.g. AAPL, or paste a list: AAPL, MSFT, KO",
                label_visibility="collapsed",
                key="lookup_input",
            ) or ""
        with col_t2:
            run_lookup = st.form_submit_button("Check this stock", type="primary")
        st.caption("Press Enter or the button. One ticker opens the full audit. Two or more, "
                   "separated by commas or spaces, are checked and ranked in a table (up to 12 at "
                   "a time).")
    st.caption("Quick picks:")
    q_cols = st.columns(len(QUICK_LOOKUP_TICKERS))
    for q_col, q_sym in zip(q_cols, QUICK_LOOKUP_TICKERS):
        with q_col:
            st.button(q_sym, key=f"quick_lookup_{q_sym}", on_click=_queue_quick_lookup,
                      args=(q_sym,), width="stretch")

    # Tavily is configured once through Streamlit Cloud Secrets (or the
    # TAVILY_API_KEY environment variable). No key entry or checkbox is needed
    # in the app; research runs automatically on ticker audits when configured.
    tavily_api_key = get_secret_default("TAVILY_API_KEY", "").strip()
    gemini_api_key = get_secret_default("GEMINI_API_KEY", "").strip()

    pasted = [t for t in re.split(r"[,\s]+", str(lookup_ticker).strip().upper()) if t]
    if run_lookup and len(pasted) > 1:
        render_ticker_list(pasted)
    elif str(lookup_ticker).strip():
        # Keep the last rendered audit in this browser session. Without this, a
        # click on a button inside the result (such as the Gemini filing brief)
        # reruns the page and the whole audit disappears.
        sym_now = str(lookup_ticker).strip().upper().replace(".", "-")
        auto_run = st.session_state.pop("lookup_auto", "") == sym_now
        do_run = bool(run_lookup or auto_run)
        if do_run:
            with st.spinner(f"Auditing {lookup_ticker.upper()} across SEC EDGAR & Yahoo Finance..."):
                cik_map = load_sec_cik_map(fresh=True)
                res = analyze_single_ticker(lookup_ticker, cik_map, fresh=True)
            st.session_state["lookup_result"] = res
            st.session_state["lookup_symbol"] = sym_now
            st.session_state["lookup_error"] = sym_now if not res else ""
        else:
            cik_map = load_sec_cik_map()
            saved_lookup = st.session_state.get("lookup_result")
            res = (saved_lookup if isinstance(saved_lookup, dict)
                   and st.session_state.get("lookup_symbol") == sym_now
                   and str(saved_lookup.get("Ticker", "")).upper() == sym_now else None)
        if not res:
            if do_run or st.session_state.get("lookup_error") == sym_now:
                st.error(f"Could not find standard corporation data for '{lookup_ticker.upper()}'. "
                         "Funds, preferred lines and L.P./MLP partnerships are not scored here; "
                         "partnerships are on the Partnerships tab.")
        else:
            st.session_state["lookup_error"] = ""
            # Use the live sector P/E from the last scan when that sector had enough peers.
            sector_pe_live = _num((st.session_state.get("sector_pe_table") or {}).get(res.get("Sector")))
            if np.isfinite(sector_pe_live):
                upd = reprice_row_values(res, sector_pe_live)
                if upd:
                    res.update(upd)
                    res = _quality_status_row(res)
                    res["Sector P/E"] = f"live median {sector_pe_live:.1f}x from your last scan"
            if "Sector P/E" not in res:
                _sector = str(res.get("Sector") or "")
                _pe_fixed = _num(_sp(_sector).get("pe"))
                res["Sector P/E"] = (
                    (f"fixed table ({_pe_fixed:.0f}x). Run a scan and the lookup uses the live "
                     "sector median.") if np.isfinite(_pe_fixed) else
                    (f"no fixed table row for sector '{_sector or 'unknown'}', so the default "
                     "sector row was used. Run a scan and the lookup uses the live sector median."))

            render_stock_headline(res)
            render_status_note(res)
            render_valuation_note(res)
            changes = render_stock_changes(res, allow_network=True, key_prefix="lookup")
            look_tabs = st.tabs([
                "📊 Overview",
                "📑 Reports — last 3 years",
                "💰 Valuation",
                "🩺 Financial health",
                "👥 Peers, news & tools",
            ])

            with look_tabs[0]:
                render_corridor_and_trend(res)
                render_refined_buyzone_view(
                    res, changes=changes, saved=False,
                    fair_value_methods=res.get("Fair Value Methods"),
                )
                render_dividend_view(res, changes)
                render_why_score(res)
                roiic_disp = f"{res['ROIIC %']}%" if pd.notna(res.get("ROIIC %")) else "N/A"
                alt_disp = f"{res['Altman Z']}" if pd.notna(res.get("Altman Z")) else "N/A"
                rev3_disp = (f"{res['3Y Revenue Growth %']:+.1f}%"
                             if pd.notna(res.get("3Y Revenue Growth %")) else "N/A")
                st.caption(
                    f"Strategy: **{res['Strat Pts (/12)']}/12** | Institutional: **{res['Inst Pts (/20)']}/20** | "
                    f"Moat: **{res['Moat Pillars (/5)']}/5** | ROE: **{res['ROE %']}%** | "
                    f"3Y Rev Growth (SEC): **{rev3_disp}** | "
                    f"ROIIC: **{roiic_disp}** | ROIC Spread: **{res['ROIC Spread %']}%** | Altman Z: **{alt_disp}** | Gates: **{res['Gates']}**"
                )
                st.markdown(
                    f"**Evidence coverage:** {res.get('Evidence Coverage %', 0):.1f}%  |  "
                    f"**Score before evidence adjustment:** {res.get('Pre-Evidence Score', 0):.1f}  |  "
                    f"**Evidence adjustment:** {res.get('Evidence Adjustment %', 100):.1f}%"
                )
                st.caption(
                    "Missing information is not treated as a failed business test. "
                    "Instead, the score receives a bounded 30% maximum confidence haircut, "
                    "weighted by each missing test's importance. Structurally inapplicable "
                    "tests (such as Beneish for financial companies) are excluded."
                )
                render_watchlist_quick_add(res.get("Ticker", ""), res.get("Safe Buy / Stop"),
                                           key_prefix="lookup_")
                render_fund_overlap(res.get("Ticker", ""), key_prefix="lookup_")

                # Optional plain-English summary of the audit, built only from the
                # computed fields on this page. AI text, never a score or advice.
                gem_audit = _helper("gemini_brief")
                if gem_audit is not None:
                    with st.expander("🧠 AI plain-English summary of this audit (Gemini, facts only)",
                                     expanded=False):
                        st.caption("A short summary of the numbers on this page, in simple words. "
                                   "AI text — not a score, rating or advice. It never changes the "
                                   "score.")
                        if not gemini_api_key:
                            st.caption("Add GEMINI_API_KEY to Streamlit Cloud Secrets to enable it.")
                        else:
                            _score_v = _num(res.get("Composite Score"))
                            _price_v = _num(res.get("Price"))
                            _safe_v = _num(res.get("Safe Buy / Stop"))
                            _fair_v = _num(res.get("Fair Value"))
                            _cov_v = _num(res.get("Evidence Coverage %"))
                            audit_facts = {
                                "Ticker": res.get("Ticker"),
                                "Company": res.get("Company"),
                                "Sector": res.get("Sector"),
                                "Composite score (0-100)": (f"{_score_v:.1f}"
                                                             if np.isfinite(_score_v) else ""),
                                "Status": res.get("Status"),
                                "Action": res.get("Action"),
                                "Bucket": res.get("Bucket"),
                                "Price": f"${_price_v:,.2f}" if np.isfinite(_price_v) else "",
                                "Safe buy / stop": (f"${_safe_v:,.2f}"
                                                    if np.isfinite(_safe_v) else ""),
                                "Fair value": f"${_fair_v:,.2f}" if np.isfinite(_fair_v) else "",
                                "Buy zone gap %": res.get("Buy Zone Gap %"),
                                "Test record": res.get("Test Record"),
                                "Gates": res.get("Gates"),
                                "Evidence coverage %": (f"{_cov_v:.1f}"
                                                        if np.isfinite(_cov_v) else ""),
                                "Big fund 13F": _overlap_headline(
                                    res.get("Ticker", "")).replace("🐋 ", ""),
                                "Missing inputs": res.get("Data Quality / Missing Inputs"),
                                "Sector P/E used": res.get("Sector P/E"),
                            }
                            btick = str(res.get("Ticker") or lookup_ticker).upper()
                            if st.button(f"Explain {btick} in plain English",
                                         key=f"gemini_audit_btn_{btick}"):
                                with st.spinner("Writing the plain-English summary..."):
                                    brief_a = gem_audit.explain_audit(
                                        btick, audit_facts, gemini_api_key)
                                st.session_state["gemini_audit_result"] = brief_a
                            brief_a = st.session_state.get("gemini_audit_result")
                            if isinstance(brief_a, dict) and brief_a.get("ticker") == btick:
                                if brief_a.get("ok"):
                                    st.markdown(brief_a.get("text", ""))
                                    st.caption(
                                        f"AI summary from the audit fields only. Model: "
                                        f"{brief_a.get('model', '')}. Saved: "
                                        f"{brief_a.get('saved_utc', '')}. Not a score, rating or "
                                        "advice.")
                                else:
                                    st.info("Summary unavailable right now: "
                                            + str(brief_a.get("error", "")))

            with look_tabs[1]:
                render_report_archive(res, changes=changes, allow_network=True,
                                       key_prefix="lookup_")

            with look_tabs[2]:
                st.caption(f"**Sector P/E used:** {res.get('Sector P/E')}")
                render_fair_value_methods(res)
                render_analyst_view(res)
                render_value_verdict(res)
                render_investor_zones(res)

            with look_tabs[3]:
                render_key_numbers(res)
                render_forecaster_signals(res)
                render_institutional_audit(res)
                render_qvmt_gate(res)
                render_position_sizing(res)

            with look_tabs[4]:
                render_peers(res)

                # Optional AI brief of the latest SEC filing. Facts only, cached 24 hours,
                # labelled as AI text and never used in any score.
                gem = _helper("gemini_brief")
                if gem is not None:
                    with st.expander("🧠 AI filing brief (Gemini, facts only)", expanded=False):
                        st.caption("A short summary of the latest SEC filing text. AI text — not a "
                                   "score, rating or advice. Check the filing before you act.")
                        latest_url = res.get("Latest Filing URL") or ""
                        latest_form = res.get("Latest Filing Form") or "SEC filing"
                        latest_date = res.get("Latest Filing Date") or ""
                        if not latest_url:
                            cik_now = str(res.get("CIK") or cik_map.get(res.get("Ticker", "")) or "").zfill(10)
                            try:
                                lk = fetch_sec_sub_8k_and_links(cik_now) if cik_now.strip("0") else {}
                            except Exception as exc:
                                _swallow('render_ticker_lookup', exc)
                                lk = {}
                            latest_url = lk.get("latest_filing_url", "")
                            latest_form = lk.get("latest_filing_form", "") or latest_form
                            latest_date = lk.get("latest_filing_date", "") or latest_date
                        if not gemini_api_key:
                            st.caption("Add GEMINI_API_KEY to Streamlit Cloud Secrets to enable the "
                                       "AI filing brief.")
                        elif not latest_url:
                            st.caption("No recent SEC filing link was found for this ticker.")
                        else:
                            label = f"{latest_form} filed {latest_date}".strip()
                            bkey = f"gemini_{res.get('Ticker', lookup_ticker)}_{latest_url[-24:]}"
                            if st.button(f"Summarize latest {label} with Gemini", key=bkey):
                                with st.spinner("Reading the filing text and writing the brief..."):
                                    brief = gem.summarize_filing(
                                        res.get("Ticker", lookup_ticker), latest_url, label, gemini_api_key,
                                    )
                                st.session_state["gemini_brief_result"] = brief
                            brief = st.session_state.get("gemini_brief_result")
                            if isinstance(brief, dict) and brief.get("url") == latest_url:
                                if brief.get("ok"):
                                    st.markdown(brief.get("text", ""))
                                    st.caption(
                                        f"AI summary of [{label}]({latest_url}). Facts come only from "
                                        f"the filing text, trimmed to the start of the document. "
                                        f"Model: {brief.get('model', '')}. Saved: {brief.get('saved_utc', '')}. "
                                        "Not a score, rating or advice."
                                    )
                                else:
                                    st.info("Brief unavailable right now: " + str(brief.get("error", "")))

                if tavily_api_key:
                    with st.spinner("Checking for missing financial information using Tavily..."):
                        tavily_result = tavily_research_missing_data(
                            res.get("Ticker", lookup_ticker), res.get("Company", ""),
                            res.get("Data Quality / Missing Inputs", ""), tavily_api_key,
                        )
                    with st.expander("Tavily missing-data research results", expanded=True):
                        render_tavily_estimate(tavily_estimate_score(res, tavily_result))
                        render_tavily_research(tavily_result)
                    tb = _helper("tavily_budget")
                    if tb is not None:
                        try:
                            st.caption("Tavily monthly budget: " + tb.status_line())
                        except Exception as exc:
                            _swallow('render_ticker_lookup', exc)
                else:
                    st.caption("Tavily auto-research is not configured. Add TAVILY_API_KEY to Streamlit Cloud Secrets to enable it.")

                # Free headline links, no key. A headline is a lead, not a fact.
                news = _helper("news_links")
                if news is not None:
                    with st.expander("📰 Headlines in the last 6 months", expanded=False):
                        try:
                            feed = news.recent(res.get("Ticker", lookup_ticker))
                        except Exception as exc:
                            feed = {"ok": False, "message": f"{type(exc).__name__}: {exc}"}
                        if not feed.get("ok"):
                            st.caption(f"No headline list right now. {feed.get('message', '')}")
                        elif not feed.get("items"):
                            st.caption("No headline in the last 6 months for this symbol.")
                        else:
                            st.caption(f"{len(feed['items'])} headlines from {feed['source']}, "
                                       "newest first. The feed is for this symbol, but a story can "
                                       "be about the whole market. Open the link and check it before "
                                       "you act. A headline is not a fact about the company.")
                            for item in feed["items"]:
                                when = item.get("date") or "date not given"
                                st.markdown(f"- [{item['title']}]({item['link']}) — {when}")
                            st.caption(f"Read at {feed['fetched']} UTC. The answer is cached for 24 "
                                       "hours, so a page refresh asks the feed again only once a day.")

                # Saved headline archive from the two-week refresh. It is a lead, not a fact.
                try:
                    _arch = _saved_news_for_ticker(str(res.get("Ticker", lookup_ticker)))
                except Exception as exc:
                    _swallow("render_ticker_lookup", exc)
                    _arch = pd.DataFrame()
                if isinstance(_arch, pd.DataFrame) and not _arch.empty:
                    with st.expander(f"🗂️ Saved headlines from the two-week archive ({len(_arch)})",
                                     expanded=False):
                        st.caption("Dated headlines saved for this ticker by the two-week refresh. "
                                   "A headline is a lead, not a fact or a score. Open the link and "
                                   "check it before you act.")
                        for _, _row in _arch.iterrows():
                            _title = str(_row.get("headline") or "").strip()
                            _link = str(_row.get("url") or "").strip()
                            _when = str(_row.get("published") or "date not given")[:10]
                            _src = str(_row.get("source") or "").strip()
                            if not _title:
                                continue
                            if _link.startswith("http"):
                                st.markdown(f"- [{_title}]({_link}) — {_when}" + (f" · {_src}" if _src else ""))
                            else:
                                st.markdown(f"- {_title} — {_when}" + (f" · {_src}" if _src else ""))

_anchor("sg-smart-money")
render_smart_money_section()

_anchor("sg-run-scan")
st.markdown("#### 🚀 Run a fresh market scan")
st.caption("The 16-test scan over the market list. Choose the budget, the number of stocks and "
           "the alert score here, then press Run. A full run reads SEC filings for each name, "
           "so it can take several minutes. The scan saves itself and opens in the scorecard "
           "tabs at the bottom of the page.")

_anchor("sg-alerts")
with st.expander("🔔 Phone & Email Alert Settings", expanded=False):
    st.markdown("**Option A — Instant Phone Push (Zero Login Needed)**")
    ntfy_topic = st.text_input(
        "ntfy.sh Secret Topic Name",
        value=get_secret_default("NTFY_TOPIC", ""),
        placeholder="e.g., maine_stock_radar_94821",
        help="Install the free 'ntfy' app on Android and subscribe to this exact secret topic.",
    )

    st.divider()
    st.markdown("**Option B — Optional Email & Carrier SMS Text**")
    recipient_email = st.text_input(
        "Your Email for Alerts",
        value=get_secret_default("ALERT_RECIPIENT_EMAIL", ""),
        placeholder="you@example.com",
    )
    c_ph, c_ca = st.columns([1.2, 1.3])
    with c_ph:
        phone_digits = st.text_input(
            "10-Digit Phone Number",
            value=get_secret_default("ALERT_PHONE", ""),
            placeholder="2075551234",
        )
    with c_ca:
        carrier_name = st.selectbox("Wireless Carrier", list(CARRIER_GATEWAYS.keys()))

    sender_email = st.text_input(
        "Sender Gmail Address",
        value=get_secret_default("SENDER_GMAIL", ""),
        placeholder="your.alert.bot@gmail.com",
    )
    sender_app_pw = st.text_input(
        "Google App Password (16 letters)",
        value=get_secret_default("GMAIL_APP_PASSWORD", ""),
        type="password",
        placeholder="••••••••••••••••",
        help="16-letter password from Google Account -> Security -> App Passwords.",
    )

    if st.button("📲 Send Test Notification Now"):
        test_logs = dispatch_alerts(
            subject="Test Alert: Stock Genie",
            body_text="Your Android Stock Scanner alert connection is working!",
            short_sms="Stock Scanner Test: Your phone alert connection is live!",
            ntfy_topic=ntfy_topic,
            recipient_email=recipient_email,
            phone_digits=phone_digits,
            carrier_domain=CARRIER_GATEWAYS[carrier_name],
            sender_email=sender_email,
            sender_app_pw=sender_app_pw,
        )
        for line in test_logs:
            st.info(line)

with st.expander("⚙️ Market Scan Parameters", expanded=True):
    c_b, c_m, c_s = st.columns(3)
    with c_b:
        budget = st.number_input("Budget ($)", min_value=10.0, value=100.0, step=10.0)
    with c_m:
        # The list now holds the S&P 500 plus the MidCap 400, about 900 names.
        max_stocks = st.slider("Max Stocks", min_value=25, max_value=1600, value=1600, step=5)
    with c_s:
        min_alert_score = st.slider("Alert Min Score", min_value=50, max_value=90, value=70, step=5)

if st.button("🚀 Run Full Market Discovery Scan", type="primary"):
    progress = st.progress(0, text="Discovering top U.S. corporations (excluding L.P. partnerships)...")
    cik_map = load_sec_cik_map(fresh=True)
    candidates, meta_map = discover_market_candidates(max_candidates=max_stocks, fresh=True)

    results = []
    total = max(len(candidates), 1)
    for idx, sym in enumerate(candidates):
        progress.progress((idx + 1) / total, text=f"Auditing {sym} ({idx + 1}/{total})...")
        row = analyze_single_ticker(sym, cik_map, meta_map=meta_map, pace=True)
        if row:
            results.append(row)
    progress.empty()

    if not results:
        st.error("No stocks returned data. Check your internet connection and retry.")
    else:
        df = pd.DataFrame(results).sort_values(
            by=["Composite Score", "Inst Pts (/20)", "ROIC Spread %"],
            ascending=[False, False, False],
        ).reset_index(drop=True)
        df.insert(0, "Rank", df.index + 1)
        # A single NaN score must not throw away a long scan at the last step.
        df["Percentile"] = (df["Composite Score"].rank(pct=True) * 100).round(0).fillna(-1).astype(int)
        df, pe_table = apply_live_sector_pe(df)
        df = apply_quality_status(df)
        st.session_state["sector_pe_table"] = pe_table

        log_scan(df)
        # Save without a button press. The log keeps one row a name and day; the
        # archive keeps every number the screen saw, so a later check can read it.
        auto = {"log": SCAN_LOG.name, "file": "", "names": len(df)}
        try:
            archive = _helper("scan_archive")
            if archive is not None:
                auto["file"] = archive.save_scan(df, slot="scan").name
        except Exception as exc:
            _swallow("auto_save_scan", exc)
        st.session_state["auto_saved"] = auto
        st.session_state.pop("loaded_saved_scan", None)
        top10 = build_top10_portfolio(df, budget)
        st.session_state["scan_df"] = df
        st.session_state["top10_df"] = top10

        buy_hits = df[
            buy_alert_mask(df)
            & (df["Composite Score"] >= min_alert_score)
        ]
        if not buy_hits.empty:
            nl = chr(10)
            lines = [
                f"{r['Ticker']} ({_money(r['Price'])} <= Buy {_money(r['Safe Buy / Stop'])}, Score {r['Composite Score']}/100, {r['Test Record']})"
                for _, r in buy_hits.iterrows()
            ]
            sms_txt = "BUY ZONE: " + "; ".join(lines)
            body_txt = f"Stock Genie Buy-Zone Alert ({datetime.date.today()}):{nl}{nl}" + nl.join(lines)
            alert_logs = dispatch_alerts(
                subject=f"Buy Zone Alert: {', '.join(buy_hits['Ticker'].tolist())}",
                body_text=body_txt,
                short_sms=sms_txt,
                ntfy_topic=ntfy_topic,
                recipient_email=recipient_email,
                phone_digits=phone_digits,
                carrier_domain=CARRIER_GATEWAYS[carrier_name],
                sender_email=sender_email,
                sender_app_pw=sender_app_pw,
            )
            for l in alert_logs:
                st.toast(l)
        # The scan is now in session state. Rerun so the Today box and the Backtest
        # Area see it at the top without a second click.
        st.rerun()

_anchor("sg-glossary")
with st.expander("📖 What the words mean (glossary)", expanded=False):
    st.caption("Plain meanings for the labels this app uses. The same word is used the "
               "same way in every table.")
    glossary = [
        ("All names (wide screen)", "A table of every US ticker the free data covers: one row a ticker, with its yearly SEC facts and its saved price."),
        ("Search the whole market (wide screen)", "The same 16-test audit as the index scan, run over every ticker in the free-data list by a GitHub job and saved for the app. It ranks today's list; the tested edge comes from the S&P 500 and mid-cap lists."),
        ("Composite Score", "The 0-100 total from the 16 tests. A higher score means more tests passed and stronger numbers."),
        ("Core Quality", "A business that passed the Core Quality rules: steady margins, at least one moat sign, low enough volatility, and no red-flag gates. It gets the long-term buy check."),
        ("Tactical", "A name below Core Quality that can be held only with a hard 7.5% stop."),
        ("Buy Zone / Safe Buy", "Safe buy is the reference buy price: fair value times a safety margin. It is only one condition. A stock also needs to be Core Quality and pass the buy trigger and quality guard before it is IN BUY ZONE."),
        ("IN BUY ZONE", "The app's guarded buy status. It needs the Core Quality bucket, a price at or below the safe buy price, a Quality Score of 50 or more (65 or more to open from another status), a PASS Quality Gate, complete risk evidence, and no blocking risk or missing-evidence flag. Names scored directly by the tests also met the dip or growth trigger. It is not a promise of profit."),
        ("13F filing", "Form 13F-HR is a quarterly SEC filing by large managers. It lists long US-listed holdings: shares or principal, reported value and options. It does not show short positions. A manager can file it up to 45 days after quarter end. Each row shows the report quarter and the filing date."),
        ("Big fund overlap", "Which of the 30 tracked big funds reported a stock or option position in a stock in their latest available Form 13F-HR. Weight % is the position's share of that manager's own 13F portfolio, not a share of the company. An old filing is marked with a warning. A blank result can also mean the issuer name had no matched US ticker."),
        ("Status", "The guarded state of a stock, such as IN BUY ZONE, Wait (X% dip still needed), Near (needs X% dip), or Low Data. Only the exact IN BUY ZONE is a buy."),
        ("Fair Value", "The middle of the valuation models in the app, from filed numbers. An estimate, not a promise."),
        ("Margin of safety", "The gap between fair value and price. A buy zone sits below fair value to leave room for error."),
        ("ROE", "Return on equity: yearly profit divided by owners' book money."),
        ("ROIC", "Return on invested capital: the yearly operating profit after tax earned on all the money invested in the business, from shares and debt. Higher means the business uses money well."),
        ("ROIC spread", "Return on invested capital minus the 9.5% cost of money. Financial firms use return on equity; when ROIC is missing, the displayed column falls back to return on assets."),
        ("P/E", "Price divided by yearly earnings per share. A lower P/E is cheaper, but compare it with other companies in the same industry."),
        ("P/B", "Price divided by book value per share. Book value is what the company owns minus what it owes. A lower P/B is cheaper against net assets."),
        ("P/L (profit and loss)", "Profit or loss on a holding. P/L is the money made or lost; P/L % divides that amount by what you paid."),
        ("EV / EBIT", "Enterprise value divided by operating profit. Enterprise value is the company's market value plus debt minus cash. A lower number is cheaper."),
        ("FCF", "Free cash flow: cash from operations minus the money spent on equipment and property."),
        ("EPS", "Earnings per share: the company's profit divided by its shares."),
        ("Market cap", "The value of all the company's shares at today's price."),
        ("Enterprise value", "Market cap plus debt minus cash. It is the price to buy the whole business."),
        ("Debt / equity", "Total debt divided by owners' book money. High means more borrowed money and more risk."),
        ("Current ratio", "Short-term assets divided by short-term bills. Above 1 means the company can cover its near-term bills."),
        ("Interest coverage", "Operating profit divided by interest cost. Higher means interest is easier to pay. Near or below 1 is a red flag."),
        ("Dividend yield", "Yearly dividend per share divided by the share price, in percent."),
        ("Payout ratio", "The share of earnings paid out as dividends. Under 50% is comfortable; over 80% needs a close look."),
        ("Total return", "Price change plus dividends. Dividends are taxed when received in a taxable account; price gains are taxed when you sell."),
        ("Shareholder yield", "Dividends plus net buybacks, in percent. It shows all the cash returned to owners."),
        ("52-week high / low", "The highest and lowest share prices in the past year. The 52-week position shows where today's price sits between them."),
        ("Quality score", "The 0-100 score for business quality and safety. The buy guard needs 50 or more to keep a buy label and 65 or more to open one from another status, with a passing Quality Gate, complete risk evidence, and no blocking risk or missing-evidence flag."),
        ("Gates", "Red-flag checks such as negative earnings, excess leverage, or too much share dilution. PASS means none fired."),
        ("Action", "The app's plain instruction for a stock: Hold / Accumulate, Hold (Watch Valuation), Hold (Watch Risk), Trim / Overvalued, or Review / Exit Risk."),
        ("Sell reason", "The rule that would make the app sell or avoid a stock."),
        ("Test record", "Short counts from the 16 tests: P = full pass (2 points), M = partial pass (1 point), F = fail (0 points), NA = no data or not applicable. 10P / 3M / 0F+3NA means 10 full, 3 partial, 0 fail, 3 not scored."),
        ("1 point / 2 points", "Each test gives 2 points for a full pass, 1 for a partial pass and 0 for a fail. A blank is missing data or a test that does not apply. 'Passed 2+ tests' counts tests with 1 or 2 points."),
        ("FCF / EV", "Free cash flow (operating cash minus capital spending) divided by enterprise value: the cash return a buyer gets. For financial firms the saved column holds earnings yield (1 / P/E) when P/E is valid (0 to 99); otherwise it holds FCF / EV."),
        ("Altman Z", "A score of bankruptcy risk from filed numbers. Higher is safer."),
        ("Ohlson O", "A distress score from filed numbers. Lower is safer."),
        ("Piotroski F-score", "Nine simple checks on profit, cash and debt, scored 0 to 9. Higher is stronger."),
        ("Accruals", "The part of profit not backed by cash. High accruals are a caution sign."),
        ("Beneish M-score", "A flag for accounts that look stretched. Above the threshold is a warning, not proof of fraud."),
        ("Owner earnings", "Profit plus non-cash charges minus the spending needed to keep the business running. Free cash flow is the stand-in here."),
        ("Shareholder yield", "Dividend yield plus net buyback yield from a falling share count, as a share of company value. Debt paydown is not counted."),
        ("Cash conversion", "Operating cash flow divided by net income. For non-financial firms, free cash flow is used only when operating cash flow is missing. Financial firms use operating cash flow / net income only; the saved column is blank for them."),
        ("Forecaster", "A five-signal trend label: Tailwind, Constructive, Mixed, or Headwind, with a numeric score. It is context, not one of the 16 score tests."),
        ("PEG", "Price / earnings divided by the earnings growth rate. Around 1 or less is cheap for the growth."),
        ("12-1 momentum", "The price change from a year ago to one month ago, in percent. The last month is left out."),
        ("3Y volatility", "How much the daily price moves in a year, in percent. Higher means a wilder ride."),
        ("Beta", "How much a stock tends to move when the market moves 1%. Above 1 is more, below 1 is less."),
        ("Percentile / rank", "Where a number sits among its peers, from 0 (lowest) to 100 (highest)."),
        ("Evidence coverage", "The share of test importance that had data to score. It is weighted by each test's weight, not a simple count of tests."),
        ("Not in this data", "The rule needs data the free sources here do not hold. It is named, not guessed."),
    ]
    _html_table(pd.DataFrame(glossary, columns=["Term", "Plain meaning"]))

_anchor("sg-market")
render_market_section()
_anchor("sg-backtest")
render_backtest_area()

_anchor("sg-holdings")
with st.expander("💼 My holdings & sell alerts", expanded=False):
    if "my_holdings" not in st.session_state:
        st.session_state["my_holdings"] = load_holdings()
    st.caption("Your holdings stay in this browser session, or load from your own "
               "MY_HOLDINGS_JSON secret. The app never writes them to a shared file, so "
               "another visitor cannot read them. A page refresh clears session holdings: "
               "use Download backup to keep a copy.")
    if not st.session_state["my_holdings"]:
        st.caption("Add holdings to see value, gain/loss and big-fund 13F overlap here.")
    render_data_as_of([h.get("ticker") for h in st.session_state["my_holdings"]
                       if isinstance(h, dict)])
    _h_flash = st.session_state.pop("h_flash", None)
    if _h_flash:
        st.success(_h_flash)
    if st.session_state["my_holdings"]:
        st.download_button(
            "⬇️ Download holdings backup (JSON)",
            data=json.dumps(st.session_state["my_holdings"], indent=2) + chr(10),
            file_name="my_holdings_backup.json", mime="application/json")
        st.download_button(
            "⬇️ Download holdings (CSV)",
            data=_download_csv(pd.DataFrame(st.session_state["my_holdings"])),
            file_name="my_holdings.csv", mime="text/csv", key="holdings_csv_dl")
        st.caption("To keep them after a refresh, paste this JSON into the MY_HOLDINGS_JSON "
                   "secret in Streamlit Cloud. To restore, paste the JSON into the box below.")
    st.markdown("**Fastest way: paste one line for each holding, then press Save.**")
    st.caption("Write the ticker, the number of shares, and your average cost. "
               "Example: `PGR 25 180.50`. Optional fields go after the cost: "
               "`stop=165 account=IRA strategy=swing buy_date=2025-01-15`. Commas are fine too. "
               "The box also reads a JSON backup from the download button above.")
    h_paste = st.text_area("Your holdings, one per line", value="", height=130,
                           placeholder="PGR 25 180.50\nMSFT 10 380\nJPM 40 210.25",
                           key="h_paste_inp")
    hp1, hp2, _hp3 = st.columns([1, 1, 2])
    with hp1:
        if st.button("Save pasted holdings", type="primary"):
            rows, skipped = parse_holdings_text(h_paste)
            if rows:
                st.session_state["my_holdings"] = rows
                msg = save_holdings(rows)
                if skipped:
                    msg += " Skipped: " + "; ".join(skipped)
                st.session_state["h_flash"] = msg
                st.rerun()
            else:
                st.warning("No line could be read. Use: TICKER shares average cost.")
                if skipped:
                    st.warning("Skipped: " + "; ".join(skipped))
    with hp2:
        if st.button("Clear all holdings"):
            st.session_state["my_holdings"] = []
            st.session_state["h_flash"] = save_holdings([])
            st.rerun()
    if st.session_state["my_holdings"]:
        st.caption("Your list: " + ", ".join(
            f"{h['ticker']} {h['shares']:g} @ ${h['avg_cost']:,.2f}"
            for h in st.session_state["my_holdings"]))
        render_holdings_fund_overlap(st.session_state["my_holdings"])
    st.markdown("**Or add them one at a time.**")
    hc1, hc2, hc3, hc4 = st.columns([1.2, 1, 1, 1])
    with hc1:
        h_sym = st.text_input("Holding Ticker", placeholder="PGR", key="h_sym_inp")
    with hc2:
        h_sh = st.number_input("Shares", min_value=0.0, value=0.0, step=1.0, key="h_sh_inp")
    with hc3:
        h_cost = st.number_input("Avg Cost ($)", min_value=0.0, value=0.0, step=1.0, key="h_cost_inp")
    with hc4:
        if st.button("Add Holding") and h_sym.strip() and h_sh > 0:
            new_h = {"ticker": h_sym.strip().upper().replace(".", "-"),
                     "shares": float(h_sh), "avg_cost": float(h_cost)}
            new_h.update(_clean_holding_tax_fields({
                "account": st.session_state.get("h_acct_inp", ""),
                "strategy": st.session_state.get("h_strat_inp", ""),
                "buy_date": st.session_state.get("h_buy_inp", ""),
                "stop": st.session_state.get("h_stop_inp", 0.0),
            }))
            st.session_state["my_holdings"].append(new_h)
            st.session_state["h_flash"] = save_holdings(st.session_state["my_holdings"])
            st.rerun()
    hc5, hc6, hc7, hc8 = st.columns([1, 1, 1.3, 1])
    with hc5:
        st.selectbox("Account type (optional)", ["Not set", "taxable", "IRA", "Roth"],
                     key="h_acct_inp")
    with hc6:
        st.selectbox("Strategy (optional)", ["Not set", "quality_value", "swing", "pair"],
                     key="h_strat_inp")
    with hc7:
        st.text_input("Buy date, YYYY-MM-DD (optional)", key="h_buy_inp", placeholder="2025-01-15")
    with hc8:
        st.number_input("Hard stop $ (optional)", min_value=0.0, value=0.0, step=0.01,
                        format="%.2f", key="h_stop_inp")
    st.markdown("**Tax and stop checks (optional, session only).**")
    st.caption("The account column checks the note rule: swing and pair in IRA/Roth, "
               "Quality-Value in a taxable account. The 366-day column counts from your "
               "buy date. The Stop check column compares the live price with your hard "
               "stop; it flags a sell when the live price is below the stop but places no order. Paste a "
               "JSON list of loss sales to check the 31-day wash-sale block. This is a "
               "rule check, not tax advice.")
    h_sales_txt = st.text_area(
        "Sale history JSON (optional)", value="", height=80, key="h_sales_inp",
        placeholder='[{"ticker": "AAPL", "sale_date": "2025-12-01", "loss": true}]')
    if st.session_state["my_holdings"]:
        if st.button("🚨 Audit Holdings & Email Sell Alerts Now"):
            cik_map_h = load_sec_cik_map(fresh=True)
            sales_rows: list[dict] = []
            if h_sales_txt.strip():
                try:
                    parsed_sales = json.loads(h_sales_txt)
                    if isinstance(parsed_sales, list):
                        sales_rows = [r for r in parsed_sales if isinstance(r, dict)]
                    else:
                        st.warning("Sale history must be a JSON list.")
                except Exception:
                    st.warning("Sale history could not be read as JSON.")
            h_df, h_sells = evaluate_user_holdings_list(
                st.session_state["my_holdings"], cik_map_h, macro, sales=sales_rows)
            if not h_df.empty:
                st.caption(f"Recommended Macro T-Bill Cash Cushion: **{h_df['_cash_pct'].iloc[0]}%**")
                st.dataframe(h_df.drop(columns=["_cash_pct"]), width="stretch", hide_index=True)
                val_tot = pd.to_numeric(h_df["Value ($)"], errors="coerce").sum(min_count=1)
                cost_tot = pd.to_numeric(h_df["Cost ($)"], errors="coerce").sum(min_count=1)
                if np.isfinite(val_tot) and np.isfinite(cost_tot) and cost_tot > 0:
                    gain_tot = val_tot - cost_tot
                    st.markdown(f"**Total value ${val_tot:,.2f} · cost ${cost_tot:,.2f} · "
                                f"gain ${gain_tot:,.2f} ({gain_tot / cost_tot * 100:+.1f}%)**")
                st.caption("`Weight %` is each holding's share of the total value of the "
                           "holdings with a price. `Gain ($)` and `P&L %` compare the live "
                           "value with your average cost. Totals cover holdings with a price.")
            if h_sells:
                nl_h = chr(10)
                # A missing price must read "N/A" in the email, not "nan".
                s_body = nl_h.join(f"• {s['Ticker']} ({_money(s['Price'])}) -> {s['Action']}: {s['Reason']}" for s in h_sells)
                for msg in dispatch_alerts(
                    subject=f"SELL ALERT: {', '.join(s['Ticker'] for s in h_sells)}",
                    body_text=s_body,
                    short_sms="SELL: " + "; ".join(s["Ticker"] for s in h_sells),
                    ntfy_topic=ntfy_topic,
                    recipient_email=recipient_email,
                    phone_digits=phone_digits,
                    carrier_domain=CARRIER_GATEWAYS[carrier_name],
                    sender_email=sender_email,
                    sender_app_pw=sender_app_pw,
                ):
                    st.warning(msg)
            else:
                st.success("All tracked holdings passed sell discipline and SEC 8-K checks.")

_anchor("sg-watchlist")
with st.expander("🎯 Watchlist & price targets", expanded=False):
    wl = _helper("watchlist")
    if wl is None:
        st.info(f"The watchlist helper could not load ({_helper_reason('watchlist')}).")
    else:
        if "my_watchlist" not in st.session_state:
            st.session_state["my_watchlist"] = _load_watchlist()
        st.caption("One line a name: ticker, your target price, and an optional note. "
                   "A name is on target when its price is at or below your target. "
                   "Kept in this browser session, or load from your own MY_WATCHLIST_JSON secret.")
        _w_flash = st.session_state.pop("wl_flash", None)
        if _w_flash:
            st.success(_w_flash)
        w_rows = st.session_state["my_watchlist"]
        if w_rows:
            st.caption("Your list: " + ", ".join(
                f"{r['ticker']} <= ${r['target']:,.2f}" for r in w_rows))
            st.download_button(
                "⬇️ Download watchlist backup (JSON)", data=wl.dump_json(w_rows),
                file_name="my_watchlist_backup.json", mime="application/json")
            st.download_button(
                "⬇️ Download watchlist (CSV)",
                data=_download_csv(pd.DataFrame([
                    {"Ticker": str(r.get("ticker", "")).upper(),
                     "Target": r.get("target", ""), "Note": r.get("note", "")}
                    for r in w_rows])),
                file_name="my_watchlist.csv", mime="text/csv",
                key="watchlist_csv_dl")
            st.caption("To keep it after a refresh, paste this JSON into the MY_WATCHLIST_JSON "
                       "secret in Streamlit Cloud.")
        w_paste = st.text_area("Your watchlist, one per line", value="", height=120,
                               placeholder="PGR 200 value pick\nMSFT 400 wait for a dip",
                               key="w_paste_inp")
        wc1, wc2 = st.columns(2)
        with wc1:
            if st.button("Save pasted watchlist", type="primary"):
                new_rows, bad = wl.parse_watchlist(w_paste)
                if new_rows:
                    st.session_state["my_watchlist"] = new_rows
                    msg = save_watchlist(new_rows)
                    if bad:
                        msg += " Skipped: " + "; ".join(bad)
                    st.session_state["wl_flash"] = msg
                    st.rerun()
                else:
                    st.warning("No line could be read. Use: TICKER target price.")
                    if bad:
                        st.warning("Skipped: " + "; ".join(bad))
        with wc2:
            if st.button("Clear watchlist"):
                st.session_state["my_watchlist"] = []
                st.session_state["wl_flash"] = "Cleared the watchlist in this session."
                st.rerun()
        if st.session_state["my_watchlist"]:
            if st.button("🎯 Check watchlist prices & send zone alerts"):
                with st.spinner("Reading the latest prices..."):
                    w_prices = live_watch_prices(
                        [r["ticker"] for r in st.session_state["my_watchlist"]])
                w_table = wl.check_rows(st.session_state["my_watchlist"],
                                        lambda t: w_prices.get(str(t).upper(), {}))
                st.dataframe(w_table, width="stretch", hide_index=True)
                st.caption("`Gap to Target %` is the price against your target: 0% is at the "
                           "target and -5% is 5% below it. `Hit` is true when the price is at "
                           "or below the target. A blank price means no quote was read. "
                           "A live price is today's last trade; a saved price shows its date.")
                w_hits = w_table[w_table["Hit"]]
                if w_hits.empty:
                    st.info("No name is at or below its target right now.")
                else:
                    nl_w = chr(10)
                    w_body = nl_w.join(
                        f"• {r['Ticker']}: ${r['Price']:.2f} <= target ${r['Target']:.2f} "
                        f"({r['Gap to Target %']:+.1f}%)"
                        + (f" — {r['Note']}" if r["Note"] else "")
                        for _, r in w_hits.iterrows())
                    for msg in dispatch_alerts(
                        subject=f"Watchlist target hit: {', '.join(w_hits['Ticker'])}",
                        body_text=w_body,
                        short_sms="WATCH: " + "; ".join(
                            f"{r['Ticker']} ${r['Price']:.2f} <= ${r['Target']:.2f}"
                            for _, r in w_hits.iterrows()),
                        ntfy_topic=ntfy_topic,
                        recipient_email=recipient_email,
                        phone_digits=phone_digits,
                        carrier_domain=CARRIER_GATEWAYS[carrier_name],
                        sender_email=sender_email,
                        sender_app_pw=sender_app_pw,
                    ):
                        st.info(msg)
            st.caption("End-of-day saved-data check: with your list in the MY_WATCHLIST_JSON "
                       "secret, run `python tools/watchlist_alerts.py --write`. It checks the latest "
                       "saved scan and saved prices, writes reports/watchlist_alerts.md, and puts a data "
                       "date on every alert. Context only: no score or buy-rule change.")

with st.expander("🔬 Full Backtest — 7-check score with live prices", expanded=False):
    st.caption("Tests a 7-check quality score (not the 16-test composite) using only 10-K data filed by each June. "
               "The ticker list is still chosen today and omits most delisted firms, so compare against "
               "the equal-weight universe, not just SPY. "
               "This panel loads its own prices from Yahoo, or from Tiingo when a name is delisted. "
               "The research reports in reports/ read the saved price files in cache/ instead. "
               "The two can differ by a fraction of a point a year, and a saved file that failed a "
               "data check is dropped by the reports but still used here.")
    pit_text = st.text_area("Test universe", PIT_UNIVERSE)
    pit_n = st.slider("Stocks held", 5, 20, 10)
    # Never prefill the server key. Before this, anyone who opened the page could
    # read the owner's key from the settings box. A typed key stays in this
    # session; a blank box falls back to the server key.
    _tk_server = get_secret_default("TIINGO_API_KEY")
    tk_key = st.text_input("Your Tiingo key (optional, for delisted TICKER:CIK entries)",
                           value="", type="password",
                           help="The server key is used when this box is blank; it is never "
                                "shown. Type your own key here to use it for this session.") or _tk_server
    inv_vol = st.checkbox("Size positions by volatility")
    stop = st.slider("Sell after a fall of % (0 = off)", 0, 50, 0, 5)
    cap = st.slider("Max stocks per sector (0 = no limit)", 0, 5, 0)
    cost = st.slider("Trading cost per yearly rebalance (bps)", 0, 100, 20, 5)
    dl = st.slider("Loss when a failed price series ends, % (buyouts are not penalized)", 0, 100, 30, 10)
    add_dead = st.checkbox("Add 8 delisted companies (7 buyouts, 1 failure; needs Tiingo key)", value=False)
    member_file = st.file_uploader("Index membership CSV (ticker, start_date, end_date, optional cik). "
                                   "Replaces the list above.", type="csv")
    universe, members = tuple(sorted(set(pit_text.upper().split()))), ()
    if member_file is not None:
        member_file.seek(0)
        raw_members = pd.read_csv(member_file)
        auto = st.session_state.get("auto_cik", {})
        if auto:
            if "cik" not in raw_members:
                raw_members["cik"] = np.nan
            tk = raw_members["ticker"].astype(str).str.upper().str.replace(".", "-", regex=False)
            raw_members["cik"] = raw_members["cik"].where(raw_members["cik"].notna(), tk.map(auto))
        universe, members, need = plan_membership(raw_members, load_sec_cik_map())
        st.write(f"{len(universe)} companies ready, {len(need)} need a CIK before they can be tested.")
        if not need.empty:
            st.download_button("Download the list needing CIKs", _download_csv(need), "need_cik.csv", "text/csv")
            st.caption("Auto-find checks that the company filed a 10-K while it was in the index, 40 at a time "
                       "(SEC rate limit). Review what it finds.")
            if st.button("Try to find CIKs automatically"):
                names = wikipedia_removed_names()
                for col in ("name", "security", "company"):
                    if col in [c.lower() for c in raw_members.columns]:
                        src = next(c for c in raw_members.columns if c.lower() == col)
                        names.update(dict(zip(raw_members["ticker"].astype(str).str.upper().str.replace(".", "-", regex=False),
                                              raw_members[src].astype(str))))
                with st.spinner("Searching SEC records..."):
                    found = resolve_ciks(need, load_sec_cik_map(), names)
                st.session_state["auto_cik"] = {**st.session_state.get("auto_cik", {}),
                                                **{r.ticker: r.cik for r in found.itertuples() if r.cik}}
                st.dataframe(found, width="stretch", hide_index=True)
                st.info(f"Found {int((found['cik'] != '').sum())} of {len(found)}. Click again for the next 40, "
                        "then press Run Backtest.")
    target_file = st.file_uploader("Optional: past analyst targets CSV (date, ticker, target; split-adjusted)",
                                   type="csv")
    target_rows = ()
    if target_file is not None:
        target_file.seek(0)
        td = pd.read_csv(target_file).dropna()
        target_rows = tuple(zip(td["ticker"].str.upper(), pd.to_datetime(td["date"]).dt.strftime("%Y-%m"),
                                td["target"].astype(float)))
    if add_dead and member_file is None:
        universe = tuple(sorted({e for e in universe if e.partition(":")[0] not in DELISTED}
                                | {f"{t}:{v[0]}" for t, v in DELISTED.items()}))
    if st.button("Run Backtest"):
        with st.spinner("Downloading SEC filings and prices (a few minutes)..."):
            res = run_pit_backtest(universe, pit_n, cost, tk_key, inv_vol, stop, cap, dl, members, target_rows)
        if res.get("limited"):
            run_pit_backtest.clear()  # don't keep a partial result
            st.error("Tiingo limit reached: these results are incomplete. Run again later; saved prices are reused.")
        if "coverage" in res and not res["coverage"].empty:
            st.warning("Check coverage first. Low coverage means survivorship bias is still there.")
            st.dataframe(res["coverage"], width="stretch", hide_index=True)
        if "error" in res:
            st.warning(res["error"])
        else:
            if res["gaps"]:
                st.error("Incomplete test, years left out: " + "; ".join(res["gaps"]))
            st.dataframe(res["stats"], width="stretch")
            st.line_chart(res["curve"])
            x = res["tests"]
            st.write(f"Beat {x['beat_random']:.0f}% of 1,000 random portfolios (median CAGR {x['random_median']:.1f}%). "
                     "Below 95% could easily be luck.")
            st.write(f"Beat the universe in {x['wins']} of {x['years']} full years. Average excess: "
                     f"{x['early']:.1f}% in the first half, {x['late']:.1f}% in the second."
                     + (f" {x['years_skipped']} full year(s) had no usable filings and are left "
                        "out of this count." if x.get("years_skipped") else ""))
            st.write(f"Rank IC {x['ic_mean']:.2f} (t = {x['ic_t']:.1f}): does a higher score mean a higher return?")
            st.dataframe(res["yearly"], width="stretch", hide_index=True)
            a = res["attr"]
            if a:
                st.write(f"Alpha after 6 factors: {a['alpha_pct_yr']:.1f}% per year (t = {a['alpha_t']:.1f}, "
                         f"{a['months']} months). A t-value under 2 is hard to tell apart from luck.")
                st.write(a["betas"])
            else:
                st.info("Factor data unavailable.")
            st.dataframe(res["picks"], width="stretch", hide_index=True)
            st.markdown("**Buy zone test**")
            st.caption(("Uses your target file where it has data. " if target_rows else "No analyst targets used. ")
                       + "Banks and insurers use the P/E and P/B model. Quality filters are stand-ins for the "
                       "live ones. Delisted stocks count only if listed as TICKER:CIK. Edge is against the "
                       "other stocks tested.")
            if res["zone"].empty:
                st.info("No buy signals found.")
            else:
                st.dataframe(res["zone"], width="stretch", hide_index=True)
        if res["skipped"]:
            st.caption("Skipped (no data): " + ", ".join(res["skipped"]))
        with st.spinner("Checking failed companies..."):
            bt = run_failed_company_audit()
        st.markdown("**Failed companies: scores from filings made before they failed**")
        st.dataframe(bt["bankrupt_df"], width="stretch", hide_index=True)
        if not bt["delist_df"].empty:
            st.markdown("**Recent SEC delisting filings**")
            st.dataframe(bt["delist_df"], width="stretch", hide_index=True)

with st.expander("🧰 Market Tools", expanded=False):
    av_key = st.text_input("Free Alpha Vantage key", get_secret_default("ALPHAVANTAGE_API_KEY"), type="password")
    es_t = st.text_input("Earnings surprise test ticker", "MSFT").upper().strip()
    if st.button("Test Earnings Surprises"):
        try:
            st.dataframe(earnings_surprise_test(es_t, av_key), width="stretch")
        except Exception as ex:
            st.warning(str(ex).replace(av_key or " ", "***"))
    if st.button("Check Credit Stress (FRED)"):
        st.dataframe(fetch_credit_stress(), width="stretch", hide_index=True)

_anchor("sg-track-record")
with st.expander("📈 Live Track Record", expanded=False):
    st.caption("Each full scan is saved. Results appear once a scan is 30 days old. Overlapping scans are not "
               "independent, so expect to need a year or more. Download the log as a backup.")
    up = st.file_uploader("Restore a saved log", type="csv")
    if up is not None:
        restored = pd.read_csv(up, dtype={"Date": str}, keep_default_na=False, na_values=[""])
        (merge_scan_log if "Version" in restored else merge_sell_log)(restored)
    sells = read_sell_log()
    if not sells.empty:
        st.download_button("Download sell log", _download_csv(sells), "sell_log.csv", "text/csv")
    log = read_scan_log()
    if st.button("Check buy and sell signals"):
        sig_res = evaluate_signals(log, sells)
        if sig_res.empty:
            st.info("No signals are a month old yet.")
        else:
            st.caption("Good buy signals beat SPY afterwards. Good sell signals trail it.")
            st.dataframe(sig_res, width="stretch", hide_index=True)
    if log.empty:
        st.info("No scans saved yet.")
    else:
        st.download_button("Download scan log", _download_csv(log), "scan_log.csv", "text/csv")
        if st.button("Check performance"):
            res_log = evaluate_scan_log(log)
            if res_log.empty:
                st.info("No scan is 30 days old yet.")
            else:
                st.dataframe(res_log, width="stretch", hide_index=True)

def _fill_money(frame: pd.DataFrame) -> pd.DataFrame:
    """Add the money columns a live scan has, for a frame that lacks them.

    A scan read back from the archive, or one saved before a column existed, has
    no budget columns. Without them the page stopped with a KeyError, so the
    names are given equal weight here.
    """
    if "Weight %" in frame.columns and "Alloc ($)" in frame.columns:
        return frame
    frame = frame.copy()
    raw = frame["Weight"] if "Weight" in frame.columns else pd.Series(1.0, index=frame.index)
    raw = pd.to_numeric(raw, errors="coerce").fillna(0.0)
    share = raw / raw.sum() if raw.sum() > 0 else pd.Series(1.0 / max(len(frame), 1), index=frame.index)
    if "Weight %" not in frame.columns:
        frame["Weight %"] = (share * 100).round(1)
    if "Alloc ($)" not in frame.columns:
        frame["Alloc ($)"] = (share * float(budget)).round(2)
    return frame


# Columns the tabs read. A saved scan can be missing one, and a blank cell is
# honest where a guessed number is not. Missing numbers become NaN, missing text
# becomes an empty string, so no table can stop the page with a KeyError.
SCAN_NUMBER_COLUMNS = (
    "Composite Score", "Evidence Coverage %", "Pre-Evidence Score", "Evidence Adjustment %",
    "Strat Pts (/12)", "Inst Pts (/20)", "Moat Pillars (/5)", "Price", "Fair Value",
    "Analyst Target", "Safe Buy / Stop", "Fair Value Gap %", "Buy Zone Gap %", "P/E", "P/B",
    "EV / EBIT", "Ohlson O", "F-Score (0-9)", "FCF/EV %", "ROE %", "3Y Revenue Growth %",
    "ROIC Spread %", "ROIIC %", "GP/Assets %", "Owner EPS", "Interest Cov", "12-1M Mom %",
    "Asset Gr %", "Accruals %", "Cash Conv %", "Altman Z", "SEC SBC %", "3Y Vol %", "Beta",
    "Div Yield %", "EPS Growth %", "Current Ratio", "Payout %", "Debt / Equity",
    "Net Cash / Sh ($)", "52W Pos %", "52W High", "52W Low", "200-DMA", "Beneish M-Score",
    "Shareholder Yield %", "5Y Val Percentile", "C-Suite Buys", "Short % Float",
    "Days to Cover", "Alloc ($)", "Weight %", "Weight", "Rank", "Percentile",
    "Quality Rank %", "Quality Score", "Volume", "Sector Rank %",
    # Not listed on purpose: Ind #, Test Rank, Method Score, Test Rating, Verdict,
    # % Change and Price Now are built by the tabs. Filling them here would make
    # the tab's own insert fail with "already exists".
)
SCAN_TEXT_COLUMNS = (
    "saved_utc", "slot", "Ticker", "Company", "Sector", "Industry", "Cap Tier",
    "Valuation Model", "Bucket", "Test Record", "Forecaster", "Action", "Sell Reason",
    "10-Q Inflection", "8-K Red Flags", "13F Overlap", "Next Earnings", "10-K URL",
    "DEF 14A URL", "Status", "Accounting", "200 Trend", "Up/Dn Vol", "Insider Signal",
    "Beneish Flag", "DuPont Driver", "Country", "Is International", "Currency Note", "Gates",
    "Quality Gate", "Data Quality / Missing Inputs",
)


def _with_sector_rank(frame: pd.DataFrame) -> pd.DataFrame:
    """Add Sector Rank %: the percentile of Composite Score in its own industry.

    Industry is used when it holds 8 or more scored names in this list; a smaller
    group falls back to the sector, and a group that is still too small leaves the
    cell blank. It is an aid, not an input of the 16-test score.
    """
    frame = frame.copy()
    frame["Sector Rank %"] = np.nan
    if (frame.empty or "Composite Score" not in frame.columns
            or "Ticker" not in frame.columns):
        return frame
    ir = _helper("industry_rank")
    if ir is None:
        return frame
    try:
        rows = ir.industry_percentiles(frame, min_names=8)
    except Exception as exc:
        _swallow("sector_rank", exc)
        return frame
    if rows is None or rows.empty:
        return frame
    mine = rows[rows["Field"] == "Composite Score"]
    if mine.empty:
        return frame
    pct = pd.Series(mine["Percentile"].to_numpy(dtype=float),
                    index=mine["Ticker"].astype(str).str.upper())
    pct = pct[~pct.index.duplicated(keep="first")]
    frame["Sector Rank %"] = frame["Ticker"].astype(str).str.upper().map(pct)
    return frame


def _normalise_scan(frame: pd.DataFrame | None) -> pd.DataFrame:
    """A scan frame the tabs can read, even when it lost a column."""
    if frame is None:
        frame = pd.DataFrame()
    frame = _fill_money(frame)
    frame = frame.copy()
    for name in SCAN_NUMBER_COLUMNS:
        if name not in frame.columns:
            frame[name] = np.nan
    for name in SCAN_TEXT_COLUMNS:
        if name not in frame.columns:
            frame[name] = ""
    # A corrupt archive could hold the same ticker twice, which would give one
    # name two slices of the budget. The first row (the higher rank) wins.
    if not frame.empty and "Ticker" in frame.columns:
        frame = frame.drop_duplicates(subset=["Ticker"], keep="first").reset_index(drop=True)
    return _with_sector_rank(frame)


_anchor("sg-results")
if "scan_df" in st.session_state:
    df = st.session_state["scan_df"]
    top10 = st.session_state["top10_df"]
    df, top10 = _normalise_scan(df), _normalise_scan(top10)
    # The Top 10 is a subset of the same scan, so it takes the rank from the
    # full list instead of ranking ten names against each other.
    if "Ticker" in df.columns and "Sector Rank %" in df.columns and not top10.empty:
        _m = df.drop_duplicates("Ticker").set_index("Ticker")["Sector Rank %"]
        top10["Sector Rank %"] = top10["Ticker"].map(_m)
    df = _add_safe_buy_columns(df)
    if "Ticker" in df.columns and "Ticker" in top10.columns and not top10.empty:
        _chk = df.drop_duplicates("Ticker").set_index("Ticker")
        for _c in ("Refined safe buy", "Safe buy check", "Strict safe buy", "Strict check"):
            top10[_c] = top10["Ticker"].map(_chk[_c]) if _c in _chk.columns else np.nan
    else:
        top10 = _add_safe_buy_columns(top10)
    st.session_state["scan_df"], st.session_state["top10_df"] = df, top10
    if "Forecaster" not in df.columns or "Action" not in df.columns:
        df = df.copy()
        if "Forecaster" not in df.columns:
            df["Forecaster"] = "Mixed"
        if "Action" not in df.columns:
            df["Action"] = "Hold (Watch Valuation)"
        st.session_state["scan_df"] = df
    if "Forecaster" not in top10.columns or "Action" not in top10.columns:
        top10 = top10.copy()
        if "Forecaster" not in top10.columns:
            top10["Forecaster"] = "Mixed"
        if "Action" not in top10.columns:
            top10["Action"] = "Hold (Watch Valuation)"
        st.session_state["top10_df"] = top10

    COMPACT_COL_CFG = {
        "Ind #": st.column_config.NumberColumn("#", width="small"),
        "Ticker": st.column_config.TextColumn("Sym", width="small"),
        "Composite Score": st.column_config.NumberColumn("Score", format="%.0f", width="small"),
        "Evidence Coverage %": st.column_config.NumberColumn("Data %", format="%.0f%%", width="small"),
        "Price": st.column_config.NumberColumn("Price", format="$%.2f", width="small"),
        "Safe Buy / Stop": st.column_config.NumberColumn("Buy/Stop", format="$%.2f", width="small", help="The frozen reference buy price: fair value times its safety margin."),
        "Refined safe buy": st.column_config.NumberColumn("Refined buy", format="$%.2f", width="small", help="Research safe buy: fair value minus a margin of safety that grows when evidence is weaker, capped by saved history and the 52-week high, and never above the frozen safe buy. It does not change the frozen status."),
        "Safe buy check": st.column_config.TextColumn("Buy check", width="medium", help="Research check on the refined safe buy. Clean means price at or below it with good confidence. Wait means price is above it. It is not a buy signal and does not change the frozen status."),
        "Strict safe buy": st.column_config.NumberColumn("Strict buy", format="$%.2f", width="small", help="Research strict price limit: the lower of the frozen safe buy, 85% of the 52-week high, and the analyst target with the frozen margin of safety. It is blank unless price is at or below the limit and trend, value and profit checks pass. It never raises the frozen safe buy and is not a proven rule."),
        "Strict check": st.column_config.TextColumn("Strict check", width="medium", help="Research strict check that can say NO SAFE BUY or WAIT. PASS (research) needs price at or below the strict limit, price above the 200-day average, positive 12-1 momentum, P/E at or below 12.5 (earnings yield 8% or more), and positive ROE. It does not change the frozen status, ranks or alerts."),
        "Status": st.column_config.TextColumn("Status", width="medium"),
        "Action": st.column_config.TextColumn("Action", width="medium"),
        "Country": st.column_config.TextColumn("Country", width="small"),
        "Test Record": st.column_config.TextColumn("Test Record", width="small"),
        "Forecaster": st.column_config.TextColumn("Forecaster", width="medium"),
        "200 Trend": st.column_config.TextColumn("Trend", width="small"),
        "Sector Rank %": st.column_config.NumberColumn("Sector %ile", format="%.0f", width="small"),
    }

    pe_live = st.session_state.get("sector_pe_table") or {}
    if pe_live:
        st.caption("**Live sector P/E in use** — " + ", ".join(
            f"{k} {v:.1f}x" for k, v in sorted(pe_live.items()))
            + f". A sector needs {MIN_SECTOR_PE_NAMES} scanned names for a live median; "
            "the other sectors use the fixed table.")
    else:
        st.caption(f"**Fixed sector P/E table in use** — no sector had {MIN_SECTOR_PE_NAMES} "
                   "names in this scan, so no live median was possible.")

    data_line = stored_data_status()
    if data_line:
        st.caption(f"**Saved data in the repo** — {data_line}. The daily update refreshes "
                   "these files.")
    st.caption(f"**SEC filings on disk** — {keep_sec_cache_warm()}. "
               "A live scan asks SEC for a fresh copy; other views reuse the saved copy.")

    st.markdown("#### 📊 Scan results")
    st.caption("**Top 10 picks** is the short list. **Core Quality** and **Tactical** split the names "
               "by quality. Use **Track record & proof** to see how the rules did over time, and "
               "**Investor methods** for famous investor checklists.")
    tab1, tab2, tab3, tab4, tab5, tab6, tab7, tab8, tab9, tab10, tab11 = st.tabs([
        "🏆 Top 10 picks",
        "💎 Core Quality",
        "⚡ Tactical",
        "🌍 International",
        "🏭 Top 10 by industry",
        "🧪 Top 3 per test",
        "🕒 Scan history",
        "🏅 Test leaders",
        "🏛️ Track record & proof",
        "📰 New filings",
        "📚 Investor methods",
    ])

    with tab8:
        render_test_leaders(df)

    with tab9:
        render_whole_record()

    with tab10:
        render_filings()

    with tab11:
        helper = _helper("investor_methods_ui")
        if helper is None:
            st.info(f"The investor methods page could not load "
                    f"(tools/investor_methods_ui.py: {_helper_reason('investor_methods_ui')}).")
        else:
            helper.render_investor_methods(df)

    with tab1:
        c_bz, c_div = st.columns([1, 2])
        with c_bz:
            render_buy_zone_metric(top10)
        with c_div:
            div_info = compute_portfolio_diversity(top10)
            st.metric("Portfolio Diversity", div_info["rating"], div_info["summary"])

        top10_display = top10[[
            "Ticker", "Composite Score", "Evidence Coverage %", "Price", "Safe Buy / Stop",
            "Refined safe buy", "Safe buy check", "Strict safe buy", "Strict check",
            "Status", "Action",
            "Forecaster", "Test Record", "Bucket", "Alloc ($)", "Weight %", "Sector Rank %",
            "Industry", "Company", "Rank"
        ]]
        st.dataframe(top10_display, width="stretch", hide_index=True, column_config=COMPACT_COL_CFG)
        _swipe_hint()
        st.caption("`Sector Rank %` is the percentile of the Composite Score inside the name's "
                   "own industry (8 or more names in this scan list; otherwise its sector). "
                   "It is an aid, not a core input of the 16-test score.")
        render_formula_screen(df)
        render_test_inspector(top10, "top10")

    with tab2:
        core_df = df[df["Bucket"] == "Core Quality"]
        render_buy_zone_metric(core_df)
        core_view = core_df[[
            "Ticker", "Composite Score", "Evidence Coverage %", "Price", "Safe Buy / Stop",
            "Refined safe buy", "Safe buy check", "Strict safe buy", "Strict check",
            "Status",
            "Forecaster", "Test Record", "Industry", "Company", "ROE %", "Altman Z", "Rank"
        ]]
        st.dataframe(core_view, width="stretch", hide_index=True, column_config=COMPACT_COL_CFG)
        _swipe_hint()
        render_test_inspector(core_df, "core")

    with tab3:
        tac_df = df[df["Bucket"] != "Core Quality"]
        render_buy_zone_metric(tac_df)
        tac_view = tac_df[[
            "Ticker", "Composite Score", "Evidence Coverage %", "Price", "Safe Buy / Stop",
            "Refined safe buy", "Safe buy check", "Strict safe buy", "Strict check",
            "Status",
            "Forecaster", "Test Record", "Industry", "Company", "3Y Vol %", "Gates", "Rank"
        ]]
        st.dataframe(tac_view, width="stretch", hide_index=True, column_config=COMPACT_COL_CFG)
        _swipe_hint()
        render_test_inspector(tac_df, "tactical")

    with tab4:
        intl_df = df[df["Is International"] == "Yes"] if "Is International" in df.columns else pd.DataFrame()
        render_buy_zone_metric(intl_df)
        if intl_df.empty:
            st.info("No international ADRs found in the current scan universe. Use the Check one stock box above to audit global ADR tickers like TSM, ASML, NVO, SAP, AZN.")
        else:
            intl_view = intl_df[[
                "Ticker", "Composite Score", "Evidence Coverage %", "Price", "Safe Buy / Stop",
                "Refined safe buy", "Safe buy check", "Strict safe buy", "Strict check",
                "Status",
                "Forecaster", "Test Record", "Country", "Industry", "Company", "ROE %", "Currency Note", "Rank"
            ]]
            st.dataframe(intl_view, width="stretch", hide_index=True, column_config=COMPACT_COL_CFG)
            _swipe_hint()
            render_test_inspector(intl_df, "intl")

    with tab5:
        ind_counts = df["Industry"].value_counts()
        industries_sorted = [i for i in ind_counts.index.tolist() if str(i).strip()]
        if not industries_sorted:
            st.info("This scan has no Industry values, so there is nothing to rank by industry.")
            industries_sorted = []
        view_mode = st.radio(
            "Industry View",
            ["All Industries Stacked (Top 10 Each)", "Single Industry (Top 10)"],
            horizontal=True,
            label_visibility="collapsed",
        )

        if view_mode == "Single Industry (Top 10)":
            ind_options = ([f"{ind} ({ind_counts[ind]})" for ind in industries_sorted]
                           or ["(no Industry data in this scan)"])
            sel_label = st.selectbox("Choose Industry", ind_options, label_visibility="collapsed")
            chosen_ind = sel_label.rsplit(" (", 1)[0]
            ind_sub = df[df["Industry"] == chosen_ind].sort_values(
                by=["Composite Score", "Inst Pts (/20)", "ROIC Spread %"],
                ascending=[False, False, False],
            ).head(10).copy()
            ind_sub.insert(0, "Ind #", range(1, len(ind_sub) + 1))
            render_buy_zone_metric(ind_sub)
            ind_view = ind_sub[[
                "Ind #", "Ticker", "Composite Score", "Price", "Safe Buy / Stop",
                "Refined safe buy", "Safe buy check", "Strict safe buy", "Strict check",
                "Status", "Test Record", "Bucket", "Company", "ROE %", "Rank"
            ]]
            st.dataframe(ind_view, width="stretch", hide_index=True, column_config=COMPACT_COL_CFG)
            _swipe_hint()
            render_test_inspector(ind_sub, "industry_single")
        else:
            render_buy_zone_metric(df)
            st.markdown("<div class='sg-hint'>Tap an industry to open its table. "
                        "Swipe each table sideways to see more columns.</div>",
                        unsafe_allow_html=True)
            for ind in industries_sorted:
                ind_sub = df[df["Industry"] == ind].sort_values(
                    by=["Composite Score", "Inst Pts (/20)", "ROIC Spread %"],
                    ascending=[False, False, False],
                ).head(10).copy()
                ind_sub.insert(0, "Ind #", range(1, len(ind_sub) + 1))
                with st.expander(f"🏭 {ind} — Top {len(ind_sub)}", expanded=False):
                    ind_view = ind_sub[[
                        "Ind #", "Ticker", "Composite Score", "Price", "Safe Buy / Stop",
                        "Refined safe buy", "Safe buy check", "Strict safe buy", "Strict check",
                        "Status", "Test Record", "Bucket", "Company"
                    ]]
                    st.dataframe(ind_view, width="stretch", hide_index=True, column_config=COMPACT_COL_CFG)
            render_test_inspector(df, "industry_all")

    with tab6:
        test_view_mode = st.radio(
            "Test View",
            ["All 16 Tests Stacked (Top 3 Passers Each)", "Single Test (Top 3 Passers)"],
            horizontal=True,
            label_visibility="collapsed",
        )

        TEST_COL_CFG = {
            "Test Rank": st.column_config.NumberColumn("#", width="small"),
            "Ticker": st.column_config.TextColumn("Sym", width="small"),
            "Price": st.column_config.NumberColumn("Price", format="$%.2f", width="small"),
            "Composite Score": st.column_config.NumberColumn("Score", format="%.0f", width="small"),
            "Test Rating": st.column_config.TextColumn("Result", width="small"),
            "Status": st.column_config.TextColumn("Status", width="medium"),
            "Test Record": st.column_config.TextColumn("Test Record", width="small"),
        }

        if test_view_mode == "Single Test (Top 3 Passers)":
            vq_label = "💵 Value + Quality (panel)"
            chosen_test = st.selectbox("Choose Test", TEST_NAMES + [vq_label],
                                       label_visibility="collapsed")
            if chosen_test == vq_label:
                top_passers = get_top_value_quality(df, top_n=3)
                render_buy_zone_metric(top_passers)
                if top_passers.empty:
                    st.info("No stock had 6 or more of the 7 value and quality checks in this scan.")
                else:
                    st.dataframe(top_passers[["Test Rank", "Ticker", "Price", "Composite Score",
                                              "Test Rating", "Status", "Test Record", "Industry",
                                              "Company", "Verdict"]],
                                 width="stretch", hide_index=True, column_config=TEST_COL_CFG)
                    _swipe_hint()
                top_passers = pd.DataFrame()
            else:
                top_passers = get_top_passers_for_test(df, chosen_test, top_n=3)
                render_buy_zone_metric(top_passers)
            if top_passers.empty and chosen_test != vq_label:
                st.info(f"No stocks passed '{chosen_test}' in this scan.")
            elif not top_passers.empty:
                t_view = top_passers[[
                    "Test Rank", "Ticker", "Price", "Composite Score",
                    "Test Rating", "Status", "Test Record", "Industry", "Company"
                ]]
                st.dataframe(t_view, width="stretch", hide_index=True, column_config=TEST_COL_CFG)
                _swipe_hint()
                render_test_inspector(top_passers, "test_single")
        else:
            render_buy_zone_metric(df)
            st.markdown("<div class='sg-hint'>Tap a test to open its table. "
                        "Swipe each table sideways to see more columns.</div>",
                        unsafe_allow_html=True)
            new_best = scan_value_quality_rank(df, top_n=10)
            rank_title = (f"🏅 Six-signal rank — best {len(new_best)}" if not new_best.empty
                          else "🏅 Six-signal rank")
            with st.expander(rank_title, expanded=False):
                if new_best.empty:
                    st.caption("Needs six numbers on at least five stocks: P/B, EV/EBIT, gross profit / "
                               "assets, Piotroski, accruals and Ohlson O.")
                else:
                    st.dataframe(new_best[["Rank", "Ticker", "Price", "Composite Score",
                                           "Method Score", "Status", "Industry", "Company"]],
                                 width="stretch", hide_index=True)
                    _fig = app_figures()
                    st.caption("Every stock is scored against the other stocks in today's scan, not "
                               "against a fixed cut-off. Six numbers go in: book/market, earnings "
                               "yield, gross profit/assets, the Piotroski F-score, accruals and "
                               "Ohlson O. This is a ranking of today's list, not the method frozen "
                               "for the record.")
                    if "Accruals %" not in df.columns or "F-Score (0-9)" not in df.columns:
                        gone = [c for c in ("Accruals %", "F-Score (0-9)") if c not in df.columns]
                        st.caption(f"This scan has no {' and '.join(gone)} column, so the 0-2 "
                                   "opinion band stands in where that number is needed. The rank "
                                   "is coarser than usual.")
                    st.caption("The frozen four-signal mix holds book/market, gross profit/assets, "
                               "accruals and Ohlson O. On "
                               f"{_fig_text(_fig, 'panel_rows')} company-years (delisted names "
                               "included) it beat the average member by "
                               f"about {_fig_text(_fig, 'four_signal_mean')} points a year, in "
                               f"{_fig.get('four_signal_mean_years', 'N/A')} years. That is the "
                               "mean of the yearly rows; all years together compound to "
                               f"{_fig_text(_fig, 'four_signal_big')} points. After six tests the "
                               f"correction makes p about {_fig_p(_fig, 'four_signal_p_adj6')}, "
                               "so it is a ranking aid, not a proven edge. See data/figures.json "
                               "for the exact numbers.")
            vq_top = get_top_value_quality(df, top_n=3)
            with st.expander(f"💵 Value + Quality — Top {len(vq_top)} Passers", expanded=False):
                if vq_top.empty:
                    st.caption("No stock had 6 or more of the 7 value and quality checks in this scan.")
                else:
                    vq_view = vq_top[["Test Rank", "Ticker", "Price", "Composite Score",
                                      "Test Rating", "Status", "Test Record", "Industry",
                                      "Company", "Verdict"]]
                    st.dataframe(vq_view, width="stretch", hide_index=True, column_config=TEST_COL_CFG)
            for t_name in TEST_NAMES:
                top_passers = get_top_passers_for_test(df, t_name, top_n=3)
                with st.expander(f"🧪 {t_name} — Top {len(top_passers)} Passers", expanded=False):
                    if top_passers.empty:
                        st.caption("No stocks passed this test in the current scan.")
                    else:
                        t_view = top_passers[[
                            "Test Rank", "Ticker", "Price", "Composite Score",
                            "Test Rating", "Status", "Test Record", "Industry", "Company"
                        ]]
                        st.dataframe(t_view, width="stretch", hide_index=True, column_config=TEST_COL_CFG)
            render_test_inspector(df, "test_all")

    with tab7:
        st.subheader("🕒 Scan history & accuracy scorecard")
        coverage = _helper("source_coverage")
        if coverage is not None:
            with st.expander("📚 What data this scan could read", expanded=False):
                st.dataframe(coverage.scan_fill(df), width="stretch", hide_index=True)
                _swipe_hint()
                st.caption("A blank field is a gap in the saved data, not a zero. Every saved "
                           "source and its fill rate is in reports/sources.md.")
        render_scan_changes()
        auto = st.session_state.get("auto_saved") or {}
        if auto:
            st.success(f"Scan saved automatically: {auto.get('names', 'the')} rows in "
                       f"{auto.get('log', 'scan_log.csv')}"
                       + (f", and the full run as {auto['file']}" if auto.get("file") else "")
                       + ". No button press was needed.")
            try:
                st.download_button("⬇️ Download this scan (CSV)",
                                   data=_download_csv(read_scan_log()),
                                   file_name=f"scan_log_{datetime.date.today().isoformat()}.csv",
                                   mime="text/csv")
            except OSError as exc:
                _swallow("scan_log_download", exc)
            st.caption("Streamlit Cloud clears the app's disk when the app reboots. Press the button "
                       "to keep the record on your computer. The full Excel workbook is under the "
                       "table at the foot of the page.")
        st.caption("Compare past scan buy/sell prices against current market data to verify valuation accuracy.")
        c_save, c_ref = st.columns([1, 1])
        with c_save:
            if st.button("💾 Save Current Scan Snapshot", key="save_snap_btn"):
                before = len(read_scan_log())
                log_scan(df)
                try:
                    archive = _helper("scan_archive")
                    if archive is not None:
                        saved = archive.save_scan(df, slot="manual")
                        st.caption(f"Full scan saved: {saved.name}")
                except Exception as exc:
                    st.warning(f"The full scan was not saved: {exc}")
                if len(read_scan_log()) > before:
                    st.success("Snapshot saved to scan_log.csv!")
                else:
                    st.info("Today's scan is already saved. The first scan of each day is kept.")
        raw_log = read_scan_log()
        had_log = not raw_log.empty
        s_log = raw_log
        if had_log:
            try:
                s_log = apply_quality_status(enrich_from_archive(raw_log))
            except Exception as exc:
                _swallow('historical_snapshot_guard', exc)
                st.warning("The historical snapshot guard failed, so buy counts are hidden.")
                s_log = raw_log.iloc[0:0]
        if not s_log.empty:
            today_snap = datetime.date.today()
            dates = sorted([d for d in s_log["Date"].dropna().unique()
                            if _days_since(d, today_snap) is not None], reverse=True)
            if not dates:
                st.info("No saved scan has a readable date.")
            else:
                sel_d = st.selectbox("Historical Scan Snapshot", dates, key="sel_hist_scan")
                snap_sub = s_log[s_log["Date"] == sel_d].copy()
                cur_px_map = dict(zip(df["Ticker"], df["Price"]))
                snap_sub = snap_sub[pd.to_numeric(snap_sub["Price"], errors="coerce") > 0].copy()
                snap_sub["Price Now"] = snap_sub["Ticker"].map(cur_px_map)  # blank if not in today's scan
                snap_sub["% Change"] = ((snap_sub["Price Now"] - snap_sub["Price"]) / snap_sub["Price"] * 100).round(1)
                days_old = _days_since(sel_d, today_snap)
                if days_old is None:
                    st.caption("The saved date of this scan cannot be read, so its age is unknown. Only stocks in "
                               "today's scan are counted, and nothing is compared with SPY here: use Live Track "
                               "Record for that. Under 30 days is too early to judge.")
                else:
                    st.caption(f"{days_old} days since this scan. Only stocks in today's scan are counted, and nothing is "
                               "compared with SPY here: use Live Track Record for that. Under 30 days is too early to judge.")
                bz_recs = snap_sub[snap_sub["Status"].astype(str).str.strip().str.upper().eq("IN BUY ZONE")
                                   & snap_sub["% Change"].notna()]
                w_rate = round((bz_recs["% Change"] > 0).mean() * 100, 1) if not bz_recs.empty else np.nan
                avg_g = round(bz_recs["% Change"].mean(), 1) if not bz_recs.empty else np.nan
                k1, k2, k3 = st.columns(3)
                k1.metric("Buy Zone Win Rate", "N/A" if pd.isna(w_rate) else f"{w_rate}%", f"{len(bz_recs)} evaluated")
                k2.metric("Avg Buy Return", "N/A" if pd.isna(avg_g) else f"{avg_g:+.1f}%")
                k3.metric("Stocks Tracked", f"{len(snap_sub)}")
                st.dataframe(snap_sub[["Ticker", "Status", "Price", "Price Now", "% Change", "Composite Score", "Bucket"]], width="stretch", hide_index=True)
                _swipe_hint()
                st.download_button("📥 Export Snapshot CSV", _download_csv(snap_sub), f"snapshot_{sel_d}.csv", "text/csv")
        elif not had_log:
            st.info("No snapshots saved yet. Click 'Save Current Scan Snapshot' above to record your first baseline.")
        st.caption("Every scan is kept in full under cache/scans, one file per run, with an index. "
                   "See reports/scans.md for the list. This is the data a later backtest reads.")

    st.caption(f"⚠️ {DISCLAIMER}")
    excel_data = to_excel_bytes(df, top10)
    st.download_button(
        label="📥 Download Full Excel Workbook (.xlsx)",
        data=excel_data,
        file_name=f"Stock_Genie_{datetime.date.today().isoformat()}.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    # A handled error must leave a trace. The page keeps going, and this list is
    # the only place a reader can see that something was not read. It is folded
    # away and hidden when nothing failed.
    if _SWALLOWED["count"]:
        with st.expander(f"⚠️ {_SWALLOWED['count']} handled error(s) this session",
                         expanded=False):
            st.caption("The page caught these and kept going. Each line names the place, how "
                       "many times it failed, and the error, so a blank value can be told "
                       "apart from a real one.")
            st.code("\n".join(_swallowed_lines()), language="text")


_anchor("sg-saved")
with st.tabs(["📂 Saved scans"])[0]:
    render_saved_scans()

