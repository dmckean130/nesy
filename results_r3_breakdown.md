Operator accuracy, first try -> with repair.


## Overall

| | gpt-oss-120b (results_r2) | gpt-oss-20b (results_r2) | gpt-oss-120b (results_r3_zeroshot) | gpt-oss-20b (results_r3_zeroshot) |
|---|---|---|---|---|
| all items | 91% -> 98% (n=96) | 81% -> 90% (n=96) | 70% -> 73% (n=96) | 66% -> 72% (n=96) |

## By operator

| | gpt-oss-120b (results_r2) | gpt-oss-20b (results_r2) | gpt-oss-120b (results_r3_zeroshot) | gpt-oss-20b (results_r3_zeroshot) |
|---|---|---|---|---|
| iterate | 100% -> 100% (n=13) | 92% -> 100% (n=13) | 100% -> 100% (n=13) | 85% -> 100% (n=13) |
| massify | 100% -> 100% (n=13) | 100% -> 100% (n=13) | 100% -> 100% (n=13) | 100% -> 100% (n=13) |
| none (control) | 91% -> 98% (n=46) | 72% -> 87% (n=46) | 65% -> 72% (n=46) | 65% -> 74% (n=46) |
| package | 64% -> 93% (n=14) | 71% -> 71% (n=14) | 7% -> 7% (n=14) | 0% -> 0% (n=14) |
| telicize | 100% -> 100% (n=10) | 100% -> 100% (n=10) | 100% -> 100% (n=10) | 90% -> 90% (n=10) |

## By few-shot frame match

| | gpt-oss-120b (results_r2) | gpt-oss-20b (results_r2) | gpt-oss-120b (results_r3_zeroshot) | gpt-oss-20b (results_r3_zeroshot) |
|---|---|---|---|---|
| frame-matched | 100% -> 100% (n=18) | 100% -> 100% (n=18) | 44% -> 44% (n=18) | 44% -> 44% (n=18) |
| unmatched | 88% -> 97% (n=78) | 77% -> 87% (n=78) | 76% -> 79% (n=78) | 71% -> 78% (n=78) |

## By item author

| | gpt-oss-120b (results_r2) | gpt-oss-20b (results_r2) | gpt-oss-120b (results_r3_zeroshot) | gpt-oss-20b (results_r3_zeroshot) |
|---|---|---|---|---|
| DM | 91% -> 98% (n=96) | 81% -> 90% (n=96) | 70% -> 73% (n=96) | 66% -> 72% (n=96) |
