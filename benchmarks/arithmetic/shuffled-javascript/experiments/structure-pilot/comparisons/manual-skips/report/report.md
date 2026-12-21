# Explicit skip decisions on four shuffled prompts

4 frozen prompts · 2 model conditions · measured outcomes and evaluator assumptions.

- GPT-6 Luna · medium · api / flex (4), unknown authentication / unknown tier (1). Agent api-flex-reason. Effective effort unavailable for 5/5 attempts.
- GPT-6 Sol · medium · No recorded attempts.

This example assigns two Sol prompts by hand. Light green marks an assumed pass; orange marks an assumed fail. Gray prompts have no assigned outcome. Assumptions add no attempts, usage, or cost. Combined points count measured and assumed passes over all four prompts.

## Model totals

| Evaluation | Measured correct/resolved | Combined passes/cohort | Assumed pass | Assumed fail | Unknown | Correct/scored attempts | Reasoning correct/all | Estimated cost (coverage) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| GPT-6 Luna · medium | 3/4 | 3/4 | 0 | 0 | 0 | 3/4 | 3,954 / 3,522 (n=3/4) | $0.003834 (4/5) |
| GPT-6 Sol · medium | — | 1/4 | 1 | 1 | 2 | — | — / — (n=0/0) | — (0/0) |


## Per frozen setting

### 4×4, 1, 1

| Evaluation | Measured correct/resolved | Combined passes/cohort | Assumed pass | Assumed fail | Unknown | Correct/scored attempts |
| --- | --- | --- | --- | --- | --- | --- |
| GPT-6 Luna · medium | 1/1 | 1/1 | 0 | 0 | 0 | 1/1 |
| GPT-6 Sol · medium | — | 1/1 | 1 | 0 | 0 | — |


### 2×2, 1, 23

| Evaluation | Measured correct/resolved | Combined passes/cohort | Assumed pass | Assumed fail | Unknown | Correct/scored attempts |
| --- | --- | --- | --- | --- | --- | --- |
| GPT-6 Luna · medium | 0/1 | 0/1 | 0 | 0 | 0 | 0/1 |
| GPT-6 Sol · medium | — | 0/1 | 0 | 0 | 1 | — |


### 4×4, 1, 14

| Evaluation | Measured correct/resolved | Combined passes/cohort | Assumed pass | Assumed fail | Unknown | Correct/scored attempts |
| --- | --- | --- | --- | --- | --- | --- |
| GPT-6 Luna · medium | 1/1 | 1/1 | 0 | 0 | 0 | 1/1 |
| GPT-6 Sol · medium | — | 0/1 | 0 | 1 | 0 | — |


### 5×5, 1, 1

| Evaluation | Measured correct/resolved | Combined passes/cohort | Assumed pass | Assumed fail | Unknown | Correct/scored attempts |
| --- | --- | --- | --- | --- | --- | --- |
| GPT-6 Luna · medium | 1/1 | 1/1 | 0 | 0 | 0 | 1/1 |
| GPT-6 Sol · medium | — | 0/1 | 0 | 0 | 1 | — |


## Effective calculations and mean open formulas

![Effective calculations and mean open formulas](charts/open-formulas.png)

[Chart data](charts/open-formulas.csv)

Each circle is one prompt. Mean open formulas divides cumulative open formulas by traced calculations. The raw product is cumulative open formulas weighted by effective/traced work.

## Evidence

- GPT-6 Luna · medium · [Evaluation](../../../evaluations/gpt-6-luna-medium/evaluation.json) · [Full standalone report](../../../evaluations/gpt-6-luna-medium/results/report/report.md) · [Scored attempts and usage](../../../evaluations/gpt-6-luna-medium/results/scores.json) · [Conditions](../../../evaluations/gpt-6-luna-medium/results/conditions.json)
- GPT-6 Sol · medium · [Evaluation](../../../evaluations/gpt-6-sol-medium/evaluation.json) · [Evaluator point results](../../../evaluations/gpt-6-sol-medium/results/point-results/91eb060fb5ecd618788152532ade53d63639c7f5fde69d09c860cc5a50b136be.json)

[Comparison selection](../comparison.json) · [Summary profile](../../../reports/manual-skips.json) · [Frozen prompts](../../../generation/freeze/samples.lock.json) · [Full metrics](../../../generation/freeze/metrics.json) · [Frozen memberships](../../../generation/freeze/groups.json) · [Point outcomes and source observations](points.json) · [Resolved inputs](report-inputs.json) · [Table data](tables.csv) · [Chart definitions](chart-metadata.json) · [Sampled correlations](correlations.csv)
