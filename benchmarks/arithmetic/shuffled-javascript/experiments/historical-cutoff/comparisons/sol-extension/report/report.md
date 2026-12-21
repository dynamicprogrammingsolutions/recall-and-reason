# Sol extension · Medium and xhigh

**204/292 correct** across 4 evaluations · 0 unscored · 73 frozen shuffled JavaScript prompts.

0 selected model–prompt combinations have no attempt. Only scored answers enter accuracy.

The three Sol models share 73 prompts. GPT-6.2 Sol also has a corrected xhigh API run. It used a different backend from the medium run.

## Coverage and measured results

| Evaluation | Prompts attempted | No attempt | Correct / scored | Unscored | Reasoning correct / all | Estimated cost (coverage) |
| --- | --- | --- | --- | --- | --- | --- |
| GPT-5.6 Sol · medium | 73 | 0 | 55/73 | 0 | 2,407 / 3,175 (n=55/73) | $5.4209 (73/73) |
| GPT-6.1 Sol · medium | 73 | 0 | 60/73 | 0 | 1,151 / 1,549 (n=60/73) | $1.5236 (73/73) |
| GPT-6.2 Sol · medium | 73 | 0 | 35/73 | 0 | 399 / 1,099 (n=35/73) | $1.1951 (73/73) |
| GPT-6.2 Sol · xhigh | 73 | 0 | 54/73 | 0 | 2,407 / 4,142 (n=54/73) | $3.5045 (73/73) |

Reasoning shows mean tokens on correct answers and on all scored attempts, with the counts reporting usage. Cost coverage includes all selected attempts.

Recorded routes by observation are chatgpt / default (219), api / default (73).

Estimated total cost with coverage was $11.644141 (292/292).

Each panel describes one evaluation. Only attempted prompts appear in the charts. Green marks a pass, red a failure and gray an unresolved answer. The coverage file also lists every prompt with no attempt. Spearman correlations are exploratory.

### Execution evidence


| Evaluation | Recorded routes and effort |
| --- | --- |
| GPT-5.6 Sol · medium | chatgpt / default (73). Agent codex-reason. Effective effort unavailable for 73/73 attempts. |
| GPT-6.1 Sol · medium | chatgpt / default (73). Agent codex-reason. Effective effort unavailable for 73/73 attempts. |
| GPT-6.2 Sol · medium | chatgpt / default (73). Agent codex-reason. Effective effort unavailable for 73/73 attempts. |
| GPT-6.2 Sol · xhigh | api / default (73). Agent api-standard-reason. Effective effort unavailable for 73/73 attempts. |


## Effective calculations

Each cell gives correct / scored and mean reasoning tokens over scored answers with usage. A dash means no scored answers. Unscored attempts are marked separately.

| Calculations | gpt-5.6-sol | gpt-6.1-sol | gpt-6.2-sol · medium | gpt-6.2-sol · xhigh |
| --- | --- | --- | --- | --- |
| 8–23 | 12/12 · 290 | 12/12 · 98 | 11/12 · 72 | 11/12 · 158 |
| 24–47 | 6/6 · 693 | 6/6 · 292 | 6/6 · 173 | 6/6 · 530 |
| 48–79 | 12/13 · 1,519 | 13/13 · 602 | 8/13 · 361 | 12/13 · 1,188 |
| 80–127 | 10/11 · 2,229 | 11/11 · 837 | 6/11 · 509 | 9/11 · 2,171 |
| 128–199 | 11/12 · 4,592 | 8/12 · 1,618 | 1/12 · 1,053 | 7/12 · 4,109 |
| 200–319 | 3/9 · 6,036 | 6/9 · 2,410 | 2/9 · 1,503 | 8/9 · 7,933 |
| 320–511 | 1/5 · 7,799 | 2/5 · 4,463 | 1/5 · 3,154 | 1/5 · 15,223 |
| 512–799 | 0/5 · 6,289 | 2/5 · 5,941 | 0/5 · 5,220 | 0/5 · 12,228 |
| Overall | 55/73 · 3,175 | 60/73 · 1,549 | 35/73 · 1,099 | 54/73 · 4,142 |
| Estimated cost | $5.4209 (73/73) | $1.5236 (73/73) | $1.1951 (73/73) | $3.5045 (73/73) |


## Where passes and failures overlap

First failure is the smallest workload with a missed answer. Last pass is the largest with a correct answer. The midpoint averages these values. Overlap is the last pass minus the first failure, floored at zero. A dash marks an unavailable endpoint. These extremes describe the sample.

| Model | Calculations | First failure | Last pass | Midpoint | Overlap |
| --- | --- | --- | --- | --- | --- |
| gpt-5.6-sol | Effective | 74 | 441 | 257.5 | 367 |
| gpt-6.1-sol | Effective | 158 | 764 | 461.0 | 606 |
| gpt-6.2-sol · medium | Effective | 22 | 392 | 207.0 | 370 |
| gpt-6.2-sol · xhigh | Effective | 22 | 392 | 207.0 | 370 |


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

- [Evaluation plan](../../../plans/sol-extension.json)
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
- [gpt-5.6-sol · report](../../../evaluations/gpt-5.6-sol-medium/results/reports/sol-extension/report.md)
- [gpt-5.6-sol · attempts and usage](../../../evaluations/gpt-5.6-sol-medium/results/scores.json)
- [gpt-5.6-sol · settings](../../../evaluations/gpt-5.6-sol-medium/evaluation.json)
- [gpt-5.6-sol · conditions](../../../evaluations/gpt-5.6-sol-medium/results/conditions.json)
- [gpt-6.1-sol · report](../../../evaluations/gpt-6.1-sol-medium/results/reports/sol-extension/report.md)
- [gpt-6.1-sol · attempts and usage](../../../evaluations/gpt-6.1-sol-medium/results/scores.json)
- [gpt-6.1-sol · settings](../../../evaluations/gpt-6.1-sol-medium/evaluation.json)
- [gpt-6.1-sol · conditions](../../../evaluations/gpt-6.1-sol-medium/results/conditions.json)
- [gpt-6.2-sol · medium · report](../../../evaluations/gpt-6.2-sol-medium/results/reports/sol-extension/report.md)
- [gpt-6.2-sol · medium · attempts and usage](../../../evaluations/gpt-6.2-sol-medium/results/scores.json)
- [gpt-6.2-sol · medium · settings](../../../evaluations/gpt-6.2-sol-medium/evaluation.json)
- [gpt-6.2-sol · medium · conditions](../../../evaluations/gpt-6.2-sol-medium/results/conditions.json)
- [gpt-6.2-sol · xhigh · report](../../../evaluations/gpt-6.2-sol-xhigh/results/reports/sol-extension/report.md)
- [gpt-6.2-sol · xhigh · attempts and usage](../../../evaluations/gpt-6.2-sol-xhigh/results/scores.json)
- [gpt-6.2-sol · xhigh · settings](../../../evaluations/gpt-6.2-sol-xhigh/evaluation.json)
- [gpt-6.2-sol · xhigh · conditions](../../../evaluations/gpt-6.2-sol-xhigh/results/conditions.json)
- [Profile, selection and source checksums](report-inputs.json)
- [Detailed tables](tables.csv)
- [Point outcomes and associated observations](points.json)
- [Counts, token coverage and costs by band](workload-bands.csv)
- [Observed transition bounds](transitions.csv)
- [Chart definitions and populations](chart-metadata.json)
- [Exploratory Spearman correlations and sample counts](correlations.csv)
