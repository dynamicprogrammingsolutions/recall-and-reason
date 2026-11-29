# Run matched log-stratified Dependency Graph and Rulebook sweeps

Parent Task: tasks/20261126-llm-recall-and-reasoning-benchmarks/000-main.md

Replace clustered pilot sampling with separate, broader distributions
for the two selected task families, while keeping prompts identical
across models within each family.

## Requirements checklist

- [x] Preview and freeze 40 independently drawn presets per family,
  then compare models at medium effort on identical prompts. Report
  outcomes and sampled depth bounds by width band.

Depends On: tasks/20261126-llm-recall-and-reasoning-benchmarks/100-procedural-benchmark-foundation.md

## Completion Notes

- Previewed each family offline with separate log-stratified bands.
  GPT‑6 Luna and GPT‑6.1 Terra completed 160 matched calls. Terra led
  both families and solved an additional narrow graph at depth 37.
- Ran five more models on those same prompts, including GPT‑6 Sol
  after confirming availability. Of 400 additional calls, 53 timed
  out and were left unscored. On prompts every model completed,
  GPT‑6.1 Sol led Dependency Graph (13/21) and GPT‑5.6 Sol led Rulebook
  (32/32); the restriction excluded some harder instances.
- Preserved separate depth–width and depth–evaluation views. Reported
  sampled bounds as conditional on width rather than universal
  model limits.

  Evidence: [frozen presets](../../results/reasoning/log-sweep-preview/presets.csv),
  [initial bounds](../../results/reasoning/log-sweep-medium/width-band-thresholds.csv),
  and [expanded comparison](../../results/reasoning/log-sweep-medium-expanded/comparison.csv).
