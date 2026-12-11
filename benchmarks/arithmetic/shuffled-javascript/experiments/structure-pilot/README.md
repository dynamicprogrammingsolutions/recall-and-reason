# Evaluation structure pilot

This example freezes four shuffled JavaScript prompts. Use Luna and Terra to
try the execution workflow. An earlier offline inspection example includes
three saved Astra answers and an empty Sol entry. The fourth prompt comes from
Task 180 and was outside the imported Astra batch.

## Read or rebuild the model reports

The published examples give each model its own [Luna report](evaluations/gpt-6-luna-medium-flex/results/report/report.md) and [Terra report](evaluations/gpt-6.1-terra-medium-flex/results/report/report.md). Both use the same four frozen prompts. Links below each chart open its plotted points.

From the repository root, install the plotting extra and rebuild offline:

```bash
python -m pip install -e '.[plots]'
pilot=benchmarks/arithmetic/shuffled-javascript/experiments/structure-pilot
plan="$pilot/plans/luna-terra.json"
benchmark-workflow report --plan "$plan"
```

This writes `results/report/report.md` and its data and chart files in each
evaluation. `--evaluation ID` picks a model. `--run ID` restricts observations
to specific invocations and can be repeated. The default uses all compatible
measurements. The report lists the actual input hashes and resolved profile in
`report-inputs.json`. All output in the generated report directory is replaced
on rebuild. Inputs and measurements are outside that directory.

To preview the two-column accuracy profile in a separate location:

```bash
benchmark-workflow report --plan "$plan" --evaluation gpt-6-luna-medium-flex \
  --profile "$pilot/reports/measured-accuracy.json" --output runs/accuracy-preview
```

Open `runs/accuracy-preview/gpt-6-luna-medium-flex/report.md`. It shows
measured accuracy for each effective-work band and links the full evidence.
The [default profile](reports/per-model.json) specifies table fields and labels,
tables, charts, scales, and accompanying text. `rows` assigns group members to
rows, `sections` produces a table per group, and `panels` assigns groups to
subplots. Frozen direction memberships overlap. The overall cohort counts each
prompt once. The computed coverage note includes unscored attempts and cost
coverage; missing estimates are displayed with a dash.

## Run the four-prompt example

The runnable plan is `plans/luna-terra.json`. It presets GPT-6 Luna and GPT-6.1
Terra, medium effort, API Flex, tool-free sessions, and one attempt per prompt.
The earlier `gpt-coverage.json` plan and imported Astra scores serve the offline
inspection example. Use the same frozen inputs for both shape tables. Overlap
in the tables does not schedule another request.

From the repository root, inspect the saved results offline:

```bash
pilot=benchmarks/arithmetic/shuffled-javascript/experiments/structure-pilot
plan="$pilot/plans/luna-terra.json"
benchmark-workflow inspect --plan "$plan"
```

With the [Crystal Lattice API setup](../../../../../docs/crystal-lattice.md),
fill the plan's missing measurements with:

```bash
benchmark-workflow execute --plan "$plan" --remaining
```

This is a no-op on the saved Luna/Terra pilot. `inspect` lists each evaluation's
`target_measurements` and `missing_measurements` before any requests. The
runner matches the model condition, exact prompt and expected answer, grader,
and repeat number against `results/scores.json`. A scored wrong answer fills a
repeat. An operational failure leaves it open; a successful retry fills that
same repeat.

| To change the pilot | Edit | Requests with `--remaining` |
| --- | --- | --- |
| Add GPT-6.1 Sol | Add its evaluation and reference its ID in the plan. | Four at one repeat, all for Sol. |
| Increase Luna and Terra to three repeats | Set `execution.repeats` to `3` in both evaluations. | Sixteen, covering repeats 2 and 3. |
| Add a prompt | Extend the generation recipe and freeze the extended cohort and group revision. | Nine for a plan with three models at three repeats each. |
| Report on selected points | Put the desired `sample_ids` in the comparison config and inspect that comparison. | Zero. All original observations remain saved. |

Use `--evaluation ID --remaining` to fill just one condition. Use `--new-run`
to deliberately collect independent answers for the full selection. Those
answers coexist. To replace a particular answer, identify the observation:

```bash
benchmark-workflow execute --plan "$plan" --evaluation gpt-6-luna-medium-flex \
  --replace OBSERVATION_ID
```

A scored replacement carries `supersedes` and the original row stays in the
file. A failed request cannot replace an answer. Comparisons selecting only
the original invocation can still inspect its original measurements. A published
Git revision pins the data and profile used for a particular report.

## Files and ownership

```text
structure-pilot/
  experiment.json                     # input references, grader, and path defaults
  samples.lock.json                    # four exact prompts, seeds and keys
  groups.json                          # frozen group rules and memberships
  generation.json                      # render, analyze and group-freeze options
  analysis/                            # full metrics and verified analysis revision
  reports/                             # default and accuracy-only report profiles
  plans/luna-terra.json                # live four-prompt example
  plans/gpt-coverage.json              # earlier offline review
  evaluations/<evaluation>/
    evaluation.json                    # model, effort, agent, overrides and execution
    crystal.json                       # credential-free runtime config
    results/
      scores.json                      # all scored attempts, including operational failures
      conditions.json                  # recoverable sources once per condition revision
      report/                          # generated model report and its supporting data
  runs/luna-terra/                      # disposable, ignored execution workspace
    execution.json                     # active execution and resume state
    <id>/<evaluation>/                 # disposable job batches, journals and sessions
  executions/structure-review.json     # historical inspection example
  comparisons/structure-review/comparison.json
```

The `paths` object in `experiment.json` sets `run_dir` to `runs/{plan}` and
`results_dir` to `evaluations/{evaluation}/results`. Config paths resolve from
that file. CLI overrides resolve from the shell's working directory. For example:

```bash
benchmark-workflow execute --plan "$plan" --new-run \
  --run-dir /tmp/pilot-work --results-dir /tmp/pilot-results
benchmark-workflow inspect --plan "$plan" --results-dir /tmp/pilot-results
```

A literal results override allows multiple evaluations to append to one
`scores.json`. Include `{evaluation}` in the path for separate destinations.
Each score identifies its evaluation, invocation, prompt and answer hashes,
condition revision, repeat, and attempt. `conditions.json` records the runtime
settings and grader once per condition. A commit and path recover an identical
tracked source; uncommitted source bytes are retained when needed. Repeat
targets, cohort membership, concurrency, and report selection do not change the
condition revision. A different instruction, model override, or scoring
implementation does. Changing an expected answer affects that prompt alone.

The `runs/` tree holds disposable request journals and in-progress recovery
state. `inspect` and `--remaining` can use the durable observations without this
tree. The inspector's `--comparison PATH` previews the comparison population.
The `report` command produces standalone model reports.

## Groups and coverage

Each dimension lists its groups in display order. Effective-work and historical
listed-work bands use their respective source ranges. A range includes its
lower edge and excludes its upper edge. The two illustrative shape groups show
how membership can overlap. The `Increase square size` group includes a change
in both width and height.

| Setting | Effective calculations → band | Listed calculations → historical band | Illustrative shape group | Astra observation |
| --- | --- | --- | --- | --- |
| 4×4, 1 calculation, repeat 1 | 10 → 8–23 | 16 → 12–18 | Increase repeat and increase square size | Correct |
| 2×2, 1 calculation, repeat 23 | 92 → 80–127 | 92 → 90–107 | — | Correct |
| 4×4, 1 calculation, repeat 14 | 164 → 128–199 | 224 → 200–282 | Increase repeat | Incorrect |
| 5×5, 1 calculation, repeat 1 | 13 → 8–23 | 25 → 19–28 | Increase square size | No recorded result |

The 4×4 baseline's answer appears under both shape groups. Across the complete
cohort it contributes one instance and one observation. The inspector shows the
cohort counts and per-run, per-group coverage. It also exposes `presentation`
and `source-cohort` groups. Repeats and retries still count as distinct actual
observations. The fourth prompt remains in the denominators for coverage and
has no measured or inferred outcome.

`groups.json` is tied to `samples.lock.json` by checksum. It records the metric
file checksum and analyzer implementation used to derive numeric bands. The
inspector reads frozen memberships directly without consulting current metrics.
The `analyze` stage can refresh metrics independently. To intentionally regroup,
generate a new grouping revision in a fresh workspace and review it before
selecting it for a report.

## Verify frozen prompt and group regeneration

With Node.js on `PATH`, run these three offline stages from the repository root.
Each stage reads its options from `generation.json`. The `cmp` commands verify
that the regenerated artifacts match the pilot's frozen files byte for byte.

```bash
pilot=benchmarks/arithmetic/shuffled-javascript/experiments/structure-pilot
workspace=runs/task-240/grouping-review

benchmark-workflow render --config "$pilot/generation.json" --workspace "$workspace" &&
benchmark-workflow analyze --config "$pilot/generation.json" --workspace "$workspace" &&
benchmark-workflow select --config "$pilot/generation.json" --workspace "$workspace" &&
cmp "$pilot/samples.lock.json" "$workspace/samples.lock.json" &&
cmp "$pilot/groups.json" "$workspace/groups.json"
```

`render` recreates the prompts and checks their answers in Node. `analyze`
computes the metrics. `select` freezes the band assignments and explicit
memberships. An existing grouping snapshot that differs from a new freeze is
preserved and the command reports the conflict. Inspection can read the saved
frozen files directly; regenerating them is an optional verification step.
