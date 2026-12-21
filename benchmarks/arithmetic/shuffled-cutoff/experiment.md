# Shuffled JavaScript cutoff experiment

The [portable experiment](../shuffled-javascript/experiments/historical-cutoff/README.md) and [comparison](../shuffled-javascript/experiments/historical-cutoff/comparisons/cutoff/report/report.md) contain the migrated evidence. This page documents the earlier sources and replay procedure.

Task 180 measures the accuracy transition for a mixed cohort of frozen shuffled
JavaScript puzzles. Its results provide the historical control for the
focused directions. The [Arithmetic Grid Benchmark product specification](../specification/product-spec.md)
owns the table and chart conventions, and the
[technical specification](../specification/technical-spec.md) defines the work metrics.

## Inputs and coverage

- The archived cohort contains four models at requested medium effort. It has
  230 observations of 77 distinct frozen shuffled prompts. The saved scores
  reconcile with all 52 original model-band rows, including 94 correct, 134
  incorrect, and two unscored observations.
- The local offline replay matched all 230 Task 180 observations to the saved
  requests, regenerated prompts, and answer keys. It recovered the precise
  prompt hashes and the metrics for the primary arithmetic charts. The [execution record](../shuffled-javascript/experiments/historical-cutoff/executions/historical.json) identifies the checks performed against private journals.
- The journal usage for the 228 scored observations reports ChatGPT
  authentication and the default tier. The two unscored observations have
  missing usage and route metadata. The archive identifies the requested
  effort. The provider did not report effective effort.

## Tables and example results

The two tables use the same numeric boundaries, with an additional 8–11 band for the low end of effective work. Each scored cell shows `correct/scored · mean reasoning
tokens for scored answers with usage`. The full table also includes unscored
counts and token coverage. `—` means the model has no scored observation in
that band. Both workload metrics use the same archived scores.

| Work metric | Band | GPT-6 Luna | GPT-5.6 Luna | GPT-5.6 Terra | GPT-6.1 Terra |
| --- | --- | --- | --- | --- | --- |
| Listed calculations | 12–18 | 5/5 · 253 | 5/5 · 311 | — | — |
| Effective calculations | 12–18 | 6/6 · 355 | 6/6 · 446 | 1/1 · 682 | 1/1 · 112 |
| Listed calculations | 108–141 | 1/6 · 1,303 | 4/6 · 2,619 | 3/6 · 1,637 | 6/6 · 528 |
| Effective calculations | 108–141 | 0/7 · 1,479 | 0/6 · 3,876 | 2/8 · 2,848 | 4/7 · 919 |

Each model report includes a setting table, original and effective bands, and links to the recorded attempts and backfilled metrics. Each model and prompt had at most one attempt. The costs below include unscored requests in the coverage denominator.

| Model | Correct/scored | Unscored | Mean reasoning tokens, correct only | Estimated total cost | Cost coverage |
| --- | --- | ---: | ---: | ---: | --- |
| GPT-6 Luna | 19/62 | 0 | 577 | $0.0426 | 62/62 |
| GPT-5.6 Luna | 22/44 | 0 | 1,049 | $0.1026 | 44/44 |
| GPT-5.6 Terra | 26/65 | 2 | 2,084 | $2.5428 | 65/67 |
| GPT-6.1 Terra | 27/57 | 0 | 660 | $0.2834 | 57/57 |

<a id="historical-views-and-proposed-pilot-choices"></a>

## Historical views

The [listed-work and liveness chart](../shuffled-javascript/experiments/historical-cutoff/comparisons/cutoff/report/charts/historical-liveness.png) reproduces the original coordinate pairs. The two unscored observations appear in gray. The original Luna and Terra plots are `luna-results.png` and `terra-results.png` in the archived `results/grid-work/loop-js-cutoff-models-medium/` directory.

## Comparison with the focused directions

The [focused study](../six-directions/README.md) uses Task 180 as its mixed control. GPT-6 Luna used ChatGPT in Task 180 and API Flex in the corrected six-direction run. The two samples also differ. Comparisons across their overlapping workload range are descriptive.

The proposed per-prompt rank correlation and the legacy within-band
comparison are defined in the
[technical specification](../specification/technical-spec.md#aggregation-and-report-implementation).

## Publication and verification

The [portable instructions](../shuffled-javascript/experiments/historical-cutoff/README.md#rebuild-the-saved-reports-offline) rebuild the historical reports without the original archive. The following references apply to the earlier import and trace analysis.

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
