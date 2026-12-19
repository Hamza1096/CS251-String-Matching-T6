# Case study: searching server logs

Source: synthetic log (seed=42, lines=5000) (n = 380210 characters, 5000 lines)

| Pattern | Matches | naive | kmp | rabin_karp | grep | planted |
|---|---:|---|---|---|---|---|
| `Failed password` | 441 | pass | not implemented | pass | pass | pass |
| `Failed password for root` | 175 | pass | not implemented | pass | pass | pass |
| `203.0.113.45` | 168 | pass | not implemented | pass | pass | pass |
| `10.0.0.5` | 1841 | pass | not implemented | pass | pass | pass |
| `ERROR` | 258 | pass | not implemented | pass | pass | pass |
| `ERROR DiskMonitor` | 148 | pass | not implemented | pass | pass | pass |
| `kernel panic` | 0 | pass | not implemented | pass | pass | pass |

Hand-checked excerpt: pass

## Observations

- `Failed password`: 441 occurrence(s), first on line 21, last on line 4966; busiest hour 09:00 with 123.
- `Failed password for root`: 175 occurrence(s), first on line 93, last on line 4859; busiest hour 09:00 with 80.
- `203.0.113.45`: 168 occurrence(s), first on line 2001, last on line 2249; busiest hour 09:00 with 119.
- `10.0.0.5`: 1841 occurrence(s), first on line 4, last on line 4998; busiest hour 05:00 with 104.
- `ERROR`: 258 occurrence(s), first on line 22, last on line 4999; busiest hour 03:00 with 18.
- `ERROR DiskMonitor`: 148 occurrence(s), first on line 22, last on line 4999; busiest hour 03:00 with 14.
- `kernel panic`: no occurrences.
- `10.0.0.5` matches 1841 lines, but only 916 belong to that host: the rest are a longer address containing it. Exact substring matching has no notion of token boundaries.
