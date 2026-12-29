# GPT-6.1 Terra · medium

**25/40 correct** · 19 invalid-format attempts · 33 unscored · 0 prompts without an attempt. Estimated cost with coverage was $0.375427 (45/73).

The schedule selects 40 of 40 shuffled JavaScript prompts and leaves 0 out. It requests 1 answer per prompt.

Requested effort was medium. chatgpt / default (26), unknown authentication / unknown tier (14), api / flex (33). Agents api-flex-reason, codex-reason. Effective effort unavailable for 73/73 attempts.

Each puzzle asks for the exact output of a shuffled JavaScript program. Points use a strict majority of the repeat target or scored attempts, whichever is larger. The result column shows solved points / selected prompts and correct / scored attempts. Gray marks unresolved points. Reasoning shows mean tokens on correct answers and on all scored attempts, with usage counts.

Width × height, calculations per cell and repeated rule cycles identify each setting. A trailing row count adds a partial cycle. Structural values average over distinct prompts. Cache reads and cumulative open formulas describe the reference calculation, separate from model token usage. Invalid-format replies are unscored, not failures. Valid coverage and all-attempt usage are separate.

## Effective calculations

These bands count traced operations whose result can change the answer.

| Setting or band | Listed / traced / effective | Normative work | Cum. open | Cache reads | Depth | Result points/raw | Reasoning correct/all | Est. cost (coverage) | Invalid format |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 8–23<br>3×3, 2, 1<br>3×3, 1, 1 + 2 rows<br>4×4, 1, 1 + 3 rows<br>6×6, 1, 1<br>4×4, 1, 1 | 22.6/17.2/15.6 | 115.6 | 37.4 | 4.2 | 4.4 | 5/5 · 5/5 + 4 unscored | 112 / 112 (n=5/5) | $0.001262 (1/9) | 0 |
| 24–47<br>4×4, 2, 1<br>5×5, 2, 1<br>4×4, 1, 3<br>3×3, 2, 2<br>5×5, 2, 1 + 1 row | 45.2/39.4/33.8 | 212.4 | 103.8 | 15.6 | 8.8 | 5/5 · 5/5 + 1 unscored | 206 / 206 (n=5/5) | $0.006020 (4/6) | 0 |
| 48–79<br>7×7, 2, 1 + 2 rows<br>5×5, 2, 3 + 1 row<br>2×2, 1, 12 + 1 row<br>4×4, 2, 1 + 3 rows<br>4×4, 1, 5 + 2 rows | 96/82.6/61.8 | 484.8 | 385.4 | 52.6 | 16.8 | 3/5 · 3/5 | 504 / 553 (n=3/5) | $0.019618 (5/5) | 0 |
| 80–127<br>8×8, 1, 3<br>4×4, 2, 4<br>9×9, 1, 2 + 6 rows<br>6×6, 2, 1 + 4 rows<br>2×2, 1, 23 | 149.6/115.2/105.6 | 765 | 724.4 | 73.6 | 20.8 | 3/5 · 3/5 | 702 / 665 (n=3/5) | $0.026618 (5/5) | 0 |
| 128–199<br>4×4, 1, 22 + 1 row<br>8×8, 1, 5<br>5×5, 1, 7<br>4×4, 1, 14<br>9×9, 1, 3 + 4 rows | 270.8/223.4/172 | 1750.6 | 2140.6 | 186.8 | 32.6 | 4/5 · 4/5 + 4 unscored | 2,286 / 2,222 (n=4/5) | $0.063288 (9/9) | 4 |
| 200–319<br>6×6, 2, 4 + 3 rows<br>4×4, 2, 7 + 3 rows<br>7×7, 2, 3 + 4 rows<br>5×5, 1, 12 + 4 rows<br>8×8, 2, 3 + 4 rows | 338/314.8/262 | 1831.6 | 2288.2 | 259 | 33.8 | 5/5 · 5/5 + 4 unscored | 2,531 / 2,531 (n=5/5) | $0.067190 (9/9) | 4 |
| 320–511<br>6×6, 1, 13 + 5 rows<br>8×8, 1, 8 + 7 rows<br>10×10, 1, 7 + 9 rows<br>6×6, 1, 17 + 2 rows<br>9×9, 1, 7 + 5 rows | 618.4/518.6/405 | 4094.6 | 5969.4 | 464.4 | 36.6 | 0/5 · 0/5 + 9 unscored | — / 5,513 (n=0/5) | $0.089117 (6/14) | 5 |
| 512–799<br>6×6, 2, 10 + 5 rows<br>8×8, 2, 6 + 7 rows<br>6×6, 1, 26 + 5 rows<br>7×7, 1, 18 + 4 rows | 863.2/790/658.8 | 5094.8 | 10949.2 | 731.8 | 71.8 | 0/5 · 0/5 + 11 unscored | — / 5,714 (n=0/5) | $0.102314 (6/16) | 6 |
| Overall | 300.5/262.6/214.3 | 1793.7 | 2824.8 | 223.5 | 28.2 | 25/40 · 25/40 + 33 unscored | 1,080 / 2,189 (n=25/40) | $0.375427 (45/73) | 19 |


## Puzzle settings

| Setting or band | Listed / traced / effective | Normative work | Cum. open | Cache reads | Depth | Result points/raw | Reasoning correct/all | Est. cost (coverage) | Invalid format |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 4×4, 1, 1 | 16/11/10 | 79 | 20 | 2 | 3 | 1/1 · 1/1 + 1 unscored | 80 / 80 (n=1/1) | — (0/2) | 0 |
| 3×3, 1, 1 + 2 rows | 15/13/11 | 95 | 28 | 4 | 4 | 1/1 · 1/1 + 1 unscored | 97 / 97 (n=1/1) | — (0/2) | 0 |
| 4×4, 1, 1 + 3 rows | 28/22/17 | 163 | 59 | 9 | 5 | 1/1 · 1/1 + 1 unscored | 142 / 142 (n=1/1) | — (0/2) | 0 |
| 3×3, 2, 1 | 18/18/18 | 84 | 34 | 3 | 6 | 1/1 · 1/1 + 1 unscored | 149 / 149 (n=1/1) | — (0/2) | 0 |
| 6×6, 1, 1 | 36/22/22 | 157 | 46 | 3 | 4 | 1/1 · 1/1 | 90 / 90 (n=1/1) | $0.001262 (1/1) | 0 |
| 4×4, 1, 3 | 48/39/27 | 297 | 151 | 24 | 9 | 1/1 · 1/1 | 152 / 152 (n=1/1) | $0.001581 (1/1) | 0 |
| 4×4, 2, 1 | 32/28/28 | 134 | 56 | 8 | 6 | 1/1 · 1/1 | 169 / 169 (n=1/1) | $0.001346 (1/1) | 0 |
| 3×3, 2, 2 | 36/36/34 | 183 | 96 | 21 | 11 | 1/1 · 1/1 | 192 / 192 (n=1/1) | $0.001439 (1/1) | 0 |
| 5×5, 2, 1 | 50/46/35 | 217 | 110 | 10 | 8 | 1/1 · 1/1 | 190 / 190 (n=1/1) | $0.001654 (1/1) | 0 |
| 5×5, 2, 1 + 1 row | 60/48/45 | 231 | 106 | 15 | 10 | 1/1 · 1/1 + 1 unscored | 327 / 327 (n=1/1) | — (0/2) | 0 |
| 4×4, 2, 1 + 3 rows | 56/50/50 | 248 | 130 | 23 | 12 | 1/1 · 1/1 | 347 / 347 (n=1/1) | $0.002426 (1/1) | 0 |
| 2×2, 1, 12 + 1 row | 50/50/50 | 396 | 459 | 46 | 25 | 0/1 · 0/1 | — / 565 (n=0/1) | $0.003576 (1/1) | 0 |
| 5×5, 2, 3 + 1 row | 160/150/64 | 783 | 598 | 108 | 20 | 1/1 · 1/1 | 750 / 750 (n=1/1) | $0.005334 (1/1) | 0 |
| 4×4, 1, 5 + 2 rows | 88/71/70 | 552 | 482 | 55 | 16 | 0/1 · 0/1 | — / 687 (n=0/1) | $0.004734 (1/1) | 0 |
| 7×7, 2, 1 + 2 rows | 126/92/75 | 445 | 258 | 31 | 11 | 1/1 · 1/1 | 415 / 415 (n=1/1) | $0.003548 (1/1) | 0 |
| 2×2, 1, 23 | 92/92/92 | 732 | 1645 | 88 | 46 | 0/1 · 0/1 | — / 377 (n=0/1) | $0.003141 (1/1) | 0 |
| 6×6, 2, 1 + 4 rows | 120/106/94 | 527 | 310 | 50 | 11 | 1/1 · 1/1 | 577 / 577 (n=1/1) | $0.004226 (1/1) | 0 |
| 4×4, 2, 4 | 128/124/107 | 657 | 564 | 99 | 24 | 1/1 · 1/1 | 705 / 705 (n=1/1) | $0.004794 (1/1) | 0 |
| 9×9, 1, 2 + 6 rows | 216/123/115 | 919 | 497 | 58 | 10 | 1/1 · 1/1 | 824 / 824 (n=1/1) | $0.007378 (1/1) | 0 |
| 8×8, 1, 3 | 192/131/120 | 990 | 606 | 73 | 13 | 0/1 · 0/1 | — / 843 (n=0/1) | $0.007079 (1/1) | 0 |
| 5×5, 1, 7 | 175/165/138 | 1297 | 1255 | 142 | 22 | 1/1 · 1/1 | 1,508 / 1,508 (n=1/1) | $0.009947 (1/1) | 0 |
| 4×4, 1, 14 | 224/204/164 | 1617 | 2032 | 189 | 42 | 1/1 · 1/1 + 1 unscored | 2,393 / 2,393 (n=1/1) | $0.013571 (2/2) | 1 |
| 9×9, 1, 3 + 4 rows | 279/180/166 | 1370 | 983 | 110 | 11 | 0/1 · 0/1 + 1 unscored | — / 1,965 (n=0/1) | $0.011686 (2/2) | 1 |
| 8×8, 1, 5 | 320/238/193 | 1844 | 1557 | 178 | 21 | 1/1 · 1/1 + 1 unscored | 2,292 / 2,292 (n=1/1) | $0.013137 (2/2) | 1 |
| 4×4, 1, 22 + 1 row | 356/330/199 | 2625 | 4876 | 315 | 67 | 1/1 · 1/1 + 1 unscored | 2,952 / 2,952 (n=1/1) | $0.014947 (2/2) | 1 |
| 4×4, 2, 7 + 3 rows | 248/246/227 | 1328 | 1910 | 221 | 48 | 1/1 · 1/1 + 1 unscored | 1,981 / 1,981 (n=1/1) | $0.011502 (2/2) | 1 |
| 7×7, 2, 3 + 4 rows | 350/320/242 | 1683 | 1586 | 243 | 29 | 1/1 · 1/1 + 1 unscored | 2,417 / 2,417 (n=1/1) | $0.011642 (2/2) | 1 |
| 6×6, 2, 4 + 3 rows | 324/296/276 | 1576 | 1578 | 244 | 27 | 1/1 · 1/1 + 1 unscored | 2,473 / 2,473 (n=1/1) | $0.011358 (2/2) | 1 |
| 5×5, 1, 12 + 4 rows | 320/312/282 | 2473 | 4445 | 289 | 39 | 1/1 · 1/1 | 2,875 / 2,875 (n=1/1) | $0.018522 (1/1) | 0 |
| 8×8, 2, 3 + 4 rows | 448/400/283 | 2098 | 1922 | 298 | 26 | 1/1 · 1/1 + 1 unscored | 2,907 / 2,907 (n=1/1) | $0.014167 (2/2) | 1 |
| 6×6, 1, 13 + 5 rows | 498/442/371 | 3505 | 7645 | 411 | 48 | 0/1 · 0/1 + 1 unscored | — / 5,280 (n=0/1) | $0.025283 (2/2) | 1 |
| 10×10, 1, 7 + 9 rows | 790/598/386 | 4698 | 5517 | 512 | 28 | 0/1 · 0/1 + 2 unscored | — / 6,000 (n=0/1) | $0.021415 (1/3) | 1 |
| 6×6, 1, 17 + 2 rows | 624/553/398 | 4392 | 7198 | 521 | 43 | 0/1 · 0/1 + 3 unscored | — / 5,742 (n=0/1) | $0.024756 (2/4) | 2 |
| 9×9, 1, 7 + 5 rows | 612/517/429 | 4064 | 5021 | 445 | 28 | 0/1 · 0/1 + 1 unscored | — / 5,322 (n=0/1) | — (0/2) | 0 |
| 8×8, 1, 8 + 7 rows | 568/483/441 | 3814 | 4466 | 433 | 36 | 0/1 · 0/1 + 2 unscored | — / 5,219 (n=0/1) | $0.017663 (1/3) | 1 |
| 6×6, 2, 10 + 5 rows | 780/761/579 | 4125.5 | 8194 | 701 | 80.5 | 0/2 · 0/2 + 4 unscored | — / 6,373 (n=0/2) | $0.035225 (2/6) | 2 |
| 8×8, 2, 6 + 7 rows | 880/812/652 | 4371 | 6354 | 717 | 50 | 0/1 · 0/1 + 2 unscored | — / 5,372 (n=0/1) | $0.018183 (1/3) | 1 |
| 6×6, 1, 26 + 5 rows | 966/816/720 | 6499 | 19156 | 787 | 73 | 0/1 · 0/1 + 2 unscored | — / 9,013 (n=0/1) | $0.030020 (1/3) | 1 |
| 7×7, 1, 18 + 4 rows | 910/800/764 | 6353 | 12848 | 753 | 75 | 0/1 · 0/1 + 3 unscored | — / 1,440 (n=0/1) | $0.018886 (2/4) | 2 |
| Overall | 300.5/262.6/214.3 | 1793.7 | 2824.8 | 223.5 | 28.2 | 25/40 · 25/40 + 33 unscored | 1,080 / 2,189 (n=25/40) | $0.375427 (45/73) | 19 |


## Effective work and open formulas

![Effective work and open formulas](charts/open-formulas.png)

[Chart data](charts/open-formulas.csv)

Mean open formulas divides cumulative open formulas by traced calculations. The product weights the cumulative count by effective over traced work.

## Reasoning on correct answers

![Reasoning on correct answers](charts/reasoning-vs-effective.png)

[Chart data](charts/reasoning-vs-effective.csv)

Each dot uses one prompt with a correct answer and recorded reasoning usage. The product is effective calculations times mean correct-answer reasoning tokens.

## Evidence

- [Evaluation plan](../../../../../plans/combined.json)
- [Frozen prompts and keys](../../../../../generation/extended/samples.lock.json)
- [Frozen bands](../../../../../generation/extended/groups.json)
- [Full metrics](../../../../../generation/extended/metrics.json)
- [Analysis revision](../../../../../generation/extended/stage-analyze.json)
- [Original execution and archive reconciliation](../../../../../executions/extended.json)
- [Original cutoff sources](../../../../../executions/historical.json)
- [Instance and grouping recipe](../../../../../extended/generation.json)
- [Report profile](../../../../../reports/extended-model.json)
- [Crystal Lattice configuration](../../../../../crystal.json)
- [Evaluation settings](../../../../gpt.json)
- [Attempts and recorded usage](../../scores.json)
- [Runtime and scorer revisions](../../conditions.json)
- [Profile, selection and source checksums](report-inputs.json)
- [Detailed tables](tables.csv)
- [Chart definitions and populations](chart-metadata.json)
- [Exploratory Spearman correlations and sample counts](correlations.csv)
