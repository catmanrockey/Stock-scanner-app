# How to get the old price file, step by step

Checked 2026-12-15. This is a personal research tool, so a free account is
enough. No card is needed for anything on this page. Do the steps on your phone.

You have two routes. Try route A first. If the email never arrives, use route B.

## Route A: the Nasdaq Data Link key

1. Open <https://data.nasdaq.com/sign-up>.
2. Fill the form: name, email, password. Choose **Individual** or **Personal** as
   the purpose. No company details, no card.
3. Open your email and confirm the address. If no mail comes, look in the spam
   folder. If it is still missing after 10 minutes, go to route B.
4. Open <https://data.nasdaq.com/account/api>. The page shows your **API key**, a
   long string of letters and numbers.
5. Copy the key. Do **not** paste it in this chat, in a file, or in a command.
6. In Freebuff, open **Settings → Project settings → Secrets**. Add a secret:
   - Name: `NASDAQ_DATA_LINK_KEY`
   - Value: the key you copied.
7. Tell me that the secret is saved. I test it with one request, then run the
   import.

The secret reaches my commands from the next message onward. I never write the
value to a file.

### What happens if the key does not open the table

The WIKI price table stopped updating in March 2018, and Nasdaq has removed some
free data since. One test request shows which case we are in:

- **It returns rows:** I download the whole table (about 650 MB), save one price
  file a ticker, fill the old names, and rebuild. Nothing else is needed.
- **It answers 403 or "not entitled":** the key works but the table is closed to
  the free plan. Then use route B with the same account work already done.

## Route B: the Kaggle copy, with a token

The same WIKI table is on Kaggle, 1.8 GB, one CSV, free. Kaggle holds the file,
so a Kaggle token is all I need. I download it in my workspace, not on your phone.

1. Open <https://www.kaggle.com/account/login> and make a free account. Sign in
   with Google or with an email and a password.
2. Open <https://www.kaggle.com/settings>. Find the **API** section.
3. Press **Create New Token**. The site downloads a file called `kaggle.json` to
   your phone.
4. Open that file in any text viewer. It holds two values:
   - `username`
   - `key`
5. In Freebuff, open **Settings → Project settings → Secrets**. Add two secrets:
   - Name: `KAGGLE_USERNAME`, value: the `username` value.
   - Name: `KAGGLE_KEY`, value: the `key` value.
6. Tell me that both secrets are saved. I download the file and run the import.

Some Kaggle datasets ask for phone verification before a download. If my first
request is refused, the message will say so, and the fix is one step on your
Kaggle account page.

## What the import will do, once a key is saved

1. Read the whole table in one pass.
2. Keep the split-adjusted close a day for every ticker the screen or the
   research panel needs and has no price for.
3. Write those closes to `data/wide_prices.parquet` with source `nasdaq_wiki` or
   `kaggle_wiki`, then rebuild `data/wide_prices_summary.csv`.
4. Rebuild the screen and the panel, and run the checks. The new counts go in
   `reports/wide_screen.md` and `reports/missing_prices.md`.

A price file that already exists is never overwritten, and a close that is newer
than the saved one wins.

## What is already saved

| Secret | State | Used for |
|---|---|---|
| `TIINGO_API_KEY` | saved | Delisted prices, 396 of 873 names still to fetch |
| `TWELVEDATA_API_KEY` | saved | Fourth price source |
| `NASDAQ_DATA_LINK_KEY` | not saved | The 1962-2018 price archive |
| `KAGGLE_USERNAME`, `KAGGLE_KEY` | **saved 2026-12-15** | The same archive, from the Kaggle copy. The import wrote 603 price files |

No other key is needed to finish the free work. The SEC needs no account; it
only asks for a name and an email in the request header, which the tools send.

## What a key cannot buy

- **Delisting returns.** No retail vendor sells them.
- **Borrow and short availability.** Same.
- **Pre-2009 XBRL.** The SEC data sets start at 2009 Q2.
