#!/usr/bin/env python3
"""The Investor Methods tab: what famous investors look for, on today's scan.

Every screen comes from tools/investor_methods.py, the same module that writes
reports/investor_methods.md and runs its own hand-worked check. This file only
draws the results. It never fills a missing number.

The app loads it through the usual helper path:

    helper = _helper("investor_methods_ui")
    helper.render_investor_methods(df)
"""
from __future__ import annotations

import html as _html
import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st

MAX_SHOWN = 50


def _html_table(frame: pd.DataFrame, cards: bool = False) -> None:
    """Text table that wraps on a phone. cards=True stacks each row as a card."""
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
            try:
                if val is None or bool(pd.isna(val)):
                    val = "—"
            except (TypeError, ValueError):
                pass
            cell = _html.escape(str(val)).replace("\n", "<br>")
            parts.append(f"<td data-label='{_html.escape(c, quote=True)}'>{cell}</td>")
        parts.append("</tr>")
    parts.append("</tbody></table>")
    st.markdown("".join(parts), unsafe_allow_html=True)


def _im():
    path = Path(__file__).resolve().parent / "investor_methods.py"
    spec = importlib.util.spec_from_file_location("im_module", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _show(frame: pd.DataFrame, height: int | None = None) -> None:
    if frame is None or frame.empty:
        return
    show = frame.copy()
    for c in show.columns:
        if pd.api.types.is_float_dtype(show[c]):
            show[c] = show[c].round(2)
    kw = {"width": "stretch", "hide_index": True}
    if height:
        kw["height"] = height
    st.dataframe(show, **kw)
    if len(show.columns) >= 4:
        st.markdown("<div class='sg-hint'>Swipe the table sideways to see more columns.</div>",
                    unsafe_allow_html=True)


def render_investor_methods(df: pd.DataFrame) -> None:
    im = _im()
    st.markdown("### 📚 Investor methods — what famous investors look for")
    st.caption("The rules come from the investors' own letters, books and filings. "
               "Pick one method, read what passes in today's scan, then open the sections "
               "below for rules, price zones, position size and limits. A screen filters "
               "today's list; it does not show that a method makes money.")

    if df is None or df.empty:
        st.info("Run a scan first. The screens rank the names in today's scan.")
        return

    methods = im.METHODS
    labels = [m["name"] for m in methods]
    screens = sum(1 for item in methods
                  if item.get("func") and im.EVALUATORS.get(item.get("func")))
    k1, k2, k3 = st.columns(3)
    k1.metric("Methods", len(methods), help="Investor methods and rules on this tab.")
    k2.metric("Numeric screens", screens,
              help="Methods with a rule that can run on the saved numbers today.")
    k3.metric("Stocks in scan", len(df),
              help="Stocks available to the screens in today's saved scan.")
    pick = st.selectbox("Step 1 — Pick an investor or method", labels, key="im_method",
                        help="Choose one method to see its checklist and today's passing stocks.")
    m = methods[labels.index(pick)] if pick in labels else methods[0]

    st.markdown(f"**{m['who']}** — {m['what']}")
    st.caption(f"Status in this app: {m['status']} · Source: {m['source']}")
    if m.get("pass"):
        st.caption(f"**What 'pass' means here:** {m['pass']}")

    with st.expander("The rules and numbers", expanded=False):
        _html_table(pd.DataFrame([{"Rule": a, "Number or test": b, "Source": c}
                                  for a, b, c in m["rules"]]), cards=True)
        st.caption(f"**Buy zone:** {m['buy']}")
        st.caption(f"**Sell rule:** {m['sell']}")
        st.caption(f"**Data it needs:** {m['needs']}")

    func = im.EVALUATORS.get(m.get("func") or "")
    if func is None:
        st.info("This method has no numeric screen. It is judgment, not a threshold.")
    else:
        t = func(df)
        scored = int(t["Scored"].sum())
        passed = int(t["Pass"].sum())
        c1, c2 = st.columns(2)
        c1.metric("Stocks with data", scored,
                  help="Stocks that hold every number this rule needs.")
        c2.metric("Stocks that pass", passed,
                  help="Stocks that meet this rule using today's saved numbers.")
        if scored == 0:
            st.info("No stock in today's scan holds the numbers this screen needs. "
                    "The check stays blank rather than guess.")
        else:
            st.caption(f"{passed} of {scored} stocks with data pass. "
                       "Each row in the table is one stock.")
            drop = [c for c in ("Scored",) if c in t.columns]
            passing = t[t["Pass"]].drop(columns=drop)
            if passed == 0:
                st.info("No stock passes this screen today.")
            else:
                if passed > MAX_SHOWN:
                    st.caption(f"First {MAX_SHOWN} of {passed} stocks that pass.")
                _show(passing.head(MAX_SHOWN))
            with st.expander(f"All {scored} stocks with data", expanded=False):
                _show(t[t["Scored"]].drop(columns=drop))

    with st.expander("All methods at a glance", expanded=False):
        _show(im.summary(df))
        st.caption("A scored count of 0 means no name in the scan holds the numbers that "
                   "method needs. Pass counts are today's screen only.")

    with st.expander("Buy and sell price zones for one stock", expanded=False):
        tickers = [str(x) for x in df["Ticker"].dropna().tolist()] if "Ticker" in df.columns else []
        if not tickers:
            st.info("This scan has no tickers to pick.")
        else:
            pick_t = st.selectbox("Pick a stock", tickers, key="im_zone_ticker")
            z = im.zones(df, pick_t)
            if z.empty:
                st.info("That ticker is not in this scan.")
            else:
                _show(z)
                st.caption("A zone is a price worked out from this row's own numbers and "
                           "the method's rule. The basis column says which numbers were "
                           "used. A blank zone needs data the scan does not hold.")

    with st.expander("Position size and risk rules", expanded=False):
        c1, c2, c3, c4 = st.columns(4)
        acct = c1.number_input("Account ($)", min_value=1000.0, value=10000.0,
                               step=1000.0, key="im_acct")
        risk = c2.number_input("Risk per trade (%)", min_value=0.1, max_value=5.0,
                               value=1.0, step=0.1, key="im_risk")
        stop = c3.number_input("Stop below entry (%)", min_value=1.0, max_value=50.0,
                               value=7.5, step=0.5, key="im_stop")
        entry = c4.number_input("Entry price ($)", min_value=0.01, value=100.0,
                                step=1.0, key="im_entry")
        risk_dollars = acct * risk / 100.0
        per_share = entry * stop / 100.0
        shares = int(np.floor(risk_dollars / per_share)) if per_share > 0 else 0
        position = shares * entry
        pct = position / acct * 100.0 if acct > 0 else 0.0
        k1, k2, k3 = st.columns(3)
        k1.metric("Max shares", shares)
        k2.metric("Position ($)", f"${position:,.2f}")
        k3.metric("Share of account", f"{pct:.1f}%")
        st.caption("Shares = (account × risk %) / (entry × stop %). This is the standard "
                   "1% risk rule: with a 7.5% stop, 1% risk gives a position of about 13% "
                   "of the account.")
        st.caption("Caps from the methods: Cramer caps one stock or sector at 20% of the "
                   "account. IBD keeps one position at 10-15% and risks 1% or less per trade. "
                   "Greenblatt holds 20-30 equal positions, so each is 3.3-5%.")
        st.caption("Sell rules: O'Neil stops out at 7-8% below the buy price and takes most "
                   "profit at +20-25%. Greenblatt sells after one year. Cramer uses no "
                   "automatic stop and sells when the thesis breaks. On this repo's "
                   "2010-2025 panels, holding 12 months beat all 19 tested stop, target "
                   "and trim rules in all three size groups. If you use a stop, treat it as "
                   "a sizing limit, not a return rule.")
        st.markdown("**Kelly formula** (share of the account to bet, from a win rate and a payoff)")
        c5, c6 = st.columns(2)
        win = c5.number_input("Win rate (%)", min_value=1.0, max_value=99.0, value=50.0,
                              step=1.0, key="im_win")
        rr = c6.number_input("Average win / average loss", min_value=0.1, max_value=20.0,
                             value=1.5, step=0.1, key="im_rr")
        kelly = (win / 100.0) - (1.0 - win / 100.0) / rr if rr > 0 else np.nan
        k4, k5 = st.columns(2)
        k4.metric("Full Kelly", f"{kelly * 100:.1f}%" if np.isfinite(kelly) else "N/A")
        k5.metric("Half Kelly", f"{kelly * 50:.1f}%" if np.isfinite(kelly) else "N/A")
        st.caption("f = win rate - (1 - win rate) / payoff. Full Kelly is very sensitive to "
                   "a small error in the win rate, so half Kelly is the common choice. "
                   "A negative Kelly means the edge is negative: do not bet.")

    with st.expander("Lessons from history", expanded=False):
        _html_table(pd.DataFrame([{"Lesson": a, "Evidence": b, "Source": c}
                                  for a, b, c in im.LESSONS]), cards=True)
        st.caption("These are documented facts and test results. They do not change any "
                   "frozen score or buy zone. A screen is a filter, not a promise of returns. "
                   "Lagged holdings reports show where a manager was, not where the price is going.")

    with st.expander("What this app cannot check yet", expanded=False):
        _html_table(pd.DataFrame([{"Rule": a, "Needs": b, "Why it is not run": c}
                                  for a, b, c in im.NOT_IN_DATA]), cards=True)
        st.caption("These rules are not guessed. A method that needs them says so on its "
                   "card and its screen leaves that part out.")
