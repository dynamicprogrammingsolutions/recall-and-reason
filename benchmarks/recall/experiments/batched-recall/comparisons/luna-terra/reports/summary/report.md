# Luna and Terra on the same ten questions

Batch 2 · 10 questions per request · 3 repeats per model

[Exact prompt](../../../../generation/select/prompt.txt) · [Questions and reviewed aliases](../../../../generation/select/batch.json) · [Reproduction instructions](../../../../README.md) · [Report data](data.json)

## Request accounting

| Evaluation | Correct / scored | Calls / expected | Input tokens | Output tokens | Reasoning tokens | Estimated USD |
| --- | --- | --- | --- | --- | --- | --- |
| gpt-6-luna · medium (archived) | 13/30 | 3/3 | 1197 (3/3) | 3329 (3/3) | 3082 (3/3) | 0.0017842 (3/3) |
| gpt-5.6-terra · medium (archived) | 15/30 | 3/3 | 1197 (3/3) | 6052 (3/3) | 5805 (3/3) | 0.075018 (3/3) |
| All models | 28/60 | 6/6 | 2394 (6/6) | 9381 (6/6) | 8887 (6/6) | 0.0768022 (6/6) |

Parentheses show requests with a reported value out of completed requests. The estimates are API-equivalent values for ChatGPT sessions. Reasoning tokens are included in output tokens.

Each call answers the whole batch. Filtering or grouping questions does not create additional calls. A dash indicates missing evidence.

## Item accuracy

| Question | Source group | gpt-6-luna · medium (archived) | gpt-5.6-terra · medium (archived) |
| --- | --- | --- | --- |
| Q30 | Devlin et al. | 0/3 | 1/3 |
| Q31 | Devlin et al. | 3/3 | 3/3 |
| Q33 | Simonyan & Zisserman | 0/3 | 0/3 |
| Q34 | Simonyan & Zisserman | 3/3 | 3/3 |
| Q37 | Vaswani et al. | 2/3 | 1/3 |
| Q38 | Vaswani et al. | 0/3 | 2/3 |
| Q39 | Vaswani et al. | 2/3 | 2/3 |
| Q41 | Devlin et al. | 3/3 | 2/3 |
| Q42 | Hu et al. | 0/3 | 1/3 |
| Q44 | Hu et al. | 0/3 | 0/3 |

## Source groups

| Source group | gpt-6-luna · medium (archived) | gpt-5.6-terra · medium (archived) |
| --- | --- | --- |
| Devlin et al. | 6/9 | 6/9 |
| Simonyan & Zisserman | 3/6 | 3/6 |
| Vaswani et al. | 4/9 | 5/9 |
| Hu et al. | 0/6 | 1/6 |

## Repeats and evidence

### gpt-6-luna · medium (archived)

Recorded route chatgpt / default. Effort comes from the source configuration. Observed effort is unavailable.

| Repeat | Correct / scored | Reasoning tokens | Estimated USD |
| --- | --- | --- | --- |
| 1 | 4/10 | 1146 (1/1) | 0.0006539 (1/1) |
| 2 | 5/10 | 959 (1/1) | 0.0005609 (1/1) |
| 3 | 4/10 | 977 (1/1) | 0.0005694 (1/1) |

[Scored requests](../../../../evaluations/gpt-6-luna-medium/results/score/scores.json) · [Evaluation](../../../../evaluations/gpt-6-luna-medium/evaluation.json) · [Source runtime](../../../../../../../../examples/popqa-mixed/crystal-medium.json)

### gpt-5.6-terra · medium (archived)

Recorded route chatgpt / default. Effort comes from the source configuration. Observed effort is unavailable.

| Repeat | Correct / scored | Reasoning tokens | Estimated USD |
| --- | --- | --- | --- |
| 1 | 4/10 | 2465 (1/1) | 0.03135 (1/1) |
| 2 | 6/10 | 1552 (1/1) | 0.020394 (1/1) |
| 3 | 5/10 | 1788 (1/1) | 0.023274 (1/1) |

For Q38, 1 of the 3 responses received credit through a reviewed alias.

[Scored requests](../../../../evaluations/gpt-5.6-terra-medium/results/score/scores.json) · [Evaluation](../../../../evaluations/gpt-5.6-terra-medium/evaluation.json) · [Source runtime](../../../../../../../../examples/popqa-mixed/crystal-medium.json)
