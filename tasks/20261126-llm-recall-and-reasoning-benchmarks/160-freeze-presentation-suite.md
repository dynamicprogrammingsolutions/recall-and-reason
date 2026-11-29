# Freeze matched ordered and shuffled puzzle presentations

Parent Task: tasks/20261126-llm-recall-and-reasoning-benchmarks/000-main.md

Provide a common, log-stratified set of puzzles for comparing definition
order and presentation without changing the underlying answer.

## Requirements checklist

- [x] Freeze one answer and four equivalent prompts per preset:
  ordered and shuffled positional tables, and ordered and shuffled
  unrolled JavaScript. Keep the final output row pinned and permute
  givens and intermediate cells together in the shuffled forms.

Depends On: tasks/20261126-llm-recall-and-reasoning-benchmarks/150-repeating-window-generator.md

## Completion Notes

- Froze 32 puzzles in 17 occupied log–log bands: 108–396 binary
  operations and 13–61 peak live computed values. Partial final cycles
  filled otherwise sparse bands; impossible bands stayed empty.
- Separated rendering from generation and scoring. The final tables
  use numbered rows and positional references such as `r1v1`, with
  references rewritten when a definition moves. Both JavaScript forms
  use seeded short identifiers and direct arithmetic calls instead of
  loops or arrays. Ordered code assigns the values immediately;
  shuffled code defers and caches them to support forward references.
- Verified both table formats and both JavaScript formats against the
  reference answers. No model calls were needed to freeze the suite.

  Evidence: [suite plan](../../examples/grid-work/loop-render-suite.json),
  [presets](../../results/grid-work/loop-render-suite-eager/presets.csv),
  and [distribution](../../results/grid-work/loop-render-suite-eager/distribution.svg).
