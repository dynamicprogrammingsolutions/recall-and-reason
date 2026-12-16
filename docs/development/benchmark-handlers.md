# Benchmark handler implementation references

For a runnable walkthrough, see [Create or change a benchmark](creating-benchmarks.md). The [workflow specification](specifications/benchmark-workflow/product-spec.md) defines the public handler interface. The [arithmetic specification](../../benchmarks/arithmetic/specification/product-spec.md) defines the grid-specific behavior. This map identifies the implementations used by the working examples.

## Workflow dispatch

- [`workflow_generation.py`](../../recallbench/workflow_generation.py) resolves ordered generation and parses stage and report declarations. The [paired-grid example](../../benchmarks/arithmetic/experiments/paired-grid/README.md) uses [local handlers](../../benchmarks/arithmetic/experiments/paired-grid/stages/grid.py) for offline preparation and a separate model-backed evaluation.
- [`workflow_evaluation.py`](../../recallbench/workflow_evaluation.py) resolves ordered evaluation definitions and their directories for both inspection and execution. [`render`](../../benchmarks/arithmetic/experiments/paired-grid/stages/grid.py) reads the prepared grid through `ctx.stage_dir("generate")` and writes each prompt to `ctx.output_dir`. The `--through render` prefix needs no model access. The next stages use the [single-prompt facility](../../recallbench/workflow_measurements.py) to submit and score requests.
- [`workflow_execute.py`](../../recallbench/workflow_execute.py) orchestrates the frozen-prompt measurement workflow. [`workflow_points.py`](../../recallbench/workflow_points.py) forwards the configured condition and options to the selected evaluator. The [pilot evaluator](../../benchmarks/arithmetic/shuffled-javascript/experiments/structure-pilot/stages/evaluate.py) demonstrates explicit skips.
- [`workflow_named_reports.py`](../../recallbench/workflow_named_reports.py) resolves one named report and its input paths. Generation and evaluation selectors refer to their owning stages. Comparison reports resolve from the selected comparison file. [The example comparison](../../benchmarks/arithmetic/experiments/paired-grid/comparisons/table-and-javascript/comparison.json) chooses the participating evaluations through its own handler options.
- [`workflow_report.py`](../../recallbench/workflow_report.py) and [`workflow_comparison.py`](../../recallbench/workflow_comparison.py) resolve standalone and comparison evidence for the frozen-prompt profiles.

## Merging plan results

[`workflow_merge.py`](../../recallbench/workflow_merge.py) resolves result templates, stages changes, and publishes completed files after validation. The frozen-prompt facility combines rows by stable observation identity. Ordered evaluations opt into [their own merger](creating-benchmarks.md#support-merging-when-your-evidence-has-a-stable-identity). This operation runs separately from the stage sequence. The older `import --from-run` command still accepts low-level scored workspaces.

## Evaluation-owned recovery

`ctx.remaining` conveys the caller’s request to fill gaps. The [paired-grid handler](../../benchmarks/arithmetic/experiments/paired-grid/stages/grid.py) delegates to `PromptMeasurement`, which reuses complete scored repeats and recovers pending responses from a private journal. The [ordered pair](../../examples/ordered-pair/pair.py) reads its generation config directly and defines a complete trial as two calls on the same local cache. Both use the same ordered dispatcher. Neither requires a framework-level completion callback.

## Adding a named report

Place a `reports` list on the producing stage or on a comparison. Each declaration has a local `id`, a `use` reference and optional `options`. The callable receives `ctx` and the options as keyword arguments. Resolve saved artifacts through `ctx.stage_dir(...)` and write the chosen layout under `ctx.output_dir`. The report may use multiple input stages, and no later producer should depend on its output.

The [paired-grid handlers](../../benchmarks/arithmetic/experiments/paired-grid/stages/grid.py) demonstrate all three owners. `workload` reads generation metrics. `accuracy` receives the evaluation context for its score stage. `compare` selects contexts from `ctx.evaluations` by ID. The comparison's own `ctx.path(...)` resolves relative to `comparison.json`, while each selected context's `path(...)` resolves relative to its evaluation. Both reporters reuse the arithmetic statistics helpers and call `PromptMeasurement.compatible_scores` to apply the same identity checks as remaining-work execution. The dispatcher has no knowledge of the score format.

Use `--output` for previews. Links in a preview must resolve from the actual output location back to the original evidence. The [CLI tests](../../tests/test_named_reports.py) demonstrate an alternate comparison, a separate result root, an absent evaluation, and local handlers producing arbitrary nested artifacts.

## Batched recall handlers

The [recall example](../../benchmarks/recall/experiments/batched-recall/README.md) uses [experiment-owned stages](../../benchmarks/recall/experiments/batched-recall/stages/recall.py). `select` reads the frozen source manifest, keeps the source batch ordinal and saves the ordered request separately from its keys. `replay` reads the matching archived responses and checks the historical verdicts before writing a public score export. Both the original `recall-bench rescore` command and replay use [`apply_aliases`](../../recallbench/benchmark.py) and [`score_jobs`](../../recallbench/runner.py). The shared dispatcher never expands a batch into ten measurement slots.

The reporters read the complete saved export, using item rows for grades and request records for usage. The [CLI tests](../../tests/test_batched_recall.py) cover an archive-free rebuild and a local reply fixture with a reviewed alias, duplicate and missing IDs, incomplete cost coverage and an explicit zero token count. The actual historical reply journal is excluded from the repository.

## Arithmetic handlers

| Responsibility | Current code or evidence |
| --- | --- |
| Generate immutable samples | `gridbench.generate`, `gridbench.loop`, and `gridbench.rectangle`. Portable family settings live in generation configs. |
| Render and supply source maps | `gridbench.loop_render`, with matched renderings derived from the same program. |
| Verify and measure | `gridbench.analyze`, `gridbench.loop_analyze`, `gridbench.loop_trace`, and the rectangular shape measurement in `gridbench.rectangle`. |
| Stage, execute, and score | `gridbench.loop_shape_matrix_stage`, `gridbench.loop_shape_evaluate`, and `gridbench.sweep` contain existing entry points. They use the Crystal Lattice adapter and shared runner in `recallbench`. |
| Import and backfill | `gridbench.loop_trace_archive` replays frozen samples, checks the prompt and answer, and when local journals are available checks the logged prompt. Join new metrics using verified prompt identity and preserve original scored outcomes. Record analyzer version and backfill coverage. |
| Report | The pilot uses `gridbench.model_report:render` and `gridbench.comparison_report:render`. `gridbench.workflow_report` supplies shared arithmetic reporting helpers. The paired-grid workload report is local to that experiment. |
