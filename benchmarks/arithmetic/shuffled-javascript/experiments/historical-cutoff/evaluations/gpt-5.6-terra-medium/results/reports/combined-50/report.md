# GPT-5.6 Terra · medium

50 frozen prompts · shuffled-compact-js · 1 target repeat per prompt.

Combined points count passes over all selected prompts, including held and open prompts in the denominator. The total is provisional while prompts remain undecided. Measured accuracy uses graded answers. A held prompt awaits a band decision. Invalid-format replies are unscored, not failures. Valid coverage and all-attempt usage are separate.

**15/40 correct measured answers.** Invalid-format attempts: 0. Unscored attempts: 9. Estimated total cost: $1.366606 (40/49).

Requested effort was medium. chatgpt / default (32), unknown authentication / unknown tier (9), api / flex (8). Agents api-flex-reason, codex-reason. Effective effort unavailable for 49/49 attempts.

## Assigned bands

| Assigned band | Measured correct/scored | Combined passes/cohort | Assumed fail | Held | Undecided (includes held) | Reasoning correct/all | Estimated cost (coverage) | Invalid format |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Band 1<br>4×4, 1, 1; 3×3, 1, 1 + 2 rows; 4×4, 1, 1 + 3 rows; 3×3, 2, 1; 6×6, 1, 1 | 5/5 (100%) | 5/5 | 0 | 0 | 0 | 290 / 290 (n=5/5) | $0.014674 (5/9) | 0 |
| Band 2<br>4×4, 1, 3; 4×4, 2, 1; 3×3, 2, 2; 5×5, 2, 1; 5×5, 2, 1 + 1 row | 5/5 (100%) | 5/5 | 0 | 0 | 0 | 537 / 537 (n=5/5) | $0.034499 (5/6) | 0 |
| Band 3<br>4×4, 2, 1 + 3 rows; 2×2, 1, 12 + 1 row; 5×5, 2, 3 + 1 row; 4×4, 1, 5 + 2 rows; 7×7, 2, 1 + 2 rows | 0/5 (0%) | 0/5 | 0 | 0 | 0 | — / 1,154 (n=0/5) | $0.080950 (5/5) | 0 |
| Band 4<br>2×2, 1, 23; 6×6, 2, 1 + 4 rows; 4×4, 2, 4; 9×9, 1, 2 + 6 rows; 8×8, 1, 3 | 2/5 (40%) | 2/5 | 0 | 0 | 0 | 2,564 / 2,203 (n=2/5) | $0.152310 (5/5) | 0 |
| Band 5<br>5×5, 1, 7; 4×4, 1, 14; 9×9, 1, 3 + 4 rows; 8×8, 1, 5; 4×4, 1, 22 + 1 row | 1/5 (20%) | 1/5 | 0 | 0 | 0 | 3,706 / 4,613 (n=1/5) | $0.313492 (5/5) | 0 |
| Band 6<br>4×4, 2, 7 + 3 rows; 7×7, 2, 3 + 4 rows; 6×6, 2, 4 + 3 rows; 5×5, 1, 12 + 4 rows; 8×8, 2, 3 + 4 rows | 2/5 (40%) | 2/5 | 0 | 0 | 0 | 4,720 / 6,553 (n=2/5) | $0.371932 (5/7) | 0 |
| Band 7<br>6×6, 1, 13 + 5 rows; 10×10, 1, 7 + 9 rows; 6×6, 1, 17 + 2 rows; 9×9, 1, 7 + 5 rows; 8×8, 1, 8 + 7 rows | 0/5 (0%) | 0/5 | 0 | 0 | 0 | — / 2,498 (n=0/5) | $0.209584 (5/6) | 0 |
| Band 8<br>6×6, 2, 10 + 5 rows; 8×8, 2, 6 + 7 rows; 6×6, 1, 26 + 5 rows; 7×7, 1, 18 + 4 rows | 0/5 (0%) | 0/5 | 0 | 0 | 0 | — / 1,954 (n=0/5) | $0.189164 (5/6) | 0 |
| Band 9<br>6×6, 2, 13 + 1 row; 8×8, 1, 23 + 2 rows; 7×7, 1, 30 + 4 rows; 6×6, 2, 21 + 1 row; 8×8, 2, 10 + 6 rows | — | 0/5 | 5 | 0 | 0 | — | — | 0 |
| Band 10<br>7×7, 2, 16 + 2 rows; 8×8, 1, 32 + 6 rows; 6×6, 2, 39 + 3 rows; 7×7, 1, 46 + 4 rows; 8×8, 2, 18 + 6 rows | — | 0/5 | 5 | 0 | 0 | — | — | 0 |
| Overall | 15/40 (38%) | 15/50 | 10 | 0 | 0 | 1,494 / 2,475 (n=15/40) | $1.366606 (40/49) | 0 |


## Effective calculations and mean open formulas

![Effective calculations and mean open formulas](charts/open-formulas.png)

[Chart data](charts/open-formulas.csv)

Each marker represents one puzzle. Orange marks an assumed failure and gray an undecided point. Correlations use observed grades or recorded reasoning usage.

## Evidence

[Evaluation plan](../../../../../plans/combined-50.json) · [Frozen prompts and keys](../../../../../generation/balanced-50/samples.lock.json) · [Frozen memberships](../../../../../generation/balanced-50/groups.json) · [Full metrics](../../../../../generation/balanced-50/metrics.json) · [Analysis revision](../../../../../generation/balanced-50/stage-analyze.json) · [Full scored attempts and usage](../../scores.json) · [Evaluator point results](../../point-results/ee5bc8a25624b1d080a71163b199a0c7ea4669739acdb9e31bff34f6b5017f09.json) · [Condition revisions](../../conditions.json) · [Evaluation settings](../../../../gpt.json) · [Crystal Lattice config](../../../../../crystal.json) · [Report profile](../../../../../reports/balanced-50-model.json) · [Resolved report configuration and input hashes](report-inputs.json) · [Full table data](tables.csv) · [Chart definitions](chart-metadata.json) · [Sampled correlations](correlations.csv)
