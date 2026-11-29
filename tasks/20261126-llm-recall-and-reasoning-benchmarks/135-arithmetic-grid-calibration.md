# Calibrate arithmetic work and liveness on GPT‑6 Luna

Parent Task: tasks/20261126-llm-recall-and-reasoning-benchmarks/000-main.md

Find where Luna moves from frequent passes to frequent misses, and
check whether live computed values distinguish difficulty at the same
amount of arithmetic.

## Requirements checklist

- [x] Compare medium and xhigh on a broad seeded scan. Follow up with
  fresh prompts at selected matched workloads and higher measured
  liveness, within 160 total calls.

Depends On: tasks/20261126-llm-recall-and-reasoning-benchmarks/130-arithmetic-grid-foundation.md

## Completion Notes

- Ran 40 paired presets in the broad scan and 40 fresh paired presets
  in the follow-up, for 160 calls without timeouts. On the broad scan,
  medium solved 28/40 and xhigh 20/40. Both passed the sampled prompts
  through 42 operations and missed all four above 330.
- The follow-up held work at 96, 114, or 132 binary operations and
  varied measured liveness. Medium solved 25/40 and xhigh 26/40; no
  consistent liveness cutoff emerged. Observed reasoning-token use
  also did not consistently increase with xhigh.

  Evidence: [scan scores](../../results/grid-work/luna-liveness/scan/scores.csv),
  [fixed-work scores](../../results/grid-work/luna-liveness/focus/scores.csv),
  and [follow-up plot](../../results/grid-work/luna-liveness/focus.png).
