# One grid, two presentations

The [plan](plans/grid.json) evaluates the same arithmetic program as a [positional table](evaluations/table-medium/results/render/prompt.txt) and [compact JavaScript](evaluations/javascript-medium/results/render/prompt.txt). Each evaluation has three stages, `render`, `execute` and `score`. Both request GPT-6 Luna with medium reasoning effort through API Flex.

**A full `execute` can incur provider charges.** The reports below rebuild offline from the saved evidence. Only use trusted configurations and stage code.

## Rebuild the saved reports offline

From the repository root in an activated Python 3.10+ environment, install with `python -m pip install -e .`. The shortest way to rebuild the [comparison](comparisons/table-and-javascript/reports/summary/report.md) is

```bash
plan=benchmarks/arithmetic/experiments/paired-grid/plans/grid.json
benchmark-workflow report --plan "$plan" --report summary
```

The summary reads both score directories directly. The [table report](evaluations/table-medium/results/score/reports/accuracy/report.md) and [JavaScript report](evaluations/javascript-medium/results/score/reports/accuracy/report.md) can be rebuilt in any order.

```bash
benchmark-workflow report --plan "$plan" --stage evaluations/table-medium/score --report accuracy
benchmark-workflow report --plan "$plan" --stage evaluations/javascript-medium/score --report accuracy
```

Each named report writes `report.md` and `data.json` under its own `reports/<name>/` directory. Run `benchmark-workflow inspect --plan "$plan"` to locate them. Accuracy counts scored attempts. Coverage counts distinct repeat numbers with a grade. An evaluation without scores shows a dash for accuracy and zero covered repeats. A wrong answer counts as a scored repeat.

### Change the comparison without replacing the saved report

The plan points to [comparison.json](comparisons/table-and-javascript/comparison.json). Its `reports` list selects a Python handler and gives it an ordered `options.evaluations` list, visible `fields`, a policy for independent attempts on the same repeat, and a note. Each evaluation declares its own report on the `score` stage. Changing one report leaves the others alone.

To preview a smaller table, copy `comparison.json` to `compact.json` in the same directory and set `reports[0].options.fields` to `["accuracy"]` in that copy. The following command reads the original evidence and writes `preview/comparisons/table-and-javascript/reports/summary/report.md`. The adjacent `data.json` retains the full figures and selected attempt IDs.

```bash
benchmark-workflow report --plan "$plan" --report summary \
  --comparison benchmarks/arithmetic/experiments/paired-grid/comparisons/table-and-javascript/compact.json \
  --output preview
```

Use `--results-dir 'fresh/{evaluation}'` on a report command to read a separate set of results. `--output` controls only where the report goes. A summary with `--results-dir` alone still writes under the comparison directory.

## Reproduce the prompts offline

No model credentials are needed to prepare the grid, inspect its paths, regenerate the prompts or build the workload table.

```bash
plan=benchmarks/arithmetic/experiments/paired-grid/plans/grid.json
benchmark-workflow inspect --plan "$plan"
benchmark-workflow prepare --plan "$plan"
benchmark-workflow execute --plan "$plan" --through render
benchmark-workflow report --plan "$plan" --stage generation/analyze --report workload
```

[Generation](generation.json) saves the [program and reference key](generation/generate/puzzle.json) and [analysis](generation/analyze/metrics.json). Each renderer reads that same program and writes `prompt.txt` and `presentation.json` in its evaluation’s `results/render/`. The [table metadata](evaluations/table-medium/results/render/presentation.json) and [JavaScript metadata](evaluations/javascript-medium/results/render/presentation.json) share a puzzle hash and identify distinct prompt hashes. The optional [workload table](generation/analyze/reports/workload/tables/workload.md) reads saved analysis. Neither evaluation depends on this report.

To preview just the table elsewhere, use `benchmark-workflow execute --plan "$plan" --evaluation table-medium --through render --results-dir 'preview/{evaluation}'`. The [grid handler](stages/grid.py) uses one fixed prompt filename per directory and refuses to overwrite a different evaluation’s prompt. Use `{evaluation}` to separate both presentations when overriding the result root.

## Read the saved demonstration

| Evaluation | Result | Recorded input / output tokens | Reasoning tokens | Estimated USD |
| --- | --- | ---: | ---: | ---: |
| [Table](evaluations/table-medium/evaluation.json) | [Correct](evaluations/table-medium/results/score/scores.json) | 365 / 467 | 451 | 0.000135 |
| [JavaScript](evaluations/javascript-medium/evaluation.json) | [Correct](evaluations/javascript-medium/results/score/scores.json) | 372 / 287 | 274 | 0.00009035 |

Both attempts recorded API authentication and Flex service tier. Medium effort was requested. Observed effort was unavailable. The two correct answers demonstrate the workflow on one puzzle. They do not establish which presentation performs better. Reasoning tokens are part of the output usage.

## Collect or resume measurements

To use a different agent in the same file, pass `--param 'agent="my-agent"'` to `execute`. To choose another file, add `--param 'crystal="./my-config.json"'`. The supplied `runtime.overrides` still apply. Each definition’s `condition_paths` reads `model` and `reasoning_effort` from the effective agent settings. To use a preconfigured agent’s values, remove those overrides from a copy of the definition. The score report displays the resolved pair. `--remaining` reuses compatible scored repeats across authentication methods, endpoints and tiers. A change to instructions can invalidate reuse. Start with a separate result root to isolate a controlled run. Existing attempts retain their original routing evidence.

The default hosted execution requires the Crystal Lattice SDK, the plugins declared by the adjacent `crystal.json` files, a local `OPENAI_API_KEY`, and access to the configured model and tier. The [hosted setup](../../../../docs/crystal-lattice.md) lists the installation commands. Each model sees only the rendered prompt and its configured instructions. The reference answer stays with the grader.

```bash
# Fill gaps in the saved results. Complete coverage results in zero submissions.
benchmark-workflow execute --plan "$plan" --remaining

# Fresh measurements in a separate destination. These can incur charges.
benchmark-workflow execute --plan "$plan" --evaluation table-medium \
  --remaining --results-dir 'fresh/{evaluation}'
benchmark-workflow execute --plan "$plan" --remaining --results-dir 'fresh/{evaluation}'
```

The first command using a fresh destination measures the table. The second fills the remaining JavaScript measurement. Plain `execute` without `--remaining` starts fresh measurements once any pending export has finished. This example appends independent observations. A scored wrong answer completes a repeat. An operational failure is retained as unscored. Review the local journal before using `--remaining` to submit the missing measurement again.

| Relative path | Purpose |
| --- | --- |
| `evaluations/<id>/results/execute/observations.json` | Attempt status, timing, request identity, reported route, tokens and available cost. |
| `evaluations/<id>/results/score/scores.json` | Exact tuple grade linked by the same attempt ID. Count cost once per attempt across these files. |
| `evaluations/<id>/results/score/conditions.json` | Runtime settings and grader revision for the selected condition. Identical source bytes can reference an earlier Git path. |
| `runs/grid/` | Private request journals, model replies and pending batch records. Keep until scoring and export finish. |

`--through execute` includes the paid stage and stops before scoring. A subsequent full execution using the same inputs and paths recovers the recorded reply and completes scoring. A completed export can be inspected and reused after deleting the disposable workspace. Rebuild the desired reports explicitly after changing the measurements.

## Merge completed grid results

Each source needs its completed render, request observations and scores. The
merge handler verifies the exact prompt against the saved program, then checks
that every score has the matching observation and usage. It keeps independent
measurements of the same repeat. The shipped reports explicitly pool them for
accuracy and count distinct scored repeats for coverage.

```bash
grid=benchmarks/arithmetic/experiments/paired-grid
benchmark-workflow merge --plan "$grid/plans/grid.json" \
  --from-results "$grid/evaluations/table-medium/results" \
  --from-results "$grid/evaluations/javascript-medium/results" \
  --results-dir 'scratch/merged-grid/{evaluation}'
benchmark-workflow report --plan "$grid/plans/grid.json" --report summary \
  --results-dir 'scratch/merged-grid/{evaluation}' --output scratch/merged-preview
```

Both presentations use fixed filenames. Keep `{evaluation}` in the output path
when merging both. Compare the summary in `scratch/merged-preview` with the
[saved comparison](comparisons/table-and-javascript/reports/summary/report.md).
