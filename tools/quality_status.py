#!/usr/bin/env python3
"""Quality, buy-zone and sell-action guards shared by the app and merge tools.

Keeping one copy stops a saved whole-market row from showing an action that the
app would recompute differently.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from scoring import _num

SCANS_DIR = Path(__file__).resolve().parent.parent / "cache" / "scans"

FINANCIAL_TICKERS = {
    "PGR", "SEIC", "ALL", "CB", "TRV", "CINF", "ACGL", "HIG", "WRB",
    "AFL", "MET", "PRU", "BLK", "TROW", "AMP", "RJF", "AJG", "MMC",
    "JPM", "BAC", "USB", "MTB", "FITB", "MKL", "BRK-B",
}


def _text(value) -> str:
    """A clean string for a saved cell; missing and NaN read as blank, not "nan"."""
    if value is None:
        return ""
    if isinstance(value, (float, np.floating)) and np.isnan(value):
        return ""
    s = str(value).strip()
    return "" if s.lower() in ("nan", "none", "<na>") else s


_ACTION_SEVERITY = {
    "Hold / Accumulate": 0, "Hold (Watch Valuation)": 1, "Hold (Watch Risk)": 2,
    "Trim / Overvalued": 3, "Review / Exit Risk": 4,
}


def _action_severity(action: str) -> int:
    if not action:
        return 0
    return _ACTION_SEVERITY.get(action, 2)


def _reason_action(reason: str) -> str:
    """Classify a saved Sell Reason as risk evidence, independent of Action."""
    low = _text(reason).lower()
    if not low:
        return ""
    if low.startswith("two or more red flags"):
        return "Review / Exit Risk"
    if low.startswith("one red flag"):
        return "Hold (Watch Risk)"
    if "trim" in low or "overvalued" in low or "trails 10y" in low:
        return "Trim / Overvalued"
    if low.startswith("moat intact"):
        return "Hold (Watch Valuation)"
    if low.startswith("strong economic spread"):
        return "Hold / Accumulate"
    # An unknown saved reason is treated as risk evidence, not as a clean buy.
    return "Hold (Watch Risk)"


_CANONICAL_REASON = {
    "Hold / Accumulate": "Strong economic spread with valuation cushion at or near institutional accumulation levels.",
    "Hold (Watch Valuation)": "Moat intact; accumulate only at or below Safe Buy Target.",
    "Hold (Watch Risk)": "Risk flag on file; hold and watch the risk.",
    "Trim / Overvalued": "Valuation is stretched; trim excess valuation premium into strength.",
    "Review / Exit Risk": "Two or more risk flags on file; review the position for exit risk.",
}


def _saved_evidence(action: str, reason: str) -> tuple[str, str]:
    """One effective saved action and a reason that matches it."""
    saved_act = _text(action)
    saved_why = _text(reason)
    reason_act = _reason_action(saved_why)
    if _action_severity(reason_act) > _action_severity(saved_act):
        return reason_act, saved_why
    if saved_act:
        if saved_act != "Hold / Accumulate" and (
                not reason_act or _action_severity(reason_act) < _action_severity(saved_act)):
            return saved_act, _CANONICAL_REASON.get(saved_act, f"Saved action: {saved_act}.")
        return saved_act, saved_why
    if reason_act:
        return reason_act, saved_why
    return "", ""


def _bool_cell(value) -> bool | None:
    """Read a saved boolean cell; blank or missing gives None."""
    if value is None:
        return None
    if isinstance(value, (bool, np.bool_)):
        return bool(value)
    if isinstance(value, (float, np.floating)) and np.isnan(value):
        return None
    s = _text(value).lower()
    if s in ("", "nan", "none", "<na>"):
        return None
    if s in ("true", "1", "yes"):
        return True
    if s in ("false", "0", "no"):
        return False
    return None


# Private _risk inputs that a saved scan needs to rebuild the sell rule. A CSV
# cannot hold the dict itself, so each input is saved as its own scalar column.
RISK_COLUMNS = {
    "debt_danger": "Risk: Debt Danger",
    "rf_pct": "Risk: RF %",
    "acc_flag": "Risk: Acc Flag",
    "roic_spread": "Risk: ROIC Spread %",
}

# The plausible range for the 10Y Treasury yield, in percent. The app and the
# saved-scan guard use the same bounds. A saved yield below 1.0% is not trusted:
# it is outside the modern range and could switch off the bond check, so it is
# treated as unknown and sell_discipline fails closed.
RF_MIN_PCT = 1.0
RF_MAX_PCT = 12.0
# Conservative floor for the FCF/EV bond-competition test. A saved yield below
# this floor cannot switch the rule off; the test uses the higher of the two.
# The floor sits above the recent 10Y range so a low saved yield cannot make a
# row look cleaner than the real Treasury yield.
RF_TRAIL_FLOOR_PCT = 4.5


def with_risk_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Copy a private _risk dict into scalar columns before a save."""
    if df is None or len(df) == 0 or "_risk" not in df.columns:
        return df
    out = df.copy()
    records = out.to_dict("records")
    for key, col in RISK_COLUMNS.items():
        old = out[col].tolist() if col in out.columns else [None] * len(out)
        values = []
        for rec, prev in zip(records, old):
            risk = rec.get("_risk")
            val = risk.get(key) if isinstance(risk, dict) else None
            if val is None or (isinstance(val, (float, np.floating)) and not np.isfinite(val)):
                val = prev
            values.append(val)
        out[col] = values
    return out


def _valid_rf(value) -> float:
    """A plausible 10Y Treasury yield in percent; anything else is unknown."""
    x = _num(value)
    return x if np.isfinite(x) and RF_MIN_PCT <= x <= RF_MAX_PCT else np.nan


def _pick_rf(*values) -> float:
    """The highest plausible saved 10Y yield; unknown when none is valid."""
    valid = [_valid_rf(v) for v in values]
    valid = [v for v in valid if np.isfinite(v)]
    return max(valid) if valid else np.nan


_ACC_CANON = {"red flag": "Red Flag", "watch": "Watch",
              "insufficient data": "Insufficient Data", "clean": "Clean"}
_ACC_RANK = {"Red Flag": 4, "Watch": 3, "Insufficient Data": 2, "Clean": 1}
# Bucket labels the scorer can produce (plus the guard's unscored Core label).
VALID_BUCKETS = {"Core Quality", "Tactical / Cyclical", "Core (quality not scored)"}


def _canonical_acc(value) -> str:
    """One of the four known labels; an unknown label fails closed as Red Flag."""
    s = _text(value).lower()
    if not s:
        return ""
    return _ACC_CANON.get(s, "Red Flag")


def _acc_rank(value) -> int:
    canon = _canonical_acc(value)
    return _ACC_RANK.get(canon, 1) if canon else 1


def _risk_from_row(rec: dict) -> dict:
    """Rebuild sell-discipline risk inputs, taking the stronger saved evidence.

    Saved `Risk:` columns and the visible scoring columns are both evidence. A
    clean saved flag cannot hide a risky visible column: leverage strain is the
    OR of every source, the accrual flag is the worst source, and the ROIC
    spread is the lowest source. A saved 10Y yield is used only in the
    plausible RF_MIN_PCT..RF_MAX_PCT range; otherwise it stays NaN so
    sell_discipline fails closed. Financial status comes from the ticker,
    sector and industry, never from a saved flag that could exempt an
    industrial from the tests. `leverage_known` is False when no source gives
    an interest-coverage or leverage number for the row.
    """
    raw = rec.get("_risk")
    risk = dict(raw) if isinstance(raw, dict) else {}
    acc_candidates = [risk.get("acc_flag"), rec.get(RISK_COLUMNS["acc_flag"]),
                      rec.get("Accounting")]
    acc_raw = max((_text(a) for a in acc_candidates),
                  key=lambda a: (_acc_rank(a), bool(a)), default="")
    risk["acc_flag"] = _canonical_acc(acc_raw)
    spread_candidates = [_num(risk.get("roic_spread")),
                         _num(rec.get(RISK_COLUMNS["roic_spread"])),
                         _num(rec.get("ROIC Spread %"))]
    spread_candidates = [x for x in spread_candidates if np.isfinite(x)]
    risk["roic_known"] = bool(spread_candidates)
    risk["roic_spread"] = min(spread_candidates) if spread_candidates else 0.0
    risk["rf_pct"] = _pick_rf(risk.get("rf_pct"), rec.get(RISK_COLUMNS["rf_pct"]))
    is_fin = is_financial_sector(
        str(rec.get("Ticker") or ""), str(rec.get("Sector") or ""),
        str(rec.get("Industry") or ""))
    risk["is_fin"] = bool(is_fin)
    saved_danger = _bool_cell(rec.get(RISK_COLUMNS["debt_danger"]))
    live_danger = _bool_cell(raw.get("debt_danger")) if isinstance(raw, dict) else None
    leverage_known = (live_danger is not None) or (saved_danger is not None)
    danger = (live_danger is True) or (saved_danger is True)
    int_cov = _num(rec.get("Interest Cov"))
    if np.isfinite(int_cov):
        leverage_known = True
        if int_cov < 3.0:
            danger = True
    if not is_fin:
        for col in ("Net Debt / EBITDA", "Net Debt/EBITDA", "Net Debt/EBITDA (x)"):
            nd = _num(rec.get(col))
            if np.isfinite(nd):
                leverage_known = True
                if nd > 3.5:
                    danger = True
                break
    risk["debt_danger"] = bool(danger)
    risk["leverage_known"] = bool(leverage_known)
    return risk


def _gate_tokens(value) -> list[str] | None:
    """Gate labels from a saved Gates cell; None when the cell is malformed or blank.

    Live rows write "PASS" when no gate fired, or a comma-separated list of
    gate labels. Empty segments or a standalone comma are not gate evidence.
    """
    text = _text(value)
    if not text:
        return None
    parts = [s.strip() for s in text.split(",")]
    if not parts or any(not p for p in parts):
        return None
    return [p for p in parts if p.upper() != "PASS"]


def _buy_risk_missing(rec: dict, risk: dict) -> bool:
    """True when a clean buy lacks the gate, accounting or FCF-yield evidence."""
    live = rec.get("_risk")
    has_gates = (_gate_tokens(rec.get("Gates")) is not None
                 or (isinstance(live, dict) and "gates" in live))
    if not has_gates:
        return True
    if not _text(risk.get("acc_flag")):
        return True
    if not risk.get("roic_known", True):
        return True
    if not np.isfinite(_num(rec.get("FCF/EV %"))):
        return True
    return False


def _has_text_series(frame: pd.DataFrame, col: str) -> pd.Series:
    if col not in frame.columns:
        return pd.Series(False, index=frame.index)
    v = frame[col].fillna("").astype(str).str.strip().str.lower()
    return ~v.isin(["", "nan", "none", "<na>"])


def is_financial_sector(ticker: str, sector: str, industry: str) -> bool:
    t = ticker.upper()
    if t in FINANCIAL_TICKERS:
        return True
    txt = f"{sector or ''} {industry or ''}".lower()
    return any(k in txt for k in [
        "financial", "insurance", "bank", "asset management", "wealth", "capital market",
    ])


def apply_quality_status(df: pd.DataFrame) -> pd.DataFrame:
    """Let quality open a Core Quality buy and let weak quality veto one.

    A buy-zone label needs every guard at once: Core Quality bucket, a live
    positive price, a known safe-buy or fair-value basis, a price at or below
    that basis, a quality score of at least 50 (65 to open one from another
    status), and a passing quality gate. Missing quality or a non-Core bucket
    never opens a buy-zone label. The sell action is recomputed from the final
    status so a downgraded row cannot still say "Hold / Accumulate".
    """
    if df is None or df.empty or "Status" not in df.columns:
        return df
    out = df.copy()
    # Strip Status once, so every gate sees the same spelling and spacing.
    out["Status"] = out["Status"].fillna("").astype(str).str.strip()
    if "Bucket" in out.columns:
        # An all-blank CSV column reads as float; keep Bucket as text so a
        # missing value fails closed instead of crashing the string assignment.
        out["Bucket"] = out["Bucket"].astype(object).where(out["Bucket"].notna(), "")
    status = out["Status"]
    buyish = status.str.lower().str.startswith("in buy zone")
    if "Quality Score" not in out.columns:
        # No quality evidence at all: keep the same path as an all-missing
        # Quality Score column, so an old buy label and its action are cleared.
        out["Quality Score"] = np.nan

    def _num_col(name: str) -> pd.Series:
        if name in out.columns:
            return pd.to_numeric(out[name], errors="coerce")
        return pd.Series(np.nan, index=out.index, dtype=float)

    q = pd.to_numeric(out["Quality Score"], errors="coerce")
    q = q.where(np.isfinite(q) & q.ge(0) & q.le(100))
    out["Quality Score"] = q
    price = _num_col("Price")
    fair = _num_col("Fair Value")
    safe = _num_col("Safe Buy / Stop")
    gate = (out["Quality Gate"].fillna("").astype(str).str.strip().str.upper()
            if "Quality Gate" in out.columns else pd.Series("", index=out.index))
    gate_ok = gate.eq("PASS")
    valid_price = price.notna() & np.isfinite(price) & price.gt(0)
    valid_fair = fair.notna() & np.isfinite(fair) & fair.gt(0)
    has_safe = bool(safe.notna().any())
    if has_safe:
        safe_ok = safe.notna() & np.isfinite(safe) & safe.gt(0)
        cheap_enough = safe_ok & valid_price & price.le(safe)
    else:
        safe_ok = pd.Series(True, index=out.index)
        cheap_enough = valid_fair & valid_price & price.le(fair)
    bucket = (out["Bucket"].fillna("").astype(str).str.strip()
              if "Bucket" in out.columns else pd.Series("", index=out.index))
    core_bucket = bucket.eq("Core Quality")
    strong = q.ge(65) & gate_ok & valid_price & cheap_enough & core_bucket
    weak = q.notna() & q.lt(50)
    no_q = q.isna()
    # "Wait (N% dip)" means the audit wants a lower price, so it is never reopened.
    open_slot = status.str.startswith(("Tactical", "Cheap, but", "Near ("))
    out.loc[open_slot & strong, "Status"] = "IN BUY ZONE"

    status = out["Status"].fillna("").astype(str).str.strip()
    buyish = status.str.lower().str.startswith("in buy zone")
    # Any buy-zone label that fails a guard is downgraded. This catches
    # "IN BUY ZONE (no 52W data)", "In Buy Zone (no dip)" and old saved rows too.
    out.loc[buyish & ~valid_price, "Status"] = "Wait (no live price)"
    bad_safe = buyish & valid_price & has_safe & ~safe_ok
    out.loc[bad_safe, "Status"] = "Wait (no safe buy)"
    above = buyish & valid_price & ~bad_safe & ~cheap_enough
    out.loc[above, "Status"] = "Wait (above safe buy)"
    still_cheap = buyish & valid_price & safe_ok & cheap_enough
    out.loc[still_cheap & weak, "Status"] = "Buy Zone (weak quality)"
    out.loc[still_cheap & no_q, "Status"] = "Buy Zone (quality not scored)"
    out.loc[still_cheap & q.ge(50) & ~gate_ok, "Status"] = "Wait (quality gate failed)"
    # A buy label is valid only when it is exactly "IN BUY ZONE". A legacy label
    # with a suffix says the buy rule was never met, so downgrade it.
    st_now = out["Status"].fillna("").astype(str)
    low_now = st_now.str.strip().str.lower()
    loose = low_now.str.startswith("in buy zone") & low_now.ne("in buy zone")
    for idx in st_now[loose].index:
        tail = st_now.at[idx].strip()[len("in buy zone"):].strip()
        if tail.startswith("(") and tail.endswith(")"):
            tail = tail[1:-1].strip()
        out.at[idx, "Status"] = f"Wait ({tail})" if tail else "Wait (buy rule not met)"
    # A row with no saved action/reason has no risk evidence. It cannot stay a
    # buy just because its columns look clean; fail closed, both through the
    # archive helper and on a direct call. A frame with no Action or Sell Reason
    # column at all has no saved evidence either.
    has_ev_cols = ("Action" in out.columns) or ("Sell Reason" in out.columns)
    miss_ev = pd.Series(not has_ev_cols, index=out.index)
    if "_risk_missing" in out.columns:
        miss_ev = out["_risk_missing"].fillna(False).astype(bool) | miss_ev
    if has_ev_cols:
        miss_ev = miss_ev | ((~_has_text_series(out, "Action"))
                             & (~_has_text_series(out, "Sell Reason")))
    st_now = out["Status"].fillna("").astype(str)
    buy_now = st_now.str.strip().str.lower().eq("in buy zone")
    out.loc[miss_ev & buy_now, "Status"] = "Wait (missing risk evidence)"
    if "_risk_missing" in out.columns:
        out = out.drop(columns=["_risk_missing"])
    # Normalise the exact buy status so every alert sees the same spelling.
    status = out["Status"].fillna("").astype(str)
    still = status.str.strip().str.lower().eq("in buy zone")
    out.loc[still, "Status"] = "IN BUY ZONE"
    # A buy label needs the bucket evidence: an absent or blank Bucket cell
    # cannot sit beside an IN BUY ZONE status. Valid other buckets stay.
    btxt = (out["Bucket"].fillna("").astype(str).str.strip()
            if "Bucket" in out.columns else pd.Series("", index=out.index))
    buy_exact = out["Status"].fillna("").astype(str).str.strip().str.upper().eq("IN BUY ZONE")
    blank_b = btxt.eq("")
    out.loc[buy_exact & blank_b, "Status"] = "Wait (missing bucket evidence)"
    bad_b = buy_exact & ~blank_b & ~btxt.isin(VALID_BUCKETS)
    out.loc[bad_b, "Status"] = "Wait (unknown bucket)"
    # A buy label needs the Core Quality bucket. A saved row in another valid
    # bucket (Tactical / Cyclical or Core with no quality score) is not a buy.
    non_core = buy_exact & ~blank_b & btxt.isin(VALID_BUCKETS) & btxt.ne("Core Quality")
    out.loc[non_core, "Status"] = "Wait (not Core Quality)"
    # A name with no quality score cannot be Core Quality. The label says so and
    # the alert test (Bucket == "Core Quality") can no longer match it.
    if "Bucket" in out.columns:
        core_uns = no_q & (out["Bucket"].astype(str) == "Core Quality")
        if core_uns.any():
            out.loc[core_uns, "Bucket"] = "Core (quality not scored)"
    # Preserve a saved rank, but never add a rank to a Low Data or non-corporation
    # row whose fields were cleared. A live scan has no rank yet, so fill it.
    ranked = (q.rank(pct=True) * 100).round(0)
    if "Quality Rank %" in out.columns:
        old_rank = pd.to_numeric(out["Quality Rank %"], errors="coerce")
        out["Quality Rank %"] = old_rank.where(old_rank.notna(), ranked)
    else:
        out["Quality Rank %"] = ranked
    kind_col = (out["Entity Type"].fillna("").astype(str).str.strip()
                if "Entity Type" in out.columns else pd.Series("", index=out.index))
    corp = kind_col.eq("Corporation") | kind_col.eq("")
    low_mask = (out["Status"].fillna("").astype(str).str.strip().str.lower()
                .str.startswith("low data"))
    cleared = low_mask | ~corp
    out.loc[cleared, "Quality Rank %"] = np.nan
    # A stale buy-zone label on a fund, partnership or other non-corporation is
    # never valid, even if the caller skipped the entity mask.
    non_buyish = (out["Status"].fillna("").astype(str).str.strip().str.lower()
                  .str.startswith("in buy zone"))
    out.loc[non_buyish & ~corp, "Status"] = "Not a corporation"
    # Keep the action in step with the final status, so a downgraded row cannot
    # still read "Hold / Accumulate". Rows from a saved scan do not keep the
    # private _risk dict, so rebuild the full risk input from saved columns.
    if "Action" in out.columns or "Sell Reason" in out.columns:
        actions, reasons, final_status = [], [], []
        for rec in out.to_dict("records"):
            entity_raw = rec.get("Entity Type")
            entity = ("" if entity_raw is None or
                      (isinstance(entity_raw, float) and np.isnan(entity_raw))
                      else str(entity_raw).strip())
            cur_status = str(rec.get("Status") or "")
            # Low Data and non-corporation rows never carry a buy or sell action.
            if cur_status.strip().lower().startswith("low data") or (entity and entity != "Corporation"):
                actions.append(np.nan)
                reasons.append(np.nan)
                final_status.append(cur_status)
                continue
            risk = _risk_from_row(rec)
            act, why = sell_discipline({**rec, "Status": cur_status, "_risk": risk})
            # A saved action or reason is evidence, not output to erase. Keep any
            # saved non-Hold/Accumulate action instead of upgrading it, and treat a
            # saved risk reason with a missing action as evidence too.
            # Use the stronger of saved Action and saved Sell Reason, and keep a
            # reason that matches the stronger action. A clean Action never hides
            # a risk reason, and a clean reason never sits beside a risk action.
            saved_eff, saved_eff_why = _saved_evidence(rec.get("Action"), rec.get("Sell Reason"))
            if saved_eff and saved_eff != "Hold / Accumulate":
                if _action_severity(act) < _action_severity(saved_eff):
                    act = saved_eff
                    why = saved_eff_why
            if (cur_status.strip().upper() == "IN BUY ZONE" and act == "Hold / Accumulate"
                    and not risk.get("leverage_known", True)):
                # Leverage cannot be checked and no saved flag proves it clear.
                act, why = ("Hold (Watch Risk)",
                            "One red flag only: leverage strain cannot be checked (interest coverage unavailable).")
            if (cur_status.strip().upper() == "IN BUY ZONE" and act == "Hold / Accumulate"
                    and _buy_risk_missing(rec, risk)):
                # A clean buy needs the gate, accounting and FCF yield evidence.
                act, why = ("Hold (Watch Risk)",
                            "One red flag only: risk evidence is incomplete (gates, accounting, ROIC spread or FCF yield unavailable).")
            # A risk watch, exit warning or trim label must not sit beside an
            # IN BUY ZONE label. Leave only a clear Hold / Accumulate in a buy zone.
            if cur_status.strip().upper() == "IN BUY ZONE" and act != "Hold / Accumulate":
                if act == "Review / Exit Risk":
                    cur_status = "Wait (exit risk)"
                elif act == "Trim / Overvalued":
                    cur_status = "Wait (overvalued)"
                elif act == "Hold (Watch Risk)":
                    cur_status = "Wait (risk watch)"
                else:
                    cur_status = "Wait (sell discipline)"
            actions.append(act)
            reasons.append(why)
            final_status.append(cur_status)
        out["Status"] = final_status
        if "Action" in out.columns:
            out["Action"] = actions
        if "Sell Reason" in out.columns:
            out["Sell Reason"] = reasons
    return out


def buy_alert_mask(frame: pd.DataFrame) -> pd.Series:
    """Rows a person should see as a buy alert: guarded IN BUY ZONE Core Quality.

    The row must also carry Action = Hold / Accumulate. A frame without an
    Action column returns all False (fail closed), so a raw scan frame cannot
    pass without saved or archived evidence.
    """
    if frame is None or len(frame) == 0:
        return pd.Series(False, index=[])
    if "Status" not in frame.columns or "Bucket" not in frame.columns:
        return pd.Series(False, index=frame.index)
    status = frame["Status"].fillna("").astype(str).str.strip().str.upper()
    bucket = frame["Bucket"].fillna("").astype(str).str.strip()
    mask = status.eq("IN BUY ZONE") & bucket.eq("Core Quality")
    if "Action" not in frame.columns:
        # A frame with no saved action has not passed an evidence check; fail closed.
        return pd.Series(False, index=frame.index)
    action = frame["Action"].fillna("").astype(str).str.strip()
    mask = mask & action.eq("Hold / Accumulate")
    return mask


def enrich_from_archive(frame: pd.DataFrame,
                        scans_dir: Path | str | None = None) -> pd.DataFrame:
    """Fill a log row's risk evidence from the complete saved scan of that day.

    cache/scan_log.csv keeps the scoring columns; the archived scans keep every
    column, including Action, Sell Reason, Gates, Accounting and the risk
    inputs. Rows the archive covers take the archive's evidence before the buy
    guard runs, so a risk-watch or exit-risk name cannot pass as a buy only
    because the projected log dropped those columns. Rows with no saved Action
    and no saved Sell Reason are marked _risk_missing even when an archive
    covers the date, so the guard fails closed. A missing archive folder, no
    matching file, or an unreadable/corrupt archive file raises RuntimeError
    instead of falling back to log-only rows.
    """
    if frame is None or len(frame) == 0 or "Date" not in frame.columns or "Ticker" not in frame.columns:
        return frame
    folder = Path(scans_dir) if scans_dir is not None else SCANS_DIR
    if not folder.is_dir():
        raise RuntimeError(f"archived scan folder is missing: {folder}")
    base = frame.copy()
    base["_guard_date"] = base["Date"].fillna("").astype(str).str[:10]
    base["_guard_ticker"] = (base["Ticker"].fillna("").astype(str).str.strip().str.upper()
                              .str.replace(".", "-", regex=False))
    needed = set(base["_guard_date"])
    files_by_date: dict[str, list[Path]] = {}
    for path in sorted(folder.glob("*.csv*")):
        day = path.name[:10]
        if day in needed:
            files_by_date.setdefault(day, []).append(path)
    if not files_by_date:
        raise RuntimeError(f"no archived scans matched the dates in {folder}")
    pieces: list[pd.DataFrame] = []
    for day, paths in sorted(files_by_date.items()):
        day_frames = []
        for p in paths:
            try:
                # "NA" is a real Nasdaq ticker; only an empty cell is missing.
                d = pd.read_csv(p, keep_default_na=False, na_values=[""])
            except Exception as exc:
                raise RuntimeError(f"cannot read archived scan {p.name}: {type(exc).__name__}") from exc
            if "Ticker" not in d.columns:
                raise RuntimeError(f"archived scan {p.name} has no Ticker column")
            d["_guard_date"] = day
            d["_guard_ticker"] = (d["Ticker"].fillna("").astype(str).str.strip().str.upper()
                                    .str.replace(".", "-", regex=False))
            if "saved_utc" in d.columns:
                d["saved_utc"] = d["saved_utc"].astype(str)
            day_frames.append(d)
        if not day_frames:
            continue
        arch = pd.concat(day_frames, ignore_index=True, sort=False)
        if "saved_utc" in arch.columns:
            arch = arch.sort_values("saved_utc", kind="mergesort")
        arch = arch.drop_duplicates(["_guard_date", "_guard_ticker"], keep="last")
        pieces.append(arch)
    if not pieces:
        raise RuntimeError(f"no readable archived scans matched the dates in {folder}")
    archive = pd.concat(pieces, ignore_index=True, sort=False)
    archive["_archive_covered"] = True
    archive_cols = [c for c in archive.columns if c not in ("_guard_date", "_guard_ticker")]
    merged = base.merge(archive[["_guard_date", "_guard_ticker"] + archive_cols],
                        on=["_guard_date", "_guard_ticker"], how="left",
                        suffixes=("", "__archive"))
    covered = (merged["_archive_covered"].fillna(False).astype(bool)
               if "_archive_covered" in merged.columns else pd.Series(False, index=merged.index))
    for col in archive_cols:
        if col == "_archive_covered":
            continue
        ac = f"{col}__archive"
        if ac not in merged.columns:
            continue
        if col in base.columns:
            # A covered row takes the archive cell even when it is blank: the
            # complete saved scan is the evidence, not the projected log row.
            merged[col] = merged[ac].where(covered, merged[col])
        else:
            merged[col] = merged[ac]
    # A covered row whose archive file has no required column at all cannot
    # borrow that field from the projected log row; it fails closed in the guard.
    required = ("Action", "Sell Reason", "Status", "Bucket", "Quality Score",
                "Quality Gate", "Gates", "Accounting", "Interest Cov",
                "FCF/EV %", "EV / EBIT", "ROIC Spread %", "Price",
                "Safe Buy / Stop", "Fair Value")
    for col in required:
        if col not in archive.columns and col in merged.columns:
            merged.loc[covered, col] = np.nan
    # A row with no saved action and no saved sell reason has no risk evidence,
    # even when an archived scan covers its date. Fail closed on it.
    merged["_risk_missing"] = ((~_has_text_series(merged, "Action"))
                               & (~_has_text_series(merged, "Sell Reason")))
    merged = merged.drop(columns=[c for c in merged.columns if c.endswith("__archive")]
                         + ["_guard_date", "_guard_ticker", "_archive_covered"], errors="ignore")
    return merged


def guarded_buy_alerts(frame: pd.DataFrame) -> pd.DataFrame:
    """The rows a buy alert may use, after applying the shared quality guard."""
    if frame is None:
        return pd.DataFrame()
    if len(frame) == 0:
        return pd.DataFrame(columns=getattr(frame, "columns", []))
    if "Date" in frame.columns and "Ticker" in frame.columns:
        prepared = enrich_from_archive(frame)
    else:
        # No archive join is possible without Date/Ticker. Still require saved
        # action/reason evidence; otherwise mark the row missing and fail closed.
        prepared = frame.copy()
        prepared["_risk_missing"] = ((~_has_text_series(prepared, "Action"))
                                     & (~_has_text_series(prepared, "Sell Reason")))
    out = apply_quality_status(prepared)
    if out is None or len(out) == 0:
        return pd.DataFrame(columns=getattr(frame, "columns", []))
    return out[buy_alert_mask(out)].copy()


def sell_discipline(row: dict) -> tuple[str, str]:
    """Sell / trim / hold rule. One rule for the audit and the re-price pass."""
    risk = row.get("_risk") if isinstance(row.get("_risk"), dict) else {}
    price = _num(row.get("Price"), 0.0)
    fair = _num(row.get("Fair Value"))
    upside = ((fair - price) / price * 100.0) if (np.isfinite(fair) and price > 0) else np.nan
    # Gate names come from the row ("Gates": "BENEISH>-1.78, DEBT>60% OF ASSETS").
    # risk["gates"] is sometimes a bool, so it is only a fallback.
    gate_list = [g.strip() for g in _text(row.get("Gates", "")).split(",")
                 if g.strip() and g.strip().upper() != "PASS"]
    if not gate_list:
        raw_gates = risk.get("gates")
        if isinstance(raw_gates, (list, tuple, set)):
            gate_list = [str(g) for g in raw_gates]
        elif raw_gates:
            gate_list = ["risk gate"]
    # The Beneish M-score flags about 17 in 100 honest companies on its own, so
    # on its own it is a warning, not an exit. A second gate or a red flag still is.
    hard_gates = [g for g in gate_list if not g.upper().startswith("BENEISH")]
    debt_danger = bool(risk.get("debt_danger"))
    acc_flag = _text(risk.get("acc_flag", ""))
    roic_spread = _num(risk.get("roic_spread"), 0.0)
    rf_pct = _valid_rf(risk.get("rf_pct"))
    is_fin = bool(risk.get("is_fin"))
    fcf_ev_yield = _num(row.get("FCF/EV %"))
    ev_ebit = _num(row.get("EV / EBIT"))
    status = str(row.get("Status", ""))
    flags = []
    if hard_gates:
        # One flag a gate, so two independent gates read as two red flags and not
        # as one combined warning that the exit rule cannot count.
        for g in hard_gates:
            flags.append(f"risk gate: {g}")
    elif gate_list:
        flags.append("Beneish M-score")
    if roic_spread < 0:
        flags.append(f"negative ROIC spread ({roic_spread:.1f}%)")
    acc_low = acc_flag.lower()
    if acc_low == "red flag" or (acc_flag and acc_low not in ("clean", "watch", "insufficient data")):
        flags.append("accruals red flag")
    if debt_danger:
        flags.append("leverage strain")
    # One flag is common and is often a single-year artefact, so it is watched.
    # Two independent flags is the exit signal.
    if len(flags) >= 2:
        return ("Review / Exit Risk", "Two or more red flags: " + "; ".join(flags) + ".")
    if flags:
        return ("Hold (Watch Risk)", "One red flag only: " + flags[0] + ".")
    rf_test = max(rf_pct, RF_TRAIL_FLOOR_PCT) if np.isfinite(rf_pct) else RF_TRAIL_FLOOR_PCT
    fcf_known = np.isfinite(fcf_ev_yield)
    low_yield = (not is_fin and fcf_known and fcf_ev_yield < rf_test - 1.5)
    if low_yield and not np.isfinite(ev_ebit):
        # A low FCF yield plus an unknown EV/EBIT leaves the bond test unverifiable.
        return ("Hold (Watch Risk)",
                "One red flag only: EV/EBIT is unavailable, so the FCF/EV bond-competition rule cannot be checked.")
    trail_candidate = (not is_fin and fcf_known
                       and np.isfinite(ev_ebit) and ev_ebit > 26.0)
    if trail_candidate and not np.isfinite(rf_pct):
        # An unknown 10Y yield cannot prove the bond-competition rule is clear.
        return ("Hold (Watch Risk)",
                "One red flag only: FCF/EV yield cannot be compared with the 10Y Treasury yield (yield unavailable).")
    fcf_trails = trail_candidate and np.isfinite(rf_pct) and fcf_ev_yield < rf_test - 1.5
    rich = np.isfinite(upside) and upside <= -20.0
    if rich or fcf_trails:
        if rich and fcf_trails:
            return ("Trim / Overvalued",
                    "Price sits >20% above fair value and FCF/EV yield trails 10Y Treasury yields — trim euphoria.")
        if fcf_trails:
            return ("Trim / Overvalued",
                    "FCF/EV yield trails 10Y Treasury yields on a stretched EV/EBIT — watch bond competition.")
        return ("Trim / Overvalued",
                "Price sits >20% above fair value — trim excess valuation premium into strength.")
    if status.strip().upper() == "IN BUY ZONE":
        return ("Hold / Accumulate",
                "Strong economic spread with valuation cushion at or near institutional accumulation levels.")
    return "Hold (Watch Valuation)", "Moat intact; accumulate only at or below Safe Buy Target."
