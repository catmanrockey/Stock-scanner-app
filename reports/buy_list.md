# What to buy, what it costs, and how long the copy takes

Checked 2026-12-13 against each vendor's own page; the missing-name count was
rechecked on 2026-12-14. Prices are USD.

## 1. What we are missing

| Gap | Size today | What closes it |
|---|---|---|
| S&P 500 names with no price file | 38 with no row (37 after the KFT to MDLZ rename), 47 of the 881 with no file | A delisted-inclusive US price archive |
| S&P 600 history with no CIK | 1,056 of 1,685 spells | Free SEC name matching, not a purchase |
| Point-in-time fundamentals for the whole market | 6,776 of 8,244 member-years have a row (82%) | A vendor with as-reported vintages |
| Delisting returns | 212 members have no panel row (131 of them could have one) | CRSP-style field; not sold to retail |
| Membership history for the 400 and 600 | free archive | Already free |

## 2. The options, with the price each one really costs

| Vendor and plan | Price | What you get | Keep after cancel? |
|---|---|---|---|
| **MarketParquet Complete Archive** | **$79 once** | 6,777 daily stock files, 2000-2026, delisted included, about 1.2 GB | **Yes, perpetual** |
| Sharadar direct, Prices, full history | $299/yr ($39/mo) | 21,000+ active and delisted tickers, 1997- | Annual plan: yes |
| Sharadar direct, Fundamentals, full history | $399/yr ($39/mo) | SF1 tables, 16,000 companies, as-reported and restated | Annual plan: yes |
| **Sharadar direct, Bundle, full history** | **$499/yr ($69/mo)** | Both of the above | **Annual plan: yes** |
| Nasdaq Data Link: Sharadar SEP / SF1 / bundle | Price hidden until login | Same tables, hosted by Nasdaq | Terms are term-limited |
| EODHD ALL-IN-ONE | $99.99/mo, $999.90/yr | Prices and fundamentals, 30+ years | Personal use, private copy |
| EODHD EOD Historical All-World | $19.99/mo | Prices only, delisted included | Personal use, private copy |
| Polygon Stocks Advanced | $199/mo, $1,920/yr | 20+ years, flat files by S3 | Not clearly stated |
| Polygon Stocks Developer | $79/mo | 10 years, flat files | Not clearly stated |
| Tiingo Power | $30/mo | Prices, delisted that were not recycled | **No: must delete on cancel** |
| Alpha Vantage Premium | $49.99/mo (75 calls a minute) | Daily history, no S3 bulk | Premium is term-limited |

Two traps in that table:

- **Tiingo cannot be the keeper.** Their terms say paid data must be deleted after the
  plan ends. A download you must delete is not a copy.
- **Nasdaq Data Link does not show its Sharadar price without a login.** Sharadar's
  own site sells the same tables at $499 a year for the full bundle, so buy direct
  and keep the terms that allow an annual buyer to hold a copy.

## 3. The cheapest way to own everything we need

| Pick | Cost, year one | What it fixes |
|---|---|---|
| **MarketParquet $79 + Sharadar Fundamentals $399** | **$478** | All US prices with delisted names to 2007-2012, plus as-reported fundamentals |
| **Sharadar Bundle, annual, full history** | **$499** | The same, one vendor, one licence, prices back to 1997 |
| MarketParquet alone | $79 | Prices only: closes the 38 missing names (37 after the rename), not the fundamentals gap |

**Buy the $499 annual bundle, or the $478 pair if the fundamentals gap matters more
than pre-2007 prices.** One year, one payment, then cancel. Both allow a retained
copy; a monthly plan does not (Sharadar asks for deletion within 30 days unless you
paid for a full year).

## 4. Discounts that exist, and what does not

| Offer | What it is |
|---|---|
| EODHD student rate | 50% off for 12 months, after you email proof of enrolment |
| Alpha Vantage open-source or education | Free unlimited calls for a verified project, not a paid-plan discount |
| MarketParquet | No public coupon found |
| Sharadar, Polygon, Tiingo | No public coupon found |
| Annual billing | Two months free against monthly on Sharadar and Polygon |

No public "Black Friday" or GitHub code could be confirmed for the four vendors that
matter. Ask sales for an academic or non-profit rate in writing before you pay; a
one-line email is the only discount lever that is actually available on the $499 plan.

## 5. How long the copy takes

This machine downloads at **235 MB/s**, measured today, so file size is not the
bottleneck. The vendor's request limit is.

| Vendor | Data size | What limits it | Time to a full local copy |
|---|---|---|---|
| MarketParquet | 1.2 GB, 6,777 files | Manifest returns 400 files a call; 600 requests a minute | **about 20 minutes** |
| Sharadar Bundle | 538 MB fundamentals ZIP plus price tables | Whole-table export, no paging needed | **1 to 3 hours** |
| Polygon Advanced | 5,800 daily S3 files | S3 listing, no low cap | **about 1 hour** |
| Tiingo Power | about 3 GB | 10,000 requests an hour, one request a ticker | **about 3 hours**, then delete |
| EODHD ALL-IN-ONE | about 3 GB | Bulk is one date per call at 100 calls; 100,000 calls a day | **about 6 days** |

Storage after import: about 8 to 10 GB for prices and fundamentals. This workspace has
26 GB free but a 4 GiB checkpoint limit, so the vendor dumps must stay outside git and
outside the checkpointed folder. Import only the tickers the panel uses, as now.

## 6. Day-of-purchase plan

1. Buy the annual plan. Keep the receipt: it is the licence proof you need to keep the copy.
2. Download the bulk files to a folder outside the repo.
3. Run `tools/import_stooq_bulk.py`-style import for the vendor layout; write one
   importer per vendor, since each has its own columns.
4. Rebuild the panel and the whole report chain (about 25 minutes).
5. Cancel and delete nothing. The annual plan allows the copy.

Total: half a day of work, one payment, and the 38 missing names (37 after the
rename) plus the
fundamentals vintage gap close together.

## 7. What money does not fix

- **Delisting returns.** Neither Sharadar nor MarketParquet sells the CRSP delisting
  field. The -30% bound in `reports/sensitivity.md` stays an estimate.
- **Borrow and short availability.** No retail vendor sells it.
- **Pre-2007 delisted names for MarketParquet.** Their page says coverage starts in
  2007 and gets fuller from 2012. Sharadar goes back to 1997.
