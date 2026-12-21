# Shuffled JavaScript cross-model comparison

The combined report covers the original Luna and Terra cutoff sweep, the Sol
archive including the corrected xhigh run, and the final seven-model panel.
It gives each model and run condition its own band table and comparison plots.
The matched view covers 37 exact shuffled prompts shared by the three sources.

For the [runnable combined plan](../shuffled-javascript/experiments/historical-cutoff/plans/combined.json), [API-only plan](../shuffled-javascript/experiments/historical-cutoff/plans/api-medium.json) and offline reports, see the [extended study](../shuffled-javascript/experiments/historical-cutoff/README.md). The `combined.json` in this directory belongs to the original archive import and reporting workflow.

## Restore the scored runs

Run from the repository root with the historical inputs restored. Each source
adapter verifies the frozen inputs and writes a scored run directory.

```bash
python -m recallbench.workflow import \
  --config benchmarks/arithmetic/shuffled-cutoff/workflow.json \
  --workspace runs/task-240/task-180
python -m recallbench.workflow import \
  --config benchmarks/arithmetic/balanced-panel/sol-archive.json \
  --workspace runs/task-240/balanced-sol-archive
python -m recallbench.workflow import \
  --config benchmarks/arithmetic/balanced-panel/workflow.json \
  --workspace runs/task-240/balanced-panel
```

## Combine the runs and generate the report

```bash
config=benchmarks/arithmetic/balanced-panel/combined.json
workspace=runs/task-240/combined-shuffled
python -m recallbench.workflow import --config "$config" --workspace "$workspace" \
  --from-run runs/task-240/task-180 \
  --from-run runs/task-240/balanced-sol-archive \
  --from-run runs/task-240/balanced-panel
python -m recallbench.workflow report --config "$config" --workspace "$workspace"
```

The destination owns `imported-runs.json` and the frozen prompts, scored
observations, and source identifiers within it. The report reads this local
snapshot and refreshes the puzzle metrics when the imported prompts change.
The plotting dependencies are needed to generate the figures.

For another model, score its evaluation in a source run, then repeat the
import command with `--from-run` pointing at that run and the same destination.
The destination retains its earlier imports and importing the same source
again preserves one copy of each observation. Source directory names act as
source IDs for `--from-run`. Use the import stage's `sources` mapping to give
runs explicit IDs when directories share a name. A changed observation under
an existing source and score ID is rejected to preserve provenance.

The combined output is `runs/task-240/combined-shuffled/report/report.md`.
The seven-model panel can also generate its own report from `workflow.json`.
[Archived seven-model comparison](../../../results/grid-work/loop-js-sol-and-ordered-medium/shuffled-balanced-five/balanced-report-explicit-medium.md) · [Product specification](../specification/product-spec.md)
