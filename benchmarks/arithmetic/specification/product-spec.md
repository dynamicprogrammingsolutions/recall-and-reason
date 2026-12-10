# Arithmetic Grid Benchmark product specification

Status: Target refined for staged implementation and review

The benchmark asks a model to compute an exact answer from a frozen arithmetic
puzzle in an isolated, tool-free attempt. It compares how listed work,
dependencies, and presentation affect exact accuracy and reported reasoning
usage. A **setting** is a combination of generator parameters. A **seed** selects
a reproducible instance at that setting. A **presentation** is the text or code
shown to the model for that instance.

Experiment configuration freezes the settings, seeds, presentations, group
memberships, and default report profiles. Each model condition has an independent
evaluation and one or more run records; comparisons select those runs. The shared
workflow covers execution, provenance, and publication. The existing pilot has
not yet implemented every part of the refined organization.
[Benchmark workflow product specification](../../../docs/development/specifications/benchmark-workflow/product-spec.md)

## Task families and comparisons

The early procedural benchmarks established depth and width as separate axes.
Register puzzles advance a vector of registers for a number of synchronous
rounds. Dependency Graph puzzles evaluate layers of gates. Rulebook puzzles
apply explicit default, override, and exception rules to successive sets of
slots. Early constraint and planning puzzles used unique-assignment and
shortest-path verifiers. Those families keep their own scoring and work units.
For example, Dependency Graph can compare depth against width and against gate
evaluations in separate plots. Rulebook layers can converge on the same final
state, so listed depth and dependence on earlier states can differ.
[Procedural benchmark documentation](../../../docs/reasoning.md)

An arithmetic grid consists of given values, formulas, and an ordered list of
requested outputs. Each formula reads operands from earlier logical rows or
from givens. A binary operation combines two values. Modular arithmetic reduces
each intermediate value to a residue, an integer from zero to one less than
the modulus. The solver returns the requested values in order. The scorer
compares that tuple with the frozen answer key.

| Grid family | Parameters and role |
| --- | --- |
| Arithmetic expression grid | Generated rows, width, available row lags, starting rows and value range, operations per cell, operator set, modulus, and expression fold order. It supports testing longer lookback and liveness with comparable arithmetic work. |
| Repeated sliding-window grid | Width, window height, calculations per cell, rule phases, repeats, optional partial final cycle, and modulus. A rule phase specifies one row of formulas. Each phase reads the current window, appends a complete row, and advances the window. The final row supplies the outputs. Size is shorthand for a square window. |
| Output-connected rectangular grid | Width, generated rows, lookback, calculations per formula, requested outputs, modulus, and wiring profile. Every computed formula reaches an output structurally. Wider internal rows can merge toward a fixed number of requested outputs. |

The benchmark supports mixed samples across the available workload range and
controlled comparisons of shapes. Use the mixed shuffled cutoff cohort as a
historical control. Focused sliding-window directions vary repeat, width,
height with calculations per cell, size with calculations per cell, width with
repeat, or height with both repeat and calculations per cell. Use the frozen
plans to identify which settings and seeds contributed. Hold the selected work
or density range explicit when varying another property. The natural-height
comparison matches work while changing the window height. A source-placement
comparison can vary how far the same definitions appear apart in the prompt.
Report which properties are held fixed for each comparison and which change
with the generator parameter.

## Presentations

| Presentation | What the model sees |
| --- | --- |
| Mathematical expressions | Named givens and formulas using arithmetic notation and a stated modulus. |
| Repeating rule table | A starting window and the operands and operators for each rule phase. A row lag denotes how many completed rows back to read, and a repeat advances through the phase sequence. |
| Ordered positional table | The unrolled puzzle in chronological rows. References identify their displayed row and column. |
| Shuffled positional table | Givens and intermediate formulas move within the table. References are rewritten to their displayed destinations and requested outputs stay in their stated order. |
| Ordered compact JavaScript | Unrolled declarations with numeric assignments evaluated in chronological order, followed by the output statement. |
| Shuffled compact JavaScript | Permuted declarations with deferred, cached formulas that resolve forward references when the output is requested. |

An experiment selects a grid family and its parameters independently of the
presentation. The small migration example uses one frozen sliding-window puzzle
in both positional-table and JavaScript form. Its report identifies the shared
puzzle and the distinct renderings, and shows the original work units and cohort
for each comparison. Historical grid studies retain the presentation labels
and complexity dimensions that motivated each stage of the experiments.

Renderings of a matched puzzle share the expected ordered answer and retain
separate prompt identities. The table pair changes placement and addresses.
The current JavaScript pair changes declaration order and evaluation style.
Label both changes when interpreting a comparison. The earlier chronological
JavaScript formatter also supports a more readable layout. Each report records
which format and renderer version it used.

## Metrics and interpretation

Use the following example throughout the metric definitions. The puzzle gives
`U = 0`, `V = 1`, `W = 2`, and `X = 3`. All operations reduce modulo 7. The
formulas are `A = W + X`, `B = U × A`, `C = B + V`, and `D = X + W`. The only
requested output is `C`, whose correct value is `1`.

| Metric | Meaning |
| --- | --- |
| Listed calculations | All binary operations in the expanded puzzle, including unused formulas. The example lists four. |
| Traced calculations | Binary operations reachable by following operands backward from the requested outputs. The example traces `A`, `B`, and `C`, for three. `D` is structurally unused. |
| Effective calculations | Traced operations for which replacing that operation's result with at least one other legal residue changes the final answer. The example has two, `B` and `C`. Changing only the result of `A` has no effect because `B` multiplies it by zero. Historical exports can call this output-sensitive or answer-consequential work. |
| Error masking | A traced operation is fully masked if every alternative residue preserves the answer, partly masked if only some do, and always consequential if every alternative changes the answer. The test changes one operation at a time. |
| Work fractions and answer reachability | Traced/listed, effective/listed, and effective/traced describe distinct fractions of the calculation count. The answer-path cell fraction counts computed cells structurally reachable from the outputs. Its complement is the structurally dead computed fraction. |
| Normative action work | An unweighted count of arithmetic and bookkeeping actions under a specified reference solution. The count includes formula evaluation, dependency expansion, operand reads, result bindings, reuse of computed results, resuming a suspended evaluation, and writing requested outputs. The selected strategy determines which actions apply. |
| Formula and arithmetic depth | Formula depth counts computed formulas on the longest output-reachable dependency chain. Arithmetic depth counts the longest chain in binary operations, including operations inside a formula. The primary dependency-depth chart uses arithmetic depth. |
| Dependency breadth | The largest number of output-reachable formulas at any one dependency level. Level widths give the counts at all levels. Traced formula count is their sum. |
| Open formulas | Formulas opened by the output-first traversal that are still unfinished at a step. The peak is their largest concurrent count. The cumulative value sums the count over steps. The mean divides the sum by the selected step count. |
| Cache retrievals and reuse | The output-first strategy caches named formula results and counts repeated operand reads of those results. Reuse fraction divides those repeated reads by all traced reads of computed results. The ordered reference strategy counts its ledger reads separately. |
| Retrieved results and open solution steps | Retrieved results counts distinct earlier operation results read by a step, including an intermediate within the same formula. Open solution steps counts previously computed values still needed by later steps. These counts answer different questions about what is read and what stays live. |
| Source span | At a trace step, the distance in displayed lines between the earliest and latest open formula. Use it when interpreting controlled presentation or context comparisons. |
| Solution span and retrieval distance | Solution span covers the operation steps from the earliest result read through the current step. Retrieval distance sums the ages of the distinct results read. Keep cumulative retrieval distance as a separate diagnostic for controlled experiments. |
| Liveness and value diagnostics | Peak live values counts the maximum number of values still needed by the answer graph at a chronological row boundary. Peak live computed values excludes givens. Historical views can also count individually sensitive live values. Maximum lookback is the largest row lag actually used. The pre-modulo peak describes the largest intermediate before reduction. Initial-cell sensitivity counts which individual changes to givens change the answer under the declared probe. |
| Reference density and cycles | Density is the fraction of the window's cells referenced by a rule phase. A repeated window at the same phase can repeat its future evolution. Cycle diagnostics record the repeated state and period. Report cohort filters for cycles, all-zero answers, and minimum work when applicable. |

Reference work and trace metrics describe the puzzle under a specified solving
strategy. Model observations describe exact answers, elapsed time, token usage,
and estimated cost. Report them together when testing associations. The
[technical specification](technical-spec.md) defines the counting rules.

## Statistics and report tables

Each canonical report states the cohort, model, presentation, requested effort,
and available observed route and effort evidence. It links frozen sample and
configuration references, full scored data, detailed metrics, and chart inputs.
When an experiment shifts several parameters at once, the setting label names
those parameters and the supporting data preserves the actual values.

The experiment supplies independently configurable per-model and summary report
profiles. The tables and charts below define the arithmetic defaults, not a
mandatory visible column set for every customized report. A profile can select
fields, labels, grouping, charts, scales, and outcome treatment without changing
the stored data or formulas. Keep full scored and metric evidence linked even
when a publication profile displays only measured accuracy.

Use the default compact table for each puzzle setting and model. `L/T/S` stands
for listed, traced, and effective calculations. `Cum. open` is cumulative open
formulas. `Cache reads` uses the declared retrieval convention. `Depth` is
arithmetic dependency depth.

| Width × height, calculations, repeat | L/T/S | Normative work | Cum. open | Cache reads | Depth | Result points/raw | Reasoning correct/all | Cost |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |

- **Result points/raw** gives solved seed points and exact correct/scored
  attempts. Show unscored counts separately. Apply the experiment's repeat rule.
  The three-repeat sweep calls a point solved with two or more correct attempts.
  A single-attempt point uses that score. Preserve scored misses, unscored
  requests, skipped observations, and inferred outcomes as distinct states.
- **Reasoning correct/all** includes the mean reasoning tokens among correct
  attempts with usage and a labeled diagnostic mean for the applicable set of
  attempts with usage. Give the denominators. The historical band mean uses
  all scored attempts with reported usage. Keep valid reported zeroes and
  record missing usage separately. Link input tokens, output tokens, and
  elapsed time in the full scored data.
- **Cost** gives total estimated cost and the count of attempts with estimates.
  Label the total's scope, including any retries in it. Show a total per model
  and effort. Report provider-derived estimates with their route and coverage.
- Add source span for presentation comparisons. Add density and generated rows
  for matched-context comparisons. Keep the detailed parameters and all
  applicable analyzer measurements available from the report.

The workload-band view groups observations by a declared workload metric and
numeric band. Keep historical listed-work bands and effective-work bands
labeled as separate views. Give each model and effort its own table with the
same columns as the compact setting table. The first cell identifies the band
and its observed width, height, calculations, and repeat settings. Average
structure metrics over distinct prompts and show point and attempt results.
A cross-model comparison table can supplement those tables. Include unscored counts,
usage coverage, an overall row, and the estimated total cost with coverage.
Report sampled lower and upper cutoff bounds and the midpoint where supported.
Show missing or provisional endpoints. Treat sampled cutoffs as descriptions
of the observed cohort. Split wide tables into readable model groups.

## Frozen groupings and comparison outcomes

The complete frozen cohort includes points skipped by some model evaluations.
Record effective-work bands, experimental directions, presentations, and control
or treatment cohorts as named grouping dimensions. A profile can select a table
per direction and rows per band, or use these dimensions for chart panels.
Instances can belong to multiple directions and reuse their recorded answers
without another model call. Overall statistics deduplicate instance identity;
attempt statistics preserve actual repeats and retries.

Freeze each instance's resolved band alongside the metric definition, analyzer
revision, and half-open interval rule. For example, `[8, 24)` has label `8–23`.
Preserve the historical listed-calculation grouping separately from a new
effective-calculation grouping. Reanalyzing an instance does not silently move
it to another frozen band. A regrouped analysis is explicitly selected.

The full comparison data distinguishes measured pass/fail, inferred pass/fail,
and unknown or unresolved outcomes. Apply cross-model inference only under a
reviewed policy with measured supporting evidence. The intended selection can
skip lower ranges solved entirely by a designated reference and upper ranges
failed entirely by another designated reference. The eligible models, effort,
route, coverage requirements, and ranges remain explicit policy decisions.

Measured attempt accuracy uses correct/scored attempts. Measured point accuracy
uses the declared repeated-attempt resolution rule. A combined result counts
measured-pass points plus inferred-pass points over the unique selected cohort,
with unknown and unresolved coverage retained. For 70 single-attempt points,
10 measured passes, 40 measured fails, 10 inferred passes, and 10 inferred fails
give `20/70` combined and `10/50` measured. No reasoning tokens, costs, or raw
attempts are invented for inferred points. A profile may show either statistic
or their breakdown with explicit labels; full data retains them all.

## Reporting charts

### Primary charts

Use comparable axis scales for the control and each focused direction. Keep
a panel per model and direction and separate ordered and shuffled views.
Use task-family units for procedural evidence. Dependency Graph and Rulebook
keep separate depth × width and depth × gate evaluations or updates views.

| Chart | x | y | Interpretation |
| --- | --- | --- | --- |
| Open formulas | Effective calculations | Cumulative open formulas / traced calculations | Their product is cumulative open formulas weighted by effective/traced calculations. This preserves the historical mean-open axis. |
| Retrieval intensity | Effective calculations | Traced cache retrievals / traced calculations | Their product is traced cache retrievals weighted by effective/traced calculations. |
| Action-work intensity | Effective calculations | Normative action work / traced calculations for the traced reference strategy | Their product is traced action work weighted by effective/traced calculations. Identify the strategy and the scope when reproducing a historical view with listed action work. |
| Dependency structure | Effective calculations | Arithmetic dependency depth | The product is a depth-weighted workload heuristic. |
| Exact accuracy | Effective calculations or the declared workload metric | Correct/scored attempts | Give sample counts for each model and direction. |
| Reasoning efficiency | Effective calculations or normative action work | Reasoning tokens from correct attempts | Give usage coverage and use the accuracy view for settings without a correct answer. |
| Prompt-level reasoning | Effective calculations | Mean reported reasoning tokens from correct attempts on that prompt | Show one dot per prompt with a correct attempt and reported usage. Keep prompts without a y value in the outcome charts. |

Use circular dots for observations. Outcome colors are dark green for
measured pass, red for measured fail, light
green for inferred pass, orange for inferred fail, and gray for unknown or
unscored. When approved inferences apply, support measured-only and separately
labeled combined views and correlations. The selected profile decides which to
show and records its choice. Record each inference's evidence and policy.
Additional quantitative metrics normally use their own panels. Use a common
marker outline scale if a third encoding is needed in a panel.

Compare the association of accuracy with x, y, and their product per cohort,
model, effort, presentation, and direction where applicable. Use the declared
statistic, analysis unit, and raw axis values. Show counts and unavailable
values. Near the sampled transition, compare pass/fail overlap and reasoning
usage among correct attempts. Record workload overlap, including any role
of masking. Paired claims require verified matching samples and compatible
conditions. The Task 180 comparison labels the different execution routes.

### Secondary and historical charts

| Chart | x | y or companion view |
| --- | --- | --- |
| Traced-work state | Traced calculations | Cumulative open formulas / traced calculations |
| Normative-work state | Normative work | Cumulative open formulas / normative work |
| Cache reuse | Traced computed-result reads | Repeated cache retrievals / traced computed-result reads |
| Effective-step state | Effective calculations | Open-formula sum over effective steps / effective calculations |
| Effective-step retrieval | Effective calculations | Retrieved-result sum over effective steps / effective calculations |
| Controlled parameter or context | Varied parameter, source span, prompt size, or height | Exact accuracy and correct-only reasoning usage in separate panels. Show the workload matching or controls. |
| Historical liveness or density | Listed calculations | Peak live values, individually sensitive live values, or reference density, with their original definitions |
| Profile structure | Effective calculations | Formula depth, arithmetic depth, or peak dependency breadth, in separate views. Offline profiles use neutral points. |

Keep original chart files, their source tables, and axis definitions. Record the
chart's units, ratio and product, scale, aggregation, model, route, and outcome
treatment. Label charts as current, diagnostic, historical, or invalidated.
Archive the raw normative work × cumulative open formulas view and legacy
views superseded by effort corrections, denominator corrections, or separated
presentations. Archive efficiency views that used failed-answer tokens.

Task 180's exact cohort, original bands, and reconciliation evidence belong
with the experiment. [Shuffled cutoff experiment](../shuffled-cutoff/experiment.md)
