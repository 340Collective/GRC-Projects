# Examples
All files here are synthetic. They exist to test `metrics.py` offline. They are not 340 Collective records. Records hold IDs and the fields each calculation needs, never names, emails or evidence content.
| File | Purpose |
| --- | --- |
| sources-2026-12-01.json | Every source available. The evidence rows reproduce the ISSE trace on the Final report item: 5 of 6 controls fresh, one second over its window, with older, duplicate, future and other-control rows that do not count |
| sources-2026-12-02.json | `access_reviews` is `null` (unavailable read, so M-07 has no value) and `vendors` is `[]` (successful read with no records, so M-08 is 0) |
| sources-2026-12-03.json | Forced KRI breach: risk R-001 passes its review date, so M-03 is 2 and turns red from amber |

Expected results when the three files run in date order into one history file:
| Metric | 2026-12-01 | 2026-12-02 | 2026-12-03 |
| --- | --- | --- | --- |
| M-01 | 90.00 (9/10) green | 80.00 (8/10) amber | 80.00 (8/10) amber |
| M-02 | 83.33 (5/6) amber | 100.00 (6/6) green | 100.00 (6/6) green |
| M-03 | 1 amber | 1 amber | 2 red, turned red |
| M-04 | 1 red, turned red | 1 red | 1 red |
| M-05 | 90.00 (9/10) green | 90.00 (9/10) green | 81.82 (9/11) amber |
| M-06 | 95.00 (19/20) amber | 95.00 (19/20) amber | 100.00 (20/20) green |
| M-07 | 90 green | no value, source unavailable | 92 amber |
| M-08 | 1 amber | 0 green | 1 amber |
