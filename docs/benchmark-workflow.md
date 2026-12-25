# Run a benchmark plan

A plan names the evaluations in one experiment. An evaluation can measure a model, replay recorded replies or run a local calculation. A report reads saved evidence. If you want to check a published result, start with the report command. Collecting new answers is a separate operation and can incur charges.

## Rebuild a result offline

From the repository root, use Python 3.10 or later in an activated virtual environment. Install the project with `python -m pip install -e .`. The following examples use a POSIX shell.

```bash
plan=benchmarks/arithmetic/experiments/paired-grid/plans/grid.json
benchmark-workflow inspect --plan "$plan"
benchmark-workflow report --plan "$plan" --report summary --output preview
```

Open `preview/comparisons/table-and-javascript/reports/summary/report.md`. Both presentations should have one correct answer and one covered repeat. The report links its table data and the original evidence. The two measurements use the same puzzle. They do not establish which presentation performs better.

`inspect` returns JSON by default. `--format json` makes that choice explicit. `--format text` gives a readable preview, and `--output FILE` also saves the selected format. For example, `benchmark-workflow inspect --plan "$plan" --format text` lists IDs, stages and paths in the paired grid. The [combined panel](../benchmarks/arithmetic/shuffled-javascript/experiments/historical-cutoff/README.md#run-the-final-selection-across-all-models) shows agent settings and remaining repeats instead. A configured inspector can run benchmark code to calculate coverage. Only use trusted configurations and Python code, including for offline reports.

## Choose what to run

| Example | What `execute` does | Starting point |
| --- | --- | --- |
| [Paired grid](../benchmarks/arithmetic/experiments/paired-grid/README.md) | Renders one prompt per presentation, calls the configured model and grades the reply. `--through render` stops before submission. | `benchmarks/arithmetic/experiments/paired-grid/plans/grid.json` |
| [Batched recall](../benchmarks/recall/experiments/batched-recall/README.md) | Replays private archived responses locally. The shipped grades suffice for the reports. | `benchmarks/recall/experiments/batched-recall/plans/replay.json` |
| [Ordered pair](../examples/ordered-pair/README.md) | Makes two local calls per trial and records input bytes and prefix reuse. | `examples/ordered-pair/plan.json` |
| [Frozen JavaScript pilot](../benchmarks/arithmetic/shuffled-javascript/experiments/structure-pilot/README.md) | Measures four frozen prompts per selected model. Its report profiles require `python -m pip install -e '.[plots]'`. | `benchmarks/arithmetic/shuffled-javascript/experiments/structure-pilot/plans/luna-terra.json` |
| [Historical cutoff](../benchmarks/arithmetic/shuffled-javascript/experiments/historical-cutoff/README.md) | The included results leave two cancelled requests eligible for `--remaining`. Use `report --with-summary` to rebuild without calls. | `benchmarks/arithmetic/shuffled-javascript/experiments/historical-cutoff/plans/cutoff.json` |
| [Balanced JavaScript plans](../benchmarks/arithmetic/shuffled-javascript/experiments/historical-cutoff/README.md) | Selects 40 shared prompts for the combined panel or the medium GPT subset. [Add a model or effort](../benchmarks/arithmetic/shuffled-javascript/experiments/historical-cutoff/README.md#add-a-model-or-effort) to extend the panel. | `benchmarks/arithmetic/shuffled-javascript/experiments/historical-cutoff/plans/combined.json` or `plans/medium.json` in that study |
| [Mixed recall](../benchmarks/recall/experiments/mixed-efforts/README.md) and [strict paper-depth recall](../benchmarks/recall/experiments/paper-depth-strict/README.md) | `--remaining` fills ungraded requests. `report --report summary` uses only saved grades. | `plans/efforts.json` in either study |

## Select an input, evaluation or report

These commands use the paired-grid plan above. They run offline. `prepare` rebuilds shared inputs and analysis. `--evaluation` chooses a plan entry. `--through` includes the named stage and every preceding stage in that evaluation. It is safe to stop at `render` in this particular plan.

```bash
benchmark-workflow prepare --plan "$plan"
benchmark-workflow execute --plan "$plan" --evaluation table-medium --through render
benchmark-workflow report --plan "$plan" --stage generation/analyze --report workload --output preview
benchmark-workflow report --plan "$plan" --stage evaluations/table-medium/score --report accuracy --output preview
```

The workload table is in `preview/generation/analyze/reports/workload/tables/workload.md`. The standalone report is in `preview/evaluations/table-medium/results/score/reports/accuracy/report.md`. Reports can be built in any order. After changing inputs or collecting more measurements, rebuild the reports you want to refresh.

## Collect new measurements

For the paired grid, first complete [Crystal Lattice setup](crystal-lattice.md) and check account access to the configured model and tier. **These commands can submit paid requests.** Use a fresh result root to keep new evidence separate from the sample.

```bash
plan=benchmarks/arithmetic/experiments/paired-grid/plans/grid.json
benchmark-workflow execute --plan "$plan" --evaluation table-medium --remaining --results-dir 'fresh/{evaluation}'
benchmark-workflow execute --plan "$plan" --remaining --results-dir 'fresh/{evaluation}'
benchmark-workflow report --plan "$plan" --report summary --results-dir 'fresh/{evaluation}' --output preview
```

The first command measures the table. The second runs the plan and fills gaps, including the JavaScript measurement. A completed wrong answer fills a repeat. An unscored request leaves work open. A plain paired-grid `execute` can append independent measurements. Other experiments define their own completion rules. Structural inspection lists stages and paths. The shuffled grid studies also show pending measurements.

## Pass evaluation parameters

`execute` accepts repeated `--param NAME=JSON` options. Keep the double quotes inside the shell quotes for a JSON string. Each evaluation determines the names it supports. For example, the shuffled grid study accepts a configuration file and agent independently. This preview uses the declared API agent and makes no requests.

```bash
study=benchmarks/arithmetic/shuffled-javascript/experiments/historical-cutoff
benchmark-workflow inspect --plan "$study/plans/medium.json" --param 'agent="api-standard-reason"'
```

Supply the same parameter to `execute --remaining` to fill only the gaps using that agent. Existing eligible answers retain their original routes. See [agent selection and independent runs](../benchmarks/arithmetic/shuffled-javascript/experiments/historical-cutoff/README.md#change-agents-or-collect-an-independent-sample) for a separate results directory and a different configuration file.

## Merge independent results offline

Use `merge` when two runs of the same evaluation plan wrote results to different directories. Give each source with `--from-results`. The destination defaults to the experiment’s configured results path. Use `--results-dir` to create a separate combined set. Choose a destination outside the sources and finish exporting the source runs first.

This example uses the two published grid result directories as separate inputs. It leaves them unchanged and writes the combined result under `scratch/merged-grid`.

```bash
grid=benchmarks/arithmetic/experiments/paired-grid
plan="$grid/plans/grid.json"
benchmark-workflow merge --plan "$plan" \
  --from-results "$grid/evaluations/table-medium/results" \
  --from-results "$grid/evaluations/javascript-medium/results" \
  --results-dir 'scratch/merged-grid/{evaluation}'
benchmark-workflow report --plan "$plan" --report summary \
  --results-dir 'scratch/merged-grid/{evaluation}' --output scratch/merged-preview
```

Open `scratch/merged-preview/comparisons/table-and-javascript/reports/summary/report.md`. It should show two measured answers. Repeating the merge with unchanged inputs returns `files_written` equal to zero. A source may also be a template such as `'run-a/{evaluation}'`. Repeat `--evaluation ID` to select a subset. Supply only sources that contribute evidence for that selection.

A merge preserves separate attempts, including failed attempts and replacements. It never submits requests, pools answers, edits the plan or regenerates reports. For the frozen pilot, explicitly select overlapping invocations with `--run ID` on a standalone report. A comparison can pin `runs` or declare `"overlap": "pool-attempts"`. The paired grid already declares its overlap policy. An incompatible record fails the merge before the staged files are published. Retain the sources and check the plan, input hashes, model, route and grader revision before retrying.

The [frozen pilot](../benchmarks/arithmetic/shuffled-javascript/experiments/structure-pilot/README.md#combine-separate-result-directories), [paired grid](../benchmarks/arithmetic/experiments/paired-grid/README.md#merge-completed-grid-results) and [recall replay](../benchmarks/recall/experiments/batched-recall/README.md#combine-scored-batches) support merging. An ordered experiment defines which of its artifacts can be merged. The local ordered pair has no merge handler.

## Find or redirect files

| Location | Role |
| --- | --- |
| `generation/<stage>/` | Saved shared inputs or analysis under the experiment. |
| `evaluations/<id>/results/<stage>/` | Retained output for an ordered evaluation. `--results-dir` changes the destination on execution and the source on reporting. Include `{evaluation}` to give each entry its own directory. |
| `<stage>/reports/<name>/` | A report on one generation or evaluation stage. |
| `comparisons/<id>/reports/<name>/` | A comparison report, including one selected by the plan default. |
| `runs/<plan>/` | Disposable workspace when needed. `--run-dir` overrides it. Keep pending journals until export succeeds. |

A plan entry names its evaluation file relative to the plan. Each evaluation resolves its paths from that file, including settings overridden in the entry. CLI overrides are relative to the current working directory. `--output` on a report redirects report files while keeping the evidence in place. Without it, a summary still writes to the comparison directory even if you supply `--results-dir`.

The [frozen pilot](../benchmarks/arithmetic/shuffled-javascript/experiments/structure-pilot/README.md#rebuild-or-extend-the-cross-model-comparison) has its own profile commands and `report/` paths. Use `report --plan "$plan" --with-summary` with that pilot's plan to rebuild the model reports and the pinned summary together. For a different set of handlers or a new experiment, see [Create or change a benchmark](development/creating-benchmarks.md).
