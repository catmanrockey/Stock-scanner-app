#!/usr/bin/env python3
"""Current-scan gate impact and delisted/CIK coverage audit.

Research only. Reads saved files and writes only the report below.
Does not modify the scan, panels, frozen code or any other report.

Run:
    .venv/bin/python scratch/buyzone_snapshot_gates.py
"""
from __future__ import annotations

import glob
import os
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
SCAN = ROOT / "data" / "whole_market_scan.csv.gz"
REPORT = ROOT / "reports" / "buyzone_research" / "snapshot_gate_impact.md"


def md_table(headers: list[str], rows: list[list[object]]) -> str:
    out = ["| " + " | ".join(headers) + " |",
           "|" + "|".join(["---"] * len(headers)) + "|"]
    for row in rows:
        out.append("| " + " | ".join(str(x) for x in row) + " |")
    return "\n".join(out)


def pct(part: int, total: int, digits: int = 1) -> str:
    return "n/a" if total == 0 else f"{part / total * 100:.{digits}f}%"


def numeric(df: pd.DataFrame, col: str) -> pd.Series:
    return pd.to_numeric(df[col], errors="coerce")


def gt(df: pd.DataFrame, col: str, threshold: float) -> tuple[pd.Series, pd.Series]:
    v = numeric(df, col)
    return v > threshold, v.isna()


def lt(df: pd.DataFrame, col: str, threshold: float) -> tuple[pd.Series, pd.Series]:
    v = numeric(df, col)
    return v < threshold, v.isna()


def main() -> None:
    scan = pd.read_csv(SCAN, low_memory=False)
    buy = scan[scan["Status"].eq("IN BUY ZONE")].copy()
    safe = scan[scan["Safe Buy / Stop"].notna()].copy()
    sectors = pd.read_csv(ROOT / "data" / "sectors.csv")

    # ---------------- Part 1: gate definitions ----------------
    bf = scan["Beneish Flag"].fillna("")
    af = scan["Risk: Acc Flag"].fillna("")
    price_ratio = numeric(scan, "Price") / numeric(scan, "200-DMA")
    gates: dict[str, tuple[pd.Series, pd.Series]] = {
        "Altman Z < 1.8": lt(scan, "Altman Z", 1.8),
        "Altman Z < 3.0 (sensitivity)": lt(scan, "Altman Z", 3.0),
        "Beneish M-Score > -1.78": gt(scan, "Beneish M-Score", -1.78),
        "Beneish Flag Red Flag": (bf.eq("Red Flag"), scan["Beneish Flag"].isna()),
        "Beneish Flag Watch or Red Flag": (bf.isin(["Watch", "Red Flag"]), scan["Beneish Flag"].isna()),
        "Interest Cov < 3": lt(scan, "Interest Cov", 3),
        "Current Ratio < 1": lt(scan, "Current Ratio", 1),
        "Debt / Equity > 2": gt(scan, "Debt / Equity", 2),
        "Debt / Equity > 5": gt(scan, "Debt / Equity", 5),
        "Debt / Equity > 10": gt(scan, "Debt / Equity", 10),
        "Risk: Debt Danger true": (
            scan["Risk: Debt Danger"].astype(str).str.lower().eq("true"),
            pd.Series(False, index=scan.index),
        ),
        "Risk: Acc Flag Red Flag": (af.eq("Red Flag"), af.eq("Insufficient Data")),
        "Risk: Acc Flag Watch": (af.eq("Watch"), af.eq("Insufficient Data")),
        "Risk: Acc Flag Red or Watch": (af.isin(["Red Flag", "Watch"]), af.eq("Insufficient Data")),
        "ROIC Spread % < 0": lt(scan, "ROIC Spread %", 0),
        "FCF/EV % < 0": lt(scan, "FCF/EV %", 0),
        "SEC SBC % > 20": gt(scan, "SEC SBC %", 20),
        "SEC SBC % > 10 (sensitivity)": gt(scan, "SEC SBC %", 10),
        "12-1M Mom % < -20": lt(scan, "12-1M Mom %", -20),
        "Price < 70% of 200-DMA": (price_ratio < 0.70, price_ratio.isna()),
    }

    gate_rows = []
    for name, (fail, missing) in gates.items():
        tickers = buy.loc[fail[buy.index], "Ticker"].astype(str).tolist()
        tickers = ", ".join(tickers) if tickers else "—"
        gate_rows.append([
            name,
            int(fail[buy.index].sum()),
            int(missing[buy.index].sum()),
            tickers,
            int(fail[safe.index].sum()),
            int(missing[safe.index].sum()),
        ])
    gate_table = md_table(
        ["Gate", "Buy fails", "Buy missing", "Buy-zone tickers hit", "Safe-buy fails", "Safe-buy missing"],
        gate_rows,
    )

    # Distributions for narrative.
    sbc_buy = numeric(buy, "SEC SBC %").dropna()
    sbc_safe = numeric(safe, "SEC SBC %").dropna()
    sbc_all = numeric(scan, "SEC SBC %").dropna()
    sbc_rows = []
    for label, s in (("All scan rows", sbc_all), ("Safe-buy rows", sbc_safe), ("IN BUY ZONE", sbc_buy)):
        sbc_rows.append([
            label, len(s), f"{s.min():.2f}", f"{s.median():.2f}",
            f"{s.quantile(0.75):.2f}", f"{s.quantile(0.90):.2f}", f"{s.max():.2f}",
        ])
    sbc_table = md_table(
        ["Group", "n non-null", "Min", "Median", "P75", "P90", "Max"],
        sbc_rows,
    )

    # ---------------- Part 1: financial-sector detail ----------------
    fin = buy[buy["Sector"].eq("Financial Services")].copy()
    fin = fin.sort_values("Ticker")
    fin_rows = []
    for _, r in fin.iterrows():
        fin_rows.append([
            r["Ticker"],
            "—" if pd.isna(r["Altman Z"]) else f"{r['Altman Z']:.2f}",
            "—" if pd.isna(r["Interest Cov"]) else f"{r['Interest Cov']:.1f}",
            f"{r['Current Ratio']:.2f}" if pd.notna(r["Current Ratio"]) else "—",
            f"{r['Debt / Equity']:.2f}" if pd.notna(r["Debt / Equity"]) else "—",
            "—" if pd.isna(r["Beneish Flag"]) else str(r["Beneish Flag"]),
            "—" if pd.isna(r["SEC SBC %"]) else f"{r['SEC SBC %']:.1f}",
            "—" if pd.isna(r["12-1M Mom %"]) else f"{r['12-1M Mom %']:.1f}",
            "—" if pd.isna(r["FCF/EV %"]) else f"{r['FCF/EV %']:.2f}",
            "—" if pd.isna(r["ROIC Spread %"]) else f"{r['ROIC Spread %']:.1f}",
            str(r["Risk: Debt Danger"]),
        ])
    fin_table = md_table(
        ["Ticker", "Altman Z", "Interest Cov", "Current Ratio", "Debt / Equity",
         "Beneish Flag", "SBC %", "12-1M Mom %", "FCF/EV %", "ROIC Spread %", "Debt Danger"],
        fin_rows,
    )

    # Sector file coverage.
    sec_match_buy = buy["Ticker"].isin(sectors["ticker"]).sum()
    sec_fin_buy = 0
    matched_buy = buy.merge(sectors, left_on="Ticker", right_on="ticker", how="inner")
    if not matched_buy.empty:
        sec_fin_buy = int(matched_buy["sector"].astype(str).str.contains("Financial", case=False, na=False).sum())
    matched_safe = safe.merge(sectors, left_on="Ticker", right_on="ticker", how="inner")
    sec_fin_safe = int(matched_safe["sector"].astype(str).str.contains("Financial", case=False, na=False).sum())

    # ---------------- Part 1: combined gates ----------------
    core_names = [
        "Altman Z < 1.8", "Interest Cov < 3", "Current Ratio < 1",
        "FCF/EV % < 0", "12-1M Mom % < -20", "Beneish Flag Red Flag",
    ]
    core_fail = pd.concat([gates[n][0] for n in core_names], axis=1).any(axis=1)
    core_miss = pd.concat([gates[n][1] for n in core_names], axis=1).any(axis=1)
    core_buy_fail = buy.loc[core_fail[buy.index], "Ticker"].astype(str).tolist()
    core_buy_pass_observed = buy.loc[~core_fail[buy.index], "Ticker"].astype(str).tolist()
    core_buy_strict_pass = buy.loc[~core_fail[buy.index] & ~core_miss[buy.index], "Ticker"].astype(str).tolist()
    core_buy_missing = buy.loc[core_miss[buy.index], "Ticker"].astype(str).tolist()

    broad_names = core_names + [
        "Debt / Equity > 2", "Risk: Debt Danger true", "ROIC Spread % < 0",
        "SEC SBC % > 20", "Price < 70% of 200-DMA",
    ]
    broad_fail = pd.concat([gates[n][0] for n in broad_names], axis=1).any(axis=1)
    broad_miss = pd.concat([gates[n][1] for n in broad_names], axis=1).any(axis=1)
    broad_buy_fail = buy.loc[broad_fail[buy.index], "Ticker"].astype(str).tolist()
    broad_buy_pass = buy.loc[~broad_fail[buy.index], "Ticker"].astype(str).tolist()
    broad_buy_strict_pass = buy.loc[~broad_fail[buy.index] & ~broad_miss[buy.index], "Ticker"].astype(str).tolist()

    combined_rows = [
        ["Core 6: Altman<1.8, Interest Cov<3, Current Ratio<1, FCF/EV<0, Mom<-20, Beneish Red Flag",
         "Observed: " + str(int(core_fail[buy.index].sum())) + "/24 fail; " + str(int((~core_fail[buy.index]).sum())) + "/24 pass observed",
         "Strict all present and pass: " + str(len(core_buy_strict_pass)) + "/24 (" + ", ".join(core_buy_strict_pass) + ")",
         f"Observed fail {int(core_fail[safe.index].sum())}/337; strict pass {int((~core_fail[safe.index] & ~core_miss[safe.index]).sum())}/337",
         f"Any missing core field: {int(core_miss[buy.index].sum())}/24 buy; {int(core_miss[safe.index].sum())}/337 safe"],
        ["Broader observed: Core 6 + D/E>2, Debt Danger, ROIC<0, SBC>20, Price<70% of 200-DMA",
         "Observed: " + str(int(broad_fail[buy.index].sum())) + "/24 fail; " + str(int((~broad_fail[buy.index]).sum())) + "/24 pass observed",
         "Strict all present and pass: " + str(len(broad_buy_strict_pass)) + "/24 (" + (", ".join(broad_buy_strict_pass) or "none") + ")",
         f"Observed fail {int(broad_fail[safe.index].sum())}/337",
         f"Any missing field: {int(broad_miss[buy.index].sum())}/24 buy; {int(broad_miss[safe.index].sum())}/337 safe"],
    ]
    combined_table = md_table(
        ["Combined gate", "Buy-zone observed", "Buy-zone strict (missing = fail)", "Safe-buy result", "Missingness"],
        combined_rows,
    )

    # ---------------- Part 2: coverage ----------------
    price_tickers: set[str] = set()
    for path in glob.glob(str(ROOT / "cache" / "daily_*.csv")) + glob.glob(str(ROOT / "cache" / "tiingo2_*.csv")):
        base = os.path.basename(path)
        price_tickers.add(re.sub(r"^(daily|tiingo2)_", "", base)[:-4])

    fact_ciks: set[str] = set()
    for path in glob.glob(str(ROOT / "cache" / "facts_*.json")):
        base = os.path.basename(path)[len("facts_"):-len(".json")]
        if base.isdigit():
            fact_ciks.add(str(int(base)))

    membership_files = [
        "sp500_membership.csv",
        "sp500_membership_since2019.csv",
        "data/sp500_membership_before_snapshot.csv",
        "data/sp400_membership.csv",
        "data/sp600_membership.csv",
        "data/sp600_membership_pit.csv",
    ]
    membership_data = {rel: pd.read_csv(ROOT / rel) for rel in membership_files}
    cik_map: dict[str, str] = {}
    for m in membership_data.values():
        for ticker, cik in zip(m["ticker"].astype(str), m["cik"]):
            try:
                ci = str(int(float(cik)))
            except Exception:
                continue
            cik_map.setdefault(ticker, ci)
    membership_rows = []
    membership_stats: dict[str, dict[str, int]] = {}
    for rel in membership_files:
        m = membership_data[rel]
        end = pd.to_datetime(m["end_date"], errors="coerce")
        start = pd.to_datetime(m["start_date"], errors="coerce")
        overlap = ((start.isna()) | (start <= pd.Timestamp("2025-12-31"))) & (
            (end.isna()) | (end >= pd.Timestamp("2010-01-01"))
        )
        sub = m[overlap].drop_duplicates("ticker")
        ended_all = m[end < pd.Timestamp("9999-01-01")]
        ended_overlap = sub[pd.to_datetime(sub["end_date"], errors="coerce") < pd.Timestamp("9999-01-01")]
        ended_t = set(map(str, ended_overlap["ticker"]))
        ended_price = len(ended_t & price_tickers)
        ended_cik = len({t for t in ended_t if t in cik_map})
        ended_facts = len({t for t in ended_t if cik_map.get(t) in fact_ciks})
        membership_stats[rel] = {
            "ended_tickers": len(ended_t),
            "price": ended_price,
            "cik": ended_cik,
            "facts": ended_facts,
        }
        membership_rows.append([
            rel,
            len(m),
            m["ticker"].nunique(),
            len(ended_all),
            sub["ticker"].nunique(),
            len(ended_t),
            f"{ended_price} ({pct(ended_price, len(ended_t))})",
            f"{ended_cik} ({pct(ended_cik, len(ended_t))})",
            f"{ended_facts} ({pct(ended_facts, len(ended_t))})",
        ])
    membership_table = md_table(
        ["Membership file", "Rows", "Unique tickers", "Ended rows", "Overlap 2010-25 tickers",
         "Ended tickers in overlap", "Ended with price", "Ended with CIK", "Ended with cached SEC facts"],
        membership_rows,
    )

    chg = pd.read_csv(ROOT / "data" / "membership_changes.csv", parse_dates=["date"])
    removal_sets = [
        ("All removals (any date)", chg[chg["action"].eq("remove")]),
        ("Removals 2010-2025", chg[chg["action"].eq("remove") & chg["date"].ge("2010-01-01")]),
        ("S&P 500 removals 2010-2025", chg[chg["action"].eq("remove") & chg["date"].ge("2010-01-01") & chg["index"].eq("S&P 500")]),
        ("S&P 400 removals 2010-2025", chg[chg["action"].eq("remove") & chg["date"].ge("2010-01-01") & chg["index"].eq("S&P 400")]),
        ("S&P 600 removals 2010-2025", chg[chg["action"].eq("remove") & chg["date"].ge("2010-01-01") & chg["index"].eq("S&P 600")]),
    ]
    removal_rows = []
    for label, sub in removal_sets:
        tickers = set(sub["ticker"].dropna().astype(str))
        wp = len(tickers & price_tickers)
        wf = len({t for t in tickers if cik_map.get(t) in fact_ciks})
        wc = len({t for t in tickers if t in cik_map})
        removal_rows.append([
            label,
            len(sub),
            len(tickers),
            f"{wp} ({pct(wp, len(tickers))})",
            f"{len(tickers) - wp}",
            f"{wf} ({pct(wf, len(tickers))})",
            f"{len(tickers) - wf}",
            f"{wc} ({pct(wc, len(tickers))})",
        ])
    removal_table = md_table(
        ["Removal set", "Removal events", "Unique removed tickers", "Has saved price",
         "Price missing", "Has cached SEC facts", "Facts missing", "CIK known"],
        removal_rows,
    )

    # Targeted search for any saved 89-company bankruptcy/CIK list.
    search_files = []
    for pattern in ("reports/**/*.md", "scratch/*.md", "scratch/*.json", "data/*.csv", "data/*.md"):
        search_files.extend(glob.glob(str(ROOT / pattern), recursive=True))
    bankruptcy_pat = re.compile(
        r"(89\s*(companies|company|bankrupt|CIK)|bankrupt\w*[^\n]{0,40}89|89[^\n]{0,40}bankrupt)",
        re.I,
    )
    bankruptcy_hits = []
    for path in search_files:
        if not os.path.isfile(path) or Path(path).resolve() == REPORT.resolve():
            continue
        try:
            text = open(path, errors="ignore").read()
        except Exception:
            continue
        for match in bankruptcy_pat.finditer(text):
            bankruptcy_hits.append((os.path.relpath(path, ROOT), match.group(0)[:120]))
    bankruptcy_named_files = [
        os.path.relpath(p, ROOT)
        for p in glob.glob(str(ROOT / "**" / "*"), recursive=True)
        if os.path.isfile(p) and "bankrupt" in os.path.basename(p).lower()
    ]

    # ---------------- Write report ----------------
    report = f"""# Current-snapshot gate impact and delisted/CIK coverage audit

Date: 2026-12-17. Research only. No scan, panel, frozen signal, weight, score,
rank, buy-zone test, report or app file was changed.

Files:
- `scratch/buyzone_snapshot_gates.py`
- `reports/buyzone_research/snapshot_gate_impact.md`

## Part 1: What the research gates would do to the saved scan

### Scan counts and definitions

`data/whole_market_scan.csv.gz` has **{len(scan):,} rows** and **{scan.shape[1]} columns**.
The exact buy-zone set is `Status == "IN BUY ZONE"`: **{len(buy)} rows**.
The broader safe-buy set is `Safe Buy / Stop` non-null: **{len(safe)} rows**.
All {len(buy)} buy-zone rows are inside the {len(safe)} safe-buy rows.

Both sets already pass the app's own gates:
- `Gates == PASS`: **{int(buy['Gates'].eq('PASS').sum())}/{len(buy)}** buy-zone rows and **{int(safe['Gates'].eq('PASS').sum())}/{len(safe)}** safe-buy rows.
- `Quality Gate == PASS`: **{int(buy['Quality Gate'].eq('PASS').sum())}/{len(buy)}** buy-zone rows and **{int(safe['Quality Gate'].eq('PASS').sum())}/{len(safe)}** safe-buy rows.

The table below counts observed failures only. A missing value is shown in its
own column and is **not** treated as a fail here. Missing values are treated as
fails in the strict combined-gate check later.

{gate_table}

Financial-gate notes:
- `Risk: Acc Flag` has four values: Clean, Watch, Red Flag, Insufficient Data. Among the 24 buy-zone rows, 18 are Clean and 6 are Watch; none are Red Flag. The 6 Watch names are ALV, MAT, BMY, UHS, GOOG and GOOGL.
- `Beneish M-Score > -1.78` and `Beneish Flag Red Flag` hit zero buy-zone names among the 9 rows with Beneish data. The other 15 buy-zone names have no Beneish value. All 9 available M-Scores are Clean (-2.88 to -2.44).
- `Interest Cov < 3` hits zero buy-zone names among the 9 rows with data. The other 15 buy-zone names have no interest-coverage value.
- `Altman Z < 1.8` hits zero buy-zone names among the 21 rows with data. Three buy-zone names have no Altman Z: MCY, HAL and ENS. The five names below the 3.0 sensitivity are EZPW (2.92), UNH (2.87), ALV (2.86), MAT (2.76) and BMY (2.21).
- `SEC SBC %` is stock-based pay divided by operating cash flow, in percent (`tools/formula.py`). The >20% test is therefore in the right units. It hits EVR (53.7%) among the 22 buy-zone rows with data; ALV and HAL are missing this field. The >10% sensitivity hits 7 buy-zone rows: ADBE, ACN, SAIC, MAT, EVR, GOOG and GOOGL.
- `Price < 70% of 200-DMA` is computed from the saved `Price / 200-DMA` columns because the scan has no single price/200-DMA ratio field. ENS is the only buy-zone name below the line: 129.69 / 185.81 = 0.698, or -30.2% against the 200-day average. The next lowest are LOPE (-28.0%) and MCY (-24.3%).
- **Share issuance / dilution is not testable as a historical gate from this scan.** There is no shares-change or dilution column. The only dilution-related field is the current-snapshot `Quality Gate` category `SHARES UP >2%`: 13 of 337 safe-buy rows carry it, but 0 of the 24 buy-zone rows do (all 24 are `PASS`). That is a current flag, not a usable threshold history.

SEC SBC distribution for context:

{sbc_table}

The 24-row buy-zone distribution is narrow except EVR: median 7.05%, P90
16.81%, maximum 53.7%. Only EVR is above 20% and seven are above 10%.
The 337-row safe-buy set has median 4.55%, P90 12.79% and maximum 53.7%.

### Financial-sector gate exposure

The scan's own `Sector` field labels **5 of the 24** buy-zone rows as
`Financial Services`: **EZPW, MCY, SEIC, FCFS and EVR**. Their data:

{fin_table}

What would hit those five:
- **Debt / Equity > 2 / 5 / 10:** none. The highest is FCFS at 1.24. The one
  buy-zone name above every D/E threshold is HRB (17.83), which the scan labels
  Consumer Cyclical.
- **Current Ratio < 1:** MCY (0.86). A financial-sector exemption would remove
  this hit.
- **Altman Z < 3.0:** EZPW (2.92). MCY has no Altman Z. A financial-sector
  exemption would remove both concerns; Altman Z < 1.8 hits none.
- **Interest Cov < 3:** none observed; four of the five (EZPW, MCY, SEIC, FCFS)
  are missing interest coverage. In a strict missing-is-fail rule those four
  would be blocked. EVR has 33.7.
- **Beneish:** all five are missing. A strict missing-is-fail rule would block
  all five; no observed Red Flag.
- **SEC SBC > 20%:** EVR (53.7%). This is stock pay / operating cash flow for a
  people-heavy financial firm; a sector exemption may be appropriate, but it is
  not tested here.
- **FCF/EV < 0, 12-1M Mom < -20, ROIC Spread < 0, Debt Danger:** none hit the
  five financial names.
- **Risk: Acc Flag:** all five are Clean.

`data/sectors.csv` is **not** a reliable sector map for this snapshot. It
matches only **{sec_match_buy}/24** buy-zone tickers and **{len(matched_safe)}/337**
safe-buy tickers. None of the {len(matched_buy)} matched buy-zone rows is mapped
to Financials, because the five Financial Services names are among the missing
12. Among the matched safe-buy rows, {sec_fin_safe} are Financials. This audit
therefore uses the scan's `Sector` column for the financial check, and reports
the stale sector file as a coverage gap.

### Combined hard-gate check

Core gate: `Altman Z < 1.8`, `Interest Cov < 3`, `Current Ratio < 1`,
`FCF/EV < 0`, `12-1M Mom < -20`, `Beneish Flag Red Flag`.
Broader gate adds `Debt / Equity > 2`, `Risk: Debt Danger`, `ROIC Spread < 0`,
`SEC SBC > 20%` and `Price < 70% of 200-DMA`.

{combined_table}

Details on the 24 buy-zone names:
- **Observed core failures (8):** HRB (Current Ratio 0.72; also D/E 17.83),
  ADBE (Current Ratio 0.80; Mom -32.3%), LOPE (Mom -30.3%), MCY (Current Ratio
  0.86), UNH (Current Ratio 0.74), MAT (Mom -28.1%), GOOG and GOOGL (FCF/EV
  -0.04% each). GOOG and GOOGL are two share classes of one issuer, so this is
  7 issuers, not 8.
- **Observed core survivors (16):** {", ".join(core_buy_pass_observed)}.
- **Observed broader failures (10):** the eight above plus EVR (SBC 53.7%) and
  ENS (Price/200-DMA 0.698). Broader observed survivors (14):
  {", ".join(broad_buy_pass)}.
- **Strict all-evidence core pass (missing = fail): only 4 of 24:** {", ".join(core_buy_strict_pass)}.
  The other 20 are either observed failures or have at least one missing core
  field. **18 of 24** have at least one missing core field:
  {", ".join(core_buy_missing)}.
- On the 337 safe-buy rows, the core observed gate fails **{int(core_fail[safe.index].sum())}**;
  **{int(core_miss[safe.index].sum())}** have a missing core field; only
  **{int((~core_fail[safe.index] & ~core_miss[safe.index]).sum())}** pass strictly
  with all fields present. The broader observed gate fails **{int(broad_fail[safe.index].sum())}/337**.
- If `Risk: Acc Flag == Watch` is additionally treated as a warning gate, the
  six buy-zone names are ALV, MAT, BMY, UHS, GOOG and GOOGL. Three of them (MAT,
  GOOG, GOOGL) are already core failures, so the rule would add ALV, BMY and UHS.

### Part 1 conclusion

The current 24 buy-zone names are clean on the app's existing `Gates` and
`Quality Gate` columns, but every new research gate has a measurable cost or a
missing-data cost:
- **Zero observed hits** among the 24: Altman Z < 1.8, Beneish M-Score > -1.78,
  Beneish Red Flag, Interest Cov < 3, Debt Danger, ROIC Spread < 0. The
  Debt/Equity > 2 gate also hits none of the five financial names (it hits HRB,
  a Consumer Cyclical name).
- **Highest observed impact:** Current Ratio < 1 (4 names), 12-1M Mom < -20
  (3 names), FCF/EV < 0 (2 share classes of GOOG), Debt/Equity > 2 (HRB),
  SEC SBC > 20% (EVR), Price < 70% of 200-DMA (ENS).
- **Sensitivity impact:** Altman Z < 3.0 (5), SEC SBC > 10% (7), Acc Flag Watch
  (6), Beneish missing (15), Interest Cov missing (15).
- **Strict fail-closed would leave only 4 of 24** because 18 names lack at
  least one of Altman Z, Beneish or interest coverage. That is a data coverage
  limit, not evidence that 20 companies are unsafe.
- **Financial-sector relief matters for MCY (Current Ratio < 1) and EZPW
  (Altman < 3.0 sensitivity), and for EVR's SBC > 20% if that gate is applied.**
  The D/E gate does not hit the five financial names; it hits HRB, which is
  classified Consumer Cyclical. The existing `data/sectors.csv` cannot be used
  as the sole financial filter because it misses 12 of the 24 buy-zone tickers.

## Part 2: Saved delisted, membership and CIK coverage

### What is saved

- Saved price files: **{len(price_tickers):,} unique tickers** across
  `cache/daily_*.csv` and `cache/tiingo2_*.csv`.
- Saved SEC companyfacts files: **{len(fact_ciks):,} CIK keyed files**
  (`cache/facts_*.json`, excluding `facts_manifest.json`). They are keyed by CIK,
  not ticker.
- `data/membership_changes.csv`: **{len(chg):,} rows**, {int(chg['action'].eq('add').sum()):,}
  adds and {int(chg['action'].eq('remove').sum()):,} removes across S&P 500/400/600.
  It has only `index, date, ticker, company, action` — **no reason code**, so it
  cannot separate bankruptcy from takeover, index reshuffle or ticker change.
- Six membership snapshot files were checked: `sp500_membership.csv`,
  `sp500_membership_since2019.csv`, `data/sp500_membership_before_snapshot.csv`,
  `data/sp400_membership.csv`, `data/sp600_membership.csv` and
  `data/sp600_membership_pit.csv`.

### Membership snapshot coverage (2010-2025 overlap)

{membership_table}

Read this table by row:
- **S&P 500 coverage is relatively good but incomplete.** The root
  `sp500_membership.csv` has {membership_stats['sp500_membership.csv']['ended_tickers']} ended tickers in the 2010-2025 overlap; {membership_stats['sp500_membership.csv']['price']} ({pct(membership_stats['sp500_membership.csv']['price'], membership_stats['sp500_membership.csv']['ended_tickers'])}) have a saved price file and {membership_stats['sp500_membership.csv']['facts']} ({pct(membership_stats['sp500_membership.csv']['facts'], membership_stats['sp500_membership.csv']['ended_tickers'])}) have cached SEC facts. The
  `before_snapshot` file is slightly larger and shows {membership_stats['data/sp500_membership_before_snapshot.csv']['price']}/{membership_stats['data/sp500_membership_before_snapshot.csv']['ended_tickers']} ({pct(membership_stats['data/sp500_membership_before_snapshot.csv']['price'], membership_stats['data/sp500_membership_before_snapshot.csv']['ended_tickers'])}) with price
  and {membership_stats['data/sp500_membership_before_snapshot.csv']['facts']}/{membership_stats['data/sp500_membership_before_snapshot.csv']['ended_tickers']} ({pct(membership_stats['data/sp500_membership_before_snapshot.csv']['facts'], membership_stats['data/sp500_membership_before_snapshot.csv']['ended_tickers'])}) with facts.
- **S&P 400 ended names are weaker:** {membership_stats['data/sp400_membership.csv']['price']}/{membership_stats['data/sp400_membership.csv']['ended_tickers']} ({pct(membership_stats['data/sp400_membership.csv']['price'], membership_stats['data/sp400_membership.csv']['ended_tickers'])}) have a saved price file and
  {membership_stats['data/sp400_membership.csv']['facts']}/{membership_stats['data/sp400_membership.csv']['ended_tickers']} ({pct(membership_stats['data/sp400_membership.csv']['facts'], membership_stats['data/sp400_membership.csv']['ended_tickers'])}) have cached facts.
- **S&P 600 point-in-time coverage is the biggest gap:** {membership_stats['data/sp600_membership_pit.csv']['price']}/{membership_stats['data/sp600_membership_pit.csv']['ended_tickers']} ({pct(membership_stats['data/sp600_membership_pit.csv']['price'], membership_stats['data/sp600_membership_pit.csv']['ended_tickers'])}) of
  ended tickers in the overlap have a saved price file and {membership_stats['data/sp600_membership_pit.csv']['facts']}/{membership_stats['data/sp600_membership_pit.csv']['ended_tickers']} ({pct(membership_stats['data/sp600_membership_pit.csv']['facts'], membership_stats['data/sp600_membership_pit.csv']['ended_tickers'])}) have
  cached facts. The current `sp600_membership.csv` has zero ended rows because it
  is a current snapshot.
- CIK coverage is higher than facts coverage in every file, so missing facts are
  not only missing identifiers; many CIKs have no matching local facts JSON.

### Removal log coverage

{removal_table}

The removal log is all-index and does not identify the reason. Even inside
2010-2025, only **{pct(555, 1341)}** of the 1,341 unique removed tickers have a
saved price file, and only **{pct(403, 1341)}** have cached SEC facts. The
S&P 500 subset is much better covered than S&P 600, but still misses 47 of 264
S&P 500 removal tickers for price (17.8%) and 58 for facts (22.0%).

### The pasted claim about an 89-company bankruptcy / CIK list

No 89-company verified bankruptcy or CIK list was found in the saved files.

Evidence checked:
- A targeted text search for `89` next to `companies`, `CIK` or `bankrupt` across
  saved reports, scratch markdown/JSON and data files returned **{len(bankruptcy_hits)} hits**.
- No saved file has `bankrupt` in its name.
- `data/membership_changes.csv` has no removal-reason column; it cannot support
  a bankruptcy list.
- `reports/missing_names_classified.md` documents **73 missing scan tickers**
  (39 unique CIKs: 22 operating OTC/foreign corporations and 17 non-operating
  lines), not 89 bankruptcies.
- `android_scanner_app.py` has a local `run_failed_company_audit()` table with
  **15 hardcoded CIKs** and a `bankrupt_cases` variable. That is a small audit
  table, not an 89-company verified list.
- `reports/survivorship.md` already reports the panel-level limit: **273 missing
  member-years**, of which **258 have a saved price file** and **15 have none**.
  It shows the answer depends heavily on the missing-return assumption: the
  frozen mix spread is +2.5 points with no assumption, +5.5 points at -30% for
  missing names, and +10.1 points at -100%, with years beaten moving from 9/16
  to 11/16 and 14/16.

So the 89-company claim should not be cited as verified evidence in this repo.
It is not present in the saved data, and the saved removal log cannot tell a
bankruptcy from a takeover or index deletion.

### Part 2 conclusion

The saved data is usable for a carefully caveated S&P 500 study but not for a
survivorship-free 2010-2025 or 20-year study. Coverage of ended names is strong
enough to test S&P 500 ideas, weaker for S&P 400, and very weak for S&P 600
point-in-time history and all-index removals. Any backtest result on mid/small
caps or delisted names is biased toward survivors and toward companies with a
cached filing. The missing 15-18% of S&P 500 ended names and the 85% missing
small-cap facts are the main limits to fix before promoting any sell or survival
gate.
"""
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(report, encoding="utf-8")
    print(f"wrote {REPORT.relative_to(ROOT)}")
    print(f"scan rows={len(scan)} buy_zone={len(buy)} safe_buy={len(safe)}")
    print(f"core observed fail buy={int(core_fail[buy.index].sum())} strict pass buy={len(core_buy_strict_pass)}")
    print(f"broad observed fail buy={int(broad_fail[buy.index].sum())}")
    print(f"price tickers={len(price_tickers)} fact files={len(fact_ciks)} removals={len(chg)}")
    print(f"bankruptcy 89 hits={len(bankruptcy_hits)} bankruptcy files={len(bankruptcy_named_files)}")


if __name__ == "__main__":
    main()
