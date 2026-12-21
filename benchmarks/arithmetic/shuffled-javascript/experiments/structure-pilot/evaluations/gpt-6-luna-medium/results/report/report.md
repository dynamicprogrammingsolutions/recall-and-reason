# GPT-6 Luna · medium

4 frozen prompts · shuffled-compact-js · 1 target repeat per prompt.

This four-prompt pilot demonstrates grouping and reporting. Its few observations do not establish a model cutoff.

**3/4 correct measured answers.** Unscored attempts: 1. Estimated total cost: $0.003834 (4/5).

Requested effort was medium. api / flex (4), unknown authentication / unknown tier (1). Agent api-flex-reason. Effective effort unavailable for 5/5 attempts.

## Puzzle settings

L/T/S gives listed, traced, and effective calculations. Normative work and cache reads use the shuffled reference strategy. Results show solved/selected prompts followed by correct/scored attempts. A point requires a strict majority of the larger of target repeats and scored attempts. Reasoning shows mean tokens for correct/all scored attempts with usage; n gives their counts. Cost coverage includes retries.

| Width × height, calculations, repeat | L/T/S | Normative work | Cum. open | Cache reads | Depth | Result points/raw | Reasoning correct/all | Cost |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 4×4, 1, 1 | 16/11/10 | 79 | 20 | 2 | 3 | 1/1 · 1/1 | 257 / 257 (n=1/1) | $0.000086 (1/1) |
| 2×2, 1, 23 | 92/92/92 | 732 | 1645 | 88 | 46 | 0/1 · 0/1 | — / 2,224 (n=0/1) | $0.000634 (1/1) |
| 4×4, 1, 14 | 224/204/164 | 1617 | 2032 | 189 | 42 | 1/1 · 1/1 | 11,189 / 11,189 (n=1/1) | $0.002980 (1/1) |
| 5×5, 1, 1 | 25/16/13 | 115 | 33 | 3 | 4 | 1/1 · 1/1 + 1 unscored | 417 / 417 (n=1/1) | $0.000135 (1/2) |
| Overall | 89.2/80.8/69.8 | 635.8 | 932.5 | 70.5 | 23.8 | 3/4 · 3/4 + 1 unscored | 3,954 / 3,522 (n=3/4) | $0.003834 (4/5) |


## Effective calculation bands

Structure columns are means over distinct prompts in each frozen band.

| Width × height, calculations, repeat | L/T/S | Normative work | Cum. open | Cache reads | Depth | Result points/raw | Reasoning correct/all | Cost |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 8–23<br>4×4, 1, 1; 5×5, 1, 1 | 20.5/13.5/11.5 | 97 | 26.5 | 2.5 | 3.5 | 2/2 · 2/2 + 1 unscored | 337 / 337 (n=2/2) | $0.000221 (2/3) |
| 80–127<br>2×2, 1, 23 | 92/92/92 | 732 | 1645 | 88 | 46 | 0/1 · 0/1 | — / 2,224 (n=0/1) | $0.000634 (1/1) |
| 128–199<br>4×4, 1, 14 | 224/204/164 | 1617 | 2032 | 189 | 42 | 1/1 · 1/1 | 11,189 / 11,189 (n=1/1) | $0.002980 (1/1) |
| Overall | 89.2/80.8/69.8 | 635.8 | 932.5 | 70.5 | 23.8 | 3/4 · 3/4 + 1 unscored | 3,954 / 3,522 (n=3/4) | $0.003834 (4/5) |


## Effective bands by direction

The starting puzzle belongs to both directions. Each overall row covers its direction; the puzzle-settings table counts each prompt once.

### Increase repeat

| Width × height, calculations, repeat | L/T/S | Normative work | Cum. open | Cache reads | Depth | Result points/raw | Reasoning correct/all | Cost |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 8–23<br>4×4, 1, 1 | 16/11/10 | 79 | 20 | 2 | 3 | 1/1 · 1/1 | 257 / 257 (n=1/1) | $0.000086 (1/1) |
| 128–199<br>4×4, 1, 14 | 224/204/164 | 1617 | 2032 | 189 | 42 | 1/1 · 1/1 | 11,189 / 11,189 (n=1/1) | $0.002980 (1/1) |
| Overall | 120/107.5/87 | 848 | 1026 | 95.5 | 22.5 | 2/2 · 2/2 | 5,723 / 5,723 (n=2/2) | $0.003066 (2/2) |


### Increase square size

| Width × height, calculations, repeat | L/T/S | Normative work | Cum. open | Cache reads | Depth | Result points/raw | Reasoning correct/all | Cost |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 8–23<br>4×4, 1, 1; 5×5, 1, 1 | 20.5/13.5/11.5 | 97 | 26.5 | 2.5 | 3.5 | 2/2 · 2/2 + 1 unscored | 337 / 337 (n=2/2) | $0.000221 (2/3) |
| Overall | 20.5/13.5/11.5 | 97 | 26.5 | 2.5 | 3.5 | 2/2 · 2/2 + 1 unscored | 337 / 337 (n=2/2) | $0.000221 (2/3) |


## Mean open formulas and effective calculations

![Mean open formulas and effective calculations](charts/open-formulas.png)

[Chart data](charts/open-formulas.csv)

The ordinate is cumulative open formulas divided by traced calculations. The raw product weights that cumulative count by effective/traced work.

## Cache reads per traced calculation

![Cache reads per traced calculation](charts/retrieval-intensity.png)

[Chart data](charts/retrieval-intensity.csv)

The raw product weights cumulative traced cache reads by effective/traced work.

## Normative work per traced calculation

![Normative work per traced calculation](charts/action-intensity.png)

[Chart data](charts/action-intensity.csv)

The raw product weights shuffled-strategy normative work by effective/traced work.

## Dependency depth by direction

![Dependency depth by direction](charts/dependency-depth.png)

[Chart data](charts/dependency-depth.csv)

The raw product gives depth-weighted effective work. Panels use the frozen illustrative shape memberships.

## Measured accuracy by prompt

![Measured accuracy by prompt](charts/accuracy.png)

[Chart data](charts/accuracy.csv)

The ordinate is correct/scored attempts. The raw product is effective work weighted by measured accuracy.

## Reasoning on correct answers

![Reasoning on correct answers](charts/reasoning-vs-effective.png)

[Chart data](charts/reasoning-vs-effective.csv)

Each dot represents a prompt with reasoning usage on a correct attempt. The raw product is effective work times mean correct-answer reasoning tokens.

## Evidence

[Evaluation plan](../../../../plans/luna-terra.json) · [Frozen prompts and keys](../../../../generation/freeze/samples.lock.json) · [Frozen memberships](../../../../generation/freeze/groups.json) · [Full metrics](../../../../generation/freeze/metrics.json) · [Analysis revision](../../../../generation/freeze/stage-analyze.json) · [Full scored attempts and usage](../scores.json) · [Condition revisions](../conditions.json) · [Evaluation settings](../../evaluation.json) · [Crystal Lattice config](../../crystal.json) · [Report profile](../../../../reports/per-model.json) · [Resolved report configuration and input hashes](report-inputs.json) · [Full table data](tables.csv) · [Chart definitions](chart-metadata.json) · [Sampled correlations](correlations.csv)
