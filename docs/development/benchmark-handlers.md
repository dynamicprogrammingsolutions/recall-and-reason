# Benchmark handler implementation references

The [workflow specification](specifications/benchmark-workflow/product-spec.md) defines the public handler interface. The [arithmetic specification](../../benchmarks/arithmetic/specification/product-spec.md) defines the grid-specific behavior. This map identifies the implementations used by the working examples.

## Workflow dispatch

- [`workflow_generation.py`](../../recallbench/workflow_generation.py) resolves ordered generation and named generation reports. The [paired-grid example](../../benchmarks/arithmetic/experiments/paired-grid/README.md) runs its [local handlers](../../benchmarks/arithmetic/experiments/paired-grid/stages/grid.py) without any model calls.
- [`workflow_evaluation.py`](../../recallbench/workflow_evaluation.py) resolves ordered evaluation definitions and their directories for both inspection and execution. [`render`](../../benchmarks/arithmetic/experiments/paired-grid/stages/grid.py) reads the prepared grid through `ctx.stage_dir("generate")` and writes each prompt to `ctx.output_dir`. The example has no model or scoring dependency.
- [`workflow_execute.py`](../../recallbench/workflow_execute.py) orchestrates the frozen-prompt measurement workflow. [`workflow_points.py`](../../recallbench/workflow_points.py) forwards the configured condition and options to the selected evaluator. The [pilot evaluator](../../benchmarks/arithmetic/shuffled-javascript/experiments/structure-pilot/stages/evaluate.py) demonstrates explicit skips.
- [`workflow_report.py`](../../recallbench/workflow_report.py) and [`workflow_comparison.py`](../../recallbench/workflow_comparison.py) resolve standalone and comparison evidence for the frozen-prompt profiles.

## Arithmetic handlers

| Responsibility | Current code or evidence |
| --- | --- |
| Generate immutable samples | `gridbench.generate`, `gridbench.loop`, and `gridbench.rectangle`. Portable family settings live in generation configs. |
| Render and supply source maps | `gridbench.loop_render`, with matched renderings derived from the same program. |
| Verify and measure | `gridbench.analyze`, `gridbench.loop_analyze`, `gridbench.loop_trace`, and the rectangular shape measurement in `gridbench.rectangle`. |
| Stage, execute, and score | `gridbench.loop_shape_matrix_stage`, `gridbench.loop_shape_evaluate`, and `gridbench.sweep` contain existing entry points. They use the Crystal Lattice adapter and shared runner in `recallbench`. |
| Import and backfill | `gridbench.loop_trace_archive` replays frozen samples, checks the prompt and answer, and when local journals are available checks the logged prompt. Join new metrics using verified prompt identity and preserve original scored outcomes. Record analyzer version and backfill coverage. |
| Report | The pilot uses `gridbench.model_report:render` and `gridbench.comparison_report:render`. `gridbench.workflow_report` supplies shared arithmetic reporting helpers. The paired-grid workload report is local to that experiment. |
