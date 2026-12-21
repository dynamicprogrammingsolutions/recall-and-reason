# Historical shuffled JavaScript · Shared prompts

**327/512 correct** across 15 evaluations · 1 unscored · 37 frozen shuffled JavaScript prompts.

42 selected model–prompt combinations have no attempt. Only scored answers enter accuracy.

This fixed comparison preserves the original measurements across three source studies. The ChatGPT studies record requested effort. The API studies set effort explicitly. No omitted prompt receives an assumed grade.

## Coverage and measured results

| Evaluation | Prompts attempted | No attempt | Correct / scored | Unscored | Reasoning correct / all | Estimated cost (coverage) |
| --- | --- | --- | --- | --- | --- | --- |
| GPT-6 Luna · medium | 28 | 9 | 10/28 | 0 | 483 / 973 (n=10/28) | $0.0188 (28/28) |
| GPT-5.6 Luna · medium | 19 | 18 | 10/19 | 0 | 950 / 1,693 (n=10/19) | $0.0427 (19/19) |
| GPT-5.6 Terra · medium | 33 | 4 | 10/32 | 1 | 2,077 / 2,638 (n=10/32) | $1.2531 (32/33) |
| GPT-6.1 Terra · medium | 26 | 11 | 13/26 | 0 | 676 / 504 (n=13/26) | $0.1258 (26/26) |
| GPT-5.6 Sol · medium | 37 | 0 | 25/37 | 0 | 2,743 / 3,609 (n=25/37) | $3.1718 (37/37) |
| GPT-6.1 Sol · medium | 37 | 0 | 30/37 | 0 | 1,459 / 1,976 (n=30/37) | $0.9818 (37/37) |
| GPT-6.2 Sol · medium | 37 | 0 | 16/37 | 0 | 320 / 1,369 (n=16/37) | $0.7572 (37/37) |
| GPT-6.2 Sol · xhigh | 37 | 0 | 25/37 | 0 | 2,095 / 5,502 (n=25/37) | $2.3444 (37/37) |
| GPT-5.2 · medium | 37 | 0 | 33/37 | 0 | 7,759 / 8,444 (n=33/37) | $2.2986 (37/37) |
| GPT-5.4 · medium | 37 | 0 | 29/37 | 0 | 8,372 / 10,324 (n=29/37) | $3.0223 (37/37) |
| GPT-5.4 mini · medium | 37 | 0 | 16/37 | 0 | 2,948 / 8,675 (n=16/37) | $0.7694 (37/37) |
| GPT-5.5 · medium | 37 | 0 | 25/37 | 0 | 4,602 / 6,142 (n=25/37) | $3.7237 (37/37) |
| GPT-6 Sol · medium | 37 | 0 | 23/37 | 0 | 1,526 / 3,371 (n=23/37) | $0.7781 (37/37) |
| GPT-6 Astra · medium | 37 | 0 | 33/37 | 0 | 2,194 / 2,180 (n=33/37) | $2.7888 (37/37) |
| GPT-6.2 Astra · medium | 37 | 0 | 29/37 | 0 | 613 / 1,107 (n=29/37) | $2.8722 (37/37) |

Reasoning shows mean tokens on correct answers and on all scored attempts, with the counts reporting usage. Cost coverage includes all selected attempts.

Recorded routes by observation are chatgpt / default (216), unknown authentication / unknown tier (1), api / default (74), api / flex (222).

Estimated total cost with coverage was $24.948580 (512/513).

Each panel describes one evaluation. Only attempted prompts appear in the charts. Green marks a pass, red a failure and gray an unresolved answer. The coverage file also lists every prompt with no attempt. Spearman correlations are exploratory.

### Execution evidence


| Evaluation | Recorded routes and effort |
| --- | --- |
| GPT-6 Luna · medium | chatgpt / default (28). Agent codex-reason. Effective effort unavailable for 28/28 attempts. |
| GPT-5.6 Luna · medium | chatgpt / default (19). Agent codex-reason. Effective effort unavailable for 19/19 attempts. |
| GPT-5.6 Terra · medium | chatgpt / default (32), unknown authentication / unknown tier (1). Agent codex-reason. Effective effort unavailable for 33/33 attempts. |
| GPT-6.1 Terra · medium | chatgpt / default (26). Agent codex-reason. Effective effort unavailable for 26/26 attempts. |
| GPT-5.6 Sol · medium | chatgpt / default (37). Agent codex-reason. Effective effort unavailable for 37/37 attempts. |
| GPT-6.1 Sol · medium | chatgpt / default (37). Agent codex-reason. Effective effort unavailable for 37/37 attempts. |
| GPT-6.2 Sol · medium | chatgpt / default (37). Agent codex-reason. Effective effort unavailable for 37/37 attempts. |
| GPT-6.2 Sol · xhigh | api / default (37). Agent api-standard-reason. Effective effort unavailable for 37/37 attempts. |
| GPT-5.2 · medium | api / flex (37). Agent api-flex-reason. Effective effort unavailable for 37/37 attempts. |
| GPT-5.4 · medium | api / flex (37). Agent api-flex-reason. Effective effort unavailable for 37/37 attempts. |
| GPT-5.4 mini · medium | api / flex (37). Agent api-flex-reason. Effective effort unavailable for 37/37 attempts. |
| GPT-5.5 · medium | api / flex (37). Agent api-flex-reason. Effective effort unavailable for 37/37 attempts. |
| GPT-6 Sol · medium | api / flex (37). Agent api-flex-reason. Effective effort unavailable for 37/37 attempts. |
| GPT-6 Astra · medium | api / flex (37). Agent api-flex-reason. Effective effort unavailable for 37/37 attempts. |
| GPT-6.2 Astra · medium | api / default (37). Agent api-standard-reason. Effective effort unavailable for 37/37 attempts. |


The three source studies share 37 exact prompts. Across 555 model–prompt combinations there are 513 recorded requests, including one cancellation. The four original Luna and Terra evaluations have incomplete coverage. Charts show only the 11 conditions with all 37 requests recorded. The coverage table includes all 15 conditions.

## Effective calculations

Each cell gives correct / scored and mean reasoning tokens over scored answers with usage. A dash means no scored answers. Unscored attempts are marked separately.

| Calculations | gpt-6-luna | gpt-5.6-luna | gpt-5.6-terra | gpt-6.1-terra |
| --- | --- | --- | --- | --- |
| 8–23 | 5/5 · 305 | 4/5 · 381 | 1/1 · 423 | 1/1 · 90 |
| 24–47 | 3/4 · 474 | 3/4 · 698 | 4/4 · 519 | 4/4 · 176 |
| 48–79 | 2/5 · 1,117 | 2/5 · 1,987 | 0/5 · 1,154 | 3/5 · 553 |
| 80–127 | 0/5 · 1,479 | 1/4 · 3,190 | 2/5 · 2,203 | 3/5 · 665 |
| 128–199 | 0/5 · 1,294 | 0/1 · 4,776 | 1/5 · 4,613 | 1/5 · 446 |
| 200–319 | 0/4 · 1,094 | — | 2/4 · 6,034 (+1 unscored) | 1/5 · 725 |
| 320–511 | — | — | 0/4 · 2,530 | 0/1 · 353 |
| 512–799 | — | — | 0/4 · 1,958 | — |
| Overall | 10/28 · 973 | 10/19 · 1,693 | 10/32 · 2,638 (+1 unscored) | 13/26 · 504 |
| Estimated cost | $0.0188 (28/28) | $0.0427 (19/19) | $1.2531 (32/33) | $0.1258 (26/26) |


| Calculations | gpt-5.6-sol | gpt-6.1-sol | gpt-6.2-sol · medium | gpt-6.2-sol · xhigh |
| --- | --- | --- | --- | --- |
| 8–23 | 5/5 · 273 | 5/5 · 97 | 5/5 · 76 | 5/5 · 147 |
| 24–47 | 4/4 · 471 | 4/4 · 206 | 4/4 · 121 | 4/4 · 300 |
| 48–79 | 5/5 · 1,314 | 5/5 · 622 | 3/5 · 344 | 5/5 · 1,195 |
| 80–127 | 4/5 · 2,346 | 5/5 · 879 | 2/5 · 489 | 5/5 · 2,238 |
| 128–199 | 5/5 · 5,461 | 4/5 · 1,859 | 0/5 · 1,183 | 2/5 · 5,066 |
| 200–319 | 1/5 · 5,539 | 4/5 · 2,422 | 2/5 · 1,351 | 4/5 · 7,560 |
| 320–511 | 1/4 · 8,325 | 1/4 · 4,714 | 0/4 · 3,166 | 0/4 · 17,532 |
| 512–799 | 0/4 · 5,920 | 2/4 · 6,009 | 0/4 · 5,072 | 0/4 · 12,804 |
| Overall | 25/37 · 3,609 | 30/37 · 1,976 | 16/37 · 1,369 | 25/37 · 5,502 |
| Estimated cost | $3.1718 (37/37) | $0.9818 (37/37) | $0.7572 (37/37) | $2.3444 (37/37) |


| Calculations | gpt-5.2 | gpt-5.4 | gpt-5.4-mini | gpt-5.5 |
| --- | --- | --- | --- | --- |
| 8–23 | 5/5 · 649 | 5/5 · 503 | 5/5 · 1,022 | 5/5 · 590 |
| 24–47 | 4/4 · 1,094 | 4/4 · 882 | 4/4 · 1,875 | 4/4 · 850 |
| 48–79 | 5/5 · 2,492 | 4/5 · 3,427 | 2/5 · 3,459 | 4/5 · 2,731 |
| 80–127 | 5/5 · 3,800 | 5/5 · 4,301 | 3/5 · 5,207 | 4/5 · 3,918 |
| 128–199 | 5/5 · 10,165 | 4/5 · 9,965 | 2/5 · 7,054 | 4/5 · 7,586 |
| 200–319 | 5/5 · 11,550 | 2/5 · 11,937 | 0/5 · 9,604 | 1/5 · 8,821 |
| 320–511 | 3/4 · 21,205 | 4/4 · 24,555 | 0/4 · 20,706 | 1/4 · 15,008 |
| 512–799 | 1/4 · 19,991 | 1/4 · 32,396 | 0/4 · 24,733 | 2/4 · 11,398 |
| Overall | 33/37 · 8,444 | 29/37 · 10,324 | 16/37 · 8,675 | 25/37 · 6,142 |
| Estimated cost | $2.2986 (37/37) | $3.0223 (37/37) | $0.7694 (37/37) | $3.7237 (37/37) |


| Calculations | gpt-6-sol | gpt-6-astra | gpt-6.2-astra |
| --- | --- | --- | --- |
| 8–23 | 5/5 · 189 | 5/5 · 110 | 5/5 · 82 |
| 24–47 | 4/4 · 372 | 4/4 · 200 | 4/4 · 138 |
| 48–79 | 3/5 · 971 | 5/5 · 551 | 5/5 · 344 |
| 80–127 | 5/5 · 1,637 | 5/5 · 1,009 | 5/5 · 588 |
| 128–199 | 4/5 · 3,641 | 3/5 · 1,757 | 4/5 · 888 |
| 200–319 | 2/5 · 4,081 | 3/5 · 2,292 | 4/5 · 1,220 |
| 320–511 | 0/4 · 8,953 | 4/4 · 5,519 | 2/4 · 2,197 |
| 512–799 | 0/4 · 8,710 | 4/4 · 7,300 | 0/4 · 3,998 |
| Overall | 23/37 · 3,371 | 33/37 · 2,180 | 29/37 · 1,107 |
| Estimated cost | $0.7781 (37/37) | $2.7888 (37/37) | $2.8722 (37/37) |


## Where passes and failures overlap

First failure is the smallest workload with a missed answer. Last pass is the largest with a correct answer. The midpoint averages these values. Overlap is the last pass minus the first failure, floored at zero. A dash marks an unavailable endpoint. These extremes describe the sample.

| Model | Calculations | First failure | Last pass | Midpoint | Overlap |
| --- | --- | --- | --- | --- | --- |
| gpt-6-luna | Effective | 35 | 75 | 55.0 | 40 |
| gpt-5.6-luna | Effective | 22 | 94 | 58.0 | 72 |
| gpt-5.6-terra | Effective | 50 | 242 | 146.0 | 192 |
| gpt-6.1-terra | Effective | 50 | 282 | 166.0 | 232 |
| gpt-5.6-sol | Effective | 107 | 441 | 274.0 | 334 |
| gpt-6.1-sol | Effective | 193 | 764 | 478.5 | 571 |
| gpt-6.2-sol · medium | Effective | 50 | 276 | 163.0 | 226 |
| gpt-6.2-sol · xhigh | Effective | 164 | 283 | 223.5 | 119 |
| gpt-5.2 | Effective | 398 | 652 | 525.0 | 254 |
| gpt-5.4 | Effective | 64 | 764 | 414.0 | 700 |
| gpt-5.4-mini | Effective | 50 | 164 | 107.0 | 114 |
| gpt-5.5 | Effective | 70 | 764 | 417.0 | 694 |
| gpt-6-sol | Effective | 50 | 283 | 166.5 | 233 |
| gpt-6-astra | Effective | 164 | 764 | 464.0 | 600 |
| gpt-6.2-astra | Effective | 199 | 441 | 320.0 | 242 |


## Listed work and peak live computed values

![Listed work and peak live computed values](charts/historical-liveness.png)

[Chart data](charts/historical-liveness.csv)

Both axes are logarithmic. The product weights listed operations by the most computed values simultaneously needed at a row boundary.

## Effective work and open formulas

![Effective work and open formulas](charts/open-formulas.png)

[Chart data](charts/open-formulas.csv)

Mean open formulas divides cumulative open formulas by traced calculations. The product weights the cumulative count by effective over traced work.

## Cache reads per traced calculation

![Cache reads per traced calculation](charts/retrieval-intensity.png)

[Chart data](charts/retrieval-intensity.csv)

The product weights total traced cache retrievals by effective over traced work.

## Reference actions per traced calculation

![Reference actions per traced calculation](charts/action-intensity.png)

[Chart data](charts/action-intensity.csv)

The product weights the work of the shuffled reference strategy by effective over traced calculations.

## Arithmetic dependency depth

![Arithmetic dependency depth](charts/dependency-depth.png)

[Chart data](charts/dependency-depth.csv)

The product weights effective calculations by the longest arithmetic dependency chain.

## Reasoning on correct answers

![Reasoning on correct answers](charts/reasoning-vs-effective.png)

[Chart data](charts/reasoning-vs-effective.csv)

Each dot uses one prompt with a correct answer and recorded reasoning usage. The product is effective calculations times mean correct-answer reasoning tokens.

## Evidence

- [Evaluation plan](../../../plans/full-coverage.json)
- [Frozen prompts and keys](../../../generation/extended/samples.lock.json)
- [Frozen bands](../../../generation/extended/groups.json)
- [Full metrics](../../../generation/extended/metrics.json)
- [Analysis revision](../../../generation/extended/stage-analyze.json)
- [Original execution and archive reconciliation](../../../executions/extended.json)
- [Original cutoff sources](../../../executions/historical.json)
- [Instance and grouping recipe](../../../extended/generation.json)
- [Report profile](../../../reports/extended-summary.json)
- [Comparison selection](../comparison.json)
- [Crystal Lattice configuration](../../../crystal.json)
- [gpt-6-luna · attempts and usage](../../../evaluations/gpt-6-luna-medium/results/scores.json)
- [gpt-6-luna · settings](../../../evaluations/gpt-6-luna-medium/evaluation.json)
- [gpt-6-luna · conditions](../../../evaluations/gpt-6-luna-medium/results/conditions.json)
- [gpt-5.6-luna · attempts and usage](../../../evaluations/gpt-5.6-luna-medium/results/scores.json)
- [gpt-5.6-luna · settings](../../../evaluations/gpt-5.6-luna-medium/evaluation.json)
- [gpt-5.6-luna · conditions](../../../evaluations/gpt-5.6-luna-medium/results/conditions.json)
- [gpt-5.6-terra · attempts and usage](../../../evaluations/gpt-5.6-terra-medium/results/scores.json)
- [gpt-5.6-terra · settings](../../../evaluations/gpt-5.6-terra-medium/evaluation.json)
- [gpt-5.6-terra · conditions](../../../evaluations/gpt-5.6-terra-medium/results/conditions.json)
- [gpt-6.1-terra · attempts and usage](../../../evaluations/gpt-6.1-terra-medium/results/scores.json)
- [gpt-6.1-terra · settings](../../../evaluations/gpt-6.1-terra-medium/evaluation.json)
- [gpt-6.1-terra · conditions](../../../evaluations/gpt-6.1-terra-medium/results/conditions.json)
- [gpt-5.6-sol · attempts and usage](../../../evaluations/gpt-5.6-sol-medium/results/scores.json)
- [gpt-5.6-sol · settings](../../../evaluations/gpt-5.6-sol-medium/evaluation.json)
- [gpt-5.6-sol · conditions](../../../evaluations/gpt-5.6-sol-medium/results/conditions.json)
- [gpt-6.1-sol · attempts and usage](../../../evaluations/gpt-6.1-sol-medium/results/scores.json)
- [gpt-6.1-sol · settings](../../../evaluations/gpt-6.1-sol-medium/evaluation.json)
- [gpt-6.1-sol · conditions](../../../evaluations/gpt-6.1-sol-medium/results/conditions.json)
- [gpt-6.2-sol · medium · attempts and usage](../../../evaluations/gpt-6.2-sol-medium/results/scores.json)
- [gpt-6.2-sol · medium · settings](../../../evaluations/gpt-6.2-sol-medium/evaluation.json)
- [gpt-6.2-sol · medium · conditions](../../../evaluations/gpt-6.2-sol-medium/results/conditions.json)
- [gpt-6.2-sol · xhigh · attempts and usage](../../../evaluations/gpt-6.2-sol-xhigh/results/scores.json)
- [gpt-6.2-sol · xhigh · settings](../../../evaluations/gpt-6.2-sol-xhigh/evaluation.json)
- [gpt-6.2-sol · xhigh · conditions](../../../evaluations/gpt-6.2-sol-xhigh/results/conditions.json)
- [gpt-5.2 · attempts and usage](../../../evaluations/gpt-5.2-medium/results/scores.json)
- [gpt-5.2 · settings](../../../evaluations/gpt-5.2-medium/evaluation.json)
- [gpt-5.2 · conditions](../../../evaluations/gpt-5.2-medium/results/conditions.json)
- [gpt-5.4 · attempts and usage](../../../evaluations/gpt-5.4-medium/results/scores.json)
- [gpt-5.4 · settings](../../../evaluations/gpt-5.4-medium/evaluation.json)
- [gpt-5.4 · conditions](../../../evaluations/gpt-5.4-medium/results/conditions.json)
- [gpt-5.4-mini · attempts and usage](../../../evaluations/gpt-5.4-mini-medium/results/scores.json)
- [gpt-5.4-mini · settings](../../../evaluations/gpt-5.4-mini-medium/evaluation.json)
- [gpt-5.4-mini · conditions](../../../evaluations/gpt-5.4-mini-medium/results/conditions.json)
- [gpt-5.5 · attempts and usage](../../../evaluations/gpt-5.5-medium/results/scores.json)
- [gpt-5.5 · settings](../../../evaluations/gpt-5.5-medium/evaluation.json)
- [gpt-5.5 · conditions](../../../evaluations/gpt-5.5-medium/results/conditions.json)
- [gpt-6-sol · attempts and usage](../../../evaluations/gpt-6-sol-medium/results/scores.json)
- [gpt-6-sol · settings](../../../evaluations/gpt-6-sol-medium/evaluation.json)
- [gpt-6-sol · conditions](../../../evaluations/gpt-6-sol-medium/results/conditions.json)
- [gpt-6-astra · attempts and usage](../../../evaluations/gpt-6-astra-medium/results/scores.json)
- [gpt-6-astra · settings](../../../evaluations/gpt-6-astra-medium/evaluation.json)
- [gpt-6-astra · conditions](../../../evaluations/gpt-6-astra-medium/results/conditions.json)
- [gpt-6.2-astra · attempts and usage](../../../evaluations/gpt-6.2-astra-medium/results/scores.json)
- [gpt-6.2-astra · settings](../../../evaluations/gpt-6.2-astra-medium/evaluation.json)
- [gpt-6.2-astra · conditions](../../../evaluations/gpt-6.2-astra-medium/results/conditions.json)
- [Profile, selection and source checksums](report-inputs.json)
- [Detailed tables](tables.csv)
- [Point outcomes and associated observations](points.json)
- [Prompt coverage and original score IDs](prompt-coverage.csv)
- [Counts, token coverage and costs by band](workload-bands.csv)
- [Observed transition bounds](transitions.csv)
- [Chart definitions and populations](chart-metadata.json)
- [Exploratory Spearman correlations and sample counts](correlations.csv)
