# Shuffled JavaScript cutoff experiment

Status: Experiment documentation and pilot choices for review

Task 180 measures the accuracy transition for a mixed cohort of frozen shuffled
JavaScript puzzles. Its reviewed results supply the historical control for the
focused directions. The [Arithmetic Grid Benchmark product specification](../specification/product-spec.md)
owns the table and chart conventions, and the
[technical specification](../specification/technical-spec.md) defines the work metrics.

## Inputs and coverage

- The archived cohort contains four models at requested medium effort. It has
  230 observations of 77 distinct frozen shuffled prompts. The saved scores
  reconcile with all 52 original model-band rows, including 94 correct, 134
  incorrect, and two unscored observations. Use those rows as a migration check.
- The local offline replay matched all 230 Task 180 observations to the saved
  requests, regenerated prompts, and answer keys. It recovered the precise
  prompt hashes and the metrics for the primary arithmetic charts. Use current
  analyzer output and coverage in the report. Record which checks used the
  local journal so the historical verification can be interpreted from the
  published inputs.
- The journal usage for the 228 scored observations reports ChatGPT
  authentication and the default tier. The two unscored observations have
  missing usage and route metadata. The archive identifies the requested
  effort. Record provider-confirmed effort separately where available.

## Tables and example results

Keep the original listed-calculation bands. Propose the same numeric boundaries
for the effective-calculation table, with an additional 8–11 band for the low
end revealed by replay. Each scored cell shows `correct/scored · mean reasoning
tokens for scored answers with usage`. The full table also includes unscored
counts and token coverage. `—` means the model has no scored observation in
that band. Both workload metrics use the same archived scores.

| Work metric | Band | GPT-6 Luna | GPT-5.6 Luna | GPT-5.6 Terra | GPT-6.1 Terra |
| --- | --- | --- | --- | --- | --- |
| Listed calculations | 12–18 | 5/5 · 253 | 5/5 · 311 | — | — |
| Effective calculations | 12–18 | 6/6 · 355 | 6/6 · 446 | 1/1 · 682 | 1/1 · 112 |
| Listed calculations | 108–141 | 1/6 · 1,303 | 4/6 · 2,619 | 3/6 · 1,637 | 6/6 · 528 |
| Effective calculations | 108–141 | 0/7 · 1,479 | 0/6 · 3,876 | 2/8 · 2,848 | 4/7 · 919 |

Use the listed- and effective-work band tables above for the cutoff
comparison. Label each model's requested effort and recorded route. Link the
standard setting/model table from the report so readers can inspect actual
puzzle parameter combinations and their work, structure, scores, reasoning
usage, and cost. Task 180 has one observation per model and prompt, so scored
point and attempt counts coincide.

The full scored export has one row per recorded model and prompt observation.
Include the historical run or phase, sample ID, seed, presentation and prompt
hash, model, requested effort, recorded route and effort evidence when
available, exact outcome and status, recorded input, output, and reasoning
tokens, estimated cost, and elapsed time. The sample ID links to the frozen
answer key, exact puzzle parameters, and backfilled metrics. Summarize sampled
cutoff bands in the report with their counts. The cost summary covers recorded
attempts with available usage, including unscored requests in the coverage
denominator.

| Model | Correct/scored | Unscored | Mean reasoning tokens, correct only | Estimated total cost | Cost coverage |
| --- | --- | ---: | ---: | ---: | --- |
| GPT-6 Luna | 19/62 | 0 | 577 | $0.0426 | 62/62 |
| GPT-5.6 Luna | 22/44 | 0 | 1,049 | $0.1026 | 44/44 |
| GPT-5.6 Terra | 26/65 | 2 | 2,084 | $2.5428 | 65/67 |
| GPT-6.1 Terra | 27/57 | 0 | 660 | $0.2834 | 57/57 |

## Historical views and proposed pilot choices

Reproduce the historical listed calculations × peak live computed values view
from the archive. Use the specification's primary workload and accuracy views
for the effective-work comparison. The local review preview shows both
workload views. The published figure and source data will go with the
canonical report.

The pilot proposes measured outcomes for this cohort, with the two unscored
requests shown in gray. Skipped and unscheduled cells retain their statuses.
For the focused three-repeat comparison, the pilot proposes a majority pass
or fail when two measured attempts agree and gray for an unresolved point.
These choices are part of the pilot review.

## Comparison with the focused directions

Plot each focused direction separately beside the Task 180 mixed control.
Use consistent axes and show the overlapping workload range. The shared
GPT-6 Luna model has historical ChatGPT results in Task 180 and API Flex
results in the corrected six-direction run. Label both and present the side
by side comparison as descriptive. Matched-prompt comparisons require a
verified input match.

The proposed per-prompt rank correlation and the legacy within-band
comparison are defined in the
[technical specification](../specification/technical-spec.md#aggregation-and-report-implementation).

## Publication and verification

Publish the final report with its scored export, updated metrics, chart
metadata, and frozen sample and config references. Give the historical view
an archive link. Reproduce the band rows and chart inputs from the saved
scores and validate the offline backfill against prompt hashes and keys.
Show all cohort selections and exclusions in the coverage summary. Use the
reviewed Task 180 export for the focused-direction report.

## Reproduction references

The [historical results guide](../../../docs/results.md) explains how to
restore the release evidence. The historical cohort and extension inputs are
in `results/grid-work/loop-js-cutoff-models-medium/`. `experiment.py` selects
and evaluates the main bands. `terra_extension.py` adds the historical
upper bands. `report.py` builds the historical band table and figures.

For the offline trace, use `python -m gridbench.loop_trace_archive` with
`--suite results/grid-work/loop-render-suite-eager`,
`--suite results/grid-work/loop-shuffled-low-preview`,
`--run results/grid-work/loop-js-luna-medium`,
`--run results/grid-work/loop-js-luna-medium-low`,
`--run-tree results/grid-work/loop-js-cutoff-models-medium/runs`, and a
new `--out` directory. This legacy path verifies the saved request journals.
The public backfill contract uses frozen definitions and scored evidence and
records the scope of its verification.
[Trace replay instructions](../../../docs/grid-work.md#analyze-archived-javascript-runs-offline)

The workflow import and report can be reproduced after restoring the archive.
The journal adds optional verification and recorded usage where available.

```bash
for stage in import analyze report; do
  python -m recallbench.workflow "$stage" \
    --config benchmarks/arithmetic/shuffled-cutoff/workflow.json \
    --workspace runs/task-240/task-180
done
```

This produces `report/report.md` and its data and figures in the workspace.
