# Generate and analyze seeded repeating-window puzzles

Parent Task: tasks/20261126-llm-recall-and-reasoning-benchmarks/000-main.md

Explore a compact arithmetic puzzle that reuses the same short rule
table over a moving square window, while separating window size from
total arithmetic work.

## Requirements checklist

- [x] Generate puzzles controlled by size, calculations per cell,
  repeat count, and modulus. Measure executed binary work, lookback,
  density, liveness, and detected cycles. Preview all integer repeats
  in the initial workload range using one seed.

## Completion Notes

- Added a sliding-window generator and analyzer separate from the
  earlier arithmetic-grid generator. Each phase produces one row;
  repeat count changes the length of the run, not the starting values
  or rule table.
- Froze 36 presets for sizes 3–6, one or two operations per cell,
  modulus 7, and the 100–199-operation band. The preview spanned
  100–198 operations and 9–29 peak live computed values. It exposed a
  cycle for all 11 size-3, one-calculation presets, whose shared rule
  table reached an all-zero window after 11 generated rows.
- Plotted arithmetic work against liveness and against per-phase
  distinct-read density. Verified the table and JavaScript outputs
  offline; this stage made no model calls.

  Evidence: [initial preset table](../../results/grid-work/loop-preview/presets.csv),
  [work × liveness](../../results/grid-work/loop-preview/work-live.png),
  and [work × density](../../results/grid-work/loop-preview/work-density.png).
