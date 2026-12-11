# Explicit skip decisions on four shuffled prompts

4 frozen prompts · 2 model conditions · measured outcomes and evaluator assumptions.

This example assigns two Sol prompts by hand. Light green marks an assumed pass; orange marks an assumed fail. Gray prompts have no assigned outcome. Assumptions add no attempts, usage, or cost. Combined points count measured and assumed passes over all four prompts.

## Model totals

| Evaluation | Measured correct/resolved | Combined passes/cohort | Assumed pass | Assumed fail | Unknown | Correct/scored attempts | Reasoning correct/all | Estimated cost (coverage) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| gpt-6-luna · medium (API · explicit effort · Flex) | 3/4 | 3/4 | 0 | 0 | 0 | 3/4 | 3,954 / 3,522 (n=3/4) | $0.003834 (4/5) |
| gpt-6-sol · medium (API · explicit effort · Flex) | — | 1/4 | 1 | 1 | 2 | — | — / — (n=0/0) | — (0/0) |


## Per frozen setting

### 4×4, 1, 1

| Evaluation | Measured correct/resolved | Combined passes/cohort | Assumed pass | Assumed fail | Unknown | Correct/scored attempts |
| --- | --- | --- | --- | --- | --- | --- |
| gpt-6-luna · medium (API · explicit effort · Flex) | 1/1 | 1/1 | 0 | 0 | 0 | 1/1 |
| gpt-6-sol · medium (API · explicit effort · Flex) | — | 1/1 | 1 | 0 | 0 | — |


### 2×2, 1, 23

| Evaluation | Measured correct/resolved | Combined passes/cohort | Assumed pass | Assumed fail | Unknown | Correct/scored attempts |
| --- | --- | --- | --- | --- | --- | --- |
| gpt-6-luna · medium (API · explicit effort · Flex) | 0/1 | 0/1 | 0 | 0 | 0 | 0/1 |
| gpt-6-sol · medium (API · explicit effort · Flex) | — | 0/1 | 0 | 0 | 1 | — |


### 4×4, 1, 14

| Evaluation | Measured correct/resolved | Combined passes/cohort | Assumed pass | Assumed fail | Unknown | Correct/scored attempts |
| --- | --- | --- | --- | --- | --- | --- |
| gpt-6-luna · medium (API · explicit effort · Flex) | 1/1 | 1/1 | 0 | 0 | 0 | 1/1 |
| gpt-6-sol · medium (API · explicit effort · Flex) | — | 0/1 | 0 | 1 | 0 | — |


### 5×5, 1, 1

| Evaluation | Measured correct/resolved | Combined passes/cohort | Assumed pass | Assumed fail | Unknown | Correct/scored attempts |
| --- | --- | --- | --- | --- | --- | --- |
| gpt-6-luna · medium (API · explicit effort · Flex) | 1/1 | 1/1 | 0 | 0 | 0 | 1/1 |
| gpt-6-sol · medium (API · explicit effort · Flex) | — | 0/1 | 0 | 0 | 1 | — |


## Effective calculations and mean open formulas

![Effective calculations and mean open formulas](charts/open-formulas.png)

[Chart data](charts/open-formulas.csv)

Each circle is one prompt. Mean open formulas divides cumulative open formulas by traced calculations. The raw product is cumulative open formulas weighted by effective/traced work.

## Evidence

- gpt-6-luna · medium (API · explicit effort · Flex) · [Evaluation](../../../evaluations/gpt-6-luna-medium-flex/evaluation.json) · [Full standalone report](../../../evaluations/gpt-6-luna-medium-flex/results/report/report.md) · [Scored attempts and usage](../../../evaluations/gpt-6-luna-medium-flex/results/scores.json) · [Conditions](../../../evaluations/gpt-6-luna-medium-flex/results/conditions.json)
- gpt-6-sol · medium (API · explicit effort · Flex) · [Evaluation](../../../evaluations/gpt-6-sol-medium-flex/evaluation.json) · [Evaluator point results](../../../evaluations/gpt-6-sol-medium-flex/results/point-results/fefd78b41c4f4d410893a2a1e54dd54edb7baf61bace3ac65b36a6a733dfd487.json)

[Comparison selection](../comparison.json) · [Summary profile](../../../reports/manual-skips.json) · [Frozen prompts](../../../samples.lock.json) · [Full metrics](../../../analysis/metrics.json) · [Frozen memberships](../../../groups.json) · [Point outcomes and source observations](points.json) · [Resolved inputs](report-inputs.json) · [Table data](tables.csv) · [Chart definitions](chart-metadata.json) · [Sampled correlations](correlations.csv)
