# Free source hunt summary: what we found, what is blocked

Checked 2026-12-15. Six workers searched free, low-cost and unconventional
sources for the remaining gaps. Research only: no score, rank, weight, bucket,
buy zone or frozen panel changed. No paywall, login, CAPTCHA or robots.txt was
bypassed. No secret value is recorded here.

Full reports:

- [Point-in-time fundamentals](source_hunt_pit.md)
- [Prices, delisted names and spreads](source_hunt_prices.md)
- [Current-day QVMT inputs](source_hunt_qvmt.md)
- [Unconventional and public archives](source_hunt_alt.md)
- [30-day forward paper routing](source_hunt_paper.md)
- [Missing-name gap](source_hunt_missing.md)

## Best free wins

| Gap | Best free source | What it gives | Limit / licence |
| --- | --- | --- | --- |
| Point-in-time fundamentals | `ZipLime/company-fundamentals` (already on disk) | 1,775 of 1,916 membership CIKs for 2010-2025; filed dates and restatements; TKO and WDC restatements reproduced | Apache-2.0. No forward estimates. Rebuilt panel (2026-12-16) has 6,824 rows and 0 frames; 6,740 rows rely on the companyfacts snapshot; 20 duplicate old-ticker membership rows removed |
| Old and delisted prices, 2010-2018-03 | Kaggle Quandl WIKI mirror | 15.4M rows, 3,199 tickers, 1962 to 2018-03-27; 94 of 131 missing report names; 590 of 666 panel names; full windows for 2,586 of 2,719 panel rows in 2010-2016 | Kaggle says `Unknown`; verify before public display. Not a 2018-2025 source |
| Current listed names, full history | Yahoo chart API with `period1=2010` | 4,013 daily OHLCV bars for AAPL/MSFT/XOM/JPM/CVX; full OHLCV for current panel names | Unofficial, personal research. Old delisted tickers return 404; reused tickers need a check |
| Fundamentals API backup | Figurewell / CyberMax | SEC XBRL at filing time; AAPL 10-K history from 2009 and BABA 20-F from 2015 in one call each | No key, 100 calls/day. New vendor; needs a larger coverage and restatement test |
| Current-day QVMT financials | Quotelinks SEC API | TTM EBIT, FCF, cash, debt, ROIC, EBITDA, net debt/EBITDA | No key, about 45 min for 5,438 names; personal non-commercial only, no redistribution |
| Forward EPS growth, current | FMP free analyst estimates | Five annual `epsAvg` rows per symbol | Single-symbol only, 250 calls/day, about 22 days for the full universe |
| Historical spreads, estimated | MIT `bidask` EDGE estimator | Effective spread from OHLCV | Estimate, not a quote. Needs OHLCV first |
| Missing OTC names | Existing Tiingo key | 6 of 72 missing tickers have rows; only GCGJ is a clear new operating corporation with long history (642 rows from 2022-03-08) | Personal/internal. 33 of 72 are duplicate-CIK lines; only 22 unique CIKs are operating OTC/foreign corporations |
| 30-day forward paper test | Local paper ledger on saved alerts | No account, no key, no new library; uses existing `scan_log.csv` and `next_open_fill` | A true 30-day result cannot arrive before 2027-01-14 |

## What costs little or needs owner action

- **Mostly Right free account:** only source found with daily delisted OHLCV
  from 2010 to 2025 (15.6M rows, 19,275 delisted securities). Free workspace is
  25,000 rows/month; licence field is blank. Owner must create a free account
  and key. Test 10-20 missing names first.
- **Paid one-time archives:** MarketParquet $79 once (bars, 2000-2026) and
  StockDataArchive $99 once (full universe bars). StockDataArchive ticks are
  $19 per ticker. Cheaper than a subscription, but still a purchase decision.
- **Alpaca Paper Only account:** real paper order timestamps
  (`submitted_at`/`filled_at`) for free. Owner must sign up with email, confirm
  email, enable MFA and save a paper key. It is still a simulator, not live
  fills or market impact.
- **Full ZipLime download (4.06 GB):** best free way to test the 141 missing
  membership CIKs and fill more fundamentals. No key. No estimates.
- **DarkMatterNet Kaggle fundamentals:** free U.S. Government Works cross-check
  for restatements. Verify that the restatement file holds both old and new
  values before relying on it as point-in-time.
- **SequelSEC CC BY 4.0 bulk file:** returned HTTP 502 today; retry later.
  AIDb returned HTTP 402.
- **Historical forward EPS growth:** still blocked free. The only free
  historical estimate-like set found (`glopardo/sp500-earnings-transcripts`,
  2013-2025) has **no licence**, so it is a legal hold. Do not use it in the
  app without written permission.

## Legal holds and rejects

- **CRSP/Compustat/OptionMetrics via `Hardy0102`:** non-commercial academic
  licence, gated, no redistribution. Reject for this app.
- **Syncster historical market data:** free and large, but licence is `other`
  with no terms. Legal hold.
- **Transcript sets with no licence or unclear upstream rights:** legal hold or
  reject.
- **Nasdaq public JSON:** terms ban automated extraction without written
  permission. Not used.
- **No free source was found for complete 2010-2025 delisted OHLCV, historical
  NBBO quotes, or 2010-2025 point-in-time consensus estimates.**

## What is now built

1. **Point-in-time rebuild:** `data/panel.csv` was rebuilt on 2026-12-16
   with `--facts hf` and no `frames`: 6,824 rows and 664 tickers, with 0 rows
   using frames. OI 2011-2015 is dropped (100-share placeholder). A weighted-share
   fallback adds 83 rows and 5 names (TAP, MKC, LEN, NWS, NWSA); against the old
   6,840-row panel, 148 old rows are lost (109 from the first rebuild plus 39
   duplicate company-years) and 132 rows are new. The membership cleanup removed
   20 duplicate old-ticker rows and fixed 3 stale end dates; July 2019 has 505
   members, not 524. The share-count unit guard gives 0 rows outside
   2 million-50 billion and 0 rows above 1e12 shares. BRK-B 2010-2025 uses the
   official 10-K cover totals from `data/multiclass_shares.csv` (2.470 billion
   in 2010 to 2.157 billion in 2025). Placeholders of 1, 100 and 1,000 no
   longer scale to 1 billion shares. Checked split factors in
   `data/split_overrides.csv` fix CRM, NBR, MAT, TAP, JCP, CMCSK and NABL, and
   the lookup matches the company CIK. The frozen record and reports were
   recomputed on the corrected panel. The freeze stays in force; no new
   signals or weights were tested. See `reports/pit_rebuild_check.md`.
2. **Old prices:** the WIKI import already has 603 files through 2018-03.
   `tools/ohlcv.py` now has `--period max` / `--full-history`; a live AAPL probe
   returned 11,595 rows from 1980-12-12.
3. **Missing-name labels:** `tools/missing_names_classify.py` labels all 72
   tickers: 33 duplicate-CIK lines, 39 unique CIKs, 22 operating OTC/foreign
   corporations and 17 non-operating/pending. See
   `reports/missing_names_classified.md`.
4. **Paper clock:** `tools/paper_ledger.py` applies the shared buy guard with
   archived risk evidence and seeds 7 Core Quality buys and 3 sells as replay,
   fills at the next daily open with 0.05% slippage and records latency. The
   local ledger has 10 replay orders (5 filled). The report says **Too early**; no 30-day result before
   2027-01-15.

## Suggested order of work

1. **Review remaining coverage:** the rebuilt panel drops 109 old rows and
   adds 49 new rows; OI 2011-2015 is dropped. No new signals or weights.
2. **Backfill old prices:** map ticker changes, check company identity and
   overlapping closes for the 603 WIKI files. Use full-history Yahoo for current
   names. No free 2018-2025 delisted source yet.
3. **Wire the missing-name labels:** show the 22 operating OTC names separately
   from the 33 duplicate lines and 17 non-operating issuers. Add a Tiingo
   fallback for GCGJ first.
4. **Run the paper clock:** record fresh signals with exact UTC time, update
   fills after each scan, and report "too early" until 30 days pass.
5. **Current-day QVMT only as labelled research:** owner approval is needed to
   show a new QVMT rank. Keep it clearly separate from the frozen 2010-2025
   panel. Public use needs a licence-clean fundamentals path.
6. **Owner decisions:** create Mostly Right free key, create Alpaca paper
   account (optional), or pay $79/$99 once for a full price archive.
