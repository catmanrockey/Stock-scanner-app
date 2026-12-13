# Stooq bulk import

Archive: `d_us_txt.zip`. Members with no price file: **47**.
Files matched in the archive: **2**. Files written: **0**.

| Ticker | Rows | Range | Result |
|---|---|---|---|
| PCL | 36 | 2025-12-08 to 2026-12-11 | archive starts 2025, after the member left in 2016: a reused ticker |
| SATS | 38 | 2026-10-20 to 2026-12-11 | only 38 rows, too short to use |

## What this archive holds

The ZIP has 13,521 files and 631,549,972 bytes. Every one of 300 sampled files
ends in 2026: the archive holds symbols that still trade, not the history of
companies that left. Only 2 of our 47 missing names appear at all, and neither is
the company we need:

- **PCL**: the file starts in 2025. Plum Creek left the index in 2016, so this is
  a reused ticker, not the member.
- **SATS**: 38 rows, from October 2026.

EK, ABK and CFC are not in the archive. So this download cannot fill the gap, and
no further copy of it will help.
