# One grid, two presentations

This example prepares one sliding-window grid and renders it as a [positional table](evaluations/table-medium/results/render/prompt.txt) and [compact JavaScript](evaluations/javascript-medium/results/render/prompt.txt). Both evaluations read the same saved program. The example runs offline and stops after rendering. The evaluation IDs are plan selectors. No model, effort or credentials are needed.

## Reproduce the prompts

From the repository root in an activated Python 3.10+ environment, install the package with `python -m pip install -e .`. Then run:

```bash
plan=benchmarks/arithmetic/experiments/paired-grid/plans/grid.json
benchmark-workflow inspect --plan "$plan"
benchmark-workflow prepare --plan "$plan"
benchmark-workflow execute --plan "$plan"
```

Inspection shows the selected evaluations, their stage directories and the optional workload report. Preparation saves the program, key and metrics. Execution reads that program and writes two `prompt.txt` files. Only trusted configurations and Python handlers should be used, including for offline reports.

| File relative to the experiment | Meaning |
| --- | --- |
| [generation.json](generation.json) | Seed, grid parameters and ordered generation stages. |
| [generation/generate/puzzle.json](generation/generate/puzzle.json) | Shared program and ordered answer key. |
| [generation/analyze/metrics.json](generation/analyze/metrics.json) | Workload measurements and SHA-256 of the prepared puzzle. |
| [evaluations/table-medium/evaluation.json](evaluations/table-medium/evaluation.json) | Selects the `positional-table` presentation. |
| [evaluations/javascript-medium/evaluation.json](evaluations/javascript-medium/evaluation.json) | Selects the `javascript` presentation. |
| [Table metadata](evaluations/table-medium/results/render/presentation.json) and [JavaScript metadata](evaluations/javascript-medium/results/render/presentation.json) | Compare `puzzle_sha256` for the shared input and `prompt_sha256` for each distinct request text. |

## Select an evaluation or output location

The checked-in puzzle is sufficient to rerender a single presentation. This command writes only the table into `preview/table-medium/render/`:

```bash
benchmark-workflow execute --plan "$plan" --evaluation table-medium \
  --results-dir 'preview/{evaluation}'
```

Omit `--evaluation` to render both. This example's [renderer](stages/grid.py) uses one `prompt.txt` per output directory. With a single shared path it refuses to replace the other evaluation’s prompt. Use `{evaluation}` for separate destinations. A custom handler can manage shared files differently.

## Rebuild the optional workload report

```bash
benchmark-workflow report --plan "$plan" --stage generation/analyze --report workload
```

The [workload table](generation/analyze/reports/workload/tables/workload.md) reads saved metrics. `--output preview` writes `preview/generation/analyze/reports/workload/tables/workload.md` instead. Neither evaluation reads this report. After changing the generation recipe, rerun preparation and then the desired evaluations and reports. The runner reuses existing directories and leaves unrelated files intact.
