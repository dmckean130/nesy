## Derivation: first try vs. with repair (up to 3 rounds)

| Model | Elaborates (1st) | Elaborates (repair) | Operator acc. (1st) | Operator acc. (repair) | Exact (repair) | Mean rounds |
|---|---|---|---|---|---|---|
| gpt-oss-20b | 59% (90/153) | 67% (103/153) | 55% (84/153) | 60% (92/153) | 58% (89/153) | 0.22 |
| gpt-oss-120b | 61% (104/171) | 65% (111/171) | 55% (94/171) | 58% (99/171) | 58% (99/171) | 0.14 |

## Familiar vs. made-up words (operator accuracy, with repair)

| Model | Familiar | Made-up | No-shift controls (no spurious shift) |
|---|---|---|---|
| gpt-oss-20b | 60% (46/77) | 61% (46/76) | 67% (49/73) |
| gpt-oss-120b | 58% (50/86) | 58% (49/85) | 53% (41/78) |

## Failure categories (all failed attempts)

| Model | format | syntax | type_error | unknown_word |
|---|---|---|---|---|
| gpt-oss-20b | 2 | 7 | 211 | 3 |
| gpt-oss-120b | 0 | 6 | 248 | 1 |

## Who wrote the shift: model explicitly vs. inserted by Lean's coercions

| Model | Items with a gold shift that elaborated | Model wrote the shift itself |
|---|---|---|
| gpt-oss-20b | 50 | 96% (48/50) |
| gpt-oss-120b | 63 | 98% (62/63) |
