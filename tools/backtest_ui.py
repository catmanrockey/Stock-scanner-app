#!/usr/bin/env python3
"""The backtest lab: any mix, any universe, any years, any basket, any cost.

This is the UI half of tools/custom_backtest.py. The app loads it through the
usual helper path:

    helper = _helper("backtest_ui")
    helper.render_backtest_lab()

The page never hides a bad year. It shows every year the mix was tested, the
years it lost, the t and p, and the frozen mix beside it at the same settings,
so a new mix cannot look better than it is by using easier settings.
"""
from __future__ import annotations

import importlib.util
from pathlib import Path

import pandas as pd
import streamlit as st

MAX_SHOWN = 60


def _module(name: str):
    path = Path(__file__).resolve().parent / f"{name}.py"
    spec = importlib.util.spec_from_file_location(f"bt_{name}", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _cb():
    return _module("custom_backtest")


@st.cache_data(ttl=3600, show_spinner=False)
def _panel_bounds(universe: str) -> tuple[int, int, int, int]:
    """(first year, last year, rows, names) for one universe."""
    d = _cb().load_panel(universe)
    return int(d["year"].min()), int(d["year"].max()), int(len(d)), int(d["ticker"].nunique())


def _picks_from(edited: pd.DataFrame, names: list[str], default: bool) -> list[tuple[str, float, bool]]:
    picks = []
    if edited is None:
        return picks
    for _, row in edited.iterrows():
        name = str(row.get("Field", ""))
        weight = pd.to_numeric(pd.Series([row.get("Weight")]), errors="coerce").iloc[0]
        if name in names and pd.notna(weight) and float(weight) > 0:
            picks.append((name, float(weight), bool(row.get("Higher is better", True))))
    return picks


def _starter(names: list[str], cb) -> pd.DataFrame:
    rows = []
    for name, weight, higher in cb.FROZEN:
        if name in names:
            rows.append({"Field": name, "Weight": weight, "Higher is better": higher})
    return pd.DataFrame(rows)


def _metric_block(summary: dict, label: str) -> None:
    c1, c2, c3, c4 = st.columns(4)
    c1.metric(f"{label}: points a year", f"{summary['mean_spread']:+.1f}",
              f"{summary['beat']}/{summary['years']} years")
    c2.metric("All years together", f"{summary['compounded_spread']:+.1f} pts",
              "compounded, after cost")
    c3.metric("t and p", f"t {summary['t']:+.2f}", f"p {summary['p']:.3f}")
    c4.metric("Turnover", f"{summary['turnover']:.0f}%", f"{summary['trades']} trades")


def render_backtest_lab() -> None:
    cb = _cb()
    st.markdown("### My backtest")
    st.caption("Run any mix of the saved signals on the saved panel. Set the universe, the years, "
               "the basket size and the cost yourself. Every year is shown, including the ones "
               "the mix lost.")

    names = cb.signal_names()
    c1, c2, c3, c4, c5 = st.columns([1.2, 1, 1, 1, 1])
    universe = c1.selectbox("Universe", ["large", "mid"], key="bt_universe",
                            format_func=lambda u: "S&P 500 (large)" if u == "large" else "S&P 400 (mid)")
    first, last, _, _ = _panel_bounds(universe)
    start = c2.selectbox("First year", list(range(first, last + 1)), index=0, key="bt_start")
    end = c3.selectbox("Last year", list(range(first, last + 1)), index=last - first, key="bt_end")
    frac = c4.slider("Basket size", 5, 50, 20, step=5, key="bt_frac",
                     help="The share of names held each year. 20% is the standard top fifth.")
    cost = c5.number_input("Cost, basis points a side", 0.0, 100.0, 10.0, step=5.0,
                           key="bt_cost")
    if start > end:
        st.warning("The first year is after the last year. Swap them.")
        return

    st.markdown("#### Your signals")
    st.caption("Give a weight to each signal. Tick “Higher is better” when a bigger number is "
               "better. A weight of 2 counts twice as much as 1. A name needs every signal you "
               "pick, or it is left out.")
    edited = st.data_editor(
        _starter(names, cb), num_rows="dynamic", key="bt_picks",
        column_config={
            "Field": st.column_config.SelectboxColumn("Field", options=names, required=True,
                                                      width="medium"),
            "Weight": st.column_config.NumberColumn("Weight", min_value=0.0, max_value=5.0,
                                                    step=0.5, format="%.1f", width="small"),
            "Higher is better": st.column_config.CheckboxColumn("Higher is better"),
        })
    picks = _picks_from(edited, names, default=True)
    if not picks:
        st.info("Pick at least one signal with a weight above zero.")
        return

    got = cb.run(picks, universe=universe, frac=frac / 100.0, cost_bps=float(cost),
                 start=int(start), end=int(end))
    summary, data = got["summary"], got["data"]
    if not summary:
        st.info("No year had enough names to test. Widen the years or the basket.")
        return

    tried = cb.methods_tried() + 1
    st.caption(f"{data['rows']} saved rows over {data['names']} names, {data['from']}-{data['to']}. "
               f"Your mix has a score on {data['scored']} rows. Cost is {cost:.0f} basis points "
               f"a side, on the part of the basket that changed.")
    _metric_block(summary, "Your mix")
    st.caption(f"That is one more test on top of {tried - 1:,} already tried, so this p is not "
               "corrected for your search. Read it beside the frozen mix at the same settings, "
               "not on its own.")

    years = got["years"]
    if not years.empty:
        show = years.rename(columns={"year": "Year", "basket_pct": "Basket % (before cost)",
                                     "cost_pts": "Cost pts", "net_pct": "Basket % (after cost)",
                                     "member_pct": "Member %", "spread_pts": "Spread pts",
                                     "holdings": "Names held", "turnover_pct": "Turnover %",
                                     "beaten": "Beat member"})
        show["Beat member"] = show["Beat member"].map({True: "yes", False: "no"})
        st.dataframe(show.head(MAX_SHOWN), width="stretch", hide_index=True,
                     column_config={
                         "Basket % (before cost)": st.column_config.NumberColumn(format="%.2f"),
                         "Cost pts": st.column_config.NumberColumn(format="%.2f"),
                         "Basket % (after cost)": st.column_config.NumberColumn(format="%.2f"),
                         "Member %": st.column_config.NumberColumn(format="%.2f"),
                         "Spread pts": st.column_config.NumberColumn(format="%+.2f")})
        st.caption("Each row adds up: basket after cost minus member equals the spread. The rows "
                   "are single years, so they do not add up to the all-years figure, which "
                   "compounds them.")
        st.download_button("📥 Download these years (CSV)",
                           show.to_csv(index=False).encode("utf-8"),
                           "my_backtest.csv", "text/csv", key="bt_download")

    base = cb.frozen_baseline(universe, frac / 100.0, float(cost), int(start), int(end))
    st.markdown("#### The frozen four-signal mix, same settings")
    if base["summary"]:
        b = base["summary"]
        _metric_block(b, "Frozen mix")
        gap = summary["mean_spread"] - b["mean_spread"]
        st.caption(f"Your mix is {gap:+.1f} points a year against the frozen mix on the same "
                   "years, basket and cost. A gap that moves when you move one setting is not an "
                   "edge.")
    else:
        st.caption("The frozen mix had no usable year with these settings.")

    fill = data.get("fill", {})
    if fill:
        st.markdown("#### What the saved data could fill")
        rows = [{"Signal": k, "Rows with the number": f"{v:.0f}%"} for k, v in fill.items()]
        st.dataframe(pd.DataFrame(rows), width="stretch", hide_index=True)
        thin = [k for k, v in fill.items() if v < 50]
        if thin:
            st.warning("These signals are missing on more than half the rows, so few names can "
                       "be scored: " + ", ".join(thin) + ". Read the result with care.")
        st.caption("Fill rates come from the saved panel, so they are the same for every user. "
                   "See reports/sources.md for every saved source.")

    with st.expander("What each signal means"):
        st.dataframe(pd.DataFrame([{"Signal": k, "In one line": cb.SIGNAL_HELP.get(k, "")}
                                   for k in names]), width="stretch", hide_index=True)

    st.caption("The saved search of 2,062 methods and its correction are in "
               "reports/factor_lab.md. The frozen method, its failed checks and its yearly "
               "record are in reports/record.md. A mix that looks good here is one more trial, "
               "not proof.")
