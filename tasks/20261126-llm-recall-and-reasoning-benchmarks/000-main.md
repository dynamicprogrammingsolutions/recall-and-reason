# LLM Recall and Reasoning Benchmarks

Evaluate two distinct capabilities: retrieving learned facts without
tools, and solving self-contained generated problems without outside
information. Use frozen prompts and verifiable answer keys to compare
models and reasoning settings.

## Requirements checklist

- [x] **Recall:** Compare models on fixed factual-recall prompts, including
  mixed common-knowledge and paper-depth questions. Evidence and usage:
  [Closed-book recall benchmark](../../README.md).
- [x] **Procedural reasoning:** Generate scoreable puzzles and measure
  model performance on seeded workloads, matched presentations, and
  sampled difficulty bands. Delivered by the completed reasoning
  subtasks 100–190 below.
- [x] **Dependency analysis:** Measure per-operation retrieval spans and
  error masking, then relate those metrics to existing results. Owner:
  `tasks/20261126-llm-recall-and-reasoning-benchmarks/200-trace-analyzer-and-existing-run-analysis.md`.
- [ ] **Source-span experiment:** Compare matched shuffled prompts that
  differ in distractor placement. Owner:
  `tasks/20261126-llm-recall-and-reasoning-benchmarks/210-distractor-placement-experiment.md`.
- [x] **Arithmetic scaling:** Generate puzzles with more useful work or
  longer or wider dependencies while keeping the number of requested
  final values fixed. Owner:
  `tasks/20261126-llm-recall-and-reasoning-benchmarks/220-scale-ordered-arithmetic-and-dependencies.md`.
- [ ] **Model performance under arithmetic scaling:** Compare accuracy and
  reasoning usage across the legacy and rectangular scaling profiles.
  Owner:
  `tasks/20261126-llm-recall-and-reasoning-benchmarks/230-compare-models-across-arithmetic-scaling-profiles.md`.
- [ ] **Reasoning benchmark workflow and reporting cleanup:** Organize
  independent model evaluations and comparison reports, freeze reusable instance
  groups, and support configurable per-model/summary reports across current and
  historical results while retaining detailed evidence and reproducibility.
  Publish the finalized setup and instructions, per-model results, and cross-model
  summary; keep raw request/response evidence private. Owner:
  `tasks/20261126-llm-recall-and-reasoning-benchmarks/240-standardize-reasoning-reports-and-charts.md`.
- [x] **Standalone repository:** Move both benchmark workstreams and their
  evidence, documentation, and tasks to Recall & Reason. Verify the
  handoff before cleaning up the Crystal Lattice checkout. Owner:
  `tasks/20261126-llm-recall-and-reasoning-benchmarks/250-migrate-recall-and-reason.md`.

## Workstreams

- **Factual recall:** PopQA, frozen mixed sets, and paper-derived questions
  at different levels of specificity. Reports use closed-book scoring;
  they do not assume a model saw a given source in training.
- **Procedural reasoning:** [Seeded reasoning families](../../docs/reasoning.md)
  and [arithmetic-grid benchmarks](../../docs/grid-work.md).
  Reasoning subtasks begin at 100. Model runs, offline previews, and
  exploratory probes have separate evidence.

## Subtasks

- [x] `tasks/20261126-llm-recall-and-reasoning-benchmarks/100-procedural-benchmark-foundation.md`
- [x] `tasks/20261126-llm-recall-and-reasoning-benchmarks/110-matched-dependency-graph-and-rulebook-sweeps.md`
- [x] `tasks/20261126-llm-recall-and-reasoning-benchmarks/115-rulebook-extension-and-timeout-reruns.md`
- [x] `tasks/20261126-llm-recall-and-reasoning-benchmarks/120-rulebook-convergence-audit.md`
- [x] `tasks/20261126-llm-recall-and-reasoning-benchmarks/130-arithmetic-grid-foundation.md`
- [x] `tasks/20261126-llm-recall-and-reasoning-benchmarks/135-arithmetic-grid-calibration.md`
- [x] `tasks/20261126-llm-recall-and-reasoning-benchmarks/140-high-liveness-experiment.md`
- [x] `tasks/20261126-llm-recall-and-reasoning-benchmarks/150-repeating-window-generator.md`
- [x] `tasks/20261126-llm-recall-and-reasoning-benchmarks/160-freeze-presentation-suite.md`
- [x] `tasks/20261126-llm-recall-and-reasoning-benchmarks/170-paired-javascript-evaluation.md`
- [x] `tasks/20261126-llm-recall-and-reasoning-benchmarks/175-lower-range-shuffled-javascript.md`
- [x] `tasks/20261126-llm-recall-and-reasoning-benchmarks/180-cross-model-cutoff-sweep.md`
- [x] `tasks/20261126-llm-recall-and-reasoning-benchmarks/190-dependency-and-error-masking-probes.md`
- [x] `tasks/20261126-llm-recall-and-reasoning-benchmarks/200-trace-analyzer-and-existing-run-analysis.md`
- [ ] `tasks/20261126-llm-recall-and-reasoning-benchmarks/210-distractor-placement-experiment.md`
- [x] `tasks/20261126-llm-recall-and-reasoning-benchmarks/220-scale-ordered-arithmetic-and-dependencies.md`
- [ ] `tasks/20261126-llm-recall-and-reasoning-benchmarks/230-compare-models-across-arithmetic-scaling-profiles.md`
- [ ] `tasks/20261126-llm-recall-and-reasoning-benchmarks/240-standardize-reasoning-reports-and-charts.md`
- [x] `tasks/20261126-llm-recall-and-reasoning-benchmarks/250-migrate-recall-and-reason.md`
