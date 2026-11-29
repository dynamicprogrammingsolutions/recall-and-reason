# Compare ordered and shuffled JavaScript on matched puzzles

Parent Task: tasks/20261126-llm-recall-and-reasoning-benchmarks/000-main.md

Measure how the two JavaScript presentations affect performance on the
same underlying calculations.

## Requirements checklist

- [x] Evaluate the ordered and shuffled JavaScript prompts for the same
  32 presets, one tool-free GPT‑6 Luna response per preset and format
  at medium effort.

Depends On: tasks/20261126-llm-recall-and-reasoning-benchmarks/160-freeze-presentation-suite.md

## Completion Notes

- Completed all 64 requests without timeouts. GPT‑6 Luna solved 11/32
  ordered and 2/32 shuffled. It solved nine only in ordered form, none
  only in shuffled form, and two in both. Neither format was solved on
  any of the ten presets with at least 34 peak live computed values.
- Interpreted the gap as a comparison between the rendered formats.
  Declaration order and evaluation style both changed: direct
  assignments in ordered code versus deferred, cached definitions in
  shuffled code. The run did not isolate order alone.

  Evidence: [per-prompt scores and reasoning tokens](../../results/grid-work/loop-js-luna-medium/scores.csv)
  and [matched log–log plot](../../results/grid-work/loop-js-luna-medium/results.png).
