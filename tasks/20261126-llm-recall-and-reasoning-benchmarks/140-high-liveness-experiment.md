# Test higher liveness below 200 arithmetic operations

Parent Task: tasks/20261126-llm-recall-and-reasoning-benchmarks/000-main.md

Increase the number of old computed values that remain relevant while
keeping total arithmetic within the workload range of interest.

## Requirements checklist

- [x] Compare fresh, matched near-read, spread-read, and high-liveness
  variants on GPT‑6 Luna at medium effort below 200 binary operations.
  Check whether the extra references can influence the final answer.

Depends On: tasks/20261126-llm-recall-and-reasoning-benchmarks/135-arithmetic-grid-calibration.md

## Completion Notes

- Ran 45 prompts at 108, 144, and 192 binary operations. The rewired
  variants had structural peaks of 36, 48, and 63 live computed values.
  Near, spread, and high-liveness variants shared the starting values,
  operator sequence, and immediate-row dependencies.
- Found no clean liveness cutoff. At 192 operations, Luna solved two
  of five rewired cases at 63 live values and one of five near-read
  cases at 11–12. A separate single-value perturbation scan found a
  median of 19 individually sensitive values in the rewired variants,
  versus a median structural peak of 48.

  Evidence: [matched scores and sensitivity audit](../../results/grid-work/luna-frontier/comparison.csv)
  and [plot](../../results/grid-work/luna-frontier/frontier.png).
