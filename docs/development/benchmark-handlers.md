# Benchmark handler implementation references

For a runnable walkthrough, see [Create or change a benchmark](creating-benchmarks.md). The [workflow specification](specifications/benchmark-workflow/product-spec.md) defines the public handler interface. The [arithmetic specification](../../benchmarks/arithmetic/specification/product-spec.md) defines the grid-specific behavior. This map identifies the implementations used by the working examples.

## Workflow dispatch

- [`workflow_generation.py`](../../recallbench/workflow_generation.py) resolves ordered generation and parses stage and report declarations. The [paired-grid example](../../benchmarks/arithmetic/experiments/paired-grid/README.md) uses [local handlers](../../benchmarks/arithmetic/experiments/paired-grid/stages/grid.py) for offline preparation and a separate model-backed evaluation.
- [`workflow_evaluation.py`](../../recallbench/workflow_evaluation.py) resolves ordered evaluation definitions and their directories for both inspection and execution. [`render`](../../benchmarks/arithmetic/experiments/paired-grid/stages/grid.py) reads the prepared grid through `ctx.stage_dir("generate")` and writes each prompt to `ctx.output_dir`. The `--through render` prefix needs no model access. The next stages use the [single-prompt facility](../../recallbench/workflow_measurements.py) to submit and score requests.
- [`workflow_execute.py`](../../recallbench/workflow_execute.py) forwards invocation parameters and provides a reusable batch scheduler. [`gridbench.panel`](../../gridbench/panel.py) owns the shuffled panel’s ordered `evaluate` stage, optional coverage inspection, merge selection and handling of `--remaining`. [`gridbench.identity`](../../gridbench/identity.py) defines grid measurement identity and safe execution metadata. The [pilot evaluator](../../benchmarks/arithmetic/shuffled-javascript/experiments/structure-pilot/stages/evaluate.py) demonstrates explicit skips.
- [`workflow_named_reports.py`](../../recallbench/workflow_named_reports.py) resolves one named report and its input paths. Generation and evaluation selectors refer to their owning stages. Comparison reports resolve from the selected comparison file. [The example comparison](../../benchmarks/arithmetic/experiments/paired-grid/comparisons/table-and-javascript/comparison.json) chooses the participating evaluations through its own handler options.
- [`workflow_report.py`](../../recallbench/workflow_report.py) and [`workflow_comparison.py`](../../recallbench/workflow_comparison.py) resolve standalone and comparison evidence for the frozen-prompt profiles.

[`Documents.evaluation`](../../recallbench/workflow_documents.py) applies entry settings to the referenced file before stage validation. All evaluation-relative paths use that file as their base. The [author guide](creating-benchmarks.md#share-an-evaluation-definition) covers reuse and [custom text inspection](creating-benchmarks.md#provide-a-text-inspection).

## Inspect grid coverage

Every plan uses the ordered loader. Structural inspection needs no domain logic. The grid experiment’s optional `inspection.use` calls `gridbench.panel:inspect` with the resolved plan and selection. It reads the same frozen inputs and measurement revision as the `evaluate` and `merge` handlers. An agent switch changes the execution revision. Only a change to relevant settings changes the measurement revision. The grid matcher also checks evaluation, presentation, exact prompt and answer, and repeat. Recovery binds a pending batch to its original execution, even when completed scores could be reused on another route.

`--format text` uses [the grid formatter](../../gridbench/inspection.py). Set `inspection.options.columns` to a list of supported keys in display order. Available keys are `id`, `title`, `model`, `effort`, `agent`, `auth_mode`, `service_tier`, `concurrency`, `requests_per_minute`, `timeout_seconds`, `repeats`, `scored` and `remaining`. `scored` counts covered target repeats. Provider settings describe new requests. The experiment’s `inspection` configuration has no effect on JSON column selection or report profiles.

[Grid condition resolution](../../gridbench/identity.py) reads the [declared paths](creating-benchmarks.md#map-grid-conditions-to-agent-settings) after selecting the configuration and agent. The shipped files work offline without the SDK. Includes, mixins, merge directives, configuration variants and placeholders supplying the selected pair use Crystal Lattice’s configuration functions and their local inputs. This needs the SDK but opens no session. The grid uses the same resolved pair for panel execution and the paired-grid example.

`conditions.json` records the requested pair separately from the public request overrides and their digest. Earlier records keep the pair in `overrides.model` and `overrides.reasoning_effort`. Explicit grid request settings belong in `runtime.overrides`. Keep `use_job_settings=False` when forwarding the grid’s execution arguments to the shared adapter so the job labels cannot change the request.

Include any additional plugin settings that change the answer in `gridbench.identity` before reusing scores. For dynamic instructions or externally expanded configuration, use a distinct evaluation or results root when their equality cannot be established. The [agent tests](../../tests/test_grid_agents.py) exercise coverage, remeasurement, recovery and merged evidence.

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

### Historical cutoff migration

The [cutoff experiment](../../benchmarks/arithmetic/shuffled-javascript/experiments/historical-cutoff/README.md) uses ordered `freeze` and `evaluate` handlers. Its [selector](../../benchmarks/arithmetic/shuffled-javascript/experiments/historical-cutoff/stages/selection.py) passes unclassified instance omissions to the existing executor. [Cutoff reporting](../../gridbench/cutoff_report.py) uses the frozen memberships, model-specific populations, shared chart code and a comparison pinned to the archived observations. The [offline tests](../../tests/test_historical_cutoff.py) use the ordinary CLI, checked-in evidence and a simulated provider for schedule and retry checks.

Maintainers with the complete original journals can run the following from the repository root. Choose an empty workspace. The [migration handler](../../benchmarks/arithmetic/shuffled-javascript/experiments/historical-cutoff/stages/migrate.py) reads the original [source workflow](../../benchmarks/arithmetic/shuffled-cutoff/workflow.json) and writes candidate scored stores, execution provenance and a low-level replay workspace. It does not publish or overwrite the experiment.

```bash
study=benchmarks/arithmetic/shuffled-javascript/experiments/historical-cutoff
benchmark-workflow import --config "$study/migration.json" --workspace scratch/cutoff-import
```

Verify the per-evaluation `scores.json` and the selected observation digests in `executions/historical.json` against the existing exports. Equivalent Git references in `conditions.json` can use different commits. The private source archive at `.migration/archive/task-180/` preserves file checksums and original relative paths. Ignored `runs/imported/<evaluation>/<invocation>/requests.jsonl` files within the experiment contain only the selected shuffled journal entries. Never include either tree in a public export.

### Combined plans and shared evaluations

The [extended revision](../../benchmarks/arithmetic/shuffled-javascript/experiments/historical-cutoff/extended.json) and the original cutoff share the evaluation stores. `sample_group` resolves the selected IDs from the frozen membership before scoring, computing remaining work or reporting. The [combined-plan tests](../../tests/test_combined_cutoff.py) use the ordinary runtime scheduler and a local stand-in for hosted responses. They check empty stores, selected models followed by the rest, the medium-only variant, out-of-scope observations, retries and isolation of the historical reports.

`archived_configs` holds references to original credential-free Crystal files for offline import. The three agents available for new calls share the study’s `crystal.json`. The extension import takes the original four-model export plus the Sol and corrected panel archives. It requires the complete private journals. With those available, reproduce the candidate in an empty workspace from the repository root.

```bash
study=benchmarks/arithmetic/shuffled-javascript/experiments/historical-cutoff
benchmark-workflow import --config "$study/extended/migration.json" --workspace scratch/extension-import
```

Compare `scratch/extension-import/extended.json` with the [recorded mapping](../../benchmarks/arithmetic/shuffled-javascript/experiments/historical-cutoff/executions/extended.json). This captures original and matched coverage, including the 95 excluded ordered observations in the extension. The [historical coverage export](../../benchmarks/arithmetic/shuffled-javascript/experiments/historical-cutoff/comparisons/historical/report/prompt-coverage.csv) maps selected observations to the original score and prompt identities. Older source snapshots, including the uncorrected attempts, stay in the local archive.

### Complete recall studies

The [recall execution handler](../../recallbench/effort_study.py) prepares `make_jobs` requests from the ordered question manifest. It uses `score_jobs` with the evaluation's reviewed aliases, saves request usage once and records the source run, original request key, repeat, normalized batch, prompt hash and item IDs. The [report handlers](../../recallbench/effort_reports.py) read this export without requiring the journal. [Recovery and accounting tests](../../tests/test_effort_studies.py) include a failure during export followed by reuse of the private journal.

The [mixed source mapping](../../benchmarks/recall/experiments/mixed-efforts/archive.json) treats `final` and `astra` as the original low-effort sources. The [strict source mapping](../../benchmarks/recall/experiments/paper-depth-strict/archive.json) uses the three confirmation runs and the follow-up. For both, the combined low-effort score file is a verification reference. Source-local batch numbers can repeat. Match the complete prompt, model and repeat before joining item grades by question ID. Compare each original per-effort matrix, the PopQA subset and the strict confirmation counts. Keep usage missing if the journal omitted it. Never sum question rows to obtain cost.
