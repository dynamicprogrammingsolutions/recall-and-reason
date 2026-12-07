# Evaluation structure pilot

Inspect a real experiment layout without running a model. This checkpoint uses
three archived shuffled JavaScript instances and their Astra medium/Flex scores.
The plan also declares a Sol medium/Flex evaluation with no recorded run. These
three instances demonstrate file ownership; they are not the final comparison
cohort or a model-accuracy claim.

## Files and ownership

```text
structure-pilot/
  experiment.json                     # experiment ID, frozen inputs, workflows
  samples.lock.json                    # three exact prompts, seeds and keys
  generation.json                      # stage-owned generation parameters
  plans/gpt-coverage.json              # named model-condition presets
  executions/structure-review.json     # plan revision and recorded run references
  evaluations/
    gpt-6-astra-medium-flex/
      evaluation.json                  # title, conditions, runtime and execution
      crystal.json                     # credential-free Crystal Lattice config
      runs/imported/
        manifest.json                  # frozen input and evaluation hashes
        scores.json                    # scored outcomes/usage, no raw answers
        provenance.json                # archived source and checksums
    gpt-6-sol-medium-flex/
      evaluation.json
      crystal.json
  comparisons/structure-review/
    comparison.json                    # explicit run selection
```

References resolve relative to the file that contains them. Model evaluation
configuration stays separate from the plan selecting it. Changing a recorded
evaluation or frozen input causes inspection to reject the mismatched run;
resolved runtime snapshots and rerun/resume handling are the later execution
checkpoint.

Each version 1 document has `kind` and a stable `id`. A plan maps evaluation IDs
to files; an execution maps those IDs to lists of run manifests. Comparisons
also select lists of exact run manifests, leaving overlapping independent runs
distinct. Runtime `overrides` is passed through as data during inspection, not
interpreted as a reporting label or provider-validation result.

## Inspect the plan

Install the repository package using the root README, then run from the
repository root. These commands do not load Crystal Lattice or contact a model.

```bash
pilot=benchmarks/arithmetic/shuffled-javascript/experiments/structure-pilot
python -m recallbench.workflow inspect \
  --plan "$pilot/plans/gpt-coverage.json" \
  --execution "$pilot/executions/structure-review.json" \
  --comparison "$pilot/comparisons/structure-review/comparison.json" \
  --output runs/task-240/structure-review/resolved-plan.json
```

The JSON output gives three frozen instances, both evaluation titles and
runtime settings, three saved observations under Astra, and no recorded Sol
run. `recorded` means scored evidence was found and verified; it does not claim
all planned execution work is complete. It also lists input paths and hashes.

Inspect only the Sol entry while retaining visibility into the full plan:

```bash
python -m recallbench.workflow inspect \
  --plan "$pilot/plans/gpt-coverage.json" \
  --execution "$pilot/executions/structure-review.json" \
  --evaluation gpt-6-sol-medium-flex \
  --output runs/task-240/structure-review/selected-sol.json
```

Repeat `--evaluation` to select several entries, or omit it to select all.
The installed `benchmark-workflow inspect` entry point accepts the same flags.
`--output` is optional; the command also prints the resolved JSON. Inspection
can read an experiment copied outside Git and rejects overwriting an input.
Selection inspection does not schedule requests or implement "run remaining."

## Reproduce the frozen instances

Have Node.js on `PATH`. The normal stage dispatcher uses a reusable arithmetic
renderer with explicit instance parameters in `generation.json`.

```bash
python -m recallbench.workflow render \
  --config "$pilot/generation.json" \
  --workspace runs/task-240/structure-review/generated
cmp "$pilot/samples.lock.json" runs/task-240/structure-review/generated/samples.lock.json
```

`cmp` exits successfully with no output when the frozen records match.
The renderer independently executes each generated program in Node and verifies
its answer. The resulting records preserve the archived IDs and reproduce the
exact prompt bytes, parameters, seeds, and answer keys. It neither rescored nor
reran the archived model responses.

Group memberships, report profiles, model execution, and the historical bulk
migration are subsequent checkpoints. The final publication will contain the
reproducible setup and instructions, scored results, standalone model reports,
and the cross-model summary. Raw responses and request journals stay private.
