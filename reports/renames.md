# Ticker renames: confirmed changes and missing price files

Updated 2026-12-16 after the membership cleanup.

**32 tickers** in `sp500_membership.csv` have no saved price file. **15** of them
have a membership spell in 2010-2025: BMC, CBE, CEPH, EK, GR, KFT, MEE, MOLX,
NOVL, NYX, PTV, SAI, SLE, TLAB and WFR. The other 17 left the index before July
2010. Most of the 32 went bankrupt, were bought, or left the exchange.

Some of the 32 are not missing data: the company stayed and the ticker changed,
and the price file is saved under the new name. This note lists the changes we
could confirm, and the ones we could not.

A change is on the list only when all three of these are true:

1. A company filing, an exchange notice or a company release states the change.
2. The new ticker has a saved price file in `cache/`.
3. The new file covers the years of the old membership spell.

A wrong map is worse than a missing year. Two famous changes are therefore left
out on purpose (see below).

## Confirmed changes

| Old | New | First day | Years the new file covers | Source |
|---|---|---|---|---|
| ADS | BFH | 2022-04-04 | 2013-2020 (all of the spell) | Bread Financial 10-K |
| COG | CTRA | 2021-10-04 | 2010-2026 | Coterra 8-K, 1 Oct 2021 |
| FBHS | FBIN | 2022-12-15 | 2016-2022 (all of the spell) | Fortune Brands FAQ and 8-K |
| GPS | GAP | 2024-08-22 | 2011-2022 | Gap release, 8 Aug 2024 |
| HFC | DINO | 2022-03-15 | 2018-2021 (all of the spell) | HF Sinclair 8-K |
| KFT | MDLZ | 2012-10-02 | 2009-2012 | Mondelez spin-off page |
| RE | EG | 2023-07-10 | 2017-2026 | Everest release, 18 May 2023 |
| SAI | LDOS | 2013-09-30 | 2009-2013 (all of the spell) | SAIC 8-K, 9 Sep 2013 |
| TSO | ANDV | 2017-08-01 | 2010-2018 (Marathon bought Andeavor in 2018) | Tesoro release, 1 Jun 2017 |
| UA | UAA | 2016-12-07 | 2014-2022 (Class A only) | Under Armour 8-K, 28 Nov 2016 |
| WLTW | WTW | 2022-01-10 | 2016-2022 (all of the spell) | WTW release, 7 Jan 2022 |

Every source link is in `data/ticker_changes.csv`, one row per change.

`UA` is the Class A share, which moved to `UAA` in December 2016. The Class C
share is a separate line in the index and is not part of this map.

On 2026-12-16, 20 old-ticker rows were removed from `sp500_membership.csv`
because the current or successor ticker row already covered the same company
spell. Some of the old tickers in the table above (COG, RE, TSO and WLTW) were
in that removed set. `data/ticker_changes.csv` keeps the confirmed mappings for
tools that still call `replacement()` or `resolve()`.

## Real changes we reject, and why

| Old | New | Why it is not on the list |
|---|---|---|
| ACE | CB | CB was the ticker of Chubb Corporation before 2016. Prices for CB before January 2016 belong to a different company, and all of ACE's spell is before that date |
| TYC | JCI | JCI was the ticker of Johnson Controls before the 2016 merger. Old JCI prices are not Tyco prices, and all of TYC's spell is before the change |
| VIAB | PARA | The PARAP file starts in February 2021; the VIAB spell ends in December 2019, so no year overlaps |
| WYN | TNL | TNL starts in 2011 but the WYN spell starts in 2000, so most years would still be missing |
| EK | KODK | Kodak left the index in 2010 and came back as KODK. We have no KODK price file |
| YHOO | AABA | Yahoo became Altaba, then closed. We have no AABA price file |

## What is still missing

The 32 membership tickers without a price file are: ABK, ABS, BMC, BS, CBE,
CEPH, CFC, DJ, EK, FNM, FRE, GLK, GR, KFT, KSE, LEH, MEE, MOLX, NCC, NOVL, NYX,
PTV, QTRN, RX, SAI, SBL, SLE, SLR, SMS, TLAB, TRB and WFR.

For the 15 with a spell in 2010-2025, the fix is either a delisted-price source
or, where a confirmed successor's file covers the spell, the rename map. No
free complete 2018-2025 delisted price source is available.

## Membership cleanup

The earlier version of this report found that `sp500_membership.csv` marked
some dead companies as current members: COG, RE, TSO and others ended on the
build-date stamp, while the successor tickers still traded. That is fixed. The
20 duplicate old-ticker rows and the 3 stale end dates were corrected in
`sp500_membership.csv` on 2026-12-16; July 2019 now has 505 members, not 524.
`reports/membership_dates.md` and `reports/pit_rebuild_check.md` record the
cleanup.

## How to use it

```python
from tools.ticker_map import replacement, resolve, change_date

resolve("COG")        # "CTRA"
replacement("LEH")    # None, because Lehman did not change its ticker
change_date("COG")    # "2021-10-04", the first day CTRA traded
```

Use the new ticker's prices only from the change date, and stop a spell at that
date when the old ticker also has rows.
