# Partnership test map: the 16-test audit, the frozen mix, and where a gate must sit

Read-only code map. No tracked file was changed. Every line number below was
checked on 2026-12-15 in `android_scanner_app.py`, `tools/scoring.py`,
`tools/whole_market.py`, `tools/build_panel.py`, `tools/investor_methods.py`,
`tools/signals.py` and `data/whole_market_scan.csv.gz`.

## 1. Where the partnership skip sits

- `LP_PATTERN` and `is_partnership_entity()`: `android_scanner_app.py:220-227`.
  It matches `L.P.`, `LP`, `MLP`, `LIMITED PARTNERSHIP`, `PARTNERS, L.P.` and
  `ROYALTY TRUST` in the Yahoo short name plus the industry text.
- Call sites:
  - `2050-2051`: inside `_cached_audit_ticker`, right after Yahoo name/sector
    and BEFORE any ratio or SEC read. It returns `None`. This is the whole-market
    skip (41 names).
  - `1501`: `_sp500_list` skips such names from the S&P 500 list.
  - `1534`: `_sp500_list` skips such names from the mid-cap and small-cap lists.
  - `1583`: `discover_market_candidates` skips such names from the Finviz
    screener loop.
- The caption `"Excludes K-1 Partnerships"`: `android_scanner_app.py:6927`.
- Because the function returns `None`, a skipped name gets no row, so it is
  missing from coverage and from every ranking. It is not scored at all.

Soft Spot: the regex is applied to the Yahoo short name. 11 wide-list names
that do match the same pattern are already in the saved scan (`BNO, EPD, GHI,
KRP, NEN, PAA, RSTRF, UNG, UNL, USL, USO`) because Yahoo truncates or drops
"LP". AMJB is a JPMorgan ETN, not a partnership; it matches on "MLP" and shares
JPM's CIK. So the current filter is neither complete nor exact. If names are
added, the gate must key on a recorded entity type, not only the name regex.

## 2. How the 16 test points are stored and counted

- Test names and weights: `tools/scoring.py:25-52` (`TEST_NAMES`, `WEIGHTS`).
- Each test returns 2 / 1 / 0, or `None` when it cannot be evaluated
  (`_tier2`, `tools/scoring.py:197-201`).
- `ScoreResult` counts `passed` (==2), `partial` (==1), `failed` (==0), `na`
  (`None`): `tools/scoring.py:329-356`. `test_summary` is the "8P/4M/2F+2NA"
  string saved as `Test Record` (`android_scanner_app.py:2599`).
- `tools/whole_market.py:flatten` (88-121) turns `Test Breakdown` into 16
  numeric columns `Test: <name>`. A `None` becomes a blank cell (109-111). A CSV
  row CANNOT tell "no data" from "not applicable": both are blank.
- Score assembly (`tools/scoring.py:925-945`): missing/None tests are left out
  of the numerator and the denominator of `known_score`. A 30% haircut is
  taken for missing weight (`DATA_CONFIDENCE_HAIRCUT`, line 68; 943). So a
  missing test does NOT give 0 points. It lowers coverage and cuts the score.
- `MIN_SCORED_TESTS = 9` (`tools/scoring.py:73-74`, 996-1007). Below 9 scored
  (8 for financials) the status becomes `Low Data (n/16 tests)` and the buy zone
  is removed. The composite score is still stored and still ranked.
- Saved data today (`data/whole_market_scan.csv.gz`, 6,496 rows):
  2,613 rows scored fewer than 9 tests; 2,515 carry a `Low Data` status;
  1,656 names with 2+ passed tests have fewer than 9 scored; 1,090 have fewer
  than 8 scored. Low-data names are inside the multi-test winners list today
  (e.g. USO, BNO, USL 2P/0M/0F of 2 scored; NWPP 10 passed of 10 scored tops
  the list over names with 11 passed of 16).

## 3. What a partnership has in SEC facts (hard evidence)

Source: the 41 skipped names from `scratch/listed_probe.json`, matched to
`data/wide_screen.csv` CIKs, and the cached companyfacts files
`cache/facts_<cik>.json` (all 41 were present). Count = how many of the 41
companyfacts files hold that tag at least once (any year, any form).

| Tag | Of 41 | Tag | Of 41 |
| --- | ---: | --- | ---: |
| Assets | 41 | NetIncomeLoss | 41 |
| NetCashProvidedByUsedInOperatingActivities | 41 | CashAndCashEquivalentsAtCarryingValue | 41 |
| PartnersCapital | 38 | PartnersCapitalIncludingPortionAttributableToNoncontrollingInterest | 26 |
| OperatingIncomeLoss | 36 | Revenues | 36 |
| AssetsCurrent / LiabilitiesCurrent | 34 / 34 | Liabilities | 28 |
| LongTermDebt | 31 | LongTermDebtNoncurrent | 26 |
| StockholdersEquity | **6** | StockholdersEquityIncl. NCI | **8** |
| RetainedEarningsAccumulatedDeficit | **3** | MembersEquity | 2 |
| GrossProfit | **15** | CostOfGoodsAndServicesSold | 16 |
| CostOfRevenue | **5** | SellingGeneralAndAdministrativeExpense | **14** |
| AccountsReceivableNetCurrent | 30 | ReceivablesNetCurrent | 7 |
| ShareBasedCompensation | 28 | WeightedAvgDilutedSharesOutstanding | 19 |
| CommonStockSharesOutstanding | **5** | PaymentsOfDividends | 11 |
| PaymentsForRepurchaseOfCommonStock | 26 | AccumulatedDistributionsInExcessOfNetIncome | **0** |

Partnership-specific tags that the code does NOT read today (counts of 41):
`PartnersCapital` 38, `PartnersCapitalAccountDistributions` 37,
`LimitedPartnersCapitalAccountUnitsOutstanding` 33,
`DistributionMadeToLimitedPartnerCashDistributionsPaid` 26,
`WeightedAverageLimitedPartnershipUnitsOutstanding` 25,
`LimitedPartnersCapitalAccount` 29, `GeneralPartnersCapitalAccount` 28.

Consequence: the app's equity/liabilities code assumes `StockholdersEquity`.
For most partnerships it is absent. That single gap breaks or blanks several
tests before any economic question is asked. `MembersEquity` (LLCs) and
`PartnersCapital` are not in any tag list in the app or the panel builder.

## 4. Test-by-test map

Rules are in `tools/scoring.py:_common_tests` (596-708),
`_balance_sheet_test` (733-746), `_moat_count` (714-730) and
`_value_quality_test` (812-849). SEC inputs come from
`android_scanner_app.py:fetch_sec_xbrl_metrics` (1178-1420). Yahoo inputs are
filled in `_cached_audit_ticker` (2004-2270) and handed to `Fundamentals`
(2295-2333).

Legend for "Partnership read":
- **WORKS**: the needed numbers exist for most of the 41 and the rule reads them as written.
- **BLANK**: the needed number is missing for most partnerships (no false pass, but no result).
- **DISTORT/BIAS**: the number exists but its meaning changes for a partnership.
- **BROKEN**: the code gives an unfair or wrong score (needs a gate or tag fix).

| # | Test | Inputs and source | 2 / 1 / 0 rule | Missing input | Partnership read |
| ---: | --- | --- | --- | --- | --- |
| 1 | Buffett Moat (693-697) | `rel_roe` = ROE / sector ROE (Yahoo ROE, fallback balance sheet, 2111-2131); `de` = Yahoo debtToEquity/100 or total debt/equity (2046-2103); `moat_count` 0-5 (`_moat_count`, 714-730: rel ROE, rel gross margin, de<0.50 & FCF, rev growth or rel ROA, dividend yield >=1%) | 2: rel_roe>=1.25 & de<0.60 & moat>=3; 1: rel_roe>=1.00 & moat>=2; 0 if rel_roe and de exist | None | **DISTORT/BIAS**: Yahoo has ROE, D/E, revenue growth. Gross margin sign missing for 26/41 (no GrossProfit and often no COGS) so moat count is capped at 4. Dividend sign counts distribution yield. High MLP D/E makes full pass rare by rule. Mechanically fine. |
| 2 | GARP (677-689) | `profitable` = ROE>0 & (NI>0 or FCF>0); `eps_g` = Yahoo quarterly/annual EPS growth clipped ±60% (2064-2068); `rel_pe` = P/E / sector P/E; `fcf_conv` = CFO or FCF / NI (867-870); `peg` = P/E / (eps_g×100) | 2: profitable, eps_g>=12%, rel_pe<=1.25, fcf_conv>=0.60, peg<=1.0; 1: profitable, eps_g>=5%, rel_pe<=1.60, peg<=2.0; 0 if profitable-known, eps_g and rel_pe exist | None | **BROKEN rule + BIAS**: `peg_ok_full/part` treat a missing PEG as OK (682-683), so a partnership with no usable P/E or growth can still pass the PEG check. Also EPS growth is not distribution growth; MLP quarterly EPS swings with impairments. |
| 3 | Piotroski (615; `_piotroski_test` 589-593; `compute_piotroski_f` app 1085-1175) | F-score 0-9 from two 10-K years: NI, assets, CFO, current assets, current liabilities, long-term debt, shares (CommonStockSharesOutstanding or diluted), revenue, gross profit or rev−COGS (1121-1125); needs >=6 of 9 signals (1172-1173) | 2: F-score>=7; 1: >=4; 0: <4; None if NaN | None | **BROKEN for thin filers + DISTORT**: app score is raw sum of evaluated signals (1175), NOT rescaled to 9 (the panel version 320-359 DOES rescale to 9). A partnership with 6 evaluated and 6 passed gets 6 (partial), never 7 (full); a corporation 7/9 gets full. Gross margin signal skipped for 26/41, share signal skipped for ~22/41 (share tags sparse), current ratio may be <1 by design. |
| 4 | Quant Factor (669-675) | `rel_roe`, `rel_pe`; `NI` finite and >0 (Yahoo netIncomeToCommon, 2074) | 2: rel_roe>=1.35 & rel_pe<=1.00; 1: rel_roe>=1.10 & rel_pe<=1.20; 0 if rel_roe, rel_pe and positive NI exist | None | **DISTORT**: works from Yahoo numbers. ROE can be very high or negative because partners' capital is small or negative; NI to common may be missing for some. No SEC tag needed. |
| 5 | Ben Graham (632-639; `_graham_number` 445-451) | `eps` = Yahoo trailingEps; `bvps` = Yahoo bookValue; `price`; `curr` = Yahoo currentRatio or balance-sheet fallback (2095-2100) | 2: Graham no.>0, price<=Graham no., and (current ratio missing or >=1.5); 1: price<=1.25×Graham and (current ratio missing or >=1.2); 0: Graham number==0. `applicable = gnum>0` | None (negative/missing EPS or book makes gnum=0 and `_tier2` returns None) | **DISTORT**: current ratio is usually <1.5 for MLPs (working-capital deficit from distributions), so full pass is structurally rare. A missing current ratio is IGNORED (counts as OK), while a real low one fails. Missing book (negative equity) gives BLANK, not fail. |
| 6 | CAN SLIM (641-644) | `eps_g` (Yahoo); `pct_hi` = (price − 52w high)/52w high (2015-2022; 2274) | 2: eps_g>=15% & pct_hi>=-15%; 1: eps_g>=8% or pct_hi>=-10%; applicable if both exist | None | **WORKS**: 40/41 have 3y price history (723-751 rows). EPS growth exists via Yahoo. Distribution growth is not used. Price-based part is sound. |
| 7 | ROIC Spread (646-652; input app 1392-1401) | `roic_pct` = NOPAT/invested capital ×100; NOPAT = `z_ebit`×(1−tax); `z_ebit` = OperatingIncomeLoss (or pretax + interest model, 1271-1275); tax from IncomeTaxExpenseBenefit/pretax clipped 0-35% (1382-1385); invested = `eq_s` + debt − cash (1392-1401) | 2: spread (roic−9.5)>=10; 1: >=3; 0: <3; None if roic missing | None | **BLANK/BROKEN**: `eq_s` reads only StockholdersEquity / StockholdersEquityIncl. NCI (1258-1263) = present for 6 / 8 of 41. No partners' capital tag. That makes invested capital, and so `roic_pct`, blank for most. Needs `PartnersCapital` / `MembersEquity` added. Then high leverage usually fails on the spread rule. |
| 8 | Cash Conv (654-656; input 866-870) | `fcf_conv` = (SEC CFO if present else Yahoo FCF) / Yahoo netIncomeToCommon, only if NI>0 | 2: >=0.90; 1: >=0.70; 0: <0.70; None if not finite | None | **DISTORT (flattering)**: CFO, NI and assets exist for all 41. Heavy D&A makes CFO >> NI, so MLPs tend to earn 2 points by construction. Internally consistent, but not a quality signal in the same sense as for a corporation. |
| 9 | Margin Stab (658-660; input app 1227-1232) | `sec_margin_std` = std of OperatingIncomeLoss / revenue across up to 5 fiscal years; needs >=3 years with both | 2: <=2.5; 1: <=6.0; 0: >6.0; None if not finite | None | **WORKS / BLANK**: OperatingIncomeLoss 36/41 and revenue 36/41 (may not overlap 3 years for all). Volatile commodity margins usually fail. No partnership-specific code error. |
| 10 | Low Disrupt (699-704) | `mstd` (test 9), `de` (Yahoo D/E or SEC total debt/equity, 2046-2103), `rev_g` (Yahoo revenueGrowth clipped, 2069-2073) | 2: mstd<=3.0 & de<0.60 & rev_g>=-2%; 1: (mstd<=6.0) OR (de<0.80); applicable if all three exist | None | **WORKS (rule as written)**: usual MLP leverage makes the full pass rare. Note: the partial rule is an OR, so de<0.80 alone gives 1 point even with a wild margin history. Not a code bug but a rule to know. |
| 11 | Balance Sheet (733-746; inputs 2279-2282, 2286-2294) | `nd_ebitda` = (Yahoo totalDebt−totalCash)/Yahoo ebitda, or recomputed in `_score_nonfinancial` (871-879); `altman_z` from SEC (1277-1291) needs assets, current assets/liabilities, RetainedEarningsAccumulatedDeficit, Liabilities, StockholdersEquity, revenue, EBIT | 2: nd<=0.5 AND (Altman missing or >=3.0/3.5); 1: nd<=2.0; 0: nd>2.0; None if nd missing | None | **WORKS + LENIENT**: Altman Z is missing for ~38/41 (needs RetainedEarnings 3/41 and StockholdersEquity 6/41), and `_balance_sheet_test` line 741 treats a missing Altman as passing. So a partnership without Altman gets an easier full pass than a corporation with a low Z. Also depends on Yahoo ebitda/debt/cash being present. |
| 12 | Low SBC (662-667; input app 1234-1237) | `sec_sbc_ocf` = (ShareBasedCompensation or Allocated...) / OCF ×100, only if OCF>0 | 2: <=8%; 1: <=18%; 0: >18%; None if missing | None | **WORKS / BLANK**: SBC tag present 28/41. When absent the test is blank (not a pass or fail). Units-based comp is a different tag and is not read. |
| 13 | Momentum (617-619; input app 2258-2270) | `momentum_12_1` = Close[-21]/Close[-252]−1 from 3y history (needs >=252 rows) | 2: >=15%; 1: >=0%; 0: <0%; None if <252 rows | None | **WORKS**: 40/41 have enough history. Pure price, no partnership issue. ET-PI (1 row) is blank. |
| 14 | Accruals (621-623; input 1382-1388) | `accruals_ratio` = (latest NI − OCF) / average of last two years' Assets | 2: <=0.00; 1: <=0.05; 0: >0.05; None if missing | None | **DISTORT (flattering)**: Assets, NI, OCF present 41/41; two years of assets usually present. Heavy D&A pushes accruals strongly negative, so MLPs tend to score 2. Same bias as Cash Conv. |
| 15 | Beneish (625-630; input app 1409-1413; `calculate_beneish_m_score` 1611-1678) | M-score from 2 years of: revenue, receivables, gross profit or rev−COGS, current assets, PP&E, assets, D&A, SGA, current liabilities, long-term debt (derived from Liabilities−current liabilities when absent), NI, OCF (1639-1652) | 2: <=−2.22; 1: <=−1.78; 0: >−1.78; None if not finite | None | **BLANK mostly**: needs SGA (14/41), gross profit or COGS (15/41 + 21/41), receivables (30/41), Limabilities for debt derivation (28/41). Missing SGA is NaN inside the formula, so M is NaN and the test is blank. Whole market already has 5,046 of 6,496 blanks on this test. Not a false pass when blank. |
| 16 | Value + Quality (812-849) | Six bands, 2 pts each: book/market = 1/P/B (Yahoo P/B, 819-827); earnings yield = `sec_ebit` / (market cap + total debt − total cash) (828-834); F-score (835-837); `accruals_ratio` (837-839); `gp_assets_pct` (840-842); `ohlson_o` (843-845). Needs >=3 of 6 bands (846-847); 2 if total >= 70% of max, 1 if >= 40%, else 0 | None if fewer than 3 bands | None | **BROKEN for the frozen mix + BLANK**: 
- P/B is missing or NaN when Yahoo priceToBook is absent or book value <=0.
- `gp_assets_pct` needs GrossProfit 15/41 or revenue−COGS (~36/41 and 21/41) -> blank for many.
- Ohlson O needs Liabilities (28/41) or eq_s (6/41) plus current assets/liabilities (34/41) -> blank for ~13/41.
- F-score often partial (test 3).
- So the 3-6 bands used differ by filer; a partnership can score 2 on accruals + cash conv bias and a band or two, with the frozen mix's GP/assets and Ohlson O absent. That score is then shown inside a test named after the frozen mix.

## 5. The frozen four-signal method: where each signal is computed

`reports/decisions.md` freezes the method. It is the same four signals in
`tools/signals.py:44-51` (`FROZEN_MIX`: book/market, gross profit/assets,
accruals, Ohlson O, equal weight).

| Signal | App (display / live row) | Research panel (`tools/build_panel.py`, mid-cap shares rules) |
| --- | --- | --- |
| book/market | P/B from Yahoo `priceToBook` or market cap / balance-sheet equity (app 2046-2103); used as `1/pb` in `_value_quality_test` 819-827 and `scan_value_quality_rank` 4630-4690 | `bm = equity / mcap`, kept only if 0 < bm < 10 (933-936). Equity tags only StockholdersEquity / ...NCI / CommonStockholdersEquity (INSTANT 70-72); `fill_derived` (156-170) can fill equity = assets − liabilities if Liabilities is tagged. No PartnersCapital. |
| gross profit/assets | `gp_assets_pct` (app 1319-1328): GrossProfit, else revenue − (CostOfRevenue, CostOfGoodsAndServicesSold, CostOfGoodsSold), over Assets ×100 | `gpa = gp / assets` with `guard_signal("gpa", ...)`, band (-1, 2] (SIGNAL_BAND 391-405, 984). Note the panel's COST list also includes CostOfServices and a depreciation-excluded variant (DURATION 83-102); the app does not read those two. |
| accruals | `accruals_ratio` (app 1382-1388): (NI − OCF) / average of two years' Assets; displayed as `Accruals %` (app 2643-2644, 1345) | `accruals = (ni − cfo) / assets` (983); rows outside [-1, 1] are dropped (1035-1040). |
| Ohlson O | `ohlson_o` (app 1293-1314): needs assets, Liabilities (or assets − eq_s, 1264-1267), current assets, current liabilities, NI (2 years), OCF | `ohlson()` (362-386): needs assets, liab, current assets/liabilities, NI (2 years), CFO. |

Forward record: `_render_forward_record` (app 4180-4215) reads
`reports/alerts.csv`, written by `tools/score_alerts.py` from the scan alerts
(`.github/workflows/scheduled_scan.yml`). Those alerts come from the index scan
path. The index candidate lists still skip partnerships at 1501/1534/1583, so
adding partnerships at line 2050 alone will NOT put them in the index alerts
or the forward record. That is the right default: the frozen forward record
must not take names whose four signals are incomplete or not comparable.

## 6. Where test results are turned into lists, and where a name could land wrongly

1. `whole_market_leaders` (app 3123-3310):
   - per-test counts at 3140-3150: `passed = (pts >= 1).sum()`, `scored = pts.notna().sum()`. A blank is not a pass, good. The count "x of y had numbers needed" uses all rows, not applicable rows.
   - multi-test winners at 3153-3195: `keep = n_pass >= 2` (3160); columns says "Tests passed (of 16)" and "Tests scored (of 16)" (3182-3183); sort by raw passed count then composite (3174-3175). No minimum scored gate. Evidence above: 1,656 low-data names are in this list today. A partnership with 3-5 scored tests that passed 2 could top it.
   - leader tables call at 3199; overlap at 3251-3300 uses only names already in leader/method lists.
   - captions at 3372, 3390, 3412-3434: "of the 16 score tests", "top N of M that passed", "scored". These are false for an entity where a test is not applicable.
2. `get_top_passers_for_test` (3812-3830):
   - live scan path (3814-3820): `_pts` returns `0` for `None`.
   - whole-market CSV path (3821-3824): `fillna(0)` on the saved test column. A blank is not a passer. Good.
   - No status filter: a `Low Data` name can be ranked and shown as top passer of a test.
3. `LEADER_TESTS` (3861-3935) and `leader_tables` (3996-4086):
   - each leader test is a mean of percentile ranks (`_leader_pct` 3991-3994) with `skipna=False` (4016), so ALL parts must exist for a name to get a score. Missing data already excludes the name from that list (floor of 8 names at 4020). Good.
   - BUT price-only tests (Fama-French momentum, Low volatility, Near 52-week high, Low asset growth) will rank partnerships once added, because a price is all they need. That is a true reading; just keep the captions honest that this is a rank of today's list, not a 16-test pass.
   - tests using P/E, P/B, GP/Assets %, Ohlson O, Altman Z, Cash Conv %, Shareholder Yield %, F-score will simply skip a partnership with a blank part. Value + Quality's GP/Ohlson band problem does not enter these tables except via the six-signal rank and Value+Quality.
4. `render_test_leaders` (4438-4595): the "Data filled today" caption (4451-4456) and the per-test lists use `leader_tables(df)` where `df` is the live index scan (has `Test Breakdown` dict + raw columns). `F-Score (0-9)` / `Ohlson O` / `Altman Z` / `GP/Assets %` blank means excluded by `skipna=False`.
5. Six-signal ranking `scan_value_quality_rank` (4630-4690): `ok = sig[['bm','ey','gpa','f','oh']].dropna().index` plus accruals; each of the five must exist, so a partnership needs book/market, EBIT/EV, GP/assets, F-score and Ohlson O. Band fallbacks at 4655-4660: F-score is filled from the Piotroski 0/1/2 band × 4.5 when the real F-score is absent; accruals band fills a missing `Accruals %`. Both are non-blank only if the test point exists.
6. `value_quality_score` / `get_top_value_quality` (4598-4628, 5145-5290): seven checks; each missing number is None; "Too few checks" if fewer than 6 known (5265-5268). Only names with 4+ checks are listed. A partnership with 4 checks (e.g. P/B, P/E, accruals, F-score) can be listed with a verdict that compares 4-check names to 7-check names. That is a current display weakness, not a false pass.
7. `quality_v2` (app 1801-1875) and `apply_quality_status` (1886-1922): quality score is the mean of the parts present, needs >=3 parts. It can open a buy zone (`strong` at line 1915-1917). For partnerships, `Gross profit / assets` and `Piotroski F` parts may be missing, and the "shares" tag is limited (19/41 diluted, 5/41 common), so the score can rest on 3 parts. If partnerships are added, this score and the buy zone gate need the same applicability review.
8. Investor methods (`tools/investor_methods.py`): the module docstring (lines 3-8) promises that a missing number fails its check and is never filled in; `_checks` turns NaN into False (103-110), `_finish` sets Scored/Pass (84-90). Rank screens use `_row_mean(..., skipna=False)` (52-54). So missing data keeps a name out of multi-input ranks or fails a filter check. Two things to watch:
   - Some screens count a name as `Scored` with partial inputs (e.g. `buffett` 133-153 requires only price, ROE, fair value; `cramer` 226-248 requires price and (PEG or off-high); `oneil` 305-330 requires price, growth, ROE, 200-DMA). A partnership with those can appear in that method's table with 2-3 of 5 checks false. The Pass flag is still false.
   - Single-input rank screens (`shareholder_yield`, `low_volatility`, `piotroski`, `fama_french value`) will include a partnership if the one number exists. `greenblatt` (273-292) needs EV/EBIT and GP/Assets (both blank for many partnerships), `piotroski` needs F-score and P/B, so those stay blank when missing.
   - `investor_methods.py:detail` text says "a missing number fails its check"; that is true for filter checks and false for `_leader_pct` rank screens where blanks are simply not ranked. True in effect: not listed.
9. `render_whole_market_scan` captions (3351-3390) and `reports/whole_market.md` (generated by `whole_market.py:331-392`): line 350 says missing names are "a partnership the scan skips"; line 386 says the test columns are 0/1/2; blank "when the test had no evidence". If partnerships are added, both statements need to change (skipped -> not applicable where appropriate; blank = no data OR not applicable unless the mask is saved).
10. `tools/data_check.py:check_whole_market` (606-668): checks that every test column holds only 0/1/2 and blank allowed; the score is 0-100. It does not check applicability or minimum scored. If a mask is added, extend this check so an inapplicable test cannot carry a number and a blank in an applicable test is still allowed as missing.

## 7. Recommended gate design (not implemented)

The goal: a partnership may carry a test result only for tests that are
defined for it; a test that does not apply is "not applicable", not "failed"
and not "passed"; and it must not be ranked against corporations on counts
that assume 16 applicable tests.

### A. Decide per-test applicability for partnerships (owner decision)

From the code map and tag counts, the honest split is:

- **Tests that work for a partnership as written** (price or tags present for most):
  Momentum (13), CAN SLIM (6, with the EPS-growth caveat), Margin Stab (9),
  Low SBC (12), Low Disrupt (10, high-leverage rule), Balance Sheet (11),
  Buffett Moat (1, capped moat count), Quant Factor (4, ROE/PE).
- **Tests that can work after a tag fix (add partners' capital and partnership unit tags, not a scoring change)**:
  ROIC Spread (7) and the equity-based parts of Value + Quality (16) and
  Piotroski (3). Fix is in `fetch_sec_xbrl_metrics`: add
  `PartnersCapital`, `PartnersCapitalIncludingPortionAttributableToNoncontrollingInterest`,
  `MembersEquity` to `eq_s` (1258-1263) and to `invested` (1392-1401);
  add `WeightedAverageLimitedPartnershipUnitsOutstanding` /
  `LimitedPartnersCapitalAccountUnitsOutstanding` to the share and
  dilution series (1239-1243); for distributions, add
  `DistributionMadeToLimitedPartnerCashDistributionsPaid` etc. (1354-1365,
  shareholder yield) if that column is meant to cover partnerships.
  Do NOT treat `PartnersCapital` as ordinary equity without saying so: for an
  MLP, partners' capital is the equity of the partnership and ROE/P/B use it.
- **Tests to mark not applicable for partnerships (or fix the rule first)**:
  - Beneish (15): built from corporate accrual/manipulation inputs (SGA,
    receivables, gross profit); mostly blank; not a partnership screen. Mark
    not applicable rather than blank-missing so it does not lower coverage.
  - Piotroski (3): until the app score is rescaled to 9 or computed as a share
    of evaluated signals, and until gross-margin/units signals are mapped.
  - Value + Quality (16) frozen-mix bands (GP/assets, Ohlson O, book/market):
    cannot score the frozen four-signal mix when two of the four are missing.
    Either require all four frozen signals (for the frozen mix) or mark the
    band not applicable. Do not let a 3-band score speak for the frozen mix.
  - Ben Graham (5) and GARP (2): rules built on current ratio >=1.5 and PE/EPS
    growth; either mark not applicable or keep with the current-ratio caveat.
    At minimum fix the `peg` missing-is-OK leniency (682-683).
  - Balance Sheet (11): fix the leniency that treats missing Altman Z as a pass
    (741) before giving it to partnerships wholesale.
  - Cash Conv (8) and Accruals (14): mechanically fine but D&A-biased for
    MLPs; if kept, the caption must say the test rewards heavy non-cash charges;
    if the owner wants "no readings they do not belong in", mark them not
    applicable for partnerships or score them only inside an MLP-specific list.

### B. Where the gate must sit (exact code sites)

1. **`tools/scoring.py`** (the single source of truth):
   - Add a partnership flag/path. Present `Fundamentals` has no entity type.
     Add a field (e.g. `is_partnership: bool = False`) filled by
     `_cached_audit_ticker` (app 2295-2333) from the recorded entity type.
   - In `_score_nonfinancial` (852-923) / `_common_tests` (596-708), for each
     test that is not applicable set `tests[name] = None` AND record it in a
     new `applicable_tests` list/set on the branch result (do not use 0, and do
     not use plain `None` for both missing and inapplicable).
   - In `score_stock` (925-945): compute `scored_weight` and `total_weight` over
     **applicable** tests only (weights of inapplicable tests removed), so the
     evidence haircut does not punish "not applicable". Change
     `MIN_SCORED_TESTS` gate (996-1004) to a share of applicable tests (keep 9
     of 16 for corporations; for a partnership with, say, 10 applicable tests,
     require at least 6, or the same 56% share). `Status` must say
     "Low Data (n/m applicable tests)".
   - `ScoreResult.test_summary` (354): report `n/m applicable` or keep the
     0/1/2 line but add an `applicable` count and a `not_applicable` count so
     `Test Record` cannot read like 16 were failed.
2. **`android_scanner_app.py`**:
   - `_cached_audit_ticker` 2050-2051: replace the hard return for the chosen
     entity classes. Keep AMJB out by CIK/quoteType (ETN, CIK 19617 = JPM),
     not by removing the MLP word from the regex. Record `Entity Type`
     ("Partnership" / "Corporation" / "Fund") on the returned row.
   - Record the mask on the row next to `Test Breakdown` (2691): add
     `Test Applicability` (dict) or `Applicable Tests` (list). The CSV flatten
     drops dict columns, so also add scalar columns (see C).
   - `whole_market_leaders` (3123-3310):
     - Replace the fixed 16 denominators (3160-3195, 3182-3183, captions
       3372/3390) with applicable counts.
     - Require a coverage floor before a name enters the multi-test winners
       (e.g. `scored >= MIN_SCORED_TESTS`, or `scored / applicable >= 56%`) and
       sort by pass share or keep the pass count plus the floor. This also
       fixes the current issue where 1,656 low-data names (and 10/10 names)
       top the list.
     - For the per-test tab (3140-3150, 3412-3434), count `scored` only among
       names for which the test is applicable, and say "x of y applicable
       names".
   - `get_top_passers_for_test` (3812-3830): exclude (or label) a name whose
     status is `Low Data`; for the whole-market path, a blank stays 0 for pass
     detection (fine) but skip inapplicable names from the test's candidate
     set.
   - `leader_tables` (3996-4086): `skipna=False` already prevents a missing
     part from entering; add a check that a part which is not applicable for
     the entity class is not treated as a ranked number. No other change is
     needed for the "all parts required" behavior.
   - `scan_value_quality_rank` (4630-4690): keep the require-all-five gate.
     Do not use the 0/1/2 band fallback for a partnership's F-score when the
     band was earned from a partial set of signals.
   - `quality_v2` / `apply_quality_status` (1801-1922): count parts against
     applicable parts; a partnership with 3 of 3 corporate parts should not get
     a buy zone from a 3-of-5 score. At minimum raise the parts threshold or
     exclude partnerships from the `strong` buy-zone branch.
   - Captions: 6927 ("Excludes K-1 Partnerships") and `reports/whole_market.md`
     350/386, plus panel captions, must match the real rule after the change.
3. **`tools/whole_market.py`**:
   - `flatten` (88-121): write scalar columns that survive CSV:
     `Entity Type`, `Applicable Tests` (count), and either
     `Applicable: <test>` booleans for all 16 or one `Test Applicability`
     list/JSON string. Without this the saved CSV cannot tell "not applicable"
     from "no data" (both are blank).
   - `write_report` (331-392): update the "0, 1 or 2; blank when no evidence"
     and "partnership the scan skips" lines.
   - `_check` (395-470) and `read_parts`/`merge`: keep the new columns; extend
     the hand-worked cases to prove an inapplicable test is blank and is
     excluded from the applicable count.
4. **`tools/data_check.py:check_whole_market` (606-668)**:
   - Validate the mask: an inapplicable test cell is blank; no inapplicable
     test carries 0/1/2; every saved row has an applicable count; the
     "of 16" labels in reports match the counts.
5. **Research freeze / forward record**:
   - Do not change `tools/build_panel.py`, `signals.py` or the backtest. The
     freeze in `reports/decisions.md` is unchanged. If partnerships are ever
     wanted in the research panel, add `PartnersCapital` etc. to `INSTANT`
     (main 65-72) and the partnership distribution tags to `DURATION`
     (83-102), rebuild as data quality, and say so; that is not a new search.
   - Keep partnership names out of the index alerts / forward record until
     the frozen four signals are complete for them and the owner decides they
     belong in that record. Today the index path skips them at 1501/1534/1583,
     so this is already the behavior.

### C. Minimum saved fields to make the gate work after a CSV round-trip

`Test: <name>` numeric columns (as today, blank when missing OR not
applicable) PLUS at least:
- `Entity Type` (text: Corporation / Partnership / Financial / Fund ...),
- `Applicable Tests` (int, e.g. 10 of 16),
- `Test Applicable: <name>` (boolean) OR `Inapplicable Tests` (text list).

Boolean per-test columns are the safest for the CSV round trip and for
`data_check.py`; the count alone cannot tell which two names are inapplicable.

## 8. What the owner still has to decide

1. Which of the 41 names enter the scan: the 40 with Yahoo data, or exclude
   funds/ETNs (UGA, AMJB, ET-PI has 1 day of history). AMJB must stay out for
   the JPM CIK reason, not the LP name.
2. The partnership applicability list (Section 7A). My recommendation: mark
   Beneish, the frozen-mix bands of Value + Quality (until GP/Ohlson/bm are
   computable), and the current unrescaled Piotroski as not applicable first;
   add `PartnersCapital` tags so ROIC Spread, P/B, GP/assets and Ohlson O become
   computable; then re-check which tests still make sense (Cash Conv/Accruals
   are D&A-biased; Ben Graham/GARP rules were written for corporations).
3. Whether the index-scanned alerts / forward record ever include
   partnerships. Default: no; whole-market view only.

## 9. Files and evidence used

- `android_scanner_app.py` (line sites listed above).
- `tools/scoring.py` (test rules, weights, score assembly).
- `tools/whole_market.py` (flatten, report, checks).
- `tools/build_panel.py`, `tools/signals.py` (frozen mix definitions).
- `tools/investor_methods.py` (screens and Scored/Pass behavior).
- `data/whole_market_scan.csv.gz` (6,496 rows; counts in Sections 2 and 6).
- `scratch/listed_probe.json` (41 skipped partnership names) and
  `cache/facts_<cik>.json` (tag counts in Section 3).
- Not touched: `scratch/partnership_probe.py`, `scratch/partnership_raw.json`,
  `scratch/massive_test.json` (owned by sibling workers).
