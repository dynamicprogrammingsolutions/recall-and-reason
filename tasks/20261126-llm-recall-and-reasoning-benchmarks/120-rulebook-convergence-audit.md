# Explain deep Rulebook successes through suffix convergence

Parent Task: tasks/20261126-llm-recall-and-reasoning-benchmarks/000-main.md

Find out whether very deep Rulebook instances required the entire
declared history or admitted shorter ways to determine the answer.

## Requirements checklist

- [x] Check the actual deep presets for convergence and distinguish
  nominal layer count from final-answer dependence.

Depends On: tasks/20261126-llm-recall-and-reasoning-benchmarks/115-rulebook-extension-and-timeout-reruns.md

## Completion Notes

- Enumerated all possible states entering selected suffixes. The
  depth-920, width-2 preset produced the same checksum from all nine
  states after just the last eight layers; the first 912 layers could
  not affect its score. The depth-1,018, width-4 case had a sufficient
  47-layer suffix.
- Explained the mechanism with worked width/depth examples:
  overwrites can merge histories, and a narrow state has fewer places
  for a difference to survive. The checks established the shortcuts
  existed, not that models used them.
- Considered suffix-based screening and reversible updates as remedies.
  The reversible Rulebook variant was not implemented.

  Evidence: [Rulebook interpretation notes](../../docs/reasoning.md#difficulty-knobs)
  and [extension observations](../../results/reasoning/sol-tail-medium/charts/scores.csv).
