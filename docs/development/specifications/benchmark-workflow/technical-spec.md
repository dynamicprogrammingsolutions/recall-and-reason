# Benchmark workflow technical specification

Status: Target refined for staged implementation and review

The shared workflow connects family generators, renderers, scorers, runtime
execution, reporting, and publication. The [product specification](product-spec.md)
defines the reader and contributor outcomes. The [requirements](requirements.md)
track implementation; target contracts below are not all implemented by the pilot.

## Ownership and target file layout

```text
benchmarks/<family>/<benchmark>/
  README.md
  stages/                              # optional benchmark-owned code
  experiments/<experiment>/
    experiment.json
    generation.json
    samples.lock.json
    groups.json
    plans/<plan>.json
    executions/<execution>.json
    analysis/
      metrics.json
      provenance.json
    reports/
      per-model.json
      summary.json
    stages/                            # optional experiment-owned code
    evaluations/<evaluation>/
      evaluation.json
      crystal.json
      runs/<run>/
        manifest.json
        selection.json
        scores.json
        provenance.json
        report.md
        charts/
    comparisons/<comparison>/
      comparison.json
      inferred-outcomes.json
      report.md
      tables/
      charts/
runs/<experiment>/<evaluation>/<run>/    # ignored raw execution storage
archive/pre-cleanup/                    # ignored original historical layouts
scratch/                               # ignored exploration
```

This describes file responsibilities; optional directories are created only
when needed. Installed packages own reusable scheduling, export validation,
provider adapters, analysis, and report components. Benchmark and experiment
stage code own specialized behavior. Published run directories contain scored
exports; ignored execution directories contain raw journals and sessions.

The experiment identifies complete frozen inputs, group definitions, analysis
inputs, stages, and default report profiles. Evaluation and comparison files
reference these inputs rather than duplicating authoritative copies. A run
pins the resolved configuration used for that execution even if a reusable
evaluation definition is edited later.

## Configuration and stage boundaries

Use one callable stage interface for shared and custom implementations at
preparation, rendering, selection, execution, scoring, import, analysis,
reporting, and publication. The dispatcher owns stage resolution and common
provenance. Each implementation validates its own options. Shared code must
not acquire permanent fields for individual experiment logic.

The existing pilot uses `benchmark-workflow STAGE --config PATH --workspace PATH`
and the equivalent `python -m recallbench.workflow` entry point. Its version 1
JSON has `stages` declarations containing `use` and `options`. References use
`package.module:callable` or a config-relative Python file and callable. A stage
accepts `Context` and implementation-owned keyword options. Keep that extension
boundary while introducing the target experiment, evaluation, and comparison
contracts.

The final command interface must provide a simple way to select an experiment,
a run or comparison, an optional report profile, and an optional output path.
Exact new flags and JSON field names are reviewed in the structure checkpoint;
examples in planning are not implemented CLI guarantees.

Resolve references from the owning configuration, not the current shell
directory. Selecting a copied report profile must not rebind the experiment's
input paths. Persist resolved references and input hashes with generated output.
A report command performs no model execution. An analysis refresh it requires
must be explicit in its provenance.

## Checkpoint 2a inspection interface

The implemented reference inspector is `benchmark-workflow inspect --plan PATH`
(or `python -m recallbench.workflow inspect`). It accepts optional `--execution`,
`--comparison`, repeatable `--evaluation`, and `--output` flags. It writes no
execution evidence and makes no provider calls. Its output lists resolved
experiment/evaluation references, selected entries, recorded runs, and input
hashes. The [working example](../../../../benchmarks/arithmetic/shuffled-javascript/experiments/structure-pilot/README.md)
can be copied outside Git. This is inspection, not the later plan scheduler.

The initial version 1 document contracts use `kind` and a stable `id`:

| Kind | Reference fields used by the inspector |
| --- | --- |
| `experiment` | `inputs.samples` names the frozen sample manifest; `workflows` names stage-dispatch configurations. |
| `evaluation-plan` | `experiment` identifies the experiment; `evaluations` maps entry IDs to evaluation files. |
| `evaluation` | `title`, declared `conditions` (model/effort), `runtime` (Crystal config, agent, opaque overrides), and `execution` settings. |
| `plan-execution` | `plan` plus `plan_sha256` pins the plan revision; `runs` maps entry IDs to lists of exact run manifests. Missing entries have no recorded run. |
| `evaluation-run` | `evaluation` and `experiment` references, input/evaluation hashes, `scores`, and `provenance` identify the imported measured evidence. |
| `comparison` | `experiment` and a `runs` mapping select exact run manifests independently of original executions. |

Every reference resolves relative to its owner. The inspector verifies frozen
prompt identities, linked config/cohort hashes, declared agent existence, and
score model/effort identities. It rejects duplicate selections, duplicate run
references, and output paths that overwrite inputs. Runtime override validation
against provider descriptors, immutable runtime snapshots, full grouping,
selection/resume, merge aggregation, and report profiles remain later contracts.
The `recorded` evidence label is not a completion or inference claim.

## Plan orchestration

A versioned evaluation plan references one experiment and named evaluation
configurations. A plan execution pins its plan revision and associates entries
with concrete run IDs or pending state. Entry selectors use evaluation IDs so
the same model at different efforts/routes can be selected independently.
Executing remaining entries preserves completed runs; failed or incomplete
work follows an explicit resume/retry decision. Extending a plan preserves
previous run manifests and published comparison selections.

Merging independent executions verifies experiment/cohort, presentation, scoring,
and evaluation conditions. Preserve source observation identities. Deduplicate
identical observations imported twice, while keeping independent overlapping
measurements distinct. A comparison specifies any aggregation of those
measurements. Merging imports neither overwrites original runs nor chooses the
best answer. Plan selection and merge commands are implemented in later
checkpoints; checkpoint 2a first makes references and selections inspectable.

## Evaluation and execution contracts

An evaluation records a stable ID, display title, Crystal Lattice configuration,
agent, arbitrary supported Crystal Lattice overrides, requested model and effort,
repeat policy, pacing, timeout, and applicable expected route checks. Execution
must pass the resolved overrides through the production adapter. Runtime setting
validation follows the configured Crystal Lattice agent's supported settings.
Do not silently replace explicit overrides with benchmark defaults.

A run manifest preserves the resolved evaluation and runtime configuration,
requested settings, stage implementations and options, code/dependency versions,
input hashes, execution time, and available observed model/route/effort metadata.
Configuration exports are credential-free. Preserve the effective system message
and tool restrictions and make requested/observed discrepancies inspectable.
Historical missing evidence remains unavailable.

The selection record identifies requested sample/presentation IDs, the
comparison cohort, repeat policy, selected execution jobs, skipped instances,
and any supporting inference-policy reference. Retain the resolved selection
for rerunning the same requests. A new selection calculation records its own
identity. Resume verifies the run and job manifest; a deliberate rerun gets a
new run ID. Attempts preserve repeat and retry identities, including outcomes
and costs of actual requests.

## Frozen instance and grouping contracts

The frozen manifest covers the complete chosen experiment cohort, not just
samples with scores. Each instance records resolved generation inputs, seed,
underlying sample ID, presentation ID, exact prompt hash, answer key, generator
and renderer versions, and group memberships. Frozen prompt bytes or a verified
archive reference support historical reproduction.

Group definitions have dimension and group IDs, labels, order, and any rule,
source metric, analyzer revision, and interval convention used to classify
instances. Resolved memberships are frozen with the instance manifest. Group
rules and memberships must reconcile at freeze time. Backfilling metrics leaves
the classification intact unless a new grouping revision is explicitly selected.

Membership is many-to-many. Report profiles map selected dimensions to sections,
tables, rows, columns, panels, or filters. Aggregate each selected instance once
within a view and once in the declared overall cohort. Reuse an observation
across views without scheduling it again. Keep sample points separate from
attempt populations when repeats or retries exist.

## Scored evidence, imports, and inference

Published scored rows carry source, evaluation, run, sample/presentation, attempt,
outcome/status, recorded usage, cost, and available observed conditions. Use an
explicit export allowlist. Keep raw provider messages and attempt journals local.

The pilot collector accepts repeated `--from-run` inputs and snapshots samples
and scores in `imported-runs.json`. It preserves source IDs and verifies prompt
and answer identity. This is migration evidence, not the final ownership model:
normalize snapshots into independent evaluations and runs, preserve their
provenance/configuration bundles, and let comparisons select exact run IDs.
Repeated imports must not duplicate the same source observation. Reject
conflicting evidence under an existing source identity before modifying it.

A comparison pins selected runs, cohort, grouping/analysis revision, report
profile, and any inference-policy version. Its derived outcome records point
to the original measured observations. An inference records target evaluation,
instance/presentation, inferred pass or fail, rule and supporting measured
reference evidence. Preserve unknown, skipped, and unresolved states. Never
synthesize measured attempts or usage from an inference.

Inference eligibility must explicitly name model relationships and compatible
conditions. Range boundaries, required reference coverage, contradictory
outcomes, and incomplete repeats require a reviewed concrete policy before
inferences are applied. Keep this policy outside generic model-name ordering.
Measured target evidence takes precedence. Do not silently use inferred
outcomes as reference evidence for further inferences.

## Report profiles and statistics

Per-model and summary profiles are independent stage-owned configurations.
They select metric identifiers, visible fields and labels, aggregation and
outcome populations, grouping roles and order, chart definitions, and selected
shared/custom report components. Concrete field schemas are introduced with
the corresponding implementation checkpoint. Do not require custom Python for
normal field, grouping, or chart selection.

Publish the resolved profile and input references/hashes with report artifacts.
Chart metadata records axes/units, numerator and denominator scopes, raw x*y
interpretation, transforms, panel cohort, point aggregation, outcome treatment,
and diagnostic/historical/current status. Compute products before display
transforms. Undefined ratios and missing usage stay unavailable.

Measured attempt accuracy is correct scored attempts divided by scored attempts.
Measured instance accuracy uses the declared point-resolution policy. Combined
instance success count adds measured-pass points and inferred-pass points over
the declared unique comparison cohort. Record unknown and unresolved coverage;
being in the denominator does not label such a point a failure. Profiles can
choose measured-only or combined statistics but must label that choice and
retain full counts. Do not apply a point inference to every notional repeat.

Reasoning statistics use actual reported tokens, preserve reported zeroes, and
identify their population. Correct-only efficiency uses successful measured
attempts. Actual request costs sum available estimates with coverage and their
pricing basis. Inferred points have no observed tokens or request costs.

A standalone model report and comparison report can be rebuilt with a selected
profile, including a copied profile and a separate output directory, without
executing requests or modifying original score evidence.

## Migration, publication, and verification

Preserve the original mixed raw/report layouts in an ignored archive. Copy raw
journals into final ignored evaluation/run storage; export normalized scored
data into publication paths. Reconcile source-to-destination IDs, prompts,
keys, scores, usage/cost coverage, and exclusions before retiring duplicates.
Invalidated results retain their exclusion reasons; uncertain historical effort
must not be relabeled as confirmed. Review the migration inventory before bulk
copying or retiring anything.

A publication includes the complete cohort and groups, required code and config,
analysis revision, evaluation definitions, selected resolved run manifests,
scored exports, comparison/inference records, report profiles, and linked
artifacts. Validate that no credentials, transcripts, or sessions enter the
published export. A dependency/code version record and reproduction instructions
support rerunning the configured requests. Model nondeterminism or later provider
changes do not weaken the separate requirement to rebuild saved reports.

Verify the final boundary with a small hosted evaluation through Crystal Lattice,
explicit requested settings, scoring, and both report types. Select the cheap
model and request scope before starting. Inventory missing historical coverage
separately, distinguishing inferred points from requests to be complemented.
Canonical publication follows report review and clean-checkout reproduction.
