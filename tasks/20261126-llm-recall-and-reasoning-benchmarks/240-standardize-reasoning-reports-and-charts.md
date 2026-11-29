# Standardize reasoning benchmark reports and chart atlases

Parent Task: tasks/20261126-llm-recall-and-reasoning-benchmarks/000-main.md

Clean up reporting across current and historical procedural-reasoning
experiments so results use a consistent compact table, chart semantics,
metric definitions, provenance, and links without removing the full
underlying evidence.

## Requirements checklist

- [ ] Publish a compact primary setting/model table containing the
  parameters needed to identify the puzzle, listed/traced/effective
  calculations, normative action work, cumulative open formulas, cache
  retrievals, dependency depth, exact point/raw outcomes, correct/all
  reasoning tokens, and estimated cost. Keep full metric tables and
  per-attempt evidence available and linked rather than replacing them.
- [ ] Produce the agreed primary chart set with one panel per direction,
  separate shuffled and ordered views, and Task 180 shuffled results as
  the mixed-control cohort:
  1. effective calculations × historical mean open formulas;
  2. effective calculations × cache retrievals per traced calculation;
  3. effective calculations × normative action work per traced calculation;
  4. effective calculations × dependency depth;
  5. exact-accuracy curves;
  6. correct-only reasoning-efficiency curves.
- [ ] Produce or preserve the agreed secondary diagnostics where the
  owning experiment supports them: traced-work state, normative-work
  state, pure DAG reuse, effective-only state/retrieval, controlled
  source/context, procedural depth/width and depth/evaluation, liveness,
  density, formula/arithmetic depth, and breadth.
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

- Decide the report/index hierarchy, result-directory ownership, generated
  versus maintained source boundaries, and whether reports are organized
  primarily by experiment, model, metric atlas, or a combination.
- Decide where the compact primary table lives relative to full setting,
  point, attempt, cost, and correlation tables, and how each report links
  to its underlying frozen prompts and provenance.
- Decide which historical charts are regenerated in place, which receive
  corrected successors, and which remain archive-only. Existing invalid
  artifacts must not be silently overwritten.
- Define the exact monotonic inference policy across models and which
  comparisons are eligible. Inference must use the exact same prompt,
  presentation, effort, and scoring boundary.
- Decide whether chart metadata is embedded in a manifest, emitted beside
  every chart, or maintained in one report catalog.
- Task 220 currently has offline profile points but no model outcomes.
  Its chart points remain neutral until a separately authorized model
  evaluation exists.

Depends On:

- tasks/20261126-llm-recall-and-reasoning-benchmarks/180-cross-model-cutoff-sweep.md
- tasks/20261126-llm-recall-and-reasoning-benchmarks/200-trace-analyzer-and-existing-run-analysis.md
- tasks/20261126-llm-recall-and-reasoning-benchmarks/230-compare-models-across-arithmetic-scaling-profiles.md

## Supporting details

Use **effective calculations** as the report label for the existing
answer-consequential/sensitive-operation metric. Its exact definition
remains the single-error test: at least one alternative residue at that
step changes the final answer.

The primary chart products have the following interpretations:

- effective calculations × historical mean open formulas is an
  answer-weighted open-formula burden, not raw cumulative open formulas;
- effective calculations ×
  (cache retrievals / traced calculations) is an answer-weighted cache
  retrieval burden;
- effective calculations ×
  (normative action work / traced calculations) is answer-weighted
  normative work;
- effective calculations × dependency depth is a heuristic
  depth-weighted effective workload.

Keep the historical mean-open chart for continuity even though its x
and y summarize different subsets. The ratio forming y is internally
consistent because cumulative open formulas are divided by traced
calculations. Effective-only state/retrieval variants remain secondary
diagnostics.

The current corrected reports and audit are starting evidence:

- `results/grid-work/reasoning-control-audit.md`
- `results/grid-work/loop-trace-analysis/report.md`
- `results/grid-work/loop-shape-six-directions-luna-medium/combined/report.md`
- `results/grid-work/loop-state-efficiency-models/combined/report.md`
- `results/grid-work/loop-natural-height-matched-work-models/combined/report.md`
- `results/grid-work/loop-js-sol-and-ordered-medium/shuffled-balanced-five/balanced-report-explicit-medium.md`

## Execution plan
Status: Draft

First design and review the reporting architecture without moving or
rewriting result artifacts. Inventory maintained reports, frozen prompt
cohorts, corrected versus invalidated runs, available analyzer fields,
and generated-source boundaries. Produce a proposed report tree,
ownership map, primary-table schema, chart manifest schema, linking
rules, and migration/backfill matrix for approval.

After design approval, implement reusable report and chart generation
from frozen CSV/JSON evidence. Backfill current analyzer fields into
compatible historical loop cohorts offline, then generate the primary
and selected secondary atlases with shared scales and correlation
tables. Create corrected successors rather than overwriting archive
evidence. Update the parent and owning task links only after the new
indexes and artifacts pass provenance and completeness checks.

### Implementation decisions and open questions

- Material report organization, ownership, migration, and inference
  decisions remain open and require review before implementation.
- Resolve local rendering and schema details only after the report tree
  and source-of-truth boundaries are approved.
- Determine whether one chart atlas can cover all compatible loop
  cohorts or whether historical control and focused directions need
  separate generated catalogs with shared axis specifications.

### Documentation

Plan one maintained entry point describing metric definitions, table
conventions, chart semantics, inference colors, provenance, and the
current-versus-archive distinction. Keep experiment-specific
interpretation with the experiment that owns the data. Do not edit
generated site outputs directly.

### Task checklist

- [ ] Inventory current, historical, corrected, and invalidated report
  artifacts and their source data.
- [ ] Propose the report/index tree, ownership boundaries, primary-table
  schema, chart manifest, linking rules, and migration strategy.
- [ ] Obtain approval for the material reporting architecture.
- [ ] Backfill compatible historical metrics offline.
- [ ] Implement reusable compact-table and chart-atlas generation.
- [ ] Generate primary and selected secondary reports with corrected
  measured/inferred semantics.
- [ ] Update maintained indexes and task/report links.
- [ ] Validate prompt/result provenance, effort/tier routing, metric
  denominators, complete cost coverage, and archive markings.

### Requirement verification

- Inspect generated reports to confirm every primary-table field maps to
  frozen prompt metrics or scored usage evidence and that full-detail
  tables remain linked.
- For each primary atlas, verify the declared x, y, and x×y calculations
  from source rows; verify scope-consistent denominators and identical
  axes where panels claim comparability.
- Verify measured and inferred colors against the approved inference
  rules and publish measured-only versus combined correlations
  separately.
- Confirm current indexes contain only corrected eligible runs, invalid
  artifacts remain clearly marked, ordered and shuffled cohorts are not
  silently mixed, and Task 180 control panels use their frozen prompts.

### Additional implementation verification

- Run the package's report-generation tests, formatting, lint, and type
  checks.
- Reproduce at least one historical chart and one recent focused chart
  from frozen evidence through the new generator.
- Check report links and chart metadata from the maintained entry point
  without relying on generated-site directories.