# Locate Luna's transition on easier shuffled JavaScript

Parent Task: tasks/20261126-llm-recall-and-reasoning-benchmarks/000-main.md

Fill the gap below the original shuffled JavaScript suite, where the
previous comparison had almost no correct answers.

## Requirements checklist

- [x] Run shuffled JavaScript presets below both 108 binary operations
  and 13 peak live computed values without rerunning ordered prompts.

Depends On: tasks/20261126-llm-recall-and-reasoning-benchmarks/170-paired-javascript-evaluation.md

## Completion Notes

- Selected 21 presets at 12–96 operations and 4–12 live values, excluding
  detected cycles and requiring at least one supplied-value change to
  affect the answer. Verified the rendered JavaScript offline.
- GPT‑6 Luna at medium effort solved 13/21, with no timeouts. It got
  13/14 through 48 operations and 0/7 from 50 to 96. The first miss
  was at 22 operations, and earlier runs had higher-work successes;
  this was a transition region, not a hard cutoff.
- Added the results to the existing plot without treating its now
  unmatched panel totals as a head-to-head comparison.

  Evidence: [frozen presets](../../results/grid-work/loop-shuffled-low-preview/presets.csv),
  [scores](../../results/grid-work/loop-js-luna-medium-low/scores.csv),
  and [expanded plot](../../results/grid-work/loop-js-luna-medium-low/expanded-results.png).
