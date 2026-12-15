# One grid, two presentations

The [plan](plans/grid.json) evaluates the same arithmetic program as a [positional table](evaluations/table-medium/results/render/prompt.txt) and [compact JavaScript](evaluations/javascript-medium/results/render/prompt.txt). Each evaluation has three stages, `render`, `execute` and `score`. Both request GPT-6 Luna with medium reasoning effort through API Flex.

**A full `execute` can incur provider charges.** The offline commands below stop at rendering. Use trusted configuration and stage code even for offline execution.

## Reproduce the prompts offline

From the repository root in an activated Python 3.10+ environment, install with `python -m pip install -e .`. No model credentials are needed to prepare the grid, inspect its paths, regenerate the prompts or build the workload table.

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

Hosted execution requires the Crystal Lattice SDK, the plugins declared by the adjacent `crystal.json` files, a local `OPENAI_API_KEY`, and access to the configured model and tier. The [hosted setup](../../../../docs/crystal-lattice.md) lists the installation commands. Each model sees only the rendered prompt and its configured instructions. The reference answer stays with the grader.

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

`--through execute` includes the paid stage and stops before scoring. A subsequent full execution using the same inputs and paths recovers the recorded reply and completes scoring. A completed export can be inspected and reused after deleting the disposable workspace. The `workload` report only covers the prepared puzzle. Named evaluation and comparison reports are a later checkpoint.
