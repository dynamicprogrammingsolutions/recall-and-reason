# Balanced panel · Explicit medium via API

**199/280 correct** across 14 evaluations · 0 unscored · 40 frozen shuffled JavaScript prompts.

280 selected model–prompt combinations have no attempt. Only scored answers enter accuracy.

Each of the 14 models targets the same 40 prompts through the API with explicit medium effort. Flex and Standard are identified in the evaluation titles. Missing measurements carry no assumed grade.

## Coverage and measured results

| Evaluation | Prompts attempted | No attempt | Correct / scored | Unscored | Reasoning correct / all | Estimated cost (coverage) |
| --- | --- | --- | --- | --- | --- | --- |
| gpt-5.2 · medium (API · explicit effort · Flex) | 40 | 0 | 35/40 | 0 | 7,861 / 8,613 (n=35/40) | $2.5367 (40/40) |
| gpt-5.4 · medium (API · explicit effort · Flex) | 40 | 0 | 31/40 | 0 | 8,811 / 11,299 (n=31/40) | $3.5663 (40/40) |
| gpt-5.4-mini · medium (API · explicit effort · Flex) | 40 | 0 | 17/40 | 0 | 2,925 / 9,450 (n=17/40) | $0.9035 (40/40) |
| gpt-5.5 · medium (API · explicit effort · Flex) | 40 | 0 | 26/40 | 0 | 4,469 / 6,796 (n=26/40) | $4.4311 (40/40) |
| gpt-6-astra · medium (API · explicit effort · Flex) | 40 | 0 | 35/40 | 0 | 2,242 / 2,327 (n=35/40) | $3.1947 (40/40) |
| gpt-6-sol · medium (API · explicit effort · Flex) | 40 | 0 | 24/40 | 0 | 1,485 / 3,738 (n=24/40) | $0.9211 (40/40) |
| gpt-6.2-astra · medium (API · explicit effort · Standard) | 40 | 0 | 31/40 | 0 | 662 / 1,163 (n=31/40) | $3.2482 (40/40) |
| gpt-5.6-luna · medium (API · explicit effort · Standard) | 0 | 40 | — | 0 | — | — |
| gpt-5.6-sol · medium (API · explicit effort · Standard) | 0 | 40 | — | 0 | — | — |
| gpt-5.6-terra · medium (API · explicit effort · Standard) | 0 | 40 | — | 0 | — | — |
| gpt-6-luna · medium (API · explicit effort · Flex) | 0 | 40 | — | 0 | — | — |
| gpt-6.1-sol · medium (API · explicit effort · Flex) | 0 | 40 | — | 0 | — | — |
| gpt-6.1-terra · medium (API · explicit effort · Flex) | 0 | 40 | — | 0 | — | — |
| gpt-6.2-sol · medium (API · explicit effort · Standard) | 0 | 40 | — | 0 | — | — |

Reasoning shows mean tokens on correct answers and on all scored attempts, with the counts reporting usage. Cost coverage includes all selected attempts.

Recorded routes by observation are api / flex (240), api / default (40).
Estimated total cost with coverage was $18.801622 (280/280).

Each panel describes one evaluation. Only attempted prompts appear in the charts. Green marks a pass, red a failure and gray an unresolved answer. The coverage file also lists every prompt with no attempt. Spearman correlations are exploratory.

## Effective calculations

Each cell gives correct / scored and mean reasoning tokens over scored answers with usage. A dash means no scored answers. Unscored attempts are marked separately.

| Calculations | gpt-5.2 | gpt-5.4 | gpt-5.4-mini | gpt-5.5 |
| --- | --- | --- | --- | --- |
| 8–23 | 5/5 · 649 | 5/5 · 503 | 5/5 · 1,022 | 5/5 · 590 |
| 24–47 | 5/5 · 1,147 | 5/5 · 912 | 5/5 · 2,009 | 5/5 · 906 |
| 48–79 | 5/5 · 2,492 | 4/5 · 3,427 | 2/5 · 3,459 | 4/5 · 2,731 |
| 80–127 | 5/5 · 3,800 | 5/5 · 4,301 | 3/5 · 5,207 | 4/5 · 3,918 |
| 128–199 | 5/5 · 10,165 | 4/5 · 9,965 | 2/5 · 7,054 | 4/5 · 7,586 |
| 200–319 | 5/5 · 11,550 | 2/5 · 11,937 | 0/5 · 9,604 | 1/5 · 8,821 |
| 320–511 | 4/5 · 20,513 | 5/5 · 25,508 | 0/5 · 19,495 | 1/5 · 14,667 |
| 512–799 | 1/5 · 18,585 | 1/5 · 33,837 | 0/5 · 27,751 | 2/5 · 15,148 |
| Overall | 35/40 · 8,613 | 31/40 · 11,299 | 17/40 · 9,450 | 26/40 · 6,796 |
| Estimated cost | $2.5367 (40/40) | $3.5663 (40/40) | $0.9035 (40/40) | $4.4311 (40/40) |


| Calculations | gpt-6-astra | gpt-6-sol | gpt-6.2-astra | gpt-5.6-luna |
| --- | --- | --- | --- | --- |
| 8–23 | 5/5 · 110 | 5/5 · 189 | 5/5 · 82 | — |
| 24–47 | 5/5 · 222 | 5/5 · 409 | 5/5 · 141 | — |
| 48–79 | 5/5 · 551 | 3/5 · 971 | 5/5 · 344 | — |
| 80–127 | 5/5 · 1,009 | 5/5 · 1,637 | 5/5 · 588 | — |
| 128–199 | 3/5 · 1,757 | 4/5 · 3,641 | 4/5 · 888 | — |
| 200–319 | 3/5 · 2,292 | 2/5 · 4,081 | 4/5 · 1,220 | — |
| 320–511 | 5/5 · 5,566 | 0/5 · 9,316 | 3/5 · 2,273 | — |
| 512–799 | 4/5 · 7,112 | 0/5 · 9,662 | 0/5 · 3,771 | — |
| Overall | 35/40 · 2,327 | 24/40 · 3,738 | 31/40 · 1,163 | — |
| Estimated cost | $3.1947 (40/40) | $0.9211 (40/40) | $3.2482 (40/40) | — |


| Calculations | gpt-5.6-sol | gpt-5.6-terra | gpt-6-luna | gpt-6.1-sol |
| --- | --- | --- | --- | --- |
| 8–23 | — | — | — | — |
| 24–47 | — | — | — | — |
| 48–79 | — | — | — | — |
| 80–127 | — | — | — | — |
| 128–199 | — | — | — | — |
| 200–319 | — | — | — | — |
| 320–511 | — | — | — | — |
| 512–799 | — | — | — | — |
| Overall | — | — | — | — |
| Estimated cost | — | — | — | — |


| Calculations | gpt-6.1-terra | gpt-6.2-sol |
| --- | --- | --- |
| 8–23 | — | — |
| 24–47 | — | — |
| 48–79 | — | — |
| 80–127 | — | — |
| 128–199 | — | — |
| 200–319 | — | — |
| 320–511 | — | — |
| 512–799 | — | — |
| Overall | — | — |
| Estimated cost | — | — |


## Where passes and failures overlap

First failure is the smallest workload with a missed answer. Last pass is the largest with a correct answer. The midpoint averages these values. Overlap is the last pass minus the first failure, floored at zero. A dash marks an unavailable endpoint. These extremes describe the sample.

| Model | Calculations | First failure | Last pass | Midpoint | Overlap |
| --- | --- | --- | --- | --- | --- |
| gpt-5.2 | Effective | 398 | 652 | 525.0 | 254 |
| gpt-5.4 | Effective | 64 | 764 | 414.0 | 700 |
| gpt-5.4-mini | Effective | 50 | 164 | 107.0 | 114 |
| gpt-5.5 | Effective | 70 | 764 | 417.0 | 694 |
| gpt-6-astra | Effective | 164 | 764 | 464.0 | 600 |
| gpt-6-sol | Effective | 50 | 283 | 166.5 | 233 |
| gpt-6.2-astra | Effective | 199 | 441 | 320.0 | 242 |
| gpt-5.6-luna | Effective | — | — | — | — |
| gpt-5.6-sol | Effective | — | — | — | — |
| gpt-5.6-terra | Effective | — | — | — | — |
| gpt-6-luna | Effective | — | — | — | — |
| gpt-6.1-sol | Effective | — | — | — | — |
| gpt-6.1-terra | Effective | — | — | — | — |
| gpt-6.2-sol | Effective | — | — | — | — |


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

- [Evaluation plan](../../../plans/api-medium.json)
- [Frozen prompts and keys](../../../extended/samples.lock.json)
- [Frozen bands](../../../extended/groups.json)
- [Full metrics](../../../extended/metrics.json)
- [Analysis revision](../../../extended/provenance.json)
- [Original execution and archive reconciliation](../../../executions/extended.json)
- [Original cutoff sources](../../../executions/historical.json)
- [Instance and grouping recipe](../../../extended/generation.json)
- [Report profile](../../../reports/extended-summary.json)
- [Comparison selection](../comparison.json)
- [Crystal Lattice configuration](../../../crystal-api-flex.json)
- [gpt-5.2 · report](../../../evaluations/gpt-5.2-medium-flex/results/reports/api-medium/report.md)
- [gpt-5.2 · attempts and usage](../../../evaluations/gpt-5.2-medium-flex/results/scores.json)
- [gpt-5.2 · settings](../../../evaluations/gpt-5.2-medium-flex/evaluation.json)
- [gpt-5.2 · conditions](../../../evaluations/gpt-5.2-medium-flex/results/conditions.json)
- [gpt-5.4 · report](../../../evaluations/gpt-5.4-medium-flex/results/reports/api-medium/report.md)
- [gpt-5.4 · attempts and usage](../../../evaluations/gpt-5.4-medium-flex/results/scores.json)
- [gpt-5.4 · settings](../../../evaluations/gpt-5.4-medium-flex/evaluation.json)
- [gpt-5.4 · conditions](../../../evaluations/gpt-5.4-medium-flex/results/conditions.json)
- [gpt-5.4-mini · report](../../../evaluations/gpt-5.4-mini-medium-flex/results/reports/api-medium/report.md)
- [gpt-5.4-mini · attempts and usage](../../../evaluations/gpt-5.4-mini-medium-flex/results/scores.json)
- [gpt-5.4-mini · settings](../../../evaluations/gpt-5.4-mini-medium-flex/evaluation.json)
- [gpt-5.4-mini · conditions](../../../evaluations/gpt-5.4-mini-medium-flex/results/conditions.json)
- [gpt-5.5 · report](../../../evaluations/gpt-5.5-medium-flex/results/reports/api-medium/report.md)
- [gpt-5.5 · attempts and usage](../../../evaluations/gpt-5.5-medium-flex/results/scores.json)
- [gpt-5.5 · settings](../../../evaluations/gpt-5.5-medium-flex/evaluation.json)
- [gpt-5.5 · conditions](../../../evaluations/gpt-5.5-medium-flex/results/conditions.json)
- [gpt-6-astra · report](../../../evaluations/gpt-6-astra-medium-flex/results/reports/api-medium/report.md)
- [gpt-6-astra · attempts and usage](../../../evaluations/gpt-6-astra-medium-flex/results/scores.json)
- [gpt-6-astra · settings](../../../evaluations/gpt-6-astra-medium-flex/evaluation.json)
- [gpt-6-astra · conditions](../../../evaluations/gpt-6-astra-medium-flex/results/conditions.json)
- [gpt-6-sol · report](../../../evaluations/gpt-6-sol-medium-flex/results/reports/api-medium/report.md)
- [gpt-6-sol · attempts and usage](../../../evaluations/gpt-6-sol-medium-flex/results/scores.json)
- [gpt-6-sol · settings](../../../evaluations/gpt-6-sol-medium-flex/evaluation.json)
- [gpt-6-sol · conditions](../../../evaluations/gpt-6-sol-medium-flex/results/conditions.json)
- [Crystal Lattice configuration](../../../crystal-api-standard.json)
- [gpt-6.2-astra · report](../../../evaluations/gpt-6.2-astra-medium-standard/results/reports/api-medium/report.md)
- [gpt-6.2-astra · attempts and usage](../../../evaluations/gpt-6.2-astra-medium-standard/results/scores.json)
- [gpt-6.2-astra · settings](../../../evaluations/gpt-6.2-astra-medium-standard/evaluation.json)
- [gpt-6.2-astra · conditions](../../../evaluations/gpt-6.2-astra-medium-standard/results/conditions.json)
- [gpt-5.6-luna · report](../../../evaluations/gpt-5.6-luna-medium-standard/results/reports/api-medium/report.md)
- [gpt-5.6-luna · settings](../../../evaluations/gpt-5.6-luna-medium-standard/evaluation.json)
- [gpt-5.6-sol · report](../../../evaluations/gpt-5.6-sol-medium-standard/results/reports/api-medium/report.md)
- [gpt-5.6-sol · settings](../../../evaluations/gpt-5.6-sol-medium-standard/evaluation.json)
- [gpt-5.6-terra · report](../../../evaluations/gpt-5.6-terra-medium-standard/results/reports/api-medium/report.md)
- [gpt-5.6-terra · settings](../../../evaluations/gpt-5.6-terra-medium-standard/evaluation.json)
- [gpt-6-luna · report](../../../evaluations/gpt-6-luna-medium-flex/results/reports/api-medium/report.md)
- [gpt-6-luna · settings](../../../evaluations/gpt-6-luna-medium-flex/evaluation.json)
- [gpt-6.1-sol · report](../../../evaluations/gpt-6.1-sol-medium-flex/results/reports/api-medium/report.md)
- [gpt-6.1-sol · settings](../../../evaluations/gpt-6.1-sol-medium-flex/evaluation.json)
- [gpt-6.1-terra · report](../../../evaluations/gpt-6.1-terra-medium-flex/results/reports/api-medium/report.md)
- [gpt-6.1-terra · settings](../../../evaluations/gpt-6.1-terra-medium-flex/evaluation.json)
- [gpt-6.2-sol · report](../../../evaluations/gpt-6.2-sol-medium-standard/results/reports/api-medium/report.md)
- [gpt-6.2-sol · settings](../../../evaluations/gpt-6.2-sol-medium-standard/evaluation.json)
- [Profile, selection and source checksums](report-inputs.json)
- [Detailed tables](tables.csv)
- [Point outcomes and associated observations](points.json)
- [Counts, token coverage and costs by band](workload-bands.csv)
- [Observed transition bounds](transitions.csv)
- [Chart definitions and populations](chart-metadata.json)
- [Exploratory Spearman correlations and sample counts](correlations.csv)
