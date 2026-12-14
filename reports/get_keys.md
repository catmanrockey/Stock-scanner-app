# How to get the one free key, step by step

Checked 2026-12-14. This is a personal research tool, so a free account is
enough. No card is needed for anything on this page.

## 1. The Nasdaq Data Link key (free, gives the 1962-2018 price archive)

Why we want it: the WIKI price table holds 3,199 US tickers from 1962 to
2018-03-27, including about 728 companies that later left the market. Yahoo,
Nasdaq and Tiingo cannot give us those names. The table is frozen, so one
download is all we ever need.

Steps:

1. Open <https://data.nasdaq.com/sign-up>.
2. Fill the form: name, email, password. Choose **Personal** as the purpose.
   No card, no company details.
3. Confirm the email if the form asks for it.
4. Open <https://data.nasdaq.com/account/api>. The page shows your **API key**,
   a long string of letters and numbers.
5. Copy it. Do **not** paste it in this chat, in a file, or in a command.
6. In Freebuff, open **Settings → Project settings → Secrets**. Add a secret:
   - Name: `NASDAQ_DATA_LINK_KEY`
   - Value: the key you copied.
7. Tell me that the secret is saved. I will run the import.

The secret reaches my commands from the next message onward. I never write the
value to a file.

### If the WIKI table is gone from that site

Nasdaq stopped maintaining WIKI in April 2018 and has removed some free data
since. If `WIKI/PRICES` answers an error, the same table is on Kaggle
(<https://www.kaggle.com/datasets/marketneutral/quandl-wiki-prices-us-equites>,
463 MB, one parquet file). That route needs a Kaggle account and a token file
instead of an API key. Say so and I will write that importer instead.

## 2. What is already saved

| Secret | State | Used for |
|---|---|---|
| `TIINGO_API_KEY` | saved | Delisted prices, 396 of 873 names still to fetch |
| `TWELVEDATA_API_KEY` | saved | Fourth price source |

No other key is needed to finish the free work. The SEC needs no account; it
only asks for a name and an email in the request header, which the tools send.

## 3. What a key cannot buy

- **Delisting returns.** No retail vendor sells them.
- **Borrow and short availability.** Same.
- **Pre-2009 XBRL.** The SEC data sets start at 2009 Q2.

## 4. What the import will do, once the key is saved

1. Ask for the whole WIKI table in one export call.
2. Save one price file per ticker that the panel needs and has no price for.
3. Rebuild the panel and run `data_check`. The count of missing names goes in
   `reports/missing_prices.md`.
