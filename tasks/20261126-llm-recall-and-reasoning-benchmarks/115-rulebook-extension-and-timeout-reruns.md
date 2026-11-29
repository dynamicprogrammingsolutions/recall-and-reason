# Extend Rulebook difficulty and revisit unscored requests

Parent Task: tasks/20261126-llm-recall-and-reasoning-benchmarks/000-main.md

Probe the upper difficulty range for Sol models and recover as many
earlier timeout observations as possible without replacing the prompts.

## Requirements checklist

- [x] Add 40 Rulebook presets in progressively harder bands, stop
  a Sol model after a fully measured all-miss wave, distinguish
  inferred results from measured ones, and rerun earlier timeouts
  with request-start pacing.

Depends On: tasks/20261126-llm-recall-and-reasoning-benchmarks/110-matched-dependency-graph-and-rulebook-sweeps.md

## Completion Notes

- Added a configurable request-start limit, defaulting to 60 per
  minute, alongside the concurrency cap. Reran all 53 deadline
  cancellations on their original prompts at a 240-second deadline:
  39 yielded scorable responses and 14 timed out again. The changed
  pacing and deadline do not isolate the original cause.
- Appended five eight-preset Rulebook waves with the same width bands.
  GPT‑6.1 Sol alone met the stopping rule, missing all eight sampled
  depths from 298 to 365. Other Sol models still had successes in the
  final wave at depths reaching 1,018.
- Kept inferred misses separate in the charts and included them only
  in the labeled combined comparison. Timeouts did not count as
  misses or trigger stopping.

  Evidence: [comparison](../../results/reasoning/sol-tail-medium/charts/comparison.csv),
  [observed and inferred thresholds](../../results/reasoning/sol-tail-medium/charts/thresholds.csv),
  and [stopping waves](../../results/reasoning/sol-tail-medium/rulebook/all_fail_waves.json).
