# Organize benchmark runs and standardize reasoning reports

Parent Task: tasks/20261126-llm-recall-and-reasoning-benchmarks/000-main.md

Organize benchmark definitions, execution, results, and reporting so a
checkout can regenerate a published sample set and rebuild its report.
Standardize reporting for current and historical reasoning experiments
while preserving evidence and allowing experiment-specific reports.

## Requirements checklist

- [ ] Maintain a shared product specification, technical specification,
  and requirements for the benchmark workflow and reporting. Update
  them during cleanup and record implementation, verification, and
  documentation evidence for the approved requirements.
- [ ] Deliver a cleaned canonical report for Task 180's shuffled cutoff
  benchmark, with frozen inputs, scored data, comparable charts and band
  tables, backfill coverage, and reproduction instructions. Use its
  reviewed results as the historical control for the focused comparison.
- [ ] A published benchmark has committed generation inputs, a frozen
  sample manifest, a final run plan, and the Crystal Lattice config used
  by that plan. A checkout can regenerate the samples and verify the
  prompt identities and answer keys.
- [ ] Published runs have committed scored data, usage and cost coverage,
  provenance, and a readable canonical Markdown report with supporting
  tables and charts. Raw attempts, provider messages, local sessions,
  and exploratory runs stay in ignored local storage.
- [ ] A contributor can locate a benchmark's inputs and report, run it,
  and backfill a selected run through the standard commands. Every stage
  supports a shared or benchmark-specific implementation. The selected
  implementation reads and validates its own options, so publishing a
  benchmark with custom logic requires only benchmark-owned code and
  config. One-off scripts remain available for exploratory work.
- [ ] Publish a compact primary setting/model table containing the
  parameters needed to identify the puzzle, listed/traced/effective
  calculations, normative action work, cumulative open formulas, cache
  retrievals, dependency depth, exact point/raw outcomes, correct/all
  reasoning tokens, and estimated cost. Keep full metric tables and
  per-attempt evidence available and linked rather than replacing them.
- [ ] Produce the [primary charts](#primary-charts) with one panel per
  direction, separate shuffled and ordered views, and Task 180 shuffled
  results as the mixed-control cohort.
- [ ] Produce or preserve the [secondary diagnostics](#secondary-diagnostics)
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
- [ ] Exclude implicit-effort or otherwise invalidated results from
  current indexes and comparisons while retaining clearly marked archive
  evidence. Use correct-attempt reasoning tokens for successful-work
  comparisons and keep failed-answer tokens diagnostic only.

## Scope and open design questions

The shared specification covers both benchmark workstreams. Establish
its contracts with the six-direction arithmetic benchmark and Task 180's
shuffled control. Carry out the Task 180 report cleanup in this task and
use it as the first historical publication through the workflow. Keep
benchmark-specific methods, cohorts, and report choices in the owning
benchmark's documentation, or in a separate specification if the
benchmark needs a durable design of its own. Apply the shared file roles
to recall and other procedural runs as they are published. Task 220's unevaluated profiles remain offline sample
measurements. Select a cross-model inference rule only for eligible
matched observations with exact prompt, presentation, effort, and
scoring identity. Keep uncertain points gray pending that decision.

Depends On:

- tasks/20261126-llm-recall-and-reasoning-benchmarks/180-cross-model-cutoff-sweep.md
- tasks/20261126-llm-recall-and-reasoning-benchmarks/200-trace-analyzer-and-existing-run-analysis.md
- tasks/20261126-llm-recall-and-reasoning-benchmarks/230-compare-models-across-arithmetic-scaling-profiles.md

## Supporting details

### Report tables and comparisons

The compact setting/model table includes puzzle parameters, listed,
traced, and effective calculation counts, normative action work,
cumulative open formulas, cache retrievals, dependency depth,
point and per-attempt outcomes, correct-only and all-scored reasoning
usage, and estimated cost. Link full tables from the report. In a
workload-band comparison, carry forward correct/scored and mean reported
reasoning tokens per band, an overall row, and estimated total cost
with usage coverage for each model and effort. Use correct-attempt
reasoning tokens for efficiency analysis and all-scored usage as a
separate diagnostic. Split wide model comparisons into readable groups.

Report exact correct/scored attempts and the unscored count separately
from solved/total seed points. The six-direction and ordered Luna
sweeps define a solved point as at least two exact answers in three
attempts. Single-attempt pilots use that attempt's score. Preserve the
scorer's recorded distinction between a scored miss and an unscored
request, such as a timeout or route failure. For cutoff reports, retain
sampled lower and upper bounds and the midpoint where available. Keep
missing or provisional endpoints visible.

Average reasoning tokens over scored attempts with reported usage for
the historical band table. Include reported zeros and give the number
of attempts with usage. Apply the same rule to the correct-only subset
for efficiency. Label whether each cost total covers scored responses or
all recorded attempts, including retries with estimates. Give coverage
with each total. Leave missing usage and cost estimates blank.

Use shared scales for comparable panels and document log transforms.
Calculate x×y from the underlying values. Mark ratios with a zero
or missing denominator as unavailable. For each direction, compare
accuracy against x, y, and x×y where the product has a workload
interpretation. Report the statistic, unit of analysis, and sample
counts. Show measured-only correlations and label results that include
inferred outcomes separately. Identify the cohort, model, effort,
presentation, and attempt coverage with the analysis.

### Primary charts

**Effective calculations** is the report label for the existing
answer-consequential operation count. A step qualifies when substituting
at least one other legal residue at that step changes the final answer.
**Traced calculations** counts the binary operations reached from the
requested outputs. Cumulative open formulas sums the number of open
formulas over traced calculation steps. Normative action work counts
arithmetic and bookkeeping under the recorded reference strategy.
Use the historical mean as y in the first chart to preserve its baseline.

| View | x | y | x×y or reading |
| --- | --- | --- | --- |
| Historical open-formula burden | Effective calculations | Mean open formulas over traced steps | Cumulative open formulas weighted by effective/traced calculations |
| Retrieval intensity | Effective calculations | Traced cache retrievals / traced calculations | Traced cache retrievals weighted by effective/traced calculations |
| Action-work intensity | Effective calculations | Normative action work / traced calculations | Normative action work weighted by effective/traced calculations. Record the reference strategy and whether the numerator covers listed or traced actions. |
| Dependency structure | Effective calculations | Dependency depth | Depth-weighted effective work. Treat the product as a heuristic. |
| Exact accuracy | Effective calculations or the declared workload metric | Exact correct/scored rate | Show sample counts and separate model and direction series. |
| Reasoning efficiency | Effective calculations or normative action work | Reasoning tokens from correct attempts | Show the successful-attempt coverage and use the accuracy chart for settings without a correct answer. |

### Secondary diagnostics

| View | x | y | x×y or reading | Use |
| --- | --- | --- | --- | --- |
| Traced-work state | Traced calculations | Cumulative open formulas / traced calculations | Cumulative open formulas | Diagnostic for the full reachable trace and the effect of masking on effective workload |
| Normative-work state | Normative action work | Cumulative open formulas / normative action work | Cumulative open formulas | Diagnostic when bookkeeping contributes differently across formats or directions |
| Pure DAG reuse | Computed-result reads in the traced graph | Repeated cache retrievals / traced computed-result reads | Repeated cache retrievals | Use the memoized output-first strategy. This shows the share of computed-value reads served from cache. |
| Effective-only state | Effective calculations | Cumulative open formulas over effective steps / effective calculations | Cumulative open formulas over effective steps | Compare selectively with the historical all-traced mean |
| Effective-only retrieval | Effective calculations | Retrieved-result count over effective steps / effective calculations | Retrieved-result count over effective steps | Use the retrieved-result sum from the effective-step trace. Backfill the sum if the old export lacks it. |
| Controlled parameter | The deliberately varied parameter, such as height, repeat, width, or a combined setting | Exact accuracy and, in a companion panel, correct-only reasoning tokens | Read with the measured workload and structural metrics in the setting table | Use for designed sweeps |
| Controlled source/context | Mean source span, prompt size, or height | Exact accuracy and, in a companion panel, correct-only reasoning tokens | Compare prompts with controlled or matched workload | Use for the natural-height comparison and the planned source-span experiment where their controls apply. Keep cumulative retrieval distance as its own diagnostic. |
| Procedural depth/width | Dependency Graph or Rulebook depth | Width | Read observed and inferred outcomes by model | Keep this view separate from depth/evaluations |
| Procedural depth/evaluations | Dependency Graph or Rulebook depth | Gate evaluations or update count | Read observed and inferred outcomes by model | Retain the eval count defined by each task family |
| Historical liveness | Listed binary operations | Peak live computed values, or individually sensitive live values when measured | Historical comparison with the same liveness definition | Preserve the existing views |
| Reference density | Listed binary operations | Reference density | Read with the original density definition | Preserve as a generation diagnostic |
| Arithmetic profile structure | Effective calculations | Formula depth, arithmetic depth, or peak dependency breadth in separate views | Read each structure metric against effective workload | Preserve the Task 220 profile views with neutral points for the offline samples |

Preserve raw normative action work × cumulative open formulas as an
archive-only view. The two cumulative axes describe absolute scale.
For historical files, record the original metric definition and indicate
whether a view is current, diagnostic, historical, or invalidated.

### Report coverage and historical comparisons

Compare the six focused shuffled directions with Task 180's mixed
shuffled control in separate panels with shared scales over their common
workload range. Assess how sharply accuracy falls and compare reasoning
usage on correct answers where model, effort, and route permit. Use
prompt identity for paired comparisons. Where the cohorts contain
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

### Proposed organization

```text
benchmarks/
  arithmetic/
    six-directions/
      README.md
      generation.json
      samples.lock.json
      stages/                   # optional code shared within this benchmark
      crystal/
        api-flex.json
      experiments/
        luna-medium/
          run.json
          stages/               # optional code specific to this experiment
          report.md
          data/
            provenance.json
            scores.csv
            metrics.csv
            summary.json
          charts/
  README.md
runs/                         # ignored local execution and staging
  arithmetic/six-directions/<invocation>/
    samples/
    requests.jsonl
    sessions/
scratch/                      # ignored exploratory plans and scripts
```

A benchmark defines the task given to the model, the sample source,
its supported presentations, and the scoring rule. An experiment
selects specific frozen samples, presentations, model settings, and
comparisons from that definition. Each experiment can have several
run invocations. A resumed invocation keeps its existing journal.

`generation.json` selects the generation and preparation implementations
and supplies their options. Seeds, selection filters,
and presentation choices live with the implementation that uses them.
`samples.lock.json` records the selected IDs, params, presentations,
prompt hashes, answer keys, and generation and rendering versions.
Keep exact frozen inputs alongside the manifest or in a checksum-addressed
archive when the current generator cannot recreate them. For fixed recall
sets, use a committed question and answer manifest as the sample source.
Historical imports preserve the original sample identities and explicitly
record missing provenance.

`run.json` references the sample manifest and committed, credential-free
Crystal Lattice config and selects the remaining stage implementations.
Its options record the actual cohort or waves, model, effort, agent,
expected route, repeats, pacing, and timeout where the selected
implementations use those settings. Retain the resolved stage references
and options with the benchmark code revision, runtime revision, config
and sample hashes, and required environment versions in provenance.
Capture requested options and provider-reported metadata with the
results. A rerun uses the same inputs and starts a new invocation.
Resume applies to the matching invocation and job manifest.

Each published experiment owns one canonical `report.md`. Put the
primary compact table, findings, and relevant charts there and link to
full scored, cost, and correlation tables beside it. Keep per-attempt
status, recorded usage and cost, and prompt identity in the scored
export. Keep provider transcripts and raw journals in the local run
folder. The top-level benchmark index links benchmark pages and
canonical reports. Use a customizable report for each experiment with
shared metric, table, and chart generation. Prefer publishable charts
linked beside their owning report and record the axis definitions and
normalizations with the chart-generation inputs.

### Benchmark families and presentations

Keep benchmark definitions and published experiments grouped by family,
for example `benchmarks/recall/` and `benchmarks/arithmetic/`. Recall can
use fixed question sets and its answer scorer. Arithmetic can use a grid
generator, renderers, and its grid answer scorer. Both can use the same
Crystal Lattice adapter, scheduler, and scored export workflow.

For arithmetic, define JavaScript and mathematical notation as
presentations of the same benchmark when they ask for the same answer
under the same scoring rule. Define ordered and shuffled prompts as
separate presentation choices for each renderer that supports both.
Presentations of the same puzzle share an underlying sample ID and answer
key. Each rendered prompt has its own presentation ID and hash. A matched
experiment selects several presentations of the same frozen puzzles.
Use a separate benchmark definition for a materially different task,
such as asking the model to write a program instead of predicting grid
values. Such a benchmark can still use the same grid generator.

### Local experiments and publication

Allow the standard workflow to start from a user-selected directory
outside Git or from ignored `scratch/`. The run can read local generation
and run configs, a local Crystal Lattice config, and custom stage files
relative to the config that names them. Generate, run, resume, and preview
reports in that workspace. Record the actual inputs and code provenance
at execution time so a selected run can be published later. Publication
brings the final configs, frozen manifest, necessary stage code, scored
export, and report into the repo. The raw attempt journal and sessions
stay in their local workspace. Publish scored data from the existing run
and preserve the sample and attempt identities.

### Stage implementations and configuration

Use the same command and stage interface for shared defaults and custom
implementations. Each stage declaration supplies an implementation
reference and an `options` object. The workflow validates the reference
and passes the options to that implementation for validation. Keep the
common config limited to workflow concerns such as stage selection,
input and output references, and provenance. Place fields such as a
particular generator's bounds or a report's chart definitions in the
option schema owned by that implementation. Custom implementations can
reuse or wrap shared functions and mix with defaults in the same plan.
A wrapper can pass part of its options to a shared implementation.

Apply this pattern to generation, rendering and cohort selection,
execution, scoring, analysis and backfill, and reporting and publication.
Give each stage documented inputs and outputs so a custom implementation
can feed the following shared or custom stage. For example, a custom
cohort selector can supply frozen sample IDs to the shared runner, and a
custom analyzer can add its own metric columns for the report. The
workflow carries the run identity, paths, and provenance through each
stage. It uses the agreed boundaries for private request journals and
publishable scored data regardless of which implementation is selected.

Keep family-level generators, renderers, and scorers in `gridbench`,
`recallbench`, and `reasonbench`. Commit custom code a published experiment
needs in the benchmark's `stages/` directory or the experiment's
`stages/` directory according to where it is reused. The run selects that code through configuration and
uses the standard commands from a clean checkout. Put optional one-off
scripts in ignored scratch space as needed.

### Specification scope and ownership

Propose three maintained pages under
`docs/development/specifications/benchmark-workflow/`.

| Page | Scope |
| --- | --- |
| `product-spec.md` | How contributors define an experiment, run it locally, publish scored results, and reproduce or backfill a report. Define the public and local evidence boundaries. |
| `technical-spec.md` | Configuration and stage interfaces, sample and run identity, storage, provenance, historical import, and report generation contracts. |
| `requirements.md` | Approved outcomes and their implementation, verification, documentation, and primary evidence. |

The existing results and family guides document current behavior and
evidence. The shared specification defines the workflow target.
Keep Task 180's cohort, thresholds, chart selections, and scientific
interpretation with that benchmark's report and reproduction notes.

### Execution order and review points

1. **Confirm the plan scope.** Review this execution order, the shared
   specification's scope and file set, and the proposal to use Task 180
   as the first historical report alongside the six-direction pilot.
2. **Draft the specification and the concrete report plan.** Use the two
   real cohorts to check required fields and provenance. Draft the
   product and technical pages and initialize requirements from the
   approved outcomes. Prepare a Task 180 report outline with an example
   band table, chart and panel choices, coverage rules, and handling of
   measured, inferred, skipped, and unscored points. Show both the
   historical listed-work view and the proposed effective-work view.
   **Review and confirm the pilot plan and report plan before carrying
   them into implementation.** Refine them from review feedback.
3. **Implement the pilot and backfill Task 180.** Use the corrected
   six-direction waves to verify frozen inputs, run configuration, and
   shared and custom stage behavior. Import the archived Task 180 scores
   and backfill compatible frozen prompts offline. Reconcile the
   original band rows, verify prompt identities and keys, and write
   scored exports and a coverage report. Keep the archived evidence
   accessible throughout the transition.
4. **Generate and review the reports.** Produce a standalone Task 180
   report and the focused-direction comparison using its reviewed data.
   Show the agreed primary tables and charts and the applicable secondary
   views. Review the actual tables, charts, and interpretation with the
   user. Refine the generators, report configuration, and relevant
   specification sections from feedback. **Confirm the reviewed reports
   before making them canonical.**
5. **Complete publication and verification.** Publish the approved
   reports, reproducibility inputs, and scored exports in the repository.
   Fill the remaining agreed report coverage in the new structure and
   update the benchmark index and task links. Verify from a clean
   checkout that the reports rebuild and Task 180's historical counts
   and backfill coverage reconcile. Finish the specification and
   requirements with implementation, verification, and documentation
   evidence.

Update the product and technical specifications and requirements during
each step as the design is refined. When evidence calls for a new
requirement or a material decision about the shared workflow or report,
record the proposal and its effect for user confirmation. Apply it to the
specification and the affected execution step once confirmed. Continue
reviewed work that does not depend on that decision.

### Implementation decisions and open questions

- Recommend experiment-owned config, scored data, and Markdown reports
  under `benchmarks/`, with `runs/` and `scratch/` ignored. Keep common
  code in the installed packages and benchmark-specific stage code with
  the benchmark or experiment that owns it.
- Recommend a single callable interface per stage, with the implementation
  owning option validation. Choose the reference syntax and concrete
  input and output types during the pilot.
- Recommend a single scored-attempt export contract, preserving family
  metrics in separate tables. Preserve missing and unscored states and
  report coverage. Decide the minimal fields for public analysis and the
  compatibility mapping for existing CSV and JSON exports during the pilot.
- Choose the correlation statistic and aggregation for the common chart
  comparisons. The existing six-direction report uses rank correlation,
  and Task 200 uses within-band pass/miss ordering. Preserve those named
  historical statistics. Decide how to handle incomplete repeated points
  in outcome plots and which cross-model comparisons, if any, may infer
  an outcome. Pending that choice, use gray for unknown observations.
- Historical runs with incomplete provenance can supply published results
  and metrics wherever prompt identity and scored evidence can be joined.
  Their old identifiers remain authoritative for those results. Record
  backfill coverage for verified, unmatched, and excluded rows and which
  checks used a journal. Document which cohorts can be regenerated and
  which require frozen input files.
- Decide where to emit the chart metadata and how much detailed trace
  data can be regenerated on demand. Keep the existing release available
  for artifacts outside the compact export.

### Documentation

Maintain the workflow specification pages set out above. Document the
implemented workflow from a benchmark entry page, including sample
regeneration, starting outside Git, running and resuming, publication,
reproduction, and backfill. Show how to select a custom stage and its
options. Document shared metric and chart conventions once. Keep each
experiment's interpretation and comparisons with its canonical report.

### Task checklist

- [x] Trace the six-direction benchmark and verify sample generation,
  report replay, and one historical single-run backfill.
- [x] Propose ownership, committed configs, local run layout, and the
  publication and backfill workflow.
- [x] Confirm the execution order and shared specification scope.
- [ ] Draft the specification and Task 180 report plan, then review
  and obtain confirmation on the concrete pilot and report plans.
- [ ] Implement the pilot workflow, import Task 180, and verify its
  score reconciliation and offline backfill coverage.
- [ ] Produce and refine the draft Task 180 and focused-direction
  reports. Confirm the reviewed reports for canonical publication.
- [ ] Publish the approved reports and update benchmark, task, and
  historical evidence links. Complete the remaining report coverage.
- [ ] Verify provenance, rerendering, chart normalization, and cost
  coverage. Finish the specification and requirements with evidence.

### Requirement verification

- From a clean checkout, regenerate the pilot prompts and keys and
  match the stored manifest. Check that the resolved runtime config
  hash and staged cohort match their saved run plan and result metadata.
- Exercise shared and benchmark-specific stage implementations through
  the same commands. In the pilot, load custom code and stage-owned
  options from committed config, mix it with shared implementations,
  and verify that each subsequent stage accepts the output with the
  existing workflow schema and dispatch code. Cover
  custom generation, execution, analysis, and reporting, including
  option validation at the selected implementation.
- Run a bounded end-to-end smoke through the normal job runner from
  a directory outside Git. Publish its scored export with the final
  config, sample identities, and provenance, and verify the journal
  remains in the local run directory. Check the exported data preserves
  requested settings, observed routing, score states, and usage.
- Rebuild the pilot and Task 180 canonical reports from committed
  scored data and selected configs. Verify Task 180's original band
  rows against its archived scores. Check offline backfill coverage
  and provenance against the frozen inputs and preserve the historical
  measured outcomes.
- Verify full-detail links, the declared axes and products, measured and
  inferred colors, correct-only token coverage, and valid comparisons
  within each format and effort. Check the secondary views against the
  applicable source metrics and note any coverage gaps. Show archive and
  historical labels at the report entry point.
- Check that the product and technical specifications match the reviewed
  contracts and that each requirement has a status and direct evidence.
  Record the user's review of the Task 180 and focused-direction reports.
