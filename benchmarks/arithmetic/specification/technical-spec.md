# Arithmetic Grid Benchmark technical specification

Status: Target refined for staged implementation and review

The [product specification](product-spec.md) defines the benchmark and the
reporting conventions. This page specifies the generator, scoring, analysis,
and arithmetic-specific stage contracts. The shared workflow owns stage
selection, runtime execution, publication, and common provenance.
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
Resolve these parameters before generating any instance.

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

The plan-facing target exposes family generation separately from the choice of
renderer. `gridbench.loop.generate` produces the puzzle, `gridbench.loop_render`
expands it and renders tables or JavaScript, and the reference evaluator supplies
the expected answer. Keep the same seed and parameters for the paired example.
Record each presentation's exact bytes, layout, and applicable source mapping.
Verify table references against the program and JavaScript output with Node.
The current `gridbench.workflow:render_instances` always selects JavaScript;
the current analyzer reconstructs that presentation. Route both through the
selected presentation before using this adapter for older table experiments.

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

The arithmetic scorer parses a comma-separated integer tuple and checks its
length and exact values. The current scorer trims surrounding whitespace and
accepts optional enclosing parentheses. A completed wrong answer, an invalid
format, or an explicit `UNKNOWN` is a scored miss with its own status.
Operational failures such as timeout, missing response, or rejected route
are unscored. Store the underlying outcome and status before aggregating.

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

The experiment's per-model and summary report profiles select fields and charts
by metric identity. The arithmetic reporter owns their option schema and
normalization formulas; shared workflow code does not gain arithmetic-specific
configuration fields. The model run retains its own title, configuration, score
evidence, and report. A comparison joins selected run exports without altering
them. Rebuilds can select a copied profile and another output directory without
model execution.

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
point aggregation and treatment of skipped, unscored, and inferred outcomes.

The Task 180 import and focused comparison propose Spearman correlation per
model, effort, presentation, and direction, with one point per frozen prompt.
Use ranks with averaged ties and correlate them for each applicable raw axis
and its product. For repeated observations, use the fraction correct among
scored attempts for accuracy and mean correct-attempt usage for efficiency.
Unavailable or constant series yield an unavailable result in the proposed
view. Preserve the historical statistics with their original method. The
legacy archive's within-band separation counts a correct/wrong pair as full
credit when the correct instance has the smaller metric, half credit for a
tie, and zero otherwise. This proposal is for review with the pilot.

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
inferred passes and fails. `points.json` distinguishes unknown and unresolved
states and links each point to the active and original attempts. A whole-cohort
chart places the same frozen instances in each evaluation panel; a chart of
correct-answer reasoning omits undefined ordinates.

### Comparison statistics and inference populations

For a selected unique instance cohort `C`, let `MP` and `MF` be measured pass and
fail points resolved by the experiment's repeat policy; let `IP` and `IF` be
inferred pass and fail points. Keep unknown and unresolved points distinct.
Measured instance accuracy is `MP / (MP + MF)` when that denominator is positive.
Combined instance success is `(MP + IP) / |C|`, with coverage for points that
have neither a resolved measured nor an inferred result. This does not classify
unknowns as failures. Attempt accuracy remains a separate `correct/scored`
statistic and uses no synthetic attempts.

The pilot evaluator consumes `metadata.difficulty` and plan-entry `run.options`
and exports one `basis`/`outcome` record per skipped instance. The comparison
reads that saved evaluator result; the metadata is descriptive and is excluded
from prompt bytes and reference answers. Measured evidence takes precedence. Render an assumed pass
light green and an assumed fail orange on charts with available coordinates.
Measured correlations use measured accuracy only. Both counts enter the combined
cohort view as specified above. Reasoning and cost statistics always use actual request evidence.

## Code and evidence ownership

| Responsibility | Current code or evidence |
| --- | --- |
| Generate immutable samples | `gridbench.generate`, `gridbench.loop`, and `gridbench.rectangle`. Portable family settings live in generation configs. |
| Render and supply source maps | `gridbench.loop_render`, with matched renderings derived from the same program. |
| Verify and measure | `gridbench.analyze`, `gridbench.loop_analyze`, `gridbench.loop_trace`, and the rectangular shape measurement in `gridbench.rectangle`. |
| Stage, execute, and score | `gridbench.loop_shape_matrix_stage`, `gridbench.loop_shape_evaluate`, and `gridbench.sweep` contain existing entry points. They use the Crystal Lattice adapter and shared runner in `recallbench`. |
| Import and backfill | `gridbench.loop_trace_archive` replays frozen samples, checks the prompt and answer, and when local journals are available checks the logged prompt. Join new metrics using verified prompt identity and preserve original scored outcomes. Record analyzer version and backfill coverage. |
| Report | Existing family reporters and `gridbench.workflow_report` provide the pilot. The target uses experiment-owned per-model and summary profiles with field/chart choices, grouping roles, and statistics. These configuration contracts are introduced in the staged cleanup rather than assumed implemented. |

The shared workflow can dispatch these functions through common stage contracts.
The arithmetic benchmark owns reusable stage code. An experiment owns any
custom selection, backfill, or reporting stages unique to it and their options.
Keep archive drivers with their evidence, and use reviewed family or local
stages to reproduce published results. The Task 180 experiment records its
legacy scripts, inputs, and verification data. [Shuffled cutoff experiment](../shuffled-cutoff/experiment.md)
