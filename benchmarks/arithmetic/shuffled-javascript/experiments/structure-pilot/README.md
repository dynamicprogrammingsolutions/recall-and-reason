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
to specific invocations and can be repeated. By default the report uses all compatible
measurements when independent invocations do not overlap. For overlaps,
select one `--run ID` or repeat the option to pool the selected answers. The report lists the actual input hashes and resolved profile in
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

To preview an evaluation with no saved measurements, use the Sol entry in the
earlier inspection plan. This command runs offline.

```bash
pilot=benchmarks/arithmetic/shuffled-javascript/experiments/structure-pilot
benchmark-workflow report --plan "$pilot/plans/gpt-coverage.json" \
  --evaluation gpt-6-sol-medium-flex --output runs/sol-preview
```

Open `runs/sol-preview/gpt-6-sol-medium-flex/report.md`. Structure plots retain
all four prompts in gray. Accuracy and reasoning panels display “No eligible
measurements” and have no plotted rows. There is no scored attempt to count as
a pass or a miss.

## Rebuild or extend the cross-model comparison

The [Luna/Terra summary](comparisons/luna-terra/report/report.md) compares both
evaluations on the four frozen prompts. It includes totals, effective-work
bands, and charts with aligned model panels. To rebuild both standalone reports
and this summary from the saved evidence, run from the repository root:

```bash
pilot=benchmarks/arithmetic/shuffled-javascript/experiments/structure-pilot
plan="$pilot/plans/luna-terra.json"
benchmark-workflow report --plan "$plan" --with-summary
```

The plan's `comparison` points to its [default selection](comparisons/luna-terra/comparison.json).
`runs` maps evaluation IDs to exact invocation IDs. `sample_ids` optionally
selects a subset of the frozen cohort. To add a model, reference its evaluation
in the plan and list its saved invocation in the comparison. A selection of
`[]` includes a model with zero measured coverage. Omitting `runs` follows all
current plan entries and compatible measurements. Pin the run IDs before
publishing a particular comparison. The summary records the selected observation
IDs as well as file hashes. Each prompt counts once per model in the total.

The [summary profile](reports/summary.json) selects its own reporting function,
columns, sections, and charts. Its `tables[].sections` accepts a frozen group
dimension; its charts give each evaluation a separate panel and optionally
subdivide by group. The comparison may select a default `profile` relative to
`comparison.json`. Use `--profile PATH` for a one-time override. To generate
only the summary into a fresh output directory:

```bash
benchmark-workflow report --plan "$plan" \
  --comparison "$pilot/comparisons/luna-terra/comparison.json" \
  --profile "$pilot/reports/summary.json" --output runs/summary-preview
```

Open `runs/summary-preview/comparisons/luna-terra/report.md`. The point data
records `Unknown` for a prompt without an observation and `Unresolved` for one
with attempts but insufficient evidence to resolve the point. Both have gray
markers on the work/structure chart. The reasoning chart includes only prompts
with reported reasoning on a correct answer. The pilot uses measured evidence;
`inference` is `off`. When independent selected invocations supply multiple
scored answers for the same prompt and repeat, select the desired invocation or
set `overlap` to `pool-attempts` to count the independent answers. A scored
replacement supersedes its original within the selected invocations. Cost totals
retain the actual attempts and report coverage when estimates are missing.

## Combine separate result directories

From the repository root, reuse the published score directories in a new
shared destination. The source paths point at the directories containing
`scores.json` and `conditions.json`. This example needs the plotting extra
for the last command.

```bash
pilot=benchmarks/arithmetic/shuffled-javascript/experiments/structure-pilot
plan="$pilot/plans/luna-terra.json"
benchmark-workflow merge --plan "$plan" \
  --from-results "$pilot/evaluations/gpt-6-luna-medium-flex/results" \
  --from-results "$pilot/evaluations/gpt-6.1-terra-medium-flex/results" \
  --results-dir scratch/merged-pilot
benchmark-workflow inspect --plan "$plan" --results-dir scratch/merged-pilot
benchmark-workflow report --plan "$plan" --results-dir scratch/merged-pilot \
  --with-summary --output scratch/pilot-preview
```

The merged store has nine attempts for eight scored repeats, including one
failed submission and its retry. The inspector should show no missing repeats.
The original `luna-terra-pilot` IDs still match the pinned comparison. For new
invocations, select their IDs in a copy of the comparison. A merge leaves the
original selection intact. Use `--results-dir 'scratch/merged/{evaluation}'`
for separate directories instead. Saved point classifications in the skip
example are checked against the selected plan and kept separately from scores.

## Skip individual prompts

The Sol entry in the [demonstration plan](plans/manual-skips.json) selects the
[experiment's run handler](stages/evaluate.py) and passes its `options` as
keyword arguments. The handler understands `skip.assume_pass`, `skip.assume_fail`
and `skip.unclassified`. A selector can name difficulty labels, exact instance
IDs, or both. The [generation recipe](generation.json) sets `metadata.difficulty`
on two instances and preserves it in the [frozen manifest](samples.lock.json).
The first selector matches `easy`; the second names a specific prompt ID.
All matching happens on metadata outside the model prompt.

The evaluator produces one point result per skipped instance for all its repeats.
The [example report](comparisons/manual-skips/report/report.md) reads those saved
results, applies measured precedence and displays the remaining unmeasured points.

| Sol prompt | Plan decision | Display |
| --- | --- | --- |
| 4×4, one calculation, repeat 1 | Skip and assume pass | Light green |
| 4×4, one calculation, repeat 14 | Skip and assume fail | Orange |
| 2×2, repeat 23 and 5×5, repeat 1 | Eligible to run | Gray until measured |

From the repository root, inspect the runnable subset and rebuild the example offline:

```bash
pilot=benchmarks/arithmetic/shuffled-javascript/experiments/structure-pilot
plan="$pilot/plans/manual-skips.json"
benchmark-workflow inspect --plan "$plan" --evaluation gpt-6-sol-medium-flex
benchmark-workflow execute --plan "$plan" --evaluation gpt-6-sol-medium-flex --prepare-only
benchmark-workflow report --plan "$plan" --comparison "$pilot/comparisons/manual-skips/comparison.json"
```

The prepared file under `evaluations/gpt-6-sol-medium-flex/results/point-results/`
contains the evaluator's `basis` and `outcome` for each classified prompt,
plus the hashes of the plan, frozen samples, execution condition and handler.
A normal execution saves the same file before provider submission. A published
copy can rebuild the report directly. After changing options or frozen metadata,
use `--prepare-only` to produce the new revision offline. Removing a matching
selector makes the instance runnable again. Existing measured answers remain
usable when the prompt, key, and measured condition still match.

Sol has two runnable measurements and two explicitly skipped measurements at one
repeat. A paid `execute --plan "$plan" --evaluation gpt-6-sol-medium-flex --remaining`
would request only the two runnable prompts. The published demo uses saved evidence.
The report shows one combined pass out of four, zero measured Sol attempts and
zero cost estimates. A previously recorded score takes precedence. Set a
comparison's `inference` to `off` to display measured evidence alone while keeping
the same scheduling decisions.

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
  reports/                             # per-model, accuracy-only and summary profiles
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
  comparisons/luna-terra/comparison.json  # pinned invocation IDs
  comparisons/luna-terra/report/          # generated summary, charts, point and table data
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
