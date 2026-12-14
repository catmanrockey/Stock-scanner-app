# Free source tests, and what each one actually returned

Every line below comes from a request made on 2026-12-13. A source is judged on
what it returned, not on what its page promises.

## Prices for names that have left the index

| Source | Test | Result |
|---|---|---|
| Stooq bulk CSV | `stooq.com/q/d/l/?s=aapl.us&i=d`, `celg.us`, `chk.us` | **Blocked.** Each answer was a browser check ("This site requires JavaScript to verify your browser"), 796 bytes. The saved file for the Dow from the same site holds a "No data" row, so the site returned nothing for the Dow either |
| Stooq bulk archive, saved by a browser | `d_us_txt.zip`, 631,549,972 bytes, 13,521 files | **Holds live symbols only.** Every one of 300 sampled files ends in 2026. Of our 47 missing names, 2 are present: PCL starts in 2025 (a reused ticker, the member left in 2016) and SATS holds 38 rows. EK, ABK and CFC are absent. So the archive cannot fill the 47 |
| Tiingo free plan | worker asked for all 47 missing names | **404 for all 47.** They are listed in `cache/tiingo_bad.txt`. The free plan does not serve delisted symbols, so the hourly job cannot close this gap |
| Massive (Polygon) free key | `v2/aggs` for 2023-01, 2024-01, 2026-12 | **Recent dates only.** 2023 and 2024 return 403 "Your plan doesn't include this data timeframe"; 2026-12 returns data. The plan holds about two years, so it cannot fill 2010-2025 |
| Massive reference | `v3/reference/tickers/EK`, `CBE`, `CFC` | **404.** The key does not know long-delisted symbols, so it cannot name the 47 either |
| Free S&P 500 archive | 12.3M rows, 1,896 tickers | **Works, but does not hold the 47.** It filled 2 names (BBBY, RAD) and cross-checked 719 |
| MarketParquet | free sample | Last 365 days only |
| Kaggle Arandkei | page | CC BY 4.0, but a Kaggle account is needed to download |

**Conclusion:** no source we can reach for free holds daily history for those 47
names. The honest next step is a paid archive or a manual download with an
account, not another free API.

## CIKs that have no fundamentals

40 membership rows point at a CIK with no companyfacts file. Each one was tested:

| CIK | Submissions endpoint | companyfacts endpoint | Name |
|---|---|---|---|
| 1022658 | 200 | 404 | AETNA HOLDINGS INC |
| 918192 | 200 | 404 | AK STEEL CORP |
| 1496678 | 200 | 404 | Dayforce Corp |
| 1672099 | 200 | 404 | Family Dollar Holdings, Inc. |

So the filer exists at the SEC, but the SEC publishes no XBRL fact set for it.
A holding company made for an acquisition is one cause; a filer that stopped
filing XBRL is another. The operating company can sit under a different number:
Aetna Inc (1122304) is the operating filer; its 10 annual reports 2009-2018 sit in the SEC quarterly XBRL dumps, not in companyfacts, which answers 404 for a company that has left the index. (896159 is Chubb, an earlier note in this file was wrong.)

A name match is needed to find that number, and the free tools tried did not
give a reliable one:

- EDGAR company search returns many namesakes and did not list 1122304 for
  "AETNA";
- EDGAR full-text search returns filing-level hits, mostly the same CIK;
- today's ticker file has no entry for a delisted name.

`tools/fix_holding_ciks.py` holds the method and the coverage test. It repaired
0 of 40 rows because the candidate list never held the right company. The tool
is kept so the work is not repeated from scratch.
