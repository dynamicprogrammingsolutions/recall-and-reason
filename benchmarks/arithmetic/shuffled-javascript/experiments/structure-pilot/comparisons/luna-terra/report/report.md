# Luna and Terra on four shuffled JavaScript prompts

4 frozen prompts · 2 model conditions · measured evidence only.

- GPT-6 Luna · medium · api / flex (4), unknown authentication / unknown tier (1). Agent api-flex-reason. Effective effort unavailable for 5/5 attempts.
- GPT-6.1 Terra · medium · api / flex (4). Agent api-flex-reason. Effective effort unavailable for 4/4 attempts.

Each evaluation uses the same frozen cohort. A point needs a strict majority of its target repeats or scored attempts, whichever is larger. Reasoning means use reported tokens on correct/all scored attempts. Cost coverage counts estimates across selected attempts, including retries.

## Model totals

| Evaluation | Measured points correct/resolved | Correct/scored attempts | No observations | Unresolved points | Unscored attempts | Reasoning correct/all | Estimated cost (coverage) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| GPT-6 Luna · medium | 3/4 | 3/4 | 0 | 0 | 1 | 3,954 / 3,522 (n=3/4) | $0.003834 (4/5) |
| GPT-6.1 Terra · medium | 3/4 | 3/4 | 0 | 0 | 0 | 359 / 720 (n=3/4) | — (0/4) |


## By effective calculation band

### 8–23

| Evaluation | Measured points correct/resolved | Correct/scored attempts | No observations | Unresolved points | Reasoning correct/all | Estimated cost (coverage) |
| --- | --- | --- | --- | --- | --- | --- |
| GPT-6 Luna · medium | 2/2 | 2/2 | 0 | 0 | 337 / 337 (n=2/2) | $0.000221 (2/3) |
| GPT-6.1 Terra · medium | 2/2 | 2/2 | 0 | 0 | 120 / 120 (n=2/2) | — (0/2) |


### 80–127

| Evaluation | Measured points correct/resolved | Correct/scored attempts | No observations | Unresolved points | Reasoning correct/all | Estimated cost (coverage) |
| --- | --- | --- | --- | --- | --- | --- |
| GPT-6 Luna · medium | 0/1 | 0/1 | 0 | 0 | — / 2,224 (n=0/1) | $0.000634 (1/1) |
| GPT-6.1 Terra · medium | 1/1 | 1/1 | 0 | 0 | 837 / 837 (n=1/1) | — (0/1) |


### 128–199

| Evaluation | Measured points correct/resolved | Correct/scored attempts | No observations | Unresolved points | Reasoning correct/all | Estimated cost (coverage) |
| --- | --- | --- | --- | --- | --- | --- |
| GPT-6 Luna · medium | 1/1 | 1/1 | 0 | 0 | 11,189 / 11,189 (n=1/1) | $0.002980 (1/1) |
| GPT-6.1 Terra · medium | 0/1 | 0/1 | 0 | 0 | — / 1,803 (n=0/1) | — (0/1) |


## Effective calculations and mean open formulas

![Effective calculations and mean open formulas](charts/open-formulas.png)

[Chart data](charts/open-formulas.csv)

Each circle is one prompt. Mean open formulas divides cumulative open formulas by traced calculations. The raw product is cumulative open formulas weighted by effective/traced work.

## Reported reasoning on correct answers

![Reported reasoning on correct answers](charts/reasoning-vs-effective.png)

[Chart data](charts/reasoning-vs-effective.csv)

Each circle shows mean reasoning tokens for successful answers on one prompt. Prompts without successful reported usage appear only on the outcome chart.

## Evidence

- GPT-6 Luna · medium · [Evaluation](../../../evaluations/gpt-6-luna-medium/evaluation.json) · [Full standalone report](../../../evaluations/gpt-6-luna-medium/results/report/report.md) · [Scored attempts and usage](../../../evaluations/gpt-6-luna-medium/results/scores.json) · [Conditions](../../../evaluations/gpt-6-luna-medium/results/conditions.json)
- GPT-6.1 Terra · medium · [Evaluation](../../../evaluations/gpt-6.1-terra-medium/evaluation.json) · [Full standalone report](../../../evaluations/gpt-6.1-terra-medium/results/report/report.md) · [Scored attempts and usage](../../../evaluations/gpt-6.1-terra-medium/results/scores.json) · [Conditions](../../../evaluations/gpt-6.1-terra-medium/results/conditions.json)

[Comparison selection](../comparison.json) · [Summary profile](../../../reports/summary.json) · [Frozen prompts](../../../generation/freeze/samples.lock.json) · [Full metrics](../../../generation/freeze/metrics.json) · [Frozen memberships](../../../generation/freeze/groups.json) · [Point outcomes and source observations](points.json) · [Resolved inputs](report-inputs.json) · [Table data](tables.csv) · [Chart definitions](chart-metadata.json) · [Sampled correlations](correlations.csv)
