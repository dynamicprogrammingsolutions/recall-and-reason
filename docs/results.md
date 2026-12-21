# Historical results

The [shuffled JavaScript cutoff](../benchmarks/arithmetic/shuffled-javascript/experiments/historical-cutoff/README.md) includes its frozen prompts, measured scores and analysis in this repository. Its [four-model comparison](../benchmarks/arithmetic/shuffled-javascript/experiments/historical-cutoff/comparisons/cutoff/report/report.md) can be rebuilt offline without downloading the archive.

The [combined arithmetic comparison](../benchmarks/arithmetic/shuffled-javascript/experiments/historical-cutoff/comparisons/combined/report/report.md), [mixed recall comparison](../benchmarks/recall/experiments/mixed-efforts/comparisons/efforts/reports/summary/report.md) and [strict paper-depth comparison](../benchmarks/recall/experiments/paper-depth-strict/comparisons/efforts/reports/summary/report.md) also rebuild from their per-evaluation results. Each experiment has its own instructions for generating new measurements.

The [historical-results release](https://github.com/dynamicprogrammingsolutions/recall-and-reason/releases/tag/historical-results-v1)
contains `historical-results-v1.tar.gz` and its SHA-256 checksum. From the
repository root, download and verify the archive to restore the `results/`
paths referenced by the reports and task notes:

```bash
repo=dynamicprogrammingsolutions/recall-and-reason
gh release download historical-results-v1 --repo "$repo" \
  --pattern 'historical-results-v1.tar.gz*'
shasum -a 256 -c historical-results-v1.tar.gz.sha256
tar -xzf historical-results-v1.tar.gz
```

Restore into a checkout with a free `results/` path to preserve any active
runs. The archive has a per-file checksum manifest. It includes frozen
prompts and keys, scored results, usage tables, reports, and charts from
factual recall, procedural reasoning, and arithmetic grids. It also preserves
original archive and invalidation labels. Use the reasoning-control audit at
`results/grid-work/reasoning-control-audit.md` to identify corrected cohorts.

The public archive includes reviewed benchmark evidence. Raw request journals,
logs, and paper downloads are retained in the maintainer's local migration
copy. Historical commands that consume raw attempts require that evidence.
The exported scores and summaries can be reviewed independently.
