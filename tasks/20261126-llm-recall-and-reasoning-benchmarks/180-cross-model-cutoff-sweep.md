# Compare sampled cutoffs across Luna and Terra models

Parent Task: tasks/20261126-llm-recall-and-reasoning-benchmarks/000-main.md

Locate rough stopping bands for the shuffled JavaScript benchmark on
GPT‑5.6 Luna, GPT‑5.6 Terra, and GPT‑6.1 Terra, with GPT‑6 Luna as the
reference.

## Requirements checklist

- [x] Bring the lower workload bands to at least four or five examples
  each, including at least four fresh instances in the 67–107 range
  tested on GPT‑6 Luna. Skip below 29 operations for both Terra models
  and extend the upper range where needed.

Depends On: tasks/20261126-llm-recall-and-reasoning-benchmarks/175-lower-range-shuffled-javascript.md

## Completion Notes

- Added nine fresh presets, six in the 67–107 range. Each lower
  workload band ended with five presets. GPT‑6 Luna ran all nine new
  instances. Both Terra models skipped the two bands below 29.
- At medium effort, the upper all-miss bands were 142–199 for
  GPT‑5.6 Luna (0/8), 401–565 for GPT‑6.1 Terra (0/5), and 801–1,131 for
  GPT‑5.6 Terra (0/5). The latter got an all-zero answer right at 576
  operations; its highest nonzero solve was at 350. Two earlier Terra
  timeouts stayed unscored. These bands describe sampled results, not
  hard limits.
- Logged 177 new requests and combined them with the existing shuffled
  observations. The band table distinguishes untested, wrong, and
  unscored outcomes.

  Evidence: [new presets](../../results/grid-work/loop-js-cutoff-models-medium/supplement-presets.csv),
  [workload bands](../../results/grid-work/loop-js-cutoff-models-medium/workload-bands.csv),
  and [per-prompt results](../../results/grid-work/loop-js-cutoff-models-medium/all-scores.csv).
