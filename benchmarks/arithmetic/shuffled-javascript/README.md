# Shuffled JavaScript arithmetic benchmark

Each frozen problem asks for the values printed by a shuffled JavaScript
program. Generation, rendering, scoring, and analyzer metrics are defined in the
[arithmetic specification](../specification/product-spec.md).

The [structure pilot](experiments/structure-pilot/README.md) is a working preview
of experiment, evaluation-plan, execution, model-run, and comparison ownership.
The pilot contains four frozen instances, five grouping dimensions, and three
saved Astra observations for offline inspection. The live example runs Luna and
Terra against the same four prompts. Model reports and the cross-model view
are the following review checkpoints.

Each experiment under `experiments/` owns its own cohort and reports. The
historical cross-model study currently uses the [balanced-panel workflow](../balanced-panel/README.md).
