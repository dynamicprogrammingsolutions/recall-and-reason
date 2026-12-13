# Benchmark workflow technical specification

The [product specification](product-spec.md) defines the public interface. The technical boundary follows the code that can interpret an artifact. The dispatcher can resolve an owner and call a handler. The selected handler knows which artifacts constitute its input, output and evidence. The [requirements](requirements.md) track delivery and verification.

## Ownership and target file layout

The resolver follows references relative to their declaring document. A CLI override starts at the working directory. Copied profile code resolves from that profile, while experiment data retains the original experiment root. Workspace and result roots are calculated independently before dispatch. [BWF-004](requirements.md#bwf-004) · [BWF-019](requirements.md#bwf-019)

The default evaluation root includes the evaluation ID. For an explicitly shared root, `ctx.stage_dir(stage_id, evaluation=...)` can return the same path for different evaluations. The resolver preserves the requested location. No extra `stages/` layer, global reservation of artifact names or per-file schema is needed. A shared producer must coordinate writes and choose names compatible with its other consumers. The scored adapter coordinates its own writes by retaining evaluation identity on each row and locking its destination. Other handlers may partition their own data or share an aggregate by convention.

Stage artifacts required for a later operation remain accessible outside the disposable workspace. A producer can retain per-evaluation results, experiment-wide data, or both. Its saved data and reports can have different update policies. A rerun reuses the directory and invokes the selected producer. The dispatcher never recursively replaces the stage tree, builds optional reports implicitly or infers freshness from file existence. Handlers own updates to their files, including any atomic replacement or removal of obsolete derivatives. Comparison reports have a separate owner even when their inputs come from multiple evaluation directories.

## Configuration and stage boundaries

The generation loader distinguishes a version 1 named mapping from an ordered list by the type of `stages`. Ordered declarations are checked for unique local IDs, callable reference syntax and object-valued options before execution. Available local source references can be hashed during inspection without importing them. Only an invoked handler needs executable code. An unavailable optional reporter therefore need not block preparation.

A selected handler is resolved from its installed module or its declaring document’s relative Python path. Dispatch supplies a context plus the implementation’s keyword options. The output directory exists before the call. A raised exception stops the sequence. A generation operation holds an exclusive lock on its experiment directory during dispatch. That lock does not coordinate unrelated experiments targeting a shared store.

The stage sequence never requires prompt indexing, model access, scoring or a file inventory. Zero-stage generation leaves the input document available as data. The general evaluation path must reach the configured handler before any facility-specific expansion into measurement slots. Report dispatch reads saved artifacts independently of upstream execution. This permits analysis-only reports and evaluators whose request sequence depends on earlier calls. [BWF-002](requirements.md#bwf-002) · [BWF-016](requirements.md#bwf-016) · [BWF-021](requirements.md#bwf-021)

### Trust boundary

Loading a Python file executes its module body. Function invocation and imports run with the caller’s process permissions. Output paths are conventions. They impose no access controls. A copied profile can change executable code as well as chart options. Report execution and evaluator preparation therefore require trusted code even in offline operation. The ordered generation inspector reads metadata without dispatch. Frozen-prompt inspection can invoke a custom evaluator in preparation mode to reconstruct an absent point snapshot. Neither inspection path authorizes a model request.

### Evaluation integration decisions

The evaluation owns request construction and the boundary of a repeat. General dispatch carries the selected operation, input definition and evaluation settings. An evaluator that offers incremental execution can reconcile coverage itself or call a reusable measurement facility. Inspection of the configured structure needs no evaluator-specific interpretation. A claim about completed work requires the semantics of the evaluator or of its selected facility.

Two interface questions remain for the evaluation design. The first is how the execution context exposes operation flags and the resolved evaluation to custom code. The second is how an evaluator can optionally supply coverage to inspection without submitting requests. These questions do not imply a required `list_instances()` method, trial ledger format or completion callback. The separate scored-store merge command has its own pending CLI decision.

### Frozen-prompt compatibility

Version 1 low-level workflows dispatch named stage mappings through `recallbench.workflow.dispatch_stage`. Existing stage declarations select `use` and `options`, and the dispatcher records the configuration hash, implementation hash and Python version with the output. Preserve config-relative Python resolution, legacy `Context` behavior and the `benchmark-workflow STAGE --config … --workspace …` entry point. In a plan entry, an evaluation reference selects the default runner; the existing object form can additionally bind a custom `run` declaration relative to the plan file. The shared scorer uses the configured grader. A benchmark can reuse these Python components without adopting them as mandatory stage conventions. Preserve existing plan IDs, CLI selectors, evidence paths, and report profiles when adding ordered stage lists. Concrete compatibility checks use the shipped Luna/Terra plan, committed score exports, and both offline report modes.

## Plan orchestration

The following scheduling, identity and recovery contracts belong to the reusable frozen-prompt and scored-evidence facilities. Arbitrary stage output is outside their interpretation unless a compatible handler adapts it.

Resolve the complete selected cohort and evaluation conditions, then reconcile requested targets against durable measurements. In the frozen-prompt adapter, compatibility matches the actual prompt hash, answer digest, condition revision, evaluation and repeat number. A changed local sample ID can match the same verified prompt/key. Repeat targets, scheduling limits, group membership, titles and profile filters do not identify a different answer. A scorer or measured condition revision can invalidate reuse. An operational failure leaves the slot open. An independent replicate retains a separate observation ID; a successful replacement records `supersedes`. Apply invocation filters before resolving supersession inside a comparison. [BWF-007](requirements.md#bwf-007) · [BWF-013](requirements.md#bwf-013)

Serialize scheduling and submission for each shared destination to avoid duplicate purchases by concurrent `--remaining` runs. Write a pending batch with slot identities and offsets before submitting. Retain the request journal and completed replies until durable export succeeds. On recovery reconcile an interrupted batch before scheduling new work. Append scored rows by atomic file replacement and save the condition catalog before scores that reference it. After export, reconcile future targets from the durable files even if the run workspace was deleted. [BWF-003](requirements.md#bwf-003) · [BWF-004](requirements.md#bwf-004)

## Evaluation identity and scoring

A run snapshot pins its plan and input revisions. In the frozen-prompt pilot, `conditions.json` fingerprints the configured agent and provider, relevant shared Crystal settings, tool restrictions, model/effort and other evaluation overrides, route expectations, and the grader and scorer revision. Store recoverable Git references where applicable, or retain local source content per revision. `scores.json` stores observation and invocation identities, evaluation, input identity, condition revision, repeat, attempt, scored or unscored status, usage and available cost. This separates requested conditions from evidence of actual provider routing. Only credential-free configuration is eligible for publication. [BWF-001](requirements.md#bwf-001) · [BWF-008](requirements.md#bwf-008)

For callers that use request accounting, the evaluator defines repeats and checkpoints. Request identities and status are recorded at the attempt boundary. Join multiple scored items to their one ordered request and multiple ordered requests to their trial. Deduplicate usage by actual request attempt while preserving distinct retries and independent repeats. A recomputed score needs the compatible request context and scoring revision, including batch order and reviewed aliases when applicable. [BWF-022](requirements.md#bwf-022)

<a id="frozen-groups-and-inferred-outcomes"></a>

## Frozen groups and assumed outcomes

The frozen-prompt manifest records resolved inputs, generator and renderer versions, sample and presentation IDs, exact prompt hash, and key. The grouping snapshot binds its resolved memberships to the complete manifest checksum, including unmeasured samples. Explicit groups can overlap. Numeric bands retain the analyzer revision, source metric checksum and half-open interval boundaries. Validate ID/hash joins at freeze time. Backfilling the metrics writes separate outputs; a changed grouping is a new revision. Distinct sample/presentation identity determines overall point counts while attempt IDs determine attempt totals. [BWF-010](requirements.md#bwf-010)

In the pilot an evaluator can delegate to `recallbench.workflow_runtime.execute` with `point_results`. Preparation materializes the selected classification revision in `results/point-results/<revision>.json`, binding plan, evaluation, sample manifest, condition, handler and options. Validate emitted point IDs and classifications. The run stage checks agreement with its preparation before submitting runnable slots. Retain prior revisions separately from scores. During offline reporting, read the saved point export; existing compatible measurements have precedence. Do not manufacture repeat observations from one assumption. [BWF-011](requirements.md#bwf-011)

## Report selection and evidence

The existing model and summary adapters load separate profiles. The model context resolves the frozen samples, groups, metrics, condition and selected attempts. The comparison context resolves the cohort and selected active observations per evaluation. It detects independent measurements of the same point/repeat when an overlap rule is needed. Retain superseded attempts in cost coverage when the chosen population includes them. Undefined ratios, unavailable usage and reported zeroes must remain distinguishable. Arithmetic formulas and plot definitions are owned by the arithmetic reporter. [BWF-006](requirements.md#bwf-006) · [BWF-009](requirements.md#bwf-009)

Build the existing canonical report in a temporary directory, validate references to its sources, write the resolved profile, selection and source hashes to `report-inputs.json`, then promote the completed bundle. A failed build leaves the previous report intact. A preview uses its own destination and still resolves the original evidence. Chart metadata records units, numerator and denominator populations, grouping, transforms and raw-axis product before display scaling. This bundle format and promotion policy belong to the scored reporters. A named stage report determines its own format, source tracking and write policy. A shared dispatcher cannot establish which undeclared files a Python handler read.

## Migration, publication, and verification

The scored import facility snapshots repeated `--from-run` inputs in `imported-runs.json`. It verifies prompt/key identity and preserves source IDs. Final independent-store merge additionally reconciles observation identity, compatible configuration and scoring revision before modifying a destination. Identical reimports are idempotent. Conflicting evidence under the same ID requires reconciliation. Distinct observations of the same point and repeat survive independently for explicit selection or aggregation. [BWF-005](requirements.md#bwf-005) · [BWF-015](requirements.md#bwf-015)

Copy private raw evidence into ignored final execution storage and keep the original mixed evidence in its ignored archive. Compare source-to-destination mappings, prompt and answer identities, scores, retries, cost and usage coverage, exclusions and historical limitations before duplicate cleanup. An offline metric backfill records its analyzer revision and unmatched rows. Validate the public export against an allowlist of configuration, reproducible inputs, publishable scored/statistical data, provenance and report artifacts. A clean-checkout rebuild must succeed after removing raw journals, sessions, provider messages and credentials. [BWF-012](requirements.md#bwf-012) · [BWF-020](requirements.md#bwf-020)
