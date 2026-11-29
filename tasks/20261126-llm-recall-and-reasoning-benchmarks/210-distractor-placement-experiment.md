# Isolate source span with unrelated shuffled definitions

Parent Task: tasks/20261126-llm-recall-and-reasoning-benchmarks/000-main.md

Measure whether spreading relevant definitions farther apart makes a
shuffled puzzle harder without changing the calculation to be solved.

## Requirements checklist

- [ ] Compare the same target puzzle alone, with an unrelated block
  before it, and with the same unrelated definitions interleaved into
  it. Keep the target's relative declaration order and ask only for
  its output.
- [ ] Confirm that the block and interleaved prompts contain the same
  definitions, and that target answer, arithmetic trace, solution
  spans, and single-error profile are unchanged. Report the measured
  source-span change alongside accuracy and reasoning-token results.

Depends On: tasks/20261126-llm-recall-and-reasoning-benchmarks/200-trace-analyzer-and-existing-run-analysis.md

## Supporting details

The block condition controls for the amount of extra text; block versus
interleaved is the placement comparison. The target and distractor
graphs must be disconnected, with distinct identifiers that do not
signal which graph they belong to. In the deferred JavaScript format,
the distractor formulas are never evaluated. No prompts have been
generated or model runs made for this comparison.
