## Derivation: first try vs. with repair (up to 3 rounds)

| Model | Elaborates (1st) | Elaborates (repair) | Operator acc. (1st) | Operator acc. (repair) | Exact (repair) | Mean rounds |
|---|---|---|---|---|---|---|
| qwen-1.5b-base | 25% (12/48) | 25% (12/48) | 25% (12/48) | 25% (12/48) | 23% (11/48) | 0.00 |
| qwen-1.5b-instruct | 29% (14/48) | 38% (18/48) | 29% (14/48) | 33% (16/48) | 33% (16/48) | 0.39 |
| gpt-oss-20b | 85% (41/48) | 94% (45/48) | 85% (41/48) | 92% (44/48) | 92% (44/48) | 0.09 |
| gpt-oss-120b | 81% (39/48) | 96% (46/48) | 81% (39/48) | 96% (46/48) | 96% (46/48) | 0.26 |

## Familiar vs. made-up words (operator accuracy, with repair)

| Model | Familiar | Made-up | No-shift controls (no spurious shift) |
|---|---|---|---|
| qwen-1.5b-base | 21% (5/24) | 29% (7/24) | 21% (5/24) |
| qwen-1.5b-instruct | 25% (6/24) | 42% (10/24) | 33% (8/24) |
| gpt-oss-20b | 92% (22/24) | 92% (22/24) | 88% (21/24) |
| gpt-oss-120b | 96% (23/24) | 96% (23/24) | 96% (23/24) |

## Failure categories (all failed attempts)

| Model | syntax | type_error | unknown_word |
|---|---|---|---|
| qwen-1.5b-base | 26 | 115 | 3 |
| qwen-1.5b-instruct | 14 | 108 | 5 |
| gpt-oss-20b | 0 | 16 | 0 |
| gpt-oss-120b | 0 | 20 | 0 |

## Who wrote the shift: model explicitly vs. inserted by Lean's coercions

| Model | Items with a gold shift that elaborated | Model wrote the shift itself |
|---|---|---|
| qwen-1.5b-base | 7 | 100% (7/7) |
| qwen-1.5b-instruct | 8 | 100% (8/8) |
| gpt-oss-20b | 23 | 100% (23/23) |
| gpt-oss-120b | 23 | 100% (23/23) |
