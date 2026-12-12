# Paired grid preparation

This experiment prepares one reproducible sliding-window grid for a future comparison of positional-table and JavaScript presentations. Its current plan contains generation and analysis only. The saved program and answer key are shared inputs for those presentations. The workload table describes the puzzle before any model calls.

From the repository root in an activated Python 3.10+ environment, install the package with `python -m pip install -e .`. Each command below runs offline.

```bash
plan=benchmarks/arithmetic/experiments/paired-grid/plans/grid.json
benchmark-workflow inspect --plan "$plan"
benchmark-workflow prepare --plan "$plan"
benchmark-workflow report --plan "$plan" --stage generation/analyze --report workload
```

Inspection lists both stage directories and the named report directory. Preparation runs `generate` and then `analyze`. The separate report command reads the saved metrics and writes the workload table. An optional `--output preview` on the report command writes `preview/generation/analyze/reports/workload/tables/workload.md` relative to the working directory.

| File beneath this experiment | Role |
| --- | --- |
| [generation.json](generation.json) | Declares the seed, grid parameters, ordered stages and optional report. |
| [stages/grid.py](stages/grid.py) | Defines the program, metrics and table formats. |
| [generation/generate/puzzle.json](generation/generate/puzzle.json) | Contains the structured arithmetic definitions, ordered outputs and verified key. |
| [generation/analyze/metrics.json](generation/analyze/metrics.json) | Records the puzzle file hash and listed, traced and effective work. |
| [generation/analyze/reports/workload/tables/workload.md](generation/analyze/reports/workload/tables/workload.md) | Displays the counts from the saved analysis. |

Changing the seed or grid parameters and running `prepare` updates the prepared data. Run the report command to update its table. To retain two revisions side by side, copy the experiment directory before editing the recipe. No runtime credentials or plotting dependencies are needed for this example.
