# Benchmark workflow product specification

Status: Target refined for staged implementation and review

A contributor can design an experiment locally, evaluate additional models
independently, publish the results, and rebuild reports from a checkout. A
reader can identify the inputs, execution conditions, and evidence behind each
report. This workflow serves factual recall and procedural reasoning. The
[requirements](requirements.md) distinguish the implemented pilot from this
target; the reorganized layout and configurable reporting are not yet complete.

## Concepts and ownership

| Concept | Meaning and ownership |
| --- | --- |
| Benchmark | Defines the task, sample sources, presentations, analysis, and scoring. |
| Experiment | Freezes an instance cohort and its groupings, selects experimental directions, and supplies default report profiles and stage choices. |
| Evaluation | Names one model condition: its display title, Crystal Lattice config and agent, overrides, and execution settings. |
| Run | Records one execution of an evaluation, its resolved configuration, selection decisions, attempts, scores, and provenance. Resume continues that run; a deliberate rerun creates another run. |
| Comparison | Selects exact runs and a declared cohort, inference policy, and summary report profile. Adding a model adds another selected run without replacing earlier evidence. |

Presentations of one sample can share the answer key while retaining separate
prompt identities. An experiment can contain several presentations; reports
keep their evidence distinguishable.

## Prepare and extend an experiment

Use shared or benchmark-owned implementations at every stage. Keep custom
options with the implementation that consumes them. Local configurations and
custom code may start outside Git or in ignored scratch space and later be
published through the same workflow.

An experiment selects a source of items and one or more presentations independently.
A source may generate a seeded puzzle or load reviewed questions and answer keys.
Two presentations can share an underlying item and key while producing distinct
model requests. Every normal workflow command uses the implementations selected by
the experiment. Their options belong to the implementation that interprets them.

A request can carry one item or an ordered batch of items. Preserve the exact
request and publish an outcome per scored item. Report tokens and costs for the
actual request once, even when several of its answers appear in the same table.
Reproducing a historical evaluation preserves its batching and scoring rules.

Freeze the complete selected experiment cohort, including instances that
particular evaluations will skip. Preserve generation inputs, seeds, sample
and presentation identities, prompt hashes, answer keys, and versions. Model
selection operates on this cohort rather than redefining it from completed
requests.

Add a model by creating an evaluation with its own configuration and run
storage. Give every published run a standalone model report. Select that run
in a comparison to regenerate the summary. Do not mix the new model's measured
observations into another model's run. A run can contribute to several
comparisons.

An evaluation's title is presentation metadata, not evidence that its requested
settings reached the provider. Preserve requested settings and available
observed metadata separately. Report discrepancies and unavailable evidence.
Historical conditions retain their original uncertainty.

The experiment config supplies paths for disposable run state and durable
results. An evaluation's `results/scores.json` accumulates actual attempts from
independent runs. Each row identifies its originating invocation. A shared condition record gives
the applicable configuration and scoring revision.
A contributor can override either location for a local experiment and can delete
the entire run workspace after export. Offline inspection and publication use
the durable results and experiment definitions.

## Multi-model evaluation plans

An **evaluation plan** lists the preset model-condition evaluations for an
experiment. An **execution of the plan** records which concrete run fulfills
each entry. This adds orchestration without changing the independent ownership
of model configurations and results.

A contributor can run selected evaluation IDs, later run the remaining entries,
and regenerate reports for the full plan. Completed entries are not silently
rerun. Retry/resume and deliberate repetitions remain explicit operations.
Extend a plan with another model or effort condition and execute only that
entry; preserve the plan revision used by previous runs and publications.

Independent executions of the same evaluation plan can be combined after
checking experiment, frozen inputs, conditions, and scoring identities.
Complementary model or instance coverage can contribute to one comparison.
Importing the same observation twice counts it once. Independently obtained
answers to the same instance retain separate run/attempt identities; their
aggregation requires an explicit policy rather than implicit majority voting
or selection of the better answer. Original executions remain available.

Coverage applies to measurements within an evaluation. Increasing the repeat
target requests the additional repeats. Extending the cohort requests the new
prompts. Editing the plan to add a model preserves compatible measurements of
all earlier models. A comparison may omit points without removing their saved
observations. Explicit replacements name an earlier observation, preserve its
evidence, and never select an answer based on whether it was correct.

## Frozen groups and overlapping membership

An experiment defines named grouping dimensions and freezes their resolved
memberships. Examples include workload band, experimental direction,
presentation, and control or treatment cohort. A group has a stable identity,
label, and display order. An instance may belong to several groups within or
across dimensions.

Grouping carries membership; the report profile assigns a use. A direction can
select one table or chart panel while a workload band selects its rows. The
same recorded result can appear in multiple tables without another request.
Overall totals count the selected instances once; totals of overlapping views
are not additive. Attempt totals retain actual repeat and retry identities.

Retain the rule behind a calculated group and its frozen membership. For
example, an effective-calculation band may use the interval `[8, 24)` and label
`8–23`. A later metric backfill does not silently reassign that frozen band.
An explicit analysis/grouping revision can provide a different classification.

## Configurable reports

The experiment supplies separate default profiles for per-model and summary
reports. Each profile selects tables, visible fields, labels, grouping and
ordering, charts, scales, panels, and measured or combined outcome treatment.
The selected reporting implementation owns those options and may reuse shared
report components or benchmark-specific code. Normal work does not require a
one-off script.

A profile can put a grouping dimension in separate tables, rows, or chart panels
and supply titles and accompanying commentary. Authors can attach reviewed static
text. A statement that depends on results must come from the selected statistic
or report implementation so it updates when the underlying observations change.

The full data preserves measured pass/fail, inferred pass/fail, measured
accuracy, combined comparison results, unknowns, usage, and costs. A profile
may show only measured accuracy or another selected subset. Hiding fields does
not change their definitions or discard the underlying data. Identify the
statistics used and link to the full evidence and coverage.

A contributor can edit or copy a report profile and rebuild reports without
model calls. A simple report command selects experiment, run or comparison,
and an optional profile and output directory. The default profile and output
produce the canonical report. An alternative output can preview changes
without replacing it. Keep report input selection independent of the profile
file's location.

## Measured and inferred outcomes

Scored misses, operationally unscored requests, skipped points, and inferred
outcomes have distinct meanings. A comparison may use an explicitly configured
policy to skip points expected to pass or fail from measured reference
results. It records the reference runs, instances, supporting outcomes, and
rule. Unknown points remain unknown. Inferences do not become model answers or
fabricated scored attempts, reasoning tokens, or request costs.

The policy can support skipping a lower range solved entirely by a designated
reference evaluation, or an upper range failed entirely by a designated
reference evaluation. Model relationships, eligible conditions, range rules,
and conflicting evidence need an approved concrete policy. A model's name or
market position alone does not establish that relationship. Measured evidence
for a target instance takes precedence over an inferred classification.

For a fixed comparison cohort of 70 instances, 10 measured passes, 40 measured
fails, 10 inferred passes, and 10 inferred fails give a combined result of
`20/70` and measured instance accuracy of `10/50`. Show unknown and unresolved
coverage when present; they are not inferred failures. Repeated-attempt and
instance statistics keep separate units and declared resolution rules.

Measured-only and combined views are independently selectable. Standard outcome
colors distinguish measured pass/fail, inferred pass/fail, and unknown. Report
reasoning and costs only where actual request evidence exists.

## Publication, migration, and reproduction

The publication goal is a reproducible final setup with instructions and final
results for every selected model and the cross-model summary. Publish the
credential-free configuration needed to rerun it and the scored/statistical
exports needed to rebuild its reports. Raw model responses, provider messages,
request journals, and sessions are not published; new execution can produce
new raw evidence, but is not expected to reproduce identical model answers.

Publish final generation inputs, complete frozen cohort and groups, required
stage code, credential-free runtime configurations, evaluation definitions,
selected run exports, provenance, report profiles, and comparisons. Keep raw
requests, provider transcripts, runtime sessions, and exploratory storage
ignored. Authentication comes from the user's local environment or provider
store.

Preserve original mixed historical layouts in an ignored archive. Copy their
raw evidence to the final local execution layout and normalize scored exports
into separate evaluation/run directories. Retain mappings and reconcile
outcomes, request counts, usage, costs, and exclusions before retiring duplicate
working copies. Missing historical configuration is disclosed rather than
reconstructed as confirmed evidence.

There are two reproduction promises: rebuilding a report uses frozen scored
and analysis inputs; rerunning an evaluation reproduces its configured inputs
and procedure, not identical model answers. Preserve the resolved request
selection for exact procedural reproduction. Recalculating adaptive selection
from reference results is an explicit new selection operation.

A benchmark entry links model reports, summary reports, definitions, and
reproduction instructions. A reader can rerun the published evaluations or
create another evaluation with a different model, agent, or runtime override.

## Reader and contributor documentation

User documentation explains how to set up and run an existing benchmark, inspect
coverage, rerun selected models, and reproduce published reports offline.
Developer documentation under `docs/development/` explains how to create a
benchmark or change one, choose shared or custom stages, and verify a change
without invalidating earlier evidence. Small runnable examples accompany that
guide. Each benchmark and published experiment owns standalone instructions in
its own directory. A reader starting there can identify the inputs, prerequisites,
commands, outputs, and interpretation without reading a task or another
experiment's README.

## Historical studies

After the simplified examples demonstrate the workflow end to end, migrate
selected historical studies with substantial, useful results. Their publications
show the stages of benchmark development. Record what question each study asked,
what changed from an earlier study where documented, and how to read its original
results. Use the archived report as the baseline for the substantive comparison
and label later corrections or analyses separately.

See the [technical contracts](technical-spec.md) and
[Task 240](../../../../tasks/20261126-llm-recall-and-reasoning-benchmarks/240-standardize-reasoning-reports-and-charts.md)
for the staged implementation and review checkpoints.
