# Establish tool-free procedural reasoning benchmarks

Parent Task: tasks/20261126-llm-recall-and-reasoning-benchmarks/000-main.md

Evaluate self-contained reasoning separately from factual recall,
using fresh seeded problems and exact local verifiers.

## Requirements checklist

- [x] Define procedural families with adjustable depth and width.
  Compare equal-work shapes and run exploratory model and effort
  sweeps with separate views of depth, width, and workload.

## Completion Notes

- Generated register tracking, dependency graphs, constraints,
  planning, and Rulebook tasks; also rendered register prompts as
  JavaScript for a separate presentation.
- Ran the initial Luna pilot, then matched register and dependency
  shapes at 12, 24, and 48 updates across width 1, 2, and 4. Compared
  medium, high, and xhigh in the fixed-work sweep.
- Used fresh instances for medium-effort adaptive threshold probes
  instead of repeating every prompt. Retained Dependency Graph and
  Rulebook for deeper comparison. Reported lower and upper sampled
  bounds and their midpoint where defined, not fitted model limits.

  Evidence: [pilot summary](../../results/reasoning/luna-pilot/summary.json),
  [fixed-work comparisons](../../results/reasoning/fixed-updates/paired-comparisons.csv),
  and [adaptive thresholds](../../results/reasoning/adaptive-medium/thresholds.csv).
