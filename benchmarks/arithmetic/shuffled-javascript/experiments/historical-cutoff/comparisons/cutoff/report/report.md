# Shuffled JavaScript · Historical cutoff

**94/228 correct** across 4 evaluations · 2 unscored · 77 frozen shuffled JavaScript prompts.

0 selected model–prompt combinations have no attempt. Only scored answers enter accuracy.

The schedule varies by model. Compare results within bands and check sample counts before comparing totals.

## Coverage and measured results

| Model | Requested effort | Observed effort | Selected | Outside schedule | Correct / scored | Unscored | Reasoning correct / all | Estimated cost (coverage) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| gpt-6-luna | medium | — | 62 | 15 | 19/62 | 0 | 577 / 1,028 (n=19/62) | $0.0426 (62/62) |
| gpt-5.6-luna | medium | — | 44 | 33 | 22/44 | 0 | 1,049 / 1,759 (n=22/44) | $0.1026 (44/44) |
| gpt-5.6-terra | medium | — | 67 | 10 | 26/65 | 2 | 2,084 / 2,726 (n=26/65) | $2.5428 (65/67) |
| gpt-6.1-terra | medium | — | 57 | 20 | 27/57 | 0 | 660 / 552 (n=27/57) | $0.2834 (57/57) |

Reasoning shows mean tokens on correct answers and on all scored attempts, with the counts reporting usage. Cost coverage includes all selected attempts.

Recorded routes by observation are chatgpt / default (228), unknown authentication / unknown tier (2).

Estimated total cost with coverage was $2.971376 (228/230).

Only measured answers contribute. Each chart panel shows a single model. Green indicates a solved prompt, red a failure and gray an unresolved point. Unscheduled prompts have no mark. Correlations use the untransformed coordinates and their product, grouped by model. The analysis is exploratory.

### Execution evidence


| Evaluation | Recorded routes and effort |
| --- | --- |
| GPT-6 Luna · medium | chatgpt / default (62). Agent codex-reason. Effective effort unavailable for 62/62 attempts. |
| GPT-5.6 Luna · medium | chatgpt / default (44). Agent codex-reason. Effective effort unavailable for 44/44 attempts. |
| GPT-5.6 Terra · medium | chatgpt / default (65), unknown authentication / unknown tier (2). Agent codex-reason. Effective effort unavailable for 67/67 attempts. |
| GPT-6.1 Terra · medium | chatgpt / default (57). Agent codex-reason. Effective effort unavailable for 57/57 attempts. |


The source check matched 230 journal requests, 77 prompt and answer pairs and 52 original model-band rows. It excluded 32 ordered prompts and left 0 shuffled observations unmatched.

## What changed when we counted effective work?

In the 108–141 band GPT-5.6 Luna scored **4/6** by listed calculations and **0/6** by effective calculations. The same observations are grouped twice. Listed work includes every operation. Effective work excludes any operation whose result can change without ever affecting the final tuple.

The original sweep stopped GPT-5.6 Luna at 142–199 (0/8), GPT-6.1 Terra at 401–565 (0/5) and GPT-5.6 Terra at 801–1,131 (0/5). Two cancellations left the latter model with only three scored misses in 401–565. Its single success in 566–800 had an all-zero answer. GPT-6 Luna was the earlier reference and had a different sampling schedule.

The archive records medium as the requested effort. Provider-confirmed effort was unavailable. The two cancellations have no route or usage record. The original model selections were made in stages, so a dash can reflect an early stop or a band outside the schedule.

## Listed calculations

Each cell shows correct / scored and mean reasoning tokens over scored answers with usage. A dash indicates no scored answers. Unscored requests are marked separately.

| Calculations | gpt-6-luna | gpt-5.6-luna | gpt-5.6-terra | gpt-6.1-terra |
| --- | --- | --- | --- | --- |
| 12–18 | 5/5 · 253 | 5/5 · 311 | — | — |
| 19–28 | 4/5 · 374 | 5/5 · 455 | — | — |
| 29–43 | 5/5 · 542 | 4/5 · 621 | 5/5 · 519 | 5/5 · 181 |
| 44–66 | 2/5 · 806 | 2/5 · 944 | 2/5 · 742 | 4/5 · 317 |
| 67–89 | 0/5 · 1,051 | 1/5 · 2,149 | 2/5 · 1,391 | 3/5 · 558 |
| 90–107 | 1/5 · 1,509 | 1/5 · 2,376 | 3/5 · 1,697 | 1/5 · 508 |
| 108–141 | 1/6 · 1,303 | 4/6 · 2,619 | 3/6 · 1,637 | 6/6 · 528 |
| 142–199 | 0/8 · 1,371 | 0/8 · 3,425 | 2/8 · 2,505 | 4/8 · 852 |
| 200–282 | 1/9 · 1,333 | — | 6/9 · 3,366 | 3/9 · 743 |
| 283–400 | 0/9 · 1,141 | — | 2/9 · 6,052 | 1/9 · 661 |
| 401–565 | — | — | 0/3 · 6,171 (+2 unscored) | 0/5 · 208 |
| 566–800 | — | — | 1/5 · 2,650 | — |
| 801–1131 | — | — | 0/5 · 1,811 | — |
| Overall | 19/62 · 1,028 | 22/44 · 1,759 | 26/65 · 2,726 (+2 unscored) | 27/57 · 552 |
| Estimated cost | $0.0426 (62/62) | $0.1026 (44/44) | $2.5428 (65/67) | $0.2834 (57/57) |


## Effective calculations

The same observations are regrouped by how many traced calculations can affect the final output. Each cell shows correct / scored and mean reasoning tokens on scored answers with usage.

| Calculations | gpt-6-luna | gpt-5.6-luna | gpt-5.6-terra | gpt-6.1-terra |
| --- | --- | --- | --- | --- |
| 8–11 | 4/4 · 518 | 3/3 · 281 | 1/1 · 3,392 | 0/1 · 516 |
| 12–18 | 6/6 · 355 | 6/6 · 446 | 1/1 · 682 | 1/1 · 112 |
| 19–28 | 4/5 · 406 | 4/5 · 561 | 3/3 · 482 | 3/3 · 137 |
| 29–43 | 2/4 · 829 | 2/3 · 721 | 4/4 · 1,193 | 3/4 · 265 |
| 44–66 | 2/6 · 1,220 | 3/6 · 1,877 | 1/6 · 1,166 | 4/6 · 499 |
| 67–89 | 1/9 · 1,173 | 3/9 · 2,146 | 5/9 · 1,444 | 6/9 · 513 |
| 90–107 | 0/6 · 1,367 | 1/6 · 2,512 | 3/6 · 1,797 | 3/6 · 555 |
| 108–141 | 0/7 · 1,479 | 0/6 · 3,876 | 2/8 · 2,848 | 4/7 · 919 |
| 142–199 | 0/9 · 1,271 | — | 4/9 · 4,190 | 2/9 · 730 |
| 200–282 | 0/4 · 1,094 | — | 2/5 · 5,271 | 1/4 · 897 |
| 283–400 | 0/2 · 960 | — | 0/7 · 5,402 (+2 unscored) | 0/7 · 263 |
| 401–565 | — | — | 0/2 · 2,310 | — |
| 566–800 | — | — | 0/4 · 1,708 | — |
| 801–1131 | — | — | — | — |
| Overall | 19/62 · 1,028 | 22/44 · 1,759 | 26/65 · 2,726 (+2 unscored) | 27/57 · 552 |
| Estimated cost | $0.0426 (62/62) | $0.1026 (44/44) | $2.5428 (65/67) | $0.2834 (57/57) |


## Where passes and failures overlap

First failure is the smallest workload with a missed answer. Last pass is the largest with a correct answer. The midpoint averages these values. Overlap is the last pass minus the first failure, floored at zero. A dash marks an unavailable endpoint. These extremes describe the sample.

| Model | Calculations | First failure | Last pass | Midpoint | Overlap |
| --- | --- | --- | --- | --- | --- |
| gpt-6-luna | Listed | 22 | 228 | 125.0 | 206 |
| gpt-6-luna | Effective | 22 | 75 | 48.5 | 53 |
| gpt-5.6-luna | Listed | 36 | 130 | 83.0 | 94 |
| gpt-5.6-luna | Effective | 22 | 94 | 58.0 | 72 |
| gpt-5.6-terra | Listed | 50 | 576 | 313.0 | 526 |
| gpt-5.6-terra | Effective | 50 | 242 | 146.0 | 192 |
| gpt-6.1-terra | Listed | 50 | 320 | 185.0 | 270 |
| gpt-6.1-terra | Effective | 8 | 282 | 145.0 | 274 |


## Accuracy and reasoning by band

![Exact accuracy and correct-answer reasoning](charts/accuracy-and-efficiency.png)

Gaps indicate unavailable estimates. The x coordinate is the geometric midpoint of each band. [Band data](charts/accuracy-and-efficiency.csv)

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

## Traced calculations and open formulas

![Traced calculations and open formulas](charts/traced-state.png)

[Chart data](charts/traced-state.csv)

The product recovers the sum of open formulas over all traced steps.

## State per reference action

![State per reference action](charts/normative-state.png)

[Chart data](charts/normative-state.csv)

The product recovers cumulative open formulas over traced steps.

## Share of computed reads served by the cache

![Share of computed reads served by the cache](charts/cache-reuse.png)

[Chart data](charts/cache-reuse.csv)

The product recovers cache retrievals across the traced computation.

## Open formulas per effective calculation

![Open formulas per effective calculation](charts/effective-state.png)

[Chart data](charts/effective-state.csv)

The product recovers the sum of open formulas at effective steps.

## Retrieved results per effective calculation

![Retrieved results per effective calculation](charts/effective-retrieval.png)

[Chart data](charts/effective-retrieval.csv)

The product recovers total retrieved results at effective steps.

## Reference density and listed work

![Reference density and listed work](charts/reference-density.png)

[Chart data](charts/reference-density.csv)

The product weights listed operations by mean per-phase reference density.

## Formula depth

![Formula depth](charts/formula-depth.png)

[Chart data](charts/formula-depth.csv)

The product weights effective calculations by the longest chain of dependent formulas.

## Peak dependency breadth

![Peak dependency breadth](charts/dependency-breadth.png)

[Chart data](charts/dependency-breadth.csv)

The product weights effective calculations by the largest dependency level.

## Evidence

- [Evaluation plan](../../../plans/cutoff.json)
- [Frozen prompts and keys](../../../generation/freeze/samples.lock.json)
- [Frozen bands](../../../generation/freeze/groups.json)
- [Full metrics](../../../generation/freeze/metrics.json)
- [Analysis revision](../../../generation/freeze/stage-analyze.json)
- [Original execution and archive reconciliation](../../../executions/historical.json)
- [Instance and grouping recipe](../../../generation.json)
- [Report profile](../../../reports/summary.json)
- [Comparison selection](../comparison.json)
- [Crystal Lattice configuration](../../../crystal.json)
- [gpt-6-luna · report](../../../evaluations/gpt-6-luna-medium/results/report/report.md)
- [gpt-6-luna · attempts and usage](../../../evaluations/gpt-6-luna-medium/results/scores.json)
- [gpt-6-luna · settings](../../../evaluations/gpt-6-luna-medium/evaluation.json)
- [gpt-6-luna · conditions](../../../evaluations/gpt-6-luna-medium/results/conditions.json)
- [gpt-5.6-luna · report](../../../evaluations/gpt-5.6-luna-medium/results/report/report.md)
- [gpt-5.6-luna · attempts and usage](../../../evaluations/gpt-5.6-luna-medium/results/scores.json)
- [gpt-5.6-luna · settings](../../../evaluations/gpt-5.6-luna-medium/evaluation.json)
- [gpt-5.6-luna · conditions](../../../evaluations/gpt-5.6-luna-medium/results/conditions.json)
- [gpt-5.6-terra · report](../../../evaluations/gpt-5.6-terra-medium/results/report/report.md)
- [gpt-5.6-terra · attempts and usage](../../../evaluations/gpt-5.6-terra-medium/results/scores.json)
- [gpt-5.6-terra · settings](../../../evaluations/gpt-5.6-terra-medium/evaluation.json)
- [gpt-5.6-terra · conditions](../../../evaluations/gpt-5.6-terra-medium/results/conditions.json)
- [gpt-6.1-terra · report](../../../evaluations/gpt-6.1-terra-medium/results/report/report.md)
- [gpt-6.1-terra · attempts and usage](../../../evaluations/gpt-6.1-terra-medium/results/scores.json)
- [gpt-6.1-terra · settings](../../../evaluations/gpt-6.1-terra-medium/evaluation.json)
- [gpt-6.1-terra · conditions](../../../evaluations/gpt-6.1-terra-medium/results/conditions.json)
- [Profile, selection and source checksums](report-inputs.json)
- [Detailed tables](tables.csv)
- [Point outcomes and associated observations](points.json)
- [Counts, token coverage and costs by band](workload-bands.csv)
- [Observed transition bounds](transitions.csv)
- [Chart definitions and populations](chart-metadata.json)
- [Exploratory Spearman correlations and sample counts](correlations.csv)
