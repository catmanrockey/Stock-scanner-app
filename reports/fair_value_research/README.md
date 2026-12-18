# Fair-value research: master folder

Date: 2026-12-18. Research only. The frozen score, weights, ranks, buy-zone
rules, frozen reports and 2010-2025 panels were not changed. See
`reports/decisions.md`.

## Start here

1. **`00_MASTER_REPORT.md`** - the full summary, findings and recommendations.
2. **`test_summary.md`** - every test, its sample, result and status.
3. **`asset_class_playbook.md`** - what to use for each type of investment.
4. **`method_catalog.md`** - all methods, formulas, sources and failure modes.
5. **`big_firms_and_investors.md`** - how major firms and investors value assets.
6. **`academic_evidence.md`** - what the studies and papers show.
7. **`unconventional_and_math.md`** - unusual sources, math and forensic checks.
8. **`sources.md`** - URLs used in the research.
9. **`next_steps.md`** - what to test forward and what not to do.

## Main findings

- There is no single fair-value formula that works for all asset types. A REIT,
  a bank, a cyclical industrial and a biotech need different tools.
- In the saved data, generic models often disagree with the market and with
  each other. On 1,243 nonfinancial firms, the median of 11 methods was
  **0.652x price**. Only **28.1%** of firms looked cheap by that median.
- On the saved 2010-2025 panels, **no method passed a multiple-testing bar**.
  The best large-cap candidate (5y EPV proxy) had an uncorrected p of 0.0356
  and t of 1.80; after 43 tests its corrected p is 1.000.
- In the corrected asset-class backtest, **no signal is reliable**. Bank
  residual income earned **+2.60 points a year after costs** (t 1.25, 9 of 16
  years). The earlier large edge did not survive the data fixes. The best raw
  p value was bank earnings yield (+3.10 points, t 1.83, p 0.034), which does
  not clear multiple testing. The sample is survivorship-biased.
- A fair value is a **range**, not a point. Use at least two independent
  methods, show the range, and apply a margin of safety that grows with
  uncertainty.
- Input quality matters more than model complexity. Preferred stock, payout
  units, negative FCF, missing tags and restatement bias changed answers
  materially. Machine learning, reverse DCF and fancy ensembles did not beat
  simple equal-weight value plus quality signals.

## Files

| File | What it covers |
|---|---|
| `BRIEF.md` | Initial scope, data inventory and rules |
| `00_MASTER_REPORT.md` | Executive summary and recommendations by asset type |
| `test_summary.md` | Consolidated test scorecard |
| `tests_scan_methods.md` | 22 methods on 5,439 common corporations |
| `tests_stock_methods.md` | 24 methods on 1,243 nonfinancial firms with SEC facts |
| `tests_reits_financials.md` | REIT, mortgage REIT, bank and insurer tests |
| `tests_backtest.md` | 43 variants x 3 panels and a point-in-time pilot |
| `tests_assetclass_backtest.md` | Bank, insurer and REIT return backtest |
| `tests_advanced.md` | Ridge ML, reverse DCF, ensembles and disagreement |
| `audit.md` | Independent audit and resolution record |
| `*.csv`, `*.json` | Test inputs, outputs and summaries |

## Checks

All six scripts have a `--check` mode. All passed after the audit fixes.

```bash
.venv/bin/python scratch/fv_scan_methods.py --check
.venv/bin/python scratch/fv_stock_methods.py --check
.venv/bin/python scratch/fv_reits_financials.py --check
.venv/bin/python scratch/fv_backtest.py --check
.venv/bin/python scratch/fv_assetclass_backtest.py --check
.venv/bin/python scratch/fv_advanced.py --check
```

## Limits

- Most tests use one current cross-section or saved annual panels. They are not
  a live trading record.
- The facts cache covers 1,243 nonfinancial names, 74 real-estate names and
  185 financial names. It is not the whole market.
- Panels are not pure point-in-time. Restatements can leak into prior years.
- The asset-class backtest uses today's tickers only, so delisted losers are
  missing.
- Web research is a summary of methods and evidence reported by firms,
  investors and researchers. Reported methods are not audited performance.
