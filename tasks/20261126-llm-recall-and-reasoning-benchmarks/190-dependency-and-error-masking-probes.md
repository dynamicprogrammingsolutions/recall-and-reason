# Probe effective work and error masking in shuffled puzzles

Parent Task: tasks/20261126-llm-recall-and-reasoning-benchmarks/000-main.md

Investigate why GPT‑5.6 Luna solved four shuffled JavaScript puzzles
in the 108–141-operation band after struggling in easier nominal bands.

## Requirements checklist

- [x] Examine the frozen prompts for shorter derivations, errors that
  do not affect the final answer, and differences in the dependencies
  a solver must track.

Depends On: tasks/20261126-llm-recall-and-reasoning-benchmarks/180-cross-model-cutoff-sweep.md

## Completion Notes

- Traced the six prompts in the band back from their outputs and
  verified simplifications using zero and one identities. Some nominally
  long puzzles had much shorter arithmetic derivations; the
  130-operation puzzle admitted one with 27 counted arithmetic
  operations. That count omits lookups and does not show which method
  the model used. Changing a value in the first supplied row could
  change the scored output in every audited puzzle.
- Tested each arithmetic result against all six wrong residues, one
  change at a time. In the 130-operation puzzle, 12 operations had no
  dependency path to the answer, 52 additional operations on an answer
  path had fully masked single errors, and 66 were output-sensitive.
- Recorded prompt-layout distances and a worked output-first trace.
  The example distinguished the active source window from cumulative
  jumps, and the results retrieved at a step from those merely held
  for later use. These were offline probes, not a suite-wide analysis.

  Evidence: [shortcut audit](../../results/grid-work/loop-js-cutoff-models-medium/dependency-audit/shortcut-audit.csv),
  [single-error probe](../../results/grid-work/loop-js-cutoff-models-medium/dependency-audit/single-error-probe.csv),
  and [worked trace](../../results/grid-work/loop-js-cutoff-models-medium/dependency-audit/window-trace-example.csv).
