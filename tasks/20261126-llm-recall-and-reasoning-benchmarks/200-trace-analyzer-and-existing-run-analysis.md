# Measure shuffled dependency retrieval on existing runs

Parent Task: tasks/20261126-llm-recall-and-reasoning-benchmarks/000-main.md

Measure how far a solver must reach in a shuffled prompt and in its own
calculation history, and whether a single wrong arithmetic result can
change the scored answer. Use the existing frozen puzzles and responses
to test whether these measures help explain performance.

## Requirements checklist

- [x] Give each binary operation in the reference trace an inspectable
  record of open formulas, source span, the earlier results actually
  retrieved, and the inclusive solution span. Keep held-but-unread
  results separate as diagnostic open solution steps.
- [x] Give each puzzle separate summaries for all traced operations and
  output-sensitive operations, preserving the original trace indices
  in both views. Distinguish listed, traced, and sensitive work.
- [x] Join analysis of the exact frozen prompts to existing
  correctness and reasoning-token records; report exploratory associations
  within comparable model, effort, format, and workload groups.

Depends On: tasks/20261126-llm-recall-and-reasoning-benchmarks/190-dependency-and-error-masking-probes.md

## Supporting details

- Take the reference trace from the outputs, resolving operands left to
  right and caching completed values. A step is one binary operation.
  Record the formula ID, operator, operand values and origins, and result.
- Source span is the latest minus earliest displayed position among open
  formulas. Solution span is from the earliest arithmetic step actually
  read through the current step, inclusive; it is zero for givens-only
  operations. Held-but-unread results do not increase retrieval span.
- Summarize counts and spans by sum, mean, and peak in each view. Keep
  the longest logical chain and the per-row error-propagation profile
  separate; do not combine them into a single difficulty score yet.
- Replace an operation's output with every other legal residue (six
  alternatives modulo 7), one fault at a time. Record how many changes
  reach the output. A step is output sensitive if any replacement changes
  the scored tuple. This does not imply that a model skipped the step
  or that several errors would be masked together.
- The [toy reference trace](../../results/grid-work/loop-js-cutoff-models-medium/dependency-audit/window-trace-example.csv)
  and [six-prompt error probe](../../results/grid-work/loop-js-cutoff-models-medium/dependency-audit/single-error-probe.csv)
  informed the suite-wide measurements and verification.

## Execution plan
Status: Approved

The analyzer will take the generated dependency graph, requested outputs,
and a separate map from definition IDs to one-based prompt line
positions. Use the existing `gridbench` expansion as the graph source.
Have the ordered and shuffled JavaScript renderers emit positions as
they write definitions. Keep their existing text unchanged. The trace
and error-propagation code will not read JavaScript text or depend on
the runner or model provider. A separate offline command will handle
archive verification, joining, and reporting.

For the archived JavaScript runs, recover the generator inputs from the
frozen suite metadata and, for supplemental presets, their saved
identifiers, seeds, and generation settings. Re-render and compare
the full text against the frozen inputs and logged requests, and check
the computed answer against the archived key. Report missing provenance,
text mismatches, and answer mismatches explicitly; exclude affected
rows from metric comparisons rather than substitute an approximate
layout. The archive inventory has 109 distinct puzzle/rendering pairs
and 262 recorded observations, including two unscored replies.
Analyze each verified rendering once and reuse its metrics across
model observations. Keep the source archives read-only.

Follow the requested outputs left to right, resolving operands left to
right and caching results. For a nested formula such as `G(F(a,b),c)`,
record the `F` operation before resolving `c` and completing `G`.
Record active formula frames and computed operand origins just before
each binary operation. Tag intermediates within a formula separately
from named results. Record held-but-unread results as a separate
diagnostic; they never increase the retrieval count or solution span.
Inject each other legal residue at one traced operation at a time
and record how many replacements change the final tuple.

Write a per-operation trace, a per-rendering summary, and an observation
table with existing correctness and reported reasoning-token counts.
Summarize counts and spans separately over all traced steps and over
output-sensitive steps, with identical step numbering in both.
Distinguish listed, traced, and sensitive work; preserve the longest
logical dependency chain and the per-row error profile separately.
Compare passes and misses within model, effort, format, and workload
band where both outcomes are observed. Use listed arithmetic work as
the baseline and show sample counts and missing values. Report
associations as exploratory rather than evidence of causation or
a universal difficulty score.

### Implementation decisions and open questions

- Exact text replay is the proposed provenance check for layout metrics.
  Arithmetic and dependency measurements use the structured graph;
  the source map supplies positions only. Do not infer graph semantics
  from arbitrary prompt text or add an approximate-match fallback.
- Use displayed line gaps for the compact JavaScript source span and
  binary-operation indices for solution history. Report sum, mean,
  and peak without selecting a composite score. An empty step subset
  has count and sum zero and no mean or peak.
- Scope this archive pass to the ordered and shuffled JavaScript
  evaluations. Table measurement, generating interleaved prompts, and
  new model requests are outside this plan.

### Documentation

Update the benchmark's `docs/grid-work.md` for experiment operators:
how to run the offline command, how the graph and source map are
verified, what the columns mean, and why masked errors and reference
traces do not reveal how a model actually solved the puzzle. Put
run-specific sample counts and findings in the analysis report rather
than in the usage instructions.

### Task checklist

- [x] Add source-map emission for the existing JavaScript renderings
  without changing their text.
- [x] Implement the output-first trace, error injection, and
  all-step and output-sensitive summaries.
- [x] Add the offline archive adapter and reproducible result exports.
- [x] Run the local checks and archive pass; report coverage, comparison
  findings, and limitations. Update the usage documentation.

### Requirement verification

- **Per-operation trace:** run the analyzer through the renderer-produced
  source maps on the worked example and a nested formula. Verify the
  open stack and source span, the case where step 3 retrieves steps
  1 and 2 with span 3, the givens-only span of 0, and that a held but
  unread result does not change the retrieval fields. Check that
  changing only the layout changes source spans but not the arithmetic
  trace or solution spans.
- **Per-puzzle summaries:** reproduce the six-prompt error-masking
  audit, including 130 listed, 118 traced, and 66 sensitive operations
  for the known preset. Check that filtering does not renumber
  steps, and verify representative sum, mean, and peak values directly
  from the trace.
- **Existing-run analysis:** run the offline command against the actual
  frozen manifests, request logs, and score files. Reconcile all 262
  observations against the verified or excluded prompt inventory.
  Verify that prompt mismatches are surfaced, archived results are
  unchanged, and the two unscored replies do not count as misses.
  Inspect the report for workload-band sample sizes and separate
  accuracy and token comparisons.

## Implementation Notes

- The archive replay matched all 109 renderings exactly. The trace
  reproduced all six existing single-error probe results; it reports
  untraced operations separately from masked operations in the trace.

## Completion Notes

- The renderer emits a separate source map without changing the JavaScript
  prompts. The output-first trace records the requested per-operation
  fields and both sets of summary metrics. All 32 matched layout pairs
  retained identical non-source metrics.
- Verified 109 renderings and 262 observations with no provenance or
  answer exclusions. Two unscored observations remained unscored.
  The independent error probes agreed, including the 130-operation
  puzzle's 118 traced and 66 output-sensitive operations.
- In the within-band comparisons, output-sensitive work separated
  passes from misses better than listed work for the Luna groups, but
  not for Terra. Neither span was a consistent accuracy predictor.
  See the [analysis report](../../results/grid-work/loop-trace-analysis/report.md)
  and [coverage](../../results/grid-work/loop-trace-analysis/coverage.json).
- The benchmark package's 53 local tests passed. Formatting, lint,
  and type checks passed on the changed Python files. Usage and
  limitations are documented in
  [Analyze archived JavaScript runs offline](../../docs/grid-work.md#analyze-archived-javascript-runs-offline).
  No model requests were made; distractor placement remains separate.
