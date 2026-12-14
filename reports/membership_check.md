# Membership dates: exact or approximate?

Source of the events: Zenodo record 7789601, CC-BY-4.0 (Shvets),
S&P 500 changes 1970-2023, S&P 400 and 600 changes 1995/1997-2022.
A saved date within 10 days of the event date counts as a match.

## S&P 500

| Action | Events | Saved date matches | Date differs | Ticker not in our file |
|---|---|---|---|---|
| add | 1219 | 583 | 121 | 515 |
| remove | 1215 | 244 | 62 | 909 |

827 of 2,434 dated events (34%) match a saved date.

## S&P 400

| Action | Events | Saved date matches | Date differs | Ticker not in our file |
|---|---|---|---|---|
| add | 1286 | 374 | 436 | 476 |
| remove | 1285 | 405 | 100 | 780 |

779 of 2,571 dated events (30%) match a saved date.

## S&P 600

Our sp600_membership.csv holds 603 names and no start dates at all: it is a current snapshot, not history. It cannot match an event date, so this check says nothing about the 600 here.

## Reading

Where the saved date differs, our membership file is approximate for that name.
The event log is kept in data/membership_changes.csv so a later step can use the
exact dates instead of rewriting them from memory.

