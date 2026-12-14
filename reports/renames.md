# Ticker renames: 11 of the missing price files are explained

Tickers in `sp500_membership.csv` have no saved price file. Some of them are
not missing data at all. The company stayed, but the ticker changed, and the
price file is saved under the new name. This note lists the changes we could
confirm, and the ones we could not.

The counts in the reports use different denominators and different dates: this
page counted every member ticker without a price file on 2026-12-13, while the
47 in `reports/factor_lab.md` counts only the members that left the index. On
2026-12-14 the same count over `sp500_membership.csv` and `cache/` gives **47**,
so read the dated number, not the older 60.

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

## Real changes we reject, and why

| Old | New | Why it is not on the list |
|---|---|---|
| ACE | CB | CB was the ticker of Chubb Corporation before 2016. Prices for CB before January 2016 belong to a different company, and all of ACE's spell is before that date |
| TYC | JCI | JCI was the ticker of Johnson Controls before the 2016 merger. Old JCI prices are not Tyco prices, and all of TYC's spell is before the change |
| VIAB | PARA | The PARAP file starts in February 2021; the VIAB spell ends in December 2019, so no year overlaps |
| WYN | TNL | TNL starts in 2011 but the WYN spell starts in 2000, so most years would still be missing |
| UA-C | UA | The company uses UA for Class C, but we have no saved price file for UA |
| EK | KODK | Kodak left the index in 2010 and came back as KODK. We have no KODK price file |
| YHOO | AABA | Yahoo became Altaba, then closed. We have no AABA price file |

## What is still missing

47 tickers remain without a price file. (The 60 in the title and the 49 below
were counted on 2026-12-13, before 13 of them gained a file.) Most went bankrupt,
were bought, or left
the exchange:

- Bankrupt or wound up: ABK, BBBY, CFC, LEH, RAD, TRB, WIN, WFR.
- Bought by another company: ABS, BMC, BS, CBE, CEPH, DJ, GLK, GR, KSE, MEE,
  MOLX, NOVL, NYX, PCL, PTV, QTRN, RX, SBL, SLE, SLR, SMS, TLAB, TWX, WB, WFM,
  XL, XTO.
- Still listed, but with no saved price file: IGT, SATS, WLP (now ELV), NCC,
  JOYG, FNM, FRE, ACE, TYC, UA-C, VIAB, WYN, YHOO, EK.
  For these the fix is a price download under the current symbol, not a rename.

## A membership problem this work found

`sp500_membership.csv` marks some dead companies as current members. COG, RE and
TSO end on 2026-12-12, but Coterra, Everest Group and Andeavor are the names that
trade today. WLP, NCC, JOYG, SATS and UA-C have the same shape. The map above
does not change the membership list; the panel builder clips a spell at the
change date (`tools/build_panel.py`, the `change_date` block), so the same
company is not counted twice under two tickers.

## How to use it

```python
from tools.ticker_map import replacement, resolve, change_date

resolve("COG")        # "CTRA"
replacement("LEH")    # None, because Lehman did not change its ticker
change_date("COG")    # "2021-10-04", the first day CTRA traded
```

Use the new ticker's prices only from the change date, and stop a spell at that
date when the old ticker also has rows.
