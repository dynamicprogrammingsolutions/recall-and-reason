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
      results/
        scores.json                    # append-only observation identities
        conditions.json                # once per distinct condition/scorer revision
        point-results/<revision>.json   # optional evaluator-produced classifications
        report/                        # generated standalone report bundle
          report.md
          report-inputs.json
          charts/
    runs/<plan>/                       # ignored, disposable local execution state
    comparisons/<comparison>/
      comparison.json
      inferred-outcomes.json
      report/                          # generated comparison bundle
        report.md
        report-inputs.json
        points.json
        tables.csv
        charts/
archive/pre-cleanup/                    # ignored original historical layouts
scratch/                               # ignored exploration
```

This describes file responsibilities; optional directories are created only
when needed. Installed packages own reusable scheduling, export validation,
provider adapters, analysis, and report components. Benchmark and experiment
stage code own specialized behavior. Evaluation results directories hold the scored exports and invocation records.
The entire execution workspace is disposable after results have been saved.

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

The experiment selects the item source separately from the presentation. The
source supplies item identity, data or a reproducible reference, and the answer
key. Each renderer supplies its presentation identity and exact prompt. Request
construction can assemble one or several rendered items in a recorded order.
Persist the request-to-item mapping, request identity, and answer/scorer revision
so a parser can emit a scored result for each requested item. Reuse an observation
only with compatible request context, including batch membership and order. Join
usage, cost, and operational failures by request attempt. A report that selects
some items from a batch must label the scope of any request-level usage it shows.

The plan-level entry points must honor the configured implementation for each
stage they invoke, including execution, response parsing, scoring, analysis, and
reporting. Shared adapters provide the ordinary path. Benchmark- or experiment-
owned functions receive their own options through the same dispatch contract.
The current low-level dispatcher supports this selection. The plan executor now dispatches a selected run implementation and retains the
shared run path for ordinary entries. Scoring still uses the shared score stage
with the configured grader. Multi-item recall replay and scoring-stage dispatch
remain implementation targets.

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
can be copied outside Git. Use `execute` to submit the named conditions.

The initial version 1 document contracts use `kind` and a stable `id`:

| Kind | Reference fields used by the inspector |
| --- | --- |
| `experiment` | `inputs.samples` names the frozen sample manifest; optional `inputs.groups` names frozen groups; `workflows` names stage-dispatch configurations. |
| `evaluation-plan` | `experiment` identifies the experiment; `evaluations` maps entry IDs to evaluation files. |
| `evaluation` | `title`, declared `conditions` (model/effort), `runtime` (Crystal config, agent, opaque overrides), and `execution` settings. |
| `plan-execution` | `plan` plus `plan_sha256` pins the plan revision; `runs` maps entry IDs to invocation IDs in scored data. Missing entries have no recorded run. |
| Historical `evaluation-run` | The inspector can still follow explicit older manifest references for archived selections. |
| `comparison` | `experiment`, optional `runs` (evaluation to invocation IDs), and optional `sample_ids` select from saved measurements. |

Every reference resolves relative to its owner. The inspector verifies frozen
prompt identities, linked config/cohort hashes, declared agent existence, and
score model/effort identities. It rejects duplicate selections, duplicate run
references, and output paths that overwrite inputs. Runtime override validation
against provider descriptors and the remaining report profiles retain their
separate verification checkpoints.
The `recorded` evidence label is not a completion or inference claim.

## Plan orchestration

A versioned evaluation plan references one experiment and named evaluation
configurations. A plan execution pins its plan revision and associates entries
with concrete run IDs or pending state. Entry selectors use evaluation IDs so
the same model at different efforts/routes can be selected independently.
Executing remaining entries preserves completed runs; failed or incomplete
work follows an explicit resume/retry decision. Extending a plan preserves
earlier measurements and published comparison selections.

Merging independent executions verifies experiment/cohort, presentation, scoring,
and evaluation conditions. Preserve source observation identities. Deduplicate
identical observations imported twice, while keeping independent overlapping
measurements distinct. A comparison specifies any aggregation of those
measurements. Merging imports neither overwrites original runs nor chooses the
best answer. Merge and summary verification is a subsequent checkpoint.

The plan references an experiment whose `paths` object sets `run_dir` and
`results_dir`. Config paths resolve relative to the experiment. The defaults are
`runs/{plan}` and `evaluations/{evaluation}/results`. A literal results path
can collect multiple evaluations. `--run-dir` and `--results-dir` override either
path independently. The older `--workspace` option aliases `--run-dir`.

`benchmark-workflow execute --plan PATH` uses these defaults. `--evaluation ID`
selects entries, `--remaining` completes the plan, and `--new-run` starts an
independent execution in the same workspace and results directory. Each new
execution has a distinct ID regardless of the workspace name. Use
`--retry-unscored` to retain and retry operationally unscored attempts.

The entire `runs/` tree is disposable. Durable scoring uses `scores.json` and
a content-addressed condition catalog `conditions.json`. Each attempt includes
its stable ID, originating invocation and evaluation, frozen prompt and answer
hashes, condition revision, repeat, attempt, outcome, and reported usage. The
condition hash covers the selected agent and provider configuration, shared
Crystal settings, tool restrictions, model/effort and other request overrides,
required route, and the scoring definition and scorer module fingerprint. Store
recoverable Git source references when available, otherwise retain the source
contents once per revision. Repeat targets, plan membership, group membership,
report filters and scheduling parameters are independent of this identity.

For each selected evaluation, `--remaining` subtracts the distinct scored
(prompt, answer, condition, repeat) measurements from the current target.
Reconcile even after plan edits or loss of the execution workspace. Open slots
have no active scored answer; both correct and wrong scored answers satisfy
the target. An independent replicate remains separate. `--replace` targets
one scored observation and records `supersedes` on a successful replacement.
Both original and replacement remain inspectable. A comparison can select
invocation IDs before applying replacements within its selected population
and can restrict sample IDs without altering scores or scheduling requests.

Serialize lookup and submission for each shared destination so two `--remaining`
processes do not purchase the same open slots. Append scores by atomic file
replacement. Save the condition before its scores; temporary scheduling and
journal state allow an interrupted export to be recovered. Published Git
revisions can pin the complete input, comparison, and scored dataset together.

## Evaluation and execution contracts

An evaluation records a stable ID, display title, Crystal Lattice configuration,
agent, arbitrary supported Crystal Lattice overrides, requested model and effort,
repeat policy, pacing, timeout, and applicable expected route checks. Execution
must pass the resolved overrides through the production adapter. Runtime setting
validation follows the configured Crystal Lattice agent's supported settings.
Do not silently replace explicit overrides with benchmark defaults.

The condition catalog and score rows preserve the configuration and measured
evidence. Credential-free Crystal configuration includes the system instructions
and tool restrictions. Rows preserve the available route, time, runtime version,
repeat/attempt, usage, and cost. Historical missing evidence remains unavailable.
A condition can pin a scoring revision when the grader depends on external data.

The local invocation and job manifest are recovery artifacts. The published
cohort, comparison selection and adaptive inference evidence specify the
population when needed. The durable rows show which requests produced measured
outcomes. Independent answer observations retain distinct IDs and explicit
replacements retain a reference to the original row.

## Frozen instance and grouping contracts

The frozen manifest covers the complete chosen experiment cohort, not just
samples with scores. Each instance records resolved generation inputs, seed,
underlying sample ID, presentation ID, exact prompt hash, answer key, and
generator and renderer versions. The experiment binds resolved memberships to
the complete manifest using the manifest checksum. Frozen prompt bytes or a verified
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

The 2b pilot freezes memberships in `groups.json`, referenced by
`experiment.json`. An ordered `dimensions` array holds ordered `groups` with
IDs, labels, and resolved `sample_ids`. Shared stage `freeze_groups` accepts
explicit memberships or numeric metric bands. Numeric band rules use disjoint
half-open intervals covering the cohort, and retain the metrics checksum and
analyzer implementation fingerprint. The stage validates exact ID/hash joins
and refuses to replace an existing grouping snapshot with different content.
Analysis writes metrics independently. A new grouping revision is prepared in
a separate workspace and selected explicitly.

The inspector validates the grouping manifest against the frozen prompts and
lists unique instances, recorded and missing instances, and counts of correct,
incorrect, and unscored attempts per run and group. Repeat/retry identity remains
separate. The standalone and comparison profiles map frozen dimensions to tables and chart panels.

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

Plan entries accept an evaluation file reference or an object with `evaluation`
and a `run` declaration. `run.use` names an installed or plan-relative callable,
and `run.options` contains keyword arguments owned by that implementation.
The existing run stage receives normal runtime settings and frozen sample
records, including any experiment-owned `metadata`. The grid pilot uses
`difficulty` labels or exact IDs. Another handler may use entirely different
inputs. `execute --prepare-only` invokes the run stage in preparation mode and
exports its point results before any provider calls. `inspect` can preview the
same results when the export is absent. Ordinary execution prepares the same
revision and sends only runnable sample/repeat slots. Unchanged string entries
continue to use the standard run stage for every eligible sample.

The run stage can delegate to `recallbench.workflow_runtime.execute` with
`point_results` and the forwarded execution arguments. In preparation mode it
returns `point_results` with one record per classified `sample_id`. Supported
non-measured classifications are `{basis: assumed, outcome: pass|fail}` and
`{basis: unclassified, outcome: null}`. Absence of a point result makes the
instance eligible for measurement. During submission the runtime checks that
the evaluator agrees with its prepared results before contacting the provider.
One point result covers all repeats. The durable file under
`results/point-results/<revision>.json` contains the results and provenance
binding the plan, sample manifest, evaluation, condition and handler source.
It is independent of provider attempts in `scores.json`. Prior revisions are
retained. A selection change does not invalidate compatible measured answers.

The normal report paths load the saved evaluator point results and never invoke
a run handler to classify instances. Measured evidence takes precedence. An
optional measured-only comparison (`inference: off`) changes presentation.
Actual attempts alone supply measured accuracy, tokens and cost. A copied
report profile operates on the same saved evidence. The pilot demonstrates
both assumed outcomes without any Sol requests.

## Report profiles and statistics

Per-model and summary profiles are independent stage-owned configurations.
They select metric identifiers, visible fields and labels, aggregation and
outcome populations, grouping roles and order, chart definitions, and selected
shared/custom report components. Concrete field schemas are introduced with
the corresponding implementation checkpoint. Do not require custom Python for
normal field, grouping, or chart selection.

A profile assigns frozen grouping dimensions independently to tables, rows and
panels, and selects fields, titles, charts, static commentary, and derived
statistics. Benchmark code supplies metric definitions, units and specialized
formatting. A custom reporter may compute result-dependent commentary from the
selected evidence. The reporter consumes the selected presentation and cohort;
a presentation filter embedded in a historical reporter must be made explicit
when that reporter is reused.

The standalone entry point is `benchmark-workflow report --plan PATH`. It
selects the experiment's `reports.per_model` stage configuration, resolves
frozen samples/groups and analysis paths from the owning experiment, and calls
the configured `stages.report.use` with a `ModelReportContext` and its options.
`--profile` overrides the stage configuration and owns any config-relative
Python callable. `--evaluation` and `--run` can narrow the measured population.
Results live alongside scores in a replaceable `report/` bundle. `--output DIR`
writes `DIR/<evaluation>/` instead. A report failure before promotion preserves
the previously generated bundle. `report-inputs.json` records the report stage,
source hashes, condition revision and measured invocations. The public input
files remain available relative to the generated Markdown and provenance.
The `report --config ... --workspace ...` stage interface remains available
for older workflows.

`benchmark-workflow report --plan PATH --comparison FILE` builds the comparison
alone. The experiment selects `reports.summary`. A comparison-local `profile`
can override it, and an explicit CLI `--profile` takes precedence. The same
`use`/`options` dispatch passes a `ComparisonReportContext` with the selected
frozen cohort, its groups, and per-evaluation active scores and all attempts.
The comparison resolves `runs` and `sample_ids` through the same validated
references as `inspect`. Empty run lists represent zero measured coverage.
The summary stage writes `report.md` and its data to a replaceable `report/`
beside the comparison definition. With `--output DIR`, the destination is
`DIR/comparisons/<comparison-id>/`. The bundle pins the condition revisions,
run IDs, selected point and observation IDs, report stage, and input hashes.
A plan may reference a default `comparison`. `report --plan PATH --with-summary`
rebuilds the standalone selections and that comparison in one command.

The measured comparison treats distinct scored observations for the same
prompt and repeat across independent invocations as an overlap. The `overlap`
selection `pool-attempts` counts each independent answer in point and raw
statistics. Without an explicit selection the report asks for a run or an
overlap rule. Superseded measurements remain in cost coverage. A shared results
directory is filtered by evaluation identity as well as condition revision.
The manual-skips pilot demonstrates a light-green assumed pass and an orange
assumed fail alongside measured and unknown points.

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

Before bulk migration, exercise both generated and curated sources through the
normal commands with small examples and an offline replay of measured evidence.
Compare exact rendered prompts, answer keys, item-to-request mappings, scored
outcomes, and cost coverage to their source. Generate both per-model and summary
reports and compare their populations, denominators, table values, and chart
series with the historical reference. Preserve the axes, units, scales, and
outcome semantics that affect interpretation. Typography and placement may
change. Record intentional differences and missing evidence for report review.

Preserve the original mixed raw/report layouts in an ignored archive. Copy raw
journals into final ignored evaluation/run storage; export normalized scored
data into publication paths. Reconcile source-to-destination IDs, prompts,
keys, scores, usage/cost coverage, and exclusions before retiring duplicates.
Invalidated results retain their exclusion reasons; uncertain historical effort
must not be relabeled as confirmed. Review the migration inventory before bulk
copying or retiring anything.

A publication includes the complete cohort and groups, required code and config,
analysis revision, evaluation definitions, selected condition revisions,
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
