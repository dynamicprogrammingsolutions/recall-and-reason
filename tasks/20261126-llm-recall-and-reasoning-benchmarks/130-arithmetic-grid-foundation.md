# Build a standalone seeded arithmetic-grid benchmark

Parent Task: tasks/20261126-llm-recall-and-reasoning-benchmarks/000-main.md

Generate arithmetic puzzles that vary total work, operand lookback,
and per-cell calculation complexity without changing the existing
procedural reasoning generators.

## Requirements checklist

- [x] Generate frozen, locally scoreable grids with configurable rows,
  width, arithmetic, and prior references. Report measured work,
  lookback, live values, intermediates, and initial-value sensitivity.

## Completion Notes

- Built `gridbench` as a separate generator and analyzer. Froze five
  representative prompts and checked the rendered prompts with an
  independent solver, without model calls.
- In the matched near/far example, both prompts used 48 binary
  operations and the same operator sequence. Changing the auxiliary
  references raised peak live computed values from 6 to 10. Across
  32 paired seeds the median rose from 6 to 11. This verified a
  structural difference, not a model performance effect.

  Evidence: [generator usage](../../docs/grid-work.md)
  and [pilot metrics](../../results/grid-work/pilot/summary.csv).
