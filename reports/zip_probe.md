# Zip probe

Source: `d_us_txt.zip`

| Item | Count |
| --- | ---: |
| Text files read | 13,507 |
| Files that are one of our 6,597 tickers | 5,260 |
| Files that are not in our screen | 8,240 |
| Blank cells the archive can fill | 32 |
| Priced cells where the archive is newer | 0 |
| Priced cells where our close is as new or newer | 5,179 |

Latest close in the archive: 2026-12-11 (BRRR).

## First blank cells the archive can fill

| Ticker | Close | Date | Sessions |
| --- | ---: | --- | ---: |
| AGM-A | 119.98 | 2026-12-08 | 2277 |
| ALISR | 0.65 | 2026-12-10 | 189 |
| ALISU | 7.01 | 2026-12-10 | 41 |
| BF-A | 29.71 | 2026-12-11 | 4099 |
| BH-A | 2,002.98 | 2026-12-11 | 1891 |
| BNT | 43.05 | 2026-12-02 | 1363 |
| BOW | 34.05 | 2026-11-27 | 631 |
| BRK-A | 841,420.33 | 2026-12-11 | 11354 |
| BZFDW | 0.00 | 2026-12-02 | 1227 |
| CINGW | 0.00 | 2026-12-02 | 924 |
| CRD-A | 11.70 | 2026-12-11 | 4099 |
| CRD-B | 10.93 | 2026-12-11 | 4099 |
| DSGR | 35.15 | 2026-11-30 | 5473 |
| GEF-B | 90.70 | 2026-12-11 | 4087 |
| GTN-A | 6.98 | 2026-12-11 | 2994 |
## What was added

The 32 closes above were added to `data/wide_prices.parquet` with source
`stooq_zip` (up to 400 sessions a ticker). A cell that already held a price was
not touched. Then the screen was rebuilt:

| Column | Before | After |
| --- | ---: | ---: |
| last close (`price`) | 5,904 | 5,936 |
| 12-1 momentum (`mom12_1`) | 5,546 | 5,576 |
| annual revenue (`revenue`) | 5,127 | 5,127 |
| P/E (`pe`) | 2,524 | 2,529 |

The archive held no close newer than the prices already saved, and 8,087 of its
tickers are not in the screen: they are mostly funds and ETFs.
