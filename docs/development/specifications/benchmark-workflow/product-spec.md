# Benchmark workflow product specification

Status: Draft for review

A contributor can design an experiment locally, publish its scored results, and
rebuild the report from a checkout. A reader can identify the evaluated inputs,
see how the results were measured, and distinguish those results from diagnostics
and inferred outcomes. The workflow serves both factual recall and procedural
reasoning.

## Contributor workflow

A **benchmark** defines a task, sample source, presentations, and scoring rule.
An **experiment** selects a version of those inputs and the conditions to evaluate.
A **run** records one invocation, including its execution plan and attempts.
Presentations of the same sample can share the expected answer while keeping
separate prompt identities.

1. Choose shared or custom implementations for the stages that the experiment
   needs. Keep the benchmark's options with the implementation that uses them.
2. Freeze the selected inputs and verify their identities and answer keys. Run
   or resume the experiment from an explicit workspace, including a directory
   outside Git. Save the effective plan and the available execution evidence.
3. Preview the report locally. Publish the final inputs, required code, scored
   data, provenance, and canonical report when the experiment is ready for
   review. Keep raw requests, provider transcripts, and sessions in local run
   storage. Supply credentials through the runtime's normal local mechanism.
4. Rebuild a published report from the frozen inputs and scored export. Use an
   offline backfill to add new metrics to an existing run, preserving its scores
   and recording which inputs and rows support the new analysis.

An exploratory workspace may hold local configs and custom stage files. The
same workflow can later publish those results. A fresh invocation records its
own observations. Resume continues the invocation that owns the saved journal.

## Reader workflow

A benchmark entry links its canonical reports and reproduction instructions.
The report describes the observed cohort and requested settings, shows the
recorded route and effort evidence where available, and links the data used for
its tables and charts. Reports can use different presentation and analysis
choices per experiment while keeping the evidence and metric definitions
inspectable.

Scored misses, unscored requests, skipped points, and inferred outcomes have
distinct meanings. Reports state which observations contribute to accuracy,
reasoning usage, costs, and comparisons. Usage and cost coverage accompany
estimates. Charts record the units, source metrics, normalization, and cohort
selection. Shared chart conventions support comparison across reports.

Historical imports retain their observed outcomes and source provenance. A
reader can trace the canonical report back to its evidence and see why any
superseded source or unmatched row was excluded or kept as a historical view.

See [approved outcomes and their status](requirements.md) and the
[proposed technical contracts](technical-spec.md).
