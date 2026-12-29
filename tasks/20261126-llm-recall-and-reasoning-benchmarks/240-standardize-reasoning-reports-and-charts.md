# Organize benchmark runs and standardize reasoning reports

Parent Task: tasks/20261126-llm-recall-and-reasoning-benchmarks/000-main.md

Organize benchmark definitions, execution, results, and reporting so a
checkout can regenerate a published sample set and rebuild its report.
Standardize reporting for current and historical reasoning experiments
while preserving evidence and allowing experiment-specific reports. Use small
grid and recall examples to qualify the workflow for later historical migration.

## Requirements checklist

- [x] Support mandatory `generation.json` with zero or more ordered stages and
  evaluation-owned ordered stages. Handlers determine instance shapes, request
  construction and the completion/resume boundary for a trial.
- [x] Expose predictable scoped stage/report directories and optional named
  reports independent of later stages, without mandatory per-file declarations.
- [x] A caller can pass invocation parameters to evaluation handlers. The
  generic workflow assigns no plugin-specific meaning to their keys.
- [x] Each plan entry explicitly references an evaluation definition. Entries
  can share a definition or use different ones and override settings independently.
  Adding a model or effort using an existing definition requires only a plan
  entry. Evaluation IDs, results and report selections remain independent.
- [x] Contributors can inspect resolved settings as JSON or readable text before
  submitting work. A benchmark can choose its own text presentation without
  exposing model, provider or table concepts to the generic CLI.
- [x] One `execute --remaining` on the combined arithmetic plan can fill the
  GPT gaps through the configured Flex and Standard API agents and the GLM
  gaps through Z.ai. The grid inspection shows the effective settings and remaining work
  per evaluation. Earlier compatible answers retain their original provenance.
- [x] Grid authors can identify model and effort from effective agent settings
  through [condition paths](../../benchmarks/arithmetic/specification/product-spec.md#grid-condition-paths),
  including agent defaults and plugin-specific overrides. Adding a provider
  requires no grid request translation. Equivalent measurements retain their
  coverage, original observations and provenance.
- [x] Grid contributors can edit or select a Crystal Lattice configuration
  and change agents while retaining evaluation overrides. Equivalent scores
  count across endpoints, authentication methods and tiers by default.
  Deliberate independent reruns preserve each observation.
- [x] Grid reports disclose mixed execution conditions and missing evidence
  while preserving original provenance and pinned historical selections.
- [ ] Maintain a shared product specification, technical specification,
  and requirements for the benchmark workflow and reporting. Update
  them during cleanup and record implementation, verification, and
  documentation evidence for the approved requirements.
- [ ] Deliver a cleaned canonical report for Task 180's shuffled cutoff
  benchmark, with frozen inputs, scored data, comparable charts and band
  tables, backfill coverage, and reproduction instructions. Use its
  reviewed results as the historical control for the focused comparison.
- [ ] A published benchmark has reproducible instance inputs, a final run
  plan, and the Crystal Lattice config used by that plan. For frozen-prompt
  publications, retain the sample manifest and verify the prompt identities
  and answer keys. For execution-built trials, retain the recipe and verify
  identities against the requests actually made.
- [ ] The selected arithmetic and recall publications have committed scored data, usage and cost coverage,
  provenance, and a readable canonical Markdown report with supporting
  tables and charts. Raw attempts, provider messages, local sessions,
  and exploratory runs stay in ignored local storage.
- [ ] A contributor can locate a benchmark's inputs and report, run it,
  and backfill a selected run through the standard commands. Every stage
  supports a shared or benchmark-specific implementation. The selected
  implementation reads and validates its own options, so publishing a
  benchmark with custom logic requires only benchmark-owned code and
  config. One-off scripts remain available for exploratory work.
- [x] Small runnable examples demonstrate independently selected item sources,
  presentations and benchmark-owned stages through the normal workflow. The
  grid example preserves the puzzle across table and JavaScript presentations.
  The recall example preserves a multi-question request, per-item grading,
  and once-per-request token/cost accounting through per-model and summary reports.
- [x] Maintain development documentation for creating and changing benchmarks
  and user documentation for running existing ones. Each benchmark and published
  experiment has standalone instructions in its own directory.
- [ ] After the examples are reviewed, migrate selected earlier recall and grid
  studies with substantial, useful results. Their publications preserve the
  substance of the original reports and explain the stages of benchmark development.
- [ ] Publish a compact primary setting/model table containing the
  parameters needed to identify the puzzle, listed/traced/effective
  calculations, normative action work, cumulative open formulas, cache
  retrievals, dependency depth, exact point/raw outcomes, correct/all
  reasoning tokens, and estimated cost. Keep full metric tables and
  per-attempt evidence available and linked rather than replacing them.
- [ ] Produce the [primary charts](../../benchmarks/arithmetic/specification/product-spec.md#primary-charts) with one panel per
  direction, separate shuffled and ordered views, and Task 180 shuffled
  results as the mixed-control cohort.
- [ ] Produce or preserve the [secondary diagnostics](../../benchmarks/arithmetic/specification/product-spec.md#secondary-and-historical-charts)
  according to the applicability and retention guidance for each view.
- [ ] For every x/y chart, document x, y, x×y, numerator/denominator
  scope, model effort and route, measured versus inferred treatment, and
  whether the chart is current, diagnostic, historical, or invalidated.
  Normalize traced-graph counts by traced calculations or the relevant
  traced action count; do not divide traced cache retrievals by only the
  effective subset.
- [ ] Use the established outcome colors consistently: measured pass
  dark green, measured fail red, inferred pass light green, inferred
  fail orange, and unknown gray. Keep measured-only and
  measured-plus-inferred correlations distinguishable.
- [ ] Backfill compatible frozen historical loop prompts with current
  analyzer metrics without making new model calls: normative action
  components, cumulative open formulas, cache/retrieval counts, and
  other fields required by the selected atlases. Preserve family-specific
  dimensions for Dependency Graph and Rulebook instead of forcing the
  arithmetic work vector onto them.
- [ ] Exclude invalidated implicit-effort and other superseded results from
  current comparisons while retaining clearly marked archive evidence.
  Label historical requested-but-unverified conditions without claiming
  explicit delivery. Use correct-attempt reasoning tokens for successful-work
  comparisons and keep failed-answer tokens diagnostic only.
- [ ] Keep model evaluations independently configured and stored, with
  standalone reports and comparison-selected runs. Adding a model preserves
  earlier measured evidence and published run identity.
- [ ] Published evaluations include a title, credential-free Crystal Lattice
  config, agent, supported overrides, and execution settings. Runs preserve
  resolved inputs and available observed settings for procedural reproduction.
- [ ] Experiment-owned per-model and summary profiles configure fields, charts,
  grouping roles, and statistics. A copied profile rebuilds reports into an
  alternative directory without model calls or original score changes.
- [ ] Freeze the complete selected cohort, including skipped points, with
  named/ordered overlapping group memberships. Reuse scores across views,
  deduplicate overall instance totals, and preserve classifications under
  metric backfill unless a new grouping revision is explicitly selected.
- [ ] Keep inference/selection evidence separate from measured scores. Support
  separately labeled measured and combined results under an approved concrete
  policy, preserve unknowns, and never fabricate tokens/costs or attempts.
- [ ] Copy historical raw evidence into ignored final run storage, preserve
  original mixed layouts/reports in an ignored archive, and reconcile normalized
  exports and provenance before retiring duplicate working copies.

- [ ] A reproducible multi-model evaluation plan presets model/effort conditions,
  executes selected entries and then remaining entries, and supports full-plan
  reports without silently repeating completed work.
- [ ] Extend a plan with new model conditions while preserving prior run inputs,
  plan revisions, and published comparison selections.
- [x] Combine independent executions with identity/compatibility checks, deduplicate
  reimported observations, and preserve independent overlapping measurements
  until an explicit aggregation is selected.
- [ ] Publish the finalized reproducible setup and instructions, final per-model
  results, and cross-model summary. Keep raw responses, request journals, provider
  messages, and sessions private; publish scored/statistical exports sufficient
  for offline report rebuilding and configuration sufficient for new execution.

- [x] Correct the original grid benchmark’s treatment of invalid syntax and
  arity: invalid-format attempts have no correctness grade and are exposed
  separately from valid coverage, while their request usage remains included.
- [x] Preserve equivalent puzzle measurements across system/user instruction
  wording changes and retain exact request provenance.
- [x] Compare output-format wording on cheap Luna/Terra models using fixed
  earlier failures, correct controls, boundary cases and clearly hard cases,
  in result stores separate from the historical study.

- [x] Define complete request message text in evaluation configuration and use
  it for ordinary remaining-work execution, without named wording selectors
  or replacement of custom skip handlers.

## Scope and open design questions

The user approved [grid condition resolution](#grid-condition-resolution) as one
implementation change. Its [verification record](#grid-condition-resolution-and-comparison-baselines)
covers both the earlier 29-entry plan and the expanded 34-entry plan.
The earlier shared definitions, handler-owned text inspection and previous
checkpoints retain their approvals and evidence.

The user approved the simplified [agent selection and reuse decisions](#agent-selection-and-reuse-decisions).
Commit `6d38a90` preserves the intermediate layout, the historical scores and
the prior proposal. Reconcile against this baseline before later migrations.

The shared specification covers both benchmark workstreams. Establish
its contracts first with the small paired-grid and batched-recall examples.
The six-direction arithmetic benchmark and Task 180's shuffled control supply
historical reporting baselines. Carry out the Task 180 report cleanup in this task and
use it as the first historical publication through the workflow. Keep
benchmark-specific methods, cohorts, and report choices in the owning
benchmark's documentation, or in a separate specification if the
benchmark needs a durable design of its own. Apply the shared file roles
to recall and other procedural runs as they are published. Task 220's unevaluated
profiles remain offline sample measurements. Skip decisions are explicit per evaluation and frozen instance; a contributor may
assign pass, fail or leave the skipped outcome unclassified. The
full historical view must include all selected Terra and Sol models and the
final seven-model complement, with exact cohort coverage visible.

Depends On:

- tasks/20261126-llm-recall-and-reasoning-benchmarks/180-cross-model-cutoff-sweep.md
- tasks/20261126-llm-recall-and-reasoning-benchmarks/200-trace-analyzer-and-existing-run-analysis.md
- tasks/20261126-llm-recall-and-reasoning-benchmarks/230-compare-models-across-arithmetic-scaling-profiles.md

## Supporting details

### Benchmark and reporting contracts

The [Arithmetic Grid Benchmark product specification](../../benchmarks/arithmetic/specification/product-spec.md)
owns the definitions for the compact and band tables, primary and secondary
charts, outcome coverage, and historical views. Its
[technical specification](../../benchmarks/arithmetic/specification/technical-spec.md)
owns analyzer formulas, trace scope, and the arithmetic stage contracts.
The [Task 180 experiment](../../benchmarks/arithmetic/shuffled-cutoff/experiment.md)
records its actual cohort, example bands, and proposed pilot choices.

### Report coverage and historical comparisons

Compare the six focused shuffled directions with Task 180's mixed
shuffled control in separate panels with shared scales over their common
workload range. Compare the width and overlap of the pass/fail transition
and the reasoning usage on correct answers near it, where model, effort,
and route permit. Use the listed/traced/effective counts to check whether
masking helps explain a difference. Use prompt identity for paired
comparisons. Where the cohorts contain
different puzzles, compare them by workload and show the coverage.
Task 180's original bands use listed calculations. Label any rebuilt
bands that use effective calculations as a separate view. Use its 230
saved observations and 52 historical model-band rows as a reconciliation
baseline, including 94 correct, 134 incorrect, and two unscored
observations. Record coverage for newly backfilled metrics.

| Evidence | Role in reporting |
| --- | --- |
| [Six-direction Luna report](../../results/grid-work/loop-shape-six-directions-luna-medium/combined/report.md) and [Task 180 band scores](../../results/grid-work/loop-js-cutoff-models-medium/workload-bands.csv) | First publication and offline backfill pilot. Include the mixed control and each focused direction. |
| [Ordered Luna report](../../results/grid-work/loop-shape-luna-medium/report.md) and [Task 220 profile presets](../../results/grid-work/rectangle-pilot/presets.csv) | Use separate ordered views. Keep the rectangular profiles as offline samples with neutral points. |
| [State-efficiency report](../../results/grid-work/loop-state-efficiency-models/combined/report.md) and [natural-height report](../../results/grid-work/loop-natural-height-matched-work-models/combined/report.md) | Retain their setting comparisons and correct-only efficiency views. Use only the valid natural-height set for the height comparison. |
| [Corrected balanced medium report](../../results/grid-work/loop-js-sol-and-ordered-medium/shuffled-balanced-five/balanced-report-explicit-medium.md) and [corrected xhigh scores](../../results/grid-work/loop-js-sol-and-ordered-medium/xhigh/api-standard/batch/scores.csv) | Preserve exact cohort selections. Keep medium and xhigh, routes, and ordered and shuffled results identifiable in comparisons. |
| [Trace analysis](../../results/grid-work/loop-trace-analysis/report.md) and [procedural reporting](../../docs/reasoning.md#extend-an-existing-log-sweep) | Preserve the historical metric analysis and procedural axes. Keep procedural counts and sampled thresholds labeled by task family. |

Use the [reasoning-control audit](../../results/grid-work/reasoning-control-audit.md)
to identify superseded and invalidated results. Retain an archive link
and the reason for exclusion. Keep measured, inferred, skipped, and
unscored states explicit in the published inputs. Record the reason and
evidence for inferred points, including legacy procedural predictions.

### Historical migration candidates

#### Proposed source-to-destination inventory for review

The original records remain in place. The first migrated experiment is
`benchmarks/arithmetic/shuffled-javascript/experiments/historical-cutoff/`,
alongside the small `structure-pilot/`. Keep the original mixed trees in place
until copied private evidence and public exports reconcile. For each experiment
retain `experiment.json`, `generation.json`, prepared inputs, frozen memberships,
`plans/`, explicitly referenced evaluation files, credential-free runtime definitions,
`evaluations/<id>/results/`, `comparisons/` and standalone instructions. Store
raw copies under ignored `runs/` by source identity. Preserve the originals in
an ignored archive, with checksums and a mapping back to their relative paths.
Do not use a model ID as the only identity of an invocation or a historical record.

**Migration order.** Keep the original batch numbers for existing references.
The order is Task 180 (batch 1), mixed factual recall and strict paper-depth
recall (batch 5), the combined arithmetic extension (batch 2), then batches 3
and 4. The combined plan implementation uses batch 2 source evidence to test
execution and reporting. Keep the final migration review in the agreed order.

| Batch and question | Historical sources relative to `results/` | Proposed destination and decisive check |
| --- | --- | --- |
| 1. Where did the mixed shuffled cutoff occur? | `grid-work/loop-js-luna-medium`, `loop-js-luna-medium-low` and `loop-js-cutoff-models-medium/runs` under `grid-work/`, with `loop-render-suite-eager` and `loop-shuffled-low-preview`. The [cutoff workflow](../../benchmarks/arithmetic/shuffled-cutoff/workflow.json) resolves the exact inputs. | `historical-cutoff/` first. Preserve 20 source directories and the original selection of 230 shuffled observations on 77 prompts. Separate four requested-medium evaluations. Reconcile all 52 original listed-work rows, 94 correct, 134 wrong and two unscored. Preserve route coverage and show effective work separately. |
| 5. How did recall change with effort and isolation? | `final`, `astra`, `popqa-mixed/{low,medium,high,xhigh}` and `paper-depth-strict/{selected-confirmation,followup,combined,medium,high,xhigh}`. | Proposed siblings `benchmarks/recall/experiments/mixed-efforts/` and `paper-depth-strict/`. Each effort matrix has 540 graded items per effort. Preserve two batches of ten versus single-question calls, original aliases, paper/depth groups and request-level costs. Mixed low and strict combined are derived views. Do not count them again as independent calls. |
| 2. How do the later Sol and balanced cohorts compare? | `grid-work/loop-js-sol-and-ordered-medium/` under `runs/shuffled-sols-and-ordered-terra`, `xhigh/api-standard/batch` and `shuffled-balanced-five/`. See [Sol sources](../../benchmarks/arithmetic/balanced-panel/sol-archive.json) and [balanced sources](../../benchmarks/arithmetic/balanced-panel/workflow.json). | Extend the same shuffled experiment with the 292 Sol and 280 explicit-medium observations. Verify a union of 80 prompts, the 40-prompt panel and 37-prompt intersection as distinct views. Preserve all 555 matched coverage cells. Exclude the 35 ordered Terra and 60 ordered xhigh Sol observations from these shuffled views. Preserve them for an ordered comparison. |
| 3. What changes with shape, state and dependency structure? | `grid-work/loop-shape-six-directions-luna-medium/wave1` to `wave3`, `loop-state-efficiency-models` and `loop-natural-height-matched-work-models` under `grid-work/`. [Workflow sources](../../benchmarks/arithmetic/six-directions/workflow.json) name suites and corrected conditions. | Separate `scaling-directions/`, `state-efficiency/` and `matched-height/` experiments. Keep the 243, 216 and 216 attempts distinct. Check the shared baseline, direction membership and the route difference from the mixed control. Preserve the original exploratory correlations alongside later analysis. |
| 4. How did the presentation evolve? | `grid-work/loop-shape-luna-medium` and its two corrected extensions, the ordered portions of the mixed runs above, and the original ordered/shuffled Luna pairs. | `benchmarks/arithmetic/experiments/ordered-and-shuffled/` as a candidate. The three corrected shape exports have 153, 36 and 36 attempts. The original 64-row Luna source has 32 ordered and 32 shuffled requests. Verify paired identity and placement before choosing views. Keep unevaluated rectangular profiles separate. |

#### Batch 3 experiments

- **Six scaling directions.** Test which changes in a shuffled grid make
  GPT-6 Luna lose accuracy. The six sweeps change repeat depth, width,
  height plus calculations, size plus calculations, width plus repeat, and
  height plus repeat plus calculations. Their shared baseline counts once.
  The corrected run covers 27 settings, three seeds per setting and three
  attempts per seed. At similar estimated work, width 16 gave 8/9 correct
  attempts and height 8 with increased calculations gave 1/9. See the
  [corrected setting rows](../../results/grid-work/loop-shape-six-directions-luna-medium/combined/combined-setting-results.csv).
- **State efficiency.** Compare four models on six settings around the sharp
  drop in the last direction. Each grid has four outputs. The experiment
  measures accuracy and reasoning tokens on correct answers. At height 8,
  repeat 4 and three calculations per cell, GPT-6.1 Sol and GPT-5.2 each got
  8/9 correct, averaging 2,639 and 11,062 reasoning tokens respectively.
  Luna and GPT-6.2 Sol got 0/9. [Retained comparison](../../results/grid-work/loop-state-efficiency-models/combined/report.md)
- **Natural height at matched work.** Test whether a larger window and more
  distant references increase difficulty when average work stays similar.
  Vary height from 4 to 24 and regenerate the puzzle naturally. The setting
  means span 90–110 output-sensitive calculations. Accuracy did not decline
  consistently as height increased. [Retained comparison](../../results/grid-work/loop-natural-height-matched-work-models/combined/report.md)

#### Presentation and correction history

Keep three distinctions in the migration mapping. Record what was actually sent,
why the source is excluded or separated, and which subsequent evidence applies.
The [reasoning-control audit](../../results/grid-work/reasoning-control-audit.md)
identifies API configs that omitted `feature-request-options`. Labels such as
`medium` in old manifests do not prove the effort reached the provider. The
following paths are relative to `results/grid-work/`.

| Earlier evidence | Replacement or disposition | Check against the archive |
| --- | --- | --- |
| `loop-shape-luna-medium*-implicit-default-archived` | `loop-shape-luna-medium` and extensions 1 and 2, still **ordered** | All 225 repeat keys and prompt hashes matched the original ordered runs. Preserve as a separate calibration. |
| `loop-shape-six-directions-luna-medium-implicit-default-archived` | `loop-shape-six-directions-luna-medium/wave1` to `wave3`, still **shuffled** | All 243 repeat keys and prompt hashes matched. Use the corrected 100/243. The earlier 106/243 and the associated per-setting results in the earlier Task 230 notes refer to the superseded run. |
| `loop-state-efficiency-models/*-default-*-archived` | Explicit medium directories `luna`, `gpt-6.2-sol`, `gpt-6.1-sol`, `gpt-5.2` | All four sets of 108 repeat keys and prompt hashes matched. Only the 54 valid `main-source/` requests per model enter the 216-attempt state comparison. |
| Mechanically padded context half of that study | `loop-natural-height-matched-work-models/combined/` | A redesigned side experiment, 216 attempts on 18 newly prepared shuffled prompts. Keep the 216 padded attempts excluded. [Exclusion note](../../results/grid-work/loop-state-efficiency-models/EXCLUDED_PADDED_CONTEXT.md) |
| `loop-js-sol-and-ordered-medium/xhigh/api-standard-implicit-low-archived` including the two smoke inputs | `xhigh/api-standard/batch` under the same experiment | All 133 model/prompt pairs matched. The corrected run has 73 shuffled and 60 ordered. Keep the formats separate. |
| `shuffled-balanced-five` original pilots and mixed requests | `shuffled-balanced-five/explicit-medium-reruns/<model>` under `loop-js-sol-and-ordered-medium/` | The 280 model/prompt pairs match. The source-version discrepancy below still requires review. |

**Ordered versus shuffled intent.** The [earlier scaling plan](230-compare-models-across-arithmetic-scaling-profiles.md)
explicitly starts with ordered JavaScript. The following six-direction study is
shuffled. It uses seeds 42078, 42079 and 42081, while the ordered calibration
uses 42076, 42090 and 42120. None of the ordered calibration prompts matches
the ordered counterpart of a six-direction grid. Treat this as a change of
experiment unless further evidence identifies a wrong-format run. There is no
verified one-to-one ordered-to-shuffled replacement in the inspected records.
All 675 retained batch 3 calls match the corresponding frozen shuffled prompts.
The Task 180 cohort contains only shuffled requests. The earlier Luna paired
comparison intentionally includes both formats. The mixed Sol/Terra job also
explicitly selected 219 shuffled Sol and 35 ordered Terra prompts.

**Source discrepancy and approved treatment.** The reasoning-control audit names
`shuffled-balanced-five/verified-medium` for GPT-5.2, GPT-5.4 and GPT-5.4-mini.
The current balanced workflow and the corrected explicit-medium report agree
on the `explicit-medium-reruns/<model>` exports for all seven models. Of the
120 rows for those three models, four differ. For `s5-k2-n16`, GPT-5.2 and
GPT-5.4 have different timing and usage, and GPT-5.4-mini changes from wrong
to correct. The GPT-5.4 `high-s7-k1-n130-4db208dd6e6b6` cancellation becomes
a correct answer. Use the explicit reruns for the balanced
comparison and preserve the earlier versions, cancellation and audit note as
separate evidence. Do not combine the two snapshots as independent repeats.
The selected reruns reproduce all 56 corrected model-band cells.

**Recall identity constraint.** The strict combined low-effort export contains
540 distinct model/repeat/question grades but only 510 distinct
model/repeat/batch keys because source jobs reused local batch ordinals.
Reconcile each original request with its source run, question and prompt hash.
The small replay handler assumes one source batch and must not be used to
collapse the combined historical view. Preserve missing usage as unavailable.

Task 180 remains the first historical arithmetic publication. For the later
inventory, use the [historical results catalog](../../docs/results.md) to find
original reports, scored exports, and available provenance. Starting candidates:

| Earlier study | What its reproduction should demonstrate |
| --- | --- |
| [Mixed factual recall](../../examples/final.json) and [paper-depth recall](../../examples/paper-depth-strict/plan.json) | The mixed plan batches ten questions; the strict plan uses one per request. Preserve the request format, paper/depth groups where recorded, reviewed aliases, per-question and repeat statistics, and usage counted by request. |
| [Shuffled cutoff](../../benchmarks/arithmetic/shuffled-cutoff/experiment.md) and [balanced cross-model panel](../../benchmarks/arithmetic/balanced-panel/README.md) | Reconcile the cutoff sweep and later model additions. Preserve cohort and band differences, measured coverage and comparable per-model views. |
| [Focused grid directions](../../benchmarks/arithmetic/six-directions/README.md) and earlier grid presentations | Show how changes to shape, presentation and dependency metrics altered the experimental question. Use the actual format, axes and metrics of each retained study. |

Select additional historical cohorts during the inventory review based on the
scientific result, recoverable evidence and usefulness in explaining a change
of method. Keep simplified examples and migrated studies independently named.
Record any irrecoverable inputs or differences before claiming equivalence.

### Measurement reuse baseline

At `6d38a90` the frozen adapter compared complete execution revisions before
the selected evaluator ran. Seven pairs of evaluation IDs differed by route.
The extra API definitions held no independent measurements.

Before GLM was added, the 40-prompt [combined plan](../../benchmarks/arithmetic/shuffled-javascript/experiments/historical-cutoff/plans/combined.json)
contained 496 distinct scored medium repeats across 14 models, comprising
280 API and 216 ChatGPT observations. The latter have requested medium effort
without confirmation of effective effort. The configured system messages
and scorer hashes agree across those sources. Using all compatible
medium scores left 64 open repeats out of 560.
The original API-only definition had 280 open repeats. The combined plan
also included 37 scored xhigh repeats and had 67 open repeats out of 600.
No coverage figure authorizes purchases.

### Combined plan baseline for shared definitions

At `4e3f09f`, [combined.json](../../benchmarks/arithmetic/shuffled-javascript/experiments/historical-cutoff/plans/combined.json)
selects 16 evaluations of 40 prompts. Of 640 repeats, 533 are scored and 107
are open. The 64 open medium GPT repeats default to ChatGPT, three xhigh GPT
repeats to Standard API and 40 GLM repeats to Z.ai. One global `agent` override
also affects GLM. Its configuration does not declare the OpenAI agent.
These counts describe the saved fixture. Recheck coverage if the data changes.

At that revision [OrderedPlan.resolve](../../recallbench/workflow_evaluation.py)
required an evaluation file ID matching its plan key. Some entries also carried
a plan-owned `run` selection. [Inspection](../../recallbench/workflow_plan.py)
already dispatched to an optional experiment `inspection.use` handler.

### Condition resolution baseline

Commit `0d53485` preserves the 29-entry combined plan (25 GPT, four GLM),
its definitions, scores and existing reports. A read-only check found 679 of
1,160 requested repeats scored and 481 open. The 39 GLM grades would stop
matching if the extra top-level effort were simply dropped from the hash.
Using the resolved pair in the existing hash preserved all 29 measurement
revisions in memory. Compare with fresh reports rebuilt from that revision
and the same selected evidence. The stored comparison covers 17 entries
and predates the 29-entry plan. Recheck live coverage before implementation.

Six of 179 tests failed in [the combined panel suite](../../tests/test_combined_cutoff.py).
All six also failed on an isolated export of `0d53485`. Its tests select
archived scores from `executions/extended.json` but take the current plan’s
membership. They assume the previous 17 entries, four Standard selections
and only high effort for GLM. All 12 tests in that suite passed when the
isolated copy used the 17 entries in the saved comparison. The archived
fixture’s 533 grades and the checkout’s 679 grades describe different inputs.

[Grid identity](../../gridbench/identity.py) already combines provider and
agent settings and normalizes request options for hashing. In the installed
SDK a flattened effort override preserves sibling options such as `thinking`.
Replacing the nested options object can discard them. The agent resolver
applies variants before explicit overrides. A raw configuration lookup alone
can therefore disagree with the submitted condition.

### Verified current workflow

- `examples/grid-work/loop-shape-shuffled-six-directions.json` defines
  seeds, directions, and minimum density. `gridbench.loop_shape_variant_suite`
  freezes 81 puzzles in 27 settings, writes ordered and shuffled prompts,
  `points.csv`, `memberships.csv`, and a count summary under
  `results/grid-work/loop-shape-six-directions-suite/`. Its table includes
  trace metrics and prompt hashes. `gridbench.loop_shape_sweep` supplies
  a separate sample-only table and preview chart for natural sweeps.
- `gridbench.loop_shape_matrix_stage` selects the shuffled points for
  each wave. `gridbench.loop_shape_evaluate` executes the staged list
  through `recallbench.crystal` and `recallbench.runner`. The three
  corrected wave manifests match `examples/reasoning/crystal-api-flex.json`
  by hash. Each wave stores its request journal, manifest, derived
  attempt, point and setting tables, costs, and chart together.
- `gridbench.loop_shape_matrix_report` takes the frozen suite and the
  scored tables from the three waves. Using those inputs reproduced
  `report.md`, `combined-setting-results.csv`, and `metric-correlations.csv`
  byte-for-byte. Regenerating the suite from its current plan reproduced
  all 162 prompt hashes and 81 keys. The setting ID formula changed
  after the archived run, so the reporter could join none of the newly
  generated IDs. Preserve archived IDs and match on prompt hash,
  presentation, and verified keys before recording any ID mapping.
- `gridbench.loop_trace_archive --suite <legacy-suite> --run <legacy-run>`
  replays the generator and renderer, verifies frozen prompt and logged
  request equality, and recalculates trace metrics. It verified 64/64
  observations from `loop-js-luna-medium` in an offline run. The current
  adapter expects that archive's `frozen-inputs.json`, `scores.json`,
  and `requests.jsonl` layout. The six-direction workflow uses staged
  sources and `attempt-scores.csv`. The public release omits journals.
- The ignored historical `results/` tree contains 22 Python helpers.
  Task 180 scripts select lower and upper bands, schedule Terra extensions,
  and merge scores. Later scripts select the balanced panel, calibrate
  ordered upper bands, replay a frozen xhigh set, and retry unfinished
  requests. Other helpers audit masking, compare procedural sweeps,
  and generate charts. Use archived scripts to recover the experiment
  decisions currently expressed as Python constants and path conventions.

## Execution plan
Status: Approved

This revision covers grid condition resolution as one change before later
migrations. The completed shared-definition and inspection work is recorded
[below](#shared-evaluation-definitions-and-inspection). Hosted requests,
publication, source retirement and later migrations remain separate.

### Design and ownership

Use the benchmark → experiment → evaluation → run → comparison hierarchy in
the [shared product specification](../../docs/development/specifications/benchmark-workflow/product-spec.md).
An experiment owns the instance definition and generation stages. Each
evaluation owns its trial definition and its ordered stages. Handlers own their
artifacts. A stage can host reader reports and a comparison can own a report
over several evaluations. In the existing pilot, the reports selected for
publication are the standalone model reports and the cross-model summary.

Use the [target file layout](../../docs/development/specifications/benchmark-workflow/technical-spec.md#ownership-and-target-file-layout)
as the initial concrete proposal. Keep installed code shared, optional custom
stages with their owning benchmark or experiment, published scored evidence
in evaluation `results/` directories under `benchmarks/`, and disposable execution state in ignored `runs/`. Keep the
original mixed historical layouts in an ignored archive. Existing pilot paths
remain evidence until reviewed migration maps them to final locations.

Freeze the complete selected cohort, including model-skipped instances.
Named grouping dimensions hold ordered labels/rules and resolved many-to-many
memberships. A report can map direction to separate tables and effective-work
band to rows. Reuse an observation across tables without executing it again;
count unique instances in overall totals. Metric backfill preserves frozen
memberships unless a new grouping/analysis revision is explicitly selected.

Report profiles choose visible fields, charts, scales, groups, and outcome
populations independently for model and summary reports. Keep full scored and
metric evidence even when a profile shows only measured accuracy. A copied
profile and alternative output path rebuild reports without model calls.
Runtime overrides go through Crystal Lattice's configured setting contract;
requested conditions remain distinct from observed evidence and display titles.

Inference records belong to comparisons, not measured scores. Keep the resolved
selection so procedural reruns can repeat the original request set. A measured
point overrides an inference. The evaluation's existing run handler interprets its plan options and custom
instance metadata and exports one classified point per omitted prompt. The
report consumes that saved output.

### Agent selection and reuse

Keep `runtime.crystal`, `runtime.agent` and `runtime.overrides` in the grid
configuration. The CLI passes `--param NAME=JSON` values through
`ctx.parameters`. The grid implementation defines `crystal` and `agent` for
its own use. Either value can override its default independently. Crystal Lattice
resolves the selected file and agent with the evaluation overrides. There is
no preset file, registry, hierarchy or dedicated runtime selector.

The evaluator must decide which previous answers qualify before scheduling.
Separate the identity of a requested repeat from the execution revision and
the identity of each attempt. Reuse shared storage, locking, recovery and
scoring facilities. Preserve the matching behavior of other evaluators.
Carry the grid decision through inspection,
remaining work, merge and both report types. A reporter reads the selected
observations and owns disclosure. It must not infer the original route from
the currently selected agent.

### Shared evaluation definitions and text inspection

**Configuration.** Keep the plan's `evaluations` mapping. Every object entry
names its `evaluation` file relative to the plan. A shared file can omit `id`
and supply common settings, ordered stages and merge behavior. Supply a title
in the file or entry. The [mixed-provider example](../../benchmarks/arithmetic/specification/product-spec.md#example-of-a-mixed-provider-plan)
shows two GPT evaluations sharing a definition and a GLM entry with its own.

**Resolution.** Resolve one independent configuration per key before stage
validation. Recursively merge object fields over the referenced definition.
Arrays and scalar values replace earlier values. Keep `evaluation` and the
existing plan-level `run` selection separate from evaluation settings. The
mapping key supplies the resolved ID and drives selection and output paths.
Preserve existing string references and matching-ID checks for standalone
files. Keep validation of other document kinds intact. Resolve paths in the
composed settings relative to the referenced evaluation definition, including
inline overrides. Keep invocation parameters separate for
handlers to interpret after composition.

Pass the same resolved settings to inspection, execution, recovery, merge,
standalone reports and comparisons. Track both the plan and the referenced
file as inputs so a later edit cannot relabel a saved request. Keep the
existing `evaluations/<id>/results/` stores and pinned selections. A new
sibling entry must leave compatible scores reusable.

**Grid behavior.** Preserve the combined plan’s GPT medium and Flex defaults,
per-entry Standard selections and the GLM agent, coding endpoint and pacing.
Keep agent files separate from the shared definitions. Each entry can change
agent, request options or execution settings independently.

**Inspection, Option A.** Support `inspect --format json` and `inspect --format text`.
JSON remains the default for existing callers. The CLI passes
the requested format to the existing optional inspector and prints its text
verbatim. Internal consumers continue to receive structured inspection data.
With no custom inspector, structural text describes IDs, stages and paths.
The grid inspector owns the table, its column options and coverage calculations.
Show the selected evaluations, model, effort, agent, configured authentication
and tier where available, concurrency, request rate, repeats, scored and open
work after overrides. Distinguish intended settings from observed history.
Other inspectors may return arbitrary text. A reusable formatting helper is
optional. No common table schema or additional mandatory hook is required.

### Grid condition resolution

Keep the shared resolver and dispatcher unchanged. The grid handler consumes
the composed definition and entry, applies file and agent selection and resolves
`condition_paths.model` and `condition_paths.effort` against the effective
agent settings. Read dotted paths from the root. Reuse the current settings
and request-option handling for the self-contained files. Use Crystal Lattice’s
configuration functions for includes, mixins, merge policies and variants.
Keep offline inspection and reporting for the supplied studies independent
of the SDK and credentials. See the [technical contract](../../benchmarks/arithmetic/specification/technical-spec.md#grid-request-settings-and-inspection).

Pass the derived pair as internal `conditions` to existing jobs, inspection,
reports and compatibility checks. Keep authored `runtime.overrides` separate.
Remove reverse translation in grid selection, condition recording,
[shared submission](../../recallbench/workflow_runtime.py) and the
[SDK adapter](../../recallbench/crystal.py) for grid callers. Preserve tool and
web restrictions and leave other callers and system messages unchanged.

Keep the model and effort in the existing measurement hash independently of
the actual override names. Validate new evidence against its recorded pair and
old evidence against its original override fields. Preserve exact interruption
bindings. Convert shared and standalone grid configurations together, including
paired grid and the structure pilot. Keep the existing IDs, result directories,
score rows and condition catalogs. No score migration is planned.

### Execution order and review checkpoints

1. **Refine and review specifications.** Update both specifications,
   requirements, and this plan for the approved direction. Preserve source
   facts and pilot evidence. Present unresolved material choices before work
   that depends on them. Review this revision before phase 2 begins.
2. **Implement one complete path in five small checkpoints.** Each substep
   delivers working, inspectable artifacts and its focused verification.
   Show the result and obtain user review before the next dependent substep.
   Record feedback in the specification and requirements as it is resolved.

   **2a — Structure and configuration references.** Create one small working
   pilot in the target experiment/evaluation/run/comparison layout using
   existing verified evidence. Introduce the minimum configuration loading
   and explicit input/output references needed by it, including a named
   multi-model plan and selected-entry inspection; keep shared/custom stage
   selection. Show the real directory tree, file roles, configuration
   references, and a resolved local plan. No bulk move or hosted calls.
   **Review:** usability of the ownership and paths, naming, configuration
   boundaries, and exact new command/JSON contracts.

   **2b — Complete cohort and frozen groupings.** Introduce the full selected
   instance manifest and named group definitions/memberships, including points
   skipped by a model and overlapping direction membership. Preserve band
   rules and historical classifications. Show a small membership table and
   which views reuse each score. Verify unique cohort totals and repeated
   attempt identity without implementing unrelated report customization.
   **Review:** cohort selection, grouping semantics/order, and the behavior of
   frozen classifications under metric backfill.

   **2c — Independent evaluation and run configuration.** Exercise the four
   frozen prompts using a two-entry Luna/Terra API Flex plan at explicit
   medium effort. Run a selected entry and then the remaining entry. Check
   the actual route, scores, usage and resolved overrides; check completion
   and resume without submitting duplicate requests. Review the small scored
   runs and their provenance before moving to 2d.

   **2d — Standalone model report profile.** Generate one real model report
   using configurable table fields, charts, and grouping roles. Demonstrate a
   second profile, for example measured accuracy only, rebuilt to a separate
   output directory with unchanged scores. Retain the agreed arithmetic
   defaults and links to full metrics, usage, and costs. **Review:** the actual
   report, configuration ergonomics, field labels, and alternate-output use.
   Show where a dimension becomes a table, row or panel, where titles and static
   notes are specified, and where a computed finding obtains its statistic.

   **2e — Summary comparison and inference presentation.** Select independently
   stored runs and generate the summary with its separate profile. Demonstrate
   adding an evaluation without rewriting earlier evidence. Verify selection,
   missing/unscored coverage, distinct point/attempt statistics, and model totals.
   Demonstrate at least one explicitly skipped/assumed pass and one explicitly
   skipped/assumed fail with separate measured and combined counts, light-green
   and orange dots, and no fabricated usage. Review selection and presentation.

3. **Review the stage-directory design, then prove it with small examples.**
   Read the revised shared product, technical and requirements files and the
   grid-specific refinement. Review rerun ownership before implementing automatic cleanup.
   Retain the completed frozen-prompt pilot for compatibility and offline replay.

   - **Stage directories and pass-through.** Verify that a contributor can
     locate each stage and report directory from config alone. Use a zero-stage
     generation recipe with a deterministic two-call evaluator and interrupt it
     between calls. Verify request order, recovery at the configured trial
     boundary, and per-call accounting. This exercises the boundary offline.
   - **Paired grid.** Prepare one structured puzzle and answer. Run a named
     report after analysis and before any model result exists; also exercise
     the next stage with all reports skipped. Run two separately configured
     evaluations against the same puzzle, producing positional-table and
     JavaScript requests. Compare exact prompt bytes, table addresses and Node
     output with the common key. Preserve separate presentation identities in
     scoring and reports, including missing measured coverage. Exercise a
     handler-owned nested artifact tree with no file declarations or entry.
   - **Batched recall.** Load a small curated set and preserve the original order
     and exact prompt of a saved multi-question request. Replay its response
     through the recall parser and grader with the applicable reviewed aliases.
     Compare every item outcome and request-level token/cost totals to the
     archived evidence. Rebuild a model report and summary without hosted calls.
   - **Review both.** Verify that the normal plan commands actually call the
     selected shared or custom stages. Compare the tables, group populations,
     statistics, chart series/axes and substantive commentary available in the
     reference reports. Inspect differences with the user before bulk migration.
     Use these same examples as walkthroughs in the authoring guide.
   - **3g — Independent results.** Merge scored sources through the normal plan
     CLI. Reuse evaluation selection, existing path templates and condition
     identities. Test complementary, identical, overlapping and conflicting
     records, then exercise reports and remaining work on the merged output.
     Ordered handlers own compatibility for their own artifacts.
4. **Copy and normalize historical evidence.** Give the historical publication
   experiment its own directory alongside `experiments/structure-pilot/`, with
   its own experiment ID, cohort, plans, and comparisons. Resolve inputs from
   the historical sources in the migration inventory. Keep `structure-pilot/`
   available as the small workflow example. Present the source-to-final
   inventory before bulk copying. Follow the [migration order](#proposed-source-to-destination-inventory-for-review)
   of 1 → 5 → 2 → 3 → 4. After the Task 180 inputs, handle
   mixed factual recall and strict paper-depth recall before the remaining
   grid studies. Preserve each study's original references, scientific question
   and evidence for report parity.
   Split mixed model batches into evaluations
   and runs, copy raw evidence into ignored final execution storage, preserve
   the original mixed trees/reports in an ignored archive, and normalize scored
   exports. Reconcile prompt/key identities, outcomes, repeats/retries, usage,
   costs, exclusions, and incomplete provenance. Keep original IDs or verified
   mappings. Review reconciliation before retiring any duplicate working copy.

   **Before batch 3**, demonstrate shared definitions on a small plan, review
   resolved settings in both formats, then convert the combined panel and
   verify the end-to-end workflow against `4e3f09f`.
5. **Regenerate and review historical reports.** Use final configs to generate
   per-model reports and the cross-model shuffled comparison, plus focused and
   follow-up views in their proper experiments. Preserve ordered evidence as
   separate views. Show the agreed default tables/charts and full-data links;
   refine profiles from feedback. For subsequent recall/grid publications, show
   the methods in sequence and link related studies. Compare each report with
   its own archived populations, outcomes, aggregates and chart meanings. Record
   deliberate differences, corrections and evidence gaps. Obtain review before
   canonical publication.
6. **Inventory and complement missing coverage.** Show missing instances by
   evaluation/group, distinguish explicitly skipped points from outstanding requests,
   and propose conditions and estimated scope. Obtain the concrete execution
   approval before calls. Record new runs/results independently; regenerate
   comparisons without changing existing measured evidence.
7. **Publish and verify from a clean checkout.** Publish reviewed configuration,
   complete inputs/groups, analysis, scored exports, selected manifests and
   comparisons, inference evidence, report profiles, and canonical artifacts.
   Verify offline report rebuilding and sample regeneration, document procedural
   reruns and changed-model use, and update indexes/links. Retire only reconciled
   redundant working copies; preserve the historical archive and report which
   artifacts remain local. Complete requirements with direct evidence.

Do not batch several phase-2 checkpoints into one implementation delivery.
Each checkpoint is a review boundary, not a separate task: they all complete
this task's end-to-end reporting/workflow outcome. Update specifications as
facts and decisions emerge. A material change requires review before dependent
work; independent approved work can continue.

### Implementation decisions and open questions

#### Grid condition decisions

- Use `condition_paths` only in the grid. The two paths locate requested
  values and leave the existing instruction, scoring and route rules intact.
  There is no template language, provider registry or general cache schema.
- Keep request configuration and measurement evidence separate. A flat
  request-options override takes precedence over a nested agent default for
  lookup. Do not send duplicate overrides. Recheck equivalence before any
  change to historical evidence or recovery semantics.

#### Shared definition and inspection decisions

- Use an explicit reference per entry. Shared files supply defaults. Defer
  plan-wide defaults and a separate collection of reusable model lists. This
  keeps each plan's membership visible and can repeat entries across plans.
- Use handler-produced text. `inspection.options` may configure the grid's
  columns. The framework assigns no semantics to these options. Keep the
  existing JSON inspection and structural inspection usable without grid code.
- Preserve the combined plan’s GPT Flex default, explicit Standard entries
  and separate Z.ai definition. An invocation-wide agent override still affects every selected
  entry. The one-command path needs no override or routing registry.
- Resolve inline evaluation paths from the referenced evaluation file. With
  `--format text`, `--output FILE` stores exactly the text sent to stdout.
  Preserve current JSON output and input protection. Review any change to other plans'
  defaults or historical selection checksums before migrating them.

#### Agent selection and reuse decisions

- Use one ordered stage dispatcher. Retain the grid scheduling, scoring,
  journal recovery, inspection and reporting code as opt-in facilities. Migrate
  both shuffled grid studies and exercise equivalent routes in paired grid.
- Give each logical grid evaluation one store independent of route. Convert
  IDs and historical selections once, preserving original request and source
  identities, scores, exact inputs, settings, reported metadata and exclusions.
  Keep historical observations distinguishable without a permanent ID map.
- The grid evaluator defines measurement identity. Operational differences
  alone leave a repeat covered. Keep execution checks and provenance separate
  from that decision. An independent rerun preserves both observations.
- Replace the API-only plan with a medium plan over all 14 models. Use a
  separate results directory for a controlled collection. There is no new
  eligibility language. Preserve the seven-model and original historical views.
- The generic CLI passes JSON parameters. Only the arithmetic handlers assign
  meaning to `crystal` and `agent` in these studies. No preset abstraction.

#### Earlier decisions and review boundaries

- **Stage reruns:** the workflow creates or reuses the configured directory.
  Handlers own their files and any write coordination. There is no implicit
  cleanup, inventory or rebuild of nested reports. Shared paths are intentional
  when configured. The grid example preserves the first evaluation's prompt
  if another evaluation attempts to use that same fixed filename.
- **3c execution:** preserve the existing table and JavaScript evaluation IDs.
  The inclusive `--through render` prefix supports inspection without model calls.
  An ordered handler receives the remaining-work request and owns its decision
  to resume or submit. Structural inspection remains independent of domain
  coverage. Verify with a deterministic interrupted two-call trial and a
  separate live trial per presentation, including offline reuse after export.
- **3g merge:** use `merge --plan PLAN --from-results A --from-results B`
  with the normal `--evaluation` and `--results-dir` settings. Source paths
  follow result templates. Validate the entire selection before writing any
  merged data. Keep trial identities and explicit replacement relationships.
  A shared scored merger handles frozen-prompt evidence. Ordered evaluations
  opt in with a handler for their own format. Do not copy run journals or
  derived reports. Optional custom coverage inspection remains separate.
- **3d reporting:** a stage selector chooses one evaluation and its reporter.
  A comparison file or the plan default selects the comparison reporter.
  Each reads saved stage artifacts independently. Use the existing plan IDs
  for the grid example. The comparison handler owns presentation selection
  and coverage, including missing repeats. A preview redirects only outputs.

- **3e sample:** replay batch 2 of `results/popqa-mixed/medium` for GPT-6 Luna
  and GPT-5.6 Terra, all three original repeats. This is a ten-question subset
  of the mixed study. It has request usage, an alias-sensitive grade for Q38,
  and enough observations to verify per-repeat and per-question accounting.
  The earlier `results/final` logs lack usage. Keep raw replies local. The
  shipped scored exports must suffice for offline reporting without those logs.
- **Approved direction:** separate experiment, evaluation, run, and comparison
  ownership; configuration-driven per-model/summary reports; complete frozen
  cohort with overlapping groups; private raw evidence and published scored
  exports; original archive preserved.
- **Decision at 2a:** review exact file/config/CLI contracts using the target
  layout and one working example. Preserve the existing stage-owned options
  boundary. No new generation algorithm is part of this cleanup.
- **Decision during historical report review:** choose the views to publish.
  The 80-prompt union shows full historical coverage, the 40-prompt panel shows
  the balanced five-per-band batch, and the 37-prompt intersection supports
  shared-prompt comparison with per-model coverage. These are existing cohorts.
  The runtime checkpoint can use the four-prompt pilot independently of this
  publication choice.
- **Approved skip behavior:** an author can label frozen instances and pass
  custom options, including explicit IDs, to the existing evaluation handler.
  The handler emits assumed or unclassified point results used by the reporter. Exercise both pass and fail
  cases. No automatic transfer or range policy is needed for this work.
- **Pilot scope:** the user approved Luna/Terra and overlapping table membership.
  Use the four existing prompts and one measured attempt per model and prompt,
  explicit medium effort and the Flex API. Keep previous Astra archive scores
  identifiable as earlier structure-review evidence.
- **Decision before phase 6:** approve exact missing-coverage execution after
  the inventory. Adding inferred points does not authorize requests for them.
- **Preserved contracts:** exact prompt/presentation/scoring identity, original
  source mappings and invalidation reasons, correct-only reasoning for
  efficiency, missing usage as missing, and distinct measured/combined results.
  The approved 70-point example is 20/70 combined and 10/50 measured; never
  synthesize reasoning/costs or repeated attempts for inferred points.

### Documentation

For [AGB-012](../../benchmarks/arithmetic/specification/requirements.md#agb-012),
update the contributor guide and affected experiment READMEs with the
implementation. Cover a preconfigured agent, shared defaults, a plan override,
the effective condition in inspection and how to reproduce existing results.
Align the specifications and record actual evidence in the requirements.

Update both living specifications and their requirement evidence with this
checkpoint. Show the reference and merge rules, JSON compatibility and the
optional text contract in the workflow and author guides. In the combined
experiment README, show how to read effective settings, add an entry, override
one setting, execute the entire mixed-provider plan and find the reports.
Keep grid fields and provider-specific mappings in the arithmetic documentation.

After implementation and verification, document `--param` and its handler
context in the workflow and contributor guides. Put agent selection, grid
eligibility, reruns, route checks and mixed-evidence examples in the grid
experiment instructions. Check every maintained example after conversion.

Maintain shared workflow and arithmetic product/technical specifications and
requirements during each checkpoint. Keep the report fields, arithmetic
formulas, default charts, and scope definitions in the arithmetic specification.
Keep generic grouping, runtime, provenance, and publication contracts shared.
Document implemented commands only after verification, including alternate
profiles/output, adding a model, reruns/resume, outside-Git work, migration,
backfill, and final reproduction. Mark target-only behavior clearly. Link
standalone reports and comparisons from the owning experiment/benchmark.

Write the authoring guide under `docs/development/`. Walk a contributor through
creating a benchmark, then changing a source, renderer, grouping, grader or
report profile and checking the effect on prior measurements. Keep general user
guidance focused on setup, running an existing evaluation and reproducing its
reports. Put benchmark-specific methods and interpretation in the benchmark's
own directory. Put experiment-specific inputs, prerequisites, commands, outputs,
report links and known limitations in that experiment's directory. Each README
must work as a reader's first entry point; shared installation details can be linked.

### Task checklist

- [x] Trace existing generation, replay, and historical backfill boundaries.
- [x] Implement the initial stage-dispatch, import, scored-export, and report pilot.
- [x] Reconcile Task 180's 230 observations and 52 historical model-band rows.
- [x] Generate draft historical, balanced-panel, focused-direction, and follow-up reports.
- [x] Preserve the current pilot in a commit before this design revision.
- [x] Draft the refined shared/arithmetic specifications and requirements with phase-2 checkpoints.
- [x] Approve the refined sequence and plan workflows and authorize implementation.
- [x] Implement 2a: one working target structure and configuration references.
- [x] Review 2a with the user before starting 2b.
- [x] Implement 2b: complete pilot cohort and overlapping frozen groupings.
- [x] Review the 2b grouping contract before 2c.
- [x] Implement 2c and exercise the real Luna/Terra runtime on the four-prompt cohort.
- [x] Review the 2c execution and provenance; the user authorized proceeding after the specification update.
- [x] Implement 2d and regenerate the Luna/Terra standalone reports and separate alternate-profile preview.
- [x] Review the 2d reports and handler-owned profile options. The user authorized proceeding.
- [x] Implement the measured 2e summary, including a separate configurable handler, pinned run and cohort selection, incremental model addition, and coverage checks.
- [x] Demonstrate explicit per-instance skips with both assumed outcomes, measured/combined accounting and distinct chart colors.
- [x] Review the 2e summary and evaluator-owned skip example. The user accepted the checkpoint for commit.
- [x] Revise the existing workflow and arithmetic specifications for phase 3 review.
- [x] Review the phase 3 specification and commit the reviewed baseline (`491f583`).
- [x] Deliver the generation portion of phase 3: model-free ordered preparation,
  scoped directories, optional analysis reporting, and a reviewable prepared grid.
- [x] Commit the reviewed handler and facility contracts (`5a1fb77`).
- [x] 3b: dispatch and inspect selected evaluation stages, including evaluation
  configuration, prepared inputs, path overrides and handler-owned output.
- [x] 3b: verify both renderings of one prepared grid through the public CLI,
  compare bytes and answers, and document the new working example.
- [x] Review and commit 3b before continuing to 3c.
- [x] 3c: support inclusive execution prefixes and evaluator-owned remaining work.
- [x] 3c: extend the existing paired-grid evaluations with the shared runtime,
  private attempt journals and durable score exports. Prove interruption recovery
  and per-call accounting with an offline two-call trial.
- [x] 3c: run one fresh Luna medium API/Flex request per rendering, compare the
  exact submitted prompts, verify grading, usage and route, and confirm a
  no-submission `--remaining` execution after removing disposable state in a copy.
- [x] Review and commit 3c before adding named evaluation and comparison reports.
- [x] 3d: resolve named evaluation and comparison reports for inspection and
  offline dispatch, including default and explicit comparisons and previews.
- [x] 3d: produce two standalone accuracy reports and one paired-grid summary
  from the saved evidence, with reporter-owned fields and missing coverage.
- [x] 3d: verify independent rebuilds, overrides, evidence identity and legacy
  report compatibility. Update both specifications and example instructions.
- [x] Review and commit 3d before continuing with batched recall.
- [x] 3e: verify a small, usage-bearing archive selection and prepare the exact
  ordered request using the original question manifest and reviewed aliases.
- [x] 3e: replay and grade the six saved calls, check every item and request,
  and generate independent per-model and summary reports without hosted calls.
- [x] 3e: verify outside-Git reproduction without journals, preserve the raw
  evidence boundary and update the specifications and instructions.
- [x] Review and commit 3e before the contributor guide and compatibility review.
- [x] 3f: write the existing-plan guide and a runnable contributor walkthrough
  covering a new benchmark, the three examples, and changes to prior evidence.
- [x] 3f: verify public commands from a clean working copy and compare the
  pilot's model, comparison and skip reports, group membership and merge checks.
- [x] 3f: reconcile historical report content, identify remaining migration
  gaps and present the compatibility findings for human review.
- [x] Review the 3f findings and authorize independent result merging.
- [x] 3g: implement the plan command, offline validation and deduplication for
  compatible scored attempts, conditions and saved point classifications.
- [x] 3g: adapt the paired grid and the complete recall replay format and
  prove source preservation, idempotency, conflicts and downstream reuse.
- [x] 3g: document verified command flows and update the living specifications.
- [x] Review 3g and the proposed historical inventory before bulk migration.
- [x] Route normal plan operations through the selected stages and review any
  material configuration or persistent-data decisions before dependent changes.
- [x] Review the small paired-presentation and batched-recall examples, including
  report parity, request accounting and the existing pilot's merge checks.
- [x] Verify the authoring guide, general user workflow and standalone instructions
  by following their commands from the documented starting points.
- [x] 4a: preserve the mixed sources and verify the private copies, score
  mappings, frozen prompts, keys, original conditions and membership.
- [x] 4a: rebuild the four model reports and the pinned Task 180 comparison.
- [x] 4a: verify fresh generation, resume and independent offline reporting,
  then update the specifications, evidence and standalone documentation.
- [ ] Review the migrated Task 180 report and reconciliation with the user.
- [x] Extend the cutoff with the 80-prompt revision, retaining the 77-prompt
  cutoff. Reconcile the Sol archive and corrected seven-model panel.
- [x] Provide the 40-prompt combined plan with all 15 conditions and the
  separate explicit-medium API plan for 14 models, plus source and full plans.
- [x] Verify request selection, resume, reports from the two commands,
  preserved historical and matched views, documentation and clean reproduction.
- [x] Reconcile the mixed factual recall source requests and original matrices.
- [x] Reconcile isolated strict paper-depth prompts, reused batch ordinals and
  effort-specific answer keys against the four archived grade sets.
- [ ] Review the recall studies and extended arithmetic results with the user.
- [x] Obtain explicit user confirmation of the agent selection and reuse revision.
- [x] Forward generic parameters and demonstrate an evaluator without model,
  agent, effort or provider concepts.
- [x] Resolve grid configuration and agent overrides and establish measurement
  compatibility before scheduling. Verify changed instructions and recovery.
- [x] Convert both shuffled studies to ordered stages, consolidate scored
  exports once and regenerate the selection checksums and reports.
- [x] Reconcile eligible legacy and new observations through inspection, merge
  and reports. Verify route disclosure and the unchanged pinned views.
- [x] Verify and document the contributor workflow before later migrations.
- [x] Specify shared references, resolved identity and the optional text
  response. Confirm path resolution and text output with the user.
- [x] Implement composition and show a small plan with two entries sharing a
  file and a third using a different one. Verify independent settings and paths.
- [x] Add JSON and text selection to inspection and demonstrate both structural
  text and the grid-owned table with invocation overrides.
- [x] Convert the combined panel, derive effective request overrides in the grid
  handler and verify one-command execution offline. Rebuild and compare reports.
- [x] Update instructions and living specification evidence. Compare the resolved
  configuration and reports against the committed baseline.
- [x] Implement and verify [grid condition resolution](#grid-condition-resolution)
  in one change, including the grid configurations, adapter, compatibility
  checks, tests and documentation. Review the complete diff together.
- [ ] Migrate and reconcile the scaling studies and
  earlier grid presentations (batches 3 and 4). Include source-to-report comparisons.
- [ ] Regenerate and review the full selected historical reports in the final structure.
- [ ] Review missing coverage and perform only the approved complement requests.
- [ ] Publish approved artifacts, verify a clean checkout, and update indexes and evidence.

### Requirement verification

- **[AGB-012](../../benchmarks/arithmetic/specification/requirements.md#agb-012)**
  In an isolated copy run the public `inspect`, `execute --remaining` and
  `report --with-summary` commands below with external traffic blocked.
  Use the real SDK with local endpoints for GPT, GLM and a fixture plugin
  with different field names. Check the effective model and effort against
  captured requests, covering agent-only values, shared and per-entry overrides,
  a model-dependent variant and GLM’s nested default with a flat override.
  Check that sibling options survive, no synthetic model or effort override
  reaches the SDK, and neither credentials nor raw configuration appear in
  inspection or public evidence. Repeat execution must skip completed work.
- **Grid compatibility.** Before adding fixture answers, compare all 29
  measurement revisions, eligible IDs and missing repeat sets with `0d53485`.
  Keep the archived cohort checks tied to their original inputs and exercise
  the expanded plan, including all Standard selections and GLM high and max,
  against independently expected requests. Compare rebuilt numerical tables
  and pinned selections on the same inputs without SDK, credentials or
  journals. Exercise both grid execution paths,
  merge old and new records, and verify recovery on the original binding.
  Verify the existing score and condition files remain byte-identical in the
  source checkout. Run `python -m unittest discover -s tests` with Node.js.
- **Shared definitions.** Exercise the example through public plan commands.
  Check inherited defaults, nested overrides, whole-list replacement, independent
  sibling settings, stage and merge dispatch, and distinct result directories.
  Add a model or effort by editing only the plan. Verify the extra work, the
  unchanged previous scores and automatic inclusion in the unpinned summary.
  Recheck existing standalone files, plan-owned omissions and pinned reports.
- **Inspection.** Compare default and explicit JSON with the resolved plan.
  Check `--format text` on a structural plan, a custom inspector producing
  free-form text without model fields, and a grid plan with selected IDs,
  column options and agent overrides. Verify agreement with scheduled work,
  no credential disclosure, no provider submissions and no changes to evidence.
- **Original combined API run (`4e3f09f` fixture).** In an isolated checkout, direct both SDK providers to
  loopback fixtures, block external calls and run these commands from its root. Check the actual SDK requests
  against the frozen prompts and selected effort. At the baseline expect 67
  Standard API and 40 Z.ai requests, zero ChatGPT requests and zero additional
  calls on the second pass after successful grading. Compare all 16 individual
  reports, the summary, original observation IDs, routes and pinned views.
  Check inspection and report rebuilding offline without the private journals.

  ```bash
  plan=benchmarks/arithmetic/shuffled-javascript/experiments/historical-cutoff/plans/combined.json
  benchmark-workflow inspect --plan "$plan" --format text
  benchmark-workflow execute --plan "$plan" --remaining
  benchmark-workflow execute --plan "$plan" --remaining
  benchmark-workflow report --plan "$plan" --with-summary
  ```

- **[BWF-024](../../docs/development/specifications/benchmark-workflow/requirements.md#bwf-024)**
  Exercise `execute` with multiple JSON values and a local evaluation whose
  output records the types received. Check empty defaults, unchanged stored
  options and selected evaluations without Crystal Lattice.
- **[AGB-008](../../benchmarks/arithmetic/specification/requirements.md#agb-008)**
  Use the public CLI with a copied grid plan, a multi-agent file and an
  alternate file. Exercise file edits, agent-only and file-only changes, and
  both together. Use the actual Crystal Lattice config and override resolution
  with a local provider boundary. Check the outgoing settings and request
  count. A change of route alone leaves an eligible repeat complete. A changed
  instruction, model, effort, presentation, key, scorer or additional repeat
  must not reuse an incompatible measurement. An independent rerun produces
  a second observation of one repeat. Recover interrupted work under the
  original binding. Verify a controlled rerun in a separate store.
- **[AGB-009](../../benchmarks/arithmetic/specification/requirements.md#agb-009)**
  Merge complementary and overlapping observations, then rebuild standalone
  and summary reports without external configuration or journals. Check the
  selected populations, mixed and unknown routes, effort limitations, costs,
  explicit overlap handling and original observation IDs. Rebuild the pinned
  cutoff, historical and matched views against the recorded selections and
  verify that existing evidence and private files remain protected.

- **BWF-001/002/003/009/016/019 and AGB-001:** exercise the phase 3 checks
  above through normal commands. Compare the existing pilot's frozen prompts,
  measured/assumed outcomes, usage, totals, and offline reports with the saved
  baseline. Report these as distinct from the pending new-workflow evidence.


- **BWF-001/004/008; task frozen-input/publication outcomes:** from a clean
  checkout, regenerate or recover the frozen cohort and keys, reconcile hashes,
  locate credential-free evaluation/runtime configs and pinned run snapshots,
  and rebuild reports. Separate offline report reproduction from new model
  answers. Verify private journals/sessions are absent from published exports.
- **BWF-002/003/008; task stage extensibility:** exercise shared and custom
  stages through standard commands, including configuration outside Git.
  Verify general overrides/resume against the production adapter locally, then
  close hosted delivery with the pilot's real API execution. Record agent,
  requested settings, observed route/effort, outcomes, and usage.
- **BWF-007/009; task independent evaluations and reporting profiles:** add a
  second evaluation to a comparison, preserve original score/config hashes,
  and generate both standalone reports and summary. Rebuild with a copied
  profile and separate output; verify selected fields/charts and unchanged data.
- **BWF-010/011; task grouping/inference:** include skipped instances and
  overlapping group memberships. Demonstrate row/table/panel grouping and
  distinct overall totals. Backfill metrics without moving frozen groups.
  Verify measured/combined denominators, unknown/unscored coverage, actual-only
  token/cost statistics, and approved inference provenance/colors. Check the
  70-point example and repeated-attempt resolution without invented attempts.
- **BWF-005/012 and AGB-004/006; historical cleanup:** reconcile normalized
  exports with original score, prompt/key, usage, cost, and exclusion evidence.
  Retain Task 180's original 230-observation/52-row reconciliation, corrected
  seven-model and xhigh sources, all selected Terra/Sol results, and focused
  follow-ups. Preserve ordered/shuffled conditions and original archived files.
- **BWF-006 and AGB-003/005; arithmetic reports:** inspect default compact/band
  tables, every selected chart's axes/products/denominators and scope, and full
  evidence links. Verify group overlap handling, point/attempt totals,
  correct-only usage and cost coverage, historical/invalidation labels, and
  model-effort totals. Obtain human report review before canonical publication.
- **BWF-013/014/015; plan orchestration:** run selected preset entries, complete
  the remaining entries without rerunning finished work, extend the plan with
  another condition, and rebuild full-plan reports. Merge complementary
  independent executions; deduplicate the same imported observation and retain
  independent overlapping attempts without an implicit outcome rule. Pin plan
  revisions and selected runs in publication evidence.
- **BWF-002, BWF-009, BWF-016, and AGB-001:** execute the two phase-3 examples through the
  regular command path. Check frozen inputs, per-item and per-request evidence,
  and configured report output against the references named there.
- **BWF-017:** follow the developer guide from a new or changed example through a
  rebuilt report. Independently follow the benchmark/experiment instructions
  from a clean checkout to inspect coverage and reproduce a published report.
- **BWF-018:** present an archived-versus-rebuilt comparison for each selected
  study. Verify cohort sizes, review numeric tables and chart data, and document
  any differences and their effect on interpretation before publication.
- Keep implementation, verification, and documentation statuses separate.
  Do not mark the hosted check, historical migration, final layout, or user
  report review complete based solely on pilot tests.

## Implementation Notes

- Drafted the [product specification](../../docs/development/specifications/benchmark-workflow/product-spec.md),
  [technical specification](../../docs/development/specifications/benchmark-workflow/technical-spec.md),
  and [requirements](../../docs/development/specifications/benchmark-workflow/requirements.md).
  The [Task 180 experiment](../../benchmarks/arithmetic/shuffled-cutoff/experiment.md)
  contains actual example bands and the proposed choices for review.
- Drafted the [arithmetic product specification](../../benchmarks/arithmetic/specification/product-spec.md),
  [technical specification](../../benchmarks/arithmetic/specification/technical-spec.md),
  and [requirements](../../benchmarks/arithmetic/specification/requirements.md).
  Moved the benchmark reporting definitions into the product specification
  and retained the historical inputs and preview in the Task 180 experiment.
- Replayed the archived JavaScript trace locally and reconciled all 230
  Task 180 observations and all 52 historical model-band rows. The 228
  scored observations report ChatGPT authentication and the default
  tier. Keep this visible beside the API Flex focused cohort. A local
  figure preview is at `results/task-240-review/listed-and-effective-work.png`.

- The approved pilot uses measured outcomes, gray for unresolved repeat
  points, and per-prompt Spearman correlations. The
  [six-direction workflow](../../benchmarks/arithmetic/six-directions/README.md)
  matched 162 regenerated renderings to archived IDs and recovered 100
  correct attempts out of 243. The Task 180 import verified 77 renderings
  and 230 observations against the saved journal and reconciled 52 band rows.
  The local drafts are `runs/task-240/task-180/report/report.md` and
  `runs/task-240/six-directions/report/report.md`. Each links source tables.
- The outside-Git workflow test exercised the production adapter with a
  simulated runtime and verified resume, scoring, and publication. A direct
  Crystal Lattice echo request returned `interrupted`. Hosted verification
  remains open. These reports use the recorded model attempts.

- Added the seven-model matched [balanced-panel workflow](../../benchmarks/arithmetic/balanced-panel/README.md) and the
  corrected state-efficiency and natural-height follow-ups to the
  [six-direction report workflow](../../benchmarks/arithmetic/six-directions/README.md).
  The balanced panel replay verifies 280 attempts on 40 prompts. The two
  follow-ups each preserve 216 attempts on 18 matched prompts. The reports
  now use model-specific band tables with the compact setting columns,
  circular markers, and prompt-level correct reasoning against effective
  calculations.

- Preserved the workflow/reporting pilot in commit `86db9bc` (`Preserve benchmark
  workflow pilot`) before refining the design. The combined local draft contains
  802 observations on 80 prompts across 14 models and 15 conditions; its matched
  view uses 37 prompts. These are pilot baselines, not evidence that the final
  per-evaluation structure, reporting profiles, or inference policy exists.
- Updated both specifications and requirements for independent evaluations,
  comparison-selected runs, complete frozen groups, configurable report profiles,
  and evidence-preserving migration. The user approved the overall cleanup
  sequence and requested small implementation checkpoints. The revised concrete
  plan remains Draft for review; 2a–2e are dependent deliveries within this task.

- The user approved the five plan workflows (preset conditions, selected entries,
  remaining entries, plan extension, and merging independent executions), asked
  to record the final reproducible-setup/per-model/summary publication goal,
  and authorized a commit followed by implementation. The plan is Approved;
  checkpoint 2a is the first implementation delivery, with review before 2b.

- Checkpoint 2a provides a working three-instance
  [structure pilot](../../benchmarks/arithmetic/shuffled-javascript/experiments/structure-pilot/README.md)
  with independent Astra/Sol presets, one imported Astra run, an execution
  ledger, and an exact-run comparison. `benchmark-workflow inspect` resolves
  references and selected entries, verifies input/score identities, and does
  not schedule requests. The reusable `gridbench.workflow:render_instances`
  stage regenerated all three archived records exactly; Node verified every
  JavaScript answer. The three samples are a structure example, not a decision
  on the final 80/40/37 historical cohorts.
- Structure inspection and generation work on a copied experiment outside Git.
  Changed plan/evaluation hashes, unknown selections, and attempts to overwrite
  an inspected input are rejected. Raw responses and journals were not copied
  into the pilot; source provenance retains checksums. Per-model reports,
  frozen group contracts, runtime execution, and summary report profiles remain
  the later checkpoints. User review of 2a is pending before 2b.

- Checkpoint 2a verification: all 78 unit/integration tests passed, including
  four public-command/generation checks for copied outside-Git experiments,
  selected-entry inspection, frozen-record reproduction, and drift rejection.
  The installed console command and module command both work. Documentation
  links, JSON files, the source runtime checksum, and the scored export boundary
  were checked. No hosted requests were made. User review is the next boundary.

- The user approved the pilot layout and explicit plan membership, then asked
  to continue. Checkpoint 2b extends the pilot to four prompts using a verified
  Task 180 prompt outside the Astra source batch. The three original Astra
  score rows are unchanged. Frozen `groups.json` keeps effective and historical
  listed bands, overlapping illustrative shape directions, presentation, and
  source cohorts. One baseline belongs to both shape views and contributes one
  observation overall. Missing coverage remains explicit: Astra has three
  recorded instances and Sol has no pilot run. The current cohort is a preview
  for the grouping review. Decide the roles of the existing 80/40/37 cohorts
  during historical report review.
- Verified exact frozen group regeneration and the recorded cohort/band joins.
  The regression checks preserve unique instance counts with repeats/retries,
  reject duplicate attempt identities, and reject rewriting the frozen grouping
  after metric classification changes. No hosted calls were made.

- Checkpoint 2c: the user approved overlapping table membership and a small
  Luna/Terra pilot to test the mechanics before historical migration. The
  [live plan](../../benchmarks/arithmetic/shuffled-javascript/experiments/structure-pilot/plans/luna-terra.json)
  uses a fixed four-prompt selection per model and explicit medium effort.
  The selected Luna entry and the remaining Terra entry submitted independent
  runs. Both scored 3/4. The long 4×4 repeat-14 case was solved by Luna only;
  the 2×2 repeat-23 case by Terra only. All eight scored responses recorded
  API authentication and Flex service tier. One Luna capacity error required
  a single operational retry. A subsequent `--remaining` submitted zero jobs.
  Scored exports, resolved configs, selection, and provenance are under
  `runs/task-240/luna-terra-pilot/evaluations/`. The private journals stay
  under `private/`. Luna had $0.0038343 in recorded estimates (4/5 attempts);
  Terra had no cost estimates (0/4). Use the same evidence in 2d–2e and test
  the complete small example before migrating historical runs.

- Checkpoint 2c storage refinement: the experiment config now supplies the default
  disposable run directory and durable results destination. Each evaluation
  appends independent observations to `results/scores.json`; the invocation
  metadata pins its own attempt IDs and input identities. Preserve the Luna,
  Terra and imported Astra pilot scores there and consume them for 2d–2e.
  A fresh run can reuse the same results destination, and offline inspection
  is independent of the run directory. The previous checkpoint's paths describe
  its initial implementation.

- Checkpoint 2c incremental coverage: the four-prompt pilot's 12 saved attempt
  rows now drive both planning and result discovery. Verified all historical
  outcomes against their raw journals before removing the pilot's redundant
  invocation sidecars. Keep stable observation IDs and one configuration/scorer
  record per revision. The user approved extending model, repeat, and point
  coverage independently, filtering report points without deleting observations,
  and explicit observation replacement. `--remaining` computes open measurement
  slots; comparisons can select points and invocations without rewriting scores.
  The simulated four-prompt scenario verifies 16 extra calls for two models at
  two additional repeats, four to add a model at one repeat, and nine for a new
  prompt with three models and three repeats. Report rendering remains 2d–2e.

- Checkpoint `3228364` (`Support incremental benchmark measurements`) preserves
  the working pilot before the cross-family specification update. Approved next
  scope includes independently selectable sources/presentations, configured
  stages on the plan path, batched scoring and report composition. Phase 3 and
  the historical candidate inventory above define the examples and migration
  evidence. Their implementation, authoring documentation, report review and
  bulk migration remain pending.

- Checkpoint 2d follows specification commit `4aa72f5`. Each evaluation owns a
  replaceable `results/report/` directory alongside its durable scores and
  condition records. The public plan command dispatches the selected standalone
  report profile. Review the [default and alternate profiles](../../benchmarks/arithmetic/shuffled-javascript/experiments/structure-pilot/reports/),
  [Luna report](../../benchmarks/arithmetic/shuffled-javascript/experiments/structure-pilot/evaluations/gpt-6-luna-medium/results/report/report.md)
  and [Terra report](../../benchmarks/arithmetic/shuffled-javascript/experiments/structure-pilot/evaluations/gpt-6.1-terra-medium/results/report/report.md).
  The alternate Luna preview is `runs/task-240/2d-accuracy/gpt-6-luna-medium-flex/report.md`.
  The analysis stage reproduced the frozen grouping metric checksum. Real saved
  scores drive the tables and charts; no new model measurements were needed.
  Tests cover copied profiles and custom report code, overlapping group counts,
  unscored attempts, missing cost, zero reasoning, superseded scores, explicit
  invocation selection and failed rebuilds. Standalone review and 2e remain open.

- Checkpoint 2e follows `9ac3f92` (`Add configurable standalone model reports`).
  The [comparison selection](../../benchmarks/arithmetic/shuffled-javascript/experiments/structure-pilot/comparisons/luna-terra/comparison.json)
  and [summary profile](../../benchmarks/arithmetic/shuffled-javascript/experiments/structure-pilot/reports/summary.json)
  rebuild the [two-model summary](../../benchmarks/arithmetic/shuffled-javascript/experiments/structure-pilot/comparisons/luna-terra/report/report.md)
  from saved evidence. Both achieved 3/4, with opposite results in the 80–127
  and 128–199 effective-work bands. A separate local comparison at
  `runs/task-240/2e-archive-extension/report/report.md` added the three archived
  Astra answers and preserved both prior totals. Astra resolved 2 passes and
  1 fail; its remaining prompt is unknown. All reports use measured outcomes.
  The CLI tests cover copied profiles, distinct raw/point counts, shared result
  destinations, incremental addition, explicit pooling of independent answers,
  supersession, selective cohorts and usage coverage. No new requests were made.
  Inference policy and human review remain open.

- The user clarified that skip decisions are manual per evaluation/instance.
  The [demonstration plan](../../benchmarks/arithmetic/shuffled-javascript/experiments/structure-pilot/plans/manual-skips.json)
  skips the 4×4 short and long instances for Sol, assigning a pass and a fail.
  The [comparison](../../benchmarks/arithmetic/shuffled-javascript/experiments/structure-pilot/comparisons/manual-skips/report/report.md)
  shows 1/4 combined, zero measured Sol attempts, and two pending prompts.
  Tests exercise scheduling with two repeats, remaining, independent reruns,
  re-enabling one instance, input validation, evidence precedence, measured-only
  presentation and the 20/70 versus 10/50 example. The inference-rule decision
  recorded earlier is superseded by explicit instance selection.

- The user approved moving interpretation of per-model skip options into the
  existing `run` stage. `plans/manual-skips.json` selects the local
  `stages/evaluate.py:evaluate` handler. Its options match one `easy` label
  and one explicit instance ID. Classifications persist under Sol's
  `results/point-results/` at a revision addressing the plan, samples,
  condition, evaluation and handler. The summary links the saved evaluator
  data. The frozen metadata update reproduced all prompt bytes, keys, metrics
  and group memberships. A second test handler accepts different options; a
  report rebuild works with the run handler disabled. Preparing the real demo
  required zero hosted calls.

- Phase 3 generation checkpoint: ordered generation and independent reports are
  available on the installed CLI. The [paired-grid example](../../benchmarks/arithmetic/experiments/paired-grid/README.md)
  reproduces one structured grid and its answer key. Command-level tests outside
  Git cover stage order, empty generation, failure propagation, optional reports,
  nested outputs and separate previews. The complete suite passed (105 tests),
  including existing frozen-prompt evaluation and report coverage.
- The version 1 plan and experiment headers remain. An ordered `stages` list
  in the generation file selects the new preparation format. During this
  checkpoint handlers update their own directories in place; no general
  deletion or stale-report detection was introduced. Next are ordered evaluation
  execution, the handler's completion/resume contract, and the two presentation
  and batched-recall examples. The prepared grid's report contains workload
  evidence only.

- Checkpoint 3b dispatches ordered evaluation stages through `execute --plan`
  and resolves selected paths in `inspect`. The order and scoped directory
  conventions apply without requiring an agent, job list, or score record.
  The four focused CLI tests exercise both saved presentations, third-party
  stage options, zero-stage pass-through, shared and overridden paths, and
  failure behavior. The grid renderer reads the frozen program directly.
- 3b verification: 109 tests passed. The table’s displayed addresses mapped
  to the prepared program, and the independent table evaluator and Node.js
  both returned `0,1,4,0`. Both prompts matched the reference renderings
  byte-for-byte, including the earlier JavaScript pilot prompt. The documented
  CLI commands reproduced all paired artifacts from a temporary copy. The two
  frozen-prompt model reports, their comparison and the manual-skip comparison
  rebuilt with identical Markdown. Ruff and whitespace checks passed. No
  hosted calls were made. Scoring and model execution remain outside 3b.

- Checkpoint 3c executed one new GPT-6 Luna request per presentation using
  `api-flex-reason` with requested medium effort. Both exact prompt hashes and
  the plaintext submitted requests matched the 3b renderings. Both answered
  `0,1,4,0` correctly. Both routes recorded API/Flex. Observed effort was
  unavailable. The table recorded 365 input, 467 output and 451 reasoning tokens
  with an estimated $0.000135. JavaScript recorded 372 input, 287 output and
  274 reasoning tokens with an estimated $0.00009035. These are demonstration
  trials, insufficient to compare presentation performance. The private
  journals are ignored. A temporary copy without `runs/` reused the complete
  results with zero runtime connections and unchanged artifact hashes.
- `--through` is inclusive and checked for all selected evaluations before any
  stage runs. A handler receives `ctx.remaining` and owns its unit of recovery.
  The [offline example](../../examples/ordered-pair/README.md) records real local
  byte counts for a deterministic prefix cache. An interrupted attempt retains
  the first call and starts both calls again on recovery. This is separate from
  the shared prompt facility, which reuses a complete submitted response if
  interrupted before score export.
- Final 3c verification: 118 tests passed. The CLI reproduced preparation,
  both prompts and the workload table, then made zero submissions in a copy
  with the completed exports and no private journals. Both local ordered-pair
  calls were retained once across two remaining-work invocations. The two
  model reports, measured comparison and manual-skip comparison rebuilt as
  identical Markdown. Both condition references match the configured Crystal
  files byte-for-byte. Raw responses and private journals remain ignored.
  The 3d evaluation and comparison report checkpoint waits for review.

- Checkpoint 3d adds independent named evaluation and comparison reports.
  The plan selects a default comparison. `--comparison` can select an alternate
  definition and `--output` mirrors the default tree beneath a separate root.
  Reports can read a different input tree with `--results-dir`. Only the
  configured handlers interpret artifacts. The comparison can be the first
  report built, even with no run workspace or standalone reports.
- The [paired-grid summary](../../benchmarks/arithmetic/experiments/paired-grid/comparisons/table-and-javascript/reports/summary/report.md)
  reuses both Luna records. It shows 2/2 scored requests and 2/2 covered repeats,
  with $0.00022535 in estimated cost across two requests. The two presentations
  have peak spans of 7 and 26 displayed lines. This is one puzzle with two
  presentations, so the example uses tables and detailed JSON. No new hosted
  request or change to scored evidence was needed.
- Final 3d verification: 123 tests passed. The installed CLI reproduced all
  three named reports byte-for-byte in an outside-Git copy with no journals or
  prior reports. A copied comparison rendered only accuracy in a separate
  destination while retaining the complete statistics. Tests covered absent
  evaluations, failed attempts, repeated measurements, selector errors,
  evidence mismatches, and custom handlers with arbitrary output layouts.
  The four original model and comparison Markdown reports rebuilt identically.
  Remaining-work execution reused both measured trials without opening a runtime.
  Ruff, whitespace, report links, specification examples and all 30 requirement
  anchors passed validation. The next review covers these reports before 3e.

- Checkpoint 3e uses batch 2 of `results/popqa-mixed/medium`, with ten paper
  questions and all three repeats for GPT-6 Luna and GPT-5.6 Terra. Each
  selected request matched the 1,628-byte prompt exactly. Replay matched all
  60 archived item grades and statuses, with one reviewed alias changing the
  Terra repeat-1 grade for Q38. The [summary](../../benchmarks/recall/experiments/batched-recall/comparisons/luna-terra/reports/summary/report.md)
  shows 13/30 and 15/30 respectively. Six calls account for 2,394 input,
  9,381 output and 8,887 reasoning tokens and $0.0768022 in API-equivalent
  estimates. The source configuration requests medium effort. The route was
  ChatGPT/default and observed effort was unavailable.
- The full source study was rescored in a temporary directory after extracting
  the alias helper. Its 540 item rows, CSV, summary and scoring metadata were
  byte-identical. Both selected models’ usage matched the request journal and
  the original all-batch cost and usage controls. Source files are unchanged.
  The private journal is required only for replay. A clean checkout can
  regenerate the selected batch and build all reports from public exports.
- Final 3e verification: 128 tests passed, including independent local reply
  fixtures for alias handling, malformed or changed records, accounting and
  duplicate selection. A separate copy outside Git with site packages disabled,
  no private archive, no provider credentials and no Crystal Lattice SDK
  reproduced the batch, prompt, both model reports, comparison and preview data.
  The full replay into a separate destination matched both saved score exports.
  Checked 443 local links, 30 requirement anchors, public export fields, Ruff
  and whitespace. No new hosted calls. Checkpoint 3f awaits example review.

### Checkpoint 3f compatibility review

The [run guide](../../docs/benchmark-workflow.md) and [contributor walkthrough](../../docs/development/creating-benchmarks.md)
were exercised from a clean export of `20db6c1` with the checkpoint changes,
a fresh virtual environment, no private workspace, and no Crystal Lattice SDK.
The new benchmark tutorial uses its own Python file and JSON in a directory
outside Git. Its regression test checks selection, grading, comparison order,
rejection of stale evidence and the changed grades after a key edit.

**Current examples.** The paired-grid and recall model and comparison reports
rebuilt byte-for-byte, as did their input preparations. The two-call example
retained one completed pair across repeated `--remaining` calls and preserved
it when the target grew to two. The four-prompt pilot regenerated its manifest
and frozen groups exactly. Rebuilding the two standalone reports, selected
comparison and explicit skip example preserved all four Markdown files, 23
CSV files, 15 charts and saved measurement files. A profile label change kept
the table data identical. Removing the shared baseline from one shape group
changed that group's count from two to one and kept the overall count at four.
Changing a rendering or selecting another recall batch rejected stale evidence.
The frozen-plan inspector reported four open repeats for an added Sol entry
and eight per existing model when their targets rose from one to three.

**Source-to-draft checks.** Historical adapters ran in isolated workspaces.
These checks compare archived sources and existing reporting pilots. They do
not certify a future per-evaluation migration or the final publication.

| Control | Reconciled evidence | Interpretation to retain |
| --- | --- | --- |
| [Shuffled cutoff](../../benchmarks/arithmetic/shuffled-cutoff/experiment.md) | 77 prompts, all 230 journal identities, 94 correct, 134 incorrect, two unscored. All 52 original listed-work band rows and 230 listed-work versus peak-live coordinates matched. | The effective bands regroup the same answers. For GPT-5.6 Luna, 108–141 is 4/6 by listed work and 0/6 by effective work. Recorded ChatGPT/default for 228 successful submissions, two unknown routes. |
| [Six directions](../../benchmarks/arithmetic/six-directions/README.md) | 100/243 correct, 81 prompts, 27 distinct settings and 32 direction memberships. All 32 archived settings matched on point and attempt counts, work, depth, cache, reasoning and cost. State-efficiency and natural-height follow-ups each retained 216 attempts on 18 prompts. | Three repeats per focused prompt and a two-vote majority. The mixed control has one trial. API Flex and ChatGPT/default are distinct routes. Preserve the exploratory pooled and per-direction correlations separately from newer per-panel statistics. |
| [Balanced panel](../../benchmarks/arithmetic/balanced-panel/README.md) | Seven models, 280 observations on 40 prompts. All 56 original nonempty model-band cells matched correct/scored and displayed mean reasoning. The Sol archive retained 292 observations on 73 prompts. | Keep the three supplemental prompts identifiable. Preserve the corrected explicit-effort API runs and distinguish requested but unverified historical effort. |
| Combined pilot | Three independent low-level scored workspaces combined to 802 observations on 80 prompts, 14 models and 15 conditions. Reimport of all three was byte-identical. All 15 matched coverage totals and 135 model-band rows agreed with the earlier balanced comparison aside from labels. | The 37-prompt intersection belongs to the combined report. Series with full coverage provide 407 rows per structural chart and 284 eligible correct-reasoning rows. The five matched chart data series and axes agree after label mapping. |
| [Batched recall](../../benchmarks/recall/experiments/batched-recall/README.md) | The second batch accounts for 13/30 and 15/30. The respective first batches supply 4/30 and 2/30, recovering the original 17/60 for each model in the medium matrix. PopQA-only totals are 1/24 and 2/24. | The ten-question example is a subset. Its six calls cannot stand in for all effort, paper-depth or PopQA-only views. The original source reports use different populations. |

Across the cutoff, focused comparisons and follow-ups, seven-model panel and
combined report, all 92 regenerated chart source files and images matched the
corresponding local draft artifacts. Metadata now explicitly records the
previously implicit linear y scale on 89 charts. Score rows gained a missing
start-time field where none was archived. Cutoff invocation paths resolved to
the same sources after accounting for the temporary workspace location.

**Open migration differences.** The standalone balanced report no longer
appends the shared section. The combined report owns that section and its
charts, but omits the prior `matched/prompt-coverage.csv`. Joining model,
effort and prompt hash against `source-observations.csv` reproduced all 555
cells, including all 513 recorded source score and sample IDs. There were
327 correct, 185 incorrect, one unscored and 42 missing. Preserve this detail
in the migrated comparison and retain the original condition labels and
analysis limitations. The existing snapshot importer accepts low-level scored
workspaces. General merging of two plan result stores still needs an interface
and compatibility checks under BWF-015. No archive files were moved or retired.

**Finding during review.** Building a standalone Sol report with no attempts
failed when a logarithmic chart had no eligible coordinates. The focused
regression reproduced the failure. Empty scatter panels now retain their title
and state that no measurements are eligible, with no synthetic points or
outcomes. The structure chart retains all four unmeasured prompts.

**Final verification.** The full suite passed with 130 tests, including the
executable documentation walkthrough and the empty-chart regression. The
standalone Sol preview was checked visually. The clean-install offline commands
preserved the published pilot files. Ruff, whitespace, 733 local documentation
links and all 30 specification requirement anchors passed. No new hosted calls
were made. Human review of these differences and the source inventory remains
open before bulk migration.

### Checkpoint 3g independent results

`merge --plan PLAN --from-results A --from-results B --results-dir DEST`
combines completed evidence without running producers. The frozen-prompt
adapter reuses plan and condition resolution, checks saved classifications
without running an evaluator, and preserves distinct invocation and attempt
IDs. Ordered configurations can select an optional `merge.use` and `options`.
Grid and recall each own their evidence checks. Reimport of identical records
is a no-op. Independent overlaps are retained until report selection.
Standalone frozen reports now require explicit `--run` selection when the
same repeat is scored by more than one active invocation.

The full suite passed with 141 tests. Eleven merge tests exercise independent
executions with a substituted hosted runtime, complementary coverage, identical
reimports, conflicts, rollback on a simulated write failure, a custom artifact
handler, overlapping attempts, replacements and saved classifications. A clean
installation without the Crystal Lattice SDK ran all documented merge examples.
Repeated merges wrote zero files. The grid and recall summaries reproduced their
saved statistics exactly. The frozen pilot retained all nine attempts including
its retry. Its 14 chart images and 20 CSVs matched the working tree
byte-for-byte. The Git archive copy had different CSV line endings. Remaining-work commands completed without
provider connections. No private run storage is required for these merges.

The [proposed migration inventory](#proposed-source-to-destination-inventory-for-review)
records the source discrepancy and the separate strict-recall identity issue.
The inventory is for review. No historical evidence was moved, retired or
published. No hosted calls were made.

### Checkpoint 4a shuffled cutoff

The approved treatment keeps valid current evidence in the main comparison,
earlier experimental designs in separate views, superseded or incorrectly
configured runs in the archive with their replacement identified, and rejected
designs as excluded methodology evidence. The 32 ordered Luna rows belong to
the earlier paired study. Preserve them in the archive and keep them outside
this shuffled cohort. Record the observed route and the requested effort
separately. The 20 run manifests identify a shared ChatGPT configuration
with medium requested by override. Provider-confirmed effort is unavailable.

The [standalone study](../../benchmarks/arithmetic/shuffled-javascript/experiments/historical-cutoff/README.md)
contains the frozen recipe, groups, four model configurations and reports, and
[historical comparison](../../benchmarks/arithmetic/shuffled-javascript/experiments/historical-cutoff/comparisons/cutoff/report/report.md).
The [execution record](../../benchmarks/arithmetic/shuffled-javascript/experiments/historical-cutoff/executions/historical.json)
identifies all 20 sources, scheduled measurements and original file checksums.
All 349 files in `.migration/archive/task-180/` match their original bytes.
The ignored `runs/imported/<evaluation>/<invocation>/requests.jsonl` files
contain the 230 selected raw records byte-for-byte. The archived mixed study
retains the additional 32 ordered controls. No original files were removed.

Reimport regraded the private requests and reconciled timestamps, route, usage,
keys, scores, both cancellations and the full original listed-band CSV. All 77
prompts, keys and metric records regenerated, with independent Node verification.
The 108 band rows, eight transition rows, 312 correlation rows and all 15 plot
datasets agree with the prior offline replay. The two unscored points are gray
and labeled unresolved. No outcome is assigned to the 78 unscheduled pairs.
The [CLI tests](../../tests/test_historical_cutoff.py) use a substituted runtime
to verify all 230 model and prompt pairs on a fresh schedule and exactly two
requests on resume. The pinned comparison still selects the original scores
after retries. A separate current comparison accepts fresh measurements.

An isolated installation without Git, credentials, the SDK, private evidence or
legacy sources rebuilt all 106 generated report files byte-for-byte. The preview
also reproduced 39 PNGs, 51 CSVs and six JSON data files. Human review of this
checkpoint precedes mixed factual recall and then strict paper-depth recall.
No external publication, new hosted calls or retirement of working copies.

Verification passed for all 148 tests, including seven cutoff checks. Ruff lint
and format checks, local report links, input checksums and private-file exclusion
passed. The review and publication requirements remain open.

### Combined and explicit-medium plans

The approved combined plan selects the same 40 balanced puzzles for 14 model
IDs and 15 historical conditions. GPT-6.2 Sol has separate medium and xhigh
conditions. A second plan uses one explicit-medium API condition per model.
Keep both independent of the historical stopping decisions. Preserve prior
selections, including the 37 shared prompts and original seven-model panel,
while supporting new invocations in the same evidence stores. Approval covers
implementation, migration and offline checks. The missing-coverage decision
still precedes any actual model calls.

The extended arithmetic plans use a frozen `sample_group`. The original control
keeps its 77-prompt manifest, scores, schedule and comparison. The 80-prompt
revision supplies the balanced 40, Sol 73, shared 37 and all 80 selections.
The [combined plan](../../benchmarks/arithmetic/shuffled-javascript/experiments/historical-cutoff/plans/combined.json)
reuses 533 scored requests, including misses, leaving 66 missing requests and
one cancelled Terra measurement. The API-only plan in `6d38a90`
reuses 280 explicit-medium answers. The seven further model conditions need
280 submissions. The unmeasured GPT-5.6 API entries default to Standard.
Availability on a contributor's account remains unknown. Review live scope
and costs separately. No inferred outcomes are assigned.

### Mixed factual recall and strict paper-depth recall

The [mixed comparison](../../benchmarks/recall/experiments/mixed-efforts/comparisons/efforts/reports/summary/report.md)
reproduces all 2,160 grades in 216 completed requests, plus two cancelled
attempts. Both the full and PopQA-only matrices reconcile. The [strict comparison](../../benchmarks/recall/experiments/paper-depth-strict/comparisons/efforts/reports/summary/report.md)
reproduces all 2,160 grades from as many completed isolated requests, plus
one failed attempt. The original source and prompt identify all 540 low-effort
calls despite only 510 distinct source-local keys. Confirmation coverage was
checked against the selection metadata. Only two questions have depth labels.
The medium and high strict scores require their own alias review. Applying
only the xhigh list would change two medium and seven high grades. The full
archived matrices and raw journals are kept locally, with source checksums,
per-evaluation export checksums and private copies of the selected requests.

### Arithmetic extension reconciliation

The [historical view](../../benchmarks/arithmetic/shuffled-javascript/experiments/historical-cutoff/comparisons/historical/report/report.md)
contains all 802 selected observations. The [matched coverage](../../benchmarks/arithmetic/shuffled-javascript/experiments/historical-cutoff/comparisons/matched/report/prompt-coverage.csv)
includes 555 cells, 513 recorded requests, one unresolved cancellation and 42
gaps. Per-view checks matched all 135 original band and total rows and all
five shared chart datasets. The shared charts reproduce 407 structural points
and 284 successful answers with usage. The extension adds 572 verified raw
records and excludes 95 ordered observations. Earlier requested-effort,
incorrectly configured, pre-retry and superseded sources remain distinct.

### Verification of the migrated selections

All 159 tests passed, including simulated fresh and incremental executions of
both balanced plans, historical selection isolation, and recall retry recovery.
An isolated installation without the SDK, Git metadata or historical input
trees reproduced all 1,002 checked report and evidence files byte-for-byte.
The local link check covered 3,464 references and 30 requirement anchors.
All 746 archived file checksums and all 3,181 selected private request records
were verified. No hosted submissions, external publication or removal of
original evidence took place. Human review, any additional coverage and the
remaining scaling and earlier presentation studies stay open.

### Ordered grid migration

The user approved the simplification after reviewing the compatibility costs.
`6d38a90` is the reference for the migration. Earlier notes about API-only
coverage and route-specific IDs describe that checkpoint.

The shared CLI passes JSON parameters to ordered stages. Both shuffled studies
use the grid panel stage and the paired demonstration uses the same measurement
revision. The combined and medium plans share stores. A replay of the original
private archives reproduced every one of the 802 score records and both pinned
selection files. Offline execution now finds 64 open medium measurements and 67
open combined measurements. All 168 tests passed at this checkpoint, including
cross-agent reruns, interrupted export, merging, overlap and original source
checks. A local Crystal Lattice provider verified the actual tool restrictions,
model and effort overrides. No hosted submissions were made.

The [medium report](../../benchmarks/arithmetic/shuffled-javascript/experiments/historical-cutoff/comparisons/medium/report/report.md)
uses 313 correct answers out of 496 scored repeats. The combined plan retains
338 correct out of 533. The new [multi-agent config](../../benchmarks/arithmetic/shuffled-javascript/experiments/historical-cutoff/crystal.json)
loaded all three agents in the SDK. No live model or tier availability check
was made. New agent selections have no implied restrictions on prior scores.
The archived effort values remain requests, with effective effort unavailable.

The baseline comparison covered 816 observations across the three grid studies
and 25,651 rows of retained comparison and chart CSVs. Observation identity,
original grades and numerical results matched. An isolated install without
Git history, private inputs, credentials or Crystal Lattice reproduced the
three prepared cohorts and reports with all 948 checked files unchanged.
The source check verified 1,307 report input hashes. The CLI examples and
handler contracts are in the [workflow guide](../../docs/benchmark-workflow.md#pass-evaluation-parameters)
and [authoring guide](../../docs/development/creating-benchmarks.md#accept-per-invocation-values).
Review the new comparison and the existing recall studies before batch 3.

### Shared evaluation definitions and inspection

The shared resolver composes per-entry settings before validating stages.
`tests/test_shared_evaluations.py` exercises two entries referencing one file
and a standalone third entry. The CLI resolved inline paths from the definition,
replaced stage arrays, preserved nested defaults and exercised distinct actual
stage, report and merge outputs. Standalone ID checks still apply.

Structural and custom inspection checks passed through the CLI, including
byte-for-byte text output, legacy JSON signatures, protected files and a
non-tabular inspector. Grid inspection retained the same 16 measurement
revisions, selected attempts and 107 open repeats as `4e3f09f`.

A temporary experiment copy pointed the real SDK's two provider plugins to
loopback HTTP fixtures with dummy credentials, external connections blocked
and accelerated pacing. The first combined `execute --remaining` sent 67
Standard API requests and 40 Z.ai requests. All prompts and requested efforts
matched the expected open repeats. A second execution submitted zero. Removing
that copy's journals still allowed all 16 reports and the summary to rebuild.
These synthetic answers test dispatch and recovery and stay outside the study.

The combined panel uses [two shared definitions](../../benchmarks/arithmetic/shuffled-javascript/experiments/historical-cutoff/plans/combined.json).
At this earlier checkpoint GPT entries defaulted to Standard API with
concurrency 10 and a 900-second timeout. The [later baseline](#condition-resolution-baseline)
uses Flex with per-entry Standard selections. GLM uses Z.ai with concurrency 3. Other plans preserve their original routes and
standalone definitions. Only the now-unreferenced GLM definition was replaced.
The [standalone instructions](../../benchmarks/arithmetic/shuffled-javascript/experiments/historical-cutoff/README.md#add-a-model-or-effort)
cover adding a model or effort in the plan alone.

An isolated offline rebuild checked 164 files for the 16 evaluations and
combined summary, plus 80 files for the cutoff, historical and matched views.
Against `4e3f09f`, only the combined definition links and input digests changed.
All recorded answers, prior routes, numerical data and charts were preserved.
No live provider access, later migration or publication was part of this checkpoint.

The full offline suite passed 177 tests. Ruff and Pyright passed on the nine
changed Python files. In an isolated copy the README’s one-entry example added
40 open repeats and a seventeenth report without editing a definition or
comparison. The author guide’s custom inspector returned its own free-form
text. Review of the new panel and existing studies remains with the user.

### Grid condition resolution and comparison baselines

Implementation started from `7012904`, which expands the 29-entry plan to
34 evaluations with all 1,360 repeats covered. The panel and paired-grid
handlers now read two public strings from effective settings through
`condition_paths`. Grid submission forwards the requested overrides plus
tool restrictions. Standalone workflow runs preserve their conventional
model and effort overrides. Neither the system messages nor the ordered
dispatcher's configuration contract changed.

The first report checks exposed a pin on literal evaluation-file bytes in
both historical comparison formats. The report now checks the exact converted
definition against the original digest by restoring the literal condition
in memory. A test changes an unrelated setting and confirms rejection.
Archived inputs, scores, condition catalogs and selections remain intact.

- A temporary loopback HTTP fixture exercised the public inspect, execute and
  report commands with the installed SDK, real Responses and Z.ai-compatible
  plugins, a custom provider and external network access blocked. One frozen
  prompt across six entries verified GPT medium and xhigh, GLM high and max
  with sibling thinking options, and custom `deployment` and `inference.level`
  defaults and variant. A second `--remaining` made no calls. All six reports
  and the summary rebuilt. No hosted submissions were made.
- Offline checks in isolated exports without the SDK or journals compared all
  six cutoff plans before and after conversion. Measurement revisions, eligible
  IDs, coverage and open repeats matched `0d53485` (481 open) and `7012904`
  (zero open). The combined, historical, matched and cutoff views reproduced
  355 and 390 identical data and chart files respectively. All 78 arithmetic
  score and condition files matched the checkout baseline byte for byte.
- Refreshed 39 generated `report-inputs.json` files for the combined study and
  structure pilot. Only source and implementation fingerprints changed. Other
  report snapshots already predated newer measurements or agent settings.
  They remain as recorded. Use a separate output directory to rebuild those
  views against current evidence.
- The 17-entry historical test fixture now selects its own membership. The
  expanded plan checks cover all nine Standard entries and both GLM efforts.
  `python -m unittest discover -s tests -q` passed 187 tests with Node.js.
  Ruff and Pyright passed for 19 Python files. The README example added a
  new model with 40 open repeats in a temporary SDK-free study copy.

The larger historical migration, hosted work and publication are still
separate review items.


## Completion Notes

### Original-benchmark answer-format correction and wording pilot

This entry completes the answer-format correction authorized in the current
conversation. It does not complete the broader historical migration or final
publication work above. The defect was present in the original benchmark:
invalid syntax and wrong arity were encoded as incorrect answers. The user
confirmed that they must be unscored and explicitly identifiable. No numeric
substring is extracted or credited from an invalid reply.

The exact-tuple grader now returns `correct: null` and `invalid_format` for
invalid syntax, incomplete or excessive integer lists, empty responses and
textual inability statements. Numeric tuples with the expected arity remain
correct or incorrect according to the answer key. Current reports distinguish
invalid formats and valid coverage; invalid replies are unresolved in plots,
not measured failures. Usage and cost retain actual requests. The refreshed
40- and 50-prompt comparisons expose 50 invalid-format attempts and 1,430
valid grades in their existing evidence, with the wider panel’s assumptions
and held points separate.

The grid-owned measurement descriptor separates instruction text and grader
implementation bytes from the stable puzzle/model/effort/scoring contract.
Condition revisions and actual request hashes still identify collection
conditions. Existing catalogs were upgraded only after verifying their old
measurement fingerprint. Original raw score encodings and checksums remain
intact; their status policy supplies the corrected interpretation. Originals
of the modified catalogs are retained locally under
`.migration/format-correction/before/`. Compatible point-result snapshots
retain their classifications under the new measurement descriptor. Replacement,
merge and offline consumers use the same equivalence. A substantive scoring
rule change remains expressible through an explicit scoring revision.

The separate experiment at
`benchmarks/arithmetic/shuffled-javascript/experiments/answer-format-pilot/`
contains the frozen selection, three wordings, two plans, six evaluations,
scored exports, role tables, findings and standalone run instructions. It uses
existing generation/evaluation/report handlers and the existing `run.use`
mechanism; there is no provider-specific translation or new mandatory workflow
extension. All 96 actual API requests succeeded at explicit medium effort.
Three replies were invalid format and are unscored. Actual sent messages remain
private in `runs/`; scored exports contain their fingerprints. No historical
model-panel calls were made for this correction.

| Model | Wording | Correct / valid | Invalid format / requested |
| --- | --- | ---: | ---: |
| GPT-6 Luna | Original request | 6/16 | 0/16 |
| GPT-6 Luna | Count-specific system format | 6/16 | 0/16 |
| GPT-6 Luna | System format plus best numeric answer | 5/16 | 0/16 |
| GPT-6.1 Terra | Original request | 10/14 | 2/16 |
| GPT-6.1 Terra | Count-specific system format | 13/15 | 1/16 |
| GPT-6.1 Terra | System format plus best numeric answer | 12/16 | 0/16 |

Both models solved all four easy control trials in every arm. On the clearly
hard cases, Terra’s best-answer wording returned four valid wrong answers.
System-format wording produced one correct, two wrong and one invalid reply;
the baseline produced two wrong and two invalid replies. Luna returned valid
wrong answers on all hard trials. These results distinguish compliance from
solving. They do not establish superiority or equivalence on this small sample.
The current baseline also differs from some historical ChatGPT collection,
which lacked confirmation of effective effort. No candidate was automatically
adopted in the historical study.

Verification: `python -m unittest discover -s tests` passed all 203 tests with
Node.js and the installed SDK. The focused format tests cover strict arity,
no answer extraction, historical status interpretation, the unchanged program
under wording variants, exact request fingerprints, and zero new calls when
wording changes after valid coverage. Regression fixtures now return valid
wrong tuples when they intend a graded failure. Historical CSV checks reconstruct
the original encoding while current report checks verify the correction. All
116 pilot report-input entries and 1,214 entries in the refreshed main report
manifests matched their recorded hashes. The 96-request journal count and the
reported outcomes were checked independently of the report tables.

The living arithmetic product, technical and requirements files now specify
this behavior, including AGB-013 and the expanded reuse contract in AGB-008.
Developer instructions cover request wording and legacy interpretation. The
experiment README and findings explain reproduction and the pilot’s limits.
Selecting a production wording and any broader model validation remain a later
review decision.


## Post-completion follow-up

### Full message configuration and permanent default

The user approved replacing the pilot’s named wording selector with full
message text in configuration. `gridbench.panel:evaluate` now accepts optional
`system_message` and `user_message` stage options. The grid handler substitutes
`expected_count`, `program` and `prompt`; omitted messages keep the selected
agent’s system message and canonical user prompt. Unsupported placeholders
and options are rejected during resolution.

The shared GPT, GLM and Claude definitions in the historical-cutoff experiment
now explicitly contain the approved count-specific system message and the
question/program user message. Ordinary `execute --remaining` on the original
combined plan uses them. All 37 measurement identities and destinations remain
unchanged, with the same 50 open invalid-format repeats at this checkpoint.
The archived per-evaluation definitions keep their historical instructions.

Request construction composes with the existing custom run handler. The grid
passes a private builder through the scored execution facility; no wording
registry, provider translation or new mandatory workflow stage is introduced.
The journal retains canonical input identity, private request-inputs records
rendered messages and overrides, and score rows retain their hashes. Template
content and implementation fingerprints bind pending work. Existing graded
replies are exported under their original conditions before a changed template
is used for unfinished work.

The pilot’s two plans now contain complete messages in each evaluation stage.
The arm names remain descriptive labels. The duplicated pilot submission loop
and named selector were removed. All 96 recorded prompt/system hash pairs
match the explicit template configurations, so this refactor requires no new
pilot calls or reinterpretation of its outcomes.

Focused verification exercised the unmodified combined plan with disposable
copies of the current stores and a local stand-in at the runtime boundary:
exactly 50 prepared requests, correct output count in every system message,
zero additional calls on the second `--remaining`, and original grades left
unchanged. Separate regression tests cover custom band skips, optional message
defaults, unsupported fields, interrupted template changes and provenance.
No hosted requests were submitted for this follow-up. The living specifications,
AGB-014, contributor guide and experiment instructions describe the configured
message contract.


Verification for the full-message follow-up: all 207 tests passed with
`python -m unittest discover -s tests`. Ruff passed on the affected modules and
tests. The 40-/50-prompt comparisons and both pilot comparisons were refreshed,
and all 1,318 report-source checksum entries matched. The inspection baseline
confirmed identical measurement keys, result destinations and remaining slots
for all 37 evaluations. Full explicit pilot configurations reproduced all 96
saved user/system request hash pairs. No hosted submissions were made.


### Comparison display and best-answer default

The user retained the original scored/planned and correct/scored columns and
requested removal of the confusing cost-count suffix and invalid-format
column from the main comparison tables. The combined, extended and ten-band
summary profiles omit the diagnostic column and set `cost_coverage` to false.
The report handlers keep all diagnostic data in their CSV exports; detailed
model reports still expose the history. Available-cost totals remain estimates,
and the summary note identifies missing estimates rather than implying zero.
No correctness denominator or underlying observation was changed.

The full system text in the shared GPT, GLM and Claude definitions now also
includes “If uncertain, still provide your best numeric answer in that format.”
All three definitions exactly match the complete instructions of the pilot’s
zero-invalid best-answer arm. This is a literal configuration change, not a
named mode or invocation parameter. The pilot’s recorded configurations and
observations remain unchanged. No model requests were submitted for this edit.

The 40- and 50-prompt comparisons were regenerated. Terra’s main row remains
37/40 valid coverage, 25/37 correct, 1.24 reasoning tokens per normative action
and $0.3253 estimated cost; the coverage suffix and invalid-format column are
absent. The detailed CSV still retains the cumulative invalid count and the
cost coverage. All 209 tests passed, including display and default-instruction
regressions. Ruff and whitespace checks passed, and the refreshed main report
source checksums matched.


### Commit grouping and publication snapshot

The reviewed work was divided into six commits: interrupted-run recovery;
outcome and coverage accounting; configured messages with the 96-request pilot;
latest baseline retry measurements; comparison presentation; and the fifty-prompt
extension. Each candidate was checked in a detached worktree containing only
its staged changes. The final candidate passed all 210 tests.

The baseline snapshot contains 1,471 valid grades and nine open slots. The
expanded snapshot partitions 1,850 points into 1,471 measured, 90 assumed
failures, 55 held and 234 eligible gaps. GLM 5.2 max and GLM 5.3 max now hold
both bands 9 and 10 until valid baseline evidence supports the study's declared
cutoff. All nine remaining assumed-failure assignments were checked against
two consecutive fully graded 0/5 bands. This validation does not add a rule to
the executor; it verifies this study's explicit published decisions.

The final classification set has 18 active receipts. Empty pilot receipts and
superseded intermediate band receipts are excluded from publication. The 96
pilot observations and all earlier scored evidence retain their identities.
Report CSV exports now use LF line terminators, with a regression test through
Git's text normalization, so source checksums survive checkout. The frozen
puzzle analyzer implementation is unchanged.

The baseline, pilot and expanded reports were regenerated against the relevant
committed code and results. All 1,318 report-source checksum entries matched.
No hosted model requests were made while preparing these commits.
