# Arithmetic benchmarks

An arithmetic instance contains a grid of given values and computations. The model returns an ordered tuple of integers. The local grader checks the entire tuple. A single grid can have several presentations, each with a separate prompt and independent measurements.

## Compare two presentations offline

From the repository root in an activated Python 3.10+ environment, install with `python -m pip install -e .` and run

```bash
plan=benchmarks/arithmetic/experiments/paired-grid/plans/grid.json
benchmark-workflow report --plan "$plan" --report summary
```

Open the [comparison](experiments/paired-grid/comparisons/table-and-javascript/reports/summary/report.md). It shows one correct response in each presentation, with separate prompt, route and usage evidence. The [paired-grid instructions](experiments/paired-grid/README.md) explain offline prompt generation, changing report fields and collecting new measurements. A full grid execution can make paid requests.

## Choose a study

- [Paired grid](experiments/paired-grid/README.md) uses one structured puzzle to compare a positional table and JavaScript. Source span depends on the displayed lines, even for the same underlying calculations.
- [Frozen JavaScript pilot](shuffled-javascript/experiments/structure-pilot/README.md) uses four prompts to demonstrate repeat coverage, overlapping groups, explicit assumptions, model-specific reports and charts.
- [Shuffled cutoff](shuffled-cutoff/experiment.md), [six scaling directions](six-directions/README.md) and [balanced panel](balanced-panel/README.md) describe the historical controls and comparisons. Their replay procedures require additional [historical inputs](../../docs/results.md).

For arithmetic generators, parameters and independent answer checks, see [Arithmetic-grid generator](../../docs/grid-work.md). The [metric definitions](specification/product-spec.md#metrics-and-interpretation) distinguish listed calculations, traced work and effective calculations. Compare results only after checking the presentation, sampled population, repeat rule, effort and recorded route.
