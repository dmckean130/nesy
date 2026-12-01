## Derivation: first try vs. with repair (up to 3 rounds)

| Model | Elaborates (1st) | Elaborates (repair) | Operator acc. (1st) | Operator acc. (repair) | Exact (repair) | Mean rounds |
|---|---|---|---|---|---|---|
| gpt-oss-20b | 84% (82/98) | 93% (91/98) | 82% (80/98) | 90% (88/98) | 89% (87/98) | 0.11 |
| gpt-oss-120b | 91% (89/98) | 98% (96/98) | 91% (89/98) | 98% (96/98) | 97% (95/98) | 0.14 |

## Familiar vs. made-up words (operator accuracy, with repair)

| Model | Familiar | Made-up | No-shift controls (no spurious shift) |
|---|---|---|---|
| gpt-oss-20b | 88% (43/49) | 92% (45/49) | 87% (40/46) |
| gpt-oss-120b | 98% (48/49) | 98% (48/49) | 98% (45/46) |

## Failure categories (all failed attempts)

| Model | syntax | type_error | unknown_word |
|---|---|---|---|
| gpt-oss-20b | 0 | 36 | 2 |
| gpt-oss-120b | 1 | 18 | 2 |

## Who wrote the shift: model explicitly vs. inserted by Lean's coercions

| Model | Items with a gold shift that elaborated | Model wrote the shift itself |
|---|---|---|
| gpt-oss-20b | 48 | 100% (48/48) |
| gpt-oss-120b | 51 | 100% (51/51) |
