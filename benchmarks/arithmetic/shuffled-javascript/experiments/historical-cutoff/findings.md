# Accuracy and reasoning effort on 40 shuffled JavaScript puzzles

*Analysis of the combined panel on December 25, 2026, before the GLM run.*

**GPT-6 Astra and GPT-5.2 tied for the highest score at 35/40.** The newer
Astra models used fewer reasoning tokens, but they lost ground on the hardest
puzzles. At medium effort, GPT-6.2 Astra solved 31 and GPT-6.3 Astra solved 23.
Every puzzle GPT-6.3 solved was also solved by GPT-6.2.

The Sol results show how much the effort setting can matter. GPT-6.2 Sol
solved 17 puzzles at medium and 27 at xhigh. Even at xhigh it fell five
puzzles short of GPT-6.1 Sol at medium.

## What the scores measure

Each model received the same 40 tool-free tasks. Each task asks for the exact
integers printed by a JavaScript program whose definitions appear out of order.
We selected five puzzles in each of eight bands of **effective calculations**.
A calculation counts as effective if changing its result to another permitted
value can change the final answer. The bands describe workload. Puzzles with
similar counts can differ in other ways, including the depth of their dependencies.

The panel had one graded answer per puzzle for each of 16 GPT evaluations,
including two effort settings for GPT-6.2 Sol. That gives 640 grades, of which
379 were correct. The report also retained 114 ungraded attempts from earlier
credential errors, rejected Flex requests and a cancellation. Each of those
GPT puzzle slots eventually received a grade. **GLM 5.4 high had no graded
answers** at this point, so its accuracy and rank were unknown.

The table is ordered by accuracy. Token counts are rounded means of reported
reasoning tokens per graded answer. The last column uses only correct answers.

| Model | Requested effort | Correct | Accuracy | Tokens, all | Tokens, correct |
| --- | --- | ---: | ---: | ---: | ---: |
| GPT-5.2 | medium | 35/40 | 87.5% | 8,613 | 7,861 |
| GPT-6 Astra | medium | 35/40 | 87.5% | 2,327 | 2,242 |
| GPT-6.1 Sol | medium | 32/40 | 80.0% | 2,348 | 1,746 |
| GPT-5.4 | medium | 31/40 | 77.5% | 11,299 | 8,811 |
| GPT-6.2 Astra | medium | 31/40 | 77.5% | 1,163 | 662 |
| GPT-6.2 Sol | xhigh | 27/40 | 67.5% | 6,100 | 2,867 |
| GPT-5.5 | medium | 26/40 | 65.0% | 6,796 | 4,469 |
| GPT-5.6 Sol | medium | 26/40 | 65.0% | 3,678 | 2,661 |
| GPT-6 Sol | medium | 24/40 | 60.0% | 3,738 | 1,485 |
| GPT-6.3 Astra | medium | 23/40 | 57.5% | 808 | 269 |
| GPT-6.1 Terra | medium | 18/40 | 45.0% | 742 | 533 |
| GPT-6.2 Sol | medium | 17/40 | 42.5% | 1,471 | 310 |
| GPT-5.4 mini | medium | 17/40 | 42.5% | 9,450 | 2,925 |
| GPT-5.6 Terra | medium | 15/40 | 37.5% | 2,475 | 1,494 |
| GPT-6 Luna | medium | 11/40 | 27.5% | 1,794 | 517 |
| GPT-5.6 Luna | medium | 11/40 | 27.5% | 2,798 | 1,193 |
| GLM 5.4 | high | — | — | — | — |

## Where the Astra scores diverged

The three Astra models were close on the 20 puzzles below 128 effective
calculations. GPT-6 and GPT-6.2 solved all 20, and GPT-6.3 solved 19.
On the **ten puzzles with at least 320 effective calculations**, their scores
were **9/10, 3/10 and 0/10**, respectively.

| Effective calculations | GPT-6 Astra | GPT-6.2 Astra | GPT-6.3 Astra |
| --- | ---: | ---: | ---: |
| 8–23 | 5/5 | 5/5 | 5/5 |
| 24–47 | 5/5 | 5/5 | 5/5 |
| 48–79 | 5/5 | 5/5 | 4/5 |
| 80–127 | 5/5 | 5/5 | 5/5 |
| 128–199 | 3/5 | 4/5 | 3/5 |
| 200–319 | 3/5 | 4/5 | 1/5 |
| 320–511 | 5/5 | 3/5 | 0/5 |
| 512–799 | 4/5 | 0/5 | 0/5 |

GPT-6.2 actually outscored GPT-6 by two puzzles in the middle bands from
128 through 319. The reversal above 319 explains the overall gap. The largest
workloads solved were 764, 441 and 283 calculations, respectively. These
are observed successes on this sample. Each model also missed easier puzzles.

For GPT-6.2 and GPT-6.3 all 40 graded answers per model came through the
Standard API. They solved 23 of the same puzzles and both missed nine. GPT-6.2
alone solved the remaining eight. Comparing reasoning on **those same 23
successes** avoids giving GPT-6.3 an advantage in the token comparison simply
because it solved fewer hard problems. It averaged 269 reasoning tokens to
GPT-6.2's 390, about 31% fewer.

## How much xhigh recovered for Sol

GPT-6.2 Sol at medium scored 37.5 percentage points below GPT-6.1 Sol at
medium. GPT-6.1 solved all 17 puzzles that GPT-6.2 solved, plus 15 more.
Both missed eight. On the 37 prompts where both used ChatGPT with the default
tier, GPT-6.1 still led **30/37 to 16/37**.

| Effective calculations | GPT-6.1 Sol medium | GPT-6.2 Sol medium | GPT-6.2 Sol xhigh |
| --- | ---: | ---: | ---: |
| 8–23 | 5/5 | 5/5 | 5/5 |
| 24–47 | 5/5 | 5/5 | 5/5 |
| 48–79 | 5/5 | 3/5 | 5/5 |
| 80–127 | 5/5 | 2/5 | 5/5 |
| 128–199 | 4/5 | 0/5 | 2/5 |
| 200–319 | 4/5 | 2/5 | 4/5 |
| 320–511 | 2/5 | 0/5 | 0/5 |
| 512–799 | 2/5 | 0/5 | 1/5 |

The xhigh run retained all 17 medium successes and gained ten, a 25-point
increase. Five gains came below 128 calculations and five above. Mean
reasoning rose from 1,471 to 6,100 tokens per answer, about **4.15×**.
GPT-6.1 Sol at medium solved five more puzzles than GPT-6.2 at xhigh while
using about 62% fewer reasoning tokens per answer.

The two GPT-6.2 effort settings also differed in routing. All xhigh grades
came through the Standard API. Medium used ChatGPT for 37 answers and
Standard API for three. The comparison cannot isolate the effect of effort.

## What the token counts suggest

At equal accuracy, GPT-6 Astra used about 73% fewer reasoning tokens per answer
than GPT-5.2. GPT-6.2 Astra used about 90% fewer than GPT-5.4. The latter pair
solved 28 of the same puzzles, with three unique successes each. On those 28
shared successes, GPT-6.2 Astra averaged 631 reasoning tokens against 5,677
for GPT-5.4. These counts describe reported reasoning usage. Cost estimates
are incomplete, particularly for GPT-6.3 Astra.

One hypothesis is that models allocate different amounts of reasoning at the
same requested effort. The providers did not confirm effective effort for
these observations. One answer per puzzle and five puzzles per band leave
substantial uncertainty about repeatability. The differences here describe
this panel and cannot establish why performance changed or how the models
would rank on other tasks.

A useful follow-up would repeat the same prompts at medium and xhigh for
GPT-6, GPT-6.2 and GPT-6.3 Astra and GPT-6.1 Sol. Holding the endpoint and
tier fixed where supported and collecting multiple repeats would help test
whether more reasoning closes the gap on the harder puzzles. A GLM comparison
can follow once it has graded answers on this same panel.

## Evidence for this snapshot

The [combined plan](plans/combined.json) selects the balanced group from the
[frozen memberships](generation/extended/groups.json). The [combined report](comparisons/combined/report/report.md)
links to the individual model reports. The [totals](comparisons/combined/report/tables.csv),
[band results](comparisons/combined/report/workload-bands.csv) and
[workload bounds](comparisons/combined/report/transitions.csv) support the
summary tables. The paired comparisons match [point outcomes](comparisons/combined/report/points.json)
by sample ID and use the active graded observations in each evaluation's
`scores.json` for route and token comparisons.

This commentary is maintained by hand. Rebuilding the reports can change the
linked evidence while the figures here remain the December 25 snapshot.
