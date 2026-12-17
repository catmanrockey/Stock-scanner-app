# Audit of the buy-zone research and candidate formula

Date: 2026-12-16. Independent read-only audit. No app, frozen file, panel, existing report, or other worker file was changed.

Files checked:
- `reports/buyzone_research/README.md`
- `reports/buyzone_research/formula_candidate.md`
- `reports/buyzone_research/panel_analysis.md`
- `reports/buyzone_research/price_history.md`
- `reports/buyzone_research/data_inventory.md`
- `reports/buyzone_research/academic_evidence.md`
- `reports/buyzone_research/analyst_sources.md`
- `scratch/buyzone_formula_probe.py`
- `scratch/buyzone_panel.py`
- `scratch/buyzone_price.py`
- `tools/scoring.py`, `tools/quality_status.py`, `tools/stock_changes.py`
- `data/whole_market_scan.csv.gz`, `data/panel*.csv`, `cache/` price files

Checks run:
- `.venv/bin/python scratch/buyzone_formula_probe.py` (exit 0)
- `.venv/bin/python scratch/buyzone_panel.py` (exit 0)
- `.venv/bin/python scratch/buyzone_price.py` (exit 0)
- Read-only checks on the scan, the 24 `IN BUY ZONE` rows, all 337 rows with a safe buy, and current `Wait (risk watch)` rows.

## Verdict

The candidate formula is a useful research direction, but the current implementation is **not yet a strict overlay** on the current buy-zone rule. It can open names the current rule blocks, and its status can change with the price source. The snapshot results are reproducible, but the report's broader claims need correction before anyone relies on it.

The three most important problems are:

1. The candidate drops the current dip/growth trigger and can reopen `Wait (risk watch)` names.
2. The scan price, scan 52-week high, and saved-history price disagree.
3. The "all-time high" is only the highest close in saved history, which often starts in 2009-2011.

## Verified checks that pass

| Check | Result |
|---|---|
| Probe runs and produces the reported 24-row table | Pass. Status counts: 10 `IN BUY ZONE`, 5 `BUY ZONE - LOW CONFIDENCE`, 3 `WATCH`, 6 `WAIT`. |
| All 24 buy-zone rows have the fields used by the formula | Pass. `Gates=PASS`, `Quality Gate=PASS`, `Bucket=Core Quality`, `Risk: Debt Danger=False`, action and sell reason present. `Risk: Acc Flag`: 18 Clean, 6 Watch. |
| Every refined safe buy is at or below the old safe buy | Pass on all 337 scan rows with a safe buy: 0 raised by more than one cent. |
| EZPW worked example | Pass. Confidence 15, required MOS 33.3%, refined safe buy $28.01, old safe buy $34.44, result `WATCH (valuation confidence)`. |
| Panel analysis numbers | Pass. The script reproduces the report's large/mid/small baseline and quality-gate rows, including the 8-name floor and the no-testable-years cases. |
| Price-history analysis numbers | Pass for the main tables. The script reproduces 1,738 tickers, 267,296 month-end rows, 265,260 forward-return rows, and the reported rule means. |
| Scan counts | Pass. 6,536 rows, 6,536 unique tickers, 24 `IN BUY ZONE`, 337 rows with `Safe Buy / Stop`. |

## Top gaps and fixes

### 1. High: the candidate is not a strict overlay; it drops the current dip trigger and risk-watch blockers

The current scoring rule requires more than price <= safe buy:

- Nonfinancial: `pct_hi <= -0.10` (at least 10% below the 52-week high). See `tools/scoring.py` around lines 1020-1030.
- Financial: `pct_hi <= -0.05` **or** EPS growth >= 8%. See `tools/scoring.py` around lines 990-995.
- `quality_status.py` also turns a red-flag name into `Hold (Watch Risk)` and `Wait (risk watch)`. A negative ROIC spread is one such red flag.

The candidate's hard gates in `scratch/buyzone_formula_probe.py` do not check the dip/growth trigger, and they only require `ROIC Spread %` to be a number. A negative ROIC spread costs 10 confidence points, but it is not a hard block. A `Hold (Watch Risk)` action is accepted because the action text is present.

Concrete result on the current scan, using saved history for the highest close:

| Ticker | Current status | Current reason | Candidate confidence | Price | Refined safe | Candidate result |
|---|---|---|---:|---:|---:|---|
| JLL | `Wait (risk watch)` | negative ROIC spread (-4.3%) | 70 | $336.50 | $337.76 | **`IN BUY ZONE`** |
| CI | `Wait (risk watch)` | negative ROIC spread (-5.2%) | 50 | $247.87 | $302.15 | `BUY ZONE - LOW CONFIDENCE` |
| CVS | `Wait (risk watch)` | negative ROIC spread (-6.6%) | 50 | $76.03 | $91.00 | `BUY ZONE - LOW CONFIDENCE` |

All 10 current `Wait (risk watch)` rows were checked. The candidate opens 3 of them. This directly contradicts "This formula is a stricter overlay" and the impression that it only filters the current 24 buys.

**Why the report says "no new names":** the probe filters the scan to `Status == "IN BUY ZONE"` before calling `decide()`. It never tests the other 6,512 rows. The statement is true for that 24-row scope, but not evidence that the rule cannot open new names.

**Fix:**
- Require either `Status == "IN BUY ZONE"` as an input to the overlay, or add the exact current dip/growth condition to the hard gates.
- Block `Action == "Hold (Watch Risk)"` and any "red flag" sell reason.
- Add a hard gate `ROIC Spread % >= 0` (or the same red-flag check the app uses).
- Re-run the formula on the full scan and report every new name, not only the 24 existing buys.

### 2. High: price and 52-week-high inputs disagree between the scan and saved history

The formula compares scan `Price` with a refined safe buy based on scan `Fair Value`, but the historical ceiling uses `stock_changes` saved-history closes and scan `52W High`. These are different sources/dates.

For the 24 `IN BUY ZONE` rows, the scan price differs from the latest saved history close by up to 7.1%, and the scan 52-week high differs from the history 52-week high by up to 7.1%:

| Ticker | Scan price | History close | Difference | Scan 52W high | History 52W high | Difference |
|---|---:|---:|---:|---:|---:|---:|
| ACN | $217.24 | $233.94 | -7.1% | $291.09 | $280.46 | +3.8% |
| ALV | $111.98 | $118.50 | -5.5% | $132.17 | $129.65 | +1.9% |
| SAIC | $147.84 | $155.88 | -5.2% | $176.57 | $169.67 | +4.1% |
| UNH | $341.44 | $339.82 | +0.5% | $461.62 | $430.90 | +7.1% |
| HRB | $46.99 | $48.01 | -2.1% | $58.67 | $54.90 | +6.9% |
| EZPW | $23.65 | $24.31 | -2.7% | $37.13 | $35.59 | +4.3% |

The EVR result changes with the source:

- Scan price $272.82 is above refined safe $271.84, so the probe says `WAIT (above refined safe buy)`.
- History close $268.42 is below $271.84, so with confidence 55 it would be `BUY ZONE - LOW CONFIDENCE`.

**Fix:**
- Use one price source and one as-of date for `Price`, `52W High`, `52W Low`, `200-DMA`, the highest saved close, and the refined safe buy comparison.
- Recompute the 52-week high and 200-day average from the same adjusted series, or show a reconciliation when the scan and history differ.
- Add a tolerance check: if scan price differs from history close by more than 1-2%, mark the result as data-conflicted instead of issuing a buy-zone label.

### 3. High/Medium: "all-time high" is not a true all-time high for most of the 24 names

The formula calls the historical ceiling "all-time high" and uses it for the 90.5% EZPW warning. In practice, `stock_changes` returns the highest close in the saved file. Many saved files start in 2009-2011:

- EZPW: 4,011 rows, starting 2011-01-03; high $38.07 on 2011-07-07. The saved file starts in 2011, so the study cannot prove this is an all-time high.
- BBY: 4,515 rows, starting 2009-01-02; high $109.26 on 2021-11-22.
- AYI and MAT: 4,263 rows, starting 2010-01-04.
- LOPE, MCY, PRDO, ALV, FCFS, BRC, ENS and others: 4,011 rows, starting around 2011.

The price-history study has the same issue: `ath = close.cummax()` is the running high since the first saved date, not all-time. 1,104 of the 1,738 loaded tickers start after 2010-01-04.

The report's limitations mention saved daily history, but the table and formula use "all-time high" without the start date. This can overstate the historical-ceiling warning and understate pre-2010 highs.

**Fix:**
- Rename to **"highest saved close"** and show the history start date and row count beside it.
- For EZPW, verify pre-2011 prices before saying $34.44 is 90.5% of its all-time high.
- In any historical backtest, use only the running high known at the test date; the current snapshot is not a backtest, but the next test must do this.
- Treat the cap as unavailable when saved history is short (for example, less than 10 years) and say so.

### 4. Medium: hard gates fail open on missing debt danger; accounting note is unreachable; 45% MOS cap never binds

- `hard_gates()` treats `Risk: Debt Danger` as safe when the value is blank: `debt_danger not in ("false", "0", "no", "")`. The report says `debt_ok = Risk: Debt Danger is False`. A blank cell should fail closed, not pass. The current scan has 0 blank debt-danger cells, so the 24-row snapshot is unaffected; the code is still wrong for future scans.
- The confidence table says a blank `Risk: Acc Flag` gives -20, but the hard gate rejects blank accounting flags first. The -20 row cannot fire in `decide()`.
- `MAX_TOTAL_MOS = 0.45` never binds: the maximum base is 25% plus maximum extra 18% = 43%. Either lower the cap to 40% or raise the uncertainty premium if 45% is intended.
- The text says "WAIT with the first reason", but `decide()` joins the first two reasons.

**Fix:** require explicit false for debt danger; remove or explain unreachable confidence rows; make the cap active or delete it; say "first failed gate(s)" in the text.

### 5. Medium: the 70/45 confidence cutoffs are arbitrary and the report does not quantify the flip risk

The report says small changes near 70/45 can flip a name, but gives no sensitivity table. On the 24 current buys:

| Clean-buy floor | Clean buys | Low-confidence buys |
|---:|---:|---:|
| 75 | 8 | 7 |
| **70 (current)** | **10** | **5** |
| 65 | 12 | 3 |
| 60 | 13 | 2 |

Lowering the clean floor to 65 moves MAT and ENS from low-confidence to clean buys. Lowering the low-confidence floor from 45 to 40 moves HRB and PRDO from `WATCH` to low-confidence buys.

**Fix:** add this sensitivity table to the report and pre-register the cutoffs before using them. Consider showing the continuous confidence score and the reason list instead of only hard bands.

### 6. Medium: validation is a single snapshot and cannot support "good formula" yet

The report is honest that this is not a return backtest. Still, it needs to be clearer that:

- The 24 current buy rows are survivors of the current rule, not a test of whether the candidate beats the old rule.
- The candidate cannot be backtested directly on the saved 2010-2025 panel because the panel has no price, fair value, safe buy, analyst target, quality score or status.
- The candidate's "historical ceiling" must use a trailing high in any backtest; using today's full-series high would be look-ahead.
- The price-history study is 2010-2025, not 20 years, because no saved ticker has a full 2005-2025 series. Only 4 daily files have a 20-year span and no ticker has full 2005-2025 coverage.

**Fix:** label the current work "design and snapshot probe". Before promotion, test on point-in-time fundamentals and analyst targets, with delisted names, costs, and a pre-written test. Otherwise keep it as a non-scoring research label only.

### 7. Medium: analyst-target handling is a proxy and may double-penalize

- The `Valuation Model` label lists only methods that entered the median, so `method_count()` is more accurate than a raw label count. However, it does not measure dispersion. The scan does not store the method values or `Fair Value Methods` spread.
- `fair value == analyst target` subtracts 35 even when the P/E and P/B models are close to the target and could be confirming it. The formula treats "median equals target" as dependence, not agreement.
- The scan does not store the number of contributing analysts. One analyst target and twenty targets look the same.
- The analyst-source report is desk research; no live FMP/BusinessQuant/analyst API probe was run in this audit.

**Fix:** use the saved or live `Fair Value Methods` spread, require a minimum analyst count, penalize only when the target is an outlier or when dispersion is high, and record contributor count/dispersion beside the target. If only the label is available, call the penalty a proxy, not evidence of dependence.

### 8. Low/Medium: price-history report has a t-stat label error and mixed pre/post-filter numbers

- In `price_history.md`, the table column labeled **`Nov t`** matches the script's **`Nov t (winsor)`**, not the script's raw `Nov t`. For example, `Drawdown >= 20%` shows `Nov t 0.15` in the report, while the script prints raw `Nov t 2.47` and winsorised `Nov t (winsor) 0.15`. The header should say `Nov t (winsor)` or show both.
- Section 7 says the "drawdown >= 30% and above 200-day" rule after dropping sub-$1 names has "+12.1% November winsorised mean excess, t 2.02" and "3,090 observations". The script's post-filter row is **+11.7%**, `t 2.02`, **3,040 observations**; +12.1% and 3,090 are the pre-filter values. The sentence mixes the two.
- The sub-$1 robustness table keeps `fwd_excess` computed against the full panel, including sub-$1 names. That may be intentional, but the report should say the benchmark still includes the dropped names.
- The winsorisation limits are computed on the full sample. That is a minor look-ahead for descriptive robustness; it is not a tradable rule, but state it.
- The "all-time high" table in the price study is the running high since the first saved date, not all-time (see gap 3).

**Fix:** correct the label and the mixed numbers; state the benchmark and winsorisation basis; rename "all-time high" to "highest close since data start".

### 9. Low: data inventory has a wrong duplicate count

`data_inventory.md` says `whole_market_scan.csv.gz` has "6,536 rows, 6,535 tickers. One duplicate ticker." The actual file has **6,536 rows, 6,536 unique tickers, 0 duplicate tickers** under a clean read. There are 688 CIKs that appear in duplicate groups, which is a different issue. Correct the sentence or say "duplicate CIK groups" only if that is what was meant.

### 10. Low: external evidence is not independently verified in this audit

- `academic_evidence.md` is a useful synthesis and cites sources, but this audit did not re-open every paper. Several 2026 items are working papers, not peer-reviewed evidence; the report notes some of this.
- `analyst_sources.md` is desk research on vendor pages. It is not a live test of our keys, quotas, or coverage. No key or secret was exposed.

**Fix:** mark these as secondary research until a live probe or a citation check is done.

## What the formula should look like next

A safer research candidate would be:

1. **Start from the current buy-zone list** or require the exact current dip/growth trigger and no risk-watch red flags.
2. **Use one price series** for price, 52-week high, 200-day average, trailing highest close and the refined safe-buy check.
3. **Rename the ceiling** to "highest saved close" and show its start date and row count.
4. **Keep the confidence score as context**, not as a hard buy/sell gate until it is tested out of sample.
5. **Report a sensitivity table** for 70/45 and the method-count/analyst-target weights.
6. **Test on a new sample** (point-in-time fundamentals plus analyst history, including delisted names) before any frozen rule change.

The current formula is still useful as a **non-scoring warning label**: it correctly flags EZPW as dependent on the analyst target and near its saved historical high. It should not yet replace the current buy-zone rule.

## Bottom line for the parent

- **Do not integrate the candidate as a replacement buy-zone rule yet.**
- **If integrated, integrate only as a non-scoring warning label on existing `IN BUY ZONE` rows**, after fixing the price-source and "highest saved close" labels.
- **Fix JLL/CI/CVS-style loosening first**: the current probe can open `Wait (risk watch)` names, including JLL as a clean `IN BUY ZONE`. That is the single largest correctness gap.
