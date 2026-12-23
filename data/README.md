# Input format

One CSV row per repair-card row, UTF-8, comma separated.

| Column | Meaning | Example |
|---|---|---|
| `bus` | anonymous bus code (no number plate) | `GD-07` |
| `make` | make group, evaluated separately | `Golden Dragon` |
| `date` | date of the card entry | `2024-03-18` |
| `route` | optional, route number | `8` |
| `odo_km` | odometer reading in km as written; may be empty | `152340` |
| `service` | `unscheduled` for unscheduled repairs; `tyre` rows are ignored; any other text for accident, TO-1, TO-2, top-up or transfer | `unscheduled` |
| `system` | system of the bus, may be empty | `clutch` |
| `part` | replaced part, spelled the same way everywhere | `release bearing` |
| `no_driver` | optional, 1 if the gap before this row was a period without a driver | `0` |

Remove names of drivers and mechanics and number plates before publishing real cards.

`synthetic_cards.csv` is **artificial** and was written by `scripts/make_synthetic_cards.py`.
