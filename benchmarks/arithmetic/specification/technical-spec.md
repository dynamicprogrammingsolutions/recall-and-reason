# Arithmetic Grid Benchmark technical specification

The [product specification](product-spec.md) defines the benchmark and the
reporting conventions. This page specifies the generator, scoring, analysis,
and arithmetic-specific stage contracts. The workflow dispatches handlers. The model-backed grid evaluations use shared runtime and scoring facilities.
[Shared workflow technical specification](../../../docs/development/specifications/benchmark-workflow/technical-spec.md)

## Frozen program and generator

The unrolled representation stores the modulus, a sequence of uniquely named
definitions, and the requested output identifiers in answer order. A definition
stores either a given integer or an ordered operand list and binary operators.
A definition with `k` operators requires `k + 1` operands. Logical row and
column are independent of displayed position. Edges from operands to consumers
form a directed acyclic graph, meaning evaluations can resolve dependencies
without following a dependency back to itself.

For a sliding-window grid, let `W` be the width, `H` the number of starting and
lookback rows, `K` the number of calculations per cell, `P` the number of rule
phases, `R` the full repeats, `Q` the partial-cycle tail, and `M` the modulus.
The [sliding-window parameter contract](product-spec.md#sliding-window-parameters-and-bounds) defines the input names and limits.

- The generator supplies `W × H` givens in `[0, M)` and samples each phase's
  `W × (K + 1)` operand references without replacement from that window.
  It assigns addition or multiplication to each binary operation. Givens,
  wiring, and operators use separately seeded streams. Legacy square and
  explicit rectangular parameters use their versioned streams.
- `P` defaults to `H` and `0 ≤ Q < P`. Generated row count is `R × P + Q`.
  For row `i` starting at zero, apply phase `i mod P` to the preceding window.
  Fold each operand list left to right, reducing modulo `M` after each addition
  or multiplication. Append the row only after all its cells are computed.
  Output the final `W` values in column order. Repeat changes execution length
  while preserving the givens and phase tables for the same seed and settings.
- The expression-grid generator supports addition, subtraction, and
  multiplication on a specified lag set. It uses its configured left or right
  fold, and reduces the completed cell modulo `M`. Keep its cell-level probes
  and reduction count under the expression-grid metric definitions.
- The output-connected rectangular generator samples fresh wiring per row.
  It distributes every preceding computed value to a consumer in the next
  row, then fills remaining operand slots from the lookback window. The
  `spine` and `spread` profiles select how the previous row is assigned. With
  arity `K + 1`, compute row widths backward from the output count. Each
  preceding width is the smaller of `W` and the later width times the arity.
  This preserves structural reachability while allowing fewer final outputs.

Record generator and renderer versions, resolved parameters, seed, original
sample and presentation IDs, prompt SHA-256, answer key, and any cohort filters.
Store the frozen prompt bytes or their verified archive reference for historical
reproduction. Include selected sample IDs, rejected samples, and reasons when
selection depends on measured work, liveness, density, or a cycle filter.

## Rendering and scoring

In the paired preparation example, the generation stage persists the program with seed, parameters, puzzle identity, ordered output cells and reference key, or a verified equivalent representation. The example uses `gridbench.loop_render.expand` and an independent `gridbench.loop_analyze.evaluate` key. A second stage reads the saved definitions, checks the key against the reference trace, and emits presentation-independent workload counts and the puzzle checksum. Attach layout-dependent spans and prompt hashes to the specific render. A reused archived measurement must match both the actual rendering and its measured condition. [Puzzle identity](requirements.md#agb-001)

The example evaluation handler reads the serialized `Program` from `generation/generate/puzzle.json` and reconstructs its definitions and ordered outputs. It applies the saved seed to the same shuffle for both renderings. `table_prompt` resolves displayed addresses, while `javascript_prompt` emits the compact deferred form. The handler writes UTF-8 bytes to `prompt.txt` and records `evaluation`, `puzzle_id`, `puzzle_sha256`, `presentation`, `renderer` and `prompt_sha256` in `presentation.json`. The two digests cover the prepared file and the exact prompt bytes respectively. Each evaluation owns a separate output directory by default. This renderer checks the existing evaluation ID before replacing fixed-name outputs.

The paired-grid `execute` and `score` handlers read back the rendered prompt and verify its hash and the prepared puzzle checksum. The sample passed to the single-prompt facility binds its presentation, puzzle ID and input checksum to that prompt and the locally held ordered key. Both handlers resolve the same scoring revision. The submission stage writes only attempt metadata to `execute/observations.json`. The grader writes allowlisted score records under `score/`, including presentation and input identity. Only the private runtime journal contains the submitted response. [Single-prompt contract](../../../docs/development/specifications/benchmark-workflow/product-spec.md#single-prompt-measurements-in-ordered-stages)

The chronological representation and the reference evaluator share the same
program. Unrolled positional tables rewrite references using the displayed row
and column of each definition. Shuffling uses a seeded permutation of givens
and intermediate declarations and pins the requested output row at the end.
The paired ordered JavaScript evaluates values eagerly. The paired shuffled
JavaScript defers formula evaluation and caches the first value so references
to later declarations can resolve. Preserve the requested order and expected
answer across presentations. Save the display line of each definition for
source span. The reference solver verifies every frozen answer and an
independent Node.js execution checks the executable JavaScript presentations.

The shared grid grader is `gridbench.sweep:grade`. Persist its correctness and status separately, so a response that parses successfully but has the wrong values retains its answered status. Handle transport and routing failures before tuple parsing. Keep tests for equal and unequal tuples, arity, abstention and malformed responses at the grading boundary. The public [answer grammar and examples](product-spec.md#score-an-answer) define accepted input.

## Grid request settings and inspection

The [shared resolver](../../../docs/development/specifications/benchmark-workflow/technical-spec.md#evaluation-resolution-and-identity) supplies a configuration for each plan key. `gridbench.panel` consumes it through the same grid resolution path for inspection, scheduling, recovery, merge and scored reporting. Resolve `runtime.crystal`, including an inline override, from the referenced definition’s directory. Resolve a command-line file from the working directory. Apply the invocation's file and agent selections independently to each selected entry. Preserve the resolved execution controls separately from agent settings. [AGB-010](requirements.md#agb-010)

Resolve the [grid condition paths](product-spec.md#grid-condition-paths) once per selected configuration for both frozen panels and paired-grid measurements. Keep the composed request overrides separate from the effective settings used for lookup. Grid submission passes the overrides to Crystal Lattice with the existing tool-free constraints. Neither the grid nor the execution adapter synthesizes model or effort overrides from the resolved pair. [AGB-012](requirements.md#agb-012)

For the shipped self-contained files, the offline view combines provider defaults, agent settings and request overrides in that order. Inspection and report rebuilding need no installed SDK, provider connection or credentials for these files. A provider declaring only a `deep` list can use the offline path when each named key occurs in at most one layer. For configuration includes, mixins, other merge cases, computed values, variants or placeholders in either requested value, use Crystal Lattice’s configuration resolution functions (`load_resolved_config`, `build_agent_config`, `resolve_request_config`) with the invocation’s configuration context. Apply the same request overrides when resolving variants and submitting requests. Do not construct a runtime session for inspection or approximate dynamic settings with a shallow merge.

Crystal Lattice resolves agent settings before request-option normalization. Use its effective settings directly for the requested pair and measurement revision. Reapplying raw overrides could discard inherited siblings. For lookup, reuse the grid’s existing request-options handling so a flat `request_options__reasoning_effort` takes precedence over a nested default at `request_options.reasoning_effort` and sibling options survive. This view does not change the object submitted to Crystal Lattice. Traverse the configured object paths and expose the pair as `conditions.model` and `conditions.effort` without branching on provider or agent names. Keep the full effective settings private.

`gridbench.panel:inspect` resolves the selected evaluation and its requested slots once. The structured result supplies the data for the [text view](product-spec.md#grid-inspection). Count remaining slots after eligibility and supersession, then subtract that count from the requested slot count for `scored`. Do not sum attempt counts or use the number of unique prompts when repeats exceed one. The renderer restricts rows to the selected IDs and projects the requested columns in order. Derive prospective authentication and service tier only from available declared settings. Exclude credentials, arbitrary override values and raw provider configuration. Rendering requires no SDK session or model request. [AGB-011](requirements.md#agb-011)

## Grid measurement identity and execution provenance

The [grid evaluator](product-spec.md#agent-selection-and-measurement-reuse) delegates runtime agent and plugin resolution to Crystal Lattice for submission. Reusable scheduling, journaling and scoring code receives the evaluator’s selected work. Model, effort, instruction and route semantics stay in the grid implementation. No shared preset registry, identity schema or new handler type is required.

| Identity | Use in the grid evaluator |
| --- | --- |
| Measurement | Compare the model and effort, canonical frozen puzzle/presentation and answer digest, declared scoring contract and answer-affecting settings, and repeat. Instruction wording, route and grader source fingerprints are recorded separately. |
| Execution revision | Bind each attempt to its original configuration revision, agent, overrides and applicable route checks. Record reported authentication, tier and effort when available. A fingerprint identifies an explicitly configured endpoint separately from observed routing. Preserve missing values. |
| Observation | Preserve invocation, attempt and replacement references. Importing the same observation twice is idempotent. Independent observations of one measurement remain distinct. |

The condition catalog may include the grid-owned `measurement_identity` descriptor and `unscored_statuses`. The shared scored-evidence reader treats that descriptor as opaque data. Its digest is the current measurement key. A verified upgrade can attach it to a legacy condition without rewriting the original measurement and condition revisions. Old invalid-format rows are projected as `correct: null` by the declared status policy. Raw archived score rows retain their historical encoding and remain verifiable against source checksums. New exact-tuple grading returns `correct: null` directly for invalid syntax or arity.

The grid handler renders the evaluation stage’s complete `system_message` and `user_message` templates using the canonical sample. It passes a private request builder through the existing run execution, so custom classification and skip handlers remain in control. The shared execution facility knows only prepared prompt text and Crystal overrides. It contains no grid wording, named variant registry or provider-specific translation.

Before submission, the shared facility saves constructed messages and overrides in private `request-inputs.json`, includes their digest in the invocation manifest, and fingerprints prompt/system text in scored exports. The journal keeps the canonical job identity for scoring. The pending binding includes template content and the grid message implementation fingerprint; the condition identifies configured templates separately from measurement equivalence. The expected count comes from requested output arity; reference values never enter a request. Independent pilot conditions use separate evaluation stores with explicit full-text configurations.

Apply eligibility to observations before counting covered repeats. Validate route checks against the execution that produced the attempt. Recovery retains the original request binding, even when a new invocation could obtain an equivalent answer using another agent. A different agent must never relabel pending or stored work. Published evidence may contain only credential-free settings and safe identifiers. An offline reader needs no local credential file.

The grid panel keys its recovery ledger by evaluation and destination. The pending fingerprint covers the Crystal configuration file, condition revision, ordered frozen samples, execution controls, point decisions and any custom run declaration and implementation revision. The original plan and invocation source digests remain separate provenance. Resumption uses the original source digest when validating the request manifest, including when a custom run is declared in the plan. The ledger snapshots the publishable condition before submission. When its binding changes, the panel grades recorded replies offline against the original sample snapshot and verified scorer, appends those attempts with the original invocation and condition, and opens a new ledger. Missing and failed repeats remain eligible under the active measurement identity. Legacy journals can use the recorded agent and configuration digest to reconstruct the condition only when the full ledger binding verifies. Unverifiable journals are retained with a diagnostic while scheduling proceeds from durable results.

`gridbench.identity.measurement_revision` places the resolved pair in the existing model and reasoning-effort fields of the hash input. Preserve the existing instruction, tool, generation, request-option and grading inputs, including the service-tier exclusion. Keep the logical effort in the hash even when the submitted override is a plugin option. Path strings and the location of a default do not independently identify an answer. The matcher joins the revision to presentation, prompt hash, answer digest and repeat within the evaluation.

New condition records distinguish the requested pair from the actual override evidence. Score validation and merge read the recorded pair and recognize earlier records that store it in `overrides.model` and `overrides.reasoning_effort`. Compare against each observation’s own revision. Keep old score rows, condition records and pinned selections intact. An equivalent measurement can have a different execution revision. Recovery still requires the original binding.

The original cutoff and extended comparisons pin the exact evaluation file bytes. Accept the original digest or the exact conversion of the pinned literal `conditions` member to the two standard GPT `condition_paths`. Validate the converted serialization and the original checksum reconstructed from the resolved pair. All other fields, the archived condition revision and selected observation digests remain bound to the archive.

The grid implementation shares its interpretation across inspection, scheduling, merge and reporting. Route-specific historical IDs and full condition revisions remain valid provenance. Each model and effort pair has one evaluation directory in the study. A one-time conversion preserves original observation IDs, source IDs, run selections, route records and historical grades. Subsequent reads need only the selected evaluation store. Pinned views still resolve their recorded IDs and checksums. Reporters use the selected attempts to calculate route coverage and count usage once per request. [AGB-008](requirements.md#agb-008) · [AGB-009](requirements.md#agb-009)

### Explicit group decisions

The ten-band plan selects a frozen cohort with `sample_group`. The experiment's [group selection handler](../shuffled-javascript/experiments/historical-cutoff/stages/bands.py) resolves `run.options.dimension` and the group IDs in `skip` against the experiment's frozen group file. For each selected member it emits an existing evaluator point record. Overlapping assignments with different outcomes are rejected. The classifier runs in both preparation and execution. Frozen group content and selected IDs are part of the selection fingerprint used for its decision snapshot. Prompt and measurement identities remain independent of that fingerprint. Inspection partitions targeted repeat slots by compatible graded evidence, then classifies the remaining slots as assumed, held or eligible. The [expanded reports](../shuffled-javascript/experiments/historical-cutoff/reports/balanced-50-summary.json) use explicit membership for tables and continuous metrics for chart axes.

## Reference trace and calculation counts

For the unrolled trace, request outputs in their specified order. Resolve each
formula's operands in expression order and cache each completed named formula.
Number the resulting binary operations from one. Record the operation, its
operands and their producing steps, its result, and the unfinished formula
stack. This traversal defines the traced set for each presentation. The graph
and the traversal control the work count. The source map measures displayed
positions.

- `L`, listed calculations, sums the binary operators in all definitions.
  A sliding-window instance lists `W × (R × P + Q) × K`. The reduction after
  each binary operation is tracked separately when reported.
- `T`, traced calculations, counts the binary steps visited by the output-first
  traversal. `L − T` counts untraced operations.
- `S`, effective calculations, counts traced steps with a consequential wrong
  residue. For each step, substitute each of the `M − 1` other residues in turn
  and re-evaluate its descendants in topological order. Retain baseline
  values on unaffected paths. Count a substitution if any requested output
  changes. A step is fully masked for zero changes, partly masked for a
  positive count smaller than `M − 1`, and always consequential for `M − 1`.
  This is a single-step counterfactual under the frozen inputs.
- Traced/listed is `T/L`, effective/listed is `S/L`, and effective/traced is
  `S/T`. A zero denominator yields an unavailable ratio. A logical-row
  breakdown keeps the original row identity and uses the same classification.

For the product-spec example, outputs request `C = B + V` after `B = U × A`
and `A = W + X`. The unused `D` contributes to `L` only. The traversal visits
`A`, `B`, then `C`. With modulus 7, consequential replacement counts are
`0`, `6`, and `6`. The result is `L/T/S = 4/3/2` and arithmetic depth `3`.

## Structure and state calculations

| Metric | Calculation |
| --- | --- |
| Formula depth and level widths | Assign each given level zero and each formula one plus its deepest operand's level. Count output-reachable formulas at each positive level. Formula depth is the largest occupied level, peak breadth is the largest level width, and traced formula count is the sum of those widths. An empty formula graph has depth and breadth zero. |
| Arithmetic dependency depth | A given has depth zero. Each binary operation has depth one plus the maximum depth of its two operands, with an intra-formula partial result counted as a dependency. Take the maximum depth of the traced operations, with zero for an empty trace. Historical `dependency_depth` is this value. |
| Answer reachability | Count computed formula cells reachable from the outputs and divide by all computed cells for the answer-path cell fraction. Subtract from the total to find structurally dead computed cells, or from one for their fraction. The answer-path operation count sums the operators of those reachable formulas. |
| Open formulas and source span | At a binary step, count the unfinished formula frames, including the current formula. Take the largest minus the smallest displayed line among these frames for source span. A frame whose line is the only open line has span zero. |
| Retrieved results | For step `i`, count the distinct earlier producing step numbers read by its operands. A given has no producing step. Reading the same earlier result for both operands contributes one distinct result. |
| Solution span and retrieval distance | For nonempty distinct read set `J` at step `i`, the solution span is `i − min(J) + 1` and the retrieval distance is the sum of `i − j` over `j` in `J`. Both are zero for an empty read set. |
| Open solution steps | Just before step `i`, count already computed results with a pending traced operand read. Release a result after its last distinct consumer step reads it. This series differs from the sequence of formula frames. |
| Peak live values | Walk backward from the answer and record the last chronological row that consumes each reachable operand. At a completed row boundary, count values born by that row whose last use is later. Begin at the end of the supplied window. Peak live computed values applies the same count to generated values only. |
| Reference density and maximum lookback | For each rule phase, divide distinct referenced window positions by `W × H`. The current repeated-window sampling yields `(K + 1)/H`. Report minimum, maximum, and arithmetic mean over phases. Maximum lookback is the largest referenced lag, in rows. Preserve the declared notional window when computing density. |
| Pre-modulo magnitude and sensitivity probes | Take the maximum intermediate before reduction for the nonnegative sliding-window arithmetic, or the maximum absolute intermediate for the expression grid. The sliding-window initial-cell probe increments one given by one modulo `M` at a time, reevaluates, and counts changed answers. The expression-grid probe applies the same perturbation to its documented bounded set of seed or early generated cells. Historical sensitive-live views count only the probed live cells that affect the answer under their declared perturbation. |
| Cycle | Compare `(phase index, full current window)` before each generated row and after the final row. At the first repeated state, start is the previous row-boundary index and period is their index difference. Skippable rows is the number of full periods that fit between the start and the end of the requested execution. |

For trace series, sum gives the cumulative count or span, mean divides by the
number of selected steps, and peak takes their maximum. Compute each over all
traced steps and optionally the effective-step subset. An empty subset has a
zero sum and unavailable mean and peak. In the worked trace, open-formula counts
are `3`, `2`, and `1`, giving cumulative `6` and mean `2` on all traced steps.
The effective-step sum is `3` and its mean is `1.5`.

## Normative action work and cache conventions

Use separate action vectors for forward chronological evaluation and memoized
output-first evaluation. The former counts all listed formulas. The latter
counts the output-reachable formulas. A formula read in this section is one
argument reference in a named formula. This differs from distinct earlier
operation results in the state metrics.

| Action | Forward, listed formulas | Output-first, traced formulas |
| --- | --- | --- |
| Formula evaluation | One per listed formula | One per traced formula |
| Dependency expansion | Zero | One per traced formula |
| Binary calculation | `L` | `T` |
| Operand read | One per listed formula argument | One per traced formula argument |
| Result binding | One per listed formula | One per traced formula |
| Cache or ledger read | One per computed-result argument in listed formulas | For each traced computed result with `u` operand reads, count `max(0, u − 1)` repeated cache reads |
| Continuation resume | Zero | Count traced computed-result argument reads minus the repeated cache reads |
| Output write | One per requested output | One per requested output |

Normative work is the sum of those eight counts with unit weight. Constant
and computed-result reads partition operand reads and are exported as detail.
Output references are counted in output writes. Cache reuse fraction divides
repeated output-first cache reads by total traced computed-result argument
reads. Retrieval intensity divides the same numerator by `T`. Effective-step
retrieval is the distinct producing-step sum over the effective subset,
divided by `S`. These are three different measures.

For normalized charts, let `X = S` and `Y = A/T`, where `A` is the corresponding
whole-trace count, such as cumulative open formulas or cache reads. The raw
product is `A × S/T`. Calculate it before applying display scales. Preserve the
chosen denominator and work strategy in chart metadata. Forward action work
covers listed arithmetic, and its comparable per-calculation intensity has
`L` as its denominator. Label the original scopes when replaying historical
charts. Report zero denominators as unavailable.

## Aggregation and report implementation

The grid merge handler checks the prepared puzzle, declared presentation, renderer revision and exact prompt before importing scored evidence. Every score requires a matching observation, including the attempt ID, timing, route and reported usage. The shared [merge facility](../../../docs/development/specifications/benchmark-workflow/technical-spec.md#independent-result-reconciliation) preserves overlapping attempts.

The paired-grid stage and comparison handlers use the same compatible-score selection as `--remaining`. They validate the prepared grid checksum against saved analysis and rendering metadata, the prompt hash, and the selected presentation. The score reader matches evaluation, prepared input, presentation, prompt, key and scoring condition. Only repeats within the target contribute. A missing evaluation result retains a row with zero covered repeats and undefined accuracy. A mismatched saved rendering fails reporting before replacement of an existing report.

The comparison counts each selected attempt ID once. Superseded attempts contribute to cost coverage only. Usage means use reported values from eligible attempts. Totals are computed over the included attempts, with repeat coverage summed across distinct evaluations. The span calculation maps shuffled table definitions to their displayed row lines and JavaScript identifiers to their declaration lines in the saved prompt. It takes the peak across all traced steps. A combined span across presentations is undefined. [Paired-grid comparison](../experiments/paired-grid/comparisons/table-and-javascript/reports/summary/report.md)

Dispatch arithmetic rendering and aggregation through the model or comparison adapter. Keep metric normalization, unit labels and chart selection in these adapters. The shared workflow handles selection, scoped output and offline source resolution. [Tables](requirements.md#agb-003) · [Charts](requirements.md#agb-007)

Group scored attempts by frozen memberships and conditions selected in the
profile. Group definitions retain IDs, labels, order, interval boundaries, source
metric identity, and analyzer revision; instance memberships retain the resolved
classification. A workload grouping can select rows while a direction grouping
selects tables. Overlapping memberships reuse the same score; overall counts and
metric means deduplicate sample/presentation identity, and actual repeat/retry
identities remain distinct. Analyzer backfills do not rewrite frozen membership.

Measured attempt accuracy is exact correct divided by scored attempts.
Keep the unscored count and record the applicable repeat rule alongside
solved point totals. Band membership uses the workload metric and the
recorded edges, with intervals `[lower, upper)` where consecutive edges
are supplied. Retain one overall summary per model and effort. Compute
reasoning means from the reported values for the selected population, retain
reported zeroes, and show the count with usage. Estimated cost sums available
attempt estimates in the declared population, with coverage for the count of
estimates. Keep unavailable means and totals blank. Charts label the selected
point aggregation and treatment of skipped, unscored, and assumed outcomes.

The scatter renderer checks coordinate eligibility before scaling a panel. An empty panel keeps its title and a missing-data label with its axes hidden. Its requested scale remains in chart metadata. This avoids applying a logarithmic locator to an empty range. A populated panel still rejects nonpositive coordinates on a requested logarithmic axis. An entirely empty figure has no outcome legend.

The pilot scatter plots calculate Spearman correlations for eligible series. The candidate Spearman analysis for newly calculated historical comparisons groups one point per frozen prompt by model, effort, presentation and direction.
Use ranks with averaged ties and correlate them for each applicable raw axis
and its product. For repeated observations, use the fraction correct among
scored attempts for accuracy and mean correct-attempt usage for efficiency.
Unavailable or constant series yield an unavailable result in the proposed
view. Preserve the historical statistics with their original method. The
legacy archive's within-band separation counts a correct/wrong pair as full
credit when the correct instance has the smaller metric, half credit for a
tie, and zero otherwise. The pilot implementation establishes the computation for that profile only.

The historical cutoff uses `gridbench.cutoff_report` with the frozen-prompt report contexts. For each model it removes unscheduled instances from the structural population unless there is actual evidence. Coverage spans all model–prompt combinations. Model tables and plotted points use the scheduled population. Each summary band is a half-open interval with persisted membership. An empty band has no measured accuracy. The combined accuracy and reasoning view uses geometric midpoints of inclusive band endpoints. Transition bounds use the lowest failed and highest passed workload. Without both observations the midpoint and overlap are undefined.

The pinned comparison checks plan, sample, membership and evaluation revisions and the digest of each evaluation’s selected observations sorted by ID. This allows a store to gain independent invocations without changing the historical population. Unpinned comparisons use the existing active-score and overlap rules. The recorded execution retains a mapping from each evaluation and phase to the original source directory, checksums and selection counts. The historical requested effort and provider-observed route remain separate.

The original cutoff and extended revision resolve separate frozen manifests and metrics while sharing compatible scored stores. The extended plans use `sample_group` to select populations. `archive_group` identifies the fixed digest set for a historical comparison. The report verifies the original cohort, conditions and sorted attempt identities before displaying archive-specific findings. `complete_panels_only` limits plotted series to evaluations with a request for every selected prompt, while the prompt coverage export preserves every evaluation and missing combination. Live comparisons select compatible current rows and do not carry the archived run filter.

The four-prompt model report uses `gridbench.model_report:render`. Its profile
selects field IDs and display labels, frozen grouping roles, and named chart
views with axis scales. The default uses the shuffled trace strategy. Each
point needs a strict majority of the larger of the requested repeat target and
the number of active scored attempts. An undecided point is gray. Structural
means count distinct frozen prompts, including prompts with missing scores.
Accuracy and reasoning use active scored evidence. Costs include all selected
compatible attempts with reported estimates, including operational failures and
superseded observations. Selecting an invocation restricts the evidence before
resolving replacements. Full metrics and score data remain linked in the
accuracy-only profile.

The pilot summary uses `gridbench.comparison_report:render` with its own
`fields`, `tables`, `charts` and optional `note`. Each row represents one
evaluation within the configured group. `measured_points` uses measured passes
over resolved points, `raw` uses correct/scored attempts, and `combined_points`
uses passes over the selected cohort. A measured-only comparison has zero
assumed passes and fails. `points.json` distinguishes unknown and unresolved
states and links each point to the active and original attempts. A whole-cohort
chart places the same frozen instances in each evaluation panel; a chart of
correct-answer reasoning omits undefined ordinates.

<a id="comparison-statistics-and-inference-populations"></a>

### Comparison statistics and assumed outcomes

For a selected unique instance cohort `C`, let `MP` and `MF` be measured pass and
fail points resolved by the experiment's repeat policy; let `IP` and `IF` be
assumed pass and fail points. Keep unknown and unresolved points distinct.
Measured instance accuracy is `MP / (MP + MF)` when that denominator is positive.
Combined instance success is `(MP + IP) / |C|`, with coverage for points that
have neither a resolved measured nor an assumed result. This does not classify
unknowns as failures. Attempt accuracy remains a separate `correct/scored`
statistic and uses no synthetic attempts.

The standalone adapter labels an undecided point `Unresolved`. The comparison adapter refines that state to `Unknown` if the active attempt list is empty. An unclassified point retains its null outcome in its selection record. The pilot evaluator consumes `metadata.difficulty` and plan-entry `run.options`
and exports one `basis`/`outcome` record per skipped instance. The comparison
reads that saved evaluator result; the metadata is descriptive and is excluded
from prompt bytes and reference answers. Measured evidence takes precedence. Render an assumed pass
light green and an assumed fail orange on charts with available coordinates.
Measured correlations use measured accuracy only. Both counts enter the combined
cohort view as specified above. Reasoning and cost statistics always use actual request evidence.

<a id="code-and-evidence-ownership"></a>

## Evidence identity across renderings

The reusable grid code separates program identity from layout-dependent data. Backfill joins the archived sample to the exact prompt and answer, verifies the request journal when available, and records the analyzer revision and coverage. A renderer or layout change requires a fresh prompt identity check. A new measurement cannot inherit the earlier presentation’s score solely because both reference the same puzzle. [Cutoff evidence](../shuffled-cutoff/experiment.md#inputs-and-coverage) · [Implementation references](../../../docs/development/benchmark-handlers.md)


Comparison report profiles can set `cost_coverage` to false and omit
`invalid_format` from their field mapping. This affects rendered table cells
only: costs remain sums of available estimates, and the CSV evidence retains
attempt counts, cost-estimate coverage and invalid-format counts. The
scored/planned and correct/scored fields keep their existing definitions.
